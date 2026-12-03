"""External, retrospective acceptance only. Never imported or launched by the native workflow."""
import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OLD_SEAL = 'eafc53eef30a2b9213d7a18d97fe1cb3a9ddef0a17c42d5ae2c21e8d8796d61d'
CLOCKS = {'seed_seconds', 'first_best_seconds', 'search_seconds', 'certified_seconds'}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path):
    return json.loads(path.read_bytes())

def keep(row, excluded):
    return {k:v for k,v in row.items() if k not in excluded}

def check_seal(tree, path, expected):
    assert sha(path) == expected
    assert load(path) == {p.relative_to(tree).as_posix():sha(p) for p in tree.rglob('*') if p.is_file()}

def main(run, historical, frozen, assets, out):
    assert __debug__
    out.mkdir(parents=True, exist_ok=False)
    h, n = historical/'blind', run/'prediction'
    seal = run/'prediction.seal.json'
    receipt = load(run/'receipt.json')
    check_seal(n,seal,receipt['prediction_seal_sha256'])
    check_seal(run/'exports',run/'exports.seal.json',receipt['exports_seal_sha256'])
    check_seal(h,historical/'blind-seal.json',OLD_SEAL)
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    def external(script,*args):
        subprocess.run([sys.executable,script,*args],check=True,env=env)
    # This unchanged grader verifies the NEW inventory before opening its truth ledger.
    external(frozen/'apps/house_opening/grade.py','--assets',assets,'--blind',n,'--manifest',seal,
             '--sha256',sha(seal),'--out',out/'audit')
    pack = run/'exports/mcr-house-reconstruction-26.3.zip'
    # Historical decoder harness deliberately pins its old seal and proof identities. Compare
    # EVERY old result and diagnostic to the new sealed evidence below before binding its report.
    external(ROOT/'apps/house_export/verify.py','--assets',assets,'--board',frozen/'apps/house_scale/capture/board.json',
             '--manifest',historical/'blind-seal.json','--proofs',historical/'audit/proofs.json','--blind',h,
             '--pack',pack,'--out',out/'java.json')
    assert load(n/'setup.json')['status']=='VALID'
    for k in ('original_zip_sha256','inputs','calibration','freeze'):
        assert load(n/'setup.json')[k] == load(h/'setup.json')[k]
    for name in load(h/'setup.json')['inputs']:
        assert (h/'originals'/name).read_bytes()==(n/'originals'/name).read_bytes()
    proofs = load(out/'audit/proofs.json'); oldproof = load(historical/'audit/proofs.json')
    audit = load(out/'audit/audit.json'); oldaudit = load(historical/'audit/audit.json')
    assert audit['blind_sha256']==sha(seal)
    assert keep(audit,{'blind_sha256','audit_wall_seconds'})==keep(oldaudit,{'blind_sha256','audit_wall_seconds'})
    diag = {p.relative_to(n) for p in n.glob('*/*/*/*.png')} | {p.relative_to(n) for p in n.glob('*/mask.png')}
    assert diag == {p.relative_to(h) for p in h.glob('*/*/*/*.png')} | {p.relative_to(h) for p in h.glob('*/mask.png')}
    for p in diag:
        mode='RGB' if p.name=='prediction.png' else 'L'
        with Image.open(n/p) as a, Image.open(h/p) as b:
            assert a.size==b.size==(640,480) and a.convert(mode).tobytes()==b.convert(mode).tobytes(),p
    keys={}; nodes=0
    with tarfile.open(ROOT/'results/cxx23-house-search/prepared-factors.tar.xz') as factors:
        for profile,method,t in itertools.product(('three','four'),('footprint','nearest'),('a','b')):
            key='/'.join((profile,method,t));d=n/key;old=h/key
            assert (d/'objective.mcrf').read_bytes()==factors.extractfile(key+'/factors.txt').read()
            results=load(d/'results.json');ref=load(old/'results.json')
            assert set(results)==set(ref)==set(proofs[key])==set(oldproof[key]) and len(results)==10
            assert load(d/'traces.json')==load(old/'traces.json')
            for tag,r in results.items():
                assert keep(r,CLOCKS)==keep(ref[tag],CLOCKS),(key,tag)
                assert r['status']=='CERTIFIED' and not r['frontier']
                assert keep(proofs[key][tag],{'seconds'})==keep(oldproof[key][tag],{'seconds'})
                nodes+=r['nodes']
            q=results['all'];counts=[m.bit_count() for m in q['supported_masks']]
            a=audit['results'][key];assert a['overall']=='PARTIAL'
            keys[key]=dict(results_sha256=sha(d/'results.json'),ordered_traces_sha256=sha(d/'traces.json'),
                objective_sha256=sha(d/'objective.mcrf'),score=q['best_cost'],optima=q['optimal_scene_count'],
                fixed=counts.count(1),partial=sum(1<x<13 for x in counts),unrestricted=counts.count(13),
                generating_house_optimal=a['generator_optimal'],entrance_margin=a['wrong_minus_correct'],verdict=a['overall'])
    templates=load(out/'java.json')
    for target,label in [('a','open'),('b','filled')]:
        key='four/footprint/'+target; side=load(run/'exports'/label/(label+'.json'))
        assert side['seal']==sha(seal) and side['result_sha256']==keys[key]['results_sha256'] and side['trace_sha256']==keys[key]['ordered_traces_sha256']
        assert side['solver_certified'] is True and side['independently_verified'] is False
        assert templates['checks'][label+'_witness']['reprojected_cost']==proofs[key]['all']['witness_upper']==keys[key]['score']
    report=dict(kind='independent retrospective verification of this sealed native execution',
        source_freeze=load(n/'setup.json')['freeze'],historical_reference_seal=OLD_SEAL,
        prediction_seal_sha256=sha(seal),exports_seal_sha256=sha(run/'exports.seal.json'),
        native_pack_sha256=sha(pack),native_proofs_sha256=sha(out/'audit/proofs.json'),
        native_audit_sha256=sha(out/'audit/audit.json'),java_report_sha256=sha(out/'java.json'),
        original_pngs_identical=sum(k.endswith('.png') for k in load(n/'setup.json')['inputs']),
        diagnostics_decoded_identical=len(diag),objectives_byte_identical=len(keys),verified_searches=10*len(keys),
        verified_nodes=nodes,excluded_result_fields=sorted(CLOCKS),timing=receipt,objectives=keys)
    (out/'acceptance.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f"{nodes} nodes; {len(keys)*10} independent proofs; {len(diag)} decoded diagnostic comparisons")

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('run','historical','frozen','assets','out'):
        p.add_argument('--'+k,type=Path,required=True)
    main(**{k:v.resolve() for k,v in vars(p.parse_args()).items()})

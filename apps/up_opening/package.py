"""Package the synthetic rehearsal, including all raw inputs, class proofs and exhaustive score vectors."""
import argparse
import csv
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

from common import BOARD,CARD,GATE,read,sha,write
from seal import verify

def pack(run,dest):
    dest.mkdir(parents=True,exist_ok=False)
    seal=read(run/'seal-record.json');verify(run/'blind',run/'blind-seal.json',seal['blind_sha256'])
    rep=read(run/'audit/report.json');assert rep['blind_sha256']==seal['blind_sha256']
    pr=read(run/'audit/proofs.json');tim=read(run/'timings.json');tests=read(run/'tests/checks.json')
    for a,b in [('comparison.png','comparison.png'),('entrance-changes.png','entrance-changes.png'),
                ('tests/checks.json','checks.json'),('audit/report.json','audit.json'),('timings.json','timings.json'),
                ('seal-record.json','seal-record.json')]:shutil.copyfile(run/a,dest/b)
    def csvtable(name,rows):
        with (dest/name).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    ranks=[];perf=[];cells=[]
    ledger=read(run/'blind/run.json')['ledger'];truth=read(Path(__file__).resolve().with_name('placements.json'))
    for key,row in rep['results'].items():
        loc=run/'blind'/key;full=read(loc/'results.json');sam=read(loc/'timing.json')
        for label,r in full.items():
            ck=pr[key][label];perf.append(dict(run=key,hypothesis=label,best=r['best_cost'],certified=r['status'],
                nodes=r['nodes'],complete_evaluations=r['exact_evaluations'],bound_calls=r['bound_calls'],
                strict_removals=r['strictly_removed_values'],branch_prunes=r['pruned_nodes'],
                first_witness_s=r['seed_seconds'],first_optimum_s=r['first_best_seconds'],certification_s=r['certified_seconds'],
                proof_replay_s=ck.get('certificate_seconds'),atlas_s=sam['atlas_seconds_shared_across_targets'],
                compile_s=sam['factor_seconds'],target_all_ten_calls_and_diagnostics_s=sam['target_wall_seconds_after_atlas']))
            if label!='all':ranks.append(dict(run=key,lower_upper_class=label,score=row['class_minima'][label],
                    count=r['optimal_scene_count'],entrance_margin=row.get('wrong_minus_correct')))
        if 'support_masks' in row:
            for i,(pos,m) in enumerate(zip(BOARD['cells'],row['support_masks'])):
                s=truth[key.split('/')[-1]][i];w=full['all']['witness'][i]
                cells.append(dict(run=key,cell=i,x=pos[0],y=pos[1],z=pos[2],generator=ledger[s],witness=ledger[w],
                    legal_optimal_mask=m,states=m.bit_count(),exact_supported_states='|'.join(v for j,v in enumerate(ledger) if m>>j&1)))
    csvtable('entrance-scores.csv',ranks);csvtable('performance.csv',perf);csvtable('cells.csv',cells)
    picked={}
    for folder in ('blind','audit'):
        for p in sorted((run/folder).rglob('*')):
            if p.is_file():picked[p.relative_to(run).as_posix()]=p
    for p in sorted((run/'tests').glob('*.i64.gz')):picked[p.relative_to(run).as_posix()]=p
    for key in ['synthetic-input.zip','blind-seal.json','seal-record.json','timings.json','tests/checks.json',
                *[v.name for v in run.glob('*.stdout')],*[v.name for v in run.glob('*.stderr')]]:
        picked[key]=run/key
    archive=dest/'synthetic-evidence.zip'
    totals={}
    with zipfile.ZipFile(archive,'w') as z:
        def add(name,data):
            inf=zipfile.ZipInfo(name);inf.compress_type=zipfile.ZIP_DEFLATED;z.writestr(inf,data)
        for name,path in sorted(picked.items()):
            data=path.read_bytes();totals[name]=hashlib.sha256(data).hexdigest();add(name,data)
        add('SHA256SUMS',''.join(val+'  '+name+'\n' for name,val in totals.items()).encode())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in totals.items())
    write(dest/'bundle.json',{'scope':'synthetic only','members_including_checksums':len(totals)+1,'bytes':archive.stat().st_size,
                              'sha256':sha(archive),'blind_manifest_sha256':seal['blind_sha256'],'source_freeze':rep['freeze']})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('run','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();pack(a.run,a.out)

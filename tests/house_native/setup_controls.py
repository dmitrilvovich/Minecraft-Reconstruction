"""Focused integration controls; this development tool never supplies data to the acceptance campaign."""
import argparse, hashlib, io, json, subprocess, warnings
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image

def run(cli, archive, assets, protocol, batch, out):
    assert __debug__
    out.mkdir(exist_ok=False)
    with ZipFile(archive) as z:
        original = {n:z.read(n) for n in z.namelist()}
    def make(name, entries):
        p=out/(name+'.zip')
        with warnings.catch_warnings(),ZipFile(p,'x',ZIP_DEFLATED) as z:
            warnings.simplefilter('ignore', UserWarning)
            for n,b in entries:z.writestr(n,b)
        return p
    def variant(tag,changes):
        return make(tag, (original|changes).items())
    # Each failure is independently observed at the host boundary. No seal or templates on failure.
    tests={}
    def reject(tag, path, reason, tail=()):
        dest=out/tag
        res=subprocess.run([cli,'campaign',path,assets,protocol,dest,*tail],capture_output=True)
        record=json.loads((dest/'setup.json').read_bytes())
        assert res.returncode!=0 and set(d.name for d in dest.iterdir())=={'setup.json'}
        assert record['status']=='INVALID SETUP' and reason in record['reason'],(tag,record)
        tests[tag]=record['reason']
    reject('departure',archive,'declared setup departure',['--deviation','FOV changed'])
    reject('duplicate',make('duplicate',[*original.items(),('a.png',original['a.png'])]),'duplicate')
    reject('unsafe',make('unsafe',[(('../a.png' if n=='a.png' else n),b) for n,b in original.items()]),'unsafe')
    reject('not-png',variant('not-png',{'a.png':b'RIFF0000WEBP'}),'PNG')
    reject('repeat',variant('repeat',{'a_repeat.png':original['b.png']}),'repeat/background')
    reject('background',variant('background',{'empty_end.png':original['a.png']}),'repeat/background')
    reject('silhouette',variant('silhouette',{'oak_up.png':original['empty_up.png']}),'silhouette')
    with Image.open(io.BytesIO(original['oak_up.png'])) as im:
        im=im.convert('RGB');im.paste((90,45,85),(282,202,358,278));buf=io.BytesIO();im.save(buf,format='PNG')
    reject('bad-gain',variant('bad-gain',{'oak_up.png':buf.getvalue()}),'appearance')
    # Same a and measured plate. Replace BOTH b frames, drop the optional roof observation,
    # and add a non-image note. Normal mode must run precisely one search, with identical evidence.
    modified=dict(original);modified.pop('roof_control.png',None)
    modified.update({'b.png':original['a.png'],'b_repeat.png':original['a_repeat.png'],'settings.txt':b'No departure.'})
    changed=make('irrelevant',modified.items());single=out/'single'
    subprocess.run([cli,'reconstruct',changed,assets,protocol,single,'a','four','footprint'],check=True)
    receipt=json.loads((single/'receipt.json').read_bytes());assert receipt['phases']['searches']==1
    k='prediction/four/footprint/a'
    a=json.loads((single/k/'results.json').read_bytes());b=json.loads((batch/k/'results.json').read_bytes())
    assert set(a)=={'all'}
    clocks={'seed_seconds','first_best_seconds','certified_seconds','search_seconds'}
    assert {k:v for k,v in a['all'].items() if k not in clocks}=={k:v for k,v in b['all'].items() if k not in clocks}
    assert json.loads((single/k/'traces.json').read_bytes())['all']==json.loads((batch/k/'traces.json').read_bytes())['all']
    for f in ['objective.mcrf','prediction.png','owner.png','face.png','max-channel-error.png']:
        assert (single/k/f).read_bytes()==(batch/k/f).read_bytes()
    for f in ['open_supported.nbt','open_witness.nbt']:
        assert (single/'exports/open'/f).read_bytes()==(batch/'exports/open'/f).read_bytes()
    report=dict(rejections=tests,standalone_searches=1,paired_target_and_optional_control_invariance=True,
                native_binary=hashlib.sha256(cli.read_bytes()).hexdigest())
    (out/'controls.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('cli','archive','assets','protocol','batch','out'):p.add_argument('--'+k,type=Path,required=True)
    run(**{k:v.resolve() for k,v in vars(p.parse_args()).items()})

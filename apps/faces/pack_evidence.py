"""Package a completed synthetic check (never accepts a capture directory)."""
import argparse,hashlib,shutil,zipfile
from pathlib import Path
def package(run,dest):
    import json
    q=json.loads((run/'results.json').read_text())
    if q['scope']!='synthetic only':raise ValueError('expected synthetic checks')
    dest.mkdir(exist_ok=True,parents=True)
    for n in ['results.json','face-comparison.png','coverage-comparison.png','old-mask.png','extended-mask.png','added-directions.png']:
        shutil.copyfile(run/n,dest/n)
    def add_zip(name,paths,readme):
        with zipfile.ZipFile(dest/name,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
            sums={}
            def add(n,data):
                entry=zipfile.ZipInfo(n,(2026,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(entry,data);sums[n]=hashlib.sha256(data).hexdigest()
            add('README.txt',readme.encode())
            for p in sorted(set(paths)):add(p.relative_to(run).as_posix(),p.read_bytes())
            inventory=''.join(v+'  '+k+'\n' for k,v in sorted(sums.items()));add('SHA256SUMS',inventory.encode())
        with zipfile.ZipFile(dest/name) as z:
            assert z.testzip() is None
            for line in z.read('SHA256SUMS').decode().splitlines():
                s,n=line.split('  ',1);assert hashlib.sha256(z.read(n)).hexdigest()==s
    def tree(base):return [p for p in (run/base).rglob('*') if p.is_file()]
    extra=[]
    for i in range(2,len(q['seals'])+1):
        ref=run/'sealed-1';here=run/('sealed-'+str(i))
        extra.extend(p for p in here.rglob('*') if p.is_file() and p.read_bytes()!=(ref/p.relative_to(here)).read_bytes())
    add_zip('paired-evidence.zip',tree('sealed-1')+extra+tree('independent-audit')+tree('synthetic-originals')+
        [run/n for n in ('six-control-fits.json','results.json','pre-audit-seals.json')],'''SYNTHETIC ONLY. sealed-1 is the complete blind run. Reuse the recorded first seal with faces_audit.py.\nSubsequent sealed-N folders contain EVERY changed file (including timing-dependent results);\ncopy all missing files from sealed-1 to recreate each full inventory exactly. Original synthetic\ncalibration/target PNGs and independent truth audit are included. Verify: sha256sum -c --quiet SHA256SUMS\n''')
    add_zip('extended-proofs.zip',tree('extended')+[run/n for n in ('results.json','old-mask.png','extended-mask.png','added-directions.png','legacy-synthetic-fit.json')],
        '''SYNTHETIC ONLY. Independent-render experiments, full traces, optimal sets, RGB, masks, face/owner indices and unquantized physical depths.\nUse check.py to recreate the native and independent checks. Verify: sha256sum -c --quiet SHA256SUMS\n''')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('completed_run',type=Path);ap.add_argument('dest',type=Path)
    a=ap.parse_args();package(a.completed_run,a.dest)

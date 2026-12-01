"""Reproduce this synthetic experiment from pinned game assets; never opens genuine captures."""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent

def run(assets,out):
    from common import frozen
    out.mkdir(parents=True,exist_ok=False);wall=time.perf_counter()
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    timings={}
    def call(name,cmd):
        t=time.perf_counter()
        res=subprocess.run([str(x) for x in cmd],capture_output=True,env=env)
        (out/(name+'.stdout')).write_bytes(res.stdout);(out/(name+'.stderr')).write_bytes(res.stderr)
        timings[name]=time.perf_counter()-t
        if res.returncode:raise RuntimeError(name+': '+res.stderr.decode(errors='replace')[-1000:])
        print(f'{name}: {timings[name]:.3f} s',flush=True)
        return res.stdout.decode().strip()
    def py(script,*args):return [sys.executable,HERE/script,*args]
    call('build',['sh',HERE.parent/'house_scale/build.sh'])
    freeze=frozen(audit=True)
    raw=out/'synthetic-originals';z=out/'synthetic-input.zip'
    call('generate',py('synthetic_gate.py','--assets',assets,'--out',raw))
    with zipfile.ZipFile(z,'w') as zp:
        for v in sorted(raw.iterdir()):
            i=zipfile.ZipInfo(v.name);i.compress_type=zipfile.ZIP_DEFLATED;zp.writestr(i,v.read_bytes())
    blind=out/'blind';seal=out/'blind-seal.json'
    h=call('blind-command',py('blind.py','--assets',assets,'--raw',z,'--out',blind,'--seal',seal))
    assert hashlib.sha256(seal.read_bytes()).hexdigest()==h
    (out/'seal-record.json').write_text(json.dumps({'scope':'independent synthetic rehearsal','freeze':freeze,
        'blind_sha256':h,'phase':'recorded after blind CLI and before audit CLI'},indent=2)+'\n')
    call('audit-command',py('audit.py','--assets',assets,'--blind',blind,'--manifest',seal,'--sha256',h,'--out',out/'audit'))
    call('independent-tests',py('validate.py','--assets',assets,'--raw',raw,'--out',out/'tests'))
    call('figure',py('illustrate.py','--blind',blind,'--audit',out/'audit','--out',out/'comparison.png'))
    timings['total_commands_wall']=time.perf_counter()-wall
    (out/'timings.json').write_text(json.dumps({'platform':platform.platform(),'python':platform.python_version(),
        'blas_threads':1,'seconds':timings},indent=2)+'\n')
    print('Synthetic blind manifest:',h,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('assets','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();run(a.assets.resolve(),a.out.resolve())

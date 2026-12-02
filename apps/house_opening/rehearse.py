"""Run the entire physical trial on synthetic images only; record a receipt between processes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import zipfile

HERE=Path(__file__).resolve().parent
def run(assets,out):
    out.mkdir(parents=True,exist_ok=False);start=time.perf_counter()
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1');times={}
    def command(tag,*args):
        t=time.perf_counter()
        with (out/(tag+'.log')).open('x') as log:
            cp=subprocess.run(list(map(str,args)),env=env,stdout=log,stderr=subprocess.STDOUT)
        times[tag]=time.perf_counter()-t
        if cp.returncode:raise RuntimeError(tag+': '+(out/(tag+'.log')).read_text()[-1300:])
        print(f'{tag}: {times[tag]:.2f}s',flush=True)
    command('build','sh',HERE/'build.sh')
    raw=out/'synthetic-originals';z=out/'synthetic-input.zip'
    command('generate',sys.executable,HERE/'synthetic.py','--assets',assets,'--out',raw)
    with zipfile.ZipFile(z,'w') as fh:
        for path in sorted(raw.iterdir()):
            zi=zipfile.ZipInfo(path.name);zi.compress_type=zipfile.ZIP_DEFLATED;fh.writestr(zi,path.read_bytes())
    manifest=out/'blind-seal.json';dest=out/'blind'
    command('blind',sys.executable,HERE/'predict.py','--assets',assets,'--raw',z,'--out',dest,'--seal',manifest)
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    digest=sha(manifest);assert (out/'blind.log').read_text().strip()==digest
    (out/'pre-audit.json').write_text(json.dumps(dict(scope='synthetic rehearsal only',blind_sha256=digest,
        freeze=sha(HERE/'freeze.json'),input_zip_sha256=sha(z),blind_command_seconds=times['blind']),indent=2)+'\n')
    command('audit',sys.executable,HERE/'grade.py','--assets',assets,'--blind',dest,'--manifest',manifest,'--sha256',digest,'--out',out/'audit')
    command('tests',sys.executable,HERE/'validate.py','--assets',assets,'--raw',raw,'--out',out/'checks.json')
    (out/'timings.json').write_text(json.dumps(dict(platform=platform.platform(),python=platform.python_version(),
        threads=1,commands_seconds=times,total_wall_seconds=time.perf_counter()-start),indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('assets','out'):p.add_argument('--'+n,required=True,type=Path)
    a=p.parse_args();run(a.assets.resolve(),a.out.resolve())

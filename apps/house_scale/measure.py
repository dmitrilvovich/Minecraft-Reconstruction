"""Reproduce all four paired stages in clean processes and seal them before the independent audit."""
from pathlib import Path
import argparse,datetime,hashlib,json,os,platform,subprocess,sys,time
import numpy as np
import PIL,scipy
from seal import write,verify,sha
HERE=Path(__file__).resolve().parent
def run(assets,out):
    out.mkdir(parents=True,exist_ok=False);assets=assets.resolve();out=out.resolve()
    blind=out/'blind';blind.mkdir();audit=out/'audited';audit.mkdir()
    times={};env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONOPTIMIZE='')
    def cmd(key,*args):
        v=[sys.executable,*map(str,args)];t=time.perf_counter()
        subprocess.run(v,check=True,cwd=HERE,env=env);times[key]=time.perf_counter()-t
    cmd('generate','generate.py','--assets',assets,'--out',out/'fixtures')
    for name in ('wall','corner','shell','house'):
        for m in ('footprint','nearest'):
            cmd(name+'/'+m,'solve.py','--input',out/'fixtures'/name/'input','--assets',assets,'--out',blind/name/m,'--method',m,'--nodes','30000','--seconds','90')
    meta={'timing_wall_seconds':dict(times),'clock':'perf_counter; separate Python process per command, wall includes startup','utc_before_audit':datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'host':platform.platform(),'python':platform.python_version(),'numpy':np.__version__,'pillow':PIL.__version__,'scipy':scipy.__version__,
          'native_binary_sha256':sha(HERE/'libhouse.so'),'source_sha256':{p.name:sha(p) for p in sorted(HERE.glob('*')) if p.suffix in ('.py','.cpp','.sh')},
          'generated_input_sha256':{str(p.relative_to(out/'fixtures')):sha(p) for p in sorted((out/'fixtures').glob('*/input/*'))}}
    (blind/'timings.json').write_text(json.dumps(meta,indent=2)+'\n');seal=write(blind,out/'blind-seal.json');print('Pre-audit seal:',seal,flush=True)
    for name in ('wall','corner','shell','house'):
        for m in ('footprint','nearest'):
            cmd(name+'/'+m+'/audit','independent.py','--assets',assets,'--fixture',out/'fixtures'/name,'--run',blind/name/m,'--out',audit/name/m)
    verify(blind,out/'blind-seal.json',seal)
    (out/'timings.json').write_text(json.dumps({'prediction_seal_sha256':seal,'commands_wall_seconds':times},indent=2)+'\n')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--assets',required=True,type=Path);a.add_argument('--out',required=True,type=Path);v=a.parse_args();run(v.assets,v.out)

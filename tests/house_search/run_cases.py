"""Test driver: each native process gets only one prepared image and one initial domain."""
import argparse, hashlib, json, os, subprocess, time
from pathlib import Path

def run(binary,prepared,out):
    out.mkdir(parents=True,exist_ok=False); index=json.loads((prepared/'inventory.json').read_bytes())
    cases=['all']+[a+b for a in 'ABX' for b in 'ABX'];binary=binary.resolve();durations={}
    for key,row in index.items():
        fac=prepared/key/'factors.txt';assert hashlib.sha256(fac.read_bytes()).hexdigest()==row['factors_sha256']
        dest=out/key;dest.mkdir(parents=True);durations[key]={}
        for tag in cases+(['XX_n0','AA_n1','AA_s0'] if key=='four/nearest/b' else []):
            label=tag.split('_')[0];d='-' if label=='all' else str(prepared/(label+'.domains'))
            params={'XX_n0':['0','90'],'AA_n1':['1','90'],'AA_s0':['30000','0']}.get(tag,[])
            before=time.perf_counter()
            # No Python executables or shared-kernel paths are necessary for this child.
            subprocess.run([str(binary),str(fac),d,str(dest/(tag+'.result.json')),str(dest/(tag+'.trace.json')),*params],
                           env={**os.environ,'PATH':'','PYTHONPATH':'','LD_LIBRARY_PATH':''} if os.name=='posix' else None,
                           check=True,stdout=subprocess.DEVNULL)
            durations[key][tag]=time.perf_counter()-before
        print(key,flush=True)
    (out/'command-seconds.json').write_text(json.dumps(durations,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('binary','prepared','out'):p.add_argument('--'+k,type=Path,required=True)
    run(**vars(p.parse_args()))

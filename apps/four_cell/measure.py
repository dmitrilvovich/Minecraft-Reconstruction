"""Paired fresh-process timings for the same production front end / objective / outputs."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

import numpy as np
import PIL
from check import CASES, HERE, fixtures
from audit import read

TIMED={'empty','clear','layered','hidden','conflict','trap'}
REPEATS=6
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def measure(assets,d,out):
    start_affinity=sorted(os.sched_getaffinity(0));cpu=start_affinity[0]
    os.sched_setaffinity(0,{cpu})
    assert os.sched_getaffinity(0)=={cpu}
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    inp=d/'inputs';fixtures(assets,inp)
    common=['--assets',str(assets),'--camera',str(HERE/'capture.json'),'--empty',str(inp/'empty.png')]
    fits={};runs=[];expected=read(HERE/'evidence/validation.json')['cases']
    out.mkdir(exist_ok=True,parents=True)
    for idx,(name,target,weight) in enumerate(row for row in CASES if row[0] in TIMED):
        marks=['--weights',str(inp/(weight+'-weights.png'))] if weight else []
        if weight not in fits:
            fit=d/('fit-'+str(weight)+'.json')
            subprocess.run([sys.executable,str(HERE/'four.py'),'calibrate',*common,*marks,'--oak',str(inp/'oak.png'),'--out',str(fit)],check=True,env=env)
            fits[weight]=fit
        for rep in range(REPEATS):
            sequence=('bb','exhaustive') if (idx+rep)%2==0 else ('exhaustive','bb')
            signatures=[]
            for order,method in enumerate(sequence):
                dest=d/'output';dest.mkdir()
                cmd=[sys.executable,str(HERE/'four.py'),'solve',*common,*marks,'--fit',str(fits[weight]),
                    '--image',str(inp/(target+'.png')),'--out',str(dest)]
                if method=='exhaustive':cmd.append('--exhaustive')
                start=time.perf_counter_ns()
                run=subprocess.run(cmd,capture_output=True,text=True,env=env)
                stop=time.perf_counter_ns()
                if run.returncode:raise RuntimeError(run.stderr)
                r=read(dest/'result.json');times=read(dest/'timing.json')
                assert r['best_cost2']==expected[name]['exact_cost2'] and r['optimum_count']==expected[name]['optimal_ids_matched']
                if method=='bb':assert r['counters']==expected[name]['counters']
                signatures.append((r['optimal_scene_ids'],r['optimal_states'],r['witness'],sha(dest/'prediction.png'),sha(dest/'comparison.png')))
                # Native times start after constructing the ray groups. The common Linux
                # monotonic clock gives approximate launch-to-event time including startup.
                pre=(times.pop('ffi_entry_monotonic_ns')-start)/1e9+times['group_preparation']
                runs.append(dict(case=name,repeat=rep+1,order=order+1,method=method,cpu=cpu,
                    wall_s=(stop-start)/1e9,launch_to_first_s=pre+times['first_witness'],
                    launch_to_first_best_s=pre+times['first_optimal_witness'],
                    launch_to_certificate_s=pre+times['certified'],**times,**r['counters']))
                shutil.rmtree(dest)
            assert signatures[0]==signatures[1]
        print(name,'paired measurements complete',flush=True)
    summary={}
    for name in sorted(TIMED):
        summary[name]={}
        for method in ('bb','exhaustive'):
            rows=[r for r in runs if r['case']==name and r['method']==method]
            fields=['wall_s','first_witness','first_optimal_witness','certified','group_preparation',
                    'launch_to_first_best_s','launch_to_certificate_s']
            summary[name][method]={k:statistics.median(r[k] for r in rows) for k in fields}
            summary[name][method]['wall_range_s']=[min(r['wall_s'] for r in rows),max(r['wall_s'] for r in rows)]
        bb=[r for r in runs if r['case']==name and r['method']=='bb']
        ex=[r for r in runs if r['case']==name and r['method']=='exhaustive']
        diff=[b['wall_s']-e['wall_s'] for b,e in zip(bb,ex)]
        summary[name]['paired_bb_minus_exhaustive_s']=statistics.median(diff)
        summary[name]['bb_finished_sooner_pairs']=sum(x<0 for x in diff)
    with (out/'timings.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=runs[0]);writer.writeheader();writer.writerows(runs)
    meta=dict(paired_repetitions=REPEATS,case_order=[r[0] for r in CASES if r[0] in TIMED],
        protocol='Alternating AB/BA, one fresh process at a time, no warmups, existing fit/empty plate. Original PNG load, projection, scoring, certification, equal diagnostic output and process teardown included in wall_s. Build, one-time calibration and external correctness audit excluded from both.',
        cpu=cpu,available_logical_ids=start_affinity,cpu_model=next((l.partition(':')[2].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')),None),
        platform=platform.platform(),compiler=subprocess.check_output([os.environ.get('CXX','c++'),'--version'],text=True).splitlines()[0],
        python=sys.version.split()[0],numpy=np.__version__,pillow=PIL.__version__,native_sha256=sha(HERE/'libfour.so'),
        stable_host_for_future_runs=False,summary=summary)
    (out/'performance.json').write_text(json.dumps(meta,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('assets',type=Path);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:measure(args.assets.resolve(),Path(tmp),args.out)

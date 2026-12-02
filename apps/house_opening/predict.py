"""Blind job. Intake may check each target against its own repeat; searches see one target only."""
import argparse
from pathlib import Path
import os
import platform
import stat
import time
import zipfile

import numpy as np
from PIL import Image
from trial import APPS,BOARD,CARD,DIRS,METHODS,ROLES,TARGETS,calls,check,freeze,mask,outside,rgb,sha,write
from faces_run import fit,image
from problem import production
from solve import search
from blind import diagnostics
from seal import write as seal

def intake(raw,dest):
    dest.mkdir()
    with zipfile.ZipFile(raw) as z:
        items=z.infolist();names={i.filename for i in items}
        check(ROLES<=names<=ROLES|{CARD['optional_control'],'settings.txt'} and len(names)==len(items),'expected named originals at the ZIP root')
        check(all(i.file_size<=16*1024*1024 and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG) for i in items),'invalid ZIP member')
        check(z.testzip() is None,'ZIP CRC failure')
        for n in sorted(names):
            p=dest/n;p.write_bytes(z.read(n))
            if n.endswith('.png'):image(p)   # strict PNG signature, chunks/CRC, alpha, dimensions, full decode
    return {n:sha(dest/n) for n in sorted(names)}

def setup(assets,src,deviation):
    check(not deviation,'declared setup departure: '+str(deviation))
    for a,b in CARD['repeats']:
        check(np.array_equal(rgb(src/(a+'.png')),rgb(src/(b+'.png'))),'repeat/background mismatch: '+a)
    return fit(assets,src,DIRS)

def one_target(geo,bg,target_png,eligible,dest):
    # No path to a paired observation, repeat, calibration frame, placements or prior incumbent.
    tic=time.perf_counter();dest.mkdir(parents=True)
    obs=rgb(target_png);fac=geo.compile(bg,obs);compiled=time.perf_counter()-tic
    results={};traces={}
    for tag,initial in calls():
        r,tr=search(fac,domains=initial,limit=CARD['search_nodes_per_call'],seconds=CARD['search_seconds_per_call'])
        check(all(d&(1<<s) for d,s in zip(initial,r['witness'])),'witness escaped its declared domain')
        results[tag]=r;traces[tag]=tr
    diagnostics(dest,geo,results['all'],bg,obs,eligible)
    write(dest/'results.json',results);write(dest/'traces.json',traces)
    write(dest/'timing.json',{'target_sha256':sha(target_png),'factors_seconds':compiled,
        'target_wall_seconds':time.perf_counter()-tic,'groups':len(fac.groups),'max_owners':max(map(len,geo.rays.values()))})

def run(assets,raw,out,manifest,deviation=None):
    tic=time.perf_counter();identity=freeze()
    check(outside(manifest,out) and not manifest.exists() and not out.exists(),'new blind tree and external manifest required')
    out.mkdir(parents=True);src=out/'originals'
    try:
        inputs=intake(raw,src);cal=setup(assets,src,deviation)
    except (ValueError,OSError,KeyError,zipfile.BadZipFile) as e:
        write(out/'setup.json',{'status':'INVALID SETUP','reason':str(e),'freeze':identity,'archive':sha(raw) if raw.is_file() else None})
        raise
    write(out/'setup.json',dict(status='VALID',freeze=identity,original_zip_sha256=sha(raw),inputs=inputs,
                                calibration=cal,setup_seconds=time.perf_counter()-tic))
    bg=rgb(src/'empty_house.png')
    for profile,dirs in CARD['profiles'].items():
        root=out/profile;root.mkdir()
        eligible=mask(profile);gains={d:cal['gains'][d] for d in dirs}
        Image.fromarray(eligible.astype('uint8')*255).save(root/'mask.png');write(root/'gains.json',gains)
        for method in METHODS:
            t=time.perf_counter();geo=production(assets,BOARD,gains,method)
            full=np.ones(eligible.shape,bool);full[geo.crop]=geo.safe
            check(np.array_equal(full,eligible),'atlas differs from frozen mask')
            dest=root/method;dest.mkdir();write(dest/'atlas.json',{'seconds':time.perf_counter()-t})
            for target in TARGETS:one_target(geo,bg,src/(target+'.png'),eligible,dest/target)
            if CARD['optional_control'] in inputs:
                from transfer import predict_control
                predict_control(geo,bg,eligible,dest/'transfer')  # no control observation
    write(out/'run.json',{'freeze':identity,'ledger':geo.names,'native':{n:sha(APPS/k/n) for k,n in
        [('faces','libfaces.so'),('house_scale','libhouse.so')]},'asset_lock_sha256':sha(APPS/'vanilla_face/asset-lock.json'),'asset_release':'26.3','platform':platform.platform(),'python':platform.python_version(),
        'numpy':np.__version__,'threads':{v:os.getenv(v) for v in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},
        'through_predictions_wall_seconds':time.perf_counter()-tic})
    return seal(out,manifest)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('assets','raw','out','seal'):p.add_argument('--'+k,required=True,type=Path)
    p.add_argument('--deviation');a=p.parse_args();print(run(a.assets,a.raw,a.out,a.seal,a.deviation))

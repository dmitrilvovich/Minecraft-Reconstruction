"""Fit four isolated controls and perform paired blind searches. Does not read placements."""
import argparse
import os
import platform
import time
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image
from common import (APPS,BOARD,CARD,DIRS,GATE,HERE,METHODS,NAMES,PROFILES,TARGETS,
                    domains,frozen,mask,outside,require,sha,write)
from faces_run import fit,image
from problem import loss,production
from solve import search


def intake(raw,dest):
    """Take an exact-role ZIP, or a directory of the identical named originals."""
    wanted=set(NAMES); extras={'settings.txt'}
    dest.mkdir()
    if raw.is_dir():
        entries=list(raw.iterdir())
        require(all(p.is_file() and not p.is_symlink() for p in entries),'unexpected directory or link')
        names=[p.name for p in entries]
        def load(n):return (raw/n).read_bytes()
        handle=None
    else:
        handle=zipfile.ZipFile(raw);items=handle.infolist();names=[i.filename for i in items]
        if any(i.file_size>16*1024*1024 for i in items):
            handle.close();raise ValueError('oversized input')
        load=handle.read
    try:
        require(len(names)==len(set(names)) and wanted<=set(names)<=wanted|extras,'expected the 14 named PNGs and optional settings.txt at the root')
        if handle:require(handle.testzip() is None,'ZIP CRC failure')
        for n in sorted(names):
            if raw.is_dir():require((raw/n).stat().st_size<=16*1024*1024,'oversized input')
            (dest/n).write_bytes(load(n))
            if n in wanted:image(dest/n)   # signature, IHDR, CRC, dimensions, actual opaque pixels
    finally:
        if handle:handle.close()
    return {n:sha(dest/n) for n in sorted(names)}


def controls(assets,src,deviation=None):
    require(not deviation,'declared profile departure: '+str(deviation))
    for a,b in CARD['required_pairs']:
        require(np.array_equal(image(src/(a+'.png')),image(src/(b+'.png'))),'drift in '+a+'/'+b)
    return fit(assets,src,DIRS)   # independent channel fits; no target is a calibration input


def diagnostics(path,geo,r,bg,obs,fullmask):
    pred,owner,face=geo.draw(r['witness'],r['variants'],bg)
    require(int(loss(pred[fullmask],obs[fullmask]).sum())==r['best_cost'],'witness rescore')
    crop=geo.crop
    for tag,values in [('owner',owner),('face',face)]:
        ids=np.zeros(fullmask.shape,'uint8');ids[crop]=values+1;ids[~fullmask]=255
        Image.fromarray(ids).save(path/(tag+'.png'))
    residual=np.max(abs(obs.astype('int16')-pred),axis=-1).astype('uint8')
    residual[~fullmask]=0
    pred[~fullmask]=0
    Image.fromarray(pred).save(path/'prediction.png')
    Image.fromarray(residual).save(path/'max-channel-error.png')


def run(assets,raw,out,deviation=None):
    start=time.perf_counter();freeze=frozen();require(outside(out,raw),'separate input/output paths')
    out.mkdir(parents=True,exist_ok=False);src=out/'originals'
    try:
        inputs=intake(raw,src);cal=controls(assets,src,deviation)
    except (OSError,ValueError,KeyError,zipfile.BadZipFile) as err:
        write(out/'setup.json',{'status':'INVALID SETUP','reason':str(err),'freeze':freeze})
        raise
    setup={'status':'VALID','freeze':freeze,'inputs':inputs,'original_zip_sha256':sha(raw) if raw.is_file() else None,
           'calibration':cal,'repeats':CARD['required_pairs'],'setup_seconds':time.perf_counter()-start}
    write(out/'setup.json',setup);bg=image(src/'empty_view.png')
    for profile,dirs in PROFILES.items():
        root=out/profile;root.mkdir()
        expected=mask(profile);Image.fromarray(expected.astype('uint8')*255).save(root/'mask.png')
        gains={d:cal['gains'][d] for d in dirs};write(root/'gains.json',gains)
        for mode in METHODS:
            ts=time.perf_counter();geo=production(assets,BOARD,gains,mode);prep=time.perf_counter()-ts
            full=np.ones((480,640),bool);full[geo.crop]=geo.safe
            require(np.array_equal(full,expected),'atlas and preregistered mask differ')
            for target in TARGETS:  # image-specific loss, search and witness; no other target enters
                tic=time.perf_counter();p=root/mode/target;p.mkdir(parents=True)
                obs=image(src/(target+'.png'));f=geo.compile(bg,obs);compiled=time.perf_counter()-tic
                trace={};results={}
                for label,initial in domains():
                    r,tr=search(f,domains=initial,limit=CARD['search_nodes_per_call'],seconds=CARD['search_seconds_per_call'])
                    require(all((1<<s)&d for s,d in zip(r['witness'],initial)),'witness escaped its hypothesis')
                    results[label]=r;trace[label]=tr
                diagnostics(p,geo,results['all'],bg,obs,expected)
                write(p/'results.json',results);write(p/'traces.json',trace)
                write(p/'timing.json',{'atlas_seconds_shared_across_targets':prep,'factor_seconds':compiled,
                                       'target_wall_seconds_after_atlas':time.perf_counter()-tic,
                                       'groups':len(f.groups),'max_ray_owners':max(map(len,geo.rays.values()),default=0)})
    write(out/'run.json',{'freeze':freeze,'ledger':geo.names,'python':platform.python_version(),'numpy':np.__version__,
                           'host':platform.platform(),'thread_env':{v:os.getenv(v) for v in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS']},
                           'native':{n:sha(APPS/d/n) for d,n in [('faces','libfaces.so'),('house_scale','libhouse.so')]},
                           'before_seal_wall_seconds':time.perf_counter()-start})


if __name__=='__main__':
    from seal import write as seal
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('assets','raw','out','seal'):p.add_argument('--'+k,required=True,type=Path)
    p.add_argument('--deviation');a=p.parse_args()
    require(outside(a.seal,a.out) and outside(a.seal,a.raw) and not a.seal.exists(),'use a new external seal file')
    run(a.assets,a.raw,a.out,a.deviation)
    print(seal(a.out,a.seal))

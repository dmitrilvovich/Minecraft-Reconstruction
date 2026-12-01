"""Independent synthetic checks: top UV/filter, shared evidence, exhaustive costs and bounds."""
import argparse
import gzip
import hashlib
import itertools
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image
from common import APPS,BOARD,DIRS,FULL,GATE,HERE,M,METHODS,PROFILES,mask,read,write
from blind import intake,controls
from faces_run import fit,image,calib_board
from faces_audit import independent_fit
from make_masks import masks
from models import catalog
from render import Atlas,Camera,SHAPES,sampled
from screen_oracle import Painter,OFF,cost,FACES
from proof import Scores
from problem import production
from solve import search
from synthetic_gate import LIGHT,plate,CROP


def uv_filter(assets):
    names,recipes=catalog(assets); yy,xx=np.indices((16,16))
    tag=np.stack((17*xx,17*yy,255*((xx+3*yy)%2)),-1).astype('uint8')
    # Analytic landmarks read right and down on the top of the isolated block.
    cam=Camera(calib_board('up'));u=np.array([1,6,12]);v=np.array([3,9,14])
    at=np.zeros((256,256),bool);at[88+5*v+2,88+5*u+2]=True;gold=0
    for j,(shape,rs) in enumerate(recipes[names.index('stone')]):
        half=j>=2;mirror=bool(j%2)^half
        for method in METHODS:
            got=sampled(cam,np.array([0,81,0]),shape,4,(*rs[4][:2],tag),at,method)
            expect=tag[15-v if half else v,15-u if mirror else u]
            assert np.allclose(got,expect,atol=1e-8,rtol=0);gold+=len(u)
    # Compare two completely different integrations BEFORE exposure or quantization.
    cfg=dict(BOARD,cells=[[0,83,0]]);p=Painter(assets,cfg);cam=Camera(cfg)
    checks={};sensitivity=0
    for (c,k,f),(y,x,uv,weights,area) in p.data.items():
        use=(p.edge[y,x]==0)&(p.ge[c,k][0][y,x]==f)
        if not use.any():continue
        take=np.zeros((256,256),bool);take[y[use],x[use]]=True
        a,rect,_=recipes[1+k][0][1][f]
        tested=sampled(cam,np.array(cfg['cells'][c]),SHAPES[k],f,(a,rect,tag),take,'footprint')
        expected=(weights@tag.reshape(256,3))[use]/area[use,None]
        err=float(abs(tested-expected).max());assert err<1e-6
        n=int(((area[use]>1e-8)&(area[use]<1-1e-8)).sum())
        point=sampled(cam,np.array(cfg['cells'][c]),SHAPES[k],f,(a,rect,tag),take,'nearest')
        if f==4:sensitivity+=int((abs(tested-point)>1).any(1).sum())
        checks[str(k)+'/'+FACES[f]]={'samples':len(tested),'raw_max_abs_error':err,'partial_footprints':n}
    assert gold==24 and sensitivity>0 and all(checks[str(k)+'/up']['partial_footprints'] for k in range(3))
    return {'analytic_top_markers':gold,'raw_screen_area_tests':checks,'top_marker_footprints_differing_from_nearest':sensitivity}


def all_layers(assets,gains):
    old=mask('three')[CROP];four=mask('four')[CROP]
    out={};mats=masks(BOARD)
    assert all(np.array_equal(mats[n],mask(n)) for n in PROFILES)
    for method in METHODS:
        front=0;old_layer_pixels=0;zerr=0.;overlap=np.zeros((256,256),'uint8')
        for cell in BOARD['cells']:
            cfg=dict(BOARD,cells=[cell]);p=Painter(assets,cfg)
            new=Atlas(assets,cfg,gains,method);base=Atlas(assets,cfg,{d:gains[d] for d in PROFILES['three']},method)
            p.layers({d:gains[d] for d in PROFILES['three']},method);assert np.array_equal(p.mask,base.safe)
            p.layers(gains,method);assert np.array_equal(p.mask,new.safe)
            assert np.array_equal(base.pic[0,:,old,:],new.pic[0,:,old,:])
            for i,k in enumerate(SHAPES):
                z,_,f=new.geo[0][k];ff,zz=p.ge[0,i];use=four&(f>=0)
                assert np.array_equal(f[four],ff[four])
                assert np.allclose(z[use],zz[use],rtol=1e-10,atol=1e-10)
                if use.any():zerr=max(zerr,float(abs(z[use]-zz[use]).max()))
                if i==0:overlap+=use
            for i in range(1,16):
                s=np.searchsorted(OFF,i,side='right')-1
                use=(p.ge[0,(s-1)%3][0]>=0)&four
                assert np.array_equal(new.pic[0,i,use],p.rgb[0,i,use])
                front+=int(use.sum());old_layer_pixels+=int((use&old).sum())
        out[method]=dict(compared_foreground_layer_pixels=front,shared_foreground_layer_pixels=old_layer_pixels,
                         layer_rgb_mismatches=0,shared_rgb_mismatches=0,max_depth_error=zerr,
                         multi_owner_rays=int((overlap>1).sum()),max_owners=int(overlap.max()))
    return out


def exhaustive(assets,gains,output):
    # Every state at every site on this four-site board, not a domain restriction
    # imposed on the 19-site main experiment. Geometry/material scoring independent of C++.
    cfg=dict(BOARD,cells=[[0,81,0],[0,82,0],[0,81,-1],[0,83,0]])
    bg=plate(9);p=Painter(assets,cfg);p.layers(LIGHT,'footprint')
    targets={}
    for k,w in [('a',(0,0,7,4)),('b',(10,10,7,4))]:
        im=bg.copy();im[CROP]=p.draw(w,bg[CROP],variants=[0,0,3,0])[0];targets[k]=im
    rows=np.array(list(itertools.product(range(13),repeat=4)),'int32')
    out={};rng=np.random.default_rng(263)
    boxes=[[8191]*4]+[[int(x) for x in rng.integers(1,8192,4)] for i in range(7)]
    for profile,dirs in PROFILES.items():
        gg={d:gains[d] for d in dirs}
        for method in METHODS:
            geo=production(assets,cfg,gg,method);p.layers(gg,method)
            safe=p.mask.copy()
            active=safe&np.logical_or.reduce([a[0]>=0 for a in p.ge.values()])
            # Rays outside active cannot be owned in any world; charge their exact loss as a constant.
            for target,obs in targets.items():
                p.mask=active
                om=np.ones((480,640),bool);om[CROP]=safe&~active
                base=int(cost(bg[om],obs[om]).sum())
                ref=Scores(p,bg[CROP],obs[CROP],base);f=geo.compile(bg,obs)
                true=np.fromiter((ref.exact(tuple(row)) for row in rows),dtype='int64',count=len(rows))
                native=f.complete_scores(rows);assert np.array_equal(true,native)
                best=int(true.min());optimal=rows[true==best]
                r,tr=search(f);assert r['status']=='CERTIFIED' and r['best_cost']==best
                inside=np.zeros(len(rows),bool)
                for box in r['boxes']:
                    take=np.all((np.array(box)&(1<<rows))!=0,axis=1)
                    assert not (inside&take).any();inside|=take
                assert np.array_equal(inside,true==best)
                conds=0
                for box in boxes:
                    lo,hi,cv,_=f.bounds(box);sel=np.all((np.array(box)&(1<<rows))!=0,axis=1)
                    assert lo<=int(true[sel].min()) and hi>=int(true[sel].max())
                    for c,m in enumerate(box):
                        for state in range(13):
                            if m&(1<<state):
                                assert int(cv[c,state])<=int(true[sel&(rows[:,c]==state)].min());conds+=1
                arr=true.astype('<i8')
                (output/('-'.join((profile,method,target))+'.i64.gz')).write_bytes(gzip.compress(arr.tobytes(),mtime=0))
                out['/'.join((profile,method,target))]={'assignments':len(rows),'optimum':best,
                    'next_distinct_score':int(true[true>best].min()) if (true>best).any() else None,
                    'optimal_state_scenes':optimal.tolist() if len(optimal)<=200 else None,
                    'exact_boxes':r['boxes'],'count':len(optimal),'bounds_boxes':len(boxes),'conditional_bounds':conds,
                    'ordered_scores_sha256':hashlib.sha256(arr.tobytes()).hexdigest()}
                ref.clear();p.mask=safe
    return out


def capture_checks(assets,raw):
    import shutil
    import zipfile
    from common import NAMES as roles
    with tempfile.TemporaryDirectory() as td:
        dest=Path(td);bad=dest/'bad';shutil.copytree(raw,bad)
        original=image(bad/'oak_up.png')
        for mode in ('silhouette','fit'):
            v=original.copy()
            if mode=='silhouette':v[10,10]=0
            else:v[202:278:2,282:358]=255
            Image.fromarray(v).save(bad/'oak_up.png')
            try:controls(assets,bad)
            except ValueError as e:assert ('silhouette' if mode=='silhouette' else 'unsupported calibration') in str(e)
            else:raise AssertionError(mode+' accepted')
        (bad/'oak_up.png').unlink()
        try:intake(bad,dest/'bad-out')
        except ValueError:pass
        else:raise AssertionError('missing up was accepted')
        with zipfile.ZipFile(dest/'inputs.zip','w') as zp:
            for n in roles:zp.write(raw/n,n)
        checked=intake(dest/'inputs.zip',dest/'extract');assert len(checked)==14
        shutil.copyfile(raw/'oak_up.png',bad/'oak_up.png');v=image(bad/'a_repeat.png');v[1,1]=0
        Image.fromarray(v).save(bad/'a_repeat.png')
        try:controls(assets,bad)
        except ValueError as e:assert 'drift' in str(e)
        else:raise AssertionError('unstable target accepted')
    return ['original ZIP round trip','missing top rejected','bad top silhouette rejected','bad top fit rejected','target drift rejected']


def placements():
    from screen_oracle import NAMES
    p={}
    code=read(HERE/'placements.json')
    for name,file in [('a','open.mcfunction'),('b','close.mcfunction')]:
        for line in (HERE/file).read_text().splitlines():
            cols=line.split();xyz=list(map(int,cols[1:-1]));id=NAMES.index(cols[-1].removeprefix('minecraft:'))
            if cols[0]=='fill':
                for ky in itertools.product(*(range(a,b+1) for a,b in zip(xyz[:3],xyz[3:]))):p[ky]=id
            else:assert cols[0]=='setblock';p[tuple(xyz)]=id
        assert [p.get(tuple(q),0) for q in BOARD['cells']]==code[name]
        assert all(not v or list(k) in BOARD['cells'] for k,v in p.items())
    return True


def historical(assets,tmp):
    # Prior independent synthetic fixture only. Do not load genuine house or face captures.
    from fixtures import create
    from faces_run import board
    from proof import worlds
    test=tmp/'previous-synthetic';create(assets,test)
    g=fit(assets,test,PROFILES['three'])['gains'];bg=image(test/'empty_oblique.png')
    expected=read(APPS/'faces/evidence/results.json')['oblique_acceptance'];out={}
    for mode in METHODS:
        geo=production(assets,board('oblique'),g,mode)
        for target in ('bricks','overhang'):
            ref=expected[target+'/'+mode];f=geo.compile(bg,image(test/(target+'.png')))
            r,_=search(f);ws=sorted(list(x) for box in r['boxes'] for x in worlds(box))
            assert ws==ref['optimal_scenes'] and r['best_cost']==ref['best']
            out[target+'/'+mode]={'unchanged_optimum':r['best_cost'],'optimal_scenes':ws}
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('raw','assets','out'):p.add_argument('--'+n,type=Path,required=True)
    v=p.parse_args();start=time.perf_counter();v.out.mkdir(parents=True,exist_ok=False)
    assert placements()
    g=fit(v.assets,v.raw,DIRS)['gains'];assert independent_fit(v.assets,v.raw,DIRS)==g
    out={'scope':'synthetic only','uv_filter':uv_filter(v.assets),'layers':all_layers(v.assets,g),
         'exhaustive':exhaustive(v.assets,g,v.out),'historical':historical(v.assets,v.out),
         'controls':capture_checks(v.assets,v.raw),'operator_placements_verified':True}
    out['wall_seconds']=time.perf_counter()-start;write(v.out/'checks.json',out)
    print('Independent layer, orientation, footprint, exhaustive, control and regression checks passed.')

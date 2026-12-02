"""Exhaust a real house-camera sub-board; independently try to falsify certificates and controls."""
import argparse
import copy
import hashlib
import io
import itertools
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from PIL import Image
from trial import APPS,BOARD,CARD,CELLS,DIRS,HERE,M,METHODS,mask,write,rgb
from certificate import IndependentBounds,compare,verify
from independent import EXT,Ref
from make_masks import masks
from outcomes import worlds
from predict import setup
from proof import Scores
from problem import production
from screen_oracle import Painter
from solve import search
from synthetic_gate import plate,CROP,LIGHT

def exhaustive(assets):
    cfg=dict(BOARD,cells=[[0,81,2],[0,82,2],[0,81,1]],labels=['0','1','2'])
    bg=plate(5);p=Painter(assets,cfg).layers(LIGHT,'footprint')
    obs=bg.copy();x=p.draw([0,2,7],bg[CROP],variants=[0,0,3])[0]
    # Incompatible local wishes for stone variants must still pay one coherent cost.
    y=p.draw([0,2,7],bg[CROP],variants=[0,0,0])[0]
    yy,xx=np.indices(x.shape[:2]);sel=(xx//3+yy//4)%2==0;x[sel]=y[sel]
    obs[CROP]=x;obs[0,0,0]+=3
    ws=np.array(list(itertools.product(range(13),repeat=3)),'int32')
    to_masks=lambda b:np.all((np.asarray(b)&(1<<ws))!=0,axis=1)
    cl=CARD['entrance_classes'];dom={'all':(M,M,M),**{a+b:(cl[a],cl[b],M) for a,b in itertools.product(cl,repeat=2)}}
    rng=np.random.default_rng(263150);extras=[tuple(map(int,v)) for v in rng.integers(1,M+1,(8,3))]
    report={}
    for profile,dirs in CARD['profiles'].items():
        gains={d:LIGHT[d] for d in dirs}
        for method in METHODS:
            ref=Ref(assets,cfg,gains,method,bg,obs);cb=IndependentBounds(ref)
            native=production(assets,cfg,gains,method).compile(bg,obs)
            p.layers(gains,method)
            assert np.array_equal(p.mask,ref.safe)
            active=ref.safe&np.logical_or.reduce([q[0]>=0 for q in p.ge.values()]);p.mask=active
            from screen_oracle import cost
            vec=Scores(p,bg[CROP],obs[CROP],base=9+int(cost(bg[CROP][ref.safe&~active],obs[CROP][ref.safe&~active]).sum()))
            costs=np.fromiter((vec.exact(tuple(w)) for w in ws),'int64');vec.clear()
            assert np.array_equal(costs,native.complete_scores(ws))
            bounds=0;classes={};checked_sets={}
            for d in list(dom.values())+extras:
                yes=to_masks(d);base,strong,cond=cb.cached(d);low,high=ref.raw(EXT[list(d)],upper=True)
                assert base==low<=strong<=costs[yes].min()<=costs[yes].max()<=high
                for c,m in enumerate(d):
                    for s in range(13):
                        if m&(1<<s):
                            assert cond[c,s]<=ref.conditional(d,c,s)<=costs[yes&(ws[:,c]==s)].min()
                            bounds+=1
            for tag,d in dom.items():
                r,tr=search(native,d);verify(ref,cb,r,tr,d)
                take=to_masks(d);scores=costs[take];expected=take&(costs==scores.min())
                explicit=np.zeros(len(ws),int)
                for b in r['boxes']:explicit+=to_masks(b)
                assert np.array_equal(explicit,expected) and r['best_cost']==int(scores.min())
                classes[tag]={'min':r['best_cost'],'optimal_worlds':int(expected.sum())};checked_sets[tag]=r
            a,b=checked_sets['all'],checked_sets['XX'];inter=compare(a,b)
            assert int(inter['intersection'])==sum(to_masks(bx)[costs==a['best_cost']].sum() for bx in b['boxes'])
            short,tr=search(native,dom['all'],limit=0,seconds=90)
            verify(ref,cb,short,tr,dom['all'],budget=(0,90));assert short['status']=='UNRESOLVED'
            bad=copy.deepcopy(short);bad['frontier']=[]
            try:verify(ref,cb,bad,tr,dom['all'],budget=(0,90))
            except AssertionError:pass
            else:raise AssertionError('truncated frontier accepted')
            r,tr=search(native,dom['all']);bad=copy.deepcopy(r);bad['optimal_scene_count']=str(int(r['optimal_scene_count'])+1)
            try:verify(ref,cb,bad,tr,dom['all'])
            except AssertionError:pass
            else:raise AssertionError('false count accepted')
            report[profile+'/'+method]=dict(scores=len(ws),classes=classes,conditional_bounds=bounds,zero_budget_checked=True,
                            corrupt_count_and_frontier_rejected=True,score_vector_sha256=hashlib.sha256(costs.astype('<i8').tobytes()).hexdigest())
    return report

def run(assets,raw,out):
    ms=masks(BOARD);assert all(np.array_equal(m,mask(k)) for k,m in ms.items())
    # Compare the old mask to a previously published *synthetic* archive, never a real observation.
    with zipfile.ZipFile(APPS/'house_scale/evidence/certificates.zip') as z:
        for mode in METHODS:
            assert np.array_equal(np.array(Image.open(io.BytesIO(z.read('blind/house/'+mode+'/mask.png'))))>0,ms['three'])
    w=worlds()
    from synthetic import house
    assert w['a']==[house(*p) for p in CELLS] and np.count_nonzero(w['b'])==100
    from predict import intake
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        with zipfile.ZipFile(root/'missing.zip','w') as z:
            for p in raw.glob('*.png'):
                if p.name!='oak_up.png':z.write(p,p.name)
        try:intake(root/'missing.zip',root/'reject')
        except ValueError:pass
        else:raise AssertionError('missing up accepted')
        import shutil
        dist=root/'bad';shutil.copytree(raw,dist)
        for name,msg in [('a_repeat','repeat/background'),('oak_up','silhouette')]:
            q=dist/(name+'.png');im=rgb(q);im[0,0]^=255;Image.fromarray(im).save(q)
            try:setup(assets,dist,None)
            except ValueError as e:assert msg in str(e)
            else:raise AssertionError('accepted bad '+name)
            shutil.copyfile(raw/q.name,q)
    results=exhaustive(assets)
    write(out,dict(scope='synthetic only',exhaustive=results,baseline_identical_both_historical_synthetic_masks=True,
                   correct_98_and_100_block_placements=True,missing_up_repeat_drift_and_bad_silhouette_rejected=True))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('assets','raw','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();run(a.assets,a.raw,a.out)

"""Exhaust independent legal material assignments; adversarial bounds, correlations and variants."""
from pathlib import Path
import argparse,itertools,json,sys,time
import numpy as np
from problem import Factors,MASK,OFF,bits,dump,loss,production
from solve import search
from screen_oracle import Painter
from proof import Scores
from fixtures import LIGHT,plate
def verify_table(r,tr,world,costs):
    # Independent explicit set semantics, no use of native relaxation.
    best=int(costs.min());opt=world[costs==best];claimed=np.zeros(len(world),int)
    for b in r['boxes']:claimed+=contains(world,b)
    assert np.array_equal(claimed,(costs==best).astype(int)) and r['best_cost']==best
    assert int(r['optimal_scene_count'])==len(opt);pending=[list(r['initial_domains'])]
    cut=0
    for n in tr:
        b=pending.pop().copy()
        for cap,ch in n['steps']:
            affected=contains(world,b);changed=b.copy()
            for c,m in ch:assert not (m&~b[c]);changed[c]=m
            discard=affected & ~contains(world,changed)
            assert np.all(costs[discard]>cap);b=changed
        e=n['end'];v=costs[contains(world,b)]
        if e=='empty':assert len(v)==0
        elif e=='prune':assert min(v)>=n['lo']>n['cutoff']>=best;cut+=1
        elif e=='uniform':assert len(v)>0 and np.all(v==n['value'])
        else:
            assert e=='split';c=n['cell'];assert sorted(n['order'])==bits(b[c]);pending.extend(b[:c]+[1<<s]+b[c+1:] for s in reversed(n['order']))
    assert not pending
    return len(opt),cut
def contains(w,b):return ((np.array(b,dtype='int32') & (1<<w))!=0).all(1)
def checks_bounds(f,ds,world,scores):
    lo,hi,q,_=f.bounds(ds);take=contains(world,ds);rr=scores[take];ww=world[take]
    assert lo<=min(rr)<=max(rr)<=hi
    checks=0
    for c,m in enumerate(ds):
        for s in bits(m):assert q[c,s]<=rr[ww[:,c]==s].min();checks+=1
    return checks
def physical(assets):
    cfg={'viewport':[640,480],'vertical_fov':90,'eye':[.5,81.5,8],'yaw':180,'pitch':0,'working_rectangle':[192,112,256,256],'cells':[[0,81,z] for z in range(5)],'labels':list('ABCDE')}
    bg=plate(0);cr=np.s_[112:368,192:448];gains={'south':LIGHT['south']}
    ref=Painter(assets,cfg).layers(gains,'footprint');state=[0,0,0,7,2]
    p,_,_,_,_=ref.draw(state,bg[cr],variants=[0,0,0,0,0]);alt=ref.draw(state,bg[cr],variants=[0,0,0,1,0])[0]
    y,x=np.indices((256,256));flip=(x//4+y//7)%2==0;obs=bg.copy();p[flip]=alt[flip];obs[cr]=p;obs[0,0,0]+=4;outside=16
    g=production(assets,cfg,gains,'footprint');f=g.compile(bg,obs);assert max(map(len,g.rays.values()))==5
    assert np.array_equal(g.safe,ref.mask)
    # Cache metric-depth first owners only by shape; each material assignment is still explicitly scored.
    oracle=Scores(ref,bg[cr],p,base=outside);N=13**5;costs=np.empty(N,'int64')
    lut=[0]+[1+(s-1)%3 for s in range(1,13)];assert len(lut)==13
    for shape in itertools.product(range(4),repeat=5):
        b,per=oracle.owned_costs(shape);axes=[[s for s in range(13) if lut[s]==k] for k in shape]
        worlds=np.array(list(itertools.product(*axes)),dtype='int32');allcost=np.full(len(worlds),b,'int64')
        for c in range(5):allcost+=np.array([0 if x is None else x for x in per[c]])[worlds[:,c]]
        ix=np.ravel_multi_index(worlds.T,(13,)*5);costs[ix]=allcost
    oracle.clear();world=np.indices((13,)*5,dtype='int32').reshape(5,-1).T
    assert np.array_equal(f.complete_scores(world),costs)
    r,tr=search(f);k,pr=verify_table(r,tr,world,costs)
    rng=np.random.default_rng(8327);bc=checks_bounds(f,[MASK]*5,world,costs)
    for i in range(24):
        ds=[sum(1<<int(s) for s in rng.choice(13,5,replace=False)) for c in range(5)]
        bc+=checks_bounds(f,ds,world,costs)
    samples=rng.choice(N,120,replace=False)
    for i in samples:assert f.exact(world[i].tolist())[0]==int(costs[i])
    verify=ref.draw(r['witness'],bg[cr],observed=p)[0];assert int(loss(verify[ref.mask],p[ref.mask]).sum())+outside==r['best_cost']>0
    return dict(explicit_worlds=N,all_native_scores_match_independent_table=True,nonzero_exterior_cost=outside,max_owners=5,nonzero_coherent_optimum=r['best_cost'],optimal_scenes=k,optimal_boxes=len(r['boxes']),nodes=r['nodes'],prunes=pr,
                conditional_bounds_checked=bc,additional_exact_scores_checked=len(samples),root_bounds=[r['root_lower'],r['root_search_upper']])
def toy():
    rng=np.random.default_rng(61982);cut=branches=boundchecks=worlds_count=0
    for it in range(8):
        n=6;ds=[(1<<0)|(1<<1)|(1<<7)]*n;groups=[]
        for i in range(8):
            seq=list(map(int,rng.choice(n,rng.integers(2,n+1),replace=False)));edges=[]
            for c in seq:
                m=int(rng.choice([2,128,130]));edges.append((c,m,rng.integers(0,14,size=16).tolist()))
            groups.append((int(rng.integers(1,15)),edges))
        f=Factors(n,3,groups);w=np.array(list(itertools.product(*map(bits,ds))),'int32');cs=[]
        for ss in w:
            b=3;sums=np.zeros((n,16),'int64')
            for plate,e in groups:
                for c,m,z in e:
                    if m>>ss[c]&1:sums[c]+=z;break
                else:b+=plate
            cs.append(b+sum(sums[c,OFF[s]:OFF[s+1]].min() for c,s in enumerate(ss)))
        cs=np.array(cs);r,tr=search(f,ds);_,pr=verify_table(r,tr,w,cs)
        assert all(f.exact(s.tolist())[0]==v for s,v in zip(w,cs))
        worlds_count+=len(w);cut+=pr;branches+=sum(v['end']=='split' for v in tr);boundchecks+=checks_bounds(f,ds,w,cs)
        # More restricted partial domains and multiple owners; no proof may overstate its bound.
        for j in range(10):
            small=[int(rng.choice([1,2,128,3,129,130,131])) for _ in ds];boundchecks+=checks_bounds(f,small,w,cs)
    assert cut>0 and branches>0
    # Zero if any of six cells is oak. Marginally air is supported in every cell;
    # the all-air combination is NOT. Coherent variants do not inflate the state count.
    ds=[3]*6;f=Factors(6,0,[(9,[(i,2,[0]*16) for i in range(6)])]);w=np.array(list(itertools.product([0,1],repeat=6)),'int32')
    cs=np.where(w.any(1),0,9);r,tr=search(f,ds);verify_table(r,tr,w,cs)
    assert len(r['boxes'])>1 and r['supported_masks']==ds and r['optimal_scene_count']=='63'
    short,_=search(f,ds,limit=0);assert short['status']=='UNRESOLVED' and short['optimal_scene_count'] is None and short['supported_masks'] is None and short['open_boxes']
    # Same stone cell, two regions favor incompatible variants; per-ray minima would give 0.
    va=[0]*16;vb=va.copy();va[7:11]=[0,100,100,100];vb[7:11]=[100,0,100,100]
    ff=Factors(1,0,[(999,[(0,128,va)]),(999,[(0,128,vb)])]);v,_=search(ff,[128]);assert v['best_cost']==100 and v['optimal_scene_count']=='1'
    large,_=search(Factors(150,0,[]))
    assert large['optimal_scene_count']==str(13**150) and len(large['boxes'])==1
    return dict(empty_evidence_150_free_cells=True,random_explicit_worlds=worlds_count,random_complete_scores_matched=worlds_count,random_strict_node_prunes=cut,random_splits=branches,
                conditional_bounds_checked=boundchecks,correlated_tie_optima=63,correlated_tie_boxes=len(r['boxes']),inconsistent_stone_coherent_cost=100,zero_budget_status=short['status'])
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--assets',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);v=ap.parse_args()
    st=time.perf_counter();r={'algebra':toy(),'physical':physical(v.assets),'seconds':time.perf_counter()-st};dump(v.out,r);print(json.dumps(r))

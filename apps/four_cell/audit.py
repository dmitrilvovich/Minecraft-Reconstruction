"""Post-solve oracle and proof checker. Never calls the production search, bounds or projector."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from PIL import Image
from reference4 import Atlas, NAMES, Painter, estimate_gain, exhaustive, read_crop, pixel_loss

def read(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ids(mask):return [s for s in range(13) if mask&(1<<s)]
def subset(table,d):return table[np.ix_(*(ids(mask) for mask in d))]
def insist(cond,why):
    if not cond:raise ValueError(why)

def validate_trace(trace,r,table):
    """Replay domain splits and the live incumbent in order; no production bound reimplementation."""
    seed=r['seed_id'];upper=int(table.flat[seed])
    insist(all((mask>>int(s))&1 for s,mask in zip(np.unravel_index(seed,table.shape),r['domain_masks'])),'seed outside legal domains')
    insist(upper==r['seed_cost2'],'initial witness cost')
    seq=iter(trace);counts=Counter();worlds=Counter();slack=[]
    def visit(expected,row):
        nonlocal upper
        d=row[:4];lb,u,act,arg=row[4:]
        insist(d==expected and u==upper,'domain partition or incumbent chronology')
        scores=subset(table,d);true_min=int(scores.min());slack.append(true_min-lb)
        insist(0<=lb<=true_min,'inadmissible lower bound')
        counts[act]+=1
        if act=='p':
            insist(lb>u and true_min>u,'pruned equality or achievable incumbent')
            worlds['pruned']+=scores.size;return
        insist(lb<=u,'invalid retained node')
        if act in ('u','l'):
            insist((scores.size==1)==(act=='l'),'mislabelled closure')
            insist(true_min==int(scores.max())==arg,'uncertified uniform subtree or incorrect leaf')
            worlds['closed']+=scores.size;upper=min(upper,arg);return
        insist(act=='b' and arg in range(4) and len(ids(d[arg]))>1,'invalid branch')
        choices={1<<s for s in ids(d[arg])}
        while choices:
            child=next(seq);m=child[arg];insist(m in choices,'branch overlap or missing choice')
            choices.remove(m);exp=d.copy();exp[arg]=m;visit(exp,child)
    root=r['domain_masks'];visit(root,next(seq))
    insist(next(seq,None) is None,'unreachable trace records')
    ctr=r['counters']
    insist(upper==r['best_cost2'] and len(trace)==ctr['nodes'],'incomplete proof')
    insist(counts['p']==ctr['pruned_branches'] and counts['u']==ctr['uniform_boxes'] and
           worlds['pruned']==ctr['pruned_worlds'] and worlds['closed']==ctr['closed_worlds'] and
           sum(worlds.values())==subset(table,root).size,'coverage/counters disagree')
    return dict(bounds_checked=len(trace),prunes_checked=counts['p'],uniform_boxes_checked=counts['u'],
                worlds_covered=sum(worlds.values()),min_slack_cost2=min(slack),max_slack_cost2=max(slack),
                root_lower_cost2=trace[0][4])

def verify(result,table,painter,bg,obs,w,with_trace=True):
    r=read(result/'result.json')
    mask=r['domain_masks'];allowed=np.zeros((13,)*4,bool);allowed[np.ix_(*(ids(m) for m in mask))]=True
    v=int(table[allowed].min());wins=np.flatnonzero(allowed.ravel()&(table.ravel()==v)).tolist()
    insist(r['state_ledger']==NAMES and r['best_cost2']==r['lower_cost2']==r['upper_cost2']==v,'objective or ledger')
    insist(r['optimal_scene_ids']==wins and r['optimum_count']==len(wins),'wrong complete optimal set')
    alternatives=np.array(np.unravel_index(wins,table.shape))
    for c in range(4):
        states=[NAMES[int(s)] for s in np.unique(alternatives[c])]
        insist(r['optimal_states'][chr(65+c)]==states,'wrong optimal marginal')
    wit=r['witness'];scene=np.unravel_index(wit['id'],table.shape)
    insist(wit['id'] in wins and wit['states']==[NAMES[s] for s in scene],'invalid witness')
    pic,owner=painter.draw(bg,scene,wit['variants'])
    def arr(name):return np.array(Image.open(result/(name+'.png')))
    insist(pixel_loss(pic,obs,w).sum()==v and np.array_equal(pic,arr('prediction')),'witness pixels/cost')
    insist(np.array_equal(np.choose(owner,[0,3,7,13,13]),arr('depth')),'depth')
    palette=np.array([[32,43,61],[240,148,55],[55,166,196],[169,135,216],[98,182,115]],np.uint8)
    insist(np.array_equal(palette[owner],arr('ownership')),'ownership')
    err=np.abs(pic.astype(int)-obs)
    insist(np.array_equal(obs,arr('observed')) and np.array_equal(np.minimum(255,6*err),arr('residual')),'observations/residual')
    for i,name in enumerate(('background','A','B','C','D')):
        m=owner==i;mass=int(w[m].sum());cov=r['witness_coverage'][name]
        insist(cov==dict(pixels=int(m.sum()),scored_pixels=int(np.count_nonzero(w[m])),weight_sum=mass,
            mae=float((w[m,None]*err[m]).sum()/(3*mass)) if mass else None),'coverage or error')
    proof=validate_trace(read(result/'trace.json'),r,table) if with_trace else {}
    return dict(reference_worlds=table.size,domain_worlds=int(allowed.sum()),optimal_ids_matched=len(wins),
                exact_cost2=v,all_marginals_match=True,witness_rgb_and_ownership_match=True,
                table_sha256=hashlib.sha256(table.astype('<i8').tobytes()).hexdigest(),**proof)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['assets','empty','oak','image','result','fit']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--weights',type=Path)
    p.add_argument('--board',choices=['layered','hidden'],help='optional real capture truth; use only after freezing BOTH boards')
    a=p.parse_args();r=read(a.result/'result.json');fit=read(a.fit);atlas=Atlas(a.assets)
    for path,key in ((a.empty,'empty'),(a.oak,'oak_at_fit'),(a.image,'target'),(a.fit,'fit')):
        insist(digest(path)==r['inputs'][key],'different original input: '+key)
    bg,cal,obs=map(read_crop,(a.empty,a.oak,a.image));g=estimate_gain(atlas,cal)
    np.testing.assert_allclose(g,fit['gain'],atol=1e-14,rtol=0)
    w=np.array(Image.open(a.weights)) if a.weights else np.ones((96,96),np.uint8)
    insist(hashlib.sha256(w.tobytes()).hexdigest()==r['inputs']['weight_bytes'],'different weights')
    painter=Painter(atlas,g);start=time.perf_counter();t=exhaustive(painter,bg,obs,w)
    elapsed=time.perf_counter()-start
    result=verify(a.result,t,painter,bg,obs,w)
    result['independent_table_seconds']=elapsed
    if a.board:
        insist(r['domain_masks']==[8191]*4 and np.all(w==1),'real protocol requires full domains and unit weights')
        # Target declarations are isolated here; never imported by four.py.
        # The real layered board swaps the middle and left materials of the synthetic example.
        truth=(6,11,1,4) if a.board=='layered' else (4,11,1,4)
        expected=([6],[10,11],[1,2],[4,5]) if a.board=='layered' else ([4],range(13),range(13),range(13))
        flags=np.zeros_like(t,bool);flags[np.ix_(*expected)]=True
        set_ok=np.array_equal(np.flatnonzero(flags),r['optimal_scene_ids'])
        pic,owner=painter.draw(bg,truth)
        diff=np.abs(pic.astype(int)-obs)
        region=[float(diff[owner==i].mean()) if np.any(owner==i) else None for i in range(5)]
        calpic,_=painter.draw(bg,(1,0,0,0));oak_mae=float(np.abs(calpic[10:86,10:86].astype(int)-cal[10:86,10:86]).mean())
        fit_ok=oak_mae<=1 and all(x is None or x<=1 for x in region)
        truth_ok=int(t[truth])==r['best_cost2']
        state_index=np.arange(13)
        gaps={}
        for i,label in enumerate('ABCD'):
            other=[s for s in state_index if s not in expected[i]]
            gaps[label]=int(np.take(t,other,axis=i).min())-r['best_cost2'] if other else None
        result.update(board=a.board,truth_optimal=truth_ok,expected_set_matches=set_ok,truth_region_mae=region,
            gap_to_state_outside_expected_cost2=gaps,
            oak_interior_mae=oak_mae,assessment='PASS' if set_ok and fit_ok and truth_ok else 'PARTIAL' if truth_ok else 'FAIL')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()

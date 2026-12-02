"""Independently verify a full search tree or a bounded search's exact unfinished partition."""
import ctypes as ct
import functools
import itertools
import math
import time

import numpy as np
from trial import HERE,CARD
from independent import EXT,OFF,vals

def volume(box):return math.prod(x.bit_count() for x in box)
def members(boxes,world):return any(all(m&(1<<s) for m,s in zip(b,world,strict=True)) for b in boxes)
def overlap(a,b):
    # Both unions are already disjoint internally; their pairwise intersections are disjoint.
    return sum(volume([x&y for x,y in zip(v,w,strict=True)]) for v in a for w in b)
def compare(left,right):
    if left['status']!='CERTIFIED' or right['status']!='CERTIFIED':return {'status':'UNRESOLVED'}
    a=int(left['optimal_scene_count']);b=int(right['optimal_scene_count'])
    both=overlap(left['boxes'],right['boxes'])
    assert 0<=both<=min(a,b)
    return dict(status='CERTIFIED',left_only=str(a-both),intersection=str(both),right_only=str(b-both),equal=a==b==both)

class IndependentBounds:
    def __init__(self,ref):
        self.ref=ref
        self.lib=ct.CDLL(str(HERE/'checker.so')).conditional_bounds
        self.lib.argtypes=[ct.c_int]*3+[ct.c_void_p]*4+[ct.c_int64]+[ct.c_void_p]*2
        self.lib.restype=ct.c_int64
        self.inputs=[np.ascontiguousarray(a) for a in (ref.I,ref.H,ref.C,ref.P)]
        self.cached=functools.lru_cache(maxsize=128)(self._compute)
    def _compute(self,b):
        r=self.ref;d=np.ascontiguousarray(EXT[list(b)],dtype='int32')
        val=np.empty((r.n,16),'int64')
        base=int(self.lib(r.n,*r.I.shape,*[x.ctypes.data for x in self.inputs],r.constant,d.ctypes.data,val.ctypes.data))
        per=np.minimum.reduceat(val,OFF[:-1],axis=1)
        return base,int(per.min(1).max()),per

def verify(ref,checker,result,trace,initial,*,budget=None):
    t=time.perf_counter();r=result;budget=budget or (CARD['search_nodes_per_call'],CARD['search_seconds_per_call'])
    initial=tuple(initial)
    assert tuple(r['initial_domains'])==initial and int(r['initial_worlds'])==volume(initial)
    assert (r['budget_nodes'],r['budget_seconds'])==budget and r['nodes']<=budget[0]
    w=r['witness'];assert len(w)==ref.n and all(m&(1<<s) for s,m in zip(w,initial))
    upper,vs,*_=ref.draw(w)
    assert (upper,vs)==(r['best_cost'],r['variants'])
    seed=[vals(m)[0] for m in initial];assert seed==list(r['seed_state']) and ref.draw(seed)[0]==r['initial_feasible_cost']
    base,root,_=checker.cached(initial)
    assert root==r['root_lower']<=upper<=r['root_search_upper']<=r['initial_feasible_cost']
    stack=[initial];bestboxes=[];closed=rejected=pruned=removed=rounds=leaves=splits=0
    for node in trace:
        box=stack.pop()
        for cutoff,edits in node['steps']:
            assert cutoff>=upper and edits and len({c for c,_ in edits})==len(edits)
            _,_,q=checker.cached(box);tmp=list(box)
            for c,keep in edits:
                assert 0<=c<ref.n and 0<=keep<=box[c] and keep!=box[c] and not (keep&~box[c])
                drop=vals(box[c]^keep);assert all(int(q[c,s])>cutoff for s in drop)
                removed+=len(drop);tmp[c]=keep
            new=tuple(tmp);rejected+=volume(box)-volume(new);box=new;rounds+=1
        kind=node['end']
        if kind=='empty':
            assert volume(box)==0;pruned+=1;continue
        assert all(box)
        if kind=='split':
            c=node['cell'];order=node['order'];assert 0<=c<ref.n and sorted(order)==vals(box[c]) and len(order)>1
            stack.extend(box[:c]+(1<<s,)+box[c+1:] for s in reversed(order));splits+=1;continue
        if kind=='prune':
            _,lo,_=checker.cached(box)
            assert lo==node['lo']>node['cutoff']>=upper
            rejected+=volume(box);pruned+=1;continue
        assert kind=='uniform'
        # This is a universal *upper* bound, not just a witness or a statewise minimum.
        low,high=ref.raw(EXT[list(box)],upper=True)
        _,strong,_=checker.cached(box)
        assert low<=strong==high==node['value'] and high>=upper
        closed+=volume(box);leaves+=1
        if high==upper:bestboxes.append(list(box))
    assert [list(x) for x in stack]==list(map(list,r['frontier'])) and len(stack)==r['open_boxes']
    pending=sum(map(volume,stack))
    assert closed+rejected+pending==volume(initial)
    assert len(trace)==r['nodes'] and (removed,pruned,leaves)==(r['strictly_removed_values'],r['pruned_nodes'],r['uniform_leaves'])
    assert bestboxes==list(map(list,r['boxes']))
    if stack:
        assert r['status']=='UNRESOLVED' and not r['complete_optimum_set'] and r['global_lower']==root
        assert r['supported_masks'] is None and r['optimal_scene_count'] is None
    else:
        assert r['status']=='CERTIFIED' and r['complete_optimum_set'] and r['global_lower']==upper
        assert int(r['optimal_scene_count'])==sum(map(volume,bestboxes)) and members(bestboxes,w)
        marg=[functools.reduce(int.__or__,col) for col in zip(*bestboxes,strict=True)]
        assert marg==r['supported_masks']
    return dict(status=r['status'],root_relaxed=base,root_lower=root,witness_upper=upper,
                visited_nodes=len(trace),strictly_removed_values=removed,strict_node_prunes=pruned,
                splits=splits,uniform_leaves=leaves,reduction_rounds=rounds,closed_worlds=str(closed),
                rejected_worlds=str(rejected),frontier_worlds=str(pending),open_boxes=len(stack),
                checked_worlds=str(volume(initial)),seconds=time.perf_counter()-t)

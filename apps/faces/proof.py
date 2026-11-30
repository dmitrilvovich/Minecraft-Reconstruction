"""Audit native search against projected texels and metric depths from screen_oracle."""
from itertools import product
from math import prod
from functools import lru_cache
import numpy as np
from screen_oracle import NAMES,OFF,cost
if not __debug__:raise RuntimeError('the audit requires Python assertions enabled')
def indices(mask):return [s for s in range(13) if mask>>s&1]
def worlds(box):return product(*map(indices,box))
def volume(box):return prod(m.bit_count() for m in box)

class Scores:
    def __init__(self,p,plate,obs,base=0):
        self.p=p;self.base=base;mask=p.mask;self.n=len(p.cells)
        self.bg=cost(plate[mask],obs[mask])
        self.l=[];self.z=[]
        for c in range(self.n):
            self.l.append(np.stack([cost(rgb[mask],obs[mask]) for rgb in p.rgb[c]]))
            self.z.append(np.stack([np.full(self.bg.shape,np.inf)]+[p.ge[c,k][1][mask] for k in range(3)]))
        # Establish that the native one-rank-per-cell representation is valid
        # against the reference's actual surface depths for ALL legal shape pairs.
        for c in range(self.n):
            for j in range(c):
                full=self.z[c][1]<self.z[j][1]
                for x in self.z[c][1:]:
                    for y in self.z[j][1:]:
                        both=np.isfinite(x)&np.isfinite(y)
                        assert np.all(np.abs(x[both]-y[both])>1e-10)
                        assert np.array_equal(x[both]<y[both],full[both])
        self.ordered=np.argsort([z[1] for z in self.z],axis=0,kind='stable')
        self.kind=[0]+[1+i%3 for i in range(12)]
        self.minv=[[self.l[c][OFF[s]:OFF[s+1]].min(0) for s in range(13)] for c in range(self.n)]
    @lru_cache(maxsize=256)
    def owned_costs(self,shape):
        depths=np.stack([z[k] for z,k in zip(self.z,shape)]);near=depths.min(0)
        owners=np.where(np.isfinite(near),depths.argmin(0),-1)
        constant=self.base+int(self.bg[owners==-1].sum())
        cells=[]
        for c,k in enumerate(shape):
            sums=self.l[c][:,owners==c].sum(1,dtype=np.int64)
            cells.append([int(sums[OFF[s]:OFF[s+1]].min()) if self.kind[s]==k else None for s in range(13)])
        return constant,cells
    def exact(self,scene):
        b,cs=self.owned_costs(tuple(self.kind[s] for s in scene))
        return b+sum(cs[c][s] for c,s in enumerate(scene))
    @lru_cache(maxsize=512)
    def cell_options(self,c,domain):
        possible=indices(domain);n=len(self.bg)
        lowest=np.full(n,2**29,'int32');let_through=np.zeros(n,bool)
        for s in possible:
            hit=np.isfinite(self.z[c][self.kind[s]])
            lowest[hit]=np.minimum(lowest[hit],self.minv[c][s][hit]);let_through|=~hit
        return lowest,let_through
    def relaxed(self,domains):
        # Independently minimize each ray. A cell can reveal the suffix only
        # when at least one allowed shape misses. Do not add per-cell minima.
        cand,skip=zip(*(self.cell_options(c,m) for c,m in enumerate(domains)))
        vals=np.take_along_axis(np.array(cand),self.ordered,axis=0)
        thru=np.take_along_axis(np.array(skip),self.ordered,axis=0)
        cur=self.bg
        for v,m in zip(vals[::-1],thru[::-1]):cur=np.where(m,np.minimum(cur,v),v)
        return self.base+int(cur.sum(dtype=np.int64))
    def clear(self):self.owned_costs.cache_clear();self.cell_options.cache_clear()

def verify(p,bg,ob,r,base=0,exhaustive=True):
    tab=Scores(p,bg,ob,base);ds=r['initial_domains'];space=volume(ds);trace=r['trace']
    costs={v:tab.exact(v) for v in worlds(ds)} if exhaustive else None
    winning=set();seen_nodes=prunes=closed=pruned_worlds=0
    incumbent=tab.exact(tuple(indices(x)[0] for x in ds));assert incumbent==r['seed_cost2']
    def walk(box):
        nonlocal seen_nodes,prunes,closed,pruned_worlds,incumbent,winning
        b,lb,ub,action,detail=trace[seen_nodes];seen_nodes+=1
        assert b==box and ub==incumbent
        independent_lower=tab.relaxed(b)
        assert lb<=independent_lower,(lb,independent_lower)
        if costs is not None:
            assert independent_lower<=min(v for a,v in costs.items() if all(m>>s&1 for m,s in zip(b,a)))
        if action=='p':
            assert lb>incumbent;prunes+=1;pruned_worlds+=volume(b);return
        assert lb<=incumbent
        if action=='b':
            c=detail;remaining=b[c];assert remaining.bit_count()>1
            for _ in range(remaining.bit_count()):
                child=trace[seen_nodes][0];m=child[c];assert m.bit_count()==1 and m&remaining
                want=b.copy();want[c]=m;walk(want);remaining^=m
            assert not remaining;return
        assert action in ('l','u') and (action=='l')==(volume(b)==1)
        assert volume(b)<30000,'closure too large for this direct audit'
        members=set(worlds(b))
        assert all(tab.exact(a)==detail for a in members);closed+=len(members)
        if detail<incumbent:winning=set();incumbent=detail
        if detail==incumbent:winning.update(members)
    walk(ds)
    expanded=[a for b in r['optimal_boxes'] for a in worlds(b)]
    assert (seen_nodes,prunes)==(len(trace),r['counters']['pruned_branches'])
    assert r['counters']['nodes']==seen_nodes and incumbent==r['best_cost2']
    assert closed+pruned_worlds==space==r['worlds'] and closed==r['counters']['terminal_worlds']
    assert set(expanded)==winning and len(expanded)==len(winning)==r['optimal_count']
    gap=None
    if costs is not None:
        assert winning=={s for s,v in costs.items() if v==min(costs.values())}
        more=[v-incumbent for v in costs.values() if v>incumbent];gap=min(more) if more else None
    tab.clear()
    return dict(worlds=space,explicit_costs=len(costs) if costs is not None else 0,
                audited_bounds=seen_nodes,strict_prunes=prunes,closed_worlds=closed,
                best=incumbent,optima=len(winning),gap=gap,optimal_scenes=[list(x) for x in sorted(winning)])

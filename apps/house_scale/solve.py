"""Blind inference from a finite grid, a plate, measured/synthetic gains and one image."""
import argparse,json,time,resource
from pathlib import Path
import numpy as np
from PIL import Image
from problem import MASK,production,bits,volume,dump,h
if not __debug__:raise RuntimeError("search requires Python assertions enabled")
J=lambda p:json.loads(Path(p).read_text())
def search(f,domains=None,limit=30000,seconds=90):
    start=time.perf_counter();T=lambda:time.perf_counter()-start
    ds=tuple([MASK]*f.n if domains is None else domains)
    if len(ds)!=f.n or any(not 0<m<=MASK for m in ds) or seconds<0 or limit<0:raise ValueError('invalid domains/budget')
    trace=[];winners=[];nodes=prunes=reductions=bounds=0
    eligible=np.array([1<<s for s in range(13)],'int32')
    seed=tuple(bits(m)[0] for m in ds);ub,var=f.exact(seed);seed_value=ub;exact_calls=1;best=seed;first=T();firstbest=first
    def score(s):
        nonlocal ub,var,best,firstbest,exact_calls
        s=tuple(map(int,s));v,vs=f.exact(s);exact_calls+=1
        if v<ub:ub,var,best,firstbest=v,vs,s,T()
        return v
    def evalb(box):
        nonlocal bounds
        bounds+=1;return f.bounds(box)
    def tighten(q,box,cap):
        vals=((q<=cap)*eligible).sum(axis=1)
        return tuple(int(a)&b for a,b in zip(vals,box))
    base,_,_,_=evalb(ds)
    # Try to attain the root bound. Failed speculative filtering never enters the proof.
    trial=ds
    for _ in range(f.n+1):
        _,_,q,_=evalb(trial);score(q.argmin(1));new=tighten(q,trial,base)
        if 0 in new or trial==new or ub==base or T()>=seconds:break
        trial=new
    # General upper-bound heuristic also serves nonzero objectives. No truth or shape prior.
    if ub>base:
        s=list(best)
        for _ in range(3):
            prev=ub
            for c,m in enumerate(ds):
                if T()>=seconds:break
                start_s=s[c]
                for v in bits(m):
                    if v==start_s:continue
                    s[c]=v;score(s)
                s[c]=best[c]
            if ub==prev or T()>=seconds:break
    # Store only optimal uniform boxes after traversal. Unvisited boxes stay explicit.
    root_upper=ub;stack=[ds];certified_at=None
    while stack:
        if nodes>=limit or T()>=seconds:break
        box=stack.pop();rec={'steps':[]};trace.append(rec);nodes+=1
        while True:
            lo,hi,q,impact=evalb(box)
            if lo>ub:rec.update(end='prune',lo=lo,cutoff=ub);prunes+=1;break
            if hi==lo:
                s=tuple(bits(m)[0] for m in box);assert score(s)==lo
                winners.append((lo,box));rec.update(end='uniform',value=lo);break
            new=tighten(q,box,ub)
            if new!=box:
                ch=[[i,b] for i,b in enumerate(new) if b!=box[i]]
                rec['steps'].append([ub,ch]);reductions+=sum(box[i].bit_count()-b.bit_count() for i,b in ch)
                if 0 in new:rec.update(end='empty');prunes+=1;break
                box=new;continue
            # A feasible point here can improve the incumbent, never eliminate a tie.
            old=ub;score(q.argmin(1))
            if ub<old:continue
            c=max((i for i,m in enumerate(box) if m.bit_count()>1),key=lambda i:(int(impact[i]),-i))
            opts=sorted(bits(box[c]),key=lambda s:(int(q[c,s]),s))
            rec.update(end='split',cell=c,order=opts);stack.extend(box[:c]+(1<<s,)+box[c+1:] for s in reversed(opts));break
    if not stack:certified_at=T()
    bestboxes=[b for v,b in winners if v==ub];support=[0]*f.n
    for b in bestboxes:
        for i,m in enumerate(b):support[i]|=m
    return {'status':'CERTIFIED' if not stack else 'UNRESOLVED','seed_state':seed,'seed_seconds':first,'initial_feasible_cost':seed_value,
        'root_lower':base,'root_search_upper':root_upper,'best_cost':ub,'global_lower':ub if not stack else base,
        'witness':best,'variants':var,'complete_optimum_set':not stack,'boxes':bestboxes,'supported_masks':support if not stack else None,
        'optimal_scene_count':str(sum(volume(b) for b in bestboxes)) if not stack else None,'initial_worlds':str(volume(ds)),'initial_domains':ds,
        'open_boxes':len(stack),'frontier':stack if stack else [],'nodes':nodes,'bound_calls':bounds,'strictly_removed_values':reductions,'pruned_nodes':prunes,'uniform_leaves':len(winners),'exact_evaluations':exact_calls,
        'first_best_seconds':firstbest,'certified_seconds':certified_at,'search_seconds':T(),'budget_nodes':limit,'budget_seconds':seconds},trace
def run(assets,inp,out,mode,node_limit,seconds):
    t=time.perf_counter();out.mkdir(parents=True,exist_ok=False);cfg=J(inp/'board.json');g=J(inp/'gains.json')
    bg=np.array(Image.open(inp/'empty.png').convert('RGB'));obs=np.array(Image.open(inp/'target.png').convert('RGB'))
    if bg.shape!=(480,640,3) or obs.shape!=bg.shape:raise ValueError('viewport')
    geo=production(assets,cfg,g,mode);f=geo.compile(bg,obs);prep=time.perf_counter()-t
    ans,trace=search(f,limit=node_limit,seconds=seconds);draw,own,faces=geo.draw(ans['witness'],ans['variants'],bg)
    mask=np.ones(bg.shape[:2],bool);mask[geo.crop]=geo.safe
    from problem import loss
    assert int(loss(draw[mask],obs[mask]).sum())==ans['best_cost']
    diag=draw.copy();yy,xx=np.indices(mask.shape);diag[~mask]=np.where(((xx+yy)//4%2)[~mask,None],82,112)
    for k,x in [('witness',diag),('mask',mask.astype('uint8')*255),('owners',own.astype('int16')+1)]:Image.fromarray(x.astype('uint16') if k=='owners' else x).save(out/(k+'.png'))
    ans.update(preparation_seconds=prep,end_to_end_seconds=time.perf_counter()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
               ledger=geo.names,method=mode,scored_pixels=int(mask.sum()),active_pixels=len(geo.rays),max_owners=max(map(len,geo.rays.values()),default=0),
               groups=len(f.groups),scored_rays_above_four=sum(len(v)>4 for v in geo.rays.values()),input_hashes={p.name:h(p) for p in sorted(inp.glob('*'))})
    dump(out/'trace.json',trace);ans['end_to_end_seconds']=time.perf_counter()-t;dump(out/'result.json',ans)
    print(json.dumps({k:ans[k] for k in ('status','root_lower','best_cost','nodes','optimal_scene_count','open_boxes','search_seconds','preparation_seconds','max_owners')}),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for k in ('assets','input','out'):a.add_argument('--'+k,type=Path,required=True)
    a.add_argument('--method',choices=['footprint','nearest'],default='footprint');a.add_argument('--nodes',type=int,default=30000);a.add_argument('--seconds',type=float,default=90)
    v=a.parse_args();run(v.assets,v.input,v.out,v.method,v.nodes,v.seconds)

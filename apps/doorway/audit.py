"""Post-seal independent first-hit, exact score and complete-scene-set audit."""
import argparse
from itertools import combinations
from math import prod
from pathlib import Path
import time
import numpy as np
from PIL import Image

from doorway_oracle import ALL,BLOCKED,NAMES,OPEN,RECT,SCRAMBLE,IndependentTables,Painter,Tiles,estimate_gain,channel_cost
from paired import verify
from project import BOARD,read,write

def require(ok,msg):
    if not ok:raise ValueError(msg)
def vol(box):return prod(m.bit_count() for m in box)
def inside(state,boxes):return any(all(m>>s&1 for m,s in zip(b,state)) for b in boxes)
def decode_rgb(path):
    with Image.open(path) as im:return np.array(im.convert("RGB"))

def proof(tab,r,trace,domains):
    best,parts,gap=tab.optima(domains)
    require(r["initial_domains"]==domains and r["state_ledger"]==NAMES,"initial domains/ledger")
    require(r["best_cost2"]==best and r["worlds"]==vol(domains),"optimal cost/domain volume")
    boxes=r["optimal_boxes"];count=prod(len(opts) for _,opts in parts)
    require(sum(map(vol,boxes))==r["optimal_count"]==count,"optimal count")
    for b in boxes:
        require(len(b)==len(domains) and all(0<m and m&~d==0 for m,d in zip(b,domains)),"box validity")
        require(tab.extrema(b)==(best,best),"non-optimal member of a winning box")
    for a,b in combinations(boxes,2):require(any(not x&y for x,y in zip(a,b)),"overlapping winners")
    for cs,opts in parts:
        for k,c in enumerate(cs):
            want=sorted({v[k] for v in opts})
            require([NAMES[i] for i in want]==r["optimal_states"][r["cells"][c][0]],"marginal disagreement")
    current=r["seed_cost2"]
    seed=[m&-m for m in domains];require(tab.extrema(seed)==(current,current),"invalid seed")
    at=prunes=closed=0
    def replay(expected):
        nonlocal at,prunes,closed,current
        require(at<len(trace),"short trace")
        box,lb,upper,act,detail=trace[at];at+=1
        require(box==expected and upper==current,"trace domain or incumbent")
        lo,hi=tab.extrema(box);require(0<=lb<=lo,"inadmissible bound")
        if act=="p":
            require(lb>upper,"equality or unproven prune");prunes+=1;return
        require(lb<=upper,"inconsistent non-prune")
        if act in ("l","u"):
            require(lo==hi==detail and ((vol(box)==1)==(act=="l")),"invalid constant-cost closure")
            closed+=vol(box);current=min(current,detail);return
        c=detail;require(act=="b" and 0<=c<len(box) and box[c].bit_count()>1,"invalid branch")
        seen=0
        for _ in range(box[c].bit_count()):
            require(at<len(trace),"missing branch")
            child=trace[at][0];m=child[c]
            require(m.bit_count()==1 and (m&box[c]) and not(seen&m),"child partition")
            nxt=box.copy();nxt[c]=m;seen|=m;replay(nxt)
        require(seen==box[c],"incomplete child partition")
    replay(domains)
    co=r["counters"]
    require(at==len(trace)==co["nodes"] and prunes==co["pruned_branches"] and current==best and
            closed==co["terminal_worlds"] and closed+co["pruned_worlds"]==vol(domains),"incomplete proof")
    local=sum(t.size for _,t in tab.tables)
    return dict(cost2=best,winners=count,gap_to_nonoptimum_cost2=gap,worlds_certified=vol(domains),
                bounds_audited=at,prunes_audited=prunes,local_assignments_enumerated=local,
                component_optimal_relations=[dict(cell_indices=cs,optimal_tuples=opts) for cs,opts in parts])

def witness_pixels(p,states,plate,obs):
    rgb,own=p.draw(states,plate)
    for c,s in enumerate(states):
        m=p.safe&(own==c+1)
        if not m.any():continue
        opts=p.pics[c,s];v=min(range(len(opts)),key=lambda k:int(channel_cost(opts[k][m],obs[RECT][m]).sum()))
        rgb[RECT][m]=opts[v][m]
    safe=np.ones(plate.shape[:2],bool);safe[RECT]=p.safe
    return rgb,own,safe

def audit(assets,sealed,seal,out):
    verify(sealed,seal);require(not out.resolve().is_relative_to(sealed.resolve()),"keep audit outside seal")
    out.mkdir(parents=True,exist_ok=False);src=sealed/"originals"
    cells=read(BOARD)["cells"];plate=decode_rgb(src/"empty.png");oak=decode_rgb(src/"oak.png")
    g=estimate_gain(Tiles(assets),oak[192:288,272:368])
    require(np.allclose(g,read(sealed/"fit.json")["gain"],rtol=0,atol=1e-12),"independent oak fit")
    oak_tex=Tiles(assets).texture["oak_planks"].repeat(5,0).repeat(5,1)
    oak_pred=np.rint(oak_tex*g).clip(0,255)[2:-2,2:-2]
    oak_mae=np.abs(oak_pred-oak[202:278,282:358]).mean((0,1))
    drift=int((decode_rgb(src/"empty_end.png")!=plate).any(2).sum())
    om=np.zeros(plate.shape[:2],bool);om[200:280,280:360]=True
    oak_shape=int(np.count_nonzero((oak!=plate).any(2)!=om))
    run=read(sealed/"run.json");deviation=run["declared_setup_deviation"]
    outputs=dict(seal=seal,empty_drift_pixels=drift,oak_mae_rgb=oak_mae.tolist(),oak_silhouette_errors=oak_shape,
                 declared_setup_deviation=deviation,methods={})
    for mode in ("nearest","footprint"):
        p=Painter(assets,cells,g,mode);outputs["methods"][mode]={}
        for name in run["targets"]:
            start=time.perf_counter();dest=sealed/mode/name;obs=decode_rgb(src/(name+".png"))
            r=read(dest/"result.json");trace=read(dest/"trace.json")
            require(r["sampler"]==mode and r["cells"]==[[l,pos] for l,pos in zip(read(BOARD)["labels"],cells)],"board metadata")
            t=time.perf_counter();tab=IndependentTables(p,plate,obs);ref_sec=time.perf_counter()-t
            checks=proof(tab,r,trace,[ALL]*len(cells))
            states=r["witness"]["indices"];require(inside(states,r["optimal_boxes"]),"witness outside optimal set")
            pred,own,safe=witness_pixels(p,states,plate,obs)
            # Check the reported variant as well as its coherent minimum (tied variants may differ).
            declared=r["witness"]["variants"];check_pic=pred.copy()
            for c,s in enumerate(states):
                if not s:continue
                require(0<=declared[c]<(4 if NAMES[s]=="stone" else 1),"invalid reported variant")
                m=p.safe&(own==c+1);check_pic[RECT][m]=p.pics[c,s][declared[c]%len(p.pics[c,s])][m]
            a=channel_cost(pred[safe],obs[safe]);b=channel_cost(check_pic[safe],obs[safe])
            require(int(a.sum())==int(b.sum())==r["witness"]["verified_cost2"]==checks["cost2"],"raw witness cost")
            require(np.array_equal(check_pic[safe],decode_rgb(dest/"predicted.png")[safe]),"saved prediction")
            fullown=np.zeros(safe.shape,np.uint8);fullown[RECT]=own;fullown[~safe]=255
            require(np.array_equal(fullown,np.array(Image.open(dest/"owner-index.png"))),"saved owners")
            require(np.array_equal(safe,np.array(Image.open(dest/"score-mask.png"))!=0),"independent face guard")
            z=np.zeros(safe.shape,np.uint8)
            for c,(_,_,worldz) in enumerate(cells):z[fullown==c+1]=3-worldz
            z[~safe]=255;require(np.array_equal(z,np.array(Image.open(dest/"depth.png"))),"saved depths")
            resid=np.abs(check_pic.astype(int)-obs)
            require(np.array_equal(np.minimum(255,6*resid[safe]),decode_rgb(dest/"residual-x6.png")[safe]),"saved residual")
            truth={"open":OPEN,"blocked":BLOCKED,"scramble":SCRAMBLE}[name]
            truth_opt=inside(truth,r["optimal_boxes"])
            expect=2 if name=="open" else 13
            expected_states=[list([s]) for s in truth]
            expected_states[-1]=[1,2] if name=="open" else list(range(13))
            exact_set=(name!="scramble" and r["optimal_count"]==expect and all(
              r["optimal_states"][label]==[NAMES[s] for s in allowed] for (label,_),allowed in zip(r["cells"],expected_states)))
            target,owners,_=witness_pixels(p,truth,plate,obs)
            trueown=np.zeros(safe.shape,np.uint8);trueown[RECT]=owners
            sil=int(np.count_nonzero(safe&((obs!=plate).any(2)!=(trueown!=0))))
            errs=np.abs(target.astype(int)-obs)
            regions={}
            for k,label in enumerate(["background",*read(BOARD)["labels"]]):
                allm=trueown==k;m=safe&allm
                regions[label]=dict(scored=int(m.sum()),guarded=int((allm&~safe).sum()),
                                    mae=float(errs[m].mean()) if m.any() else None)
            near_endpoints=bool((oak_mae<=1).all())
            if name=="scramble":verdict="stress (inconsistent pixels; certify objective only)"
            elif drift or oak_shape or not near_endpoints or deviation:verdict="INVALID SETUP"
            elif not truth_opt:verdict="FAIL"
            elif not exact_set or sil or any(v["mae"] is not None and v["mae"]>1 for v in regions.values()):verdict="PARTIAL"
            else:verdict="PASS"
            checks.update(truth_optimal=truth_opt,expected_set=exact_set,verdict=verdict,
                scored_silhouette_disagreement=sil,truth_regions=regions,scored_pixels=int(safe.sum()),
                guarded_pixels=int((~safe).sum()),reference_table_seconds=ref_sec,audit_seconds=time.perf_counter()-start)
            outputs["methods"][mode][name]=checks
    write(out/"audit.json",outputs);return outputs

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("assets","sealed","out"):ap.add_argument("--"+n,type=Path,required=True)
    ap.add_argument("--seal",required=True)
    a=ap.parse_args();result=audit(a.assets,a.sealed,a.seal,a.out)
    for mode,rows in result["methods"].items():print(mode,{n:q["verdict"] for n,q in rows.items()})

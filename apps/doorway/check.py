"""Part 1 only: generate independent synthetic PNGs, seal the solves, then audit."""
import argparse
import copy
from itertools import product
from pathlib import Path
import platform
import statistics
from types import SimpleNamespace
import numpy as np

from audit import audit,decode_rgb,proof,witness_pixels
from doorway import native,solve
from project import Atlas,BOARD,CAMERA,CELLS,FULL,H,RECT,W,four,read,sha,write
from paired import predict,verify
from doorway_oracle import BLOCKED,NAMES,OPEN,SCRAMBLE,IndependentTables,Painter,channel_cost,fixtures

def connected(off):
    """Five variables in one connected component. Only these 12 rays have weight;
    the independent loop below scores every one of 3^5 assignments from scratch."""
    rng=np.random.default_rng(16493);n=5;cells=[0,1,4];mask=sum(1<<s for s in cells)
    z=np.zeros((n,13,H,W),np.uint8);pic=np.zeros((n,16,H,W,3),np.uint8)
    bg=np.zeros((H,W,3),np.uint8);obs=bg.copy();weight=np.zeros((H,W),np.uint8)
    for j in range(12):
        edge=j//3;weight[0,j]=1+j%3
        bg[0,j]=rng.integers(30,200,3);obs[0,j]=rng.integers(30,200,3)
        for c in (edge,edge+1):
            for s in cells[1:]:
                if s==4 and j%3==2 and c==edge:continue
                z[c,s,0,j]=3+c;pic[c,off[s],0,j]=rng.integers(30,200,3)
    scores={}
    for states in product(cells,repeat=n):
        rgb=bg[0,:12].copy()
        for j in range(12):
            owners=[(int(z[c,s,0,j]),c,s) for c,s in enumerate(states) if z[c,s,0,j]]
            if owners:
                _,c,s=min(owners);rgb[j]=pic[c,off[s],0,j]
        scores[states]=int((channel_cost(rgb,obs[0,:12])*weight[0,:12]).sum())
    r=native(SimpleNamespace(z=z,pic=pic,off=off),bg,obs,weight,[mask]*n,0)
    best=min(scores.values());wins={s for s,v in scores.items() if v==best}
    inside=lambda s,b:all(m>>k&1 for m,k in zip(b,s))
    assert r["best_cost2"]==best and {s for s in scores if any(inside(s,b) for b in r["optimal_boxes"])}==wins
    for box,lb,upper,act,detail in r["trace"]:
        vals=[v for s,v in scores.items() if inside(s,box)]
        assert lb<=min(vals)
        if act=="p":assert min(vals)>=lb>upper
        if act in ("u","l"):assert min(vals)==max(vals)==detail
    return dict(complete_assignments=len(scores),cost2=best,optima=len(wins),audited_nodes=len(r["trace"]))

def checks(assets,images,sealed,root):
    bg,obs=decode_rgb(images/"empty.png"),decode_rgb(images/"scramble.png")
    gain=read(sealed/"fit.json")["gain"];layers=0;legacy_layers=0
    outside=np.ones(bg.shape[:2],bool);outside[RECT]=False;base=int(channel_cost(bg[outside],obs[outside]).sum())
    for mode in ("nearest","footprint"):
        a=Atlas(assets,gain,mode);p=Painter(assets,CELLS,gain,mode)
        if a.names!=NAMES:raise AssertionError("palette order")
        np.testing.assert_array_equal(a.safe,p.safe)
        from sampler import Projector
        old=Projector(assets,CAMERA,mode)
        for c in range(len(CELLS)):
            for s in range(13):
                hits=p.shapes[c,s][0] if s else np.zeros((H,W),bool)
                np.testing.assert_array_equal(a.z[c,s]!=0,hits)
                for k in range(a.off[s+1]-a.off[s]):
                    rgb=a.pic[c,a.off[s]+k]
                    if s:
                        ref=p.pics[c,s][k%len(p.pics[c,s])]
                        np.testing.assert_array_equal(rgb[hits],ref[hits])
                    else:assert not rgb.any()
                    if c==4:
                        oz,op=list(old.layers(0,a.names[s],np.array(gain)))[k]
                        np.testing.assert_array_equal(a.z[c,s,80:176,80:176],oz)
                        np.testing.assert_array_equal(rgb[80:176,80:176],op);legacy_layers+=1
                    layers+=1
    # True non-factorized enumeration: choose two legal alternatives at seven
    # locations across the entire ten-cell board, including both opening cells and J.
    allowed=[[s] for s in SCRAMBLE]
    for c,s in ((0,10),(1,10),(3,1),(4,0),(5,1),(7,0),(9,0)):
        allowed[c]=sorted(set([*allowed[c],s]))
    domains=[sum(1<<s for s in vals) for vals in allowed]
    restricted=solve(assets,images/"empty.png",images/"scramble.png",sealed/"fit.json",
                     root/"restricted","footprint",domains)
    tab=IndependentTables(p,bg,obs);direct={}
    for states in product(*allowed):
        q,_,safe=witness_pixels(p,states,bg,obs)
        value=int(channel_cost(q[safe],obs[safe]).sum())
        assert value==tab.extrema([1<<s for s in states])[0]
        direct[states]=value
    best=min(direct.values());winners={x for x,v in direct.items() if v==best}
    claimed={x for x in direct if any(all(m>>s&1 for s,m in zip(x,b)) for b in restricted["optimal_boxes"])}
    assert best==restricted["best_cost2"] and claimed==winners
    trace=read(root/"restricted"/"trace.json");pr=proof(tab,restricted,trace,domains)
    # Invalidate a bound and force a prune at equality. Each must be rejected.
    for flaw in ("bound","equal"):
        corrupt=copy.deepcopy(trace)
        if flaw=="bound":corrupt[0][1]=best+1
        else:
            row=next(r for r in corrupt if r[3]=="p");row[1]=row[2]
        try:proof(tab,restricted,corrupt,domains)
        except ValueError:pass
        else:raise AssertionError("corrupt trace accepted")
    altered=obs[RECT].copy();altered[~a.safe]=255-altered[~a.safe]
    alt=native(a,bg[RECT],altered,a.safe,domains,base)
    assert (alt["best_cost2"],alt["optimal_boxes"])==(best,restricted["optimal_boxes"])
    # A per-pixel choice between mirrored and normal stone cheats on the
    # conflicting texture in E, even with all legal blocks held fixed.
    truth_rgb,owners,safe=witness_pixels(p,SCRAMBLE,bg,obs);pix=p.safe&(owners==5)
    variants=[channel_cost(img[pix],obs[RECT][pix]) for img in p.pics[4,7]]
    coherent=min(int(e.sum()) for e in variants);cheat=int(np.minimum.reduce(variants).sum())
    assert coherent>cheat
    # Also exercise incompatible block STATES: half of E asks for oak, half
    # for spruce. The relaxed root bound can be zero but no legal scene can be.
    one=[0]*len(CELLS);one[4]=1;two=one.copy();two[4]=4
    a1,owners=p.draw(one,bg);a2,_=p.draw(two,bg)
    mixed=a1.copy();half=(owners==5)&(np.indices(owners.shape)[1]<128)
    mixed[RECT][half]=a2[RECT][half]
    dm=[1<<s for s in one];dm[4]|=1<<4
    got=native(a,bg[RECT],mixed[RECT],a.safe,dm,0)
    costs=[int(channel_cost(q[RECT][a.safe],mixed[RECT][a.safe]).sum()) for q in (a1,a2)]
    assert got["trace"][0][1]==0 and got["best_cost2"]==min(costs)>0
    # Hidden closure must not enumerate 13 identical worlds. Independently
    # perturb all unscored pixels; tested above on a nonzero-cost fixture.
    blocked=read(sealed/"footprint"/"blocked"/"result.json")
    assert blocked["optimal_count"]==13 and blocked["counters"]["uniform_boxes"]>=1
    # Negative-control integrity: altered expected seal is rejected.
    try:verify(sealed,"0"*64)
    except ValueError:pass
    else:raise AssertionError("bad seal accepted")
    return dict(geometry_texture_variant_layers=layers,frozen_center_layers=legacy_layers,
        independent_direct_worlds=len(direct),direct_best=best,direct_optimal_count=len(winners),
        restricted_bounds_checked=pr["bounds_audited"],restricted_prunes_checked=pr["prunes_audited"],
        inconsistent_block_root_bound=0,inconsistent_block_exact_costs=costs,
        visible_stone_coherent_cost2=coherent,illegal_per_pixel_variant_cost2=cheat,
        corrupted_bound_and_equality_prune_rejected=True,ignored_rgb_invariance=True,bad_seal_rejected=True,
        connected_five_variable_reference=connected(a.off))

def main(assets,root,rounds):
    if rounds<1:raise ValueError("positive repeat count required")
    root.mkdir(parents=True,exist_ok=False);images=root/"images";fixtures(assets,CELLS,images)
    walls={};summary={};seals=[]
    # These repeated commands use fresh output directories, identical synthetic
    # frames, and separate processes. Freeze results before running any truth audit.
    for i in range(rounds):
        out=root/("sealed-"+str(i+1));seals.append(predict(assets,images,out,True))
        wall=read(out/"run.json")["process_wall_seconds"]
        walls.setdefault("calibration",[]).append(wall["calibration"])
        for mode in ("nearest","footprint"):
            for name in ("open","blocked","scramble"):
                key=mode+"/"+name
                r=read(out/key/"result.json");tm=read(out/key/"timing.json")
                if i:
                    original=read(root/"sealed-1"/key/"result.json")
                    assert original==r and sha(root/"sealed-1"/key/"trace.json")==sha(out/key/"trace.json")
                summary[key]=dict(cost2=r["best_cost2"],optimal_count=r["optimal_count"],counters=r["counters"],
                                  scored_pixels=r["scored_pixels"],excluded_pixels=r["excluded_pixels"])
                for k in ("factor_preparation","first_optimum","certified","from_call_to_first_optimum"):
                    walls.setdefault(key+"/"+k,[]).append(tm[k])
                walls.setdefault(key+"/process_wall",[]).append(wall[mode][name])
    out=root/"sealed-1";verdict=audit(assets,out,seals[0],root/"audit")
    for mode in ("nearest","footprint"):
        for name,r in verdict["methods"][mode].items():
            if name!="scramble":assert r["expected_set"] and r["truth_optimal"]
            if mode=="footprint" and name!="scramble":assert r["verdict"]=="PASS" and r["cost2"]==0
            summary[mode+"/"+name].update(gap_cost2=r["gap_to_nonoptimum_cost2"],verdict=r["verdict"],
                                           reference_seconds=r["reference_table_seconds"])
    result=dict(scope="synthetic only",release="26.3",rounds=rounds,python=platform.python_version(),
                machine=platform.machine(),numpy=np.__version__,board_sha256=sha(BOARD),measurements=summary,
                timing_seconds={k:dict(runs=v,median=statistics.median(v)) for k,v in walls.items()},
                checks=checks(assets,images,out,root),seals=seals)
    write(root/"synthetic-checks.json",result)
    print(json_summary(result))
def json_summary(r):
    return "Certified: "+", ".join(f"{k}: {v['cost2']} / {v['optimal_count']} optima" for k,v in r["measurements"].items())

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--assets",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path);parser.add_argument("--rounds",type=int,default=1)
    a=parser.parse_args();main(a.assets,a.out,a.rounds)

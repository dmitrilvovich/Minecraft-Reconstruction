"""Reconstruct a declared doorway volume from one target PNG. No scene truth is loaded."""
import argparse
import ctypes as C
import json
from pathlib import Path
import time

import numpy as np
from PIL import Image,ImageDraw

from project import Atlas,BOARD,CAMERA,CELLS,FULL,H,HERE,LABELS,RECT,W,check_footprint,four,frame,read,sha,write

def freeze():
    if check_footprint()!="e64bbf8c4517861a83f6474c28d562cbaa1074ab5242e0d01b1ce93575bc1046":
        raise ValueError("unrecognized footprint freeze")
    lock=HERE/"freeze.json"
    for k,v in read(lock).items():
        if sha(HERE/k)!=v:raise ValueError("changed doorway protocol: "+k)
    return sha(lock)

def calibrate(assets,empty,oak,out):
    lock=freeze();p=four.Projector(assets,CAMERA)
    r=four.calibrate(p,empty,oak,None)
    r.update(doorway_camera=sha(BOARD),doorway_freeze=lock)
    if out.exists():raise ValueError("fit already exists")
    out.parent.mkdir(parents=True,exist_ok=True);write(out,r)
    return r

def native(atlas,bg,obs,weight,domains,outside):
    n=atlas.z.shape[0]
    if len(domains)!=n or any(type(m)!=int or not 0<m<=FULL for m in domains):
        raise ValueError("expected one nonempty legal mask per cell")
    buf=[np.ascontiguousarray(x,dtype=d) for x,d in ((atlas.z,'uint8'),(atlas.pic,'uint8'),
            (atlas.off,'int32'),(bg,'uint8'),(obs,'uint8'),(weight,'uint8'),(domains,'uint16'))]
    lib=C.CDLL(str(HERE/"libdoorway.so"));fun=lib.dw_solve
    fun.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*7+[C.c_uint64,C.c_int];fun.restype=C.c_char_p
    if ([a.shape for a in buf]!=[(n,13,H,W),(n,16,H,W,3),(14,),(H,W,3),(H,W,3),(H,W),(n,)]):
        raise ValueError("internal tensor shape mismatch")
    result=json.loads(fun(n,W*H,*[a.ctypes.data for a in buf],outside,1))
    if "error" in result:raise ValueError(result["error"])
    return result

COLORS=np.array([[39,60,77],[185,112,51],[224,160,50],[150,90,42],[40,148,128],
                 [97,170,206],[81,130,214],[166,102,180],[217,120,145],[138,150,77],[236,91,78]],np.uint8)

def graphics(out,observed,pred,owner,z,safe,states,support,names):
    yy,xx=np.indices(safe.shape);stripe=np.where(((xx+yy)//4)%2,96,66).astype('uint8')
    mark=np.stack((stripe,stripe,stripe),-1)
    def masked(pic):return np.where(safe[...,None],pic,mark)
    pics=[observed,masked(pred),masked(COLORS[owner]),masked(np.minimum(255,6*np.abs(observed.astype(int)-pred)).astype('uint8'))]
    for name,image in zip(("observed","predicted","ownership","residual-x6"),pics):Image.fromarray(image).save(out/(name+".png"))
    Image.fromarray(np.where(safe,z,255).astype('uint8')).save(out/"depth.png")
    Image.fromarray(np.where(safe,owner,255).astype('uint8')).save(out/"owner-index.png")
    Image.fromarray(safe.astype('uint8')*255).save(out/"score-mask.png")
    board=Image.new("RGB",(1000,429),"#1e2b34");draw=ImageDraw.Draw(board)
    for k,(title,pic) in enumerate(zip(("Observation","Predicted","First-hit owner","Absolute error x6"),pics)):
        draw.text((12+248*k,10),title,fill="white")
        board.paste(Image.fromarray(pic[RECT]).resize((228,228),Image.Resampling.NEAREST),(12+248*k,36))
    draw.text((12,278),"Front: top / middle / bottom. J is behind B and E. Gray stripes = no prediction; blue ownership = measured background.",fill="white")
    for j,label in enumerate(LABELS):
        x=12+(j%3)*250 if j<9 else 770;y=308+29*(j//3) if j<9 else 308
        draw.rectangle((x,y,x+10,y+10),fill=tuple(COLORS[j+1]))
        options=support[j];short=four.slug(names[states[j]]) if states[j] else "air"
        draw.text((x+16,y-1),f"{label}: {short}"+(f" ({len(options)} states)" if len(options)>1 else ""),fill="white")
    draw.text((12,402),"Labels show one legal witness. Exact alternatives are recorded as disjoint boxes in result.json.",fill="white")
    board.save(out/"comparison.png")

def solve(assets,empty,image,fit_path,out,method="nearest",domains=None):
    t=time.perf_counter();lock=freeze();fit=read(fit_path)
    if (fit.get("doorway_freeze")!=lock or fit.get("doorway_camera")!=sha(BOARD) or fit.get("profile")!=four.PROFILE
        or fit.get("camera_sha256")!=sha(CAMERA) or fit.get("asset_lock_sha256")!=sha(four.two.LOCK)
        or fit.get("empty_sha256")!=sha(empty) or fit.get("schema")!="four-cell-calibration-v1"):
        raise ValueError("fit, camera, asset lock or plate mismatch")
    gain=np.array(fit["gain"])
    if gain.shape!=(3,) or not np.all((gain>0)&(gain<3)):raise ValueError("invalid oak gains")
    out.mkdir(parents=True,exist_ok=False)
    bg,obs=frame(empty),frame(image)
    outside=np.ones(bg.shape[:2],np.uint8);outside[RECT]=0
    base=four.raw_loss(bg,obs,outside);a=Atlas(assets,gain,method)
    domains=[FULL]*len(CELLS) if domains is None else domains
    entered=time.perf_counter()
    r=native(a,bg[RECT],obs[RECT],a.safe,domains,base)
    timing=r.pop("seconds");trace=r.pop("trace")
    boxes=r["optimal_boxes"];union=np.bitwise_or.reduce(np.array(boxes),axis=0)
    sup=[[i for i in range(13) if int(m)&(1<<i)] for m in union]
    win=min([ (m&-m).bit_length()-1 for m in box] for box in boxes)
    crop,own,depth,v=a.render(win,bg[RECT],obs[RECT])
    pic=bg.copy();pic[RECT]=crop
    mask=np.ones(bg.shape[:2],bool);mask[RECT]=a.safe
    owner=np.zeros(bg.shape[:2],np.uint8);owner[RECT]=own
    zz=np.zeros_like(owner);zz[RECT]=depth
    cost=four.raw_loss(pic,obs,mask)
    if cost!=r["best_cost2"]:raise RuntimeError("witness rescore mismatch")
    delta=np.abs(pic.astype(int)-obs)
    regions={}
    for k,label in enumerate(["background",*LABELS]):
        m=mask&(owner==k);regions[label]=dict(pixels=int(m.sum()),mae_rgb=delta[m].mean(0).tolist() if m.any() else None)
    r.update(status="certified",sampler=method,state_ledger=a.names,cells=list(zip(LABELS,CELLS)),
        box_encoding="union of disjoint products; bit s means ledger state s is allowed; marginals alone are not the scene set",
        optimal_states={label:[a.names[i] for i in s] for label,s in zip(LABELS,sup)},
        witness=dict(indices=win,states=[a.names[i] for i in win],variants=v,verified_cost2=cost),
        weights="unit outside fixed any-candidate unsupported-face guard; omitted rays have zero weight",
        scored_pixels=int(mask.sum()),excluded_pixels=int((~mask).sum()),witness_coverage=regions,
        outside_rectangle_cost2=base,inputs=dict(image=sha(image),empty=sha(empty),fit=sha(fit_path),
        oak=fit["oak_sha256"],board=sha(BOARD),freeze=lock,binary=sha(HERE/"libdoorway.so")))
    write(out/"result.json",r);write(out/"trace.json",trace);graphics(out,obs,pic,owner,zz,mask,win,sup,a.names)
    timing.update(from_call_to_native=entered-t,from_call_to_first_optimum=entered-t+timing["factor_preparation"]+timing["first_optimum"],
                  end_to_end=time.perf_counter()-t)
    write(out/"timing.json",timing);return r

if __name__=="__main__":
    cmd=argparse.ArgumentParser(description=__doc__);subs=cmd.add_subparsers(dest="action",required=True)
    for action in ("calibrate","solve"):
        p=subs.add_parser(action)
        for name in ("assets","empty","out",*(("oak",) if action=="calibrate" else ("image","fit"))):
            p.add_argument("--"+name,type=Path,required=True)
        if action=="solve":p.add_argument("--sampler",choices=("nearest","footprint"),default="nearest")
    a=cmd.parse_args()
    if a.action=="calibrate":calibrate(a.assets,a.empty,a.oak,a.out)
    else:
        r=solve(a.assets,a.empty,a.image,a.fit,a.out,a.sampler)
        print(r["status"],"cost2",r["best_cost2"],"optima",r["optimal_count"])

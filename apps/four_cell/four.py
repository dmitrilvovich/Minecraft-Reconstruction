"""Known four-cell board: oak calibration, weighted image inference, and explicit optimal ties."""
import argparse
import ctypes as C
import json
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'two_cell'))
import joint as two

FACE=two.face
CELLS=[[0,81,0],[0,81,-4],[-1,81,-10],[1,81,-10]]
PROFILE={k:v for k,v in FACE.PROFILE.items() if k not in ('cell','profile')}
PROFILE.update(profile='four-cell-south-java26.3-v1',cells=CELLS,other_cells='air in front of measured exterior')
COLORS=np.array([[32,43,61],[240,148,55],[55,166,196],[169,135,216],[98,182,115]],np.uint8)
read,write,sha=two.read_json,two.write_json,two.digest
P=96*96

def decode(i):
    return tuple((i//13**c)%13 for c in (3,2,1,0))

class Projector(two.Projector):
    # Inherit the published texture/model/UV sampler verbatim; extend only the cell positions.
    def __init__(self,assets,camera):
        if read(camera)!=PROFILE: raise ValueError('unsupported four-cell camera/grid')
        self.recipes=dict(FACE.candidates(FACE.Assets(assets)))
        self.names=list(self.recipes)
        self.camera=camera;self.cache={}
        self.lib=C.CDLL(str(HERE/'libfour.so'))
        self.lib.fc_project.argtypes=[C.c_int]*3+[C.c_void_p]*2
        self.lib.fc_project.restype=C.c_int
        def array(dtype,shape):return np.ctypeslib.ndpointer(dtype=dtype,shape=shape,flags='C_CONTIGUOUS')
        self.lib.fc_solve.argtypes=[array(np.uint8,(4,13,96,96)),array(np.uint8,(4,16,96,96,3)),
            array(np.int32,(14,)),array(np.uint8,(96,96,3)),array(np.uint8,(96,96,3)),
            array(np.uint8,(96,96)),array(np.uint16,(4,)),C.c_int,C.c_int]
        self.lib.fc_solve.restype=C.c_char_p

    def geometry(self,cell,shape):
        key=(cell,shape)
        if key not in self.cache:
            depth=np.empty((96,96),np.uint8);uv=np.empty((96,96,2),float)
            if self.lib.fc_project(cell,*shape,depth.ctypes.data,uv.ctypes.data):
                raise ValueError('sample requires a face outside the declared profile')
            self.cache[key]=depth,uv
        return self.cache[key]

    def atlas(self,gain):
        depths=[];colors=[];offset=[0]
        for c in range(4):
            ds=[];rgb=[]
            for name in self.names:
                layers=list(self.layers(c,name,gain))
                assert all(np.array_equal(layers[0][0],v[0]) for v in layers)
                ds.append(layers[0][0]);rgb.extend(v[1] for v in layers)
                if c==0:offset.append(len(rgb))
            depths.append(ds);colors.append(rgb)
        return np.array(depths),np.array(colors),np.array(offset,np.int32)

def calibrate(p,empty,oak,weights):
    fit=two.calibrate(p,empty,oak,weights) # same known oak board at cell A and unchanged RGB gain estimator
    return dict(fit,schema='four-cell-calibration-v1',profile=PROFILE)

def raw_loss(rgb,obs,w):
    d=np.abs(rgb.astype(np.int32)-obs)
    return int((w[...,None]*np.where(d<=8,d*d,16*d-64)).sum(dtype=np.int64))

def render(scene,depth,rgb,offset,bg,obs,w):
    # Independent of the native aggregation: choose nearest depth per pixel, then one variant
    # on ALL visible scored pixels of each cell, and freshly score the actual witness RGB.
    pred=bg.copy();owners=np.zeros((96,96),np.uint8);distance=np.full((96,96),255,np.uint8)
    for c,s in enumerate(scene):
        z=depth[c,s];reach=(z!=0)&(z<distance);distance[reach]=z[reach];owners[reach]=c+1
    variants=[]
    for c,s in enumerate(scene):
        m=owners==c+1
        candidate=rgb[c,offset[s]:offset[s+1]]
        v=min(range(len(candidate)),key=lambda j:raw_loss(candidate[j][m],obs[m],w[m]))
        variants.append(v);pred[m]=candidate[v][m]
    distance[distance==255]=0
    return pred,owners,distance,variants,raw_loss(pred,obs,w)

def slug(name):
    if name=='air':return name
    geo=' top' if 'type=top' in name else ' bottom' if 'type=bottom' in name else ' cube'
    return name.split('[')[0].replace('_slab','').replace('_planks','').replace('_',' ')+geo

def visuals(out,obs,pred,owner,z,ids,names):
    res=np.minimum(255,6*np.abs(pred.astype(int)-obs)).astype('uint8')
    panels=[('Observed',obs),('Predicted',pred),('First hit',COLORS[owner]),('Residual x6',res)]
    img=Image.new('RGB',(800,334),'#1c2933');draw=ImageDraw.Draw(img)
    for j,(label,buf) in enumerate(panels):
        pic=Image.fromarray(buf);pic.save(out/(('observed','prediction','ownership','residual')[j]+'.png'))
        img.paste(pic.resize((160,160),Image.Resampling.NEAREST),(j*198+16,26))
        draw.text((j*198+16,7),label,fill='white')
    Image.fromarray(z).save(out/'depth.png')
    draw.text((16,196),f'{len(ids):,} optimal complete scene(s); colors and distances refer to the displayed witness.',fill='white')
    for c in range(4):
        x=138+162*c
        draw.rectangle((x,223,x+10,233),fill=tuple(COLORS[c+1]))
        draw.text((x+15,220),f'{chr(65+c)}  {tuple(CELLS[c])}',fill='white')
    def row(label,scene_id,y):
        draw.text((16,y),label,fill='white')
        for c,s in enumerate(decode(scene_id)):draw.text((138+162*c,y),slug(names[s]),fill='white')
    row('Witness',ids[0],248)
    if len(ids)>1:
        alt=max(ids,key=lambda i:sum(a!=b for a,b in zip(decode(i),decode(ids[0]))))
        row('Another optimum',alt,272)
    draw.text((16,306),'Dark blue = background. Equal-score scenes may differ at cells the camera cannot see.',fill='white')
    img.save(out/'comparison.png')

def domains(path,names):
    ds=[names]*4 if path is None else read(path)
    if not isinstance(ds,list) or len(ds)!=4:raise ValueError('expected one nonempty state list per cell')
    masks=[]
    for d in ds:
        if not isinstance(d,list) or not d or any(s not in names for s in d) or len(d)!=len(set(d)):
            raise ValueError('invalid legal domain')
        masks.append(sum(1<<names.index(s) for s in d))
    return np.array(masks,np.uint16)

def solve(p,empty,image,fit_file,weights,domain_file,out,exhaustive,trace,dump_scores=False):
    fit=read(fit_file);w=two.weights(weights)
    if (fit['schema']!='four-cell-calibration-v1' or fit['profile']!=PROFILE or
        fit['camera_sha256']!=sha(p.camera) or fit['asset_lock_sha256']!=sha(two.LOCK) or
        fit['empty_sha256']!=sha(empty) or fit['weights_rgb_independent_sha256']!=FACE.sha(w.tobytes())):
        raise ValueError('calibration, plate, camera, assets or weights differ')
    gain=np.array(fit['gain']);ds=domains(domain_file,p.names)
    if gain.shape!=(3,) or not np.all((gain>0)&(gain<3)):raise ValueError('invalid frozen gains')
    bg,obs=FACE.crop(empty),FACE.crop(image)
    depth,rgb,offset=p.atlas(gain)
    entered=time.perf_counter_ns()
    result=json.loads(p.lib.fc_solve(depth,rgb,offset,bg,obs,w,ds,2 if dump_scores else int(exhaustive),int(trace)))
    if 'error' in result:raise RuntimeError(result['error'])
    ids=result['scene_ids'];win=decode(ids[0])
    pred,owner,z,variant,rescore=render(win,depth,rgb,offset,bg,obs,w)
    if rescore!=result['best_cost2']:raise RuntimeError('fresh witness disagrees with optimizer')
    mass=int(w.sum());support=[sorted({decode(i)[c] for i in ids}) for c in range(4)]
    sources=dict(target=sha(image),empty=sha(empty),fit=sha(fit_file),oak_at_fit=fit['oak_sha256'],
                 camera=sha(p.camera),asset_lock=sha(two.LOCK),weight_bytes=FACE.sha(w.tobytes()))
    error=np.abs(pred.astype(int)-obs)
    regions={}
    for k,name in enumerate(('background','A','B','C','D')):
        mask=owner==k;total=int(w[mask].sum())
        regions[name]=dict(pixels=int(mask.sum()),scored_pixels=int(np.count_nonzero(w[mask])),
            weight_sum=total,mae=float((error[mask]*w[mask,None]).sum()/(3*total)) if total else None)
    out.mkdir(parents=True,exist_ok=True)
    report=dict(profile=PROFILE,inputs=sources,method='exhaustive' if exhaustive else 'branch_and_bound',
        status='optimal',image_fit='not_assessed' if mass else 'insufficient_evidence',epsilon_cost2=0,
        objective='sum of fixed ray weights times twice RGB8 Huber, delta 8; no prior',
        gain=fit['gain'],weights_sum=mass,scored_pixels=int(np.count_nonzero(w)),omitted_pixels=int((w==0).sum()),
        best_cost2=rescore,lower_cost2=rescore,upper_cost2=rescore,mean_huber=rescore/(6*mass) if mass else None,
        seed_id=result['seed_id'],seed_cost2=result['seed_cost2'],domain_masks=ds.tolist(),state_ledger=p.names,
        id_encoding='((A*13+B)*13+C)*13+D using zero-based state_ledger indices',
        optimum_count=len(ids),optimal_scene_ids=ids,optimal_states={chr(65+c):[p.names[j] for j in d] for c,d in enumerate(support)},
        witness=dict(id=ids[0],states=[p.names[j] for j in win],variants=variant,verified_cost2=rescore),
        witness_coverage=regions,counters=result['counters'],stop='finite domain covered; exact integer ties retained')
    write(out/'result.json',report)
    if trace:write(out/'trace.json',result['trace'])
    if dump_scores:
        np.save(out/'complete-scores.npy',np.array(result['complete_scores'],dtype='<i8').reshape((13,)*4))
    result['seconds']['ffi_entry_monotonic_ns']=entered
    write(out/'timing.json',result['seconds'])
    visuals(out,obs,pred,owner,z,ids,p.names)
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    for cmd in ('calibrate','solve'):
        a=sub.add_parser(cmd)
        for key in ['assets','camera','empty','out']+(['oak'] if cmd=='calibrate' else ['image','fit']):
            a.add_argument('--'+key,type=Path,required=True)
        a.add_argument('--weights',type=Path)
        if cmd=='solve':
            a.add_argument('--domains',type=Path);a.add_argument('--exhaustive',action='store_true')
            a.add_argument('--trace',action='store_true',help='write pre-order bound decisions for independent verification')
            a.add_argument('--dump-scores',action='store_true',help='write every exact score in exhaustive audit mode')
    a=parser.parse_args();p=Projector(a.assets,a.camera)
    if a.cmd=='calibrate':
        a.out.parent.mkdir(parents=True,exist_ok=True);write(a.out,calibrate(p,a.empty,a.oak,a.weights))
    else:
        if a.exhaustive and a.trace:parser.error('decision trace is specific to branch-and-bound')
        if a.dump_scores and not a.exhaustive:parser.error('--dump-scores requires --exhaustive')
        r=solve(p,a.empty,a.image,a.fit,a.weights,a.domains,a.out,a.exhaustive,a.trace,a.dump_scores)
        print(r['method'],'cost2',r['best_cost2'],'optima',r['optimum_count'],'exact evaluations',r['counters']['exact_scenes'])

if __name__=='__main__':main()

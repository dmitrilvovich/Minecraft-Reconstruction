"""Fresh, separately named calibration controls -> sealed blind predictions -> external audit."""
import argparse,shutil,time
from pathlib import Path
import numpy as np
from PIL import Image
from render import Atlas,ORDER,HERE,legacy,search
from project import frame as image,read,write,sha,four
BOARDS=read(HERE/'boards.json')
def board(key):return read(HERE.parent/'doorway/camera.json') if key=='doorway' else BOARDS[key]
def calib_board(face):
    eye,yaw,pitch=BOARDS['calibration'][face]
    return dict(board('oblique'),cells=[[0,81,0]],labels=['oak'],eye=eye,yaw=yaw,pitch=pitch)
def lock():
    legacy.freeze()
    items=read(HERE/'freeze.json')
    for key,digest in items.items():
        if sha(HERE/key)!=digest:raise ValueError('changed freeze: '+key)
    return sha(HERE/'freeze.json')
def inventory(folder):
    return {p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*')) if p.is_file() and p!=folder/'seal.json'}
def fit(assets,caps,directions):
    # Independent controls only; never pass target paths here. The old fit is
    # exactly this estimator on the same 76x76 rectangle of known south oak.
    g={};controls={}
    for face in directions:
        e=caps/('empty_'+face+'.png');o=caps/('oak_'+face+'.png');bg=image(e);oak=image(o)
        cfg=calib_board(face);a=Atlas(assets,cfg,{face:[1,1,1]},'nearest')
        rgb,own,f,_,_=a.render([1],bg[a.cam.crop]);p=np.zeros((480,640),bool);p[a.cam.crop]=own==1
        want=np.zeros_like(p);want[200:280,280:360]=True
        if not np.array_equal(p,want) or not (f[own==1]==ORDER.index(face)).all():raise ValueError('calibration geometry')
        if not np.array_equal((bg!=oak).any(2),want):raise ValueError(face+': calibration silhouette mismatch')
        inner=want.copy();inner[:202]=False;inner[278:]=False;inner[:,:282]=False;inner[:,358:]=False
        x=rgb[inner[a.cam.crop]].astype(float);y=oak[inner].astype(float)
        gain=(x*y).sum(0)/(x*x).sum(0);pred=np.rint(x*gain).clip(0,255);err=pred-y
        if not np.all((gain>0)&(gain<3)) or np.any(abs(err).mean(0)>1) or (err*err).mean()>=((bg[inner].astype(float)-y)**2).mean():
            raise ValueError(face+': unsupported calibration')
        g[face]=gain.tolist();controls[face]=dict(mae_rgb=abs(err).mean(0).tolist(),pixels=len(x),empty=sha(e),oak=sha(o))
    return dict(gains=g,controls=controls)
PALETTE=np.array([[44,76,95],[197,107,64],[83,132,198],[165,103,172],[94,160,91],[227,174,84],[70,171,168]],'uint8')
def diag(folder,atlas,original,bg,output):
    pic,owner,f,depth=output;crop=atlas.cam.crop;safe=atlas.safe
    full=np.ones(bg.shape[:2],bool);full[crop]=safe
    y,x=np.indices(full.shape);stripe=np.where(((x+y)//4)%2,75,111).astype('uint8')
    pred=bg.copy();pred[crop]=pic;res=np.minimum(255,6*abs(pred.astype(int)-original)).astype('uint8')
    faces=np.zeros(full.shape,'uint8');faces[crop]=(f+1).astype('uint8');owners=np.zeros_like(faces);owners[crop]=owner
    metric=np.full(full.shape,np.nan);metric[crop]=np.where((owner>0)&safe,depth,np.nan)
    np.save(folder/'axial-depth.npy',metric,allow_pickle=False)
    cols=PALETTE[faces];reasons=np.zeros_like(faces);reasons[crop]=atlas.reason
    imgs={'observed':original,'predicted':pred,'face':cols,'residual-x6':res}
    for key,rgb in imgs.items():
        im=rgb.copy()
        if key!='observed':im[~full]=stripe[~full,None]
        Image.fromarray(im).save(folder/(key+'.png'))
    for key,val in [('mask',full.astype('uint8')*255),('reason-bits',reasons),('owner-index',np.where(full,owners,255).astype('uint8')),('face-index',np.where(full,faces,255).astype('uint8'))]:
        Image.fromarray(val).save(folder/(key+'.png'))
def solve_to(assets,cfg,gains,mode,plate,obs,folder,domains=None):
    start=time.perf_counter();a=Atlas(assets,cfg,gains,mode);prep=time.perf_counter()-start
    r,win,variants,output=search(a,plate,obs,domains);folder.mkdir(parents=True,exist_ok=False)
    trace=r.pop('trace');write(folder/'trace.json',trace);write(folder/'result.json',dict(r,ledger=a.names,witness=win,variants=variants))
    diag(folder,a,obs,plate,output)
    write(folder/'timing.json',dict(atlas_seconds=prep,native=r['seconds'],solve_with_diagnostics=time.perf_counter()-start))
    r['trace']=trace
    return a,r,win,variants,output
def pair(assets,captures,out,deviation=None):
    start=time.perf_counter();freeze=lock();cfg=board('oblique');card=BOARDS['part2']
    if out.resolve().is_relative_to(captures.resolve()):raise ValueError('separate captures directory')
    out.mkdir(parents=True,exist_ok=False);src=out/'originals';src.mkdir()
    for name in [f'{e}_{f}' for f in card['directions'] for e in ('empty','oak')]+['empty_oblique',*card['targets'],'empty_end']:
        shutil.copyfile(captures/(name+'.png'),src/(name+'.png'))
    if (captures/'settings.txt').is_file():shutil.copyfile(captures/'settings.txt',src/'settings.txt')
    image(src/'empty_end.png')  # validate encoding; never fit or predict from this control
    begin_fit=time.perf_counter();cal=fit(assets,src,card['directions']);write(out/'calibration.json',cal)
    fit_seconds=time.perf_counter()-begin_fit
    bg=image(src/'empty_oblique.png')
    for name in card['targets']:
        obs=image(src/(name+'.png'))
        for m in ('nearest','footprint'):solve_to(assets,cfg,cal['gains'],m,bg,obs,out/name/m)
    write(out/'run.json',dict(freeze=freeze,board='oblique',declared_setup_deviation=deviation,calibration_seconds=fit_seconds,filter_binary=sha(HERE/'libfaces.so'),search_binary=sha(HERE.parent/'doorway/libdoorway.so'),through_predictions_seconds=time.perf_counter()-start))
    write(out/'seal.json',inventory(out));return sha(out/'seal.json')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('assets','captures','out'):ap.add_argument('--'+k,required=True,type=Path)
    ap.add_argument('--setup-deviation',help='Record a known departure before prediction')
    a=ap.parse_args();print(pair(a.assets,a.captures,a.out,a.setup_deviation))

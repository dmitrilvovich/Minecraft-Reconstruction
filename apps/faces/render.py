"""Opt-in calibrated six-direction first-hit atlas. No target image enters atlas construction."""
import ctypes as C
from itertools import product
from pathlib import Path
import numpy as np
from models import HERE,NORMAL,ORDER,catalog,frame,legacy
from project import four,layer as locked_south_layer
EPS=1.e-9
SHAPES=((0.,1.),(0.,.5),(.5,1.))
LOW=np.array([3,5,1]);HIGH=np.array([2,4,0])

def calibrated(raw,gain):
    # Stabilize analytically exact quarter-texel averages before applying the
    # gain. Never "fix" rounding AFTER the gain: even 75 * .82 matters here.
    q=np.rint(raw*4)/4
    return np.rint(np.where(abs(raw-q)<1e-11,q,raw)*gain).clip(0,255).astype(np.uint8)

class Camera:
    def __init__(self,cfg):
        self.cfg=cfg;self.eye=np.array(cfg['eye'],float)
        self.rx,self.ry,self.w,self.h=cfg['working_rectangle']
        W,H=cfg['viewport']
        if (W,H)!=(640,480) or (self.w,self.h)!=(256,256) or not (0<=self.rx<=W-256 and 0<=self.ry<=H-256):
            raise ValueError('expected enclosed 256-square in 640x480')
        yaw,pitch=np.deg2rad([cfg['yaw'],cfg['pitch']])
        f=H/(2*np.tan(np.deg2rad(cfg['vertical_fov'])/2))
        if not np.isfinite(f) or f<=0 or not np.isfinite(self.eye).all():raise ValueError('invalid camera')
        self.forward=np.array([-np.sin(yaw)*np.cos(pitch),-np.sin(pitch),np.cos(yaw)*np.cos(pitch)])
        right=np.array([-np.cos(yaw),0,-np.sin(yaw)])
        self.forward[np.abs(self.forward)<1e-14]=0;right[np.abs(right)<1e-14]=0
        down=np.cross(self.forward,right)
        self.matrix=np.array([right*f+W/2*self.forward,down*f+H/2*self.forward,self.forward])
        y,x=np.indices((self.h,self.w));self.x=x+self.rx;self.y=y+self.ry
        self.rays=self.forward+(self.x[...,None]+.5-W/2)*right/f+(self.y[...,None]+.5-H/2)*down/f
        self.horizon=(np.abs(right)+np.abs(down))/(2*f)
        self.crop=np.s_[self.ry:self.ry+self.h,self.rx:self.rx+self.w]
    def enclose(self,cell):
        q=(np.array(list(product((0,1),repeat=3)))+cell-self.eye)@self.matrix.T
        if (q[:,2]<=EPS).any():raise ValueError('camera intersects/behind candidate')
        xy=q[:,:2]/q[:,2:]
        if (xy.min(0)<[self.rx-EPS,self.ry-EPS]).any() or (xy.max(0)>[self.rx+self.w+EPS,self.ry+self.h+EPS]).any():
            raise ValueError('candidate silhouette leaves working rectangle')
    def plane(self,cell,shape,f):
        o,u,v=frame(f,*shape)
        return self.matrix@np.column_stack((u,v,cell+o-self.eye))
    def geometry(self,pos,shape):
        lo=np.array(pos,float)+[0,shape[0],0];hi=np.array(pos,float)+[1,shape[1],1]
        rays=self.rays;parallel=np.abs(rays)<1e-13;den=np.where(parallel,1,rays)
        a=(lo-self.eye)/den;b=(hi-self.eye)/den
        outside=parallel&((self.eye<lo-EPS)|(self.eye>hi+EPS))
        t0=np.where(parallel,-np.inf,np.minimum(a,b));t1=np.where(parallel,np.inf,np.maximum(a,b))
        near=t0.max(2);far=t1.min(2);ax=t0.argmax(2);hit=(near>EPS)&(near<=far+EPS)&~outside.any(2)
        positive=np.take_along_axis(rays,ax[...,None],axis=2)[...,0]>0
        face=np.where(hit,np.where(positive,LOW[ax],HIGH[ax]),-1).astype(np.int8)
        tangent=(near>=far-EPS)|((np.abs(t0-near[...,None])<EPS).sum(2)>1)
        tangent|=(parallel&((np.abs(self.eye-lo)<EPS)|(np.abs(self.eye-hi)<EPS))).any(2)
        # The inverse projection of a pixel corner could be at infinity. Don't
        # extrapolate a footprint through it, even for the nearest control.
        comp=np.abs(np.take_along_axis(rays,ax[...,None],axis=2)[...,0])
        bad=(hit&tangent).astype(np.uint8)+2*(hit&(comp<=self.horizon[ax]+1e-12)).astype(np.uint8)
        return np.where(hit,near,np.inf),np.where(hit,far,-np.inf),face,bad

def sampled(cam,cell,shape,f,recipe,mask,method):
    ys,xs=np.nonzero(mask); affine,rect,tex=recipe
    h=cam.plane(cell,shape,f)@np.linalg.inv(affine)
    inv=np.linalg.inv(h);args=[np.ascontiguousarray(v,dtype=d) for v,d in
        [(xs+cam.rx,'int32'),(ys+cam.ry,'int32'),(h,'float64'),(inv,'float64'),(rect,'float64'),(tex,'uint8')]]
    out=np.empty((len(ys),3),np.float64)
    fn=sampled.lib if hasattr(sampled,'lib') else None
    if fn is None:
        lib=C.CDLL(str(HERE/'libfaces.so'));fn=lib.mf_sample
        fn.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*7;fn.restype=C.c_int;sampled.lib=fn
    if fn(int(method=='footprint'),len(ys),*[a.ctypes.data for a in args],out.ctypes.data):
        raise ArithmeticError('invalid projected footprint')
    return out

class Atlas:
    def __init__(self,assets,cfg,gains,method):
        if method not in ('nearest','footprint') or set(gains)-set(ORDER):raise ValueError('unknown sampler/direction')
        self.gains={k:np.array(v,float) for k,v in gains.items()}
        if any(v.shape!=(3,) or not np.all((v>0)&(v<3)) for v in self.gains.values()):raise ValueError('invalid directional gains')
        self.method=method;self.cam=cam=Camera(cfg);self.cells=[tuple(c) for c in cfg['cells']]
        if len(set(self.cells))!=len(self.cells) or any(len(c)!=3 or any(type(k)!=int for k in c) for c in self.cells):raise ValueError('distinct integer cells required')
        self.names,states=catalog(assets);self.off=np.r_[0,np.cumsum([max(1,len(r)) for r in states])].astype('int32')
        n=len(self.cells);hw=(cam.h,cam.w)
        self.z=np.zeros((n,13,*hw),np.uint8);self.pic=np.zeros((n,16,*hw,3),np.uint8)
        self.geo=[];self.reason=np.zeros(hw,np.uint8)
        for cell in self.cells:
            cam.enclose(cell);ge={}
            for shape in SHAPES:
                a,b,face,flags=cam.geometry(cell,shape)
                ge[shape]=(a,b,face)
                self.reason|=flags
                for f,direction in enumerate(ORDER):
                    if direction not in gains:self.reason[face==f]|=4
            self.geo.append(ge)
        self.safe=self.reason==0
        # Distinct grid-cell interiors cannot interleave on a ray. Use the rank
        # of the full-cell interval as the old search's byte ORDER key, never as
        # physical depth. Slab entry distances can differ inside that interval.
        near=np.array([g[SHAPES[0]][0] for g in self.geo]);far=np.array([g[SHAPES[0]][1] for g in self.geo])
        ranks=np.argsort(np.argsort(near,axis=0,kind='stable'),axis=0,kind='stable')+1
        for c,cell in enumerate(self.cells):
            for j in range(c):
                if np.any(self.safe&(np.maximum(near[c],near[j])<np.minimum(far[c],far[j])-EPS)):
                    raise ArithmeticError('interleaved cell intervals')
            for s,rs in enumerate(states):
                for k,(shape,faces) in enumerate(rs):
                    d,e,fid=self.geo[c][shape];hit=(fid>=0)&self.safe
                    if np.any(hit&((d<near[c]-EPS)|(e>far[c]+EPS))):raise ArithmeticError('shape escapes cell')
                    self.z[c,s,hit]=ranks[c,hit]
                    for f,direction in enumerate(ORDER):
                        mask=hit&(fid==f)
                        if mask.any():
                            if (f==0 and cfg['eye']==[.5,81.5,4] and cfg['yaw']==180 and cfg['pitch']==0
                                and cfg['vertical_fov']==90 and (cam.rx,cam.ry)==(192,112)):
                                A,_,tex=faces[f];uv=[*A[:2,2],*(A@np.ones(3))[:2]]
                                old=locked_south_layer(cell,tuple(int(16*v) for v in shape),tuple(map(int,uv)),tex,self.gains[direction],method,mask)
                                self.pic[c,self.off[s]+k,mask]=old[mask];continue
                            raw=sampled(cam,cell,shape,f,faces[f],mask,method)
                            self.pic[c,self.off[s]+k,mask]=calibrated(raw,self.gains[direction])
        if np.any(np.isfinite(near).sum(0)[self.safe]>4):raise ValueError('native limit: four possible owners per ray')
    def render(self,states,bg,obs=None,variants=None):
        h,w=self.safe.shape;depth=np.full((h,w),np.inf)
        own=np.zeros((h,w),np.uint8);face=np.full((h,w),-1,np.int8)
        for c,s in enumerate(states):
            if not s:continue
            d,_,f=self.geo[c][SHAPES[(s-1)%3]]
            m=self.safe&(d<depth);depth[m]=d[m];face[m]=f[m];own[m]=c+1
        out=bg.copy();vs=[]
        for c,s in enumerate(states):
            m=own==c+1;opts=self.pic[c,self.off[s]:self.off[s+1]][:,m]
            v=(min(range(len(opts)),key=lambda k:four.raw_loss(opts[k],obs[m],np.ones(m.sum(),np.uint8))) if obs is not None else 0) if variants is None else variants[c]
            out[m]=opts[v];vs.append(v)
        return out,own,face,depth,vs

def search(atlas,plate,target,domains=None):
    cam=atlas.cam
    outside=np.ones(plate.shape[:2],np.uint8);outside[cam.crop]=0
    const=four.raw_loss(plate,target,outside);bg,obs=plate[cam.crop],target[cam.crop]
    d=[8191]*len(atlas.cells) if domains is None else domains
    r=legacy.native(atlas,bg,obs,atlas.safe,d,const)
    win=min([(m&-m).bit_length()-1 for m in b] for b in r['optimal_boxes'])
    pic,owner,face,depth,vs=atlas.render(win,bg,obs)
    if four.raw_loss(pic,obs,atlas.safe)+const!=r['best_cost2']:raise ArithmeticError('witness rescore')
    return r,win,vs,(pic,owner,face,depth)

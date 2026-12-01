"""Ground truth-free adapter: frozen single-cell face layers -> sparse physical ray paths."""
import ctypes as ct
import hashlib,json,math,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/'faces'))
from render import Atlas,SHAPES
from models import ORDER
from project import four
OFF=(0,1,2,3,4,5,6,7,11,12,13,14,15,16)
MASK=8191
SHMASK=[sum(1<<s for s in range(1,13) if (s-1)%3==k) for k in range(3)]
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,x):Path(p).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def loss(a,b):
    d=np.abs(a.astype('int32')-b.astype('int32'));return np.where(d<=8,d*d,16*d-64).sum(-1,dtype='int64')
def volume(box):return math.prod(int(m).bit_count() for m in box)
def bits(m):return [s for s in range(13) if m>>s&1]
class Geometry:
    def __init__(self,cfg):self.cfg=cfg;self.data=[];self.safe=np.ones((256,256),bool)
    def add(self,flat,near,far,depth,face,pic,local_safe):
        # Dense arrays exist for at most one cell/batch; keep only its projected pixels.
        self.safe &=local_safe
        self.data.append((flat,near,far,depth,face,pic))
    @property
    def crop(self):
        x,y,w,h=self.cfg['working_rectangle'];return np.s_[y:y+h,x:x+w]
    def compile(self,bg,obs):
        n=len(self.data);rays=defaultdict(list)
        for c,(ix,near,far,depth,face,pic) in enumerate(self.data):
            mask=((np.isfinite(depth)).astype('int32')@np.array(SHMASK,'int32'))
            for i in np.flatnonzero(self.safe.flat[ix]):rays[int(ix[i])].append((near[i],far[i],c,int(mask[i]),i))
        buckets=defaultdict(list);self.rays={}
        for idx,opts in sorted(rays.items()):
            opts.sort()
            if any(not (v[1]<=w[0]+1e-9 and v[0]<w[0]) for v,w in zip(opts,opts[1:])):raise ValueError('ambiguous or overlapping owner order')
            k=tuple((c,m) for _,_,c,m,_ in opts);buckets[k].append((idx,[v[4] for v in opts]));self.rays[idx]=opts
        B=bg[self.crop].reshape(-1,3);Y=obs[self.crop].reshape(-1,3)
        active=np.zeros(65536,bool);active[list(self.rays)]=1
        w=np.ones(bg.shape[:2],bool);w[self.crop]=self.safe&~active.reshape(256,256)
        constant=int(loss(bg[w],obs[w]).sum());groups=[]
        for key,pix in sorted(buckets.items()):
            ids=np.array([a for a,_ in pix]);js=np.asarray([v for _,v in pix]);edges=[]
            for l,(c,m) in enumerate(key):
                col=self.data[c][-1][js[:,l]];co=loss(col,Y[ids,None,:]).sum(0)
                edges.append((c,m,co))
            groups.append((int(loss(B[ids],Y[ids]).sum()),edges))
        self.f=Factors(n,constant,groups);return self.f
    def draw(self,states,vs,bg):
        d=np.full(65536,np.inf);o=np.full(65536,-1,'int32');face=np.full(65536,-1,'int8');r=bg[self.crop].copy().reshape(-1,3)
        for c,(s,v,rec) in enumerate(zip(states,vs,self.data)):
            if not s:continue
            ix,_,_,zs,fs,pic=rec;k=(s-1)%3;take=(zs[:,k]<d[ix])&self.safe.flat[ix];idx=ix[take]
            d[idx]=zs[take,k];o[idx]=c;face[idx]=fs[take,k];r[idx]=pic[take,OFF[s]+v]
        full=bg.copy();full[self.crop]=r.reshape(256,256,3);return full,o.reshape(256,256),face.reshape(256,256)
def production(assets,cfg,gains,method):
    geo=Geometry(cfg)
    if len({tuple(c) for c in cfg['cells']})!=len(cfg['cells']):raise ValueError('duplicate cell')
    for cell in cfg['cells']:
        a=Atlas(assets,dict(cfg,cells=[cell],labels=['cell']),gains,method);geo.names=a.names
        ge=a.geo[0];near,far,_=ge[SHAPES[0]];ix=np.flatnonzero(np.isfinite(near))
        dep=np.stack([ge[k][0].ravel()[ix] for k in SHAPES],1);fc=np.stack([ge[k][2].ravel()[ix] for k in SHAPES],1)
        geo.add(ix,near.flat[ix],far.flat[ix],dep,fc,a.pic[0].reshape(16,-1,3)[:,ix,:].transpose(1,0,2).copy(),a.safe)
    return geo
class Factors:
    def __init__(self,n,constant,groups):
        if n<1 or constant<0:raise ValueError('invalid problem')
        self.n=n;self.constant=constant;self.groups=groups;ptr=[0];c=[];m=[];v=[];bg=[]
        for b,edges in groups:
            if len({k for k,_,_ in edges})!=len(edges):raise ValueError('repeated owner')
            bg.append(b)
            for k,a,w in edges:
                if not (0<=k<n and 0<a<=MASK and len(w)==16 and min(w)>=0):raise ValueError('invalid edge')
                c.append(k);m.append(a);v.append(w)
            ptr.append(len(c))
        self.arr=[np.ascontiguousarray(x,dtype=s) for x,s in [(ptr,'int32'),(c,'int32'),(m,'int32'),(v,'int64'),(bg,'int64')]]
        self.alloc=[n,len(groups),*[x.ctypes.data for x in self.arr],constant]
        lib=ct.CDLL(str(HERE/'libhouse.so'));self.ex=lib.hs_exact;self.bd=lib.hs_bounds
        base=[ct.c_int,ct.c_int]+[ct.c_void_p]*5+[ct.c_int64]
        self.ex.argtypes=base+[ct.c_void_p]*2;self.ex.restype=ct.c_int64
        self.bd.argtypes=base+[ct.c_void_p]*4;self.bd.restype=None
        self.many=lib.hs_many;self.many.argtypes=base+[ct.c_int,ct.c_void_p,ct.c_void_p];self.many.restype=None
    def complete_scores(self,states):
        x=np.ascontiguousarray(states,'int32')
        if x.ndim!=2 or x.shape[1]!=self.n or not np.all((0<=x)&(x<13)):raise ValueError('invalid scenes')
        y=np.empty(len(x),'int64');self.many(*self.alloc,len(x),x.ctypes.data,y.ctypes.data);return y
    def exact(self,scene):
        assert len(scene)==self.n and all(0<=s<13 for s in scene)
        a=np.ascontiguousarray(scene,'int32');v=np.empty(self.n,'int32');z=self.ex(*self.alloc,a.ctypes.data,v.ctypes.data);return int(z),v.tolist()
    def bounds(self,ds):
        assert len(ds)==self.n and all(0<m<=MASK for m in ds)
        d=np.array(ds,'int32');lohi=np.empty(2,'int64');cv=np.empty((self.n,13),'int64');imp=np.empty(self.n,'int64')
        self.bd(*self.alloc,d.ctypes.data,lohi.ctypes.data,cv.ctypes.data,imp.ctypes.data)
        return int(lohi[0]),int(lohi[1]),cv,imp

"""Independent forward rasterizer. No production camera, model parser, filter, geometry or optimizer imports."""
from itertools import product
from pathlib import Path
import sys
import numpy as np
from scipy.sparse import coo_matrix
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'two_cell'))
from reference import Atlas as _Tiles, MATERIALS
FACES=['south','north','east','west','up','down']
NAMES=['air']+[name for cube,slab in MATERIALS for name in (cube,slab+'[type=bottom,waterlogged=false]',slab+'[type=top,waterlogged=false]')]
SH=[(0,1),(0,.5),(.5,1)]
OFF=np.cumsum([0]+[4 if n=='stone' else 1 for n in NAMES])
def facepoints(face,u,v,l,h):
    one=np.ones_like(u);zero=np.zeros_like(u)
    xyz=[(u,1-v,one),(1-u,1-v,zero),(one,1-v,1-u),(zero,1-v,u),
         (u,one*h,v),(u,one*l,1-v)][face]
    return np.stack(np.broadcast_arrays(*xyz),axis=-1)
def cost(rgb,obs):
    d=np.abs(rgb.astype(np.int32)-obs)
    return np.where(d<=8,d*d,16*d-64).sum(-1,dtype='int32')
def colors(raw,gain):
    q=np.around(4*raw)*.25
    return np.around(np.where(np.isclose(raw,q,rtol=0,atol=1.e-11),q,raw)*gain).clip(0,255).astype('uint8')
def antideriv(h):
    return np.where(h<0,0,np.where(h<1,h*h/2,h-.5))
def pixel_weights(quads,cols,rx,ry):
    """Area via Green's theorem: integrate -clamp(y-y0,0,1) dx along
    each projected TEXEL boundary in a pixel's x interval. No polygon clipping."""
    xmin=np.maximum(rx,np.floor(quads[:,:,0].min(1)).astype(int))
    xmax=np.minimum(rx+256,np.ceil(quads[:,:,0].max(1)).astype(int))
    ymin=np.maximum(ry,np.floor(quads[:,:,1].min(1)).astype(int))
    ymax=np.minimum(ry+256,np.ceil(quads[:,:,1].max(1)).astype(int))
    widths=np.maximum(0,xmax-xmin);sizes=widths*np.maximum(0,ymax-ymin)
    ids=np.repeat(np.arange(len(cols)),sizes);offset=np.arange(len(ids))-np.repeat(sizes.cumsum()-sizes,sizes)
    xs=xmin[ids]+offset%widths[ids];ys=ymin[ids]+offset//widths[ids]
    acc=np.zeros(len(ids))
    for j in range(4):
        a=quads[ids,j];b=quads[ids,(j+1)%4];dx=b[:,0]-a[:,0]
        l=np.maximum(xs,np.minimum(a[:,0],b[:,0]));r=np.minimum(xs+1,np.maximum(a[:,0],b[:,0]))
        slope=(b[:,1]-a[:,1])/np.where(abs(dx)>1e-12,dx,1)
        h0=a[:,1]-ys+(l-a[:,0])*slope;h1=a[:,1]-ys+(r-a[:,0])*slope
        dh=h1-h0;flat=abs(dh)<1e-9
        avg=np.where(flat,np.clip((h1+h0)/2,0,1),(antideriv(h1)-antideriv(h0))/np.where(flat,1,dh))
        acc-=np.sign(dx)*np.maximum(0,r-l)*avg
    areas=np.abs(acc);ok=areas>2e-12
    return coo_matrix((areas[ok],(((ys-ry)*256+xs-rx)[ok],cols[ids[ok]])),shape=(65536,256)).tocsr()

class Painter:
    def __init__(self,assets,cfg):
        self.tiles=_Tiles(assets).texture;self.cells=cfg['cells'];self.eye=np.array(cfg['eye'])
        self.cfg=cfg;self.rx,self.ry,w,h=cfg['working_rectangle'];y,x=np.indices((256,256))
        self.sx=x+self.rx+.5;self.sy=y+self.ry+.5
        self.focal=240/np.tan(np.deg2rad(cfg['vertical_fov']/2))
        self.yaw,self.pitch=np.deg2rad([cfg['yaw'],cfg['pitch']])
        self.data={};self.ge={};self.edge=np.zeros((256,256),'uint8')
        for c,pos in enumerate(self.cells):
            pos=np.array(pos)
            for k,(l,h) in enumerate(SH):
                fid=np.full((256,256),-1,'int8');dep=np.full((256,256),np.inf)
                for f,axis,sign,n in [(0,2,1,1),(1,2,-1,0),(2,0,1,1),(3,0,-1,0),(4,1,1,h),(5,1,-1,l)]:
                    if (self.eye[axis]-pos[axis]-n)*sign<=1e-12:continue
                    v0,v1=(1-h,1-l) if f<4 else (0,1)
                    u=np.array([0,1,1,0]);v=np.array([v0,v0,v1,v1])
                    P=self.project(pos+facepoints(f,u,v,l,h));xy=P[:,:2]
                    # Use winding itself (stable even for narrow projected faces).
                    winding=np.sign(np.cross(np.r_[xy[1]-xy[0],0],np.r_[xy[2]-xy[1],0])[2])
                    # Evaluate edge distances with that winding, independently of any other face.
                    ds=np.array([winding*((b[0]-a[0])*(self.sy-a[1])-(b[1]-a[1])*(self.sx-a[0]))/np.linalg.norm(b-a)
                                 for a,b in zip(xy,np.roll(xy,-1,axis=0))])
                    closed=ds.min(0)>=-1e-8;edge=closed&(ds.min(0)<1e-8);self.edge[edge]|=1
                    if not closed.any():continue
                    T=np.c_[xy[:3],np.ones(3)]
                    K=np.linalg.solve(T,np.c_[u[:3]*16,v[:3]*16,np.ones(3)]/P[:3,2,None])
                    rr,cc=np.where(closed);ab=np.c_[self.sx[closed],self.sy[closed],np.ones(len(rr))]@K
                    self.edge[rr[ab[:,2]<=.5*(abs(K[0,2])+abs(K[1,2]))+1e-13],
                              cc[ab[:,2]<=.5*(abs(K[0,2])+abs(K[1,2]))+1e-13]]|=2
                    Z=1/ab[:,2];dep[closed]=Z;fid[closed]=f
                    vv,uu=np.mgrid[int(v0*16):int(v1*16),0:16];uvcol=(16*vv+uu).ravel()
                    tu=(uu.ravel()[:,None]+u)/16
                    tv=(vv.ravel()[:,None]+np.array([0,0,1,1]))/16
                    tile=self.project(pos+facepoints(f,tu,tv,l,h))[:,:,:2]
                    mat=pixel_weights(tile,uvcol,self.rx,self.ry)[(rr*256+cc)]
                    den=np.array(mat.sum(1)).ravel()
                    self.data[c,k,f]=rr,cc,ab[:,:2]/ab[:,2,None],mat,den
                self.ge[c,k]=fid,dep
    def project(self,pts):
        x,y,z=np.moveaxis(pts-self.eye,-1,0);a,b=self.yaw,self.pitch
        side=-np.cos(a)*x-np.sin(a)*z;front=np.cos(a)*z-np.sin(a)*x
        depth=front*np.cos(b)-y*np.sin(b)
        if (depth<=1e-9).any():raise ValueError('reference near plane')
        top=y*np.cos(b)+front*np.sin(b)
        return np.stack((320+self.focal*side/depth,240-self.focal*top/depth,depth),axis=-1)
    def layers(self,gains,method):
        """Independently expanded locked 13-state texture net, including four stone recipes."""
        self.mask=self.edge==0
        for fid,_ in self.ge.values():
            for f,l in enumerate(FACES):
                if l not in gains:self.mask &= fid!=f
        n=len(self.cells);self.rgb=np.zeros((n,16,256,256,3),'uint8')
        for (c,k,f),(rr,cc,uv,w,den) in self.data.items():
            if FACES[f] not in gains:continue
            for fam,(material,_) in enumerate(MATERIALS):
                s=1+3*fam+k;tex=self.tiles[material]
                for j in range(OFF[s+1]-OFF[s]):
                    halfturn=j>=2 and f>=4;mirror=(j%2==1)^halfturn
                    if method=='footprint':
                        t=tex[::-1] if halfturn else tex;t=t[:,::-1] if mirror else t
                        raw=(w@t.reshape(256,3))/np.maximum(den[:,None],1e-15)
                    else:
                        xy=uv.copy()
                        if mirror:xy[:,0]=16-xy[:,0]
                        if halfturn:xy[:,1]=16-xy[:,1]
                        a,b=np.floor(np.where(abs(xy-np.rint(xy))<1e-9,np.rint(xy),xy)).astype(int).clip(0,15).T
                        raw=tex[b,a]
                    self.rgb[c,OFF[s]+j,rr,cc]=colors(raw,np.asarray(gains[FACES[f]]))
        return self
    def draw(self,world,bg,observed=None,variants=None):
        d=np.full((256,256),np.inf);own=np.zeros(d.shape,'uint8');faces=np.full(d.shape,-1,'int8')
        for c,s in enumerate(world):
            if s:
                f,z=self.ge[c,(s-1)%3];take=z<d;d[take]=z[take];own[take]=c+1;faces[take]=f[take]
        rgb=bg.copy();chosen=[]
        for c,s in enumerate(world):
            hit=own==c+1;options=self.rgb[c,OFF[s]:OFF[s+1]]
            v=0 if observed is None else min(range(len(options)),key=lambda i:int(cost(options[i][hit&self.mask],observed[hit&self.mask]).sum()))
            if variants is not None:v=variants[c]
            chosen.append(v);rgb[hit]=options[v][hit]
        return rgb,own,faces,d,chosen

"""Fixed camera; translated south faces, with a conservative material-independent geometry guard."""
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"footprint"))
from sampler import axis_weights, four, CAMERA
from experiment import check_code as check_footprint

read,write,sha=four.read,four.write,four.sha
BOARD=HERE/"camera.json"
PROFILE=read(BOARD)
CELLS=[tuple(p) for p in PROFILE["cells"]]
LABELS=PROFILE["labels"]
RX,RY,W,H=PROFILE["working_rectangle"]
RECT=np.s_[RY:RY+H,RX:RX+W]
SHAPES=((0,16),(0,8),(8,16))
FULL=(1<<13)-1

def frame(path):
    w,h,data=four.FACE.png_read(path)
    if (w,h)!=(640,480):raise ValueError("expected an original 640x480 opaque RGB8/RGBA8 PNG")
    return np.array(data,np.uint8).reshape(h,w,3)

def geometry(pos,shape):
    x,y,z=pos;lo,hi=shape;d=3-z
    if not 0<d<254:raise ValueError("cell behind camera/outside depth representation")
    # Pinhole pixel centers in half pixels; box limits times 480, in camera coordinates.
    a,b=480*x-240,480*x+240
    e,f=480*(y-81)+30*lo-240,480*(y-81)+30*hi-240
    # All eight projected corners must be inside the working rectangle. Outside
    # it, every legal world predicts the measured plate and still pays its loss.
    for t in (d,d+1):
        if min(a,b)<(2*RX-640)*t or max(a,b)>(2*(RX+W)-640)*t or e<(480-2*(RY+H))*t or f>(480-2*RY)*t:
            raise ValueError("working rectangle does not enclose candidate")
    dy,dx=np.ogrid[RY:RY+H,RX:RX+W]
    dx=2*dx+1-640;dy=479-2*dy
    south=(a<dx*d)&(dx*d<b)&(e<dy*d)&(dy*d<f)
    # Exact closed ray/AABB overlap on [d,d+1]. No zero denominator in this even viewport.
    # Every lower rational endpoint must be <= every upper endpoint.
    x0=np.minimum(a*np.sign(dx),b*np.sign(dx));x1=np.maximum(a*np.sign(dx),b*np.sign(dx))
    y0=np.minimum(e*np.sign(dy),f*np.sign(dy));y1=np.maximum(e*np.sign(dy),f*np.sign(dy))
    ax,ay=abs(dx),abs(dy)
    overlap=(x0<=(d+1)*ax)&(x1>=d*ax)&(y0<=(d+1)*ay)&(y1>=d*ay)&(x0*ay<=y1*ax)&(y0*ax<=x1*ay)
    return south,overlap & ~south

def layer(pos,shape,uv,texture,gain,method,hit):
    x,y,z=pos;lo,hi=shape;d=3-z
    u,v,U,V=uv;top,bot=15*(16-hi),15*(16-lo)
    xx=120-240*x+(np.arange(RX,RX+W+1)-320)*d
    yy=120+240*(y-81)+(np.arange(RY,RY+H+1)-240)*d
    pic=np.zeros((H,W,3),np.uint8)
    rows,cols=np.nonzero(hit)
    if not len(rows):return pic
    if method=="nearest":
        # Exact center UV, half-open lower texel convention, same level-0 point sampler.
        i=(u*480+(xx[cols]+xx[cols+1])*(U-u))//480
        j=(v*2*(bot-top)+(yy[rows]+yy[rows+1]-2*top)*(V-v))//(2*(bot-top))
        raw=texture[j.clip(0,15),i.clip(0,15)]
    elif method=="footprint":
        wx=axis_weights(xx,0,240,u,U);wy=axis_weights(yy,top,bot,v,V)
        xs,ix=np.unique(cols,return_inverse=True);ys,iy=np.unique(rows,return_inverse=True)
        wx,wy=wx[xs],wy[ys];area=wy.sum(1)[iy]*wx.sum(1)[ix]
        if (area<=0).any():raise ValueError("owned pixel has no face footprint")
        sums=np.einsum("yj,jic,xi->yxc",wy,texture.astype(np.int64),wx,optimize=True)
        raw=sums[iy,ix]/area[:,None]
    else:raise ValueError("unknown sampler")
    pic[rows,cols]=np.rint(raw*gain).clip(0,255)
    return pic

class Atlas:
    def __init__(self,assets,gain,method,cells=CELLS):
        recipes=dict(four.FACE.candidates(four.FACE.Assets(assets)))
        self.names=list(recipes)
        self.off=np.array([0]+list(np.cumsum([max(len(r),1) for r in recipes.values()])),np.int32)
        if len(self.names)!=13 or self.off[-1]!=16:raise ValueError("unexpected state ledger")
        self.safe=np.ones((H,W),bool);self.z=np.zeros((len(cells),13,H,W),np.uint8)
        self.pic=np.zeros((len(cells),16,H,W,3),np.uint8)
        for c,pos in enumerate(cells):
            masks={}
            for shape in SHAPES:
                hit,bad=geometry(pos,shape);masks[shape]=hit;self.safe &= ~bad
            for s,rs in enumerate(recipes.values()):
                for k,(shape,uv,tex) in enumerate(rs):
                    hit=masks[shape];self.z[c,s,hit]=3-pos[2]
                    self.pic[c,self.off[s]+k]=layer(pos,shape,uv,tex,gain,method,hit)
    def render(self,states,bg,obs):
        own=np.zeros((H,W),np.uint8);depth=np.full((H,W),255,np.uint8)
        for c,s in enumerate(states):
            z=self.z[c,s];m=(z!=0)&(z<depth)&self.safe
            own[m]=c+1;depth[m]=z[m]
        pred=bg.copy();variants=[]
        for c,s in enumerate(states):
            m=own==c+1
            pics=self.pic[c,self.off[s]:self.off[s+1]]
            costs=[four.raw_loss(im[m],obs[m],np.ones(m.sum(),np.uint8)) for im in pics]
            v=int(np.argmin(costs));variants.append(v);pred[m]=pics[v][m]
        depth[own==0]=0
        return pred,own,depth,variants

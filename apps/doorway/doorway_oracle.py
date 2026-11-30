"""Independent screen-space oracle and synthetic fixture generator. No matcher or search imports."""
from itertools import product
from pathlib import Path
import sys
import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"two_cell"))
from reference import Atlas as Tiles, CATALOG, MATERIALS, estimate_gain

NAMES=["air"]+[name for cube,slab in MATERIALS for name in
               (cube,slab+"[type=bottom,waterlogged=false]",slab+"[type=top,waterlogged=false]")]
ALL=(1<<13)-1
# No truth is in the geometry/profile file. Fixtures and Part 2 audit roles only.
OPEN=(10,10,10,1,0,1,1,0,1,1)
BLOCKED=(10,10,10,1,7,1,1,0,1,12)
SCRAMBLE=(0,12,4,2,7,9,0,6,1,10)
RECT=np.s_[112:368,192:448]
YY,XX=np.indices((256,256),dtype=np.int64)
X,Y=XX+192,YY+112

def hull(points):
    pts=sorted(set(points))
    def chain(it):
        out=[]
        for x,y in it:
            while len(out)>=2:
                (a,b),(c,d)=out[-2:]
                if (c-a)*(y-b)>(d-b)*(x-a):break
                out.pop()
            out.append((x,y))
        return out
    return chain(pts)[:-1]+chain(reversed(pts))[:-1]

def polygon(points,scale,strict=False):
    vertices=hull(points);inside=np.ones(X.shape,bool)
    for (x,y),(u,v) in zip(vertices,vertices[1:]+vertices[:1]):
        cross=(u-x)*((2*Y+1)*(scale//2)-y)-(v-y)*((2*X+1)*(scale//2)-x)
        inside &= cross>0 if strict else cross>=0
    return inside

def shape(pos,top,bot):
    x,y,z=pos;d=3-z;scale=2*d*(d+1)
    # Project eight corners and rasterize the convex silhouette rather than intersecting a ray/AABB.
    def corners(t):
        return [(320*scale+(240*x+u)*(scale//t),240*scale+(-240*(y-81)-120+15*v)*(scale//t))
                for u in (-120,120) for v in (top,bot)]
    south=polygon(corners(d),scale,True)
    whole=polygon(corners(d)+corners(d+1),scale)
    # Only for synthetic preview of unsupported faces. z-buffer all positive ray entries.
    to_x=(X+.5-320)/240;to_y=(240-Y-.5)/240
    t0=np.minimum((x-.5)/to_x,(x+.5)/to_x)
    t1=np.minimum((y-81.5+(16-bot)/16)/to_y,(y-81.5+(16-top)/16)/to_y)
    entry=np.where(whole,np.maximum(np.maximum(t0,t1),d),np.inf)
    return south,whole,entry

def paint(tex,pos,top,bot,gain,method,mirrored=False):
    x,y,z=pos;d=3-z
    # Draw the actual texels FORWARD as 15x15 subpixel tiles. Pixel corners and
    # texel boundaries are integers in this 1/d-screen-pixel grid, even for d=6.
    x0=128*d+240*x-120;y0=128*d-240*(y-81)-120+15*top
    x1=x0+240;y1=y0+15*(bot-top)
    l,r=x0//d,(x1+d-1)//d;t,b=y0//d,(y1+d-1)//d
    tile=np.zeros(((b-t)*d,(r-l)*d,3),np.uint8);a=np.zeros(tile.shape[:2],bool)
    sy,sx=y0-t*d,x0-l*d;rect=np.s_[sy:sy+y1-y0,sx:sx+240]
    tile[rect]=tex[top:bot].repeat(15,0).repeat(15,1);a[rect]=True
    if method=="footprint":
        total=tile.reshape(b-t,d,r-l,d,3).sum((1,3))
        count=a.reshape(b-t,d,r-l,d).sum((1,3)).clip(1,None)
        raw=total/count[...,None]
    elif method=="nearest":
        # At even depth a pixel center can lie exactly on a UV boundary.
        # Increasing U picks the bin to its right; decreasing U picks its left.
        col=d//2-int(mirrored and d%2==0)
        raw=tile[d//2::d,col::d]
    else:raise ValueError("unknown reference sampler")
    rgb=np.zeros((256,256,3),np.uint8)
    rgb[t:b,l:r]=np.rint(raw*gain).clip(0,255).astype(np.uint8)
    return rgb

class Painter:
    def __init__(self,assets,cells,gain,method):
        self.tiles=Tiles(assets);self.cells=cells;self.gain=gain
        self.safe=np.ones(X.shape,bool);self.geom={};self.shapes={};self.pics={}
        for c,pos in enumerate(cells):
            for top,bot in ((0,16),(8,16),(0,8)):
                s,w,d=shape(pos,top,bot);self.geom[c,top,bot]=(s,w,d);self.safe &= ~(w & ~s)
            for k in range(1,13):
                mat,top,bot=CATALOG[NAMES[k]]
                self.shapes[c,k]=self.geom[c,top,bot]
                tex=self.tiles.texture[mat]
                self.pics[c,k]=[paint(tex[:,::-1] if flip else tex,pos,top,bot,gain,method,flip)
                                for flip in ((False,True) if NAMES[k]=="stone" else (False,))]
    def draw(self,states,plate,flipped=()):
        pic=plate.copy();owner=np.zeros(X.shape,np.uint8);depth=np.full(X.shape,np.inf)
        for c,s in enumerate(states):
            if not s:continue
            front,whole,entry=self.shapes[c,s];see=whole & (entry<depth)
            tex=self.tiles.texture[CATALOG[NAMES[s]][0]]
            # Out-of-contract side/underside color is for illustration only.
            # All potentially affected rays are excluded regardless of the fitted world.
            pic[RECT][see & ~front]=np.rint(tex.mean((0,1))*self.gain*.84).clip(0,255)
            mask=see&front;pic[RECT][mask]=self.pics[c,s][int(c in flipped)][mask]
            owner[see]=c+1;depth[see]=entry[see]
        return pic,owner

def fixtures(assets,cells,dest):
    dest.mkdir(parents=True,exist_ok=False)
    y,x=np.indices((480,640));floor=y>=360
    sky=np.stack((119+55*y//480,165+41*y//480,211+30*y//480),-1)
    ground=np.stack((119+(y-360)//10+4*((x//50)%2),128+(y-360)//12,105+(y-360)//14),-1)
    plate=np.where(floor[...,None],ground,sky).clip(0,255).astype(np.uint8)
    tiles=Tiles(assets);oak=plate.copy()
    oak[200:280,280:360]=np.rint(tiles.texture["oak_planks"]*np.array([.81,.76,.84])).repeat(5,0).repeat(5,1)
    gain=estimate_gain(tiles,oak[192:288,272:368])
    p=Painter(assets,cells,gain,"footprint")
    def save(name,im):Image.fromarray(im).save(dest/(name+".png"),compress_level=1)
    save("empty",plate);save("oak",oak);save("empty_end",plate)
    for name,truth in (("open",OPEN),("blocked",BLOCKED),("scramble",SCRAMBLE)):
        rgb,own=p.draw(truth,plate)
        if name=="scramble":
            other,_=p.draw(truth,plate,flipped=(4,))
            use=(own==5)&(X<320);rgb[RECT][use]=other[RECT][use]
            rgb[40,40]=[220,97,62]  # fixed background-only loss must survive decomposition
        save(name,rgb)
    return gain

def channel_cost(rgb,obs):
    a=np.abs(rgb.astype(np.int32)-obs)
    return np.where(a<=8,a*a,16*a-64).sum(-1,dtype=np.int64)

class IndependentTables:
    """Exhaust every coherent assignment within each connected scored-ray component.
    Every ray's possible owners lie in ONE component; coherent variants never span components.
    Tensor addition over the Cartesian product gives exact reductions on ANY domain box.
    """
    def __init__(self,p,plate,obs,limit=30000):
        masks=[np.any([p.shapes[c,s][0] for s in range(1,13)],axis=0)&p.safe for c in range(len(p.cells))]
        components=[];waiting=set(range(len(masks)))
        while waiting:
            group={min(waiting)};waiting-=group
            while True:
                nxt={c for c in waiting if any(np.any(masks[c]&masks[k]) for k in group)}
                if not nxt:break
                group|=nxt;waiting-=nxt
            components.append(sorted(group))
        self.tables=[];self.n=len(masks);covered=np.logical_or.reduce(masks)
        valid=np.ones(plate.shape[:2],bool);valid[RECT]=p.safe & ~covered
        self.constant=int(channel_cost(plate[valid],obs[valid]).sum())
        for cs in components:
            if 13**len(cs)>limit:raise ValueError("independent component exceeds declared exhaustive budget")
            keep=np.logical_or.reduce([masks[c] for c in cs]); bgerr=channel_cost(plate[RECT][keep],obs[RECT][keep])
            # Rear-to-front painting. Cache per ownership mask and per-state variant sums;
            # all pixels of one owned face must use the SAME variant.
            hit={};errors={}
            for j,c in enumerate(cs):
                hit[j,0]=np.zeros(len(bgerr),bool)
                for s in range(1,13):
                    hit[j,s]=p.shapes[c,s][0][keep]
                    errors[j,s]=[channel_cost(img[keep],obs[RECT][keep]) for img in p.pics[c,s]]
            kinds=lambda s: 0 if s==0 else 1+(s-1)%3
            order=sorted(range(len(cs)),key=lambda j:p.cells[cs[j]][2]) # rear first
            cache={};table=np.empty((13,)*len(cs),np.int64)
            for states in product(range(13),repeat=len(cs)):
                key=tuple(map(kinds,states))
                if key not in cache:
                    own=np.full(len(bgerr),-1,np.int8)
                    for j in order:own[hit[j,states[j]]]=j
                    cache[key]=(int(bgerr[own<0].sum()),[
                        {s:min(int(e[own==j].sum()) for e in errors[j,s])
                         for s in range(1,13) if kinds(s)==key[j]} for j in range(len(cs))])
                b,sums=cache[key];table[states]=b+sum(sums[j][s] for j,s in enumerate(states) if s)
            self.tables.append((cs,table))
    def extrema(self,domains):
        lo=hi=self.constant
        for cs,tab in self.tables:
            ix=np.ix_(*[[s for s in range(13) if domains[c]>>s&1] for c in cs])
            a=tab[ix];lo+=int(a.min());hi+=int(a.max())
        return lo,hi
    def optima(self,domains):
        best=self.constant;parts=[];gaps=[]
        for cs,tab in self.tables:
            vals=[[s for s in range(13) if domains[c]>>s&1] for c in cs]
            a=tab[np.ix_(*vals)];m=int(a.min());best+=m
            parts.append((cs,[tuple(vals[j][i] for j,i in enumerate(ii)) for ii in np.argwhere(a==m)]))
            more=a[a>m]
            if len(more):gaps.append(int(more.min())-m)
        return best,parts,min(gaps) if gaps else None

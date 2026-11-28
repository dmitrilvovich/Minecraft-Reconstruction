"""Independent reference: slab interval casting and rectangle painting; no production optimizer imports."""
import argparse
from itertools import product
from pathlib import Path
import sys
import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'two_cell'))
from reference import Atlas, CATALOG, MATERIALS, GAIN, estimate_gain, read_crop

NAMES=['air']+[s for cube,slab in MATERIALS for s in (cube,slab+'[type=bottom,waterlogged=false]',slab+'[type=top,waterlogged=false]')]
LOC=[(0,0),(0,-4),(-1,-10),(1,-10)]  # Minecraft x,z; standing eye is (.5,.5,4) relative to y=81
GROUP=[[0], [1,4,7,10], [2,5,8,11], [3,6,9,12]]
KINDS=[next(k for k,states in enumerate(GROUP) if s in states) for s in range(13)]
LAYERED=(6,2,10,4)
HIDDEN=(4,8,1,10)
CLEAR=(0,0,7,6)
TRAP=(0,10,6,2)
SH=(96,96)

class Painter:
    def __init__(self,atlas,gain):
        self.hit={};self.pic={}
        y,x=np.indices(SH)
        dx=(x+0.5-48)/240;dy=(48-y-0.5)/240
        for c,(world_x,z) in enumerate(LOC):
            d=3-z
            # Ratio of integer pixel-center expressions: decide the texture bin without floats.
            tx=((240-480*world_x+(2*x-95)*d)*16)//480
            ty=((240+(2*y-95)*d)*16)//480
            for k,(lo,hi) in enumerate([(0,0),(0,1),(0,0.5),(0.5,1)]):
                x0=(world_x-0.5)/dx;x1=(world_x+0.5)/dx
                y0=(lo-0.5)/dy;y1=(hi-0.5)/dy
                entry=np.maximum(d,np.maximum(np.minimum(x0,x1),np.minimum(y0,y1)))
                leave=np.minimum(d+1,np.minimum(np.maximum(x0,x1),np.maximum(y0,y1)))
                m=(entry<leave) if k else np.zeros(SH,bool)
                if np.any(entry[m]!=d): raise ValueError('unsupported non-south surface in independent caster')
                assert np.all((tx[m]>=0)&(tx[m]<16)&(ty[m]>=0)&(ty[m]<16))
                self.hit[c,k]=m
            for s in range(1,13):
                mat=CATALOG[NAMES[s]][0];k=KINDS[s]
                m=self.hit[c,k];variants=[]
                for flip in ([False,True] if NAMES[s]=='stone' else [False]):
                    raw=atlas.texture[mat][ty[m],(15-tx[m]) if flip else tx[m]]
                    patch=np.zeros((*SH,3),np.uint8);patch[m]=np.rint(raw*gain).clip(0,255).astype(np.uint8)
                    variants.append(patch)
                self.pic[c,s]=variants

    def owners(self,kinds):
        own=np.zeros(SH,np.uint8)
        for c in (3,2,1,0):own[self.hit[c,kinds[c]]]=c+1
        return own

    def draw(self,bg,states,variants=(0,0,0,0)):
        own=self.owners([KINDS[s] for s in states]);rgb=bg.copy()
        for c,s in enumerate(states):
            if s:
                m=own==c+1;rgb[m]=self.pic[c,s][variants[c]%len(self.pic[c,s])][m]
        return rgb,own

def pixel_loss(rgb,obs,w):
    a=np.abs(rgb.astype(float)-obs)
    rho=np.where(a<=8,a*a/2,8*(a-4))
    # Widen BEFORE multiplying by two: a grayscale weight can be as large as 255.
    return (rho.sum(axis=-1)*w*2).astype(np.int64)

def exhaustive(painter,bg,obs,w):
    """Visit each of 13^4 assignments once, batched only by its four known shapes.
    Paint ownership from scratch per shape tuple; minimize each coherent variant
    over its whole visible mask. Never use the search's ray groups, bounds or costs."""
    p={k:np.array([pixel_loss(rgb,obs,w) for rgb in vs]) for k,vs in painter.pic.items()}
    exterior=pixel_loss(bg,obs,w);table=np.full((13,)*4,-1,np.int64)
    for kinds in product(range(4),repeat=4):
        owner=painter.owners(kinds)
        values=exterior[owner==0].sum()
        for c,kind in enumerate(kinds):
            m=owner==c+1
            costs=[p[c,s][:,m].sum(axis=1).min() if s else 0 for s in GROUP[kind]]
            dims=[1]*4;dims[c]=len(costs)
            values=values+np.array(costs,np.int64).reshape(dims)
        table[np.ix_(*(GROUP[k] for k in kinds))]=values
    assert table.size==28561 and np.all(table>=0)
    return table

def fixtures(assets,out):
    out.mkdir(exist_ok=True,parents=True)
    atlas=Atlas(assets);paint=Painter(atlas,GAIN)
    y,x=np.indices((480,640))
    frame=np.stack((142+x//40,173+y//32,213+(x+y)//64),axis=-1).astype(np.uint8)
    bg=frame[192:288,272:368];Image.fromarray(frame).save(out/'empty.png')
    def save(name,pic):
        im=frame.copy();im[192:288,272:368]=pic;Image.fromarray(im).save(out/(name+'.png'))
    def render(states,vs=(0,0,0,0)):return paint.draw(bg,states,vs)
    y,x=np.indices(SH)
    save('oak',render((1,0,0,0))[0]);save('hidden',render(HIDDEN)[0])
    save('clear',render(CLEAR,(0,0,1,0))[0]);save('trap',render(TRAP)[0])
    layered,own=render(LAYERED)
    shift=(((x+2*y)%5)-2)*((3*x+y)%7==0)*(own!=0)
    save('layered',(layered.astype(int)+shift[:,:,None]).clip(0,255).astype(np.uint8))
    # Several rays through the same A cell demand incompatible material states.
    rival=render((12,2,10,4))[0];mix=layered.copy()
    collide=(own==1)&(((x//4+y//6)%2)==0);mix[collide]=rival[collide];save('conflict',mix)
    # Separate variant-coherence test: a per-pixel mix of the two stone presentations.
    s=render((7,0,0,0))[0];t=render((7,0,0,0),(1,0,0,0))[0]
    s[:,:48]=t[:,:48];save('variant-conflict',s)
    central=np.ones(SH,np.uint8);central[32:64,32:64]=64
    Image.fromarray(central).save(out/'central-weights.png')
    Image.fromarray(np.zeros(SH,np.uint8)).save(out/'zero-weights.png')
    save('black',np.zeros_like(bg))
    Image.fromarray(np.full(SH,255,np.uint8)).save(out/'max-weights.png')
    mixed=np.full(SH,255,np.uint8);mixed[:48]=0;mixed[48:,:40]=3
    Image.fromarray(mixed).save(out/'lower-weights.png')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('assets',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();fixtures(a.assets,a.out)

"""Independent synthetic painter and exhaustive oracle for this one camera (no production imports)."""
import argparse
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image

# Screen-space construction: fx=240 and the two south faces are at depths 3 and 5.
# Each 16x16 texture texel covers a 5x5 (front) or 3x3 (rear) square.
MATERIALS = [('oak_planks','oak_slab'), ('spruce_planks','spruce_slab'),
             ('stone','stone_slab'), ('stone_bricks','stone_brick_slab')]
CATALOG = {'air':None}
for mat,slab in MATERIALS:
    CATALOG[mat] = mat,0,16
    for half,lo,hi in [('top',0,8),('bottom',8,16)]:
        CATALOG[f'{slab}[type={half},waterlogged=false]'] = mat,lo,hi
TOP='spruce_slab[type=top,waterlogged=false]'
BOTTOM='oak_slab[type=bottom,waterlogged=false]'
BRICK_BOTTOM='stone_brick_slab[type=bottom,waterlogged=false]'
GAIN=np.array([0.81,0.76,0.84])

class Atlas:
    def __init__(self,root):
        self.texture={}
        for mat,_ in MATERIALS:
            key='assets/minecraft/textures/block/'+mat+'.png'
            if root.is_dir():
                raw=(root/key).read_bytes()
            else:
                with zipfile.ZipFile(root) as jar: raw=jar.read(key)
            self.texture[mat]=np.array(Image.open(BytesIO(raw)).convert('RGB'))

    @lru_cache(maxsize=128)
    def patch(self,side,state,mirror,gain):
        recipe=CATALOG[state]
        if recipe is None: return None
        mat,y0,y1=recipe
        tile=self.texture[mat][y0:y1]
        if mirror: tile=tile[:,::-1]
        scale=(5,3)[side]
        x=48-8*scale; y=x+y0*scale
        buf=np.rint(tile*np.array(gain)).clip(0,255).astype('uint8')
        return (slice(y,y+scale*(y1-y0)),slice(x,x+scale*16)),buf.repeat(scale,0).repeat(scale,1)

    def draw(self,bg,f,r,gain,flips=(False,False)):
        # Painter's algorithm; different code and representation from the native ray factors.
        pic=bg.copy(); owner=np.zeros(bg.shape[:2],np.uint8)
        for side,state in [(1,r),(0,f)]:
            patch=self.patch(side,state,flips[side],tuple(gain))
            if patch is not None:
                rect, block=patch
                pic[rect]=block;owner[rect]=side+1
        return pic,owner

def read_crop(path):
    return np.array(Image.open(path).convert('RGB').crop((272,192,368,288)))

def estimate_gain(atlas,cal):
    # Known 80x80 rect, eroded by 2 pixels; no geometric mask from matcher.
    raw=atlas.texture['oak_planks'].repeat(5,0).repeat(5,1)[2:78,2:78].astype(float)
    measured=cal[10:86,10:86].astype(float)
    return (raw*measured).sum(axis=(0,1))/(raw*raw).sum(axis=(0,1))

def exhaustive(atlas,bg,obs,gain,w):
    rows={}
    for f in CATALOG:
        for r in CATALOG:
            scores=[]
            # On this south face the four coherent stone cube recipes have only
            # two distinct renders: normal and horizontally mirrored.
            for ff in ([False,True] if f=='stone' else [False]):
                for rr in ([False,True] if r=='stone' else [False]):
                    pic,_=atlas.draw(bg,f,r,gain,(ff,rr))
                    d=np.abs(pic.astype(float)-obs)
                    rho=np.where(d<=8,d*d/2,8*(d-4))
                    twice=2*(w[:,:,None]*rho).sum()
                    assert twice.is_integer()
                    scores.append(int(twice))
            rows[f,r]=min(scores)
    return rows

def fixtures(assets,out):
    atlas=Atlas(assets)
    out.mkdir(parents=True,exist_ok=True)
    # Mild nonuniform plate catches flat-sky or crop-origin substitutions.
    yy,xx=np.indices((480,640))
    frame=np.stack((142+xx//40,173+yy//32,213+(xx+yy)//64),axis=-1).astype(np.uint8)
    Image.fromarray(frame).save(out/'empty.png')
    bg=frame[192:288,272:368]
    def save(name,crop):
        arr=frame.copy(); arr[192:288,272:368]=crop
        Image.fromarray(arr).save(out/(name+'.png'))
    cal,_=atlas.draw(bg,'oak_planks','air',GAIN); save('oak',cal)
    split,own=atlas.draw(bg,TOP,'stone_bricks',GAIN)
    y,x=np.indices((96,96))
    noise=(((y+3*x)%5)-2)*((own!=0) & ((x+y)%3==0))
    save('split',(split.astype(int)+noise[:,:,None]).clip(0,255).astype(np.uint8))
    hidden,_=atlas.draw(bg,'spruce_planks','stone_bricks',GAIN); save('hidden',hidden)
    for name,states,flips in [('rear-only',('air','stone'),(False,True)),
                               ('reverse',(BOTTOM,TOP),(False,False))]:
        im,_=atlas.draw(bg,*states,GAIN,flips);save(name,im)
    # Impossible single-block mixtures: independently letting each pixel pick can fit them.
    mix=hidden.copy(); mix[:,:48]=cal[:,:48];save('incoherent',mix)
    normal,_=atlas.draw(bg,'stone','air',GAIN)
    mirror,_=atlas.draw(bg,'stone','air',GAIN,(True,False))
    normal[:,48:]=mirror[:,48:];save('mixed-variant',normal)
    # Fixed in crop coordinates, independent of the target/true ownership.
    w=np.ones((96,96),np.uint8);w[:,:48]=3;w[48:]=0
    for name,mask in [('weights-upper',w),('weights-zero',w*0),('weights-max',np.full_like(w,255))]:
        Image.fromarray(mask).save(out/(name+'.png'))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('assets',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();fixtures(a.assets,a.out)

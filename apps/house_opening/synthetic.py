"""Produce prospective *synthetic* F2 equivalents using the independent screen-space painter."""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'up_opening'), str(HERE.parents[1]/'experiments/small_house_preflight')]
from preflight import board, house
from synthetic_gate import LIGHT, POSES, plate, Painter, CROP


def generate(assets, dest):
    dest.mkdir(parents=True, exist_ok=False)
    def save(name, rgb):
        Image.fromarray(rgb).save(dest/(name+'.png'))
    for i,(face,(eye,yaw,pitch)) in enumerate(POSES.items()):
        cfg=dict(board([[0,81,0]]), eye=eye, yaw=yaw, pitch=pitch)
        p=Painter(assets,cfg).layers({face:LIGHT[face]},'nearest')
        bg=plate(i);save('empty_'+face,bg)
        oak=bg.copy();oak[CROP]=p.draw([1],bg[CROP])[0];save('oak_'+face,oak)
    cells=[(x,y,z) for y in range(80,86) for z in range(-2,3) for x in range(-2,3)]
    a=[house(*pos) for pos in cells];b=list(a)
    for pos in [(0,81,2),(0,82,2)]:b[cells.index(pos)]=10
    eave=[{(1,84,2):4,(2,84,2):5}.get(pos,0) for pos in cells]
    bg=plate(5);save('empty_house',bg);save('empty_end',bg)
    worlds={'a':a,'b':b,'roof_control':eave}
    ims={k:bg.copy() for k in worlds}
    depth={k:np.full((256,256),np.inf) for k in worlds}
    for start in range(0,len(cells),5):
        p=Painter(assets,board(cells[start:start+5])).layers(LIGHT,'footprint')
        for k,states in worlds.items():
            seg=states[start:start+5]
            rgb,_,_,z,_=p.draw(seg,bg[CROP])
            take=z<depth[k];ims[k][CROP][take]=rgb[take];depth[k][take]=z[take]
    for k,pic in ims.items():
        save(k,pic)
        if k in ('a','b'):save(k+'_repeat',pic)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('assets','out'):p.add_argument('--'+n,type=Path,required=True)
    v=p.parse_args();generate(v.assets,v.out)

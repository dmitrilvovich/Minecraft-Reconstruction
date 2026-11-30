"""Synthetic photos only: forward-projected texels, not samples from the matcher."""
import numpy as np
from PIL import Image
from screen_oracle import Painter
from faces_run import BOARDS,board,calib_board
from faces_audit import TRUTH
# Intentionally distinct test light in opposing directions. These constants do
# not describe Minecraft, are not a calibration fallback and are never used by solve.
LIGHT=dict(south=[.81,.76,.84],north=[.77,.83,.79],east=[.58,.64,.69],
           west=[.66,.61,.57],up=[.96,.92,.99],down=[.47,.52,.49])
def plate(i=0):
    y,x=np.indices((480,640))
    return np.stack((135+y//10+i,185+x//24-i,228+(x+y)//70),-1).astype('uint8')
def save(path,pic):Image.fromarray(pic).save(path,compress_level=6)
def create(assets,d):
    d.mkdir(parents=True,exist_ok=False)
    for i,(f,g) in enumerate(LIGHT.items()):
        p=Painter(assets,calib_board(f)).layers({f:g},'nearest')
        bg=plate(i);out=bg.copy();cr=np.s_[112:368,192:448]
        out[cr]=p.draw([1],bg[cr])[0]
        save(d/('empty_'+f+'.png'),bg);save(d/('oak_'+f+'.png'),out)
    p=Painter(assets,board('oblique')).layers(LIGHT,'footprint');bg=plate(6)
    save(d/'empty_oblique.png',bg);save(d/'empty_end.png',bg)
    for n,states in TRUTH.items():
        out=bg.copy();out[cr]=p.draw(states,bg[cr],variants=[0,3,0] if n=='overhang' else [0]*3)[0];save(d/(n+'.png'),out)

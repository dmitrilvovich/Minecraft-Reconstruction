"""Independent synthetic camera frames. This module is never used in blind inference."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'faces'))
from screen_oracle import Painter

# Arbitrary synthetic illumination, not Minecraft calibration or a real-data fallback.
LIGHT = {'south':[.81,.76,.84], 'east':[.58,.64,.69],
         'down':[.47,.52,.49], 'up':[.96,.91,1.03]}
POSES = {'south':([.5,81.5,4.0],180,0), 'east':([4.0,81.5,.5],90,0),
         'down':([.5,78.0,.5],180,-90), 'up':([.5,85.0,.5],180,90)}
CROP = np.s_[112:368,192:448]


def plate(i):
    y,x = np.indices((480,640))
    return np.stack((127+y//11+i,174+x//22-i,215+(x+y)//73),axis=-1).astype('uint8')


def create(assets,out):
    out.mkdir(parents=True,exist_ok=False)
    def save(name,im):
        Image.fromarray(im).save(out/(name+'.png'))
    cfg=json.loads((HERE/'board.json').read_text())
    for i,(f,(eye,yaw,pitch)) in enumerate(POSES.items()):
        p=Painter(assets,dict(cfg,cells=[[0,81,0]],eye=eye,yaw=yaw,pitch=pitch)).layers({f:LIGHT[f]},'nearest')
        bg=plate(i);save('empty_'+f,bg);o=bg.copy()
        o[CROP]=p.draw([1],bg[CROP])[0];save('oak_'+f,o)
    bg=plate(5);save('empty_view',bg);save('empty_end',bg)
    states=json.loads((HERE/'placements.json').read_text())
    # Independent polygon rasterizer, not a render from the inverse model or fitted gains.
    targets={k:bg.copy() for k in states};depth={k:np.full((256,256),np.inf) for k in states}
    for start in range(0,len(cfg['cells']),4):
        p=Painter(assets,dict(cfg,cells=cfg['cells'][start:start+4])).layers(LIGHT,'footprint')
        for k,w in states.items():
            seg=w[start:start+4]
            rgb,_,_,dd,_=p.draw(seg,bg[CROP],variants=[3 if v==7 else 0 for v in seg])
            use=dd<depth[k];targets[k][CROP][use]=rgb[use];depth[k][use]=dd[use]
    for k,v in targets.items():save(k,v);save(k+'_repeat',v)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('assets','out'):p.add_argument('--'+k,required=True,type=Path)
    v=p.parse_args();create(v.assets,v.out)

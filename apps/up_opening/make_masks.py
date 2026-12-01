"""Build candidate-only masks from every possible geometric first hit; no observations or gains."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'faces'))
from render import Camera, SHAPES
from models import ORDER


def masks(cfg):
    cam=Camera(cfg)
    flags=np.zeros((256,256),np.uint8)
    possible=np.zeros_like(flags)
    for cell in cfg['cells']:
        cam.enclose(cell)
        for shape in SHAPES:
            _,_,f,bad=cam.geometry(cell,shape)
            flags|=bad
            for i in range(6):possible[f==i]|=1<<i
    result={}
    for name,dirs in [('three',('south','east','down')),('four',('south','east','down','up'))]:
        unsafe=sum(1<<k for k,d in enumerate(ORDER) if d not in dirs)
        m=np.ones((480,640),bool);m[cam.crop]=(flags==0)&((possible&unsafe)==0)
        result[name]=m
    return result


def digest(m):
    return hashlib.sha256(np.ascontiguousarray(m,dtype=np.uint8).tobytes()).hexdigest()


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    for name,m in masks(json.loads((HERE/'board.json').read_text())).items():
        Image.fromarray(m.astype('uint8')*255).save(a.out/(name+'.png'))
        print(name,int(m.sum()),digest(m))

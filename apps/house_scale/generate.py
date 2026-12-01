"""Only the independent fixture generator reads the house's generating states."""
from pathlib import Path
import argparse,json,sys
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/'faces'))
def dump(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
sys.path.insert(0,str(HERE.parents[1]/'experiments/small_house_preflight'))
from preflight import house,board
from fixtures import LIGHT,plate
from screen_oracle import Painter,NAMES
STAGES=('wall','corner','shell','house')
def cells(stage):
    return [(x,y,z) for y in range(80,86) for z in range(-2,3) for x in range(-2,3) if
            (stage=='house' or stage=='shell' and (x>=1 or z>=1) or
             81<=y<=83 and (z==2 or stage=='corner' and x==2))]
def generate(assets,out):
    out.mkdir(parents=True,exist_ok=False)
    for stage in STAGES:
        cc=cells(stage);cfg=board(cc);states=[house(*xy) for xy in cc];bg=plate(0);cr=np.s_[112:368,192:448]
        target=bg.copy();d=np.full((256,256),np.inf);owner=np.full((256,256),-1,'int32')
        for i in range(0,len(cc),5):
            pp=Painter(assets,board(cc[i:i+5])).layers(LIGHT,'footprint');pic,own,_,dist,_=pp.draw(states[i:i+5],bg[cr])
            hit=dist<d;target[cr][hit]=pic[hit];owner[hit]=own[hit].astype(int)+i-1;d[hit]=dist[hit]
        p=out/stage/'input';p.mkdir(parents=True)
        dump(p/'board.json',cfg);dump(p/'gains.json',{k:LIGHT[k] for k in ['south','east','down']});Image.fromarray(target).save(p/'target.png');Image.fromarray(bg).save(p/'empty.png')
        dump(out/stage/'truth.json',{'states':states,'ledger':NAMES,'synthetic_generator_light':LIGHT})
        print(stage,len(cc),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--assets',required=True,type=Path);a.add_argument('--out',required=True,type=Path);v=a.parse_args();generate(v.assets,v.out)

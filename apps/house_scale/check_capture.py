"""Synthetic rehearsal of the future capture protocol. No Minecraft screenshots are read."""
import argparse,json,shutil,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image
from capture import CARD,HERE,prepare,grade,truth,read
from faces_run import calib_board
from screen_oracle import Painter
from fixtures import LIGHT,plate
from seal import write
def main(assets,out):
    out.mkdir(parents=True,exist_ok=False);raw=out/'raw';raw.mkdir();bg=plate(0);crop=np.s_[112:368,192:448];lights=dict(LIGHT)
    for f in ('south','east','down'):
        lights[f]=[1.,1.,1.];p=Painter(assets,calib_board(f)).layers({f:lights[f]},'nearest')
        pic=bg.copy();pic[crop]=p.draw([1],bg[crop])[0]
        Image.fromarray(bg).save(raw/('empty_'+f+'.png'));Image.fromarray(pic).save(raw/('oak_'+f+'.png'))
    cfg=read(CARD/'board.json');t=truth(cfg);image=bg.copy();depth=np.full((256,256),np.inf)
    for i in range(0,len(t),5):
        p=Painter(assets,dict(cfg,cells=cfg['cells'][i:i+5])).layers(lights,'footprint')
        pic,_,_,z,_=p.draw(t[i:i+5],bg[crop]);take=z<depth;image[crop][take]=pic[take];depth[take]=z[take]
    for what,v in [('empty_house',bg),('empty_end',bg),('house',image),('house_repeat',image)]:Image.fromarray(v).save(raw/(what+'.png'))
    blind=out/'blind';prepare(assets,raw,blind)
    for m in ('footprint','nearest'):
        subprocess.run([sys.executable,str(HERE/'solve.py'),'--assets',str(assets),'--input',str(blind/'input'),'--out',str(blind/m),'--method',m],check=True)
    digest=write(blind,out/'seal.json');res=grade(assets,blind,out/'seal.json',digest,out/'audit')
    assert res['footprint']=='PASS'
    # The declared gate rejects a one-pixel closing-background difference, before inference.
    bad=bg.copy();bad[0,0,0]+=1;Image.fromarray(bad).save(raw/'empty_end.png')
    try:prepare(assets,raw,out/'invalid')
    except ValueError as exc:assert 'drift mismatch' in str(exc)
    else:raise AssertionError('invalid drift accepted')
    record={'inputs':'generated synthetic controls and house only; no genuine capture tested','verdicts':res,'one_pixel_drift':'INVALID SETUP','seal':digest}
    (out/'rehearsal.json').write_text(json.dumps(record,indent=2)+'\n');print(record)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--assets',required=True,type=Path);a.add_argument('--out',required=True,type=Path);v=a.parse_args();main(v.assets.resolve(),v.out.resolve())

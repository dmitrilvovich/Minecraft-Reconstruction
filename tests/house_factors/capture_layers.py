"""Test fixture tap: serialize the frozen renderer's Geometry.add inputs, before mask intersection, ray grouping or loss accumulation."""
import argparse
import json
from pathlib import Path
import struct
import sys
from unittest.mock import patch

import numpy as np

SEAL = 'eafc53eef30a2b9213d7a18d97fe1cb3a9ddef0a17c42d5ae2c21e8d8796d61d'
FREEZE = 'fb5d7d4823fadd3ca165307222a66fcc0c9f35e2a7069678c72a0c8a4fb2f288'
RECORD = np.dtype([('pixel','<u4'),('near','<f8'),('far','<f8'),('depth','<f8',(3,)),('rgb','u1',(16,3))])
assert RECORD.itemsize==92

def capture(root, blind, manifest, assets, out):
    sys.path.insert(0,str(root.resolve()/'apps/house_opening'))
    from trial import BOARD,calls,freeze,mask,read,rgb,sha
    import problem
    assert __debug__ and freeze()==FREEZE and sha(manifest)==SEAL
    sealed=read(manifest)
    def checked(k):
        p=blind/k
        assert sha(p)==sealed[k],k
        return p
    out.mkdir(parents=True,exist_ok=False)
    info={'freeze':FREEZE,'seal':SEAL,'images':{},'layers':{}}
    for name in ('empty_house','a','b'):
        png=checked('originals/'+name+'.png');dest=out/(name+'.rgb');im=rgb(png)
        assert im.shape==(480,640,3) and im.dtype==np.uint8
        dest.write_bytes(im.tobytes());info['images'][name]={'png_sha256':sha(png),'rgb_sha256':sha(dest)}
    for tag,d in calls():(out/(tag+'.domains')).write_text(' '.join(map(str,d))+'\n')
    w,h=BOARD['viewport'];x,y,cw,ch=BOARD['working_rectangle'];n=len(BOARD['cells'])
    original_add=problem.Geometry.add
    for profile in ('three','four'):
        gains=read(checked(profile+'/gains.json'))
        for method in ('footprint','nearest'):
            key=f'{profile}/{method}';p=out/profile/(method+'.mcrl');p.parent.mkdir(exist_ok=True)
            cells=samples=0
            with p.open('xb') as f:
                f.write(b'MCRLAY1\n'+struct.pack('<7I',w,h,x,y,cw,ch,n))
                def tap(geo,flat,near,far,depth,face,pic,local_safe):
                    nonlocal cells,samples
                    assert local_safe.shape==(ch,cw) and pic.shape==(len(flat),16,3) and depth.shape==(len(flat),3)
                    payload=np.empty(len(flat),dtype=RECORD)
                    for field,array in [('pixel',flat),('near',near),('far',far),('depth',depth),('rgb',pic)]:
                        payload[field]=array
                    f.write(np.packbits(local_safe.ravel(),bitorder='little').tobytes())
                    f.write(struct.pack('<I',len(flat)));f.write(payload.tobytes())
                    cells+=1;samples+=len(flat)
                    original_add(geo,flat,near,far,depth,face,pic,local_safe)
                # The fixture process cannot call the reference factor builder or consume its serialized result.
                with patch.object(problem.Geometry,'add',tap),patch.object(problem.Geometry,'compile',side_effect=AssertionError('premature compile')),patch.object(problem,'Factors',side_effect=AssertionError('premature factors')):
                    geo=problem.production(assets,BOARD,gains,method)
            eligible=mask(profile)
            assert cells==n and np.array_equal(geo.safe,eligible[geo.crop])
            info['layers'][key]=dict(sha256=sha(p),bytes=p.stat().st_size,cells=cells,raw_projected_samples=samples,scored=int(eligible.sum()))
            print(key,samples,sha(p),flush=True)
    (out/'inputs.json').write_text(json.dumps(info,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','blind','manifest','assets','out'):p.add_argument('--'+k,required=True,type=Path)
    capture(**vars(p.parse_args()))

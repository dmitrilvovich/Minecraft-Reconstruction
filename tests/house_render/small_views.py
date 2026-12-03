"""Exercise the old south integer stencil and a downward-visible face at oblique incidence."""
import argparse,json,struct,subprocess,sys
from pathlib import Path
import numpy as np
if not __debug__:raise RuntimeError("run the differential checks with assertions enabled")
from layers import REC

def check(root,assets,binary,gains,out):
    sys.path.insert(0,str(root.resolve()/'apps/house_scale'))
    from problem import production
    out.mkdir(parents=True,exist_ok=False)
    cfgs={'south':json.loads((root/'apps/doorway/camera.json').read_bytes()),
          'oblique':json.loads((root/'apps/faces/boards.json').read_bytes())['oblique']}
    controls=json.loads(gains.read_bytes());info={}
    for name,cfg in cfgs.items():
        board=out/(name+'.json');board.write_text(json.dumps(cfg))
        for sampler in ('footprint','nearest'):
            path=out/(name+'-'+sampler+'.mcrl')
            subprocess.run([binary,'reference-layers',assets,root/'apps/vanilla_face/asset-lock.json',board,gains,'four',sampler,path],check=True)
            data=path.read_bytes();at=36;n=0
            for pos in cfg['cells']:
                g=production(assets,dict(cfg,cells=[pos]),controls,sampler)
                ix,a,b,d,_,rgb=g.data[0]
                assert np.packbits(g.safe.ravel(),bitorder='little').tobytes()==data[at:at+8192];at+=8192
                count,=struct.unpack_from('<I',data,at);at+=4;n+=count
                r=np.frombuffer(data,REC,count,at);at+=count*REC.itemsize
                assert np.array_equal(ix,r['pixel']) and np.array_equal(rgb,r['rgb']),(name,sampler,pos,'RGB8')
                for x,y in ((a,r['near']),(b,r['far']),(d,r['depth'])):
                    m=np.isfinite(x);assert np.array_equal(m,np.isfinite(y)) and abs(x[m]-y[m]).max(initial=0)<=1e-12
            assert at==len(data)
            info[name+'/'+sampler]={'cells':len(cfg['cells']),'samples':n,'rgb8_channels_matched':48*n}
    (out/'summary.json').write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','assets','binary','gains','out'):p.add_argument('--'+k,type=Path,required=True)
    check(**vars(p.parse_args()))

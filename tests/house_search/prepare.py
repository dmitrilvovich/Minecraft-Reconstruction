"""Migration fixture only: emit text factors from locked geometry and one sealed photograph per job."""
import argparse
import json
from pathlib import Path
import sys

MANIFEST = 'eafc53eef30a2b9213d7a18d97fe1cb3a9ddef0a17c42d5ae2c21e8d8796d61d'
FREEZE = 'fb5d7d4823fadd3ca165307222a66fcc0c9f35e2a7069678c72a0c8a4fb2f288'

def prepare(root, blind, manifest, assets, out):
    sys.path.insert(0, str(root.resolve()/'apps/house_opening'))
    from trial import BOARD, calls, freeze, mask, rgb, sha
    from problem import production
    import numpy as np
    assert __debug__ and freeze()==FREEZE and sha(manifest)==MANIFEST
    hashes=json.loads(manifest.read_bytes())
    def sealed(k):
        p=blind/k
        assert sha(p)==hashes[k],k
        return p
    out.mkdir(parents=True,exist_ok=False)
    bg=rgb(sealed('originals/empty_house.png'))
    for label,domains in calls():
        (out/(label+'.domains')).write_text(' '.join(map(str,domains))+'\n')
    inventory={}
    for profile in ('three','four'):
        gains=json.loads(sealed(profile+'/gains.json').read_bytes())
        for method in ('footprint','nearest'):
            geo=production(assets,BOARD,gains,method)
            assert np.array_equal(geo.safe,mask(profile)[geo.crop])
            for target in ('a','b'):
                key=f'{profile}/{method}/{target}';obs=sealed(f'originals/{target}.png')
                f=geo.compile(bg,rgb(obs));dest=out/key;dest.mkdir(parents=True)
                p=dest/'factors.txt'
                with p.open('w',encoding='ascii',newline='\n') as stream:
                    print('MCRF1',f.n,len(f.groups),f.constant,file=stream)
                    for plate,edges in f.groups:
                        print(plate,len(edges),file=stream)
                        for cell,hit,costs in edges:
                            print(cell,hit,*costs,file=stream)
                inventory[key]={'target_sha256':sha(obs),'factors_sha256':sha(p),'cells':f.n,'groups':len(f.groups),
                                'max_owners':max((len(e) for _,e in f.groups),default=0)}
                print(key,inventory[key]['factors_sha256'],flush=True)
    (out/'inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','blind','manifest','assets','out'):p.add_argument('--'+k,required=True,type=Path)
    prepare(**vars(p.parse_args()))

"""Wrap four native structure templates in a passive, deterministic Java 26.3 data pack."""
import argparse,hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
def pack(open_dir,filled_dir,out):
    assets={'pack.mcmeta':(json.dumps({'pack':{'description':'MCR certified house reconstructions (Java 26.3)','min_format':[121,0],'max_format':[121,0]}},indent=2)+'\n').encode()}
    for name,d in [('open',open_dir),('filled',filled_dir)]:
        meta=json.loads((d/(name+'.json')).read_bytes())
        for kind in ('supported','witness'):
            fn=name+'_'+kind+'.nbt';b=(d/fn).read_bytes()
            if hashlib.sha256(b).hexdigest()!=meta['templates'][kind]['sha256']:raise ValueError(fn)
            assets['data/mcr/structure/'+fn]=b
    with ZipFile(out,'x') as z:
        for name,b in sorted(assets.items()):
            item=ZipInfo(name,(1980,1,1,0,0,0));item.compress_type=ZIP_DEFLATED;item.external_attr=0o100644<<16;z.writestr(item,b)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for k in ('open','filled','out'):ap.add_argument('--'+k,required=True,type=Path)
    a=ap.parse_args();pack(a.open,a.filled,a.out)

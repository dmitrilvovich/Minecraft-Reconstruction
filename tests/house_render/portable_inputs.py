"""Test-only: embed the 32 original asset files and camera configuration for a filesystem-free smoke test."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import json,time
from pathlib import Path
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[2]
MIRROR='https://raw.githubusercontent.com/misode/mcmeta/79962f2b091fb6213b425b277a8725d737f3def8/'
def embed(assets,out):
    lock=(ROOT/'apps/vanilla_face/asset-lock.json').read_bytes();board=(ROOT/'apps/house_scale/capture/board.json').read_bytes()
    def get(k):
        if assets:return (assets/k).read_bytes()
        for i in range(3):
            try:
                with urlopen(MIRROR+k,timeout=30) as r:return r.read()
            except OSError:
                if i==2:raise
                time.sleep(i+1)
    paths=list(json.loads(lock))
    out.parent.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        blobs=list(pool.map(get,paths))
    with out.open('w') as f:
        f.write('static const char lock_json[]=R"MCR('+lock.decode()+')MCR";\n')
        f.write('static const char board_json[]=R"MCR('+board.decode()+')MCR";\n')
        f.write('mcr::house::AssetBytes original_assets(){return {\n')
        for k,b in zip(paths,blobs):f.write('{'+json.dumps(k)+',{'+','.join(map(str,b))+'}},\n')
        f.write('};}\n')
if __name__=='__main__':
    p=ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--assets',type=Path);g.add_argument('--mirror',action='store_true')
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();embed(a.assets,a.out)

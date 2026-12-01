"""Prepare a future house capture from fresh controls; grade only after sealing the blind output."""
import argparse,json,shutil,sys
from pathlib import Path
import numpy as np
from PIL import Image
from seal import sha,verify
HERE=Path(__file__).resolve().parent;CARD=HERE/'capture'
sys.path.insert(0,str(HERE.parent/'faces'))
from faces_run import fit,lock,image
from independent import Ref,NAMES,FACES,audit
from screen_oracle import cost
def dump(p,o):p.write_text(json.dumps(o,indent=2)+'\n')
def read(p):return json.loads(p.read_bytes())
def frozen():
    manifest=read(CARD/'manifest.json')
    if lock()!=manifest['faces_freeze']:raise ValueError('changed historical face freeze')
    for k,v in manifest['files'].items():
        if sha(HERE/k)!=v:raise ValueError('changed house freeze: '+k)
    return sha(CARD/'manifest.json')
def prepare(assets,raw,out,deviation=None):
    mark=frozen();out.mkdir(parents=True,exist_ok=False);src=out/'originals';src.mkdir()
    dirs=('south','east','down')
    for name in [f'{what}_{f}' for f in dirs for what in ('empty','oak')]+['empty_house','house','house_repeat','empty_end']:
        p=src/(name+'.png');shutil.copyfile(raw/p.name,p);image(p)
    if (raw/'settings.txt').is_file():shutil.copyfile(raw/'settings.txt',src/'settings.txt')
    try:
        if deviation:raise ValueError(deviation)
        cal=fit(assets,src,dirs)
        for a,b in [('empty_house','empty_end'),('house','house_repeat')]:
            if not np.array_equal(image(src/(a+'.png')),image(src/(b+'.png'))):raise ValueError(a+': repeat/drift mismatch')
    except ValueError as err:
        dump(out/'setup.json',{'status':'INVALID SETUP','reason':str(err),'freeze':mark});raise
    p=out/'input';p.mkdir();shutil.copyfile(CARD/'board.json',p/'board.json');dump(p/'gains.json',cal['gains'])
    shutil.copyfile(src/'empty_house.png',p/'empty.png');shutil.copyfile(src/'house.png',p/'target.png')
    dump(out/'setup.json',{'status':'VALID','freeze':mark,'source':'fresh measured oak pairs only','calibration':cal,'originals_sha256':{v.name:sha(v) for v in sorted(src.iterdir())}})
def truth(cfg):
    index={tuple(pos):i for i,pos in enumerate(cfg['cells'])};world=[0]*len(index);seen=set()
    for line in (CARD/'place-house.mcfunction').read_text().splitlines():
        if line.startswith('setblock '):
            _,x,y,z,s=line.split();i=index[int(x),int(y),int(z)];assert i not in seen;seen.add(i);world[i]=NAMES.index(s.removeprefix('minecraft:'))
    assert len(seen)==98;return world
def grade(assets,blind,manifest,digest,out):
    freeze=frozen();verify(blind,manifest,digest);out.mkdir(parents=True,exist_ok=False)
    if (read(blind/'setup.json')['status']!='VALID' or read(blind/'setup.json')['freeze']!=freeze):raise ValueError('invalid setup/freeze')
    from faces_audit import independent_fit
    recovered=independent_fit(assets,blind/'originals',['south','east','down'])
    inp=blind/'input';cfg=read(inp/'board.json');assert cfg==read(CARD/'board.json') and recovered==read(inp/'gains.json')
    assert sha(inp/'empty.png')==sha(blind/'originals/empty_house.png') and sha(inp/'target.png')==sha(blind/'originals/house.png')
    bg=image(inp/'empty.png');obs=image(inp/'target.png');t=truth(cfg)
    local=out/'fixture';local.mkdir();shutil.copytree(inp,local/'input');dump(local/'truth.json',{'states':t})
    grades={}
    for m in ('footprint','nearest'):
        run=blind/m;r=read(run/'result.json')
        assert r['method']==m and r['initial_domains']==[8191]*150 and r['input_hashes']=={p.name:sha(p) for p in sorted(inp.iterdir())}
        ref=Ref(assets,cfg,recovered,m,bg,obs);assert ref.mask.sum()==297884
        best,_,_,_,_=ref.draw(r['witness']);assert best==r['best_cost']
        if r['status']=='UNRESOLVED':
            grades[m]={'verdict':'UNRESOLVED','witness_cost':best,'complete_set':False};continue
        audit(assets,local,run,out/m);a=read(out/m/'audit.json');_,_,pi,ow,fa=ref.draw(t)
        regions={};err=obs.astype('int16')-pi
        def stat(key,mask):
            e=err[mask];regions[key]={'pixels':len(e),'mae':float(abs(e).mean()),'signed_observed_minus_predicted':e.mean(0).tolist()}
        for c in range(150):
            for i,name in enumerate(FACES):
                take=ref.safe&(ow==c)&(fa==i)
                if take.any():
                    mm=np.zeros(ref.mask.shape,bool);mm[ref.crop]=take;stat(str(c)+'/'+name,mm)
        fg=np.zeros(ref.mask.shape,bool);fg[ref.crop]=ow>=0;stat('background',ref.mask&~fg)
        sil=int((ref.mask&(fg!=(bg!=obs).any(2))).sum())
        v='FAIL' if not a['truth_is_optimal'] else 'PARTIAL' if sil or any(s['mae']>1 for s in regions.values()) else 'PASS'
        grades[m]={'verdict':v,'generating_scene_optimal':a['truth_is_optimal'],'silhouette_mismatches':sil,'per_region':regions}
    verify(blind,manifest,digest);dump(out/'grades.json',grades);return {k:v['verdict'] for k,v in grades.items()}
if __name__=='__main__':
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest='mode',required=True);p=sub.add_parser('prepare');g=sub.add_parser('grade')
    for parser in (p,g):
        for k in ('assets','out'):parser.add_argument('--'+k,required=True,type=Path)
    p.add_argument('--raw',required=True,type=Path);p.add_argument('--setup-deviation');g.add_argument('--blind',required=True,type=Path);g.add_argument('--manifest',required=True,type=Path);g.add_argument('--sha256',required=True)
    v=a.parse_args()
    if v.mode=='prepare':prepare(v.assets,v.raw,v.out,v.setup_deviation)
    else:print(grade(v.assets,v.blind,v.manifest,v.sha256,v.out))

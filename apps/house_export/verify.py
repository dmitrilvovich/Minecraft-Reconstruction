"""Decode the pack with a separate Java NBT reader; reproject decoded placements without generating scenes."""
import argparse,hashlib,itertools,json,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image

APP=Path(__file__).resolve().parent
sys.path.insert(0,str(APP.parent/'house_scale'))
from independent import Ref
def digest(data):return hashlib.sha256(data).hexdigest()
def checked(p,h):
    b=p.read_bytes();assert digest(b)==h,str(p);return b
def run(pack,board,manifest,proofs,blind,assets,out):
    if not __debug__:raise ValueError('enable assertions')
    m=json.loads(checked(manifest,'eafc53eef30a2b9213d7a18d97fe1cb3a9ddef0a17c42d5ae2c21e8d8796d61d'))
    p=json.loads(checked(proofs,'22fb3e6b3028279de1ddd75090605989d7c159a5134ae7843d7cd31d478afe9b'))
    cfg=json.loads(checked(board,'b2ccb2f0fdafceaa33aa3449d38e4dce50d51f4ded456b0e3dcee69796a5e64a'))
    def sealed(k):return checked(blind/k,m[k])
    def sealed_image(k,mode):
        import io
        with Image.open(io.BytesIO(sealed(k))) as im:return np.array(im.convert(mode)) if mode else np.array(im)
    ledger=json.loads(sealed('run.json'))['ledger'];gains=json.loads(sealed('four/gains.json'))
    bg=sealed_image('originals/empty_house.png','RGB');version=json.loads((assets/'version.json').read_bytes())
    assert (version['id'],version['data_version'],version['data_pack_version'],version['data_pack_version_minor'])==('26.3',5023,121,0)
    report={'pack_sha256':digest(pack.read_bytes()),'sealed_manifest_sha256':digest(manifest.read_bytes()),'version':version['id'],'data_version':5023,'pack_format':'121.0','checks':{}}
    with tempfile.TemporaryDirectory() as tmp,ZipFile(pack) as z:
        tmp=Path(tmp)
        subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',str(tmp),str(APP/'ReadStructure.java')],check=True)
        paths={'data/mcr/structure/'+n+'_'+k+'.nbt' for n,k in itertools.product(('open','filled'),('supported','witness'))}
        assert set(z.namelist())==paths|{'pack.mcmeta'} and len(z.infolist())==5 and z.testzip() is None
        meta=json.loads(z.read('pack.mcmeta'))['pack'];assert meta['min_format']==meta['max_format']==[121,0]
        for target,name in [('a','open'),('b','filled')]:
            key='four/footprint/'+target;opt=json.loads(sealed(key+'/results.json'))['all']
            assert p[key]['all']['status']=='CERTIFIED' and p[key]['all']['open_boxes']==0
            truth_free=json.loads((pack.parent/name/(name+'.json')).read_bytes());coords=[tuple(v-a for v,a in zip(c,(-2,80,-2))) for c in cfg['cells']]
            assert (truth_free['origin_xyz'],truth_free['size_xyz'])==([-2,80,-2],[5,6,5])
            for kind in ('supported','witness'):
                stem=name+'_'+kind;nbt=z.read('data/mcr/structure/'+stem+'.nbt');f=tmp/(stem+'.nbt');f.write_bytes(nbt)
                assert (pack.parent/name/f.name).read_bytes()==nbt and truth_free['templates'][kind]['sha256']==digest(nbt)
                text=subprocess.check_output(['java','-cp',str(tmp),'ReadStructure',str(f)],text=True)
                placements={}
                for line in text.splitlines():
                    x,y,zz,s=line.split('\t');assert s.startswith('minecraft:')
                    state=ledger.index(s.removeprefix('minecraft:'));pos=tuple(map(int,(x,y,zz)));assert pos not in placements
                    placements[pos]=state
                mask=opt['supported_masks'];check={'java_decoded_positions':len(placements),'nonair':sum(v!=0 for v in placements.values()),
                    'explicit_air':sum(v==0 for v in placements.values()),'omitted':len(coords)-len(placements)}
                # Apply to a sentinel-filled board: an omitted entry can never become an invented air cell.
                world=dict.fromkeys(coords,-1);world.update(placements)
                for i,c in enumerate(coords):
                    sc=truth_free['cells'][i];assert sc['local_xyz']==list(c) and sc['original_xyz']==cfg['cells'][i] and sc['supported_mask']==mask[i]
                    assert sc['witness']==ledger[opt['witness'][i]] and sc['possible_states']==[ledger[s] for s in range(13) if mask[i]&(1<<s)]
                    if kind=='supported' and mask[i].bit_count()!=1:assert world[c]==-1 and c not in placements
                    else:assert world[c]==opt['witness'][i] and mask[i]&(1<<world[c])
                if kind=='witness':
                    states=[placements[c] for c in coords]
                    assert any(all(mask&(1<<s) for mask,s in zip(box,states)) for box in opt['boxes'])
                    obs=sealed_image('originals/'+target+'.png','RGB');ref=Ref(assets,cfg,gains,'footprint',bg,obs)
                    score,variants,rgb,owner,face=ref.draw(states)
                    assert score==opt['best_cost']==p[key]['all']['witness_upper'] and variants==opt['variants']
                    assert np.array_equal(ref.mask,sealed_image('four/mask.png',None)!=0)
                    assert np.array_equal(sealed_image(key+'/prediction.png','RGB'),np.where(ref.mask[...,None],rgb,0))
                    for label,a in [('owner',owner),('face',face)]:
                        full=np.zeros(ref.mask.shape,dtype='int16');full[ref.crop]=a.astype('int16')+1
                        assert np.array_equal(sealed_image(key+'/'+label+'.png',None),np.where(ref.mask,full,255))
                    check.update(reprojected_cost=score,masked_pixels=int(ref.mask.sum()),identical_witness_rgb_normals_owners_variants=True,joint_box_membership=True)
                else:check['all_ambiguous_positions_left_untouched']=True
                report['checks'][stem]=check
    out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report['checks']))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for k in ('pack','board','manifest','proofs','blind','assets','out'):ap.add_argument('--'+k,required=True,type=Path)
    a=ap.parse_args();run(**vars(a))

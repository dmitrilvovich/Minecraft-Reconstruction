"""Single isolated block; known Java world camera. This is not scene inference."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'tools'))
from capture_common import png_read

FAMILIES = [('oak_planks','oak_slab'), ('spruce_planks','spruce_slab'),
            ('stone','stone_slab'), ('stone_bricks','stone_brick_slab')]
PROFILE = {'edition':'Java','release':'26.3','pack':'vanilla','image':[640,480],
           'crop':[272,192,96,96],'vertical_fov':90,'eye':[0.5,81.5,4],
           'yaw':180,'pitch':0,'cell':[0,81,0],'profile':'south-face-nearest-v1'}
def sha(b):
    return hashlib.sha256(b).hexdigest()

class Assets:
    def __init__(self, path):
        self.data = {}
        lock = json.loads((HERE/'asset-lock.json').read_text())
        archive = None if path.is_dir() else zipfile.ZipFile(path)
        try:
            if archive and json.loads(archive.read('version.json'))['id'] != '26.3':
                raise ValueError('client jar is not release 26.3')
            for key,digest in lock.items():
                raw = archive.read(key) if archive else (path/key).read_bytes()
                if key.endswith('.json'):
                    value = json.loads(raw)
                    content = json.dumps(value,sort_keys=True,separators=(',',':')).encode()
                else:
                    pic = Image.open(io.BytesIO(raw)).convert('RGBA')
                    if pic.size != (16,16) or pic.getchannel('A').getextrema() != (255,255):
                        raise ValueError('unsupported texture')
                    content = pic.tobytes()
                    value = np.asarray(pic)[:,:,:3]
                if sha(content) != digest:
                    raise ValueError('26.3 asset mismatch: '+key)
                self.data[key] = value
        finally:
            if archive: archive.close()

    def get(self, kind, name):
        ext = '.png' if kind=='textures' else '.json'
        return self.data['assets/minecraft/'+kind+'/'+name.removeprefix('minecraft:')+ext]

    def model(self, name):
        j = self.get('models',name)
        elements, slots = self.model(j['parent']) if 'parent' in j else ([], {})
        return j.get('elements',elements), slots | j.get('textures',{})

def candidates(assets):
    yield 'air', []
    for cube,slab in FAMILIES:
        for block,part in [(cube,''),(slab,'bottom'),(slab,'top')]:
            variant = assets.get('blockstates',block)['variants']['type='+part if part else '']
            recipes = []
            for v in variant if isinstance(variant,list) else [variant]:
                elements,slots = assets.model(v['model'])
                if len(elements)!=1 or v.get('y',0) not in (0,180) or v.get('x',0):
                    raise ValueError('unsupported geometry')
                e, = elements
                x,y,z = e['from']; X,Y,Z = e['to']
                if (x,z,X,Z)!=(0,0,16,16) or 'rotation' in e:
                    raise ValueError('unsupported element')
                # Rotating by 180 maps world south to model north. Local X is
                # reversed as well, so north's U=1-localX remains world X.
                face = e['faces']['north' if v.get('y') else 'south']
                uv = face.get('uv',[0,16-Y,16,16-y])
                tex = face['texture']
                while tex.startswith('#'): tex=slots[tex[1:]]
                recipes.append(((y,Y),uv,assets.get('textures',tex)))
            yield block+('[type='+part+',waterlogged=false]' if part else ''), recipes

def crop(path):
    w,h,pixels=png_read(path)
    if (w,h)!=(640,480): raise ValueError('expected original 640x480 PNG')
    return np.asarray(pixels,dtype=np.uint8).reshape(h,w,3)[192:288,272:368].copy()

def projections(assets, background):
    cache = {}
    for state, recipes in candidates(assets):
        if not recipes:
            yield state, [(background.copy(),np.zeros((96,96),bool))]
            continue
        group=[]
        for geom,uv,texture in recipes:
            if geom not in cache:
                data=subprocess.check_output([str(HERE/'project'),*map(str,geom)])
                cache[geom]=np.loadtxt(io.BytesIO(data)).reshape(96,96,2)
            s,t=cache[geom].transpose(2,0,1)
            hit=s>=0
            u,v,U,V=uv
            a=np.clip(np.floor(u+s[hit]*(U-u)).astype(int),0,15)
            b=np.clip(np.floor(v+t[hit]*(V-v)).astype(int),0,15)
            pred=background.copy(); pred[hit]=texture[b,a]
            group.append((pred,hit))
        yield state,group

def scores(diff):
    a=np.abs(diff); d=8.0
    return float(np.mean(diff**2)),float(np.mean(np.where(a<=d,a*a/2,d*(a-d/2))))

def run(args):
    if json.loads(args.camera.read_text())!=PROFILE: raise ValueError('unsupported camera or profile')
    if args.image.read_bytes()==args.calibration.read_bytes(): raise ValueError('use a separate calibration frame')
    obs,bg,cal=map(crop,[args.image,args.empty,args.calibration])
    preds=dict(projections(Assets(args.assets),bg))
    ref,mask=preds['oak_planks'][0]
    inner=np.asarray(Image.fromarray(mask.astype('uint8')*255).filter(ImageFilter.MinFilter(5)))>0
    x=ref[inner].astype(float); y=cal[inner].astype(float)
    gain=(x*y).sum(0)/(x*x).sum(0)
    if not np.all((gain>0)&(gain<3)): raise ValueError('invalid calibration exposure')
    cal_fit=scores(np.clip(np.rint(x*gain),0,255)-y)[0]
    empty_fit=scores(bg[inner].astype(float)-y)[0]
    if cal_fit >= empty_fit: raise ValueError('calibration does not outperform empty plate')
    ranking=[]; results={}
    for name,group in preds.items():
        variants=[]
        for i,(base,mask) in enumerate(group):
            pred=base.copy(); pred[mask]=np.clip(np.rint(base[mask]*gain),0,255)
            diff=pred.astype(float)-obs
            baseline=scores(base.astype(float)-obs)[0]
            mse,huber=scores(diff)
            variants.append((huber,i,pred,mask,baseline,mse))
        chosen=min(variants,key=lambda a:a[:2])
        huber,i,pred,mask,baseline,mse=chosen
        ranking.append(dict(state=name,huber=huber,calibrated_mse=mse,raw_mse=baseline,
                            chosen_variant=i,variant_huber=[v[0] for v in variants]))
        results[name]=pred,mask
    ranking.sort(key=lambda k:(k['huber'],k['state']))
    pred,mask=results[ranking[0]['state']]
    m=Image.fromarray(mask.astype('uint8')*255)
    edge=np.asarray(m.filter(ImageFilter.MaxFilter(3)))!=np.asarray(m.filter(ImageFilter.MinFilter(3)))
    overlay=obs.copy(); overlay[edge]=(0,255,195)
    residual=np.minimum(255,6*np.abs(pred.astype(int)-obs)).astype('uint8')
    out=args.out;out.mkdir(parents=True,exist_ok=True)
    panel=Image.new('RGB',(768,323),'#202829');draw=ImageDraw.Draw(panel)
    for i,(label,buf) in enumerate([('Observation',obs),('Winner overlay',overlay),('Prediction',pred),('Residual x6',residual)]):
        image=Image.fromarray(buf);image.save(out/(label.split()[0].lower()+'.png'))
        panel.paste(image.resize((192,192),Image.Resampling.NEAREST),(192*i,0));draw.text((192*i+8,199),label)
    draw.text((8,225),'13 hypotheses | calibrated mean Huber loss (lower is better)',fill='white')
    for j,item in enumerate(ranking[:4]):
        draw.text((8,246+j*17),f"{j+1}. {item['state']:<42} {item['huber']:.3f}",fill='white')
    panel.save(out/'comparison.png')
    report=dict(profile=PROFILE,inputs={k:sha(getattr(args,k).read_bytes()) for k in ('camera','image','empty','calibration')},
                asset_lock=sha((HERE/'asset-lock.json').read_bytes()),gain=gain.tolist(),calibration_inner_pixels=int(inner.sum()),
                calibration_mse=cal_fit,calibration_empty_baseline_mse=empty_fit,delta_rgb8=8,scored_pixels=96**2,
                variant_policy='minimum over coherent vanilla alternatives; position selector unvalidated',ranking=ranking)
    (out/'ranking.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('assets','camera','image','empty','calibration','out'):
        ap.add_argument('--'+key,type=Path,required=True)
    r=run(ap.parse_args())
    print(*(str((v['state'],round(v['huber'],3))) for v in r['ranking'][:3]),sep='\n')

"""Build shareable tables, figure and a complete, verified archive from a finished synthetic rehearsal."""
import argparse
import csv
import hashlib
import gzip
import io
import itertools
import json
from pathlib import Path
import shutil
import tarfile

import numpy as np
from PIL import Image,ImageDraw,ImageFont
from trial import BOARD,CARD,CELLS,ENT,HERE,METHODS,TARGETS,mask,read,rgb,sha,write
from outcomes import WINDOWS,worlds
from screen_oracle import Painter,FACES
from seal import verify

def csvfile(dest,name,rows):
    with (dest/name).open('w',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def fig(assets,run,dest,report):
    colors={'background':(65,76,91),'south':(63,137,198),'east':(46,165,138),'up':(251,187,76)}
    dims=(480,640);crops=(slice(112,368),slice(192,448));w=worlds()
    own={k:np.full((256,256),-1,'int16') for k in w}
    fac={k:np.full((256,256),-1,'int8') for k in w}
    depth={k:np.full((256,256),np.inf) for k in w}
    for j in range(0,len(CELLS),5):
        p=Painter(assets,dict(BOARD,cells=CELLS[j:j+5]))
        for k,st in w.items():
            for n,s in enumerate(st[j:j+5]):
                if not s:continue
                fc,z=p.ge[n,(s-1)%3];use=z<depth[k];depth[k][use]=z[use];fac[k][use]=fc[use];own[k][use]=j+n
    old,new=mask('three')[crops],mask('four')[crops];added=new&~old
    hit=added&((own['a']!=own['b'])|(fac['a']!=fac['b']))
    assert int(hit.sum())==report['paired_endpoints']['footprint']['geometry']['added']['first_hit_changes']
    assert int((added&(own['a']>=0)).sum())==report['results']['four/footprint/a']['appearance']['added']['foreground']
    fg=np.full((256,256,3),(26,34,46),'uint8');fg[added]=colors['background']
    for f in ('south','east','up'):fg[added&(fac['a']==FACES.index(f))]=colors[f]
    a,b=[rgb(run/'blind/originals'/(k+'.png'))[crops] for k in ('a','b')]
    diff=np.rint(a*.32).astype('uint8');diff[hit]=(255,115,64)
    W,H=1180,812;canvas=Image.new('RGB',(W,H),(247,249,250));d=ImageDraw.Draw(canvas)
    def font(sz,bold=False):return ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',sz)
    def txt(x,y,s,sz=15,bold=False,color=(23,42,54)):d.text((x,y),s,font=font(sz,bold),fill=color)
    txt(28,17,'150-cell house   /   synthetic rehearsal',29,True)
    txt(29,62,'Same camera and house; only two entrance cells change. Each synthetic image is reconstructed independently.',17)
    left=[29,315,601,887];names=['A   Open','B   Filled','New centers on A','Entrance-sensitive rays']
    caps=['Independent synthetic rendering','Same view, two added blocks','Blue: south   Green: east   Gold: up','Orange: first block or face changes']
    for i,(arr,title,caption) in enumerate(zip((a,b,fg,diff),names,caps)):
        txt(left[i],105,title,18,True)
        tile=Image.fromarray(arr).crop((62,70,194,202)).resize((264,264),Image.Resampling.NEAREST)
        canvas.paste(tile,(left[i],137));txt(left[i],408,caption,13)
    d.line((29,444,W-29,444),fill=(202,212,218),width=1)
    txt(29,463,'Which cells are fixed by the image?',22,True)
    txt(29,498,'Footprint sampler. In each layer: X increases to the right, Z toward the camera increases downward.',15)
    palette={'fixed':(18,132,113),'partial':(231,162,52),'free':(198,207,214),'wrong':(200,74,80)}
    for x,key,word in [(29,'fixed','Exactly correct'),(212,'partial','2–12 states'),(377,'free','All 13 states'),(552,'wrong','Fixed incorrectly')]:
        d.rectangle((x,532,x+12,544),fill=palette[key]);txt(x+20,528,word,14)
    # Four columns, six floor-to-ridge 5x5 maps in each. No sampling of optimal worlds.
    for col,(profile,target) in enumerate(itertools.product(('three','four'),TARGETS)):
        x=left[col];txt(x,572,profile.title()+' directions  /  '+('open' if target=='a' else 'filled'),17,True)
        cells=report['results'][profile+'/footprint/'+target]['structure']['cells']
        for j in range(6):
            xx=x+(j%3)*83;yy=605+(j//3)*90;txt(xx,yy,'Y='+str(80+j),13)
            for r in cells:
                px,py,pz=r['xyz']
                if py!=j+80:continue
                key='fixed' if r['uniquely_correct'] else 'wrong' if r['states']==1 else 'free' if r['states']==13 else 'partial'
                l=xx+(px+2)*10;t=yy+21+(pz+2)*10
                d.rectangle((l,t,l+8,t+8),fill=palette[key])
    txt(29,785,'Masks and cells are fixed before capture. A change in first hit is a geometry prediction, not a recognition result.',14)
    canvas.save(dest/'comparison.png')
def package(assets,run,out):
    out.mkdir(parents=True,exist_ok=False)
    receipt=read(run/'pre-audit.json');digest=receipt['blind_sha256'];verify(run/'blind',run/'blind-seal.json',digest)
    report=read(run/'audit/audit.json');proofs=read(run/'audit/proofs.json');assert report['blind_sha256']==digest
    cells=[];regions=[];perf=[];classes=[];summary=[];cover=[];sets={}
    from independent import NAMES
    for key,row in report['results'].items():
        path=run/'blind'/key;q=read(path/'results.json');times=read(path/'timing.json');atlas=read(path.parent/'atlas.json')['seconds']
        st=row['structure'];run0=q['all']
        sets[key]={k:{field:r[field] for field in ('status','initial_domains','global_lower','best_cost','witness','variants',
                   'complete_optimum_set','optimal_scene_count','boxes','supported_masks','frontier')} for k,r in q.items()}
        summary.append(dict(run=key,overall=row['overall'],original_house_membership_and_appearance_only=row['original_house_membership_and_appearance_grade'],generator_optimal=row['generator_optimal'],best=run0['best_cost'],
            generator_cost=row['generator_cost'],best_wrong=row.get('best_wrong_cost'),wrong_minus_correct=row['wrong_minus_correct'],
            exact_entrance=row['entrance_exact'],appearance_pass=row['appearance_pass'],optimal_worlds=row['optimal_worlds'],
            product_boxes=row['optimal_boxes'],unique=st.get('fixed'),partial=st.get('partial'),unrestricted=st.get('unrestricted'),
            completely_hidden_with_fixed_neighbors=len(st['hidden_ids_at_generator']),correct_unique_occupied_roof=len(st.get('occupied_roof_fixed_correct_ids',[]))))
        for c in st['cells']:
            x,y,z=c['xyz'];cells.append(dict(run=key,cell=c['cell'],x=x,y=y,z=z,generator=c['generator'],witness=c['witness'],
                supported_mask=c['supported_mask'],states=c['states'],supported='|'.join(c['supported'] or []),
                uniquely_correct=c['uniquely_correct'],generating_first_hits=c['generator_first_hits'],
                full_cube_potential_hits=c['cube_potential_hits_fixed_others'],hidden_at_fixed_neighbors=c['hidden_at_generator']))
        for label,res in q.items():
            ck=proofs[key][label]
            perf.append(dict(run=key,hypothesis=label,status=res['status'],nodes=res['nodes'],prunes=res['pruned_nodes'],
                strict_value_removals=res['strictly_removed_values'],exact_calls=res['exact_evaluations'],bounds=res['bound_calls'],
                seed_seconds=res['seed_seconds'],first_best_seconds=res['first_best_seconds'],certification_seconds=res['certified_seconds'],
                search_seconds=res['search_seconds'],independent_seconds=ck['seconds'],open_boxes=res['open_boxes'],
                atlas_seconds_shared=atlas,factors_seconds=times['factors_seconds'],ten_calls_and_diagnostics_seconds=times['target_wall_seconds']))
            if label!='all':
                classes.append(dict(run=key,ordered_entrance_class=label,status=res['status'],lower=res['global_lower'],
                    witness_upper=res['best_cost'],optimal_worlds=res['optimal_scene_count'],boxes=len(res['boxes']),witness_lower=NAMES[res['witness'][ENT[0]]],
                    witness_upper_cell=NAMES[res['witness'][ENT[1]]]))
        for subset,part in row['appearance'].items():
            cover.append(dict(run=key,subset=subset,scored=part['pixels'],foreground=part['foreground'],
                background=part['pixels']-part['foreground'],south=part['by_face'].get('south',{}).get('pixels',0),
                east=part['by_face'].get('east',{}).get('pixels',0),up=part['by_face'].get('up',{}).get('pixels',0),
                down=part['by_face'].get('down',{}).get('pixels',0),spruce_roof_up=part['roof_up_pixels'],
                silhouette_errors=part['silhouette_errors'],regions_above_limit=len(part['failed_mae'])))
            for region,stat in part['regions'].items():
                sr=stat['signed_obs_minus_pred'];ab=stat['rgb_absolute_sum'];sg=stat['rgb_signed_sum']
                regions.append(dict(run=key,subset=subset,region=region,pixels=stat['pixels'],mae=stat['mae'],
                    signed_r=sr[0],signed_g=sr[1],signed_b=sr[2],abs_sum_r=ab[0],abs_sum_g=ab[1],abs_sum_b=ab[2],
                    signed_sum_r=sg[0],signed_sum_g=sg[1],signed_sum_b=sg[2],pass_mae=stat['pass_mae']))
    for name,rows in [('summary',summary),('cells',cells),('cell-face-errors',regions),('performance',perf),
                      ('entrance-classes',classes),('coverage',cover)]:csvfile(out,name+'.csv',rows)
    (out/'all-scene-sets.json.gz').write_bytes(gzip.compress(json.dumps(sets,separators=(',',':')).encode(),mtime=0))
    write(out/'set-comparisons.json',report['full_set_comparisons'])
    write(out/'transfer.json',report['transfer'])
    write(out/'paired-endpoints.json',report['paired_endpoints'])
    for n in ('pre-audit.json','timings.json','checks.json'):shutil.copyfile(run/n,out/n)
    fig(assets,run,out,report)
    members=sorted(p for p in run.rglob('*') if p.is_file() and not p.is_relative_to(run/'synthetic-originals'))
    arc=out/'synthetic-evidence.tar.xz'
    sums={}
    def entry(t,name,data):
        tar=tarfile.TarInfo(name);tar.size=len(data);tar.mode=0o644;t.addfile(tar,io.BytesIO(data))
    with tarfile.open(arc,'w:xz',preset=3) as t:
        for p in members:
            name=p.relative_to(run).as_posix();data=p.read_bytes();sums[name]=hashlib.sha256(data).hexdigest();entry(t,name,data)
        entry(t,'SHA256SUMS',''.join(v+'  '+k+'\n' for k,v in sums.items()).encode())
    with tarfile.open(arc,'r|xz') as t:
        for member in t:
            if member.name!='SHA256SUMS':assert hashlib.sha256(t.extractfile(member).read()).hexdigest()==sums.pop(member.name)
    assert not sums
    write(out/'bundle.json',dict(scope='synthetic only; every blind output, all nine class sets/traces and audit',files=len(members)+1,
                                 archive_sha256=sha(arc),bytes=arc.stat().st_size,blind_sha256=digest,freeze=receipt['freeze']))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('assets','run','out'):p.add_argument('--'+n,required=True,type=Path)
    a=p.parse_args();package(a.assets,a.run,a.out)

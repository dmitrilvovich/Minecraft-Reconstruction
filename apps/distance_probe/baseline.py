"""Measure isolated spruce with the frozen appearance model; probe only a sealed baseline."""
import argparse
from pathlib import Path
import shutil
import subprocess

import numpy as np
from sampling import (CAMERA, CELLS, HERE, NAMES, SPRUCE, TARGETS, Projector, box, digest, dump,
    errstat, four, info_visual, inner, load, occupancy, paired_texels, per_texel, phase_stats,
    pixel_table, probe, probe_strip, sample, two)

def sources():
    base=HERE.parents[1]
    files=['apps/distance_probe/'+n for n in ('baseline.py','sampling.py')]+[
        'apps/four_cell/'+n for n in ('four.py','project.cpp','build.sh','capture.json','libfour.so')]+[
        'apps/two_cell/joint.py','apps/vanilla_face/match.py','apps/vanilla_face/asset-lock.json',
        'tools/capture_common.py']
    return {n:digest(base/n) for n in files}

def new_dir(p):
    p.mkdir(parents=True,exist_ok=False)

def write_seal(root):
    fs=sorted(x for x in root.rglob('*') if x.is_file())
    (root/'SHA256SUMS').write_text(''.join(digest(p)+'  '+p.relative_to(root).as_posix()+'\n' for p in fs))
    return digest(root/'SHA256SUMS')

def verify(root):
    paths=set()
    for line in (root/'SHA256SUMS').read_text().splitlines():
        h,n=line.split('  ',1);p=root/n
        if not p.resolve().is_relative_to(root.resolve()) or n in paths or digest(p)!=h:
            raise ValueError('invalid sealed file: '+n)
        paths.add(n)
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    if actual!=paths|{'SHA256SUMS'}:raise ValueError('incomplete baseline seal')

def baseline(assets,src,out):
    # Prevalidate the file set; never reuse prior sessions' images. A repeated empty plate may be byte-identical.
    for name in NAMES:
        if not (src/(name+'.png')).is_file():raise ValueError('missing capture: '+name+'.png')
    p=Projector(assets,CAMERA)
    new_dir(out);orig=out/'originals';orig.mkdir()
    for n in NAMES:shutil.copyfile(src/(n+'.png'),orig/(n+'.png'))
    if (src/'settings.txt').is_file():shutil.copyfile(src/'settings.txt',orig/'settings.txt')
    fit=four.calibrate(p,orig/'empty.png',orig/'oak.png',None)
    dump(out/'fit.json',fit);bg=four.FACE.crop(orig/'empty.png');oak=four.FACE.crop(orig/'oak.png')
    g=fit['gain'];s=sample(p,0,'oak_planks',g);oak_interior=inner(inner(s['mask']))
    assert int(oak_interior.sum())==fit['fit_pixels']==5776
    summary=dict(schema='distance-baseline-v1',source_hashes=sources(),
                 commit=subprocess.check_output(['git','-C',str(HERE),'rev-parse','HEAD'],text=True).strip(),
                 profile=load(CAMERA),asset_count=len(load(two.LOCK)),fit_sha256=digest(out/'fit.json'),
                 calibrated_on=['empty.png','oak.png'],oak_interior=errstat(oak,s['rgb'],oak_interior),
                 settings_file_present=(orig/'settings.txt').is_file(),targets={})
    for n,c in TARGETS.items():
        obs=four.FACE.crop(orig/(n+'.png'));s=sample(p,c,SPRUCE,g);hit=s['mask']
        pred=np.where(hit[:,:,None],s['rgb'],bg);d=out/n;d.mkdir()
        info_visual(d,obs,pred,hit,s);pixel_table(d/'pixels.csv.gz',obs,bg,pred,hit,s)
        allpix=np.ones(hit.shape,bool);face=errstat(obs,pred,hit);ext=errstat(obs,pred,~hit)
        summary['targets'][n]=dict(cell=CELLS[c],axial_face_depth=s['depth'],face=face,
            background=ext,all_pixels=errstat(obs,pred,allpix),one_pixel_face_ring=errstat(obs,pred,hit&~inner(hit)),
            face_interior=errstat(obs,pred,inner(hit)),phase_groups=phase_stats(s,obs,hit,pred),
            mask_vs_plate=occupancy(obs,bg,hit),raw_cost2=four.raw_loss(pred,obs,np.ones(hit.shape,np.uint8)),
            face_and_background_within_one_rgb8=max(face['mae'],ext['mae'])<=1)
    # Drift only; never substitute the closing plate or fit another gain.
    end=four.FACE.crop(orig/'empty_end.png')
    summary['closing_plate']=dict(**errstat(end,bg,np.ones(bg.shape[:2],bool)),changed_bbox=box(np.any(end!=bg,axis=-1)))
    dump(out/'baseline.json',summary)
    return write_seal(out)

def diagnose(assets,base,out):
    verify(base);r=load(base/'baseline.json')
    if r['schema']!='distance-baseline-v1' or r['source_hashes']!=sources():
        raise ValueError('baseline renderer/source identity changed; use the original checkout/build')
    g=load(base/'fit.json')['gain'];p=Projector(assets,CAMERA);new_dir(out);results={};by_texel={}
    for n,c in TARGETS.items():
        s=sample(p,c,SPRUCE,g);obs=four.FACE.crop(base/'originals'/(n+'.png'))
        m=s['mask'];stats,common,variants=probe(s,obs,m,planes=True)
        if r['targets'][n]['face']!=stats['baseline_all_face']:raise ValueError('baseline replay differs')
        results[n]=stats;by_texel[n]=per_texel(s,obs,m)
        strip=probe_strip(obs,common,variants)
        if strip is not None:strip.save(out/(n+'-comparison.png'))
    pairs=[('near','middle'),('middle','far_center'),('far_left','far_center'),('far_center','far_right'),('far_left','far_right')]
    dump(out/'diagnosis.json',dict(baseline_seal_sha256=digest(base/'SHA256SUMS'),targets=results,
        equal_weight_common_texels={i+'__'+j:paired_texels(by_texel[i],by_texel[j]) for i,j in pairs}))
    dump(out/'observed_by_texel.json',by_texel);verify(base)
    return write_seal(out)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);subs=cli.add_subparsers(dest='cmd',required=True)
    for cmd,label in [('baseline','captures'),('probe','baseline')]:
        a=subs.add_parser(cmd);a.add_argument('--assets',required=True,type=Path)
        a.add_argument('--'+label,required=True,type=Path);a.add_argument('--out',required=True,type=Path)
    a=cli.parse_args()
    print(baseline(a.assets,a.captures,a.out) if a.cmd=='baseline' else diagnose(a.assets,a.baseline,a.out))

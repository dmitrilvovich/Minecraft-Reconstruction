"""Locked four-cell appearance baseline and fixed, diagnostic-only sampling tests."""
import csv
import gzip
import io
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'four_cell'))
import four
from four import two

CAMERA = four.HERE/'capture.json'
# Index 0..3 is exactly the published board's native projector. Index 4 is far center.
CELLS = four.CELLS + [[0, 81, -10]]
TARGETS = {'near': 0, 'middle': 1, 'far_center': 4, 'far_left': 2, 'far_right': 3}
NAMES = ('empty','oak',*TARGETS,'empty_end')
SPRUCE = 'spruce_planks'
STEPS = [('nearest',0,0),('u_minus_half_px',-.5,0),('u_plus_half_px',.5,0),
         ('v_minus_half_px',0,-.5),('v_plus_half_px',0,.5)]
PHASE_NAMES = ('below_1_8','1_8_to_1_4','at_least_1_4')
digest = two.digest
dump = two.write_json
load = two.read_json

class Projector(four.Projector):
    def geometry(self, cell, shape):
        if cell in range(4):
            return super().geometry(cell,shape)
        if cell != 4 or tuple(shape) != (0,16):
            raise ValueError('only one additional pose: full cube at (0,81,-10)')
        key=(cell,shape)
        if key not in self.cache:
            # Same eye, pixel centers, focal length and south face. The centered eye
            # is strictly inside the face footprint in x/y, so no side can be first.
            y,x = np.indices((96,96)); u = 240+(2*x-95)*13; v = 240+(2*y-95)*13
            hit=(u>=0)&(u<480)&(v>=0)&(v<480)
            st=np.stack([u,v],axis=-1)/480; st[~hit]=0
            self.cache[key]=(hit.astype('uint8')*13,st)
        return self.cache[key]

def sample(p, cell, state, gain):
    recipes=p.recipes[state]
    if len(recipes)!=1: raise ValueError('requires one declared south-face recipe; no best-variant selection')
    shape,(u,v,U,V),tex=recipes[0]
    depth,st=p.geometry(cell,shape);mask=depth!=0
    coord=np.array([u,v])+st*np.array([U-u,V-v])
    indices=np.floor(coord).astype(int).clip(0,15)
    raw=tex[indices[:,:,1],indices[:,:,0]]
    d,rgb=next(p.layers(cell,state,np.array(gain)))
    assert np.array_equal(d,depth) and np.array_equal(rgb[mask],to_rgb(raw[mask],gain))
    assert U>u and V>v  # for only the full planks, stone bricks or slabs in this diagnostic
    # Exact texture coords in units of 1/30 texel, including the ordinary slab side UVs.
    # This affects diagnostics only. The frozen nearest RGB above comes from the published sampler.
    y,x=np.indices((96,96));wx,_,z=CELLS[cell];axial=3-z
    numer=np.stack([240-480*wx+(2*x-95)*axial,240+(2*y-95)*axial],axis=-1)
    np.testing.assert_allclose(numer[mask]/30,coord[mask],rtol=0,atol=1e-12)
    return dict(mask=mask,coord=coord,raw=raw,ind=indices,rgb=rgb,tex=tex,uv_bounds=(u,v,U,V),
                numer=numer,depth=axial,cell=cell,gain=np.array(gain))

def to_rgb(raw,gain):
    return np.rint(raw*np.asarray(gain)).clip(0,255).astype(np.uint8)

def inner(mask):
    return np.array(Image.fromarray(mask.astype('uint8')*255).filter(ImageFilter.MinFilter(3)))!=0

def phase_info(s):
    rem=s['numer']%30
    phase=np.minimum(rem,30-rem).min(axis=-1)/30
    return phase,np.digitize(phase,[.125,.25])

def errstat(obs,pred,m):
    if not np.any(m):return {'pixels':0,'exact':0,'mae':None,'bias_rgb':None}
    d=obs[m].astype(np.int32)-pred[m].astype(np.int32)
    return dict(pixels=len(d),exact=int(np.all(d==0,axis=-1).sum()),mae=float(np.abs(d).mean()),
                bias_rgb=d.mean(0).tolist())

def box(mask):
    yy,xx=np.where(mask)
    return [int(xx.min()+272),int(yy.min()+192),int(xx.max()+273),int(yy.max()+193)] if len(xx) else None

def occupancy(obs,bg,hit):
    ch=np.any(obs!=bg,axis=-1)
    return dict(changed_outside=int((ch&~hit).sum()),unchanged_inside=int((~ch&hit).sum()),
                predicted_bbox_f2_xyxy_exclusive=box(hit),changed_bbox_f2_xyxy_exclusive=box(ch))

def phase_stats(s,obs,mask,pred):
    _,bins=phase_info(s)
    return {n:errstat(obs,pred,mask&(bins==i)) for i,n in enumerate(PHASE_NAMES)}

def info_visual(dst,obs,pred,mask,s):
    phase,_=phase_info(s);res=np.minimum(255,np.abs(obs.astype(int)-pred)*6).astype(np.uint8)
    uv=np.zeros_like(pred);uv[mask]=np.rint(np.clip(s['coord'][mask]/16,0,1)*255).astype(np.uint8)[:,[0,1,0]]
    uv[:,:,2]=0
    edges=np.zeros(mask.shape,np.uint8);edges[mask]=np.rint((1-2*phase[mask])*255).astype(np.uint8)
    im=Image.new('RGB',(844,186),'#182632');draw=ImageDraw.Draw(im)
    for i,(name,a) in enumerate([('Observed',obs),('Frozen prediction',pred),('Abs residual x6',res),
                                  ('U = red, V = green',uv),('White = texel edge',edges)]):
        draw.text((8+168*i,6),name,fill='white')
        im.paste(Image.fromarray(a).convert('RGB').resize((148,148),Image.Resampling.NEAREST),(8+i*168,27))
    im.save(dst/'diagnostic.png')
    for name,a in [('observed',obs),('prediction',pred),('residual-x6',res),('silhouette',mask.astype(np.uint8)*255)]:
        Image.fromarray(a).save(dst/(name+'.png'))

def pixel_table(dst,obs,bg,pred,hit,s):
    phase,_=phase_info(s);tex=s['ind'];ins=inner(hit);delta=obs.astype(int)-pred
    with dst.open('wb') as f,gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0) as z,io.TextIOWrapper(z,encoding='ascii',newline='') as t:
        w=csv.writer(t)
        w.writerow('screen_x screen_y hit face_outline u_texels v_texels texel_i texel_j edge_dist_texels raw_r raw_g raw_b pred_r pred_g pred_b obs_r obs_g obs_b delta_r delta_g delta_b plate_r plate_g plate_b'.split())
        for y,x in np.ndindex(hit.shape):
            face=[*s['coord'][y,x],*tex[y,x],phase[y,x],*s['raw'][y,x]] if hit[y,x] else ['']*8
            w.writerow([272+x,192+y,int(hit[y,x]),int(hit[y,x] and not ins[y,x]),*face,
                        *pred[y,x],*obs[y,x],*delta[y,x],*bg[y,x]])

def probe(s,obs,visible,planes=False):
    # Common inner surface for *all* alternatives. No extrapolation over an atlas/shape edge.
    nu,nv=s['numer'].transpose(2,0,1);a,b,A,B=s['uv_bounds'];tex=s['tex'];g=s['gain'];d=s['depth']
    m=inner(visible)&(nu>=30*a+15)&(nu<=30*A-15)&(nv>=30*b+15)&(nv<=30*B-15)
    def texel(x,y):return tex[y.clip(0,15),x.clip(0,15)].astype(float)
    step=16*s['depth']/240
    variants={}
    for name,du,dv in STEPS:
        # A half screen pixel is exactly d/30 texel. On a boundary floor chooses the higher index.
        variants[name]=to_rgb(texel((nu+int(2*du)*d)//30,(nv+int(2*dv)*d)//30),g)
    ix=(nu-15)//30;iy=(nv-15)//30
    fu=((nu-15)%30)[:,:,None];fv=((nv-15)%30)[:,:,None]
    raw=((30-fv)*((30-fu)*texel(ix,iy)+fu*texel(ix+1,iy))+
         fv*((30-fu)*texel(ix,iy+1)+fu*texel(ix+1,iy+1)))/900
    variants['bilinear_level0_rgb8']=to_rgb(raw,g)
    # One square screen pixel on this fronto-parallel face. Integrate the piecewise-constant
    # level-0 texture over its footprint; exact overlap lengths in 1/30-texel units.
    def footprint(n):
        lo=n-d;hi=n+d;j=lo//30
        w0=np.minimum(hi,30*(j+1))-lo
        return j,w0[:,:,None],(2*d-w0)[:,:,None]
    x0,wx0,wx1=footprint(nu);y0,wy0,wy1=footprint(nv)
    area=(wy0*(wx0*texel(x0,y0)+wx1*texel(x0+1,y0))+
          wy1*(wx0*texel(x0,y0+1)+wx1*texel(x0+1,y0+1)))/(2*d)**2
    variants['one_pixel_box_level0_rgb8']=to_rgb(area,g)
    assert np.array_equal(variants['nearest'][m],s['rgb'][m])
    by_variant={k:errstat(obs,img,m) for k,img in variants.items()}
    # Lighting diagnostic: split using the predicted 2x2 source footprint ONLY.
    corners=np.stack([texel(ix,iy),texel(ix+1,iy),texel(ix,iy+1),texel(ix+1,iy+1)])
    contrast=(corners.max(0)-corners.min(0)).max(axis=-1)
    by_contrast={kind:errstat(obs,s['rgb'],m&cond) for kind,cond in
                 [('flat',contrast==0),('1_to_15',(contrast>0)&(contrast<16)),('16_plus',contrast>=16)]}
    stats=dict(face_pixels=int(visible.sum()),comparison_pixels=int(m.sum()),texels_per_pixel=step,
                baseline_all_face=errstat(obs,s['rgb'],visible),baseline_face_interior=errstat(obs,s['rgb'],inner(visible)),
                baseline_by_texel_edge_all_face=phase_stats(s,obs,visible,s['rgb']),fixed_probes_common_interior=by_variant,
                fixed_bilinear_by_edge_common_interior=phase_stats(s,obs,m,variants['bilinear_level0_rgb8']),
                fixed_box_by_edge_common_interior=phase_stats(s,obs,m,variants['one_pixel_box_level0_rgb8']),
                nearest_by_edge_common_interior=phase_stats(s,obs,m,s['rgb']),source_contrast_nearest_common_interior=by_contrast)
    if m.any():
        # Example is deliberately the worst frozen-nearest pixel, not a typical pixel or an exclusion.
        e=np.abs(s['rgb'].astype(int)-obs).sum(axis=-1)
        y,x=np.unravel_index(np.argmax(np.where(m,e,-1)),m.shape)
        stats['max_sum_abs_nearest_example']=dict(f2_xy=[int(x)+272,int(y)+192],uv_texels=(s['numer'][y,x]/30).tolist(),
            texel_ij=s['ind'][y,x].tolist(),raw_texel_rgb=s['raw'][y,x].tolist(),observed_rgb=obs[y,x].tolist(),
            diagnostic_rgb={n:a[y,x].tolist() for n,a in variants.items()})
    return (stats,m,variants) if planes else stats

def probe_strip(obs,m,variants):
    # Exactly the same support in every panel; slate denotes unexamined (never a fitted value).
    nearest=variants['nearest'];bil=variants['bilinear_level0_rgb8'];area=variants['one_pixel_box_level0_rgb8']
    err=lambda a:np.minimum(255,np.abs(a.astype(int)-obs)*6).astype(np.uint8)
    y,x=np.where(m)
    if not len(x):return None
    rect=(x.min()-1,y.min()-1,x.max()+2,y.max()+2)
    im=Image.new('RGB',(900,114),'#1c2a37');draw=ImageDraw.Draw(im)
    for i,(name,a) in enumerate([('Observed',obs),('Nearest',nearest),('Level-0 bilinear',bil),('Pixel box',area),
                                 ('Nearest error x6',err(nearest)),('Box error x6',err(area))]):
        frame=np.where(m[:,:,None],a,np.array([56,65,78],np.uint8))
        patch=Image.fromarray(frame).crop(rect)
        factor=min(132/patch.width,86/patch.height)
        patch=patch.resize((max(1,int(patch.width*factor)),max(1,int(patch.height*factor))),Image.Resampling.NEAREST)
        draw.text((i*150+5,2),name,fill='white');im.paste(patch,(i*150+5,22))
    return im

def per_texel(s,obs,m):
    i,j=s['ind'].transpose(2,0,1); rows={}
    for y,x in np.ndindex((16,16)):
        h=m&(i==x)&(j==y)
        if h.any():
            stats=errstat(obs,s['rgb'],h)
            stats.update(observed_mean_rgb=obs[h].mean(0).tolist(),
                         distinct_observed_rgb=len(np.unique(obs[h],axis=0)))
            rows[f'{x},{y}']=stats
    return rows

def paired_texels(rows1,rows2):
    keys=sorted(rows1.keys()&rows2.keys())
    if not keys:return {'common_texels':0,'mean_abs_difference_of_mean_observed_rgb':None,'signed_rgb_second_minus_first':None}
    d=np.array([np.array(rows2[k]['observed_mean_rgb'])-rows1[k]['observed_mean_rgb'] for k in keys])
    return dict(common_texels=len(keys),mean_abs_difference_of_mean_observed_rgb=float(np.abs(d).mean()),
                signed_rgb_second_minus_first=d.mean(0).tolist())

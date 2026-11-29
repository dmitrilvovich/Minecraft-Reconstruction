"""Independent forward texel rasterization and deliberately broken capture controls."""
import argparse
import csv
import gzip
from fractions import Fraction as F
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image
from baseline import baseline, diagnose, verify
from sampling import CAMERA, CELLS, Projector, SPRUCE, TARGETS, load, probe, sample, four
from reference4 import Atlas, estimate_gain

def raster(tex,wx,z):
    # Project each texel's four boundaries into the image; do not call the inverse ray sampler.
    yy,xx=np.indices((96,96));cx=(2*xx+1-96)*(3-z);cy=(2*yy+1-96)*(3-z)
    ij=np.full((96,96,2),-1);rgb=np.zeros((96,96,3),np.uint8)
    for j in range(16):
        for i in range(16):
            left=30*(16*wx+i-8);top=30*(j-8)
            m=(left<=cx)&(cx<left+30)&(top<=cy)&(cy<top+30)
            assert np.all(ij[m]==-1);ij[m]=[i,j];rgb[m]=tex[j,i]
    return ij,rgb

def blend_at(tex,x,y,mode):
    # Independent scalar rational arithmetic and explicit overlap against texel rectangles.
    X=x-F(1,2);Y=y-F(1,2);i=int(X//1);j=int(Y//1);a=X-i;b=Y-j
    if mode=='linear':
        return [round(sum(int(tex[j+v,i+u,k])*wu*wv for u,wu in [(0,1-a),(1,a)] for v,wv in [(0,1-b),(1,b)])) for k in range(3)]
    if mode=='box':
        half=F(13,30);overlap=lambda z,l:max(F(0),min(z+half,l+1)-max(z-half,l))
        terms=[(ii,jj,overlap(x,ii)*overlap(y,jj)) for ii in range(int(x)-1,int(x)+2) for jj in range(int(y)-1,int(y)+2)]
        assert sum(w for _,_,w in terms)==(2*half)**2
        return [round(sum(int(tex[jj,ii,k])*w for ii,jj,w in terms if w)/(2*half)**2) for k in range(3)]
    return tex[int(y),int(x+F(13,30))]

def checks(assets):
    atlas=Atlas(assets);tex=atlas.texture[SPRUCE];oak=atlas.texture['oak_planks']
    full=np.full((480,640,3),[142,172,216],np.uint8);bg=full[192:288,272:368]
    ones=np.ones(3);p=Projector(assets,CAMERA)
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp);src=t/'frames';src.mkdir();pri=t/'baseline';alt=t/'probe'
        def save(name,patch):
            pic=full.copy();pic[192:288,272:368]=patch;Image.fromarray(pic).save(src/(name+'.png'))
        save('empty',bg)
        ij,raw=raster(oak,0,0);m=ij[:,:,0]!=-1;cal=bg.copy()
        cal[m]=np.rint(raw[m]*[.80,.82,.85]).astype(np.uint8);save('oak',cal)
        gain=estimate_gain(atlas,cal)
        counts={}
        for name,cell in TARGETS.items():
            wx,_,z=CELLS[cell];ij,raw=raster(tex,wx,z);hit=ij[:,:,0]!=-1
            s=sample(p,cell,SPRUCE,gain);assert np.array_equal(hit,s['mask'])
            assert np.array_equal(ij[hit],s['ind'][hit]) and np.array_equal(raw[hit],s['raw'][hit])
            expected=bg.copy();expected[hit]=np.rint(raw[hit]*gain).astype(np.uint8)
            save(name,expected);counts[name]=int(hit.sum())
        assert counts==dict(near=6400,middle=1156,far_center=324,far_left=342,far_right=342)
        closing=bg.copy();closing[0,0,0]+=1;save('empty_end',closing)
        baseline(assets,src,pri);summary=load(pri/'baseline.json');fit=load(pri/'fit.json')
        np.testing.assert_allclose(fit['gain'],gain,rtol=0,atol=1e-14)
        assert summary['closing_plate']['exact']==9215
        for name,n in counts.items():
            v=summary['targets'][name];assert v['all_pixels']['exact']==9216 and v['face']['exact']==n
            q=v['mask_vs_plate'];assert q['changed_outside']==q['unchanged_inside']==0
            with gzip.open(pri/name/'pixels.csv.gz','rt') as f:rows=list(csv.DictReader(f))
            assert len(rows)==9216 and sum(int(r['hit']) for r in rows)==n
            assert all(r['u_texels']=='' for r in rows if r['hit']=='0')
        diagnose(assets,pri,alt);diag=load(alt/'diagnosis.json')
        for name in TARGETS:
            stats=diag['targets'][name]
            assert stats['fixed_probes_common_interior']['nearest']['mae']==0
            assert stats['fixed_probes_common_interior']['bilinear_level0_rgb8']['mae']>0
        # Inject sub-texel linear sampling or a +1/2 screen-pixel U phase while holding
        # all domains, silhouettes, materials and brightness fixed. Test separation.
        s=sample(p,4,SPRUCE,ones);hit=s['mask'];d=13
        for mode,expected_name in [('linear','bilinear_level0_rgb8'),('shift','u_plus_half_px'),('box','one_pixel_box_level0_rgb8')]:
            obs=s['rgb'].copy()
            for y,x in np.argwhere(hit):
                u=8+F(int(2*x-95)*d,30);v=8+F(int(2*y-95)*d,30)
                if F(1,2)<=u<=F(31,2) and F(1,2)<=v<=F(31,2):
                    obs[y,x]=blend_at(tex,u,v,mode)
            pr=probe(s,obs,hit)['fixed_probes_common_interior']
            assert pr[expected_name]['mae']==0 and pr['nearest']['mae']>0
            assert all(v['mae']>0 for k,v in pr.items() if k!=expected_name)
        # Uniform lighting perturbation and a one-pixel silhouette translation are recorded independently.
        from sampling import occupancy, errstat
        obs=s['rgb'].copy();obs[hit]+=5
        assert errstat(obs,s['rgb'],hit)['bias_rgb']==[5,5,5]
        pic=np.where(hit[:,:,None],s['rgb'],bg);shifted=np.roll(pic,1,axis=1)
        assert occupancy(shifted,bg,hit)['changed_outside']==18==occupancy(shifted,bg,hit)['unchanged_inside']
        try:baseline(assets,src,pri)
        except FileExistsError:pass
        else:raise AssertionError('overwrote sealed baseline')
        for tampered in (pri/'originals'/'far_left.png',pri/'near'/'residual-x6.png'):
            contents=tampered.read_bytes();tampered.write_bytes(contents+b'tamper')
            try:diagnose(assets,pri,t/'tampered')
            except ValueError as exc:assert 'invalid sealed file' in str(exc)
            else:raise AssertionError('unverified capture')
            tampered.write_bytes(contents)
        verify(pri)
        print('PASS: five independent silhouettes and texel/RGB maps:',counts)
        print('PASS: end-to-end oak fit, 46,080 pixel rows, closing-plate drift, exact original model')
        print('PASS: separable fixed bilinear, pixel-footprint and UV-phase injections; brightness vs silhouette; seal and no-overwrite')
if __name__=='__main__':
    q=argparse.ArgumentParser();q.add_argument('assets',type=Path);checks(q.parse_args().assets)

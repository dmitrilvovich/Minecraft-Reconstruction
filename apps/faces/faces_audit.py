"""Post-seal independent audit for the frozen oblique experiment."""
import argparse,time
from pathlib import Path
import numpy as np
from PIL import Image
from faces_run import BOARDS,board,calib_board,lock,inventory,read,write,sha
from screen_oracle import Painter, FACES,NAMES,OFF,cost
from proof import verify
TRUTH={'bricks':(10,0,0),'overhang':(2,7,6)}
def rgb(p):
    with Image.open(p) as im:return np.array(im.convert('RGB'))
def independent_fit(assets,src,directions):
    gains={};rect=np.s_[90:166,90:166]
    for f in directions:
        p=Painter(assets,calib_board(f)).layers({f:[1,1,1]},'nearest')
        raw=p.rgb[0,1][rect].reshape(-1,3).astype(float)
        im=rgb(src/('oak_'+f+'.png'));plate=rgb(src/('empty_'+f+'.png'))
        shape=np.zeros((480,640),bool);shape[200:280,280:360]=True
        assert np.array_equal((im!=plate).any(2),shape)
        y=im[202:278,282:358].reshape(-1,3)
        g=np.einsum('ij,ij->j',raw,y)/np.einsum('ij,ij->j',raw,raw)
        assert np.all(abs(np.rint(raw*g)-y).mean(0)<=1)
        gains[f]=g.tolist()
    return gains
def audit(assets,sealed,seal,out):
    if sha(sealed/'seal.json')!=seal or read(sealed/'seal.json')!=inventory(sealed) or read(sealed/'run.json')['freeze']!=lock():
        raise ValueError('seal or code changed')
    if out.resolve().is_relative_to(sealed.resolve()):raise ValueError('audit outside seal')
    out.mkdir(parents=True,exist_ok=False);cfg=board('oblique');src=sealed/'originals'
    gains=independent_fit(assets,src,BOARDS['part2']['directions'])
    assert read(sealed/'calibration.json')['gains']==gains
    bg=rgb(src/'empty_oblique.png');drift=int((bg!=rgb(src/'empty_end.png')).any(2).sum())
    x,y,w,h=cfg['working_rectangle'];crop=np.s_[y:y+h,x:x+w]
    oa=Painter(assets,cfg);control=oa.edge==0
    for fid,_ in oa.ge.values():control &= (fid<=0)
    south=np.ones((480,640),bool);south[crop]=control
    deviation=read(sealed/'run.json')['declared_setup_deviation']
    ans={'seal':seal,'background_drift':drift,'declared_setup_deviation':deviation,'results':{}}
    for method in ('nearest','footprint'):
        p=oa.layers(gains,method);safe=np.ones((480,640),bool);safe[crop]=p.mask
        for name,truth in TRUTH.items():
            tic=time.perf_counter();path=sealed/name/method;r=read(path/'result.json');r['trace']=read(path/'trace.json')
            assert r['ledger']==NAMES and r['initial_domains']==[8191]*len(truth)
            obs=rgb(src/(name+'.png'));outside=np.ones((480,640),bool);outside[crop]=False
            base=int(cost(bg[outside],obs[outside]).sum())
            q=verify(p,bg[crop],obs[crop],r,base)
            assert tuple(r['witness']) in map(tuple,q['optimal_scenes'])
            raw,own,faces,z,_=p.draw(r['witness'],bg[crop],variants=r['variants'])
            assert all(type(v)==int and 0<=v<OFF[s+1]-OFF[s] for s,v in zip(r['witness'],r['variants']))
            pred=bg.copy();pred[crop]=raw
            assert int(cost(pred[safe],obs[safe]).sum())==q['best']
            assert np.array_equal(rgb(path/'predicted.png')[safe],pred[safe])
            delta=np.minimum(255,6*np.abs(pred.astype(int)-obs)).astype('uint8')
            assert np.array_equal(rgb(path/'residual-x6.png')[safe],delta[safe])
            for n,arr in [('mask',safe*255),('face-index',faces+1),('owner-index',own)]:
                if n!='mask':
                    full=np.zeros_like(safe,dtype='uint8');full[crop]=arr;arr=np.where(safe,full,255)
                assert np.array_equal(np.array(Image.open(path/(n+'.png'))),arr)
            met=np.load(path/'axial-depth.npy',allow_pickle=False);expected=np.full(safe.shape,np.nan)
            expected[crop]=np.where(p.mask&(own>0),z,np.nan)
            assert np.allclose(met,expected,equal_nan=True,rtol=1e-10,atol=1e-10)
            true,own,faces,_,_=p.draw(truth,bg[crop],observed=obs[crop])
            ownfull=np.zeros_like(safe,dtype='uint8');ownfull[crop]=own
            ff=np.full_like(safe,-1,dtype='int8');ff[crop]=faces
            pred=bg.copy();pred[crop]=true;err=pred.astype(int)-obs
            sil=int((safe&((ownfull!=0)!=(bg!=obs).any(2))).sum())
            rows={}
            for c,label in enumerate(cfg['labels'],1):
                for i,f in enumerate(FACES):
                    m=safe&(ownfull==c)&(ff==i)
                    if m.any():rows[label+'/'+f]=dict(pixels=int(m.sum()),mae=float(abs(err[m]).mean()),signed_observed_minus_predicted=(-err[m]).mean(0).tolist())
            m=safe&(ownfull==0);rows['background']=dict(pixels=int(m.sum()),mae=float(abs(err[m]).mean()))
            truth_ok=list(truth) in q['optimal_scenes'];unique=q['optimal_scenes']==[list(truth)]
            verdict='INVALID SETUP' if drift or deviation else 'FAIL' if not truth_ok else 'PARTIAL' if sil or not unique or any(x['mae']>1 for x in rows.values()) else 'PASS'
            by_support={}
            for group,m in [('old-south',south),('added',safe&~south)]:
                by_support[group]={}
                for i,f in enumerate(['background',*FACES]):
                    h=m&(ff==i-1)
                    if h.any():by_support[group][f]=dict(pixels=int(h.sum()),mae=float(abs(err[h]).mean()))
            q.update(by_support=by_support,verdict=verdict,truth_optimal=truth_ok,regions=rows,silhouette_disagreements=sil,scored_pixels=int(safe.sum()),audit_seconds=time.perf_counter()-tic)
            ans['results'][name+'/'+method]=q
    write(out/'audit.json',ans);return ans
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('assets','sealed','out'):ap.add_argument('--'+k,type=Path,required=True)
    ap.add_argument('--seal',required=True);a=ap.parse_args()
    print({k:v['verdict'] for k,v in audit(a.assets,a.sealed,a.seal,a.out)['results'].items()})

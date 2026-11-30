"""Independent synthetic acceptance, legacy-mask comparison, and repeated CLI timings."""
import argparse,itertools,platform,subprocess,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from faces_run import BOARDS,HERE,ORDER,board,calib_board,diag,fit,inventory,lock,read,sha,write
from render import Atlas,Camera,SHAPES,search,sampled
from models import catalog
from screen_oracle import Painter,cost,OFF
from proof import Scores,verify
from faces_audit import audit,independent_fit
from fixtures import LIGHT,create,plate,save
from project import Atlas as South,frame as load_image
from models import legacy
def compare(a,p):
    safe=a.safe;assert np.array_equal(safe,p.mask)
    n=0;pairs=0;depth_err=0.
    for c in range(len(a.cells)):
        for k,shape in enumerate(SHAPES):
            t,_,f=a.geo[c][shape];ff,z=p.ge[c,k]
            assert np.array_equal(f[safe],ff[safe]);use=safe&(f>=0)
            if use.any():depth_err=max(depth_err,float(abs(t[use]-z[use]).max()))
            assert np.allclose(t[use],z[use],rtol=1e-10,atol=1e-10)
        for i in range(16):
            s=np.searchsorted(OFF,i,side='right')-1
            hit=safe if s==0 else safe&(p.ge[c,(s-1)%3][0]>=0)
            assert np.array_equal(a.pic[c,i][hit],p.rgb[c,i][hit]),(c,i)
            pairs+=1;n+=int(hit.sum()) if s else 0
    return dict(layers=pairs,compared_foreground_RGB_pixels=n,mask_differences=0,RGB_differences=0,max_axial_depth_error=depth_err)
def counts(vals,mask):
    u,n=np.unique(vals[mask],return_counts=True)
    return {str(int(k)):int(v) for k,v in zip(u,n)}
def coverage(a,old,folder):
    assert not (old.safe&~a.safe).any()
    added=a.safe&~old.safe
    normals=np.zeros_like(a.safe,'uint8')
    for ge in a.geo:
        for _,_,face in ge.values():
            for i in range(1,6):normals[face==i]|=1<<(i-1)
    assert not (added & (normals==0)).any()
    # One byte per pixel: bits 0..4 = north, east, west, up, down. Nonzero
    # values only on ADDED pixels. Ambiguous possible normals are not double-counted.
    full=np.zeros((480,640),'uint8');full[a.cam.crop]=np.where(added,normals,0)
    save(folder/'added-directions.png',full)
    for n,m in [('old',old.safe),('extended',a.safe)]:
        b=np.ones((480,640),'uint8')*255;b[a.cam.crop]=m*255;save(folder/(n+'-mask.png'),b)
    return dict(old=307200-int((~old.safe).sum()),extended=307200-int((~a.safe).sum()),added=int(added.sum()),
                retained=int((old.safe&a.safe).sum()+307200-65536),withheld=int((~a.safe).sum()),
                reason_combinations=counts(a.reason,~a.safe),added_possible_non_south_directions={
                    '+'.join(ORDER[i+1] for i in range(5) if int(k)&(1<<i)):v
                    for k,v in counts(normals,added).items()})
def gold(assets):
    names,rs=catalog(assets);vv,uu=np.indices((16,16));tex=np.stack((uu*13,vv*15,(uu+3*vv)%17),axis=-1).astype('uint8')
    checked=0
    for f,direction in enumerate(ORDER):
        cam=Camera(calib_board(direction));m=np.zeros((256,256),bool)
        us=np.array([1,6,12]);vs=np.array([3,9,14]);m[88+vs*5+2,88+us*5+2]=True
        for j,(shape,recipes) in enumerate(rs[names.index('stone')]):
            A,rect,_=recipes[f];half=(j>=2 and direction in ('up','down'))
            ux=15-us if bool(j%2)^half else us;vy=15-vs if half else vs
            for mode in ('nearest','footprint'):
                got=sampled(cam,(0,81,0),shape,f,(A,rect,tex),m,mode)
                assert np.allclose(got,tex[vy,ux],atol=1e-8,rtol=0),(direction,j,mode)
                checked+=len(us)
    return checked

def filter_probes(assets):
    # Independent forward-coverage integrals against inverse-filtered raw RGB,
    # before gain/rounding. Include partially covered pixels and UV discontinuities.
    cfg=board('oblique');cam=Camera(cfg);p=Painter(assets,cfg);_,rs=catalog(assets)
    y,x=np.indices((16,16));tex=np.stack((255*((x+y)%2),17*x,17*y),-1).astype('uint8')
    compared=partial=0;worst=0.
    for (c,k,f),(yy,xx,uv,mat,den) in p.data.items():
        good=(p.edge[yy,xx]==0)&(p.ge[c,k][0][yy,xx]==f)
        if not good.any():continue
        mask=np.zeros((256,256),bool);mask[yy[good],xx[good]]=True
        recipe=rs[1+k][0][1][f]
        actual=sampled(cam,np.array(cfg['cells'][c]),SHAPES[k],f,(recipe[0],recipe[1],tex),mask,'footprint')
        expected=(mat@tex.reshape(256,3))[good]/den[good,None]
        worst=max(worst,float(abs(actual-expected).max()));compared+=len(actual)
        partial+=int(((den[good]<1-1e-8)&(den[good]>1e-8)).sum())
    assert partial and worst<1e-6
    return dict(raw_RGB_max_error=worst,pixels=compared,partial_pixel_footprints=partial)

def run(assets,out,rounds):
    if rounds<1:raise ValueError('at least one timed round')
    out.mkdir(parents=True,exist_ok=False);freeze=lock();src=out/'synthetic-originals';create(assets,src)
    summary=dict(scope='synthetic only',freeze=freeze,python=platform.python_version(),numpy=np.__version__,machine=platform.machine(),
                 tag_probes=gold(assets),filter_probes=filter_probes(assets),layers={},checks={},timings=[],runs={})
    allfit=fit(assets,src,ORDER)
    assert allfit['gains']==independent_fit(assets,src,ORDER)
    gains=allfit['gains'];write(out/'six-control-fits.json',allfit)
    # Separate clean command invocations keep launch, calibration, I/O and all diagnostics in the timing.
    seals=[]
    for i in range(rounds):
        dest=out/('sealed-'+str(i+1));t=time.perf_counter()
        proc=subprocess.run([sys.executable,str(HERE/'faces_run.py'),'--assets',str(assets),'--captures',str(src),'--out',str(dest)],capture_output=True,text=True,check=True)
        elapsed=time.perf_counter()-t;s=proc.stdout.strip();assert sha(dest/'seal.json')==s;seals.append(s)
        item={'paired_command_seconds':elapsed,'methods':{}}
        for n,m in itertools.product(BOARDS['part2']['targets'],('nearest','footprint')):
            path=dest/n/m;item['methods'][n+'/'+m]=read(path/'timing.json')
            if i:
                a=read(path/'result.json');b=read(out/'sealed-1'/n/m/'result.json')
                del a['seconds'],b['seconds'];assert a==b
                for f in ('trace.json','predicted.png','mask.png','face-index.png','axial-depth.npy'):
                    assert sha(path/f)==sha(out/'sealed-1'/n/m/f)
        summary['timings'].append(item)
    write(out/'pre-audit-seals.json',seals)
    measured=audit(assets,out/'sealed-1',seals[0],out/'independent-audit')
    for k,q in measured['results'].items():
        assert q['optima']==1 and q['truth_optimal'] and q['silhouette_disagreements']==0
        if k.endswith('/footprint'):assert q['verdict']=='PASS'
    summary['seals']=seals;summary['oblique_acceptance']=measured['results']
    bg=plate(6);crop=np.s_[112:368,192:448];crops=out/'extended';crops.mkdir()
    for name in ('oblique','reverse','doorway'):
        cfg=board(name);p=Painter(assets,cfg)
        if name=='doorway':
            worlds={'open':(10,10,10,1,0,1,1,0,1,1),'blocked':(10,10,10,1,7,1,1,0,1,12)}
        elif name=='reverse':worlds={'rotated-stone':(2,7,6)}
        else:worlds={'overhang':(2,7,6)}
        p.layers(gains,'footprint');targets={}
        for k,world in worlds.items():
            vs=[0]*len(world)
            if 7 in world:vs[world.index(7)]=3
            obs=bg.copy();obs[crop]=p.draw(world,bg[crop],variants=vs)[0];targets[k]=obs
        if name=='oblique':
            w=worlds['overhang'];obs=targets['overhang'].copy();alt,own,faces,_,_=p.draw(w,bg[crop],variants=[0,0,0])
            # A different stone variant on alternate columns is not a legal coherent cube.
            use=(own==2)&((np.indices(own.shape)[1]%2)==0)
            obs[crop][use]=alt[use];targets['incoherent']=obs;worlds['incoherent']=w
        for mode in ('nearest','footprint'):
            p.layers(gains,mode);t=time.perf_counter();a=Atlas(assets,cfg,gains,mode);prep=time.perf_counter()-t
            summary['layers'][name+'/'+mode]=compare(a,p)
            single=Atlas(assets,cfg,{'south':gains['south']},mode)
            if name=='doorway':
                old=South(assets,gains['south'],mode)
                assert np.array_equal(old.safe,single.safe)
                assert np.array_equal(old.pic[:,:,old.safe],a.pic[:,:,old.safe])
                if mode=='footprint':summary['doorway_coverage']=coverage(a,old,out)
            else:
                old=single
                summary['checks'][name+'/coverage']=dict(south_only=307200-int((~old.safe).sum()),extended=307200-int((~a.safe).sum()),
                    max_candidate_cells_per_ray=int((a.z[:,1]>0).sum(0).max()),multi_owner_rays=int(((a.z[:,1]>0).sum(0)>1).sum()),
                    state_dependent_entry_rays=int(np.logical_or.reduce([np.isfinite(g[SHAPES[0]][0])&np.isfinite(g[sh][0])&
                      (abs(np.nan_to_num(g[SHAPES[0]][0],posinf=0)-np.nan_to_num(g[sh][0],posinf=0))>1e-8) for g in a.geo for sh in SHAPES[1:]]).sum()))
            for k,w in worlds.items():
                obs=targets[k];r,win,vs,output=search(a,bg,obs)
                q=verify(p,bg[crop],obs[crop],r,exhaustive=(name!='doorway'));assert list(w) in q['optimal_scenes']
                want=p.draw(win,bg[crop],variants=vs)
                assert np.array_equal(output[0][a.safe],want[0][a.safe])
                if name=='doorway':
                    assert q['optima']==(2 if k=='open' else 13)
                    assert {tuple(o[:-1]) for o in q['optimal_scenes']}=={w[:-1]}
                    assert {o[-1] for o in q['optimal_scenes']}==({1,2} if k=='open' else set(range(13)))
                prefix=name+'-'+k+'-'+mode;path=crops/prefix;path.mkdir()
                diag(path,a,obs,bg,output);write(path/'trace.json',r['trace'])
                write(path/'optimal.json',dict(proof=q,boxes=r['optimal_boxes'],counters=r['counters'],seconds=r['seconds']))
                added=a.safe&~old.safe;mask=a.safe;err=abs(output[0].astype(int)-obs[crop])
                f=output[2];added_owners={lab:dict(pixels=int(m.sum()),mae=float(err[m].mean()),max=int(err[m].max()))
                        for i,lab in enumerate(['background',*ORDER]) if np.any(m:=added&(f==i-1))}
                if mode=='footprint' and k!='incoherent':assert err[mask].max()==0
                summary['runs'][prefix]=dict(**q,counters=r['counters'],seconds=r['seconds'],atlas_seconds=prep,
                    added_first_hits=added_owners,scored_mae=float(err[mask].mean()),scored_max=int(err[mask].max()))
                if k=='incoherent' and mode=='footprint':
                    assert q['best']>0
                    hit=(output[1]==2)&mask
                    assert np.min(np.stack([cost(a.pic[1,v][hit],obs[crop][hit]) for v in range(OFF[7],OFF[8])]),0).sum()==0
                if name=='doorway' and mode=='footprint' and k=='open':
                    d=[1<<s|1 for s in w];d[4]=1|1<<7;d[7]=1;d[-1]=1|2|4|8
                    # Keep all states listed in the final 64-world Cartesian control.
                    for c in (0,2,6,8):d[c]=1<<w[c]
                    rr,*_=search(a,bg,obs,d)
                    summary['checks']['restricted-doorway']=verify(p,bg[crop],obs[crop],rr,exhaustive=True)
    # A difficult near-coplanar side: a center can hit yet its corner ray is parallel.
    cfg=dict(board('doorway'),cells=[[0,81,0]],labels=['A'],eye=[1+3.5/480,81.5,4])
    a=Atlas(assets,cfg,gains,'footprint');p=Painter(assets,cfg).layers(gains,'footprint');compare(a,p)
    assert (a.reason&2).any();summary['checks']['corner_at_horizon']=int(((a.reason&2)!=0).sum())
    # No scoring/image-dependent mask, including where an unknown alternative hits a rejected orientation.
    obs=plate();r,*_=search(a,bg,obs);alter=obs.copy();alter[crop][~a.safe]=255-obs[crop][~a.safe]
    rr,*_=search(a,bg,alter);assert (r['best_cost2'],r['optimal_boxes'],r['trace'])==(rr['best_cost2'],rr['optimal_boxes'],rr['trace'])
    # Invariant under a historical half-rounding edge (75 * .82) including mirrored variants.
    gg={d:[.75,.82,.88] for d in ORDER};cfg=board('doorway')
    for m in ('nearest','footprint'):
        a=Atlas(assets,cfg,gg,m);old=South(assets,gg['south'],m)
        assert np.array_equal(a.pic[:,:,old.safe],old.pic[:,:,old.safe])
    summary['checks']['legacy_layers_bitwise']=320
    # Direct end-to-end compatibility on the ORIGINAL Part 1 synthetic PNGs,
    # including positive residuals and coherent variant ambiguity, never real screenshots.
    legacy_dir=HERE.parent/'doorway';ex=legacy_dir/'examples'
    oldfit=legacy.calibrate(assets,ex/'empty.png',ex/'oak.png',out/'legacy-synthetic-fit.json')
    historical=read(legacy_dir/'evidence/audit.json')
    compat={};oldbg=load_image(ex/'empty.png')
    for mode in ('nearest','footprint'):
        at=Atlas(assets,board('doorway'),{'south':oldfit['gain']},mode)
        old=South(assets,oldfit['gain'],mode)
        assert np.array_equal(old.safe,at.safe) and np.array_equal(old.pic[:,:,old.safe],at.pic[:,:,old.safe])
        for name in ('open','blocked','scramble'):
            target=load_image(ex/(name+'.png'));r,*_=search(at,oldbg,target)
            base=np.ones((480,640),'uint8');base[crop]=0
            original=legacy.native(old,oldbg[crop],target[crop],old.safe,[8191]*10,legacy.four.raw_loss(oldbg,target,base))
            for k in ('optimal_boxes','best_cost2','trace','counters'):assert original[k]==r[k]
            assert r['best_cost2']==historical['methods'][mode][name]['cost2']
            compat[name+'/'+mode]=dict(cost2=r['best_cost2'],optimal_count=r['optimal_count'],identical_trace=True)
    summary['checks']['historical_doorway_replay']=compat
    # Native complete singleton values, including deliberately poor/non-optimal
    # scenes and alternative stone choices, checked against independent physical depth.
    cfg=board('oblique');a=Atlas(assets,cfg,gains,'footprint')
    p=Painter(assets,cfg).layers(gains,'footprint');original=load_image(src/'overhang.png');pl=load_image(src/'empty_oblique.png')
    tab=Scores(p,pl[crop],original[crop]);rng=np.random.default_rng(263)
    trials=[(0,0,0),(7,7,7),(2,7,6),*map(tuple,rng.integers(0,13,(12,3)).tolist())]
    for scene in trials:
        r,*_=search(a,pl,original,[1<<s for s in scene]);assert r['best_cost2']==tab.exact(scene)
    tab.clear();summary['checks']['native_singleton_costs']=len(trials)
    # A corrupted prediction seal must never reach the truth comparison.
    try:audit(assets,out/'sealed-1','0'*64,out/'not-an-audit')
    except ValueError:pass
    else:raise AssertionError('accepted a corrupted seal')
    from figures import figures
    figures(out)
    write(out/'results.json',summary);print({k:(q['best'],q['optima']) for k,q in summary['runs'].items()},flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('assets','out'):ap.add_argument('--'+k,type=Path,required=True)
    ap.add_argument('--rounds',type=int,default=3)
    args=ap.parse_args();run(args.assets.resolve(),args.out.resolve(),args.rounds)

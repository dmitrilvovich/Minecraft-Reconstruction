"""Small-house synthetic capacity probe. Does not open genuine capture data.
python preflight.py --repo REPO --assets ASSETS --out NEW_DIRECTORY
"""
import argparse,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
def write(p,o): p.write_text(json.dumps(o,indent=2)+'\n')
def house(x,y,z):
    edge=max(abs(x),abs(z))==2
    if y==80:return 10                                         # stone-brick floor
    if y<=83 and edge:
        if z==2 and x==0 and y<=82:return 0                    # full-height open entrance
        if y==82 and ((abs(x)==2 and z==0) or (z==-2 and x==0)):return 0
        if z==2 and x==0 and y==83:return 10                    # lintel
        return 4 if abs(x)==2 and abs(z)==2 else 1               # spruce posts, oak walls
    if y==84:return 5 if abs(x)==2 else 4                       # half-step eaves
    if y==85 and x==0:return 5                                  # half-step ridge
    return 0
def board(cells):
    return dict(viewport=[640,480],vertical_fov=90,eye=[8.5,86.5,12.5],yaw=146,pitch=15,
                working_rectangle=[192,112,256,256],cells=[list(c) for c in cells],labels=[str(i) for i in range(len(cells))])
def main(repo,assets,out):
    sys.path.insert(0,str(repo/'apps/faces'))
    from screen_oracle import Painter,FACES,NAMES
    from fixtures import LIGHT,plate
    from render import Atlas,Camera,search
    from proof import verify
    out.mkdir(exist_ok=False);t0=time.perf_counter();world=[(x,y,z) for y in range(80,86) for z in range(-2,3) for x in range(-2,3)]
    interior=[c for c in world if abs(c[0])<2 and abs(c[2])<2 and 81<=c[1]<=83]
    assert len(interior)==27 and all(house(*c)==0 for c in interior)
    assert all(house(x,80,z) and house(x,84,z) for x in range(-2,3) for z in range(-2,3))
    assert [house(0,y,2) for y in (81,82,83)]==[0,0,10]
    truth=[house(*c) for c in world];cal={f:LIGHT[f] for f in ['south','east','down']}
    cr=np.s_[112:368,192:448];bg=plate(0);small=bg[cr];a=bg.copy();b=bg.copy()
    def canvas():return [small.copy(),np.full((256,256),np.inf),np.zeros((256,256),int)]
    full=canvas();alternative=canvas()
    def put(canvas,r,off):   # compare physical axial depths across independently drawn batches
        pic,own,_,dep,_=r;fg=dep<canvas[1];canvas[0][fg]=pic[fg];canvas[1][fg]=dep[fg];canvas[2][fg]=own[fg].astype(int)+off
    edge=np.zeros((256,256),bool);uncal=edge.copy();owners=np.zeros(edge.shape,'int16')
    alt_idx=world.index((-2,80,-2))
    cam=Camera(board(world))
    for c in world:cam.enclose(c)
    for n in range(0,len(world),5):
        batch=world[n:n+5];p=Painter(assets,board(batch)).layers(LIGHT,'footprint');sts=truth[n:n+5]
        r=p.draw(sts,small);put(full,r,n)
        if n<=alt_idx<n+len(batch):
            alt=sts.copy();alt[alt_idx-n]=0;put(alternative,p.draw(alt,small),n)
        else:put(alternative,r,n)
        edge|=p.edge!=0
        for c in range(len(batch)):
            owners+=p.ge[c,0][0]>=0
            for k in range(3):
                fid=p.ge[c,k][0]
                uncal|=(fid>=0)&~np.isin(fid,[FACES.index(f) for f in cal])
    safe=~(edge|uncal);all_safe=~edge;a[cr]=full[0];b[cr]=alternative[0]
    im=lambda name,img:Image.fromarray(img).save(out/(name+'.png'))
    im('house-synthetic',a);d=a.copy();y,x=np.indices(safe.shape);st=np.where((x+y)//4%2,79,119);d[cr][~safe]=st[~safe,None];im('house-three-direction-mask',d)
    max_owners=int(owners[safe].max());over4=int((safe&(owners>4)).sum());assert max_owners>4
    g=full[2];seen={int(v)-1 for v in np.unique(g[all_safe]) if v};occ={i for i,s in enumerate(truth) if s}
    assert alt_idx in occ-seen and np.array_equal(a,b)
    outputs={'full_geometry':'5 × 5 footprint, floor + three wall courses + two roof levels; 5 × 5 × 6 candidate box, every cell domain contains all 13 states',
             'uses_real_images':False,'camera':board([]),'synthetic_gains_only':LIGHT,'candidate_cells':len(world),'nonair_in_fixture':len(occ),'interior_air_volume_cells':len(interior),
             'occupied_visible_six_direction_synthetic':len(occ&seen),'occupied_without_center_hit_on_six_direction_mask':len(occ-seen),
             'synthetic_all_face_eligible_pixels':307200-int(edge.sum()),'three_direction_eligible_pixels':307200-int((~safe).sum()),
             'three_direction_eligible_candidate_intersection_pixels':int((safe&(owners>0)).sum()),'three_direction_supported_ray_owner_histogram':{str(int(k)):int((safe&(owners==k)).sum()) for k in np.unique(owners[safe]) if k>0},
             'three_direction_rays_more_than_four_possible_owners':over4,'max_possible_owners_on_three_direction_mask':max_owners,
             'max_possible_owners_on_six_direction_synthetic_mask':int(owners[all_safe].max()),'possible_worlds':str(13**len(world)),
             'unsigned_64bit_volume_overflow':13**len(world)>2**64-1,'current_native_limits':{'cells':16,'possible_owners_per_scored_ray':4},
             'two_distinct_complete_worlds':{'cell_changed':world[alt_idx],'from':NAMES[truth[alt_idx]],'to':'air','RGB_pixels_different_on_full_synthetic_frame':int((a!=b).any(2).sum())},
             'full_house_search':'not run: native cell, ray-owner and count limits exceeded','full_preflight_seconds':time.perf_counter()-t0}
    write(out/'house-layout.json',{'cells':world,'state_indices':truth,'ledger':NAMES,'alternate':{'cell_index':alt_idx,'state':0}})
    write(out/'house-geometry.json',outputs)
    # Isolated front-wall fixture: outside geometry absent, not secretly fixed to the house.
    st=time.perf_counter();front=[(x,y,2) for y in (81,82,83) for x in range(-2,3)]
    states=[house(*c) for c in front];cfg=board(front);oracle=Painter(assets,cfg)
    target=bg.copy();target[cr]=oracle.layers(LIGHT,'footprint').draw(states,small)[0];im('isolated-wall-synthetic',target)
    ref=oracle.layers(cal,'footprint');prod=Atlas(assets,cfg,cal,'footprint');assert np.array_equal(ref.mask,prod.safe)
    r,win,var,(pred,own,face,depth)=search(prod,bg,target);native=time.perf_counter()-st
    assert np.array_equal(pred[prod.safe],target[cr][prod.safe])
    q=verify(ref,small,target[cr],r,base=0,exhaustive=False)
    assert q['best']==0 and q['optimal_scenes']==[states] and win==states
    write(out/'wall-search.json',r);write(out/'wall-certificate.json',q)
    write(out/'wall-stage.json',{'candidate_cells':len(front),'cells':front,'truth':states,'optimal_set':q['optimal_scenes'],'scene_count':str(q['worlds']),
         'scored_pixels':307200-int((~prod.safe).sum()),'evidence_faces':list(cal),'certification':'independent bounds and partition replay, all closed worlds scored; not an exhaustive ranking',
         'best':q['best'],'nodes':q['audited_bounds'],'prunes':q['strict_prunes'],'exact_evaluations':r['counters']['exact_scenes'],'closed_worlds':q['closed_worlds'],
         'seconds_native':r['seconds'],'wall_generation_and_solve_seconds':native,'wall_including_independent_certificate_seconds':time.perf_counter()-st})
    print(json.dumps({'full':outputs,'wall':q,'wall_nodes':r['counters']['nodes']},indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('repo','assets','out'):a.add_argument('--'+k,type=Path,required=True)
    v=a.parse_args();main(v.repo.resolve(),v.assets.resolve(),v.out.resolve())

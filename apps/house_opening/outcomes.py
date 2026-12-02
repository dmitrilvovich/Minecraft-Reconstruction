"""Post-seal truth definitions and explicit accuracy/visibility metrics. Never imported by predict."""
import itertools
from collections import Counter

import numpy as np
from trial import APPS,BOARD,CARD,CELLS,ENT,HERE,M
from independent import FACES,NAMES

WINDOWS={'north':[0,82,-2],'west':[-2,82,0],'east':[2,82,0]}
ROOF=[i for i,(_,y,_) in enumerate(CELLS) if y>=84]
def apply(w,file):
    w=w.copy()
    for line in file.read_text().splitlines():
        command=line.split('#')[0].split()
        if not command or command[:2]==['time','set']:continue
        op=command[0];xyz=list(map(int,command[1:-1]));s=NAMES.index(command[-1].removeprefix('minecraft:'))
        if op=='fill':
            assert len(xyz)==6 and all(a<=b for a,b in zip(xyz[:3],xyz[3:]))
            positions=itertools.product(*(range(a,b+1) for a,b in zip(xyz[:3],xyz[3:])))
        else:
            assert op=='setblock' and len(xyz)==3;positions=[xyz]
        for p in positions:w[CELLS.index(list(p))]=s
    return w
def worlds():
    from transfer import world
    empty=[0]*len(CELLS)
    a=apply(empty,HERE/'open.mcfunction')
    assert a==apply(empty,APPS/'house_scale/capture/place-house.mcfunction') and sum(bool(s) for s in a)==98
    b=apply(a,HERE/'fill-entrance.mcfunction')
    assert [i for i,(x,y) in enumerate(zip(a,b)) if x!=y]==ENT and all(a[c]==0 and b[c]==10 for c in ENT)
    assert apply(b,HERE/'roof-control.mcfunction')==world()
    return {'a':a,'b':b}
def expand(ref,owner,face):
    o=np.full((480,640),-1,'int16');f=np.full(o.shape,-1,'int8')
    o[ref.crop]=owner;f[ref.crop]=face
    return o,f
def stats(err):
    n=len(err);a=abs(err).astype('int64').sum(0);signed=err.astype('int64').sum(0)
    return dict(pixels=n,rgb_absolute_sum=a.tolist(),rgb_signed_sum=signed.tolist(),
                mae=float(a.sum()/(3*n)),signed_obs_minus_pred=(signed/n).tolist(),
                pass_mae=bool(a.sum()<=3*n*CARD['region_mae_rgb8_max']))
def appearance(pic,obs,bg,owner,face,select):
    err=obs.astype('int16')-pic;details={}
    # Iterate only nonempty regions. Each eligible center is counted exactly once.
    ids=owner.astype('int32')*6+face
    for number in np.unique(ids[select]):
        c,f=divmod(int(number),6)
        key='background' if number<0 else str(c)+'/'+FACES[f]
        details[key]=stats(err[select&(ids==number)])
    assert sum(v['pixels'] for v in details.values())==int(select.sum())
    fails=[k for k,v in details.items() if not v['pass_mae']]
    sil=int((select&((owner>=0)!=(bg!=obs).any(2))).sum())
    by_face={}
    for i,name in enumerate(FACES):
        s=select&(face==i)
        if s.any():by_face[name]=stats(err[s])
    roof=select&np.isin(owner,ROOF)&(face==FACES.index('up'))
    return dict(regions=details,by_face=by_face,pixels=int(select.sum()),foreground=int((select&(owner>=0)).sum()),
                roof_up_pixels=int(roof.sum()),roof_up=stats(err[roof]) if roof.any() else None,
                failed_mae=fails,silhouette_errors=sil,pass_appearance=not fails and sil<=CARD['allowed_silhouette_errors'])
def full_cube_visibility(ref,w):
    # With all *other* cells held at their generating states, a full cube is
    # the closest possible shape in this cell. If even it cannot own a scored
    # center, all 13 states there give the identical first-hit image at fixed others.
    out=[0]*len(w)
    for path in ref.by_pixel.values():
        for _,c,hit,_,_ in path:
            if hit&(1<<1):out[c]+=1
            if hit&(1<<w[c]):break
    return out

def structure(ref,r,truth,owner):
    support=r['supported_masks']
    # Air itself never owns a pixel; distinguish lack of scored physical visibility
    # from a visibly empty cell and from a local loss tie.
    cube=full_cube_visibility(ref,truth)
    own=np.bincount(owner[owner>=0],minlength=len(CELLS))
    cells=[]
    for c,(pos,s,n,p) in enumerate(zip(CELLS,truth,own,cube)):
        m=support[c] if support is not None else None
        cells.append(dict(cell=c,xyz=pos,generator=NAMES[s],witness=NAMES[r['witness'][c]],
            supported_mask=m,states=m.bit_count() if m is not None else None,
            supported=None if m is None else [name for j,name in enumerate(NAMES) if m&(1<<j)],
            generator_first_hits=int(n),cube_potential_hits_fixed_others=p,hidden_at_generator=p==0,
            uniquely_correct=m==(1<<s) if m is not None else None))
    summary={'cells':cells,'hidden_ids_at_generator':[v['cell'] for v in cells if v['hidden_at_generator']]}
    if support is not None:
        summary.update(fixed=sum(m.bit_count()==1 for m in support),partial=sum(1<m.bit_count()<13 for m in support),
            unrestricted=support.count(M),fixed_correct_ids=[c for c in range(len(CELLS)) if support[c]==1<<truth[c]],
            hidden_ambiguous_ids=[c for c in range(len(CELLS)) if cube[c]==0 and support[c].bit_count()>1],
            window_support={name:support[CELLS.index(pos)] for name,pos in WINDOWS.items()},
            occupied_roof_fixed_correct_ids=[c for c in ROOF if truth[c] and support[c]==1<<truth[c]],
            roof_air_fixed_correct_ids=[c for c in ROOF if not truth[c] and support[c]==1])
    return summary
def changes(ao,af,bo,bf,sel):
    hit=sel&((ao!=bo)|(af!=bf))
    def face(n):return 'background' if n<0 else FACES[n]
    return {'first_hit_changes':int(hit.sum()),'silhouette_changes':int((hit&((ao<0)!=(bo<0))).sum()),
            'transitions':dict(Counter(face(x)+'->'+face(y) for x,y in zip(af[hit],bf[hit])))}

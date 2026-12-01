"""Read-only post-audit tables and a geometry-only up-face planning comparison."""
import argparse
import csv
import json
import sys
from pathlib import Path
from collections import Counter

import numpy as np
from PIL import Image

BLIND = 'd284fc2963a1dacfe5aead2f8fd34963e8c285402ee27819223483624f16168d'
DIAGNOSTICS = '4dff00f0c34c2bb78c915fe405151e7f7b09ad1334e40c0856f4bcb3e98fb3bd'
METHODS = ('footprint', 'nearest')
OPENINGS = {'entrance_lower': (0,81,2), 'entrance_upper': (0,82,2),
            'window_north': (0,82,-2), 'window_west': (-2,82,0), 'window_east': (2,82,0)}


def read(path):
    return json.loads(path.read_bytes())


def as_rgb(path):
    return np.array(Image.open(path).convert('RGB'))


def write_table(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def stats(err):
    n = len(err)
    # Empty/unexposed regions have no measured RGB error, including at output.
    out = {'pixels':n, 'mae':None}
    for field in ['mae', 'signed_obs_minus_pred']:
        for ch in 'rgb':
            out[field+'_'+ch] = None
    if n:
        a = np.abs(err)
        out['mae'] = float(a.mean())
        for field, vec in [('mae',a.mean(0)),('signed_obs_minus_pred',err.mean(0))]:
            out.update({field+'_'+c:float(v) for c,v in zip('rgb',vec)})
    return out


def geometry_only(assets, cfg, truth, frozen_mask, ids, Painter, faces):
    # No RGB layers, gains, extra scored observations, or re-optimization.
    cells = cfg['cells']
    old = np.ones((256,256), bool)
    with_up = old.copy()
    layers = []
    for start in range(0,len(cells),5):
        batch = cells[start:start+5]
        p = Painter(assets, dict(cfg,cells=batch))
        old &= p.edge==0
        with_up &= p.edge==0
        for c in range(len(batch)):
            shape = []
            for k in range(3):
                f, depth = p.ge[c,k]
                old &= ~np.isin(f,[faces.index(n) for n in ('north','west','up')])
                with_up &= ~np.isin(f,[faces.index(n) for n in ('north','west')])
                ix = np.flatnonzero(f>=0)
                shape.append((ix,depth.ravel()[ix],f.ravel()[ix]))
            layers.append(shape)
    assert np.array_equal(old, frozen_mask)

    def owners(world):
        dist = np.full(65536,np.inf)
        who = np.full(65536,-1,'int16')
        face = np.full(65536,-1,'int8')
        for c,s in enumerate(world):
            if s:
                ix,d,f = layers[c][(s-1)%3]
                yes = d<dist[ix]
                dist[ix[yes]]=d[yes]; who[ix[yes]]=c; face[ix[yes]]=f[yes]
        return who.reshape(256,256),face.reshape(256,256)

    first,normal = owners(truth)
    extra = with_up & ~old
    roof = np.isin(first,[c for c,(_,y,_) in enumerate(cells) if y>=84])
    data = {'kind':'post-audit geometry only; no gain or RGB model for up, no real-image rescore',
            'new_eligible_centers_if_up_validated':int(extra.sum()),
            'new_generating_foreground_centers':int((extra&(first>=0)).sum()),
            'new_generating_roof_centers_all_normals':int((extra&roof).sum()),
            'new_generating_roof_up_centers':int((extra&roof&(normal==faces.index('up'))).sum()),
            'new_generating_first_normals':{n:int((extra&(normal==i)).sum()) for i,n in enumerate(faces)},
            'new_background_centers':int((extra&(first<0)).sum()), 'full_brick_substitutions':{}}
    tests = {k:[v] for k,v in ids.items()}
    tests['both_entrance'] = [ids['entrance_lower'],ids['entrance_upper']]
    tests['all_three_windows'] = [ids[k] for k in ids if k.startswith('window')]
    tests['all_five'] = list(ids.values())
    for name,seq in tests.items():
        candidate = list(truth)
        for i in seq:
            assert truth[i]==0
            candidate[i]=10       # full stone bricks
        alt,af = owners(candidate)
        changed = (first!=alt)|(normal!=af)
        data['full_brick_substitutions'][name]={
            'changed_owner_or_normal_on_frozen_centers':int((old&changed).sum()),
            'changed_owner_or_normal_on_added_centers':int((extra&changed).sum()),
            'changed_foreground_vs_empty_on_added_centers':int((extra&((first<0)!=(alt<0))).sum())}
    return data


def main(source, assets, run, out):
    sys.path.insert(0,str(source/'apps/house_scale'))
    from independent import Ref, FACES, NAMES
    from screen_oracle import Painter
    from seal import verify
    def check_seals():
        verify(run/'blind',run/'blind-seal.json',BLIND)
        verify(run/'blind-diagnostics',run/'diagnostics-seal.json',DIAGNOSTICS)
    check_seals()
    grades = read(run/'audit/grades.json')
    inp = run/'blind/input'
    cfg=read(inp/'board.json'); states=read(run/'audit/fixture/truth.json')['states']
    obs=as_rgb(inp/'target.png'); bg=as_rgb(inp/'empty.png'); g=read(inp/'gains.json')
    assert set(g)=={'south','east','down'} and NAMES[10]=='stone_bricks'
    out.mkdir(parents=True,exist_ok=False)
    ids={k:cfg['cells'].index(list(v)) for k,v in OPENINGS.items()}
    cells=[]; regions=[]; face_summary=[]; summary={}; safe=None
    for m in METHODS:
        ref=Ref(assets,cfg,g,m,bg,obs)
        r=read(run/'blind'/m/'result.json'); a=read(run/'audit'/m/'audit.json')
        assert r['status']=='CERTIFIED' and r['complete_optimum_set'] and r['initial_domains']==[8191]*150
        safe = ref.safe
        entries={}; pictures={}
        for subject,ss in [('generator',states),('witness',r['witness'])]:
            score,vs,rgb,owner,face=ref.draw(ss)
            assert score==(a['generating_cost'] if subject=='generator' else r['best_cost'])
            if subject=='witness': assert vs==r['variants']
            pictures[subject]=rgb
            err=obs.astype('int16')-rgb; crop=err[ref.crop]
            fg=np.zeros(ref.mask.shape,bool); fg[ref.crop]=owner>=0
            def row(label,e):
                return {'method':m,'subject':subject,**label,**stats(e)}
            for f in [*FACES,'background','foreground']:
                e=err[ref.mask&~fg] if f=='background' else (err[ref.mask&fg] if f=='foreground' else crop[ref.safe&(face==FACES.index(f))])
                face_summary.append(row({'face':f},e))
            for i,pos in enumerate(cfg['cells']):
                base={'cell':i,'x':pos[0],'y':pos[1],'z':pos[2],'state':NAMES[ss[i]]}
                cells.append(row(base,crop[ref.safe&(owner==i)]))
                for k,n in enumerate(FACES):
                    use=ref.safe&(owner==i)&(face==k)
                    if use.any():
                        rr=row({**base,'face':n},crop[use]);regions.append(rr)
                        if subject=='generator':entries[f'{i}/{n}']=rr
            rr=row({'cell':'','x':'','y':'','z':'','state':'','face':'background'},err[ref.mask&~fg])
            regions.append(rr)
            if subject=='generator':entries['background']=rr
        official=grades[m]['per_region']
        assert set(official)==set(entries)
        for key,stat in official.items():
            z=entries[key]
            assert stat['pixels']==z['pixels'] and abs(stat['mae']-z['mae'])<1e-12
            assert np.allclose(stat['signed_observed_minus_predicted'],[z['signed_obs_minus_pred_'+ch] for ch in 'rgb'],atol=1e-12,rtol=0)
        assert sum(x['pixels'] for x in official.values())==int(ref.mask.sum())
        assert len(r['boxes'])==1 and len(r['boxes'][0])==150
        box=r['boxes'][0];hist=dict(sorted(Counter(mask.bit_count() for mask in box).items()))
        assert all(box[i]==8191 for i in ids.values())
        filled=list(states)
        for i in ids.values():filled[i]=10
        filled_score,_,filled_img,_,_=ref.draw(filled)
        assert all(mask&(1<<s) for mask,s in zip(box,filled))
        assert np.array_equal(filled_img[ref.mask],pictures['generator'][ref.mask]) and filled_score==r['best_cost']
        summary[m]={'admissible_states_per_cell_histogram':hist,'opening_cell_indices':ids,
                    'one_product_box':True,'joint_state_combinations_at_five_openings':13**5,
                    'truth_with_five_full_bricked_openings_score':filled_score,
                    'truth_vs_bricked_all_five_changed_scored_rgb_pixels':0,
                    'generator_vs_witness_changed_scored_rgb_pixels':int(((pictures['generator']!=pictures['witness']).any(2)&ref.mask).sum()),
                    'failed_nonempty_foreground_regions':sum(v['mae']>1 for k,v in official.items() if k!='background'),
                    'total_nonempty_foreground_regions':len(official)-1}
    write_table(out/'appearance-by-cell.csv',cells)
    write_table(out/'appearance-by-cell-and-face.csv',regions)
    write_table(out/'appearance-by-face.csv',face_summary)
    summary['geometry_only']=geometry_only(assets,cfg,states,safe,ids,Painter,FACES)
    (out/'interpretation.json').write_text(json.dumps(summary,indent=2)+'\n')
    check_seals()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for opt in ('source','assets','run','out'):parser.add_argument('--'+opt,type=Path,required=True)
    args=parser.parse_args()
    main(args.source.resolve(),args.assets.resolve(),args.run.resolve(),args.out.resolve())

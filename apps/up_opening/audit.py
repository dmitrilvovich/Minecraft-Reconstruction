"""Post-seal truth audit of both masks, all unrestricted searches, and every entrance class."""
import argparse
import itertools
import math
import time
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image
from common import (BOARD,CARD,DIRS,FULL,GATE,HERE,METHODS,N,NAMES,PROFILES,TARGETS,domains,
                    frozen,mask,outside,read,require,sha,write)
from faces_audit import independent_fit
from independent import Ref, FACES, NAMES as LEDGER, replay
from seal import verify
from screen_oracle import cost


def load(p):
    with Image.open(p) as im:return np.array(im.convert('RGB'))


def region(err,sel):
    a=err[sel]
    return {'pixels':len(a),'mae':float(abs(a).mean()) if len(a) else None,
            'signed_observed_minus_predicted':a.mean(0).tolist() if len(a) else None}


def appearance(rgb,obs,bg,own,face,subset):
    err=obs.astype('int16')-rgb
    detail={};by_face={}
    for c in np.unique(own[subset]):
        for f in np.unique(face[subset&(own==c)]):
            name='background' if c==-1 else f'{c}/{FACES[f]}'
            detail[name]=region(err,subset&(own==c)&(face==f))
    for i,n in enumerate(['background',*FACES]):
        by_face[n]=region(err,subset&(face==i-1))
    sil=int((subset&((own>=0)!=(bg!=obs).any(2))).sum())
    bad=[k for k,s in detail.items() if s['mae']>CARD['region_mae_rgb8_max']]
    return dict(pixels=int(subset.sum()),regions=detail,by_face=by_face,silhouette_disagreements=sil,
                regions_above_limit=bad,pass_threshold=bool(detail) and not bad and sil<=CARD['allowed_silhouette_errors'])


def extend(ref,owners,faces):
    o=np.full((480,640),-1,'int16');f=np.full(o.shape,-1,'int8')
    o[ref.crop]=owners;f[ref.crop]=faces
    return o,f


def proof(ref,r,trace,d):
    assert tuple(r['initial_domains'])==d and int(r['initial_worlds'])==math.prod(v.bit_count() for v in d)
    assert r['budget_nodes']==CARD['search_nodes_per_call'] and r['budget_seconds']==CARD['search_seconds_per_call']
    w=r['witness'];assert all(m&(1<<s) for m,s in zip(d,w))
    score,vs,*_=ref.draw(w)
    assert (r['best_cost'],r['variants'])==(score,vs)
    if r['status']=='UNRESOLVED':
        assert not r['complete_optimum_set'] and r['frontier'] and r['supported_masks'] is None
        return {'status':'UNRESOLVED','witness_upper':score,'open_boxes':len(r['frontier'])}
    assert r['status']=='CERTIFIED' and r['global_lower']==score and not r['frontier'] and r['complete_optimum_set']
    out=replay(ref,r,trace);out['status']='CERTIFIED'
    assert any(all(m&(1<<s) for m,s in zip(b,w)) for b in r['boxes'])
    return out


def audit(assets,blind,manifest,digest,out):
    assert __debug__
    require(outside(out,blind),'audit must be outside seal')
    verify(blind,manifest,digest)  # must verify before opening truth
    identity=frozen(audit=True);setup=read(blind/'setup.json');assert setup['status']=='VALID' and setup['freeze']==identity
    assert read(blind/'run.json')['freeze']==identity and read(blind/'run.json')['ledger']==LEDGER
    src=blind/'originals'
    assert setup['inputs']=={v.name:sha(v) for v in src.iterdir()} and set(NAMES)<=set(setup['inputs'])
    gains=independent_fit(assets,src,DIRS);assert gains==setup['calibration']['gains']
    for a,b in CARD['required_pairs']:assert np.array_equal(load(src/(a+'.png')),load(src/(b+'.png')))
    worlds=read(HERE/'placements.json');assert set(worlds)==set(TARGETS)
    assert [i for i,(x,y) in enumerate(zip(worlds['a'],worlds['b'])) if x!=y]==GATE
    out.mkdir(parents=True,exist_ok=False)
    bg=load(src/'empty_view.png');obses={k:load(src/(k+'.png')) for k in TARGETS}
    old,new=mask('three'),mask('four');added=new&~old;assert not (old&~new).any()
    report={'freeze':identity,'blind_sha256':digest,'calibration':gains,'results':{},'comparison':{}}
    proofs={};geo_data={};clock=time.perf_counter()
    for profile,dirs in PROFILES.items():
        g={d:gains[d] for d in dirs};eligible=mask(profile)
        assert read(blind/profile/'gains.json')==g
        assert np.array_equal(np.array(Image.open(blind/profile/'mask.png')),eligible*255)
        for method,target in itertools.product(METHODS,TARGETS):
            key='/'.join([profile,method,target]);path=blind/key;obs=obses[target]
            r=read(path/'results.json');trace=read(path/'traces.json')
            want_domains=dict(domains());assert set(r)==set(trace)==set(want_domains)
            ref=Ref(assets,BOARD,g,method,bg,obs);assert np.array_equal(ref.mask,eligible)
            proofs[key]={k:proof(ref,r[k],trace[k],d) for k,d in want_domains.items()}
            allr=r['all'];wscore,wv,wp,wo,wf=ref.draw(allr['witness'])
            assert wscore==allr['best_cost']
            wof,wff=extend(ref,wo,wf)
            for name,arr in [('owner',wof),('face',wff)]:
                assert np.array_equal(np.array(Image.open(path/(name+'.png'))),np.where(eligible,arr.astype('int16')+1,255))
            assert np.array_equal(load(path/'prediction.png'),np.where(eligible[:,:,None],wp,0))
            assert np.array_equal(np.array(Image.open(path/'max-channel-error.png')),
                                  np.where(eligible,abs(obs.astype('int16')-wp).max(2),0))
            truth=worlds[target];other=worlds['a' if target=='b' else 'b']
            true_cost,variants,pic,owner,faces=ref.draw(truth)
            counter_cost=ref.draw(other)[0]
            own,face=extend(ref,owner,faces)
            coverage={'retained':appearance(pic,obs,bg,own,face,old)}
            if profile=='four':
                coverage['added']=appearance(pic,obs,bg,own,face,added)
                # Up must actually be observed on the tested spruce roof, not vacuously pass.
                roof_ids=[i for i,pos in enumerate(BOARD['cells']) if pos[1]==83 and truth[i] in (4,5,6)]
                coverage['added']['spruce_roof_up_pixels']=int((added&(face==FACES.index('up'))&np.isin(own,roof_ids)).sum())
                coverage['added']['pass_threshold'] &= coverage['added']['spruce_roof_up_pixels']>0
                geo_data[method,target]=(own,face,pic)
            report['results'][key]=row={'truth_cost':true_cost,'other_generating_scene_cost':counter_cost,
                'truth_variants':variants,'best_witness':allr['best_cost'],'search_status':allr['status'],'coverage':coverage,
                'class_minima':{k:q['best_cost'] if q['status']=='CERTIFIED' else None for k,q in r.items() if k!='all'}}
            rear=BOARD['cells'].index([0,81,-1])
            # Physical visibility counterfactual: identical scored RGB is stronger than a tied loss.
            identical=[]
            for state in range(13):
                other_rear=truth.copy();other_rear[rear]=state
                rear_score,_,rear_rgb,_,_=ref.draw(other_rear)
                if np.array_equal(rear_rgb[eligible],pic[eligible]):
                    assert rear_score==true_cost
                    identical.append(state)
            row['rear_at_generating_other_cells']={'scored_first_hits':int((eligible&(own==rear)).sum()),
                                                   'identical_rgb_states':identical}
            if any(q['status']!='CERTIFIED' for q in r.values()):
                row.update(verdict='UNRESOLVED',entrance_exact=None);continue
            best=allr['best_cost'];scores=row['class_minima']
            assert best==min(scores.values())
            assert int(allr['optimal_scene_count'])==sum(int(r[k]['optimal_scene_count']) for k,v in scores.items() if v==best)
            membership=any(all(m&(1<<s) for m,s in zip(b,truth)) for b in allr['boxes'])
            assert membership==(best==true_cost)
            tag=''.join('A' if truth[i]==0 else 'B' for i in GATE);assert tag in ('AA','BB')
            correct=scores[tag];wrong=min(v for k,v in scores.items() if k!=tag)
            status=lambda k:tuple(v!='A' for v in k)
            occ=min(v for k,v in scores.items() if status(k)==status(tag))
            occwrong=min(v for k,v in scores.items() if status(k)!=status(tag))
            exact=wrong-correct>=CARD['minimum_integer_margin']
            support=allr['supported_masks']
            assert exact==all(m==1<<truth[i] for i,m in zip(GATE,[support[j] for j in GATE]))
            app=all(q['pass_threshold'] for q in coverage.values())
            row.update(truth_optimal=membership,optimal_count=allr['optimal_scene_count'],boxes=allr['boxes'],
                       support_masks=support,correct_pair_best=correct,best_wrong_pair=wrong,
                       wrong_minus_correct=wrong-correct,entrance_exact=exact,wrong_occupancy_minus_correct=occwrong-occ,
                       optimal_class_pairs=sorted(k for k,v in scores.items() if v==best),
                       verdict='FAIL' if not membership else 'PASS' if exact and app else 'PARTIAL')
    for m in METHODS:
        ao,af,ap=geo_data[m,'a'];bo,bf,bp=geo_data[m,'b']
        diff=(ao!=bo)|(af!=bf);flip=(ao<0)!=(bo<0);rgbdiff=(ap!=bp).any(2)
        obs_changed=(obses['a']!=obses['b']).any(2)
        q={}
        for region_name,s in [('retained',old),('added',added)]:
            hit=s&diff
            q[region_name]={'changed_owner_or_normal':int(hit.sum()),'background_to_block':int((hit&(ao<0)&(bo>=0)).sum()),
                'block_to_background':int((hit&(ao>=0)&(bo<0)).sum()),'block_to_block':int((hit&~flip).sum()),
                'predicted_RGB_diff_pixels':int((s&rgbdiff).sum()),'observed_RGB_diff_pixels':int((s&obs_changed).sum()),
                'changed_first_hit_face_transitions':dict(Counter(('background' if a<0 else FACES[a])+'->'+
                    ('background' if b<0 else FACES[b]) for a,b in zip(af[hit],bf[hit])))}
        rows=report['results']
        rb=[rows['three/'+m+'/'+t] for t in TARGETS];rf=[rows['four/'+m+'/'+t] for t in TARGETS]
        determined=all('truth_optimal' in v for v in rb+rf)
        improved=(all(v['truth_optimal'] and v['entrance_exact'] for v in rf) and
                  all(v['truth_optimal'] and not v['entrance_exact'] for v in rb)) if determined else None
        accurate=all(v['coverage']['added']['pass_threshold'] for v in rf)
        q.update(added_appearance_both=accurate,improved_entrance_identification=improved,
                 both_new_endpoints=(accurate and improved) if determined else None)
        report['comparison'][m]=q
    # Publish gate geometry for viewing; these are post-audit diagnostics, not mask inputs.
    for k,arr in [('added',added),('retained',old),('changes',(ao!=bo)|(af!=bf))]:
        Image.fromarray(arr.astype('uint8')*255).save(out/(k+'.png'))
    for t in TARGETS:
        own,fac,_=geo_data['footprint',t]
        Image.fromarray((fac+1).astype('uint8')).save(out/(t+'-face.png'))
    verify(blind,manifest,digest)
    report['audit_wall_seconds']=time.perf_counter()-clock
    write(out/'proofs.json',proofs);write(out/'report.json',report)
    return {k:v['verdict'] for k,v in report['results'].items()}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('assets','blind','manifest','out'):p.add_argument('--'+n,required=True,type=Path)
    p.add_argument('--sha256',required=True);v=p.parse_args()
    print(audit(v.assets,v.blind,v.manifest,v.sha256,v.out))

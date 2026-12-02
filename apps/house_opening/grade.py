"""After an external seal, independently certify searches and report recognition and appearance separately."""
import argparse
import itertools
import time
from pathlib import Path

import numpy as np
from PIL import Image
from trial import (BOARD,CARD,CELLS,DIRS,ENT,HERE,M,METHODS,ROLES,TARGETS,calls,check,freeze,mask,
                   outside,read,rgb,sha,write)
from certificate import IndependentBounds,compare,members,overlap,verify,volume
from faces_audit import independent_fit
from independent import Ref,NAMES
from outcomes import WINDOWS,appearance,changes,expand,structure,worlds
from seal import verify as verify_seal
from transfer import world as control_world

def check_rasters(path,pic,o,f,allowed,obs=None):
    assert np.array_equal(rgb(path/'prediction.png'),np.where(allowed[:,:,None],pic,0))
    for k,a in [('owner',o),('face',f)]:
        assert np.array_equal(np.array(Image.open(path/(k+'.png'))),np.where(allowed,a.astype('int16')+1,255))
    if obs is not None:
        assert np.array_equal(np.array(Image.open(path/'max-channel-error.png')),
            np.where(allowed,abs(obs.astype('int16')-pic).max(2),0))

def grade_searches(ref,subs,trace):
    bounds=IndependentBounds(ref);ds=dict(calls())
    assert set(subs)==set(trace)==set(ds)
    assert sum(volume(d) for k,d in ds.items() if k!='all')==volume(ds['all'])==13**150
    proof={k:verify(ref,bounds,subs[k],trace[k],d) for k,d in ds.items()}
    # Prove *set equality*, not just equal optima/counts: class optima at the
    # global score are disjoint, and their intersections cover both complete sets.
    r=subs['all'];complete=all(q['status']=='CERTIFIED' for q in subs.values())
    if complete:
        best=r['best_cost'];assert best==min(q['best_cost'] for k,q in subs.items() if k!='all')
        union=[b for k,q in subs.items() if k!='all' and q['best_cost']==best for b in q['boxes']]
        n=sum(map(volume,union));assert n==int(r['optimal_scene_count'])==overlap(r['boxes'],union)
    return proof,complete

def summarize_classes(subs,correct,complete):
    record={k:{'status':r['status'],'lower':r['global_lower'],'witness_upper':r['best_cost'],
               'optimum':r['best_cost'] if r['status']=='CERTIFIED' else None,'worlds':r['optimal_scene_count']}
            for k,r in subs.items() if k!='all'}
    res={'classes':record,'all_required_certified':complete,'entrance_exact':None,'wrong_minus_correct':None}
    if not complete:return res
    scores={k:r['optimum'] for k,r in record.items()}
    right=scores[correct];wrong=min(v for k,v in scores.items() if k!=correct)
    occ=lambda k:tuple(v!='A' for v in k)
    occgood=min(v for k,v in scores.items() if occ(k)==occ(correct))
    occbad=min(v for k,v in scores.items() if occ(k)!=occ(correct))
    winners=[k for k in scores if k!=correct and scores[k]==wrong]
    res.update(correct_class=correct,correct_class_cost=right,best_wrong_cost=wrong,wrong_minus_correct=wrong-right,
        entrance_exact=wrong-right>=CARD['minimum_integer_margin'],best_wrong_classes=winners,
        best_wrong_entrance_witnesses={k:[NAMES[subs[k]['witness'][c]] for c in ENT] for k in winners},
        wrong_occupancy_minus_correct=occbad-occgood)
    return res

def audit(assets,blind,manifest,digest,out):
    check(__debug__ and outside(out,blind) and not out.exists(),'use assertions and a new external audit')
    wall=time.perf_counter()
    verify_seal(blind,manifest,digest)  # before reading placements
    identity=freeze(audit=True);setup=read(blind/'setup.json');run=read(blind/'run.json')
    assert setup['status']=='VALID' and setup['freeze']==run['freeze']==identity and run['ledger']==NAMES
    src=blind/'originals';files={p.name:sha(p) for p in src.iterdir()}
    assert files==setup['inputs'] and ROLES<=set(files)<=ROLES|{CARD['optional_control'],'settings.txt'}
    g=independent_fit(assets,src,DIRS);assert g==setup['calibration']['gains']
    for a,b in CARD['repeats']:assert np.array_equal(rgb(src/(a+'.png')),rgb(src/(b+'.png')))
    old=mask('three');new=mask('four');assert not (old&~new).any()
    plus=new&~old;subsets={'retained':old,'added':plus}
    out.mkdir(parents=True)
    w=worlds();bg=rgb(src/'empty_house.png');obs={k:rgb(src/(k+'.png')) for k in TARGETS}
    truthmap={};allres={};proofs={};summary={};transfer={}
    for profile,dirs in CARD['profiles'].items():
        allowed=mask(profile);slices={k:v for k,v in subsets.items() if k=='retained' or profile=='four'}
        gains={d:g[d] for d in dirs};assert read(blind/profile/'gains.json')==gains
        assert np.array_equal(np.array(Image.open(blind/profile/'mask.png')),allowed*255)
        for method,target in itertools.product(METHODS,TARGETS):
            key='/'.join((profile,method,target));print('Auditing',key,flush=True)
            path=blind/key;subs=read(path/'results.json');tr=read(path/'traces.json');r=subs['all']
            ref=Ref(assets,BOARD,gains,method,bg,obs[target])
            assert np.array_equal(ref.mask,allowed)
            clock=read(path/'timing.json');assert clock['target_sha256']==files[target+'.png'] and clock['groups']==len(ref.P) and clock['max_owners']==ref.maxpath
            proofs[key],complete=grade_searches(ref,subs,tr)
            val,cv,pic,wo,wf=ref.draw(r['witness']);o,f=expand(ref,wo,wf)
            assert (val,cv)==(r['best_cost'],r['variants']);check_rasters(path,pic,o,f,allowed,obs[target])
            truth=w[target];gen,vs,pic,own,fac=ref.draw(truth);o,f=expand(ref,own,fac)
            parts={k:appearance(pic,obs[target],bg,o,f,m) for k,m in slices.items()}
            app=all(p['pass_appearance'] for p in parts.values()) and (profile=='three' or parts['added']['roof_up_pixels']>0)
            row=summary[key]=summarize_classes(subs,'AA' if target=='a' else 'BB',complete)
            membership=None
            if r['status']=='CERTIFIED':
                membership=members(r['boxes'],truth);assert membership==(gen==r['best_cost'])
            structural=structure(ref,r,truth,own)
            if complete:
                assert row['entrance_exact']==all(r['supported_masks'][i]==1<<truth[i] for i in ENT)
            overall=('UNRESOLVED' if not complete else 'FAIL' if not membership else
                     'PASS' if row['entrance_exact'] and app else 'PARTIAL')
            old_grade='UNRESOLVED' if membership is None else 'FAIL' if not membership else 'PASS' if app else 'PARTIAL'
            row.update(generator_cost=gen,generating_variants=vs,generator_optimal=membership,
                other_fixed_generating_cost=ref.draw(w['b' if target=='a' else 'a'])[0],
                optimal_worlds=r['optimal_scene_count'],optimal_boxes=len(r['boxes']) if r['status']=='CERTIFIED' else None,
                structure=structural,appearance=parts,appearance_pass=app,recognition_pass=bool(membership and row['entrance_exact']) if complete else None,
                original_house_membership_and_appearance_grade=old_grade,overall=overall)
            truthmap[key]=(o,f,pic)
            allres[key]=r
            # Window plugs at generating other cells: a visibility diagnostic only.
            window_tests={}
            for name,pos in WINDOWS.items():
                other=truth.copy();idx=CELLS.index(pos);assert other[idx]==0;other[idx]=10
                _,_,wp,ow,fw=ref.draw(other);ow,fw=expand(ref,ow,fw)
                window_tests[name]={k:dict(changes(o,f,ow,fw,m),rgb_diff=int((m&(pic!=wp).any(2)).sum())) for k,m in slices.items()}
            row['single_window_plug_at_fixed_others']=window_tests
            if target=='a' and CARD['optional_control'] in files:
                # Only these two known states (spruce has one variant); no data fit even here.
                cw=control_world();_,_,cp,co,cf=ref.draw(cw,[0]*len(cw));co,cf=expand(ref,co,cf)
                check_rasters(path.parent/'transfer',cp,co,cf,allowed)
                control_obs=rgb(src/CARD['optional_control'])
                regions={k:appearance(cp,control_obs,bg,co,cf,m) for k,m in slices.items()}
                tops={str(i)+'/up':regions.get('added',{}).get('regions',{}).get(str(i)+'/up')
                      for i,s in enumerate(cw) if s}
                observed=all(z is not None for z in tops.values())
                region_pass=all(z['pass_appearance'] for z in regions.values())
                transfer[profile+'/'+method]=dict(regions=regions,added_up_by_control_cell=tops,
                    applicable_regions_pass=region_pass,top_transfer_evaluable=observed,
                    top_transfer_status='NOT EXPOSED' if not observed else 'PASS' if region_pass else 'FAIL')
    compares={};method_out={}
    for method in METHODS:
        rows={p:[summary['/'.join((p,method,t))] for t in TARGETS] for p in CARD['profiles']}
        for target in TARGETS:
            a,b=[p+'/'+method+'/'+target for p in ('three','four')]
            q=compare(allres[a],allres[b]);compares[a+' vs '+b]=q
            if q['status']=='CERTIFIED':
                l=summary[a]['structure'];r=summary[b]['structure']
                q.update(became_uniquely_correct=sorted(set(r['fixed_correct_ids'])-set(l['fixed_correct_ids'])),
                         ceased_uniquely_correct=sorted(set(l['fixed_correct_ids'])-set(r['fixed_correct_ids'])))
        for profile in CARD['profiles']:
            a,b=[profile+'/'+method+'/'+t for t in TARGETS];compares[a+' vs '+b]=compare(allres[a],allres[b])
        sel={}
        a,b=['four/'+method+'/'+t for t in TARGETS]
        ao,af,ap=truthmap[a];bo,bf,bp=truthmap[b]
        for k,m in subsets.items():
            sel[k]=dict(changes(ao,af,bo,bf,m),predicted_rgb_changes=int((m&(ap!=bp).any(2)).sum()),
                        observed_rgb_changes=int((m&(obs['a']!=obs['b']).any(2)).sum()))
        decided=all(v['all_required_certified'] for rr in rows.values() for v in rr)
        improvement=(all(v['generator_optimal'] for rr in rows.values() for v in rr) and
                     all(v['entrance_exact'] for v in rows['four']) and not any(v['entrance_exact'] for v in rows['three'])) if decided else None
        added=all(v['appearance']['added']['pass_appearance'] and v['appearance']['added']['roof_up_pixels']>0 for v in rows['four'])
        method_out[method]=dict(geometry=sel,improved_entrance=improvement,added_appearance_both=added,
                                both_new_endpoints=improvement and added if decided else None)
    for profile,target in itertools.product(CARD['profiles'],TARGETS):
        a,b=['/'.join((profile,m,target)) for m in METHODS];compares[a+' vs '+b]=compare(allres[a],allres[b])
    verify_seal(blind,manifest,digest)
    write(out/'proofs.json',proofs);write(out/'audit.json',dict(freeze=identity,blind_sha256=digest,
        checker_binary_sha256=sha(HERE/'checker.so'),gains=g,results=summary,full_set_comparisons=compares,
        paired_endpoints=method_out,transfer=transfer or 'NOT CAPTURED',audit_wall_seconds=time.perf_counter()-wall))
    print({k:v['overall'] for k,v in summary.items()},flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('assets','blind','manifest','out'):p.add_argument('--'+k,required=True,type=Path)
    p.add_argument('--sha256',required=True);a=p.parse_args();audit(a.assets,a.blind,a.manifest,a.sha256,a.out)

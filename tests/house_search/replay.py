"""Compare native results to the frozen outputs and replay the new traces with the independent screen oracle."""
import argparse,hashlib,json,sys
from pathlib import Path

def main(root,blind,manifest,assets,native,out):
    sys.path.insert(0,str(root.resolve()/'apps/house_opening'))
    from trial import BOARD,calls,freeze,read,rgb
    from grade import grade_searches
    from certificate import IndependentBounds,verify
    from independent import Ref
    from seal import verify as verify_seal
    from prepare import MANIFEST,FREEZE
    assert __debug__ and freeze(audit=True)==FREEZE
    verify_seal(blind,manifest,MANIFEST)
    times={'certified_seconds','first_best_seconds','search_seconds','seed_seconds'}
    canonical=lambda obj: hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    report={'blind_manifest':MANIFEST,'frozen_source':FREEZE,'excluded_result_fields':sorted(times),'runs':{},'budget_checks':{}}
    bg=rgb(blind/'originals/empty_house.png');d=dict(calls())
    for profile in ('three','four'):
        gains=read(blind/profile/'gains.json')
        for method in ('footprint','nearest'):
            for target in 'ab':
                key=f'{profile}/{method}/{target}';path=native/key
                base=read(blind/key/'results.json');old_trace=read(blind/key/'traces.json')
                current={k:read(path/(k+'.result.json')) for k in d};tr={k:read(path/(k+'.trace.json')) for k in d}
                for k,r in current.items():
                    assert set(r)==set(base[k]) and all(r[f]==base[k][f] for f in r.keys()-times),(key,k,'result')
                    assert tr[k]==old_trace[k],(key,k,'trace')
                ref=Ref(assets,BOARD,gains,method,bg,rgb(blind/'originals'/(target+'.png')))
                proofs,complete=grade_searches(ref,current,tr);assert complete
                summary={}
                for k,r in current.items():
                    proof=proofs[k]
                    summary[k]={'score':r['best_cost'],'worlds':r['optimal_scene_count'],'boxes':len(r['boxes']),
                                'exact_result_sha256_excluding_clocks':canonical({f:v for f,v in r.items() if f not in times}),
                                'trace_sha256':canonical(tr[k]),'independent_proof':{f:v for f,v in proof.items() if f!='seconds'}}
                r=current['all'];report['runs'][key]={'cases':summary,'singletons':sum(m.bit_count()==1 for m in r['supported_masks']),
                    'partial':sum(1<m.bit_count()<13 for m in r['supported_masks']),'free':r['supported_masks'].count(8191),
                    'entrance_masks':[r['supported_masks'][i] for i in (47,72)]}
                if key=='four/nearest/b':
                    cb=IndependentBounds(ref)
                    for tag,budget in [('XX_n0',(0,90)),('AA_n1',(1,90)),('AA_s0',(30000,0))]:
                        q=read(path/(tag+'.result.json'));t=read(path/(tag+'.trace.json'))
                        proof=verify(ref,cb,q,t,d[tag[:2]],budget=budget)
                        assert q['status']=='UNRESOLVED' and q['open_boxes']>0 and q['optimal_scene_count'] is None and q['supported_masks'] is None
                        report['budget_checks'][tag]={f:v for f,v in proof.items() if f!='seconds'}
                print('agreed and independently verified',key,flush=True)
    out.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','blind','manifest','assets','native','out'):p.add_argument('--'+k,type=Path,required=True)
    main(**vars(p.parse_args()))

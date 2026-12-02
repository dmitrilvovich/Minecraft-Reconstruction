"""Read-only tables from the genuine frozen audit. No refitting or rescoring."""
import argparse,csv,json,math
from pathlib import Path


def read(p):return json.loads(p.read_bytes())


def tab(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)


def main(run,source,out):
    import sys
    sys.path.insert(0,str(source/'apps/house_scale'))
    from seal import verify
    out.mkdir(parents=True,exist_ok=False)
    report=read(run/'audit/report.json');proofs=read(run/'audit/proofs.json')
    assert report['blind_sha256']=='74b811a481262ffdda1aa45a227c7564e9443d36784fd66ca097bbfbfaf4c8eb'
    verify(run/'blind',run/'blind-seal.json',report['blind_sha256'])
    positions=read(source/'apps/up_opening/board.json')['cells']
    truth=read(source/'apps/up_opening/placements.json');names=read(run/'blind/run.json')['ledger']
    gate=[positions.index(k) for k in ([0,81,0],[0,82,0])]
    sr=[];states=[];regions=[];groups=[];perf=[]
    for key,row in report['results'].items():
        profile,m,t=key.split('/');truthstates=truth[t]
        ids={'mask':profile,'sampler':m,'target':t}
        p=run/'blind'/key;rs=read(p/'results.json');tim=read(p/'timing.json')
        for tag,v in rs.items():
            proof=proofs[key][tag];assert v['status']==proof['status']=='CERTIFIED' and v['best_cost']==v['global_lower']
            perf.append(dict(**ids,hypothesis=tag,nodes=v['nodes'],strict_state_removals=v['strictly_removed_values'],
                node_prunes=v['pruned_nodes'],bound_calls=v['bound_calls'],exact_evaluations=v['exact_evaluations'],
                first_feasible_s=v['seed_seconds'],first_optimal_s=v['first_best_seconds'],certification_s=v['certified_seconds'],
                search_s=v['search_seconds'],proof_replay_s=proof['certificate_seconds'],atlas_s_shared_across_targets=tim['atlas_seconds_shared_across_targets'],
                factor_s=tim['factor_seconds'],target_wall_s_all_ten_searches_and_output=tim['target_wall_seconds_after_atlas']))
            if tag!='all':
                assert v['best_cost']==row['class_minima'][tag]
                sr.append(dict(**ids,entrance_class_lower_upper=tag,certified_minimum=v['best_cost'],optimal_count=v['optimal_scene_count'],
                               witness_lower=names[v['witness'][gate[0]]],witness_upper=names[v['witness'][gate[1]]]))
        boxes=rs['all']['boxes'];assert boxes==row['boxes'] and len(boxes)==1
        masks=boxes[0];assert masks==row['support_masks'] and math.prod(x.bit_count() for x in masks)==int(row['optimal_count'])
        for i,(pos,b,w,tt) in enumerate(zip(positions,masks,rs['all']['witness'],truthstates)):
            states.append(dict(**ids,cell=i,x=pos[0],y=pos[1],z=pos[2],generator=names[tt],witness=names[w],
                               supported_mask=b,state_count=b.bit_count(),exact_supported_states='|'.join(v for j,v in enumerate(names) if b>>j&1)))
        for band,c in row['coverage'].items():
            by={}
            def add(k,v):by.setdefault(k,[]).append(v)
            for tag,z in c['regions'].items():
                cell,face=(None,'background') if tag=='background' else tag.split('/')
                i=int(cell) if cell is not None else None
                coord=positions[i] if i is not None else [None]*3
                regions.append(dict(**ids,pixel_set=band,cell=i,x=coord[0],y=coord[1],z=coord[2],face=face,
                    state=names[truthstates[i]] if i is not None else None,pixels=z['pixels'],absolute_rgb8_mae=z['mae'],
                    signed_R=z['signed_observed_minus_predicted'][0],signed_G=z['signed_observed_minus_predicted'][1],
                    signed_B=z['signed_observed_minus_predicted'][2],passes_mae=z['mae']<=1))
                add('all',z);add(face,z)
                if i is not None:add('foreground',z)
                if face=='up' and coord[1]==83 and truthstates[i] in (4,5,6):add('spruce roof up',z)
            def integral(x):
                y=round(x);assert abs(x-y)<1e-6;return y
            for g,values in by.items():
                n=sum(q['pixels'] for q in values)
                e=sum(integral(q['mae']*3*q['pixels']) for q in values)
                signed=[sum(integral(q['signed_observed_minus_predicted'][j]*q['pixels']) for q in values) for j in range(3)]
                mae=e/(3*n)
                if g in c['by_face']:assert c['by_face'][g]['pixels']==n and abs(c['by_face'][g]['mae']-mae)<1e-12
                if g=='spruce roof up':assert n==c['spruce_roof_up_pixels']
                groups.append(dict(**ids,pixel_set=band,group=g,pixels=n,total_absolute_channel_error=e,mae=mae,
                    signed_R=signed[0]/n,signed_G=signed[1]/n,signed_B=signed[2]/n,
                    failed_constituent_regions=sum(q['mae']>1 for q in values),nonempty_constituent_regions=len(values)))
    tab(out/'entrance-classes.csv',sr);tab(out/'cell-states.csv',states);tab(out/'cell-face-errors.csv',regions)
    tab(out/'appearance-summary.csv',groups);tab(out/'search-and-proof.csv',perf)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('run','source','out'):ap.add_argument('--'+n,type=Path,required=True)
    args=ap.parse_args();main(args.run,args.source,args.out)

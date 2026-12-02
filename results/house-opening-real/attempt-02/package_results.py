"""Publish tables and a checksummed copy of the sealed genuine run. No inference or grading."""
import argparse,csv,gzip,hashlib,io,json,shutil,tarfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
def read(p): return json.loads(p.read_bytes())
def write(p,v): p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def sha(b): return hashlib.sha256(b).hexdigest()
def csvfile(dest,name,rows):
    with (dest/name).open('w',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def tables(run,out,report,proofs):
    faces=[];cells=[];regions=[];perf=[];classes=[];summary=[];cover=[];sets={}
    NAMES=read(run/"blind/run.json")["ledger"]; ENT=(47,72)
    for key,row in report['results'].items():
        path=run/'blind'/key;q=read(path/'results.json');times=read(path/'timing.json');atlas=read(path.parent/'atlas.json')['seconds']
        st=row['structure'];run0=q['all']
        sets[key]={k:{field:r[field] for field in ('status','initial_domains','global_lower','best_cost','witness','variants',
                   'complete_optimum_set','optimal_scene_count','boxes','supported_masks','frontier')} for k,r in q.items()}
        summary.append(dict(run=key,overall=row['overall'],original_house_membership_and_appearance_only=row['original_house_membership_and_appearance_grade'],generator_optimal=row['generator_optimal'],best=run0['best_cost'],
            generator_cost=row['generator_cost'],best_wrong=row.get('best_wrong_cost'),wrong_minus_correct=row['wrong_minus_correct'],
            exact_entrance=row['entrance_exact'],appearance_pass=row['appearance_pass'],optimal_worlds=row['optimal_worlds'],
            product_boxes=row['optimal_boxes'],unique=st.get('fixed'),partial=st.get('partial'),unrestricted=st.get('unrestricted'),
            completely_hidden_with_fixed_neighbors=len(st['hidden_ids_at_generator']),correct_unique_occupied_roof=len(st.get('occupied_roof_fixed_correct_ids',[]))))
        for c in st['cells']:
            x,y,z=c['xyz'];cells.append(dict(run=key,cell=c['cell'],x=x,y=y,z=z,generator=c['generator'],witness=c['witness'],
                supported_mask=c['supported_mask'],states=c['states'],supported='|'.join(c['supported'] or []),
                uniquely_correct=c['uniquely_correct'],generating_first_hits=c['generator_first_hits'],
                full_cube_potential_hits=c['cube_potential_hits_fixed_others'],hidden_at_fixed_neighbors=c['hidden_at_generator']))
        for label,res in q.items():
            ck=proofs[key][label]
            perf.append(dict(run=key,hypothesis=label,status=res['status'],nodes=res['nodes'],prunes=res['pruned_nodes'],
                strict_value_removals=res['strictly_removed_values'],exact_calls=res['exact_evaluations'],bounds=res['bound_calls'],
                seed_seconds=res['seed_seconds'],first_best_seconds=res['first_best_seconds'],certification_seconds=res['certified_seconds'],
                search_seconds=res['search_seconds'],independent_seconds=ck['seconds'],open_boxes=res['open_boxes'],
                atlas_seconds_shared=atlas,factors_seconds=times['factors_seconds'],ten_calls_and_diagnostics_seconds=times['target_wall_seconds']))
            if label!='all':
                classes.append(dict(run=key,ordered_entrance_class=label,status=res['status'],lower=res['global_lower'],
                    witness_upper=res['best_cost'],optimal_worlds=res['optimal_scene_count'],boxes=len(res['boxes']),witness_lower=NAMES[res['witness'][ENT[0]]],
                    witness_upper_cell=NAMES[res['witness'][ENT[1]]]))
        for subset,part in row['appearance'].items():
            cover.append(dict(run=key,subset=subset,scored=part['pixels'],foreground=part['foreground'],
                background=part['pixels']-part['foreground'],south=part['by_face'].get('south',{}).get('pixels',0),
                east=part['by_face'].get('east',{}).get('pixels',0),up=part['by_face'].get('up',{}).get('pixels',0),
                down=part['by_face'].get('down',{}).get('pixels',0),spruce_roof_up=part['roof_up_pixels'],
                silhouette_errors=part['silhouette_errors'],regions_above_limit=len(part['failed_mae'])))
            for region,stat in part['regions'].items():
                sr=stat['signed_obs_minus_pred'];ab=stat['rgb_absolute_sum'];sg=stat['rgb_signed_sum']
                regions.append(dict(run=key,subset=subset,region=region,pixels=stat['pixels'],mae=stat['mae'],
                    signed_r=sr[0],signed_g=sr[1],signed_b=sr[2],abs_sum_r=ab[0],abs_sum_g=ab[1],abs_sum_b=ab[2],
                    signed_sum_r=sg[0],signed_sum_g=sg[1],signed_sum_b=sg[2],pass_mae=stat['pass_mae']))
    for key,row in report['results'].items():
        for subset,part in row['appearance'].items():
            for normal,values in part['by_face'].items():
                sr=values['signed_obs_minus_pred'];faces.append(dict(run=key,subset=subset,normal=normal,pixels=values['pixels'],mae=values['mae'],signed_r=sr[0],signed_g=sr[1],signed_b=sr[2]))
    for name,rows in [('face-errors',faces),('roof',[c for c in cells if c['y']>=84]),('windows',[c for c in cells if c['cell'] in (52,60,64)]),('summary',summary),('cells',cells),('cell-face-errors',regions),('performance',perf),
                      ('entrance-classes',classes),('coverage',cover)]:csvfile(out,name+'.csv',rows)
    (out/'all-scene-sets.json.gz').write_bytes(gzip.compress(json.dumps(sets,separators=(',',':')).encode(),mtime=0))
    write(out/'set-comparisons.json',report['full_set_comparisons'])
    write(out/'transfer.json',report['transfer'])
    write(out/'paired-endpoints.json',report['paired_endpoints'])

def publish(run,dest):
    seal=read(dest/'blind-seal.json');receipt=read(dest/'pre-audit-receipt.json')
    assert sha((run/'blind-seal.json').read_bytes())==receipt['blind_manifest_sha256']
    assert {p.relative_to(run/'blind').as_posix():sha(p.read_bytes()) for p in (run/'blind').rglob('*') if p.is_file()}==seal
    report=read(run/'audit/audit.json');proofs=read(run/'audit/proofs.json')
    assert report['blind_sha256']==receipt['blind_manifest_sha256'] and len(proofs)==8
    out=dest/'tables';out.mkdir(exist_ok=True);tables(run,out,report,proofs)
    sources={p.relative_to(run).as_posix():p for p in (run/'blind').rglob('*') if p.is_file() and not p.is_relative_to(run/'blind/originals')}
    sources.update({p.relative_to(run).as_posix():p for p in (run/'audit').glob('*.json')})
    for name in ('predict','audit','build'):
        for ext in ('stdout','stderr','time'):
            f=name+'.'+ext;sources[f]=run/f
    for n in ('correction.json','blind-seal.json','pre-audit-receipt.json'):sources[n]=dest/n
    arc=dest/'evidence.tar.xz'
    def entry(t,name,data):
        m=tarfile.TarInfo(name);m.size=len(data);m.mode=0o644;m.mtime=0;t.addfile(m,io.BytesIO(data))
    with tarfile.open(arc,'w:xz',preset=3) as t:
        sums={}
        for name,p in sorted(sources.items()):
            data=p.read_bytes();sums[name]=sha(data);entry(t,name,data)
        entry(t,'SHA256SUMS.json',json.dumps(sums,sort_keys=True,indent=2).encode()+b'\n')
    write(dest/'bundle.json',dict(archive_sha256=sha(arc.read_bytes()),bytes=arc.stat().st_size,members=len(sums)+1,
          blind_manifest_sha256=report['blind_sha256'],audit_sha256=sums['audit/audit.json'],proofs_sha256=sums['audit/proofs.json'],
          originals='The 15 operator PNGs are in the original ZIP and are restored without re-encoding. All 78 other sealed files are included.'))
    shutil.copyfile(run/'audit/proofs.json',dest/'proofs.json')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE)
    a=p.parse_args();publish(a.run,a.out)

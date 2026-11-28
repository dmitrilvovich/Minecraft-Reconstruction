"""File-based synthetic acceptance. --evidence writes inspectable, reproducible proof records."""
import argparse
import copy
import gzip
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np
from PIL import Image
from audit import digest, verify, validate_trace
from reference4 import Atlas,NAMES,Painter,fixtures,exhaustive,estimate_gain,read_crop,pixel_loss,TRAP,CLEAR,LAYERED

HERE=Path(__file__).resolve().parent
CASES=[('empty','empty',None),('clear','clear',None),('layered','layered',None),
       ('hidden','hidden',None),('conflict','conflict',None),('trap','trap','central'),
       ('mixed-variant','variant-conflict',None),('lower-only','layered','lower'),('zero','layered','zero'),
       ('high-range','black','max')]

def write(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def read(path):return json.loads(path.read_text())
def invoke(args,err=None):
    p=subprocess.run([sys.executable,str(HERE/'four.py'),*map(str,args)],capture_output=True,text=True)
    if err:
        assert p.returncode and err in p.stderr,(p.stderr,err)
    elif p.returncode:raise RuntimeError(p.stderr)

def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('invalid proof accepted')

def backtracking_check(assets,d):
    """Two texels matching different stone mirrors tempt the first foreground branch."""
    d.mkdir(parents=True,exist_ok=True);fixtures(assets,d)
    atlas=Atlas(assets);bg=read_crop(d/'empty.png');g=estimate_gain(atlas,read_crop(d/'oak.png'))
    paint=Painter(atlas,g);normal,_=paint.draw(bg,(7,0,0,0));mirror,_=paint.draw(bg,(7,0,0,0),(1,0,0,0))
    frame=np.array(Image.open(d/'empty.png'));frame[202,282]=normal[10,10];frame[202,342]=mirror[10,70]
    Image.fromarray(frame).save(d/'two-texels.png')
    w=np.zeros((96,96),np.uint8);w[10,[10,70]]=1;Image.fromarray(w).save(d/'two-rays.png')
    write(d/'domain.json',[[NAMES[7],NAMES[10]],NAMES,NAMES,NAMES])
    common=['--assets',assets,'--camera',HERE/'capture.json','--empty',d/'empty.png','--weights',d/'two-rays.png']
    invoke(['calibrate',*common,'--oak',d/'oak.png','--out',d/'fit.json'])
    invoke(['solve',*common,'--fit',d/'fit.json','--image',d/'two-texels.png','--domains',d/'domain.json',
            '--trace','--out',d/'result'])
    obs=read_crop(d/'two-texels.png');table=exhaustive(paint,bg,obs,w)
    checks=verify(d/'result',table,paint,bg,obs,w)
    r=read(d/'result/result.json');tr=read(d/'result/trace.json')
    assert tr[1][0]==1<<7 and tr[1][4]==0 and tr[-1][0]==1<<10
    assert r['seed_cost2']>r['best_cost2'] and r['optimal_states']['A']==['stone_bricks']
    return dict(checks,trace=tr,first_foreground='stone',first_relaxed_cost2=tr[1][4],
                first_coherent_cost2=r['seed_cost2'],winning_foreground='stone_bricks')

def check(assets,d,dest):
    red=np.array([[[255,0,0]]],np.uint8)
    assert pixel_loss(red,red*0,np.array([[255]],np.uint8)).item()==1024080  # 255 * (16*255 - 64)
    inp=d/'inputs';fixtures(assets,inp)
    if dest:
        dest.mkdir(parents=True,exist_ok=True);(dest/'proofs').mkdir(exist_ok=True)
        (dest/'example').mkdir(exist_ok=True)
        for n in ['empty','oak','layered','hidden']:
            shutil.copyfile(inp/(n+'.png'),dest/'example'/(n+'.png'))
    common=['--assets',assets,'--camera',HERE/'capture.json','--empty',inp/'empty.png']
    atlas=Atlas(assets);bg=read_crop(inp/'empty.png');gain=estimate_gain(atlas,read_crop(inp/'oak.png'))
    painter=Painter(atlas,gain);fits={};summary={};restr=[]
    for label,target,wm in CASES:
        marks=['--weights',inp/(wm+'-weights.png')] if wm else []
        w=np.array(Image.open(marks[1])) if wm else np.ones((96,96),np.uint8)
        if wm not in fits:
            fit=d/('fit-'+str(wm)+'.json');invoke(['calibrate',*common,*marks,'--oak',inp/'oak.png','--out',fit]);fits[wm]=fit
            np.testing.assert_allclose(read(fit)['gain'],gain,rtol=0,atol=1e-14)
        entry=['solve',*common,*marks,'--fit',fits[wm],'--image',inp/(target+'.png')]
        out=d/('bb-'+label);brute=d/('ex-'+label)
        invoke([*entry,'--trace','--out',out]);invoke([*entry,'--exhaustive','--dump-scores','--out',brute])
        obs=read_crop(inp/(target+'.png'))
        start=time.perf_counter();t=exhaustive(painter,bg,obs,w);refsec=time.perf_counter()-start
        assert np.array_equal(t,np.load(brute/'complete-scores.npy')),'full native score table'
        audit=verify(out,t,painter,bg,obs,w);verify(brute,t,painter,bg,obs,w,False)
        r=read(out/'result.json');tr=read(out/'trace.json')
        count=r['optimum_count'];best=r['best_cost2']
        rr=dict(audit,independent_table_seconds=refsec,counters=r['counters'])
        if label=='empty':assert r['optimal_scene_ids']==[0]
        if label=='clear':assert count==1 and int(t[CLEAR])==best and r['witness']['variants'][2]%2==1
        if label=='layered':
            expect=np.zeros_like(t,bool);expect[np.ix_([6],[1,2],[10,11],[4,5])]=True
            assert np.array_equal(np.flatnonzero(expect),r['optimal_scene_ids']) and t[LAYERED]==best
            assert [r['witness_coverage'][c]['pixels'] for c in 'ABCD']==[3200,578,99,99]
            # Tampering must break verification even if the claimed final optimum is unchanged.
            wrong=copy.deepcopy(tr);wrong[0][4]=best+1;reject(lambda:validate_trace(wrong,r,t))
            wrong=copy.deepcopy(tr);p=next(x for x in wrong if x[6]=='p');p[4]=p[5]
            reject(lambda:validate_trace(wrong,r,t))
            # Noncontiguous state domains, non-air seeds and subtrees with different reach.
            rng=random.Random(26304)
            for i in range(6):
                ds=[sorted(rng.sample(range(13),rng.randint(2,9))) for _ in range(4)]
                path=d/'domains.json';write(path,[[NAMES[s] for s in part] for part in ds])
                sub=d/'sub';invoke([*entry,'--domains',path,'--trace','--out',sub])
                restr.append(verify(sub,t,painter,bg,obs,w))
            bad=d/'bad.json';ctx=read(HERE/'capture.json');ctx['eye'][0]+=1;write(bad,ctx)
            invoke([*entry,'--camera',bad,'--out',d/'reject'],'unsupported four-cell camera/grid')
            write(bad,[[],[],[],[]]);invoke([*entry,'--domains',bad,'--out',d/'reject'],'invalid legal domain')
            invoke([*entry,'--weights',inp/'lower-weights.png','--out',d/'reject'],'differ')
        if label=='hidden':
            assert r['optimal_scene_ids']==list(range(4*2197,5*2197))
            assert all(r['witness_coverage'][n]['pixels']==0 for n in 'BCD') and r['counters']['uniform_boxes']>0
        if label in ('conflict','mixed-variant'):
            assert best>audit['root_lower_cost2'] and best>0
        if label=='trap':
            greedy=t[:,0,0,0];choices=np.flatnonzero(greedy==greedy.min()).tolist()
            global_a={i//2197 for i in r['optimal_scene_ids']}
            assert global_a.isdisjoint(choices) and t[TRAP]==best
            rr.update(front_only_best=[NAMES[i] for i in choices],global_optimal_front=[NAMES[i] for i in sorted(global_a)])
        if label=='lower-only':assert t.max()>2**31 and r['omitted_pixels']==4608
        if label=='high-range':assert best>2**32 and r['weights_sum']==255*96*96
        if label=='zero':assert count==28561 and r['mean_huber'] is None and r['counters']['exact_scenes']==1
        summary[label]=rr
        if dest:
            # All evaluator scores and all decisions, not just the winning examples.
            np.savez_compressed(dest/'proofs'/(label+'.npz'),cost2=t.astype('<i8'),
                optimum_ids=np.array(r['optimal_scene_ids'],np.uint16))
            record={k:r[k] for k in ['domain_masks','seed_id','seed_cost2','best_cost2','counters']}
            record.update(trace=tr)
            (dest/'proofs'/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(record,separators=(',',':')).encode(),mtime=0))
            if label in ('layered','hidden'):
                folder=dest/'example'/label;folder.mkdir(exist_ok=True)
                for name in ('result.json','observed.png','prediction.png','ownership.png','depth.png','residual.png','comparison.png'):
                    shutil.copyfile(out/name,folder/name)
        print(label,'verified',audit['bounds_checked'],'bounds,',audit['prunes_checked'],'prunes;',count,'ties;',r['counters']['exact_scenes'],'exact evaluations',flush=True)
    adversary=backtracking_check(assets,d/'two-texel-adversary')
    rehearsal=capture_rehearsal(assets,d/'capture-rehearsal')
    if dest:
        shutil.copyfile(fits[None],dest/'example/fit.json')
        write(dest/'validation.json',dict(cases=summary,restricted_domain_checks=restr,
            two_texel_backtracking=adversary,
            capture_rehearsal=rehearsal,
            full_scene_scores_checked=len(CASES)*28561,invalid_proofs_rejected=['bound above optimum','equality prune']))
    return summary

def capture_rehearsal(assets,d):
    """Synthetic exercise of the real audit CLI; freeze both predictions before either truth audit."""
    d.mkdir(parents=True,exist_ok=True);fixtures(assets,d)
    bg=read_crop(d/'empty.png');painter=Painter(Atlas(assets),[0.81,0.76,0.84])
    common=['--assets',assets,'--camera',HERE/'capture.json','--empty',d/'empty.png']
    invoke(['calibrate',*common,'--oak',d/'oak.png','--out',d/'fit.json'])
    for board,states in [('layered',(6,11,1,4)),('hidden',(4,11,1,4))]:
        frame=np.array(Image.open(d/'empty.png'));frame[192:288,272:368]=painter.draw(bg,states)[0]
        Image.fromarray(frame).save(d/(board+'.png'))
        invoke(['solve',*common,'--fit',d/'fit.json','--image',d/(board+'.png'),'--trace','--out',d/board])
    def frozen():return {p.relative_to(d).as_posix():digest(p) for b in ('layered','hidden') for p in sorted((d/b).iterdir())}
    before=frozen();rehearsal={}
    for board in ('layered','hidden'):
        args=[sys.executable,str(HERE/'audit.py'),'--assets',assets,'--empty',d/'empty.png','--oak',d/'oak.png',
              '--image',d/(board+'.png'),'--fit',d/'fit.json','--result',d/board,'--board',board]
        res=json.loads(subprocess.check_output(list(map(str,args))))
        assert res['assessment']=='PASS' and res['truth_optimal'] and res['expected_set_matches']
        rehearsal[board]=res
    assert frozen()==before
    return rehearsal

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('assets',type=Path)
    p.add_argument('--evidence',type=Path);p.add_argument('--work',type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        d=a.work or Path(tmp);d.mkdir(exist_ok=True,parents=True)
        check(a.assets,d,a.evidence)

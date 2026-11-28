"""File-based checks against a separate rasterizer and direct enumeration of all 13x13 scenes."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

from reference import Atlas, BOTTOM, BRICK_BOTTOM, CATALOG, TOP, estimate_gain, exhaustive, fixtures, read_crop
from audit import verify

HERE=Path(__file__).resolve().parent

def compare_all_renders(assets, atlas, bg, gain):
    # Only this comparison calls the system under test; reference.py never imports it.
    from joint import Projector
    pj=Projector(assets,HERE/'capture.json')
    layers=[{s:list(pj.layers(i,s,gain)) for s in CATALOG} for i in (0,1)]
    w=np.ones(bg.shape[:2],np.uint8)
    count=0
    for f,fronts in layers[0].items():
        for r,rears in layers[1].items():
            for i,fr in enumerate(fronts):
                for j,rr in enumerate(rears):
                    _,rgb,owner,depth=pj.evaluate(fr,rr,bg,bg,w,render=True)
                    pic,own=atlas.draw(bg,f,r,gain,(bool(i%2),bool(j%2)))
                    assert np.array_equal(pic,rgb) and np.array_equal(own,owner)
                    assert np.array_equal(np.choose(own,[0,3,5]),depth)
                    count+=1
    assert count==256
    return count

def check(assets,tmp,save):
    fixtures(assets,tmp)
    atlas=Atlas(assets)
    bg=read_crop(tmp/'empty.png')
    gain=estimate_gain(atlas,read_crop(tmp/'oak.png'))
    def call(command, opts, expected_error=None):
        cmd=[sys.executable,str(HERE/'joint.py'),command,'--assets',str(assets)]
        for key,val in opts.items():
            cmd.extend(['--'+key,str(val)])
        p=subprocess.run(cmd,capture_output=True,text=True)
        if expected_error:
            assert p.returncode!=0 and expected_error in p.stderr,(cmd,p.stderr)
        elif p.returncode:
            raise AssertionError((cmd,p.stderr))
    common=dict(camera=HERE/'capture.json',empty=tmp/'empty.png')
    fits={}
    runs={}
    results=[]
    for label,img,weight in [
        ('split','split',None), ('hidden','hidden',None), ('rear-only','rear-only',None),
        ('reverse','reverse',None), ('empty','empty',None),
        ('incoherent','incoherent',None), ('mixed-variant','mixed-variant',None),
        ('upper-weight','split','weights-upper'), ('zero-weight','split','weights-zero'),
        ('large-weight','split','weights-max')]:
        wpath=tmp/(weight+'.png') if weight else None
        opts=({'weights':wpath} if weight else {}) | common
        w=np.array(Image.open(wpath)) if weight else np.ones((96,96),np.uint8)
        if weight not in fits:
            fit=tmp/('fit-'+str(weight)+'.json')
            call('calibrate',opts | dict(oak=tmp/'oak.png',out=fit))
            fits[weight]=fit
            fitted=json.loads(fit.read_text())
            np.testing.assert_allclose(fitted['gain'],gain,rtol=0,atol=1e-14)
            assert fitted['fit_pixels']==5776
        target=tmp/(img+'.png')
        obs=read_crop(target); out=tmp/('result-'+label)
        call('rank',opts|dict(fit=fits[weight],image=target,out=out))
        report=json.loads((out/'ranking.json').read_text())
        oracle=exhaustive(atlas,bg,obs,gain,w)
        best=min(oracle.values())
        optimum={k for k,v in oracle.items() if v==best}
        ordered=sorted(oracle,key=lambda k:(oracle[k],*k))
        assert len(report['ranking'])==report['scene_count']==len(oracle)==169
        assert [(x['front'],x['rear'],x['cost2']) for x in report['ranking']]==[
            (*k,oracle[k]) for k in ordered]
        for x in report['ranking']:
            assert x['huber']==(x['cost2']/(6*int(w.sum())) if w.any() else None)
        assert report['best_cost2']==best and {tuple(x) for x in report['optimal_pairs']}==optimum
        assert report['optimum_count']==len(optimum) and report['status']==('ranked' if w.any() else 'no_weighted_observations')
        assert (report['scored_pixels'],report['omitted_pixels'])==(int((w!=0).sum()),int((w==0).sum()))
        for i,k in enumerate(('front','rear')):
            assert set(report['optimal_states'][k])=={p[i] for p in optimum}
            assert report['forced_minimum_cost2'][k]=={
                s:min(v for pair,v in oracle.items() if pair[i]==s) for s in CATALOG}
        wtn=report['witness']; f,r=wtn['front'],wtn['rear']; ff,rr=wtn['variant']
        pic,own=atlas.draw(bg,f,r,gain,(bool(ff%2),bool(rr%2)))
        def pixels(n): return np.array(Image.open(out/(n+'.png')))
        assert np.array_equal(pixels('observed'),obs) and np.array_equal(pic,pixels('prediction'))
        assert np.array_equal(np.choose(own,[0,3,5]),pixels('depth'))
        colors=np.array([[32,43,61],[239,143,53],[66,177,206]],np.uint8)
        assert np.array_equal(colors[own],pixels('ownership'))
        err=np.abs(pic.astype(int)-obs)
        assert np.array_equal((6*err).clip(0,255),pixels('residual'))
        for i,k in enumerate(('background','front','rear')):
            mask=own==i
            cov=report['coverage'][k]
            assert cov['projected_pixels']==int(mask.sum())
            assert cov['scored_pixels']==int(np.count_nonzero(w[mask]))
            assert cov['weight_sum']==int(w[mask].sum())
        # Every opaque front cube makes its 13 rear completions indistinguishable,
        # even when the front itself is the wrong hypothesis.
        for cube in ('oak_planks','spruce_planks','stone','stone_bricks'):
            assert len({oracle[cube,s] for s in CATALOG})==1
        runs[label]=report
        results.append(dict(case=label,worlds_checked=169,best_cost2=best,exact_optima=len(optimum),
                            next_distinct_cost2=next((oracle[k] for k in ordered if oracle[k]>best),None)))
        print(f'{label}: 169 exact scores, {len(optimum)} optima, best doubled cost {best}')
    def opts(label): return {tuple(x) for x in runs[label]['optimal_pairs']}
    assert opts('split')=={(TOP,'stone_bricks'),(TOP,BRICK_BOTTOM)}
    assert opts('hidden')=={('spruce_planks',r) for r in CATALOG}
    assert opts('rear-only')=={('air','stone')} and runs['rear-only']['witness']['variant'][1] in [1,3]
    assert opts('reverse')=={(BOTTOM,'spruce_planks'),(BOTTOM,TOP)}
    assert opts('empty')=={('air','air')}
    # One state/variant per cell, never a per-pixel choice, for these deliberately inconsistent targets.
    assert runs['incoherent']['best_mean_huber']>1 and runs['mixed-variant']['best_mean_huber']>1
    assert opts('upper-weight')=={(f,r) for f in (TOP,'spruce_planks') for r in CATALOG}
    assert len(opts('zero-weight'))==169 and runs['zero-weight']['best_mean_huber'] is None
    assert runs['large-weight']['ranking'][-1]['cost2']>2**32
    assert [x['cost2'] for x in runs['large-weight']['ranking']]==[255*x['cost2'] for x in runs['split']['ranking']]
    assert [(k,runs['split']['coverage'][k]['projected_pixels']) for k in ('front','rear','background')]==[
        ('front',3200),('rear',1152),('background',4864)]
    assert runs['hidden']['coverage']['rear']['projected_pixels']==0
    baseargs=common|dict(fit=fits[None],image=tmp/'split.png',out=tmp/'repeat')
    call('rank',baseargs)
    for f in (tmp/'result-split').iterdir():
        assert f.read_bytes()==(tmp/'repeat'/f.name).read_bytes()
    call('rank',baseargs|dict(weights=tmp/'weights-upper.png'),'differ from frozen calibration')
    call('rank',baseargs|dict(empty=tmp/'hidden.png'),'differ from frozen calibration')
    bad=json.loads(common['camera'].read_text());bad['rear']=[0,81,-1]
    (tmp/'bad.json').write_text(json.dumps(bad))
    call('rank',baseargs|dict(camera=tmp/'bad.json'),'unsupported camera/grid/profile')
    call('rank',baseargs|dict(weights=tmp/'split.png'),'96x96 8-bit grayscale')
    n_renders=compare_all_renders(assets,atlas,bg,gain)
    audits={label:verify(assets,tmp/'empty.png',tmp/'oak.png',tmp/(label+'.png'),
                         tmp/('result-'+label),label) for label in ('split','hidden')}
    assert all(a['assessment']=='PASS' for a in audits.values())
    assert verify(assets,tmp/'empty.png',tmp/'oak.png',tmp/'split.png',tmp/'result-split','hidden')['assessment']=='FAIL'
    if save:
        save.mkdir(exist_ok=True,parents=True)
        for n in ('empty','oak','split','hidden'):
            shutil.copyfile(tmp/(n+'.png'),save/(n+'.png'))
        shutil.copyfile(fits[None],save/'fit.json')
        for label in ('split','hidden'):
            dst=save/label;dst.mkdir(exist_ok=True)
            for f in (tmp/('result-'+label)).iterdir(): shutil.copyfile(f,dst/f.name)
        (save/'checks.json').write_text(json.dumps(dict(source='independently painted synthetic PNGs; no game capture',
            scenes_per_case=169,total_primary_scores_compared=169*len(results),
            per_variant_render_owner_depth_comparisons=n_renders,board_audits=audits,results=results,
            additional_checks=['all exact optimum pairs and forced minima','separate exposure fit',
                'witness RGB, depth, owners and residual','full-front invariance','nonuniform, zero, uint64 weights',
                'incoherent states and stone variants','repeat byte equality','changed camera/empty/weights rejected']),indent=2)+'\n')
    print('PASS:',169*len(results),'independent complete-scene score comparisons')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('assets',type=Path)
    p.add_argument('--save-example',type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        check(a.assets.resolve(),Path(tmp),a.save_example)

#!/usr/bin/env python3
"""File pipeline and independent exhaustive checks; never uses truth for admission."""
import argparse
import copy
from fractions import Fraction as Q
import hashlib
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from reconstruct_capture import (interpret, load_calibration, load_context, sha,
                                 teleport_position, write_json)
from capture_common import camera_read, png_read, png_write, LABELS
sys.path.insert(0,str(ROOT/'tests/png_demo'))
from oracle import hits, sample, STATES, COLORS, read_png
from fixtures import raster


def enumerate_admitted(metadata, observations):
    """Independent raw Fraction rays + primitive AABBs; all 3**8 legal worlds.

    This oracle imports neither production traversal nor adapter edge selection.
    Deduplication of identical AABB hit lists is only an evaluation shortcut.
    """
    constraints=[(hits(metadata,o['column'],o['row']),LABELS.index(o['label'])) for o in observations['samples']]
    distinct=list(dict.fromkeys(constraints))
    worlds=[]; supported=[set() for _ in range(8)]
    for world in product(range(3),repeat=8):
        if all(sample(h,world,metadata['palette'])==label for h,label in distinct):
            worlds.append(world)
            for v,s in enumerate(world): supported[v].add(s)
    return worlds,supported,constraints


def audit(metadata, observations, solved, truth=None):
    worlds,supported,constraints=enumerate_admitted(metadata,observations)
    assert (solved['feasibility']=='SAT')==bool(worlds)
    assert [set(c['supported_states']) for c in solved['cells']]==[{STATES[s] for s in support} for support in supported]
    if worlds:
        witness=tuple(STATES.index(s) for s in solved['witness']['states'])
        assert witness in worlds
        assert all(sample(h,witness,metadata['palette'])==label for h,label in constraints)
        assert solved['joint_solution_unique']==(len(worlds)==1)
        assert all(c['unique_state']==(STATES[next(iter(supported[i]))] if len(supported[i])==1 else None) for i,c in enumerate(solved['cells']))
    else:
        assert solved['witness'] is None
    # A stronger reference-only unobservability check: for every feasible
    # assignment to the other cells, all three states of this cell are possible.
    unobservable=[]
    if worlds:
        for cell in range(8):
            contexts={}
            for world in worlds: contexts.setdefault(world[:cell]+world[cell+1:],set()).add(world[cell])
            if all(len(v)==3 for v in contexts.values()): unobservable.append(cell)
    return {'worlds_enumerated':6561,'feasible_world_count':len(worlds),
            'feasible_worlds':[[STATES[s] for s in w] for w in worlds] if len(worlds)<=128 else 'omitted from evidence for size',
            'known_scene_feasible':tuple(truth) in worlds if truth is not None else None,
            'witness_and_exact_supports_match':True,'admitted_ray_count':len(constraints),
            'distinct_reference_constraints':len(set(constraints)),
            'unobservable_under_all_feasible_other_cell_contexts':unobservable}


def run(binary,evidence):
    checks=[]; audits={}; cli_calls=0
    ex=ROOT/'examples/minecraft-capture/first-real'; kit=ROOT/'examples/minecraft-capture/kit'
    camera=ex/'camera.json'; metadata=camera_read(camera)
    context=ex/'capture-context.json'; calibration=ex/'calibration.json'; source=ex/'original.png'
    cal,lookup=load_calibration(calibration,'split_material')
    def check(name,condition):
        assert condition, name
        checks.append(name)
    def rejects(name,fn):
        try:fn()
        except (ValueError,TypeError,KeyError):check(name,True)
        else:check(name,False)
    with tempfile.TemporaryDirectory(prefix='mcr-interpretation-') as td:
        tmp=Path(td)
        def pipeline(name,image=source,cam=camera,ctx=context,expected=0):
            nonlocal cli_calls
            command=[sys.executable,str(ROOT/'tools/reconstruct_capture.py'),'--image',str(image),'--camera',str(cam),'--context',str(ctx),'--calibration',str(calibration),'--binary',str(binary),'--output-dir',str(tmp/name)]
            p=subprocess.run(command,capture_output=True,text=True,timeout=90);cli_calls+=1
            check(name+' exit',p.returncode==expected)
            if expected:check(name+' no solver output',not (tmp/name/'reconstruction.json').exists());return None
            return json.loads((tmp/name/'result.json').read_text())
        first=pipeline('real')
        second=pipeline('repeat')
        check('all real pipeline artifacts deterministic',{p.name:p.read_bytes() for p in (tmp/'real').iterdir()}=={p.name:p.read_bytes() for p in (tmp/'repeat').iterdir()})
        check('original real screenshot identity preserved',sha(source)=='56289b633a833f4bd47c7d53621d3d20d0c29e370d7792c31dcaa310187a4b13' and sha(tmp/'real/original.png')==sha(source))
        check('mixed palette and historical camera used',first['camera']['palette']=='split_material' and first['camera']['camera']['center']==['1/2',1,'29/2'])
        check('same-image calibration explicitly disclosed',first['calibrated_on_this_image'] and not first['independent_real_game_validation'] and not first['truth_used_for_inference'])
        observations=json.loads((tmp/'real/observations.json').read_text())
        truth=[STATES.index(s) for s in json.loads((kit/'truth.json').read_text())['states']]
        audits['real']=audit(metadata,observations,first['reconstruction'],truth)
        check('real exact supports and witness match independent exhaustive reference',audits['real']['witness_and_exact_supports_match'])
        check('known generating scene remains feasible',audits['real']['known_scene_feasible'])
        records=[json.loads(s) for s in (tmp/'real/pixels.jsonl').read_text().splitlines()]
        w,h,pixels=read_png(source)
        check('independent decoder verifies original RGB in every row',all(tuple(r['rgb'])==pixels[r['source_row']*w+r['source_column']] for r in records))
        check('admission records exactly identify submitted rays',observations['samples']==[{'column':r['column'],'row':r['row'],'label':r['admitted_label']} for r in records if r['admitted_label'] is not None])
        edge=records[23*64+23]
        check('grazing pixel omitted by general geometry criterion',edge['rgb']==[125,125,125] and edge['admitted_label'] is None and 'legal_geometry_edge_band' in edge['omission_reasons'])
        check('grazing pixel really contradicts nominal truth ray',sample(hits(metadata,23,23),truth,'split_material')!=LABELS.index(edge['appearance_label']))
        check('every admitted ray outside all masks',all(not r['omission_reasons'] for r in records if r['admitted_label'] is not None))
        for p,info in json.loads((tmp/'real/manifest.json').read_text()).items():
            check('artifact integrity '+p,(tmp/'real'/p).stat().st_size==info['bytes'] and sha(tmp/'real'/p)==info['sha256'])
        check('integer camera command centers X/Z',teleport_position(['1','79.38','14'])==[Q(3,2),Q(3969,50),Q(29,2)])
        check('decimal command matches future camera',teleport_position(['1.0','79.38','14.0'])==[1,Q(3969,50),14])
        # Wrong camera cannot get through by accidentally selecting the new kit.
        pipeline('wrong_camera',cam=kit/'camera.json',expected=2)
        ctx=json.loads(context.read_text());ctx['camera_sha256']=sha(kit/'camera.json');p=tmp/'bad-context.json';write_json(p,ctx)
        pipeline('wrong_camera_even_with_rebound_hash',cam=kit/'camera.json',ctx=p,expected=2)
        m=copy.deepcopy(metadata);m['camera']['fx']=239;p=tmp/'wrong-focal.json';write_json(p,m)
        ctx=json.loads(context.read_text());ctx['camera_sha256']=sha(p);c=tmp/'wrong-focal-context.json';write_json(c,ctx)
        pipeline('wrong_focal',cam=p,ctx=c,expected=2)
        rejects('same-material calibration substitution rejected',lambda:load_calibration(calibration,'same_material'))
        bad=copy.deepcopy(cal);bad['rgb_allowlist']['oak'].append(bad['rgb_allowlist']['stone'][0]);p=tmp/'overlap.json';write_json(p,bad)
        rejects('ambiguous calibration colors rejected',lambda:load_calibration(p,'split_material'))
        # Independent calibration controls include near misses and mixed colors,
        # not merely copies of the successful real image or expected scene.
        uncertain=[(127,126,126),(157,110,63),(0,0,255),(255,255,255),(0,0,0),tuple((a+b)//2 for a,b in zip(COLORS[2],COLORS[0]))]
        check('unlisted near colors, arbitrary blue, black/white, blend remain unknown',all(rgb not in lookup for rgb in uncertain))
        patch=[(160,112,64)]*(64*64);patch[32*64+32]=uncertain[-1]
        rr,oo=interpret(metadata,patch,lookup)
        check('unknown patch never becomes background',rr[32*64+32]['appearance_label']=='unknown' and rr[32*64+32]['admitted_label'] is None)
        check('unknown neighbor band also omitted',all(rr[y*64+x]['admitted_label'] is None for y in range(31,34) for x in range(31,34)))
        # Controlled independently rendered image, same explicit profile colors.
        blocks=json.loads((kit/'blocks.json').read_text())
        synthetic=tmp/'independent-triangles.png';png_write(synthetic,640,480,raster(blocks))
        ctx=json.loads(context.read_text());ctx.update(camera_sha256=sha(kit/'camera.json'),source_image_sha256=None,world_eye=[1,81,14],teleport_tokens=['1.0','79.38','14.0'])
        cp=tmp/'synthetic-context.json';write_json(cp,ctx)
        s=pipeline('independent_triangles',synthetic,kit/'camera.json',cp)
        audits['independent_triangles']=audit(camera_read(kit/'camera.json'),json.loads((tmp/'independent_triangles/observations.json').read_text()),s['reconstruction'],truth)
        check('independent triangle fixture exact reference',audits['independent_triangles']['known_scene_feasible'])
        # A real file-based appearance corruption must survive as UNSAT rather
        # than trigger recoloring, threshold relaxation or observation retries.
        _,_,sp=png_read(synthetic)
        swapped=tmp/'swapped-materials.png'
        png_write(swapped,640,480,[COLORS[1] if rgb==COLORS[2] else COLORS[2] if rgb==COLORS[1] else rgb for rgb in sp])
        s=pipeline('swapped_materials',swapped,kit/'camera.json',cp)
        audits['swapped_materials']=audit(camera_read(kit/'camera.json'),json.loads((tmp/'swapped_materials/observations.json').read_text()),s['reconstruction'],truth)
        check('known color corruption is not silently made SAT',s['reconstruction']['feasibility']=='UNSAT' and not audits['swapped_materials']['known_scene_feasible'])
        # Uniform unknown image exercises the entire path, including omission.
        unknown=tmp/'unknown.png';png_write(unknown,640,480,[(0,0,255)]*(640*480))
        s=pipeline('all_unknown',unknown,kit/'camera.json',cp)
        audits['all_unknown']=audit(camera_read(kit/'camera.json'),json.loads((tmp/'all_unknown/observations.json').read_text()),s['reconstruction'])
        check('unknowns impose no background constraints',s['counts']['admitted']==0 and s['counts']['omitted']==4096 and audits['all_unknown']['feasible_world_count']==6561 and s['reconstruction']['geometrically_unobserved_cells']==list(range(8)))
        # C++ boundary rejects malformed observations and preserves UNSAT.
        def direct(name,obs,expected=0,cam=camera):
            nonlocal cli_calls
            p=tmp/(name+'.json');write_json(p,obs);out=tmp/(name+'-result.json')
            proc=subprocess.run([str(binary),'--camera',str(cam),'--observations',str(p),'--output',str(out)],capture_output=True,text=True,timeout=30);cli_calls+=1
            check(name+' C++ exit',proc.returncode==expected)
            if expected:check(name+' produces no result',not out.exists());return None
            return json.loads(out.read_text())
        miss={'schema':'mcr-admitted-observations-v1','samples':[{'column':0,'row':0,'label':'stone'}]}
        solved=direct('impossible_off_grid_stone',miss)
        audits['impossible_off_grid_stone']=audit(metadata,miss,solved)
        check('UNSAT has no plausible substitute witness',solved['feasibility']=='UNSAT' and solved['witness'] is None and all(not c['supported_states'] for c in solved['cells']))
        for name,change in [('unknown_label',{'label':'unknown'}),('negative_column',{'column':-1}),('past_image',{'row':64}),('truth_field',{'truth':'air'})]:
            obs=copy.deepcopy(miss);obs['samples'][0].update(change);direct(name,obs,2)
        obs=copy.deepcopy(miss);obs['samples']*=2;direct('duplicate_pixel',obs,2)
        # Same-material core path remains available even though this appearance
        # calibration intentionally supports only the mixed-material capture.
        solved=direct('same_material_stone_impossible',{'schema':'mcr-admitted-observations-v1','samples':[{'column':32,'row':32,'label':'stone'}]},cam=kit/'camera-same-material.json')
        check('same-material exact semantics preserved',solved['feasibility']=='UNSAT')
        # Assert stable original PNG mode rejection, not reinterpretation.
        exact=binary.with_name('mcr_reconstruct');out=tmp/'strict-result.json'
        proc=subprocess.run([str(exact),'--image',str(tmp/'real/raw-crop.png'),'--camera',str(camera),'--output',str(out)],capture_output=True,text=True,timeout=30);cli_calls+=1
        check('exact PNG mode still rejects original colors',proc.returncode==2 and not out.exists())
    result={'schema':'mcr-interpretation-validation-v1','result':'PASS','checks_passed':len(checks),'checks':checks,'cli_invocations':cli_calls,'actual_minecraft_screenshot_tested':True,'independent_real_screenshot_count':0,'audits':audits,'real_admission_counts':first['counts'],'real_omission_reasons':first['omission_reason_counts_overlapping']}
    evidence.parent.mkdir(parents=True,exist_ok=True);write_json(evidence,result)
    print(json.dumps({'result':'PASS','checks':len(checks),'real_admission_counts':first['counts'],'feasible_real_worlds':audits['real']['feasible_world_count']}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--binary',required=True,type=Path);p.add_argument('--evidence',required=True,type=Path)
    a=p.parse_args();run(a.binary.resolve(),a.evidence)

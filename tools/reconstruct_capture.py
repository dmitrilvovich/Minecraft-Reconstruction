#!/usr/bin/env python3
"""Exploratory flat-pack interpretation -> admitted rays -> unchanged exact A2.

No truth input, fitted camera, nearest-color fallback, or retry-until-SAT policy.
Only the declared 1.21.1 mixed-material 640x480 capture profile is supported.
"""
import argparse
from collections import Counter
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from capture_common import (LABELS, boundary_mask, camera_read, integer,
                            json_read, keys, png_read, png_write, rational, require)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True)+'\n')


def teleport_position(tokens):
    """Absolute Java Vec3 coordinate semantics, limited to authored decimal tokens."""
    require(isinstance(tokens, list) and len(tokens)==3, 'three absolute teleport tokens required')
    require(all(isinstance(t, str) and re.fullmatch(r'-?\d+(?:\.\d+)?',t) for t in tokens), 'unsupported teleport tokens')
    return [Q(t)+(Q(1,2) if i!=1 and '.' not in t else 0) for i,t in enumerate(tokens)]


def load_context(path, camera_path, metadata, image_hash):
    ctx=json_read(path)
    keys(ctx, 'schema minecraft_version source_width source_height crop world_to_model world_eye teleport_tokens camera_sha256 source_image_sha256 provenance')
    require(ctx['schema']=='mcr-capture-context-v1' and ctx['minecraft_version']=='Java Edition 1.21.1', 'unsupported capture context')
    require(ctx['source_width']==640 and ctx['source_height']==480 and ctx['crop']==[288,208,64,64], 'unsupported viewport/crop')
    require(ctx['world_to_model']=={'x':'2-X','y':'Y-80','z':'Z'}, 'unsupported coordinate mapping')
    require(ctx['camera_sha256']==sha(camera_path), 'camera hash differs from capture context; do not substitute future kit camera')
    require(ctx['source_image_sha256'] is None or ctx['source_image_sha256']==image_hash, 'image hash differs from capture context')
    require(isinstance(ctx['world_eye'], list) and len(ctx['world_eye'])==3, 'world eye requires three components')
    eye=list(map(rational,ctx['world_eye'])); feet=teleport_position(ctx['teleport_tokens'])
    require(eye==[feet[0],feet[1]+Q(81,50),feet[2]], 'nominal eye contradicts teleport semantics')
    c=metadata['camera']
    require(list(map(rational,c['center']))==[2-eye[0],eye[1]-80,eye[2]], 'model/world eye mismatch')
    require(c['forward']==[0,0,-1] and c['right']==[-1,0,0] and c['up']==[0,1,0], 'unsupported orientation')
    require([rational(c[k]) for k in ('fx','fy','cx','cy')]==[240,240,32,32], 'unsupported FOV/principal point')
    require(metadata['image']=={'width':64,'height':64,'origin':'top_left'}, 'unsupported crop camera dimensions')
    return ctx


def load_calibration(path, palette):
    cal=json_read(path)
    keys(cal, 'schema id minecraft_version palette status source_image_sha256 resource_pack_sha256 evidence rgb_allowlist tolerance boundary_radius_pixels')
    require(cal['schema']=='mcr-flat-pack-calibration-v1' and cal['minecraft_version']=='Java Edition 1.21.1', 'unsupported calibration')
    require(cal['palette']==palette=='split_material', 'this appearance profile is mixed-material only')
    require(cal['status']=='exploratory_same_capture' and cal['tolerance']==0 and type(cal['tolerance']) is int, 'only explicit exploratory zero-tolerance calibration supported')
    require(type(cal['boundary_radius_pixels']) is int and cal['boundary_radius_pixels']==1, 'fixed one-pixel boundary guard required')
    keys(cal['rgb_allowlist'],'background stone oak')
    seen={}
    for label in LABELS:
        rows=cal['rgb_allowlist'][label]
        require(isinstance(rows,list) and 1<=len(rows)<=256, 'invalid calibration color count')
        for rgb in rows:
            require(isinstance(rgb,list) and len(rgb)==3, 'RGB triplet required')
            for channel in rgb: integer(channel,0,255)
            key=tuple(rgb)
            require(key not in seen, 'duplicate/overlapping calibration color')
            seen[key]=label
    return cal, seen


def interpret(metadata, pixels, lookup):
    """Masks depend on legal geometry and image labels only, never scene truth."""
    w,h=metadata['image']['width'],metadata['image']['height']
    require(len(pixels)==w*h, 'pixel count mismatch')
    # Union of the edges of *all* allowed non-air states in *every* grid cell.
    # These two worlds are geometry catalogs, not candidate or expected truths.
    bottom=boundary_mask(metadata,[1]*8,radius=1)
    top=boundary_mask(metadata,[2]*8,radius=1)
    geometry=[a or b for a,b in zip(bottom,top)]
    labels=[lookup.get(tuple(p),'unknown') for p in pixels]
    records=[]; admitted=[]
    for row in range(h):
        for col in range(w):
            i=row*w+col; reasons=[]
            if labels[i]=='unknown': reasons.append('uncalibrated_rgb')
            if geometry[i]: reasons.append('legal_geometry_edge_band')
            # Chebyshev radius one: reject either side of a class transition and
            # neighbors of unknown samples. Crop borders have incomplete context.
            neighborhood=[labels[y*w+x] for y in range(max(0,row-1),min(h,row+2)) for x in range(max(0,col-1),min(w,col+2))]
            if col in (0,w-1) or row in (0,h-1) or any(v!=labels[i] or v=='unknown' for v in neighborhood):
                reasons.append('image_transition_or_incomplete_neighborhood')
            accepted=not reasons
            if accepted: admitted.append({'column':col,'row':row,'label':labels[i]})
            records.append({'column':col,'row':row,'source_column':288+col,'source_row':208+row,
                            'rgb':list(pixels[i]),'appearance_label':labels[i],
                            'admitted_label':labels[i] if accepted else None,'omission_reasons':reasons})
    return records, {'schema':'mcr-admitted-observations-v1','samples':admitted}


def run(image, camera, context, calibration, binary, output):
    paths=[Path(p).resolve() for p in (image,camera,context,calibration,binary)]
    image,camera,context,calibration,binary=paths
    image_hash=sha(image); metadata=camera_read(camera)
    ctx=load_context(context,camera,metadata,image_hash)
    cal,lookup=load_calibration(calibration,metadata['palette'])
    w,h,pixels=png_read(image)
    require((w,h)==(ctx['source_width'],ctx['source_height']), 'original PNG dimensions differ; never resize')
    x,y,cw,ch=ctx['crop']; crop=[pixels[(y+r)*w+x+c] for r in range(ch) for c in range(cw)]
    records,observations=interpret(metadata,crop,lookup)
    output=Path(output).resolve(); output.mkdir(parents=True,exist_ok=False)
    # Snapshot exactly what was interpreted. No recolored reconstruction PNG.
    for source,name in ((image,'original.png'),(camera,'camera.json'),(context,'capture-context.json'),(calibration,'calibration.json')):
        shutil.copyfile(source,output/name)
    png_write(output/'raw-crop.png',cw,ch,crop)
    write_json(output/'observations.json',observations)
    with (output/'pixels.jsonl').open('w') as stream:
        for record in records: stream.write(json.dumps(record,sort_keys=True)+'\n')
    png_write(output/'admission-mask.png',cw,ch,[(40,180,80) if r['admitted_label'] is not None else (230,80,40) for r in records])
    counts=Counter(o['label'] for o in observations['samples'])
    reasons=Counter(reason for record in records for reason in record['omission_reasons'])
    report={'schema':'mcr-interpreted-capture-v1','source_png_sha256':image_hash,
            'camera_sha256':sha(camera),'camera':metadata,'capture_context_sha256':sha(context),
            'calibration_sha256':sha(calibration),'calibration':cal,'solver_binary_sha256':sha(binary),
            'calibrated_on_this_image':cal['source_image_sha256']==image_hash,
            'independent_real_game_validation':False,'truth_used_for_inference':False,
            'counts':{**{k:counts[k] for k in LABELS},'admitted':len(observations['samples']),
                      'omitted':len(records)-len(observations['samples']),'total':len(records)},
            'omission_reason_counts_overlapping':dict(sorted(reasons.items())),
            'limitations':['Exact inference is conditional on admitted labels and nominal camera, not on all original RGB pixels.',
                           'Same-capture exploratory calibration has no independent real-game validation.',
                           'No unmodelled geometry, HUD, effects, or other materials may be present.',
                           'One-pixel guards are conservative engineering exclusions, not a proven GPU error bound.']}
    write_json(output/'interpretation.json',report)
    command=[str(binary),'--camera',str(output/'camera.json'),'--observations',str(output/'observations.json'),'--output',str(output/'reconstruction.json')]
    try:
        proc=subprocess.run(command,capture_output=True,text=True,timeout=60)
        (output/'solver.stdout.txt').write_text(proc.stdout)
        (output/'solver.stderr.txt').write_text(proc.stderr)
        require(proc.returncode==0, 'solver application failed; no feasibility result is claimed')
        result=json.loads((output/'reconstruction.json').read_text())
        report['reconstruction']=result
        report['status']='COMPLETE_CONDITIONAL_INFERENCE'
    except (subprocess.TimeoutExpired, OSError, ValueError) as exc:
        report['status']='EXECUTION_FAILED'
        report['error']=str(exc)
        write_json(output/'result.json',report)
        raise
    write_json(output/'result.json',report)
    write_json(output/'manifest.json',{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(output.iterdir()) if p.is_file()})
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('image','camera','context','calibration','binary'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    try:
        result=run(args.image,args.camera,args.context,args.calibration,args.binary,args.output_dir)
        print(json.dumps({'feasibility':result['reconstruction']['feasibility'],**result['counts']}))
    except (ValueError,TypeError,KeyError,OSError,subprocess.TimeoutExpired) as error:
        print('reconstruct_capture: '+str(error),file=sys.stderr); sys.exit(2)

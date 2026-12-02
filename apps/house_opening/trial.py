"""Candidate board, eligibility, search domains and identities; no target scene or image."""
import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
APPS=HERE.parent
sys.path[:0]=[str(APPS/'house_scale'),str(APPS/'faces'),str(APPS/'up_opening')]
from seal import sha
from make_masks import digest

def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def check(ok,reason):
    if not ok:raise ValueError(reason)
def outside(p,root):return not p.resolve().is_relative_to(root.resolve())
def rgb(p):
    with Image.open(p) as im:return np.array(im.convert('RGB'))

CARD=read(HERE/'protocol.json')
BOARD=read(HERE/CARD['board'])
CELLS=BOARD['cells']
M=CARD['initial_domain'];N=len(CELLS)
DIRS=CARD['profiles']['four'];METHODS=CARD['methods'];TARGETS=CARD['targets']
ENT=[CELLS.index(p) for p in CARD['entrance_lower_upper']]
ROLES={f'{n}_{d}.png' for d in DIRS for n in ('empty','oak')}|{k+'.png' for ab in CARD['repeats'] for k in ab}
def freeze(audit=False):
    from faces_run import lock
    fm=read(HERE/'freeze.json')
    for rel,d in fm['files'].items():
        if not audit and rel in fm['offline_only']:continue
        check(sha(HERE/rel)==d,'changed experiment file: '+rel)
    check(lock()==fm['historical_face_freeze'],'changed historical face sources')
    check(sha(HERE/CARD['board'])==CARD['board_sha256'] and N==CARD['cells']==150,'house board')
    check(sys.flags.optimize==0,'assertions required')
    return sha(HERE/'freeze.json')
def mask(name):
    with Image.open(HERE/'masks'/(name+'.png')) as im:arr=np.array(im)
    check(arr.shape==(480,640) and np.isin(arr,[0,255]).all(),'invalid mask')
    m=arr!=0;check(digest(m)==CARD['mask_sha256'][name] and int(m.sum())==CARD['mask_pixels'][name],'mask identity')
    return m
def calls():
    full=(M,)*N
    yield 'all',full
    groups=CARD['entrance_classes']
    assert M==8191 and list(groups.values())==[1,1024,7166] and 1|1024|7166==M
    for a,b in itertools.product(groups,repeat=2):
        d=list(full);d[ENT[0]]=groups[a];d[ENT[1]]=groups[b]
        yield a+b,tuple(d)

"""Pinned experiment card and byte identities. No generating states or image data."""
import itertools
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
APPS=HERE.parent
for folder in (APPS/'house_scale',APPS/'faces'):
    sys.path.insert(0,str(folder))
from seal import sha
from make_masks import digest

CARD=json.loads((HERE/'protocol.json').read_bytes())
BOARD=json.loads((HERE/'board.json').read_bytes())
PROFILES=CARD['profiles']
TARGETS=CARD['targets']
METHODS=CARD['methods']
DIRS=PROFILES['four']
N=len(BOARD['cells'])
M=CARD['initial_cell_mask']
GATE=[BOARD['cells'].index(pos) for pos in CARD['entrance_lower_upper']]
FULL=tuple([M]*N)
NAMES=[q+'_'+d+'.png' for d in DIRS for q in ('empty','oak')]+[
    k+'.png' for k in ('empty_view','a','a_repeat','b','b_repeat','empty_end')]


def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def require(ok,reason):
    if not ok:raise ValueError(reason)
def outside(path,root):return not path.resolve().is_relative_to(root.resolve())


def frozen(*,audit=False):
    from faces_run import lock
    m=read(HERE/'freeze.json')
    for rel,checksum in m['files'].items():
        # Bind the operator card, fixture and truth by digest, but the blind job
        # need not have access to them. The post-seal audit verifies these bytes.
        if not audit and rel in m['post_seal_only']:continue
        require(sha(HERE/rel)==checksum,'changed experiment source: '+rel)
    house=APPS/'house_scale';hist=house/'capture/manifest.json'
    require(sha(hist)==m['house_manifest'],'changed historical house manifest')
    hm=read(hist)
    require(lock()==hm['faces_freeze'],'changed historical face freeze')
    for rel,d in hm['files'].items():require(sha(house/rel)==d,'changed historical house source: '+rel)
    return sha(HERE/'freeze.json')


def mask(name):
    with Image.open(HERE/'masks'/(name+'.png')) as im:
        arr=np.asarray(im)
    require(arr.shape==(480,640) and np.isin(arr,[0,255]).all(),'invalid mask encoding')
    m=arr==255
    require(digest(m)==CARD['mask_sha256'][name] and int(m.sum())==CARD['mask_pixels'][name],'mask differs from card')
    return m


def domains():
    # First the unrestricted inference. The following nine *hypothesis tests*
    # form a disjoint partition; no non-entrance cell is constrained in any call.
    classes=CARD['class_masks'];bits=list(classes.values())
    require(sum(x.bit_count() for x in bits)==13 and np.bitwise_or.reduce(bits)==M,'class partition')
    yield 'all',FULL
    for l,u in itertools.product(classes,repeat=2):
        d=list(FULL);d[GATE[0]]=classes[l];d[GATE[1]]=classes[u]
        yield l+u,tuple(d)

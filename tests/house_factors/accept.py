"""Compare same-layer Python/C++ factors and archived bytes, then run native in-memory searches."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tarfile
import time

import numpy as np
from capture_layers import FREEZE,RECORD,SEAL

GOLDEN='ebad6ea9d0b58d5ddc13d3ee13857b16616d657503cca3cfa29119b18456e181'
def h(b):return hashlib.sha256(b).hexdigest()

def geometry(file,board):
    """Independent file adapter for the frozen Python compile, not used by the native process."""
    from problem import Geometry
    b=memoryview(file.read_bytes());assert b[:8]==b'MCRLAY1\n'
    w,hg,x,y,cw,ch,n=struct.unpack_from('<7I',b,8)
    assert [w,hg]==board['viewport'] and [x,y,cw,ch]==board['working_rectangle'] and n==len(board['cells'])
    at=36;mask_size=(cw*ch+7)//8;g=Geometry(board)
    for _ in range(n):
        mask=np.unpackbits(np.frombuffer(b[at:at+mask_size],np.uint8),bitorder='little')[:cw*ch].reshape(ch,cw).astype(bool);at+=mask_size
        count,=struct.unpack_from('<I',b,at);at+=4
        row=np.frombuffer(b,dtype=RECORD,count=count,offset=at);at+=count*RECORD.itemsize
        # Faces are intentionally absent: compile uses only depths, colors, and eligibility.
        g.add(row['pixel'],row['near'],row['far'],row['depth'],None,row['rgb'],mask)
    assert at==len(b)
    return g

def compare(expected,path):
    def line():return list(map(int,next(lines).split()))
    lines=iter(path.read_bytes().splitlines())
    head=next(lines).split()
    assert head[0]==b'MCRF1' and list(map(int,head[1:]))==[expected.n,len(expected.groups),expected.constant],'header/constant'
    edges=0
    for j,(bg,owners) in enumerate(expected.groups):
        assert line()==[bg,len(owners)],('group',j)
        for i,(cell,mask,cost) in enumerate(owners):
            row=line()
            assert row[:2]==[cell,mask] and row[2:]==cost.tolist(),('ordered owner / hit mask / 16 costs',j,i)
            edges+=1
    assert next(lines,None) is None
    return edges

def run(root,raw,golden,binary,out):
    assert __debug__ and h(golden.read_bytes())==GOLDEN
    sys.path.insert(0,str(root.resolve()/'apps/house_opening'))
    from trial import BOARD,calls,freeze,mask
    assert freeze()==FREEZE
    out.mkdir(parents=True,exist_ok=False);info=json.loads((raw/'inputs.json').read_bytes())
    assert info['seal']==SEAL and info['freeze']==FREEZE
    native=str(binary.resolve());env={**os.environ,'PATH':'','LD_LIBRARY_PATH':'','PYTHONPATH':''} if os.name=='posix' else None
    def frame(k):
        b=(raw/(k+'.rgb')).read_bytes();assert h(b)==info['images'][k]['rgb_sha256']
        return np.frombuffer(b,np.uint8).reshape(480,640,3)
    bg=frame('empty_house');report={'stage1_factors_sha256':GOLDEN,'inputs':info,'comparisons':{},'search_command_seconds':{}}
    with tarfile.open(golden,'r:xz') as gold:
        by_name={m.name:m for m in gold.getmembers()}
        for key,s in info['layers'].items():
            profile,method=key.split('/');lp=raw/profile/(method+'.mcrl');assert h(lp.read_bytes())==s['sha256']
            g=geometry(lp,BOARD);eligible=mask(profile)
            assert np.array_equal(g.safe,eligible[g.crop])
            for t in ('a','b'):
                runkey=key+'/'+t;dest=out/'dumps'/runkey;dest.mkdir(parents=True)
                args=[str(lp),str(raw/'empty_house.rgb'),str(raw/(t+'.rgb'))]
                fpath=dest/'factors.txt';maskpath=dest/'crop.u8'
                cmd=subprocess.check_output([native,'--dump-factors',*args,str(fpath),str(maskpath)],env=env,text=True)
                counters=dict(pair.split('=') for pair in cmd.split())
                ref=g.compile(bg,frame(t))   # original frozen Geometry.compile on the SAME layer buffers
                edges=compare(ref,fpath)
                published=gold.extractfile(by_name[runkey+'/factors.txt']).read()
                calculated=fpath.read_bytes();assert published==calculated,runkey
                assert maskpath.read_bytes()==g.safe.astype('u1').tobytes() and int(counters['active_pixels'])==len(g.rays)
                report['comparisons'][runkey]=dict(groups=len(ref.groups),owner_edges=edges,variant_cost_entries=16*edges,
                    constant=ref.constant,active_pixels=len(g.rays),eligible_pixels=int(eligible.sum()),
                    max_owners=max(map(len,g.rays.values())),intersection_sha256=h(maskpath.read_bytes()),
                    factor_sha256=h(calculated),archived_sha256=h(published),all_ordered_fields_equal=True)
                print('factors and eligibility match:',runkey,flush=True)
    # Only after all eight comparisons pass. The CLI receives no reference factors, other target or incumbents.
    for key in info['layers']:
        profile,method=key.split('/');lp=raw/profile/(method+'.mcrl')
        for t in ('a','b'):
            runkey=key+'/'+t;dest=out/'native'/runkey;dest.mkdir(parents=True);times={}
            for label,initial in calls():
                assert (raw/(label+'.domains')).read_text().split()==list(map(str,initial))
                cases=[(label,[])]
                if runkey=='four/nearest/b':
                    if label=='XX':cases.append(('XX_n0',['0','90']))
                    if label=='AA':cases.extend([('AA_n1',['1','90']),('AA_s0',['30000','0'])])
                for tag,budget in cases:
                    start=time.perf_counter()
                    subprocess.run([native,'--image',str(lp),str(raw/'empty_house.rgb'),str(raw/(t+'.rgb')),
                        '-' if label=='all' else str(raw/(label+'.domains')),str(dest/(tag+'.result.json')),str(dest/(tag+'.trace.json')),*budget],
                        env=env,check=True,stdout=subprocess.DEVNULL)
                    times[tag]=time.perf_counter()-start
            report['search_command_seconds'][runkey]=times
            print('native image searches complete:',runkey,flush=True)
    (out/'equivalence.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','raw','golden','binary','out'):p.add_argument('--'+k,type=Path,required=True)
    run(**vars(p.parse_args()))

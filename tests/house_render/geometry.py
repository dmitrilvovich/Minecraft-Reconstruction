"""Compare native sparse geometry to every pixel from the unchanged dense Python renderer."""
import argparse,json,struct,sys
from pathlib import Path
import numpy as np
if not __debug__:raise RuntimeError("run the differential checks with assertions enabled")

def check(root,board,native,out):
    sys.path.insert(0,str(root.resolve()/'apps/faces'))
    from render import Camera,SHAPES
    cfg=json.loads(board.read_bytes());cam=Camera(cfg)
    data=native.read_bytes();assert __debug__ and data[:8]==b'MCRGEO1\n'
    n,=struct.unpack_from('<I',data,8);assert n==len(cfg['cells'])
    pos=12
    hit=np.dtype([('a','<f8'),('b','<f8'),('f','i1'),('flags','u1')])
    row=np.dtype([('pixel','<u4'),('shape',hit,(3,)),('reason','u1',(2,))])
    stats={'cells':n,'pixel_shapes':n*3*65536,'samples':0,'finite_depth_values':0,'unequal_finite_depths':0,
           'maximum_absolute_depth_difference':0.,'maximum_ulp':0.,'face_counts':[0]*6,'exclusions':{},'ordered_multiowner_rays':{}}
    old=[{} for _ in range(2)];new=[{} for _ in range(2)];union=np.zeros((2,65536),np.uint8)
    for cell,xyz in enumerate(cfg['cells']):
        cam.enclose(xyz);count,=struct.unpack_from('<I',data,pos);pos+=4
        r=np.frombuffer(data,dtype=row,count=count,offset=pos);pos+=count*row.itemsize;idx=r['pixel']
        stats['samples']+=count
        reasons=np.zeros((2,65536),np.uint8)
        full=None
        for k,shape in enumerate(SHAPES):
            a,b,f,flags=(z.ravel() for z in cam.geometry(xyz,shape));h=f>=0
            if k==0:
                assert np.array_equal(np.flatnonzero(h),idx);full=a[idx]
            assert int(h.sum())==int((f[idx]>=0).sum())
            assert np.array_equal(f[idx],r['shape']['f'][:,k])
            assert np.array_equal(flags[idx],r['shape']['flags'][:,k])
            assert not np.any(flags[~h])
            for fa in range(6):stats['face_counts'][fa]+=int((f==fa).sum())
            for name,x in [('a',a),('b',b)]:
                want=x[idx];got=r['shape'][name][:,k];m=np.isfinite(want)
                assert np.array_equal(np.isposinf(want),np.isposinf(got)) and np.array_equal(np.isneginf(want),np.isneginf(got))
                d=abs(want[m]-got[m]);assert np.all(d<=1e-12)
                stats['finite_depth_values']+=int(m.sum());stats['unequal_finite_depths']+=int((d!=0).sum())
                stats['maximum_absolute_depth_difference']=max(stats['maximum_absolute_depth_difference'],float(d.max(initial=0)))
                stats['maximum_ulp']=max(stats['maximum_ulp'],float((d/np.spacing(want[m])).max(initial=0)))
            for j,directions in enumerate(([0,2,5],[0,2,5,4])):
                reasons[j]|=flags|np.where(h & ~np.isin(f,directions),4,0).astype(np.uint8)
        for j in range(2):
            assert np.array_equal(reasons[j,idx],r['reason'][:,j]) and np.count_nonzero(reasons[j])==np.count_nonzero(r['reason'][:,j])
            for p,gd,od in zip(idx,r['shape']['a'][:,0],full):
                key=int(p);new[j].setdefault(key,[]).append((gd,cell));old[j].setdefault(key,[]).append((od,cell))
        union|=reasons
    assert pos==len(data)
    for j,name in enumerate(('three','four')):
        keys=[p for p in old[j] if not union[j,p] and len(old[j][p])>1]
        assert all([c for _,c in sorted(old[j][p])]==[c for _,c in sorted(new[j][p])] for p in keys)
        stats['ordered_multiowner_rays'][name]=len(keys)
        stats['exclusions'][name]={str(k):int(v) for k,v in zip(*np.unique(union[j],return_counts=True))}
    out.write_text(json.dumps(stats,indent=2)+'\n');print(stats,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','board','native','out'):p.add_argument('--'+k,type=Path,required=True)
    check(**vars(p.parse_args()))

"""Compare a native dump with the published, pre-grouping Stage 2 bytes (one sampler/board)."""
import argparse,hashlib,json,struct,tarfile
from pathlib import Path
import numpy as np
if not __debug__:raise RuntimeError("run the differential checks with assertions enabled")
REC=np.dtype([('pixel','<u4'),('near','<f8'),('far','<f8'),('depth','<f8',(3,)),('rgb','u1',(16,3))])
def sha(b):return hashlib.sha256(b).hexdigest()
def compare(native,archive,profile,sampler):
    k=profile+'/'+sampler
    with tarfile.open(archive,'r:xz') as t:
        expected=t.extractfile(k+'.mcrl').read();sig=json.load(t.extractfile('inputs.json'))['layers'][k]['sha256'];assert sha(expected)==sig
    got=Path(native).read_bytes();assert len(got)==len(expected) and got[:36]==expected[:36] and got[:8]==b'MCRLAY1\n'
    w,h,x,y,cw,ch,n=struct.unpack_from('<7I',got,8);pos=36;mask_bytes=(cw*ch+7)//8
    count=diff=0;max_depth=0.;examples=[];cell_digests=[]
    for c in range(n):
        assert expected[pos:pos+mask_bytes+4]==got[pos:pos+mask_bytes+4],(c,'mask / projected count')
        expanded=np.unpackbits(np.frombuffer(expected,np.uint8,mask_bytes,pos),bitorder='little')[:cw*ch]
        pos+=mask_bytes;nr,=struct.unpack_from('<I',got,pos);pos+=4;count+=nr
        a,b=(np.frombuffer(blob,REC,nr,pos) for blob in (expected,got));pos+=nr*REC.itemsize
        # Portable fingerprint deliberately separates binary64 libm differences from discrete output.
        fields=np.empty(nr,dtype=[('pixel','<u4'),('hit','u1',(3,)),('rgb','u1',(16,3))])
        fields['pixel']=a['pixel'];fields['hit']=np.isfinite(a['depth']);fields['rgb']=a['rgb']
        cell_digests.append(sha(expanded.tobytes()+fields.tobytes()))
        assert np.array_equal(a['pixel'],b['pixel']),(c,'candidate indices')
        for f in ('near','far','depth'):
            finite=np.isfinite(a[f]);assert np.array_equal(finite,np.isfinite(b[f]))
            max_depth=max(max_depth,float(abs(a[f][finite]-b[f][finite]).max(initial=0)))
        mism=a['rgb']!=b['rgb'];diff+=int(mism.sum())
        for i,v,ch0 in np.argwhere(mism)[:max(0,10-len(examples))]:
            examples.append((int(c),int(a['pixel'][i]),int(v),int(ch0),int(a['rgb'][i,v,ch0]),int(b['rgb'][i,v,ch0])))
    assert pos==len(got)
    assert diff==0,(k,'RGB8 differences',diff,examples)
    assert max_depth<=1e-12
    return {'cells':n,'samples':count,'rgb8_channels':count*48,'unequal_rgb8_channels':diff,'max_depth_difference':max_depth,
            'portable_fingerprint':sha(''.join(cell_digests).encode()),'native_sha256':sha(got),'archive_sha256':sig,'byte_identical':got==expected}
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('native','archive','out'):p.add_argument('--'+k,required=True,type=Path)
    v=p.parse_args();report={p+'/'+s:compare(v.native/(p+'-'+s+'.mcrl'),v.archive,p,s) for p in ('three','four') for s in ('footprint','nearest')}
    v.out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))

"""Losslessly rename the single operator-identified ZIP member; preserve even its compressed stream."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import struct
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ORIGINAL='4354eb994df54074f53ff7842b6b82d1168c042d9a504f11ee5f73251826b858'
OLD,NEW='b_png.png','b_repeat.png'
def h(b):return sha256(b).hexdigest()
def field(b,off,fmt):return struct.unpack_from('<'+fmt,b,off)[0]
def rename(name):return NEW if name==OLD else name
def correct(source,dest):
    if not __debug__:raise ValueError('assertions required')
    data=source.read_bytes()
    assert h(data)==ORIGINAL and source.resolve()!=dest.resolve() and not dest.exists()
    last=data.rindex(b'PK\x05\x06')
    assert field(data,last+4,'I')==0 and last+22+field(data,last+20,'H')==len(data)
    count=field(data,last+10,'H');central=field(data,last+16,'I')
    assert count==15==field(data,last+8,'H') and central+field(data,last+12,'I')==last
    known=json.loads((HERE.parent/'attempt-01/evidence/inputs.json').read_bytes())['files']
    delta=len(NEW)-len(OLD)
    with ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None and set(z.namelist())==set(known) and NEW not in known
        f=z.getinfo(OLD);at=f.header_offset
        assert data[at:at+4]==b'PK\x03\x04' and field(data,at+26,'H')==len(OLD)
        assert data[at+30:at+30+len(OLD)]==OLD.encode()
        body=bytearray(data[:central]);struct.pack_into('<H',body,at+26,len(NEW))
        body[at+30:at+30+len(OLD)]=NEW.encode()
        cur=central
        for f in z.infolist():
            assert data[cur:cur+4]==b'PK\x01\x02'
            n,e,c=struct.unpack_from('<HHH',data,cur+28)
            end=cur+46+n+e+c;rec=bytearray(data[cur:end])
            assert rec[46:46+n]==f.filename.encode() and field(rec,42,'I')==f.header_offset
            if f.header_offset>at:struct.pack_into('<I',rec,42,f.header_offset+delta)
            if f.filename==OLD:
                struct.pack_into('<H',rec,28,len(NEW));rec[46:46+n]=NEW.encode()
            body+=rec;cur=end
        assert cur==last
        trailer=bytearray(data[last:])
        struct.pack_into('<II',trailer,12,field(trailer,12,'I')+delta,central+delta)
        out=bytes(body+trailer)
        def stream(blob,info):
            pos=info.header_offset
            nl,xl=struct.unpack_from('<HH',blob,pos+26);k=pos+30+nl+xl
            return blob[k:k+info.compress_size]
        entries=[]
        with ZipFile(io.BytesIO(out)) as v:
            assert v.testzip() is None and v.namelist()==[rename(n) for n in z.namelist()]
            for a,b in zip(z.infolist(),v.infolist(),strict=True):
                x,y=z.read(a),v.read(b);encoded=stream(data,a)
                assert x==y and h(y)==known[a.filename]['sha256'] and encoded==stream(out,b)
                assert b.filename==rename(a.filename) and (a.CRC,a.date_time,a.extra,a.external_attr)==(b.CRC,b.date_time,b.extra,b.external_attr)
                entries.append(dict(original=a.filename,corrected=b.filename,png_bytes=len(x),
                                    original_sha256=h(x),corrected_sha256=h(y),compressed_stream_sha256=h(encoded)))
        with dest.open('xb') as fh:fh.write(out)
    assert h(source.read_bytes())==ORIGINAL and h(dest.read_bytes())==h(out)
    return dict(original_zip_sha256=ORIGINAL,corrected_zip_sha256=h(out),original_size=len(data),
        corrected_size=len(out),members=entries,operator_attestation='b_png.png was a separate F2 exposure of the unchanged filled house; operator authorized the filename-only retry.',
        modification='Only the filename in local/central headers, their name lengths and the required ZIP offsets/sizes changed. All 15 stored compressed streams and decoded PNG payload bytes are identical.')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for fieldname in ('original','corrected','manifest'):parser.add_argument('--'+fieldname,type=Path,required=True)
    a=parser.parse_args()
    with a.manifest.open('x') as fh:json.dump(correct(a.original,a.corrected),fh,indent=2);fh.write('\n')

"""Restore the exact genuine run from GitHub evidence plus the unaltered operator ZIP."""
import argparse
from hashlib import sha256
import json
from pathlib import Path,PurePosixPath
import tarfile
from zipfile import ZipFile
from correct_zip import correct

HERE=Path(__file__).resolve().parent
def h(bytes_):return sha256(bytes_).hexdigest()
def check(ok,msg):
    if not ok:raise ValueError(msg)
def restore(raw,out):
    rec=json.loads((HERE/'pre-audit-receipt.json').read_bytes());bundle=json.loads((HERE/'bundle.json').read_bytes())
    arc=HERE/'evidence.tar.xz'
    check(h(raw.read_bytes())==rec['operator_original_zip_sha256'],'original archive mismatch')
    check(h(arc.read_bytes())==bundle['archive_sha256'],'bundle digest')
    out.mkdir(parents=True,exist_ok=False)
    corrected=out/'mcr-house-attempt-02.zip'
    check(correct(raw,corrected)==json.loads((HERE/'correction.json').read_bytes()),'ZIP correction differs')
    check(h(corrected.read_bytes())==rec['corrected_zip_sha256'],'corrected ZIP identity')
    with tarfile.open(arc,'r:xz') as t:
        members=t.getmembers();names=[m.name for m in members]
        check(len(names)==len(set(names))==bundle['members'],'duplicate or missing members')
        digests=json.loads(t.extractfile('SHA256SUMS.json').read())
        check(set(digests)==set(names)-{'SHA256SUMS.json'},'member inventory')
        for m in members:
            path=PurePosixPath(m.name);check(m.isfile() and not path.is_absolute() and '..' not in path.parts and path.as_posix()==m.name and '\\' not in m.name,'unrecognized member')
            data=t.extractfile(m).read()
            if m.name!='SHA256SUMS.json':check(h(data)==digests[m.name],m.name)
            to=out/path;to.parent.mkdir(parents=True,exist_ok=True);to.write_bytes(data)
    expected=json.loads((HERE/'blind-seal.json').read_bytes())
    orig=out/'blind/originals';orig.mkdir()
    with ZipFile(corrected) as z:
        want={k.removeprefix('originals/'):v for k,v in expected.items() if k.startswith('originals/')}
        check(set(z.namelist())==set(want) and z.testzip() is None,'role/CRC difference')
        for k,v in want.items():
            data=z.read(k);check(h(data)==v,k);(orig/k).write_bytes(data)
    blind=out/'blind';inventory={p.relative_to(blind).as_posix():h(p.read_bytes()) for p in blind.rglob('*') if p.is_file()}
    check(inventory==expected==json.loads((out/'blind-seal.json').read_bytes()),'blind tree mismatch')
    check(h((out/'blind-seal.json').read_bytes())==rec['blind_manifest_sha256'],'blind manifest hash')
    check(h((out/'audit/audit.json').read_bytes())==bundle['audit_sha256'],'audit hash')
    check(h((out/'audit/proofs.json').read_bytes())==bundle['proofs_sha256'],'proof hash')
    print('Verified',len(inventory),'sealed files, all restored PNGs, audit and proofs:',rec['blind_manifest_sha256'])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--originals',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();restore(a.originals,a.out)

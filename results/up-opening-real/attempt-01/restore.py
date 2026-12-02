"""Restore/verify the original 76-file blind tree and the public independent audit."""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath
import tarfile
import zipfile

HERE=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)


def restore(originals,out):
    receipt=json.loads((HERE/'pre-audit-seal.json').read_bytes())
    meta=json.loads((HERE/'bundle.json').read_bytes())
    bundle=HERE/'evidence.tar.xz'
    require(sha(originals.read_bytes())==receipt['operator_zip_sha256'],'different original ZIP')
    require(sha(bundle.read_bytes())==meta['sha256'],'public bundle SHA-256 mismatch')
    out.mkdir(parents=True,exist_ok=False)
    with tarfile.open(bundle,'r:xz') as tar:
        members=tar.getmembers();names=[m.name for m in members]
        require(len(names)==len(set(names))==meta['members'],'invalid inventory')
        hashes=json.loads(tar.extractfile('SHA256SUMS.json').read())
        require(set(hashes)==set(names)-{'SHA256SUMS.json'},'checksum inventory mismatch')
        for m in members:
            pp=PurePosixPath(m.name)
            require(m.isfile() and not pp.is_absolute() and '..' not in pp.parts and pp.as_posix()==m.name and '\\' not in m.name,'unexpected path')
            b=tar.extractfile(m).read()
            if m.name!='SHA256SUMS.json':require(sha(b)==hashes[m.name],'file changed: '+m.name)
            dst=out/pp;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
    expected=receipt['blind_members'];src=out/'blind/originals';src.mkdir()
    with zipfile.ZipFile(originals) as z:
        roles={k.split('/',1)[1]:v for k,v in expected.items() if k.startswith('originals/')}
        require(sorted(z.namelist())==sorted(roles) and z.testzip() is None,'unexpected originals')
        for n,v in roles.items():
            b=z.read(n);require(sha(b)==v,'different PNG: '+n);(src/n).write_bytes(b)
    inv={x.relative_to(out/'blind').as_posix():sha(x.read_bytes()) for x in (out/'blind').rglob('*') if x.is_file()}
    require(inv==expected==json.loads((out/'blind-seal.json').read_bytes()),'blind members do not match')
    require(sha((out/'blind-seal.json').read_bytes())==receipt['blind_manifest_sha256'],'blind seal changed')
    for n,d in receipt['external_intake_and_command_logs'].items():require(sha((out/n).read_bytes())==d,'receipt differs: '+n)
    print('Verified',len(inv),'sealed files:',receipt['blind_manifest_sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--originals',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();restore(args.originals,args.out)

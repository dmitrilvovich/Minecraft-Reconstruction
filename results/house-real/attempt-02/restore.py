"""Restore the sealed evidence using the operator's unchanged ten-PNG ZIP.

Usage: python3 restore.py --originals mcr-house-originals.zip --out NEW_DIR
Place this file beside evidence.zip and pre-audit-seal.json.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ARCHIVE = '7a9b36ed029c4909158f277ee46c16277ab1ad1abffab4c9520bc0de8f3461b2'
SEALS = {'blind':('blind-seal.json','d284fc2963a1dacfe5aead2f8fd34963e8c285402ee27819223483624f16168d'),
         'blind-diagnostics':('diagnostics-seal.json','4dff00f0c34c2bb78c915fe405151e7f7b09ad1334e40c0856f4bcb3e98fb3bd')}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(ok, why):
    if not ok:
        raise ValueError(why)


def restore(originals, out):
    check(digest(originals.read_bytes())==ARCHIVE, 'wrong original ZIP')
    receipt=json.loads((HERE/'pre-audit-seal.json').read_bytes())
    check(receipt['archive_sha256']==ARCHIVE,'wrong pre-audit receipt')
    out.mkdir(parents=True, exist_ok=False)
    with ZipFile(HERE/'evidence.zip') as z:
        names=z.namelist()
        check(len(names)==len(set(names)) and z.testzip() is None,'corrupt public ZIP')
        hashes={path:sha for sha,path in (x.split('  ',1) for x in z.read('SHA256SUMS').decode().splitlines())}
        check(set(hashes)==set(names)-{'SHA256SUMS'},'archive inventory mismatch')
        for name in names:
            pp=PurePosixPath(name)
            check(not pp.is_absolute() and '..' not in pp.parts and pp.as_posix()==name and '\\' not in name, 'invalid member name')
            data=z.read(name)
            if name!='SHA256SUMS':
                check(digest(data)==hashes[name], 'public file digest mismatch: '+name)
            dest=out/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
    source=out/'blind/originals'
    source.mkdir()
    entries=json.loads((out/'blind/intake.json').read_bytes())['files']
    with ZipFile(originals) as z:
        check(sorted(z.namelist())==sorted(entries) and z.testzip() is None,'wrong ten files')
        for name, item in entries.items():
            data=z.read(name)
            check(digest(data)==item['sha256'],'input digest mismatch: '+name)
            (source/name).write_bytes(data)
    for inputs in [out/'blind/input',out/'audit/fixture/input']:
        for dest, orig in [('target.png','house.png'),('empty.png','empty_house.png')]:
            (inputs/dest).write_bytes((source/orig).read_bytes())
    for tree,(file,sha) in SEALS.items():
        manifest=out/file
        expected=json.loads(manifest.read_bytes())
        check(digest(manifest.read_bytes())==sha==receipt['trees'][tree]['sha256'],'wrong seal')
        actual={v.relative_to(out/tree).as_posix():digest(v.read_bytes()) for v in (out/tree).rglob('*') if v.is_file()}
        check(actual==expected==receipt['trees'][tree]['members'],'sealed bytes changed: '+tree)
        print('Verified',tree,sha)


if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--originals',type=Path,required=True)
    a.add_argument('--out',type=Path,required=True)
    v=a.parse_args()
    restore(v.originals,v.out)

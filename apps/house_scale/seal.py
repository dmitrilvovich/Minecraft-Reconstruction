"""Seal a named output tree without rewriting it. A seal file lives outside that tree."""
import argparse,hashlib,json
from pathlib import Path
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def inventory(root):return {p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
def write(root,path):
    if path.resolve().is_relative_to(root.resolve()):raise ValueError('seal outside sealed tree')
    with path.open('x') as f:json.dump(inventory(root),f,indent=2);f.write('\n')
    return sha(path)
def verify(root,path,digest):
    if sha(path)!=digest or json.loads(path.read_text())!=inventory(root):raise ValueError('seal identity or contents changed')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('root',type=Path);a.add_argument('manifest',type=Path);a.add_argument('--verify',metavar='SHA256');v=a.parse_args()
    if v.verify:verify(v.root,v.manifest,v.verify);print('verified',v.verify)
    else:print(write(v.root,v.manifest))

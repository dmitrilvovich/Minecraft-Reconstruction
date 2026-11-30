"""Seal both samplers and all targets before read-only truth audit."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
from doorway import freeze
from project import frame,read,sha,write

def inventory(path):
    return {p.relative_to(path).as_posix():sha(p) for p in sorted(path.rglob("*"))
            if p.is_file() and p!=path/"seal.json"}

def verify(path,seal):
    if sha(path/"seal.json")!=seal or read(path/"seal.json")!=inventory(path):
        raise ValueError("sealed files or expected SHA-256 differ")
    if read(path/"run.json")["freeze"]!=freeze():raise ValueError("different code freeze")

def predict(assets,captures,out,synthetic=False,deviation=None):
    version=freeze()
    if out.resolve().is_relative_to(captures.resolve()):raise ValueError("separate input and output directories")
    out.mkdir(parents=True,exist_ok=False);src=out/"originals";src.mkdir()
    targets=["open","blocked"]+(["scramble"] if synthetic else [])
    for n in ["empty","oak",*targets,"empty_end"]:
        shutil.copyfile(captures/(n+".png"),src/(n+".png"))
    if (captures/"settings.txt").is_file():shutil.copyfile(captures/"settings.txt",src/"settings.txt")
    frame(src/"empty_end.png")  # strict decoder; the other PNGs are checked by calibration and solve
    def call(action,args):
        t=time.perf_counter()
        subprocess.run([sys.executable,str(HERE/"doorway.py"),action,"--assets",str(assets),
                       "--empty",str(src/"empty.png"),*map(str,args)],check=True,stdout=subprocess.DEVNULL)
        return time.perf_counter()-t
    fit=out/"fit.json"
    wall={"calibration":call("calibrate",["--oak",src/"oak.png","--out",fit])}
    for mode in ("nearest","footprint"):
        wall[mode]={}
        for name in targets:
            wall[mode][name]=call("solve",["--sampler",mode,"--image",src/(name+".png"),
                                           "--fit",fit,"--out",out/mode/name])
    write(out/"run.json",dict(freeze=version,targets=targets,synthetic_extra=synthetic,declared_setup_deviation=deviation,process_wall_seconds=wall))
    write(out/"seal.json",inventory(out))
    return sha(out/"seal.json")

if __name__=="__main__":
    cmd=argparse.ArgumentParser(description=__doc__)
    for n in ("assets","captures","out"):cmd.add_argument("--"+n,type=Path,required=True)
    cmd.add_argument("--synthetic-extra",action="store_true")
    cmd.add_argument("--setup-deviation",help="record any known capture departure before inference")
    a=cmd.parse_args();print(predict(a.assets,a.captures,a.out,a.synthetic_extra,a.setup_deviation))

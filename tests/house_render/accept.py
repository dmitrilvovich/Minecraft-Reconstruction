"""Drive the native executable from the original inputs. Archived layers/factors are comparisons only."""
import argparse,hashlib,json,os,subprocess,tarfile,time
from pathlib import Path
import numpy as np
if not __debug__:raise RuntimeError("run the differential checks with assertions enabled")
from PIL import Image
from layers import compare

ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def run(binary,blind,assets,out):
    assert __debug__;out.mkdir(parents=True,exist_ok=False)
    assets=assets.resolve();blind=blind.resolve();out=out.resolve();binary=binary.resolve()
    evidence=ROOT/'results';source=ROOT/'apps';lock=source/'vanilla_face/asset-lock.json';board=source/'house_scale/capture/board.json'
    protocol=source/'house_opening/protocol.json';inputs=blind/'originals'
    manifest=evidence/'house-opening-real/attempt-02/blind-seal.json';seal=read(manifest)
    assert sha(manifest)=='eafc53eef30a2b9213d7a18d97fe1cb3a9ddef0a17c42d5ae2c21e8d8796d61d'
    for n in ['empty_house','a','b']+[a+'_'+d for d in ('south','east','down','up') for a in ('empty','oak')]:
        assert sha(inputs/(n+'.png'))==seal['originals/'+n+'.png']
    assert sha(blind/'setup.json')==seal['setup.json']
    env={'PATH':'','LC_ALL':'C'} if os.name=='posix' else None
    def cmd(*args):
        start=time.perf_counter();r=subprocess.run([binary,*map(str,args)],env=env,text=True,capture_output=True)
        if r.returncode:raise RuntimeError((args,r.stderr))
        return {'external_seconds':time.perf_counter()-start,**next((json.loads(x[7:]) for x in r.stdout.splitlines() if x.startswith('timing=')),{})}
    la=evidence/'cxx23-house-factors/projected-layers.tar.xz';fa=evidence/'cxx23-house-search/prepared-factors.tar.xz'
    assert sha(la)==read(evidence/'cxx23-house-factors/validation.json')['archive_files'][la.name]['sha256']
    assert sha(fa)=='ebad6ea9d0b58d5ddc13d3ee13857b16616d657503cca3cfa29119b18456e181'
    cal=out/'calibration.json';prep=cmd('calibrate',assets,lock,inputs,cal);assert read(cal)==read(blind/'setup.json')['calibration']
    d=out/'domains';cmd('domains',board,protocol,d);labels=['all',*(a+b for a in 'ABX' for b in 'ABX')]
    report={'calibration':read(cal),'calibration_command':prep,'asset_lock_sha256':sha(lock),'input_seal_sha256':sha(manifest),'layers':{},'objectives':{},'search_timings':{}}
    cfg=read(board);x,y,w,h=cfg['working_rectangle']
    with tarfile.open(fa,'r:xz') as golden:
        for k in labels:assert (d/(k+'.domains')).read_text().split()==golden.extractfile(k+'.domains').read().decode().split()
        for p in ('three','four'):
            assert sha(blind/p/'gains.json')==seal[p+'/gains.json'] and sha(blind/p/'mask.png')==seal[p+'/mask.png']
            elig=np.array(Image.open(blind/p/'mask.png'))[y:y+h,x:x+w]!=0
            for s in ('footprint','nearest'):
                key=p+'/'+s;comp={}
                for mode,input_ in [('reference-layers',blind/p/'gains.json'),('layers',inputs)]:
                    dest=out/(p+'-'+s+'-'+mode+'.mcrl')
                    timing=cmd(mode,assets,lock,board,input_,p,s,dest)
                    comp[mode]={**compare(dest,la,p,s),'command':timing}
                report['layers'][key]=comp
                for t in 'ab':
                    runkey=key+'/'+t;dest=out/'factors'/runkey;dest.mkdir(parents=True)
                    fp=dest/'factors.txt';mp=dest/'crop.u8'
                    timing=cmd('factors',assets,lock,board,inputs,p,s,inputs/'empty_house.png',inputs/(t+'.png'),fp,mp)
                    assert fp.read_bytes()==golden.extractfile(runkey+'/factors.txt').read() and mp.read_bytes()==elig.tobytes()
                    report['objectives'][runkey]={'factor_sha256':sha(fp),'crop_mask_sha256':sha(mp),'command':timing}
                print('calibrated and frozen-gain layers, factors and masks agree:',key,flush=True)
    for key in report['objectives']:
        p,s,t=key.split('/');dest=out/'native'/key;dest.mkdir(parents=True);times={}
        for label in labels:
            cases=[(label,[])]
            if key=='four/nearest/b' and label=='XX':cases.append(('XX_n0',[0,90]))
            if key=='four/nearest/b' and label=='AA':cases.extend([('AA_n1',[1,90]),('AA_s0',[30000,0])])
            for tag,budget in cases:
                times[tag]=cmd('solve',assets,lock,board,inputs,p,s,inputs/'empty_house.png',inputs/(t+'.png'),
                       '-' if label=='all' else d/(label+'.domains'),dest/(tag+'.result.json'),dest/(tag+'.trace.json'),*budget)
        report['search_timings'][key]=times
        print('native PNG-to-search commands completed:',key,flush=True)
    (out/'equivalence.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('binary','blind','assets','out'):p.add_argument('--'+k,required=True,type=Path)
    run(**vars(p.parse_args()))

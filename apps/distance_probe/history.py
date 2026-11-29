"""Additional observations of the original sealed four-cell result; no fit, search or amendments."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from sampling import CAMERA, HERE, Projector, digest, dump, four, load, probe, probe_strip, sample, two
from baseline import new_dir, write_seal

SEAL='944af454f58fcd850cdf106e5c0acb562fdd7d218bdc8ed7f7fa493d8e967af6'

def chart(rows,path):
    w,h=972,435;im=Image.new('RGB',(w,h),'#f7f9fa');d=ImageDraw.Draw(im)
    def text(x,y,s,size=15,bold=False,color='#1b3039'):
        try:f=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
        except OSError:f=ImageFont.load_default()
        d.text((x,y),s,fill=color,font=f)
    text(18,12,'Texture sampling on the archived layered capture',23,True)
    text(18,49,'Mean absolute RGB error on the same interior pixels per face. Lower is better. No fitted sampling parameters.',15)
    labs=['A · near spruce','B · middle stone bricks','C · far oak','D · far spruce']
    series=[('nearest','#236879'),('bilinear_level0_rgb8','#bc6b3a'),('one_pixel_box_level0_rgb8','#7355a0')]
    mx=max(r['fixed_probes_common_interior'][n]['mae'] for r in rows.values() for n,_ in series)
    for i,(k,r) in enumerate(rows.items()):
        y=92+70*i;text(18,y+7,labs[i],15,True);text(244,y+7,str(r['comparison_pixels'])+' px',14)
        for j,(n,color) in enumerate(series):
            val=r['fixed_probes_common_interior'][n]['mae'];width=int(480*val/max(mx,1));y0=y+15*j
            if width:d.rectangle([340,y0,340+width,y0+8],fill=color)
            text(347+width,y0-6,f'{val:.2f}',14)
    for x,col,label in [(18,'#236879','Frozen nearest texel'),(292,'#bc6b3a','Level-0 bilinear'),(546,'#7355a0','One screen pixel’s footprint')]:
        d.rectangle([x,387,x+15,401],fill=col);text(x+23,383,label)
    im.save(path)

def history(assets,old,out,private_image=None):
    receipt=old/'PRE-AUDIT.sha256'
    if digest(receipt)!=SEAL:raise ValueError('not the original sealed four-cell experiment')
    verified={n:h for h,n in (l.split('  ',1) for l in receipt.read_text().splitlines())}
    def file(n):
        p=old/n
        if digest(p)!=verified[n]:raise ValueError('changed input: '+n)
        return p
    def pic(n):
        return np.asarray(Image.open(file('frozen/layered/'+n+'.png')).convert('RGB'))
    r=load(file('frozen/layered/result.json'));fit=load(file('frozen/fit.json'))
    p=Projector(assets,CAMERA);g=fit['gain'];obs=pic('observed');pred=pic('prediction');own=pic('ownership')
    if digest(CAMERA)!=fit['camera_sha256'] or digest(two.LOCK)!=fit['asset_lock_sha256']:raise ValueError('baseline profile or asset mismatch')
    rows={};strips=[]
    for c,name in enumerate(r['witness']['states']):
        s=sample(p,c,name,g);m=np.all(own==four.COLORS[c+1],axis=-1)
        if not np.all(s['mask'][m]) or not np.array_equal(pred[m],s['rgb'][m]):raise ValueError('sealed baseline RGB not reproduced')
        q,common,variants=probe(s,obs,m,planes=True);k='ABCD'[c]
        assert q['baseline_all_face']['mae']==r['witness_coverage'][k]['mae']
        rows[k]=dict(witness_state=name,**q)
        if private_image is not None:strips.append(probe_strip(obs,common,variants))
    new_dir(out);dump(out/'archive-probes.json',dict(origin='Exploratory post-audit analysis of the earlier layered board; not new isolated captures.',
        original_pre_audit_sha256=SEAL,probe_source_sha256=digest(HERE/'sampling.py'),original_assessments={'layered':'PARTIAL','hidden':'PASS'},cells=rows))
    chart(rows,out/'archive-sampling.png');write_seal(out)
    if private_image is not None:
        if private_image.exists():raise FileExistsError(private_image)
        sheet=Image.new('RGB',(915,610),'#1c2a37');d=ImageDraw.Draw(sheet)
        d.text((9,8),'Archived Java 26.3 layered capture | fixed sampling hypotheses | previously scored baseline remains unchanged',fill='white')
        for i,(lab,strip) in enumerate(zip(['A: near spruce, 3 blocks','B: middle stone bricks, 7 blocks','C: far oak, 13 blocks','D: far spruce, 13 blocks'],strips)):
            top=35+139*i;d.text((10,top),lab,fill='#efc57c');sheet.paste(strip,(6,top+19))
        d.text((10,594),'Slate = outside common comparison area. Rows magnified separately; raw pixels are never smoothed for display.',fill='white')
        sheet.save(private_image)

if __name__=='__main__':
    q=argparse.ArgumentParser(description=__doc__)
    for name in ('assets','archive','out'):q.add_argument('--'+name,required=True,type=Path)
    q.add_argument('--private-image',type=Path,help='optional pixel crops from the supplied archive, outside public evidence')
    a=q.parse_args();history(a.assets,a.archive,a.out,a.private_image)

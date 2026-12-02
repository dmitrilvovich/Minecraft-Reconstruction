"""Make a presentation figure from the sealed rasters and the audited marginal sets."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
def figure(run,out):
    blind=run/'blind';audit=json.loads((run/'audit/audit.json').read_bytes())
    colors={'ink':'#192e3a','muted':'#425765','line':'#c9d4da','exact':'#11816e','some':'#e5a636','free':'#b9c5ce'}
    page=Image.new('RGB',(1192,811),'#f6f8f9');d=ImageDraw.Draw(page)
    def t(x,y,s,size=15,bold=False,muted=False):
        f=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
        d.text((x,y),s,font=f,fill=colors['muted' if muted else 'ink'])
    def read(p):return np.array(Image.open(p).convert('RGB'))
    def tile(arr,x,y):
        im=Image.fromarray(arr).crop((250,176,390,316)).resize((224,224),Image.Resampling.NEAREST);page.paste(im,(x,y))
    t(24,16,'What the real house photograph identifies',30,True)
    t(25,59,'Attempt 02  /  four directions, footprint sampler  /  crops enlarged with nearest pixels for display',16,muted=True)
    src=blind/'originals';a,b=[read(src/(k+'.png')) for k in 'ab'];p=blind/'four/footprint/a';q=read(p/'prediction.png')
    plate=read(src/'empty_house.png');m=(np.array(Image.open(blind/'three/mask.png'))>0);n=(np.array(Image.open(blind/'four/mask.png'))>0)
    delta=(a!=b).any(2);assert not (delta&m).any() and (delta&n).sum()==490
    hl=(a*.42).astype('uint8');hl[delta]=(255,113,51)
    e=np.array(Image.open(p/'max-channel-error.png')).astype('int16');assert np.array_equal(e,abs(q.astype('int16')-a).max(2))
    # Pale background and a single sequential scale for foreground RGB8 channel error.
    fg=(a!=plate).any(2);r=np.clip(e/20,0,1);v=np.array([249,232,196])*(1-r[...,None])+np.array([158,37,40])*r[...,None]
    err=np.uint8(np.where(fg[...,None],v,np.array([225,232,236])))
    panels=[('Open photograph',a,'Operator F2'),('Filled photograph',b,'Operator F2'),('Open reconstruction',q,'Sealed optimal witness'),('Entrance evidence',hl,'490 changed pixels in orange'),('Appearance error',err,'Pale: 0; dark red: ≥20 RGB8')]
    xs=[23,253,483,713,943]
    for x,(label,im,cap) in zip(xs,panels):
        t(x,106,label,17,True);tile(im,x,135);t(x,372,cap,13,muted=True)
    d.line((24,410,1167,410),fill=colors['line'],width=2)
    t(24,427,'Fixed and ambiguous cells in the complete optimal sets',23,True)
    t(24,466,'Each grid is a 5 × 5 layer. X increases rightward; Z increases downward. A single color represents all optimal scenes at a cell.',14)
    for x,key,word in [(24,'exact','1 state (correct)'),(210,'some','2–12 possible states'),(430,'free','All 13 possible states')]:
        d.rectangle((x,503,x+13,516),fill=colors[key]);t(x+21,499,word,14)
    for col,(profile,target) in enumerate([('three','a'),('three','b'),('four','a'),('four','b')]):
        x=25+col*294;row=audit['results'][profile+'/footprint/'+target]['structure']
        t(x,549,profile.title()+' directions · '+('open' if target=='a' else 'filled'),17,True)
        for j in range(6):
            xx=x+(j%3)*82;yy=582+(j//3)*86;t(xx,yy,'Y '+str(80+j),13,muted=True)
            for cell in row['cells']:
                xx0,y,z=cell['xyz']
                if y!=80+j:continue
                h=xx+(xx0+2)*10;v0=yy+18+(z+2)*10
                d.rectangle((h,v0,h+8,v0+8),fill=colors['exact' if cell['states']==1 else 'free' if cell['states']==13 else 'some'])
        t(x,757,str(row['fixed'])+' fixed · '+str(row['partial'])+' partial · '+str(row['unrestricted'])+' free',14,True)
    page.save(out)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--run',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();figure(a.run,a.out)

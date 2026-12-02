"""Display only measured genuine pixels, masks and sealed absolute-error maps."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont


def make(run,out):
    def rgb(p):return np.array(Image.open(p).convert('RGB'))
    def idx(p):return np.array(Image.open(p))
    old=idx(run/'audit/retained.png')!=0;added=idx(run/'audit/added.png')!=0
    yy,xx=np.nonzero(added);width=int(max(np.ptp(yy),np.ptp(xx)))+15
    cx,cy=(int(xx.min()+xx.max())//2,int(yy.min()+yy.max())//2)
    box=(cx-width//2,cy-width//2,cx-width//2+width,cy-width//2+width)
    paper='#f7f6f0';ink='#162c33';muted='#465e61'
    can=Image.new('RGB',(1142,623),paper);draw=ImageDraw.Draw(can)
    def text(x,y,s,size=15,bold=False,color=ink):
        draw.text((x,y),s,fill=color,font=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size))
    text(18,12,'The same entrance in Minecraft, open and filled',27,True)
    text(18,51,'Same 640 × 480 pose and crop. Only the last two panels show the measured color error.',16,color=muted)
    heads=['Original F2','Three-direction mask','New first-hit faces','Footprint error','Nearest error']
    for j,h in enumerate(heads):text(24+224*j,88,h,17,True)
    levels=np.array([1,2,4,8,16])
    palette=np.array([[28,48,59],[64,104,119],[77,155,151],[193,195,105],[233,151,77],[190,76,60]],'uint8')
    fcolors=np.array([[220,229,225],[74,132,205],[0,0,0],[212,128,66],[0,0,0],[96,180,117],[0,0,0]],'uint8')
    y,x=np.indices(old.shape);hatch=np.where(((x+y)//4%2)[...,None],[84,89,97],[62,66,75]);base=[40,53,61]
    for i,t in enumerate(['a','b']):
        target=rgb(run/'blind/originals'/(t+'.png'));faces=idx(run/'audit'/(t+'-face.png'))
        sel=np.where(old[...,None],target,hatch);labs=np.where(added[...,None],fcolors[faces],base)
        pics=[target,sel,labs]
        for sampler in ('footprint','nearest'):
            er=idx(run/'blind/four'/sampler/t/'max-channel-error.png')
            pics.append(np.where(added[...,None],palette[np.searchsorted(levels,er,side='right')],base))
        top=121+i*201
        for j,im in enumerate(pics):
            tile=Image.fromarray(np.asarray(im,dtype='uint8')).crop(box).resize((180,180),Image.Resampling.NEAREST)
            can.paste(tile,(24+j*224,top))
        text(207,top+2,t.upper(),15,True)
    text(24,521,'A = open; B = filled. Hatching = excluded by the three-direction mask.',15)
    text(24,548,'New faces: green = up, blue = south, orange = east, pale = background. Dark gray = previously scored.',15)
    text(24,581,'Max absolute RGB8 channel error (added pixels):',14)
    for j,label in enumerate(['0','1','2–3','4–7','8–15','16+']):
        px=395+110*j;draw.rectangle([px,583,px+18,600],fill=tuple(map(int,palette[j])))
        text(px+26,579,label,14)
    can.save(out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    a=p.parse_args();make(a.run,a.out)

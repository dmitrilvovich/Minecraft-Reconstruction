"""Make the zoomed comparison from the original target and pre-audit outputs."""
from pathlib import Path
import argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BG='#f5f4ed'; INK='#152d31'; DIM='#43575b'
PALETTE=np.array([(10,33,43),(33,71,85),(60,115,129),(87,161,150),
                  (164,197,137),(236,208,115),(235,151,75),(191,66,44)],dtype='uint8')
LEVELS=[0,1,2,3,4,6,8,12]


def draw(run, dst):
    def pic(path):
        return Image.open(path).convert('RGB')
    def crop(im):
        return im.crop((252,184,380,312)).resize((256,256),Image.Resampling.NEAREST)
    b=run/'blind'
    mask=np.asarray(Image.open(b/'footprint/mask.png'))!=0
    assert np.array_equal(mask,np.asarray(Image.open(b/'nearest/mask.png'))!=0)
    yy,xx=np.indices(mask.shape)
    hatch=np.where(((xx+yy)//3%2)[...,None],np.array([93,88,98]),np.array([61,59,70]))
    panels=[pic(b/'input/target.png'),pic(b/'footprint/witness.png')]
    for m in ('footprint','nearest'):
        err=np.asarray(Image.open(run/'blind-diagnostics'/(m+'-max-abs-RGB.png')))
        color=PALETTE[np.searchsorted(LEVELS,err,side='right')-1]
        panels.append(Image.fromarray(np.where(mask[...,None],color,hatch).astype('uint8')))
    canvas=Image.new('RGB',(1124,474),BG);d=ImageDraw.Draw(canvas)
    def label(x,y,s,size,bold=False,color=INK):
        f=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
        d.text((x,y),s,font=f,fill=color)
    label(24,16,'The real house: where the score sees color',27,True)
    label(24,55,'Same 128 × 128 crop at 2×. Hatching marks pixels excluded for every candidate scene.',16,color=DIM)
    for i,(im,title) in enumerate(zip(panels,['Original F2 target','Scored footprint witness','Footprint error','Nearest error'])):
        x=24+i*275
        label(x,102,title,18,True)
        canvas.paste(crop(im),(x,135))
    label(24,411,'Maximum absolute channel error (RGB8):',15)
    for k,(color,v) in enumerate(zip(PALETTE,LEVELS)):
        x=368+75*k
        d.rectangle((x,411,x+20,431),fill=tuple(map(int,color)))
        label(x+27,410,str(v)+('+' if k==7 else ''),14)
    label(24,444,'The acceptance test uses the mean absolute RGB error within each nonempty cell-face region.',14,color=DIM)
    canvas.save(dst)


if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--run',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    v=a.parse_args();draw(v.run,v.out)

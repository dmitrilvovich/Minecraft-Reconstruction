"""Make a measured, nearest-enlarged diagnostic figure from the blind seal and audit."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont

def make(blind,audit,out):
    def pic(p):return np.array(Image.open(p))
    images=[pic(blind/'originals'/(t+'.png'))[:,:,:3] for t in ('a','b')]
    rep=[pic(audit/(t+'-face.png')) for t in ('a','b')]
    add=pic(audit/'added.png')!=0;old=pic(audit/'retained.png')!=0
    diff=pic(audit/'changes.png')!=0
    y,x=np.indices(old.shape);stripes=np.where(((x+y)//3%2)[...,None],[73,78,85],[95,100,104])
    occupied=(rep[0]>0)|(rep[1]>0);ys,xs=np.where(occupied|add)
    cx=(xs.min()+xs.max()+1)//2;cy=(ys.min()+ys.max()+1)//2
    length=int(max(np.ptp(xs),np.ptp(ys)))+15
    box=(int(cx-length//2),int(cy-length//2),int(cx-length//2+length),int(cy-length//2+length))
    paper='#f8f7f2';ink='#182e31';muted='#475d62'
    canvas=Image.new('RGB',(1188,550),paper);d=ImageDraw.Draw(canvas)
    def txt(x,y,s,sz=15,bold=False,fill=ink):
        font=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',sz)
        d.text((x,y),s,fill=fill,font=font)
    txt(20,12,'Where a top-face calibration adds entrance evidence',26,True)
    txt(20,50,'Synthetic footage  /  same camera and crop in every panel  /  colors below are diagnostic labels',15,fill=muted)
    panels=['Synthetic target','Three-face evidence','Added first hits','Footprint error','Nearest error']
    for j,k in enumerate(panels):txt(18+233*j,85,k,17,True)
    palette=np.array([[211,221,219],[77,130,191],[0,0,0],[215,133,73],[0,0,0],[89,164,115],[122,91,166]],'uint8')
    errors=np.array([[34,52,62],[58,95,106],[87,157,153],[172,191,124],[239,177,85],[207,96,65]],'uint8')
    for i,k in enumerate(('a','b')):
        old_im=np.where(old[...,None],images[i],stripes)
        hits=np.where(add[...,None],palette[rep[i]],np.array([47,57,62]))
        errs=[]
        for m in ('footprint','nearest'):
            er=pic(blind/'four'/m/k/'max-channel-error.png')
            errs.append(np.where(add[...,None],errors[np.searchsorted([1,2,4,8,16],er,side='right')],np.array([47,57,62])))
        for j,im in enumerate([images[i],old_im,hits,*errs]):
            tile=Image.fromarray(im.astype('uint8')).crop(box).resize((174,174),Image.Resampling.NEAREST)
            x0=20+233*j;y0=115+i*191;canvas.paste(tile,(x0,y0))
        txt(200,115+i*191,k.upper(),18,True)
    txt(20,500,'A open   B filled    |    First hits: green = up, blue = south, orange = east, pale = background.',14)
    txt(20,523,'Error panels: maximum RGB8 channel error on added centers; bins 0 / 1 / 2–3 / 4–7 / 8–15 / 16+. Dark gray = retained.',14)
    canvas.save(out)
    # In the entrance map color encodes the nature of a change, not its score.
    color=np.full((*old.shape,3),[43,56,61],dtype='uint8')
    color[add]=[208,218,216];color[diff&(rep[0]==0)]=[76,139,177];color[diff&(rep[0]>0)]=[207,117,71]
    Image.fromarray(color).crop(box).resize((320,320),Image.Resampling.NEAREST).save(out.with_name('entrance-changes.png'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('blind','audit','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();make(a.blind,a.audit,a.out)

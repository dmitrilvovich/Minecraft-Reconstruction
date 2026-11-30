"""Build the report plates from actual diagnostic arrays and immutable synthetic PNGs."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from pathlib import Path
from faces_run import PALETTE
def font(sz,bold=False):
    try:return ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',sz)
    except OSError:return ImageFont.load_default()
def figures(d):
    crop=(192,112,448,368);bg='#F4F6F4';ink='#19323C';green='#23685F'
    def sheet(w,h,title,sub):
        im=Image.new('RGB',(w,h),bg);pen=ImageDraw.Draw(im)
        pen.text((24,15),title,font=font(23,True),fill=ink);pen.text((25,51),sub,font=font(14),fill=ink)
        return im,pen
    im,pen=sheet(1082,808,'What do the additional faces explain?',
        'Independent synthetic images. Every column uses the same camera crop; striped pixels were withheld before inference.')
    titles=['Synthetic target','Nearest error x6','Footprint prediction','First-hit face','Footprint error x6']
    for j,t in enumerate(titles):pen.text((24+j*211,83),t,font=font(14,True),fill=green)
    pairs=[('Oblique / held-out mixed overhang',d/'sealed-1/overhang/nearest',d/'sealed-1/overhang/footprint'),
           ('Opposite view / rotated stone',d/'extended/reverse-rotated-stone-nearest',d/'extended/reverse-rotated-stone-footprint'),
           ('Doorway / open rear cell',d/'extended/doorway-open-nearest',d/'extended/doorway-open-footprint')]
    for i,(name,n,f) in enumerate(pairs):
        top=109+218*i;pen.text((25,top),name,font=font(13,True),fill=ink)
        for j,(path,file) in enumerate([(f,'observed'),(n,'residual-x6'),(f,'predicted'),(f,'face'),(f,'residual-x6')]):
            rect=crop if i==2 else (244,164,396,316)
            rgb=Image.open(path/(file+'.png')).convert('RGB').crop(rect).resize((187,187),Image.Resampling.NEAREST)
            im.paste(rgb,(24+j*211,top+22))
    for j,n in enumerate(['background','south','north','east','west','up','down']):
        x=24+j*146;pen.rectangle((x,773,x+17,788),fill=tuple(PALETTE[j]));pen.text((x+23,773),n,font=font(13),fill=ink)
    im.save(d/'face-comparison.png')
    im,pen=sheet(1100,408,'Which pixels did the doorway gain?',
        'Fixed camera and all 13 states in every cell. Pixels are classified before the target is read.')
    base=d/'extended/doorway-open-footprint';old=np.array(Image.open(d/'old-mask.png'))!=0;new=np.array(Image.open(d/'extended-mask.png'))!=0
    source=np.array(Image.open(base/'observed.png'));fac=np.array(Image.open(base/'face.png'))
    delta=new&~old
    def masked(ok):return np.where(ok[...,None],source,[212,62,94]).astype('uint8')
    img=[source,masked(old),masked(new),np.where(delta[...,None],fac,[229,233,230]).astype('uint8')]
    for j,t in enumerate(['Original synthetic','Old mask','Extended mask','First hit on added pixels']):
        x=23+j*269;pen.text((x,88),t,font=font(15,True),fill=green)
        im.paste(Image.fromarray(img[j]).crop(crop),(x,116))
    pen.text((24,383),'Red = withheld. Last panel: color follows the face legend; dark blue = measured plate and light gray = no added pixel.',font=font(14),fill=ink)
    im.save(d/'coverage-comparison.png')

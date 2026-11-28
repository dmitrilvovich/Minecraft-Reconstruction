"""Independent front-on raster fixture; no engine projections or scene inference."""
import argparse, io, json, zipfile
from pathlib import Path
from PIL import Image
import numpy as np

def make(assets,out):
    out.mkdir(parents=True,exist_ok=True)
    sky=Image.new('RGB',(640,480),(153,190,224))
    sky.save(out/'empty.png')
    def draw(tex,part,variant=False):
        key='assets/minecraft/textures/block/'+tex+'.png'
        if assets.is_dir(): data=(assets/key).read_bytes()
        else:
            with zipfile.ZipFile(assets) as jar: data=jar.read(key)
        pic=Image.open(io.BytesIO(data)).convert('RGB')
        if variant: pic=pic.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        a,b={'cube':(0,16),'top':(0,8),'bottom':(8,16)}[part]
        # fx=240, front plane distance=3, hence exactly 5 pixels per texel.
        pic=pic.crop((0,a,16,b)).resize((80,5*(b-a)),Image.Resampling.NEAREST)
        raw=np.asarray(pic)*[0.80,0.76,0.84]
        if tex!='oak_planks':
            yy,xx=np.indices(raw.shape[:2]);raw+=(((xx+3*yy)%5)-2)[:,:,None]
        arr=Image.fromarray(np.rint(raw).clip(0,255).astype('uint8'))
        im=sky.copy();im.paste(arr,(280,200+a*5));return im
    draw('oak_planks','cube').save(out/'calibration.png')
    draw('spruce_planks','top').save(out/'input.png')
    draw('stone','cube',True).save(out/'mirrored.png')
    draw('stone_bricks','bottom').save(out/'bottom.png')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('assets',type=Path);p.add_argument('out',type=Path)
    args=p.parse_args();make(args.assets,args.out)

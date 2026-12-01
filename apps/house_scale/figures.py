"""Post-audit visuals only. Six-direction previews illustrate completions; scoring uses three directions."""
from pathlib import Path
import argparse,json,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/'faces'))
from screen_oracle import Painter
read=lambda p:json.loads(p.read_bytes())
INK='#182E31';MUT='#485C60';BG='#F5F6F0';LINE='#BECBC4'
def font(n,b=False):return ImageFont.truetype('DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def lab(d,xy,t,sz=16,b=False,color=INK):d.text(xy,t,font=font(sz,b),fill=color)
def make(assets,release,out):
    out.mkdir(exist_ok=True,parents=True);fi=release/'fixtures/house';run=release/'blind/house/footprint'
    cfg=read(fi/'input/board.json');tr=read(fi/'truth.json');r=read(run/'result.json')
    bg=np.array(Image.open(fi/'input/empty.png'));obs=np.array(Image.open(fi/'input/target.png'));mask=np.array(Image.open(run/'mask.png'))>0
    blocked=tr['states'].copy()
    for cell in ([0,81,2],[0,82,2]):blocked[cfg['cells'].index(cell)]=10
    assert any(all(m>>s&1 for m,s in zip(b,blocked)) for b in r['boxes'])
    worlds=[tr['states'],r['witness'],blocked];pics=[bg.copy() for _ in worlds];crop=np.s_[112:368,192:448];dep=[np.full((256,256),np.inf) for _ in worlds]
    for k in range(0,150,5):
        pp=Painter(assets,dict(cfg,cells=cfg['cells'][k:k+5])).layers(tr['synthetic_generator_light'],'footprint')
        for j,w in enumerate(worlds):
            v=r['variants'][k:k+5] if j==1 else [0]*5
            img,_,_,z,_=pp.draw(w[k:k+5],bg[crop],variants=v);m=z<dep[j];pics[j][crop][m]=img[m];dep[j][m]=z[m]
    assert np.array_equal(pics[0],obs)
    dif=[np.any(p!=obs,axis=2) for p in pics];assert all(not m[mask].any() for m in dif)
    stats={'different_from_target_all_pixels':[int(z.sum()) for z in dif],'different_from_target_scored_pixels':[int(z[mask].sum()) for z in dif],
           'order':['generating','representative','generating with both entrance cells replaced by stone bricks']}
    (out/'counterexample.json').write_text(json.dumps(stats,indent=2)+'\n')
    im=Image.new('RGB',(1140,543),BG);d=ImageDraw.Draw(im)
    lab(d,(28,17),'One scored image, different complete houses',30,True)
    lab(d,(29,62),'All three assignments match every eligible pixel. Full-color previews include synthetic-only roof lighting.',17)
    for j,(title,p,delta) in enumerate(zip(('Generating house','One certified optimum','Both entrance cells filled'),pics,dif)):
        x=28+j*370;lab(d,(x,114),title,20,True);q=Image.fromarray(p).crop((239,171,399,319)).resize((320,296),Image.Resampling.NEAREST)
        im.paste(q,(x,153));lab(d,(x,463),'Scored differences: 0',16,True)
        lab(d,(x,491),f'Unscored differences: {int(delta.sum()):,} px',16)
    im.save(out/'house-comparison.png')
    pal={1:'#276D67',2:'#88BEB1',5:'#EAC782',13:'#DFE2DE'}
    im=Image.new('RGB',(1060,738),BG);d=ImageDraw.Draw(im);lab(d,(28,15),'What the image fixes in each layer',29,True)
    lab(d,(29,57),'Color = number of legal states in the certified set. Letters show what the generator placed.',16)
    for j,(u,cap) in enumerate([(1,'1 · unique'),(2,'2 states'),(5,'5 states'),(13,'13 · any state')]):
        x=30+j*186;d.rectangle((x,96,x+20,116),fill=pal[u]);lab(d,(x+28,96),cap,15)
    for i in range(6):
        x0=29+(i%3)*347;y0=148+(i//3)*258;y=80+i
        lab(d,(x0,y0),f'y = {y}  ·  '+('floor' if i==0 else 'wall' if i<4 else 'roof'),17,True)
        for iz,z in enumerate(range(-2,3)):
            for ix,x in enumerate(range(-2,3)):
                c=cfg['cells'].index([x,y,z]);k=r['supported_masks'][c].bit_count();s=tr['states'][c];xx=x0+ix*43;yy=y0+32+iz*37
                d.rectangle((xx,yy,xx+40,yy+34),fill=pal[k]);txt={0:'·',1:'O',4:'S',5:'½',10:'B'}[s]
                d.text((xx+20,yy+17),txt,anchor='mm',font=font(16,k==1),fill='white' if k==1 else INK)
    lab(d,(30,673),'Columns: x = −2 to +2. Rows: z = −2 to +2 (front at bottom).',15)
    lab(d,(30,706),'B = stone bricks   O = oak planks   S = spruce planks   ½ = bottom spruce slab   · = air',15)
    im.save(out/'cell-support.png')
    # Actual evidence, with unavailable rays hatched, independent of the observed target.
    rgb=obs.copy();y,x=np.indices(mask.shape);rgb[~mask]=np.where(((x+y)//4%2)[~mask,None],92,123)
    Image.fromarray(rgb).save(out/'house-score-mask.png')
    return stats
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for k in ('assets','release','out'):a.add_argument('--'+k,required=True,type=Path)
    v=a.parse_args();print(make(v.assets,v.release,v.out))

"""Optional known two-block exposure at the same pose; never supplies input to a house search."""
from PIL import Image
import numpy as np
from trial import CELLS

def world():
    w=[0]*len(CELLS)
    for pos,s in [([1,84,2],4),([2,84,2],5)]:w[CELLS.index(pos)]=s
    return w

def predict_control(geo,bg,eligible,dest):
    dest.mkdir()
    rgb,own,fac=geo.draw(world(),[0]*len(CELLS),bg)
    Image.fromarray(np.where(eligible[:,:,None],rgb,0).astype('uint8')).save(dest/'prediction.png')
    for name,data in [('owner',own),('face',fac)]:
        a=np.zeros(eligible.shape,'uint8');a[geo.crop]=data+1
        Image.fromarray(np.where(eligible,a,255).astype('uint8')).save(dest/(name+'.png'))

"""Resolve the locked Java models into world-face texture recipes; no asset RGB constants."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'doorway'))
import doorway as legacy
from project import four
ORDER=('south','north','east','west','up','down')
NORMAL=np.array([(0,0,1),(0,0,-1),(1,0,0),(-1,0,0),(0,1,0),(0,-1,0)])
# From the outside: horizontal image-U, descending image-V. Opposite normals
# do not generally share a texture basis. E.g. up V=+Z and down V=-Z.
U=np.array([(1,0,0),(-1,0,0),(0,0,-1),(0,0,1),(1,0,0),(1,0,0)])
V=np.array([(0,-1,0)]*4+[(0,0,1),(0,0,-1)])
def frame(face,lo,hi):
    n=NORMAL[face];u,v=U[face],V[face]
    a=np.array([0.,lo,0.]);b=np.array([1.,hi,1.])
    origin=np.where((n>0)|(u<0)|(v<0),b,a)
    return origin,u*(b-a),v*(b-a)

def texpoint(face,rotation_y,spec,slots,lo,hi,assets):
    # Map three normalized points on this WORLD face back into the element.
    o,us,vs=frame(face,lo,hi);points=np.array([o,o+us,o+vs])
    localnormal=NORMAL[face].copy()
    if rotation_y==180:
        points[:,[0,2]]=1-points[:,[0,2]];localnormal[[0,2]]*=-1
    local=int(np.nonzero((NORMAL==localnormal).all(1))[0][0])
    descriptor=spec['faces'][ORDER[local]]
    if set(descriptor)-{'texture','uv','rotation','cullface'}:raise ValueError('unsupported face property')
    o,ua,va=frame(local,lo,hi)
    st=np.column_stack(((points-o)@ua/(ua@ua),(points-o)@va/(va@va)))
    # All pinned face rotations are 0; y=180 is present. Fail closed on
    # arbitrary untested pack face rotations rather than claiming custom-pack support.
    if descriptor.get('rotation',0)!=0:raise ValueError('unlocked UV rotation')
    rect=descriptor.get('uv',[0,16*(1-hi),16,16*(1-lo)] if local<4 else [0,0,16,16])
    a,b,c,d=rect
    uv=np.array([a,b])+st*np.array([c-a,d-b])
    if min(rect)<0 or max(rect)>16 or a==c or b==d:raise ValueError('unsupported UV rectangle')
    affine=np.eye(3);affine[:2]=np.column_stack((uv[1]-uv[0],uv[2]-uv[0],uv[0]))
    tex=descriptor['texture']
    while tex.startswith('#'):tex=slots[tex[1:]]
    return affine,(min(a,c),min(b,d),max(a,c),max(b,d)),np.ascontiguousarray(assets.get('textures',tex))

def catalog(path):
    assets=four.FACE.Assets(path);names=['air'];states=[[]]
    for cube,slab in four.FACE.FAMILIES:
        for block,part in ((cube,''),(slab,'bottom'),(slab,'top')):
            val=assets.get('blockstates',block)['variants']['type='+part if part else '']
            rs=[]
            for var in val if isinstance(val,list) else [val]:
                el,slots=assets.model(var['model']);e,=el
                if (set(e)-{'from','to','faces'} or var.get('x',0) or var.get('uvlock',False)
                    or var.get('y',0) not in (0,180) or set(e['faces'])!=set(ORDER)):
                    raise ValueError('unsupported rotation, shading override or shape')
                x,y,z=e['from'];X,Y,Z=e['to']
                if (x,z,X,Z)!=(0,0,16,16) or (y,Y) not in ((0,16),(0,8),(8,16)):raise ValueError('not a locked box')
                rs.append(((y/16,Y/16),[texpoint(f,var.get('y',0),e,slots,y/16,Y/16,assets) for f in range(6)]))
            names.append(block+('[type='+part+',waterlogged=false]' if part else ''));states.append(rs)
    return names,states

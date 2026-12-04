"""Two new synthetic observations, painted independently; enumerate all 169 worlds per case."""
import argparse
import gzip
import hashlib
import io
import itertools
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'apps/faces'))
from screen_oracle import Painter, NAMES, OFF, cost
sys.path.insert(0, str(ROOT / 'apps/house_export'))
from export import template as reference_nbt

def load(path):
    return json.loads(path.read_bytes())

def png(arr):
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format='PNG')
    return buf.getvalue()

def factor_score(path):
    lines = iter(path.read_text().splitlines())
    magic, n, count, fixed = next(lines).split()
    assert magic == 'MCRF1' and int(n) == 2
    groups = []
    for _ in range(int(count)):
        bg, edges = map(int, next(lines).split())
        groups.append((bg, [list(map(int, next(lines).split())) for _ in range(edges)]))
    assert next(lines, None) is None
    def score(world):
        total = int(fixed)
        sums = [np.zeros(OFF[s+1]-OFF[s], dtype='int64') for s in world]
        for bg, edges in groups:
            for owner, hit, *v in edges:
                s = world[owner]
                if hit & (1 << s):
                    sums[owner] += v[OFF[s]:OFF[s+1]]
                    break
            else:
                total += bg
        return total + sum(int(v.min()) for v in sums)
    return score

def run_case(cli, assets, out, name, config, cells, truth, variant):
    out.mkdir()
    config['asset_lock'] = str((ROOT/'apps/vanilla_face/asset-lock.json').resolve())
    board, roles, method = config['board'], config['capture'], config['sampler']
    w,h = board['viewport']
    # Reuse the untouched independent forward texel-polygon painter. Center-crop its
    # canvas without resampling: same focal length and integer principal-point shift.
    focal = h / (2*np.tan(np.deg2rad(board['vertical_fov']/2)))
    oracle = Painter(assets, dict(board, cells=cells, working_rectangle=[192,112,256,256],
                      vertical_fov=np.rad2deg(2*np.arctan(240/focal))))
    ox,oy = (256-w)//2,(256-h)//2
    win = np.s_[oy:oy+h,ox:ox+w]
    yy,xx = np.indices((256,256))
    bg = np.stack((33+xx%9,22+yy%13,58+(xx+yy)%7),axis=-1).astype('uint8')
    injected = dict(south=[.81,.79,.83], up=[.96,1.01,.98], east=[.67,.65,.63])
    files = {roles['background']:png(bg[win])}
    fitted = {}
    for face,role in roles['controls'].items():
        empty = np.full((480,640,3), 17, 'uint8')
        tile = oracle.tiles['oak_planks'].repeat(5,0).repeat(5,1)
        oak = empty.copy(); oak[200:280,280:360] = np.rint(tile*injected[face]).astype('uint8')
        files[role['empty']],files[role['oak']] = png(empty),png(oak)
        x = tile[2:-2,2:-2].astype('int64'); y = oak[202:278,282:358].astype('int64')
        fitted[face] = (x*y).sum((0,1))/(x*x).sum((0,1))
    rgb,_,_,_,_ = oracle.layers(injected,method).draw(truth,bg,variants=variant)
    obs = rgb[win].copy()
    x,y,dx,dy = board.get('working_rectangle',[0,0,w,h])
    selected = np.zeros((h,w),bool); selected[y:y+dy,x:x+dx] = True
    for x,y,dx,dy in config.get('exclude_rectangles',[]): selected[y:y+dy,x:x+dx] = False
    obs[~selected] = [212,71,217]  # excluded target differences cannot become constant background costs
    oracle.layers(fitted,method)
    mask = oracle.mask[win] & selected
    oracle.mask[:] = False; oracle.mask[win] = mask
    bare = mask.copy()
    for c in range(2): bare &= oracle.ge[c,0][0][win] < 0
    sy,sx = np.argwhere(bare)[0]; obs[sy,sx] += np.uint8([7,9,15])
    files[roles['target']] = png(obs)
    for key in ('background','target'):
        if key+'_repeat' in roles: files[roles[key+'_repeat']] = files[roles[key]]
    with ZipFile(out/'frames.zip','x',ZIP_DEFLATED) as z:
        for n,raw in files.items(): z.writestr(n,raw)
    card = out/'config.json'; card.write_text(json.dumps(config,indent=2)+'\n')
    run = out/'run'; subprocess.run([cli,'reconstruct',out/'frames.zip',assets,card,run],check=True)
    tree = run/'prediction'; d = tree/'calibrated'/method/'scene'
    assert np.array_equal(np.asarray(Image.open(tree/'calibrated/mask.png')),255*mask)
    setup=load(tree/'setup.json')
    assert setup['inputs']=={k:hashlib.sha256(v).hexdigest() for k,v in files.items()}
    for face,fit in fitted.items(): assert np.array_equal(setup['calibration']['gains'][face],fit)
    for pix in ['face','owner','max-channel-error','prediction']:
        assert Image.open(d/(pix+'.png')).size == (w,h)
    native = factor_score(d/'objective.mcrf'); expected={}
    canvas = bg.copy(); canvas[win] = obs
    for world in itertools.product(range(13), repeat=2):
        ref,*_ = oracle.draw(world,bg,observed=canvas)
        value = int(cost(ref[win][mask], obs[mask]).sum())
        assert native(world)==value, (name,world,native(world),value)
        expected[world] = value
    best = min(expected.values()); winners={s for s,v in expected.items() if v==best}
    r=load(d/'results.json')['all']; boxes=r['boxes']
    actual=[s for b in boxes for s in expected if all(m & (1<<k) for m,k in zip(b,s))]
    assert r['status']=='CERTIFIED' and r['initial_domains']==[8191,8191]
    assert r['best_cost']==r['global_lower']==best and r['initial_worlds']=='169'
    assert len(actual)==len(set(actual))==int(r['optimal_scene_count']) and set(actual)==winners and truth in winners
    ref,own,face,_,vs=oracle.draw(r['witness'],bg,observed=canvas)
    assert vs==r['variants'] and np.array_equal(np.where(mask[:,:,None],ref[win],0),Image.open(d/'prediction.png'))
    assert np.array_equal(np.where(mask,own[win],255),Image.open(d/'owner.png'))
    assert np.array_equal(np.where(mask,(face[win]+1).astype(np.uint8),255),Image.open(d/'face.png'))
    assert np.array_equal(np.where(mask,np.abs(obs.astype(int)-ref[win]).max(2),0),Image.open(d/'max-channel-error.png'))
    data=load(run/'exports/scene/scene.json')
    assert data['origin_xyz']==np.min(cells,axis=0).tolist() and data['templates']['witness']['listed']==2
    assert data['templates']['supported']['listed']==sum(len({s[i] for s in winners})==1 for i in range(2))
    # Use the independent historical NBT encoder with independently derived bounds
    # and placements. Sparse gaps must not appear as air, even in a joint witness.
    assert data['state_ledger']==NAMES
    positions = np.asarray(cells); local = positions - positions.min(0)
    with ZipFile(run/'exports/mcr-reconstruction-26.3.zip') as pack:
        for kind in ('supported','witness'):
            entries = [(pos.tolist(), r['witness'][i]) for i,pos in enumerate(local)
                       if kind=='witness' or len({s[i] for s in winners})==1]
            expected_nbt = reference_nbt((local.max(0)+1).tolist(),NAMES,entries)
            assert gzip.decompress(pack.read('data/mcr/structure/scene_'+kind+'.nbt')) == gzip.decompress(expected_nbt)
    receipt=load(run/'receipt.json')
    assert receipt['phases']['searches']==1 and not receipt['independently_verified']
    subprocess.run([cli,'verify',run,receipt['prediction_seal_sha256'],receipt['exports_seal_sha256']],check=True)
    return dict(sampler=method,viewport=[w,h],scored_pixels=int(mask.sum()),excluded_by_geometry=int((selected&~mask).sum()),
                assignments_checked=169,best_cost=best,optimal_scenes=len(winners),supported_masks=r['supported_masks'],
                truth=list(truth),fixed_cells=data['templates']['supported']['listed'],
                objective_sha256=hashlib.sha256((d/'objective.mcrf').read_bytes()).hexdigest())

def boundary_checks(cli,assets,fixture):
    # Reuse the same observation; neither case supplies states or a new target.
    config = load(fixture/'config.json')
    def invoke(label, card):
        path=fixture/(label+'.json'); path.write_text(json.dumps(card))
        run=fixture/label
        status=subprocess.run([cli,'reconstruct',fixture/'frames.zip',assets,path,run]).returncode
        d=run/'prediction/calibrated/nearest/scene'
        return run, d, load(d/'results.json')['all'], status
    run,_,r,status=invoke('unresolved',dict(config,budget={'nodes':0,'seconds':90}))
    assert status==2 and r['status']=='UNRESOLVED' and r['frontier'] and not (run/'exports').exists()
    cells=[[i-128,12,8] for i in range(254)]+config['board']['cells']
    _,d,r,status=invoke('wide',dict(config,board=dict(config['board'],cells=cells)))
    assert status==0 and r['supported_masks']==[8191]*254+[16,8191] and int(r['optimal_scene_count'])==13**255
    old=np.asarray(Image.open(fixture/'run/prediction/calibrated/nearest/scene/owner.png'))
    wide=np.fromfile(d/'owner.u32le',dtype='<u4').reshape(old.shape)
    assert np.array_equal(wide,np.where(old==255,0xffffffff,np.where(old==1,255,0)))
    assert not (d/'owner.png').exists()

def main(cli,assets,out):
    out.mkdir(parents=True,exist_ok=False)
    b=load(ROOT/'examples/single-image/config.json')
    cells=[[-3,12,1],[-3,12,-1]]
    a=dict(b, sampler='nearest', board=dict(viewport=[168,112],working_rectangle=[82,28,55,57],eye=[-2.5,12.5,6.2],
           yaw=180,pitch=0,vertical_fov=64,cells=cells),exclude_rectangles=[[85,47,3,6]],
           capture=dict(background='back.png',target='View.01.PNG',target_repeat='again.png',controls={'south':{'empty':'blank.png','oak':'wood.png'}}))
    report={'sparse_occlusion':run_case(cli,assets,out/'sparse','sparse',a,cells,(4,11),[0,0]),
            'oblique_slab':run_case(cli,assets,out/'oblique','oblique',b,[[-5,7,1],[-4,7,1]],(7,6),[1,0])}
    assert report['sparse_occlusion']['optimal_scenes']==13 and report['oblique_slab']['excluded_by_geometry']>0
    assert report['oblique_slab']['optimal_scenes']==1
    boundary_checks(cli,assets,out/'sparse')
    (out/'checks.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('cli','assets','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();main(a.cli.resolve(),a.assets.resolve(),a.out.resolve())

"""Two legal block states per scene. Use 'calibrate' before 'rank'; neither reads truth."""
import argparse
import ctypes as C
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'vanilla_face'))
import match as face

# Keep the supported profile independent of the metadata supplied on the command line.
PROFILE = {k: v for k, v in face.PROFILE.items() if k not in ('profile', 'cell')}
PROFILE.update(profile='two-cell-south-java26.3-v1', front=[0,81,0], rear=[0,81,-2],
               fixed_air=[[0,81,-1]])
SHAPE = (96, 96)
OWNERS = ('background', 'front', 'rear')
COLORS = np.array([[32,43,61], [239,143,53], [66,177,206]], np.uint8)
LOCK = face.HERE/'asset-lock.json'

def digest(path):
    return face.sha(path.read_bytes())

def read_json(path):
    return json.loads(path.read_text())

def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')

def weights(path):
    if path is None:
        return np.ones(SHAPE, np.uint8)
    with Image.open(path) as im:
        if im.format != 'PNG' or im.mode != 'L' or im.size != SHAPE:
            raise ValueError('weights must be a 96x96 8-bit grayscale PNG')
        return np.array(im)

class Projector:
    def __init__(self, assets, camera):
        if read_json(camera) != PROFILE:
            raise ValueError('unsupported camera/grid/profile')
        self.camera = camera
        self.recipes = dict(face.candidates(face.Assets(assets)))
        self.cache = {}
        try:
            self.lib = C.CDLL(str(HERE/'libtwo_cell.so'))
        except OSError as exc:
            raise RuntimeError('build the native projector with sh build.sh') from exc
        self.lib.mcr_tc_project.argtypes = [C.c_int]*3 + [C.c_void_p]*2
        self.lib.mcr_tc_project.restype = C.c_int
        self.lib.mcr_tc_evaluate.argtypes = [C.c_void_p]*10
        self.lib.mcr_tc_evaluate.restype = C.c_uint64

    def geometry(self, cell, shape):
        key = cell, shape
        if key not in self.cache:
            depth = np.empty(SHAPE, np.uint8)
            uv = np.empty((*SHAPE,2), np.float64)
            if self.lib.mcr_tc_project(cell, *shape, depth.ctypes.data, uv.ctypes.data):
                raise ValueError('unsupported surface for this camera')
            self.cache[key] = depth, uv
        return self.cache[key]

    def layers(self, cell, state, gain):
        # Zero-depth texels have no surface. Air never predicts a background color itself.
        if not self.recipes[state]:
            yield np.zeros(SHAPE,np.uint8), np.zeros((*SHAPE,3),np.uint8)
        for shape, (u,v,U,V), texture in self.recipes[state]:
            depth, st = self.geometry(cell, shape)
            hit = depth != 0
            s, t = st[hit].T
            x = np.floor(u+s*(U-u)).astype(int).clip(0,15)
            y = np.floor(v+t*(V-v)).astype(int).clip(0,15)
            rgb = np.zeros((*SHAPE,3),np.uint8)
            rgb[hit] = np.rint(texture[y,x]*gain).clip(0,255)
            yield depth, rgb

    def evaluate(self, front, rear, bg, obs, w, render=False):
        outputs = [np.empty_like(obs), np.empty_like(w), np.empty_like(w)] if render else []
        inputs = (*front, *rear, bg, obs, w)
        # Only internal contiguous RGB8/depth8 buffers with the fixed profile's shape reach this ABI.
        ptrs = [a.ctypes.data for a in inputs]
        cost = self.lib.mcr_tc_evaluate(*ptrs, *([a.ctypes.data for a in outputs] if render else [None]*3))
        return (cost, *outputs) if render else cost

def calibrate(projector, empty, oak, weight_path):
    bg, cal = face.crop(empty), face.crop(oak)
    d, tex = next(projector.layers(0, 'oak_planks', np.ones(3)))
    inner = np.asarray(Image.fromarray((d!=0).astype(np.uint8)*255).filter(ImageFilter.MinFilter(5)))!=0
    x, y = tex[inner].astype(float), cal[inner].astype(float)
    gain = (x*y).sum(0)/(x*x).sum(0)
    if not np.all((gain>0)&(gain<3)):
        raise ValueError('invalid calibration gain')
    err = np.rint(x*gain).clip(0,255)-y
    mse, huber = face.scores(err)
    if mse >= face.scores(bg[inner].astype(float)-y)[0]:
        raise ValueError('oak calibration does not outperform empty plate')
    w = weights(weight_path)
    return dict(schema='two-cell-calibration-v1', profile=PROFILE, camera_sha256=digest(projector.camera),
                asset_lock_sha256=digest(LOCK), empty_sha256=digest(empty), oak_sha256=digest(oak),
                weights_rgb_independent_sha256=face.sha(w.tobytes()), fit_pixels=int(inner.sum()),
                gain=gain.tolist(), fit_mse=mse, fit_huber=huber)

def rank(projector, fit_path, empty, image, weight_path, out):
    fit = read_json(fit_path)
    w = weights(weight_path)
    if (fit['schema'] != 'two-cell-calibration-v1' or fit['profile'] != PROFILE or
        fit['asset_lock_sha256'] != digest(LOCK) or fit['camera_sha256'] != digest(projector.camera)
        or fit['empty_sha256'] != digest(empty)
        or fit['weights_rgb_independent_sha256'] != face.sha(w.tobytes())):
        raise ValueError('camera, assets, empty plate or weights differ from frozen calibration')
    gain = np.array(fit['gain'], dtype=float)
    if gain.shape != (3,) or not np.all((gain>0)&(gain<3)):
        raise ValueError('invalid frozen gains')
    bg, obs = face.crop(empty), face.crop(image)
    layers = [{s:list(projector.layers(cell,s,gain)) for s in projector.recipes} for cell in (0,1)]
    weight_sum = int(w.sum())
    def normalized(cost):
        return cost/(6*weight_sum) if weight_sum else None
    rows = []
    for f, front in layers[0].items():
        for r, rear in layers[1].items():
            # Coherent variants for the entire cell, including when it is partly occluded.
            cost, a, b = min((projector.evaluate(fr, rr, bg, obs, w), i, j)
                             for i, fr in enumerate(front) for j, rr in enumerate(rear))
            rows.append(dict(front=f, rear=r, cost2=cost, huber=normalized(cost), variant=[a,b]))
    rows.sort(key=lambda x:(x['cost2'], x['front'], x['rear']))
    best = rows[0]; value = best['cost2']
    pairs = [[x['front'],x['rear']] for x in rows if x['cost2']==value]
    forced = {k:{s:min(x['cost2'] for x in rows if x[k]==s) for s in projector.recipes}
              for k in ('front','rear')}
    alternatives = {k:sorted(s for s,v in m.items() if v==value) for k,m in forced.items()}
    a,b = best['variant']
    cost, pred, owner, depth = projector.evaluate(layers[0][best['front']][a], layers[1][best['rear']][b],
                                                 bg, obs, w, render=True)
    if cost != value: raise RuntimeError('witness render did not reproduce its objective')
    diff = np.abs(pred.astype(int)-obs)
    coverage = {}
    for i,name in enumerate(OWNERS):
        m = owner==i
        mass = int(w[m].sum())
        coverage[name] = dict(projected_pixels=int(m.sum()), scored_pixels=int(np.count_nonzero(w[m])),
            weight_sum=mass, mae=float((diff[m]*w[m,None]).sum()/(3*mass)) if mass else None)
    report = dict(profile=PROFILE, inputs={'target':digest(image), 'empty':digest(empty),
        'camera':digest(projector.camera), 'fit':digest(fit_path), 'oak_at_fit':fit['oak_sha256'],
        'weights_u8':face.sha(w.tobytes()), 'asset_lock':digest(LOCK)}, gain=gain.tolist(),
        objective='sum of integer ray weights times twice the RGB Huber sum, delta=8; exact integer ties',
        variant_policy='minimum over whole-cell vanilla variants; absolute-position selector not validated',
        scored_pixels=int(np.count_nonzero(w)), omitted_pixels=int((w==0).sum()), weight_sum=weight_sum,
        status='ranked' if weight_sum else 'no_weighted_observations', scene_count=len(rows),
        best_cost2=value, best_mean_huber=normalized(value), witness=best, coverage=coverage,
        optimum_count=len(pairs), optimal_pairs=pairs, optimal_states=alternatives,
        forced_minimum_cost2=forced, ranking=rows)
    out.mkdir(exist_ok=True, parents=True)
    write_json(out/'ranking.json', report)
    panels = [('Observed',obs), ('Predicted',pred), ('First hit',COLORS[owner]),
              ('Residual x6',(6*diff).clip(0,255).astype(np.uint8))]
    for (_,arr),name in zip(panels,('observed','prediction','ownership','residual')):
        Image.fromarray(arr).save(out/(name+'.png'))
    Image.fromarray(depth).save(out/'depth.png')  # actual axial distances: 0 / 3 / 5, no visualization stretch
    panel = Image.new('RGB',(768,260),'#202b34'); draw=ImageDraw.Draw(panel)
    for i,(label,buf) in enumerate(panels):
        panel.paste(Image.fromarray(buf).resize((192,192),Image.Resampling.NEAREST),(192*i,0))
        draw.text((192*i+7,199),label,fill='white')
    draw.text((7,220),'Orange: front (3 blocks)   Cyan: rear (5 blocks)   Dark: empty plate',fill='white')
    draw.text((7,238),f'One optimal scene shown. {len(pairs)} / {len(rows)} tied for best.',fill='white')
    panel.save(out/'comparison.png')
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    for cmd,options in [('calibrate',['oak']),('rank',['fit','image'])]:
        p=sub.add_parser(cmd)
        for opt in ['assets','camera','empty','out',*options]:
            p.add_argument('--'+opt,type=Path,required=True)
        p.add_argument('--weights',type=Path,help='fixed 96x96 grayscale PNG, frozen at calibration; default all ones')
    args=parser.parse_args()
    pj=Projector(args.assets,args.camera)
    if args.command=='calibrate':
        fit=calibrate(pj,args.empty,args.oak,args.weights)
        args.out.parent.mkdir(exist_ok=True,parents=True)
        write_json(args.out,fit)
        print('Oak-only RGB gains:',fit['gain'])
    else:
        report=rank(pj,args.fit,args.empty,args.image,args.weights,args.out)
        print(report['status'], report['witness'], 'optimal pairs:',report['optimum_count'])

if __name__=='__main__':
    main()

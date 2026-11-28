"""Post-inference audit of the two declared capture boards. Reads frozen outputs, never modifies them."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from reference import Atlas, BRICK_BOTTOM, CATALOG, TOP, estimate_gain, exhaustive, read_crop

def verify(assets, empty, oak, image, result, board):
    report=json.loads((result/'ranking.json').read_text())
    def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
    for path,role in ((empty,'empty'),(oak,'oak_at_fit'),(image,'target')):
        if sha(path)!=report['inputs'][role]: raise ValueError('original differs: '+role)
    w=np.ones((96,96),np.uint8)
    if hashlib.sha256(w.tobytes()).hexdigest()!=report['inputs']['weights_u8']:
        raise ValueError('capture protocol requires unit weights')
    atlas=Atlas(assets)
    bg,cal,obs=map(read_crop,(empty,oak,image))
    gain=estimate_gain(atlas,cal)
    np.testing.assert_allclose(report['gain'],gain,rtol=0,atol=1e-14)
    oracle=exhaustive(atlas,bg,obs,gain,w)
    keys=sorted(oracle,key=lambda k:(oracle[k],*k))
    if [(*p,oracle[p]) for p in keys]!=[(r['front'],r['rear'],r['cost2']) for r in report['ranking']]:
        raise ValueError('independent joint ranking disagrees')
    best=oracle[keys[0]]
    pairs={p for p in keys if oracle[p]==best}
    if pairs!={tuple(p) for p in report['optimal_pairs']}: raise ValueError('incorrect tie set')
    front=TOP if board=='split' else 'spruce_planks'
    truth=(front,'stone_bricks')
    expect={(front,BRICK_BOTTOM),truth} if board=='split' else {(front,s) for s in CATALOG}
    pic,own=atlas.draw(bg,*truth,gain)
    # Compare the known board with the actual target only AFTER the ranking has been fixed.
    diff=np.abs(pic.astype(int)-obs)
    region={name:float(diff[own==i].mean()) if np.any(own==i) else None
            for i,name in enumerate(('background','front','rear'))}
    calpic,_=atlas.draw(bg,'oak_planks','air',gain)
    cal_mae=float(np.abs(calpic[10:86,10:86].astype(int)-cal[10:86,10:86]).mean())
    wtn=report['witness']
    wf,wr=wtn['variant']
    witness,_=atlas.draw(bg,wtn['front'],wtn['rear'],gain,(bool(wf%2),bool(wr%2)))
    if not np.array_equal(np.array(Image.open(result/'prediction.png')),witness):
        raise ValueError('independent witness pixels disagree')
    wrong_front=min(oracle[p] for p in keys if p[0]!=front)
    wrong_visible_rear=(min(oracle[p] for p in keys if p[1] not in ('stone_bricks',BRICK_BOTTOM))
                        if board=='split' else None)
    rank_ok=pairs==expect
    appearance_ok=cal_mae<=1 and all(x is None or x<=1 for x in region.values())
    return dict(board=board, reference_scores_matched=len(oracle), expected_optimum_set_matched=rank_ok,
        truth_in_optimum=truth in pairs, optimum_count=len(pairs), best_cost2=best, truth_cost2=oracle[truth],
        wrong_front_gap_cost2=wrong_front-best,
        other_rear_state_gap_cost2=wrong_visible_rear-best if wrong_visible_rear is not None else None,
        oak_interior_mae=cal_mae,truth_visible_region_mae=region,absolute_fit_within_one_rgb_level=appearance_ok,
        assessment=('PASS' if rank_ok and appearance_ok else 'PARTIAL' if truth in pairs else 'FAIL'))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('assets','empty','oak','image','result'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--board',choices=['split','hidden'],required=True)
    a=p.parse_args()
    print(json.dumps(verify(a.assets,a.empty,a.oak,a.image,a.result,a.board),indent=2))

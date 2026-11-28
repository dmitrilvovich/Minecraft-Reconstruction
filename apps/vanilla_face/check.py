"""Exercise the complete file-based matcher against independent fixtures."""
import json
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from match import HERE, Assets, run
from fixture import make

assets=Path(sys.argv[1])
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp); make(assets,d)
    args=SimpleNamespace(assets=assets,camera=HERE/'capture.json',empty=d/'empty.png',
                         calibration=d/'calibration.png',out=d/'result')
    for image,winner in [('input','spruce_slab[type=top,waterlogged=false]'),
                         ('mirrored','stone'),('bottom','stone_brick_slab[type=bottom,waterlogged=false]'),
                         ('empty','air')]:
        args.image=d/(image+'.png')
        r=run(args); rows=r['ranking']
        assert len(rows)==len(set(x['state'] for x in rows))==13
        assert rows[0]['state']==winner and rows[0]['huber']<1 and rows[1]['huber']>rows[0]['huber']
        if image=='mirrored': assert rows[0]['variant_huber'][1]<rows[0]['variant_huber'][0]
        if image=='input':
            assert rows[0]['calibrated_mse']<rows[0]['raw_mse']
            assert r==run(args)
        print(image,winner,rows[0]['huber'])
    ctx=json.loads(args.camera.read_text());ctx['yaw']=179;args.camera=d/'bad.json'
    args.camera.write_text(json.dumps(ctx))
    try: run(args)
    except ValueError as e: assert 'camera' in str(e)
    else: raise AssertionError('accepted wrong camera')
    if assets.is_dir():
        copy=d/'assets-copy'; shutil.copytree(assets,copy)
        (copy/'assets/minecraft/models/block/cube.json').write_text('{}')
        try: Assets(copy)
        except ValueError as e: assert 'mismatch' in str(e)
        else: raise AssertionError('accepted changed asset')
print('PASS')

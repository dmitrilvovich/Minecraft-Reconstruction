"""Read-only diagnostics for this as-received ZIP. Never assigns a missing role or calls search."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import zipfile

import numpy as np
from PIL import Image

SOURCE='62fa0fdcafa9a6fafcc2dada16527ff1b193e2db'
ARCHIVE='4354eb994df54074f53ff7842b6b82d1168c042d9a504f11ee5f73251826b858'
digest=lambda b:hashlib.sha256(b).hexdigest()

def inspect(source,assets,archive):
    sys.path.insert(0,str(source/'apps/house_opening'))
    from trial import freeze,ROLES,CARD,DIRS
    from faces_run import fit,image
    from faces_audit import independent_fit
    assert digest(archive.read_bytes())==ARCHIVE
    core=freeze()
    rec={'source_commit':SOURCE,'source_freeze':core,'archive_sha256':ARCHIVE,'archive_bytes':archive.stat().st_size,
         'scope':'Separate as-received file/isolated-control diagnostics; no inference, substitution, roof appearance or truth audit.',
         'original_png_provenance':'Original F2 capture as described by the operator; encoding and identity are verifiable, capture provenance is not authenticated by PNG or ZIP.',
         'expected_role_discrepancy':{},'files':{},'silhouettes':{},'repeat_checks':{}}
    with zipfile.ZipFile(archive) as z,tempfile.TemporaryDirectory() as tmp:
        names=z.namelist();assert len(set(names))==len(names) and z.testzip() is None
        assert all(n==Path(n).name and n.endswith('.png') for n in names)
        directory=Path(tmp)
        rec.update(zip_crcs_pass=True,settings_record=False)
        rec['expected_role_discrepancy']={'missing_required':sorted(ROLES-set(names)),
            'unexpected':sorted(set(names)-ROLES-{CARD['optional_control'],'settings.txt'})}
        rec['optional_roof_control_present']=CARD['optional_control'] in names
        pics={}
        for name in sorted(names):
            b=z.read(name);assert b[:8]==bytes.fromhex('89504e470d0a1a0a') and b[12:16]==b'IHDR'
            wh=struct.unpack('>IIBBBBB',b[16:29])
            dest=directory/name;dest.write_bytes(b)
            with Image.open(io.BytesIO(b)) as im:im.verify()
            with Image.open(io.BytesIO(b)) as im:
                im.load();a=list(im.getchannel('A').getextrema()) if im.mode=='RGBA' else [255,255]
                assert a==[255,255] and im.size==(640,480) and im.mode in ('RGB','RGBA')
                rgb=np.array(im.convert('RGB'))
            assert np.array_equal(rgb,image(dest)) and dest.read_bytes()==b
            pics[name]=rgb
            rec['files'][name]={'sha256':digest(b),'bytes':len(b),'rgb_sha256':digest(rgb.tobytes()),'ihdr':list(wh),
                'opaque_alpha_range':a,'zip_crc32':format(z.getinfo(name).CRC,'08x'),
                'zip_local_mtime_no_tz':list(z.getinfo(name).date_time)}
        rect=np.zeros((480,640),bool);rect[200:280,280:360]=True
        for f in DIRS:
            delta=(pics['empty_'+f+'.png']!=pics['oak_'+f+'.png']).any(2);y,x=np.where(delta)
            rec['silhouettes'][f]={'changed_pixels':int(delta.sum()),'missing_rectangle':int((rect&~delta).sum()),
                'outside_rectangle':int((delta&~rect).sum()),'bbox_xyxy_inclusive':[int(x.min()),int(y.min()),int(x.max()),int(y.max())] if len(x) else None}
        try:
            measured=fit(assets,directory,DIRS)
        except ValueError as e:
            rec['control_diagnostic_error']=str(e)
        else:
            assert measured['gains']==independent_fit(assets,directory,DIRS)
            rec['isolated_control_fits']=measured
            rec['independent_gains_match']=True
        def compare(a,b):
            if a not in pics or b not in pics:return {'status':'MISSING REQUIRED ROLE'}
            d=np.abs(pics[a].astype('int16')-pics[b]);return {'different_rgb_pixels':int(d.any(2).sum()),
                'maximum_channel_difference':int(d.max()),'identical_png_bytes':rec['files'][a]['sha256']==rec['files'][b]['sha256']}
        for a,b in CARD['repeats']:
            rec['repeat_checks'][a+'/'+b]=compare(a+'.png',b+'.png')
        rec['unassigned_file_comparison']={'files':['b.png','b_png.png'],**compare('b.png','b_png.png'),
            'interpretation':'Equality is a file observation only. It does not assign the required b_repeat role or establish an independent exposure.'}
    return rec

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for role in ('source','assets','archive','out'):ap.add_argument('--'+role,type=Path,required=True)
    v=ap.parse_args()
    with v.out.open('x') as f:json.dump(inspect(v.source.resolve(),v.assets.resolve(),v.archive),f,indent=2,allow_nan=False);f.write('\n')

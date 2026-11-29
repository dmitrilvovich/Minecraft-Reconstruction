"""Verify the two known, unrotated south faces against Java 26.3; no catalog changes."""
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
LOCK = HERE / "assets.json"


def tiles(root, inventory=False):
    manifest = json.loads(LOCK.read_text())
    names = manifest["inventory"] if inventory else manifest["selected"]
    archive = None if root.is_dir() else zipfile.ZipFile(root)
    get = archive.read if archive else lambda path: (root / path).read_bytes()
    exists = (lambda path: path in archive.namelist()) if archive else lambda path: (root / path).exists()
    data, jsons = {}, {}
    try:
        if json.loads(get("version.json"))["id"] != manifest["release"]:
            raise ValueError("expected Java Edition 26.3")
        for path, entry in manifest["files"].items():
            name = Path(path).stem
            if path.endswith(".png"):
                if name not in names:
                    continue
                if exists(path + ".mcmeta"):
                    raise ValueError("unexpected texture metadata: " + path)
                with Image.open(io.BytesIO(get(path))) as image:
                    rgba = np.array(image.convert("RGBA"))
                    if image.format != "PNG" or rgba.shape != (16, 16, 4) or not (rgba[:, :, 3] == 255).all():
                        raise ValueError("expected opaque 16x16 PNG: " + path)
                canonical = rgba.tobytes()
                data[name] = rgba[:, :, :3].copy()
            else:
                obj = json.loads(get(path))
                jsons[path.split("minecraft/")[1][:-5]] = obj
                canonical = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
            if hashlib.sha256(canonical).hexdigest() != entry["canonical_sha256"]:
                raise ValueError("26.3 asset digest mismatch: " + path)
        for name in manifest["selected"]:
            if (jsons["blockstates/" + name]["variants"] != {"": {"model": "minecraft:block/" + name}}
                    or jsons["models/block/" + name]["textures"]["all"] != "minecraft:block/" + name):
                raise ValueError("unexpected concrete variant or texture")
        # The locked models inherit cube_all -> cube -> block. South uses the
        # Minecraft implicit full-face UV, with no element/face rotation or tint.
        elem, = jsons["models/block/cube"]["elements"]
        if (elem["from"], elem["to"], elem["faces"]["south"]) != (
                [0, 0, 0], [16, 16, 16], {"texture": "#south", "cullface": "south"}):
            raise ValueError("unsupported cube face")
        return data
    finally:
        if archive:
            archive.close()

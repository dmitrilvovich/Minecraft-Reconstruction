# Four-cell local validation records

All four-cell images in this directory are **independently constructed synthetic fixtures**. No genuine four-cell capture is bundled or claimed. No original single-face/two-cell F2 inputs or historic experiments were changed.

- `example/`: original 640×480 empty, oak, layered and hidden fixtures; common oak fit; two complete results, predicted/observed crops, first-hit owners, depth and residuals. Result IDs include all ties.
- `validation.json`: per-case counts/digests, oracle table construction times, complete scores checked, verification of restricted domains, the two-texel backtracking counterexample and the synthetic dry run of the separate real-board audit.
- `proofs/NAME.npz`: independent little-endian int64 cost tensor (A,B,C,D; 13 legal states per dimension), and sorted optimal scene IDs. `NAME.json.gz`: live upper bounds and domain partitions from the native run. Each trace row is `[maskA, maskB, maskC, maskD, lower, incumbent_before, action, detail]`; actions are b(ranch cell index), p(rune), l(eaf cost), u(niform box cost). One bit per legal state in each mask. Singleton children may inherit the parent's bound; exact scene evaluations are counted separately.
- `timings.csv`: all 72 serial paired measurements; seconds throughout. `performance.json`: method, host, build identity, medians, individual ranges and paired differences. Wall time includes process startup through output and shutdown; native first-witness and certificate times start after cost grouping. A null first improvement means the first legal scene was already optimal. These are local measurements of this CLI, not a scaling study.

From `apps/four_cell`, an inexpensive replay of the saved primary proofs (Python, NumPy, Pillow; no game assets or native binary needed):

```sh
python3 - <<'PY'
from pathlib import Path
import gzip, json
import numpy as np
from audit import validate_trace
for f in sorted(Path('evidence/proofs').glob('*.npz')):
    r = json.loads(gzip.decompress(f.with_suffix('.json.gz').read_bytes()))
    print(f.stem, validate_trace(r['trace'], r, np.load(f)['cost2']))
PY
```

The stronger `python3 check.py "$ASSETS"` regenerates the PNGs and scores independently, not just the saved proof replay.

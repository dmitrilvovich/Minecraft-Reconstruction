"""Make the public tables and portable archive from an already-sealed, audited run."""
import argparse
import csv
import hashlib
import io
import itertools
import json
import math
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from seal import verify


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def package(run, checks, rehearsal, out):
    out.mkdir(parents=True, exist_ok=True)
    meta = read(run / 'timings.json')
    seal = meta['prediction_seal_sha256']
    verify(run / 'blind', run / 'blind-seal.json', seal)
    measurement = read(run / 'blind/timings.json')
    for name, sha in measurement['source_sha256'].items():
        assert digest((HERE / name).read_bytes()) == sha
    for name, sha in measurement['generated_input_sha256'].items():
        assert digest((run / 'fixtures' / name).read_bytes()) == sha
    rows = []
    stages = ('wall', 'corner', 'shell', 'house')
    for s, m in itertools.product(stages, ('footprint', 'nearest')):
        key = f'{s}/{m}'
        r = read(run / 'blind' / key / 'result.json')
        a = read(run / 'audited' / key / 'audit.json')
        assert r['status'] == 'CERTIFIED' and all(x == 8191 for x in r['initial_domains'])
        assert int(a['partition_worlds']) == 13**len(r['witness'])
        assert sum(math.prod(v.bit_count() for v in b) for b in r['boxes']) == int(r['optimal_scene_count'])
        row = {'stage': s, 'method': m, 'cells': len(r['witness']), 'status': r['status']}
        for k in ('initial_worlds', 'best_cost', 'root_lower', 'optimal_scene_count', 'scored_pixels',
                  'active_pixels', 'max_owners', 'groups', 'scored_rays_above_four', 'nodes',
                  'bound_calls', 'exact_evaluations', 'strictly_removed_values', 'pruned_nodes',
                  'uniform_leaves', 'initial_feasible_cost', 'seed_seconds', 'first_best_seconds',
                  'certified_seconds', 'preparation_seconds', 'peak_rss_kib'):
            row[k] = r[k]
        for k in ('generating_cost', 'truth_is_optimal', 'unique_cells', 'partial_cells', 'unrestricted_cells',
                  'unique_states_correct', 'scored_visible_generating_blocks',
                  'scored_visible_generating_blocks_unique', 'representative_matches_visible',
                  'generating_foreground_pixels', 'first_hit_owner_mismatch_pixels',
                  'first_hit_face_mismatch_pixels', 'scored_rgb_mismatch_pixels', 'foreground_rgb_mae',
                  'pixels_with_multiple_owners', 'pixels_with_multiple_faces', 'certificate_seconds'):
            row[k] = a[k]
        row['solver_command_seconds'] = meta['commands_wall_seconds'][key]
        row['audit_command_seconds'] = meta['commands_wall_seconds'][key + '/audit']
        rows.append(row)
    with (out / 'stages.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for method, name in [('footprint', 'house-cells.csv'), ('nearest', 'nearest-house-cells.csv')]:
        src = run / 'audited/house' / method / 'cells.csv'
        assert len(list(csv.DictReader(io.StringIO(src.read_text())))) == 150
        shutil.copyfile(src, out / name)
    shutil.copyfile(checks, out / 'checks.json')
    shutil.copyfile(rehearsal, out / 'capture-rehearsal.json')
    members = {p.relative_to(run).as_posix():p.read_bytes()
               for p in sorted(run.rglob('*')) if p.is_file()}
    for file in ('checks.json', 'capture-rehearsal.json'):
        members['verification/' + file] = (out / file).read_bytes()
    members['SHA256SUMS'] = ''.join(f'{digest(data)}  {path}\n'
                                    for path,data in sorted(members.items())).encode()
    archive = out / 'certificates.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(members.items()):
            i = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            i.external_attr = (0o100644 << 16)
            z.writestr(i, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for line in z.read('SHA256SUMS').decode().splitlines():
            sha, name = line.split('  ', 1)
            assert digest(z.read(name)) == sha
        assert digest(z.read('blind-seal.json')) == seal
    print(archive.name, digest(archive.read_bytes()), len(members), 'entries')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('run', 'checks', 'rehearsal', 'out'):
        parser.add_argument('--' + key, required=True, type=Path)
    args = parser.parse_args()
    package(args.run, args.checks, args.rehearsal, args.out)

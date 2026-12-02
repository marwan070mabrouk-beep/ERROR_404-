"""Reproduce the paper's BSC experiment. Run `python run.py --help`."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from ldpc import build_structure
from simulate_bsc import load_bits, run_trial

ROOT = Path(__file__).resolve().parent
METHODS = ('uncoded', 'hamming', 'ldpc')
GRID = (0.0, 0.001, 0.005, 0.01, 0.02, 0.05)
MASTER = 20261125
IMAGE_HASH = 'ac29ede9c11b8500e511f0dadabefd40c3f9de01681ae16acc7fce00d5440de6'
MATRIX_HASH = '7f99c987293300245ee3d28c5a81c389968b3d68b3bd104a516ce2f0df4c398e'


def seed_for(method: str, p: float, trial: int) -> int:
    return int(np.random.SeedSequence([MASTER, METHODS.index(method), GRID.index(p), trial])
               .generate_state(1, dtype=np.uint64)[0])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--full', action='store_true', help='100 trials at every nonzero p, all three methods; may take hours')
    ap.add_argument('--trials', type=int, default=None, help='number of trials per nonzero p (default: 1; --full: 100)')
    ap.add_argument('--p', type=float, nargs='+', default=None, help='noise levels from the paper grid')
    ap.add_argument('--methods', nargs='+', choices=METHODS, default=list(METHODS))
    ap.add_argument('--output', type=Path, default=None, help='output CSV path; defaults to outputs/demo.csv or outputs/full.csv')
    ap.add_argument('--restart', action='store_true', help='resume an existing CSV with the same settings')
    args = ap.parse_args()
    count = args.trials if args.trials is not None else (100 if args.full else 1)
    if count < 1: ap.error('--trials must be positive')
    probs = list(args.p if args.p is not None else (GRID if args.full else (0.0, 0.01, 0.05)))
    if len(probs) != len(set(probs)) or any(p not in GRID for p in probs):
        ap.error('--p must use distinct entries from 0, .001, .005, .01, .02, .05')
    if len(args.methods) != len(set(args.methods)): ap.error('methods must be distinct')
    output = (args.output or ROOT / 'outputs' / ('full.csv' if args.full else 'demo.csv')).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    cfg_path = output.with_suffix('.config.json')
    cfg = dict(master_seed=MASTER, numpy_version=np.__version__, methods=args.methods,
               p_values=probs, nonzero_trials=count, zero_trials=1,
               image_sha256=IMAGE_HASH, matrix_sha256=MATRIX_HASH,
               decoder='flooding log-domain sum-product, zero-syndrome stop, maximum 50 iterations',
               rng='PCG64(SeedSequence([master_seed, method_index, p_index, trial_index]).generate_state(1, dtype=uint64)[0])')
    if hashlib.sha256((ROOT / 'data/reference.png').read_bytes()).hexdigest() != IMAGE_HASH:
        raise RuntimeError('Reference image hash does not match Table 1')
    structure = build_structure()
    if structure.matrix_hash != MATRIX_HASH or structure.rank != 502 or structure.k != 506:
        raise RuntimeError('LDPC matrix does not match Table 2')
    reference, bits = load_bits()
    if bits.size != 524288 or not np.array_equal(bits, np.unpackbits(reference, bitorder='big')):
        raise RuntimeError('Image serialization validation failed')
    tasks = [(m,p,t) for p in probs for m in args.methods for t in range(1 if p == 0 else count)]
    finished = set()
    if args.restart and output.exists():
        if not cfg_path.exists(): raise RuntimeError('Cannot restart: configuration file missing')
        prev = json.loads(cfg_path.read_text(encoding='utf-8'))
        for key in ('master_seed','methods','p_values','nonzero_trials','zero_trials','image_sha256','matrix_sha256'):
            if prev[key] != cfg[key]: raise RuntimeError(f'Cannot restart: {key} changed')
        with output.open(newline='',encoding='utf-8') as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames or not {'method','p','trial','seed'}.issubset(reader.fieldnames):
                raise RuntimeError('Cannot restart: invalid CSV header')
            for row in reader:
                key = (row['method'],float(row['p']),int(row['trial']))
                if key not in tasks or key in finished or int(row['seed']) != seed_for(*key):
                    raise RuntimeError(f'Cannot restart: invalid/duplicate row {key}')
                finished.add(key)
    else:
        if output.exists(): raise RuntimeError(f'{output} exists; choose --restart or --output NEW.csv')
        cfg_path.write_text(json.dumps(cfg, indent=2)+'\n',encoding='utf-8')
    print(f'Image and matrix verified. {len(tasks)-len(finished)} of {len(tasks)} trials pending.',flush=True)
    for number, (method,p,trial) in enumerate(tasks, 1):
        if (method,p,trial) in finished: continue
        row = run_trial(method,reference,bits,p,seed_for(method,p,trial),structure)
        row['trial'] = trial
        row['p_index'] = GRID.index(p)
        new = not output.exists() or output.stat().st_size == 0
        with output.open('a',newline='',encoding='utf-8') as f:
            writer = csv.DictWriter(f,fieldnames=list(row))
            if new: writer.writeheader()
            writer.writerow(row)
        print(f'{number}/{len(tasks)}  {method:7s} p={p:.3g} trial={trial} '
              f'payload errors={row["decoded_bit_errors"]}  exact={row["exact_image"]}',flush=True)
    print(f'Finished: {output}\nNext: python report.py "{output}"',flush=True)


if __name__ == '__main__': main()

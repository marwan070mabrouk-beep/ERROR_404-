"""Drone / disaster case study: the same codes on aerial disaster images.

python drone_experiments.py            full run  -> results/drone/trials.csv
python drone_experiments.py --quick    2 trials  -> results/drone/quick.csv

Separate from experiments.py so the paper's main results are not touched.
Every scheme in one trial sees the SAME channel noise (matched realizations):
the noise is drawn once per (image, p, trial) and each scheme reads it from
the start, so the first n flips are identical for all schemes.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import csv
import json
import sys
import time
from multiprocessing import Pool
import numpy as np
from PIL import Image
from codes import LDPC, UEP_LDPC, Hamming74, Repetition, Uncoded
from uep import (BUDGET, HAMMING_MENU, PLANES, ROOT, allocate, hamming_ber, ldpc_menu,
                 psnr, ssim, to_planes, transmit)

SEED = 20261216
IMAGES = ["flood", "collapse", "fire"]
P_DRONE = [0, 0.001, 0.0025, 0.005, 0.01, 0.02, 0.05, 0.10]
METHODS = ["Uncoded", "Hamming", "LDPC(28,16)", "UEP-Rep3",           # the four schemes of the spec
           "LDPC(896,512)", "UEP Hamming", "UEP LDPC"]               # our longer code and adaptive UEP
SAVE_P = (0.01, 0.05)                                                  # reconstructed images for the grid
OUT = ROOT / "results" / "drone"
OUT.mkdir(parents=True, exist_ok=True)
CAL_MAIN = ROOT / "results" / "ldpc_calibration.json"
CAL_EXTRA = OUT / "ldpc_calibration_extra.json"
FLOOR = 1 / (512 * 4096)        # same floor calibrate.py uses when no error is seen


class SharedNoise:
    """Stands in for a numpy Generator: hands out one fixed noise stream in order."""

    def __init__(self, u):
        self.u, self.pos = u, 0

    def random(self, n):
        out = self.u[self.pos:self.pos + n]
        self.pos += n
        return out


def ldpc_table(p):
    if p == 0:
        return {"Drop": 0.5, "Uncoded": 0.0, **{f"LDPC({n},{k})": FLOOR for n, k in UEP_LDPC}}
    for path in (CAL_MAIN, CAL_EXTRA):
        if path.exists():
            table = json.loads(path.read_text())
            if f"{p:g}" in table:
                return {"Drop": 0.5, "Uncoded": p, **table[f"{p:g}"]}
    raise KeyError(f"no LDPC calibration for p={p}; run: python drone_experiments.py --calibrate")


def profile_for(method, p):
    if method == "Uncoded":
        return [Uncoded()] * 8
    if method == "Hamming":
        return [Hamming74()] * 8
    if method.startswith("LDPC("):
        return [LDPC(*map(int, method[5:-1].split(",")))] * 8
    if method == "UEP-Rep3":                       # fixed: Rep-3 on b7 b6 b5, b4..b0 uncoded
        return [Repetition(3)] * 3 + [Uncoded()] * 5
    if method == "UEP Hamming":
        return allocate(HAMMING_MENU, hamming_ber(p))
    if method == "UEP LDPC":
        return allocate(ldpc_menu(), ldpc_table(p))
    raise ValueError(method)


def job(a):
    method, image_name, p, trial = a
    image = np.array(Image.open(ROOT / "images" / f"{image_name}.png"))
    profile = profile_for(method, p)
    seed = [SEED, sum(map(ord, image_name)), int(p * 1e6), trial]       # no method: matched noise
    u = np.random.default_rng(seed).random(int(BUDGET) * image.size)
    out, planes, sent = transmit(image, profile, p, SharedNoise(u))
    assert sent <= u.size
    wrong = (planes != to_planes(image)).mean(axis=1)
    mse = float(np.mean((image.astype(float) - out) ** 2))
    if trial == 0 and p in SAVE_P:
        name = method.replace(" ", "_").replace("(", "").replace(")", "").replace(",", "_")
        Image.fromarray(out.astype(np.uint8)).save(OUT / "recon" / f"{image_name}_{name}_p{p:g}.png")
    row = dict(method=method, image=image_name, p=p, trial=trial, bits_sent=sent,
               ber=float(wrong.mean()), msb_ber=float(wrong[:3].mean()), mse=mse,
               psnr=psnr(image, out), ssim=ssim(image, out), exact=int(mse == 0),
               profile="|".join(c.name for c in profile))
    row.update({f"ber_plane{q}": float(wrong[i]) for i, q in enumerate(PLANES)})
    return row


def calibrate():
    """LDPC BER for the p values that the main calibration does not have (same method)."""
    from calibrate import job as cal_job
    main = json.loads(CAL_MAIN.read_text())
    missing = [p for p in P_DRONE if p > 0 and f"{p:g}" not in main]
    table = json.loads(CAL_EXTRA.read_text()) if CAL_EXTRA.exists() else {}
    with Pool() as pool:
        for p, name, ber in pool.imap(cal_job, [(c, p) for p in missing for c in UEP_LDPC]):
            table.setdefault(p, {})[name] = ber
            print(p, name, ber, flush=True)
    CAL_EXTRA.write_text(json.dumps(table, indent=1))


def plan(quick):
    trials = 2 if quick else 100
    return [(m, im, p, t) for im in IMAGES for p in P_DRONE for m in METHODS
            for t in range(1 if p == 0 else trials)]            # p = 0 is deterministic


if __name__ == "__main__":
    if "--calibrate" in sys.argv:
        calibrate()
        sys.exit()
    quick = "--quick" in sys.argv
    (OUT / "recon").mkdir(exist_ok=True)
    jobs = plan(quick)
    path = OUT / ("quick.csv" if quick else "trials.csv")
    start = time.time()
    with Pool() as pool, open(path, "w", newline="") as f:
        fields = ["method", "image", "p", "trial", "bits_sent", "ber", "msb_ber", "mse", "psnr",
                  "ssim", "exact", "profile"] + [f"ber_plane{q}" for q in PLANES]
        w = csv.DictWriter(f, fields)
        w.writeheader()
        for i, row in enumerate(pool.imap_unordered(job, jobs, chunksize=2), 1):
            w.writerow(row)
            if i % 100 == 0 or i == len(jobs):
                f.flush()
                print(f"{i}/{len(jobs)}  {time.time() - start:.0f}s", flush=True)

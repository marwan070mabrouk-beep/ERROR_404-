"""Run all experiments on all CPU cores. Results go to results/trials.csv.

python experiments.py            full run
python experiments.py --quick    2 trials per point, written to results/quick.csv
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import csv
import sys
import time
from multiprocessing import Pool
import numpy as np
from PIL import Image
from codes import EQUAL_RATE, Hamming74, LDPC, Uncoded
from uep import (BUDGET, HAMMING_MENU, P_GRID, PLANES, ROOT, allocate, hamming_ber,
                 ldpc_ber, ldpc_menu, predicted_mse, psnr, ssim, to_planes, transmit)

SEED = 20261215
FIXED_P = 0.05             # design channel of the fixed (non-adaptive) profiles
MENUS = {}


def menu(family):
    if family not in MENUS:
        MENUS[family] = HAMMING_MENU if family == "Hamming" else ldpc_menu()
    return MENUS[family]


def table(family, p):
    return hamming_ber(p) if family == "Hamming" else ldpc_ber(p)


def truncated_equal(family, p):
    """Ablation: the best profile that gives every KEPT plane the same code."""
    codes, ber = menu(family), table(family, p)
    drop = codes[0]
    options = [[c] * keep + [drop] * (8 - keep) for c in codes[1:] for keep in range(1, 9)
               if c.expansion * keep <= BUDGET]
    return min(options, key=lambda o: sum(4**q * ber[c.name] for q, c in zip(PLANES, o)))


def profile_for(method, p):
    if method == "Uncoded":
        return [Uncoded()] * 8
    if method == "Hamming":
        return [Hamming74()] * 8
    if method.startswith("LDPC("):
        n, k = map(int, method[5:-1].split(","))
        return [LDPC(n, k)] * 8
    kind, family = method.split()          # e.g. "UEP Hamming", "UEPfixed LDPC"
    if kind == "UEP":
        return allocate(menu(family), table(family, p))
    if kind == "UEPfixed":
        return allocate(menu(family), table(family, FIXED_P))
    return truncated_equal(family, p)      # "Truncated ..."


def job(a):
    method, image_name, p, trial = a
    image = np.array(Image.open(ROOT / "images" / f"{image_name}.png"))
    profile = profile_for(method, p)
    seed = [SEED, sum(map(ord, method)), sum(map(ord, image_name)), int(p * 1e6), trial]
    out, planes, sent = transmit(image, profile, p, np.random.default_rng(seed))
    wrong = (planes != to_planes(image)).mean(axis=1)
    mse = float(np.mean((image.astype(float) - out) ** 2))
    row = dict(method=method, image=image_name, p=p, trial=trial, bits_sent=sent,
               ber=float(wrong.mean()), mse=mse, psnr=psnr(image, out), ssim=ssim(image, out),
               exact=int(mse == 0), profile="|".join(c.name for c in profile))
    if "LDPC" not in method or "UEP" in method or "Truncated" in method or "896" in method:
        ber = table("LDPC" if "LDPC" in method else "Hamming", p)
        row["predicted_mse"] = predicted_mse(image, profile, ber)
    row.update({f"ber_plane{q}": float(wrong[i]) for i, q in enumerate(PLANES)})
    return row


def plan(quick):
    main, few = (2, 2) if quick else (100, 20)
    jobs = []
    for p in P_GRID:
        for m in ["Uncoded", "Hamming", "LDPC(896,512)", "UEP Hamming", "UEP LDPC",
                  "UEPfixed Hamming", "UEPfixed LDPC"]:
            jobs += [(m, "mars", p, t) for t in range(main)]
        for m in [f"LDPC({n},{k})" for n, k in EQUAL_RATE[:-1]] + ["Truncated Hamming", "Truncated LDPC"]:
            jobs += [(m, "mars", p, t) for t in range(few)]
    for p in (0.02, 0.05, 0.10):
        for im in ("cameraman", "moon", "coins"):
            for m in ["Hamming", "LDPC(896,512)", "UEP Hamming", "UEP LDPC"]:
                jobs += [(m, im, p, t) for t in range(few)]
    return jobs


if __name__ == "__main__":
    quick = "--quick" in sys.argv
    jobs = plan(quick)
    path = ROOT / "results" / ("quick.csv" if quick else "trials.csv")
    start = time.time()
    with Pool() as pool, open(path, "w", newline="") as f:
        fields = ["method", "image", "p", "trial", "bits_sent", "ber", "mse", "psnr", "ssim",
                  "exact", "profile", "predicted_mse"] + [f"ber_plane{q}" for q in PLANES]
        w = csv.DictWriter(f, fields)
        w.writeheader()
        for i, row in enumerate(pool.imap_unordered(job, jobs, chunksize=4), 1):
            w.writerow(row)
            if i % 100 == 0 or i == len(jobs):
                f.flush()
                print(f"{i}/{len(jobs)}  {time.time() - start:.0f}s", flush=True)

"""Experiment E8: the transmitter does not know p. How does it learn it, and what does that cost?

python estimation_experiments.py            full run  -> results/estimation/trials.csv
python estimation_experiments.py --quick    2 trials  -> results/estimation/quick.csv

A drone sends one image over a BSC whose crossover probability p is unknown to both ends.
Three ways to operate, compared at the same true p and with the same channel noise:

  Known p      reference: both ends know the true p (the assumption of E2 and E6).
  Two-way      the link has a return channel.
               1. The drone sends N_PILOT known pseudo-random bits (a training frame).
               2. The ground station counts the wrong bits: p_hat = errors / N_PILOT.
               3. It reports back the index of the smallest design point >= p_hat
                  (4 bits; the return link is assumed reliable). Rounding up is the safe
                  side: a profile designed for a worse channel degrades gracefully.
               4. Both ends run the same allocator on that design point, so the profile
                  itself never has to be sent.
               5. The pilot bits come out of the image budget: the allocator gets
                  13.75 instead of 14 bits per pixel (16,384 bits >= N_PILOT).
               6. The LDPC decoder uses p_hat.
  One-way      no return channel. The drone cannot learn p, so the profile is designed
               once for the worst expected channel (P_WORST). The receiver still needs p
               for the LDPC decoder; it estimates it blindly from the received frame,
               from the fraction of parity checks that fail before decoding.

Separate from the other experiments; their results are not touched.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import csv
import sys
import time
from fractions import Fraction
from multiprocessing import Pool
import numpy as np
from PIL import Image
from drone_experiments import ldpc_table, profile_for
from uep import (BUDGET, HAMMING_MENU, P_GRID, PLANES, ROOT, allocate, hamming_ber, ldpc_menu,
                 psnr, ssim, to_image, to_planes)

SEED = 20261219
IMAGE = "flood"                                          # drone disaster image (Section 7.7)
P_TRUE = [0.005, 0.01, 0.02, 0.03, 0.05, 0.08, 0.10]
N_PILOT = 8192                                           # training bits of the two-way link
PILOT_BUDGET = BUDGET - Fraction(1, 4)                   # 13.75 bits/pixel left for the image
P_WORST = 0.10                                           # one-way design point
MODES = ["Known p", "Two-way", "One-way"]
MENUS = ["Hamming", "LDPC"]
OUT = ROOT / "results" / "estimation"
OUT.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------- estimators

def pilot_estimate(errors, n=N_PILOT):
    """Fraction of wrong training bits (never exactly 0, so the LDPC decoder stays finite)."""
    return max(int(errors.sum()), 0.5) / n


def design_point(p_hat):
    """Smallest design point >= p_hat (the 4-bit report of the ground station)."""
    return next((g for g in P_GRID if g >= p_hat), P_GRID[-1])


def check_failure(p, degrees):
    """Probability that a parity check of each degree fails on a BSC(p) (Gallager)."""
    return (1 - (1 - 2 * p) ** degrees) / 2


def blind_estimate(failed, degrees):
    """p such that the expected fraction of failed checks equals the observed one."""
    target, lo, hi = failed.mean(), 0.0, 0.5
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if check_failure(mid, degrees).mean() < target else (lo, mid)
    return max((lo + hi) / 2, 1e-6)


# ------------------------------------------------------------- one transmission

def profile_and_design(menu, mode, p, p_hat):
    """Profile chosen by the transmitter and the p it was designed for."""
    table = (lambda d: hamming_ber(d)) if menu == "Hamming" else ldpc_table
    full = HAMMING_MENU if menu == "Hamming" else ldpc_menu()
    if mode == "Known p":
        return profile_for(f"UEP {menu}", p), p
    if mode == "Two-way":
        d = design_point(p_hat)
        return allocate(full, table(d), PILOT_BUDGET), d
    return allocate(full, table(P_WORST)), P_WORST


def send(image, profile, u, p):
    """Encode every kept plane, flip bits where u < p, return the coded words per plane."""
    planes = to_planes(image)
    words, start = {}, 0
    for i, code in enumerate(profile):
        if code.name == "Drop":
            continue
        x = code.encode(planes[i])
        words[i] = x ^ (u[start:start + x.size] < p)
        start += x.size
    return words, start


def receive(image, profile, words, p_dec):
    planes = to_planes(image)
    out = np.zeros_like(planes)
    previous_dropped = False
    for i, code in enumerate(profile):
        if code.name == "Drop":
            out[i] = 0 if previous_dropped else 1        # middle of the missing range
            previous_dropped = True
            continue
        previous_dropped = False
        out[i] = code.decode(words[i], p_dec)
    return to_image(out, image.shape), out


def failed_checks(profile, words):
    """Fraction of failed checks and the degree of each check, over all LDPC blocks."""
    failed, degrees = [], []
    for i, code in words.items():
        c = profile[i]
        if not c.name.startswith("LDPC"):
            continue
        y = code.reshape(-1, c.n).astype(np.float32)
        s = (y @ c.H.T.astype(np.float32)).astype(np.int64) & 1
        failed.append(s.reshape(-1))
        degrees.append(np.tile(c.H.sum(1), len(y)))
    return np.concatenate(failed), np.concatenate(degrees)


def job(a):
    menu, mode, p, trial = a
    image = np.array(Image.open(ROOT / "images" / f"{IMAGE}.png"))
    rng_pilot = np.random.default_rng([SEED, int(p * 1e6), trial, 0])
    rng_frame = np.random.default_rng([SEED, int(p * 1e6), trial, 1])
    pilot_errors = rng_pilot.random(N_PILOT) < p          # same training frame for every scheme
    u = rng_frame.random(int(BUDGET) * image.size)        # same frame noise for every scheme
    p_pilot = pilot_estimate(pilot_errors)
    profile, design = profile_and_design(menu, mode, p, p_pilot)
    words, sent = send(image, profile, u, p)
    p_blind = float("nan")
    if menu == "LDPC" and any(c.name.startswith("LDPC") for c in profile):
        p_blind = blind_estimate(*failed_checks(profile, words))
    p_dec = {"Known p": p, "Two-way": p_pilot, "One-way": p_blind}[mode]
    if menu == "Hamming":
        p_dec = p                                         # hard-decision decoders do not use p
    out, planes = receive(image, profile, words, p_dec)
    overhead = N_PILOT if mode == "Two-way" else 0
    assert sent + overhead <= int(BUDGET) * image.size
    wrong = (planes != to_planes(image)).mean(axis=1)
    mse = float(np.mean((image.astype(float) - out) ** 2))
    return dict(menu=menu, mode=mode, p=p, trial=trial, p_pilot=p_pilot, p_blind=p_blind,
                p_design=design, p_decoder=p_dec, bits_image=sent, bits_total=sent + overhead,
                ber=float(wrong.mean()), msb_ber=float(wrong[:3].mean()), mse=mse,
                psnr=psnr(image, out), ssim=ssim(image, out),
                profile="|".join(c.name for c in profile))


def plan(quick):
    trials = 2 if quick else 30
    jobs = [(m, mode, p, t) for p in P_TRUE for m in MENUS for mode in MODES for t in range(trials)]
    return sorted(jobs, key=lambda j: (j[0] != "LDPC", -j[2]))


if __name__ == "__main__":
    quick = "--quick" in sys.argv
    jobs = plan(quick)
    path = OUT / ("quick.csv" if quick else "trials.csv")
    start = time.time()
    fields = ["menu", "mode", "p", "trial", "p_pilot", "p_blind", "p_design", "p_decoder",
              "bits_image", "bits_total", "ber", "msb_ber", "mse", "psnr", "ssim", "profile"]
    with Pool() as pool, open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        for i, row in enumerate(pool.imap_unordered(job, jobs, chunksize=1), 1):
            w.writerow(row)
            if i % 50 == 0 or i == len(jobs):
                f.flush()
                print(f"{i}/{len(jobs)}  {time.time() - start:.0f} s", flush=True)
    msg = f"{len(jobs)} transmissions in {time.time() - start:.0f} s -> {path}"
    print(msg)
    (OUT / "run_log.txt").write_text(msg + "\n")

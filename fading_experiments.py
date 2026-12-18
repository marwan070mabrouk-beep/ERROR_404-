"""Experiment E7: does UEP still work on a fading link with burst errors?

python fading_experiments.py            full run  -> results/fading/trials.csv
python fading_experiments.py --quick    2 trials  -> results/fading/quick.csv

Three channels with the SAME average error rate p:
  BSC        independent errors (the model of the paper)
  GE         Gilbert-Elliott bursts, bits sent in their natural order
  GE+IL      the same bursts, bits sent through an image-wide interleaver
Within one trial every scheme sees the same error pattern, and GE and GE+IL
see the same bursts, so differences come only from the coding and the order.
The receiver decodes with the average p: it does not know where the fades are.
Separate from experiments.py and drone_experiments.py; their results are not touched.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import csv
import sys
import time
from multiprocessing import Pool
import numpy as np
from PIL import Image
from channels import GilbertElliott, interleave_errors
from drone_experiments import profile_for
from uep import BUDGET, PLANES, ROOT, psnr, ssim, to_image, to_planes

SEED = 20261218
IMAGE = "flood"                                     # drone disaster image (Section 7.7)
P_FADE = [0.005, 0.01, 0.02, 0.05, 0.10]
BURST = 100                                         # mean fade length in bits
BURST_SWEEP = [10, 100, 1000, 10000]                # at p = 0.05
METHODS = ["Uncoded", "Hamming", "UEP Hamming", "LDPC(896,512)", "UEP LDPC"]
CHANNELS = ["BSC", "GE", "GE+IL"]
OUT = ROOT / "results" / "fading"
OUT.mkdir(parents=True, exist_ok=True)


def transmit_with(image, profile, p, errors):
    """Like uep.transmit, but the channel is a given error pattern over the whole stream."""
    planes = to_planes(image)
    out = np.zeros_like(planes)
    coded, where, previous_dropped = [], [], False
    for i, code in enumerate(profile):
        if code.name == "Drop":
            out[i] = 0 if previous_dropped else 1     # middle of the missing range
            previous_dropped = True
            continue
        previous_dropped = False
        coded.append(code.encode(planes[i]))
        where.append(i)
    x = np.concatenate(coded)
    y = x ^ errors[:x.size]
    start = 0
    for i, c in zip(where, coded):
        out[i] = profile[i].decode(y[start:start + c.size], p)
        start += c.size
    return to_image(out, image.shape), out, x.size


def noise(channel, p, burst, trial, n):
    """Error pattern of length n. GE and GE+IL share the same bursts."""
    rng = np.random.default_rng([SEED, int(p * 1e6), burst, trial, channel == "BSC"])
    if channel == "BSC":
        return rng.random(n) < p, 0.0
    e, bad = GilbertElliott(p, burst).errors(n, rng)
    return e, float(bad.mean())


def job(a):
    method, channel, p, burst, trial = a
    image = np.array(Image.open(ROOT / "images" / f"{IMAGE}.png"))
    profile = profile_for(method, p)                 # designed for the average p
    n_max = int(BUDGET) * image.size
    e, fade_share = noise(channel, p, burst, trial, n_max)
    sent = sum(c.encode(np.zeros(image.size, np.uint8)).size for c in profile)
    e = e[:sent]
    if channel == "GE+IL":
        e = interleave_errors(e)
    out, planes, sent2 = transmit_with(image, profile, p, e)
    assert sent2 == sent <= n_max
    wrong = (planes != to_planes(image)).mean(axis=1)
    mse = float(np.mean((image.astype(float) - out) ** 2))
    if trial == 0 and p == 0.05 and burst == BURST:
        name = method.replace(" ", "_").replace("(", "").replace(")", "").replace(",", "_")
        Image.fromarray(out.astype(np.uint8)).save(OUT / "recon" / f"{name}_{channel.replace('+', '_')}.png")
    row = dict(method=method, channel=channel, p=p, burst=burst, trial=trial, bits_sent=sent,
               channel_error_rate=float(e.mean()), fade_share=fade_share,
               ber=float(wrong.mean()), msb_ber=float(wrong[:3].mean()), mse=mse,
               psnr=psnr(image, out), ssim=ssim(image, out),
               profile="|".join(c.name for c in profile))
    row.update({f"ber_plane{q}": float(wrong[i]) for i, q in enumerate(PLANES)})
    return row


def plan(quick):
    trials = 2 if quick else 30
    jobs = [(m, ch, p, BURST, t) for p in P_FADE for ch in CHANNELS for m in METHODS
            for t in range(trials)]
    jobs += [(m, ch, 0.05, b, t) for b in BURST_SWEEP if b != BURST for ch in ("GE", "GE+IL")
             for m in METHODS for t in range(trials)]
    # slowest jobs (long LDPC on bad channels) first, so the pool stays busy
    return sorted(jobs, key=lambda j: ("LDPC" not in j[0], -j[2]))


if __name__ == "__main__":
    quick = "--quick" in sys.argv
    (OUT / "recon").mkdir(exist_ok=True)
    jobs = plan(quick)
    path = OUT / ("quick.csv" if quick else "trials.csv")
    start = time.time()
    with Pool() as pool, open(path, "w", newline="") as f:
        fields = ["method", "channel", "p", "burst", "trial", "bits_sent", "channel_error_rate",
                  "fade_share", "ber", "msb_ber", "mse", "psnr", "ssim", "profile"] + \
                 [f"ber_plane{q}" for q in PLANES]
        w = csv.DictWriter(f, fields)
        w.writeheader()
        for i, row in enumerate(pool.imap_unordered(job, jobs, chunksize=1), 1):
            w.writerow(row)
            if i % 50 == 0 or i == len(jobs):
                f.flush()
                print(f"{i}/{len(jobs)}  {time.time() - start:.0f}s", flush=True)

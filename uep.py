"""Bit-plane image transmission with equal or unequal error protection (UEP).

A pixel is 8 bits. A wrong bit in plane q (q=7 is the MSB) changes the pixel by
2^q, so it adds 4^q to the squared error. Equal protection ignores this. UEP
spends the same number of transmitted bits where an error hurts the most.

A "profile" is a list of 8 codes, one per bit-plane, MSB first.
"""
from fractions import Fraction
import json
from pathlib import Path
import numpy as np
from codes import Drop, Hamming74, LDPC, Repetition, UEP_LDPC, Uncoded

ROOT = Path(__file__).resolve().parent
PLANES = range(7, -1, -1)                 # MSB first
BUDGET = Fraction(14)                     # transmitted bits per pixel = 8 * 7/4
P_GRID = [0.001, 0.005, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.10, 0.12, 0.15]

HAMMING_MENU = [Drop(), Uncoded(), Hamming74(), Repetition(3), Repetition(5)]


def ldpc_menu():
    return [Drop(), Uncoded()] + [LDPC(n, k) for n, k in UEP_LDPC]


# ------------------------------------------------------------- image <-> planes

def to_planes(image):
    return np.unpackbits(image.reshape(-1, 1), axis=1).T.copy()      # 8 x pixels


def to_image(planes, shape):
    return np.packbits(planes.T, axis=1).reshape(shape)


# ------------------------------------------------------------- allocation

def allocate(menu, ber, budget=BUDGET):
    """Choose one code per plane to minimise sum_q 4^q * BER_q within the budget.

    Exact dynamic programming. State = budget used so far (in quarter bits).
    ber: dictionary code name -> bit error rate at the design channel.
    """
    best = {0: (0.0, [])}
    for q in PLANES:
        new = {}
        for used, (cost, chosen) in best.items():
            for code in menu:
                u = used + int(code.expansion * 4)
                if u > budget * 4:
                    continue
                c = cost + 4**q * ber[code.name]
                if u not in new or c < new[u][0]:
                    new[u] = (c, chosen + [code])
        best = new
    return min(best.values(), key=lambda v: v[0])[1]


def predicted_mse(image, profile, ber):
    """Expected MSE for independent planes: variance part + squared mean part."""
    planes = to_planes(image).astype(float)
    bias = np.zeros(planes.shape[1])
    mse = 0.0
    sent = [c.name != "Drop" for c in profile]
    for i, q in enumerate(PLANES):
        if sent[i]:
            b = ber[profile[i].name]
            mse += 4**q * b * (1 - b)
            bias += (1 - 2 * planes[i]) * 2**q * b
        else:
            first = i == 0 or sent[i - 1]
            bias += ((1 if first else 0) - planes[i]) * 2**q
    return mse + float(np.mean(bias**2))


# ------------------------------------------------------------- transmission

def transmit(image, profile, p, rng):
    """Send the image plane by plane over a BSC. Returns image, planes, bits sent."""
    planes = to_planes(image)
    out, sent = np.zeros_like(planes), 0
    previous_dropped = False
    for i, code in enumerate(profile):
        if code.name == "Drop":
            out[i] = 0 if previous_dropped else 1     # middle of the missing range
            previous_dropped = True
            continue
        previous_dropped = False
        x = code.encode(planes[i])
        y = x ^ (rng.random(x.size) < p)
        out[i] = code.decode(y, p)
        sent += x.size
    return to_image(out, image.shape), out, sent


# ------------------------------------------------------------- metrics

def psnr(a, b):
    mse = np.mean((a.astype(float) - b.astype(float))**2)
    return float("inf") if mse == 0 else float(10 * np.log10(255**2 / mse))


def _blur(x, sigma=1.5, r=5):
    k = np.exp(-np.arange(-r, r + 1)**2 / (2 * sigma**2))
    k /= k.sum()
    for axis in (0, 1):
        x = np.apply_along_axis(np.convolve, axis, x, k, "valid")
    return x


def ssim(a, b):
    """Gaussian-window SSIM (sigma 1.5, 11x11), Wang et al. 2004."""
    a, b = a.astype(float), b.astype(float)
    ma, mb = _blur(a), _blur(b)
    va, vb = _blur(a * a) - ma**2, _blur(b * b) - mb**2
    cov = _blur(a * b) - ma * mb
    c1, c2 = 2.55**2, 7.65**2
    return float(np.mean((2 * ma * mb + c1) * (2 * cov + c2)
                         / ((ma**2 + mb**2 + c1) * (va + vb + c2))))


# ------------------------------------------------------------- BER tables

def hamming_ber(p):
    return {c.name: c.ber(p) for c in HAMMING_MENU}


def ldpc_ber(p):
    """Measured by calibrate.py with seeds that are separate from the experiments."""
    table = json.loads((ROOT / "results" / "ldpc_calibration.json").read_text())
    return {"Drop": 0.5, "Uncoded": p, **table[f"{p:g}"]}

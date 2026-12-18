"""Run: python test_simulation.py   (checks the simulator before trusting it)"""
from itertools import product
import numpy as np
from PIL import Image
from codes import EQUAL_RATE, LDPC, UEP_LDPC, Hamming74, Repetition
from uep import (BUDGET, HAMMING_MENU, PLANES, ROOT, allocate, hamming_ber,
                 predicted_mse, to_image, to_planes, transmit)

rng = np.random.default_rng(0)
image = np.array(Image.open(ROOT / "images" / "mars.png"))

assert (to_image(to_planes(image), image.shape) == image).all()
print("PASS  image -> bit planes -> image is exact")

h = Hamming74()
for m in product((0, 1), repeat=4):
    c = h.encode(np.array(m, np.uint8))
    for j in range(7):
        r = c.copy(); r[j] ^= 1
        assert tuple(h.decode(r)) == m
print("PASS  Hamming corrects all 16 x 7 single errors")

for n, k in dict.fromkeys(EQUAL_RATE + UEP_LDPC):
    code = LDPC(n, k)
    b = rng.integers(0, 2, k * 16, dtype=np.uint8)
    x = code.encode(b)
    assert not ((x.reshape(-1, n).astype(int) @ code.H.T) & 1).any()
    share = code.H.T.astype(int) @ code.H
    np.fill_diagonal(share, 0)
    assert share.max() <= 1
    assert (code.decode(x, 0.01) == b).all()
print("PASS  every LDPC code: H c^T = 0, no 4-cycles, noiseless decoding")

for code in (h, Repetition(3), Repetition(5)):
    b = rng.integers(0, 2, 2_000_000, dtype=np.uint8)
    x = code.encode(b)
    got = (code.decode(x ^ (rng.random(x.size) < 0.05), 0.05) != b).mean()
    assert abs(got / code.ber(0.05) - 1) < 0.05
print("PASS  Hamming and repetition BER agree with exact theory")

for p in (0.01, 0.05, 0.1):
    ber = hamming_ber(p)
    best = min(sum(4**q * ber[c.name] for q, c in zip(PLANES, o))
               for o in product(HAMMING_MENU, repeat=8) if sum(c.expansion for c in o) <= BUDGET)
    o = allocate(HAMMING_MENU, ber)
    assert abs(sum(4**q * ber[c.name] for q, c in zip(PLANES, o)) - best) < 1e-9
print("PASS  allocator equals brute force over all 390,625 profiles")

o = allocate(HAMMING_MENU, hamming_ber(0.05))
runs = [transmit(image, o, 0.05, rng) for _ in range(20)]
assert all(r[2] <= 917504 for r in runs)
mse = np.mean([np.mean((image.astype(float) - r[0])**2) for r in runs])
assert abs(mse / predicted_mse(image, o, hamming_ber(0.05)) - 1) < 0.05
print("PASS  UEP stays within 917,504 bits and its MSE matches the prediction")

from channels import GilbertElliott, interleave_errors
for p in (0.01, 0.05, 0.1):
    ge = GilbertElliott(p, burst=100)
    e, bad = ge.errors(4_000_000, rng)
    starts = np.flatnonzero(np.diff(bad.astype(int)) == 1)
    ends = np.flatnonzero(np.diff(bad.astype(int)) == -1)
    runs = (ends[ends > starts[0]][:len(starts) - 1] - starts[:len(starts) - 1]).mean()
    assert abs(e.mean() / p - 1) < 0.05 and abs(runs / 100 - 1) < 0.1
print("PASS  Gilbert-Elliott: average error rate equals p, mean fade length 100 bits")

from fading_experiments import transmit_with
e = rng.random(917504) < 0.05
il = interleave_errors(e)
assert il.sum() == e.sum() and (il != e).any()
for o in ([Hamming74()] * 8, allocate(HAMMING_MENU, hamming_ber(0.05))):
    out, _, sent = transmit_with(image, o, 0.05, np.zeros(917504, bool))
    ref, _, sent_ref = transmit(image, o, 0.0, rng)
    assert (out == ref).all() and sent == sent_ref <= 917504
print("PASS  interleaver keeps the number of errors; error-free stream matches the BSC transmitter")

from estimation_experiments import (N_PILOT, PILOT_BUDGET, blind_estimate, design_point,
                                    failed_checks, pilot_estimate)
from codes import LDPC
c = LDPC(1024, 512)
for p in (0.01, 0.05, 0.1):
    x = c.encode(rng.integers(0, 2, 65536).astype(np.uint8))
    y = x ^ (rng.random(x.size) < p)
    assert abs(blind_estimate(*failed_checks([c], {0: y})) / p - 1) < 0.05
    assert abs(pilot_estimate(rng.random(N_PILOT) < p) / p - 1) < 4 * ((1 - p) / (N_PILOT * p)) ** 0.5
assert design_point(0.05) == 0.05 and design_point(0.0501) == 0.06 and design_point(0.3) == 0.15
assert PILOT_BUDGET * image.size + N_PILOT <= 917504
print("PASS  blind and pilot estimates of p; design point rounds up; pilots fit in the budget")

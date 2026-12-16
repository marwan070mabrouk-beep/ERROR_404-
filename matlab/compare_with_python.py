"""Cross-check of the MATLAB implementation (matlab/UEP_Simulation.m) with the Python package.

python matlab/compare_with_python.py      (run from the repository folder, about 1 minute)

Same scheme as the MATLAB script: repetition-3 on the three MSB planes, five planes
uncoded (14 bits/pixel), and uncoded transmission (8 bits/pixel), Mars image.
Python runs 100 trials per p; the MATLAB script runs one. The exact theory is
equation (11) of the paper (uep.predicted_mse).
"""
import csv
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from codes import Repetition, Uncoded           # noqa: E402
from uep import ROOT, predicted_mse, transmit   # noqa: E402

MATLAB = {(r["p"], s): float(r[f"PSNR_{s}"])
          for r in csv.DictReader(open(ROOT / "matlab" / "results" / "UEP_vs_Uncoded.csv"))
          for s in ("UEP", "Uncoded")}
image = np.array(Image.open(ROOT / "images" / "mars.png"))
PROFILES = {"UEP": [Repetition(3)] * 3 + [Uncoded()] * 5, "Uncoded": [Uncoded()] * 8}

print(f"{'scheme':8} {'p':>5} {'MATLAB 1 run':>13} {'Python mean':>12} {'Python single runs':>19} {'theory':>7}")
for scheme, profile in PROFILES.items():
    for p in (0.01, 0.05, 0.10):
        mse = []
        for t in range(100):
            out, _, _ = transmit(image, profile, p, np.random.default_rng([99, int(p * 1e4), t, len(scheme)]))
            mse.append(float(np.mean((image.astype(float) - out) ** 2)))
        db = 10 * np.log10(255**2 / np.array(mse))
        theory = predicted_mse(image, profile, {c.name: c.ber(p) for c in profile})
        print(f"{scheme:8} {p:5.2f} {MATLAB[f'{p:g}', scheme]:13.2f} {10 * np.log10(255**2 / np.mean(mse)):12.2f}"
              f" {db.min():9.2f} .. {db.max():5.2f} {10 * np.log10(255**2 / theory):7.2f}")

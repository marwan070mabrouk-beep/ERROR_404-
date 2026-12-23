# ERROR 404: Unequal error protection for image transmission over a BSC

## [📁 Open all project files on Google Drive](https://drive.google.com/drive/folders/1tM26WS1cDXtnQ1l9wGPY1tNcJpHAIN_0)
Final paper, poster, references and appendix. The code and results are on this page.

Every coded method sends at most 917,504 bits per 256 x 256 image (14 per pixel, rate 4/7).

Paper: `paper/ERROR404_Finalpaper_revised.pdf` (Word source: `paper/ERROR404_Finalpaper_revised.docx`). The earlier (1008,506) LDPC version of this repository is kept under the git tag `v1-original-paper`.

## Quick start (Windows, Python 3.10+)
| Double-click | What it does | Time |
|---|---|---|
| `START_DEMO.cmd` | Live window: choose image and p, press **Run** | about 6 s per run |
| `REPEAT_EXPERIMENT.cmd` | Repeats one experiment (E1 to E8) and prints it next to the paper's number | 10 to 40 s |
| `RUN_TESTS.cmd` | Checks the simulator (9 tests) | 1 to 3 min |
| `RUN_FULL_EXPERIMENT.cmd` | All 11,120 trials, then all figures | about 50 min |

Per-trial results (`trials.csv`) are not stored in the repository; each experiment script writes them again (every run is reproducible from its master seed), and the matching `*_figures.py` script then rebuilds the figures and summary tables in seconds. The summary tables used in the paper are stored in `results/`.

## Files
| File | Purpose |
|---|---|
| `codes.py` | Repetition, Hamming (7,4), LDPC construction, encoder and belief-propagation decoder |
| `uep.py` | Bit-planes, dynamic-programming UEP allocation, channel, PSNR, SSIM, MSE prediction |
| `run_me.py` | Short example: open it and press **Run** (equal protection against our plan) |
| `demo.py` | Live window |
| `repeat.py` | Repeats one experiment with the original functions and seeds |
| `test_simulation.py` | Correctness checks, run this first |
| `calibrate.py` | Measures the LDPC error-rate table used by the allocator |
| `experiments.py` | Full experiment, all cores (`--quick` for a short pass) |
| `figures.py` | Figures and `results/summary.csv` (from `results/trials.csv`) |
| `paper_figures.py` | The three explanatory figures of the paper: system diagram, Tanner graph, expected PSNR |
| `drone_experiments.py`, `drone_figures.py` | Drone / disaster case study (E6), results in `results/drone/` |
| `channels.py`, `fading_experiments.py`, `fading_figures.py` | Burst errors: Gilbert–Elliott fading channel and image-wide interleaver (E7), results in `results/fading/` |
| `estimation_experiments.py`, `estimation_figures.py` | Unknown p: pilots with feedback, or a worst-case profile with a blind estimate (E8), results in `results/estimation/` |
| `matlab/` | Independent MATLAB implementation of fixed UEP and uncoded transmission, its results, and `compare_with_python.py` |
| `paper/` | The final paper, PDF and Word |
| `results/` | Summary tables with 95% bootstrap intervals (`summary.csv` per study), `ldpc_calibration.json` (LDPC error-rate table of the allocator), all figures and image grids |

## Assumptions
- The adaptive UEP profile and the LDPC decoder both know p. The fixed profile is designed once at p = 0.05.
- The choice of code per plane (8 small numbers) is assumed known to the receiver and is not counted in the bits.
- Dropped planes are replaced by the middle of the missing range.
- Bits are sent plane by plane, so results differ slightly from the earlier row-by-row experiment.
- LDPC (28,16) is the matrix of the earlier equal-rate experiment, unchanged.

NASA/JPL-Caltech image PIA24428 (mars), prepared as 256 x 256 grayscale. Other images come from scikit-image's sample data.

## Results to quote (mars image, 100 trials, full table in `results/summary.csv`)
| p | Hamming equal | Hamming UEP | LDPC (896,512) equal | LDPC UEP |
|---|---|---|---|---|
| 0.02 | 29.46 dB | 36.78 dB | > 65 dB | > 65 dB |
| 0.05 | 21.88 dB | 30.00 dB | 30.08 dB | 49.10 dB |
| 0.10 | 16.54 dB | 24.20 dB | 14.90 dB | 37.79 dB |

Limits to state in the paper: UEP raises the total payload BER and gives up exact recovery at high p.
Part of the LDPC gain comes from adapting the rate and dropping low planes: against the best single-code
profile (20 trials) the UEP advantage at p = 0.05 is 3.6 dB for LDPC and 4.4 dB for Hamming.
Below p = 0.02 the long LDPC code needs no UEP. Its allocation there only reflects ties in the error table.

## Drone / disaster case study (E6)
A drone sends a 256 x 256 grayscale thumbnail of a disaster area over a one-way noisy link.
Three aerial images (`images/flood.png`, `collapse.png`, `fire.png`; sources and licenses in
`images/DRONE_IMAGE_SOURCES.md`), seven schemes, p in {0, 0.001, 0.0025, 0.005, 0.01, 0.02, 0.05, 0.10},
100 trials per point, and the same channel noise for every scheme in a trial.

```
python drone_experiments.py      # about 30 min, writes results/drone/trials.csv
python drone_figures.py          # tables summary_<image>.csv, psnr_vs_p.png, ssim_vs_p.png, image grids
```

Flood image, PSNR in dB (full tables in `results/drone/summary_<image>.csv`):

| p | Hamming (7,4) | LDPC (28,16) | UEP fixed, Rep-3 on 3 MSBs | LDPC (896,512) | UEP adaptive, LDPC |
|---|---|---|---|---|---|
| 0.0025 | 47.1 | 50.1 | 47.1 | error-free | 59.6 |
| 0.05 | 21.9 | 21.7 | 25.8 | 29.9 | 48.6 |
| 0.10 | 16.6 | 16.0 | 20.2 | 15.0 | 38.1 |

Hamming and the fixed UEP profile cross at p = 0.0025, as predicted (p* = 0.0026).
The flood image is CC BY 2.0 (U.S. Department of Agriculture, Wikimedia Commons); credit it when reusing.

## Burst errors and fading (E7)
A real drone link fades, so errors come in bursts. E7 replaces the BSC with a Gilbert–Elliott channel
at the same average p (fades flip half of the bits, the good state has 0.1 p, mean fade 100 bits) and
compares no interleaver with an image-wide pseudo-random interleaver. Flood image, five schemes,
p in {0.005, 0.01, 0.02, 0.05, 0.10}, and at p = 0.05 mean fades of 10, 100, 1000 and 10,000 bits; 30 trials per point.

```
python fading_experiments.py     # about 11 min, writes results/fading/trials.csv
python fading_figures.py         # summary.csv, fig_fading_psnr.png, fig_fading_burst.png, fig_fading_grid.png
```

PSNR in dB at p = 0.05 (BSC / fading without interleaver / fading with interleaver):

| Hamming (7,4) | UEP adaptive, Hamming | LDPC (896,512) | UEP adaptive, LDPC |
|---|---|---|---|
| 21.9 / 18.2 / 22.0 | 30.0 / 18.4 / 30.2 | 29.6 / 19.2 / 30.4 | 49.3 / 23.0 / 49.2 |

Without an interleaver every scheme falls close to uncoded transmission (17.8 dB). With it, the BSC results
return within 0.8 dB and the UEP gains remain. Very long fades (10,000 bits) still lower UEP with LDPC to 35.3 dB.

## Unknown channel: learning p (E8)
The other experiments assume that both ends know p. E8 simulates two realistic links. **Two-way:** the drone first
sends 8,192 known pilot bits, the ground station counts the errors and replies with a 4-bit index of the next
design point at or above its estimate; both ends then run the same allocator (no profile header), and the pilots
come out of the image budget (13.75 instead of 14 bits per pixel). **One-way:** no feedback, so the profile is
designed for p = 0.10, and the receiver estimates p blindly from the fraction of failed LDPC parity checks.
Flood image, Adaptive DP-UEP with both menus, p in {0.005, 0.01, 0.02, 0.03, 0.05, 0.08, 0.10}, 30 trials per point.

```
python estimation_experiments.py   # about 6 min, writes results/estimation/trials.csv
python estimation_figures.py       # summary.csv, fig_estimation.png
```

PSNR in dB (p known / two-way / one-way):

| Menu | p = 0.005 | p = 0.05 | p = 0.10 |
|---|---|---|---|
| Hamming | 45.3 / 44.4 / 34.7 | 30.0 / 30.0 / 30.1 | 24.2 / 23.7 / 24.2 |
| LDPC | 81.0 / 81.0 / 45.3 | 49.4 / 47.0 / 40.7 | 38.2 / 34.0 / 38.2 |

The pilot estimate has a relative error of 3–16 % (as predicted by the binomial law); the blind estimate is
about ten times more accurate. Learning p costs at most 0.9 dB with the Hamming menu and 2.4–4.2 dB with LDPC
at high noise; the one-way mode gives up quality at low noise but never collapses (38–45 dB with LDPC).

## Independent MATLAB check
`matlab/UEP_Simulation.m` was written separately in MATLAB by a team member. It sends the Mars image
with fixed UEP (repetition-3 on the three MSB planes, five planes uncoded) and uncoded, one run per p
(seed 1), and compares with the theory. Its outputs are in `matlab/results/`
(put `PIA24428.png` in the MATLAB current folder to re-run it).
`python matlab/compare_with_python.py` repeats the same scheme with 100 Python trials:

| Scheme | p | MATLAB (1 run) | Python (mean of 100) | Python single runs | Theory |
|---|---|---|---|---|---|
| Fixed UEP | 0.01 | 38.70 | 38.25 | 37.04 - 39.34 | 38.21 |
| Fixed UEP | 0.05 | 25.81 | 25.78 | 25.39 - 26.12 | 25.76 |
| Fixed UEP | 0.10 | 20.23 | 20.13 | 19.94 - 20.30 | 20.13 |
| Uncoded | 0.01 | 24.65 | 24.75 | 24.50 - 25.09 | 24.75 |
| Uncoded | 0.05 | 17.72 | 17.81 | 17.66 - 17.97 | 17.79 |
| Uncoded | 0.10 | 14.88 | 14.83 | 14.74 - 14.93 | 14.83 |

PSNR in dB. Every MATLAB run lies inside the range of the Python single runs.

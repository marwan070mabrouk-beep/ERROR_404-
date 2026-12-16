# ERROR 404: Unequal error protection for image transmission over a BSC

Every coded method sends at most 917,504 bits per 256 x 256 image (14 per pixel, rate 4/7).

Paper: `paper/ERROR_404_UEP_paper.docx`. The earlier (1008,506) LDPC version of this repository is kept under the git tag `v1-original-paper`.

## Quick start (Windows, Python 3.10+)
| Double-click | What it does | Time |
|---|---|---|
| `START_DEMO.cmd` | Live window: choose image and p, press **Run** | about 6 s per run |
| `RUN_TESTS.cmd` | Checks the simulator (6 tests) | about 1 min |
| `RUN_FULL_EXPERIMENT.cmd` | All 11,120 trials, then all figures | about 50 min |

Figures and the summary table can be rebuilt from the stored results in seconds: `python figures.py`.

## Files
| File | Purpose |
|---|---|
| `codes.py` | Repetition, Hamming (7,4), LDPC construction, encoder and belief-propagation decoder |
| `uep.py` | Bit-planes, optimal UEP allocation, channel, PSNR, SSIM, MSE prediction |
| `demo.py` | Live window |
| `test_simulation.py` | Correctness checks, run this first |
| `calibrate.py` | Measures the LDPC error-rate table used by the allocator |
| `experiments.py` | Full experiment, all cores (`--quick` for a short pass) |
| `figures.py` | Figures and `results/summary.csv` |
| `drone_experiments.py`, `drone_figures.py` | Drone / disaster case study (E6), results in `results/drone/` |
| `paper/` | The paper (Word) |
| `results/` | `trials.csv` (every trial), `summary.csv`, `ldpc_calibration.json`, `figures/` |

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

Flood image, PSNR in dB (full tables in `results/drone/`, summary in `results/drone/DRONE_RESULTS.md`):

| p | Hamming (7,4) | LDPC (28,16) | UEP fixed, Rep-3 on 3 MSBs | LDPC (896,512) | UEP adaptive, LDPC |
|---|---|---|---|---|---|
| 0.0025 | 47.1 | 50.1 | 47.1 | error-free | 59.6 |
| 0.05 | 21.9 | 21.7 | 25.8 | 29.9 | 48.6 |
| 0.10 | 16.6 | 16.0 | 20.2 | 15.0 | 38.1 |

Hamming and the fixed UEP profile cross at p = 0.0025, as predicted (p* = 0.0026).
The flood image is CC BY 2.0 (U.S. Department of Agriculture, Wikimedia Commons); credit it when reusing.

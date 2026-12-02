# Mars image error-correction simulation

This package runs the experiment described in **“A Reproducible Simulation of Uncoded, Hamming, and Educational LDPC Image Transmission over a Binary Symmetric Channel.”** It contains the *exact prepared reference image* and LDPC parity-check matrix from the paper's reproducibility archive. Their SHA-256 values and the matrix rank are checked before every run. The original archived trial CSV is under `paper_records/`; new observations go to `outputs/`.

The supplied manuscript is included at `paper/finaldraft.docx`. The original 2048×1536 rendition is included too. Run `python verify_preprocessing.py` to check that grayscale conversion, centered crop, and Lanczos resize reproduce the reference pixels.

## Easiest Windows route

1. Extract the ZIP completely. Open the extracted `mars_paper_simulation` directory.
2. Double-click `01_DEMO_WINDOWS.cmd`. It will install dependencies into a local `.venv`, run one trial at p=0, 0.01, and 0.05 for each method, and produce `outputs/demo_report/summary.csv` and plots. Internet access is needed for the first install. Keep the window open to see progress.
3. To repeat the same run, double-click `01_DEMO_WINDOWS.cmd` again; it creates a fresh output filename if the original exists, so old results are retained.
4. For all paper conditions and 100 trials per nonzero condition, double-click `02_FULL_WINDOWS.cmd`. **The full LDPC sweep can take hours or longer depending on the computer.** Interrupted runs can be resumed with the exact same configuration using `--restart` (see below).

Python **3.10+** is supported; on Windows the launcher tries `py -3` first and then `python`. No particular minor release such as 3.12 is required. Python 3.10 installs compatible versions of NumPy, Pillow and scikit-image; Python 3.11+ installs the paper's reported versions. If automatic package installation fails, run `py -3 -m venv .venv` and `.venv\Scripts\python.exe -m pip install -r requirements.txt` in this extracted folder.
The Python 3.10 fallback may change some trial outcomes compared with the reported software versions, so byte-for-byte identity across all 1,503 trials is not promised there.

## Terminal route (Windows, macOS, Linux)

From inside the extracted folder:

```bash
python -m venv .venv
# Windows: .venv\Scripts\python -m pip install -r requirements.txt
# macOS/Linux: .venv/bin/python -m pip install -r requirements.txt
python run.py
python report.py outputs/demo.csv
```

Run full: `python run.py --full` then `python report.py outputs/full.csv`. If interrupted, run `python run.py --full --restart`; completed CSV rows are checked and skipped. For a shorter but useful sweep: `python run.py --trials 3 --p 0 .001 .005 .01 .02 .05 --output outputs/pilot.csv` and `python report.py outputs/pilot.csv`. To rerun **only LDPC p=0.05**: `python run.py --p .05 --methods ldpc --trials 100 --output outputs/ldpc_p005.csv`.

To inspect the **archived paper results without re-running the simulation**, run:

```bash
python report.py paper_records/final_bsc_metrics_restartable.csv --out outputs/paper_archive_report
```

Archived rows are never presented as newly simulated observations. The report calculates pooled BER and PSNR from trial-level counts/MSE, mean SSIM, native BLER, image failure rates with exact binomial intervals, and LDPC iteration/nonconvergence statistics. The paper's BER bootstrap intervals use 2,000 resamples and are not recalculated by this report. Rates, padding, and overhead are preserved per configuration.

## Method-to-code map

| Paper specification | Implementation |
| --- | --- |
| 256×256 grayscale, row-major, most-significant bit first | `data/reference.png`, `simulate_bsc.py:load_bits/bits_to_image` |
| Hamming (7,4), systematic parity-last; syndrome decoding | `hamming74.py` |
| 504×1008 regular (3,6) H, rank 502, k=506; null-space free-coordinate encoding | `ldpc.py`, `metadata/` |
| BSC independent Bernoulli flips at fixed p; master seed 20261125 | `simulate_bsc.py:bsc`, `run.py:seed_for` |
| Flooding log-domain sum-product, BSC LLR, 50 iterations, syndrome stopping | `ldpc.py:belief_propagation_decode` |
| 100 trials per nonzero p, one p=0 validation per method | `run.py --full` |
| BER over original 524,288 payload bits, excluding 434 LDPC padding bits | `simulate_bsc.py:run_trial` |
| Image failure, pooled-MSE PSNR, mean Gaussian-weighted SSIM | `simulate_bsc.py:image_metrics`, `report.py` |

## What to expect

The paper's archived 100-trial results give p=0.05 LDPC BER 4.934×10⁻⁵ and 27/100 exact recoveries. One demonstration trial will usually give different summary values; 1/1 does not estimate an image failure probability. A zero BER in the finite experiment means **zero observed errors**, not guaranteed perfect transmission. Hamming and LDPC use unequal transmission budgets (917,504 vs. 1,045,296 bits per image), so their performance here cannot rank the code families at equal rate or energy. This is an educational BSC experiment, not a physical Mars radio link.

For a defense presentation, start with `01_DEMO_WINDOWS.cmd`, then open `outputs/demo_report/summary.csv` and plots. Use `paper_records/` and run the report command above for the full paper tables. Each new trial is appended as a CSV row, so a long run can be resumed. `decoder_time_seconds` in the original code measures the whole trial pipeline, including encoding/channel work; it is **not** decoder-only timing.

## Provenance and integrity

Prepared PNG SHA-256: `ac29ede9c11b8500e511f0dadabefd40c3f9de01681ae16acc7fce00d5440de6`. LDPC H uint8 row-major bytes SHA-256: `7f99c987293300245ee3d28c5a81c389968b3d68b3bd104a516ce2f0df4c398e`. The source modules and archived trial records were taken from the reproducibility package referenced by the supplied manuscript; `run.py`, `report.py`, the launchers and this README provide the simpler rerun interface. To compare individual random trials exactly across platforms, use the package versions listed in `requirements.txt`; library RNG or floating point changes can alter borderline BP convergence and SSIM.

Validation performed while assembling this package: the image and matrix hashes match the paper; H has shape (504,1008), rank 502 and k=506; preprocessing produced identical reference pixels; all nine newly generated demonstration trial rows matched the corresponding archived records for seed, channel flips, payload errors, wrong blocks, LDPC iterations/nonconvergence, MSE, SSIM, and exact recovery. The report reproduced p=0.05 LDPC BER 4.93431×10⁻⁵, PSNR ≈47.9 dB, SSIM 0.9981, and 27/100 exact recoveries from archived trial data. The full sweep was not rerun while assembling the package.

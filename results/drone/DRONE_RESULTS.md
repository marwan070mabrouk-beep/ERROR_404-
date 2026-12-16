# Drone / disaster case study: results

Run: `python drone_experiments.py` then `python drone_figures.py` (about 29 min on this laptop).
Images: `images/flood.png`, `collapse.png`, `fire.png` (sources and licenses in `images/DRONE_IMAGE_SOURCES.md`).
100 trials per nonzero p (1 at p = 0). In each trial every scheme sees the same channel noise stream.
All schemes send 14 bits/pixel (917,504 bits), except Uncoded (8 bits/pixel) and the adaptive UEP
profiles, which may send fewer bits when that is already optimal.

## Key numbers (flood; collapse and fire agree within about 1 dB, see summary_*.csv)

| p | Uncoded | Hamming (7,4) | LDPC (28,16) | UEP fixed Rep-3 | LDPC (896,512) | UEP adaptive LDPC |
|---|---|---|---|---|---|---|
| 0.0025 | 30.8 | 47.1 | 50.1 | 47.1 | error-free | 59.6 |
| 0.01 | 24.8 | 35.3 | 36.8 | 38.3 | 111.5 | 66.5 |
| 0.05 | 17.8 | 21.9 | 21.7 | 25.8 | 29.9 | 48.6 |
| 0.10 | 14.9 | 16.6 | 16.0 | 20.2 | 15.0 | 38.1 |

PSNR in dB, from the mean MSE over all trials.

MSB-only BER (b7 b6 b5) at p = 0.05, flood: Hamming 1.9e-2, LDPC (28,16) 2.0e-2,
UEP fixed 7.3e-3, LDPC (896,512) 3.0e-3, UEP adaptive LDPC 2.6e-5.

## What the results show

1. p = 0: every scheme recovers every image exactly (sanity check passed).
2. Crossover between Hamming (7,4) and fixed UEP: at p = 0.0025 they are equal
   (47.06 vs 47.10 dB, flood), as the theory predicts (p* about 0.0026). Below it Hamming wins, above it UEP wins.
3. At p = 0.05, fixed UEP is about 3.9 dB better than Hamming and LDPC (28,16) at the same 14 bits/pixel,
   and its MSB error rate is about 2.7 times lower. The short LDPC (28,16) is no better than Hamming here.
4. The long LDPC (896,512) is error-free up to p = 0.01, but at p = 0.10 it collapses (15.0 dB, no better than
   uncoded). Adaptive UEP with the LDPC menu keeps 38 dB there and is the best scheme from p = 0.02 upward.

## Honest limits

- For p <= 0.01 the adaptive LDPC UEP is a little worse than equal LDPC (896,512) (for example 66.5 vs 111.5 dB at
  p = 0.01). Both are visually perfect, but the reason is real: the LDPC calibration cannot measure BER below
  about 5e-7, so at low p the allocator sees all LDPC codes as equally good and picks the cheapest one
  (it sends 786,432 bits instead of 917,504).
- Adaptive Hamming UEP drops the lowest planes at high p, so its payload BER is high even when its PSNR is the
  best of the Hamming family. PSNR, SSIM and MSB-only BER are the fair measures for it.
- "Same noise" means the same random stream; schemes with different code lengths map it onto different bits,
  so the error patterns are identical only bit-for-bit in the transmitted stream, not per pixel.
- Raw pixels over a BSC, no compression and no retransmission: this is the model's stated assumption.

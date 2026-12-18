"""Tables and figures for experiment E7 (fading), from results/fading/trials.csv.

python fading_figures.py            (or: python fading_figures.py quick.csv)

Writes into results/fading/:
  summary.csv            pooled PSNR with 95% bootstrap interval, SSIM, MSB BER per condition
  fig_fading_psnr.png    PSNR vs average p for BSC, bursts, bursts + interleaver
  fig_fading_burst.png   PSNR vs mean fade length at p = 0.05
  fig_fading_grid.png    received flood image at p = 0.05 (one trial), without / with interleaver
"""
import csv
import sys
from collections import defaultdict
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fading_experiments import BURST, BURST_SWEEP, CHANNELS, IMAGE, METHODS, OUT, P_FADE
from uep import ROOT

LABEL = {"Uncoded": "Uncoded", "Hamming": "Hamming (7,4)", "UEP Hamming": "Adaptive DP-UEP (Hamming menu)",
         "LDPC(896,512)": "LDPC (896,512)", "UEP LDPC": "Adaptive DP-UEP (LDPC menu)"}
STYLE = {"Uncoded": ("#666666", ":", "o"), "Hamming": ("#f47230", "--", "s"),
         "UEP Hamming": ("#f47230", "-", "s"), "LDPC(896,512)": ("#257de0", "--", "D"),
         "UEP LDPC": ("#257de0", "-", "D")}
TITLE = {"BSC": "BSC (independent errors)", "GE": "Fading bursts, no interleaver",
         "GE+IL": "Fading bursts + interleaver"}
CAP = 65
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e4e4e0", "grid.linewidth": .6,
                     "axes.axisbelow": True, "savefig.dpi": 300, "savefig.bbox": "tight",
                     "legend.frameon": False, "lines.linewidth": 1.6, "lines.markersize": 5})

source = OUT / (sys.argv[1] if len(sys.argv) > 1 else "trials.csv")
groups = defaultdict(list)
for r in csv.DictReader(open(source)):
    groups[r["method"], r["channel"], float(r["p"]), int(r["burst"])].append(r)


def pooled(mse):
    m = float(np.mean(mse))
    return float("inf") if m == 0 else 10 * np.log10(255**2 / m)


def stats(key):
    rs = groups[key]
    mse = np.array([float(r["mse"]) for r in rs])
    rng = np.random.default_rng(0)
    boot = [pooled(rng.choice(mse, mse.size)) for _ in range(1000)]
    lo, hi = (float(v) if v < 999 else float("inf") for v in np.percentile(np.minimum(boot, 999), [2.5, 97.5]))
    return dict(n=len(rs), psnr=pooled(mse), lo=lo, hi=hi,
                ssim=float(np.mean([float(r["ssim"]) for r in rs])),
                msb_ber=float(np.mean([float(r["msb_ber"]) for r in rs])),
                channel_error_rate=float(np.mean([float(r["channel_error_rate"]) for r in rs])),
                profile=rs[0]["profile"])


# ------------------------------------------------------------------ summary table
with open(OUT / "summary.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["method", "channel", "p", "burst", "trials", "psnr_pooled_dB", "ci95_low", "ci95_high",
                "ssim", "msb_ber", "channel_error_rate", "profile"])
    for key in sorted(groups):
        s = stats(key)
        w.writerow([*key, s["n"], f"{s['psnr']:.2f}", f"{s['lo']:.2f}", f"{s['hi']:.2f}",
                    f"{s['ssim']:.4f}", f"{s['msb_ber']:.3e}", f"{s['channel_error_rate']:.4f}", s["profile"]])


def draw(ax, xs, ys, method, ls=None, label=None, hollow=False):
    color, style, marker = STYLE[method]
    y = np.array([min(v, CAP + 1) for v in ys])      # above 65 dB: open triangle at 66, as in every PSNR plot
    ax.plot(xs, y, color=color, ls=ls or style, marker=marker, label=label,
            mfc="white" if hollow else color)
    top = np.array(ys) > CAP
    ax.plot(np.array(xs)[top], y[top], ls="none", marker="^", ms=7, mfc="white", mec=color, zorder=5)


# ------------------------------------------------------------------ PSNR vs p
fig, axes = plt.subplots(1, 3, figsize=(10, 3.3), sharey=True)
for ax, ch in zip(axes, CHANNELS):
    for m in METHODS:
        draw(ax, P_FADE, [stats((m, ch, p, BURST))["psnr"] for p in P_FADE], m, label=LABEL[m])
    ax.set_xscale("log")
    ax.set_title(TITLE[ch], fontsize=9)
    ax.set_xlabel("average bit error rate p")
    ax.set_ylim(10, CAP + 3)
axes[0].set_ylabel("PSNR (dB)")
axes[0].legend(loc="upper center", bbox_to_anchor=(1.65, -0.2), ncol=5, fontsize=8)
fig.savefig(OUT / "fig_fading_psnr.png")
plt.close(fig)

# ------------------------------------------------------------------ PSNR vs burst length
fig, ax = plt.subplots(figsize=(5, 3.3))
for m in METHODS:
    for ch, ls in (("GE+IL", "-"), ("GE", "--")):
        draw(ax, BURST_SWEEP, [stats((m, ch, 0.05, b))["psnr"] for b in BURST_SWEEP], m, ls=ls,
             label=(LABEL[m] + ("" if m.startswith("UEP") or m == "Uncoded" else " (open marker)"))
             if ch == "GE+IL" else None, hollow=not (m.startswith("UEP") or m == "Uncoded"))
ax.set_xscale("log")
ax.set_xlabel("mean fade length (bits), p = 0.05")
ax.set_ylabel("PSNR (dB)")
ax.plot([], [], color="#333333", ls="-", label="with interleaver")
ax.plot([], [], color="#333333", ls="--", label="without interleaver")
ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1), fontsize=8)
fig.savefig(OUT / "fig_fading_burst.png")
plt.close(fig)

# ------------------------------------------------------------------ image grid
cols = ["Hamming", "UEP Hamming", "LDPC(896,512)", "UEP LDPC"]
original = np.array(Image.open(ROOT / "images" / f"{IMAGE}.png"))
fig, axes = plt.subplots(2, 5, figsize=(10, 4.4))
for row, ch in enumerate(("GE", "GE+IL")):
    axes[row, 0].imshow(original, cmap="gray", vmin=0, vmax=255)
    axes[row, 0].set_title("Original", fontsize=8)
    axes[row, 0].set_ylabel(TITLE[ch].replace(", ", ",\n").replace(" + ", "\n+ "), fontsize=8)
    for col, m in enumerate(cols, 1):
        name = m.replace(" ", "_").replace("(", "").replace(")", "").replace(",", "_")
        img = np.array(Image.open(OUT / "recon" / f"{name}_{ch.replace('+', '_')}.png"))
        mse = np.mean((img.astype(float) - original) ** 2)
        val = "inf" if mse == 0 else f"{10 * np.log10(255**2 / mse):.1f}"
        axes[row, col].imshow(img, cmap="gray", vmin=0, vmax=255)
        axes[row, col].set_title(f"{LABEL[m]}\n{val} dB", fontsize=8)
for ax in axes.flat:
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
fig.suptitle("Flood image, average p = 0.05, mean fade 100 bits (one trial)", fontsize=9, y=1.0)
fig.savefig(OUT / "fig_fading_grid.png")
plt.close(fig)
print("written to", OUT)

"""Figures and summary for experiment E8 (estimating p).  python estimation_figures.py"""
import csv
import math
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from estimation_experiments import N_PILOT, OUT

rows = list(csv.DictReader(open(OUT / "trials.csv")))
groups = defaultdict(list)
for r in rows:
    groups[(r["menu"], r["mode"], float(r["p"]))].append(r)
P = sorted({k[2] for k in groups})
MODES = ["Known p", "Two-way", "One-way"]
LABEL = {"Known p": "p known (reference)", "Two-way": "two-way: pilots + feedback",
         "One-way": "one-way: worst-case profile, blind p"}
STYLE = {"Known p": ("-", "o"), "Two-way": ("--", "s"), "One-way": (":", "^")}
COLOR = {"Hamming": "#F26B21", "LDPC": "#2777D9"}


def pooled_psnr(rs):
    mse = np.mean([float(r["mse"]) for r in rs])
    return math.inf if mse == 0 else 10 * math.log10(255**2 / mse)


def rel(rs, key):
    v = np.array([float(r[key]) / float(r["p"]) - 1 for r in rs if r[key] != "nan"])
    return (float(v.mean()), float(v.std())) if len(v) else (math.nan, math.nan)


with open(OUT / "summary.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["menu", "mode", "p", "trials", "psnr_pooled_dB", "ssim", "msb_ber", "bits_total",
                "pilot_bias", "pilot_sd", "blind_bias", "blind_sd", "design_points", "profiles"])
    for (m, mode, p), rs in sorted(groups.items()):
        pb, ps = rel(rs, "p_pilot")
        bb, bs = rel(rs, "p_blind")
        w.writerow([m, mode, p, len(rs), f"{pooled_psnr(rs):.2f}", f"{np.mean([float(r['ssim']) for r in rs]):.3f}",
                    f"{np.mean([float(r['msb_ber']) for r in rs]):.3e}", rs[0]["bits_total"],
                    f"{pb:.4f}", f"{ps:.4f}", f"{bb:.4f}", f"{bs:.4f}",
                    " ".join(sorted({r["p_design"] for r in rs})), len({r["profile"] for r in rs})])

fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.0))
for ax, menu in zip(axes[:2], ["Hamming", "LDPC"]):
    for mode in MODES:
        raw = np.array([pooled_psnr(groups[(menu, mode, p)]) for p in P])
        y = np.minimum(raw, 66)          # as in every PSNR plot of the paper: above 65 dB -> open triangle at 66
        ls, mk = STYLE[mode]
        ax.plot(P, y, ls=ls, marker=mk, color=COLOR[menu], mfc="white" if mode != "Known p" else COLOR[menu],
                label=LABEL[mode], lw=2, ms=7)
        top = raw > 65
        ax.plot(np.array(P)[top], y[top], ls="none", marker="^", mfc="white", mec=COLOR[menu], ms=9, zorder=5)
    ax.set_xscale("log"); ax.set_xlabel("true crossover probability p"); ax.set_ylabel("PSNR (dB)")
    ax.set_title(f"Adaptive DP-UEP, {menu} menu"); ax.grid(alpha=0.3); ax.legend(fontsize=8, frameon=False)
ax = axes[2]
pp = np.logspace(np.log10(P[0]), np.log10(P[-1]), 100)
ax.plot(pp, 100 * np.sqrt((1 - pp) / (N_PILOT * pp)), color="0.4", lw=1.5, label=f"pilots, theory ({N_PILOT} bits)")
ax.plot(P, [100 * rel(groups[("LDPC", "Two-way", p)], "p_pilot")[1] for p in P], "s", color="#2777D9",
        mfc="white", ms=7, label="pilots, measured")
ax.plot(P, [100 * rel(groups[("LDPC", "One-way", p)], "p_blind")[1] for p in P], "^-", color="#7F3FBF",
        ms=7, label="blind, failed parity checks")
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("true crossover probability p")
ax.set_ylabel("relative error of the estimate (%, 1 s.d.)"); ax.set_title("Accuracy of the estimate of p")
ax.grid(alpha=0.3, which="both"); ax.legend(fontsize=8, frameon=False)
for a in axes:
    a.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(OUT / "fig_estimation.png", dpi=200)
print("written to", OUT)

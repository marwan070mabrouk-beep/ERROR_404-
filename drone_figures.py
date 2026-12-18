"""Tables and figures for the drone case study, from results/drone/trials.csv.

python drone_figures.py            (or: python drone_figures.py quick.csv)

Writes into results/drone/:
  summary_<image>.csv        one table per image (all metrics, MSB-only BER included)
  psnr_vs_p.png, ssim_vs_p.png
  grid_<image>_p0.01.png, grid_<image>_p0.05.png        the spec's 5 columns
  grid_ours_<image>_p0.05.png                            our longer LDPC and adaptive UEP
"""
import csv
import sys
from collections import defaultdict
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from drone_experiments import IMAGES, METHODS, OUT, P_DRONE
from uep import ROOT

LABEL = {"Uncoded": "Uncoded", "Hamming": "Hamming (7,4)", "LDPC(28,16)": "LDPC (28,16)",
         "UEP-Rep3": "Static 3-MSB UEP (Rep-3)", "LDPC(896,512)": "LDPC (896,512)",
         "UEP Hamming": "Adaptive DP-UEP (Hamming menu)", "UEP LDPC": "Adaptive DP-UEP (LDPC menu)"}
TITLE = {"flood": "flood", "collapse": "collapsed buildings", "fire": "fire"}
STYLE = {"Uncoded": ("#666666", ":", "o"), "Hamming": ("#f47230", "--", "s"),
         "LDPC(28,16)": ("#7a4fc9", "--", "^"), "UEP-Rep3": ("#1f9e6e", "-", "v"),
         "LDPC(896,512)": ("#257de0", "--", "D"), "UEP Hamming": ("#f47230", "-", "s"),
         "UEP LDPC": ("#257de0", "-", "D")}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e4e4e0", "grid.linewidth": .6,
                     "axes.axisbelow": True, "savefig.dpi": 300, "savefig.bbox": "tight",
                     "legend.frameon": False, "lines.linewidth": 1.6, "lines.markersize": 5})

source = OUT / (sys.argv[1] if len(sys.argv) > 1 else "trials.csv")
groups = defaultdict(list)
for r in csv.DictReader(open(source)):
    groups[r["image"], float(r["p"]), r["method"]].append(r)


def stats(image, p, method):
    rs = groups[image, p, method]
    col = lambda k: np.array([float(r[k]) for r in rs])
    mse = col("mse").mean()
    return dict(method=method, p=p, trials=len(rs), payload_ber=col("ber").mean(),
                msb_ber=col("msb_ber").mean(), exact_recovery_rate=col("exact").mean(),
                mean_mse=mse, psnr_db=(10 * np.log10(255**2 / mse) if mse > 0 else np.inf),
                mean_ssim=col("ssim").mean(), bits_sent=int(rs[0]["bits_sent"]),
                profile=rs[0]["profile"])


# ---------------------------------------------------------------- tables
for image in IMAGES:
    with open(OUT / f"summary_{image}.csv", "w", newline="") as f:
        rows = [stats(image, p, m) for p in P_DRONE for m in METHODS if groups[image, p, m]]
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})

# ---------------------------------------------------------------- curves
ps = [p for p in P_DRONE if p > 0]
TOP = 65          # as in every PSNR plot of the paper: values above 65 dB are drawn as open triangles at 66

for key, ylabel, name in [("psnr_db", "PSNR (dB)", "psnr_vs_p"), ("mean_ssim", "Mean SSIM", "ssim_vs_p")]:
    fig, axes = plt.subplots(1, len(IMAGES), figsize=(10, 3.4), sharey=True)
    for ax, image in zip(axes, IMAGES):
        for m in METHODS:
            color, ls, mk = STYLE[m]
            y = np.array([stats(image, p, m)[key] for p in ps])
            if key == "psnr_db":
                free = ~np.isfinite(y) | (y > TOP)
                y = np.where(free, TOP + 1, y)
                ax.plot(np.array(ps)[free], y[free], "^", color=color, mfc="white", ms=7, zorder=3)
            ax.plot(ps, y, ls, marker=mk, color=color, label=LABEL[m])
        ax.set_xscale("log")
        ax.set_title(TITLE[image], fontsize=10)
        ax.set_xlabel("BSC crossover probability p")
        if key == "psnr_db":
            ax.set_ylim(10, TOP + 3)
            ax.axvline(0.0026, color="#999999", lw=.8, ls="-.")
        else:
            ax.set_ylim(0, 1.02)
    axes[0].set_ylabel(ylabel)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles[len(handles) - len(METHODS):], labels[len(labels) - len(METHODS):],
               loc="lower center", ncol=4, bbox_to_anchor=(.5, -.27))
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


# ---------------------------------------------------------------- image grids
def grid(image, p, methods, name):
    tiles = [("Original", np.array(Image.open(ROOT / "images" / f"{image}.png")))]
    for m in methods:
        f = m.replace(" ", "_").replace("(", "").replace(")", "").replace(",", "_")
        path = OUT / "recon" / f"{image}_{f}_p{p:g}.png"
        if not path.exists():
            return
        s = stats(image, p, m)
        psnr = "inf" if not np.isfinite(s["psnr_db"]) else f"{s['psnr_db']:.1f} dB"
        tiles.append((f"{LABEL[m]}\nPSNR {psnr}", np.array(Image.open(path))))
    fig, axes = plt.subplots(1, len(tiles), figsize=(2.1 * len(tiles), 2.6))
    for ax, (title, im) in zip(axes, tiles):
        ax.imshow(im, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title, fontsize=7.5)
        ax.axis("off")
    fig.suptitle(f"{image}, p = {p:g} (one trial; PSNR = mean over all trials)", fontsize=9, y=1.02)
    fig.savefig(OUT / name)
    plt.close(fig)


def paper_grid(image="flood", p=0.05):
    """Fig. 11 of the paper: one panel per scheme, no repeats; PSNR of the trial shown."""
    from uep import psnr as psnr_of
    orig = np.array(Image.open(ROOT / "images" / f"{image}.png"))
    tiles = [("Original\n ", orig)]
    for m in ["Uncoded", "Hamming", "UEP-Rep3", "LDPC(896,512)", "UEP LDPC"]:
        f = m.replace(" ", "_").replace("(", "").replace(")", "").replace(",", "_")
        im = np.array(Image.open(OUT / "recon" / f"{image}_{f}_p{p:g}.png"))
        v = psnr_of(orig, im)
        tiles.append((f"{LABEL[m]}\n{v:.1f} dB", im))
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 5.4), gridspec_kw={"hspace": 0.22, "wspace": 0.06})
    for ax, (title, im) in zip(axes.flat, tiles):
        ax.imshow(im, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title, fontsize=9)
        ax.axis("off")
    fig.savefig(OUT / "fig_drone_grid.png")
    plt.close(fig)


paper_grid()
for image in IMAGES:
    for p in (0.01, 0.05):
        grid(image, p, ["Uncoded", "Hamming", "LDPC(28,16)", "UEP-Rep3"], f"grid_{image}_p{p:g}.png")
    grid(image, 0.05, ["Hamming", "UEP-Rep3", "LDPC(896,512)", "UEP LDPC"], f"grid_ours_{image}_p0.05.png")
print("written to", OUT)

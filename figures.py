"""Build every figure and the summary table from results/trials.csv."""
import csv
from collections import defaultdict
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from codes import EQUAL_RATE
from experiments import profile_for
from uep import P_GRID, PLANES, ROOT, hamming_ber, transmit, psnr, ssim

OUT = ROOT / "results" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
GRAY, ORANGE, BLUE, INK = "#666666", "#f47230", "#257de0", "#191919"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e4e4e0", "grid.linewidth": .6,
                     "axes.axisbelow": True, "savefig.dpi": 300, "savefig.bbox": "tight",
                     "legend.frameon": False, "legend.handlelength": 3.4, "lines.linewidth": 1.8, "lines.markersize": 5})
STYLE = {"Uncoded": (GRAY, ":", "o", "Uncoded"),
         "Hamming": (ORANGE, "--", "s", "Hamming (7,4)"),
         "UEP Hamming": (ORANGE, "-", "s", "Adaptive DP-UEP (Hamming menu)"),
         "LDPC(896,512)": (BLUE, "--", "D", "LDPC (896,512)"),
         "UEP LDPC": (BLUE, "-", "D", "Adaptive DP-UEP (LDPC menu)")}

groups = defaultdict(list)
for r in csv.DictReader(open(ROOT / "results" / "trials.csv")):
    groups[r["method"], r["image"], float(r["p"])].append(r)


def col(m, p, key, image="mars"):
    return np.array([float(r[key]) for r in groups[m, image, p]])


def pooled(m, p, image="mars"):
    mse = col(m, p, "mse", image).mean()
    return 10 * np.log10(255**2 / mse) if mse else np.inf


def plot_psnr(ax, y, ls, c, label, mk=None):
    """Above 65 dB only a few bit errors (or none) remain: show those as open symbols at 66."""
    top = y > 65
    ax.plot(P_GRID, np.minimum(y, 66), ls, marker=mk, color=c, label=label)
    ax.plot(np.array(P_GRID)[top], np.full(top.sum(), 66), ls="", marker="^", mfc="white", mec=c, ms=7, zorder=5)
    ax.set_ylim(top=68)


def save(fig, name):
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def axis_p(ax):
    ax.set_xscale("log")
    ax.set_xticks([.001, .005, .01, .02, .05, .1], ["0.001", "0.005", "0.01", "0.02", "0.05", "0.1"])
    ax.minorticks_off()
    ax.set_xlabel("BSC crossover probability p")


def summary():
    rows = []
    for (m, im, p), rs in sorted(groups.items()):
        mse = col(m, p, "mse", im)
        rng = np.random.default_rng(1)
        boot = np.sort(rng.choice(mse, (2000, len(mse))).mean(1))[[50, 1949]]
        db = lambda v: float(10 * np.log10(255**2 / v)) if v else np.inf
        pred = rs[0]["predicted_mse"]
        rows.append(dict(method=m, image=im, p=p, trials=len(rs), bits_sent=rs[0]["bits_sent"],
                         ber=f"{col(m, p, 'ber', im).mean():.4e}", psnr_db=f"{db(mse.mean()):.2f}",
                         psnr_ci_low=f"{db(boot[1]):.2f}", psnr_ci_high=f"{db(boot[0]):.2f}",
                         predicted_psnr_db=f"{db(float(pred)):.2f}" if pred else "",
                         ssim=f"{col(m, p, 'ssim', im).mean():.4f}",
                         exact=int(col(m, p, "exact", im).sum()), profile=rs[0]["profile"]))
    with open(ROOT / "results" / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows(rows)


def flowchart():
    fig, ax = plt.subplots(figsize=(7.2, 2.7))
    ax.axis("off"); ax.set(xlim=(0, 100), ylim=(0, 43))
    def box(x, y, w, text, color="#f4f4f2"):
        ax.add_patch(FancyBboxPatch((x, y), w, 9, boxstyle="round,pad=0.4", fc=color, ec=INK, lw=.9))
        ax.text(x + w / 2, y + 4.5, text, ha="center", va="center", fontsize=7.6)
    arrow = lambda a, b: ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color=INK, lw=1))
    for x, t in ((1, "Image\n256×256×8"), (22, "Split into\n8 bit-planes"),
                 (43, "Encode plane $q$\nwith code $c_q$"), (64, "BSC\nflip prob. p"), (84, "Decode\neach plane")):
        box(x, 16, 15, t)
    for x in (16.5, 37.5, 58.5, 79.2):
        arrow((x, 20.5), (x + 5, 20.5))
    box(28, 31, 45, "UEP allocator: minimize $\\sum_q 4^q\\,\\beta(c_q, p)$\nsubject to 14 transmitted bits per pixel", "#e3eefb")
    arrow((50.5, 30.4), (50.5, 25.8))
    box(84, 1, 15, "Rebuild\nimage")
    box(57, 1, 20, "PSNR, SSIM, BER,\nexact recovery")
    arrow((91.5, 15.4), (91.5, 10.6)); arrow((83.4, 5.5), (77.8, 5.5))
    save(fig, "fig1_system_flowchart")


def block_length():
    fig, ax = plt.subplots(figsize=(4.6, 3.3))
    shades = ["#a9cbf3", "#6ea8ea", BLUE, "#123f74"]
    for (n, k), c in zip(EQUAL_RATE, shades):
        y = [col(f"LDPC({n},{k})", p, "ber").mean() or np.nan for p in P_GRID]
        ax.plot(P_GRID, y, "-D", color=c, label=f"LDPC ({n},{k})")
    ax.plot(P_GRID, [col("Hamming", p, "ber").mean() for p in P_GRID], "s", color=ORANGE, label="Hamming (7,4)")
    ax.plot(P_GRID, [hamming_ber(p)["Hamming"] for p in P_GRID], "-", color=ORANGE, lw=1, label="Hamming, exact theory")
    ax.set_yscale("log"); axis_p(ax); ax.set_ylabel("Decoded payload BER")
    ax.legend(fontsize=7.5, loc="center left", bbox_to_anchor=(1.01, .5))
    save(fig, "fig2_equal_rate_block_length")


def headline():
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2))
    for m, (c, ls, mk, lab) in STYLE.items():
        y = np.array([pooled(m, p) for p in P_GRID])
        plot_psnr(axes[0], y, ls, c, lab, mk)
        axes[1].plot(P_GRID, [col(m, p, "ssim").mean() for p in P_GRID], ls, marker=mk, color=c)
    axes[0].set_ylabel("PSNR from pooled MSE (dB)   △: above 65", fontsize=8); axes[1].set_ylabel("Mean SSIM")
    for a in axes: axis_p(a)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, bbox_to_anchor=(.5, -.13), fontsize=8)
    fig.tight_layout()
    save(fig, "fig3_uep_vs_equal")


def allocation_map():
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 5.4))
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("b", ["#ffffff", "#a9cbf3", BLUE, "#123f74"])
    for ax, fam in zip(axes, ("Hamming", "LDPC")):
        prof = [profile_for(f"UEP {fam}", p) for p in P_GRID]
        z = np.array([[float(o[i].expansion) for o in prof] for i in range(8)])
        ax.imshow(z, cmap=cmap, vmin=0, vmax=5, aspect="auto")
        for i in range(8):
            for j, o in enumerate(prof):
                t = {"Drop": "–", "Uncoded": "1"}.get(o[i].name, f"{float(o[i].expansion):g}")
                ax.text(j, i, t, ha="center", va="center", fontsize=8, color="white" if z[i, j] > 1.9 else INK)
        ax.set_xticks(range(len(P_GRID)), [f"{p:g}" for p in P_GRID])
        ax.set_yticks(range(8), ["7 (MSB)"] + list(range(6, 0, -1)) + ["0 (LSB)"])
        ax.grid(False); ax.set_ylabel("Bit-plane"); ax.set_title(f"{fam}-based UEP", loc="left", fontsize=9)
    axes[1].set_xlabel("BSC crossover probability p  (cell = transmitted bits per information bit, – = not sent)")
    fig.tight_layout()
    save(fig, "fig4_allocation_map")


def visual():
    image = np.array(Image.open(ROOT / "images" / "mars.png"))
    fig, axes = plt.subplots(2, 5, figsize=(7.2, 3.5))
    for r, p in enumerate((.05, .10)):
        for c, m in enumerate(STYLE):
            out, _, _ = transmit(image, profile_for(m, p), p, np.random.default_rng([1, r, c]))
            ax = axes[r, c]; ax.axis("off"); ax.imshow(out, cmap="gray", vmin=0, vmax=255)
            if r == 0: ax.set_title(STYLE[m][3].replace(" (", "\n("), fontsize=7.5)
            ax.text(.5, -.04, f"{psnr(image, out):.1f} dB | SSIM {ssim(image, out):.2f}", transform=ax.transAxes,
                    ha="center", va="top", fontsize=7.5)
        axes[r, 0].text(-.08, .5, f"p = {p:g}", transform=axes[r, 0].transAxes, rotation=90, va="center", ha="right", fontsize=8.5)
    fig.tight_layout(h_pad=1.2, w_pad=.4)
    save(fig, "fig5_visual_comparison")


def robustness():
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3), sharey=True)
    for ax, fam, c, eq in ((axes[0], "Hamming", ORANGE, "Hamming"), (axes[1], "LDPC", BLUE, "LDPC(896,512)")):
        for m, ls, lab in ((f"UEP {fam}", "-", "Adaptive DP-UEP"), (f"UEPfixed {fam}", "-.", "Non-adaptive DP-UEP (designed at p = 0.05)"),
                           (f"Truncated {fam}", ":", "Single code, weak planes dropped"), (eq, "--", "Equal protection")):
            y = np.array([pooled(m, p) for p in P_GRID])
            plot_psnr(ax, y, ls, c if "UEP" in m else GRAY, lab)
        axis_p(ax); ax.set_title(fam, loc="left", fontsize=9); ax.legend(fontsize=7)
    axes[0].set_ylabel("PSNR (dB)   △: above 65")
    for a in axes: a.get_legend().remove()
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, bbox_to_anchor=(.5, -.14), fontsize=8)
    fig.tight_layout()
    save(fig, "fig6_ablation_and_robustness")


def images():
    names = ["mars", "cameraman", "moon", "coins"]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.8), sharey=True)
    for ax, fam, c, eq in ((axes[0], "Hamming", ORANGE, "Hamming"), (axes[1], "LDPC", BLUE, "LDPC(896,512)")):
        for off, m, col_ in ((-.19, eq, "#bdbdb8"), (.19, f"UEP {fam}", c)):
            v = [pooled(m, .05, n) for n in names]
            ax.bar(np.arange(4) + off, v, .35, color=col_, label="UEP" if "UEP" in m else "Equal protection")
            for i, y in enumerate(v): ax.text(i + off, y + .6, f"{y:.1f}", ha="center", fontsize=7)
        ax.set_xticks(range(4), names); ax.grid(axis="x"); ax.set_title(f"{fam}, p = 0.05", loc="left", fontsize=9)
        ax.set_ylim(0, 58); ax.legend(fontsize=7, loc="upper right", ncol=2)
    axes[0].set_ylabel("PSNR (dB)"); fig.tight_layout()
    save(fig, "fig7_four_images")


if __name__ == "__main__":
    summary()
    for f in (flowchart, block_length, headline, allocation_map, visual, robustness, images):
        f()
        print("saved", f.__name__)

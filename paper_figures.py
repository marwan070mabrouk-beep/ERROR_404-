"""Figures 1-3 of the paper, redrawn at print resolution (300 dpi).

Fig. 1  system block diagram (allocator, all codes, optional interleaver, BSC or Gilbert-Elliott)
Fig. 2  toy Tanner graph with the notation of Section 4.4.3 (c, v, l_v, lambda_{v->c}, u_{c->v})
Fig. 3  analytical expected PSNR of uncoded, Hamming (7,4) and static 3-MSB UEP, Eqs. (12), (20), (28)

python paper_figures.py      -> results/figures/fig_system.png, fig_tanner.png, fig_expected_psnr.png
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from uep import ROOT

OUT = ROOT / "results" / "figures"
INK, GRAY, ORANGE, BLUE, GREEN = "#191919", "#666666", "#f47230", "#257de0", "#1f9e6e"
plt.rcParams.update({"font.size": 9, "savefig.dpi": 300, "savefig.bbox": "tight", "mathtext.fontset": "dejavusans"})


# ----------------------------------------------------------------------------- Fig. 1
def box(ax, x, y, w, h, text, fc, ec, fs=8.2, dashed=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec,
                                lw=1.3, ls="--" if dashed else "-"))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=INK, linespacing=1.35)


def arrow(ax, a, b, color=INK):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", lw=1.2, color=color, shrinkA=0, shrinkB=0))


def system():
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.set_xlim(0, 10); ax.set_ylim(0, 6.4); ax.axis("off")
    blue, blue_e = "#e8f0fb", "#4a74a8"
    yel, yel_e = "#fdf3dc", "#b8862b"
    red, red_e = "#fbe5e5", "#b04a4a"
    grn, grn_e = "#e5f4ea", "#3f8f5a"
    # transmitter row
    box(ax, 0.05, 3.55, 1.6, 1.2, "Grayscale\nimage\n256 × 256,\n8 bits", blue, blue_e, fs=7.8)
    box(ax, 1.95, 3.55, 1.6, 1.2, "Split into\n8 bit-planes\n$b_7, \\ldots, b_0$", blue, blue_e, fs=7.8)
    box(ax, 3.85, 3.2, 3.45, 1.9, "Encoder (≤ 14 bits per pixel)\n"
        "EEP: Hamming (7,4), or LDPC\n(28,16), (112,64), (448,256), (896,512)\n"
        "UEP: one code $c_q$ per plane $q$:\ndrop, uncoded, Rep-3, Rep-5,\nHamming (7,4), LDPC ($k$ = 512)",
        yel, yel_e, fs=7.0)
    box(ax, 3.85, 5.45, 3.45, 0.85, "Equal-budget DP allocator\nmin $\\Sigma_q\\, 4^q \\beta(c_q,p)$ within 14 bits per pixel",
        yel, yel_e, fs=7.0)
    box(ax, 7.75, 5.45, 2.15, 0.85, "$p$ known,\nor $\\hat p$ from pilots (E8)", "#f2f2f2", GRAY, fs=7.4)
    arrow(ax, (1.65, 4.15), (1.95, 4.15)); arrow(ax, (3.55, 4.15), (3.85, 4.15))
    arrow(ax, (5.575, 5.45), (5.575, 5.1)); arrow(ax, (7.75, 5.875), (7.3, 5.875))
    # channel column
    box(ax, 7.75, 3.6, 2.15, 1.1, "Interleaver\n(E7, optional)", "#f7f7f7", GRAY, dashed=True)
    box(ax, 7.75, 1.95, 2.15, 1.25, "Channel\nBSC($p$) or\nGilbert–Elliott", red, red_e)
    box(ax, 7.75, 0.35, 2.15, 1.1, "De-interleaver\n(E7, optional)", "#f7f7f7", GRAY, dashed=True)
    arrow(ax, (7.3, 4.15), (7.75, 4.15)); arrow(ax, (8.825, 3.6), (8.825, 3.2)); arrow(ax, (8.825, 1.95), (8.825, 1.45))
    # receiver row (right to left)
    box(ax, 3.85, 0.05, 3.45, 1.7, "Decoder of each plane:\nsyndrome (Hamming),\nmajority vote (Rep),\n"
        "belief propagation\n(LDPC, uses $p$)", yel, yel_e, fs=7.4)
    box(ax, 1.95, 0.35, 1.6, 1.1, "Rebuild\nthe image", blue, blue_e, fs=7.8)
    box(ax, 0.05, 0.35, 1.6, 1.1, "BER, MSB BER,\nPSNR, SSIM,\nexact recovery", grn, grn_e, fs=7.6)
    arrow(ax, (7.75, 0.9), (7.3, 0.9)); arrow(ax, (3.85, 0.9), (3.55, 0.9)); arrow(ax, (1.95, 0.9), (1.65, 0.9))
    ax.annotate("", xy=(0.85, 1.45), xytext=(0.85, 3.55),
                arrowprops=dict(arrowstyle="-|>", lw=1.0, color=GRAY, ls=":"))
    ax.text(0.95, 2.5, "compare with\nthe original", fontsize=7.4, color=GRAY, va="center")
    fig.savefig(OUT / "fig_system.png")
    plt.close(fig)


# ----------------------------------------------------------------------------- Fig. 2
def tanner():
    H = [(1, 2, 3, 4), (5, 6, 7, 8), (1, 3, 5, 7), (2, 4, 6, 8)]        # column weight 2, row weight 4
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.set_xlim(0.2, 8.8); ax.set_ylim(-0.75, 3.35); ax.axis("off")
    cx = {j + 1: 1.5 + 2 * j for j in range(4)}
    vx = {i: float(i) for i in range(1, 9)}
    for j, row in enumerate(H, 1):
        for i in row:
            hot = (i, j) == (1, 1)
            ax.plot([vx[i], cx[j]], [0, 2.6], color="#c0392b" if hot else "#8d99a6", lw=2.2 if hot else 1.1, zorder=1)
    for j in cx:
        ax.add_patch(plt.Rectangle((cx[j] - 0.22, 2.38), 0.44, 0.44, fc="#fdf3dc", ec="#b8862b", lw=1.4, zorder=3))
        ax.text(cx[j], 2.6, f"$c_{j}$", ha="center", va="center", fontsize=11, zorder=4)
    for i in vx:
        ax.add_patch(plt.Circle((vx[i], 0), 0.22, fc="#e8f0fb", ec="#4a74a8", lw=1.4, zorder=3))
        ax.text(vx[i], 0, f"$v_{i}$", ha="center", va="center", fontsize=11, zorder=4)
        ax.text(vx[i], -0.42, f"$l_{{v_{i}}}$", ha="center", va="center", fontsize=9, color=GRAY)
    ax.text(4.5, 3.15, "check nodes $c$ (parity equations)", ha="center", fontsize=9.5)
    ax.text(4.5, -0.72, "variable nodes $v$ (code bits) with channel LLRs $l_v$", ha="center", fontsize=9.5)
    # messages on the highlighted edge v1 - c1
    ax.annotate("", xy=(1.18, 1.15), xytext=(1.02, 0.5), arrowprops=dict(arrowstyle="-|>", color="#c0392b", lw=1.6))
    ax.text(1.25, 0.72, "$\\lambda_{v \\to c}$", color="#c0392b", fontsize=11)
    ax.annotate("", xy=(1.14, 1.5), xytext=(1.28, 2.15), arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=1.6))
    ax.text(0.5, 1.8, "$u_{c \\to v}$", color=BLUE, fontsize=11)
    fig.savefig(OUT / "fig_tanner.png")
    plt.close(fig)


# ----------------------------------------------------------------------------- Fig. 3
def expected_psnr():
    p = np.logspace(-3, np.log10(0.05), 400)
    ham = 9 * p**2 - 26 * p**3 + 30 * p**4 - 12 * p**5
    curves = {"Uncoded": 21845 * p,
              "Hamming (7,4)": 21845 * ham,
              "Static 3-MSB UEP (Rep-3)": 21504 * (3 * p**2 - 2 * p**3) + 341 * p}
    style = {"Uncoded": (GRAY, ":"), "Hamming (7,4)": (ORANGE, "--"), "Static 3-MSB UEP (Rep-3)": (GREEN, "-")}
    fig, ax = plt.subplots(figsize=(5.6, 3.5))
    for name, mse in curves.items():
        c, ls = style[name]
        ax.plot(p, 10 * np.log10(255**2 / mse), ls, color=c, lw=2, label=name)
    d = 21845 * ham - curves["Static 3-MSB UEP (Rep-3)"]
    k = np.where(np.diff(np.sign(d)))[0][0]
    ps = p[k] - d[k] * (p[k + 1] - p[k]) / (d[k + 1] - d[k])
    hs = 9 * ps**2 - 26 * ps**3 + 30 * ps**4 - 12 * ps**5
    v = 10 * np.log10(255**2 / (21845 * hs))
    ax.axvline(ps, color="#999999", lw=0.9, ls="-.")
    ax.plot(ps, v, "o", color=INK, ms=5, zorder=5)
    ax.annotate(f"$p^* \\approx {ps * 1e3:.2f}\\times10^{{-3}}$\n{v:.1f} dB", xy=(ps, v), xytext=(0.0042, 52),
                fontsize=8.5, arrowprops=dict(arrowstyle="-", color=INK, lw=0.8))
    ax.set_xscale("log")
    ax.set_xticks([.001, .002, .005, .01, .02, .05], ["0.001", "0.002", "0.005", "0.01", "0.02", "0.05"])
    ax.minorticks_off()
    ax.set_xlabel("BSC crossover probability p"); ax.set_ylabel("Expected PSNR (dB)")
    ax.spines[["top", "right"]].set_visible(False); ax.grid(color="#e4e4e0", lw=0.6)
    ax.legend(frameon=False, fontsize=8.5, loc="lower left")
    fig.savefig(OUT / "fig_expected_psnr.png")
    plt.close(fig)
    return ps, v


if __name__ == "__main__":
    system(); tanner(); print("crossover", expected_psnr())

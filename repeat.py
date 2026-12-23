"""Repeat one experiment live and compare it with the paper.

Double-click REPEAT_EXPERIMENT.cmd, or:
python repeat.py            menu
python repeat.py 2          experiment E2 at its default p
python repeat.py 2 0.08     experiment E2 at p = 0.08
python repeat.py 2 0.08 10  the same with 10 transmissions per row (default 3, E3: 19)

It calls the same functions and the same random seeds as the full experiments, so
each trial must give exactly the number that the full run gave.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import csv
import math
import sys
import time
from multiprocessing import Pool
import drone_experiments as drone
import estimation_experiments as est
import experiments as main
import fading_experiments as fade
from uep import P_GRID, ROOT

RES = ROOT / "results"
TRIALS = {"3": 19}      # rare block errors decide E3, so 3 transmissions are not enough; default is 3
FAMILIES = ["Hamming", "UEP Hamming", "LDPC(896,512)", "UEP LDPC"]
# name: (question, module, list of settings for a given p, default p, allowed p, quantity)
EXP = {
    "1": ("E1  Does a longer block help at the same rate?", main,
          lambda p: [(m, "mars", p) for m in ("Hamming", "LDPC(28,16)", "LDPC(112,64)", "LDPC(448,256)", "LDPC(896,512)")],
          0.02, P_GRID, "ber"),
    "2": ("E2  Main result: equal protection against UEP", main,
          lambda p: [(m, "mars", p) for m in FAMILIES], 0.10, P_GRID, "psnr"),
    "3": ("E3  Is the gain only from dropping planes?", main,
          lambda p: [(m, "mars", p) for m in ("Truncated Hamming", "UEP Hamming", "Truncated LDPC", "UEP LDPC")],
          0.05, P_GRID, "psnr"),
    "4": ("E4  One fixed plan (designed at p = 0.05) against the adaptive plan", main,
          lambda p: [(m, "mars", p) for m in ("UEPfixed Hamming", "UEP Hamming", "UEPfixed LDPC", "UEP LDPC")],
          0.10, P_GRID, "psnr"),
    "5": ("E5  Other images", main,
          lambda p: [(m, im, p) for im in ("cameraman", "moon", "coins") for m in ("LDPC(896,512)", "UEP LDPC")],
          0.05, [0.02, 0.05, 0.10], "psnr"),
    "6": ("E6  Disaster photo (flood)", drone,
          lambda p: [(m, "flood", p) for m in ("Hamming", "UEP-Rep3", "LDPC(896,512)", "UEP LDPC")],
          0.10, drone.P_DRONE[1:], "psnr"),
    "7": ("E7  Burst errors: BSC / fading (GE) / fading with interleaver (GE+IL)", fade,
          lambda p: [(m, ch, p, fade.BURST) for m in ("Hamming", "UEP LDPC") for ch in fade.CHANNELS],
          0.05, fade.P_FADE, "psnr"),
    "8": ("E8  Unknown p: known / two-way (pilots + reply) / one-way", est,
          lambda p: [(menu, mode, p) for menu in est.MENUS for mode in est.MODES],
          0.10, est.P_TRUE, "psnr"),
}


def key(module, r):
    """The setting of a stored row, in the same form as in EXP."""
    p = float(r["p"])
    if module is fade:
        return r["method"], r["channel"], p, int(r["burst"])
    if module is est:
        return r["menu"], r["mode"], p
    return r["method"], r.get("image", "flood"), p


def read(path):
    return list(csv.DictReader(open(path))) if path.exists() else []


def files(module):
    if module is main:
        return RES / "summary.csv", RES / "trials.csv"
    if module is drone:
        return RES / "drone" / "summary_flood.csv", RES / "drone" / "trials.csv"
    name = "fading" if module is fade else "estimation"
    return RES / name / "summary.csv", RES / name / "trials.csv"


def db(mse):
    return 10 * math.log10(255**2 / mse) if mse else math.inf


def work(a):
    number, setting, trial = a
    return EXP[number][1].job((*setting, trial))


def repeat(number, p, n):
    question, module, settings, _, allowed, what = EXP[number]
    if p not in allowed:
        print("This experiment has p =", ", ".join(f"{x:g}" for x in allowed))
        return
    rows, start = settings(p), time.time()
    print(f"\n{question}\np = {p:g}, {n} transmissions per row. Running...", flush=True)
    trials = range(1, n + 1)
    with Pool(min(os.cpu_count(), len(rows) * n)) as pool:
        out = pool.map(work, [(number, s, t) for s in rows for t in trials], chunksize=1)
    summary, stored = files(module)
    paper = {key(module, r): r for r in read(summary)}
    old = {(key(module, r), int(r["trial"])): float(r["mse"]) for r in read(stored)}
    unit = "PSNR (dB)" if what == "psnr" else "bit error rate"
    show = (lambda x: f"{x:.1f}" if math.isfinite(x) else "no errors") if what == "psnr" else \
           (lambda x: f"{x:.1e}" if x else "no errors")
    print(f"\n{unit:36}{'now':>12}{'paper':>12}")
    same = checked = 0
    for i, s in enumerate(rows):
        got = out[i * n:(i + 1) * n]
        for t, r in zip(trials, got):
            if (s, t) in old:
                checked += 1
                same += abs(old[s, t] - r["mse"]) <= 1e-9 * max(1, r["mse"])
        r = paper[s]
        if what == "psnr":
            now, ref = db(sum(g["mse"] for g in got) / n), float(r.get("psnr_db") or r["psnr_pooled_dB"])
        else:
            now, ref = sum(g["ber"] for g in got) / n, float(r["ber"])
        name = "  ".join(str(x) for x in s if not isinstance(x, (int, float)))
        print(f"{name:36}{show(now):>12}{show(ref):>12}")
    print(f"\n'paper' is the average of {paper[rows[0]]['trials']} transmissions, 'now' of {n}.")
    if checked:
        print(f"Same seed, same answer: {same} of {checked} transmissions are identical to the stored full run.")
    print(f"Time: {time.time() - start:.0f} s")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        number = sys.argv[1].upper().lstrip("E")
        repeat(number, float(sys.argv[2]) if len(sys.argv) > 2 else EXP[number][3],
               int(sys.argv[3]) if len(sys.argv) > 3 else TRIALS.get(number, 3))
        sys.exit()
    while True:
        print("\n" + "\n".join(f"  {k}   {v[0]}" for k, v in EXP.items()) + "\n  Q   Quit")
        number = input("\nExperiment number: ").strip().upper().lstrip("E")
        if number in ("Q", ""):
            break
        if number not in EXP:
            continue
        p = input(f"p (Enter = {EXP[number][3]:g}): ").strip()
        try:
            repeat(number, float(p) if p else EXP[number][3], TRIALS.get(number, 3))
        except ValueError:
            print("Type a number such as 0.05")

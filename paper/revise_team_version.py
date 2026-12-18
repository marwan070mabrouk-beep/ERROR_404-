import re, shutil, zipfile, os, sys
from omml import *
D = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(D, "team_version.docx"); X = os.path.join(D, "x")  # the team's Word file (not in the repository)
FIG = os.path.join(D, "..", "results", "fading", "")
OUT = sys.argv[1]  # usage: python paper/revise_team_version.py out.docx
shutil.rmtree(X, ignore_errors=True); zipfile.ZipFile(SRC).extractall(X)
docp = os.path.join(X, "word", "document.xml")
x = open(docp, encoding="utf-8").read()
paras = [m.group(0) for m in re.finditer(r"<w:p[ >].*?</w:p>", x, flags=re.S)]
def txt(p): return "".join(re.findall(r"<(?:w:t|m:t)[^>]*>([^<]*)</(?:w:t|m:t)>", p))
def find_para(start):
    hits = [p for p in paras if txt(p).startswith(start)]
    assert len(hits) == 1, (start, len(hits)); return hits[0]
def rep(old, new, n=1):
    global x
    c = x.count(old); assert c == n, (old[:70], c); x = x.replace(old, new)
log = []
def fix(old, new, why): rep(esc(old), esc(new)); log.append(why)

# ---------- 1. renumber eqs (50)-(53) -> (54)-(57); Section 7.8 -> 7.9 ----------
for k in (53, 52, 51, 50):
    x = re.sub(r"(<w:t(?: [^>]*)?>[^<]*)\(%d\)" % k, lambda m: m.group(1) + "(%d)" % (k + 4), x)
assert x.count(">(5") >= 4
rep("Section 7.8", "Section 7.9", 4)
rep(">7.8 Trade-offs and Limitations<", ">7.9 Trade-offs and Limitations<")

# ---------- 2. corrections ----------
# split paragraph (3.1.1 Richardson & Urbanke)
p41, p42 = find_para("Richardson and Urbanke (2001)"), find_para(" threshold, the error probability")
body42 = p42[p42.index("</w:pPr>") + 8:-6]
rep(p41 + p42, p41[:-6] + body42 + "</w:p>") if (p41 + p42) in x else None
if p42 in x:  # not adjacent in the string: merge anyway
    rep(p42, ""); rep(p41, p41[:-6] + body42 + "</w:p>")
rep("Below the </w:t>", "Below the</w:t>")
fix("as harmful as 16,384 errors in the last bit.", "as harmful, in squared error, as 16,384 errors in the last bit.", "squared")
fix("Building on the dynamic-programming structure of Kim et al. [11], the allocator chooses the code of each plane within the same bit budget.",
    "Extending the bit-plane-wise protection of Kim et al. [11] to raw pixels, the allocator chooses the code of each plane within the same bit budget, exactly, by dynamic programming.", "kim1")
fix("so that short cycles are avoided; we use it to build our matrices.",
    "so that short cycles are avoided; our matrices are built with a simpler greedy rule in the same spirit (Section 5.3).", "peg1")
fix("(arXiv, 2025-2026) [16].", "(2026) [16].", "year")
fix("over the RADT and RUMT benchmarks", "over the RADT and RUMT benchmarks.", "period")
fix("It is an MSc thesis and has not been peer reviewed; a peer-reviewed conference version exists and may be cited instead.",
    "It is an MSc thesis and has not been peer reviewed.", "note")
fix("Our study addresses this gap with three contributions: an equal-budget comparison of Hamming (7,4) with LDPC codes from (28,16) to (896,512); a closed-form distortion model with an optimal bit-plane allocator that builds on the dynamic-programming structure of Kim et al. [11];",
    "Our study addresses this gap with three contributions: an equal-budget comparison of Hamming (7,4) with LDPC codes from (28,16) to (896,512); a closed-form distortion model with an exact dynamic-programming bit-plane allocator that extends the bit-plane-wise protection of Kim et al. [11] to raw pixels;", "kim2")
fix("on each received symbol [2].", "on each received symbol [30].", "cite-bsc")
rep(">[21]. For<", ">[2]. For<"); log.append("cite-m")
fix("-regular codes built with the progressive edge-growth (PEG) rule of Hu, Eleftheriou and Arnold [14]:",
    "-regular codes built with a greedy edge-by-edge rule in the spirit of the progressive edge-growth (PEG) method of Hu, Eleftheriou and Arnold [14]:", "peg2")
fix(". PEG builds the Tanner graph edge by edge and places each new edge so that short cycles are avoided.",
    ". Full PEG places each new edge so that the shortest cycle through it is as long as possible; our simpler rule only guarantees that no cycle of length 4 is formed (Section 5.3).", "peg3")
fix("-regular, no 4-cycles, PEG<", "-regular, no 4-cycles, PEG-style greedy<", "peg4") if False else None
rep(">-regular, no 4-cycles, PEG<", ">-regular, no 4-cycles, PEG-style greedy<")
rep(">is 1 [21]. Let<", ">is 1 [30]. Let<")
rep(">of [21]. The first variable-to-check messages are<", ">of [30]. The first variable-to-check messages are<")
fix("sum-product algorithm of [21] and [2], not min-sum", "sum-product algorithm of [2], [30], not min-sum", "cite-sp")
fix("Kim, Mersereau and Altunbasak choose the protection of each bit-plane of a compressed stream by dynamic programming [11]. We adopt this dynamic-programming structure for uncompressed 8-bit pixel planes over a BSC (Section 4.5.5).",
    "Kim, Mersereau and Altunbasak assign an unequal amount of forward error correction to each bit-plane of a compressed embedded stream sent over a packet network [11]. We apply this bit-plane-wise idea to uncompressed 8-bit pixel planes over a BSC and choose the codes exactly by dynamic programming (Section 4.5.5).", "kim3")
fix("For a BSC this is the repetition-code error probability of [16] with three repetitions:",
    "For a BSC the vote therefore fails with probability", "cite-rep")
fix("The eye is reported to see no further improvement above roughly 50 dB [21], so the Hamming advantage below",
    "Above roughly 50 dB the root-mean-square error is below one grey level (0.8 at 50 dB), so the Hamming advantage below", "50dB")
rep(">The adaptive variants assume that the receiver knows<", ">The adaptive variants assume that both ends know<")
rep(">and the profile, which consists of eight small integers.<",
    ">(the transmitter needs it to choose the profile) and that the receiver knows the profile, which consists of eight small integers.<")
fix("Burst errors, erasures, fading and synchronisation loss are not modelled, and the decoders use hard decisions only [2].",
    "Burst errors and fading are outside this model; they are tested separately with a Gilbert–Elliott channel and an interleaver in experiment E7 (Sections 5.8 and 7.8). Erasures and synchronisation loss are not modelled, and the decoders use hard decisions only.", "limits")
rep(">. The adaptive variants assume that the receiver knows<", ">. The adaptive variants assume that both ends know<")
rep(">and the 8-integer profile, and the equal-budget DP", ">and that the receiver knows the 8-integer profile, and the equal-budget DP")
fix("Every new parity-check matrix is built column by column with the greedy progressive edge-growth (PEG) rule [14]. Each column has three ones, and the rule never lets two columns share more than one check, so the Tanner graph has no cycles of length 4.",
    "Every new parity-check matrix is built column by column with a greedy rule in the spirit of progressive edge-growth (PEG) [14]. Each column receives three ones. Each one is placed, at random among ties, in a check of the lowest current degree that does not already share a column with the checks chosen for this column. Two columns therefore never share more than one check, and the Tanner graph has no cycles of length 4. Unlike full PEG, the rule does not try to avoid longer cycles.", "peg5")
rep(">Adaptive profiles assume that the receiver knows<", ">Adaptive profiles assume that both ends know<")
rep(">and the profile.<", ">and that the receiver knows the profile.<")
fix("and the drone case study E6 simulated 14,721 transmissions in about 29 minutes. The package is reproducible from the master seed 20261215,",
    "the drone case study E6 simulated 14,721 transmissions in about 29 minutes, and the fading study E7 simulated 3,150 transmissions in about 11 minutes. Every experiment is reproducible from its master seed (20261215 for E1 to E5, 20261216 for E6 and 20261218 for E7),", "seeds")
rep(">6.3 The Six Experiments<", ">6.3 The Seven Experiments<")
fix("Table VII lists the six experiments.", "Table VII lists the seven experiments.", "seven")
hp = find_para("7.4 Robustness When")
rpr = re.search(r"<w:r>(<w:rPr>.*?</w:rPr>)", hp).group(1)
rep("7.4 Robustness When  Is Unknown (E4)</w:t></w:r>",
    "7.4 Robustness When </w:t></w:r>" + M(r("p")) + "<w:r>" + rpr + '<w:t xml:space="preserve"> Is Unknown (E4)</w:t></w:r>')
fix("The study is limited to a memoryless BSC, uncompressed 8-bit images,",
    "The analysis assumes a memoryless BSC, and burst errors are covered only by the Gilbert–Elliott test of Section 7.8, with an interleaver. The study is also limited to uncompressed 8-bit images,", "scope")
rep(">LDPC codes and a receiver that knows<", ">LDPC codes, and both ends knowing<")
rep(">and the profile. In the drone case study", ">(the receiver also knows the profile). In the drone case study")

# ---------- 3. fading: abstract, contributions, conclusion, future work ----------
fix("confirms the predicted crossover between Hamming and fixed UEP at p* = 0.0026.",
    "confirms the predicted crossover between Hamming and fixed UEP at p* = 0.0026. A test on a Gilbert–Elliott fading channel shows that, with an image-wide interleaver, these results hold under burst errors to within 0.8 dB, whereas without it every scheme falls close to uncoded transmission.", "abs")
fix("at low noise, and wherever every bit must be exact.",
    "at low noise, and wherever every bit must be exact. A final test on a fading channel with burst errors shows that an image-wide interleaver keeps these results on a realistic link.", "contrib")
fix("and it covers raw 8-bit images over a memoryless BSC.",
    "and it covers raw 8-bit images over a memoryless BSC, with a separate check on a fading channel with burst errors.", "gap")
fix("when every bit must be exact or the channel is known to be good.",
    "when every bit must be exact or the channel is known to be good. A test on a fading channel showed that these conclusions also hold under burst errors, provided that the coded bits of the image are interleaved before transmission; without interleaving, every scheme falls close to uncoded transmission.", "concl")
fix("9.1 Channels with memory", "9.1 Long fades and soft decisions", "fw1h")
fix("The study assumes a memoryless binary symmetric channel. Real drone links suffer burst errors and fading. Adding interleaving, or a channel model with memory, would show whether the allocator and the closed-form distortion model still hold.",
    "Experiment E7 showed that an image-wide interleaver restores the BSC results for fades of up to about 1000 bits. Two questions remain. For very long fades, about 1% of the image, the error rate of a single image can differ much from the average, so the profile should follow the error rate of each image, or the LDPC planes should keep a margin from their waterfall. A link with soft information, such as BPSK over a fading AWGN channel with soft-decision LDPC decoding, would also give a gain that a hard-decision BSC cannot show.", "fw1")
fix("The receiver is assumed to know p and the protection profile. A practical system should estimate p during transmission and update the profile, while the profile itself is signalled in a short, strongly protected header.",
    "Both ends are assumed to know p, and the receiver to know the protection profile. A practical receiver can estimate p from known pilot bits (about 7,300 bits, 0.8% of the budget, give ±10% at p = 0.05) or blindly from the fraction of failed parity checks, and report it to the transmitter when a return link exists. The profile itself, 24 bits, can be sent in a short header protected by repetition (120 bits with Rep-5). On a one-way link, a profile designed for the worst expected channel is the safe choice (Section 7.4).", "fw2")
fix("Extending the allocator to compressed streams, as in the JPEG2000 study of [21], is the natural next step.",
    "Extending the allocator to compressed streams, as in the JPEG2000 study of [21], is the natural next step. Colour images need no new method: in YCbCr form they add two more 8-bit components, whose planes enter the same allocator with their own weights.", "fw3")

# ---------- 4. new Methods subsection 5.8 ----------
h3 = find_para("6.4 Evaluation Measures")
def H3(t): return re.sub(r">6\.4 Evaluation Measures and Statistics<", ">" + esc(t) + "<", h3)
pG, pB = sub(r("p"), o("G")), sub(r("p"), o("B"))
PGB, PBG = sub(r("P"), o("GB")), sub(r("P"), o("BG"))
piB, lB = sub(r("π"), o("B")), bar(sub(r("ℓ"), o("B")))
pbar = bar(r("p"))
m58 = [H3("5.8 Channel with Memory: Fading Bursts and Interleaving"),
  P(T("The BSC flips bits independently. On a real drone link the signal fades when the line of sight is blocked or the drone turns, and the errors then arrive in bursts. To test whether the results survive such bursts, experiment E7 replaces the BSC with the two-state Gilbert–Elliott channel [35], [36]. The channel is either in a good state G, where each bit is flipped with a small probability "), M(pG),
    T(", or in a bad state B (a fade), where it is flipped with a large probability "), M(pB),
    T(". After each bit it moves from G to B with probability "), M(PGB), T(" and from B to G with probability "), M(PBG),
    T(". The state is therefore a Markov chain, and the length of a fade is geometric with mean")),
  EQ(50, lB, o("="), fr(r("1"), PBG), o(".")),
  P(T("In the long run the channel spends the fraction "), M(piB), T(" of the bits in a fade, and the average crossover probability is")),
  EQ(51, piB, o("="), fr(PGB, PGB + o("+") + PBG), o(","), r("  "), pbar, o("="), piB, pB, o("+"), par(r("1") + o("−") + piB), pG, o(".")),
  P(T("For a fair comparison, the parameters are chosen so that "), M(pbar), T(" equals the "), M(r("p")),
    T(" of the BSC. A fade flips half of the bits ("), M(pB, o("="), r("0.5")), T(", so the receiver learns nothing during it), the good state keeps one tenth of the target rate ("),
    M(pG, o("="), r("0.1"), r("p")), T("), and the mean fade length "), M(lB), T(" is a parameter. Solving (50) and (51) gives")),
  EQ(52, piB, o("="), fr(r("p") + o("−") + pG, pB + o("−") + pG), o(","), r("  "), PBG, o("="), fr(r("1"), lB), o(","), r("  "), PGB, o("="), fr(piB, r("1") + o("−") + piB), PBG, o(".")),
  P(T("At "), M(r("p"), o("="), r("0.05")), T(" and "), M(lB, o("="), r("100")),
    T(" bits this gives "), M(piB, o("≈"), r("0.09")),
    T(": the channel is in a fade about 9% of the time, in about 830 fades per image. A fade of 100 bits puts several errors into each of the roughly 14 Hamming blocks it covers, and many errors into one LDPC block, which none of the codes of this study can correct.")),
  P(B("Interleaver."), T(" The standard remedy is interleaving [37]. All coded bits of the image (at most "), M(sub(r("n"), o("tx")), o("="), r("917,504")),
    T(") form one stream, and the transmitter sends bit "), M(r("j")), T(" at position "), M(r("π"), par(r("j"))),
    T(", where "), M(r("π")), T(" is a fixed pseudo-random permutation known at both ends. The receiver undoes the permutation before decoding, so that")),
  EQ(53, sub(r("x"), r("π") + par(r("j"))), o("="), sub(r("c"), r("j")), o(","), r("  "),
     sub(bar(r("r")) , r("j")), o("="), sub(r("r"), r("π") + par(r("j"))), o("="), sub(r("c"), r("j")), o("⊕"), sub(r("e"), r("π") + par(r("j"))), o(","), r("  "),
     r("j"), o("="), r("1"), o(","), o("…"), o(","), sub(r("n"), o("tx")), o(".")),
  P(T("The permutation keeps the number of errors, and therefore the average "), M(r("p")),
    T(", but spreads each burst over the whole image, so that the bits of one code block are almost never hit by the same fade. It costs no transmitted bits; its cost is a memory of one image (0.11 MB) and a delay of one image, which is acceptable because the image is decoded only after it has been received completely. The decoders are unchanged: they use the average "), M(r("p")), T(" and do not know where the fades are.")),
  P(T("E7 sends the flood image with five schemes (uncoded, Hamming (7,4), LDPC (896,512) and Adaptive DP-UEP with both menus) over three channels: the BSC, the Gilbert–Elliott channel without interleaving (GE), and the Gilbert–Elliott channel with the interleaver (GE + IL). In each trial all schemes read the same error pattern, and GE and GE + IL use the same fades, so that the interleaver is the only difference. The profiles are those designed for the BSC at the same average "), M(r("p")), T(".")),
]
anchor = find_para("6. Experimental Work"); rep(anchor, "".join(m58) + anchor)

# ---------- 5. Experimental work: Table VII row + E7 description ----------
i6 = x.index("E6 Drone case study"); a = x.rfind("<w:tr>", 0, i6); b = x.index("</w:tr>", i6) + 7
e6row = x[a:b]
def tc(t): return f'<w:tc><w:tcPr/><w:p><w:pPr><w:pStyle w:val="MMTabCell"/><w:jc w:val="left"/></w:pPr>{t}</w:p></w:tc>'
e7row = ("<w:tr>" + tc(T("E7 Fading")) + tc(T("Do the results survive burst errors?")) +
         tc(T("Five schemes of E2; BSC, fading, fading + interleaver")) + tc(T("Flood × (5 ") + M(r("p")) + T(" + 3 fade lengths) / 30")) + "</w:tr>")
rep(e6row, e6row + e7row)
e6p = find_para("E1 compares Hamming (7,4) with four LDPC codes")
e7p = P(T("E7 tests the channel with memory of Section 5.8. It sends the flood image of E6 with five schemes over the BSC, the Gilbert–Elliott channel without interleaving and the same channel with the interleaver, at the average crossover probabilities "),
        M(r("p"), o("∈"), par(r("0.005, 0.01, 0.02, 0.05, 0.10"), "{", "}")),
        T(" with a mean fade length of 100 bits, and at "), M(r("p"), o("="), r("0.05")),
        T(" also with mean fade lengths of 10, 1000 and 10,000 bits. It uses 30 trials per point and the master seed 20261218. The count of E7 is 5 values of "), M(r("p")),
        T(" × 3 channels × 5 schemes × 30 trials = 2,250, plus 3 fade lengths × 2 channels × 5 schemes × 30 trials = 900, which gives 3,150."))
rep(e6p, e6p + e7p)

# ---------- 6. Results 7.8 ----------
fig_tpl = find_para("") if False else None
i11 = x.index("Fig. 11. Received flood image"); pstart = x.rfind("<w:p>", 0, x.rfind("<w:p>", 0, i11))
figpara = x[pstart:x.rfind("<w:p>", 0, i11)]
assert "rIdRS8" in figpara
def FIGP(rid, cx, cy, n):
    s = figpara.replace("rIdRS8", rid).replace('id="63"', f'id="{n}"').replace('id="64"', f'id="{n+1}"').replace("media/image9.png", f"media/{rid}.png")
    return re.sub(r'cx="\d+" cy="\d+"', f'cx="{cx}" cy="{cy}"', s)
def CAP(*items): return P(*items, style="MMImgCap")
def TCAP(*items): return P(*items, style="MMTabCap")
V = {  # BSC / GE / GE+IL, flood, burst 100, 30 trials (results/fading/summary.csv)
 "Uncoded": [("24.8","24.9","24.9"),("17.8","17.8","17.9"),("14.9","15.0","14.9")],
 "Hamming (7,4)": [("35.3","25.3","35.3"),("21.9","18.2","22.0"),("16.6","15.2","16.6")],
 "Adaptive DP-UEP (Hamming menu)": [("40.6","25.4","40.4"),("30.0","18.4","30.2"),("24.2","15.3","24.2")],
 "LDPC (896,512)": [("∞","26.9","∞"),("29.6","19.2","30.4"),("15.0","15.6","15.0")],
 "Adaptive DP-UEP (LDPC menu)": [("68.0","26.0","∞"),("49.3","23.0","49.2"),("38.1","18.4","37.5")],
}
rows = [row([cell([T("Scheme")], True, True)] + [cell([M(r("p"), o("="), r(v))], True) for v in ("0.01","0.05","0.10")], head=True)]
for k, vals in V.items():
    rows.append(row([cell([T(k)], left=True)] + [cell([T(" / ".join(t))]) for t in vals]))
tab14 = table([3117, 1600, 1600, 1600], rows)
res = [H3("7.8 Burst Errors and Fading (E7)"),
  P(T("Table XIV compares the three channels at the same average crossover probability with a mean fade of 100 bits, and Fig. 12 varies the mean fade length at "),
    M(r("p"), o("="), r("0.05")), T(". The BSC column was rerun with the same 30 trials, so it differs slightly from Table XIII.")),
  TCAP(T("TABLE XIV. FLOOD IMAGE, PSNR IN dB OVER BSC / GILBERT–ELLIOTT CHANNEL WITHOUT INTERLEAVING / WITH INTERLEAVING (MEAN FADE 100 BITS, 30 TRIALS PER POINT; ∞: EVERY TRIAL ERROR-FREE)")),
  tab14,
  P(T("Analysis.")),
  P(B("Without interleaving the codes fail."), T(" A fade puts several errors into every block it touches, more than Hamming (7,4) or a single LDPC block can correct, and the decoder then even adds errors. At "),
    M(r("p"), o("="), r("0.05")),
    T(" Hamming falls from 21.9 to 18.2 dB and Adaptive DP-UEP (Hamming menu) from 30.0 to 18.4 dB, almost the 17.8 dB of uncoded transmission, and Adaptive DP-UEP (LDPC menu) falls from 49.3 to 23.0 dB. The MSB-plane error rate of Hamming stays at 4.5×10⁻², close to the raw "),
    M(r("p")), T(".")),
  P(B("With interleaving the BSC results return."), T(" For every scheme and every "), M(r("p")),
    T(" the PSNR over GE + IL is within 0.8 dB of the BSC wherever it is below 60 dB, and the UEP gains of Section 7.2 remain: at "), M(r("p"), o("="), r("0.05")),
    T(" Adaptive DP-UEP gains 8.1 dB over Hamming (30.2 against 22.0 dB) and 18.8 dB over LDPC (896,512) (49.2 against 30.4 dB). The interleaver turns the bursts back into errors that are almost independent at the scale of a code block, which is the BSC that the allocator and the distortion model assume.")),
  FIGP("rIdRS9", 5000000, 2329545, 101),
  CAP(T("Fig. 12. PSNR versus mean fade length at an average "), M(r("p"), o("="), r("0.05")),
      T(", flood image, 30 trials per point. Solid: with the image-wide interleaver; dashed: without. Filled markers: Adaptive DP-UEP; open markers: equal protection.")),
  P(B("Long fades."), T(" With the interleaver, Adaptive DP-UEP (Hamming menu) stays at about 30 dB for every fade length. The LDPC schemes are more sensitive: Adaptive DP-UEP (LDPC menu) falls from 49.2 dB at 100 bits to 45.7 dB at 1000 bits and 35.3 dB at 10,000 bits (Fig. 12). A fade of 10,000 bits is about 1% of the image, so an image contains only about eight fades, and the error rate of a single image varies from trial to trial (up to 0.09 at an average of 0.05). The rate-1/2 LDPC planes then sometimes cross their waterfall. The median PSNR stays at 49.7 dB, but a few bad images lower the pooled value. Without the interleaver all schemes are close to uncoded transmission for fades of 1000 bits or more.")),
  FIGP("rIdRS10", 5270000, 2532930, 103),
  CAP(T("Fig. 13. Received flood image at an average "), M(r("p"), o("="), r("0.05")),
      T(" with a mean fade of 100 bits (one trial; the PSNR is that of this trial). Top: Gilbert–Elliott channel without interleaving. Bottom: the same fades with the image-wide interleaver.")),
  P(T("Fig. 13 shows the effect. Without interleaving the fades appear as short horizontal streaks of wrong pixels, because the bits of neighbouring pixels are sent one after another. With the interleaver the image looks like the BSC case of Fig. 11. The practical conclusion is that an image-wide interleaver is necessary on a fading link and sufficient for fades that are short compared with the image. It costs no bits, only one image of memory and delay. For very long fades, the error rate of each image should be estimated and the profile adapted to it (Section 9).")),
]
h79 = find_para("7.8 Trade-offs and Limitations").replace(">7.8 Trade-offs", ">7.9 Trade-offs"); rep(h79, "".join(res) + h79)

# ---------- 7. references ----------
r34 = find_para("[34]")
def REF(n, a, it, c):
    s = r34.replace("[34]", f"[{n}]")
    s = s.replace(esc("A. Horé and D. Ziou, “Image quality metrics: PSNR vs. SSIM,” in "), esc(a))
    s = s.replace("Proc. 20th Int. Conf. Pattern Recognit. (ICPR)", esc(it))
    return s.replace(", Istanbul, Turkey, 2010, pp. 2366–2369.", esc(c))
refs = (REF(35, "E. N. Gilbert, “Capacity of a burst-noise channel,” ", "Bell Syst. Tech. J.", ", vol. 39, no. 5, pp. 1253–1265, Sep. 1960.") +
        REF(36, "E. O. Elliott, “Estimates of error rates for codes on burst-noise channels,” ", "Bell Syst. Tech. J.", ", vol. 42, no. 5, pp. 1977–1997, Sep. 1963.") +
        REF(37, "J. G. Proakis and M. Salehi, ", "Digital Communications", ", 5th ed. New York, NY, USA: McGraw-Hill, 2008."))
rep(r34, r34 + refs)

# ---------- 8. media, rels, save ----------
open(docp, "w", encoding="utf-8").write(x)
shutil.copy(FIG + "fig_fading_burst.png", os.path.join(X, "word/media/rIdRS9.png"))
shutil.copy(FIG + "fig_fading_grid.png", os.path.join(X, "word/media/rIdRS10.png"))
relp = os.path.join(X, "word/_rels/document.xml.rels"); rel = open(relp, encoding="utf-8").read()
T_IMG = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
rel = rel.replace("</Relationships>", f'<Relationship Id="rIdRS9" Type="{T_IMG}" Target="media/rIdRS9.png"/><Relationship Id="rIdRS10" Type="{T_IMG}" Target="media/rIdRS10.png"/></Relationships>')
open(relp, "w", encoding="utf-8").write(rel)
names = zipfile.ZipFile(SRC).namelist() + ["word/media/rIdRS9.png", "word/media/rIdRS10.png"]
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for n in names: z.write(os.path.join(X, n), n)
print("saved", OUT, "| text fixes:", len(log))

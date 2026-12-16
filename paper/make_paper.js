// Builds the revised paper as a Word document with native (OMML) equations.
const fs = require("fs");
const path = require("path");
const d = require("docx");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType,
  AlignmentType, BorderStyle, ShadingType, TabStopType, LevelFormat, Footer, PageNumber,
  Math: OMath, MathRun, MathFraction, MathSuperScript, MathSubScript, MathSubSuperScript,
  MathSum, MathRoundBrackets, MathFunction,
} = d;

const SIM = process.argv[2];          // uep_simulation folder
const OUT = process.argv[3];
const FIG = path.join(SIM, "results", "figures");
const FONT = "Times New Roman";
const TEXT_W = 9360;                  // 6.5 in

// ------------------------------------------------------------------ citations (IEEE order of first use)
const REFS = {
  hamming: 'R. W. Hamming, "Error detecting and error correcting codes," *Bell Syst. Tech. J.*, vol. 29, no. 2, pp. 147–160, Apr. 1950.',
  gallager: 'R. G. Gallager, "Low-density parity-check codes," *IRE Trans. Inf. Theory*, vol. IT-8, no. 1, pp. 21–28, Jan. 1962.',
  mackay: 'D. J. C. MacKay, "Good error-correcting codes based on very sparse matrices," *IEEE Trans. Inf. Theory*, vol. 45, no. 2, pp. 399–431, Mar. 1999.',
  andrews: 'K. S. Andrews, D. Divsalar, S. Dolinar, J. Hamkins, C. R. Jones, and F. Pollara, "The development of turbo and LDPC codes for deep-space applications," *Proc. IEEE*, vol. 95, no. 11, pp. 2142–2156, Nov. 2007.',
  kudekar: 'T. Richardson and S. Kudekar, "Design of low-density parity check codes for 5G new radio," *IEEE Commun. Mag.*, vol. 56, no. 3, pp. 28–34, Mar. 2018.',
  masnick: 'B. Masnick and J. Wolf, "On linear unequal error protection codes," *IEEE Trans. Inf. Theory*, vol. IT-13, no. 4, pp. 600–607, Oct. 1967.',
  albanese: 'A. Albanese, J. Blömer, J. Edmonds, M. Luby, and M. Sudan, "Priority encoding transmission," *IEEE Trans. Inf. Theory*, vol. 42, no. 6, pp. 1737–1744, Nov. 1996.',
  hagenauer: 'J. Hagenauer, "Rate-compatible punctured convolutional codes (RCPC codes) and their applications," *IEEE Trans. Commun.*, vol. 36, no. 4, pp. 389–400, Apr. 1988.',
  rahnavard: 'N. Rahnavard, H. Pishro-Nik, and F. Fekri, "Unequal error protection using partially regular LDPC codes," *IEEE Trans. Commun.*, vol. 55, no. 3, pp. 387–391, Mar. 2007.',
  pan: 'X. Pan, A. H. Banihashemi, and A. Cuhadar, "Progressive transmission of images over fading channels using rate-compatible LDPC codes," *IEEE Trans. Image Process.*, vol. 15, no. 12, pp. 3627–3635, Dec. 2006.',
  bourts: 'E. Bourtsoulatze, D. B. Kurka, and D. Gündüz, "Deep joint source-channel coding for wireless image transmission," *IEEE Trans. Cogn. Commun. Netw.*, vol. 5, no. 3, pp. 567–579, Sep. 2019.',
  fayaz: 'N. Fayaz, A. Shreshtha, S. R. Sarangi, R. K. Mallik, and B. Lall, "Semantic-aided image transmission system with unequal error protection for next-generation communication networks," in *Proc. IEEE Wireless Commun. Netw. Conf. (WCNC)*, Dubai, UAE, 2024, pp. 1–6.',
  lin: 'S. Lin and D. J. Costello, *Error Control Coding*, 2nd ed. Upper Saddle River, NJ, USA: Pearson Prentice Hall, 2004.',
  cover: 'T. M. Cover and J. A. Thomas, *Elements of Information Theory*, 2nd ed. Hoboken, NJ, USA: Wiley, 2006.',
  nasa: 'NASA/JPL-Caltech, "High-resolution still image of Perseverance\'s landing," Photojournal PIA24428, Feb. 2021. Accessed: Dec. 16, 2026. [Online]. Available: https://science.nasa.gov/photojournal/high-resolution-still-image-of-perseverances-landing',
  wang: 'Z. Wang, A. C. Bovik, H. R. Sheikh, and E. P. Simoncelli, "Image quality assessment: From error visibility to structural similarity," *IEEE Trans. Image Process.*, vol. 13, no. 4, pp. 600–612, Apr. 2004.',
  hore: 'A. Horé and D. Ziou, "Image quality metrics: PSNR vs. SSIM," in *Proc. 20th Int. Conf. Pattern Recognit. (ICPR)*, Istanbul, Turkey, 2010, pp. 2366–2369.',
  peg: 'X.-Y. Hu, E. Eleftheriou, and D. M. Arnold, "Regular and irregular progressive edge-growth Tanner graphs," *IEEE Trans. Inf. Theory*, vol. 51, no. 1, pp. 386–398, Jan. 2005.',
  richardson01: 'T. J. Richardson and R. L. Urbanke, "The capacity of low-density parity-check codes under message-passing decoding," *IEEE Trans. Inf. Theory*, vol. 47, no. 2, pp. 599–618, Feb. 2001.',
  mct: 'T. Richardson and R. Urbanke, *Modern Coding Theory*. Cambridge, U.K.: Cambridge Univ. Press, 2008.',
  skimage: 'S. van der Walt et al., "scikit-image: Image processing in Python," *PeerJ*, vol. 2, Art. no. e453, Jun. 2014, doi: 10.7717/peerj.453.',
  erdelj: 'M. Erdelj, E. Natalizio, K. R. Chowdhury, and I. F. Akyildiz, "Help from the sky: Leveraging UAVs for disaster management," *IEEE Pervasive Comput.*, vol. 16, no. 1, pp. 24–32, Jan.–Mar. 2017.',
  zeng: 'Y. Zeng, R. Zhang, and T. J. Lim, "Wireless communications with unmanned aerial vehicles: Opportunities and challenges," *IEEE Commun. Mag.*, vol. 54, no. 5, pp. 36–42, May 2016.',
  gupta: 'L. Gupta, R. Jain, and G. Vaszkun, "Survey of important issues in UAV communication networks," *IEEE Commun. Surveys Tuts.*, vol. 18, no. 2, pp. 1123–1152, 2nd Quart. 2016.',
  kyrkou: 'C. Kyrkou and T. Theocharides, "Deep-learning-based aerial image classification for emergency response applications using unmanned aerial vehicles," in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. Workshops (CVPRW)*, Long Beach, CA, USA, 2019, pp. 517–525.',
  floodimg: 'U.S. Department of Agriculture, "Flooded Baton Rouge 20160815-OC-DOD-0009," Wikimedia Commons, Aug. 2016. Licensed under CC BY 2.0 (https://creativecommons.org/licenses/by/2.0/); cropped, resized and converted to grayscale for this study. Accessed: Dec. 16, 2026. [Online]. Available: https://commons.wikimedia.org/wiki/File:Flooded_Baton_Rouge_20160815-OC-DOD-0009.jpg',
  usgsimg: 'C. E. Meyer, U.S. Geological Survey, "Aerial view of collapsed buildings," Loma Prieta earthquake, Marina District, CA, USA, Oct. 1989, public domain. Accessed: Dec. 16, 2026. [Online]. Available: https://www.usgs.gov/media/images/aerial-view-collapsed-buildings',
  fireimg: 'USDA Forest Service, Region 6 State and Private Forestry, Forest Health Protection, "Olympic National Park wildfire 2016," Wikimedia Commons, Jul. 2016, public domain. Accessed: Dec. 16, 2026. [Online]. Available: https://commons.wikimedia.org/wiki/File:Olympic_National_Park_wildfire_2016.jpg',
};
const order = [];
const cite = (keys) => {
  const n = keys.split(",").map((k) => {
    k = k.trim();
    if (!REFS[k]) throw new Error("unknown ref " + k);
    if (!order.includes(k)) order.push(k);
    return order.indexOf(k) + 1;
  });
  // IEEE: three or more consecutive numbers are written as a range, [6]–[8]
  const out = [];
  for (let i = 0; i < n.length; ) {
    let j = i;
    while (j + 1 < n.length && n[j + 1] === n[j] + 1) j++;
    if (j - i >= 2) out.push(`[${n[i]}]–[${n[j]}]`);
    else for (let t = i; t <= j; t++) out.push(`[${n[t]}]`);
    i = j + 1;
  }
  return out.join(", ");
};

// ------------------------------------------------------------------ text helpers
let figN = 0, tabN = 0, eqN = 0;
const FIGS = {}, TABS = {}, EQS = {};
const roman = (n) => ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"][n - 1];
// Labels are assigned in reading order before the body is built (first pass).
function fill(s) {
  return s.replace(/\[\[([^\]]+)\]\]/g, (_, k) => cite(k))
    .replace(/\{fig:(\w+)\}/g, (_, k) => { if (!FIGS[k]) throw new Error("fig " + k); return "Fig. " + FIGS[k]; })
    .replace(/\{tab:(\w+)\}/g, (_, k) => { if (!TABS[k]) throw new Error("tab " + k); return "Table " + roman(TABS[k]); })
    .replace(/\{eq:(\w+)\}/g, (_, k) => { if (!EQS[k]) throw new Error("eq " + k); return "(" + EQS[k] + ")"; });
}
// **bold** and *italic* inside paragraphs
// typography: curly quotes and apostrophes, no line break between a number and its unit
const typo = (t) => t.replace(/"([^"]*)"/g, "\u201C$1\u201D").replace(/'/g, "\u2019")
  .replace(/(\d) (dB|bits|%)/g, "$1\u00A0$2");
// plain text -> runs; x^{..} superscript, x_{..} subscript (variable italic), p as a variable italic
function plain(t, base) {
  const out = [];
  t.split(/([A-Za-zβερΔλ]?_\{[^}]+\}|\^\{[^}]+\}|(?<![A-Za-z0-9_./(-])p(?=\*|\s?[=≤≥<>≈∈])|p\*)/).forEach((u) => {
    if (!u) return;
    let m;
    if ((m = u.match(/^([A-Za-zβερΔλ]?)_\{([^}]+)\}$/))) {
      if (m[1]) out.push(new TextRun({ text: m[1], italics: true, ...base }));
      out.push(new TextRun({ text: m[2], italics: true, subScript: true, ...base }));
    } else if ((m = u.match(/^\^\{([^}]+)\}$/))) out.push(new TextRun({ text: m[1], superScript: true, ...base }));
    else if (u === "p" || u === "p*") out.push(new TextRun({ text: u, italics: true, ...base }));
    else out.push(new TextRun({ text: u, ...base }));
  });
  return out;
}
function runs(s, base = {}) {
  const out = [];
  typo(s).split(/(\*\*[^*]+\*\*|\*[^*]+\*)/).forEach((t) => {
    if (!t) return;
    if (t.startsWith("**")) out.push(...plain(t.slice(2, -2), { bold: true, ...base }));
    else if (t.startsWith("*")) out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...base }));
    else out.push(...plain(t, base));
  });
  return out;
}
const P = (s, o = {}) => new Paragraph({ children: runs(fill(s)), alignment: AlignmentType.JUSTIFIED,
  spacing: { after: 100, line: 264 }, indent: o.noIndent ? undefined : { firstLine: 288 }, ...o.para });
const H1 = (s) => new Paragraph({ children: [new TextRun({ text: s, bold: true, font: FONT, size: 24 })],
  alignment: AlignmentType.LEFT, spacing: { before: 240, after: 120 }, keepNext: true });
const H2 = (s) => new Paragraph({ children: [new TextRun({ text: s, bold: true, italics: true, font: FONT, size: 22 })],
  spacing: { before: 160, after: 80 }, keepNext: true });
const bullet = (s) => new Paragraph({ children: runs(fill(s)), numbering: { reference: "bul", level: 0 },
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 60, line: 264 } });
const step = (s) => new Paragraph({ children: runs(fill(s)), numbering: { reference: "num", level: 0 },
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 60, line: 264 } });

// ------------------------------------------------------------------ math helpers
const r = (t) => new MathRun(t);
const frac = (a, b) => new MathFraction({ numerator: [].concat(a), denominator: [].concat(b) });
const sup = (x, s) => new MathSuperScript({ children: [].concat(x), superScript: [].concat(s) });
const sub = (x, s) => new MathSubScript({ children: [].concat(x), subScript: [].concat(s) });
const subsup = (x, b, s) => new MathSubSuperScript({ children: [].concat(x), subScript: [].concat(b), superScript: [].concat(s) });
const sum = (b, s, body) => new MathSum({ children: [].concat(body), subScript: [].concat(b), ...(s ? { superScript: [].concat(s) } : {}) });
const br = (x) => new MathRoundBrackets({ children: [].concat(x) });
const fn = (name, x) => new MathFunction({ name: [].concat(typeof name === "string" ? r(name) : name), children: [].concat(x) });
function EQ(key, parts) {
  return () => new Paragraph({
    tabStops: [{ type: TabStopType.CENTER, position: TEXT_W / 2 }, { type: TabStopType.RIGHT, position: TEXT_W }],
    spacing: { before: 80, after: 100 }, keepLines: true,
    children: [new TextRun("\t"), new OMath({ children: [].concat(parts) }), new TextRun({ text: `\t(${EQS[key]})`, font: FONT, size: 22 })],
  });
}

// ------------------------------------------------------------------ figures and tables
function pngSize(f) { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; }
function FIGURE(key, file, widthIn, caption) {
  return () => {
    const f = path.join(FIG, file + ".png"), [w, h] = pngSize(f), wpx = widthIn * 96;
    return [
      new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 },
        children: [new ImageRun({ type: "png", data: fs.readFileSync(f), transformation: { width: wpx, height: wpx * h / w } })] }),
      new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 160 },
        children: [new TextRun({ text: `Fig. ${FIGS[key]}. `, bold: true, font: FONT, size: 18 }), ...runs(fill(caption), { size: 18 })] }),
    ];
  };
}
const thin = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
function TABLE(key, caption, head, rows, widths) {
  return () => {
    const total = widths.reduce((a, b) => a + b, 0);
    const cell = (t, i, isHead, last) => new TableCell({
      width: { size: widths[i], type: WidthType.DXA },
      margins: { top: 30, bottom: 30, left: 70, right: 70 },
      borders: { top: isHead ? thin : none, bottom: isHead || last ? thin : none, left: none, right: none },
      shading: isHead ? { type: ShadingType.CLEAR, fill: "F2F2F2", color: "auto" } : undefined,
      children: [new Paragraph({ alignment: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER, keepNext: !last,
        children: runs(String(t), { size: 18, bold: isHead || undefined }) })],
    });
    return [
      new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 160, after: 30 },
        children: [new TextRun({ text: `TABLE ${roman(TABS[key])}`, font: FONT, size: 18 })] }),
      new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { after: 60 },
        children: runs(fill(caption).toUpperCase().replace(/Ρ = N\/K/g, "ρ = n/k").replace(/\bP = /g, "p = ").replace(/ IN DB/g, " IN dB"), { size: 16 }) }),
      new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, alignment: AlignmentType.CENTER,
        rows: [new TableRow({ tableHeader: true, cantSplit: true, children: head.map((t, i) => cell(t, i, true, false)) }),
          ...rows.map((row, j) => new TableRow({ cantSplit: true, children: row.map((t, i) => cell(t, i, false, j === rows.length - 1)) }))] }),
      new Paragraph({ spacing: { after: 80 }, children: [] }),
    ];
  };
}

// ================================================================== CONTENT
// Each entry is a function (so labels can be numbered before text is filled), a string, or an array.
const body = [];
const add = (...x) => body.push(...x);
const fig = (key, ...a) => { FIGS[key] = ++figN; add(FIGURE(key, ...a)); };
const tab = (key, ...a) => { TABS[key] = ++tabN; add(TABLE(key, ...a)); };
const eq = (key, parts) => { EQS[key] = ++eqN; add(EQ(key, parts)); };
// Labels used in text before their figure/table appears are declared early here.
const pre = (kind, keys) => keys.forEach((k) => { if (kind === "fig") FIGS[k] = ++figN; else TABS[k] = ++tabN; });

// The figures and tables are defined in reading order; numbering is fixed up front.
pre("fig", ["flow", "blk", "main", "alloc", "vis", "abl", "imgs", "drone", "dgrid"]);
pre("tab", ["codes", "exps", "matlab", "blk", "main", "abl", "imgs", "drone"]);
figN = 0; tabN = 0;
const figAt = (key, ...a) => add(FIGURE(key, ...a));
const tabAt = (key, ...a) => add(TABLE(key, ...a));

// ---------------- I. Introduction
add(() => H1("1. Introduction"));
add(() => P("A digital image is a long bit sequence, but its bits are not equally important. Flipping the most significant bit (MSB) of an 8-bit pixel changes its value by 128, whereas flipping the least significant bit (LSB) changes it by one. Classical error-control codes, from the Hamming code [[hamming]] to low-density parity-check (LDPC) codes [[gallager,mackay]] used in deep-space [[andrews]] and 5G [[kudekar]] links, protect every bit equally. For images this is wasteful: most of the redundancy is spent on bits whose loss is almost invisible."));
add(() => P("Our earlier report compared uncoded transmission, Hamming (7,4) and a long LDPC (1008,506) code on a Mars image. Its main weakness was that the LDPC system transmitted 13.9% more bits than Hamming, so better quality could not be credited to the code. A later revision used a short (28,16) LDPC code at the Hamming rate of 4/7 and found that the two codes were almost indistinguishable. Neither study asked the question that matters for images: **given a fixed number of transmitted bits, where should the redundancy go?**"));
add(() => P("The question is practical. A drone that surveys a flood, an earthquake or a forest fire must send images to a ground station over a weak, one-way wireless link, with little on-board energy and often no time for retransmission [[erdelj,zeng,gupta]]. The same holds for planetary rovers, whose links are long and slow [[andrews]]. In both cases the bit budget is fixed, the channel is noisy, and a damaged MSB can create a bright dot that an operator or an automatic classifier [[kyrkou]] may mistake for an object."));
add(() => P("We answer this question for a binary symmetric channel (BSC). Every coded scheme is limited to exactly the Hamming budget of 917,504 transmitted bits per 256 × 256 image (14 bits per pixel). Within this budget we compare equal error protection (EEP) with unequal error protection (UEP), in which each bit-plane receives a code chosen according to its effect on the pixel error. Our contributions are:"));
add(() => bullet("**An equal-budget comparison framework.** Hamming (7,4) is compared with four LDPC codes of the same rate 4/7, from (28,16) to (896,512), so that block length is the only design variable (Section 7.1)."));
add(() => bullet("**A bit-plane UEP allocator with a closed-form distortion model.** The expected mean squared error (MSE) is written as a weighted sum of per-plane bit error rates, and the best code for every plane is found exactly by dynamic programming. We verified the result against all 390,625 possible Hamming-family profiles (Sections 5 and 6)."));
add(() => bullet("**An extensive evaluation.** We ran 11,120 image transmissions over 13 noise levels and four images, plus 14,721 in the drone case study. The evaluation includes an ablation that separates the UEP gain from the gain of simply discarding bit-planes, and a robustness test of a non-adaptive profile (Section 7). A separate MATLAB implementation, written by a team member, reproduces the simulated PSNR of the fixed UEP scheme (Section 6)."));
add(() => bullet("**A drone case study.** Three aerial disaster images are sent with seven schemes over matched channel noise; the measured crossover between Hamming and fixed UEP agrees with the predicted p* = 0.0026 (Section 7.7)."));
add(() => bullet("**A reproducible package and a live demonstration** in which any image is transmitted and decoded in about six seconds on a laptop."));
add(() => P("We do not claim a new code or decoder: UEP codes date back to 1967 [[masnick]], and UEP for images has been studied with several code families. Our contribution is a transparent equal-budget study that quantifies how much image quality UEP buys for simple and for modern codes, and when it does not help."));

// ---------------- II. Related work
add(() => H1("2. Related Work"));
add(() => P("*Error-correcting codes.* Hamming introduced single-error-correcting block codes [[hamming]]. Gallager proposed sparse parity-check codes with iterative decoding [[gallager]], and MacKay showed that such codes approach channel capacity under sum-product decoding [[mackay]]. Density evolution explains the sharp \"waterfall\" of long LDPC codes [[richardson01]]. Today LDPC codes protect deep-space telemetry [[andrews]] and the 5G data channel [[kudekar]]. Standard texts cover the theory used here [[lin,mct,cover]]."));
add(() => P("*Unequal error protection.* Masnick and Wolf defined linear UEP codes, in which different message bits enjoy different minimum distances [[masnick]]. Priority encoding transmission assigns redundancy by priority so that receivers can decode important parts first [[albanese]]. Rate-compatible punctured convolutional codes made UEP practical by changing the code rate within one stream [[hagenauer]], and partially regular LDPC codes achieve UEP inside a single LDPC code [[rahnavard]]."));
add(() => P("*Image transmission.* Rate-compatible LDPC codes have been used for progressive image transmission over fading channels [[pan]]. Deep joint source-channel coding replaces separate compression and coding with a neural network [[bourts]], and recent semantic systems apply UEP to image regions of different importance using LDPC and polar codes [[fayaz]]. These works use compressed or learned representations; we instead study raw bit-planes, where the importance of each plane is known exactly, which makes the gain of UEP easy to measure and explain."));

// ---------------- III. System model
add(() => H1("3. System Model"));
add(() => P("{fig:flow} summarizes the system. The image is split into eight bit-planes, each plane is encoded with its own code, all coded bits are sent through the same BSC, and the receiver decodes each plane and rebuilds the image."));
figAt("flow", "fig1_system_flowchart", 5.2, "Transmission chain used in all experiments. For equal error protection every plane uses the same code; for UEP the allocator of Section 5 chooses the code of each plane from the channel error probability p and the bit budget.");
add(() => H2("3.1 Image and bit-planes"));
add(() => P("The test image is the NASA/JPL-Caltech photograph PIA24428 of the Perseverance landing [[nasa]], converted to an 8-bit grayscale 256 × 256 image (N = 65,536 pixels, L = 524,288 bits). Three standard test images from scikit-image [[skimage]] (cameraman, moon and coins) are used to check generality. Pixel i is written in binary as"));
eq("planes", [sub(r("x"), r("i")), r("="), sum([r("q=0")], [r("7")], [sup(r("2"), r("q")), sub(r("b"), r("q,i"))])]);
add(() => P("where b_{q,i} ∈ {0,1} is bit q of pixel i. Bit-plane q is the set of all bits b_{q,i}; plane 7 is the MSB plane and plane 0 the LSB plane.", { noIndent: true }));
add(() => H2("3.2 Linear block codes"));
add(() => P("A binary linear (n,k) code maps a k-bit message m to an n-bit codeword with a generator matrix G; every codeword satisfies the parity-check equations defined by H [[lin]]:"));
eq("code", [r("c"), r("="), r("m"), r("G"), r(",     "), r("H"), sup(r("c"), r("T")), r("="), r("0"), r("  "), br([r("mod 2")])]);
add(() => P("The expansion of the code, ρ = n/k, is the number of transmitted bits per information bit.", { noIndent: true }));
add(() => H2("3.3 Channel"));
add(() => P("The BSC flips every transmitted bit independently with crossover probability p:"));
eq("bsc", [r("r"), r("="), r("c"), r("⊕"), r("e"), r(",     "), r("P"), br([sub(r("e"), r("j")), r("="), r("1")]), r("="), r("p")]);
add(() => P("We test 13 values, p ∈ {0.001, 0.005, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.10, 0.12, 0.15}. The capacity of the BSC, C(p) = 1 − H₂(p), falls from 0.71 at p = 0.05 to 0.39 at p = 0.15 [[cover]]; the coded rate 4/7 ≈ 0.571 therefore exceeds capacity when p > 0.088.", { noIndent: true }));
add(() => H2("3.4 Equal bit budget"));
add(() => P("Let c_{q} be the code used for plane q and ρ(c_{q}) its expansion. Every coded scheme must respect the Hamming (7,4) budget of 14 transmitted bits per pixel:"));
eq("budget", [sum([r("q=0")], [r("7")], [r("ρ"), br([sub(r("c"), r("q"))])]), r("≤"), r("8"), r("×"), frac(r("7"), r("4")), r("="), r("14")]);
add(() => P("A plane may also be *dropped* (ρ = 0); the receiver then replaces it with the middle of the missing range. The UEP profile itself (eight small integers) is assumed known to the receiver.", { noIndent: true }));
add(() => H2("3.5 Quality measures"));
add(() => P("Payload bit error rate (BER) counts wrong image bits after decoding. Image quality is measured by the peak signal-to-noise ratio,"));
eq("psnr", [r("PSNR"), r("="), r("10"), fn(sub(r("log"), r("10")), frac(sup(r("255"), r("2")), r("MSE"))), r("  dB,    MSE"), r("="), frac(r("1"), r("N")), sum([r("i")], null, [sup(br([sub(r("x"), r("i")), r("−"), sub(r("x̂"), r("i"))]), r("2"))])]);
add(() => P("where x̂ is the received image, and by the structural similarity index (SSIM) with an 11 × 11 Gaussian window (σ = 1.5) [[wang]]. PSNR is computed from the MSE pooled over all trials of a condition, so that error-free trials (MSE = 0) are included; values above 65 dB mean that only a few bits were wrong. Because PSNR and SSIM can disagree [[hore]], both are reported, together with the number of bit-exact images.", { noIndent: true }));

// ---------------- IV. Codes
add(() => H1("4. Channel Codes"));
add(() => H2("4.1 Hamming (7,4) and repetition codes"));
add(() => P("Hamming (7,4) appends three parity bits to four message bits and corrects any single error through its syndrome [[hamming]]. Its information-bit error rate is obtained exactly by enumerating all 128 error patterns e:"));
eq("ham", [subsup(r("P"), r("b"), r("H")), br(r("p")), r("="), frac(r("1"), r("4")), sum([r("e")], null, [sup(r("p"), r("w(e)")), sup(br([r("1−p")]), r("7−w(e)")), r("δ(e)")])]);
add(() => P("where w(e) is the weight of e and δ(e) the number of wrong message bits after decoding it. A two-error pattern is always decoded to a wrong codeword, so Hamming can add a third error. The n-fold repetition code sends each bit n times and decides by majority; for n = 3,", { noIndent: true }));
eq("rep", [subsup(r("P"), r("b"), r("R3")), br(r("p")), r("="), r("3"), sup(r("p"), r("2")), r("−"), r("2"), sup(r("p"), r("3"))]);
add(() => P("Repetition is a poor code at equal rate but an excellent tool for UEP, because its very low rate can be applied to just one or two important planes.", { noIndent: true }));
add(() => H2("4.2 LDPC codes"));
add(() => P("Each new LDPC parity-check matrix has three ones per column and nearly equal row weights. It is built column by column with a greedy progressive edge-growth rule [[peg]] that never lets two columns share more than one check (no length-4 cycles), and it is accepted only if it has full rank. Columns are then reordered so that encoding is systematic, c = [m | mA]. {tab:codes} lists all codes. The (28,16) matrix of our previous study is kept unchanged; a regular (28,16) code without 4-cycles cannot exist, because its 28 columns would need 84 distinct pairs of checks from only 66."));
tabAt("codes", "Channel codes used in the experiments (ρ = n/k transmitted bits per information bit)",
  ["Code", "ρ", "Use", "Construction"],
  [["Uncoded", "1", "baseline, UEP", "—"],
   ["Repetition-3 / -5", "3 / 5", "Hamming-family UEP", "majority vote"],
   ["Hamming (7,4)", "1.75", "EEP, UEP", "syndrome decoding"],
   ["LDPC (28,16)", "1.75", "EEP", "previous study, irregular"],
   ["LDPC (112,64), (448,256), (896,512)", "1.75", "EEP, block length", "(3,7)-regular, no 4-cycles"],
   ["LDPC (640,512), (768,512), (1024,512)", "1.25, 1.5, 2", "LDPC-family UEP", "column weight 3"],
   ["LDPC (1536,512), (2048,512)", "3, 4", "LDPC-family UEP", "column weight 3"]],
  [3300, 1300, 2160, 2600]);
add(() => H2("4.3 Belief-propagation decoding"));
add(() => P("LDPC codes are decoded with the sum-product algorithm in the log domain [[mct]]. The decoder starts from the channel log-likelihood ratio of each received bit,"));
eq("llr", [sub(r("ℓ"), r("j")), r("="), br([r("1"), r("−"), r("2"), sub(r("r"), r("j"))]), fn("ln", [frac(r("1−p"), r("p"))])]);
add(() => P("and repeatedly exchanges messages between variable nodes v and check nodes c. A check node sends to each neighbour", { noIndent: true }));
eq("check", [sub(r("u"), r("c→v")), r("="), r("2"), sup(r("tanh"), r("−1")), br([sub(r("∏"), r("v′∈N(c)∖v")), fn("tanh", frac(sub(r("λ"), r("v′→c")), r("2")))])]);
add(() => P("where λ_{v′→c} is the variable-to-check message: the channel value plus all other incoming check messages. Decoding stops when every parity check is satisfied or after 50 iterations; a block that never converges keeps its last hard decision and its errors are counted.", { noIndent: true }));

// ---------------- V. UEP allocation
add(() => H1("5. Proposed Importance-Aware UEP Allocation"));
add(() => H2("5.1 Distortion model"));
add(() => P("If bit q of pixel i is wrong (ε_{q,i} = 1), the pixel changes by ±2^{q}, with the sign s_{q,i} = 1 − 2b_{q,i}. The pixel error is therefore"));
eq("delta", [sub(r("Δ"), r("i")), r("="), sum([r("q=0")], [r("7")], [sup(r("2"), r("q")), sub(r("s"), r("q,i")), sub(r("ε"), r("q,i"))])]);
add(() => P("With independent planes whose decoded bit error rates are β_{q}, the expected MSE is", { noIndent: true }));
eq("mse", [r("E"), r("["), r("MSE"), r("]"), r("="), sum([r("q")], null, [sup(r("4"), r("q")), sub(r("β"), r("q")), br([r("1−"), sub(r("β"), r("q"))])]), r("+"), frac(r("1"), r("N")), sum([r("i")], null, [sup(br([sum([r("q")], null, [sup(r("2"), r("q")), sub(r("s"), r("q,i")), sub(r("β"), r("q"))])]), r("2"))])]);
add(() => P("The first term dominates when the β_{q} are small, which gives the simple design rule: **an error in plane q costs 4^{q}**. One MSB error costs as much as 16,384 LSB errors, while BER counts both equally. Equation {eq:mse} is also used to predict PSNR before any simulation (Section 7.6).", { noIndent: true }));
add(() => H2("5.2 Optimal allocation"));
add(() => P("Given a menu of codes and their bit error rates β(c,p), the allocator solves"));
eq("opt", [sub(r("min"), [sub(r("c"), r("0")), r(",…,"), sub(r("c"), r("7"))]), r("  "), sum([r("q=0")], [r("7")], [sup(r("4"), r("q")), r("β"), br([sub(r("c"), r("q")), r(","), r("p")])]), r("     subject to  "), r(`(${EQS.budget})`)]);
add(() => P("Two menus are used: a *Hamming family* {drop, uncoded, Hamming, repetition-3, repetition-5}, whose β values come from {eq:ham}, {eq:rep} and their analogues (a dropped plane counts as β = 0.5), and an *LDPC family* {drop, uncoded, five LDPC codes with k = 512}, whose β values were measured once with 2.1 million bits per point and random seeds that are separate from the experiments. The problem is solved exactly by dynamic programming over the budget used so far, counted in quarter bits:", { noIndent: true }));
add(() => step("Start with an empty profile that has used 0 of the 56 quarter-bits (14 bits) per pixel."));
add(() => step("For plane q = 7 down to 0, extend every stored partial profile with every code of the menu, adding 4^{q}·β(c,p) to its cost and 4ρ(c) to its budget; discard extensions that exceed 56."));
add(() => step("For each budget value keep only the cheapest partial profile."));
add(() => step("After plane 0, return the cheapest complete profile."));
add(() => P("The search keeps at most 57 states per plane and takes milliseconds; for the Hamming family its answer equals a brute-force search over all 5^{8} = 390,625 profiles. An *adaptive* profile is recomputed for each p. A *fixed* profile is designed once at p = 0.05 and then used at every p, which shows what happens when the channel estimate is wrong."));
add(() => H2("5.3 Worked example"));
add(() => P("Consider pixel 173 = 10101101₂ at the same budget of 14 bits. EEP sends the two nibbles as Hamming codewords 1010101 and 1101100. A simple UEP alternative repeats the three most significant bits three times and sends the other five bits uncoded: 111 000 111 01101. Suppose the channel flips the first and the fourth transmitted bit. In the first EEP codeword the two errors give syndrome 001, so the decoder flips a parity bit and outputs message 0011: the pixel becomes 61, an error of 112. In the UEP word each error falls in a different repetition group and both are outvoted, so the pixel is received exactly. The same two channel errors thus cost a squared error of 12,544 with EEP and 0 with UEP. The opposite also happens, as an error in the five uncoded bits is never corrected, which is why the allocation must depend on p."));

// ---------------- VI. Methodology
add(() => H1("6. Experimental Methodology"));
add(() => P("All experiments share the image preparation, the bit-plane serialization, the channel of {eq:bsc} and the budget of {eq:budget}. In E1–E5 every trial draws its channel errors from its own seed, derived from the master seed 20261215 and the method, image, p and trial index. {tab:exps} lists the six experiments."));
tabAt("exps", "Experiments (all coded schemes send at most 917,504 bits per image)",
  ["Experiment", "Question", "Methods", "Images / trials"],
  [["E1 Block length", "Does LDPC beat Hamming at equal rate?", "Hamming; LDPC 28 → 896 bits", "Mars / 20–100"],
   ["E2 UEP vs EEP", "How much quality does UEP add?", "Uncoded, Hamming, LDPC (896,512), both UEP", "Mars / 100"],
   ["E3 Ablation", "Is the gain only from dropping planes?", "Best single-code profile with dropped planes", "Mars / 20"],
   ["E4 Robustness", "What if p is not known?", "UEP fixed at p = 0.05", "Mars / 100"],
   ["E5 Generality", "Does it hold for other images?", "Hamming, LDPC, both UEP", "4 images × 3 p / 20"],
   ["E6 Drone case study", "Does it help on aerial disaster images?", "Seven schemes, matched noise", "3 images × 8 p / 100"]],
  [1750, 2950, 2900, 1760]);
add(() => P("Before the experiments, an automatic test suite confirmed that the image survives the bit-plane round trip, that Hamming corrects all 112 single errors, that every LDPC codeword satisfies Hcᵀ = 0 and has no 4-cycles, that simulated Hamming and repetition error rates match {eq:ham} and {eq:rep} within 5%, that the allocator matches brute force, and that UEP never exceeds the budget. In total 11,120 image transmissions were simulated for E1–E5 (about 51 minutes on an 8-core laptop) and 14,721 for E6 (about 29 minutes). Bootstrap 95% confidence intervals of PSNR (2,000 resamples) are given in the accompanying summary file; at 100 trials they are narrower than ±0.1 dB except where a few rare block errors dominate the MSE."));
add(() => P("*Independent MATLAB implementation.* To check the simulator against code that does not share any of its functions, a team member implemented the fixed UEP scheme of Section 7.7 (repetition-3 on the three MSB planes, five planes uncoded, 14 bits per pixel) and uncoded transmission separately in MATLAB. The script prepares the Mars image with MATLAB's own functions (rgb2gray, imresize), draws the channel errors with MATLAB's generator (seed 1, one run per p), decodes by majority vote and computes BER, MSE and PSNR; it also evaluates the theoretical MSE Σ 4^{q}β_{q}, the leading part of {eq:mse}. {tab:matlab} compares its single runs with 100 Python trials of the same scheme and with the exact value of {eq:mse}. Every MATLAB run lies inside the range of the 100 Python single runs, and the PSNR averaged over Python trials matches the theory within 0.05 dB. The MATLAB BER at p = 0.05 is 3.43 × 10⁻², against 3.40 × 10⁻² from (3P_{b}^{R3} + 5p)/8, with P_{b}^{R3} from {eq:rep}. The largest difference from the Python mean, 0.45 dB at p = 0.01, is the normal spread of a single run: at this p the MSE is dominated by only about 60 MSB errors per image."));
tabAt("matlab", "Independent MATLAB implementation versus Python simulation and theory, PSNR in dB (Mars image)",
  ["Scheme", "p", "MATLAB (1 run)", "Python (mean of 100)", "Python single runs", "Theory, Eq. (11)"],
  [["Fixed UEP", "0.01", "38.70", "38.25", "37.04 – 39.34", "38.21"],
   ["Fixed UEP", "0.05", "25.81", "25.78", "25.39 – 26.12", "25.76"],
   ["Fixed UEP", "0.10", "20.23", "20.13", "19.94 – 20.30", "20.13"],
   ["Uncoded", "0.01", "24.65", "24.75", "24.50 – 25.09", "24.75"],
   ["Uncoded", "0.05", "17.72", "17.81", "17.66 – 17.97", "17.79"],
   ["Uncoded", "0.10", "14.88", "14.83", "14.74 – 14.93", "14.83"]],
  [1500, 700, 1600, 1900, 2060, 1600]);

// ---------------- VII. Results
add(() => H1("7. Results and Discussion"));
add(() => H2("7.1 Equal rate: block length decides (E1)"));
add(() => P("{fig:blk} and {tab:blk} compare Hamming with LDPC codes of the same rate 4/7. The simulated Hamming BER agrees with the exact value of {eq:ham} to within 0.5% for p ≥ 0.01, which validates the channel and decoder. The short (28,16) LDPC code is only slightly better than Hamming and slightly worse from p = 0.05 on, as in our previous study. Longer codes behave very differently: at p = 0.02 the (896,512) code reduces the BER from 3.4 × 10⁻³ to 1.7 × 10⁻⁷, more than four orders of magnitude, for the same number of transmitted bits."));
figAt("blk", "fig2_equal_rate_block_length", 5.0, "Decoded payload BER of Hamming (7,4) and four LDPC codes, all of rate 4/7 and 917,504 transmitted bits per image. Points with zero observed errors are not drawn.");
add(() => P("Above p ≈ 0.06 the curves reverse and the long codes become the worst. This is the waterfall predicted by density evolution [[richardson01]]: below its threshold a long LDPC code removes almost all errors, but above it the decoder fails on whole blocks and even adds errors. The equal-protection design has no way to degrade gracefully, which motivates UEP."));
tabAt("blk", "Decoded payload BER at equal rate 4/7 (Mars image)",
  ["Code", "p = 0.01", "p = 0.02", "p = 0.03", "p = 0.05", "p = 0.08"],
  [["Uncoded (rate 1)", "9.96e-3", "2.00e-2", "2.99e-2", "5.00e-2", "8.00e-2"],
   ["Hamming (7,4)", "8.77e-4", "3.39e-3", "7.44e-3", "1.94e-2", "4.55e-2"],
   ["LDPC (28,16)", "6.27e-4", "2.83e-3", "6.84e-3", "2.03e-2", "5.20e-2"],
   ["LDPC (112,64)", "3.95e-5", "5.57e-4", "2.78e-3", "1.82e-2", "6.47e-2"],
   ["LDPC (448,256)", "0", "3.81e-6", "1.39e-4", "6.97e-3", "6.65e-2"],
   ["LDPC (896,512)", "1.1e-7", "1.7e-7", "9.37e-6", "2.95e-3", "6.86e-2"]],
  [2360, 1400, 1400, 1400, 1400, 1400]);
add(() => H2("7.2 UEP versus equal protection (E2)"));
add(() => P("{fig:main} and {tab:main} show the main result. With the same budget, UEP improves PSNR at every noise level for the Hamming family and from p = 0.03 on for the LDPC family. For the Hamming family the gain grows from 1.6 dB at p = 0.001 to 8.1 dB at p = 0.05 and 7.7 dB at p = 0.10. For the LDPC family UEP does not help below the waterfall, where equal protection is already almost error-free (at p ≤ 0.02 both exceed 65 dB, but equal protection is higher; see Section 7.8), and helps greatly beyond it: 19.0 dB at p = 0.05 (49.1 versus 30.1 dB) and 22.9 dB at p = 0.10. At p = 0.10 equal-protection LDPC is no better than sending the image uncoded, while UEP-LDPC still reaches SSIM 0.92."));
figAt("main", "fig3_uep_vs_equal", 6.3, "PSNR (left) and SSIM (right) versus p for equal protection (dashed) and adaptive UEP (solid) with the same budget, Mars image, 100 trials per point. Open triangles mark points above 65 dB, where only a few bits were wrong.");
tabAt("main", "PSNR in dB / SSIM, Mars image, 100 trials per point",
  ["p", "Uncoded", "Hamming EEP", "Hamming UEP", "LDPC EEP", "LDPC UEP"],
  [["0.01", "24.8 / 0.62", "35.3 / 0.96", "40.6 / 0.98", "81.4 / 1.00", "67.9 / 1.00"],
   ["0.03", "20.0 / 0.36", "26.0 / 0.74", "33.6 / 0.87", "56.8 / 1.00", "67.7 / 1.00"],
   ["0.05", "17.8 / 0.27", "21.9 / 0.51", "30.0 / 0.75", "30.1 / 0.87", "49.1 / 0.99"],
   ["0.08", "15.8 / 0.20", "18.2 / 0.31", "26.4 / 0.64", "16.4 / 0.22", "39.2 / 0.94"],
   ["0.10", "14.8 / 0.18", "16.5 / 0.24", "24.2 / 0.54", "14.9 / 0.18", "37.8 / 0.92"],
   ["0.15", "13.1 / 0.13", "13.8 / 0.15", "20.0 / 0.35", "13.1 / 0.13", "24.9 / 0.60"]],
  [960, 1600, 1700, 1700, 1700, 1700]);
add(() => P("{fig:alloc} shows how the allocator spends the budget. As p grows, protection moves towards the MSB planes and more low planes are sent uncoded or dropped. At p = 0.05 the Hamming-family profile is repetition-5 for planes 7 and 6, Hamming for plane 5, uncoded planes 4 and 3, and planes 2 to 0 dropped. The LDPC-family profile uses the rate-1/3 code for plane 7, the rate-1/2 code for planes 6 to 2, sends plane 1 uncoded and drops plane 0. At p ≤ 0.02 the LDPC-family map looks irregular (at p = 0.001 the rate-1/3 code even goes to plane 0) because all measured β values there sit at the calibration floor and the allocator has no real choice to make. The visual effect is clear in {fig:vis}: at p = 0.10 only UEP-LDPC gives a clean image."));
figAt("alloc", "fig4_allocation_map", 6.0, "Optimal allocation for every p. Each cell gives the transmitted bits per information bit of that plane (1 = uncoded, – = dropped). Total per pixel ≤ 14.");
figAt("vis", "fig5_visual_comparison", 6.3, "Received Mars image (one trial with a fixed seed) at p = 0.05 (top) and p = 0.10 (bottom); the PSNR and SSIM under each image are those of this trial, so they differ slightly from the 100-trial means of Table V.");
add(() => H2("7.3 Ablation: where does the gain come from? (E3)"));
add(() => P("Part of the UEP gain could come from simply dropping the least useful planes and using a stronger single code on the rest. To separate the two effects, we also ran the best profile that gives *every kept plane the same code*. {tab:abl} and {fig:abl} show that this truncated scheme captures part of the gain, but true unequal protection adds 3.6 dB (LDPC) to 4.4 dB (Hamming) on top of it at p = 0.05, and 4.3 to 4.5 dB at p = 0.08. We therefore attribute roughly one fifth of the LDPC gain and half of the Hamming gain to unequal protection itself, and the rest to adapting the rate to the channel."));
tabAt("abl", "Ablation and robustness, PSNR in dB (Mars image)",
  ["Scheme", "p = 0.01", "p = 0.05", "p = 0.08", "p = 0.10"],
  [["Hamming EEP", "35.3", "21.9", "18.2", "16.5"],
   ["Hamming, one code + dropped planes", "35.0", "25.6", "22.0", "20.2"],
   ["Hamming UEP, adaptive", "40.6", "30.0", "26.4", "24.2"],
   ["Hamming UEP, fixed at p = 0.05", "38.3", "30.0", "25.8", "23.6"],
   ["LDPC EEP", "81.4", "30.1", "16.4", "14.9"],
   ["LDPC, one code + dropped planes", "> 65", "45.5", "34.9", "34.7"],
   ["LDPC UEP, adaptive", "67.9", "49.1", "39.2", "37.8"],
   ["LDPC UEP, fixed at p = 0.05", "50.8", "49.2", "26.5", "21.7"]],
  [3760, 1400, 1400, 1400, 1400]);
figAt("abl", "fig6_ablation_and_robustness", 6.3, "Ablation (dotted: one code, weak planes dropped) and robustness (dash-dot: UEP profile designed at p = 0.05 and used at every p) for the Hamming (left) and LDPC (right) families.");
add(() => H2("7.4 Robustness when p is unknown (E4)"));
add(() => P("The fixed profile, designed once at p = 0.05, behaves differently for the two families ({fig:abl}). With simple codes it stays within 0.6 dB of the adaptive profile for every p ≥ 0.02, because repetition and Hamming degrade smoothly. With LDPC it holds about 50 dB for every p ≤ 0.05, but falls 13 to 16 dB behind the adaptive profile at p = 0.08–0.10, when the rate-1/2 planes cross their waterfall. The practical recommendation is to design a fixed LDPC profile for the worst expected channel, or to adapt it from a channel estimate."));
add(() => H2("7.5 Generality across images (E5)"));
add(() => P("{fig:imgs} and {tab:imgs} repeat the comparison for four images. PSNR gains are almost identical, as {eq:mse} predicts: the dominant term depends only on the β(q), not on the picture. SSIM varies with image content; the dark, low-texture moon image has the lowest SSIM under equal protection, and UEP raises it the most."));
figAt("imgs", "fig7_four_images", 6.0, "PSNR at p = 0.05 for four images, equal protection (gray) versus UEP (color), 20 trials per bar.");
tabAt("imgs", "PSNR in dB / SSIM for four images at p = 0.05 (20 trials; Mars 100)",
  ["Image", "Hamming EEP", "Hamming UEP", "LDPC EEP", "LDPC UEP"],
  [["Mars", "21.9 / 0.51", "30.0 / 0.75", "30.1 / 0.87", "49.1 / 0.99"],
   ["Cameraman", "21.9 / 0.52", "30.1 / 0.77", "30.4 / 0.88", "48.5 / 1.00"],
   ["Moon", "21.9 / 0.39", "30.2 / 0.68", "30.0 / 0.84", "48.6 / 0.99"],
   ["Coins", "21.9 / 0.59", "30.0 / 0.81", "30.1 / 0.90", "47.6 / 1.00"]],
  [1960, 1850, 1850, 1850, 1850]);
add(() => H2("7.6 Prediction accuracy"));
add(() => P("For all 134 conditions below 60 dB in which {eq:mse} was evaluated, the predicted PSNR was within 0.5 dB of the simulated value in 92.5% of cases, with a median difference of 0.02 dB. The larger deviations, up to 5 dB, occur only at LDPC conditions on the steep waterfall, where the measured β of the calibration table is itself uncertain. The model is therefore accurate enough to design a profile without running image simulations."));
add(() => H2("7.7 Case study: aerial images of disasters (E6)"));
add(() => P("We now apply the method to the drone scenario of Section 1: a small grayscale thumbnail of a disaster area is sent to a ground station with no retransmission. We used three public aerial images with different content: a flooded parking area with many cars [[floodimg]], collapsed buildings after the 1989 Loma Prieta earthquake [[usgsimg]], and a forest-fire smoke plume [[fireimg]]. Each was center-cropped, resized to 256 × 256 pixels and converted to 8-bit grayscale. Besides the schemes of E2 we included the two methods of our earlier study: LDPC (28,16), and a fixed UEP profile that repeats the three MSB planes three times and sends the other five planes uncoded (9 + 5 = 14 bits per pixel). We used p ∈ {0, 0.001, 0.0025, 0.005, 0.01, 0.02, 0.05, 0.10} and 100 trials per nonzero p. Unlike E1–E5, all schemes of one trial read the same channel-noise sequence, so that their differences come from the coding and not from the random draw."));
add(() => P("At p = 0 every scheme recovered every image exactly. {tab:drone} gives the results for the flood image; for p ≥ 0.005 the other two images agree with it within 0.4 dB whenever PSNR is below 50 dB, as {eq:mse} predicts. The fixed UEP profile and Hamming (7,4) are equal at p = 0.0025 (47.1 dB each). Inserting {eq:ham} and {eq:rep} into the first term of {eq:mse} gives a crossover at p* = 0.0026: below it Hamming is better because it corrects the LSB planes, above it UEP is better because it protects the MSB planes more strongly. At p = 0.05 the fixed profile gains 3.9 dB over Hamming and 4.1 dB over LDPC (28,16) and lowers the error rate of the three MSB planes from about 2 × 10⁻² to 7.3 × 10⁻³. The short LDPC code is again no better than Hamming."));
tabAt("drone", "Drone case study, flood image: PSNR in dB (100 trials per point) and MSB-plane bit error rate at p = 0.05",
  ["Scheme", "p = 0.0025", "p = 0.01", "p = 0.05", "p = 0.10", "MSB BER, p = 0.05"],
  [["Uncoded", "30.8", "24.8", "17.8", "14.9", "5.0e-2"],
   ["Hamming (7,4)", "47.1", "35.3", "21.9", "16.6", "1.9e-2"],
   ["LDPC (28,16)", "50.1", "36.8", "21.7", "16.0", "2.0e-2"],
   ["UEP fixed (Rep-3 on 3 MSBs)", "47.1", "38.3", "25.8", "20.2", "7.3e-3"],
   ["LDPC (896,512)", "error-free", "111.5", "29.9", "15.0", "3.0e-3"],
   ["UEP adaptive, Hamming menu", "50.0", "40.6", "30.0", "24.2", "7.3e-3"],
   ["UEP adaptive, LDPC menu", "59.6", "66.5", "48.6", "38.1", "2.6e-5"]],
  [3060, 1200, 1100, 1100, 1100, 1800]);
figAt("drone", "../drone/psnr_vs_p", 6.3, "PSNR versus p for the three aerial images (flood, collapsed buildings, fire), seven schemes, 100 trials per point with matched channel noise. Hollow markers on the top edge: PSNR of 80 dB or more. The dash-dot line marks the predicted crossover p* = 0.0026 between Hamming (7,4) and the fixed UEP profile.");
add(() => P("{fig:dgrid} shows the visual effect at p = 0.05. With equal protection the flooded area is covered with isolated white and black dots, each a wrong MSB that could be read as a car or a person; the fixed UEP profile leaves far fewer, and adaptive LDPC UEP (48.6 dB, MSB error rate 2.6 × 10⁻⁵) gives an image that cannot be told from the original. The long LDPC (896,512) code is error-free up to p = 0.01 but falls to 15.0 dB at p = 0.10, no better than uncoded transmission, while adaptive LDPC UEP keeps 38.1 dB. Because a drone's link quality changes with distance and weather, adaptive UEP is the safer design. Below p = 0.02, however, its PSNR is lower than that of equal LDPC protection and not even monotonic in p (59.6 dB at p = 0.0025 but 66.5 dB at p = 0.01, against 111.5 dB for equal protection); both images are visually perfect, and the cause is explained in Section 7.8."));
figAt("dgrid", "../drone/fig_drone_grid", 6.3, "Received flood image at p = 0.05 (one trial; PSNR is the mean over 100 trials). Top: the four schemes of our earlier study. Bottom: Hamming and fixed UEP compared with the long LDPC code and adaptive LDPC UEP.");
add(() => H2("7.8 Trade-offs and limitations"));
add(() => P("UEP is not free. Its *payload BER is higher* than that of equal protection (0.20 versus 0.019 for Hamming at p = 0.05) because dropped and uncoded low planes contain many wrong bits; this is exactly why BER is a misleading measure for images. UEP also gives up bit-exact recovery: equal-protection LDPC delivered 72 of 100 exact images at p = 0.03, UEP none. When exact data are required, for example for scientific measurements, equal protection with a long LDPC code below its threshold is the right choice. Finally, below p = 0.02 the long LDPC code needs no UEP; there the measured error rates are all near zero and the allocator's choice among them is arbitrary ({tab:main}, p = 0.01; {fig:alloc}). A tie-breaking rule that prefers the MSB planes would remove this effect. The study is limited to a memoryless BSC, uncompressed 8-bit images, k = 512 LDPC codes and a receiver that knows p and the profile. In the drone case study the thumbnail is assumed to be sent as raw pixels; a real system would usually compress it, which changes the importance of each bit."));

// ---------------- VIII. Conclusion
add(() => H1("8. Conclusion and Future Work"));
add(() => P("We compared equal and unequal error protection for image transmission over a BSC with exactly the same budget of 917,504 transmitted bits per image. Three insights follow. First, at equal rate the Hamming–LDPC comparison is decided by block length: the (28,16) code is no better than Hamming, while the (896,512) code is four orders of magnitude better below its threshold and worse above it. Second, spending redundancy according to the importance weight 4^{q} of each bit-plane raises PSNR by about 8 dB with simple Hamming and repetition codes and by up to 23 dB with LDPC codes, consistently across four images; about 4 dB of this comes from unequal protection itself and the rest from adapting the rate. Third, the closed-form distortion model predicts these gains to within 0.5 dB in more than 90% of conditions, so a profile can be designed without simulation. A case study on aerial disaster images confirmed these findings for a realistic drone link, including the predicted crossover at p = 0.0026 between Hamming and a fixed UEP profile."));
add(() => P("*Recommendations.* Use long LDPC codes with equal protection when the channel is known to be good or when every bit must be exact; use bit-plane UEP when the channel is poor or uncertain and visual quality matters; and judge image links by PSNR or SSIM rather than BER."));
add(() => P("*Future work.* Natural extensions are burst-error channels with interleaving, AWGN channels with soft decisions, UEP for compressed images (JPEG, wavelet coefficients), rate-compatible LDPC codes that share one decoder across planes, and channel estimation at the receiver so that the profile adapts automatically."));

// ---------------- references
add(() => H1("References"));
add(() => order.map((k, i) => new Paragraph({
  tabStops: [{ type: TabStopType.LEFT, position: 440 }], indent: { left: 440, hanging: 440 },
  spacing: { after: 50 }, alignment: AlignmentType.LEFT,
  children: runs(`[${i + 1}]\t${REFS[k]}`, { font: FONT, size: 17 }),
})));

// ================================================================== front matter + build
const abstract = "Error-correcting codes usually protect every bit equally, yet in an 8-bit image an error in the most significant bit changes a pixel 128 times more than an error in the least significant bit. We study how a fixed transmission budget should be spent when a grayscale image is sent over a binary symmetric channel (BSC). All coded schemes send exactly the 917,504 bits per 256 × 256 image required by Hamming (7,4). We first show that, at this equal rate of 4/7, LDPC codes beat Hamming only when their block is long: the (896,512) code lowers the bit error rate of Hamming from 3.4 × 10⁻³ to 1.7 × 10⁻⁷ at p = 0.02 but fails beyond p ≈ 0.06. We then propose an importance-aware unequal error protection (UEP) scheme that assigns a code to each bit-plane by minimizing a closed-form distortion model with exact dynamic programming. Over 11,120 simulated transmissions, 13 noise levels and four images, UEP improves PSNR by about 8 dB with Hamming and repetition codes and by 19–23 dB with LDPC codes at p = 0.05–0.10, with no extra bits. An ablation attributes about 4 dB of this gain to unequal protection itself, and the model predicts PSNR within 0.5 dB in 92.5% of conditions. A case study with three aerial disaster images, as sent by a drone over a one-way link, confirms the results under matched channel noise, and an independent MATLAB implementation reproduces the simulated PSNR of the fixed UEP scheme.";

(function build() {
  const children = [];
  const flat = (x) => { if (typeof x === "function") flat(x()); else if (Array.isArray(x)) x.forEach(flat); else children.push(x); };
  // Front matter is built after the body so that citation order starts in the introduction.
  const bodyChildren = [];
  const flatBody = (x) => { if (typeof x === "function") flatBody(x()); else if (Array.isArray(x)) x.forEach(flatBody); else bodyChildren.push(x); };
  body.forEach(flatBody);
  flat(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 280 },
    children: [new TextRun({ text: "Importance-Aware Unequal Error Protection for Image Transmission over a Binary Symmetric Channel: An Equal-Budget Study of Hamming and LDPC Codes", font: FONT, size: 34 })] }));
  flat(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 100 },
    children: [new TextRun({ text: "Abstract—", bold: true, italics: true, font: FONT, size: 19 }), ...runs(abstract, { bold: true, font: FONT, size: 19 })] }));
  flat(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 200 },
    children: [new TextRun({ text: "Index Terms—", bold: true, italics: true, font: FONT, size: 19 }),
      new TextRun({ text: "Binary symmetric channel, bit-plane coding, Hamming code, image transmission, LDPC codes, PSNR, SSIM, unequal error protection, unmanned aerial vehicles.", bold: true, font: FONT, size: 19 })] }));
  children.push(...bodyChildren);

  const doc = new Document({
    creator: "Team ERROR 404",
    title: "Importance-Aware Unequal Error Protection for Image Transmission over a BSC",
    styles: { default: { document: { run: { font: FONT, size: 22 } } } },
    numbering: { config: [
      { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
      { reference: "num", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1)", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
    ] },
    sections: [{
      properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
        children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 18 })] })] }) },
      children,
    }],
  });
  Packer.toBuffer(doc).then((b) => { fs.writeFileSync(OUT, b); console.log("written", OUT, "refs", order.length, "figs", figN, "tables", tabN, "eqs", eqN); });
})();

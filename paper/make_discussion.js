// Companion note: discussion and future work (separate from the paper)
const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType,
  AlignmentType, BorderStyle, ShadingType, LevelFormat, HeadingLevel, PageNumber, Footer,
} = require("docx");

const FONT = "Calibri";
const OUT = process.argv[2];

// ---------- inline markup: **bold**, *italic*, x_{sub}, ^{sup}
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|_\{[^}]+\}|\^\{[^}]+\})/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const t = m[0];
    if (t.startsWith("**")) out.push(new TextRun({ text: t.slice(2, -2), bold: true, ...base }));
    else if (t.startsWith("*")) out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...base }));
    else if (t.startsWith("_")) out.push(new TextRun({ text: t.slice(2, -1), subScript: true, ...base }));
    else out.push(new TextRun({ text: t.slice(2, -1), superScript: true, ...base }));
    last = re.lastIndex;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...base }));
  return out;
}

const P = (t, o = {}) => new Paragraph({ children: runs(t), spacing: { after: 120, line: 288 }, alignment: AlignmentType.JUSTIFIED, ...o });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const B = (t) => new Paragraph({ children: runs(t), numbering: { reference: "bul", level: 0 }, spacing: { after: 80, line: 288 } });
let listId = 0;
const steps = (items) => { const ref = "num" + (listId++); numberingRefs.push(ref); return items.map((t) => new Paragraph({ children: runs(t), numbering: { reference: ref, level: 0 }, spacing: { after: 80, line: 288 } })); };
const numberingRefs = [];

// Arabic summary box: Arabic runs RTL, Latin/number runs LTR
function AR(text) {
  const parts = text.split(/([A-Za-z0-9][A-Za-z0-9 .,:()\/=+\-–%^']*[A-Za-z0-9)%]|[A-Za-z0-9])/);
  const children = [new TextRun({ text: "ملخص بالعربي: ", bold: true, rightToLeft: true, font: "Arial", size: 21, color: "1F4E79" })];
  parts.forEach((s, i) => { if (s) children.push(new TextRun({ text: s, rightToLeft: i % 2 === 0, font: "Arial", size: 21 })); });
  return new Paragraph({
    bidirectional: true, children, spacing: { before: 60, after: 160, line: 300 },
    shading: { type: ShadingType.CLEAR, fill: "EEF4FB", color: "auto" },
    border: { right: { style: BorderStyle.SINGLE, size: 18, color: "1F5FA8", space: 6 } },
    indent: { left: 120, right: 120 },
  });
}

// tables
const thin = { style: BorderStyle.SINGLE, size: 4, color: "BFBFBF" };
function table(widths, rows, headRows = 1) {
  const total = widths.reduce((a, b) => a + b, 0);
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: rows.map((r, ri) => new TableRow({
      cantSplit: true,
      children: r.map((c, ci) => new TableCell({
        width: { size: widths[ci], type: WidthType.DXA },
        borders: { top: thin, bottom: thin, left: thin, right: thin },
        shading: ri < headRows ? { type: ShadingType.CLEAR, fill: "F2F4F7", color: "auto" } : undefined,
        margins: { top: 50, bottom: 50, left: 90, right: 90 },
        children: [new Paragraph({ children: runs(c, ri < headRows ? { bold: true, size: 19 } : { size: 19 }), keepNext: ri < rows.length - 1 })],
      })),
    })),
  });
}
const caption = (t) => new Paragraph({ children: runs(t, { size: 19, italics: false }), spacing: { before: 60, after: 200 }, alignment: AlignmentType.LEFT });
const capAbove = (t) => new Paragraph({ children: runs(t, { size: 19, bold: true }), spacing: { before: 120, after: 60 }, keepNext: true });

// ---------- references (IEEE)
const REFS = [
  ["proakis", "J. G. Proakis and M. Salehi, *Digital Communications*, 5th ed. New York, NY, USA: McGraw-Hill, 2008."],
  ["cavers", "J. K. Cavers, \u201cAn analysis of pilot symbol assisted modulation for Rayleigh fading channels,\u201d *IEEE Trans. Veh. Technol.*, vol. 40, no. 4, pp. 686\u2013693, Nov. 1991."],
  ["goldchua", "A. J. Goldsmith and S.-G. Chua, \u201cAdaptive coded modulation for fading channels,\u201d *IEEE Trans. Commun.*, vol. 46, no. 5, pp. 595\u2013602, May 1998."],
  ["goldsmith", "A. Goldsmith, *Wireless Communications*. Cambridge, U.K.: Cambridge Univ. Press, 2005."],
  ["lin", "S. Lin and D. J. Costello, *Error Control Coding*, 2nd ed. Upper Saddle River, NJ, USA: Pearson Prentice Hall, 2004. (already cited in the paper)"],
  ["gilbert", "E. N. Gilbert, \u201cCapacity of a burst-noise channel,\u201d *Bell Syst. Tech. J.*, vol. 39, no. 5, pp. 1253\u20131265, Sep. 1960."],
  ["elliott", "E. O. Elliott, \u201cEstimates of error rates for codes on burst-noise channels,\u201d *Bell Syst. Tech. J.*, vol. 42, no. 5, pp. 1977\u20131997, Sep. 1963."],
  ["wallace", "G. K. Wallace, \u201cThe JPEG still picture compression standard,\u201d *IEEE Trans. Consum. Electron.*, vol. 38, no. 1, pp. xviii\u2013xxxiv, Feb. 1992."],
  ["cover", "T. M. Cover and J. A. Thomas, *Elements of Information Theory*, 2nd ed. Hoboken, NJ, USA: Wiley, 2006. (already cited in the paper)"],
  ["wangzhu", "Y. Wang and Q.-F. Zhu, \u201cError control and concealment for video communication: A review,\u201d *Proc. IEEE*, vol. 86, no. 5, pp. 974\u2013997, May 1998."],
  ["taubman", "D. S. Taubman and M. W. Marcellin, *JPEG2000: Image Compression Fundamentals, Standards and Practice*. Boston, MA, USA: Kluwer, 2002."],
  ["pan", "X. Pan, A. H. Banihashemi, and A. Cuhadar, \u201cProgressive transmission of images over fading channels using rate-compatible LDPC codes,\u201d *IEEE Trans. Image Process.*, vol. 15, no. 12, pp. 3627\u20133635, Dec. 2006. (already cited in the paper)"],
  ["bourts", "E. Bourtsoulatze, D. B. Kurka, and D. G\u00fcnd\u00fcz, \u201cDeep joint source-channel coding for wireless image transmission,\u201d *IEEE Trans. Cogn. Commun. Netw.*, vol. 5, no. 3, pp. 567\u2013579, Sep. 2019. (already cited in the paper)"],
  ["bt601", "*Studio Encoding Parameters of Digital Television for Standard 4:3 and Wide-Screen 16:9 Aspect Ratios*, ITU-R Recommendation BT.601-7, Mar. 2011."],
];
const refNo = {}; REFS.forEach(([k], i) => (refNo[k] = i + 1));
const c = (...ks) => "[" + ks.map((k) => { if (!refNo[k]) throw new Error(k); return refNo[k]; }).join("], [") + "]";

// ---------- content
const body = [];
const add = (...x) => body.push(...x.flat());

add(new Paragraph({ children: [new TextRun({ text: "Beyond the Binary Symmetric Channel", bold: true, size: 40, color: "1F4E79" })], spacing: { after: 60 } }));
add(new Paragraph({ children: [new TextRun({ text: "Channel knowledge, real radio links, compression and colour: discussion and future work", size: 26, color: "404040" })], spacing: { after: 120 } }));
add(new Paragraph({ children: runs("Companion note to the paper \u201cImportance-Aware Unequal Error Protection for Image Transmission over a Binary Symmetric Channel\u201d. Team ERROR 404. Draft text to be condensed into the Conclusion and Future Work of the paper; it is not part of the paper itself.", { size: 19, color: "595959", italics: true }), spacing: { after: 240 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "1F5FA8", space: 6 } } }));

add(H1("Overview"));
add(P("The paper deliberately studies a simplified setting: the sender knows the crossover probability *p*, the channel is a memoryless binary symmetric channel (BSC), and the image is sent as raw 8-bit grayscale pixels. Each simplification isolates one question, namely how much image quality unequal error protection (UEP) buys at a fixed bit budget, and each makes the results exact and explainable. This note explains, for each simplification, what happens in a real system, why the paper made it, and the concrete steps that would remove it."));
add(P("One observation runs through all four parts. The allocator needs only two inputs: an **importance weight** for every class of bits (4^{q} for bit-plane *q* in the paper) and the **post-decoding error rate** \u03b2 of every code on the actual channel. Every extension below changes one of these two inputs. The dynamic-programming optimisation itself stays exactly the same, which is a strength of the approach."));
add(capAbove("Table 1. The four simplifications at a glance."));
add(table([1700, 2550, 2450, 2600], [
  ["Simplification", "What happens in reality", "Why the paper uses it", "First step to remove it"],
  ["Known *p*", "*p* changes with distance, weather and obstacles; it must be estimated", "Isolates the coding question; Section 7.4 of the paper already tests a wrong *p*", "Estimate *p* from pilot bits or syndromes and feed it back"],
  ["Memoryless BSC", "BPSK or QAM over a noisy, fading radio link; soft values; bursts of errors", "One parameter, exact formulas for Hamming and repetition, standard in coding theory", "BPSK over AWGN with soft decisions; Gilbert\u2013Elliott bursts with an interleaver"],
  ["Raw pixels", "Images are compressed (JPEG), about 1\u20132 bits per pixel instead of 8", "Importance of each bit known exactly (2^{q}); one error changes one pixel", "Split the JPEG stream into classes and measure their weights"],
  ["Grayscale", "Cameras deliver colour (RGB, 24 bits per pixel)", "Each colour component has the same 8-bit structure", "Allocate jointly over 24 bit-planes in YCbCr"],
]));
add(new Paragraph({ spacing: { after: 120 } }));

// ---------------- 1
add(H1("1. How the sender knows the channel"));
add(AR("في الورقة افترضنا إن المرسل عارف p بالظبط. في الحقيقة p بتتغير، والمستقبل هو اللي بيشوف الأخطاء، مش المرسل. فيه 4 طرق معروفة يعرف بيها p: إنه يبعت bits معروفة (pilot bits)، أو يحسبها من الـ syndromes بتاعة الكود نفسه من غير أي bits زيادة، أو يقيس قوة الإشارة (SNR)، أو يتوقعها من المسافة. بعد كده المستقبل يبعت p للمرسل في رسالة صغيرة (4 bits)، والمرسل يشغّل الـ allocator من جديد. لو مفيش لينك راجع (زي المريخ)، بنستخدم خطة ثابتة متصممة لأوحش قناة متوقعة، وده اللي اختبرناه في E4."));
add(H2("1.1 The assumption in the paper"));
add(P("The adaptive profile is recomputed for every *p*, so the sender is assumed to know *p* exactly, and the receiver is assumed to know both *p* and the chosen profile. Section 7.4 of the paper already measures what happens when this assumption fails: a fixed profile designed at *p* = 0.05 loses at most 0.6 dB with Hamming-family codes for *p* \u2265 0.02, but 13 to 16 dB with LDPC codes at *p* = 0.08\u20130.10."));
add(H2("1.2 How p is obtained in practice"));
add(P("In a real link *p* varies with distance, antenna orientation, weather, obstacles and interference. Only the receiver can observe errors, so *p* is estimated at the receiver. Four standard methods exist:"));
add(B("**Pilot (training) bits.** Bits known to both sides are inserted into the stream and the receiver counts how many arrive flipped, giving p\u0302 = (errors)/N_{p}. The standard error of this estimate is \u221a(p(1 \u2212 p)/N_{p}). To estimate *p* = 0.05 within \u00b110% (relative) with 95% confidence needs N_{p} \u2248 1.96^{2}(1 \u2212 p)/(0.1^{2} p) \u2248 7,300 bits, only 0.8% of the 917,504-bit budget of one image. Pilot-assisted estimation is the standard technique in wireless systems " + c("cavers") + "."));
add(B("**Blind estimation from the code itself.** No extra bits are needed. A Hamming (7,4) codeword has a non-zero syndrome with probability \u2248 1 \u2212 (1 \u2212 p)^{7} (the small probability that the error pattern is itself a codeword is neglected), so the fraction *s* of non-zero syndromes gives p\u0302 = 1 \u2212 (1 \u2212 s)^{1/7}. One image contains 131,072 Hamming codewords, so the estimate is very precise. For an LDPC code, a parity check of degree d_{c} is unsatisfied before decoding with probability (1 \u2212 (1 \u2212 2p)^{d_{c}})/2, which can be inverted in the same way."));
add(B("**Signal measurements.** The receiver measures the signal-to-noise ratio of the received waveform. For BPSK with hard decisions the BSC parameter follows directly as p = Q(\u221a(2E_{s}/N_{0})) " + c("proakis") + "; Table 2 lists the values that correspond to the paper\u2019s grid."));
add(B("**Link-budget prediction.** From transmit power, antenna gains and distance the received SNR, and therefore *p*, can be predicted before transmission " + c("goldsmith") + ". This suits a drone whose distance to the ground station is known from GPS, and deep-space links whose geometry is known in advance."));
add(capAbove("Table 2. BSC crossover probability and the equivalent channel SNR for BPSK with hard decisions, p = Q(\u221a(2E_{s}/N_{0})), where E_{s} is the energy per transmitted bit."));
add(table([2300, 900, 900, 900, 900, 900, 900, 900], [
  ["p", "0.001", "0.005", "0.01", "0.02", "0.05", "0.10", "0.15"],
  ["E_{s}/N_{0} (dB)", "6.8", "5.2", "4.3", "3.2", "1.3", "\u22120.9", "\u22122.7"],
]));
add(new Paragraph({ spacing: { after: 120 } }));
add(H2("1.3 Getting p back to the sender"));
add(P("**Two-way link (drone and ground station).** The receiver quantises p\u0302 to one of the 13 grid values (4 bits) and returns it over the control link. The sender reruns the allocator, which takes milliseconds, and announces the chosen profile in a header: 8 code indices of 3 bits each, 24 bits in total, protected by repetition-5 to 120 bits, or 0.013% of the image budget. This is the same principle as adaptive modulation and coding in 4G, 5G and Wi-Fi " + c("goldchua") + "."));
add(P("**One-way link (deep space, broadcast).** Without feedback the sender cannot adapt, so a fixed profile designed for the worst expected channel is used. The paper\u2019s Section 7.4 quantifies the price of this choice."));
add(P("**Delay.** The channel may change between the estimate and the next image. Slow variations (distance, shadowing behind buildings) can be tracked by adaptation; fast fading cannot, and is instead handled by interleaving (Section 2)."));
add(H2("1.4 Steps for a follow-up study"));
add(steps([
  "Add pilot-based and syndrome-based estimation of *p* to the simulator.",
  "Run the adaptive profile with p\u0302 instead of the true *p*.",
  "Report the PSNR loss against the number of pilot bits. Because PSNR changes slowly with *p* except near the LDPC waterfall, the loss is expected to be small; near the waterfall a safety margin (design for p\u0302 plus two standard errors) protects the LDPC profile.",
]));

// ---------------- 2
add(H1("2. From the BSC to a real radio link"));
add(AR("الـ BSC مش نموذج متخيَّل: هو بالظبط لينك راديو حقيقي (BPSK + ضوضاء AWGN) لما المستقبل يقرر كل bit بالإشارة بتاعته بس (hard decision). اللينك الحقيقي بيضيف 3 حاجات: (1) soft information، يعني المستقبل عارف هو واثق قد إيه في كل bit، وده بيحسّن حوالي 2 dB وبيفيد LDPC أكتر؛ (2) الـ fading، اللي بيخلّي الأخطاء تيجي ورا بعض (bursts)، وبنمثّله بنموذج Gilbert–Elliott؛ (3) فقد packets كاملة. الحل المعروف للـ bursts هو الـ interleaver، اللي بيفرّق الأخطاء فترجع شبه الـ BSC تاني. والأهم إن الـ allocator مش هيتغير: اللي بيتغير بس هو جدول β لكل كود."));
add(H2("2.1 What is physically transmitted"));
add(P("Bits are not sent as bits. A modulator maps each bit, or group of bits, to a waveform on a radio carrier; in the simplest scheme, BPSK, a 0 becomes +\u221aE_{s} and a 1 becomes \u2212\u221aE_{s}. On the way the signal is attenuated by distance (path loss), varies with motion and obstacles (fading), and receives thermal noise and interference. After the matched filter the receiver holds a real number y = \u00b1\u221aE_{s} + n, where *n* is Gaussian noise. A hard decision keeps only the sign of *y*. This is exactly a BSC with p = Q(\u221a(2E_{s}/N_{0})) " + c("proakis") + ". The BSC is therefore not an arbitrary model: it is the real additive white Gaussian noise (AWGN) link as seen after a demodulator that discards everything except the sign."));
add(H2("2.2 Why the paper uses the BSC"));
add(B("It has a single parameter, *p*, so results are easy to read and to reproduce."));
add(B("The post-decoding error rates of Hamming and repetition codes have exact closed forms (equations (6) and (7) of the paper), which makes the allocator exact and allowed its prediction to be checked against simulation."));
add(B("It is the standard model in coding theory " + c("lin") + " and separates the coding question from modulation and hardware."));
add(H2("2.3 What a real link adds"));
add(B("**Soft information.** The magnitude |y| tells how reliable a bit is. Soft-decision decoding gains about 2 dB over hard decisions at low SNR " + c("proakis") + ". LDPC codes benefit most, because sum-product decoding is designed for soft log-likelihood ratios; repetition codes gain by adding the soft values of the copies; Hamming codes gain by soft maximum-likelihood decoding over their 16 codewords. All curves would move to lower SNR, and the advantage of UEP with LDPC would probably grow. The BSC results of the paper are therefore conservative."));
add(B("**Fading and bursts.** When a drone banks, turns or flies behind an obstacle, the signal drops for many consecutive bits and errors arrive in clusters. The Gilbert\u2013Elliott model " + c("gilbert", "elliott") + " captures this with two states: a good state with error rate p_{G} and a bad state with p_{B}, with transition probabilities P_{GB} and P_{BG}. The average error rate is \u03c0_{G}p_{G} + \u03c0_{B}p_{B}, with \u03c0_{B} = P_{GB}/(P_{GB} + P_{BG}), and the mean burst length is 1/P_{BG}. Hamming (7,4) fails whenever a codeword receives two or more errors, so bursts are especially harmful to it."));
add(B("**Interleaving.** An interleaver writes the coded bits into a block and reads them out in a different order, so that consecutive channel bits belong to different codewords. If the interleaver is deeper than the typical burst, every codeword again sees nearly independent errors and the BSC model becomes valid with *p* equal to the average error rate " + c("lin") + ". The cost is delay and memory of one interleaver block; for one whole image this is 917,504 bits, about 0.11 MB."));
add(B("**Packets and erasures.** Real links send packets with headers and a CRC; a lost packet erases hundreds of bits at once. Plane-wise packetisation fits UEP naturally: the packets of important planes receive stronger protection or are repeated, and an erasure code can be added across packets."));
add(B("**Higher-order modulation.** With Gray-mapped 16-QAM two of the four bits in each symbol are more reliable than the other two. Mapping the MSB planes onto the reliable positions gives additional unequal protection without extra bits, which could be combined with the allocator."));
add(H2("2.4 Path from the paper\u2019s system to a real link"));
add(steps([
  "**BPSK over AWGN with soft decisions.** Replace the channel by y = \u00b11 + n and compute LLR = 2y/\u03c3^{2}. The sum-product decoder already works on LLRs (on the BSC every LLR equals \u00b1ln((1 \u2212 p)/p)); repetition adds the LLRs of its copies; Hamming uses soft maximum-likelihood decoding. Re-measure \u03b2 of every code as a function of E_{s}/N_{0}; the allocator is unchanged. Report PSNR against E_{s}/N_{0}.",
  "**Gilbert\u2013Elliott bursts with an interleaver.** At the same average *p*, compare (a) the BSC, (b) bursts without an interleaver and (c) bursts with an interleaver. Case (c) is expected to match case (a), which would show that the paper\u2019s BSC results carry over to a fading link that uses interleaving.",
  "**Block fading with adaptation.** Use Rayleigh block fading, estimate the SNR per block and drive the adaptive profile from the estimate (Section 1).",
  "**Packets and hardware.** Add packetisation with a CRC and erasures, and finally validate over the air with two software-defined radios.",
]));
add(P("In every step the allocator needs only the error rate \u03b2 of each code on the channel; steps 1 to 3 change how \u03b2 is measured, not how the profile is optimised."));

// ---------------- 3
add(H1("3. Raw pixels versus JPEG compression"));
add(AR("الـ JPEG بيضغط الصورة حوالي من 4 لـ 8 مرات، وده بيوفّر bits كتير ممكن نصرفها على أكواد أقوى بكتير. بس الـ JPEG حساس جدًا: غلطة واحدة ممكن تبوّظ باقي الصورة، لأن الكود المضغوط متغير الطول والـ decoder بيتوه. إحنا استخدمنا pixels خام عشان أهمية كل bit معروفة بالظبط (2^q) والغلطة بتأثر على pixel واحد بس، فالنموذج يطلع مضبوط. والكوبري بين الاتنين: الـ progressive JPEG والـ JPEG 2000 نفسهم بيبعتوا البيانات bit-plane bit-plane. يعني فكرتنا بتنطبق عليهم، واللي بيتغير بس هو الأوزان: بدل 4^q بنقيس وزن كل جزء من الملف."));
add(H2("3.1 What JPEG does"));
add(P("Baseline JPEG " + c("wallace") + " converts the image to YCbCr, usually halves the resolution of the two colour components (4:2:0 subsampling), splits the image into 8 \u00d7 8 blocks, applies a discrete cosine transform (DCT), quantises the coefficients, which discards fine detail the eye barely sees and is the only lossy step, and finally codes the result with run-length and Huffman coding. Good visual quality is typically reached at about 1\u20132 bits per pixel instead of 8."));
add(H2("3.2 Why the paper uses raw pixels"));
add(B("The importance of every bit is known exactly (2^{q}), which gives the closed-form weight 4^{q} and a distortion model that predicts PSNR within 0.5 dB."));
add(B("An error changes one pixel only, so distortion is additive and failures are graceful."));
add(B("It isolates the channel-coding question from the source-coding question."));
add(H2("3.3 Why practice uses JPEG"));
add(P("The reason is bandwidth. At the paper\u2019s budget of 14 transmitted bits per pixel, a 1.5 bit-per-pixel JPEG could be protected by a code of rate about 0.1, far stronger than any code the paper uses. Shannon\u2019s separation theorem states that compressing first and then channel coding is optimal " + c("cover") + ", but only for very long blocks and a known, fixed channel. With short blocks, unknown or changing channels and fragile compressed streams, unequal protection and joint source\u2013channel coding are known to help " + c("pan", "bourts") + "."));
add(H2("3.4 How errors behave in a JPEG stream"));
add(P("Huffman codewords have variable length, so a single bit error desynchronises the decoder until the next restart marker; DC coefficients are coded differentially, so an error propagates along the following blocks; and an error in the header (quantisation or Huffman tables) can destroy the whole image " + c("wangzhu") + ". Importance in JPEG is therefore not tied to bit-planes but to syntax elements: headers matter most, then DC coefficients, then low-frequency and finally high-frequency AC coefficients."));
add(H2("3.5 The bridge between the two"));
add(P("Progressive JPEG with successive approximation already sends DCT coefficients bit-plane by bit-plane, most significant first " + c("wallace") + ", and JPEG 2000 uses an embedded bit-plane coder that organises the stream into quality layers ordered by importance " + c("taubman") + ". The bit-plane idea of the paper therefore carries over directly. Only the weights change: instead of 4^{q}, every class or layer *c* receives a distortion weight w_{c}, defined as the increase in MSE when that class is corrupted or lost."));
add(H2("3.6 Path from raw pixels to JPEG"));
add(steps([
  "Encode the images with error-resilient JPEG (restart markers) or JPEG 2000 with quality layers.",
  "Split the stream into classes: headers, DC coefficients, low-frequency AC, high-frequency AC (or JPEG 2000 layers).",
  "Measure the weight w_{c} of each class by corrupting or erasing it and measuring the MSE, averaged over several images.",
  "Run the same dynamic-programming allocator with the weights w_{c} and the error rates \u03b2(c, p).",
  "Compare, at the same number of channel bits, raw-pixel UEP, JPEG with equal protection and JPEG with UEP.",
]));
add(P("The expected result is that compressed images with UEP give the best quality per channel bit, while raw-pixel UEP remains simpler and more robust. The price is that the distortion model is no longer closed-form: the weights become empirical."));

// ---------------- 4
add(H1("4. Colour images"));
add(AR("الكاميرات بتصوّر ألوان: 3 قنوات (R و G و B)، كل واحدة 8 bits، يعني 24 bit-plane. ورقتنا رمادي، بس كل قناة لون ليها نفس تركيب الـ 8 bits، فالنتايج بتنطبق على كل قناة. لما نحوّل لـ YCbCr ونحسب أثر كل قناة على الـ MSE، بنلاقي إن الأوزان تقريبًا متساوية (1 و 1.09 و 0.83). يعني الـ MSE لوحده مش هيدّي الإضاءة حماية أكتر، والفايدة الحقيقية من YCbCr جاية من عين الإنسان: نقدر نقلل دقة الألوان للنص (4:2:0) ونوفّر نص الـ bits ونصرفها على حماية أقوى. وعند المستقبل بنرجّع الصورة لـ RGB. والغلطة في الـ MSB بتاع قناة لون بتعمل ألوان غلط، وده خطر في صور الدرون، لأن اللون هو اللي بيفرّق النار عن المية عن الشجر."));
add(H2("4.1 Reality"));
add(P("Cameras on drones, satellites and planetary rovers deliver colour images, normally as three 8-bit components (R, G, B), that is 24 bits per pixel. The receiver must reconstruct all three."));
add(H2("4.2 Why the paper uses grayscale"));
add(P("Each colour component has the same 8-bit structure as a grayscale image, so the weights 4^{q} and all results of the paper apply to each component of an RGB image sent separately. The grayscale study is the building block of the colour case."));
add(H2("4.3 Options for colour"));
add(B("**RGB, each component on its own.** 24 bit-planes, three times the bits, the same allocation for each component and, statistically, the same PSNR gains as in the paper. This is simple but wasteful, because R, G and B are strongly correlated."));
add(B("**YCbCr.** As in JPEG and television " + c("bt601", "wallace") + ", the image is converted into a luminance component Y and two chrominance components Cb and Cr. The receiver converts back with R = Y + 1.402(Cr \u2212 128), G = Y \u2212 0.344(Cb \u2212 128) \u2212 0.714(Cr \u2212 128) and B = Y + 1.772(Cb \u2212 128)."));
add(B("**Joint allocation over 24 bit-planes.** Each plane receives the cost w_{c}\u00b74^{q}, where w_{c} is the weight of its component; the same dynamic programme runs with a three times larger budget. Its run time remains negligible."));
add(P("The inverse transform gives the weights exactly. An error *e* in Y changes R, G and B by *e* each, so its contribution to the RGB MSE has weight 1; for Cb the weight is (0.344^{2} + 1.772^{2})/3 \u2248 1.09 and for Cr it is (1.402^{2} + 0.714^{2})/3 \u2248 0.83 (Table 3). Under MSE alone the three components are therefore almost equally important, and the allocator would protect them almost equally. The benefit of YCbCr comes from human vision, which is more sensitive to luminance detail than to colour detail " + c("wallace") + ": the chrominance can be subsampled 4:2:0, which reduces the samples from 3 to 1.5 per pixel and halves the bits before any coding, and a perceptual weighting (for example PSNR on Y) would make the allocator favour luminance. Subsampling has its own small loss even on a perfect channel, visible as reduced colour detail."));
add(capAbove("Table 3. Weight of each YCbCr component in the RGB mean squared error, from the inverse transform."));
add(table([2950, 2100, 2100, 2100], [
  ["Component", "Y (luminance)", "Cb (blue chroma)", "Cr (red chroma)"],
  ["Weight w_{c} in RGB MSE", "1.00", "1.09", "0.83"],
  ["Samples per pixel with 4:2:0", "1", "0.25", "0.25"],
]));
add(new Paragraph({ spacing: { after: 120 } }));
add(H2("4.4 What happens at the receiver"));
add(P("The receiver decodes each plane, rebuilds Y, Cb and Cr, upsamples the chrominance if it was subsampled, converts back to RGB and clips to 0\u2013255. Errors in Y appear as bright and dark dots, as in the grayscale results. Errors in the chrominance appear as coloured specks, and an MSB error in Cb or Cr produces a strong false colour, for example a grey roof turning red or green. For disaster images this matters, because colour separates fire, water and vegetation."));
add(H2("4.5 Path from grayscale to colour"));
add(steps([
  "Use the colour versions of the drone images.",
  "Compare RGB equal protection with RGB UEP at 14 transmitted bits per component sample (the direct extension of the paper).",
  "Add YCbCr UEP with the weights of Table 3, which keeps the distortion model exact in RGB MSE.",
  "Add 4:2:0 subsampling with UEP at the same number of channel bits.",
  "Report RGB PSNR, PSNR of Y, SSIM and visual examples.",
]));
add(P("The expected outcome is that RGB UEP reproduces the gains of the paper, that YCbCr alone adds little in MSE because the weights are nearly equal, and that subsampling frees about half of the budget for stronger codes at a small cost in colour detail."));

// ---------------- 5
add(H1("5. Condensed text for the paper"));
add(P("The following paragraph (about 230 words) could replace the current Future Work paragraph in Section 8 of the paper. The reference numbers would be renumbered to follow the paper\u2019s list."));
add(new Paragraph({
  children: runs("*Future work.* The study rests on three simplifications, each of which can be removed without changing the allocator, because the allocator needs only an importance weight for each class of bits and the post-decoding error rate \u03b2 of each code on the actual channel. (i) *Channel knowledge.* The adaptive profile assumes a known *p*. In practice *p* can be estimated from a few thousand pilot bits (about 0.8% of one image for *p* = 0.05 at \u00b110%), blindly from the fraction of non-zero Hamming syndromes or unsatisfied LDPC checks, or from the measured SNR, since for BPSK with hard decisions p = Q(\u221a(2E_{s}/N_{0})). With a return link the receiver feeds back p\u0302 and the profile costs a 24-bit header; on a one-way link a profile designed for the worst expected channel is used (Section 7.4). (ii) *Real links.* A BSC is BPSK over AWGN after hard decisions. Soft decisions would move all curves by about 2 dB and favour LDPC; fading produces bursts, modelled by a Gilbert\u2013Elliott channel, which an interleaver turns back into nearly independent errors. (iii) *Source format.* Real cameras deliver colour images that are usually compressed. Colour adds three 8-bit components that can be allocated jointly with weights derived from the YCbCr transform; JPEG replaces the weights 4^{q} by measured weights of headers, DC and AC coefficients, and progressive JPEG and JPEG 2000 already order their data in bit-planes. These extensions, and an over-the-air trial with software-defined radios, are left for future work."),
  spacing: { after: 160, line: 288 }, alignment: AlignmentType.JUSTIFIED,
  shading: { type: ShadingType.CLEAR, fill: "F7F7F7", color: "auto" },
  border: { left: { style: BorderStyle.SINGLE, size: 18, color: "7F7F7F", space: 6 } },
  indent: { left: 120, right: 120 },
}));

// ---------------- references
add(H1("References"));
REFS.forEach(([, t], i) => add(new Paragraph({ children: runs(`[${i + 1}]\t${t}`, { size: 19 }), tabStops: [{ type: "left", position: 480 }], indent: { left: 480, hanging: 480 }, spacing: { after: 60 } })));

// ---------- document
const doc = new Document({
  creator: "ERROR 404 Team",
  title: "Beyond the Binary Symmetric Channel",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 30, bold: true, color: "1F4E79" }, paragraph: { spacing: { before: 320, after: 120 }, keepNext: true, keepLines: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 24, bold: true, color: "262626" }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, keepLines: true, outlineLevel: 1 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 260 } } } }] },
      ...numberingRefs.map((ref) => ({ reference: ref, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 300 } } } }] })),
    ],
  },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, bottom: 1300, left: 1300, right: 1300 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "7F7F7F" })] })] }) },
    children: body,
  }],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(OUT, b); console.log("written", OUT); });

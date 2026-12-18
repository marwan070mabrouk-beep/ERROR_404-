const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, AlignmentType, BorderStyle } = require("docx");
const F = "Arial";
const ar = (t, o = {}) => new Paragraph({ bidirectional: true, alignment: AlignmentType.RIGHT, spacing: { after: o.after ?? 80 },
  children: [new TextRun({ text: t, rightToLeft: true, font: F, size: o.size ?? 21, bold: o.bold })] });
const en = (t, o = {}) => new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: t, font: F, size: o.size ?? 18, italics: o.it })] });
const H = (t) => ar(t, { bold: true, size: 26, after: 120 });
const W = [700, 2000, 3600, 3060]; // #, location, change (EN), why (AR)  -> sum 9360
const bd = { style: BorderStyle.SINGLE, size: 4, color: "999999" };
const borders = { top: bd, bottom: bd, left: bd, right: bd };
const C = (kids, w, head) => new TableCell({ width: { size: w, type: WidthType.DXA }, borders,
  shading: head ? { type: ShadingType.CLEAR, fill: "DCE6F2", color: "auto" } : undefined,
  margins: { top: 60, bottom: 60, left: 90, right: 90 }, children: kids });
function tbl(rows) {
  const head = new TableRow({ tableHeader: true, children: [
    C([ar("#", { bold: true })], W[0], 1), C([ar("المكان", { bold: true })], W[1], 1),
    C([ar("التعديل", { bold: true })], W[2], 1), C([ar("السبب", { bold: true })], W[3], 1)] });
  return new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: W, visuallyRightToLeft: true,
    rows: [head, ...rows.map(([n, loc, chg, why]) => new TableRow({ cantSplit: true, children: [
      C([ar(String(n))], W[0]), C([en(loc)], W[1]), C(chg.map(s => en(s)), W[2]), C([ar(why, { size: 19 })], W[3])] }))] });
}
let n = 0; const k = () => ++n;
const sci = [
 [k(), "3.1.1, 4.4.3, 5.3, Table III", ["Before: matrices “built with the progressive edge-growth (PEG) rule [14]”.", "After: “a greedy rule in the spirit of PEG”; it only guarantees no 4-cycles."],
  "الكود (sparse_matrix في codes.py) بيحط كل 1 في check بأقل degree ويمنع الـ 4-cycles بس. ده مش PEG الحقيقي اللي بيكبّر أقصر دايرة، فالوصف القديم كان مبالغ فيه."],
 [k(), "2 (contributions), 3.2, 4.5.1", ["Before: “Building on the dynamic-programming structure of Kim et al. [11]”.", "After: we extend the bit-plane-wise protection of Kim et al. to raw pixels; the exact DP is ours."],
  "ورقة Kim 2003 هي فعلاً bit-plane-wise UEP، بس ملقيناش أي تأكيد إنها بتستخدم dynamic programming، فمينفعش ننسبلها الـ DP."],
 [k(), "4.5.3", ["Before: “The eye is reported to see no further improvement above roughly 50 dB [21]”.", "After: “Above roughly 50 dB the root-mean-square error is below one grey level (0.8 at 50 dB)”."],
  "المرجع [21] (ورقة عن JPEG2000) مش مصدر للجملة دي. البديل حساب مباشر: عند 50 dB الـ MSE = 0.65، يعني الخطأ أقل من درجة رمادي واحدة."],
 [k(), "4.5.5, 4.7, 5.7, 7.9", ["Before: “assume that the receiver knows p and the profile”.", "After: both ends know p (the transmitter needs it to choose the profile); the receiver knows the profile."],
  "الـ allocator بيشتغل عند المرسل، فالمرسل هو اللي لازم يعرف p. الجملة القديمة كانت ناقصة."],
 [k(), "4.3, 4.4.3, 4.5.2, 4.7", ["BSC from hard decisions: [2] → [30]", "m = n·wc/wr: [21] → [2]; Tanner graph: [21] → [30]; AWGN LLR: [21] → [30]", "Sum-product: “[21] and [2]” → “[2], [30]”", "Repetition formula: “of [16]” removed; “hard decisions only [2]”: citation removed"],
  "[21] ورقة مؤتمر عن JPEG2000 و[16] بحث مبدئي (preprint) عن semantic communication، فمش هما مصدر الحاجات الأساسية دي. المصادر الصح هي Gallager [2] وكتاب Richardson–Urbanke [30]. والمعادلات اللي إحنا اشتقيناها مش محتاجة مرجع."],
];
const fmt = [
 [k(), "3.1.1 (Richardson–Urbanke)", ["Merged the paragraph that was split after “Below the”."], "الفقرة كانت متقسمة لفقرتين في نص الجملة."],
 [k(), "7.4 heading", ["“Robustness When  Is Unknown” → “Robustness When p Is Unknown”."], "حرف p كان ناقص من العنوان."],
 [k(), "3.1.2 (Kim et al.)", ["“(arXiv, 2025-2026)” → “(2026)”."], "عشان تطابق سنة المرجع [16] في قايمة المراجع."],
 [k(), "3.1.3 (Xiao et al.)", ["Added the missing full stop at the end of the paragraph."], "الفقرة كانت ناقصها نقطة في الآخر."],
 [k(), "3.1.3 (Sarvi Ghamsari)", ["Removed “a peer-reviewed conference version exists and may be cited instead”."], "دي ملاحظة داخلية لينا، مش كلام للقارئ. سبنا جملة إنها رسالة ماجستير ومتراجعتش (not peer reviewed)."],
 [k(), "2 (Problem Definition)", ["“as harmful as 16,384 errors” → “as harmful, in squared error, as 16,384 errors”."], "رقم 16,384 صح بالنسبة للـ squared error بس. في قيمة البكسل نفسها الفرق 128 مرة."],
 [k(), "6.1", ["“reproducible from the master seed 20261215” → one seed per experiment: 20261215 (E1–E5), 20261216 (E6), 20261218 (E7)."], "الكود بيستخدم seed مختلفة لـ E6، والجملة القديمة كانت بتقول seed واحدة لكل التجارب."],
];
const add = [
 [k(), "New 5.8 (Methods)", ["Gilbert–Elliott fading channel and image-wide interleaver, new Eqs. (50)–(53)."], "قسم جديد في الـ Methods بيشرح موديل الـ fading والـ interleaver."],
 [k(), "6.1, 6.3, Table VII", ["Run time of E7; “Six” → “Seven Experiments”; new E7 row; a paragraph on the E7 setup (3,150 transmissions)."], "وصف التجربة الجديدة E7."],
 [k(), "New 7.8 (Results)", ["Table XIV, Fig. 12 (fade length), Fig. 13 (images); the old 7.8 becomes 7.9 and every “Section 7.8” reference was updated."], "نتايج التجربة الجديدة."],
 [k(), "Equation numbers", ["Old (50)–(53) → (54)–(57), also in the Table VIII header and in 6.6 and 7.6."], "لأن المعادلات الجديدة (50)–(53) دخلت في 5.8 قبلهم."],
 [k(), "Abstract, 2, 3.2, 4.7, 7.9, 8", ["One sentence on the fading result in each; the limitations and Scope now mention E7."], "عشان الورقة كلها تبقى متسقة مع التجربة الجديدة."],
 [k(), "9 (Future Work)", ["9.1 renamed “Long fades and soft decisions” and rewritten; 9.2 how p is estimated (pilots, ~7,300 bits) and how the profile is sent (120-bit header); 9.3 one sentence on colour."], "الـ fading اتعمل خلاص، فالـ Future Work بقى بيتكلم عن اللي لسه فاضل."],
 [k(), "References", ["Added [35] Gilbert 1960, [36] Elliott 1963, [37] Proakis & Salehi 2008."], "مراجع موديل الـ Gilbert–Elliott والـ interleaving."],
];
const doc = new Document({ styles: { default: { document: { run: { font: F, size: 21 } } } },
  sections: [{ properties: { page: { margin: { top: 1000, bottom: 1000, left: 1000, right: 1000 } } }, children: [
  ar("تقرير التعديلات على ERROR404_FinalpaperTHEM.docx", { bold: true, size: 32, after: 160 }),
  ar("الملف المعدّل: ERROR404_Finalpaper_revised.docx. اتعدّل على نسختكم نفسها، وفضل التنسيق والترقيم والصور زي ما هما. كل الأرقام والجداول والمعادلات اللي أضفتوها اتراجعت على الكود والنتايج وطلعت صح، زي معادلة خطأ Hamming وجداول I وIV وIX لحد XIII والمثال المحلول. التعديلات تحت هي اللي اتغيرت بس."),
  H("أولاً: تصحيحات علمية ومراجع"), tbl(sci),
  H("ثانياً: تصحيحات كتابة وتنسيق"), tbl(fmt),
  H("ثالثاً: الإضافات (تجربة الـ fading، E7)"), tbl(add),
  H("رابعاً: حاجات متسابة زي ما هي لحد ما نتفق عليها"),
  ar("التكرار: Table III هو هو Table VI. المعادلات (35) و(36) هما (48) و(49). المعادلات (22) و(23) هما تقريباً (45) و(46). شبكة p في (10) هي (54)، والـ MSE في (32) هي (56). نقترح نسيب كل حاجة من دول في مكان واحد، ونشاور عليها من المكان التاني."),
  ar("اقتراحات تنسيق: نضيف سطر Index Terms بعد الـ Abstract. وكلمة \"Abstract—\" ملهاش لازمة طالما العنوان \"1. Abstract\" موجود."),
  ar("حاجات مقدرتش أراجعها على المصدر: جملة Hamming عن عطل واحد كل 2 لـ 3 مليون عملية، وإن ورقة Hermas [6] بتغطي فيضان رأس غارب. يا ريت حد يبص عليهم في المرجع نفسه."),
  ar("ملحوظة: في معادلة (10) الـ \"p∈{\" اللي بتظهر مرتين في النص المنسوخ ده عنصر مخفي بيستخدمه Word لمحاذاة السطر التاني، ومش غلط."),
]}]});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(process.argv[2], b); console.log("ok"); });

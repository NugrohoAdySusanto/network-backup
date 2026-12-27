// Membuat Laporan_Pengujian_NetBackup.docx dari data/laporan_model.json (dibuat oleh laporan_teks.py).
// Pemakaian: NODE_PATH=<folder node_modules berisi docx> node laporan_docx.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Footer, AlignmentType,
  HeadingLevel, LevelFormat, BorderStyle, WidthType, ShadingType, PageNumber, VerticalAlign,
} = require("docx");

const H = path.resolve(__dirname, "..");
const model = JSON.parse(fs.readFileSync(path.join(H, "data", "laporan_model.json"), "utf8"));
const FONT = "Arial", MONO = "Consolas";
const PAGE_W = 11906, PAGE_H = 16838, MARGIN = 1134;          // A4, margin 2 cm
const CW = PAGE_W - 2 * MARGIN;                                 // lebar isi = 9638 DXA
const NAVY = "1F3864";
const GRID = { style: BorderStyle.SINGLE, size: 4, color: "8C8C8C" };
const BORDERS = { top: GRID, bottom: GRID, left: GRID, right: GRID };

const run = (text, o = {}) => new TextRun({ text, font: o.font || FONT, size: o.size || 22, bold: o.bold, color: o.color, italics: o.italics });
const para = (children, o = {}) => new Paragraph({ children, spacing: { after: 120, line: 276 }, ...o });

function colWidths(pcts) {
  const w = pcts.map((p) => Math.round((CW * p) / 100));
  w[w.length - 1] += CW - w.reduce((a, b) => a + b, 0);
  return w;
}

function cellParas(text, o) {
  const lines = String(text).split("\n");
  return lines.map((ln, i) => new Paragraph({
    alignment: o.align || AlignmentType.LEFT,
    spacing: { after: 0, line: 252 },
    children: [run(ln, { size: 20, bold: o.bold, color: o.color, font: o.mono ? MONO : FONT })],
  }));
}

function table(b) {
  const widths = colWidths(b.widths);
  const rows = [];
  const mk = (txt, i, w, o) => new TableCell({
    width: { size: w, type: WidthType.DXA }, borders: BORDERS, verticalAlign: VerticalAlign.TOP,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: "auto" } : undefined,
    children: cellParas(txt, o),
  });
  if (b.head) {
    rows.push(new TableRow({ tableHeader: true, cantSplit: true,
      children: b.head.map((t, i) => mk(t, i, widths[i], { bold: true, color: "FFFFFF", fill: NAVY })) }));
  }
  b.rows.forEach((r, ri) => {
    const zebra = !b.firstcol && ri % 2 === 1 ? "F2F2F2" : undefined;
    rows.push(new TableRow({ cantSplit: true, children: r.map((t, i) => {
      const o = { fill: zebra };
      if (b.firstcol && i === 0) { o.fill = "DCE6F1"; o.bold = true; }
      if (b.status && (t === "Lulus" || t === "Gagal")) { o.bold = true; o.color = t === "Lulus" ? "006100" : "9C0006"; }
      if (b.num && i > 0) o.align = AlignmentType.RIGHT;
      if (b.mono_col === i) o.mono = true;
      return mk(t, i, widths[i], o);
    }) }));
  });
  return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: widths, rows });
}

const children = [];
let firstH1 = true;
for (const b of model.blocks) {
  switch (b.type) {
    case "title":
      children.push(new Paragraph({ heading: HeadingLevel.TITLE, alignment: AlignmentType.CENTER, spacing: { before: 2400, after: 240 }, children: [run(b.text, { size: 48, bold: true, color: NAVY })] }));
      break;
    case "subtitle":
      children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 600 }, children: [run(b.text, { size: 24 })] }));
      break;
    case "h1":
      children.push(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [run(b.text, { size: 30, bold: true, color: NAVY })] }));
      break;
    case "h2":
      children.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [run(b.text, { size: 24, bold: true })] }));
      break;
    case "p":
      children.push(para([run(b.text)]));
      break;
    case "labeled":
      children.push(para([run(b.label + " ", { bold: true }), run(b.text)]));
      break;
    case "bullets":
      for (const it of b.items) children.push(new Paragraph({ numbering: { reference: "bul", level: 0 }, spacing: { after: 80, line: 276 }, children: [run(it)] }));
      break;
    case "code":
      b.text.split("\n").forEach((ln, i, arr) => children.push(new Paragraph({
        spacing: { after: 0, line: 252 }, indent: { left: 100, right: 100 },
        shading: { fill: "F7F7F7", type: ShadingType.CLEAR, color: "auto" },
        keepNext: i < arr.length - 1, keepLines: true,
        children: [run(ln || " ", { font: MONO, size: 20 })] })));
      children.push(new Paragraph({ spacing: { after: 120 }, children: [] }));
      break;
    case "image": {
      const wpx = 620, hpx = Math.round(wpx * b.ratio);
      children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 160 }, keepNext: false,
        children: [new ImageRun({ type: "png", data: fs.readFileSync(path.join(H, b.path)),
          transformation: { width: wpx, height: hpx },
          altText: { title: b.alt, description: b.alt, name: path.basename(b.path) } })] }));
      break;
    }
    case "table":
      children.push(table(b));
      children.push(new Paragraph({ spacing: { after: 120 }, children: [] }));
      break;
  }
}

const doc = new Document({
  creator: "Pengujian NetBackup", title: "Laporan Pengujian NetBackup",
  description: "Hasil pengujian AES-128-GCM pada NetBackup",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: FONT, size: 48, bold: true, color: NAVY }, paragraph: { spacing: { before: 240, after: 240 }, keepNext: true } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 30, bold: true, color: NAVY }, paragraph: { spacing: { before: 240, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 24, bold: true }, paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: PAGE_H }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT,
      children: [run("Laporan Pengujian NetBackup (AES-128-GCM)  |  Halaman ", { size: 20, color: "555555" }),
        new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20, color: "555555" })] })] }) },
    children,
  }],
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(H, "Laporan_Pengujian_NetBackup.docx");
  fs.writeFileSync(out, buf);
  console.log("docx ok", out, buf.length, "byte");
});

// Assemble les sections Markdown du dossier rapport/ en un seul document Word.
// Usage (depuis rapport/outils) : npm install, puis node construire_rapport.js
// Résultat : rapport/Rapport_projet_cloud.docx (ouvrir dans Word, puis F9 pour mettre à jour le sommaire).
const fs = require("fs");
const path = require("path");
const { marked } = require("marked");
const d = require("docx");

const RAPPORT = path.resolve(__dirname, "..");
const SORTIE = path.join(RAPPORT, "Rapport_projet_cloud.docx");
const BLEU = "1F4E79";
const LARGEUR_MAX_CM = 16;

// Ordre du rapport. "partie" : numéro utilisé pour renuméroter les figures (Figure 1 -> Figure 1.1).
const SECTIONS = [
  { fichier: "introduction.md" },
  { fichier: "infrastructure_cloud.md", partie: 1, adapter: (md) => md.replace(/^### 1\.8 Références[\s\S]*$/m, "") }, // références reprises dans la bibliographie générale
  { fichier: "traitement_donnees.md", partie: 2, adapter: adapterTraitement },
  { fichier: "temps_execution.md", partie: 2, adapter: adapterTemps },
  { fichier: "visualisation.md", partie: 3, defaut: "## 3. Visualisation avec Grafana\n\n> **Section à fournir par Adil : tableau de bord (4 graphiques : mensuel, catégorie, ville, note selon le délai), captures et réponse à la question « Pourquoi Grafana lit-il les résultats dans MySQL et pas le gros fichier CSV ? ».**\n" },
  { fichier: "integration_ia.md", partie: 4 },
  { fichier: "conclusion.md" },
];

function adapterTraitement(md) {
  return md
    .replace(/^## (\d+)\. /gm, "### 2.$1 ")
    .replace(/^# Traitement des données avec Spark/m, "## 2. Traitement des données avec Spark")
    .replace(/\[tableau des temps d'exécution\]\(temps_execution\.md\)/, "tableau des temps d'exécution (§ 2.7)");
}
function adapterTemps(md) {
  return md.replace(/^# Temps d'exécution du job Spark/m, "### 2.7 Temps d'exécution du job Spark").replace(/^## /gm, "#### ");
}

// ---------- utilitaires
function taillePng(fichier) {
  const b = fs.readFileSync(fichier);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), data: b };
}
function texteBrut(tokens) {
  return (tokens || []).map((t) => (t.tokens ? texteBrut(t.tokens) : t.text || "")).join("");
}
function decoder(s) {
  return s.replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'");
}

// ---------- texte en ligne
function runs(tokens, style = {}) {
  const out = [];
  for (const t of tokens || []) {
    switch (t.type) {
      case "strong": out.push(...runs(t.tokens, { ...style, bold: true })); break;
      case "em": out.push(...runs(t.tokens, { ...style, italics: true })); break;
      case "codespan": out.push(new d.TextRun({ ...style, text: decoder(t.text), font: "Consolas", size: 19, color: "7A1F1F" })); break;
      case "br": out.push(new d.TextRun({ break: 1 })); break;
      case "link": out.push(new d.ExternalHyperlink({ link: t.href, children: [new d.TextRun({ ...style, text: decoder(texteBrut(t.tokens)), style: "Hyperlink" })] })); break;
      case "image": break; // traité au niveau du paragraphe
      case "text": case "escape": case "html":
        if (t.tokens && t.tokens.length) out.push(...runs(t.tokens, style));
        else out.push(new d.TextRun({ ...style, text: decoder(t.text || t.raw || "") }));
        break;
      default: out.push(new d.TextRun({ ...style, text: decoder(t.raw || "") }));
    }
  }
  return out;
}

function image(src) {
  const f = path.join(RAPPORT, src);
  if (!fs.existsSync(f)) return new d.Paragraph({ children: [new d.TextRun({ text: `[image manquante : ${src}]`, color: "C00000" })] });
  const { w, h, data } = taillePng(f);
  const largeurPx = Math.round((LARGEUR_MAX_CM / 2.54) * 96);
  const l = Math.min(largeurPx, w);
  return new d.Paragraph({
    alignment: d.AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
    children: [new d.ImageRun({ type: "png", data, transformation: { width: l, height: Math.round((l * h) / w) } })],
  });
}

// ---------- blocs
let dernierTitre1 = false;
function renumeroter(md, partie) {
  if (!partie) return md;
  return md.replace(/Figure (\d+)(?!\.)/g, `Figure ${partie}.$1`).replace(/figure (\d+)(?!\.)/g, `figure ${partie}.$1`);
}

function blocs(tokens, niveauListe = 0) {
  const out = [];
  for (const t of tokens) {
    switch (t.type) {
      case "heading": {
        const apresTitre1 = dernierTitre1; dernierTitre1 = t.depth === 1;
        const niv = [null, d.HeadingLevel.HEADING_1, d.HeadingLevel.HEADING_2, d.HeadingLevel.HEADING_3, d.HeadingLevel.HEADING_4][Math.min(t.depth, 4)];
        out.push(new d.Paragraph({ heading: niv, pageBreakBefore: t.depth === 1 || (t.depth === 2 && /^\d\. /.test(t.text) && !apresTitre1), children: runs(t.tokens) }));
        break;
      }
      case "paragraph": {
        dernierTitre1 = false;
        const imgs = (t.tokens || []).filter((x) => x.type === "image");
        if (imgs.length && texteBrut(t.tokens.filter((x) => x.type !== "image")).trim() === "") { imgs.forEach((i) => out.push(image(i.href))); break; }
        out.push(new d.Paragraph({ spacing: { after: 120 }, alignment: d.AlignmentType.JUSTIFIED, children: runs(t.tokens) }));
        break;
      }
      case "blockquote": {
        // Les légendes de figure sont écrites en citation : "> **Figure ...**"
        const txt = texteBrut(t.tokens);
        const legende = /Figure/.test(txt) && !/à fournir/.test(txt);
        for (const p of t.tokens) {
          if (p.type !== "paragraph") continue;
          out.push(new d.Paragraph({
            alignment: legende ? d.AlignmentType.CENTER : d.AlignmentType.LEFT,
            spacing: { after: 200 },
            indent: legende ? undefined : { left: 360 },
            shading: legende ? undefined : { type: d.ShadingType.CLEAR, fill: "FFF4CE" },
            children: runs(p.tokens, { italics: true, size: 19, color: legende ? "404040" : "7F6000" }).map((r) => r),
          }));
        }
        break;
      }
      case "list": {
        t.items.forEach((it, i) => {
          const premiers = it.tokens.filter((x) => x.type !== "list");
          const contenu = premiers.flatMap((x) => (x.type === "text" || x.type === "paragraph" ? runs(x.tokens || [x]) : []));
          out.push(new d.Paragraph({
            numbering: t.ordered ? { reference: "num", level: niveauListe, instance: listeId } : { reference: "puce", level: niveauListe },
            spacing: { after: 60 }, children: contenu,
          }));
          const sous = it.tokens.filter((x) => x.type === "list");
          if (sous.length) out.push(...blocs(sous, niveauListe + 1));
        });
        if (t.ordered) listeId++;
        break;
      }
      case "table": {
        const largeur = 9638; // 17 cm en twips
        const nb = t.header.length;
        const cellule = (c, entete) => new d.TableCell({
          shading: entete ? { type: d.ShadingType.CLEAR, fill: BLEU } : undefined,
          margins: { top: 40, bottom: 40, left: 80, right: 80 },
          width: { size: Math.floor(largeur / nb), type: d.WidthType.DXA },
          children: [new d.Paragraph({ children: runs(c.tokens, entete ? { bold: true, color: "FFFFFF", size: 19 } : { size: 19 }) })],
        });
        out.push(new d.Table({
          width: { size: largeur, type: d.WidthType.DXA },
          rows: [new d.TableRow({ tableHeader: true, children: t.header.map((c) => cellule(c, true)) }),
            ...t.rows.map((r, i) => new d.TableRow({ children: r.map((c) => cellule(c, false)) }))],
        }));
        out.push(new d.Paragraph({ spacing: { after: 120 }, children: [] }));
        break;
      }
      case "code":
        t.text.split("\n").forEach((l) => out.push(new d.Paragraph({
          shading: { type: d.ShadingType.CLEAR, fill: "F2F2F2" }, spacing: { after: 0 },
          children: [new d.TextRun({ text: l || " ", font: "Consolas", size: 18 })] })));
        out.push(new d.Paragraph({ children: [] }));
        break;
      case "hr": case "space": break;
      default:
        if (t.raw && t.raw.trim()) out.push(new d.Paragraph({ children: [new d.TextRun(decoder(t.raw))] }));
    }
  }
  return out;
}
let listeId = 1;

// ---------- document
function pageDeGarde() {
  const p = (text, opts = {}) => new d.Paragraph({ alignment: d.AlignmentType.CENTER, spacing: { after: opts.after ?? 200 }, children: [new d.TextRun({ text, ...opts })] });
  return [
    p("Master IGOV — Cloud Computing", { size: 26, color: "595959", after: 1600 }),
    p("Plateforme d'analyse de données dans le cloud", { size: 52, bold: true, color: BLEU, after: 300 }),
    p("Docker, Spark, HDFS, MySQL, Grafana et Claude", { size: 30, color: BLEU, after: 300 }),
    p("Analyse de 251 000 ventes e-commerce au Maroc (données simulées)", { size: 24, italics: true, color: "404040", after: 1600 }),
    p("Réalisé par", { size: 22, color: "595959", after: 120 }),
    p("Adil · Assil · Ismail · Youssef", { size: 28, bold: true, after: 1600 }),
    p("Décembre 2026", { size: 22, color: "595959" }),
    new d.Paragraph({ pageBreakBefore: true, children: [new d.TextRun({ text: "Sommaire", bold: true, size: 32, color: BLEU })] }),
    new d.TableOfContents("Sommaire", { hyperlink: true, headingStyleRange: "1-3" }),
  ];
}

const contenu = [];
for (const s of SECTIONS) {
  const f = path.join(RAPPORT, s.fichier);
  let md = fs.existsSync(f) ? fs.readFileSync(f, "utf8") : s.defaut;
  if (!md) continue;
  md = md.replace(/^﻿/, "");
  if (s.adapter) md = s.adapter(md);
  md = renumeroter(md, s.partie);
  contenu.push(...blocs(marked.lexer(md)));
}

const niveaux = (format) => [0, 1, 2].map((l) => ({
  level: l, format, text: format === d.LevelFormat.BULLET ? ["•", "◦", "▪"][l] : `%${l + 1}.`,
  alignment: d.AlignmentType.LEFT, style: { paragraph: { indent: { left: 720 * (l + 1), hanging: 360 } } },
}));

const doc = new d.Document({
  creator: "Groupe projet cloud", title: "Plateforme d'analyse de données dans le cloud", features: { updateFields: true },
  styles: {
    default: { document: { run: { font: "Calibri", size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Cambria", size: 36, bold: true, color: BLEU }, paragraph: { spacing: { before: 240, after: 200 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Cambria", size: 30, bold: true, color: BLEU }, paragraph: { spacing: { before: 240, after: 160 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Cambria", size: 25, bold: true, color: "2E5C8A" }, paragraph: { spacing: { before: 200, after: 120 }, keepNext: true, outlineLevel: 2 } },
      { id: "Heading4", name: "Heading 4", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 23, bold: true, color: "404040" }, paragraph: { spacing: { before: 160, after: 100 }, keepNext: true, outlineLevel: 3 } },
    ],
  },
  numbering: { config: [{ reference: "puce", levels: niveaux(d.LevelFormat.BULLET) }, { reference: "num", levels: niveaux(d.LevelFormat.DECIMAL) }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    footers: { default: new d.Footer({ children: [new d.Paragraph({ alignment: d.AlignmentType.CENTER, children: [new d.TextRun({ children: [d.PageNumber.CURRENT], size: 18, color: "7F7F7F" })] })] }) },
    children: [...pageDeGarde(), ...contenu],
  }],
});

d.Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(SORTIE, buf); console.log("Écrit :", SORTIE); });

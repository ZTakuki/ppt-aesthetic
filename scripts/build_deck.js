#!/usr/bin/env node
/**
 * Build a native, editable PPTX from a deck spec JSON.
 *
 * Usage:
 *   node scripts/build_deck.js examples/deck-spec.example.json out/deck.pptx
 *
 * Original code, MIT licensed.
 */

"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const { placeBox } = require("./lib/label-place");
const variation = require("./lib/variation");
const { spawnSync } = require("child_process");
const PptxGenJS = require("pptxgenjs");

const W = 13.333;
const H = 7.5;
// Windows ships `python` / `py`, never `python3`. Every spawn in this file must
// go through PY, or a Windows build silently loses its palette (patch_theme.py)
// and its image treatments.
const PY = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
// Page margin and content width are per-deck, not global constants: a deck's
// margin is part of its typographic voice. 5% of the 13.33in width is 0.67in,
// which is the hard floor every voice has to respect.
let M = 0.7;
let CONTENT_W = W - M * 2;
let VOICE = null;
let DENSITY_NAME = "dual";
const BASELINE = 0.06; // inches; 0.06 ≈ 4.3pt, matches the 12-col/8-row grid
const snap = (v) => Math.round(v / BASELINE) * BASELINE;
// Stacked follow-on boxes (a note under its label) must round *up*: rounding
// to nearest pulled a 0.03in gap back to zero and the audit saw an overlap.
const snapUp = (v) => Math.ceil(v / BASELINE - 1e-9) * BASELINE;
const TITLE_ZONE_Y = { top: 0.95, upper: 1.45, middle: 2.35 };

/**
 * Type floors by delivery mode. Research base: Microsoft's accessibility
 * guidance puts 18pt as the floor for projected text; WPS puts table body at
 * 16pt+ and headers at 20pt+; chart/axis labels at 12–18pt (Noxi, SlidesMate,
 * WPS). `document` decks are read on a screen at arm's length, so they may go
 * smaller — but never below 8pt for a source line.
 */
const DENSITY = {
  live: { body: 20, title: 30, tableCell: 16, tableHead: 20, chartLabel: 14, caption: 12, source: 11, footer: 10, words: 30 },
  dual: { body: 16, title: 26, tableCell: 14, tableHead: 16, chartLabel: 12, caption: 10, source: 10, footer: 9, words: 80 },
  document: { body: 12, title: 20, tableCell: 11, tableHead: 12, chartLabel: 10, caption: 9, source: 8, footer: 8, words: 150 },
};

/**
 * Seven typographic voices. Each voice changes the things a reader feels
 * before reading: margin, heading family, kicker treatment, folio position,
 * footer construction, display/body ratio and leading. Grids stay inside the
 * deck (one voice per deck) but differ across a series, which is how a studio
 * ships seven decks that do not look like seven printouts of one template.
 */
const VOICES = {
  studio: {
    label: "工作室基准",
    margin: 0.7,
    heading: null, body: null,
    kicker: "sans", pageNumber: "br", footer: "rule",
    titleScale: 1.0, leading: 1.35, tracking: 0,
    folioSize: 9,
  },
  grocery: {
    label: "杂货店 / 暖衬线",
    margin: 1.02,
    heading: "Noto Serif CJK SC", body: "Noto Sans CJK SC", mono: "Noto Sans Mono",
    kicker: "mono", pageNumber: "bc", footer: "none",
    titleScale: 1.06, leading: 1.45, tracking: 0.2,
    folioSize: 10,
  },
  atelier: {
    label: "工作室 / 细黑体",
    margin: 1.16,
    heading: "Noto Sans CJK SC", body: "Noto Sans CJK SC", mono: "Noto Sans Mono",
    kicker: "sans", pageNumber: "side", footer: "inset",
    titleScale: 0.98, leading: 1.52, tracking: 0.6,
    folioSize: 9,
  },
  ledger: {
    label: "账房 / 等宽",
    margin: 0.72,
    heading: "Noto Sans Mono", body: "Noto Sans CJK SC", mono: "Noto Sans Mono",
    kicker: "mono", pageNumber: "tr", footer: "double",
    titleScale: 0.90, leading: 1.28, tracking: 1.2,
    folioSize: 9,
  },
  terminal: {
    label: "终端 / 紧边",
    margin: 0.68,
    heading: "Noto Sans CJK SC", body: "Noto Sans CJK SC", mono: "Noto Sans Mono",
    kicker: "mono", pageNumber: "bl", footer: "tick",
    titleScale: 1.0, leading: 1.33, tracking: 0.9,
    folioSize: 9,
  },
  museum: {
    label: "美术馆 / 大留白",
    margin: 1.24,
    heading: "Noto Serif CJK SC", body: "Noto Serif CJK SC", mono: "Noto Sans Mono",
    kicker: "none", pageNumber: "br", footer: "rule",
    titleScale: 1.12, leading: 1.58, tracking: 0.3,
    folioSize: 10,
  },
  workshop: {
    label: "车间 / 编号",
    margin: 0.86,
    heading: "Noto Sans CJK SC", body: "Noto Sans CJK SC", mono: "Noto Sans Mono",
    kicker: "mono", pageNumber: "big", footer: "bar",
    titleScale: 1.04, leading: 1.40, tracking: 0.4,
    folioSize: 22,
  },
  poster: {
    label: "海报 / 重黑",
    margin: 0.68,
    heading: "Noto Sans CJK SC", body: "Noto Sans CJK SC", mono: "Noto Sans Mono",
    kicker: "sans", pageNumber: "big", footer: "none",
    titleScale: 1.18, leading: 1.30, tracking: 1.4,
    folioSize: 26,
  },
};

function resolveVoice(spec) {
  const requested = spec.theme && spec.theme.voice;
  const name = requested && VOICES[requested] ? requested : "studio";
  if (requested && !VOICES[requested]) {
    noteWarning("UNKNOWN_VOICE", { voice: requested, fallback: "studio" });
  }
  VOICE = { name, ...VOICES[name] };
  M = VOICE.margin;
  CONTENT_W = W - M * 2;
  DENSITY_NAME = (spec.meta && DENSITY[spec.meta.density]) ? spec.meta.density : "dual";
  return VOICE;
}

function densityFloor(role) {
  const d = DENSITY[DENSITY_NAME] || DENSITY.dual;
  const key = role === "title" ? "title"
    : role === "tableCell" ? "tableCell"
    : role === "tableHead" ? "tableHead"
    : role === "chartLabel" ? "chartLabel"
    : role === "caption" ? "caption"
    : role === "source" ? "source"
    : role === "footer" ? "footer"
    : "body";
  return d[key];
}

let PAGE_CTX = 0;
const BUILD_WARNINGS = [];
const FIT_REPORT = [];
const STRUCT_REPORT = [];
function noteWarning(type, detail) {
  BUILD_WARNINGS.push({ type, ...detail });
}

// Latin display face per climate. Arial Black / Helvetica Neue do not exist on
// Linux and fall back to a CJK face, which is why the family carries real fonts.
const FAMILY_FONTS = {
  "swiss-international": ["Archivo Black", "Noto Sans", "Noto Sans CJK SC"],
  "acid-rave": ["Archivo Black", "Noto Sans", "Noto Sans CJK SC"],
  "y2k-chrome": ["Archivo Black", "Noto Sans", "Noto Sans CJK SC"],
  "riso-zine": ["Archivo Black", "Noto Sans", "Noto Sans CJK SC"],
  "hyper-collage": ["Archivo Black", "Noto Sans", "Noto Sans CJK SC"],
  "electric-brights": ["Archivo Black", "Noto Sans", "Noto Sans CJK SC"],
  "ultraviolet-nocturne": ["Archivo Black", "Noto Sans", "Noto Sans CJK SC"],
  "quiet-luxe": ["Noto Serif", "Noto Sans", "Noto Serif CJK SC"],
  "editorial-mono": ["Noto Serif", "Noto Sans", "Noto Serif CJK SC"],
  "archive-warm": ["Noto Serif CJK SC", "Noto Sans CJK SC", "Noto Serif CJK SC"],
};
const CJK_RE = /[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]/;
let FONT_CTX = null;

function faceFor(text, face) {
  if (!FONT_CTX || !CJK_RE.test(String(text))) return face;
  if (face === FONT_CTX.heading || face === FONT_CTX.latinHeading) return FONT_CTX.headingCjk;
  if (face === FONT_CTX.body || face === FONT_CTX.latinBody) return FONT_CTX.bodyCjk;
  return face;
}

function resolveFonts(spec) {
  const theme = spec.theme || {};
  const family = spec.style && FAMILY_FONTS[spec.style.family] ? spec.style.family : null;
  const base = family
    ? FAMILY_FONTS[family]
    : ["Noto Serif CJK SC", "Noto Sans CJK SC", "Noto Serif CJK SC"];
  // A named voice owns its type pairing; theme fonts remain the fallback for
  // decks that predate voices or deliberately deviate.
  const voice = VOICE && VOICE.name !== "studio" ? VOICE : null;
  return {
    heading: (voice && voice.heading) || theme.headingFont || base[0],
    body: (voice && voice.body) || theme.bodyFont || base[1],
    headingCjk: theme.headingCjk || (voice && voice.heading) || base[2],
    bodyCjk: theme.bodyCjk || (voice && voice.body) || "Noto Sans CJK SC",
    latinHeading: base[0],
    latinBody: base[1],
  };
}

// ---------- helpers ----------

const hex = (c) => String(c || "").replace("#", "").toUpperCase();

function readJson(file) {
  return JSON.parse(fs.readFileSync(file, "utf8"));
}

function resolveAsset(p, specDir, skillRoot) {
  if (!p) return p;
  if (path.isAbsolute(p)) return p;
  const candidates = [
    path.resolve(specDir, p),
    path.resolve(skillRoot, p),
    path.resolve(process.cwd(), p),
  ];
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  return candidates[0];
}

function charEm(ch) {
  if (/[\u3000-\u303F\uFF00-\uFFEF]/.test(ch)) return 1.0;
  if (/[\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF]/.test(ch)) return 1.0;
  if (/\s/.test(ch)) return 0.28;
  if (/[A-Z0-9]/.test(ch)) return 0.62;
  if (/[a-z]/.test(ch)) return 0.52;
  if (/[.,;:!?'"()\[\]]/.test(ch)) return 0.30;
  return 0.46;
}

function estimateUnits(text) {
  let units = 0;
  for (const ch of String(text)) units += charEm(ch);
  return units;
}

/** Rough single-line width in inches for a display line. */
function measureText(text, pt, fontFace, bold = true) {
  const em = pt / 72;
  return estimateUnits(String(text)) * em * (bold ? 1.03 : 0.98) * 1.02;
}

// Characters that may not begin a line (Chinese 行首禁则). They are glued to
// the preceding atom so the wrap count does not pretend a line can start with
// a closing bracket or a full stop.
const NO_LINE_START = "，。、；：？！）】》」』〕〉”’·…—～%,.;:!?)]}";
const WORD_RE = /[A-Za-z0-9@#$%&+_/\\-]/;

/**
 * Split text into unbreakable atoms with an em width. CJK breaks between any
 * two characters, Latin breaks at spaces, and punctuation follows 行首禁则.
 * This replaces the old `floor(width / em)` estimate, which assumed every
 * character was one em wide and therefore mis-measured every mixed string.
 */
function textAtoms(text) {
  const atoms = [];
  let word = null;
  let pendingSpace = false;
  const flushWord = () => {
    if (word) {
      atoms.push({ w: estimateUnits(word), space: pendingSpace });
      word = null;
      pendingSpace = false;
    }
  };
  for (const ch of String(text)) {
    if (/\s/.test(ch)) {
      flushWord();
      pendingSpace = true;
      continue;
    }
    if (WORD_RE.test(ch)) {
      if (!word) word = "";
      word += ch;
      continue;
    }
    flushWord();
    if (/[\u3000-\u303F\uFF00-\uFFEF\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF]/.test(ch)) {
      if (NO_LINE_START.includes(ch) && atoms.length) {
        atoms[atoms.length - 1].w += 1.0;
      } else {
        atoms.push({ w: 1.0, space: pendingSpace });
        pendingSpace = false;
      }
      continue;
    }
    // ASCII punctuation glues to the word it follows.
    if (NO_LINE_START.includes(ch) && atoms.length) {
      atoms[atoms.length - 1].w += charEm(ch);
      continue;
    }
    atoms.push({ w: charEm(ch), space: pendingSpace });
    pendingSpace = false;
  }
  flushWord();
  return atoms;
}

/**
 * Number of wrapped lines at a given type size. `slack` narrows the usable
 * measure to model font substitution: the deck ships Noto faces, the reader's
 * machine may not have them, and a wider substitute reflows the paragraph
 * (SlidesMate documents exactly this).
 */
function wrappedLines(text, pt, widthIn, slack = 0.94) {
  const widthEm = Math.max(0.5, (widthIn * slack) / (pt / 72));
  let lines = 0;
  for (const para of String(text).split("\n")) {
    let x = 0;
    let count = 1;
    for (const atom of textAtoms(para)) {
      const gap = atom.space && x > 0 ? 0.28 : 0;
      if (x > 0 && x + gap + atom.w > widthEm) {
        count += 1;
        x = atom.w;
        if (atom.w > widthEm) {
          count += Math.ceil(atom.w / widthEm) - 1;
          x = atom.w % widthEm;
        }
      } else {
        x += gap + atom.w;
      }
    }
    lines += count;
  }
  return Math.max(1, lines);
}

function fitFontSize(text, widthIn, heightIn, maxPt, minPt, lineHeight = 1.35, slack = 0.94) {
  const floorPt = Math.max(4, minPt);
  for (let pt = Math.max(maxPt, floorPt); pt >= floorPt; pt -= 1) {
    const lines = wrappedLines(text, pt, widthIn, slack);
    // A single line occupies ascender+descender (~1.15em), not a full leading.
    // Multi-line blocks get 6% slack for line-spacing rounding in PowerPoint.
    const em = pt / 72;
    const needed = lines === 1
      ? em * 1.15 + 0.015
      : lines * em * lineHeight * 1.06 + 0.015;
    if (needed <= heightIn) return { pt, lines, needed, overflow: false };
  }
  const lines = wrappedLines(text, floorPt, widthIn, slack);
  const em = floorPt / 72;
  const needed = lines === 1
    ? em * 1.15 + 0.015
    : lines * em * lineHeight * 1.06 + 0.015;
  return { pt: floorPt, lines, needed, overflow: needed > heightIn };
}

function addTextSafe(slide, text, opts) {
  if (text === undefined || text === null || text === "") return;
  const {
    x, y, w, h,
    fontSize = 16,
    minFontSize = 9,
    lineHeight = 1.35,
    color = "111111",
    fontFace = "Noto Sans CJK SC",
    bold = false,
    align = "left",
    valign = "top",
    charSpacing,
    italic = false,
    breakLine = false,
    highlight,
    shapeName,
    outline,
    rotate,
    fill,
    noFolioReserve,
  } = opts;

  // Roles decide which typographic floor applies. Anything not explicitly
  // labelled falls back by size: ≤11pt is a caption, above is body copy.
  const role = opts.role || (fontSize <= 11 ? "caption" : "body");
  // Display type is set by the renderer's own width probe; measuring it with
  // body leading would shrink a 120pt poster line to fit an 0.92em line box.
  const fixed = role === "display";
  const floored = ["body", "title", "tableCell", "tableHead", "chartLabel"].includes(role);
  const floor = floored ? densityFloor(role) : 0;
  const minPt = Math.max(minFontSize, floor);
  let boxW = Math.min(w, Math.max(0.3, W - 0.28 - x));
  // A big folio owns the bottom-right corner; body copy and footers must not
  // run under it. Reserve its column before measuring the wrap.
  if (!noFolioReserve && VOICE && VOICE.pageNumber === "big" && y + h > H - 1.0) {
    boxW = Math.min(boxW, Math.max(0.3, W - 1.98 - x));
  }
  // A top-right folio owns the corner; the title must wrap before it, not
  // underneath it.
  if (!noFolioReserve && VOICE && VOICE.pageNumber === "tr" && y < 0.95) {
    boxW = Math.min(boxW, Math.max(0.3, W - 1.78 - x));
  }
  // Every other folio position (bottom-right, bottom-centre, bottom-left) used
  // to be ignored, so a long footer ran underneath the page number. Reserve
  // the folio's column whenever a text box shares its vertical band.
  const fb = noFolioReserve ? null : folioBox();
  if (fb && y < fb.y + fb.h && y + h > fb.y && x < fb.x - 0.05 && x + boxW > fb.x) {
    boxW = Math.min(boxW, Math.max(0.3, fb.x - 0.18 - x));
  }
  // Voice leading is relative to the renderer's own leading: a museum deck
  // gets ~17% more air, a ledger deck ~5% tighter, without every renderer
  // having to know which voice is active.
  const leading = role === "body" && VOICE
    ? lineHeight * ((VOICE.leading || 1.35) / 1.35)
    : lineHeight;
  const fitted = fixed
    ? { pt: fontSize, lines: 1, needed: h, overflow: false }
    : fitFontSize(text, boxW, h, fontSize, minPt, leading);
  const face = role === "kicker" && VOICE && VOICE.kicker === "mono"
    ? (VOICE.mono || "Noto Sans Mono")
    : faceFor(text, fontFace);
  const top = snap(y);

  let outText = String(text);
  let spacing = charSpacing;
  if (role === "kicker" && VOICE) {
    if (VOICE.kicker === "none") return;
    if (VOICE.kicker === "mono" && !CJK_RE.test(outText)) outText = outText.toUpperCase();
    spacing = (spacing || 0) + (VOICE.kicker === "mono" ? 1.2 : 0.6);
  }

  FIT_REPORT.push({
    page: PAGE_CTX,
    role,
    shape: shapeName || "",
    requested: fontSize,
    min: minPt,
    pt: fitted.pt,
    lines: fitted.lines,
    needed: Number(fitted.needed.toFixed(3)),
    h: Number(h.toFixed(3)),
    w: Number(boxW.toFixed(3)),
    x: Number(x.toFixed(3)),
    y: Number(top.toFixed(3)),
    chars: outText.length,
    overflow: fitted.overflow,
    text: outText.slice(0, 48),
  });
  if (fitted.overflow) {
    noteWarning("TEXT_OVERFLOW", {
      page: PAGE_CTX,
      text: outText.slice(0, 40),
      size: fitted.pt,
      needed: Number(fitted.needed.toFixed(2)),
      h: Number(h.toFixed(2)),
    });
  }

  if (highlight && highlight.text && outText.includes(highlight.text)) {
    const parts = outText.split(highlight.text);
    const runs = [];
    parts.forEach((part, i) => {
      if (part) {
        runs.push({
          text: part,
          options: { fontSize: fitted.pt, fontFace: face, color: hex(color), bold, italic, charSpacing: spacing },
        });
      }
      if (i < parts.length - 1) {
        runs.push({
          text: highlight.text,
          options: {
            fontSize: fitted.pt, fontFace: face,
            color: hex(highlight.color || color),
            bold: highlight.bold === undefined ? bold : highlight.bold,
            italic,
            charSpacing: spacing,
          },
        });
      }
    });
    slide.addText(runs, {
      x, y: top, w: boxW, h,
      fontFace: face,
      ...(outline ? { outline } : {}),
      ...(rotate ? { rotate } : {}),
      align,
      valign,
      margin: 0,
      breakLine,
      isTextBox: true,
      lineSpacingMultiple: lineHeight,
      ...(shapeName ? { objectName: shapeName } : {}),
    });
    return;
  }

  slide.addText(outText, {
    x, y: top, w: boxW, h,
    fontSize: fitted.pt,
    ...(outline ? { outline } : {}),
    ...(rotate ? { rotate } : {}),
    ...(fill ? { fill: { color: hex(fill) } } : {}),
    fontFace: face,
    color: hex(color),
    bold,
    italic,
    align,
    valign,
    margin: 0,
    charSpacing: spacing,
    breakLine,
    isTextBox: true,
    lineSpacingMultiple: lineHeight,
    ...(shapeName ? { objectName: shapeName } : {}),
  });
}


/**
 * Ink a photograph with a two-colour treatment before it goes on the slide.
 * Cached by (source, params) so repeated builds do not re-run Python.
 */
function prepareImage(imgPath, treatment, specDir, frame) {
  if (!treatment || !imgPath || !fs.existsSync(imgPath)) return imgPath;
  const kind = treatment.type || "duotone";
  if (kind === "none") return imgPath;
  const aspect = frame && frame.h ? Number((frame.w / frame.h).toFixed(4)) : null;
  const key = crypto.createHash("sha1")
    .update(JSON.stringify({ imgPath, treatment, aspect, mtime: fs.statSync(imgPath).mtimeMs }))
    .digest("hex").slice(0, 10);
  const cacheDir = path.join(specDir, ".pptx-cache");
  fs.mkdirSync(cacheDir, { recursive: true });
  const base = path.basename(imgPath).replace(/\.[^.]+$/, "");
  const ext = treatment.halftone ? "png" : "jpg";
  const out = path.join(cacheDir, `${base}-${kind}-${key}.${ext}`);
  if (fs.existsSync(out)) return out;

  // The cache is a convenience, not an archive: keep the last 120 treatments.
  try {
    const entries = fs.readdirSync(cacheDir)
      .map((f) => ({ f, t: fs.statSync(path.join(cacheDir, f)).mtimeMs }))
      .sort((a, b) => b.t - a.t);
    entries.slice(120).forEach(({ f }) => fs.unlinkSync(path.join(cacheDir, f)));
  } catch { /* a missing or read-only cache must never fail the build */ }

  const args = [
    path.join(__dirname, "duotone.py"), imgPath, out,
    "--shadows", treatment.shadows || "#1A1A1A",
    "--highlights", treatment.highlights || "#E30613",
  ];
  if (treatment.halftone) args.push("--halftone", String(treatment.halftone));
  if (treatment.posterize) args.push("--posterize", String(treatment.posterize));
  if (treatment.grain) args.push("--grain", String(treatment.grain));
  if (treatment.contrast) args.push("--contrast", String(treatment.contrast));
  if (treatment.gamma) args.push("--gamma", String(treatment.gamma));
  if (treatment.paper) args.push("--paper", treatment.paper);
  if (treatment.ink) args.push("--ink", String(treatment.ink));
  if (treatment.offset) args.push("--offset", String(treatment.offset));
  if (treatment.focus && aspect) {
    args.push("--aspect", String(aspect), "--focus", String(treatment.focus));
  }

  const result = spawnSync(PY, args, { encoding: "utf8" });
  if (result.status !== 0 || !fs.existsSync(out)) {
    console.warn(`warning: image treatment failed for ${imgPath}: ${(result.stderr || "").trim().slice(0, 200)}`);
    return imgPath;
  }
  return out;
}

/**
 * Titles are written as real title placeholders (patched in postProcess) so
 * PowerPoint's outline view, accessibility tree and "reuse slide" work.
 * The visible geometry stays exactly where the renderer put it.
 */
function addTitle(slide, text, opts) {
  const v = VOICE || VOICES.studio;
  addTextSafe(slide, text, {
    ...opts,
    fontSize: Math.max(12, Math.round((opts.fontSize || 32) * (v.titleScale || 1))),
    minFontSize: Math.max(10, Math.round((opts.minFontSize || 24) * (v.titleScale || 1))),
    role: "title",
    shapeName: "TITLE",
  });
}

function addRule(slide, pres, x, y, w, color, width = 0.5) {
  slide.addShape(pres.ShapeType.line, {
    x, y, w, h: 0,
    line: { color: hex(color), width },
  });
}

function addLine(slide, pres, x, y, w, h, color, width = 0.5, opts = {}) {
  slide.addShape(pres.ShapeType.line, {
    x, y, w, h,
    line: { color: hex(color), width, ...opts },
  });
}

function addDot(slide, pres, cx, cy, size, fill, lineColor = null, lineWidth = 0.8) {
  slide.addShape(pres.ShapeType.ellipse, {
    x: cx - size / 2,
    y: cy - size / 2,
    w: size,
    h: size,
    fill: { color: hex(fill) },
    line: lineColor
      ? { color: hex(lineColor), width: lineWidth }
      : { color: hex(fill), transparency: 100 },
  });
}

/**
 * Native custom-geometry curve. `points` are 0–1 coordinates inside the
 * shape box. Smooth mode uses a Catmull-Rom-to-cubic approximation, so the
 * result stays one editable PowerPoint freeform rather than 20 line shapes.
 */
function addCurve(slide, pres, points, x, y, w, h, color, width = 1.4, opts = {}) {
  if (!Array.isArray(points) || points.length < 2) return;
  const local = points.map((p) => ({
    x: Number(p.x) * w,
    y: Number(p.y) * h,
  }));
  const path = [{ x: local[0].x, y: local[0].y, moveTo: true }];
  const smooth = opts.smooth !== false;
  if (smooth) {
    const at = (i) => local[Math.max(0, Math.min(local.length - 1, i))];
    for (let i = 0; i < local.length - 1; i += 1) {
      const p0 = at(i - 1);
      const p1 = at(i);
      const p2 = at(i + 1);
      const p3 = at(i + 2);
      path.push({
        x: p2.x,
        y: p2.y,
        curve: {
          type: "cubic",
          x1: p1.x + (p2.x - p0.x) / 6,
          y1: p1.y + (p2.y - p0.y) / 6,
          x2: p2.x - (p3.x - p1.x) / 6,
          y2: p2.y - (p3.y - p1.y) / 6,
        },
      });
    }
  } else {
    local.slice(1).forEach((p) => path.push({ x: p.x, y: p.y }));
  }
  const line = {
    color: hex(color),
    width,
    ...(opts.dashType ? { dashType: opts.dashType } : {}),
    ...(opts.beginArrowType ? { beginArrowType: opts.beginArrowType } : {}),
    ...(opts.endArrowType ? { endArrowType: opts.endArrowType } : {}),
    ...(opts.transparency !== undefined ? { transparency: opts.transparency } : {}),
  };
  slide.addShape(pres.ShapeType.custGeom, {
    x, y, w, h,
    points: path,
    fill: { type: "none" },
    line,
    shapeName: opts.shapeName || "Native curve",
  });
}

/**
 * A repeated "route" motif: a thin line that enters, turns once, and leaves.
 * It is a composition device, not a decorative bar. Use it on 3–5 pages only.
 */
function addRoute(slide, pres, x, y, w, color, variant = "horizon", width = 1.1) {
  if (variant === "bend") {
    const turn = x + w * 0.58;
    addLine(slide, pres, x, y, w * 0.58, 0, color, width);
    addLine(slide, pres, turn, y, 0, 0.55, color, width);
    addLine(slide, pres, turn, y + 0.55, w * 0.42, 0, color, width);
    return;
  }
  addLine(slide, pres, x, y, w, 0, color, width);
  addLine(slide, pres, x + w - 0.01, y - 0.12, 0, 0.12, color, width);
}

/**
 * ---------- variation layer ----------
 *
 * `L` is the variation resolved for the page currently being rendered (see
 * scripts/lib/variation.js). Every renderer may read it; none of them has to,
 * which is what keeps the change additive: a renderer that ignores `L` keeps
 * its old geometry, a renderer that reads it gains a second, third and fourth
 * skeleton.
 */
let L = null;
let PALETTE_CTX = null;
const VARIATION_LOG = [];

function variationMode(masterName) {
  return /DARK/.test(String(masterName || "")) ? "dark" : "light";
}

/** Neutral-ramp tint for grounds: visible, never chromatic. */
function neutralTint(step = 2) {
  const p = PALETTE_CTX;
  const ramp = p && p.neutral && (variationModeCached === "dark" ? p.neutral.dark : p.neutral.light);
  if (ramp && ramp[step]) return ramp[step];
  return variationModeCached === "dark" ? "242424" : "F2F2F2";
}
let variationModeCached = "light";

function brandInk() {
  const p = PALETTE_CTX;
  const roles = p && p.roles && p.roles[variationModeCached];
  return (roles && (roles.solid || roles.accent)) || "111111";
}

/**
 * List numbering is house style, not page furniture: one deck numbers, another
 * dashes, a third uses nothing at all. Renderers call this instead of writing
 * `String(i + 1).padStart(2, "0")` inline.
 */
function numLabel(i, style) {
  const n = i + 1;
  switch (style) {
    case "dash": return "—";
    case "dot": return "·";
    case "none": return "";
    case "roman": return ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"][i] || String(n);
    default: return String(n).padStart(2, "0");
  }
}

/**
 * Column divider. Four constructions instead of one vertical rule: a rule, an
 * empty gutter, a tinted plate behind the secondary column, or nothing.
 */
function addDivider(slide, pres, x, y, h, color, style) {
  if (style !== "rule") return;
  addLine(slide, pres, x, y, 0, h, color, 0.75);
}

/**
 * The "tint" divider is a plate, not a line — so it has to go down BEFORE the
 * column it backs. Drawing it after the text (as the first version did) put a
 * solid rectangle on top of the secondary column and hid it completely.
 */
function addDividerPlate(slide, pres, x, y, w, h) {
  slide.addShape(pres.ShapeType.rect, {
    x, y, w: Math.max(0.4, w), h,
    fill: { color: hex(neutralTint(2)) },
    line: { color: hex(neutralTint(2)), transparency: 100 },
  });
}

/**
 * Ground + ornament, drawn immediately after the slide is created so that all
 * content lands on top of it. Wired once in main() by wrapping `pres.addSlide`,
 * which is why no renderer had to change to get a second page picture.
 */
function applySurface(slide, pres, masterName) {
  if (!L || !L.enabled) return;
  variationModeCached = variationMode(masterName);
  const accentMaster = /ACCENT/.test(String(masterName || ""));
  const ground = accentMaster ? "plain" : L.surface.ground;
  const tint = neutralTint(2);
  const tintDeep = neutralTint(3);

  if (ground === "tint-band") {
    slide.addShape(pres.ShapeType.rect, {
      x: 0, y: 0, w: W, h: L.layout.titleY + 1.02,
      fill: { color: hex(tint) },
      line: { color: hex(tint), transparency: 100 },
    });
  } else if (ground === "field-left" || ground === "field-right") {
    const w = Math.max(2.6, M + CONTENT_W * 0.3);
    slide.addShape(pres.ShapeType.rect, {
      x: ground === "field-left" ? 0 : W - w, y: 0, w, h: H,
      fill: { color: hex(tint) },
      line: { color: hex(tint), transparency: 100 },
    });
  } else if (ground === "split-band") {
    slide.addShape(pres.ShapeType.rect, {
      x: 0, y: H * 0.44, w: W, h: H * 0.26,
      fill: { color: hex(tint) },
      line: { color: hex(tint), transparency: 100 },
    });
  } else if (ground === "dot-field") {
    const originX = ground === "dot-field" ? W - M - 1.5 : M;
    for (let r = 0; r < 4; r += 1) {
      for (let c = 0; c < 6; c += 1) {
        addDot(slide, pres, originX + c * 0.28, 0.5 + r * 0.28, 0.055, tintDeep);
      }
    }
  }

  const ornament = L.detail.ornamentOn ? L.detail.ornament : "none";
  if (ornament === "corner-tick") {
    const x = W - M - 0.62;
    addLine(slide, pres, x, 0.44, 0.62, 0, brandInk(), 1.1);
    addLine(slide, pres, x + 0.62, 0.44, 0, 0.62, brandInk(), 1.1);
  } else if (ornament === "edge-bar") {
    slide.addShape(pres.ShapeType.rect, {
      x: 0, y: 0, w: 0.09, h: H,
      fill: { color: hex(brandInk()) },
      line: { color: hex(brandInk()), transparency: 100 },
    });
  } else if (ornament === "grid-dots") {
    for (let r = 0; r < 2; r += 1) {
      for (let c = 0; c < 4; c += 1) {
        addDot(slide, pres, W - M - 0.9 + c * 0.24, H - 1.5 + r * 0.24, 0.05, brandInk());
      }
    }
  }
}

/** WCAG contrast + readable-ink picker for text over colour fields. */
function _lum(hexColor) {
  const h = hex(hexColor);
  const v = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255)
    .map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
}
function contrastRatio(a, b) {
  const la = _lum(a), lb = _lum(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}
/** A field must read as a field. Step down the light ramp until it separates
 *  from the page ground by at least 0.05 relative luminance; a plate that is
 *  ~the same value as the paper looks like a printing mistake, not a layer. */
function fieldColor(palette, from = 3, minDelta = 0.05) {
  const bg = (palette.roles && palette.roles.light && palette.roles.light.bg)
    || palette.light["2"] || "#FFFFFF";
  const lb = _lum(bg);
  for (let i = from; i <= 7; i++) {
    const c = palette.light[String(i)];
    if (c && Math.abs(_lum(c) - lb) >= minDelta) return c;
  }
  return palette.light["4"] || (palette.roles && palette.roles.light && palette.roles.light.surface) || bg;
}


/** Small type on a coloured ground must clear 4.5:1, not just "not invisible".
 *  A muted token on an accent field is usually 3.5–3.9:1 — readable in a
 *  mockup, a fail in the audit — so fall back to the best ink on that ground. */
function readableOn(bg, colour, extra = []) {
  if (colour && contrastRatio(colour, bg) >= 4.5) return colour;
  return pickReadable(bg, ["#0A0A0A", "#FFFFFF", ...extra]);
}

function pickReadable(bg, candidates) {
  const ranked = candidates
    .filter(Boolean)
    .map((c) => ({ c, r: contrastRatio(c, bg) }))
    .sort((x, y) => y.r - x.r);
  const best = ranked[0];
  // Nothing readable on this ground: the ground is the problem, so say it.
  if (best && best.r < 4.5) {
    noteWarning("LOW_GROUND_CONTRAST", {
      page: PAGE_CTX, bg, picked: best.c, ratio: Number(best.r.toFixed(2)),
    });
  }
  return best ? best.c : "#111111";
}

/**
 * Keep the accent when it is legible at small sizes, then walk the planned
 * fallback chain. Unlike pickReadable(), this does not jump straight to the
 * highest-contrast ink: a readable copper label should stay copper, not turn
 * black just because black scores better.
 */
function pickInk(bg, candidates, minContrast = 4.5) {
  const seen = new Set();
  const ordered = [];
  for (const c of candidates) {
    if (!c || seen.has(c)) continue;
    seen.add(c);
    ordered.push(c);
  }
  for (const c of ordered) {
    if (contrastRatio(c, bg) >= minContrast) return c;
  }
  return pickReadable(bg, ordered);
}

/**
 * Nudge a role colour toward readable ink without abandoning its hue.
 * On a light ground we darken; on a dark ground we lighten. A palette can
 * legitimately use a copper accent for large marks and still need a darker
 * copper for 9pt labels; this keeps the label copper instead of turning it
 * black.
 */
function shadeToContrast(fg, bg, minContrast = 4.5) {
  const toRgb = (c) => [0, 2, 4].map((i) => parseInt(hex(c).slice(i, i + 2), 16));
  const toHex = (rgb) => "#" + rgb.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("").toUpperCase();
  let rgb = toRgb(fg);
  // Choose the direction by measured contrast, not by a luminance cut-off:
  // saturated amber (#FCA311) sits near 0.47 luminance but black on it scores
  // 10:1 while white scores 1.9:1.
  const target = contrastRatio("#FFFFFF", bg) > contrastRatio("#000000", bg) ? 255 : 0;
  let out = toHex(rgb);
  for (let i = 0; i < 24 && contrastRatio(out, bg) < minContrast; i++) {
    rgb = rgb.map((v) => v + (target - v) * 0.12);
    out = toHex(rgb);
  }
  return out;
}

function resolveTone(palette, tone = "light") {
  if (tone === "dark") {
    const d = palette.roles.dark;
    return {
      master: "MASTER_DARK",
      bg: d.bg, surface: d.surface, text: d.text, muted: d.textMuted,
      mutedSafe: shadeToContrast(d.textMuted, d.bg),
      accent: d.accent, support: d.support || d.accent,
      label: pickInk(d.bg, [d.accent, d.borderStrong, d.textMuted, d.text]),
      line: d.border, strong: d.borderStrong,
    };
  }
  if (tone === "accent") {
    const l = palette.roles.light;
    return {
      master: "MASTER_ACCENT",
      bg: l.solid, surface: l.solid, text: l.onAccent,
      muted: l.onAccentMuted || "#3A1A0E",
      mutedSafe: shadeToContrast(l.onAccentMuted || "#3A1A0E", l.solid),
      accent: l.onAccent, support: l.onAccentMuted || l.onAccent,
      label: pickInk(l.solid, [l.onAccent, l.onAccentMuted || "#3A1A0E", "#111111"]),
      line: l.onAccent, strong: l.onAccent,
    };
  }
  const l = palette.roles.light;
  return {
    master: "MASTER_LIGHT",
    bg: l.bg, surface: l.surface, text: l.text, muted: l.textMuted,
    mutedSafe: shadeToContrast(l.textMuted, l.bg),
    accent: l.accent, support: l.support || l.accent,
    label: pickInk(l.bg, [l.accent, l.borderStrong, l.textMuted, l.text]),
    line: l.border, strong: l.borderStrong,
  };
}


// Nudge a placed box vertically until it clears every obstacle rect. placeBox
// picks the least-bad candidate; on a crowded field every candidate can still
// overlap, and a label sitting on another label is worse than one that is a
// little further from its anchor.
function clearOverlaps(box, obstacles, bounds, step = 0.12) {
  const hit = (b) => obstacles.some((o) => o.w !== undefined &&
    Math.min(b.x + b.w, o.x + o.w) - Math.max(b.x, o.x) > 0.01 &&
    Math.min(b.y + b.h, o.y + o.h) - Math.max(b.y, o.y) > 0.01);
  if (!hit(box)) return box;
  for (const dir of [1, -1]) {
    for (let i = 1; i <= 12; i += 1) {
      const moved = { ...box, y: box.y + dir * step * i };
      if (bounds && (moved.y < bounds.y || moved.y + moved.h > bounds.y + bounds.h)) break;
      if (!hit(moved)) return moved;
    }
  }
  return box;
}

function folioBox(boxH = 0.27) {
  const v = VOICE || VOICES.studio;
  if (v.pageNumber === "bc") return { x: W / 2 - 0.55, y: H - 0.36, w: 1.1, h: boxH };
  if (v.pageNumber === "bl") return { x: M, y: H - (boxH + 0.15), w: 0.95, h: boxH };
  if (v.pageNumber === "tr") return { x: W - 1.55, y: 0.33, w: 0.95, h: boxH };
  if (v.pageNumber === "side") return { x: W - 0.63, y: 2.2, w: 0.28, h: 2.6 };
  if (v.pageNumber === "big") return { x: W - 1.95, y: H - 0.86, w: 1.8, h: 0.74 };
  return { x: W - 1.55, y: H - (boxH + 0.15), w: 0.95, h: boxH };
}

function addPageNumber(slide, page, color, fontFace, total, boxH = 0.27) {
  const v = VOICE || VOICES.studio;
  const text = v.pageNumber === "big" || !total
    ? String(page).padStart(2, "0")
    : `${String(page).padStart(2, "0")} / ${String(total).padStart(2, "0")}`;
  const size = v.folioSize || 9;
  const face = v.pageNumber === "side" ? (v.mono || fontFace) : fontFace;
  let box = { x: W - 1.55, y: H - (boxH + 0.15), w: 0.95, h: boxH, align: "right", rotate: 0 };
  if (v.pageNumber === "bc") box = { x: W / 2 - 0.55, y: H - 0.36, w: 1.1, h: boxH, align: "center", rotate: 0 };
  else if (v.pageNumber === "bl") box = { x: M, y: H - (boxH + 0.15), w: 0.95, h: boxH, align: "left", rotate: 0 };
  else if (v.pageNumber === "tr") box = { x: W - 1.55, y: 0.33, w: 0.95, h: boxH, align: "right", rotate: 0 };
  else if (v.pageNumber === "side") box = { x: W - 0.63, y: 2.2, w: 0.28, h: 2.6, align: "center", rotate: 90 };
  else if (v.pageNumber === "big") box = { x: W - 1.95, y: H - 0.86, w: 1.8, h: 0.74, align: "right", rotate: 0 };
  slide.addText(text, {
    x: box.x, y: box.y, w: box.w, h: box.h,
    fontSize: size, fontFace: face, color: hex(color),
    align: box.align, margin: 0, isTextBox: true,
    objectName: "FOLIO",
    ...(box.rotate ? { rotate: box.rotate } : {}),
  });
}

function addFooter(slide, pres, spec, page, color, fontFace) {
  const v = VOICE || VOICES.studio;
  if (v.footer === "none") {
    addPageNumber(slide, page, color, fontFace);
    return;
  }
  if (v.footer === "bar") {
    slide.addShape(pres.ShapeType.rect, {
      x: 0, y: H - 0.16, w: W, h: 0.06,
      fill: { color: hex(color), transparency: 82 },
      line: { color: hex(color), transparency: 82 },
    });
    addTextSafe(slide, spec.meta.title || "", {
      x: M, y: H - 0.46, w: CONTENT_W, h: 0.22,
      fontSize: 9, minFontSize: 8, role: "footer", color, fontFace,
    });
    addPageNumber(slide, page, color, fontFace);
    return;
  }
  if (v.footer === "tick") {
    addRule(slide, pres, M, H - 0.62, 0.55, color, 0.9);
    addTextSafe(slide, spec.meta.title || "", {
      x: M + 0.7, y: H - 0.5, w: CONTENT_W - 0.7, h: 0.22,
      fontSize: 9, minFontSize: 8, role: "footer", color, fontFace,
    });
    addPageNumber(slide, page, color, fontFace);
    return;
  }
  if (v.footer === "double") {
    addRule(slide, pres, M, H - 0.66, CONTENT_W, color, 0.4);
    addRule(slide, pres, M, H - 0.60, CONTENT_W, color, 0.9);
    addTextSafe(slide, spec.meta.title || "", {
      x: M, y: H - 0.52, w: CONTENT_W, h: 0.22,
      fontSize: 9, minFontSize: 8, role: "footer", color, fontFace,
    });
    addPageNumber(slide, page, color, fontFace);
    return;
  }
  if (v.footer === "inset") {
    addRule(slide, pres, M + 0.5, H - 0.62, CONTENT_W - 1.0, color, 0.5);
    addTextSafe(slide, spec.meta.title || "", {
      x: M + 0.5, y: H - 0.52, w: CONTENT_W - 2.2, h: 0.22,
      fontSize: 9, minFontSize: 8, role: "footer", color, fontFace, align: "right",
    });
    addPageNumber(slide, page, color, fontFace);
    return;
  }
  addRule(slide, pres, M, H - 0.62, CONTENT_W, color, 0.4);
  addTextSafe(slide, spec.meta.title || "", {
    x: M, y: H - 0.5, w: CONTENT_W - 1.5, h: 0.22,
    fontSize: 9, minFontSize: 8, role: "footer", color, fontFace,
  });
  addPageNumber(slide, page, color, fontFace);
}

// ---------- validation ----------

// One entry per page type. Adding a page type means adding a renderer here
// (plus the schema and the docs table) instead of editing an allow-list and a
// dispatch switch in two places.
const PAGE_RENDERERS = {
  cover: (c) => renderCover(c.pres, c.spec, c.palette, c.fonts, c.specDir, c.skillRoot),
  "cover-type": (c) => renderCoverType(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.total),
  section: (c) => renderSection(c.pres, c.spec, c.palette, c.fonts, c.s, c.page),
  memo: (c) => renderMemo(c.pres, c.spec, c.palette, c.fonts, c.s, c.page),
  statement: (c) => renderStatement(c.pres, c.spec, c.palette, c.fonts, c.s, c.page),
  bullets: (c) => renderBullets(c.pres, c.spec, c.palette, c.fonts, c.s, c.page),
  "two-column": (c) => renderTwoColumn(c.pres, c.spec, c.palette, c.fonts, c.s, c.page),
  metrics: (c) => renderMetrics(c.pres, c.spec, c.palette, c.fonts, c.s, c.page),
  chart: (c) => renderChart(c.pres, c.spec, c.palette, c.fonts, c.s, c.page),
  table: (c) => renderTable(c.pres, c.spec, c.palette, c.fonts, c.s, c.page),
  quote: (c) => renderQuote(c.pres, c.spec, c.palette, c.fonts, c.s, c.page),
  image: (c) => renderImage(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.specDir, c.skillRoot),
  closing: (c) => renderClosing(c.pres, c.spec, c.palette, c.fonts, c.s, c.page),
  poster: (c) => renderPoster(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.total),
  editorial: (c) => renderEditorial(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.total),
  timeline: (c) => renderTimeline(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.total),
  contents: (c) => renderContents(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.total),
  linework: (c) => renderLinework(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.total),
  display: (c) => renderDisplay(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.total),
  matrix: (c) => renderMatrix(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.total),
  ledger: (c) => renderLedger(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.total),
  stage: (c) => renderStage(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.total),
  panel: (c) => renderPanel(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.total),
  zine: (c) => renderZine(c.pres, c.spec, c.palette, c.fonts, c.s, c.page, c.total),
};

const ALLOWED_TYPES = new Set(Object.keys(PAGE_RENDERERS));

const IMAGE_SOURCE_TYPES = new Set([
  "client-owned", "commissioned", "licensed", "public-domain", "ai-concept",
  "editorial", "procedural", "placeholder",
]);

const FRAMEWORKS = new Set([
  "consulting-issue", "investment-memo", "clinical-pathway", "academic-poster",
  "agency-case", "editorial-feature", "photo-essay", "product-launch",
  "data-story", "policy-brief", "architecture-review", "workshop",
]);

const SUBJECTS = new Set([
  "food", "beverage", "agriculture", "hospitality", "travel", "culture",
  "retail", "fashion", "beauty", "sports", "gaming", "automotive",
  "technology", "finance", "healthcare", "education", "government",
  "manufacturing", "energy", "transport", "real-estate", "nonprofit",
  "media", "consulting", "personal",
]);

function validateImageBrief(s, where) {
  if (!s.imageBrief || typeof s.imageBrief !== "object") {
    throw new Error(`${where}.imageBrief is required for image-led pages; write subject/purpose/sourceType/alt first.`);
  }
  const brief = s.imageBrief;
  for (const field of ["subject", "purpose", "sourceType", "alt"]) {
    if (!brief[field]) throw new Error(`${where}.imageBrief.${field} is required.`);
  }
  if (!IMAGE_SOURCE_TYPES.has(brief.sourceType)) {
    throw new Error(`${where}.imageBrief.sourceType must be one of: ${[...IMAGE_SOURCE_TYPES].join(", ")}.`);
  }
  if (["licensed", "public-domain", "commissioned", "procedural", "editorial"].includes(brief.sourceType) && !brief.license) {
    throw new Error(`${where}.imageBrief.license is required for sourceType "${brief.sourceType}".`);
  }
  if (["licensed", "public-domain", "editorial"].includes(brief.sourceType) && !brief.credit) {
    throw new Error(`${where}.imageBrief.credit is required for sourceType "${brief.sourceType}".`);
  }
  if (brief.sourceType === "ai-concept") {
    if (!brief.disclosure) throw new Error(`${where}.imageBrief.disclosure is required for an AI concept image.`);
    if (brief.notEvidence !== true) throw new Error(`${where}.imageBrief.notEvidence must be true for an AI concept image.`);
  }
  if (brief.sourceType === "placeholder") {
    throw new Error(`${where}.imageBrief.sourceType cannot be "placeholder" in a deliverable deck.`);
  }
}

function validateSpec(spec, ctx = {}) {
  if (!spec || typeof spec !== "object") throw new Error("Deck spec must be an object.");
  if (!spec.meta || !spec.meta.title) throw new Error("spec.meta.title is required.");
  if (!spec.theme || !spec.theme.palette) throw new Error("spec.theme.palette is required.");
  if (!Array.isArray(spec.slides) || spec.slides.length === 0) {
    throw new Error("spec.slides must be a non-empty array.");
  }
  if (spec.meta.canvas && spec.meta.canvas !== "16:9") {
    throw new Error(`spec.meta.canvas "${spec.meta.canvas}" is not supported; the renderers are 16:9 only.`);
  }
  if (spec.meta.framework && !FRAMEWORKS.has(spec.meta.framework)) {
    throw new Error(`spec.meta.framework "${spec.meta.framework}" is not one of: ${[...FRAMEWORKS].join(", ")}.`);
  }
  if (spec.meta.subject && !SUBJECTS.has(spec.meta.subject)) {
    throw new Error(`spec.meta.subject "${spec.meta.subject}" is not one of: ${[...SUBJECTS].join(", ")}.`);
  }
  if (spec.meta.colorPolicy && !["carry", "balanced", "neutral"].includes(spec.meta.colorPolicy)) {
    throw new Error(`spec.meta.colorPolicy must be carry, balanced or neutral.`);
  }
  if (spec.style && spec.style.mode && !["restrained", "expressive"].includes(spec.style.mode)) {
    throw new Error(`spec.style.mode must be restrained or expressive.`);
  }
  if (spec.style && spec.style.family && !FAMILY_FONTS[spec.style.family]) {
    throw new Error(`spec.style.family "${spec.style.family}" is not a known family.`);
  }

  const specDir = ctx.specDir || process.cwd();
  const skillRoot = ctx.skillRoot || path.resolve(__dirname, "..");
  const requireImageFile = (value, where, field) => {
    const resolved = resolveAsset(value, specDir, skillRoot);
    if (!resolved || !fs.existsSync(resolved)) {
      throw new Error(`${where}.${field}: image not found: ${resolved || value}. Use a real local file; missing images are not rendered as placeholders in a deliverable.`);
    }
  };

  spec.slides.forEach((s, i) => {
    const where = `slides[${i}]`;
    if (!s || !ALLOWED_TYPES.has(s.type)) {
      throw new Error(`${where}.type is missing or unsupported: ${s && s.type}`);
    }
    const require = (field) => {
      if (s[field] === undefined || s[field] === null || s[field] === "") {
        throw new Error(`${where}.${field} is required for type "${s.type}".`);
      }
    };
    switch (s.type) {
      case "cover":
      case "cover-type":
      case "section":
      case "statement":
      case "bullets":
      case "two-column":
      case "memo":
      case "metrics":
      case "chart":
      case "table":
      case "closing":
      case "poster":
      case "editorial":
      case "linework":
        require("title");
        break;
      case "matrix":
        require("title");
        if (!Array.isArray(s.quadrants) || s.quadrants.length !== 4) {
          throw new Error(`${where}.quadrants must contain exactly 4 items for type "matrix".`);
        }
        if (!s.axes || !s.axes.x || !s.axes.y) {
          throw new Error(`${where}.axes.x and .axes.y are required for type "matrix"; a quadrant page without named axes is a card wall.`);
        }
        break;
      case "ledger":
        require("title");
        if (!Array.isArray(s.ledgerRows || s.rows) || (s.ledgerRows || s.rows).length < 3 || (s.ledgerRows || s.rows).length > 10) {
          throw new Error(`${where}.ledgerRows must contain 3–10 items for type "ledger".`);
        }
        break;
      case "stage":
        if (!s.object || String(s.object).length > 4) {
          throw new Error(`${where}.object is required for type "stage" and must be 1–4 characters.`);
        }
        break;
      case "panel":
        require("title");
        if (!Array.isArray(s.points) || s.points.length < 1 || s.points.length > 4) {
          throw new Error(`${where}.points must contain 1–4 items for type "panel".`);
        }
        break;
      case "zine":
        require("title");
        break;
      case "display":
        if (!Array.isArray(s.lines) || s.lines.length < 1 || s.lines.length > 5) {
          throw new Error(`${where}.lines must contain 1–5 lines for type "display".`);
        }
        s.lines.forEach((ln, j) => {
          const text = typeof ln === "string" ? ln : (ln && ln.text);
          if (typeof text !== "string" || !text.trim()) {
            throw new Error(`${where}.lines[${j}].text is required and must be non-empty.`);
          }
        });
        break;
      case "contents":
        require("title");
        if (!Array.isArray(s.sections) || s.sections.length < 3 || s.sections.length > 5) {
          throw new Error(`${where}.sections must contain 3–5 items for type "contents".`);
        }
        s.sections.forEach((section, j) => {
          if (!section || !section.title) {
            throw new Error(`${where}.sections[${j}].title is required.`);
          }
        });
        break;
      case "timeline":
        require("title");
        if (!Array.isArray(s.items) || s.items.length < 2 || s.items.length > 5) {
          throw new Error(`${where}.items must contain 2–5 items for type "timeline".`);
        }
        break;
      case "quote":
        require("quote");
        break;
      case "image":
        validateImageBrief(s, where);
        if (s.variant === "diptych") {
          if (!Array.isArray(s.images) || s.images.length !== 2) {
            throw new Error(`${where}.images must contain exactly 2 items for variant "diptych".`);
          }
          s.images.forEach((img, j) => requireImageFile(img, where, `images[${j}]`));
        } else {
          require("image");
          requireImageFile(s.image, where, "image");
        }
        break;
      default:
        break;
    }
    if (s.type === "cover" && s.variant === "image") {
      require("image");
      validateImageBrief(s, where);
      requireImageFile(s.image, where, "image");
      if (s.layout && !["full", "split"].includes(s.layout)) {
        throw new Error(`${where}.layout must be "full" or "split".`);
      }
      if (s.textSide && !["left", "right"].includes(s.textSide)) {
        throw new Error(`${where}.textSide must be "left" or "right".`);
      }
    }
    if (s.type === "bullets") {
      if (!Array.isArray(s.bullets)) throw new Error(`${where}.bullets must be an array.`);
      if (s.bullets.length < 1 || s.bullets.length > 5) {
        throw new Error(`${where}.bullets must contain 1–5 items; do not let the renderer silently drop the rest.`);
      }
    }
    if (s.type === "two-column") {
      if (!s.left || !s.right) throw new Error(`${where}.left and ${where}.right are required.`);
      for (const side of ["left", "right"]) {
        const bullets = s[side].bullets || [];
        if (bullets.length > 3) {
          throw new Error(`${where}.${side}.bullets must contain at most 3 items; split the page instead of truncating.`);
        }
      }
    }
    if (s.type === "memo" && (!Array.isArray(s.rows) || s.rows.length < 2)) {
      throw new Error(`${where}.rows must contain at least 2 items.`);
    }
    if (s.type === "memo" && s.rows.length > 5) {
      throw new Error(`${where}.rows must contain at most 5 items; split into two memos instead of truncating.`);
    }
    if (s.type === "memo" && s.rows.some((r) => !r || !r.label || !r.text)) {
      throw new Error(`${where}.rows: every memo row needs label and text.`);
    }
    if (s.type === "metrics" && (!Array.isArray(s.metrics) || s.metrics.length < 2)) {
      throw new Error(`${where}.metrics must contain 2–4 items.`);
    }
    if (s.type === "metrics" && s.metrics.length > 4) {
      throw new Error(`${where}.metrics must contain at most 4 items; split instead of truncating.`);
    }
    if (s.type === "chart" && (!s.chart || !Array.isArray(s.chart.series))) {
      throw new Error(`${where}.chart.series must be an array.`);
    }
    if (s.type === "table") {
      if (!Array.isArray(s.headers) || !Array.isArray(s.rows)) {
        throw new Error(`${where}.headers and ${where}.rows must be arrays.`);
      }
      if (s.headers.length < 1 || s.headers.length > 5) {
        throw new Error(`${where}.headers must contain 1–5 columns.`);
      }
      if (s.rows.length < 1 || s.rows.length > 6) {
        throw new Error(`${where}.rows must contain 1–6 rows; split the table instead of truncating.`);
      }
      s.rows.forEach((row, j) => {
        if (!Array.isArray(row) || row.length !== s.headers.length) {
          throw new Error(`${where}.rows[${j}] must contain exactly ${s.headers.length} cells to match headers; ragged tables hide missing data.`);
        }
      });
      if (!s.source) throw new Error(`${where}.source is required for a table page.`);
    }
    if (s.type === "editorial" && Array.isArray(s.points) && s.points.length > 3) {
      throw new Error(`${where}.points must contain at most 3 items; do not let the renderer truncate them.`);
    }
    if (s.type === "linework") {
      const lw = s.linework || {};
      const validPoint = (p, label) => {
        if (!p || !Number.isFinite(Number(p.x)) || !Number.isFinite(Number(p.y))) {
          throw new Error(`${where}.${label} points need numeric x/y.`);
        }
        if (Number(p.x) < 0 || Number(p.x) > 1 || Number(p.y) < 0 || Number(p.y) > 1) {
          throw new Error(`${where}.${label} points must stay within 0–1.`);
        }
      };
      if (!["route", "contour"].includes(lw.mode)) {
        throw new Error(`${where}.linework.mode must be "route" or "contour".`);
      }
      if (lw.mode === "route") {
        if (!Array.isArray(lw.points) || lw.points.length < 2 || lw.points.length > 8) {
          throw new Error(`${where}.linework.points must contain 2–8 points for mode "route".`);
        }
        lw.points.forEach((p, j) => validPoint(p, `linework.points[${j}]`));
      } else {
        if (!Array.isArray(lw.paths) || lw.paths.length < 1 || lw.paths.length > 4) {
          throw new Error(`${where}.linework.paths must contain 1–4 paths for mode "contour".`);
        }
        lw.paths.forEach((path, j) => {
          if (!Array.isArray(path.points) || path.points.length < 3 || path.points.length > 10) {
            throw new Error(`${where}.linework.paths[${j}].points must contain 3–10 points.`);
          }
          path.points.forEach((p, k) => validPoint(p, `linework.paths[${j}].points[${k}]`));
        });
      }
      if (lw.annotations && (!Array.isArray(lw.annotations) || lw.annotations.length > 3)) {
        throw new Error(`${where}.linework.annotations must be an array of at most 3 items.`);
      }
    }
    if (s.type === "chart") {
      const c = s.chart || {};
      if (!Array.isArray(c.categories) || c.categories.length < 1 || c.categories.length > 8) {
        throw new Error(`${where}.chart.categories must contain 1–8 items.`);
      }
      if (c.series.length < 1 || c.series.length > 3) {
        throw new Error(`${where}.chart.series must contain 1–3 series.`);
      }
      c.series.forEach((series, j) => {
        if (!Array.isArray(series.values) || series.values.length !== c.categories.length) {
          throw new Error(`${where}.chart.series[${j}].values must match categories length.`);
        }
      });
      if (!c.unit || !c.source) {
        throw new Error(`${where}.chart.unit and ${where}.chart.source are required; an unsourced number is not evidence.`);
      }
      if (c.annotations && (!Array.isArray(c.annotations) || c.annotations.length > 3)) {
        throw new Error(`${where}.chart.annotations must be an array of at most 3 items.`);
      }
      const t = String(c.type || "bar").toLowerCase();
      if ((t === "pie" || t === "doughnut" || t === "donut") && c.series.length !== 1) {
        throw new Error(`${where}.chart.series must contain exactly 1 series for a pie/doughnut chart.`);
      }
      if ((t === "pie" || t === "doughnut" || t === "donut") && c.categories.length > 5) {
        throw new Error(`${where}.chart.categories must be 5 or fewer for a pie/doughnut chart.`);
      }
    }
  });
}

// ---------- page renderers ----------

function imageCredit(s) {
  return s.credit || (s.imageBrief && s.imageBrief.credit) || "";
}

function imageAlt(s, fallback = "") {
  return (s.imageBrief && s.imageBrief.alt) || s.caption || fallback || "";
}

function addScrim(slide, pres, color, opacity, x = 0, y = 0, w = W, h = H) {
  const scrim = Math.max(0, Math.min(0.92, Number(opacity)));
  if (!scrim) return;
  slide.addShape(pres.ShapeType.rect, {
    x, y, w, h,
    fill: { color: hex(color), transparency: Math.round((1 - scrim) * 100) },
    line: { color: hex(color), transparency: 100 },
  });
}

function addCoverText(slide, s, spec, fonts, dark, opts = {}) {
  const {
    x = M + 0.2,
    w = 8.2,
    kickerY = 1.2,
    titleY = 1.65,
    titleH = 2.35,
    titleSize = 58,
    titleMin = 38,
    subtitleY = 4.35,
    subtitleW = 6.4,
    noteY = 6.55,
    noteW = 5.6,
    align = "left",
  } = opts;

  addTextSafe(slide, s.kicker || spec.meta.subtitle || "", {
    role: "kicker",
    x, y: kickerY, w, h: 0.3,
    fontSize: 11, minFontSize: 9, color: dark.textMuted,
    fontFace: fonts.body, charSpacing: 2, bold: true, align,
  });

  addTitle(slide, s.title || spec.meta.title, {
    x, y: titleY, w, h: titleH,
    fontSize: titleSize, minFontSize: titleMin, color: dark.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.05, align,
  });

  addTextSafe(slide, s.subtitle || spec.meta.author || "", {
    x, y: subtitleY, w: subtitleW, h: 0.7,
    fontSize: 16, minFontSize: 11, color: dark.textMuted,
    fontFace: fonts.body, lineHeight: 1.5, align,
  });

  addTextSafe(slide, s.note || "", {
    x, y: noteY, w: noteW, h: 0.3,
    fontSize: 10, minFontSize: 9, color: dark.textMuted,
    fontFace: fonts.body, align,
  });
}

function renderImageCover(pres, spec, palette, fonts, s, specDir, skillRoot) {
  const dark = palette.roles.dark;
  const panelIsPaper = s.panel === "paper" && s.layout === "split";
  const panelTone = panelIsPaper ? palette.roles.light : dark;
  const slide = pres.addSlide({ masterName: panelIsPaper ? "MASTER_LIGHT" : "MASTER_DARK" });
  const imgPath = resolveAsset(s.image, specDir, skillRoot);
  const layout = s.layout === "split" ? "split" : "full";
  const textSide = s.textSide === "right" ? "right" : "left";
  const hasImage = imgPath && fs.existsSync(imgPath);

  if (layout === "split") {
    const imageX = textSide === "left" ? 6.35 : 0;
    const panelX = textSide === "left" ? 0 : 7.0;
    const panelW = textSide === "left" ? 6.35 : 6.333;

    slide.addShape(pres.ShapeType.rect, {
      x: panelX, y: 0, w: panelW, h: H,
      fill: { color: hex(panelTone.bg) },
      line: { color: hex(panelTone.bg), transparency: 100 },
    });

    if (hasImage) {
      slide.addImage({
        path: imgPath,
        x: imageX, y: 0, w: 6.983, h: H,
        sizing: { type: "cover", w: 6.983, h: H },
        altText: imageAlt(s, s.title),
      });
    } else {
      slide.addShape(pres.ShapeType.rect, {
        x: imageX, y: 0, w: 6.983, h: H,
        fill: { color: hex(dark.surface) },
        line: { color: hex(dark.border), width: 0.5 },
      });
      addTextSafe(slide, "图片占位：替换为已授权素材", {
        x: imageX, y: H / 2 - 0.2, w: 6.983, h: 0.4,
        fontSize: 13, color: dark.textMuted, fontFace: fonts.body, align: "center",
      });
    }

    const tx = textSide === "left" ? M + 0.2 : 7.55;
    addCoverText(slide, s, spec, fonts, panelTone, {
      x: tx, w: 4.95,
      kickerY: 1.05, titleY: 1.58, titleH: 2.65, titleSize: 52, titleMin: 36,
      subtitleY: 4.68, subtitleW: 4.85,
      noteY: 6.55, noteW: 4.55,
    });

    addTextSafe(slide, imageCredit(s), {
      x: tx, y: H - 0.55, w: 4.9, h: 0.25,
      fontSize: 8, minFontSize: 8, color: panelTone.textMuted,
      fontFace: fonts.body,
    });
  } else {
    if (hasImage) {
      slide.addImage({
        path: imgPath,
        x: 0, y: 0, w: W, h: H,
        sizing: { type: "cover", w: W, h: H },
        altText: imageAlt(s, s.title),
      });
    } else {
      slide.addShape(pres.ShapeType.rect, {
        x: 0, y: 0, w: W, h: H,
        fill: { color: hex(dark.surface) },
        line: { color: hex(dark.border), width: 0.5 },
      });
      addTextSafe(slide, "图片占位：替换为已授权素材", {
        x: M, y: H / 2 - 0.2, w: CONTENT_W, h: 0.4,
        fontSize: 14, color: dark.textMuted, fontFace: fonts.body, align: "center",
      });
    }

    addScrim(slide, pres, s.scrimColor || dark.bg, s.scrim === undefined ? 0.5 : s.scrim);

    if (s.textPosition === "bottom") {
      addCoverText(slide, s, spec, fonts, dark, {
        x: M + 0.2, w: 8.3,
        kickerY: 3.52, titleY: 3.92, titleH: 1.82, titleSize: 56, titleMin: 38,
        subtitleY: 5.78, subtitleW: 6.3,
        noteY: 6.55, noteW: 6.0,
      });
    } else {
      addCoverText(slide, s, spec, fonts, dark, {
        x: M + 0.2, w: 8.3,
        kickerY: 1.18, titleY: 1.6, titleH: 2.4, titleSize: 58, titleMin: 38,
        subtitleY: 4.3, subtitleW: 6.4,
        noteY: 6.55, noteW: 6.0,
      });
    }

    addTextSafe(slide, imageCredit(s), {
      x: W - 4.1, y: H - 0.5, w: 3.4, h: 0.25,
      fontSize: 8, minFontSize: 8, color: dark.textMuted,
      fontFace: fonts.body, align: "right",
    });
  }

  slide.addNotes(s.notes || "封面：先让图片承担一个判断，再让标题补上那句话。");
}

function renderCover(pres, spec, palette, fonts, specDir, skillRoot) {
  const dark = palette.roles.dark;
  const s = spec.slides[0];

  if (s.variant === "image") {
    renderImageCover(pres, spec, palette, fonts, s, specDir, skillRoot);
    return;
  }

  const slide = pres.addSlide({ masterName: "MASTER_DARK" });

  addTextSafe(slide, s.kicker || spec.meta.subtitle || "", {
    role: "kicker",
    x: M + 0.2, y: 1.25, w: 8, h: 0.3,
    fontSize: 11, minFontSize: 9, color: dark.textMuted,
    fontFace: fonts.body, charSpacing: 2, bold: true,
  });

  addTitle(slide, s.title || spec.meta.title, {
    x: M + 0.2, y: 1.72, w: 10.9, h: 2.25,
    fontSize: 62, minFontSize: 40, color: dark.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.05,
    highlight: s.highlight,
  });

  addTextSafe(slide, s.subtitle || spec.meta.author || "", {
    x: M + 0.2, y: 4.28, w: 8.4, h: 0.6,
    fontSize: 16, minFontSize: 11, color: dark.textMuted,
    fontFace: fonts.body,
  });

  addTextSafe(slide, s.note || "", {
    x: M + 0.2, y: 6.55, w: 6, h: 0.3,
    fontSize: 10, minFontSize: 9, color: dark.textMuted,
    fontFace: fonts.body,
  });

  addTextSafe(slide, "PPT AESTHETIC", {
    x: W - 3.2, y: 6.55, w: 2.5, h: 0.3,
    fontSize: 9, minFontSize: 9, color: dark.textMuted,
    fontFace: fonts.body, align: "right", charSpacing: 1.5,
  });

  if (s.motif) {
    addRoute(slide, pres, M + 0.2, s.motifY || 5.95, 3.6, dark.borderStrong, s.motif, 1.0);
  }

  slide.addNotes(s.notes || "开场：用一句话说明这场分享要解决什么问题。");
}

/**
 * Type cover: the headline is the image.
 * A 132pt display line, one accent spine, and a single subtitle. It is
 * deliberately not the `poster` skeleton (title top-left + body bottom-left):
 * here the title occupies the page and the metadata becomes a quiet footer.
 */
function renderCoverType(pres, spec, palette, fonts, s, page, total) {
  const light = palette.roles.light;
  const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });
  // A type cover is the page a reader sees first; two decks that open with the
  // same block at the same coordinates read as one template. The anchor axis
  // mirrors the stack — a centred type cover is not a thing this page type
  // does well, so `center` falls back to the left stack.
  const right = L ? L.layout.anchor === "right" : false;
  const titleW = Math.min(11.45, CONTENT_W);
  const titleX = right ? W - M - titleW : M;
  const align = right ? "right" : "left";
  // The meta line owns the opposite corner. On a wide-margin voice the old
  // fixed 8.2in subtitle box ran straight into it, so both are clamped against
  // each other instead of against a constant.
  const metaW = 3.55;
  const metaX = right ? M : W - M - metaW;
  const subX = right ? Math.max(M + metaW + 0.3, W - M - Math.min(7.6, titleW)) : M;
  const subW = right
    ? Math.max(2.4, W - M - subX)
    : Math.max(2.4, Math.min(8.2, CONTENT_W, metaX - 0.3 - M));

  addTextSafe(slide, s.kicker || spec.meta.subtitle || "", {
    role: "kicker",
    x: right ? W - M - Math.min(7.6, CONTENT_W) : M, y: 0.55, w: Math.min(7.6, CONTENT_W), h: 0.28,
    fontSize: 10, minFontSize: 9, color: light.textMuted,
    fontFace: fonts.body, bold: true, charSpacing: 1.8, align,
  });

  addTextSafe(slide, s.index || "01", {
    x: right ? M : W - M - 0.9, y: 0.55, w: 0.9, h: 0.28,
    fontSize: 10, minFontSize: 9, color: light.textMuted,
    fontFace: fonts.body, align: right ? "left" : "right", charSpacing: 1.5,
  });

  addTitle(slide, s.title || spec.meta.title, {
    x: titleX, y: 1.34, w: titleW, h: 4.05,
    fontSize: 132, minFontSize: 84, color: light.text,
    fontFace: fonts.heading, bold: true, lineHeight: 0.92,
    charSpacing: -2.0, align,
  });

  addRule(slide, pres, M, 5.68, W - 2 * M, light.borderStrong || light.border, 1.0);
  addLine(slide, pres, right ? W - M - 2.3 : M, 5.68, 2.3, 0, light.accent, 2.4);

  addTextSafe(slide, s.subtitle || "", {
    x: subX, y: 5.92, w: subW, h: 0.62,
    fontSize: 22, minFontSize: 16, color: light.text,
    fontFace: fonts.body, lineHeight: 1.3, align,
  });

  addTextSafe(slide, s.meta || spec.meta.date || "", {
    x: metaX, y: 6.00, w: metaW, h: 0.28,
    fontSize: 10, minFontSize: 9, color: light.textMuted,
    fontFace: fonts.body, align: right ? "left" : "right", charSpacing: 1.1,
  });

  addTextSafe(slide, s.note || "", {
    x: subX, y: 6.70, w: Math.min(8.0, subW), h: 0.25,
    fontSize: 9, minFontSize: 9, color: light.textMuted,
    fontFace: fonts.body, align,
  });

  slide.addNotes(s.notes || "字体封面：标题承担图像，副标题只补一句判断。");
}

function renderStatement(pres, spec, palette, fonts, s, page) {
  const dark = s.tone === "dark";
  const light = dark ? palette.roles.dark : palette.roles.light;
  const slide = pres.addSlide({ masterName: dark ? "MASTER_DARK" : "MASTER_LIGHT" });
  const anchor = L ? L.layout.anchor : "left";

  if (s.variant === "plain") {
    const A = variation.anchorGeometry(M, CONTENT_W, anchor);
    const bodyW = 4.05;
    const bodyX = anchor === "right" ? M : (anchor === "center" ? A.x : M + CONTENT_W - bodyW);
    const bodyY = anchor === "center" ? 4.35 : (s.bodyY !== undefined ? s.bodyY : 1.45);
    const bodyH = anchor === "center" ? 1.2 : 2.55;

    addTextSafe(slide, s.kicker || "THE POINT", {
      role: "kicker",
      x: A.x, y: 0.58, w: Math.min(5, A.w), h: 0.25,
      fontSize: 10, minFontSize: 9, color: light.textMuted,
      fontFace: fonts.body, bold: false, align: A.align,
    });

    // Title and body share the row; whichever side the body takes, the title
    // box stops 0.3in short of it. A fixed 7.5in title overlapped the body
    // column on every wide-margin voice.
    const titleX = anchor === "right" ? Math.max(A.x, M + bodyW + 0.3) : A.x;
    const titleW = anchor === "center"
      ? A.w
      : Math.max(2.6, Math.min(7.5, (anchor === "right" ? W - M : bodyX) - 0.3 - titleX));
    addTitle(slide, s.title, {
      x: titleX, y: 1.25, w: titleW, h: anchor === "center" ? 2.9 : 3.0,
      fontSize: 48, minFontSize: 28, color: light.text,
      fontFace: fonts.heading, bold: true, lineHeight: 1.12,
      align: A.align,
      highlight: s.highlight,
    });

    addTextSafe(slide, s.body || "", {
      x: bodyX, y: bodyY, w: anchor === "center" ? A.w : bodyW, h: bodyH,
      fontSize: 15, minFontSize: 11, color: light.textMuted,
      fontFace: fonts.body, lineHeight: 1.55, align: anchor === "center" ? "center" : "left",
    });

    addTextSafe(slide, s.note || "", {
      x: A.x, y: 6.32, w: Math.min(7.2, A.w), h: 0.3,
      fontSize: 10, minFontSize: 9, color: light.textMuted,
      fontFace: fonts.body, align: A.align,
    });

    if (s.motif) {
      addRoute(
        slide, pres,
        anchor === "right" ? W - M - 7.0 : (anchor === "center" ? A.x : M),
        s.motifY || 4.92, anchor === "center" ? A.w : 7.0,
        light.borderStrong, s.motif, 1.1,
      );
    }

    addPageNumber(slide, page, light.textMuted, fonts.body);
    slide.addNotes(s.notes || "这一页只讲一个判断，不要补充第二个观点。");
    return;
  }

  // Ghost number as the repeated motif. On a right-anchored deck the ghost
  // moves to the left edge and the type flips with it, so the same page type
  // does not always read "big number on the right".
  const ghostLeft = anchor === "right";
  slide.addText(s.number || "01", {
    x: ghostLeft ? M : 9.0, y: 1.55, w: 3.6, h: 3.2,
    fontSize: 200, fontFace: fonts.heading, bold: true,
    color: hex(palette.light["3"]), align: ghostLeft ? "left" : "right", margin: 0,
    isTextBox: true,
  });

  addTitle(slide, s.title, {
    x: ghostLeft ? W - M - 8.0 : M, y: 1.55, w: 8.0, h: 1.9,
    fontSize: 42, minFontSize: 28, color: light.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.15,
    align: ghostLeft ? "right" : "left",
  });

  addTextSafe(slide, s.body || "", {
    x: ghostLeft ? W - M - 7.2 : M, y: 3.8, w: 7.2, h: 1.5,
    fontSize: 20, minFontSize: 14, color: light.textMuted,
    fontFace: fonts.body, lineHeight: 1.45,
    align: ghostLeft ? "right" : "left",
  });

  addTextSafe(slide, s.kicker || "THE POINT", {
    role: "kicker",
    x: ghostLeft ? W - M - 5 : M, y: 0.62, w: 5, h: 0.25,
    fontSize: 10, minFontSize: 9, color: light.textMuted,
    fontFace: fonts.body, charSpacing: 2, bold: true,
    align: ghostLeft ? "right" : "left",
  });

  addFooter(slide, pres, spec, page, light.textMuted, fonts.body);
  slide.addNotes(s.notes || "这一页只讲一个判断，不要补充第二个观点。");
}

function renderSection(pres, spec, palette, fonts, s, page) {
  const dark = palette.roles.dark;
  const slide = pres.addSlide({ masterName: "MASTER_DARK" });
  const anchor = L ? L.layout.anchor : "left";
  const A = variation.anchorGeometry(M, CONTENT_W, anchor);

  addTextSafe(slide, s.number || String(page).padStart(2, "0"), {
    x: A.x, y: 0.75, w: Math.min(4.2, A.w), h: 2.3,
    fontSize: 132, minFontSize: 80, color: dark.accent,
    fontFace: fonts.heading, bold: true, lineHeight: 1.0, align: A.align,
  });

  addTitle(slide, s.title, {
    x: A.x, y: 3.25, w: A.w, h: 0.95,
    fontSize: 46, minFontSize: 32, color: dark.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.1, align: A.align,
  });

  addTextSafe(slide, s.subtitle || "", {
    x: A.x, y: 4.25, w: Math.min(8.4, A.w), h: 0.7,
    fontSize: 17, minFontSize: 12, color: dark.textMuted,
    fontFace: fonts.body, align: A.align,
  });

  // Section pages carry no folio, so this corner label must not be squeezed by
  // the reservation for a page number that is not on the page.
  addTextSafe(slide, "SECTION", {
    x: W - 1.75, y: H - 0.5, w: 1.05, h: 0.22,
    fontSize: 8, minFontSize: 8, color: dark.textMuted,
    fontFace: fonts.body, align: "right", charSpacing: 1.5,
    noFolioReserve: true,
  });

  slide.addNotes(s.notes || `章节页：用一句话说明这一部分要回答的问题。`);
}

function renderBullets(pres, spec, palette, fonts, s, page) {
  const light = palette.roles.light;
  const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });
  const lay = L ? L.layout : { titleY: 0.55, contentTop: 1.95, ratio: "5:7", align: "left", gutter: 0.48 };
  const det = L ? L.detail : { numbering: "num", divider: "rule" };

  addTitle(slide, s.title, {
    x: M, y: lay.titleY, w: CONTENT_W, h: 1.0,
    fontSize: 34, minFontSize: 24, color: light.text,
    fontFace: fonts.heading, bold: true,
  });

  const items = (s.bullets || []).slice(0, 5);
  const top = lay.contentTop;
  const rowH = Math.min(1.45, (H - top - 1.0) / Math.max(items.length, 1));
  // The skeleton used to be "number at M, text at M+0.85 w=4.9, detail at 6.15
  // w=6.0" on every deck ever built. It is now a split with a ratio, a side and
  // a gutter, so two decks with the same page type do not share a skeleton.
  const split = variation.splitGeometry(M, CONTENT_W, lay.ratio, lay.align, lay.gutter);
  const numberStyle = det.numbering;
  const numW = numberStyle === "none" ? 0 : 0.85;
  const hasDetail = items.some((it) => typeof it === "object" && it.detail);
  const textW = hasDetail ? split.primary.w - numW : CONTENT_W - numW;

  if (det.divider === "tint" && hasDetail) {
    slide.addShape(pres.ShapeType.rect, {
      x: split.secondary.x - 0.16, y: top - 0.08,
      w: split.secondary.w + 0.32, h: items.length * rowH,
      fill: { color: hex(neutralTint(2)) },
      line: { color: hex(neutralTint(2)), transparency: 100 },
    });
  }

  items.forEach((item, i) => {
    const text = typeof item === "string" ? item : item.text;
    const detail = typeof item === "object" ? item.detail : "";
    const y = top + i * rowH;

    const label = numLabel(i, numberStyle);
    if (label) {
      addTextSafe(slide, label, {
        x: M, y: y + 0.05, w: 0.6, h: 0.4,
        fontSize: 13, minFontSize: 11,
        color: pickInk(light.bg, [light.accent, light.borderStrong, light.textMuted, light.text]),
        fontFace: fonts.body, bold: true,
      });
    }

    addTextSafe(slide, text, {
      x: M + numW, y: y, w: textW, h: rowH - 0.15,
      fontSize: 24, minFontSize: 16, color: light.text,
      fontFace: fonts.heading, bold: true, lineHeight: 1.2,
    });

    if (detail) {
      addTextSafe(slide, detail, {
        x: split.secondary.x, y: y + 0.08, w: split.secondary.w, h: rowH - 0.2,
        fontSize: 15, minFontSize: 11, color: light.textMuted,
        fontFace: fonts.body, lineHeight: 1.4,
      });
    }

    if (i < items.length - 1 && det.divider === "rule") {
      addRule(slide, pres, M, y + rowH - 0.15, CONTENT_W, light.border, 0.4);
    }
  });

  addFooter(slide, pres, spec, page, light.textMuted, fonts.body);
  slide.addNotes(s.notes || "每条只留一个短句；细节放讲稿，不要堆在页面上。");
}

function renderTwoColumn(pres, spec, palette, fonts, s, page) {
  const light = palette.roles.light;
  const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });
  const lay = L ? L.layout : { titleY: 0.55, contentTop: 1.95, ratio: "5:7", align: "left", gutter: 0.48 };
  const det = L ? L.detail : { divider: "rule" };

  addTitle(slide, s.title, {
    x: M, y: lay.titleY, w: CONTENT_W, h: 1.0,
    fontSize: 34, minFontSize: 24, color: light.text,
    fontFace: fonts.heading, bold: true,
  });

  // Two answers to one question do not have to be the same width: an unequal
  // split is how a page says which side carries the weight.
  const split = variation.splitGeometry(M, CONTENT_W, lay.ratio, lay.align, lay.gutter);
  const cols = [
    { x: split.left.x, w: split.left.w },
    { x: split.right.x, w: split.right.w },
  ];
  const top = lay.contentTop;

  if (det.divider === "tint") {
    const plate = cols[0].w <= cols[1].w ? cols[0] : cols[1];
    addDividerPlate(slide, pres, plate.x - 0.26, top - 0.34, plate.w + 0.52, 4.62);
  }

  [s.left, s.right].forEach((col, idx) => {
    if (!col) return;
    const { x, w } = cols[idx];
    addTextSafe(slide, col.heading || "", {
      x, y: top, w, h: 0.55,
      fontSize: 24, minFontSize: 18, color: light.accent,
      fontFace: fonts.heading, bold: true,
    });
    addTextSafe(slide, col.body || "", {
      x, y: top + 0.7, w, h: 1.55,
      fontSize: 16, minFontSize: 12, color: light.text,
      fontFace: fonts.body, lineHeight: 1.45,
    });
    (col.bullets || []).slice(0, 3).forEach((b, i) => {
      addTextSafe(slide, `— ${b}`, {
        x, y: top + 2.27 + i * 0.5, w, h: 0.4,
        fontSize: 14, minFontSize: 11, color: light.textMuted,
        fontFace: fonts.body,
      });
    });
  });

  addDivider(
    slide, pres,
    split.left.x + split.left.w + split.gutter / 2, top + 0.05, 4.1,
    light.border, det.divider,
  );

  addFooter(slide, pres, spec, page, light.textMuted, fonts.body);
  slide.addNotes(s.notes || "对照页：左右两侧必须回答同一个问题的两种答案。");
}

/**
 * Memo: horizontal rows, not a two-column table.
 * Each row is a claim label plus a sentence; rules do the separating, so the
 * page reads like a credit memo / policy brief rather than a grid.
 */
function renderMemo(pres, spec, palette, fonts, s, page) {
  const light = palette.roles.light;
  const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });
  const lay = L ? L.layout : { titleY: 0.55, contentTop: 1.95, gutter: 0.48 };
  const det = L ? L.detail : { divider: "rule" };
  // The whole title block moves with the zone; the row block keeps its bottom
  // edge so the takeaway line never has to move.
  const dy = lay.contentTop - 1.95;

  addTextSafe(slide, s.kicker || "MEMO", {
    role: "kicker",
    x: W - 4.7, y: 1.38 + dy, w: 4.0, h: 0.22,
    fontSize: 9.5, minFontSize: 8.5, color: light.textMuted,
    fontFace: fonts.body, bold: true, charSpacing: 1.2, align: "right",
  });

  addTitle(slide, s.title, {
    x: M, y: lay.titleY, w: CONTENT_W, h: 0.62,
    fontSize: 34, minFontSize: 24, color: light.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.05,
    highlight: s.highlight,
  });

  addRule(slide, pres, M, 1.66 + dy, W - 2 * M, light.borderStrong || light.border, 2.0);

  const rows = (s.rows || []).slice(0, 5);
  const startY = 1.82 + dy;
  const endY = 5.38;
  const rowH = rows.length ? Math.min(1.18, (endY - startY) / rows.length) : 0.9;
  // Label column width rides the gutter axis: a tight memo reads as a ledger,
  // a wide one as a policy brief.
  const labelW = 1.25 + lay.gutter;
  const textX = M + labelW + 0.4;
  const textW = W - M - textX;
  // A labeled memo reads as two registers: the index and the sentence. One
  // hairline column rule does the separating job; without it this page and the
  // ledger page collapse to the same three-column skeleton.
  if (det.divider === "tint") {
    slide.addShape(pres.ShapeType.rect, {
      x: M - 0.12, y: startY - 0.06, w: labelW + 0.24, h: endY - startY + 0.06,
      fill: { color: hex(neutralTint(2)) },
      line: { color: hex(neutralTint(2)), transparency: 100 },
    });
  } else if (det.divider === "rule") {
    addLine(slide, pres, M + labelW + 0.16, startY, 0, endY - startY, light.border, 0.5);
  }
  // 9.5pt labels must clear 4.5:1. Some palettes use a light copper accent
  // for large marks; that accent is not automatically readable at label size.
  // Walk accent → strong border → muted → body ink, keeping the accent when
  // it is legible instead of always collapsing to black.
  const labelInk = pickInk(light.bg, [light.accent, light.borderStrong, light.textMuted, light.text]);

  rows.forEach((r, i) => {
    const y = startY + i * rowH;
    addTextSafe(slide, r.label || "", {
      x: M, y: y + 0.04, w: labelW, h: 0.28,
      fontSize: 9.5, minFontSize: 8.5, color: labelInk,
      fontFace: fonts.body, bold: true, charSpacing: 1.3,
    });
    addTextSafe(slide, r.text || "", {
      x: textX, y: y - 0.02, w: textW, h: rowH - 0.12,
      fontSize: 16.5, minFontSize: 11.5, color: light.text,
      fontFace: fonts.body, lineHeight: 1.38,
    });
    if (det.divider === "rule" || det.divider === "tint") {
      addRule(slide, pres, M, y + rowH - 0.10, W - 2 * M, light.border, 0.45);
    }
  });

  if (s.takeaway) {
    addLine(slide, pres, M, 5.76, 0.55, 0, light.accent, 2.2);
    addTextSafe(slide, s.takeaway, {
      x: M + 0.82, y: 5.63, w: 9.8, h: 0.34,
      fontSize: 14.5, minFontSize: 11, color: light.text,
      fontFace: fonts.body, bold: true,
    });
  }

  addFooter(slide, pres, spec, page, light.textMuted, fonts.body);
  slide.addNotes(s.notes || "备忘录页：每一行是一个判断，不是一张表格。");
}

function renderMetrics(pres, spec, palette, fonts, s, page) {
  const light = palette.roles.light;
  const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });
  const lay = L ? L.layout : { titleY: 0.55, contentTop: 1.95, ratio: "5:7", align: "left", gutter: 0.48 };
  const det = L ? L.detail : { divider: "rule" };
  const top = lay.contentTop;

  addTitle(slide, s.title, {
    x: M, y: lay.titleY, w: CONTENT_W, h: 1.0,
    fontSize: 38, minFontSize: 24, color: light.text,
    fontFace: fonts.heading, bold: true,
    highlight: s.highlight,
  });

  const metrics = (s.metrics || []).slice(0, 4);

  if (s.variant === "asymmetric" && metrics.length >= 2) {
    const first = metrics[0];
    const rest = metrics.slice(1, 3);
    // The hero number used to sit at a fixed 5.35in on the left with the rest
    // at 6.75in on the right. The split now decides both the widths and which
    // side the hero takes.
    const split = variation.splitGeometry(M, CONTENT_W, lay.ratio, lay.align, lay.gutter);
    const p = split.primary;
    const q = split.secondary;
    if (det.divider === "tint") addDividerPlate(slide, pres, q.x - 0.3, top - 0.4, q.w + 0.6, 3.5);

    addTextSafe(slide, first.value, {
      x: p.x, y: top - 0.2, w: p.w, h: 1.8,
      fontSize: 118, minFontSize: 58, color: light.accent,
      fontFace: fonts.heading, bold: true, lineHeight: 0.98,
      align: lay.align === "right" ? "right" : "left",
    });
    addTextSafe(slide, first.label || "", {
      x: p.x, y: top + 1.77, w: p.w - 0.15, h: 0.45,
      fontSize: 16, minFontSize: 13, color: light.text,
      fontFace: fonts.body, bold: true,
    });
    addTextSafe(slide, first.note || "", {
      x: p.x, y: top + 2.27, w: p.w - 0.4, h: 0.55,
      fontSize: 11, minFontSize: 9, color: light.textMuted,
      fontFace: fonts.body, lineHeight: 1.4,
    });

    addDivider(slide, pres, q.x - split.gutter / 2, top - 0.05, 3.1, light.border, det.divider);

    // The secondary column is indented by 0.5in, so nothing inside it may be
    // wider than q.w - 0.5 — the old widths ran past the content edge on any
    // narrow split. Value / label / note also get real vertical air: at 44pt
    // the value's box used to end 0.03in below the label's top.
    const innerX = q.x + 0.5;
    const innerW = Math.max(1.6, q.w - 0.5);
    rest.forEach((m, i) => {
      const y = top - 0.15 + i * 1.75;
      addTextSafe(slide, m.value, {
        x: innerX, y, w: innerW, h: 0.82,
        fontSize: 44, minFontSize: 28, color: light.accent,
        fontFace: fonts.heading, bold: true, lineHeight: 1.0,
      });
      addTextSafe(slide, m.label || "", {
        x: innerX, y: snapUp(y + 0.88), w: Math.max(1.6, innerW - 0.1), h: 0.35,
        fontSize: 16, minFontSize: 11, color: light.text,
        fontFace: fonts.body, bold: true,
      });
      addTextSafe(slide, m.note || "", {
        x: innerX, y: snapUp(y + 1.24), w: Math.max(1.6, innerW - 0.2), h: 0.35,
        fontSize: 10, minFontSize: 8, color: light.textMuted,
        fontFace: fonts.body,
      });
    });

    addTextSafe(slide, s.takeaway || "", {
      x: M, y: 5.55, w: CONTENT_W, h: 0.6,
      fontSize: 15, minFontSize: 11, color: light.textMuted,
      fontFace: fonts.body, lineHeight: 1.4,
    });

    addFooter(slide, pres, spec, page, light.textMuted, fonts.body);
    slide.addNotes(s.notes || "数字页：先讲结论，再解释数字的口径和来源。");
    return;
  }

  // A KPI row keeps equal columns — that is what a row of numbers means — but
  // the gutter, the vertical position and the alignment are no longer constants.
  const gap = 0.1 + lay.gutter;
  const colW = (CONTENT_W - gap * (metrics.length - 1)) / Math.max(metrics.length, 1);
  const align = lay.align === "right" ? "right" : "left";

  metrics.forEach((m, i) => {
    const x = M + i * (colW + gap);
    addTextSafe(slide, m.value, {
      x, y: top + 0.2, w: colW, h: 1.25,
      fontSize: 64, minFontSize: 36, color: light.accent,
      fontFace: fonts.heading, bold: true, lineHeight: 1.0, align,
    });
    addTextSafe(slide, m.label || "", {
      x, y: top + 1.6, w: colW, h: 0.55,
      fontSize: 16, minFontSize: 12, color: light.text,
      fontFace: fonts.body, bold: true, align,
    });
    addTextSafe(slide, m.note || "", {
      x, y: top + 2.2, w: colW, h: 0.45,
      fontSize: 11, minFontSize: 9, color: light.textMuted,
      fontFace: fonts.body, align,
    });
  });

  addTextSafe(slide, s.takeaway || "", {
    x: M, y: 5.55, w: 10.8, h: 0.55,
    fontSize: 15, minFontSize: 11, color: light.textMuted,
    fontFace: fonts.body, lineHeight: 1.4,
  });

  addFooter(slide, pres, spec, page, light.textMuted, fonts.body);
  slide.addNotes(s.notes || "数字页：先讲结论，再解释数字的口径和来源。");
}

function normalizeChartType(raw) {
  const type = String(raw || "bar").toLowerCase();
  if (type === "column" || type === "histogram") return "bar";
  if (type === "donut") return "doughnut";
  if (type === "horizontalbar" || type === "horizontal-bar") return "bar";
  return ["bar", "line", "pie", "doughnut"].includes(type) ? type : "bar";
}

/**
 * Plot-area fractions, shared by the overlay math *and* the OOXML
 * `<c:manualLayout>` written in postProcess(). Because the layout is written
 * into the chart, the overlay coordinates are no longer estimates: the plot
 * box is exactly what these numbers say it is.
 */
const CHART_PLOT = {
  bar: { left: 0.06, right: 0.90, top: 0.015, bottom: 0.855 },
  line: { left: 0.06, right: 0.98, top: 0.015, bottom: 0.855 },
};

function chartPlotBox(chartX, chartY, chartW, chartH, type) {
  const f = CHART_PLOT[type] || CHART_PLOT.line;
  const left = chartX + chartW * f.left;
  const right = chartX + chartW * f.right;
  const top = chartY + chartH * f.top;
  const bottom = chartY + chartH * f.bottom;
  return { left, right, top, bottom, w: right - left, h: bottom - top };
}

const chartPatches = [];

function drawChartReference(slide, pres, light, fonts, c, geom, type, horizontal, axisMin, axisMax) {
  const rl = c.referenceLine;
  if (!rl || !Number.isFinite(Number(rl.value))) return;
  const color = rl.color || light.accent;
  const dashType = rl.dashType || "dash";
  if (type === "bar" && horizontal) {
    const x = geom.left + ((Number(rl.value) - axisMin) / (axisMax - axisMin)) * geom.w;
    addLine(slide, pres, x, geom.top, 0, geom.h, color, 0.9, { dashType });
    addTextSafe(slide, rl.label || `目标 ${rl.value}`, {
      x: Math.min(x + 0.06, geom.right - 1.8), y: geom.top - 0.27, w: 1.8, h: 0.23,
      fontSize: 8.5, minFontSize: 8, color: light.textMuted,
      fontFace: fonts.body, align: "left",
    });
  } else {
    const y = geom.bottom - ((Number(rl.value) - axisMin) / (axisMax - axisMin)) * geom.h;
    addLine(slide, pres, geom.left, y, geom.w, 0, color, 0.9, { dashType });
    addTextSafe(slide, rl.label || `目标 ${rl.value}`, {
      x: geom.left + 0.05, y: y - 0.26, w: 2.3, h: 0.23,
      fontSize: 8.5, minFontSize: 8, color: light.textMuted,
      fontFace: fonts.body, align: "left",
    });
  }
}

function drawChartAnnotations(slide, pres, light, fonts, c, geom, type, horizontal, data, axisMin, axisMax) {
  const annotations = (c.annotations || []).slice(0, 3);
  const n = (c.categories || []).length;
  annotations.forEach((a) => {
    const series = data[a.series || 0];
    if (!series) return;
    const idx = Number.isInteger(a.index) ? a.index : (c.categories || []).indexOf(a.category);
    if (idx < 0 || idx >= n) return;
    const value = Number(series.values[idx]);
    if (!Number.isFinite(value)) return;

    let px;
    let py;
    if (type === "bar" && horizontal) {
      px = geom.left + ((value - axisMin) / (axisMax - axisMin)) * geom.w;
      py = geom.top + ((idx + 0.5) / n) * geom.h;
    } else {
      px = geom.left + ((idx + 0.5) / n) * geom.w;
      py = geom.bottom - ((value - axisMin) / (axisMax - axisMin)) * geom.h;
    }

    const side = a.side || "above";
    const boxW = 2.35;
    const boxH = a.note ? 0.58 : 0.38;
    let lx = px - boxW / 2 + (a.dx || 0);
    let ly = py - boxH - 0.48 + (a.dy || 0);
    if (side === "below") ly = py + 0.34 + (a.dy || 0);
    if (side === "left") { lx = px - boxW - 0.34; ly = py - boxH / 2 + (a.dy || 0); }
    if (side === "right") { lx = px + 0.34; ly = py - boxH / 2 + (a.dy || 0); }
    lx = Math.max(0.45, Math.min(W - boxW - 0.45, lx));
    ly = Math.max(1.68, Math.min(H - boxH - 0.95, ly));

    const anchorX = side === "left" ? lx + boxW : side === "right" ? lx : lx + boxW / 2;
    const anchorY = side === "below" ? ly : ly + boxH;
    const color = a.color || light.accent;
    addLine(slide, pres, anchorX, anchorY, px - anchorX, py - anchorY, color, 0.8, { endArrowType: "triangle" });
    addDot(slide, pres, px, py, 0.085, color);
    addTextSafe(slide, a.text || "", {
      x: lx, y: ly, w: boxW, h: 0.30,
      fontSize: 12, minFontSize: 10, color: light.text,
      fontFace: fonts.body, bold: true,
    });
    addTextSafe(slide, a.note || "", {
      x: lx, y: snapUp(ly + 0.32), w: boxW, h: 0.28,
      fontSize: 9, minFontSize: 8, color: light.textMuted,
      fontFace: fonts.body,
    });
  });
}

function drawChartCenterLabel(slide, pres, light, fonts, c, chartX, chartY, chartW, chartH, type) {
  if (!c.centerLabel || !(type === "pie" || type === "doughnut")) return;
  const value = c.centerLabel.value || "";
  const label = c.centerLabel.label || "";
  const cx = chartX + chartW / 2;
  const cy = chartY + chartH / 2 - 0.12;
  addTextSafe(slide, value, {
    x: cx - 1.5, y: cy - 0.54, w: 3.0, h: 0.80,
    fontSize: 32, minFontSize: 20, color: light.text,
    fontFace: fonts.heading, bold: true, align: "center", lineHeight: 1.0,
  });
  addTextSafe(slide, label, {
    x: cx - 1.25, y: cy + 0.34, w: 2.5, h: 0.32,
    fontSize: 9, minFontSize: 8, color: light.textMuted,
    fontFace: fonts.body, align: "center",
  });
}

function renderChart(pres, spec, palette, fonts, s, page) {
  const light = palette.roles.light;
  const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });
  const c = s.chart || {};
  const type = normalizeChartType(c.type);
  const horizontal = type === "bar" && (c.variant === "horizontal" || String(c.type).toLowerCase() === "horizontalbar" || String(c.type).toLowerCase() === "horizontal-bar");
  const isPie = type === "pie" || type === "doughnut";
  const layout = c.layout === "full" ? "full" : "editorial";
  const lay = L ? L.layout : { titleY: 0.55, contentTop: 1.95, ratio: "5:7", align: "left", gutter: 0.48 };
  const dy = lay.contentTop - 1.95;
  // Editorial charts used to sit at x=M, w=8.05 with the takeaway pinned at
  // 9.15in on every deck. The split axis now decides both the widths and the
  // side the reading column takes.
  const split = variation.splitGeometry(M, CONTENT_W, lay.ratio, lay.align, lay.gutter);

  addTitle(slide, s.title, {
    x: M, y: lay.titleY, w: s.titleWidth || CONTENT_W, h: 1.0,
    fontSize: 32, minFontSize: 24, color: light.text,
    fontFace: fonts.heading, bold: true,
    highlight: s.highlight,
  });

  const chartX = layout === "full" ? M : split.primary.x;
  const chartY = 1.72 + dy * 0.5;
  const chartW = layout === "full" ? CONTENT_W : split.primary.w;
  const chartH = layout === "full" ? 3.7 : Math.min(4.55, 6.05 - chartY);

  const data = (c.series || []).map((series) => ({
    name: series.name || "",
    labels: c.categories || [],
    values: series.values || [],
  }));

  const max = Math.max(...data.flatMap((d) => d.values.map(Number)), 0);
  const axisMin = type === "bar" ? 0 : (Number(c.minValue) >= 0 ? Number(c.minValue) : 0);
  const axisMax = Number(c.maxValue) > 0 ? Number(c.maxValue) : (max > 0 ? Math.ceil(max * (c.headroom || 1.18)) : 1);
  const colors = Array.isArray(c.colors) && c.colors.length
    ? c.colors
    : [light.accent, light.support, light.strong, light.textMuted, light["7"]];

  if (data.length === 0) {
    addTextSafe(slide, "（缺少图表数据）", {
      x: chartX, y: chartY, w: chartW, h: 0.5,
      fontSize: 14, color: light.textMuted, fontFace: fonts.body,
    });
  } else {
    const cats = (c.categories || []).length;
    if (cats > 9) noteWarning("CHART_CATEGORIES", { page, categories: cats });
    const labelPt = Math.max(12, (DENSITY[DENSITY_NAME] || DENSITY.dual).chartLabel);
    // Direct labels first; a legend only when more than two series make
    // on-chart labels ambiguous (Government Analysis Function, Morningstar).
    const showLegend = c.showLegend !== undefined ? c.showLegend : (data.length > 2);
    const showValue = c.showValue !== undefined ? c.showValue : (type === "bar");
    const grid = c.grid || "hairline";
    const chartColors = isPie || data.length > 1 ? colors : [colors[0]];
    const opts = {
      x: chartX, y: chartY, w: chartW, h: chartH,
      chartColors: chartColors.map(hex),
      showTitle: false,
      altText: s.altText || `${s.title || "图表"}（原生可编辑图表）`,
      showLegend,
      legendPos: c.legendPos || (type === "line" ? "b" : "r"),
      legendFontFace: fonts.body,
      legendFontSize: labelPt,
      legendColor: hex(light.textMuted),
      showValue,
      dataLabelColor: hex(c.dataLabelColor || light.text),
      dataLabelFontFace: fonts.body,
      dataLabelFontSize: labelPt,
      dataLabelPosition: c.dataLabelPosition || (type === "bar" ? "outEnd" : type === "line" ? "t" : "outEnd"),
      catAxisLabelColor: hex(light.textMuted),
      catAxisLabelFontFace: fonts.body,
      catAxisLabelFontSize: labelPt,
      catAxisLabelRotate: 0,
      ...(cats > 5 ? { catAxisLabelFrequency: Math.ceil(cats / 5) } : {}),
      valAxisLabelColor: hex(light.textMuted),
      valAxisLabelFontFace: fonts.body,
      valAxisLabelFontSize: labelPt,
      valGridLine: grid === "none" ? { style: "none" } : { color: hex(light.border), style: "solid", size: 0.4 },
      catGridLine: { style: "none" },
      valAxisLineShow: false,
      catAxisLineShow: true,
      catAxisLineColor: hex(light.border),
      valAxisMinVal: axisMin,
      valAxisMaxVal: axisMax,
      border: { pt: 0, color: hex(light.bg) },
      fill: hex(light.bg),
      chartArea: { fill: { color: hex(light.bg) } },
      plotArea: { fill: { color: hex(light.bg) } },
    };

    if (c.dataLabelFormatCode) opts.dataLabelFormatCode = c.dataLabelFormatCode;
    if (c.majorUnit) opts.valAxisMajorUnit = Number(c.majorUnit);
    if (type === "line") {
      opts.lineSize = Number(c.lineSize) || 2.4;
      opts.lineSmooth = c.lineSmooth !== false;
      opts.lineDataSymbol = c.lineDataSymbol || "circle";
      opts.lineDataSymbolSize = 4.5;
    }
    if (type === "bar") {
      opts.barDir = horizontal ? "bar" : "col";
      opts.barGapWidthPct = c.barGapWidthPct === undefined ? 48 : Number(c.barGapWidthPct);
    }
    if (isPie) {
      opts.showLegend = c.showLegend === true;
      opts.showPercent = c.showPercent !== false;
      opts.showValue = c.showValue === true;
      opts.holeSize = Number(c.holeSize) || 58;
      opts.dataLabelPosition = "outEnd";
    }

    slide.addChart(pres.ChartType[type], data, opts);
    if (!isPie) chartPatches.push({
      slideIndex: pres.slides.length,
      frame: { x: chartX, y: chartY, w: chartW, h: chartH },
      plot: CHART_PLOT[type] || CHART_PLOT.line,
    });

    const geom = chartPlotBox(chartX, chartY, chartW, chartH, type);
    if (!isPie) {
      drawChartReference(slide, pres, light, fonts, c, geom, type, horizontal, axisMin, axisMax);
      drawChartAnnotations(slide, pres, light, fonts, c, geom, type, horizontal, data, axisMin, axisMax);
    }
    drawChartCenterLabel(slide, pres, light, fonts, c, chartX, chartY, chartW, chartH, type);
    STRUCT_REPORT.push({
      page, type: "chart", categories: (c.categories || []).length,
      series: data.length, labelPt,
    });
  }

  const takeawayX = layout === "full" ? M : split.secondary.x;
  const takeawayY = layout === "full" ? 5.62 : lay.contentTop;
  const takeawayW = layout === "full" ? CONTENT_W : split.secondary.w;
  const takeawayH = layout === "full" ? 0.62 : 2.3;
  addTextSafe(slide, s.takeaway || "", {
    x: takeawayX, y: takeawayY, w: takeawayW, h: takeawayH,
    fontSize: layout === "full" ? 18 : 19, minFontSize: 12,
    // Accent ink reads as vibration on high-chroma grounds; body ink is the
    // readable choice and the chart itself already carries the accent.
    color: light.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.3,
  });

  const sourceX = layout === "full" ? M : split.secondary.x;
  const sourceY = layout === "full" ? 6.18 : 6.0;
  const sourceW = layout === "full" ? 10.4 : split.secondary.w;
  const chartSource = String(c.source || "").replace(/^\s*来源\s*[：:]\s*/, "");
  addTextSafe(slide, chartSource ? `来源：${chartSource}` : "", {
    x: sourceX, y: sourceY, w: sourceW, h: 0.42,
    fontSize: 10, minFontSize: 8, role: "source", color: light.textMuted,
    fontFace: fonts.body,
  });

  addTextSafe(slide, c.unit ? `单位：${c.unit}` : "", {
    x: M, y: 6.45, w: 6.0, h: 0.24,
    fontSize: 8.5, minFontSize: 7.5, color: light.textMuted,
    fontFace: fonts.body,
  });

  addFooter(slide, pres, spec, page, light.textMuted, fonts.body);
  slide.addNotes(s.notes || "图表页：标题是结论；一个图只留一个标注重点；先指最高/最低点，再讲原因。");
}

function renderTable(pres, spec, palette, fonts, s, page) {
  const light = palette.roles.light;
  const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });
  const editorial = s.variant === "editorial";
  const density = DENSITY[DENSITY_NAME] || DENSITY.dual;
  const lay = L ? L.layout : { titleY: 0.55, contentTop: 1.95, gutter: 0.48 };
  const dy = lay.contentTop - 1.95;
  const tableY = 1.8 + dy;

  addTitle(slide, s.title, {
    x: M, y: lay.titleY, w: CONTENT_W, h: 1.0,
    fontSize: 32, minFontSize: 24, color: light.text,
    fontFace: fonts.heading, bold: true,
  });

  const headers = s.headers || [];
  const rows = s.rows || [];
  const colCount = Math.max(headers.length, ...rows.map((r) => r.length), 1);

  // Projection limits from WPS and Tufte: 6–8 rows × 4–5 columns; more belongs
  // in an appendix, not on one slide.
  if (rows.length > 8) noteWarning("TABLE_ROWS", { page, rows: rows.length });
  if (colCount > 5) noteWarning("TABLE_COLS", { page, cols: colCount });

  const isNumber = (v) => /^[-+]?[¥$€£]?\s?\d[\d,.]*\s?(%|pt|pp|亿|万|元|人|家|天|月|年|个|次)?$/.test(String(v).trim());
  const numericCol = Array.from({ length: colCount }, (_, i) => {
    const vals = rows.map((r) => r[i]).filter((v) => v !== undefined && String(v).trim() !== "");
    return i > 0 && vals.length > 0 && vals.filter(isNumber).length / vals.length >= 0.6;
  });

  // The label column used to be a constant 2.35in (editorial) or 34% of the
  // measure. It now rides the gutter axis, so a table in one deck is not the
  // same table as in the next.
  const firstCol = editorial
    ? CONTENT_W * (0.16 + (lay.gutter - 0.34) * 0.12)
    : CONTENT_W * (colCount > 3 ? 0.30 + (lay.gutter - 0.34) * 0.1 : 1 / colCount);
  const otherCol = (CONTENT_W - firstCol) / Math.max(colCount - 1, 1);
  const colWs = Array.from({ length: colCount }, (_, i) => (i === 0 ? firstCol : otherCol));

  const cellFloor = Math.max(11, density.tableCell);
  // Keep horizontal air between columns without adding vertical height: a
  // 0.14 in left/right margin gives a 0.28 in gutter, which stops a
  // right-aligned numeric column from colliding with the next header.
  const cellMargin = [0.05, 0.14, 0.05, 0.14];
  const measure = (pt) => {
    const headPt = Math.min(20, pt + 2);
    const headLines = Math.max(1, ...headers.map((h, i) => wrappedLines(String(h), headPt, colWs[i] - 0.30, 0.96)));
    const headerH = Math.max(0.46, headLines * (headPt / 72) * 1.26 + 0.16);
    const rowHs = rows.map((r) => {
      const lines = Math.max(1, ...Array.from({ length: colCount }, (_, i) =>
        wrappedLines(String(r[i] === undefined ? "" : r[i]), pt, colWs[i] - 0.30, 0.96)));
      return Math.max(0.44, lines * (pt / 72) * 1.26 + 0.16);
    });
    return { pt, headPt, headerH, rowHs, total: headerH + rowHs.reduce((a, b) => a + b, 0) };
  };

  const bottomLimit = s.source ? 5.92 : 6.22;
  const avail = bottomLimit - tableY - (s.takeaway ? 0.62 : 0);
  let chosen = null;
  for (let pt = Math.min(16, cellFloor + 2); pt >= cellFloor; pt -= 1) {
    const m = measure(pt);
    if (m.total <= avail) { chosen = m; break; }
  }
  if (!chosen) {
    chosen = measure(cellFloor);
    noteWarning("TABLE_OVERFLOW", {
      page,
      total: Number(chosen.total.toFixed(2)),
      avail: Number(avail.toFixed(2)),
      rows: rows.length,
      cols: colCount,
    });
  }

  const tableRows = [
    headers.map((h, i) => ({
      text: String(h),
      options: {
        bold: true,
        color: hex(editorial ? light.textMuted : light.text),
        fill: { color: hex(editorial ? light.bg : palette.light["2"]) },
        fontSize: chosen.headPt,
        fontFace: fonts.body,
        valign: "middle",
        align: numericCol[i] ? "right" : "left",
        margin: cellMargin,
      },
    })),
    ...rows.map((r) =>
      Array.from({ length: colCount }, (_, i) => ({
        text: r[i] === undefined ? "" : String(r[i]),
        options: {
          color: hex(light.text),
          bold: editorial && i === 0,
          fontSize: chosen.pt,
          fontFace: numericCol[i] ? (fonts.mono || fonts.body) : fonts.body,
          valign: "middle",
          align: numericCol[i] ? "right" : "left",
          margin: cellMargin,
        },
      }))
    ),
  ];

  // A three-line table: no grid, no vertical rules, one rule under the header
  // and one under the last row (plus the top rule). Tufte's data-ink argument
  // and the Chinese 三线表 convention point the same way.
  slide.addTable(tableRows, {
    x: M, y: tableY, w: CONTENT_W,
    colW: colWs,
    rowH: [chosen.headerH, ...chosen.rowHs],
    border: { type: "none" },
    align: "left",
    valign: "middle",
    fontFace: fonts.body,
    fontSize: chosen.pt,
    color: hex(light.text),
    autoPage: false,
  });

  const headerBottom = tableY + chosen.headerH;
  const tableBottom = tableY + chosen.total;
  addLine(slide, pres, M, tableY, CONTENT_W, 0, light.borderStrong, 1.0);
  addLine(slide, pres, M, headerBottom, CONTENT_W, 0, light.border, 0.6);
  addLine(slide, pres, M, tableBottom, CONTENT_W, 0, light.borderStrong, 1.0);
  if (editorial) {
    for (let i = 1; i < rows.length; i += 1) {
      const y = tableY + chosen.headerH + chosen.rowHs.slice(0, i).reduce((a, b) => a + b, 0);
      addLine(slide, pres, M, y, CONTENT_W, 0, light.border, 0.35);
    }
  }

  if (s.takeaway) {
    addTextSafe(slide, s.takeaway, {
      x: M, y: tableBottom + 0.24, w: CONTENT_W, h: 0.6,
      fontSize: 20, minFontSize: 15, color: light.text,
      fontFace: fonts.heading, bold: true, lineHeight: 1.15,
    });
  }

  const sourceText = String(s.source || "").replace(/^\s*来源\s*[：:]\s*/, "");
  addTextSafe(slide, sourceText ? `来源：${sourceText}` : "", {
    x: M, y: H - 0.94, w: CONTENT_W - 1.2, h: 0.3,
    fontSize: 10, minFontSize: 8, role: "source", color: light.textMuted,
    fontFace: fonts.body,
  });

  STRUCT_REPORT.push({
    page, type: "table", rows: rows.length, cols: colCount,
    cellPt: chosen.pt, headerPt: chosen.headPt,
    tableBottom: Number(tableBottom.toFixed(2)),
  });

  addFooter(slide, pres, spec, page, light.textMuted, fonts.body);
  slide.addNotes(s.notes || "表格页：只保留支撑结论的行列；其余放附录。");
}

function renderQuote(pres, spec, palette, fonts, s, page) {
  const isLight = s.surface === "paper";
  const tone = isLight ? palette.roles.light : palette.roles.dark;
  const slide = pres.addSlide({ masterName: isLight ? "MASTER_LIGHT" : "MASTER_DARK" });
  const anchor = L ? L.layout.anchor : "left";
  const A = variation.anchorGeometry(M, CONTENT_W, anchor);

  if (s.variant === "plain") {
    addTextSafe(slide, s.quote, {
      x: A.x + 0.1, y: 1.45, w: A.w - 0.2, h: 3.35,
      fontSize: 44, minFontSize: 28, color: tone.text,
      fontFace: fonts.heading, bold: false, lineHeight: 1.24, align: A.align,
    });
    addTextSafe(slide, s.attribution || "", {
      x: A.x + 0.1, y: 5.22, w: Math.min(8.4, A.w - 0.2), h: 0.4,
      fontSize: 14, minFontSize: 11, color: tone.text,
      fontFace: fonts.body, bold: true, align: A.align,
    });
    addTextSafe(slide, s.role || "", {
      x: A.x + 0.1, y: 5.64, w: Math.min(8.4, A.w - 0.2), h: 0.35,
      fontSize: 10, minFontSize: 9, color: tone.textMuted,
      fontFace: fonts.body, align: A.align,
    });
    if (s.motif) {
      addRoute(slide, pres, A.x + 0.1, s.motifY || 6.28, A.w - 0.2, tone.borderStrong, s.motif, 1.1);
    }
    addPageNumber(slide, page, tone.textMuted, fonts.body);
    slide.addNotes(s.notes || "引语页：读完停 2 秒，不要急着解释。");
    return;
  }

  const markLeft = anchor !== "right";
  slide.addText("“", {
    x: markLeft ? M - 0.15 : W - M - 1.25, y: 0.55, w: 1.4, h: 1.4,
    fontSize: 150, fontFace: fonts.heading, bold: true,
    color: hex(isLight ? palette.light["4"] : palette.dark["3"]), margin: 0, isTextBox: true,
  });

  addTextSafe(slide, s.quote, {
    x: A.x + 0.35, y: 2.05, w: A.w - 0.35, h: 2.55,
    fontSize: 40, minFontSize: 24, color: tone.text,
    fontFace: fonts.heading, lineHeight: 1.25, align: A.align,
  });

  addTextSafe(slide, s.attribution || "", {
    x: A.x + 0.35, y: 4.95, w: Math.min(7.5, A.w - 0.35), h: 0.4,
    fontSize: 15, minFontSize: 11, color: tone.textMuted,
    fontFace: fonts.body, bold: true, align: A.align,
  });

  addTextSafe(slide, s.role || "", {
    x: A.x + 0.35, y: 5.35, w: Math.min(7.5, A.w - 0.35), h: 0.35,
    fontSize: 11, minFontSize: 9, color: tone.textMuted,
    fontFace: fonts.body, align: A.align,
  });

  addPageNumber(slide, page, tone.textMuted, fonts.body);
  slide.addNotes(s.notes || "引语页：读完停 2 秒，不要急着解释。");
}

function renderImage(pres, spec, palette, fonts, s, page, specDir, skillRoot) {
  const light = palette.roles.light;
  const dark = palette.roles.dark;
  const variant = s.variant === "full" || s.variant === "diptych" ? s.variant : "content";

  if (variant === "full") {
    const slide = pres.addSlide({ masterName: "MASTER_DARK" });
    const ex = !!(spec.style && spec.style.mode === "expressive");
    const rawPath = resolveAsset(s.image, specDir, skillRoot);
    const imgPath = prepareImage(rawPath, s.treatment, specDir, { w: W, h: H });
    const hasImage = imgPath && fs.existsSync(imgPath);

    if (hasImage) {
      slide.addImage({
        path: imgPath,
        x: 0, y: 0, w: W, h: H,
        sizing: { type: "cover", w: W, h: H },
        altText: imageAlt(s, s.title),
      });
    } else {
      slide.addShape(pres.ShapeType.rect, {
        x: 0, y: 0, w: W, h: H,
        fill: { color: hex(dark.surface) },
        line: { color: hex(dark.border), width: 0.5 },
      });
    }

    addScrim(slide, pres, s.scrimColor || dark.bg, s.scrim === undefined ? 0.55 : s.scrim);

    if (s.title) {
      addTitle(slide, s.title, {
        x: M + 0.2, y: ex ? 0.5 : 0.6, w: ex ? 10.9 : 10.4, h: ex ? 1.75 : 1.35,
        fontSize: ex ? 58 : 38, minFontSize: 28, color: dark.text,
        fontFace: fonts.heading, bold: true, lineHeight: 1.08,
      });
    }

    addTextSafe(slide, [s.caption, imageCredit(s)].filter(Boolean).join("  ·  "), {
      x: M + 0.2, y: H - 0.82, w: 10.6, h: 0.26,
      fontSize: 10, minFontSize: 8, color: dark.text,
      fontFace: fonts.body,
    });

    // A photo ground has no guaranteed quiet corner. A small plate gives the
    // folio a stable ink field, and keeps a pixel audit from mistaking texture
    // for glyph overflow.
    slide.addShape(pres.ShapeType.rect, {
      x: W - 1.62, y: H - 0.56, w: 1.62, h: 0.56,
      fill: { color: hex(dark.bg), transparency: 12 },
      line: { color: hex(dark.bg), width: 0 },
    });
    addPageNumber(slide, page, dark.textMuted, fonts.body, undefined, 0.30);
    slide.addNotes(s.notes || "全幅图片页：先说图证明了什么，再说来源；不要用图填空。");
    return;
  }

  if (variant === "diptych") {
    const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });
    if (s.title) {
      addTitle(slide, s.title, {
        x: M, y: 0.58, w: CONTENT_W, h: 0.9,
        fontSize: 38, minFontSize: 24, color: light.text,
        fontFace: fonts.heading, bold: true,
      });
    }

    const images = Array.isArray(s.images) ? s.images.slice(0, 2) : [];
    const gap = 0.16;
    const frameW = (CONTENT_W - gap) / 2;
    const frameH = 4.35;
    const y = 1.62;

    images.forEach((image, i) => {
      const x = M + i * (frameW + gap);
      const rawPath = resolveAsset(image, specDir, skillRoot);
      const perImage = Array.isArray(s.treatments) ? s.treatments[i] : null;
      const imgPath = prepareImage(rawPath, perImage || s.treatment, specDir, { w: frameW, h: frameH });
      if (imgPath && fs.existsSync(imgPath)) {
        slide.addImage({
          path: imgPath,
          x, y, w: frameW, h: frameH,
          sizing: { type: "cover", w: frameW, h: frameH },
          altText: imageAlt(s, s.title),
        });
      } else {
        slide.addShape(pres.ShapeType.rect, {
          x, y, w: frameW, h: frameH,
          fill: { color: hex(palette.light["3"]) },
          line: { color: hex(light.border), width: 0.5 },
        });
      }
      const caption = (s.captions && s.captions[i]) || "";
      addTextSafe(slide, caption, {
        x, y: y + frameH + 0.12, w: frameW, h: 0.3,
        fontSize: 10, minFontSize: 8, color: light.textMuted,
        fontFace: fonts.body,
      });
    });

    addTextSafe(slide, imageCredit(s), {
      x: M, y: H - 0.95, w: 10.6, h: 0.22,
      fontSize: 9, minFontSize: 8, color: light.textMuted,
      fontFace: fonts.body,
    });

    addFooter(slide, pres, spec, page, light.textMuted, fonts.body);
    slide.addNotes(s.notes || "双联图页：两张图必须承担不同的证据，不是同一张图换角度。");
    return;
  }

  const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });

  if (s.title) {
    addTitle(slide, s.title, {
      x: M, y: 0.55, w: CONTENT_W, h: 1.0,
      fontSize: 32, minFontSize: 24, color: light.text,
      fontFace: fonts.heading, bold: true,
    });
  }

  const imgPath = resolveAsset(s.image, specDir, skillRoot);
  const y = s.title ? 1.75 : 0.9;
  const h = s.title ? 4.55 : 5.4;

  if (imgPath && fs.existsSync(imgPath)) {
    slide.addImage({
      path: imgPath,
      x: M, y, w: CONTENT_W, h,
      sizing: { type: "cover", w: CONTENT_W, h },
      altText: imageAlt(s, s.title),
    });
  } else {
    slide.addShape(pres.ShapeType.rect, {
      x: M, y, w: CONTENT_W, h,
      fill: { color: hex(palette.light["3"]) },
      line: { color: hex(light.border), width: 0.5 },
    });
    addTextSafe(slide, "图片占位：替换为已授权素材", {
      x: M, y: y + h / 2 - 0.2, w: CONTENT_W, h: 0.4,
      fontSize: 14, color: light.textMuted, fontFace: fonts.body, align: "center",
    });
  }

  addTextSafe(slide, [s.caption, imageCredit(s)].filter(Boolean).join("  ·  "), {
    x: M, y: H - 0.95, w: 10.5, h: 0.3,
    fontSize: 10, minFontSize: 8, color: light.textMuted,
    fontFace: fonts.body,
  });

  addFooter(slide, pres, spec, page, light.textMuted, fonts.body);
  slide.addNotes(s.notes || "图片页：先说图证明了什么，再说来源。");
}

function renderClosing(pres, spec, palette, fonts, s, page) {
  const isLight = s.surface === "paper";
  const tone = isLight ? palette.roles.light : palette.roles.dark;
  const slide = pres.addSlide({ masterName: isLight ? "MASTER_LIGHT" : "MASTER_DARK" });
  const anchor = L ? L.layout.anchor : "left";
  const A = variation.anchorGeometry(M, CONTENT_W, anchor);

  if (s.variant === "plain") {
    addTextSafe(slide, s.kicker || "NEXT", {
      role: "kicker",
      x: A.x, y: 0.72, w: Math.min(4, A.w), h: 0.3,
      fontSize: 10, minFontSize: 9, color: tone.textMuted,
      fontFace: fonts.body, bold: true, align: A.align,
    });
    addTitle(slide, s.title, {
      x: A.x, y: 1.35, w: Math.min(9.6, A.w), h: 2.15,
      fontSize: 54, minFontSize: 32, color: tone.text,
      fontFace: fonts.heading, bold: true, lineHeight: 1.08,
      align: A.align, highlight: s.highlight,
    });
    addTextSafe(slide, s.body || "", {
      x: A.x, y: s.bodyY !== undefined ? s.bodyY : 3.72, w: Math.min(8.2, A.w), h: 1.35,
      fontSize: 18, minFontSize: 13, color: tone.textMuted,
      fontFace: fonts.body, lineHeight: 1.5, align: A.align,
    });
    addTextSafe(slide, s.contact || "", {
      x: A.x, y: 6.35, w: Math.min(8.4, A.w), h: 0.3,
      fontSize: 10, minFontSize: 9, color: tone.textMuted,
      fontFace: fonts.mono, align: A.align,
    });
    if (s.motif) {
      addRoute(slide, pres, A.x, s.motifY || 5.72, A.w, tone.borderStrong, s.motif, 1.1);
    }
    addPageNumber(slide, page, tone.textMuted, fonts.body);
    slide.addNotes(s.notes || "结尾：给一个明确的下一步，不要只说谢谢。");
    return;
  }

  slide.addText("→", {
    x: anchor === "right" ? M : 10.5, y: 5.15, w: 1.85, h: 1.45,
    fontSize: 120, fontFace: fonts.heading, bold: false,
    color: hex(isLight ? palette.light["4"] : palette.dark["3"]), align: "center", margin: 0,
    isTextBox: true,
  });

  addTextSafe(slide, "NEXT", {
    x: A.x, y: 0.85, w: Math.min(4, A.w), h: 0.3,
    fontSize: 10, minFontSize: 9, color: tone.textMuted,
    fontFace: fonts.body, charSpacing: 2, bold: true, align: A.align,
  });

  addTitle(slide, s.title, {
    x: A.x, y: 1.55, w: Math.min(10.8, A.w), h: 1.9,
    fontSize: 48, minFontSize: 30, color: tone.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.1, align: A.align,
  });

  addTextSafe(slide, s.body || "", {
    x: A.x, y: 3.7, w: Math.min(9.2, A.w), h: 1.2,
    fontSize: 18, minFontSize: 13, color: tone.textMuted,
    fontFace: fonts.body, lineHeight: 1.45, align: A.align,
  });

  addTextSafe(slide, s.contact || "", {
    x: A.x, y: 6.55, w: Math.min(7, A.w), h: 0.3,
    fontSize: 11, minFontSize: 9, color: tone.textMuted,
    fontFace: fonts.mono, align: A.align,
  });

  addPageNumber(slide, page, tone.textMuted, fonts.body);
  slide.addNotes(s.notes || "结尾：给一个明确的下一步，不要只说谢谢。");
}

// ---------- new editorial / agency page types ----------

/**
 * Resolve a semantic colour token against the active tone. Display pages use
 * this instead of raw hex so a palette swap keeps the page coherent.
 */
function toneColor(token, tone, palette) {
  if (!token) return tone.text;
  if (String(token).startsWith("#")) return token;
  const l = palette.roles.light;
  const d = palette.roles.dark;
  const map = {
    text: tone.text,
    muted: tone.muted,
    accent: tone.accent,
    support: tone.support,
    line: tone.line,
    strong: tone.strong,
    paper: l.bg,
    ink: l.text,
    block: l.block || l.accent,
    blockAlt: l.blockAlt || l.support,
    blockThird: l.blockThird || l.support,
    signal: l.signal || l.support,
    onBlock: l.onBlock || "#FFFFFF",
    darkBlock: d.block || d.accent,
  };
  return map[token] || token;
}

function renderDisplay(pres, spec, palette, fonts, s, page, total) {
  const tone = resolveTone(palette, s.tone || "light");
  const slide = pres.addSlide({ masterName: tone.master });
  const l = palette.roles.light;
  const d = palette.roles.dark;
  const fieldInk = s.field
    ? pickReadable(toneColor(s.field.color, tone, palette), ["#0A0A0A", "#FFFFFF", tone.text])
    : null;

  // Optional full-bleed colour field behind the type.
  if (s.field) {
    slide.addShape(pres.ShapeType.rect, {
      x: s.field.x === undefined ? 0 : s.field.x,
      y: s.field.y === undefined ? 0 : s.field.y,
      w: s.field.w === undefined ? W : s.field.w,
      h: s.field.h === undefined ? H : s.field.h,
      fill: { color: hex(toneColor(s.field.color, tone, palette)) },
      line: { color: hex(toneColor(s.field.color, tone, palette)), width: 0 },
    });
  }

  // Optional hard-edged colour block (a poster device, not a rounded card).
  const blocks = Array.isArray(s.blocks) ? s.blocks : (s.block ? [s.block] : []);
  blocks.forEach((b) => {
    const fill = toneColor(b.color, tone, palette);
    slide.addShape(pres.ShapeType.rect, {
      x: b.x, y: b.y, w: b.w, h: b.h,
      fill: { color: hex(fill) },
      line: b.line ? { color: hex(toneColor(b.line, tone, palette)), width: b.lineWidth || 1 } : { color: hex(fill), width: 0 },
    });
  });

  if (s.kicker) {
    addTextSafe(slide, s.kicker, {
      role: "kicker",
      x: s.x === undefined ? M : s.x,
      y: 0.5, w: 7.0, h: 0.26,
      fontSize: 10, minFontSize: 8,
      color: readableOn(tone.bg, toneColor(s.kickerColor || "muted", tone, palette), [tone.text]),
      fontFace: fonts.body, bold: true, charSpacing: 2,
    });
  }

  const lines = (s.lines || [])
    .map((ln) => (typeof ln === "string" ? { text: ln } : ln))
    .filter((ln) => ln && typeof ln.text === "string" && ln.text !== "");
  const x = s.x === undefined ? M - 0.02 : s.x;
  const w = s.w === undefined ? CONTENT_W + 0.04 : s.w;
  const baseSize = s.size || 118;
  const lineHeight = s.lineHeight || 0.92;
  const rotate = s.rotate || 0;

  // One size for every line: shrink until the longest line fits the width.
  const probe = (size) => Math.max(...lines.map((ln) => measureText(String(ln.text), size, fonts.heading, true)));
  let size = baseSize;
  const maxW = w - 0.05;
  while (size > 28 && probe(size) > maxW) size -= 2;

  // A display page lives on scale; if fitting forces it below 60% of the
  // request, the layout is wrong, not the font. Say so instead of shipping it.
  if (lines.length && size / baseSize < 0.6) {
    noteWarning("DISPLAY_SHRINK", {
      page, requested: baseSize, actual: size,
      pct: Math.round((size / baseSize) * 100),
      text: String(lines[0].text).slice(0, 24),
    });
  }
  if (lines.length && probe(size) > maxW + 0.02) {
    noteWarning("DISPLAY_OVERFLOW", {
      page, size, width: Number(probe(size).toFixed(2)), box: Number(maxW.toFixed(2)),
      text: String(lines[0].text).slice(0, 24),
    });
  }

  let y = s.y === undefined
    ? (s.titleZone && TITLE_ZONE_Y[s.titleZone] !== undefined ? TITLE_ZONE_Y[s.titleZone] : 1.35)
    : s.y;
  lines.forEach((ln, i) => {
    const h = (size / 72) * lineHeight + 0.02;
    const token = ln.color || "text";
    const colour = toneColor(token, tone, palette);
    const isOutline = ln.style === "outline" || token === "outline";
    const fillColour = ln.fill ? toneColor(ln.fill, tone, palette) : tone.bg;
    const lineH = (size / 72) * lineHeight;

    // A line that lands on a colour block must still be readable on it.
    if (blocks.length && !isOutline) {
      const box = { x: x + (ln.dx || 0), y: y + (ln.dy || 0), w: w - (ln.dx || 0), h };
      blocks.forEach((b) => {
        const ox = Math.max(0, Math.min(box.x + box.w, b.x + b.w) - Math.max(box.x, b.x));
        const oy = Math.max(0, Math.min(box.y + box.h, b.y + b.h) - Math.max(box.y, b.y));
        if (!box.w || !box.h || (ox * oy) / (box.w * box.h) < 0.25) return;
        const ratio = contrastRatio(colour, toneColor(b.color, tone, palette));
        if (ratio < 3.0) {
          noteWarning("TEXT_ON_BLOCK", {
            page, ratio: Number(ratio.toFixed(2)), text: String(ln.text).slice(0, 20),
          });
        }
      });
    }

    addTextSafe(slide, String(ln.text), {
      x: x + (ln.dx || 0),
      y: y + (ln.dy || 0),
      w: w - (ln.dx || 0),
      h: h,
      fontSize: size,
      minFontSize: 22,
      role: "display",
      lineHeight,
      color: isOutline ? fillColour : colour,
      fontFace: fonts.heading,
      bold: ln.weight === "regular" ? false : true,
      italic: !!ln.italic,
      align: s.align || "left",
      charSpacing: s.tracking === undefined ? -1.2 : s.tracking,
      outline: isOutline ? { size: ln.stroke || 3.2, color: colour } : undefined,
      rotate,
      shapeName: i === 0 ? "TITLE" : undefined,
    });
    y += lineH * (ln.gap === undefined ? 1 : ln.gap);
  });

  if (s.rule) {
    const ry = s.rule.y === undefined ? Math.min(H - 1.0, y + 0.25) : s.rule.y;
    addRule(slide, pres, s.rule.x === undefined ? x : s.rule.x, ry,
      s.rule.w === undefined ? w : s.rule.w,
      toneColor(s.rule.color || "text", tone, palette), s.rule.width || 2);
  }

  if (s.caption) {
    const pos = s.captionPos || "bottom-left";
    const cw = s.captionW || 6.2;
    const cx = pos.endsWith("right") ? W - M - cw : (s.captionX === undefined ? x : s.captionX);
    const cy = pos.startsWith("top") ? (s.captionY === undefined ? 0.95 : s.captionY)
                                     : (s.captionY === undefined ? H - 0.92 : s.captionY);
    addTextSafe(slide, s.caption, {
      x: cx, y: cy, w: cw, h: 0.42,
      fontSize: s.captionSize || 12, minFontSize: 9,
      color: s.captionColor
        ? readableOn(tone.bg, toneColor(s.captionColor, tone, palette), [tone.text])
        : (fieldInk
            ? pickReadable(toneColor(s.field.color, tone, palette), ["#0A0A0A", "#FFFFFF", tone.muted])
            : readableOn(tone.bg, tone.muted, [tone.text])),
      fontFace: fonts.body, lineHeight: 1.4,
    });
  }

  if (s.foot) {
    addTextSafe(slide, s.foot, {
      x: W - M - 3.6, y: H - 0.62, w: 3.6, h: 0.22,
      fontSize: 9, minFontSize: 8,
      color: toneColor(s.footColor || "muted", tone, palette),
      fontFace: fonts.body, align: "right",
    });
  }

  // Page number must sit on whatever ground is actually behind it: a colour
  // field, a right-edge block, or the page itself.
  const pnZone = { x: W - 1.3, y: H - 1.0, w: 1.3, h: 1.0 };
  let pnInk = fieldInk;
  if (!pnInk && blocks.length) {
    const hit = blocks.find((bl) => bl.x < pnZone.x + pnZone.w && bl.x + bl.w > pnZone.x
      && bl.y < pnZone.y + pnZone.h && bl.y + bl.h > pnZone.y);
    if (hit) pnInk = pickReadable(toneColor(hit.color, tone, palette), ["#0A0A0A", "#FFFFFF", tone.muted]);
  }
  if (!s.foot) addPageNumber(slide, page, pnInk || tone.muted, fonts.body, total);
  slide.addNotes(s.notes || "大字页：一句主张占满版面，字号即语气；只允许一行被强调。");
}

function renderPoster(pres, spec, palette, fonts, s, page, total) {
  const tone = resolveTone(palette, s.tone || "dark");
  const slide = pres.addSlide({ masterName: tone.master });
  const align = s.align || "left";
  const titleX = align === "center" ? M : M + 0.05;
  const titleW = align === "center" ? CONTENT_W : 11.25;

  addTextSafe(slide, s.kicker || "", {
    role: "kicker",
    x: M, y: 0.58, w: 6.4, h: 0.28,
    fontSize: 10, minFontSize: 9, color: tone.mutedSafe || tone.muted,
    fontFace: fonts.body, bold: true,
  });

  addTextSafe(slide, s.meta || spec.meta.date || "", {
    x: W - 4.35, y: 0.58, w: 3.65, h: 0.28,
    fontSize: 9, minFontSize: 8, color: tone.mutedSafe || tone.muted,
    fontFace: fonts.body, align: "right",
  });

  addTitle(slide, s.title, {
    x: titleX, y: 1.3, w: titleW, h: 2.95,
    fontSize: 88, minFontSize: 50, color: tone.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.02, align,
    highlight: s.highlight,
  });

  addTextSafe(slide, s.body || "", {
    x: M, y: 4.55, w: 7.35, h: 1.2,
    fontSize: 20, minFontSize: 14, color: tone.text,
    fontFace: fonts.body, lineHeight: 1.45,
  });

  addTextSafe(slide, s.footnote || "", {
    x: M, y: H - 0.82, w: 8.4, h: 0.3,
    fontSize: 10, minFontSize: 9, color: tone.mutedSafe || tone.muted,
    fontFace: fonts.body,
  });

  if (s.motif) {
    addRoute(slide, pres, M, s.motifY || 5.78, 11.2, tone.line, s.motif, 1.2);
  }

  addPageNumber(slide, page, tone.mutedSafe || tone.muted, fonts.body, total);
  slide.addNotes(s.notes || "海报页：一句话主张 + 一个具体动作；不要加第二层解释。");
}

function renderEditorial(pres, spec, palette, fonts, s, page, total) {
  const tone = resolveTone(palette, s.tone || "light");
  const ex = !!(spec.style && spec.style.mode === "expressive");

  if (ex) {
    // Expressive editorial: one wide title column, a hard vertical rule, and a
    // numbered right rail. Big numerals carry the rhythm instead of cards.
    const slide = pres.addSlide({ masterName: tone.master });
    addTextSafe(slide, s.kicker || "", {
      role: "kicker",
      x: M, y: 0.55, w: 6.0, h: 0.26,
      fontSize: 10, minFontSize: 9, color: tone.muted,
      fontFace: fonts.body, bold: true, charSpacing: 1.6,
    });
    addTitle(slide, s.title, {
      x: M - 0.03,
      y: s.titleZone && TITLE_ZONE_Y[s.titleZone] !== undefined ? TITLE_ZONE_Y[s.titleZone] : 1.02,
      w: 6.55, h: 2.55,
      fontSize: 54, minFontSize: 34, color: tone.text,
      fontFace: fonts.heading, bold: true, lineHeight: 1.02,
      charSpacing: -1.2, highlight: s.highlight,
    });
    addLine(slide, pres, 7.02, 1.06, 0, 5.36, tone.strong || tone.text, 2.2);
    addTextSafe(slide, s.body || "", {
      x: M, y: 3.95, w: 5.85, h: 1.35,
      fontSize: 15, minFontSize: 11, color: tone.muted,
      fontFace: fonts.body, lineHeight: 1.62,
    });
    const points = (s.points || []).slice(0, 3);
    points.forEach((p, i) => {
      const y = 1.18 + i * 1.62;
      addTextSafe(slide, String(i + 1).padStart(2, "0"), {
        x: 7.42, y: y - 0.12, w: 1.0, h: 0.62,
        fontSize: 38, minFontSize: 26, color: tone.accent,
        fontFace: fonts.heading, bold: true,
      });
      addTextSafe(slide, p.title || "", {
        x: 8.55, y, w: 4.0, h: 0.32,
        fontSize: 17, minFontSize: 13, color: tone.text,
        fontFace: fonts.body, bold: true,
      });
      addTextSafe(slide, p.detail || "", {
        x: 8.55, y: y + 0.36, w: 4.0, h: 0.72,
        fontSize: 14.5, minFontSize: 10, color: tone.muted,
        fontFace: fonts.body, lineHeight: 1.42,
      });
    });
    addTextSafe(slide, s.note || "", {
      x: M, y: H - 0.86, w: 6.2, h: 0.3,
      fontSize: 11, minFontSize: 9.5, color: tone.muted, fontFace: fonts.body,
    });
    addPageNumber(slide, page, tone.muted, fonts.body, total);
    slide.addNotes(s.notes || "表现型编辑页：标题占左栏，右侧编号列表用大字号码拉节奏。");
    return;
  }
  const ruleColor = tone.line || tone.border;
  const strongColor = tone.strong || tone.borderStrong;
  const slide = pres.addSlide({ masterName: tone.master });

  addTextSafe(slide, s.kicker || "", {
    role: "kicker",
    x: M, y: 0.58, w: 5.4, h: 0.26,
    fontSize: 10, minFontSize: 9, color: tone.muted,
    fontFace: fonts.body, bold: true,
  });

  addTitle(slide, s.title, {
    x: M, y: ex ? 1.12 : 1.28, w: ex ? 6.9 : 7.15, h: ex ? 3.1 : 2.6,
    fontSize: ex ? 52 : 39, minFontSize: 28, color: tone.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.12,
    highlight: s.highlight,
  });

  addLine(slide, pres, 8.15, 1.35, 0, 4.05, ruleColor, 0.7);

  addTextSafe(slide, s.body || "", {
    x: 8.4, y: 1.32, w: 4.2, h: 1.95,
    fontSize: ex ? 16 : 15, minFontSize: 11, color: tone.muted,
    fontFace: fonts.body, lineHeight: 1.55,
  });

  const points = (s.points || []).slice(0, 3);
  points.forEach((p, i) => {
    const y = 3.52 + i * 0.92;
    addTextSafe(slide, String(i + 1).padStart(2, "0"), {
      x: 8.4, y: y + 0.02, w: 0.35, h: 0.25,
      fontSize: 9, minFontSize: 8, color: tone.label || tone.accent,
      fontFace: fonts.body, bold: true,
    });
    addTextSafe(slide, p.title || "", {
      x: 8.82, y, w: 3.75, h: 0.3,
      fontSize: ex ? 15.5 : 14, minFontSize: 11, color: tone.text,
      fontFace: fonts.body, bold: true,
    });
    addTextSafe(slide, p.detail || "", {
      x: 8.82, y: y + 0.3, w: 3.75, h: 0.46,
      fontSize: 11, minFontSize: 9, color: tone.muted,
      fontFace: fonts.body, lineHeight: 1.42,
    });
  });

  addTextSafe(slide, s.note || "", {
    x: M, y: 6.3, w: 7.0, h: 0.34,
    fontSize: 11, minFontSize: 9, color: tone.muted,
    fontFace: fonts.body,
  });

  if (s.motif) {
    addRoute(slide, pres, M, s.motifY || 5.78, 6.8, strongColor, s.motif, 1.1);
  }

  addPageNumber(slide, page, tone.muted, fonts.body, total);
  slide.addNotes(s.notes || "编辑式分栏：左边只放主张，右边放证据；不要把右栏写成第二篇文章。");
}

function renderLinework(pres, spec, palette, fonts, s, page, total) {
  const light = palette.roles.light;
  const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });
  const lw = s.linework || {};
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

  addTextSafe(slide, s.kicker || "LINE SYSTEM / FIELD NOTES", {
    role: "kicker",
    x: W - M - 3.2, y: 0.55, w: 3.2, h: 0.26,
    fontSize: 10, minFontSize: 9, color: light.textMuted,
    fontFace: fonts.body, bold: true, align: "right",
  });
  // The kicker is right-aligned in a 3.2in box; a long title used to run into
  // it on any voice with a wide margin.
  const kickerW = 3.2;
  const titleW = Math.max(3.2, Math.min(s.titleWidth || 8.9, W - M - kickerW - 0.3 - M));
  addTitle(slide, s.title, {
    x: M, y: 0.55, w: titleW, h: 0.92,
    fontSize: 38, minFontSize: 24, color: light.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.08,
    highlight: s.highlight,
  });
  const field = { x: M + 0.05, y: 2.15, w: CONTENT_W - 0.1, h: 3.0 };
  const map = (p) => ({
    x: field.x + Number(p.x) * field.w,
    y: field.y + Number(p.y) * field.h,
  });

  // A very quiet ruler, not a decorative grid. It gives the eye a scale
  // without competing with the route.
  if (lw.grid !== false) {
    [0.25, 0.5, 0.75].forEach((t) => {
      addLine(slide, pres, field.x + t * field.w, field.y, 0, field.h, light.border, 0.4, { transparency: 82 });
    });
    addLine(slide, pres, field.x, field.y + field.h, field.w, 0, light.border, 0.6, { transparency: 20 });
  }

  const baseColor = lw.color || light.text;
  const accentColor = lw.accentColor || light.accent;
  const baseWidth = lw.width || 1.15;
  const accentWidth = lw.accentWidth || 1.65;

  if (lw.mode === "contour") {
    (lw.paths || []).forEach((path, pi) => {
      const tone = path.tone === "accent" ? accentColor : path.tone === "muted" ? light.textMuted : baseColor;
      addCurve(
        slide, pres,
        path.points,
        field.x, field.y, field.w, field.h,
        path.color || tone,
        path.width || (path.tone === "accent" ? accentWidth : baseWidth),
        { smooth: true, dashType: path.dashType, shapeName: `Contour ${pi + 1}` }
      );
      const first = map(path.points[0]);
      const last = map(path.points[path.points.length - 1]);
      addDot(slide, pres, first.x, first.y, 0.085, path.color || tone);
      addDot(slide, pres, last.x, last.y, 0.085, path.color || tone);
    });
    // Contour labels are placed against the curves themselves, so a label can
    // never sit on the line it describes.
    const segments = [];
    (lw.paths || []).forEach((path) => {
      const pts = path.points.map(map);
      for (let i = 0; i < pts.length - 1; i += 1) {
        segments.push({ x1: pts[i].x, y1: pts[i].y, x2: pts[i + 1].x, y2: pts[i + 1].y });
      }
    });
    const placed = [];
    (lw.labels || []).forEach((label) => {
      const p = map(label);
      const boxW = 2.25;
      const boxH = label.note ? 0.62 : 0.32;
      const spot = placeBox({
        cx: p.x, cy: p.y, w: boxW, h: boxH,
        bounds: { x: field.x, y: field.y - 0.1, w: field.w, h: field.h + 0.1 },
        obstacles: [...segments, ...placed],
      });
      const lx = clamp(spot.x, field.x, field.x + field.w - boxW);
      const ly = clamp(spot.y, field.y - 0.1, field.y + field.h - boxH);
      placed.push({ x: lx, y: ly, w: boxW, h: boxH });
      addTextSafe(slide, label.text || "", {
        x: lx, y: ly, w: boxW, h: 0.30,
        fontSize: 12, minFontSize: 10, color: light.text,
        fontFace: fonts.body, bold: true,
      });
      addTextSafe(slide, label.note || "", {
        x: lx, y: snapUp(ly + 0.32), w: boxW, h: 0.28,
        fontSize: 9, minFontSize: 8, color: light.textMuted,
        fontFace: fonts.body,
      });
    });
  } else {
    const points = (lw.points || []).map(map);
    const segments = [];
    for (let i = 0; i < points.length - 1; i += 1) {
      segments.push({ x1: points[i].x, y1: points[i].y, x2: points[i + 1].x, y2: points[i + 1].y });
    }
    points.slice(1).forEach((p, i) => {
      const prev = points[i];
      const accent = lw.accentFrom !== undefined && i >= lw.accentFrom;
      const dashed = lw.dashedFrom !== undefined && i >= lw.dashedFrom;
      const last = i === points.length - 2;
      addLine(
        slide, pres,
        prev.x, prev.y, p.x - prev.x, p.y - prev.y,
        accent ? accentColor : baseColor,
        accent ? accentWidth : baseWidth,
        {
          ...(dashed ? { dashType: "dash" } : {}),
          ...(last && lw.arrow ? { endArrowType: "triangle" } : {}),
        }
      );
    });

    points.forEach((p, i) => {
      const source = lw.points[i];
      if (source.marker === false) return;
      const endpoint = i === 0 || i === points.length - 1;
      if (endpoint) addDot(slide, pres, p.x, p.y, 0.14, light.bg, accentColor, 1.2);
      else addDot(slide, pres, p.x, p.y, 0.095, source.color || accentColor);
    });

    const routeLabelBoxes = [];
    points.forEach((p, i) => {
      const source = lw.points[i];
      if (!source.label) return;
      const side = source.side || (source.y < 0.34 ? "below" : "above");
      const boxW = 1.95;
      // Measure with the same floor addTextSafe will apply, otherwise the box
      // is sized for 10pt and then set at the 16pt body floor.
      const labelFit = fitFontSize(source.label, boxW, 1.1, 13, Math.max(10, densityFloor("body")), 1.3);
      const labelH = Math.max(0.3, Math.min(1.1, labelFit.needed + 0.06));
      const boxH = labelH + (source.note ? 0.32 : 0);
      let lx = p.x - boxW / 2;
      let ly = side === "below" ? p.y + 0.22 : p.y - boxH - 0.35;
      if (side === "left") { lx = p.x - boxW - 0.22; ly = p.y - 0.24; }
      if (side === "right") { lx = p.x + 0.22; ly = p.y - 0.24; }
      lx = clamp(lx, field.x, field.x + field.w - boxW);
      ly = clamp(ly, field.y, field.y + field.h - boxH);
      routeLabelBoxes.push({ x: lx, y: ly, w: boxW, h: boxH });
      addTextSafe(slide, source.label, {
        x: lx, y: ly, w: boxW, h: labelH,
        fontSize: 13, minFontSize: 10, color: light.text,
        fontFace: fonts.body, bold: true,
      });
      addTextSafe(slide, source.note || "", {
        x: lx, y: snapUp(ly + labelH + 0.02), w: boxW, h: 0.28,
        fontSize: 9, minFontSize: 8, color: light.textMuted,
        fontFace: fonts.body,
      });
    });

    (lw.annotations || []).slice(0, 3).forEach((a) => {
      const p = points[a.at];
      if (!p || !a.text) return;
      const side = a.side || "above";
      const boxW = 2.3;
      const annFit = fitFontSize(a.text, boxW, 1.3, 13, Math.max(10, densityFloor("body")), 1.3);
      const annH = Math.max(0.3, Math.min(1.3, annFit.needed + 0.06));
      const boxH = annH + (a.note ? 0.32 : 0);
      let lx = p.x - boxW / 2 + (a.dx || 0);
      let ly = p.y - boxH - 0.5 + (a.dy || 0);
      if (side === "below") ly = p.y + 0.35 + (a.dy || 0);
      if (side === "left") { lx = p.x - boxW - 0.35; ly = p.y - boxH / 2; }
      if (side === "right") { lx = p.x + 0.35; ly = p.y - boxH / 2; }
      // An annotation that lands on a point label is the same collision the
      // contour branch already avoids; reuse the placer with the labels as
      // obstacles instead of trusting the side hint, then clear anything the
      // placer had to accept on a crowded field.
      const pad = 0.08;
      const obstacles = [
        ...routeLabelBoxes.map((b) => ({ x: b.x - pad, y: b.y - pad, w: b.w + 2 * pad, h: b.h + 2 * pad })),
        ...segments,
      ];
      const bounds = { x: field.x, y: field.y - 0.1, w: field.w, h: field.h + 0.1 };
      const spot = placeBox({ cx: p.x, cy: p.y, w: boxW, h: boxH, bounds, obstacles });
      const cleared = clearOverlaps(
        { x: clamp(spot.x, field.x, field.x + field.w - boxW), y: clamp(spot.y, field.y, field.y + field.h - boxH), w: boxW, h: boxH },
        obstacles, bounds,
      );
      lx = cleared.x;
      ly = cleared.y;
      routeLabelBoxes.push({ x: lx, y: ly, w: boxW, h: boxH });
      const anchorX = side === "left" ? lx + boxW : side === "right" ? lx : lx + boxW / 2;
      const anchorY = side === "below" ? ly : ly + boxH;
      addLine(
        slide, pres,
        anchorX, anchorY, p.x - anchorX, p.y - anchorY,
        a.color || accentColor, 0.8,
        { endArrowType: "triangle" }
      );
      addDot(slide, pres, p.x, p.y, 0.08, a.color || accentColor);
      addTextSafe(slide, a.text, {
        x: lx, y: ly, w: boxW, h: annH,
        fontSize: 12, minFontSize: 10, color: light.text,
        fontFace: fonts.body, bold: true,
      });
      addTextSafe(slide, a.note || "", {
        x: lx, y: snapUp(ly + annH + 0.02), w: boxW, h: 0.28,
        fontSize: 9, minFontSize: 8, color: light.textMuted,
        fontFace: fonts.body,
      });
    });
  }

  if (lw.legend !== false) {
    const legendY = 5.32;
    const legendX = W - M - 3.2;
    addLine(slide, pres, legendX, legendY + 0.12, 0.42, 0, light.text, 1.1);
    addTextSafe(slide, "实线 / 已发生", {
      x: legendX + 0.52, y: legendY, w: 1.12, h: 0.25,
      fontSize: 8.5, minFontSize: 7.5, color: light.textMuted,
      fontFace: fonts.body,
    });
    addLine(slide, pres, legendX + 1.65, legendY + 0.12, 0.42, 0, accentColor, 1.1, { dashType: "dash" });
    addTextSafe(slide, "虚线 / 待验证", {
      x: legendX + 2.17, y: legendY, w: 1.12, h: 0.25,
      fontSize: 8.5, minFontSize: 7.5, color: light.textMuted,
      fontFace: fonts.body,
    });
  }

  addTextSafe(slide, s.takeaway || "", {
    x: M, y: 5.82, w: 9.8, h: 0.62,
    fontSize: 18, minFontSize: 12, color: light.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.2,
  });

  addPageNumber(slide, page, light.textMuted, fonts.body, total);
  slide.addNotes(s.notes || "线条页：每一条线必须有功能——带路、分隔、标注或收束；不要为了装饰加线。");
}

/* ---------- v2.4 structural page types ----------
 * The v2.3 decks passed every page-level audit and still came out looking
 * alike: five skeletons covered almost every page. These types exist to make
 * different *readings*, not different decorations.
 *
 *   matrix — four positions on two named axes (quadrant reading)
 *   ledger — dense scan, no header band, values on the right edge
 *   stage  — one object at architectural scale, notes at the edge
 *   panel  — a full-height side field, content on one side only
 *   zine   — two off-axis layers, deliberately misregistered
 */

function renderMatrix(pres, spec, palette, fonts, s, page, total) {
  const tone = resolveTone(palette, s.tone || "light");
  const slide = pres.addSlide({ masterName: tone.master });
  const axes = s.axes || {};
  const yAxis = axes.y || {};
  const xAxis = axes.x || {};
  const cells = (s.quadrants || []).slice(0, 4);
  const lay = L ? L.layout : { contentTop: 1.95, gutter: 0.48, align: "left" };
  const dy = lay.contentTop - 1.95;
  // The quadrant box used to be a constant 3.45–12.55 on every deck. It now
  // takes its width and its cell gap from the gutter axis, and the header can
  // stack instead of sitting side by side.
  const boxW = CONTENT_W * (0.66 + (lay.gutter - 0.34) * 0.25);
  const x1 = W - M, x0 = x1 - boxW;
  const y0 = 2.36 + dy, y1 = 6.06;
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  const gap = 0.2 + (lay.gutter - 0.34) * 0.6;
  const cellW = (x1 - x0) / 2 - gap;
  const cellH = (y1 - y0) / 2 - 0.26;
  const plate = tone.surface || palette.light["2"];
  const positions = [[x0, y0], [cx + gap / 2, y0], [x0, cy + 0.14], [cx + gap / 2, cy + 0.14]];
  const legendW = Math.max(2.6, x0 - M - 0.5);
  const stacked = lay.align === "right";

  addTextSafe(slide, s.kicker || "MATRIX", {
    role: "kicker",
    x: M, y: 0.58, w: Math.min(6.0, legendW), h: 0.24,
    fontSize: 9.5, minFontSize: 8.5, color: tone.mutedSafe,
    fontFace: fonts.body, bold: true, charSpacing: 1.5,
  });
  addTitle(slide, s.title, {
    x: M, y: 0.92, w: legendW, h: 1.18,
    fontSize: 30, minFontSize: 22, color: tone.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.08,
    highlight: s.highlight,
  });
  addTextSafe(slide, s.note || "", {
    // Two placements for the reading note: beside the box, or under the legend
    // column. The second cannot sit above the box — the y-axis label lives
    // there — so it goes below the low label instead, as a caption rather than
    // body copy: the legend column is narrow and the body floor would not fit.
    x: stacked ? M : x0 + 0.45,
    y: stacked ? y1 + 0.10 : 0.92 + dy,
    w: stacked ? legendW : x1 - x0 - 0.45,
    h: stacked ? 0.68 : 1.1,
    fontSize: stacked ? 12 : 14, minFontSize: 11,
    ...(stacked ? { role: "caption" } : {}),
    color: tone.muted,
    fontFace: fonts.body, lineHeight: 1.42,
  });

  // Highlight plates go down first so the axis lines stay on top.
  cells.forEach((q, i) => {
    if (!q || !(q.tone === "accent" || q.highlight)) return;
    const [x, y] = positions[i];
    slide.addShape(pres.ShapeType.rect, {
      x: x - 0.12, y: y - 0.1, w: cellW + 0.24, h: cellH + 0.18,
      fill: { color: hex(plate) },
      line: { color: hex(tone.accent), width: 1.4 },
    });
  });

  addLine(slide, pres, cx, y0, 0, y1 - y0, tone.strong || tone.text, 1.6);
  addLine(slide, pres, x0, cy, x1 - x0, 0, tone.strong || tone.text, 1.6);
  addLine(slide, pres, x0, y0, 0, y1 - y0, tone.line || tone.border, 1.0);
  addLine(slide, pres, x0, y1, x1 - x0, 0, tone.line || tone.border, 1.0);

  addTextSafe(slide, yAxis.high || "", {
    x: 1.45, y: y0 - 0.07, w: 1.8, h: 0.28,
    fontSize: 9.5, minFontSize: 8.5, color: tone.label,
    fontFace: fonts.body, bold: true, align: "right", charSpacing: 0.8,
  });
  addTextSafe(slide, yAxis.low || "", {
    x: 1.45, y: y1 - 0.31, w: 1.8, h: 0.28,
    fontSize: 9.5, minFontSize: 8.5, color: tone.mutedSafe,
    fontFace: fonts.body, align: "right",
  });
  addTextSafe(slide, xAxis.low || "", {
    x: x0, y: y1 + 0.12, w: 2.6, h: 0.28,
    fontSize: 9.5, minFontSize: 8.5, color: tone.mutedSafe,
    fontFace: fonts.body, bold: true, charSpacing: 0.8,
  });
  addTextSafe(slide, xAxis.high || "", {
    x: x1 - 2.6, y: y1 + 0.12, w: 2.6, h: 0.28,
    fontSize: 9.5, minFontSize: 8.5, color: tone.mutedSafe,
    fontFace: fonts.body, bold: true, align: "right", charSpacing: 0.8,
  });

  cells.forEach((q, i) => {
    if (!q) return;
    const [x, y] = positions[i];
    const hi = !!(q.tone === "accent" || q.highlight);
    addTextSafe(slide, q.label || "", {
      x, y, w: cellW, h: 0.26,
      fontSize: 9.5, minFontSize: 8.5, color: hi ? tone.label : tone.mutedSafe,
      fontFace: fonts.body, bold: true, charSpacing: 1.2,
    });
    addTextSafe(slide, q.text || "", {
      x, y: y + 0.3, w: cellW, h: cellH - 0.34,
      fontSize: 14.5, minFontSize: 11, color: tone.text,
      fontFace: fonts.body, lineHeight: 1.36,
    });
  });

  addPageNumber(slide, page, tone.mutedSafe, fonts.body, total);
  slide.addNotes(s.notes || "矩阵页：两条轴要能被读者说出来；四格是四种立场，不是四张卡片。");
}

function renderLedger(pres, spec, palette, fonts, s, page, total) {
  const tone = resolveTone(palette, s.tone || "light");
  const slide = pres.addSlide({ masterName: tone.master });
  const lay = L ? L.layout : { contentTop: 1.95, ratio: "5:7", gutter: 0.48 };
  const det = L ? L.detail : { numbering: "num" };
  const rows = (s.ledgerRows || s.rows || []).slice(0, 10);
  const n = Math.max(rows.length, 1);
  const dy = lay.contentTop - 1.95;
  const startY = 2.02 + dy;
  const endY = 6.02;
  const rowH = Math.min(0.5, (endY - startY) / n);
  const tableEnd = startY + n * rowH;
  // Label column vs value column: the ratio axis, not a constant 7.1 / 3.63.
  const split = variation.splitGeometry(M, CONTENT_W, lay.ratio, "left", lay.gutter);
  const labelX = M + 0.6;
  const labelW = Math.max(3.0, split.primary.w - 0.6);
  const valueX = split.secondary.x;
  const valueW = Math.max(1.8, W - M - valueX);

  addTextSafe(slide, s.kicker || "LEDGER", {
    role: "kicker",
    x: M, y: 0.31, w: 6.0, h: 0.24,
    fontSize: 9.5, minFontSize: 8.5, color: tone.mutedSafe,
    fontFace: fonts.body, bold: true, charSpacing: 1.5,
  });
  addTitle(slide, s.title, {
    x: M, y: 0.60, w: 9.2, h: 0.74,
    fontSize: 28, minFontSize: 21, color: tone.text,
    fontFace: fonts.heading, bold: true,
  });
  addTextSafe(slide, s.unitLabel || "", {
    x: 10.2, y: 0.60, w: 2.43, h: 0.26,
    fontSize: 9, minFontSize: 8, color: tone.mutedSafe,
    fontFace: fonts.body, align: "right", charSpacing: 1.2,
  });

  addTextSafe(slide, s.colLabel || "条目", {
    x: M, y: 1.68 + dy, w: 4.0, h: 0.24,
    fontSize: 8.5, minFontSize: 8, color: tone.mutedSafe,
    fontFace: fonts.body, bold: true, charSpacing: 1.4,
  });
  addTextSafe(slide, s.valueLabel || "数值", {
    x: valueX, y: 1.68 + dy, w: valueW, h: 0.24,
    fontSize: 8.5, minFontSize: 8, color: tone.mutedSafe,
    fontFace: fonts.body, bold: true, charSpacing: 1.4, align: "right",
  });
  addLine(slide, pres, M, 1.96 + dy, W - 2 * M, 0, tone.strong || tone.text, 1.8);

  rows.forEach((r, i) => {
    const y = startY + i * rowH;
    const label = numLabel(i, det.numbering);
    if (label) {
      addTextSafe(slide, label, {
        x: M, y: y + 0.07, w: 0.42, h: 0.24,
        fontSize: 8.5, minFontSize: 8, color: tone.label,
        fontFace: fonts.body, bold: true,
      });
    }
    addTextSafe(slide, r.label || "", {
      x: labelX, y: y + 0.02, w: labelW, h: rowH - 0.08,
      fontSize: 14, minFontSize: 11, color: tone.text,
      fontFace: fonts.body,
    });
    addTextSafe(slide, r.value || "", {
      x: valueX, y: y + 0.02, w: valueW, h: rowH - 0.08,
      fontSize: 14, minFontSize: 11, color: tone.text,
      fontFace: fonts.body, bold: true, align: "right",
    });
    addLine(slide, pres, M, y + rowH - 0.03, W - 2 * M, 0, tone.line || tone.border, 0.45);
  });

  if (s.total) {
    const ty = Math.min(tableEnd + 0.16, 6.3);
    addTextSafe(slide, s.total.label || "", {
      x: M, y: ty, w: 7.4, h: 0.34,
      fontSize: 14, minFontSize: 11, color: tone.label,
      fontFace: fonts.body, bold: true, charSpacing: 0.8,
    });
    addTextSafe(slide, s.total.value || "", {
      x: valueX, y: ty - 0.06, w: valueW, h: 0.42,
      fontSize: 18, minFontSize: 13, color: tone.text,
      fontFace: fonts.heading, bold: true, align: "right",
    });
  }

  addTextSafe(slide, s.takeaway || "", {
    x: M, y: H - 0.82, w: 11.4, h: 0.3,
    fontSize: 11, minFontSize: 9.5, color: tone.mutedSafe,
    fontFace: fonts.body,
  });

  addPageNumber(slide, page, tone.mutedSafe, fonts.body, total);
  slide.addNotes(s.notes || "台账页：一行一件事，数值靠右对齐；不要加表头色块，靠发丝线与字重分层。");
}

function renderStage(pres, spec, palette, fonts, s, page, total) {
  const light = palette.roles.light;
  const solid = light.solid;
  const ink = pickInk(solid, [light.onAccent, light.onAccentMuted, "#111111", "#FFFFFF"], 4.5);
  const slide = pres.addSlide({ masterName: "MASTER_ACCENT" });

  slide.addShape(pres.ShapeType.rect, {
    x: 0, y: 0, w: W, h: H,
    fill: { color: hex(solid) }, line: { color: hex(solid), width: 0 },
  });

  addTextSafe(slide, s.object || "", {
    x: M, y: 0.5, w: W - M - 4.2 - M - 0.4, h: 5.45,
    fontSize: s.objectSize || 240, minFontSize: 120, lineHeight: 0.86,
    color: ink, fontFace: fonts.heading, bold: true, valign: "middle",
  });
  addTextSafe(slide, s.objectLabel || "", {
    x: M + 0.1, y: 6.26, w: 6.2, h: 0.5,
    fontSize: 11, minFontSize: 9, color: ink,
    fontFace: fonts.body, lineHeight: 1.42,
  });

  (s.annotations || []).slice(0, 3).forEach((a, i) => {
    const y = 1.42 + i * 1.62;
    const ax = W - M - 4.2;
    addLine(slide, pres, ax, y, 4.2, 0, ink, 0.9);
    addTextSafe(slide, a.k || "", {
      x: ax, y: y + 0.1, w: 4.2, h: 0.24,
      fontSize: 9, minFontSize: 8, color: ink,
      fontFace: fonts.body, bold: true, charSpacing: 1.3,
    });
    addTextSafe(slide, a.text || "", {
      x: ax, y: y + 0.38, w: 4.2, h: 0.92,
      fontSize: 12.5, minFontSize: 10, color: ink,
      fontFace: fonts.body, lineHeight: 1.4,
    });
  });

  addPageNumber(slide, page, ink, fonts.body, total);
  slide.addNotes(s.notes || "物件页：让一个字或数字成为主体；边缘只放读法，不放第二篇文章。");
}

function renderPanel(pres, spec, palette, fonts, s, page, total) {
  const tone = resolveTone(palette, s.tone || "light");
  const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });
  const right = s.side === "right";
  const panelW = 4.5;
  const px = right ? W - panelW : 0;
  const edge = right ? px : px + panelW;
  const innerX = px + 0.7;
  const innerW = panelW - 1.4;
  const tx = right ? 0.72 : 5.35;
  const tw = right ? 7.9 : 7.25;

  const panelFill = fieldColor(palette, 3);
  slide.addShape(pres.ShapeType.rect, {
    x: px, y: 0, w: panelW, h: H,
    fill: { color: hex(panelFill) }, line: { color: hex(panelFill), width: 0 },
  });
  addLine(slide, pres, edge, 0, 0, H, tone.accent, 2.4);

  addTextSafe(slide, s.panelKicker || s.kicker || "PANEL", {
    role: "kicker",
    x: innerX, y: 0.78, w: innerW, h: 0.24,
    fontSize: 9, minFontSize: 8, color: tone.mutedSafe,
    fontFace: fonts.body, bold: true, charSpacing: 1.5,
  });
  addTitle(slide, s.title, {
    x: innerX, y: 1.14, w: innerW, h: 2.55,
    fontSize: 33, minFontSize: 22, color: tone.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.14,
    highlight: s.highlight,
  });
  addTextSafe(slide, s.body || "", {
    x: innerX, y: 3.95, w: innerW, h: 1.95,
    fontSize: 14, minFontSize: 11, color: tone.text,
    fontFace: fonts.body, lineHeight: 1.5,
  });

  addTextSafe(slide, s.kicker || "", {
    role: "kicker",
    x: tx, y: 0.82, w: tw, h: 0.24,
    fontSize: 9.5, minFontSize: 8.5, color: tone.mutedSafe,
    fontFace: fonts.body, bold: true, charSpacing: 1.5,
  });

  const points = (s.points || []).slice(0, 4);
  points.forEach((p, i) => {
    const y = 1.45 + i * 1.2;
    addTextSafe(slide, String(i + 1).padStart(2, "0"), {
      x: tx, y: y + 0.05, w: 0.42, h: 0.24,
      fontSize: 9, minFontSize: 8, color: tone.label,
      fontFace: fonts.body, bold: true,
    });
    addTextSafe(slide, p.title || "", {
      x: tx + 0.52, y, w: tw - 0.52, h: 0.32,
      fontSize: 15.5, minFontSize: 12, color: tone.text,
      fontFace: fonts.body, bold: true,
    });
    addTextSafe(slide, p.detail || "", {
      x: tx + 0.52, y: y + 0.34, w: tw - 0.52, h: 0.72,
      fontSize: 14, minFontSize: 11, color: tone.muted,
      fontFace: fonts.body, lineHeight: 1.42,
    });
    addLine(slide, pres, tx, y + 1.06, tw, 0, tone.line || tone.border, 0.45);
  });

  addTextSafe(slide, s.note || "", {
    x: tx, y: H - 0.78, w: tw, h: 0.26,
    fontSize: 9, minFontSize: 8, color: tone.mutedSafe,
    fontFace: fonts.body,
  });

  addPageNumber(slide, page, tone.mutedSafe, fonts.body, total);
  slide.addNotes(s.notes || "侧栏页：整条边场属于标题，另一侧只放证据；不要两侧都写满。");
}

function renderZine(pres, spec, palette, fonts, s, page, total) {
  const tone = resolveTone(palette, s.tone || "light");
  const slide = pres.addSlide({ masterName: tone.master });
  const plateA = fieldColor(palette, 4, 0.12);
  const plateB = fieldColor(palette, 4, 0.07);
  const rot = s.rotate === undefined ? -2 : s.rotate;

  // Three staggered bands: title / argument / margin note. The stagger is the
  // structure; the rotation is only ±2°, enough to read as printed, not tilted.
  slide.addShape(pres.ShapeType.rect, {
    x: 0.62, y: 0.94, w: 6.6, h: 1.58, rotate: rot,
    fill: { color: hex(plateA) }, line: { color: hex(plateA), width: 0 },
  });
  // No straight rule here: a level line under a -2° band reads as a stray
  // mark, not as structure. The band edge is the rule.
  addTitle(slide, s.title, {
    x: 0.74, y: 1.02, w: 6.3, h: 1.36,
    fontSize: 44, minFontSize: 26, color: tone.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.04, rotate: rot,
  });

  slide.addShape(pres.ShapeType.rect, {
    x: 3.05, y: 3.3, w: 7.5, h: 1.02, rotate: 1.2,
    fill: { color: hex(plateB) }, line: { color: hex(plateB), width: 0 },
  });
  addTextSafe(slide, s.body || "", {
    x: 3.22, y: 3.4, w: 7.15, h: 1.0,
    fontSize: 14, minFontSize: 11, color: tone.text,
    fontFace: fonts.body, lineHeight: 1.5, rotate: 1.2,
  });

  slide.addShape(pres.ShapeType.rect, {
    x: 8.05, y: 5.32, w: 4.5, h: 0.96, rotate: -1,
    fill: { color: hex(plateA) }, line: { color: hex(plateA), width: 0 },
  });
  addTextSafe(slide, s.annotation || "", {
    x: 8.2, y: 5.4, w: 4.2, h: 0.92,
    fontSize: 10.5, minFontSize: 9, color: tone.text,
    fontFace: fonts.body, lineHeight: 1.45, rotate: -1,
  });

  addTextSafe(slide, s.kicker || "ZINE", {
    role: "kicker",
    x: M, y: 6.35, w: 5.0, h: 0.24,
    fontSize: 9, minFontSize: 8, color: tone.mutedSafe,
    fontFace: fonts.body, bold: true, charSpacing: 1.4,
  });

  addPageNumber(slide, page, tone.mutedSafe, fonts.body, total);
  slide.addNotes(s.notes || "拼贴页：三层错位，只错一点；错位是节奏，不是混乱。");
}

function renderTimeline(pres, spec, palette, fonts, s, page, total) {
  const light = palette.roles.light;
  const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });
  const lay = L ? L.layout : { titleY: 0.55, contentTop: 1.95, gutter: 0.48, align: "left" };
  const dy = lay.contentTop - 1.95;

  addTitle(slide, s.title, {
    x: M, y: lay.titleY, w: CONTENT_W, h: 0.95,
    fontSize: 40, minFontSize: 26, color: light.text,
    fontFace: fonts.heading, bold: true,
    highlight: s.highlight,
  });

  const items = (s.items || []).slice(0, 5);
  const gap = 0.2 + lay.gutter;
  const colW = (CONTENT_W - gap * (items.length - 1)) / Math.max(items.length, 1);
  const lineY = 3.52 + dy;
  // Two readings of one axis: everything above the line, or alternating sides.
  // The second is not decoration — it is how a five-step timeline stops looking
  // like a five-column table.
  const zigzag = lay.align === "right";

  addLine(slide, pres, M, lineY, CONTENT_W, 0, light.border, 0.8);

  items.forEach((it, i) => {
    const x = M + i * (colW + gap);
    const above = !zigzag || i % 2 === 0;
    addTextSafe(slide, it.label || "", {
      x, y: above ? lineY - 1.27 : lineY + 0.28, w: colW, h: 0.72,
      fontSize: 34, minFontSize: 20, color: light.accent,
      fontFace: fonts.heading, bold: true, lineHeight: 1.0,
    });
    addLine(slide, pres, x, lineY - 0.11, 0, 0.22, light.accent, 1.5);
    addTextSafe(slide, it.title || "", {
      x, y: above ? lineY + 0.28 : lineY - 1.85, w: colW, h: 0.58,
      fontSize: 16, minFontSize: 12, color: light.text,
      fontFace: fonts.body, bold: true, lineHeight: 1.25,
    });
    addTextSafe(slide, it.body || "", {
      x, y: above ? lineY + 0.93 : lineY - 1.27, w: colW, h: 1.05,
      fontSize: 14, minFontSize: 11, color: light.textMuted,
      fontFace: fonts.body, lineHeight: 1.5,
    });
  });

  if (s.takeaway) {
    addTextSafe(slide, s.takeaway, {
      x: M, y: 5.68 + dy, w: 10.6, h: 0.6,
      fontSize: 18, minFontSize: 13, color: light.text,
      fontFace: fonts.heading, bold: true, lineHeight: 1.2,
    });
  }

  addPageNumber(slide, page, light.textMuted, fonts.body, total);
  slide.addNotes(s.notes || "时间轴页：只有真实的时间/顺序才用时间轴；否则改用陈述页。");
}


function renderContents(pres, spec, palette, fonts, s, page, total) {
  const light = palette.roles.light;
  const slide = pres.addSlide({ masterName: "MASTER_LIGHT" });
  const lay = L ? L.layout : { ratio: "5:7", align: "left", gutter: 0.48 };
  const det = L ? L.detail : { numbering: "num", divider: "rule" };
  // The contents page used to be "title block left at 4.95in, list right from
  // 6.25in" on every deck. The split axis decides which side holds the list.
  const split = variation.splitGeometry(M, CONTENT_W, lay.ratio, lay.align, lay.gutter);
  const list = split.primary;
  const head = split.secondary;
  const dividerX = split.left.x + split.left.w + split.gutter / 2;
  if (det.divider === "tint") addDividerPlate(slide, pres, list.x - 0.3, 0.95, list.w + 0.6, 5.55);

  addTextSafe(slide, s.kicker || "目录 / CONTENTS", {
    role: "kicker",
    x: head.x, y: 0.58, w: head.w, h: 0.26,
    fontSize: 10, minFontSize: 9, color: light.textMuted,
    fontFace: fonts.body, bold: true,
  });

  addTitle(slide, s.title, {
    x: head.x, y: 1.18, w: head.w, h: 2.55,
    fontSize: 40, minFontSize: 28, color: light.text,
    fontFace: fonts.heading, bold: true, lineHeight: 1.12,
  });

  addTextSafe(slide, s.body || "", {
    x: head.x, y: 4.0, w: head.w, h: 1.35,
    fontSize: 15, minFontSize: 11, color: light.textMuted,
    fontFace: fonts.body, lineHeight: 1.55,
  });

  addDivider(slide, pres, dividerX, 1.2, 4.85, light.border, det.divider);

  const sections = (s.sections || []).slice(0, 5);
  const top = 1.2;
  const rowH = Math.max(0.9, Math.min(1.12, 4.8 / Math.max(sections.length, 1)));
  const noW = det.numbering === "none" ? 0 : 0.47;
  const titleX = list.x + noW;
  const titleW = Math.max(2.0, list.w - noW - 1.0);

  sections.forEach((section, i) => {
    const y = top + i * rowH;
    const no = section.no || numLabel(i, det.numbering);
    if (no) {
      addTextSafe(slide, no, {
        x: list.x, y: y + 0.02, w: 0.42, h: 0.26,
        fontSize: 9, minFontSize: 8,
        color: pickInk(light.bg, [light.accent, light.borderStrong, light.textMuted, light.text]),
        fontFace: fonts.body, bold: true,
      });
    }
    addTextSafe(slide, section.title, {
      x: titleX, y, w: titleW, h: 0.42,
      fontSize: 18, minFontSize: 13, color: light.text,
      fontFace: fonts.body, bold: true,
    });
    addTextSafe(slide, section.detail || "", {
      x: titleX, y: y + 0.4, w: titleW, h: 0.4,
      fontSize: 10.5, minFontSize: 9, color: light.textMuted,
      fontFace: fonts.body, lineHeight: 1.4,
    });
    addTextSafe(slide, String(section.page || "").padStart(2, "0"), {
      x: list.x + list.w - 0.95, y: y + 0.02, w: 0.95, h: 0.26,
      fontSize: 10, minFontSize: 9, color: light.textMuted,
      fontFace: fonts.body, align: "right",
    });
    if (det.divider === "rule" || det.divider === "tint") {
      addLine(slide, pres, list.x, y + rowH - 0.14, list.w, 0, light.border, 0.4);
    }
  });

  addTextSafe(slide, s.note || "页码与正文一致；目录不是装饰，是阅读路径。", {
    x: head.x, y: 6.18, w: head.w, h: 0.32,
    fontSize: 10, minFontSize: 9, color: light.textMuted,
    fontFace: fonts.body,
  });

  addPageNumber(slide, page, light.textMuted, fonts.body, total);
  slide.addNotes(s.notes || "目录页：让观众知道接下来会发生什么；不要放 8 行，也不要写满。");
}

// ---------- main ----------


/**
 * Post-process the generated package:
 *  1. turn the TITLE text boxes into real title placeholders (outline view,
 *     accessibility tree and "reuse slide" depend on it);
 *  2. give every slide layout a matching title placeholder;
 *  3. write an explicit `<c:manualLayout>` into each native chart so the
 *     plot area — and therefore every overlay annotation — is deterministic.
 */
async function postProcess(file, patches, stamp) {
  const JSZip = require("jszip");
  const fs = require("fs");
  const zip = await JSZip.loadAsync(fs.readFileSync(file));

  const TITLE_PH = '<p:ph type="title"/>';
  const LAYOUT_TITLE_SP =
    '<p:sp><p:nvSpPr><p:cNvPr id="900" name="Title Placeholder 1"/>' +
    '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr>' + TITLE_PH + "</p:nvPr></p:nvSpPr>" +
    '<p:spPr><a:xfrm><a:off x="640080" y="502920"/><a:ext cx="8229600" cy="822960"/></a:xfrm>' +
    '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>' +
    '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="zh-CN"/></a:p></p:txBody></p:sp>';

  const chartBySlide = new Map();
  patches.forEach((patch) => {
    const list = chartBySlide.get(patch.slideIndex) || [];
    list.push(patch);
    chartBySlide.set(patch.slideIndex, list);
  });

  // Stamp the deck so `audit <pptx>` can restore the style profile without the
  // spec, and so a stray file is identifiable later.
  if (stamp && zip.file("docProps/core.xml")) {
    let core = await zip.file("docProps/core.xml").async("string");
    const tag = (v) => String(v || "").trim().replace(/\s+/g, "-");
    const parts = [
      `ppt-aesthetic v${stamp.version}`,
      `mode=${stamp.mode}`,
      `family=${stamp.family || ""}`,
    ];
    if (stamp.subject) parts.push(`subject=${tag(stamp.subject)}`);
    if (stamp.colorPolicy) parts.push(`colorPolicy=${tag(stamp.colorPolicy)}`);
    if (stamp.framework) parts.push(`framework=${tag(stamp.framework)}`);
    const value = parts.join(" ");
    if (/<cp:keywords>[\s\S]*?<\/cp:keywords>/.test(core)) {
      core = core.replace(/<cp:keywords>[\s\S]*?<\/cp:keywords>/, `<cp:keywords>${value}</cp:keywords>`);
    } else {
      core = core.replace("</cp:coreProperties>", `<cp:keywords>${value}</cp:keywords></cp:coreProperties>`);
    }
    zip.file("docProps/core.xml", core);
  }

  const files = Object.keys(zip.files);
  for (const name of files) {
    if (!/^ppt\/slides\/slide\d+\.xml$/.test(name)) continue;
    let xml = await zip.file(name).async("string");

    // --- title placeholders ---
    xml = xml.replace(/<p:sp>[\s\S]*?<\/p:sp>/g, (block) => {
      if (!/name="TITLE"/.test(block)) return block;
      if (/<p:ph[\s/>]/.test(block)) return block;
      if (/<p:nvPr>\s*<\/p:nvPr>/.test(block)) {
        return block.replace(/<p:nvPr>\s*<\/p:nvPr>/, "<p:nvPr>" + TITLE_PH + "</p:nvPr>");
      }
      if (/<p:nvPr\s*\/>/.test(block)) {
        return block.replace(/<p:nvPr\s*\/>/, "<p:nvPr>" + TITLE_PH + "</p:nvPr>");
      }
      return block;
    });
    zip.file(name, xml);
  }

  // --- layout title placeholders ---
  for (const name of files) {
    if (!/^ppt\/slideLayouts\/slideLayout\d+\.xml$/.test(name)) continue;
    let xml = await zip.file(name).async("string");
    if (!/type="title"/.test(xml)) {
      xml = xml.replace("<p:spTree>", "<p:spTree>" + LAYOUT_TITLE_SP);
      zip.file(name, xml);
    }
  }

  // --- deterministic chart plot areas ---
  for (const [slideIndex, list] of chartBySlide.entries()) {
    const relsName = `ppt/slides/_rels/slide${slideIndex}.xml.rels`;
    if (!zip.file(relsName)) continue;
    const rels = await zip.file(relsName).async("string");
    const targets = [...rels.matchAll(/charts\/(chart\d+\.xml)/g)].map((m) => m[1]);
    for (let i = 0; i < list.length; i += 1) {
      const patch = list[i];
      const chartName = `ppt/charts/${targets[i]}`;
      if (!zip.file(chartName)) continue;
      const p = patch.plot;
      const manual =
        `<c:layout><c:manualLayout><c:layoutTarget val="inner"/>` +
        `<c:xMode val="edge"/><c:yMode val="edge"/>` +
        `<c:x val="${p.left}"/><c:y val="${p.top}"/>` +
        `<c:w val="${(p.right - p.left).toFixed(4)}"/><c:h val="${(p.bottom - p.top).toFixed(4)}"/>` +
        `</c:manualLayout></c:layout>`;
      const oldXml = await zip.file(chartName).async("string");
      const cleaned = oldXml.replace(/<c:plotArea>\s*<c:layout\/>/, "<c:plotArea>");
      zip.file(chartName, cleaned.replace("<c:plotArea>", "<c:plotArea>" + manual));
    }
  }

  const out = await zip.generateAsync({
    type: "nodebuffer",
    compression: "DEFLATE",
    compressionOptions: { level: 6 },
  });
  fs.writeFileSync(file, out);
}

function main() {
  const specPath = process.argv[2];
  const outPath = process.argv[3];

  if (!specPath || !outPath) {
    console.error("Usage: node scripts/build_deck.js <spec.json> <out.pptx>");
    process.exit(1);
  }

  const specFile = path.resolve(specPath);
  const specDir = path.dirname(specFile);
  const skillRoot = path.resolve(__dirname, "..");
  const spec = readJson(specFile);
  validateSpec(spec, { specDir, skillRoot });
  resolveVoice(spec);

  let palette;
  let palettePath = null;
  if (typeof spec.theme.palette === "string") {
    palettePath = resolveAsset(spec.theme.palette, specDir, skillRoot);
    palette = readJson(palettePath);
  } else {
    palette = spec.theme.palette;
  }

  const fonts = resolveFonts(spec);
  fonts.mono = spec.theme.monoFont || "JetBrains Mono";
  FONT_CTX = fonts;
  PALETTE_CTX = palette;

  const pres = new PptxGenJS();
  pres.layout = "LAYOUT_WIDE";
  pres.author = spec.meta.author || "ppt-aesthetic";
  pres.company = spec.meta.company || "";
  pres.subject = spec.meta.subtitle || "";
  pres.title = spec.meta.title || "Presentation";
  pres.lang = spec.meta.language || "zh-CN";
  pres.theme = {
    headFontFace: fonts.heading,
    bodyFontFace: fonts.body,
    lang: spec.meta.language || "zh-CN",
  };

  pres.defineSlideMaster({
    title: "MASTER_LIGHT",
    background: { color: hex(palette.roles.light.bg) },
  });
  pres.defineSlideMaster({
    title: "MASTER_DARK",
    background: { color: hex(palette.roles.dark.bg) },
  });
  pres.defineSlideMaster({
    title: "MASTER_ACCENT",
    background: { color: hex(palette.roles.light.solid) },
  });

  const total = spec.slides.length;
  // Ground and ornament are applied the moment a slide exists, so no renderer
  // has to know that a variation layer exists at all.
  const addSlideRaw = pres.addSlide.bind(pres);
  pres.addSlide = (opts = {}) => {
    const slide = addSlideRaw(opts);
    applySurface(slide, pres, opts.masterName);
    return slide;
  };
  let contentIndex = 0;
  spec.slides.forEach((s, index) => {
    const page = index + 1;
    PAGE_CTX = page;
    L = variation.resolveVariation(
      spec, s, index, contentIndex, VOICE && VOICE.name, noteWarning,
    );
    if (L.isContent) contentIndex += 1;
    VARIATION_LOG.push({
      page,
      type: s.type,
      seed: L.seed,
      enabled: L.enabled,
      ratio: L.layout.ratio,
      align: L.layout.align,
      titleZone: L.layout.titleZone,
      gutter: L.layout.gutter,
      anchor: L.layout.anchor,
      numbering: L.detail.numbering,
      divider: L.detail.divider,
      ornament: L.detail.ornament,
      ground: L.surface.ground,
    });
    const render = PAGE_RENDERERS[s.type];
    if (!render) throw new Error(`Unknown slide type: ${s.type} (index ${index})`);
    render({ pres, spec, palette, fonts, specDir, skillRoot, s, page, total });
  });

  const outFile = path.resolve(outPath);
  fs.mkdirSync(path.dirname(outFile), { recursive: true });

  pres.writeFile({ fileName: outFile })
    .then(() => postProcess(outFile, chartPatches, {
      version: require("../package.json").version,
      mode: (spec.style && spec.style.mode) || "restrained",
      family: (spec.style && spec.style.family) || (spec.theme && spec.theme.family),
      subject: (spec.meta && spec.meta.subject) || "",
      colorPolicy: (spec.meta && spec.meta.colorPolicy) || "",
      framework: (spec.meta && spec.meta.framework) || "",
    }))
    .then(() => {
      const fitFile = outFile.replace(/\.pptx$/i, ".fit.json");
      fs.writeFileSync(fitFile, JSON.stringify({
        version: require("../package.json").version,
        deck: path.basename(outFile),
        voice: VOICE ? VOICE.name : "studio",
        density: DENSITY_NAME,
        margin: Number(M.toFixed(3)),
        contentWidth: Number(CONTENT_W.toFixed(3)),
        fonts: { heading: fonts.heading, body: fonts.body, mono: fonts.mono },
        slides: spec.slides.map((s, i) => ({ page: i + 1, type: s.type })),
        variation: VARIATION_LOG,
        structures: STRUCT_REPORT,
        blocks: FIT_REPORT,
        warnings: BUILD_WARNINGS,
      }, null, 2));
      if (palettePath) {
        const patch = spawnSync(
          PY,
          [
            path.join(__dirname, "patch_theme.py"),
            outFile,
            palettePath,
            "--heading", fonts.heading,
            "--body", fonts.body,
          ],
          { stdio: "inherit" }
        );
        if (patch.status !== 0) {
          console.warn(
            `Theme patch failed (${PY} scripts/patch_theme.py): the PPTX is usable but keeps ` +
            "default theme colours. Install Python 3 or point PYTHON at the interpreter."
          );
        }
      }
      if (BUILD_WARNINGS.length) {
        for (const w of BUILD_WARNINGS) {
          let label;
          if (w.type === "DISPLAY_SHRINK") label = `${w.requested}pt -> ${w.actual}pt (${w.pct}%)`;
          else if (w.type === "DISPLAY_OVERFLOW") label = `${w.width}in > ${w.box}in at ${w.size}pt`;
          else if (w.type === "TEXT_ON_BLOCK") label = `contrast ${w.ratio}:1 on its block`;
          else if (w.type === "LOW_GROUND_CONTRAST") label = `best ink ${w.picked} = ${w.ratio}:1`;
          else label = w.type;
          console.warn(`warning [${w.type}] page ${w.page}: ${label} — "${w.text || ""}"`);
        }
        console.warn(`warning: ${BUILD_WARNINGS.length} layout warning(s); see above.`);
        if (process.argv.includes("--strict")) process.exitCode = 3;
      }
      console.log(`Wrote ${outFile}`);
      console.log(`Slides: ${spec.slides.length}`);
      if (BUILD_WARNINGS.length) console.log(`Warnings: ${BUILD_WARNINGS.length}`);
    })
    .catch((err) => {
      console.error(err);
      process.exit(1);
    });
}

main();

"use strict";

/**
 * Variation layer — the difference between "seven decks that share one
 * skeleton" and "seven decks that share one system".
 *
 * The builder used to hard-code the geometry of every page type: a bullets
 * page always put its body at x = M + 0.85, w = 4.9 and its detail column at
 * x = 6.15, w = 6.0, whatever the deck was about. `voice` only moved the page
 * margin and the typeface, so a batch of decks differed in the frame and
 * nothing else. This module turns the skeleton itself into a parameter.
 *
 * Three independent axes, resolved per page:
 *
 *   layout  — column ratio, which side carries the primary column, title zone,
 *             gutter. This is the axis a reader notices first.
 *   detail  — list numbering style, divider construction, ornament. This is
 *             the axis that makes two decks feel like different houses.
 *   surface — ground treatment behind the content (plain / tint band / side
 *             field / split band / grain). This is the axis that changes the
 *             picture of the page before anything is read.
 *
 * Resolution order, highest priority first:
 *
 *   1. the slide's own `composition` / `detail` / `ground` (explicit wins);
 *   2. `meta.variation` deck defaults (deck-level coherence);
 *   3. a deterministic cycle derived from the deck seed (page-level variety).
 *
 * (`layout` and `surface` are already taken in the spec: `layout` is a free
 * string used by a few renderers, `surface` is the paper/dark switch for quote
 * and closing pages. The variation layer therefore uses `composition`, `detail`
 * and `ground`.)
 *
 * Determinism matters: the same spec must always build the same deck, so the
 * "random" choice is a hash of the seed plus an axis key, not Math.random().
 * Within one axis the options are visited as a seeded permutation, so two
 * neighbouring pages never land on the same option and the deck still reads as
 * one system rather than a slot machine.
 *
 * Legal note: the option sets below are distilled from public layout research
 * (see references/variation.md for sources). No third-party template, theme or
 * code is reproduced here.
 */

// ---------- deterministic hashing ----------

function hash32(str) {
  let h = 0x811c9dc5;
  const s = String(str);
  for (let i = 0; i < s.length; i += 1) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h >>> 0;
}

/** Seeded Fisher–Yates: the same (seed, key) always yields the same order. */
function permutation(seed, key, n) {
  const idx = [];
  for (let i = 0; i < n; i += 1) idx.push(i);
  for (let i = n - 1; i > 0; i -= 1) {
    const j = hash32(`${seed}|${key}|${i}`) % (i + 1);
    const tmp = idx[i];
    idx[i] = idx[j];
    idx[j] = tmp;
  }
  return idx;
}

/**
 * Visit the option set as a permutation, one step per page. Page 3 of a deck
 * with four options gets option perm[3 % 4]; page 5 gets perm[1] again, which
 * is deliberate — a deck that never repeats a ratio reads as noise, and one
 * that never changes reads as a template.
 */
function cyclePick(seed, key, options, index) {
  if (!options.length) return null;
  const perm = permutation(seed, key, options.length);
  return options[perm[((index % options.length) + options.length) % options.length]];
}

// ---------- option sets ----------

/**
 * Column ratios are written primary:secondary with the primary column always
 * the wider one; `align` decides which side it sits on. Nothing in the
 * automatic set lands between 0.42 and 0.58 of the content width, because
 * audit_layout.py flags a near-50/50 split as EQUAL_COLUMNS unless the page is
 * a true comparison. "1:1" therefore stays available but is never auto-picked.
 */
const RATIOS = ["5:7", "4:8", "3:7", "5:9"];
const EXPLICIT_RATIOS = ["1:1", "6:6", "2:3", "3:2", "6:5", "5:6", "7:5", "8:4", "9:5", "7:3"];
const ALIGNS = ["left", "right"];
const TITLE_ZONES = ["top", "upper"];
const GUTTERS = [0.34, 0.48, 0.66];
const NUMBERING = ["dash", "dot", "roman", "none"];
/**
 * `num` (01 / 02 / 03) is explicit-only: it was the only numbering the builder
 * ever produced, and audit_style.py reports five or more pages of standalone
 * two-digit numbers as DECORATIVE_NUMBERS — a consulting-template tell.
 */
const EXPLICIT_NUMBERING = ["num"];
const DIVIDERS = ["rule", "gap", "tint", "none"];
/**
 * Ornaments are rhythm, not wallpaper: the automatic set excludes `edge-bar`,
 * which audit_style.py reads as ACCENT_STRIPE on every page it touches, and
 * the resolver only switches an ornament on for roughly one page in three.
 */
const ORNAMENTS = ["none", "corner-tick", "grid-dots"];
const EXPLICIT_ORNAMENTS = ["edge-bar"];
/**
 * Grounds are drawn from the palette's *neutral* ramp, never from the brand
 * ramp: audit_color.py measures neutral share against the declared colour
 * policy, and a brand-tinted field on every page would quietly push a
 * `neutral` deck into NEUTRAL_STARVED. A warm-grey field changes the picture of
 * the page without touching the colour budget.
 */
const GROUNDS = ["plain", "tint-band", "field-left", "field-right", "split-band", "dot-field"];

/**
 * Pages whose composition is the message. Their title may move and a ground
 * may sit behind them.
 */
const CONTENT_TYPES = new Set([
  "bullets", "two-column", "memo", "metrics", "table",
  "chart", "matrix", "ledger", "timeline", "contents",
]);

/**
 * Pages that own the whole canvas (cover, poster, statement, image…). A ground
 * behind them fights the composition, so they only take the anchor axis.
 */
const ANCHOR_TYPES = new Set([
  "cover", "cover-type", "section", "statement", "quote", "closing",
  "poster", "display", "stage", "image", "linework", "panel", "zine", "editorial",
]);

const TITLE_ZONE_Y = { top: 0.55, upper: 0.92 };
const CONTENT_TOP = { top: 1.95, upper: 2.28 };

// ---------- validation helpers ----------

function known(value, options) {
  return options.includes(value);
}

function ratioParts(ratio) {
  const [a, b] = String(ratio).split(":").map(Number);
  if (!a || !b) return null;
  return { a, b };
}

/**
 * Turn a ratio + side into concrete columns. `primary` is the wider column and
 * is placed on the requested side; `secondary` takes what is left.
 */
function splitGeometry(margin, contentWidth, ratio, align, gutter) {
  const parts = ratioParts(ratio) || { a: 5, b: 7 };
  const g = gutter;
  const usable = contentWidth - g;
  // Primary is the wider column regardless of how the ratio was written.
  const wide = Math.max(parts.a, parts.b);
  const narrow = Math.min(parts.a, parts.b);
  const wideW = usable * (wide / (wide + narrow));
  const narrowW = usable - wideW;
  const primaryLeft = align !== "right";
  const leftW = primaryLeft ? wideW : narrowW;
  const rightW = primaryLeft ? narrowW : wideW;
  return {
    ratio,
    align: primaryLeft ? "left" : "right",
    gutter: g,
    primary: { x: primaryLeft ? margin : margin + leftW + g, w: wideW },
    secondary: { x: primaryLeft ? margin + wideW + g : margin, w: narrowW },
    left: { x: margin, w: leftW },
    right: { x: margin + leftW + g, w: rightW },
    primaryShare: wide / (wide + narrow),
  };
}

/**
 * Anchor pages get a horizontal anchor instead of a split: the text block is
 * pinned left, right or centred, and its width is capped so a full-width
 * measure never returns. This is the cheapest possible way to stop four
 * statement pages in four decks from all being "left-aligned, full width".
 */
function anchorGeometry(margin, contentWidth, anchor) {
  const cap = { left: 0.78, right: 0.78, center: 0.66 }[anchor] || 0.78;
  const w = contentWidth * cap;
  if (anchor === "right") return { x: margin + contentWidth - w, w, align: "right", anchor };
  if (anchor === "center") return { x: margin + (contentWidth - w) / 2, w, align: "center", anchor };
  return { x: margin, w, align: "left", anchor: "left" };
}

// ---------- resolution ----------

function deckSeed(spec, voiceName) {
  const meta = spec.meta || {};
  const variation = meta.variation;
  if (typeof variation === "string" && variation && variation !== "off") return variation;
  if (variation && typeof variation === "object" && variation.seed) return String(variation.seed);
  const palette = (spec.theme && spec.theme.palette) || "";
  return `${meta.title || "deck"}|${voiceName || "studio"}|${palette}`;
}

function variationEnabled(spec) {
  const variation = spec.meta && spec.meta.variation;
  if (variation === false || variation === "off") return false;
  return true;
}

/**
 * Resolve the three axes for one page.
 *
 * @param {object} spec   whole deck spec
 * @param {object} slide  the slide being rendered
 * @param {number} index  0-based slide index
 * @param {number} contentIndex  0-based index among content pages only, so the
 *        cycle steps once per content page rather than once per page
 * @param {string} voiceName
 * @param {function} warn  (code, detail) => void
 */
function resolveVariation(spec, slide, index, contentIndex, voiceName, warn = () => {}) {
  const enabled = variationEnabled(spec);
  const seed = deckSeed(spec, voiceName);
  const type = slide.type;
  const isContent = CONTENT_TYPES.has(type);
  const isAnchor = ANCHOR_TYPES.has(type);
  const meta = (spec.meta && typeof spec.meta.variation === "object" && spec.meta.variation) || {};
  const explicitLayout = slide.composition && typeof slide.composition === "object" ? slide.composition : {};
  const explicitDetail = slide.detail && typeof slide.detail === "object" ? slide.detail : {};
  const explicitGround = typeof slide.ground === "string" ? slide.ground : undefined;

  const take = (value, options, code, fallback) => {
    if (value === undefined || value === null) return fallback;
    if (known(value, options)) return value;
    warn("UNKNOWN_VARIATION", { page: index + 1, axis: code, value, allowed: options });
    return fallback;
  };

  // --- layout axis ---
  const autoRatio = cyclePick(seed, "ratio", RATIOS, contentIndex);
  const ratio = take(
    explicitLayout.ratio !== undefined ? explicitLayout.ratio : meta.ratio,
    [...RATIOS, ...EXPLICIT_RATIOS],
    "layout.ratio",
    autoRatio,
  );
  const align = take(
    explicitLayout.align !== undefined ? explicitLayout.align : meta.align,
    ALIGNS,
    "layout.align",
    cyclePick(seed, "align", ALIGNS, contentIndex),
  );
  const titleZone = take(
    explicitLayout.titleZone !== undefined ? explicitLayout.titleZone : meta.titleZone,
    TITLE_ZONES,
    "layout.titleZone",
    cyclePick(seed, "titleZone", TITLE_ZONES, contentIndex),
  );
  const gutter = take(
    explicitLayout.gutter !== undefined ? explicitLayout.gutter : meta.gutter,
    GUTTERS,
    "layout.gutter",
    cyclePick(seed, "gutter", GUTTERS, contentIndex),
  );
  const anchor = take(
    explicitLayout.anchor !== undefined ? explicitLayout.anchor : meta.anchor,
    ["left", "right", "center"],
    "layout.anchor",
    cyclePick(seed, "anchor", ["left", "right", "center"], index),
  );

  // --- detail axis (deck-level by default: numbering is house style) ---
  const numbering = take(
    explicitDetail.numbering !== undefined ? explicitDetail.numbering : meta.numbering,
    [...NUMBERING, ...EXPLICIT_NUMBERING],
    "detail.numbering",
    cyclePick(seed, "numbering", NUMBERING, 0),
  );
  const divider = take(
    explicitDetail.divider !== undefined ? explicitDetail.divider : meta.divider,
    DIVIDERS,
    "detail.divider",
    cyclePick(seed, "divider", DIVIDERS, contentIndex),
  );
  const ornament = take(
    explicitDetail.ornament !== undefined ? explicitDetail.ornament : meta.ornament,
    [...ORNAMENTS, ...EXPLICIT_ORNAMENTS],
    "detail.ornament",
    cyclePick(seed, "ornament", ORNAMENTS, 0),
  );
  // An ornament on every page stops being an accent and becomes a template.
  // One page in three carries it; an explicit per-page `detail.ornament`
  // overrides the rhythm.
  const ornamentOn = explicitDetail.ornament !== undefined
    ? ornament !== "none"
    : (ornament !== "none" && index % 3 === 1);

  // --- surface axis ---
  const ground = take(
    explicitGround !== undefined ? explicitGround : meta.ground,
    GROUNDS,
    "ground",
    cyclePick(seed, "ground", GROUNDS, contentIndex),
  );

  const frozen = !enabled;
  const effectiveGround = frozen || !isContent ? "plain" : ground;
  const effectiveOrnament = frozen ? "none" : ornament;

  return {
    enabled,
    seed,
    type,
    isContent,
    isAnchor,
    layout: {
      ratio,
      align,
      titleZone,
      gutter,
      anchor,
      titleY: TITLE_ZONE_Y[titleZone] || TITLE_ZONE_Y.top,
      contentTop: CONTENT_TOP[titleZone] || CONTENT_TOP.top,
    },
    detail: { numbering, divider, ornament: effectiveOrnament, ornamentOn },
    surface: { ground: effectiveGround },
  };
}

module.exports = {
  hash32,
  permutation,
  cyclePick,
  splitGeometry,
  anchorGeometry,
  resolveVariation,
  variationEnabled,
  deckSeed,
  sets: {
    RATIOS, EXPLICIT_RATIOS, ALIGNS, TITLE_ZONES, GUTTERS,
    NUMBERING, EXPLICIT_NUMBERING, DIVIDERS, ORNAMENTS, EXPLICIT_ORNAMENTS, GROUNDS,
    CONTENT_TYPES: [...CONTENT_TYPES], ANCHOR_TYPES: [...ANCHOR_TYPES],
  },
};

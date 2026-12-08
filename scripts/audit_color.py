#!/usr/bin/env python3
"""Audit the colour architecture of a PPTX deck.

The audit is deliberately *area-based*, not "count the swatches".  It separates
three layers that decks usually mix up:

1. ground / ink / neutral shapes (the quiet layer),
2. designed chromatic areas (fills that carry the palette),
3. photography (pictures are reported but excluded from palette shares).

That separation matters: an event deck can be 60% blue because the event photos
are blue, while the design system is still dark green + white + red.

Photos are measured separately (`picture_chroma`) so a full-colour food deck is
not called monochrome just because its painted ground is paper.  When the deck
declares `meta.subject` + `meta.colorPolicy=carry`, the audit also checks for
"neutral but no photo colour", single-ground monotony and a timid palette.

Usage:
    python3 scripts/audit_color.py deck.pptx
    python3 scripts/audit_color.py deck.pptx --json out.json --md out.md --strict

Exit code is 1 only with --strict and a score below 85 or a high finding.
"""
from __future__ import annotations

import argparse
import colorsys
import io
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, asdict
from pathlib import Path

from pptx import Presentation
from pptx.enum.dml import MSO_FILL
from pptx.enum.shapes import MSO_SHAPE_TYPE
from PIL import Image

EMU = 914400.0
PAGE_W = 13.333
PAGE_H = 7.5
PAGE_AREA = PAGE_W * PAGE_H

# Subjects where colour is evidence, not decoration.  Unknown subjects fall
# back to "balanced"; the author can override with meta.colorPolicy.
COLOR_CARRY_SUBJECTS = {
    "food", "beverage", "agriculture", "hospitality", "travel", "culture",
    "retail", "fashion", "beauty", "sports", "gaming", "automotive",
    "real-estate", "personal",
}


def _rgb_hex(color_format) -> str | None:
    try:
        rgb = color_format.rgb
    except Exception:
        return None
    if rgb is None:
        return None
    return "#" + str(rgb).upper()


def _fill_hex(shape) -> str | None:
    try:
        if shape.fill.type != MSO_FILL.SOLID:
            return None
        return _rgb_hex(shape.fill.fore_color)
    except Exception:
        return None


def _line_hex(shape) -> str | None:
    try:
        color = shape.line.color
        if color.type is None:
            return None
        return _rgb_hex(color)
    except Exception:
        return None


def _line_data_weight(shape) -> float:
    """Only count deliberate, visible lines as data ink.

    Hairline rulers and 0.4–0.6 pt borders are structure, not data.  Counting
    them would turn every page's grid into a fake "data colour".
    """
    try:
        width = shape.line.width
        if width is None or width.pt < 0.75:
            return 0.0
        w = abs(shape.width / EMU)
        h = abs(shape.height / EMU)
        if w + h < 0.5:
            return 0.0
        return 0.35 * min(1.0, (w + h) / 4.0)
    except Exception:
        return 0.0


def _chart_colors(shape) -> list[str]:
    """Return distinct chromatic series colours from a native chart.

    Charts are data, not painted wall area.  They are reported as a separate
    data layer so a 95%-neutral deck with a four-colour donut is not called
    "monochrome" just because the chart XML is not a normal shape fill.
    """
    if not getattr(shape, "has_chart", False):
        return []
    colors: list[str] = []
    try:
        chart = shape.chart
        for plot in chart.plots:
            for series in plot.series:
                # Pie/doughnut point fills carry the category palette.
                point_colors = []
                try:
                    for point in series.points:
                        fill = point.format.fill
                        if fill.type == MSO_FILL.SOLID:
                            rgb = _rgb_hex(fill.fore_color)
                            if rgb:
                                point_colors.append(rgb)
                except Exception:
                    point_colors = []
                if point_colors:
                    colors.extend(point_colors)
                    continue
                fill = series.format.fill
                if fill.type == MSO_FILL.SOLID:
                    rgb = _rgb_hex(fill.fore_color)
                    if rgb:
                        colors.append(rgb)
                        continue
                line = series.format.line
                try:
                    if line.color.type is not None:
                        rgb = _rgb_hex(line.color)
                        if rgb:
                            colors.append(rgb)
                except Exception:
                    pass
    except Exception:
        pass
    seen = []
    for color in colors:
        if classify(color, 0.03) != "neutral" and color not in seen:
            seen.append(color)
    return seen


def _text_runs(shape):
    if not getattr(shape, "has_text_frame", False):
        return
    for paragraph in shape.text_frame.paragraphs:
        for run in paragraph.runs:
            text = run.text.strip()
            if not text:
                continue
            color = None
            try:
                color = _rgb_hex(run.font.color)
            except Exception:
                color = None
            if color:
                size = run.font.size.pt if run.font.size else 18.0
                # A light weight: text is colour evidence, not a painted area.
                yield color, len(text) * (size ** 2) * 0.00018


def _walk(shapes):
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _walk(shape.shapes)
        else:
            yield shape


def _picture_chroma(picture) -> float:
    """Mean RGB chroma of a picture, 0..1.  Photos are still excluded from
    painted-area shares; this is a separate "does the photography carry
    colour?" signal so an image-led food deck is not called monochrome."""
    try:
        blob = picture.image.blob
        with Image.open(io.BytesIO(blob)) as im:
            im = im.convert("RGB")
            im.thumbnail((64, 64))
            pixels = list(im.getdata())
        if not pixels:
            return 0.0
        return sum(max(p) - min(p) for p in pixels) / len(pixels) / 255.0
    except Exception:
        return 0.0


def _layout_bg(slide) -> str:
    for obj in (slide.slide_layout, slide.slide_layout.slide_master):
        try:
            fill = obj.background.fill
            if fill.type == MSO_FILL.SOLID:
                rgb = _rgb_hex(fill.fore_color)
                if rgb:
                    return rgb
        except Exception:
            continue
    return "#FFFFFF"


def _chroma(hex_color: str) -> float:
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return max(r, g, b) - min(r, g, b)


def _hsv(hex_color: str):
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return colorsys.rgb_to_hsv(r, g, b)


def classify(hex_color: str, chroma_floor: float = 0.085) -> str:
    """Classify by chroma, not HSV saturation.

    Near-black blue-greens such as #0C1116 have a high HSV saturation but read
    as neutral.  Chroma is the honest measure of "is this a colour?"  The
    default floor is calibrated for painted wall area; the data layer uses a
    lower floor because a muted sage data mark is still a data colour.
    """
    h, s, v = _hsv(hex_color)
    if _chroma(hex_color) < chroma_floor or v < 0.055:
        return "neutral"
    hue = h * 360
    if hue < 15 or hue >= 345:
        return "red"
    if hue < 40:
        return "orange"
    if hue < 65:
        return "gold"
    if hue < 160:
        return "green"
    if hue < 190:
        return "teal"
    if hue < 260:
        return "blue"
    if hue < 320:
        return "purple"
    return "magenta"


def is_near_black_or_white(hex_color: str) -> bool:
    _, _, v = _hsv(hex_color)
    return v <= 0.035 or v >= 0.985


@dataclass
class SlideColor:
    slide: int
    ground: str
    neutral_share: float
    chromatic_share: float
    families: dict[str, float]
    chromatic: list[dict]
    picture_share: float
    picture_chroma: float
    color_field: bool
    data_families: dict[str, float]
    chart_families: dict[str, float]
    data_colors: list[str]
    notes: list[str]


def analyze_slide(slide, index: int) -> SlideColor:
    ground = _layout_bg(slide)
    weights: list[tuple[str, float, str]] = [(ground, PAGE_AREA, "ground")]
    notes: list[str] = []
    pure_bw = 0

    picture_area = 0.0
    picture_weighted_chroma = 0.0
    data_color_weights: dict[str, float] = defaultdict(float)
    chart_color_weights: dict[str, float] = defaultdict(float)
    for shape in _walk(slide.shapes):
        try:
            w = max(0.0, shape.width / EMU)
            h = max(0.0, shape.height / EMU)
        except Exception:
            continue
        area = min(w * h, PAGE_AREA)
        if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            picture_area += area
            picture_weighted_chroma += area * _picture_chroma(shape)
            continue
        chart_colors = _chart_colors(shape)
        for color in chart_colors:
            data_color_weights[color] += 1.0
            chart_color_weights[color] += 1.0
        line_color = _line_hex(shape)
        line_weight = _line_data_weight(shape)
        if line_color and line_weight and classify(line_color, 0.03) != "neutral":
            data_color_weights[line_color] += line_weight
        fill = _fill_hex(shape)
        if fill:
            if is_near_black_or_white(fill):
                pure_bw += 1
            weights.append((fill, area, "fill"))
        for color, weight in _text_runs(shape):
            if is_near_black_or_white(color):
                pure_bw += 1
            weights.append((color, weight, "text"))

    total = sum(w for _, w, _ in weights) or 1.0
    family_weights: dict[str, float] = defaultdict(float)
    color_weights: dict[str, float] = defaultdict(float)
    neutral = 0.0
    for color, weight, _ in weights:
        family = classify(color)
        color_weights[color] += weight
        if family == "neutral":
            neutral += weight
        else:
            family_weights[family] += weight

    chromatic = total - neutral
    families = {
        k: round(v / total * 100, 1)
        for k, v in sorted(family_weights.items(), key=lambda kv: -kv[1])
        if v / total * 100 >= 1.0
    }
    data_family_weights: dict[str, float] = defaultdict(float)
    for color, weight in data_color_weights.items():
        data_family_weights[classify(color, 0.03)] += weight
    data_total = sum(data_family_weights.values()) or 1.0
    data_families = {
        k: round(v / data_total * 100, 1)
        for k, v in sorted(data_family_weights.items(), key=lambda kv: -kv[1])
        if v / data_total * 100 >= 1.0
    }
    chart_total = sum(chart_color_weights.values()) or 1.0
    chart_families = {
        k: round(sum(w for c, w in chart_color_weights.items() if classify(c, 0.03) == k) / chart_total * 100, 1)
        for k in {classify(c, 0.03) for c in chart_color_weights}
    }
    chart_families = {k: v for k, v in sorted(chart_families.items(), key=lambda kv: -kv[1]) if v >= 1.0}
    data_colors = [
        {"hex": c, "share": round(w / data_total * 100, 1), "family": classify(c, 0.03)}
        for c, w in sorted(data_color_weights.items(), key=lambda kv: -kv[1])[:6]
    ]
    if data_colors:
        notes.append("native chart/line colours reported as data layer, not painted area")

    top_colors = [
        {"hex": c, "share": round(w / total * 100, 1), "family": classify(c)}
        for c, w in sorted(color_weights.items(), key=lambda kv: -kv[1])[:6]
        if w / total * 100 >= 0.8
    ]

    if pure_bw > 2:
        notes.append(f"{pure_bw} near pure black/white colour uses")
    if picture_area / PAGE_AREA > 0.45:
        notes.append("photo-led page; photo colour excluded from palette shares")

    return SlideColor(
        slide=index,
        ground=ground,
        neutral_share=round(max(0.0, neutral / total * 100), 1),
        chromatic_share=round(max(0.0, chromatic / total * 100), 1),
        families=families,
        chromatic=top_colors,
        picture_share=round(picture_area / PAGE_AREA * 100, 1),
        picture_chroma=round(
            picture_weighted_chroma / picture_area if picture_area else 0.0, 3
        ),
        color_field=chromatic / total >= 0.55,
        data_families=data_families,
        chart_families=chart_families,
        data_colors=data_colors,
        notes=notes,
    )


MODE_PROFILES = {
    # Quiet corporate / editorial. Colour is seasoning; the ground stays neutral.
    "restrained": {
        "neutral_high": 30, "neutral_medium": 40,
        "hue_high": 5, "hue_medium": 4,
        "swatch_high": 14, "swatch_medium": 10,
        "accents_per_page": 3, "field_ratio": 0.3,
    },
    # Poster / ad-school. Saturation and multi-hue blocks are the point;
    # the rules that still apply are hierarchy, legibility and rhythm.
    "expressive": {
        # A poster can be 100% chromatic; only an accidental near-monochrome
        # with no colour decision at all is worth flagging.
        "neutral_high": 0, "neutral_medium": 0,
        "hue_high": 8, "hue_medium": 6,
        "swatch_high": 26, "swatch_medium": 18,
        "accents_per_page": 7, "field_ratio": 0.6,
    },
}


def _subject_policy(prs) -> tuple[str, str]:
    """Read the builder stamp.  An absent policy is inferred from the subject;
    an absent subject stays 'balanced' so old decks behave exactly as before."""
    raw = ""
    try:
        raw = prs.core_properties.keywords or ""
    except Exception:
        pass
    m = re.search(r"subject=([^\s]+)", raw)
    subject = m.group(1).strip().lower() if m else ""
    m = re.search(r"colorPolicy=([^\s]+)", raw)
    policy = m.group(1).strip().lower() if m else ""
    if policy not in {"carry", "balanced", "neutral"}:
        policy = "carry" if subject in COLOR_CARRY_SUBJECTS else "balanced"
    return subject, policy


def audit(pptx: Path, mode: str = "restrained") -> dict:
    prof = MODE_PROFILES.get(mode, MODE_PROFILES["restrained"])
    prs = Presentation(str(pptx))
    slides = [analyze_slide(s, i + 1) for i, s in enumerate(prs.slides)]
    if not slides:
        return {"deck": str(pptx), "score": 0, "verdict": "FAIL", "findings": [{"severity": "high", "code": "EMPTY", "message": "no slides"}]}

    subject, color_policy = _subject_policy(prs)
    avg_neutral = sum(s.neutral_share for s in slides) / len(slides)
    avg_picture_share = sum(s.picture_share for s in slides) / len(slides)
    picture_area = sum(s.picture_share for s in slides)
    avg_picture_chroma = (
        sum(s.picture_share * s.picture_chroma for s in slides) / picture_area
        if picture_area else 0.0
    )
    picture_color_pages = sum(
        1 for s in slides if s.picture_share >= 20 and s.picture_chroma >= 0.07
    )
    photo_carries = (
        picture_color_pages >= max(1, len(slides) // 3)
        and avg_picture_chroma >= 0.10
    )
    ground_families = Counter(classify(s.ground) for s in slides)
    dominant_ground_share = max(ground_families.values()) / len(slides)
    max_families = max(len(s.families) for s in slides)
    all_chromatic = Counter()
    for s in slides:
        for item in s.chromatic:
            if item["family"] != "neutral" and item["share"] >= 1.0:
                all_chromatic[item["hex"]] += item["share"]
    unique_chromatic = len(all_chromatic)
    color_field_pages = sum(1 for s in slides if s.color_field)
    chart_pages = sum(1 for s in slides if s.chart_families)
    data_families_all = Counter()
    chart_families_all = Counter()
    data_colors_all = Counter()
    for s in slides:
        for family, share in s.data_families.items():
            data_families_all[family] += share
        for family, share in s.chart_families.items():
            chart_families_all[family] += share
        for item in s.data_colors:
            data_colors_all[item["hex"]] += item["share"]

    findings: list[dict] = []
    score = 100

    if avg_neutral < prof["neutral_high"]:
        findings.append({"severity": "high", "code": "NEUTRAL_STARVED", "message": f"average neutral share {avg_neutral:.1f}% < {prof['neutral_high']}% (mode: {mode}); the deck has no quiet ground"})
        score -= 25
    elif avg_neutral < prof["neutral_medium"]:
        findings.append({"severity": "medium", "code": "NEUTRAL_LOW", "message": f"average neutral share {avg_neutral:.1f}% < {prof['neutral_medium']}% (mode: {mode}); colour is carrying too much structure"})
        score -= 15

    # A quiet ground is not a defect. MONOCHROME means "no chromatic content
    # anywhere" — if the data layer carries colour, say so separately instead
    # of silently waiving the finding.
    data_families = len(chart_families_all)
    if avg_neutral > 88 and data_families < 2:
        if photo_carries:
            findings.append({"severity": "info", "code": "PHOTO_COLOUR_CARRY", "message": f"painted areas are {avg_neutral:.1f}% neutral, but {picture_color_pages}/{len(slides)} pages carry colour in photography (mean picture chroma {avg_picture_chroma:.2f}); do not 'fix' this by tinting the photos"})
        else:
            findings.append({"severity": "low", "code": "MONOCHROME", "message": f"average neutral share {avg_neutral:.1f}% > 88% and the data layer adds fewer than 2 hue families; the deck may read as one hue + grey"})
            score -= 5
    elif avg_neutral > 88:
        findings.append({"severity": "info", "code": "GROUND_ONLY_NEUTRAL", "message": f"average neutral share {avg_neutral:.1f}% > 88%; the ground carries no colour and {data_families} hue families live only in the data layer. Intentional for chart-led pages; add material colour if the deck needs warmth."})

    # Subject-aware monotony checks.  These only run when the deck declares
    # that colour is evidence (food, place, product, fashion...).  A neutral
    # corporate document should not be punished for being neutral.
    if color_policy == "carry" and not photo_carries:
        if avg_neutral > 84:
            findings.append({"severity": "high", "code": "COLOUR_CARRY_NEUTRAL", "message": f"subject '{subject or 'unspecified'}' is colour-carrying, but painted areas are {avg_neutral:.1f}% neutral and no photo carries enough chroma; restore material/product colour before adding decoration"})
            score -= 22
        elif avg_neutral > 76:
            findings.append({"severity": "medium", "code": "COLOUR_CARRY_NEUTRAL", "message": f"subject '{subject or 'unspecified'}' is colour-carrying, but painted areas are {avg_neutral:.1f}% neutral; keep the quiet ground, but let one material or product colour carry a section"})
            score -= 12
        if len(slides) >= 6 and color_field_pages == 0 and dominant_ground_share >= 0.85:
            findings.append({"severity": "medium", "code": "GROUND_MONOTONY", "message": f"{dominant_ground_share:.0%} of slides share one ground family and there is no colour-field page; add one counter-climate page (deep field, full-bleed image, or material colour)"})
            score -= 10
        if max_families <= 2 and color_field_pages == 0:
            findings.append({"severity": "medium", "code": "PALETTE_TIMID", "message": f"colour-carrying subject uses at most {max_families} hue families and no colour-field page; this is the 'one beige + one brown' failure mode"})
            score -= 8

    if max_families > prof["hue_high"]:
        findings.append({"severity": "high", "code": "HUE_SPRAWL", "message": f"one slide uses {max_families} chromatic hue families; ceiling for {mode} is {prof['hue_high']}"})
        score -= 25
    elif max_families > prof["hue_medium"]:
        findings.append({"severity": "medium", "code": "HUE_SPRAWL", "message": f"one slide uses {max_families} chromatic hue families; tighten toward {prof['hue_medium']}"})
        score -= 12

    if unique_chromatic > prof["swatch_high"]:
        findings.append({"severity": "medium", "code": "TOO_MANY_SWATCHES", "message": f"{unique_chromatic} distinct chromatic colours; ceiling for {mode} is {prof['swatch_high']}"})
        score -= 15
    elif unique_chromatic > prof["swatch_medium"]:
        findings.append({"severity": "low", "code": "TOO_MANY_SWATCHES", "message": f"{unique_chromatic} distinct chromatic colours; check for accidental drift"})
        score -= 7

    accent_overuse = []
    for s in slides:
        if s.color_field:
            continue
        chromatic_items = [c for c in s.chromatic if c["family"] != "neutral"]
        if len(chromatic_items) > prof["accents_per_page"]:
            accent_overuse.append(s.slide)
    if accent_overuse:
        findings.append({"severity": "medium", "code": "ACCENT_OVERUSE", "message": f"slides {accent_overuse} exceed {prof['accents_per_page']} chromatic colours outside a colour-field page"})
        score -= min(20, 8 * len(accent_overuse))

    if mode == "expressive":
        # Expressive decks have no neutral budget, so rhythm replaces it: the
        # ground may jump, but it must not sit on the same card for four pages.
        def _lum(h):
            h = h.lstrip("#")
            vals = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            vals = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
            return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]

        repeated, run, prev = [], 1, slides[0].ground if slides else None
        for s in slides[1:]:
            same = abs(_lum(s.ground) - _lum(prev)) < 0.04
            run = run + 1 if same else 1
            if run > 3:
                repeated.append(s.slide)
            prev = s.ground
        if repeated:
            findings.append({"severity": "medium", "code": "GROUND_REPEAT", "message": f"slides {repeated} continue the same ground for 4+ pages; break the run with a different value or a full-bleed image"})
            score -= min(16, 6 * len(repeated))

    if mode != "expressive" and color_field_pages > max(1, round(len(slides) * prof["field_ratio"])):
        findings.append({"severity": "medium", "code": "COLOUR_FIELD_RHYTHM", "message": f"{color_field_pages}/{len(slides)} pages are >55% chromatic; ceiling for {mode} is {prof['field_ratio']:.0%}"})
        score -= 12

    pure_bw = sum(1 for s in slides if any("pure black/white" in n for n in s.notes))
    if pure_bw:
        findings.append({"severity": "low", "code": "PURE_BW", "message": f"{pure_bw} slides use pure #000000/#FFFFFF; use off-black/off-white"})
        score -= 5

    score = max(0, min(100, score))
    verdict = "PASS" if score >= 85 and not any(f["severity"] == "high" for f in findings) else ("WARN" if score >= 70 else "FAIL")

    return {
        "deck": str(pptx),
        "slide_count": len(slides),
        "score": score,
        "verdict": verdict,
        "mode": mode,
        "subject": subject,
        "color_policy": color_policy,
        "summary": {
            "avg_neutral_share": round(avg_neutral, 1),
            "avg_chromatic_share": round(100 - avg_neutral, 1),
            "max_hue_families": max_families,
            "unique_chromatic_colours": unique_chromatic,
            "colour_field_pages": color_field_pages,
            "avg_picture_share": round(avg_picture_share, 1),
            "avg_picture_chroma": round(avg_picture_chroma, 3),
            "picture_color_pages": picture_color_pages,
            "photo_carries": photo_carries,
            "dominant_ground_share": round(dominant_ground_share, 3),
            "data_layer_families": len(data_families_all),
            "native_chart_hue_families": len(chart_families_all),
            "native_chart_pages": chart_pages,
            "data_layer_colours": len(data_colors_all),
        },
        "findings": findings,
        "slides": [asdict(s) for s in slides],
    }


def to_markdown(result: dict) -> str:
    lines = [
        f"# Colour audit — {Path(result['deck']).name}",
        "",
        f"**Score {result['score']}/100 · {result['verdict']}**",
        "",
        "> Area-based estimate. Photo colours are excluded from palette shares; text is weighted, not treated as a painted area. This is a design review, not a brand-guideline compliance check.",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Slides | {result['slide_count']} |",
        f"| Subject / policy | {result.get('subject') or '—'} / {result.get('color_policy') or '—'} |",
        f"| Average neutral share | {result['summary']['avg_neutral_share']}% |",
        f"| Average chromatic share | {result['summary']['avg_chromatic_share']}% |",
        f"| Max hue families / slide | {result['summary']['max_hue_families']} |",
        f"| Distinct chromatic colours | {result['summary']['unique_chromatic_colours']} |",
        f"| Colour-field pages | {result['summary']['colour_field_pages']} |",
        f"| Photo area / chroma | {result['summary']['avg_picture_share']}% / {result['summary']['avg_picture_chroma']} |",
        f"| Pages with colour photos | {result['summary']['picture_color_pages']} |",
        f"| Photo carries colour | {result['summary']['photo_carries']} |",
        f"| Dominant ground share | {result['summary']['dominant_ground_share']:.0%} |",
        f"| Data-layer hue families | {result['summary']['data_layer_families']} |",
        f"| Native-chart hue families | {result['summary']['native_chart_hue_families']} |",
        f"| Pages with native charts | {result['summary']['native_chart_pages']} |",
        f"| Data-layer colours | {result['summary']['data_layer_colours']} |",
        "",
    ]
    if result["findings"]:
        lines += ["## Findings", "", "| Severity | Code | Detail |", "|---|---|---|"]
        for f in result["findings"]:
            lines.append(f"| {f['severity']} | `{f['code']}` | {f['message']} |")
        lines.append("")
    else:
        lines += ["## Findings", "", "No colour-architecture findings.", ""]

    lines += [
        "## Per slide",
        "",
        "| # | Ground | Neutral | Chromatic | Families | Data families | Photo area / chroma | Colour field |",
        "|---|---|---:|---:|---|---|---:|---|",
    ]
    for s in result["slides"]:
        fam = ", ".join(f"{k} {v}%" for k, v in list(s["families"].items())[:4]) or "—"
        lines.append(
            f"| {s['slide']} | `{s['ground']}` | {s['neutral_share']}% | {s['chromatic_share']}% | {fam} | {', '.join(s.get('data_families', {}).keys()) or '—'} | {s['picture_share']}% | {'yes' if s['color_field'] else '—'} |"
        )
    lines += [
        "",
        "## Reading the numbers",
        "",
        "- **Neutral 55–75%** is the usual award-deck range. Below 40% colour starts to carry structure; below 30% the deck loses a quiet ground.",
        "- **Two chromatic families** (one warm, one cool; or one brand, one material) is the stable pattern. Three is possible if one is a photo-derived material colour. Five is drift.",
        "- **Colour-field pages** (a full-bleed accent ground) should be 1–2 moments, usually cover/poster/closing, not every section.",
        "- A deck can be intentionally monochrome. The audit reports the architecture; it does not require a second hue.",
        "- **Native chart/line colours are a data layer.** They are reported separately and do not inflate the ground/ink area; the monochrome warning is suppressed when native charts occupy at least 30% of pages and carry at least two hue families.",
        "",
        "Generated by `scripts/audit_color.py`.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx")
    parser.add_argument("--json")
    parser.add_argument("--md")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--mode", default="restrained", choices=["restrained", "expressive"],
                        help="rule profile: restrained (quiet corporate) or expressive (poster/ad)")
    args = parser.parse_args()

    result = audit(Path(args.pptx), args.mode)
    if args.json:
        Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.md:
        Path(args.md).write_text(to_markdown(result), encoding="utf-8")
    print(f"{Path(args.pptx).name}: colour {result['score']}/100 {result['verdict']}")
    for f in result["findings"]:
        print(f"  [{f['severity']}] {f['code']}: {f['message']}")
    if args.strict and (result["score"] < 85 or any(f["severity"] == "high" for f in result["findings"])):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

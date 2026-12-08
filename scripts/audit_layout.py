#!/usr/bin/env python3
"""Audit measurable layout geometry in a PPTX deck.

This is not a second composition audit.  It checks the *award-deck geometry*
that composition audits usually leave implicit:

- safe margins on text (footers excluded),
- where titles sit across slides (a title system, not a template),
- the width ratio of two text columns (5:7 / 4:8, not default 50/50),
- whether a picture is large enough to read as evidence,
- how many text blocks sit on the 12-column ruler.

The report is advisory except for text outside the safe area.

Usage:
    python3 scripts/audit_layout.py deck.pptx
    python3 scripts/audit_layout.py deck.pptx --json out.json --md out.md --strict
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

EMU = 914400.0
PAGE_W = 13.333
PAGE_H = 7.5
M = 0.7
CONTENT_W = PAGE_W - 2 * M
GUTTER = 0.3
COL_W = (CONTENT_W - 11 * GUTTER) / 12
SAFE = 0.62


def _walk(shapes):
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _walk(shape.shapes)
        else:
            yield shape


def _text(shape) -> str:
    if not getattr(shape, "has_text_frame", False):
        return ""
    return " ".join(p.text.strip() for p in shape.text_frame.paragraphs if p.text.strip())


def _max_font(shape) -> float:
    if not getattr(shape, "has_text_frame", False):
        return 0.0
    sizes = []
    for paragraph in shape.text_frame.paragraphs:
        for run in paragraph.runs:
            if run.font.size:
                sizes.append(run.font.size.pt)
    return max(sizes) if sizes else 0.0


def _bbox(shape):
    return (
        shape.left / EMU,
        shape.top / EMU,
        shape.width / EMU,
        shape.height / EMU,
    )


def _is_footer(x, y, w, h, text, font) -> bool:
    return y > PAGE_H - 0.8 and font <= 10.5 and len(text) <= 24


def _is_full_bleed(w, h) -> bool:
    return w * h >= PAGE_W * PAGE_H * 0.85


def _nearest_grid(x: float) -> tuple[float, int]:
    best = (999.0, -1)
    for i in range(13):
        line = M + i * (COL_W + GUTTER)
        dist = abs(x - line)
        if dist < best[0]:
            best = (dist, i)
    return best


@dataclass
class SlideLayout:
    slide: int
    title: dict | None
    margin_violations: list[str]
    grid_off: list[dict]
    image_ratio: float
    two_column_ratio: float | None
    notes: list[str]


def analyze_slide(slide, index: int) -> SlideLayout:
    texts = []
    images = []
    for shape in _walk(slide.shapes):
        x, y, w, h = _bbox(shape)
        if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            images.append((x, y, w, h))
            continue
        text = _text(shape)
        if text:
            font = _max_font(shape) or 18.0
            texts.append({"x": x, "y": y, "w": w, "h": h, "text": text, "font": font,
                          "name": getattr(shape, "name", "")})

    margin_violations: list[str] = []
    grid_off: list[dict] = []
    for t in texts:
        if t.get("name") == "FOLIO":
            continue
        # Display type at 100pt+ with ≤6 characters is an object (a year, a number,
        # a single glyph), not copy;
        # judging it by the text margin would outlaw every stage page.
        if t["font"] >= 100 and len(t["text"]) <= 6:
            continue
        if _is_footer(t["x"], t["y"], t["w"], t["h"], t["text"], t["font"]):
            continue
        if t["w"] > PAGE_W * 0.9 and t["h"] > PAGE_H * 0.8:
            continue
        if t["x"] < SAFE - 0.02:
            margin_violations.append(f"left {t['x']:.2f}in: {t['text'][:22]!r}")
        if t["x"] + t["w"] > PAGE_W - SAFE + 0.02:
            margin_violations.append(f"right {PAGE_W - (t['x'] + t['w']):.2f}in: {t['text'][:22]!r}")
        if t["y"] < 0.18:
            margin_violations.append(f"top {t['y']:.2f}in: {t['text'][:22]!r}")
        if t["y"] + t["h"] > PAGE_H - 0.18:
            margin_violations.append(f"bottom {PAGE_H - (t['y'] + t['h']):.2f}in: {t['text'][:22]!r}")

        # Centred text is an intentional exception to the 12-column left edge.
        if abs((t["x"] + t["w"] / 2) - PAGE_W / 2) < 0.12:
            continue
        if t["w"] >= CONTENT_W - 0.15:
            continue
        dist, col = _nearest_grid(t["x"])
        if dist > 0.08:
            grid_off.append({"text": t["text"][:26], "x": round(t["x"], 2), "nearest_col": col, "off_in": round(dist, 2)})

    title = None
    candidates = [
        t for t in texts
        if t["font"] >= 24 and len(t["text"]) >= 2
        and t["y"] < 2.3
        and not _is_footer(t["x"], t["y"], t["w"], t["h"], t["text"], t["font"])
    ]
    if candidates:
        title = max(candidates, key=lambda t: (t["font"], -t["y"]))

    image_ratio = 0.0
    if images:
        image_ratio = max(w * h for _, _, w, h in images) / (PAGE_W * PAGE_H)

    # Two text columns that share a vertical band.  Only report when both are
    # substantial enough to be reading columns, not labels.
    ratio = None
    left = [t for t in texts if t["x"] + t["w"] / 2 < PAGE_W / 2 and t["w"] > 1.5 and len(t["text"]) > 40]
    right = [t for t in texts if t["x"] + t["w"] / 2 > PAGE_W / 2 and t["w"] > 1.5 and len(t["text"]) > 40]
    if left and right:
        l = max(left, key=lambda t: t["w"])
        r = max(right, key=lambda t: t["w"])
        overlap = min(l["y"] + l["h"], r["y"] + r["h"]) - max(l["y"], r["y"])
        if overlap > min(l["h"], r["h"]) * 0.45:
            ratio = round(l["w"] / (l["w"] + r["w"]), 3)

    notes = []
    if any(t["font"] >= 54 and len(t["text"]) > 16 for t in texts):
        notes.append("poster-scale text; column ratios are not meaningful")

    return SlideLayout(
        slide=index,
        title={
            "text": title["text"][:48],
            "x": round(title["x"], 2),
            "y": round(title["y"], 2),
            "font": round(title["font"], 1),
        } if title else None,
        margin_violations=margin_violations,
        grid_off=grid_off,
        image_ratio=round(image_ratio, 3),
        two_column_ratio=ratio,
        notes=notes,
    )


def audit(pptx: Path, mode: str = "restrained") -> dict:
    prs = Presentation(str(pptx))
    slides = [analyze_slide(s, i + 1) for i, s in enumerate(prs.slides)]
    findings: list[dict] = []
    score = 100

    margin_pages = [s.slide for s in slides if s.margin_violations]
    if margin_pages:
        findings.append({"severity": "high", "code": "SAFE_MARGIN", "message": f"text outside the {SAFE}in safe area on slides {margin_pages}"})
        score -= min(40, 10 * len(margin_pages))

    # Only the vertical baseline is audited: a deck may put a title on the
    # left or over a panel, but it should not place it at a new height every
    # page. Horizontal variation is part of the composition, not drift.
    zones = {
        round(s.title["y"] * 2) / 2
        for s in slides if s.title
    }
    # Expressive decks may move the title, but not to a new place on every
    # page: 6 zones still forces a decision about where the type lives.
    if len(zones) > (6 if mode == "expressive" else 4):
        limit = 6 if mode == "expressive" else 4
        findings.append({"severity": "medium", "code": "TITLE_DRIFT", "message": f"{len(zones)} title zones across the deck; keep to 3–{limit} intentional zones"})
        score -= 8

    equal_columns = [
        s.slide for s in slides
        if s.two_column_ratio is not None and 0.42 <= s.two_column_ratio <= 0.58
    ]
    if equal_columns:
        findings.append({"severity": "low", "code": "EQUAL_COLUMNS", "message": f"text columns are near 50/50 on slides {equal_columns}; use 5:7 or 4:8 unless it is a true comparison"})
        score -= min(9, 3 * len(equal_columns))

    tiny_images = [
        s.slide for s in slides
        if 0.02 < s.image_ratio < 0.12 and s.image_ratio > 0
    ]
    if tiny_images:
        findings.append({"severity": "low", "code": "SMALL_IMAGE", "message": f"largest picture is 2–12% of the page on slides {tiny_images}; either give it evidence scale or remove it"})
        score -= min(6, 2 * len(tiny_images))

    # Count *distinct* off-grid anchors, not every text block.  A cover with
    # five text blocks sharing one 0.9 in left edge is one decision, not five
    # mistakes.
    off_pages = [
        s.slide for s in slides
        if len({round(g["x"], 2) for g in s.grid_off}) >= 4
    ]
    if len(off_pages) > max(2, round(len(slides) * 0.4)):
        findings.append({"severity": "low", "code": "GRID_LOOSE", "message": f"4+ distinct off-grid anchors on {len(off_pages)} slides; intentional breaks should be one per page, not the default"})
        score -= 5

    score = max(0, min(100, score))
    verdict = "PASS" if score >= 85 and not any(f["severity"] == "high" for f in findings) else ("WARN" if score >= 70 else "FAIL")

    return {
        "deck": str(pptx),
        "slide_count": len(slides),
        "score": score,
        "verdict": verdict,
        "summary": {
            "title_zones": len(zones),
            "margin_pages": margin_pages,
            "equal_column_pages": equal_columns,
            "small_image_pages": tiny_images,
            "grid_loose_pages": off_pages,
        },
        "findings": findings,
        "slides": [asdict(s) for s in slides],
    }


def to_markdown(result: dict) -> str:
    lines = [
        f"# Layout audit — {Path(result['deck']).name}",
        "",
        f"**Score {result['score']}/100 · {result['verdict']}**",
        "",
        "> Geometry only: safe margins, title zones, text-column ratio, picture scale, 12-column fit. It does not judge composition, hierarchy or taste — `audit_composition.py` does that.",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Slides | {result['slide_count']} |",
        f"| Title zones | {result['summary']['title_zones']} |",
        f"| Margin pages | {result['summary']['margin_pages'] or '—'} |",
        f"| Near-50/50 text columns | {result['summary']['equal_column_pages'] or '—'} |",
        f"| Small picture pages | {result['summary']['small_image_pages'] or '—'} |",
        f"| 4+ off-grid anchor pages | {result['summary']['grid_loose_pages'] or '—'} |",
        "",
    ]
    if result["findings"]:
        lines += ["## Findings", "", "| Severity | Code | Detail |", "|---|---|---|"]
        for f in result["findings"]:
            lines.append(f"| {f['severity']} | `{f['code']}` | {f['message']} |")
        lines.append("")
    else:
        lines += ["## Findings", "", "No layout-geometry findings.", ""]

    lines += [
        "## Per slide",
        "",
        "| # | Title zone | Title size | Margins | Off-grid anchors | Image area | Text ratio |",
        "|---|---|---:|---|---:|---:|---:|",
    ]
    for s in result["slides"]:
        if s["title"]:
            zone = f"({s['title']['x']}, {s['title']['y']})"
            size = f"{s['title']['font']:.0f}pt"
        else:
            zone, size = "—", "—"
        margins = "OK" if not s["margin_violations"] else f"{len(s['margin_violations'])} issue(s)"
        ratio = f"{s['two_column_ratio']:.2f}" if s["two_column_ratio"] is not None else "—"
        lines.append(
            f"| {s['slide']} | {zone} | {size} | {margins} | {len({round(g['x'], 2) for g in s['grid_off']})} | {s['image_ratio']*100:.1f}% | {ratio} |"
        )
    lines += [
        "",
        "## Reading the numbers",
        "",
        "- **Title zones:** 1–3 for a tight deck; 5 is the practical maximum when page types genuinely differ. Every additional zone must be a page-type decision, not drift.",
        "- **Text ratio:** 0.42–0.58 is reported as near-equal. Equal columns are valid for comparison; for argument + evidence, 5:7 or 4:8 is usually stronger.",
        "- **Image area:** below 12% a picture stops being evidence and becomes a stamp. Full-bleed is a separate, valid choice.",
        "- **Grid fit:** one deliberate off-grid anchor per page can be good. Four or more distinct anchors usually means the ruler was ignored.",
        "",
        "Generated by `scripts/audit_layout.py`.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx")
    parser.add_argument("--json")
    parser.add_argument("--md")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--mode", default="restrained", choices=["restrained", "expressive"])
    args = parser.parse_args()

    result = audit(Path(args.pptx), args.mode)
    if args.json:
        Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.md:
        Path(args.md).write_text(to_markdown(result), encoding="utf-8")
    print(f"{Path(args.pptx).name}: layout {result['score']}/100 {result['verdict']}")
    for f in result["findings"]:
        print(f"  [{f['severity']}] {f['code']}: {f['message']}")
    if args.strict and (result["score"] < 85 or any(f["severity"] == "high" for f in result["findings"])):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

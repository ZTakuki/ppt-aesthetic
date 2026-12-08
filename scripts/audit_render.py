#!/usr/bin/env python3
"""Render-level text audit.

The other audits read XML. This one reads the *pixels* that the XML produced,
which is the only place where "the text actually fits" can be verified.

For every text shape it builds a mask of pixels close to the shape's own text
colour, then asks two questions:

1. does that mask extend outside the shape box?  -> the text is clipped or
   overflowing, even though the XML box looked fine;
2. does the mask touch the box edge?              -> the text has no breathing
   room and will clip on another renderer/font.

It also reports ink inside the 0.55 in safe margin, which usually means a
full-bleed element was placed without a deliberate edge.

Usage:
    python3 scripts/render_preview.py deck.pptx preview --width 1600
    python3 scripts/audit_render.py deck.pptx preview --json out.json --md out.md

Exit code is 1 with --strict and any high finding or score < 85.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from pptx import Presentation

EMU = 914400.0
PAGE_W = 13.333
SAFE = 0.55  # inches


def text_color(shape):
    """First solid fill colour of the first run, as an (r,g,b) tuple or None."""
    try:
        xml = shape.text_frame._txBody.xml
    except Exception:
        return None
    for value in re.findall(r'<a:srgbClr val="([0-9A-Fa-f]{6})"', xml):
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
    return None


def shape_rotation(shape):
    """Degrees of clockwise rotation applied by <a:xfrm rot>, 0 when absent."""
    match = re.search(r'<a:xfrm[^>]*\brot="(-?\d+)"', shape._element.xml)
    return int(match.group(1)) / 60000.0 if match else 0.0


def color_distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def audit(pptx_path: Path, preview_dir: Path) -> dict:
    prs = Presentation(str(pptx_path))
    slide_w_in = prs.slide_width / EMU
    slide_h_in = prs.slide_height / EMU

    findings = []
    slides_out = []
    total_shapes = 0
    tight = 0
    overflow = 0

    def add(code, severity, slide, message):
        findings.append({"code": code, "severity": severity, "slide": slide, "message": message})

    for index, slide in enumerate(prs.slides, start=1):
        png = preview_dir / f"slide-{index:02d}.png"
        record = {"slide": index, "shapes": 0, "overflow": [], "tight": [], "near_edge": []}
        if not png.exists():
            add("RENDER_MISSING", "high", index, f"{png.name} not found; render the deck before auditing")
            slides_out.append(record)
            continue

        img = Image.open(png).convert("RGB")
        px_per_in = img.width / slide_w_in
        pixels = img.load()

        # Decorative hairlines and rules are drawn across the slide and often
        # share the text colour, so their ink lands inside a text box they
        # merely pass through. Record their bands and keep that ink out of every
        # text shape's mask.
        rules = np.zeros((img.height, img.width), dtype=bool)
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False) and (shape.text_frame.text or "").strip():
                continue
            rw = shape.width / EMU * px_per_in
            rh = shape.height / EMU * px_per_in
            if rw <= 0 and rh <= 0:
                continue
            if rw > 3 and rh > 3:
                continue  # a block, not a hairline
            rx = shape.left / EMU * px_per_in
            ry = shape.top / EMU * px_per_in
            ax0 = int(max(0, math.floor(rx - 2)))
            ay0 = int(max(0, math.floor(ry - 2)))
            ax1 = int(min(img.width, math.ceil(rx + rw + 2)))
            ay1 = int(min(img.height, math.ceil(ry + rh + 2)))
            if ax1 > ax0 and ay1 > ay0:
                rules[ay0:ay1, ax0:ax1] = True

        # Every text shape's box, in pixels. A neighbouring label's glyphs can
        # sit inside this shape's box (route labels are wider than their text),
        # so ownership has to be decided per ink component, not per shape.
        text_boxes = []
        for shape in slide.shapes:
            if not getattr(shape, "has_text_frame", False):
                continue
            if not (shape.text_frame.text or "").strip():
                continue
            tw = shape.width / EMU * px_per_in
            th = shape.height / EMU * px_per_in
            if tw <= 0 or th <= 0:
                continue
            tx = shape.left / EMU * px_per_in
            ty = shape.top / EMU * px_per_in
            text_boxes.append((tx, ty, tx + tw, ty + th))

        for shape in slide.shapes:
            if not getattr(shape, "has_text_frame", False):
                continue
            text = (shape.text_frame.text or "").strip()
            if not text:
                continue
            total_shapes += 1
            record["shapes"] += 1

            x = shape.left / EMU * px_per_in
            y = shape.top / EMU * px_per_in
            w = shape.width / EMU * px_per_in
            h = shape.height / EMU * px_per_in
            if w <= 0 or h <= 0:
                continue
            color = text_color(shape)
            if color is None:
                continue

            rot = shape_rotation(shape)
            rad = math.radians(rot) if rot else 0.0
            if rot:
                ew = abs(w * math.cos(rad)) + abs(h * math.sin(rad))
                eh = abs(w * math.sin(rad)) + abs(h * math.cos(rad))
            else:
                ew, eh = w, h
            cx, cy = x + w / 2.0, y + h / 2.0
            x0 = int(max(0, math.floor(cx - ew / 2 - 6)))
            y0 = int(max(0, math.floor(cy - eh / 2 - 6)))
            x1 = int(min(img.width, math.ceil(cx + ew / 2 + 6)))
            y1 = int(min(img.height, math.ceil(cy + eh / 2 + 6)))
            if x1 - x0 < 2 or y1 - y0 < 2:
                continue

            window = np.asarray(img.crop((x0, y0, x1, y1)), dtype=np.int16)
            target = np.array(color, dtype=np.int16)
            dist = np.abs(window - target).sum(axis=2)
            # Tight threshold first: a loose one pulls in neighbouring lines
            # whose colour is merely *close* to the text colour.
            mask = dist < 18
            if int(mask.sum()) < 30:
                mask = dist < 45
            if not mask.any():
                continue
            rule_win = rules[y0:y1, x0:x1]
            if rule_win.any():
                mask = mask & ~rule_win
                if not mask.any():
                    continue
            ys, xs = np.nonzero(mask)

            px = (xs + x0).astype(np.float64)
            py = (ys + y0).astype(np.float64)
            if rot:
                # Undo the rotation around the box centre: overflow is then
                # measured in the text's own frame, not the screen's.
                dx, dy = px - cx, py - cy
                ux = dx * math.cos(rad) + dy * math.sin(rad)
                uy = -dx * math.sin(rad) + dy * math.cos(rad)
                # The window now covers a rotated AABB, which also catches the
                # neighbouring lines. Keep only components that touch the box.
                labels, _ = ndimage.label(mask, structure=np.ones((3, 3), dtype=int))
                touches = (np.abs(ux) <= w / 2 + 2) & (np.abs(uy) <= h / 2 + 2)
                if not touches.any():
                    continue
                keep = np.isin(labels[ys, xs], np.unique(labels[ys[touches], xs[touches]]))
                ux, uy = ux[keep], uy[keep]
                if ux.size == 0:
                    continue
                left, right = cx + ux.min(), cx + ux.max()
                top, bottom = cy + uy.min(), cy + uy.max()
            else:
                # Ignore halo ink that is a thin straight line (a leader or a
                # rule whose colour happens to be close to the text colour).
                inside = ((xs + x0 >= x - 0.5) & (xs + x0 <= x + w + 0.5)
                          & (ys + y0 >= y - 0.5) & (ys + y0 <= y + h + 0.5))
                if (~inside).any():
                    oxs, oys = xs[~inside], ys[~inside]
                    if (oxs.max() - oxs.min() < 6) or (oys.max() - oys.min() < 6):
                        xs, ys = xs[inside], ys[inside]
                        if xs.size == 0:
                            continue
                        px, py = (xs + x0).astype(np.float64), (ys + y0).astype(np.float64)
                # The ±6px window is wider than the gap the renderers leave
                # between stacked blocks (0.02in ≈ 2.4px), so a neighbour's
                # anti-aliased edge — or a rule that shares the text colour —
                # lands inside the window and reads as this shape's overflow.
                # Attribute ink per connected component instead: a component
                # belongs to this shape only when a real share of it is inside
                # the box. A shape's own overflowing glyphs stay connected to
                # its in-box ink, so a real overflow is still reported.
                comp, _ = ndimage.label(mask, structure=np.ones((3, 3), dtype=int))
                lab = comp[ys, xs]
                inb = ((xs + x0 >= x - 0.5) & (xs + x0 <= x + w + 0.5)
                       & (ys + y0 >= y - 0.5) & (ys + y0 <= y + h + 0.5))
                if lab.size and lab.max() > 0:
                    counts = np.bincount(lab, minlength=lab.max() + 1)
                    inside_counts = np.bincount(lab, weights=inb.astype(np.float64),
                                                minlength=lab.max() + 1)
                    keep = (inside_counts / np.maximum(counts, 1)) >= 0.2
                    # ...and not owned by a neighbouring text shape: if nearly
                    # all of the component sits inside another text box, it is
                    # that shape's ink, not this one's.
                    for (bx0, by0, bx1, by1) in text_boxes:
                        if (abs(bx0 - x) < 0.5 and abs(by0 - y) < 0.5
                                and abs(bx1 - (x + w)) < 0.5 and abs(by1 - (y + h)) < 0.5):
                            continue  # this shape
                        if bx1 < x - 8 or bx0 > x + w + 8 or by1 < y - 8 or by0 > y + h + 8:
                            continue
                        ob = ((xs + x0 >= bx0) & (xs + x0 <= bx1)
                              & (ys + y0 >= by0) & (ys + y0 <= by1))
                        o_counts = np.bincount(lab, weights=ob.astype(np.float64),
                                               minlength=lab.max() + 1)
                        keep &= ~((o_counts >= 0.8 * counts) & (inside_counts < counts))
                    keep[0] = False
                    sel = keep[lab]
                    if not sel.any():
                        continue
                    if not sel.all():
                        xs, ys = xs[sel], ys[sel]
                        px, py = (xs + x0).astype(np.float64), (ys + y0).astype(np.float64)
                left, top, right, bottom = px.min(), py.min(), px.max(), py.max()
            pad = 3 if not rot else 6  # px of tolerance for anti-aliasing

            over_left = x - left
            over_right = right - (x + w)
            over_bottom = bottom - (y + h)
            over_top = y - top
            worst = max(over_left, over_right, over_bottom, over_top)

            vertical = max(over_bottom, over_top)
            horizontal = max(over_left, over_right)
            if vertical > pad:
                overflow += 1
                record["overflow"].append({
                    "text": text[:28],
                    "box": [round(v / px_per_in, 2) for v in (x, y, w, h)],
                    "ink": [round(v / px_per_in, 2) for v in (left, top, right - left, bottom - top)],
                    "by_px": round(vertical, 1),
                })
                add("TEXT_OVERFLOW", "high" if vertical > 12 else "medium", index,
                    f"text ink extends {vertical:.0f}px past the box top/bottom: “{text[:24]}”")
            elif horizontal > pad:
                record["tight"].append(text[:28])
                add("TEXT_WIDE", "info", index,
                    f"text is wider than its box by {horizontal:.0f}px (harmless unless it collides): “{text[:24]}”")
            elif not rot and min(x + w - right, right - x, bottom - y, y + h - bottom) <= pad:
                tight += 1
                record["tight"].append(text[:28])
                add("TEXT_TIGHT", "info", index,
                    f"text ink touches the box edge: “{text[:24]}”")

            if left < SAFE * px_per_in or top < SAFE * px_per_in:
                if left < SAFE * px_per_in - 6 or top < SAFE * px_per_in - 6:
                    record["near_edge"].append(text[:28])
                    add("INK_NEAR_EDGE", "low", index,
                        f"text sits inside the {SAFE} in safe margin: “{text[:24]}”")

        slides_out.append(record)

    score = 100
    for finding in findings:
        if finding["severity"] == "info":
            continue
        score -= {"high": 18, "medium": 8, "low": 2}.get(finding["severity"], 2)
    score = max(0, min(100, score))
    verdict = "PASS" if score >= 85 and not any(f["severity"] == "high" for f in findings) else ("WARN" if score >= 70 else "FAIL")

    return {
        "deck": str(pptx_path),
        "preview": str(preview_dir),
        "slide_count": len(prs.slides),
        "text_shapes": total_shapes,
        "score": score,
        "verdict": verdict,
        "summary": {
            "text_shapes": total_shapes,
            "overflow": overflow,
            "tight": tight,
            "high": sum(1 for f in findings if f["severity"] == "high"),
            "medium": sum(1 for f in findings if f["severity"] == "medium"),
            "low": sum(1 for f in findings if f["severity"] == "low"),
            "info": sum(1 for f in findings if f["severity"] == "info"),
        },
        "findings": findings,
        "slides": slides_out,
    }


def to_markdown(result: dict) -> str:
    s = result["summary"]
    lines = [
        f"# Render-level text audit — {Path(result['deck']).name}",
        "",
        f"**Score {result['score']}/100 · {result['verdict']}**",
        "",
        "> Pixel check on the rendered PNGs: text ink vs. its own box. Catches clipping and overflow that XML geometry cannot see. Font fallback and renderer differences can still move a glyph by a pixel or two.",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Slides | {result['slide_count']} |",
        f"| Text shapes checked | {s['text_shapes']} |",
        f"| Overflowing | {s['overflow']} |",
        f"| Touching the box edge | {s['tight']} |",
        f"| High / medium / low | {s['high']} / {s['medium']} / {s['low']} |",
        "",
    ]
    if result["findings"]:
        lines += ["## Findings", "", "| Severity | Code | Slide | Detail |", "|---|---|---:|---|"]
        for f in result["findings"]:
            lines.append(f"| {f['severity']} | `{f['code']}` | {f['slide']} | {f['message']} |")
        lines.append("")
    else:
        lines += ["## Findings", "", "No render-level text findings.", ""]
    lines += [
        "## Reading the numbers",
        "",
        "- `TEXT_OVERFLOW` means the glyphs leave the box: the box is too small for the text at this font, or a fallback font is wider than the one used at build time.",
        "- `TEXT_TIGHT` means the ink touches the box edge: it renders today, but will clip on another machine. Add 0.05–0.1 in of height or reduce the font by 1 pt.",
        "- `INK_NEAR_EDGE` is only a problem when the element was not meant to be full-bleed.",
        "",
        "Generated by `scripts/audit_render.py`.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx")
    parser.add_argument("preview_dir")
    parser.add_argument("--json")
    parser.add_argument("--md")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--mode", default=None,
                        help="style mode recorded in the report; pixel thresholds are mode-independent")
    args = parser.parse_args()

    result = audit(Path(args.pptx), Path(args.preview_dir))
    if args.mode:
        result["mode"] = args.mode
    if args.json:
        Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.md:
        Path(args.md).write_text(to_markdown(result), encoding="utf-8")
    print(f"{Path(args.pptx).name}: render {result['score']}/100 {result['verdict']} "
          f"({result['summary']['overflow']} overflow / {result['summary']['tight']} tight)")
    for finding in result["findings"][:20]:
        print(f"  [{finding['severity']}] {finding['code']}: slide {finding['slide']} — {finding['message']}")
    if args.strict and (result["score"] < 85 or any(f["severity"] == "high" for f in result["findings"])):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

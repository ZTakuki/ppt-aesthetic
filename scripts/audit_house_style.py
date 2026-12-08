#!/usr/bin/env python3
"""
Detect convergence across several decks: your own house style.

Usage:
  python3 scripts/audit_house_style.py a.pptx b.pptx c.pptx [--json out.json]

A skill that always emits the same warm paper, serif heading and thin rule has
not removed the AI look, it has renamed it. This script compares the *ground*
colour and the *heading* face of each deck and reports when they converge.

Interpretation: a convergence warning is not a defect in any single deck. It is
a prompt to make the next deck's direction a conscious choice.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu


def _hex(rgb) -> str | None:
    try:
        return str(rgb)
    except Exception:
        return None


def srgb_to_lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def delta_e(a: str, b: str) -> float:
    """Rough CIE76 distance between two hex colours (D65, no chromatic adaptation)."""
    def lab(h: str):
        r, g, bl = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
        r, g, bl = (srgb_to_lin(v) for v in (r, g, bl))
        x = (r * 0.4124 + g * 0.3576 + bl * 0.1805) / 0.95047
        y = (r * 0.2126 + g * 0.7152 + bl * 0.0722)
        z = (r * 0.0193 + g * 0.1192 + bl * 0.9505) / 1.08883
        def f(t):
            return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
        fx, fy, fz = f(x), f(y), f(z)
        return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)
    la, lb = lab(a), lab(b)
    return math.sqrt(sum((p - q) ** 2 for p, q in zip(la, lb)))


def _background_from_xml(part) -> str | None:
    """Read <p:bg> solid fill from a slide / layout / master part."""
    try:
        xml = part._element.xml if hasattr(part, "_element") else ""
    except Exception:
        xml = ""
    m = re.search(r"<p:bg>.*?srgbClr val=\"([0-9A-Fa-f]{6})\"", xml, re.S)
    return f"#{m.group(1).upper()}" if m else None


def ground_of(prs: Presentation) -> str | None:
    """Ground = slide background, else layout background, else master, else the largest solid shape."""
    votes: dict[str, float] = {}
    for slide in list(prs.slides)[:8]:
        for part in (slide, slide.slide_layout, prs.slide_masters[0]):
            rgb = _background_from_xml(part)
            if rgb:
                votes[rgb] = votes.get(rgb, 0) + 3
                break
        shapes = sorted(slide.shapes, key=lambda s: -int(s.width or 0) * int(s.height or 0))[:3]
        for shape in shapes:
            try:
                if shape.fill.type == 1:
                    rgb = _hex(shape.fill.fore_color.rgb)
                    if rgb:
                        area = int(shape.width or 0) * int(shape.height or 0)
                        votes[rgb] = votes.get(rgb, 0) + area / 1e9
            except Exception:
                continue
    if not votes:
        return None
    return max(votes.items(), key=lambda kv: kv[1])[0]


def heading_of(prs: Presentation) -> str | None:
    """Title placeholder face if present, else the face of the largest text run."""
    best = (0, None)
    for slide in prs.slides:
        title = slide.shapes.title
        if title is not None and title.has_text_frame:
            for para in title.text_frame.paragraphs:
                for run in para.runs:
                    if run.font.name:
                        return run.font.name
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            for para in shape.text_frame.paragraphs:
                for run in para.runs:
                    size = run.font.size.pt if run.font.size else 0
                    if run.font.name and size > best[0]:
                        best = (size, run.font.name)
    return best[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("decks", nargs="+")
    parser.add_argument("--json")
    parser.add_argument("--threshold", type=float, default=10.0,
                        help="ΔE below which two grounds count as the same (default 10)")
    args = parser.parse_args()

    records = []
    for deck in args.decks:
        path = Path(deck)
        try:
            prs = Presentation(str(path))
        except Exception as exc:
            print(f"warning: could not open {path}: {exc}", file=sys.stderr)
            continue
        records.append({
            "deck": path.name,
            "ground": ground_of(prs),
            "heading": heading_of(prs),
        })

    findings = []
    grounds = [r for r in records if r["ground"]]
    for i, a in enumerate(grounds):
        for b in grounds[i + 1:]:
            de = delta_e(a["ground"], b["ground"])
            if de < args.threshold:
                findings.append({
                    "code": "HOUSE_GROUND",
                    "severity": "info",
                    "decks": [a["deck"], b["deck"]],
                    "message": f"grounds are {de:.1f} ΔE apart ({a['ground']} / {b['ground']}); "
                               f"this may be your house ground rather than a subject choice",
                })
    heads = [r for r in records if r["heading"]]
    for i, a in enumerate(heads):
        for b in heads[i + 1:]:
            if a["heading"] == b["heading"]:
                findings.append({
                    "code": "HOUSE_HEADING",
                    "severity": "info",
                    "decks": [a["deck"], b["deck"]],
                    "message": f"both decks use {a['heading']} for headings",
                })

    result = {
        "decks": records,
        "findings": findings,
        "summary": {
            "decks": len(records),
            "same_ground_pairs": sum(1 for f in findings if f["code"] == "HOUSE_GROUND"),
            "same_heading_pairs": sum(1 for f in findings if f["code"] == "HOUSE_HEADING"),
        },
    }
    if args.json:
        Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("deck                 ground    heading")
    for r in records:
        print(f"{r['deck'][:20]:<20}  {str(r['ground']):<9}  {r['heading'] or '-'}")
    if findings:
        print("\nconvergence:")
        for f in findings:
            print(f"  [{f['code']}] {f['decks'][0]} / {f['decks'][1]} — {f['message']}")
    else:
        print("\nno ground or heading convergence detected")
    return 0


if __name__ == "__main__":
    sys.exit(main())

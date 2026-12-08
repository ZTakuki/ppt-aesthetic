#!/usr/bin/env python3
"""
Analyze an existing PPTX: theme colors, fonts, masters/layouts, and per-slide shapes.

Usage:
  python3 scripts/analyze_reference.py source.pptx --out analysis.json
"""

from __future__ import annotations

import argparse
import json
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

from pptx import Presentation
from pptx.enum.dml import MSO_FILL
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Emu

EMU_PER_INCH = 914400.0
NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
}


def inch(v) -> float:
    return round(float(v) / EMU_PER_INCH, 3) if v is not None else 0.0


def rgb_hex(rgb) -> str | None:
    try:
        return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"
    except Exception:
        return None


def parse_theme(pptx_path: Path) -> dict:
    themes = []
    with zipfile.ZipFile(pptx_path) as z:
        names = sorted(n for n in z.namelist() if n.startswith("ppt/theme/theme") and n.endswith(".xml"))
        for name in names:
            root = ET.fromstring(z.read(name))
            clr = root.find(".//a:clrScheme", NS)
            colors = {}
            if clr is not None:
                for child in list(clr):
                    tag = child.tag.split("}")[-1]
                    val = None
                    srgb = child.find("a:srgbClr", NS)
                    sysclr = child.find("a:sysClr", NS)
                    scheme = child.find("a:schemeClr", NS)
                    if srgb is not None:
                        val = "#" + srgb.get("val", "").upper()
                    elif sysclr is not None:
                        val = "#" + (sysclr.get("lastClr") or "").upper()
                    elif scheme is not None:
                        val = "scheme:" + scheme.get("val", "")
                    colors[tag] = val

            major = root.find(".//a:fontScheme/a:majorFont", NS)
            minor = root.find(".//a:fontScheme/a:minorFont", NS)

            def font_info(node):
                if node is None:
                    return {}
                out = {}
                for tag in ("latin", "ea", "cs"):
                    el = node.find(f"a:{tag}", NS)
                    if el is not None:
                        out[tag] = el.get("typeface", "")
                return out

            themes.append({
                "part": name,
                "name": root.get("name", ""),
                "colors": colors,
                "majorFont": font_info(major),
                "minorFont": font_info(minor),
            })
    return {"themes": themes}


def shape_info(shape) -> dict:
    info = {
        "name": getattr(shape, "name", ""),
        "type": str(getattr(shape, "shape_type", "")),
        "x": inch(getattr(shape, "left", None)),
        "y": inch(getattr(shape, "top", None)),
        "w": inch(getattr(shape, "width", None)),
        "h": inch(getattr(shape, "height", None)),
    }

    try:
        info["is_placeholder"] = bool(shape.is_placeholder)
        if shape.is_placeholder:
            info["placeholder_type"] = str(shape.placeholder_format.type)
            info["placeholder_idx"] = shape.placeholder_format.idx
    except Exception:
        pass

    try:
        if shape.fill.type == MSO_FILL.SOLID:
            info["fill"] = rgb_hex(shape.fill.fore_color.rgb)
        elif shape.fill.type == MSO_FILL.PICTURE:
            info["fill"] = "picture"
        elif shape.fill.type == MSO_FILL.GRADIENT:
            info["fill"] = "gradient"
    except Exception:
        pass

    try:
        if shape.line.color and shape.line.color.rgb is not None:
            info["line"] = rgb_hex(shape.line.color.rgb)
        if shape.line.width is not None:
            info["line_width_pt"] = round(float(shape.line.width.pt), 2)
    except Exception:
        pass

    if getattr(shape, "has_text_frame", False):
        paragraphs = []
        for p in shape.text_frame.paragraphs:
            runs = []
            for r in p.runs:
                run = {"text": r.text}
                if r.font.size is not None:
                    run["font_size_pt"] = round(float(r.font.size.pt), 1)
                if r.font.name:
                    run["font"] = r.font.name
                try:
                    if r.font.color and r.font.color.rgb is not None:
                        run["color"] = rgb_hex(r.font.color.rgb)
                except Exception:
                    pass
                if r.font.bold:
                    run["bold"] = True
                if r.font.italic:
                    run["italic"] = True
                runs.append(run)
            paragraphs.append({
                "text": p.text,
                "level": p.level,
                "runs": runs,
            })
        info["paragraphs"] = paragraphs
        info["text"] = shape.text_frame.text

    if getattr(shape, "has_chart", False):
        info["has_chart"] = True
        try:
            info["chart_type"] = str(shape.chart.chart_type)
        except Exception:
            pass

    if getattr(shape, "has_table", False):
        info["has_table"] = True
        try:
            info["table_rows"] = len(shape.table.rows)
            info["table_cols"] = len(shape.table.columns)
        except Exception:
            pass

    return info


def iter_shapes(shapes):
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from iter_shapes(shape.shapes)
        else:
            yield shape


def analyze(pptx_path: Path) -> dict:
    prs = Presentation(str(pptx_path))
    themes = parse_theme(pptx_path)

    masters = []
    for m in prs.slide_masters:
        layouts = []
        for l in m.slide_layouts:
            placeholders = []
            for ph in l.placeholders:
                placeholders.append({
                    "idx": ph.placeholder_format.idx,
                    "type": str(ph.placeholder_format.type),
                    "name": ph.name,
                    "x": inch(ph.left), "y": inch(ph.top),
                    "w": inch(ph.width), "h": inch(ph.height),
                })
            layouts.append({"name": l.name, "placeholders": placeholders})
        masters.append({"name": m.name, "layouts": layouts})

    slides = []
    all_fonts = Counter()
    all_sizes = Counter()
    all_colors = Counter()

    for i, slide in enumerate(prs.slides, start=1):
        shapes = [shape_info(s) for s in iter_shapes(slide.shapes)]
        for s in shapes:
            for p in s.get("paragraphs", []):
                for r in p.get("runs", []):
                    if r.get("font"):
                        all_fonts[r["font"]] += 1
                    if r.get("font_size_pt"):
                        all_sizes[r["font_size_pt"]] += 1
                    if r.get("color"):
                        all_colors[r["color"]] += 1
        notes = ""
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text
        slides.append({
            "index": i,
            "layout": slide.slide_layout.name,
            "shapes": shapes,
            "notes": notes,
        })

    return {
        "file": str(pptx_path),
        "slide_size": {"width": inch(prs.slide_width), "height": inch(prs.slide_height)},
        "masters": masters,
        "themes": themes["themes"],
        "slides": slides,
        "summary": {
            "slide_count": len(slides),
            "fonts": all_fonts.most_common(),
            "font_sizes": all_sizes.most_common(),
            "text_colors": all_colors.most_common(),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    result = analyze(Path(args.pptx))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Wrote {args.out}")
    print(f"Slides: {result['summary']['slide_count']}")
    print(f"Fonts: {result['summary']['fonts'][:5]}")
    print(f"Sizes: {result['summary']['font_sizes'][:8]}")


if __name__ == "__main__":
    main()

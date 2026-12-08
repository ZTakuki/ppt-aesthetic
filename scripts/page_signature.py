#!/usr/bin/env python3
"""Extract a structural signature from every page of a deck.

The point is to compare *composition*, not content or colour. Two pages with
different words but the same skeleton get the same signature; that is the
failure mode this module exists to catch.

Signature = title-zone / text-column count / reading path / composition devices

Everything is measured from shape geometry, so it works on any PPTX the
builder produces and on hand-made decks.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu

EMU_IN = 914400.0


def inches(v) -> float:
    try:
        return float(v) / EMU_IN
    except Exception:
        return 0.0


def _rect(shape):
    try:
        return (inches(shape.left), inches(shape.top), inches(shape.width), inches(shape.height))
    except Exception:
        return None


def _text_shapes(slide):
    out = []
    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        text = sh.text_frame.text.strip()
        if not text:
            continue
        rect = _rect(sh)
        if not rect:
            continue
        size = 0.0
        for para in sh.text_frame.paragraphs:
            for run in para.runs:
                if run.font.size:
                    size = max(size, run.font.size.pt)
        out.append({"text": text, "rect": rect, "size": size})
    return out


def _is_rule(shape) -> tuple[bool, str]:
    """Return (is_rule, orientation). A rule is a thin filled shape."""
    r = _rect(shape)
    if not r:
        return False, ""
    x, y, w, h = r
    if w <= 0.06 and h >= 1.2:
        return True, "v"
    if h <= 0.06 and w >= 1.2:
        return True, "h"
    return False, ""


def _dominant_size(shapes) -> float:
    if not shapes:
        return 0.0
    return max(s["size"] for s in shapes)


def _title_shape(slide, shapes):
    """The title is the largest text block in the upper 60% of the page."""
    best = None
    for s in shapes:
        x, y, w, h = s["rect"]
        if y > 4.6:
            continue
        score = s["size"] * (1.0 + min(w, 12) / 24.0)
        if best is None or score > best[0]:
            best = (score, s)
    return best[1] if best else None


def _title_zone(title) -> str:
    if not title:
        return "none"
    x, y, w, h = title["rect"]
    if y < 2.2:
        row = "T"
    elif y < 4.2:
        row = "M"
    else:
        row = "B"
    centre = x + w / 2
    if centre < 5.2:
        col = "l"
    elif centre > 8.1:
        col = "r"
    else:
        col = "c"
    return f"{row}-{col}"


def _columns(shapes) -> int:
    """Count distinct text column origins, ignoring page furniture."""
    xs = []
    for s in shapes:
        x, y, w, h = s["rect"]
        if w < 1.2 or y > 6.9:
            continue
        if s["size"] <= 10 and h < 0.4:      # kicker / page number / footnote
            continue
        xs.append(round(x * 2) / 2)          # 0.5in buckets
    if not xs:
        return 0
    clusters = []
    for x in sorted(xs):
        if not clusters or x - clusters[-1][-1] > 1.1:
            clusters.append([x])
        else:
            clusters[-1].append(x)
    return min(len(clusters), 4)


def _path(shapes, columns: int) -> str:
    if columns >= 2:
        return "lr"
    rows = sorted({round(s["rect"][1] * 2) / 2 for s in shapes if s["rect"][3] >= 0.5})
    if len(rows) >= 3:
        return "down"
    return "single"


def signature(slide) -> dict:
    shapes = _text_shapes(slide)
    title = _title_shape(slide, shapes)
    zone = _title_zone(title)
    columns = _columns(shapes)

    devices = set()
    v_rules: list[tuple[float, float, float]] = []   # x, y, h
    h_rules: list[tuple[float, float, float]] = []   # x, y, w
    rotated = 0
    tall_fields = 0
    has_table = False
    has_chart = False
    has_pic = False
    field_area = 0.0
    blocks = 0
    rules = {"v": 0, "h": 0}
    dots = 0

    for sh in slide.shapes:
        st = str(getattr(sh, "shape_type", ""))
        if "TABLE" in st:
            has_table = True
        if getattr(sh, "has_chart", False):
            has_chart = True
        if "PICTURE" in st:
            has_pic = True
        r = _rect(sh)
        if not r:
            continue
        x, y, w, h = r
        is_rule, orient = _is_rule(sh)
        if is_rule:
            rules[orient] += 1
            if orient == "v" and h >= 2.5:
                v_rules.append((x + w / 2, y, h))
            if orient == "h" and w >= 2.5:
                h_rules.append((x, y + h / 2, w))
            continue
        try:
            if abs(float(getattr(sh, "rotation", 0) or 0)) >= 1.0:
                rotated += 1
        except Exception:
            pass
        if "AUTO_SHAPE" in st and h >= 5.4 and 2.6 <= w <= 6.2:
            tall_fields += 1
        if "AUTO_SHAPE" in st and w <= 0.12 and h <= 0.12:
            dots += 1
        if w * h > 40 and "AUTO_SHAPE" in st:
            field_area += w * h
            if w < 11.0 or h < 6.2:
                blocks += 1

    if has_table:
        devices.add("table")
    if has_chart:
        devices.add("chart")
    if has_pic:
        devices.add("pic")
    if field_area > 55:
        devices.add("field")
    if blocks >= 1 and field_area <= 55:
        devices.add("blocks")
    if rules["v"]:
        devices.add("vrule")
    if rules["h"]:
        devices.add("hrule")
    if _dominant_size(shapes) >= 90:
        devices.add("numbig")
    # A cross = one vertical and one horizontal rule meeting: the matrix device.
    for vx, vy, vh in v_rules:
        for hx, hy, hw in h_rules:
            if hx - 0.2 <= vx <= hx + hw + 0.2 and vy - 0.2 <= hy <= vy + vh + 0.2:
                devices.add("cross")
                break
    if tall_fields:
        devices.add("sidepanel")
    if rotated >= 2:
        devices.add("rot2")

    out = {
        "title_zone": zone,
        "columns": columns,
        "path": _path(shapes, columns),
        "devices": sorted(devices),
        "title_size": round(_dominant_size(shapes)),
    }
    out["key"] = key(out)
    page_w, page_h = _page_size(slide)
    out.update(fine(slide, shapes, dots, page_w))
    out["fine_key"] = fine_key(out)
    out["geometry"] = geometry_vector(shapes, page_w, page_h)
    return out


def _page_size(slide) -> tuple[float, float]:
    try:
        pres = slide.part.package.presentation_part.presentation
        w = inches(pres.slide_width)
        h = inches(pres.slide_height)
    except Exception:
        w, h = 0.0, 0.0
    return (w or 13.333, h or 7.5)


def _column_widths(shapes, page_w: float) -> list[float]:
    """Distinct text-column widths, widest first.

    Full-measure blocks (a title or a takeaway that spans the content width)
    and display type in the title zone are excluded: they would dominate the
    ratio and hide the actual split.
    """
    by_x: dict[float, float] = {}
    for s in shapes:
        x, y, w, h = s["rect"]
        if w < 1.2 or y > 6.9:
            continue
        if s["size"] <= 10 and h < 0.4:
            continue
        if w > 0.78 * page_w:
            continue
        if y < 1.6 and s["size"] >= 24:
            continue
        key = round(x * 2) / 2
        by_x[key] = max(by_x.get(key, 0.0), w)
    return sorted(by_x.values(), reverse=True)


def _split_bucket(shapes, page_w: float) -> str:
    """Primary-column share of the two widest text columns, quantised to 2%.

    A coarse label ("5:7") is not enough here: the whole point of the variation
    layer is that two decks differ by a few percent of column width, and a
    three-bucket label would call them identical.
    """
    widths = _column_widths(shapes, page_w)
    if len(widths) < 2:
        return "n/a"
    a, b = widths[0], widths[1]
    if b <= 0:
        return "n/a"
    ratio = a / (a + b)
    return f"{round(ratio * 50) / 50:.2f}"


def _scale_bucket(shapes) -> str:
    size = _dominant_size(shapes)
    for label, lo in (("xs", 0), ("s", 20), ("m", 28), ("l", 40), ("xl", 60), ("xxl", 90)):
        if size >= lo:
            bucket = label
    return bucket


def _align_bucket(slide, shapes) -> str:
    """Dominant paragraph alignment of the body text on the page."""
    counts = {"l": 0, "c": 0, "r": 0}
    for sh in slide.shapes:
        if not sh.has_text_frame or not sh.text_frame.text.strip():
            continue
        for para in sh.text_frame.paragraphs:
            al = str(getattr(para, "alignment", "") or "").upper()
            if "CENTER" in al:
                counts["c"] += 1
            elif "RIGHT" in al:
                counts["r"] += 1
            elif "LEFT" in al:
                counts["l"] += 1
    best = max(counts, key=lambda k: counts[k])
    return best if counts[best] else "l"


def _rhythm_bucket(shapes) -> str:
    rows = sorted({round(s["rect"][1] * 2) / 2 for s in shapes if s["rect"][3] >= 0.3})
    n = len(rows)
    return "1" if n <= 1 else "2" if n == 2 else "3" if n == 3 else "4" if n == 4 else "5+"


def _ornament_bucket(dots: int, rules: dict, rotated: int) -> str:
    if dots >= 8:
        return "dots"
    if rotated >= 2:
        return "rot"
    if rules["v"] >= 1 and rules["h"] >= 1:
        return "cross"
    if rules["v"] >= 1:
        return "vrule"
    if rules["h"] >= 2:
        return "hrules"
    return "none"


def fine(slide, shapes, dots: int = 0, page_w: float = 13.333) -> dict:
    """The dimensions the coarse key cannot see.

    `key` answers "which skeleton is this?". `fine` answers "does this page
    look like the same page in another deck?" — column proportion, type scale,
    dominant alignment, vertical rhythm and ornament. Two decks can pass every
    coarse check and still be one template with different words, because the
    coarse key does not read any of these.
    """
    rules = {"v": 0, "h": 0}
    rotated = 0
    for sh in slide.shapes:
        r = _rect(sh)
        if not r:
            continue
        is_rule, orient = _is_rule(sh)
        if is_rule:
            rules[orient] += 1
            continue
        try:
            if abs(float(getattr(sh, "rotation", 0) or 0)) >= 1.0:
                rotated += 1
        except Exception:
            pass
    return {
        "split": _split_bucket(shapes, page_w),
        "scale": _scale_bucket(shapes),
        "align": _align_bucket(slide, shapes),
        "rhythm": _rhythm_bucket(shapes),
        "ornament": _ornament_bucket(dots, rules, rotated),
    }


def fine_key(sig: dict) -> str:
    return f"{sig['key']}|{sig['split']}|{sig['scale']}|{sig['align']}|{sig['rhythm']}|{sig['ornament']}"


def geometry_vector(shapes, page_w: float = 13.333, page_h: float = 7.5) -> list[list[float]]:
    """Normalised text-block geometry, used to detect *identical* skeletons.

    Coordinates are expressed as fractions of the page so two decks with
    different margins can still be compared. Footers, folios and kickers are
    dropped: they are voice furniture, not composition.
    """
    out = []
    for s in shapes:
        x, y, bw, bh = s["rect"]
        if s["size"] <= 10 and bh < 0.4:
            continue
        if y > page_h - 0.9:
            continue
        out.append([round(x / page_w, 2), round(y / page_h, 2), round(bw / page_w, 2), round(bh / page_h, 2)])
    out.sort()
    return out


def key(sig: dict) -> str:
    dev = "+".join(sig["devices"]) or "-"
    return f"{sig['title_zone']}|{sig['columns']}|{sig['path']}|{dev}"


def deck_signatures(path: Path) -> list[dict]:
    prs = Presentation(str(path))
    out = []
    for i, slide in enumerate(prs.slides, 1):
        sig = signature(slide)
        sig["page"] = i
        out.append(sig)
    return out


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: page_signature.py <deck.pptx> [deck2.pptx ...]", file=sys.stderr)
        return 2
    payload = {}
    for arg in argv:
        p = Path(arg)
        payload[p.name] = deck_signatures(p)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

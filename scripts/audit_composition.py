#!/usr/bin/env python3
"""
Measure composition signals in a PPTX.

This is not an art critic. It measures geometry/typography proxies that often
correlate with weak hierarchy, template-like layouts, or accidental clutter:

  - role-level type scale (title/body/caption/footnote)
  - max/body scale jump
  - text density and visual coverage
  - left-edge alignment clusters
  - focal text blocks
  - visual balance (left/right, top/bottom)
  - 3x3 grid occupancy
  - deck-level composition diversity

Outputs JSON + Markdown. Scores are heuristic and should be read together with
rendered images.

Usage:
  python3 scripts/audit_composition.py deck.pptx --json composition.json --md composition.md
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

EMU_PER_INCH = 914400.0
CJK_RE = __import__("re").compile(r"[\u3000-\u303F\u4E00-\u9FFF\uFF00-\uFFEF]")


def inch(value: int | None) -> float:
    if value is None:
        return 0.0
    return float(value) / EMU_PER_INCH


def iter_shapes(shapes) -> Iterable:
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from iter_shapes(shape.shapes)
        else:
            yield shape


def rounded_sizes(sizes: list[float]) -> list[float]:
    return sorted({round(s, 1) for s in sizes if 6 <= s <= 200})


def get_text(shape) -> str:
    if not getattr(shape, "has_text_frame", False):
        return ""
    try:
        return shape.text_frame.text.strip()
    except Exception:
        return ""


def estimate_units(text: str) -> float:
    units = 0.0
    for ch in str(text):
        if CJK_RE.match(ch):
            units += 1.0
        elif ch.isspace():
            units += 0.28
        elif ch.isupper() or ch.isdigit():
            units += 0.62
        elif ch.islower():
            units += 0.52
        else:
            units += 0.38
    return units


def estimated_text_box(block: dict, font_pt: float) -> dict:
    """Approximate the inked bbox of a text block rather than its container."""
    if font_pt <= 0:
        return {**block, "w": 0.0, "h": 0.0}
    em = font_pt / 72.0
    chars_per_line = max(1, int(block["w"] / em))
    units = estimate_units(block["text"])
    lines = max(1, math.ceil(units / chars_per_line))
    line_units = min(chars_per_line, max(1.0, units / lines))
    inked_w = min(block["w"], line_units * em)
    inked_h = min(block["h"], lines * em * 1.35)
    return {**block, "w": max(0.0, inked_w), "h": max(0.0, inked_h)}


def is_decoration(block: dict) -> bool:
    sizes = block.get("sizes") or [0]
    return max(sizes) >= 100 and len(block.get("text", "")) <= 3


def cluster_sizes(sizes: list[float], ratio: float = 1.18) -> list[float]:
    """Collapse near-adjacent sizes into role-level clusters."""
    vals = sorted(set(sizes))
    if not vals:
        return []
    clusters = [vals[0]]
    for value in vals[1:]:
        if value > clusters[-1] * ratio:
            clusters.append(value)
    return clusters


def get_font_sizes(shape) -> list[float]:
    sizes: list[float] = []
    if not getattr(shape, "has_text_frame", False):
        return sizes
    try:
        for paragraph in shape.text_frame.paragraphs:
            if paragraph.font.size is not None:
                sizes.append(float(paragraph.font.size.pt))
            for run in paragraph.runs:
                if run.font.size is not None:
                    sizes.append(float(run.font.size.pt))
    except Exception:
        pass
    return sizes


def box_contains(shape, px: float, py: float) -> bool:
    return (
        shape["x"] <= px <= shape["x"] + shape["w"]
        and shape["y"] <= py <= shape["y"] + shape["h"]
    )


def visual_coverage(shapes: list[dict], slide_w: float, slide_h: float,
                    cols: int = 90, rows: int = 50) -> float:
    if not shapes:
        return 0.0
    hits = 0
    for ix in range(cols):
        px = (ix + 0.5) * slide_w / cols
        for iy in range(rows):
            py = (iy + 0.5) * slide_h / rows
            if any(box_contains(s, px, py) for s in shapes):
                hits += 1
    return hits / float(cols * rows)


def cluster_edges(blocks: list[dict], tolerance: float = 0.12) -> list[float]:
    xs = sorted(b["x"] for b in blocks)
    if not xs:
        return []
    clusters = [xs[0]]
    for x in xs[1:]:
        if abs(x - clusters[-1]) > tolerance:
            clusters.append(x)
    return clusters


def weighted_centroid(shapes: list[dict], slide_w: float, slide_h: float) -> tuple[float, float]:
    total = sum(s["w"] * s["h"] for s in shapes) or 1.0
    cx = sum((s["x"] + s["w"] / 2) * s["w"] * s["h"] for s in shapes) / total
    cy = sum((s["y"] + s["h"] / 2) * s["w"] * s["h"] for s in shapes) / total
    return cx / slide_w, cy / slide_h


def grid_occupancy(shapes: list[dict], slide_w: float, slide_h: float) -> list[int]:
    cells: set[int] = set()
    for s in shapes:
        cx = (s["x"] + s["w"] / 2) / slide_w
        cy = (s["y"] + s["h"] / 2) / slide_h
        col = min(2, max(0, int(cx * 3)))
        row = min(2, max(0, int(cy * 3)))
        cells.add(row * 3 + col + 1)
    return sorted(cells)


def band(value: float, low: float = 0.42, high: float = 0.58) -> str:
    if value < low:
        return "L" if low == 0.42 else "T"
    if value > high:
        return "R" if low == 0.42 else "B"
    return "C" if low == 0.42 else "M"


def occupied_cells(shapes: list[dict], slide_w: float, slide_h: float,
                   cols: int = 48, rows: int = 27) -> set[tuple[int, int]]:
    """Coarse occupancy grid.

    Text blocks count by their *inked* box (`ink`), not their frame: a text
    frame is often three times wider than the text in it, and counting frames
    would report every page as one solid block. Hairlines and rules under
    0.12in are skipped — they connect regions without carrying content.
    """
    cells: set[tuple[int, int]] = set()
    for raw in shapes:
        s = raw.get("ink") or raw
        if min(s["w"], s["h"]) < 0.12:
            continue
        x0 = max(0, int(s["x"] / slide_w * cols))
        x1 = min(cols - 1, int((s["x"] + s["w"]) / slide_w * cols))
        y0 = max(0, int(s["y"] / slide_h * rows))
        y1 = min(rows - 1, int((s["y"] + s["h"]) / slide_h * rows))
        for cx in range(x0, x1 + 1):
            for cy in range(y0, y1 + 1):
                cells.add((cx, cy))
    return cells


def effective_regions(shapes: list[dict], slide_w: float, slide_h: float,
                      cols: int = 48, rows: int = 27) -> int:
    """Number of visually separate content regions on a page.

    A page with one region is a single block of content — legible, but it is
    the shape every template produces. A page with five or more is fragmented.
    Counting regions makes that trade-off measurable instead of a matter of
    taste. Regions smaller than two cells are treated as specks (a rule end, a
    tick) and ignored.
    """
    cells = occupied_cells(shapes, slide_w, slide_h, cols, rows)
    seen: set[tuple[int, int]] = set()
    regions = 0
    for cell in cells:
        if cell in seen:
            continue
        stack = [cell]
        seen.add(cell)
        size = 0
        while stack:
            cx, cy = stack.pop()
            size += 1
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nxt = (cx + dx, cy + dy)
                    if nxt in cells and nxt not in seen:
                        seen.add(nxt)
                        stack.append(nxt)
        if size >= 4:
            regions += 1
    return regions


@dataclass
class SlideComposition:
    index: int
    title: str
    unique_sizes: list[float]
    role_levels: int
    body_size: float
    max_size: float
    scale_ratio: float
    text_density: float
    coverage: float
    left_edges: list[float]
    focal_blocks: list[str]
    balance: str
    grid_cells: list[int]
    fingerprint: str
    regions: int = 1
    ink_ratio: float = 0.0
    warnings: list[dict] = field(default_factory=list)
    score: int = 100


def collect_shapes(slide, slide_w: float, slide_h: float) -> tuple[list[dict], list[dict]]:
    all_shapes: list[dict] = []
    text_shapes: list[dict] = []
    for shape in iter_shapes(slide.shapes):
        try:
            x, y = inch(shape.left), inch(shape.top)
            w, h = inch(shape.width), inch(shape.height)
        except Exception:
            continue
        if w <= 0.02 or h <= 0.02:
            continue
        text = get_text(shape)
        sizes = get_font_sizes(shape)
        item = {
            "x": x, "y": y, "w": w, "h": h,
            "text": text,
            "sizes": sizes,
            "is_text": bool(text),
            "name": getattr(shape, "name", ""),
        }
        if text and sizes:
            item["ink"] = estimated_text_box(item, max(sizes))
        # Do not let a full-bleed background rectangle dominate coverage.
        if not text and w * h >= slide_w * slide_h * 0.92:
            continue
        all_shapes.append(item)
        if text:
            text_shapes.append(item)
    return all_shapes, text_shapes


MODE = "restrained"
TEXT_DENSE_MAX = 0.42
COVERAGE_MAX = 0.78
EDGE_MAX = 5
ROLE_MAX = 4


def audit_slide(slide, index: int, slide_w: float, slide_h: float) -> SlideComposition:
    all_shapes, text_shapes = collect_shapes(slide, slide_w, slide_h)
    sizes = [s for block in text_shapes for s in block["sizes"]]
    unique_sizes = rounded_sizes(sizes)

    # Role levels: collapse near-adjacent sizes into role clusters.
    role_sizes = [s for s in unique_sizes if s >= 12]
    role_levels = len(cluster_sizes(role_sizes)) + (1 if any(s < 12 for s in unique_sizes) else 0)
    body_candidates = [s for s in unique_sizes if 9 <= s <= 24]
    body_size = statistics.median(body_candidates) if body_candidates else (
        statistics.median(unique_sizes) if unique_sizes else 0.0
    )
    max_size = max(unique_sizes) if unique_sizes else 0.0
    scale_ratio = (max_size / body_size) if body_size else 0.0

    text_area = sum(b["ink"]["w"] * b["ink"]["h"] for b in text_shapes if "ink" in b)
    text_density = min(1.0, text_area / (slide_w * slide_h)) if slide_w * slide_h else 0.0
    coverage_shapes = [b for b in all_shapes if not b["is_text"]]
    coverage_shapes += [b["ink"] for b in text_shapes if "ink" in b]
    coverage = visual_coverage(coverage_shapes, slide_w, slide_h)
    picture_area = 0.0
    for shape in iter_shapes(slide.shapes):
        if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            try:
                picture_area += inch(shape.width) * inch(shape.height)
            except Exception:
                pass
    picture_coverage = min(1.0, picture_area / (slide_w * slide_h)) if slide_w * slide_h else 0.0
    image_led = picture_coverage >= 0.45
    if image_led:
        coverage = max(coverage, picture_coverage)

    align_blocks = [
        b for b in text_shapes
        if max(b["sizes"] or [0]) >= 12 and b["w"] >= 0.8 and b["y"] < slide_h - 0.7
    ]
    edges = cluster_edges(align_blocks)

    focal_blocks = []
    if max_size:
        threshold = max(36.0, max_size * 0.66)
        for b in text_shapes:
            if max(b["sizes"] or [0]) >= threshold and len(b["text"]) >= 2:
                label = b["text"].replace("\n", " ")[:28]
                focal_blocks.append(f"{label} ({max(b['sizes']):.0f} pt)")

    cx, cy = weighted_centroid(all_shapes, slide_w, slide_h)
    balance = f"{band(cx)}{band(cy)}"
    cells = grid_occupancy(all_shapes, slide_w, slide_h)
    fingerprint = f"{balance}:{''.join(str(c) for c in cells)}"

    title = ""
    top = [b for b in text_shapes if b["y"] < 1.6 and not is_decoration(b)]
    if top:
        title = max(top, key=lambda b: max(b["sizes"] or [0]))["text"].replace("\n", " ")[:48]
    elif text_shapes:
        candidates = [b for b in text_shapes if not is_decoration(b)]
        if candidates:
            title = max(candidates, key=lambda b: max(b["sizes"] or [0]))["text"].replace("\n", " ")[:48]

    warnings: list[dict] = []
    if role_levels > ROLE_MAX:
        warnings.append({
            "code": "TYPE_SCALE",
            "severity": "medium",
            "message": f"约 {role_levels} 个角色层级（字号 {', '.join(f'{s:g}' for s in unique_sizes)}）。",
            "fix": "合并到 ≤4 层：标题 / 正文 / 注释 / 脚注；不要用 5 个相近字号。",
        })
    if scale_ratio and scale_ratio < 1.8:
        warnings.append({
            "code": "SCALE_JUMP",
            "severity": "medium",
            "message": f"最大/正文比仅 {scale_ratio:.2f}×，层级偏温。",
            "fix": "内容页目标 2.2–4×；封面/海报 5–12×。先加大标题或减小正文。",
        })
    if len(edges) > EDGE_MAX:
        warnings.append({
            "code": "ALIGNMENT_NOISE",
            "severity": "medium",
            "message": f"检出 {len(edges)} 个左边缘簇：{', '.join(f'{x:.2f}' for x in edges)} in。",
            "fix": "把正文/标题/注释收敛到 3–5 条主对齐线；表格列可保留网格线。",
        })
    if text_density > TEXT_DENSE_MAX:
        warnings.append({
            "code": "TEXT_DENSE",
            "severity": "medium",
            "message": f"文本块面积约占页面 {text_density * 100:.0f}%，偏密。",
            "fix": "删一条证据、拆页，或把一部分内容移到备注。",
        })
    if coverage < 0.08 and sum(len(b["text"]) for b in text_shapes) < 24:
        warnings.append({
            "code": "VISUAL_EMPTY",
            "severity": "low",
            "message": f"视觉覆盖仅 {coverage * 100:.0f}%，内容很少。",
            "fix": "如果这是刻意的呼吸页，保留；否则加一个真正的视觉锚点，而不是装饰。",
        })
    if coverage > COVERAGE_MAX and not image_led:
        warnings.append({
            "code": "VISUAL_DENSE",
            "severity": "low",
            "message": f"视觉覆盖 {coverage * 100:.0f}%，页面几乎没有留白。",
            "fix": "留白 25–55%；删掉不承担信息的形状。",
        })

    score = 100
    score -= max(0, role_levels - ROLE_MAX) * 7
    if scale_ratio and scale_ratio < 1.8:
        score -= 12
    score -= max(0, len(edges) - EDGE_MAX) * 5
    if text_density > TEXT_DENSE_MAX:
        score -= 10
    if coverage < 0.08:
        score -= 6
    if coverage > COVERAGE_MAX and not image_led:
        score -= 6
    score = max(0, min(100, score))

    regions = effective_regions(all_shapes, slide_w, slide_h)
    ink = len(occupied_cells(all_shapes, slide_w, slide_h)) / float(48 * 27)

    return SlideComposition(
        index=index,
        regions=regions,
        ink_ratio=round(ink, 3),
        title=title,
        unique_sizes=unique_sizes,
        role_levels=role_levels,
        body_size=body_size,
        max_size=max_size,
        scale_ratio=scale_ratio,
        text_density=text_density,
        coverage=coverage,
        left_edges=edges,
        focal_blocks=focal_blocks,
        balance=balance,
        grid_cells=cells,
        fingerprint=fingerprint,
        warnings=warnings,
        score=score,
    )


def audit(pptx_path: Path, mode: str = "restrained") -> dict:
    prs = Presentation(str(pptx_path))
    slide_w = inch(prs.slide_width)
    slide_h = inch(prs.slide_height)
    slides = [
        audit_slide(slide, i, slide_w, slide_h)
        for i, slide in enumerate(prs.slides, start=1)
    ]

    fingerprints = [s.fingerprint for s in slides]
    unique_fingerprints = len(set(fingerprints))
    diversity = unique_fingerprints / len(slides) if slides else 0.0
    avg_score = round(sum(s.score for s in slides) / len(slides)) if slides else 0

    deck_warnings = []
    if diversity < 0.5 and len(slides) >= 4:
        deck_warnings.append({
            "code": "LOW_DIVERSITY",
            "severity": "medium",
            "message": f"仅 {unique_fingerprints}/{len(slides)} 种构图指纹，版式开始重复。",
            "fix": "至少准备 4 种构图（见 aesthetic-elevation.md 的 R1–R10），每 2–3 页换一次。",
        })

    # Region count is reported, not scored. Scoring it would reward one safe
    # middle value and push every page toward it — the failure mode where a
    # deck optimises the metric and loses the variety (see references/
    # variation.md). Only the two extremes are flagged, as warnings.
    region_counts = [s.regions for s in slides]
    ink_ratios = [s.ink_ratio for s in slides]
    if len(slides) >= 4 and all(r <= 1 for r in region_counts):
        deck_warnings.append({
            "code": "SINGLE_BLOCK_DECK",
            "severity": "medium",
            "message": "每一页都只有一个内容区域：整份 deck 是单块版式，"
                       "读者看不到第二个视觉锚点。",
            "fix": "至少让 1/3 的页面出现第二个区域（侧栏、图注、指标条、图例）。",
        })
    if len(slides) >= 4 and sum(1 for r in region_counts if r >= 7) > len(slides) / 2:
        deck_warnings.append({
            "code": "FRAGMENTED_DECK",
            "severity": "medium",
            "message": f"{sum(1 for r in region_counts if r >= 7)}/{len(slides)} 页有 7 个以上"
                       "独立区域：页面开始碎片化。",
            "fix": "把零散的小块并成 2–3 个组，或用一条基线/一块底色把它们连起来。",
        })

    score = avg_score
    if deck_warnings:
        score = max(0, score - 8 * len(deck_warnings))

    return {
        "file": str(pptx_path),
        "mode": mode,
        "slide_size": {"width": round(slide_w, 3), "height": round(slide_h, 3)},
        "summary": {
            "slides": len(slides),
            "score": score,
            "average_slide_score": avg_score,
            "warnings": sum(len(s.warnings) for s in slides) + len(deck_warnings),
            "unique_fingerprints": unique_fingerprints,
            "region_counts": region_counts,
            "ink_ratio_mean": round(sum(ink_ratios) / len(ink_ratios), 3) if ink_ratios else 0.0,
            "diversity": round(diversity, 3),
            # SKILL.md gate: score >= 80, and >=4 fingerprints on a 10+ page deck.
            "verdict": (
                "PASS" if score >= 80 and (len(slides) < 10 or unique_fingerprints >= 4)
                else "WARN" if score >= 65 and (len(slides) < 10 or unique_fingerprints >= 3)
                else "FAIL"
            ),
        },
        "deck_warnings": deck_warnings,
        "slides": [
            {
                "index": s.index,
                "title": s.title,
                "unique_sizes": s.unique_sizes,
                "role_levels": s.role_levels,
                "body_size": round(s.body_size, 1),
                "max_size": round(s.max_size, 1),
                "scale_ratio": round(s.scale_ratio, 2),
                "text_density": round(s.text_density, 3),
                "coverage": round(s.coverage, 3),
                "left_edges": [round(x, 2) for x in s.left_edges],
                "focal_blocks": s.focal_blocks,
                "balance": s.balance,
                "grid_cells": s.grid_cells,
                "regions": s.regions,
                "ink_ratio": s.ink_ratio,
                "fingerprint": s.fingerprint,
                "warnings": s.warnings,
                "score": s.score,
            }
            for s in slides
        ],
    }


def to_markdown(result: dict) -> str:
    s = result["summary"]
    lines = [
        "# 构图审计报告",
        "",
        f"- 文件：`{result['file']}`",
        f"- 画布：{result['slide_size']['width']} × {result['slide_size']['height']} in",
        f"- 页数：{s['slides']}",
        f"- **构图健康分：{s['score']} / 100**（启发式，不是审美判决）",
        f"- 构图指纹：{s['unique_fingerprints']} 种 / {s['slides']} 页（diversity {s['diversity']:.0%}）",
        f"- 警告：{s['warnings']} 条",
        "",
        "> 这个分数测量的是字号层级、尺度跳跃、文本密度、视觉覆盖、对齐簇和构图多样性；它不判断叙事、品牌真实性、图片内容与数据真假。",
        "",
    ]

    if result["deck_warnings"]:
        lines.append("## 全 deck")
        lines.append("")
        for w in result["deck_warnings"]:
            lines.append(f"- **[{w['severity'].upper()}][{w['code']}]** {w['message']}")
            lines.append(f"  - 修复：{w['fix']}")
        lines.append("")

    lines.append("## 逐页")
    lines.append("")
    for slide in result["slides"]:
        lines.append(f"### Slide {slide['index']:02d} — {slide['title'] or '（无标题）'} · {slide['score']}/100")
        lines.append(
            f"- 字号：{', '.join(f'{x:g}' for x in slide['unique_sizes']) or '—'}；"
            f"角色层级 {slide['role_levels']}；最大/正文 {slide['scale_ratio']:.2f}×"
        )
        lines.append(
            f"- 文本密度 {slide['text_density'] * 100:.0f}%；视觉覆盖 {slide['coverage'] * 100:.0f}%；"
            f"左边缘簇 {len(slide['left_edges'])}；平衡 {slide['balance']}；3×3 占据 {len(slide['grid_cells'])} 格"
        )
        if slide["focal_blocks"]:
            lines.append(f"- 主焦点候选：{' / '.join(slide['focal_blocks'][:3])}")
        if slide["warnings"]:
            for w in slide["warnings"]:
                lines.append(f"- **[{w['severity'].upper()}][{w['code']}]** {w['message']}")
                lines.append(f"  - 修复：{w['fix']}")
        else:
            lines.append("- 未检出构图层警告；仍需看渲染图确认叙事与审美。")
        lines.append("")

    lines.extend([
        "## 说明",
        "",
        "- 自动检查覆盖：字号角色层级、最大/正文比、文本密度、视觉覆盖、左边缘对齐簇、视觉平衡、3×3 网格占据、构图多样性。",
        "- 不覆盖：叙事质量、品牌调性、图片是否合适、字体授权、素材版权、数据真假。",
        "- 分数是启发式；一个强方向可以故意保留低分项，只要写得出理由。最终必须看渲染图。",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx")
    parser.add_argument("--json", dest="json_out")
    parser.add_argument("--md", dest="md_out")
    parser.add_argument("--mode", default="restrained", choices=["restrained", "expressive"])
    args = parser.parse_args()

    global MODE, TEXT_DENSE_MAX, COVERAGE_MAX, EDGE_MAX, ROLE_MAX
    MODE = args.mode
    if MODE == "expressive":
        # Poster pages legitimately run big type over a colour field and break
        # the grid. Relax the density/edge rules, keep the scale and overlap ones.
        TEXT_DENSE_MAX = 0.58
        COVERAGE_MAX = 0.93
        EDGE_MAX = 7
        ROLE_MAX = 5

    result = audit(Path(args.pptx), args.mode)
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    if args.md_out:
        Path(args.md_out).write_text(to_markdown(result), encoding="utf-8")

    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

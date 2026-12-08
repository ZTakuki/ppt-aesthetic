#!/usr/bin/env python3
"""
Audit a PPTX for measurable design problems.

Checks:
  - slide size / margins
  - text overflow (estimated)
  - shape overlap
  - contrast (solid fills only)
  - minimum font sizes
  - title consistency
  - layout variety
  - data source presence
  - speaker notes presence

Outputs JSON + Markdown. This is a "landmine detector", not an art critic.

Usage:
  python3 scripts/audit.py deck.pptx --json audit.json --md audit.md
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from pptx import Presentation
from pptx.enum.dml import MSO_FILL, MSO_THEME_COLOR
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Emu

sys.path.insert(0, str(Path(__file__).resolve().parent))
from page_signature import signature  # noqa: E402

EMU_PER_INCH = 914400.0
CJK_RE = re.compile(r"[\u3000-\u303F\u4E00-\u9FFF\uFF00-\uFFEF]")


# ---------- geometry / color ----------

def inch(value: int | None) -> float:
    if value is None:
        return 0.0
    return float(value) / EMU_PER_INCH


def estimate_units(text: str) -> float:
    units = 0.0
    for ch in text:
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


def rgb_to_hex(rgb) -> str | None:
    if rgb is None:
        return None
    try:
        return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"
    except Exception:
        return None


def srgb_to_linear(c: int) -> float:
    v = c / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    hex_color = hex_color.lstrip("#")
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * srgb_to_linear(r) + 0.7152 * srgb_to_linear(g) + 0.0722 * srgb_to_linear(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = luminance(fg), luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def get_solid_fill(shape) -> str | None:
    try:
        if shape.fill.type == MSO_FILL.SOLID:
            return rgb_to_hex(shape.fill.fore_color.rgb)
    except Exception:
        return None
    return None


def get_run_color(run) -> str | None:
    try:
        color = run.font.color
        if color.type == MSO_THEME_COLOR.NOT_THEME_COLOR and color.rgb is not None:
            return rgb_to_hex(color.rgb)
    except Exception:
        return None
    return None


def get_font_color(font) -> str | None:
    """Read explicit RGB from a run or paragraph font, regardless of color.type quirks."""
    try:
        rgb = font.color.rgb
        if rgb is not None:
            return rgb_to_hex(rgb)
    except Exception:
        pass
    return None


def get_slide_bg(slide) -> str:
    # Effective background: slide -> layout -> master.
    chain = [slide]
    try:
        chain.append(slide.slide_layout)
        chain.append(slide.slide_layout.slide_master)
    except Exception:
        pass
    bg = "#FFFFFF"
    for obj in chain:
        try:
            if obj.background.fill.type == MSO_FILL.SOLID:
                bg = rgb_to_hex(obj.background.fill.fore_color.rgb) or "#FFFFFF"
                break
        except Exception:
            continue
    # A full-bleed solid rectangle is the real ground on display pages;
    # without this, text over a colour field is measured against the layout white.
    for shape in slide.shapes:
        try:
            if shape.fill.type != MSO_FILL.SOLID:
                continue
            if shape.width / 914400.0 >= 12.9 and shape.height / 914400.0 >= 7.2:
                bg = rgb_to_hex(shape.fill.fore_color.rgb) or bg
        except Exception:
            continue
    return bg


# ---------- data ----------

@dataclass
class TextBlock:
    text: str
    x: float
    y: float
    w: float
    h: float
    font_pt: float
    color: str | None
    fill: str | None
    shape_name: str
    is_decoration: bool = False
    line_spacing: float | None = None


@dataclass
class Issue:
    code: str
    severity: str  # high / medium / low
    message: str
    fix: str
    shape: str | None = None


@dataclass
class SlideReport:
    index: int
    kind: str
    issues: list[Issue] = field(default_factory=list)
    blocks: list[TextBlock] = field(default_factory=list)
    title: TextBlock | None = None
    has_chart: bool = False
    has_table: bool = False
    has_source: bool = False
    has_notes: bool = False


# ---------- extraction ----------

def iter_shapes(shapes) -> Iterable:
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from iter_shapes(shape.shapes)
        else:
            yield shape


def extract_blocks(slide, slide_w: float, slide_h: float) -> tuple[list[TextBlock], bool, bool]:
    blocks: list[TextBlock] = []
    has_chart = False
    has_table = False

    for shape in iter_shapes(slide.shapes):
        if getattr(shape, "has_chart", False):
            has_chart = True
        if getattr(shape, "has_table", False):
            has_table = True

        if not getattr(shape, "has_text_frame", False):
            continue

        text = shape.text_frame.text.strip()
        if not text:
            continue

        x, y = inch(shape.left), inch(shape.top)
        w, h = inch(shape.width), inch(shape.height)
        if w <= 0 or h <= 0:
            continue

        # Font size: max across runs; fallback to paragraph font, then 18.
        sizes = []
        colors = []
        line_spacing = None
        for p in shape.text_frame.paragraphs:
            if line_spacing is None and isinstance(p.line_spacing, float):
                line_spacing = p.line_spacing
            if p.font.size is not None:
                sizes.append(float(p.font.size.pt))
            p_color = get_font_color(p.font)
            if p_color:
                colors.append(p_color)
            for r in p.runs:
                if r.font.size is not None:
                    sizes.append(float(r.font.size.pt))
                if not p_color:
                    rc = get_font_color(r.font)
                    if rc:
                        colors.append(rc)
        font_pt = max(sizes) if sizes else 18.0
        color = colors[0] if colors else None
        fill = get_solid_fill(shape)

        is_decoration = font_pt >= 100 and len(text) <= 3
        blocks.append(TextBlock(
            text=text, x=x, y=y, w=w, h=h,
            font_pt=font_pt, color=color, fill=fill,
            shape_name=getattr(shape, "name", ""),
            is_decoration=is_decoration, line_spacing=line_spacing,
        ))

    return blocks, has_chart, has_table


def is_footer(block: TextBlock, slide_h: float) -> bool:
    return block.font_pt <= 10 and block.y >= slide_h - 0.8 and len(block.text) <= 40


def is_full_bleed(block: TextBlock, slide_w: float, slide_h: float) -> bool:
    return block.w >= slide_w * 0.9 and block.h >= slide_h * 0.9


# ---------- checks ----------

def check_overflow(block: TextBlock) -> Issue | None:
    if block.is_decoration or len(block.text) < 8:
        return None
    em = block.font_pt / 72.0
    chars_per_line = max(1, int(block.w / em))
    lines = max(1, math.ceil(estimate_units(block.text) / chars_per_line))
    needed = lines * em * (block.line_spacing or 1.35)
    if needed > block.h * 1.08:
        return Issue(
            code="OVERFLOW",
            severity="high",
            message=f"文本可能溢出：约需 {needed:.2f} in，高仅 {block.h:.2f} in。",
            fix="减字、拆页、缩小字号或加大文本框。",
            shape=block.shape_name,
        )
    return None


def check_margins(block: TextBlock, slide_w: float, slide_h: float) -> Issue | None:
    if block.shape_name == "FOLIO":
        return None
    if block.font_pt >= 100 and len(block.text) <= 6:
        return None
    if block.is_decoration or is_footer(block, slide_h) or is_full_bleed(block, slide_w, slide_h):
        return None
    margin = 0.62
    tol = 0.05
    if block.x < margin - tol or block.y < 0.35 - tol:
        return Issue(
            code="MARGIN",
            severity="medium",
            message=f"元素进入边距区：x={block.x:.2f} in, y={block.y:.2f} in。",
            fix="移到 ≥0.55 in 的安全区。",
            shape=block.shape_name,
        )
    if block.x + block.w > slide_w - margin + tol or block.y + block.h > slide_h - 0.35 + tol:
        return Issue(
            code="MARGIN",
            severity="medium",
            message=f"元素贴边/越界：右={block.x + block.w:.2f} in, 下={block.y + block.h:.2f} in。",
            fix="缩宽/上移，保留 ≥0.55 in 边距。",
            shape=block.shape_name,
        )
    return None


def check_contrast(block: TextBlock, slide_bg: str) -> Issue | None:
    if block.is_decoration or not block.color:
        return None
    bg = block.fill or slide_bg
    try:
        ratio = contrast_ratio(block.color, bg)
    except Exception:
        return None
    threshold = 3.0 if block.font_pt >= 24 else 4.5
    if ratio < threshold:
        return Issue(
            code="CONTRAST",
            severity="high" if block.font_pt < 24 else "medium",
            message=f"对比度 {ratio:.2f}:1，低于 {threshold}:1（{block.color} on {bg}）。",
            fix="加深文字或降低背景明度；不要用浅灰字配浅底。",
            shape=block.shape_name,
        )
    return None


def check_min_font(block: TextBlock, slide_h: float) -> Issue | None:
    if block.is_decoration or is_footer(block, slide_h):
        return None
    # Only flag likely body copy: not a kicker, caption, source line, or contact.
    if block.font_pt >= 14:
        return None
    if block.y < 1.5 or block.y > slide_h - 1.35:
        return None
    if any(k in block.text for k in ("来源", "单位", "注", "示例", "版权", "联系")):
        return None
    if len(block.text) < 25:
        return None
    return Issue(
        code="FONT_SIZE",
        severity="medium",
        message=f"正文可能偏小：{block.font_pt:.0f} pt。",
        fix="正文 ≥16 pt；注释 ≥11 pt；脚注 ≥9 pt。",
        shape=block.shape_name,
    )


def box_area(b: TextBlock) -> float:
    return max(0.0, b.w) * max(0.0, b.h)


def intersection_area(a: TextBlock, b: TextBlock) -> float:
    x1, y1 = max(a.x, b.x), max(a.y, b.y)
    x2, y2 = min(a.x + a.w, b.x + b.w), min(a.y + a.h, b.y + b.h)
    return max(0.0, x2 - x1) * max(0.0, y2 - y1)


def check_overlaps(blocks: list[TextBlock]) -> list[Issue]:
    issues: list[Issue] = []
    candidates = [b for b in blocks if not b.is_decoration and b.w > 0.1 and b.h > 0.1]
    for i, a in enumerate(candidates):
        for b in candidates[i + 1:]:
            inter = intersection_area(a, b)
            if inter <= 0:
                continue
            smaller = min(box_area(a), box_area(b))
            if smaller <= 0:
                continue
            ratio = inter / smaller
            if ratio > 0.08:
                issues.append(Issue(
                    code="OVERLAP",
                    severity="high" if ratio > 0.2 else "medium",
                    message=f"文本块重叠 {ratio * 100:.0f}%：“{a.text[:12]}” 与 “{b.text[:12]}”。",
                    fix="移开/缩小其中一个；保持 ≥0.3 in 间距。",
                    shape=f"{a.shape_name} / {b.shape_name}",
                ))
    return issues


def detect_kind(slide, blocks: list[TextBlock], slide_w: float, slide_h: float) -> str:
    if not blocks:
        return "blank"
    if len(blocks) <= 3 and any(b.font_pt >= 50 for b in blocks):
        return "cover/section"
    return "content"


def check_title_consistency(reports: list[SlideReport],
                            sigs: list[dict] | None = None) -> list[Issue]:
    """Consistency is only a virtue *within* a composition.

    v2.3 compared every content page's title against every other, which made
    layout variety a defect: a 54pt editorial title and a 28pt ledger title
    are a deliberate contrast, not drift. Compare only pages that share the
    same structural signature (title zone + columns + path + devices), so the
    rule still catches copy-paste inconsistency and stops punishing range.
    """
    if sigs is None:
        return []
    groups: dict[str, list[tuple[float, float, int]]] = {}
    for r, sig in zip(reports, sigs):
        if r.kind != "content" or not r.title:
            continue
        groups.setdefault(sig["key"], []).append((r.title.y, r.title.font_pt, r.index))

    issues: list[Issue] = []
    for key, rows in groups.items():
        if len(rows) < 2:
            continue
        ys = [x[0] for x in rows]
        sizes = [x[1] for x in rows]
        pages = ", ".join(f"{i:02d}" for _, _, i in rows)
        if statistics.pstdev(ys) > 0.08:
            issues.append(Issue(
                code="TITLE_DRIFT",
                severity="medium",
                message=f"同一骨架（{key}）的标题位置不一致：第 {pages} 页（标准差 {statistics.pstdev(ys):.2f} in）。",
                fix="同骨架页标题必须落在同一 y；换骨架才换标题位置。",
            ))
        if statistics.pstdev(sizes) > 4.0:
            issues.append(Issue(
                code="TITLE_SIZE",
                severity="medium",
                message=f"同一骨架（{key}）的标题字号不一致：{min(sizes):.0f}–{max(sizes):.0f} pt。",
                fix="同骨架页标题统一字号；不同骨架可以不同。",
            ))
    return issues


def check_variety(reports: list[SlideReport],
                  sigs: list[dict] | None = None) -> list[Issue]:
    """Deck-level skeleton economy.

    Two failures matter: one skeleton eating the deck, and two pages that are
    literally the same composition. Both are invisible to page-level checks,
    which is exactly how v2.3 shipped seven near-identical decks.
    """
    if sigs is None:
        return []
    keys = [sig["key"] for r, sig in zip(reports, sigs) if r.kind == "content"]
    if len(keys) < 3:
        return []
    issues: list[Issue] = []

    counts = Counter(keys)
    most_key, most_n = counts.most_common(1)[0]
    share = most_n / len(keys)
    if share >= 0.6:
        pages = [str(i + 1) for i, k in enumerate(keys) if k == most_key]
        issues.append(Issue(
            code="SAME_SKELETON",
            severity="medium",
            message=f"{share * 100:.0f}% 的内容页共用骨架 `{most_key}`（第 {', '.join(pages)} 页）。",
            fix="换成 matrix / ledger / stage / panel / zine，或改变标题区位与栏数；同一骨架最多占内容页一半。",
        ))

    dups = [k for k, n in counts.items() if n >= 2]
    for k in dups:
        pages = [str(i + 1) for i, kk in enumerate(keys) if kk == k]
        issues.append(Issue(
            code="DUPLICATE_SKELETON",
            severity="medium",
            message=f"第 {', '.join(pages)} 页骨架完全相同（`{k}`）。",
            fix="相邻两页不要同骨架；改栏数、改标题区位、或换页型。",
        ))
    return issues


def check_source(slide, report: SlideReport) -> Issue | None:
    if not (report.has_chart or report.has_table):
        return None
    text = " ".join(b.text for b in report.blocks)
    notes = ""
    if slide.has_notes_slide:
        notes = slide.notes_slide.notes_text_frame.text
    has_source = bool(re.search(r"(数据)?来源\s*[:：]|source\s*:", text, re.IGNORECASE)) or bool(
        re.search(r"(数据)?来源\s*[:：]|source\s*:", notes, re.IGNORECASE)
    )
    if has_source:
        report.has_source = True
        return None
    return Issue(
        code="DATA_SOURCE",
        severity="high",
        message="图表/表格页缺少来源标注。",
        fix="在图下或脚注写“来源：…，年份”。",
    )


def audit(pptx_path: Path) -> dict:
    prs = Presentation(str(pptx_path))
    slide_w = inch(prs.slide_width)
    slide_h = inch(prs.slide_height)

    reports: list[SlideReport] = []
    for i, slide in enumerate(prs.slides, start=1):
        blocks, has_chart, has_table = extract_blocks(slide, slide_w, slide_h)
        report = SlideReport(index=i, kind=detect_kind(slide, blocks, slide_w, slide_h),
                             blocks=blocks, has_chart=has_chart, has_table=has_table)
        report.has_notes = bool(
            slide.has_notes_slide and slide.notes_slide.notes_text_frame.text.strip()
        )

        # Title = largest text near the top, otherwise the largest non-decoration text.
        top_blocks = [b for b in blocks if b.y < 1.6 and not b.is_decoration]
        if top_blocks:
            report.title = max(top_blocks, key=lambda b: b.font_pt)
        elif blocks:
            candidates = [b for b in blocks if not b.is_decoration]
            if candidates:
                report.title = max(candidates, key=lambda b: b.font_pt)

        slide_bg = get_slide_bg(slide)
        for b in blocks:
            for check in (check_overflow, check_margins, check_contrast, check_min_font):
                if check is check_overflow:
                    issue = check(b)
                elif check is check_contrast:
                    issue = check(b, slide_bg)
                elif check is check_min_font:
                    issue = check(b, slide_h)
                else:
                    issue = check(b, slide_w, slide_h)
                if issue:
                    report.issues.append(issue)

        report.issues.extend(check_overlaps(blocks))

        src_issue = check_source(slide, report)
        if src_issue:
            report.issues.append(src_issue)

        if not report.has_notes:
            report.issues.append(Issue(
                code="NO_NOTES",
                severity="low",
                message="缺少演讲备注。",
                fix="每页写 1–3 句提示，不要写逐字稿。",
            ))

        reports.append(report)

    # Deck-level checks
    deck_issues: list[Issue] = []
    sigs = [signature(slide) for slide in prs.slides]
    deck_issues.extend(check_title_consistency(reports, sigs))
    deck_issues.extend(check_variety(reports, sigs))

    total_high = sum(1 for r in reports for i in r.issues if i.severity == "high") + \
                 sum(1 for i in deck_issues if i.severity == "high")
    total_med = sum(1 for r in reports for i in r.issues if i.severity == "medium") + \
                sum(1 for i in deck_issues if i.severity == "medium")
    total_low = sum(1 for r in reports for i in r.issues if i.severity == "low") + \
                sum(1 for i in deck_issues if i.severity == "low")

    score = max(0, min(100, 100 - total_high * 10 - total_med * 4 - total_low * 1))

    return {
        "file": str(pptx_path),
        "slide_size": {"width": round(slide_w, 3), "height": round(slide_h, 3)},
        "summary": {
            "slides": len(reports),
            "high": total_high,
            "medium": total_med,
            "low": total_low,
            "score": score,
            # The gate is "score >= 85 and no high finding"; the script owns it
            # so the CLI cannot re-derive a friendlier verdict from the score.
            "verdict": (
                "PASS" if score >= 85 and total_high == 0
                else "WARN" if score >= 70 and total_high == 0
                else "FAIL"
            ),
        },
        "deck_issues": [i.__dict__ for i in deck_issues],
        "slides": [
            {
                "index": r.index,
                "kind": r.kind,
                "title": r.title.text if r.title else "",
                "has_chart": r.has_chart,
                "has_table": r.has_table,
                "has_source": r.has_source,
                "has_notes": r.has_notes,
                "issues": [i.__dict__ for i in r.issues],
            }
            for r in reports
        ],
    }


def to_markdown(result: dict) -> str:
    s = result["summary"]
    lines = [
        "# 设计审计报告",
        "",
        f"- 文件：`{result['file']}`",
        f"- 画布：{result['slide_size']['width']} × {result['slide_size']['height']} in",
        f"- 页数：{s['slides']}",
        f"- 高严重度：{s['high']} / 中：{s['medium']} / 低：{s['low']}",
        f"- 健康分：**{s['score']} / 100**（启发式，不是审美判决）",
        "",
    ]

    if result["deck_issues"]:
        lines.append("## 全 deck 问题")
        lines.append("")
        for issue in result["deck_issues"]:
            lines.append(f"- **[{issue['severity'].upper()}][{issue['code']}]** {issue['message']}")
            lines.append(f"  - 修复：{issue['fix']}")
        lines.append("")

    lines.append("## 逐页")
    lines.append("")
    for slide in result["slides"]:
        status = "READY" if not slide["issues"] else (
            "MAJOR" if any(i["severity"] == "high" for i in slide["issues"]) else "FIX"
        )
        lines.append(f"### Slide {slide['index']:02d} — {slide['title'] or '（无标题）'} · {status}")
        if not slide["issues"]:
            lines.append("")
            lines.append("无自动检查问题。仍需看渲染图确认审美与叙事。")
            lines.append("")
            continue
        for issue in slide["issues"]:
            lines.append(
                f"- **[{issue['severity'].upper()}][{issue['code']}]** {issue['message']}"
            )
            lines.append(f"  - 修复：{issue['fix']}")
        lines.append("")

    lines.extend([
        "## 说明",
        "",
        "- 自动检查覆盖：边距、溢出估算、重叠、纯色对比、字号、标题一致性、版式多样性、来源、备注。",
        "- 不覆盖：叙事质量、品牌调性、图表是否误导、图片是否合适、素材许可。",
        "- 最终必须看渲染图；脚本只是“地雷探测器”。",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx")
    parser.add_argument("--json", dest="json_out")
    parser.add_argument("--md", dest="md_out")
    parser.add_argument("--mode", dest="mode", default=None,
                        help="style mode recorded in the report; contrast thresholds are mode-independent")
    args = parser.parse_args()

    result = audit(Path(args.pptx))
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    if args.md_out:
        Path(args.md_out).write_text(to_markdown(result), encoding="utf-8")

    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

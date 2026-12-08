#!/usr/bin/env python3
"""
Heuristic AI-flavor audit for PPTX decks.

This is deliberately NOT an aesthetic judge. It detects repeatable "defaults"
that make a deck look machine-made: default gradients, cream+terracotta,
three equal columns, ghost numbers, giant arrows, repeated skeletons, etc.

The rule set is an original synthesis of publicly documented anti-AI-slop
design practices. No third-party code or text is copied.

Usage:
  python3 scripts/audit_style.py deck.pptx
  python3 scripts/audit_style.py deck.pptx --json out.json --md out.md
"""

from __future__ import annotations

import argparse
import colorsys
import json
import math
import re
from pathlib import Path

from pptx import Presentation
from pptx.enum.dml import MSO_COLOR_TYPE
from pptx.enum.text import PP_ALIGN

EMU = 914400.0


def font_family(name: str) -> str:
    """Collapse a CJK face onto its Latin family.

    Noto Serif + Noto Serif CJK SC are one type voice, not two. The builder
    switches per line by script, so counting them separately would flag every
    bilingual deck as font sprawl.
    """
    return str(name or "").split(" CJK")[0].strip()


def inches(value) -> float:
    try:
        return float(value) / EMU
    except Exception:
        return 0.0


def rgb_hex(color) -> str | None:
    try:
        if color is not None and color.type == MSO_COLOR_TYPE.RGB:
            return str(color.rgb).upper()
    except Exception:
        pass
    return None


def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return 1.0
    try:
        r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        return 1.0

    def lin(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def hsv(hex_color: str):
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return 0.0, 0.0, 0.0
    try:
        r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        return 0.0, 0.0, 0.0
    return colorsys.rgb_to_hsv(r, g, b)


def effective_bg(slide) -> str:
    for obj in (slide, slide.slide_layout, slide.slide_layout.slide_master):
        try:
            fill = obj.background.fill
            if fill.type == 1:  # MSO_FILL.SOLID
                rgb = rgb_hex(fill.fore_color)
                if rgb:
                    return rgb
        except Exception:
            continue
    return "FFFFFF"


def shape_rect(shape):
    try:
        return (inches(shape.left), inches(shape.top), inches(shape.width), inches(shape.height))
    except Exception:
        return None


def text_blocks(slide):
    blocks = []
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        text = "\n".join(p.text for p in shape.text_frame.paragraphs).strip()
        if not text:
            continue
        rect = shape_rect(shape)
        if not rect:
            continue
        sizes, fonts, colors = [], [], []
        for p in shape.text_frame.paragraphs:
            for r in p.runs:
                if r.font.size:
                    sizes.append(r.font.size.pt)
                if r.font.name:
                    fonts.append(r.font.name)
                c = rgb_hex(r.font.color)
                if c:
                    colors.append(c)
            if p.font.size:
                sizes.append(p.font.size.pt)
            if p.font.name:
                fonts.append(p.font.name)
            c = rgb_hex(p.font.color)
            if c:
                colors.append(c)
        size = max(sizes) if sizes else 18.0
        align = None
        try:
            align = shape.text_frame.paragraphs[0].alignment
        except Exception:
            pass
        blocks.append({
            "text": text,
            "x": rect[0], "y": rect[1], "w": rect[2], "h": rect[3],
            "size": size,
            "font": fonts[0] if fonts else "",
            "color": colors[0] if colors else None,
            "align": align,
        })
    return blocks


def slide_shapes(slide):
    out = []
    for shape in slide.shapes:
        rect = shape_rect(shape)
        if not rect:
            continue
        fill = None
        try:
            if shape.fill.type == 1:
                fill = rgb_hex(shape.fill.fore_color)
        except Exception:
            pass
        line_width = None
        try:
            if shape.line.width:
                line_width = shape.line.width.pt
        except Exception:
            pass
        out.append({
            "shape": shape, "x": rect[0], "y": rect[1], "w": rect[2], "h": rect[3],
            "name": (shape.name or "").lower(), "fill": fill,
            "line_width": line_width,
        })
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx")
    parser.add_argument("--json", default="")
    parser.add_argument("--md", default="")
    parser.add_argument("--mode", default="restrained", choices=["restrained", "expressive"])
    args = parser.parse_args()
    expressive = args.mode == "expressive"

    path = Path(args.pptx).resolve()
    if not path.exists():
        raise SystemExit(f"Not found: {path}")

    prs = Presentation(str(path))
    slides = list(prs.slides)
    slide_w = inches(prs.slide_width)
    slide_h = inches(prs.slide_height)

    deck_text_parts = []
    for sl in slides:
        for b in text_blocks(sl):
            deck_text_parts.append(b["text"])
    deck_text = " ".join(deck_text_parts)
    global_disclaimer = any(k in deck_text for k in ["虚构", "仅用于展示", "示例数据", "示意数据", "演示数据"])

    findings = []

    def add(slide_no, severity, code, message, fix):
        findings.append({
            "slide": slide_no, "severity": severity, "code": code,
            "message": message, "fix": fix,
        })

    all_fonts = set()
    all_saturated = []
    all_bgs = []
    title_signatures = {}
    uppercase_label_slides = set()
    decorative_number_slides = set()

    for idx, slide in enumerate(slides, start=1):
        bg = effective_bg(slide)
        all_bgs.append(bg)
        xml = slide._element.xml
        blocks = text_blocks(slide)
        shapes = slide_shapes(slide)
        bg_lum = luminance(bg)

        # --- explicit default looks -------------------------------------
        if "<a:gradFill" in xml or "<a:gradFill" in slide.slide_layout._element.xml:
            add(idx, "high", "GRADIENT", "检测到渐变填充或渐变文字。",
                "除非品牌规范明确要求，改成实色；渐变最容易把 deck 拉回 2019 年的模板感。")

        # purple-blue gradient (the classic AI landing-page look)
        for stop in re.findall(r'<a:srgbClr val="([0-9A-Fa-f]{6})"', xml):
            h, s, v = hsv(stop.upper())
            if 0.30 < s and 0.20 < v < 0.95 and (230 <= h * 360 <= 295):
                if "<a:gradFill" in xml:
                    add(idx, "critical", "PURPLE_GRADIENT", "检测到紫蓝系渐变。",
                        "这是最明显的 AI 默认色；换成从主题材料提取的实色。")

        # cream + terracotta
        def is_cream(c):
            h = c.lstrip("#")
            try:
                r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
            except Exception:
                return False
            return r >= 235 and g >= 225 and b <= 228 and (r - b) >= 8

        if is_cream(bg):
            for b in blocks:
                if not b["color"]:
                    continue
                h, s, v = hsv(b["color"])
                if 0.35 < s < 0.75 and 0.45 < v < 0.85 and (5 <= h * 360 <= 30):
                    add(idx, "critical", "CREAM_TERRACOTTA",
                        "检测到“奶油底 + 陶土色”组合。",
                        "这是 2024–2026 最常见的 AI 审美默认；改用冷灰、纸白或品牌材料色，并说明颜色来源。")
                    break

        # near-black + acid green
        if bg_lum < 0.06:
            for b in blocks:
                if not b["color"]:
                    continue
                h, s, v = hsv(b["color"])
                if s > 0.55 and v > 0.55 and (70 <= h * 360 <= 105):
                    if expressive:
                        add(idx, "low", "ACID_GREEN",
                            "近黑底 + 荧光绿点缀：表现型模式下属合法方向，但要确认是整体气候，而不是一个孤立的绿。",
                            "若走 Acid 路线，让荧光色承担满版色块/大字/图像处理；只点缀一处会退回“AI 高级感”默认。")
                    else:
                        add(idx, "high", "ACID_GREEN",
                            "检测到近黑底 + 荧光绿强调色。",
                            "这是第二个“高级感”默认；如果品牌没有荧光绿资产，换成材料相关色。")
                    break

        # --- cards / chrome --------------------------------------------
        rounded = [s for s in shapes if "rounded" in s["name"] or "圆角" in s["name"]]
        if len(rounded) >= 3:
            add(idx, "medium", "ROUNDED_CARDS",
                f"检测到 {len(rounded)} 个圆角形状，容易形成卡片墙。",
                "除非卡片承载可点击/可分组信息，否则改成开放版式：标题 + 细线 + 留白。")

        # three equal text columns
        # A real timeline is a sequence, not a card wall: a long horizontal
        # rule at mid-page plus three labels is a legitimate timeline skeleton.
        timeline_rule = any(
            sh["w"] > 6.0 and sh["h"] < 0.08 and 2.0 < sh["y"] < 4.6
            for sh in shapes
        )
        candidates = [
            b for b in blocks
            if b["size"] >= 18 and 2.0 <= b["w"] <= 5.2 and 0.5 <= b["h"] <= 2.2
        ]
        for i in range(len(candidates)):
            for j in range(i + 1, len(candidates)):
                for k in range(j + 1, len(candidates)):
                    trio = [candidates[i], candidates[j], candidates[k]]
                    ys = [t["y"] for t in trio]
                    if max(ys) - min(ys) > 0.25:
                        continue
                    if any(re.search(r"\d{1,2}[:：]\d{2}", t["text"]) for t in trio):
                        continue
                    if timeline_rule:
                        continue
                    xs = sorted(t["x"] for t in trio)
                    gaps = [xs[1] - xs[0], xs[2] - xs[1]]
                    if gaps[0] <= 0.2 or gaps[1] <= 0.2:
                        continue
                    if abs(gaps[0] - gaps[1]) <= 0.35:
                        add(idx, "high", "THREE_EQUAL_COLUMNS",
                            "检测到三栏等宽、同高的文字块。",
                            "三栏等宽是最常见的模板骨架；改成主次结构（1 大 + 2 小）或时间轴。")
                        break
                else:
                    continue
                break
            else:
                continue
            break

        # full-width top bar
        for s in shapes:
            if s["y"] < 0.35 and s["w"] > slide_w * 0.82 and 0.04 < s["h"] < 0.38 and s["fill"]:
                if not expressive:
                    add(idx, "medium", "TOP_BAR", "检测到顶部通栏色条。",
                        "色条如果没有导航/进度功能，就是模板残留；删掉，用版式本身分区。")
                break

        # accent stripe at left edge
        for s in shapes:
            if s["x"] < 0.42 and s["w"] < 0.18 and s["h"] > 1.5 and s["fill"]:
                if not expressive:
                    add(idx, "medium", "ACCENT_STRIPE", "检测到左侧竖向强调条。",
                        "这是“咨询模板”常见装饰；如果它不承担章节编码，删掉。")
                break

        # title underline: a thin wide line near a big title
        title_blocks = [b for b in blocks if b["size"] >= 26 and b["y"] < 2.8]
        for t in title_blocks:
            for s in shapes:
                if s["h"] > 0.08 or s["w"] < 1.0:
                    continue
                # A 2pt+ full-width rule is a structural separator, not a
                # decorative underline. python-pptx reports a line's bounding
                # height as its stroke width, so inspect the actual stroke.
                # A short 2pt underline is still decoration; only the wide
                # structural rule is exempt.
                structural_rule = (
                    (s.get("line_width") or 0) >= 1.8
                    and s["w"] >= slide_w * 0.82
                )
                if structural_rule:
                    continue
                overlaps_x = s["x"] < t["x"] + t["w"] and s["x"] + s["w"] > t["x"]
                if overlaps_x and abs(s["y"] - (t["y"] + t["h"])) < 0.22 and s["w"] > t["w"] * 0.5:
                    add(idx, "low" if expressive else "medium", "TITLE_UNDERLINE", "检测到标题下划线。",
                        "瑞士/编辑风里，粗横规是合法分隔；但线宽要 ≥2pt 且与栏宽对齐，不要 0.75pt 的“装饰下划线”。")
                    break
            else:
                continue
            break

        # --- typography -------------------------------------------------
        for b in blocks:
            all_fonts.add(b["font"])
            if b["color"]:
                h, s, v = hsv(b["color"])
                if s > 0.18 and 0.15 < v < 0.95:
                    all_saturated.append(b["color"])

            # centered body copy
            if b["align"] == PP_ALIGN.CENTER and len(b["text"]) >= 40 and b["size"] < 24:
                add(idx, "medium", "CENTERED_BODY", "检测到居中的长正文。",
                    "长正文左对齐；居中只适合短标题、数字、单句口号。")

            # ghost number
            if re.fullmatch(r"\d{1,2}", b["text"].strip()) and b["size"] >= 64:
                fg = b["color"] or ("FFFFFF" if bg_lum < 0.45 else "000000")
                if contrast(fg, bg) < 3.0:
                    add(idx, "high", "GHOST_NUMBER", "检测到低对比的大号装饰数字。",
                        "如果数字不承担真实序号/数据，删掉；它是“设计感”模板的高频残留。")

            # giant arrow / quote mark
            if ("→" in b["text"] or "➜" in b["text"]) and b["size"] >= 90:
                add(idx, "high", "GIANT_ARROW", "检测到超大箭头符号。",
                    "箭头不解释任何关系；用版式方向、路线或留白代替。")
            if b["text"].strip() in {"“", "”", '"', "“”"} and b["size"] >= 100:
                add(idx, "high", "GIANT_QUOTE", "检测到超大引号符号。",
                    "引号不增加语义；把引语本身做大，删掉装饰引号。")

            # all-caps kicker
            letters = [c for c in b["text"] if c.isalpha() and ord(c) < 128]
            if letters and len(letters) >= 3 and b["text"].upper() == b["text"] and b["size"] <= 14 and b["y"] < 1.2:
                uppercase_label_slides.add(idx)

            # decorative numbering
            if re.fullmatch(r"0?\d{1,2}", b["text"].strip()) and 16 <= b["size"] <= 72:
                decorative_number_slides.add(idx)

            # template phrases / jargon
            jargon = ["谢谢聆听", "感谢聆听", "感谢观看", "赋能", "闭环", "抓手",
                      "颗粒度", "底层逻辑", "顶层设计", "组合拳", "生态位", "心智占领"]
            for phrase in jargon:
                if phrase in b["text"]:
                    add(idx, "medium", "TEMPLATE_PHRASE", f"检测到模板化措辞：“{phrase}”。",
                        "换成具体动作、对象和结果；删掉不能在现实中指认的词。")

            if "替换为" in b["text"] or "图片占位" in b["text"]:
                add(idx, "low", "PLACEHOLDER", "检测到图片/素材占位文案。",
                    "交付前替换为已授权素材；不要用来源不明的网络图片。")

        # gradient text specifically
        if re.search(r"<a:rPr[^>]*>.*?<a:gradFill", xml):
            add(idx, "high", "GRADIENT_TEXT", "检测到渐变文字。",
                "渐变文字会显著降低可读性；用实色 + 字重解决层级。")

        # fake percentages without a source
        has_source = global_disclaimer or any(k in " ".join(b["text"] for b in blocks) for k in ["来源", "数据来源", "示意", "目标", "预估", "口径"])
        for b in blocks:
            if "%" in b["text"] and not has_source and len(b["text"]) < 80:
                add(idx, "high", "FAKE_DATA", "检测到百分比数字，但页面上没有来源/口径/示意说明。",
                    "补来源和口径，或改成定性表述；不要用假数据撑视觉。")
                break

        # repeated skeleton
        if title_blocks:
            t = max(title_blocks, key=lambda x: x["size"])
            sig = (round(t["x"] * 2) / 2, round(t["y"] * 2) / 2, round(t["w"] * 2) / 2)
            title_signatures.setdefault(sig, []).append(idx)

        # text density
        total_chars = sum(len(b["text"]) for b in blocks)
        if total_chars > 260:
            add(idx, "low", "TEXT_DENSITY", f"本页约 {total_chars} 字，信息密度偏高。",
                "一页只保留一个主张和一组证据；其余放备注或附录。")

        # shadow
        if "outerShdw" in xml:
            add(idx, "low", "SHADOW", "检测到阴影效果。",
                "除非模拟真实材质，平面 deck 不需要投影；用色块和层级代替。")

    # --- deck-level checks ---------------------------------------------
    n = max(len(slides), 1)

    if len(uppercase_label_slides) >= 3:
        add(0, "high", "CAPS_KICKER",
            f"{len(uppercase_label_slides)} 页使用全大写小标签（如 THE PROBLEM / STRATEGY）。",
            "全大写小标签是 AI 生成 deck 的高频 tell；改成有意义的中文分区，或只在封面保留项目代号。")

    if len(decorative_number_slides) >= 3:
        add(0, "medium", "DECORATIVE_NUMBERS",
            f"{len(decorative_number_slides)} 页出现独立两位数编号。",
            "只有真实顺序/步骤才用编号；否则删掉 01/02/03，改用标题和留白。")

    # repeated skeleton
    if title_signatures:
        sig, pages = max(title_signatures.items(), key=lambda kv: len(kv[1]))
        if len(pages) >= max(3, math.ceil(n * 0.5)):
            add(0, "high", "REPEATED_SKELETON",
                f"{len(pages)}/{n} 页使用同一标题骨架（x={sig[0]}in, y={sig[1]}in, w={sig[2]}in）。",
                "至少准备 4 种不同构图：大标题、左右分栏、全幅海报、时间轴/表格；不要每页只换文字。")

    fonts = {font_family(f) for f in all_fonts if f}
    if len(fonts) > 3:
        add(0, "medium", "FONT_SPRAWL",
            f"检测到 {len(fonts)} 个字体族：{', '.join(sorted(fonts))}。",
            "一个 deck 最多 2 个字体族（标题 + 正文）；等宽只用于数据。")

    hues = set()
    for c in all_saturated:
        h, s, v = hsv(c)
        hues.add(round(h * 360 / 30) * 30)
    if len(hues) > (8 if expressive else 5):
        add(0, "medium", "PALETTE_SPRAWL",
            f"检测到 {len(hues)} 个饱和色相族。",
            "克制模式：1 主 + 1 辅，其余中性。表现型模式：可到 6–8 个色相，但必须有主色占 60–90%，且每色有语义。")

    # scoring
    weights = {"critical": 18, "high": 10, "medium": 5, "low": 2}
    score = min(100, sum(weights.get(f["severity"], 3) for f in findings))
    critical = sum(1 for f in findings if f["severity"] == "critical")
    if score <= 12:
        label = "低：没有明显 AI 默认值"
    elif score <= 30:
        label = "中低：有少量模板惯性"
    elif score <= 55:
        label = "中高：AI 味明显，建议重做版式节奏"
    else:
        label = "高：高度模板化，优先改结构和视觉方向"
    # Machine verdict for the CLI; `label` stays human-readable for the report.
    verdict = "PASS" if score <= 30 and critical == 0 else ("WARN" if score <= 55 else "FAIL")

    summary = {
        "file": str(path),
        "slides": len(slides),
        "mode": args.mode,
        "ai_flavor_score": score,
        "verdict": verdict,
        "label": label,
        "findings": len(findings),
        "by_severity": {
            k: sum(1 for f in findings if f["severity"] == k)
            for k in ["critical", "high", "medium", "low"]
        },
        "details": findings,
    }

    if args.json:
        Path(args.json).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# AI 味审计报告",
        "",
        f"- 文件：`{path.name}`",
        f"- 页数：{len(slides)}",
        f"- **AI 味指数：{score} / 100**（越低越好）",
        f"- 判定：{label}（{verdict}）",
        f"- 发现：{len(findings)} 条（critical {summary['by_severity']['critical']} / high {summary['by_severity']['high']} / medium {summary['by_severity']['medium']} / low {summary['by_severity']['low']}）",
        "",
        "## 优先修",
        "",
    ]
    priority = [f for f in findings if f["severity"] in ("critical", "high")]
    if priority:
        for f in priority[:8]:
            where = f"Slide {f['slide']:02d}" if f["slide"] else "全 deck"
            lines.append(f"- **[{f['severity'].upper()}] {where} · {f['code']}**：{f['message']}")
            lines.append(f"  - 修复：{f['fix']}")
    else:
        lines.append("- 没有 critical/high 级问题。仍需人工看渲染图，确认叙事和品牌调性。")

    lines += ["", "## 逐页", ""]
    for idx in range(1, len(slides) + 1):
        page_findings = [f for f in findings if f["slide"] == idx]
        if not page_findings:
            lines.append(f"### Slide {idx:02d} — 未检出明显 AI 默认值")
            lines.append("")
            continue
        lines.append(f"### Slide {idx:02d}")
        for f in page_findings:
            lines.append(f"- **[{f['severity'].upper()}] {f['code']}**：{f['message']}")
            lines.append(f"  - 修复：{f['fix']}")
        lines.append("")

    lines += [
        "## 方法说明",
        "",
        "- 检测的是“可重复的默认值”，不是美丑。低分不代表好看，只代表没有踩到常见 AI 模板地雷。",
        "- 规则来源：公开的 anti-AI-slop 设计实践 + 广告/创意工作室 deck 的版式分析；只提炼方法，不复制代码或文本。",
        "- 不覆盖：叙事质量、品牌真实性、图片内容、字体授权、素材版权、数据是否真实。",
        "- 最终以渲染图和人工评审为准；建议同时运行 `audit.py` 检查几何/对比/字号。",
        "",
    ]

    if args.md:
        Path(args.md).write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps({k: summary[k] for k in ["slides", "ai_flavor_score", "verdict", "label", "findings", "by_severity"]}, ensure_ascii=False, indent=2))
    if args.md:
        print(f"Wrote {args.md}")
    if args.json:
        print(f"Wrote {args.json}")


if __name__ == "__main__":
    main()

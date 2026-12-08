#!/usr/bin/env python3
"""
Preflight audit for image-led decks.

This script reads the deck spec (not the PPTX) so it can check the things a
geometry audit cannot see:

  - whether the image brief exists and is specific
  - whether the rights/source type is declared
  - resolution, aspect ratio, file size
  - text-over-image contrast after the declared scrim
  - whether the same photo is reused as if it were new evidence

It is intentionally a preflight gate: run it before build_deck.js, fix the
brief or the crop, then build.

Usage:
  python3 scripts/audit_image.py examples/image-led.example.json \
    --json demo/image-led-image-audit.json \
    --md demo/image-led-image-audit.md --strict
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path

from PIL import Image, ImageStat

W = 13.333
H = 7.5
M = 0.7

SOURCE_TYPES = {
    "client-owned", "commissioned", "licensed", "public-domain",
    "ai-concept", "editorial", "procedural", "placeholder",
}
GENERIC_PURPOSES = {
    "装饰", "氛围", "好看", "高级感", "填充", "配图", "背景",
    "decorate", "atmosphere", "look nice", "filler",
}


def inch_box(x, y, w, h, image_w, image_h):
    """Convert inches on a 13.333×7.5 canvas to pixel crop."""
    left = max(0, min(image_w, int(round(x / W * image_w))))
    top = max(0, min(image_h, int(round(y / H * image_h))))
    right = max(left + 1, min(image_w, int(round((x + w) / W * image_w))))
    bottom = max(top + 1, min(image_h, int(round((y + h) / H * image_h))))
    return left, top, right, bottom


def srgb_to_linear(v: float) -> float:
    v = max(0.0, min(1.0, v / 255.0))
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def rel_luminance(rgb) -> float:
    r, g, b = (srgb_to_linear(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def hex_rgb(value: str):
    value = str(value or "#000000").lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def contrast(a: float, b: float) -> float:
    lo, hi = sorted((a, b))
    return (hi + 0.05) / (lo + 0.05)


def region_stats(image: Image.Image, box):
    crop = image.crop(box).convert("RGB")
    stat = ImageStat.Stat(crop)
    mean_rgb = tuple(stat.mean)
    lum = rel_luminance(mean_rgb)
    gray = crop.convert("L")
    gstat = ImageStat.Stat(gray)
    std = (gstat.stddev[0] / 255.0) if gstat.stddev else 0.0
    return lum, std, mean_rgb


def text_regions(slide):
    """Return [(label, x, y, w, h, min_contrast)] for text over the image."""
    if slide.get("type") == "cover" and slide.get("variant") == "image":
        if slide.get("layout") == "split":
            return []
        if slide.get("textPosition") == "bottom":
            return [
                ("kicker", M + 0.2, 3.52, 8.3, 0.3, 4.5),
                ("title", M + 0.2, 3.92, 8.3, 1.82, 3.0),
                ("subtitle", M + 0.2, 5.78, 6.3, 0.7, 4.5),
                ("note", M + 0.2, 6.55, 6.0, 0.3, 4.5),
            ]
        return [
            ("kicker", M + 0.2, 1.18, 8.3, 0.3, 4.5),
            ("title", M + 0.2, 1.6, 8.3, 2.4, 3.0),
            ("subtitle", M + 0.2, 4.3, 6.4, 0.7, 4.5),
            ("note", M + 0.2, 6.55, 6.0, 0.3, 4.5),
        ]
    if slide.get("type") == "image" and slide.get("variant") == "full":
        return [
            ("title", M + 0.2, 0.6, 10.4, 1.35, 3.0),
            ("caption", M + 0.2, H - 0.82, 10.6, 0.24, 4.5),
        ]
    return []


def resolve_asset(value: str, spec_path: Path, root: Path | None):
    if not value:
        return None
    p = Path(value)
    if p.is_absolute():
        return p
    # Match build_deck.js: spec-relative first, then the installed skill root,
    # then the caller's cwd. A deck that builds must not fail image audit only
    # because the spec lives outside the skill directory.
    skill_root = Path(__file__).resolve().parent.parent
    candidates = [spec_path.parent / p, skill_root / p, Path.cwd() / p]
    if root:
        candidates.insert(1, root / p)
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def add_finding(findings, page, code, severity, message, fix):
    findings.append({
        "page": page,
        "code": code,
        "severity": severity,
        "message": message,
        "fix": fix,
    })


def check_brief(slide, page, findings, required=True):
    brief = slide.get("imageBrief")
    if not brief:
        add_finding(
            findings, page, "IMAGE_BRIEF_MISSING", "high",
            "图片页没有 imageBrief：不知道这张图证明什么、从哪来、能不能商用。",
            "补 subject / purpose / sourceType / license / credit / alt；先写 brief 再找图。",
        )
        return
    for field in ("subject", "purpose", "sourceType", "alt"):
        if not brief.get(field):
            add_finding(
                findings, page, "IMAGE_BRIEF_FIELD", "high",
                f"imageBrief.{field} 为空。",
                "补全 brief；alt 至少描述主体、场景和动作。",
            )
    purpose = str(brief.get("purpose") or "").strip()
    if len(purpose) < 6 or purpose.lower() in GENERIC_PURPOSES:
        add_finding(
            findings, page, "IMAGE_PURPOSE_WEAK", "high",
            f"图片用途过于笼统：“{purpose or '（空）'}”。",
            "写成“证明/对比/展示什么”，不要写“装饰/氛围/高级感”。",
        )
    source_type = brief.get("sourceType")
    if source_type not in SOURCE_TYPES:
        add_finding(
            findings, page, "IMAGE_SOURCE_UNKNOWN", "high",
            f"sourceType 不在允许列表：{source_type!r}。",
            f"改为：{', '.join(sorted(SOURCE_TYPES))}。",
        )
        return
    if source_type == "placeholder":
        add_finding(
            findings, page, "IMAGE_PLACEHOLDER", "high",
            "交付 deck 仍使用 placeholder 图片。",
            "换成客户素材、签约拍摄或明确标注的概念图；不要把占位图交给客户。",
        )
    if source_type in {"licensed", "public-domain", "commissioned", "editorial", "procedural"} and not brief.get("license"):
        add_finding(
            findings, page, "IMAGE_LICENSE_MISSING", "high",
            f"sourceType={source_type} 但没有 license/合同说明。",
            "写清图库授权类型、合同编号或公共领域来源；不要只写“网图”。",
        )
    if source_type in {"licensed", "public-domain", "editorial"} and not brief.get("credit"):
        add_finding(
            findings, page, "IMAGE_CREDIT_MISSING", "high",
            f"sourceType={source_type} 但没有 credit。",
            "按许可证要求填写作者/机构/来源链接。",
        )
    if source_type == "public-domain" and not brief.get("sourceUrl"):
        add_finding(
            findings, page, "IMAGE_SOURCE_URL_MISSING", "medium",
            "公共领域图片没有 sourceUrl；无法复核授权。",
            "补博物馆/档案馆/NASA 等原始页面 URL，逐张核对。",
        )
    if source_type == "ai-concept":
        disclosure = str(brief.get("disclosure") or "")
        if not disclosure:
            add_finding(
                findings, page, "IMAGE_AI_DISCLOSURE_MISSING", "high",
                "AI 概念图没有 disclosure。",
                "在 brief 和画面/备注中写明“AI 生成概念图，不是真实拍摄”。",
            )
        if brief.get("notEvidence") is not True:
            add_finding(
                findings, page, "IMAGE_AI_AS_EVIDENCE", "high",
                "AI 概念图没有声明 notEvidence=true。",
                "AI 图只能做概念/氛围，不能当作真实活动、门店、人物或结果证据。",
            )
    alt = str(brief.get("alt") or "")
    if len(alt) < 8:
        add_finding(
            findings, page, "IMAGE_ALT_WEAK", "medium",
            "alt 太短，无法说明画面。",
            "写主体 + 场景 + 动作，例如“夜雨后湿街道，两名跑者经过路灯”。",
        )


def audit_image_file(path: Path, page, slide, findings):
    if not path or not path.exists():
        add_finding(
            findings, page, "IMAGE_FILE_MISSING", "high",
            f"图片不存在：{path}",
            "检查路径；相对路径按 spec 所在目录或 skill 根目录解析。",
        )
        return None
    try:
        image = Image.open(path)
        image.load()
    except Exception as exc:
        add_finding(
            findings, page, "IMAGE_UNREADABLE", "high",
            f"图片无法读取：{path}（{exc}）",
            "换成标准 JPEG/PNG；不要用损坏或特殊编码文件。",
        )
        return None

    width, height = image.size
    aspect = width / height if height else 0
    file_mb = path.stat().st_size / (1024 * 1024)
    coverage = 1.0 if slide.get("type") == "image" and slide.get("variant") == "full" else 0.52

    if width < 1600 or height < 900:
        severity = "high" if coverage >= 0.45 else "medium"
        add_finding(
            findings, page, "IMAGE_RESOLUTION_LOW", severity,
            f"图片仅 {width}×{height}px；全幅/半幅使用会发虚。",
            "至少 1600×900；全幅建议 2400px 宽以上。",
        )
    if abs(aspect - 16 / 9) > 0.18:
        add_finding(
            findings, page, "IMAGE_ASPECT_OFF", "medium",
            f"图片比例 {aspect:.2f}:1，与 16:9 相差较大；cover 裁切可能切掉主体。",
            "先确认 focal point；必要时换构图或让设计师重新裁切。",
        )
    if file_mb > 8:
        add_finding(
            findings, page, "IMAGE_FILE_HEAVY", "medium" if file_mb < 20 else "high",
            f"图片 {file_mb:.1f} MB，PPTX 会变重。",
            "导出 2400px 长边、JPEG q82–88；保留原始文件另存。",
        )
    if image.mode not in ("RGB", "L"):
        add_finding(
            findings, page, "IMAGE_COLOR_MODE", "low",
            f"图片模式为 {image.mode}；部分 PowerPoint 版本可能偏色。",
            "交付前转成 sRGB JPEG/PNG。",
        )
    return image


def audit_contrast(image: Image.Image, slide, page, findings):
    regions = text_regions(slide)
    if not regions:
        return []
    scrim = slide.get("scrim")
    if scrim is None:
        scrim = 0.55 if slide.get("type") == "image" else 0.5
    scrim = max(0.0, min(0.92, float(scrim)))
    scrim_rgb = hex_rgb(slide.get("scrimColor") or "#0C1116")
    scrim_lum = rel_luminance(scrim_rgb)
    text_rgb = hex_rgb(slide.get("textColor") or "#F2F5F7")
    text_lum = rel_luminance(text_rgb)
    results = []
    for label, x, y, w, h, threshold in regions:
        box = inch_box(x, y, w, h, image.width, image.height)
        img_lum, std, mean_rgb = region_stats(image, box)
        final_lum = img_lum * (1 - scrim) + scrim_lum * scrim
        ratio = contrast(final_lum, text_lum)
        results.append({
            "label": label,
            "box_in": [x, y, w, h],
            "image_luminance": round(img_lum, 4),
            "final_luminance": round(final_lum, 4),
            "contrast": round(ratio, 2),
            "std": round(std, 3),
            "threshold": threshold,
        })
        if ratio < threshold:
            add_finding(
                findings, page, "IMAGE_TEXT_CONTRAST", "high",
                f"{label} 区域对比度仅 {ratio:.1f}:1（目标 ≥{threshold}:1），scrim={scrim:.2f}。",
                "加局部 scrim、换文字区、换图，或把文字移到纯色面板；不要只靠阴影。",
            )
        elif std > 0.18:
            add_finding(
                findings, page, "IMAGE_TEXT_BUSY", "medium",
                f"{label} 区域亮度波动 {std:.2f}，文字压在复杂纹理上。",
                "加局部半透明底或把文字移到负空间；对比度刚过不代表可读。",
            )
    return results


def audit(spec_path: Path, root: Path | None):
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    slides = spec.get("slides") or []
    findings = []
    records = []
    seen = {}

    for index, slide in enumerate(slides, start=1):
        kind = slide.get("type")
        variant = slide.get("variant")
        is_cover_image = kind == "cover" and variant == "image"
        is_full_image = kind == "image" and variant == "full"
        is_content_image = kind == "image" and variant not in ("full", "diptych")
        is_diptych = kind == "image" and variant == "diptych"
        if not (is_cover_image or is_full_image or is_content_image or is_diptych):
            continue

        if is_cover_image or is_full_image or is_content_image:
            check_brief(slide, index, findings)
            image_path = resolve_asset(slide.get("image"), spec_path, root)
            image = audit_image_file(image_path, index, slide, findings)
            if image:
                seen.setdefault(str(image_path), []).append(index)
                is_split = is_cover_image and slide.get("layout") == "split"
                if is_content_image:
                    kind_label = "image-content"
                else:
                    kind_label = "cover-split" if is_split else ("cover" if is_cover_image else "image-full")
                records.append({
                    "page": index,
                    "kind": kind_label,
                    "path": str(image_path),
                    "width": image.width,
                    "height": image.height,
                    "aspect": round(image.width / image.height, 3),
                    "scrim": None if (is_split or is_content_image) else slide.get("scrim", 0.55 if is_full_image else 0.5),
                    "contrast": [] if (is_split or is_content_image) else audit_contrast(image, slide, index, findings),
                })
        elif is_diptych:
            check_brief(slide, index, findings)
            images = slide.get("images") or []
            if len(images) != 2:
                add_finding(
                    findings, index, "IMAGE_DIPTYCH_COUNT", "high",
                    f"diptych 需要 2 张图，当前 {len(images)} 张。",
                    "两张图必须承担不同证据；不要用同一张图换裁切。",
                )
            for j, value in enumerate(images[:2]):
                path = resolve_asset(value, spec_path, root)
                image = audit_image_file(path, index, slide, findings)
                if image:
                    seen.setdefault(str(path), []).append(index)
                    records.append({
                        "page": index,
                        "kind": f"diptych-{j + 1}",
                        "path": str(path),
                        "width": image.width,
                        "height": image.height,
                        "aspect": round(image.width / image.height, 3),
                        "scrim": None,
                        "contrast": [],
                    })

    for path, pages in seen.items():
        if len(pages) >= 3:
            add_finding(
                findings, pages[0], "IMAGE_REUSED", "high",
                f"同一张图在 {len(pages)} 页重复使用（第 {', '.join(map(str, pages))} 页）。",
                "每张图只承担一个证据；重复会让 deck 看起来像图库拼贴。",
            )
        elif len(pages) == 2:
            add_finding(
                findings, pages[0], "IMAGE_REUSED", "medium",
                f"同一张图在 2 页重复使用（第 {', '.join(map(str, pages))} 页）。",
                "如果两页要说不同的事，换一张不同尺度/不同主体的图。",
            )

    by_severity = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for finding in findings:
        by_severity[finding["severity"]] += 1
    score = 100 - 15 * by_severity["high"] - 6 * by_severity["medium"] - 2 * by_severity["low"]
    score = max(0, min(100, score))
    verdict = "PASS" if by_severity["high"] == 0 and score >= 85 else "FIX"
    return {
        "file": str(spec_path),
        "summary": {
            "images": len(records),
            "score": score,
            "verdict": verdict,
            "by_severity": by_severity,
            "findings": len(findings),
        },
        "images": records,
        "findings": findings,
    }


def to_markdown(result):
    s = result["summary"]
    lines = [
        "# 图片素材审计报告",
        "",
        f"- 文件：`{result['file']}`",
        f"- 图片：{s['images']} 张",
        f"- **图片健康分：{s['score']} / 100**（预检，不是审美判决）",
        f"- 判定：{s['verdict']}",
        f"- 发现：{s['findings']} 条（critical {s['by_severity']['critical']} / high {s['by_severity']['high']} / medium {s['by_severity']['medium']} / low {s['by_severity']['low']}）",
        "",
        "## 覆盖内容",
        "",
        "- imageBrief：主体、用途、来源类型、授权、credit、alt。",
        "- 图片文件：分辨率、比例、体积、颜色模式。",
        "- 文字压图：按声明 scrim 计算对比度，并检查局部亮度波动。",
        "- 复用：同一张图是否被当成不同证据重复使用。",
        "",
        "## 发现",
        "",
    ]
    if result["findings"]:
        for f in result["findings"]:
            where = f"Slide {f['page']:02d}" if f["page"] else "全 deck"
            lines += [
                f"- **[{f['severity'].upper()}] {where} · {f['code']}**：{f['message']}",
                f"  - 修复：{f['fix']}",
            ]
    else:
        lines.append("- 未检出图片层问题。仍需人工确认图片内容是否真实、是否适合客户。")
    lines += ["", "## 图片清单", ""]
    for image in result["images"]:
        lines.append(
            f"- Slide {image['page']:02d} · {image['kind']} · {image['width']}×{image['height']}px "
            f"· {image['aspect']}:1 · `{image['path']}`"
        )
        for c in image.get("contrast") or []:
            lines.append(
                f"  - {c['label']}: {c['contrast']}:1（目标 {c['threshold']}:1，标准差 {c['std']}）"
            )
    lines += [
        "",
        "## 说明",
        "",
        "- 这个脚本只看 spec 和图片文件，不替代 PowerPoint 实机预览。",
        "- 概念图只能做概念/氛围，不能当真实人物、门店、活动或结果证据；客户素材仍需合同/授权。",
        "- 对比度按平均亮度估算；文字压在明暗交界处时，必须再看渲染图。",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("spec")
    parser.add_argument("--root", help="项目根目录，用于解析相对图片路径")
    parser.add_argument("--json", dest="json_out")
    parser.add_argument("--md", dest="md_out")
    parser.add_argument("--strict", action="store_true", help="高分也不放过：有 high 或分数 <85 时退出 1")
    args = parser.parse_args()

    spec_path = Path(args.spec)
    result = audit(spec_path, Path(args.root) if args.root else None)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.md_out:
        Path(args.md_out).write_text(to_markdown(result), encoding="utf-8")

    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    if args.md_out:
        print(f"Wrote {args.md_out}")
    if result["summary"]["by_severity"]["high"] or (args.strict and result["summary"]["score"] < 85):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Audit a motion storyboard before it reaches PowerPoint.

The goal is not "more animation". It is to catch the four ways motion ruins a
deck: too much, too fast, too decorative, and too fragile to play.

This audits the `motion` block in the deck spec. It does not write entrance
animations. v1.3 deliberately keeps native transition writing optional
(scripts/add_transitions.py) because the upstream Python entrance-animation
API is still experimental; see references/motion-design.md.

Usage:
  python3 scripts/audit_motion.py examples/image-led.example.json \
    --json demo/image-led-motion-audit.json \
    --md demo/image-led-motion-audit.md --strict
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ALLOWED_TRANSITIONS = {"fade", "cut", "wipe", "push", "cover", "morph", "none"}
ALLOWED_EFFECTS = {"fade", "appear", "wipe", "none"}
BANNED_EFFECTS = {"spin", "bounce", "flip", "fly", "wheel", "random", "zoom", "grow"}


def add(findings, page, code, severity, message, fix):
    findings.append({
        "page": page,
        "code": code,
        "severity": severity,
        "message": message,
        "fix": fix,
    })


def audit(spec_path: Path):
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    slides = spec.get("slides") or []
    total = len(slides)
    types = {i + 1: (s.get("type") or "") for i, s in enumerate(slides)}
    motion = spec.get("motion")
    findings = []

    if not isinstance(motion, dict):
        # A deck without motion is a valid choice. Do not fail it; make the
        # absence explicit so it can be reviewed, not treated as an error.
        return result(spec_path, total, 0, findings, [], mode="static")

    principle = str(motion.get("principle") or "").strip()
    if len(principle) < 12:
        add(findings, None, "MOTION_PRINCIPLE_WEAK", "high",
            "motion.principle 缺失或太短；动效没有判断标准。",
            "写成一句可执行的原则：只在解释顺序、变化、焦点时动；封面不表演。")

    default = motion.get("transition") or {}
    if not isinstance(default, dict):
        add(findings, None, "MOTION_TRANSITION_SHAPE", "high",
            "motion.transition 必须是对象。",
            '例：{"type":"fade","duration":600}。')
        default = {}
    default_type = default.get("type", "fade")
    default_duration = default.get("duration", 600)
    if default_type not in ALLOWED_TRANSITIONS:
        add(findings, None, "MOTION_TRANSITION_UNKNOWN", "high",
            f"默认转场 {default_type!r} 不在允许列表。",
            f"改为：{', '.join(sorted(ALLOWED_TRANSITIONS))}；优先 fade/cut。")
    if not isinstance(default_duration, (int, float)) or not 300 <= default_duration <= 800:
        add(findings, None, "MOTION_TRANSITION_DURATION", "medium",
            f"默认转场 {default_duration}ms；建议 300–800ms。",
            "统一到 500–700ms；转场不是内容，不要慢到让观众等。")

    entries = motion.get("slides") or []
    if not isinstance(entries, list) or not entries:
        add(findings, None, "MOTION_SLIDES_EMPTY", "high",
            "motion.slides 为空；没有 storyboard。",
            "至少写一页 build 或明确写“本 deck 无 build，只用 fade”。")
        return result(spec_path, total, 0, findings, [])

    seen_pages = set()
    build_pages = 0
    transition_types = set()
    normalized = []

    for raw in entries:
        if not isinstance(raw, dict):
            add(findings, None, "MOTION_ENTRY_SHAPE", "high",
                "motion.slides 里有非对象条目。",
                "每条至少包含 page；可选 transition / builds / hold。")
            continue
        page = raw.get("page")
        if not isinstance(page, int) or not 1 <= page <= total:
            add(findings, None, "MOTION_PAGE_RANGE", "high",
                f"motion 页码 {page!r} 不在 1–{total}。",
                "页码必须与 slides 顺序一致（从 1 开始）。")
            continue
        if page in seen_pages:
            add(findings, page, "MOTION_PAGE_DUPLICATE", "high",
                f"第 {page} 页在 motion 里出现两次。",
                "合并成一条；不要用重复条目叠加动效。")
            continue
        seen_pages.add(page)

        transition = raw.get("transition", default_type)
        duration = raw.get("duration", default_duration)
        if transition not in ALLOWED_TRANSITIONS:
            add(findings, page, "MOTION_TRANSITION_UNKNOWN", "high",
                f"第 {page} 页转场 {transition!r} 不在允许列表。",
                "优先 fade/cut；Morph 只在对象身份明确时用。")
        else:
            transition_types.add(transition)
        if not isinstance(duration, (int, float)) or not 300 <= duration <= 800:
            add(findings, page, "MOTION_TRANSITION_DURATION", "medium",
                f"第 {page} 页转场 {duration}ms；建议 300–800ms。",
                "统一到 500–700ms；不要在每页换速度。")

        builds = raw.get("builds") or []
        if not isinstance(builds, list):
            add(findings, page, "MOTION_BUILDS_SHAPE", "high",
                f"第 {page} 页 builds 不是数组。",
                "builds 里每条写 order/element/effect/duration/delay。")
            builds = []
        if builds:
            build_pages += 1
        if len(builds) > 4:
            add(findings, page, "MOTION_TOO_MANY_BUILDS", "high",
                f"第 {page} 页有 {len(builds)} 个 build；一次只让一个东西动。",
                "每页最多 4 个 build；超过就拆页，或把不解释关系的动效删掉。")
        if types.get(page) in {"chart", "table", "metrics"} and len(builds) > 2:
            add(findings, page, "MOTION_DATA_DENSE", "medium",
                f"数据页第 {page} 页有 {len(builds)} 个 build。",
                "数据页最多 2 个 build：先整体，再一个重点；不要逐条数字飞入。")
        if types.get(page) == "cover" and len(builds) > 2:
            add(findings, page, "MOTION_COVER_BUSY", "medium",
                "封面 build 超过 2 个；封面不是特效展示。",
                "封面通常 0–2 个 build，或不 build；让画面先成立。")

        orders = []
        total_ms = 0
        for j, build in enumerate(builds):
            if not isinstance(build, dict):
                add(findings, page, "MOTION_BUILD_SHAPE", "high",
                    f"第 {page} 页 build[{j}] 不是对象。",
                    "每条写 order/element/effect/duration/delay。")
                continue
            order = build.get("order", j + 1)
            orders.append(order)
            element = str(build.get("element") or "").strip()
            if not element:
                add(findings, page, "MOTION_ELEMENT_MISSING", "high",
                    f"第 {page} 页 build[{j}] 没有 element。",
                    "写清动的对象：标题、图片、主数字、右侧注释；不要写“内容”。")
            effect = build.get("effect", "fade")
            if effect in BANNED_EFFECTS:
                add(findings, page, "MOTION_BANNED_EFFECT", "high",
                    f"第 {page} 页用了 {effect}；这是装饰性动效。",
                    "改成 fade/appear/wipe；解释关系再用 motion path。")
            elif effect not in ALLOWED_EFFECTS:
                add(findings, page, "MOTION_EFFECT_UNKNOWN", "high",
                    f"第 {page} 页效果 {effect!r} 不在允许列表。",
                    f"改为：{', '.join(sorted(ALLOWED_EFFECTS))}。")
            bduration = build.get("duration", 350)
            delay = build.get("delay", 0)
            if not isinstance(bduration, (int, float)) or not 200 <= bduration <= 800:
                add(findings, page, "MOTION_BUILD_DURATION", "medium",
                    f"第 {page} 页 build[{j}] 时长 {bduration}ms；建议 200–800ms。",
                    "build 0.3–0.5s；大图 0.4–0.6s；不要超过 0.8s。")
            if not isinstance(delay, (int, float)) or not 0 <= delay <= 500:
                add(findings, page, "MOTION_DELAY", "medium",
                    f"第 {page} 页 build[{j}] delay={delay}ms；建议 0–500ms。",
                    "同一组 stagger 0.2–0.3s；不要用长延迟制造“电影感”。")
            if isinstance(bduration, (int, float)) and isinstance(delay, (int, float)):
                total_ms += bduration + delay

        if orders and sorted(orders) != list(range(1, len(builds) + 1)):
            add(findings, page, "MOTION_ORDER", "high",
                f"第 {page} 页 build order 不是 1..{len(builds)}。",
                "按阅读顺序编号；不要跳号或重复。")
        if total_ms > 3500:
            add(findings, page, "MOTION_TOTAL_TIME", "high",
                f"第 {page} 页 build 总时长 {total_ms}ms；观众会等。",
                "压到 3.5s 以内；删掉不解释关系的 build。")

        hold = raw.get("hold")
        if builds:
            if not isinstance(hold, (int, float)) or hold < 1000:
                add(findings, page, "MOTION_HOLD_MISSING", "medium",
                    f"第 {page} 页有 build，但没有 ≥1000ms 的 hold。",
                    "大 reveal 后留 1.5–2.5s 静止；让观众读完再翻页。")
            elif hold > 4000:
                add(findings, page, "MOTION_HOLD_LONG", "low",
                    f"第 {page} 页 hold {hold}ms；可能拖节奏。",
                    "除非是自播放视频，否则 1.5–2.5s 足够。")

        if transition == "morph":
            morph_objects = raw.get("morphObjects") or raw.get("morph")
            note = str(raw.get("note") or "")
            if not morph_objects and "Morph" not in note and "morph" not in note.lower():
                add(findings, page, "MOTION_MORPH_UNDOCUMENTED", "medium",
                    f"第 {page} 页声明 Morph，但没有写清哪些对象配对。",
                    "列出 morphObjects；Morph 靠对象身份，不靠“同位置”。")
        normalized.append({
            "page": page,
            "transition": transition,
            "duration": duration,
            "builds": len(builds),
            "totalBuildMs": total_ms,
            "hold": hold,
        })

    if total and build_pages / total > 0.7:
        add(findings, None, "MOTION_EVERY_PAGE", "high",
            f"{build_pages}/{total} 页有 build；每页都在动。",
            "至少留 30% 页面静止；动效是箭头，不是背景音乐。")
    if len(transition_types) > 3:
        add(findings, None, "MOTION_TRANSITION_VARIETY", "medium",
            f"使用了 {len(transition_types)} 种转场；deck 会显得碎。",
            "一个 deck 1–2 种转场；其余统一 fade/cut。")
    if "morph" in transition_types:
        add(findings, None, "MOTION_MORPH_PREVIEW", "medium",
            "包含 Morph；LibreOffice 预览不等于 PowerPoint 播放。",
            "在目标 PowerPoint 版本实机播放；确认对象身份、文字重排和轻微 glitch。")

    return result(spec_path, total, build_pages, findings, normalized)


def result(spec_path, total, build_pages, findings, slides, mode="storyboard"):
    by = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for f in findings:
        by[f["severity"]] += 1
    score = 100 - 15 * by["high"] - 6 * by["medium"] - 2 * by["low"]
    score = max(0, min(100, score))
    return {
        "file": str(spec_path),
        "summary": {
            "slides": total,
            "build_pages": build_pages,
            "mode": mode,
            "score": score,
            "verdict": "PASS" if by["high"] == 0 and score >= 85 else "FIX",
            "findings": len(findings),
            "by_severity": by,
        },
        "slides": slides,
        "findings": findings,
    }


def to_markdown(result):
    s = result["summary"]
    lines = [
        "# 动效审计报告",
        "",
        f"- 文件：`{result['file']}`",
        f"- 模式：{s.get('mode', 'storyboard')}",
        f"- 页数：{s['slides']}；有 build 的页：{s['build_pages']}",
        f"- **动效健康分：{s['score']} / 100**（storyboard 启发式）",
        f"- 判定：{s['verdict']}",
        f"- 发现：{s['findings']} 条（critical {s['by_severity']['critical']} / high {s['by_severity']['high']} / medium {s['by_severity']['medium']} / low {s['by_severity']['low']}）",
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
    elif s.get("mode") == "static":
        lines.append("- 这份 spec 没有 motion block，按静态 deck 处理；这是有效选择，不是失败。")
    else:
        lines.append("- 未检出 storyboard 层问题。仍需在目标 PowerPoint 实机播放。")
    lines += [
        "",
        "## 方法",
        "",
        "- 只允许 fade / appear / wipe；spin、bounce、flip、fly、wheel、random、zoom 视为装饰性动效。",
        "- 每页最多 4 个 build；数据页最多 2 个；封面最多 2 个。",
        "- 单页 build 总时长 ≤3.5s；build 0.2–0.8s；stagger 0–0.5s；大 reveal 后 hold 1–4s。",
        "- 至少 30% 页面静止；一个 deck 1–2 种转场；Morph 必须写对象配对并实机预览。",
        "",
        "## 边界",
        "",
        "- 这是 storyboard 审计，不是 PowerPoint 播放测试。",
        "- `scripts/add_transitions.py` 只写转场，不写 entrance；上游 power-pptx 的 entrance API 仍是 experimental，v1.3 不拿它做交付承诺。",
        "- 动画最终要在客户实际使用的 PowerPoint 版本、投影/屏幕上预览。",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("spec")
    parser.add_argument("--json", dest="json_out")
    parser.add_argument("--md", dest="md_out")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    result = audit(Path(args.spec))
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.md_out:
        Path(args.md_out).write_text(to_markdown(result), encoding="utf-8")
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    if result["summary"]["by_severity"]["high"] or (args.strict and result["summary"]["score"] < 85):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

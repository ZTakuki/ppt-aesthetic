#!/usr/bin/env python3
"""Fit audit: the overflow and legibility contract of a built deck.

`build_deck.js` measures every text block with a real wrap model and writes a
sidecar (`<deck>.fit.json`) next to the PPTX. This script reads that sidecar and
refuses the deck when

  * a block had to fall back to its minimum size and still does not fit,
  * body copy / table cells / chart labels sit below the floor for the deck's
    declared density (live / dual / document),
  * a table exceeds 8 rows or 5 columns, or a chart exceeds 9 categories,
  * a title wraps past two lines,
  * text crosses the 5% safe area (0.67in on a 13.33in canvas; we audit 0.55in
    as the hard floor used by the geometry audit).

Why a separate audit: PowerPoint's AutoFit only acts on placeholders, never on
drawn text boxes (Microsoft Support), and files do not embed fonts by default,
so a substitute face can reflow a paragraph on the reader's machine
(SlidesMate). The deck therefore has to prove its fit *before* it leaves the
machine that built it, not rely on PowerPoint to shrink it later.

Usage:
  python3 scripts/audit_fit.py deck.pptx [--json out.json] [--md out.md]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

W = 13.333
H = 7.5
SAFE = 0.55
TITLE_MAX_LINES = 2
TABLE_MAX_ROWS = 8
TABLE_MAX_COLS = 5
CHART_MAX_CATEGORIES = 9
WORD_CAP = {"live": 60, "dual": 130, "document": 220}
ROLE_FLOOR = {
    "body": {"live": 20, "dual": 16, "document": 12},
    "title": {"live": 30, "dual": 26, "document": 20},
    "tableCell": {"live": 16, "dual": 14, "document": 11},
    "tableHead": {"live": 20, "dual": 16, "document": 12},
    "chartLabel": {"live": 14, "dual": 12, "document": 10},
}


def fit_path(pptx: Path) -> Path:
    return pptx.with_suffix(".fit.json")


def count_words(text: str) -> int:
    cjk = len(re.findall(r"[\u3400-\u9fff]", text))
    latin = len(re.findall(r"[A-Za-z][A-Za-z'-]*", text))
    digits = len(re.findall(r"\d[\d,.]*", text))
    return cjk + latin + digits


def audit(payload: dict) -> dict:
    density = payload.get("density", "dual")
    blocks = payload.get("blocks", [])
    structures = payload.get("structures", [])
    findings: list[dict] = []

    overflow = [b for b in blocks if b.get("overflow")]
    for b in overflow:
        findings.append({
            "code": "FIT_OVERFLOW",
            "severity": "high",
            "message": f"第 {b['page']} 页 `{b['role']}` 在 {b['pt']}pt 仍需 {b['needed']:.2f}in，"
                       f"框高 {b['h']:.2f}in：{b['text']}",
            "fix": "减字 / 拆页 / 加高文本框；不要靠 PowerPoint 的 AutoFit 兜底。",
        })

    for b in blocks:
        floor = ROLE_FLOOR.get(b.get("role"), {}).get(density)
        if floor and b.get("pt", 99) < floor:
            findings.append({
                "code": "TYPE_TOO_SMALL",
                "severity": "high",
                "message": f"第 {b['page']} 页 `{b['role']}` 为 {b['pt']}pt，低于 {density} 档下限 {floor}pt：{b['text']}",
                "fix": "增大字号或删减内容；正文不能为了塞下而缩到投影不可读。",
            })

    for b in blocks:
        if b.get("role") == "title" and b.get("lines", 1) > TITLE_MAX_LINES:
            findings.append({
                "code": "TITLE_WRAP",
                "severity": "medium",
                "message": f"第 {b['page']} 页标题折到 {b['lines']} 行（上限 {TITLE_MAX_LINES}）：{b['text']}",
                "fix": "改写标题到一行；标题是结论，不是摘要。",
            })

    for s in structures:
        if s.get("type") == "table":
            if s.get("rows", 0) > TABLE_MAX_ROWS:
                findings.append({
                    "code": "TABLE_ROWS",
                    "severity": "high",
                    "message": f"第 {s['page']} 页表格 {s['rows']} 行（上限 {TABLE_MAX_ROWS}）。",
                    "fix": "拆成两页，或改为合计 + Top3 + 其他。",
                })
            if s.get("cols", 0) > TABLE_MAX_COLS:
                findings.append({
                    "code": "TABLE_COLS",
                    "severity": "high",
                    "message": f"第 {s['page']} 页表格 {s['cols']} 列（上限 {TABLE_MAX_COLS}）。",
                    "fix": "只留驱动判断的列，其余放进备注或附录。",
                })
            if s.get("tableBottom", 0) > 6.25:
                findings.append({
                    "code": "TABLE_LOW",
                    "severity": "high",
                    "message": f"第 {s['page']} 页表格压到 y={s['tableBottom']:.2f}in，已进入页脚区。",
                    "fix": "减行、减列或缩到 cell 下限；表格不能压页脚。",
                })
        if s.get("type") == "chart" and s.get("categories", 0) > CHART_MAX_CATEGORIES:
            findings.append({
                "code": "CHART_DENSE",
                "severity": "high",
                "message": f"第 {s['page']} 页图表 {s['categories']} 个类目（上限 {CHART_MAX_CATEGORIES}）。",
                "fix": "合并小类目，或改成横向条形图；不要靠缩小标签解决重叠。",
            })

    per_page = {}
    for b in blocks:
        if b.get("role") in ("footer", "kicker"):
            continue
        per_page[b["page"]] = per_page.get(b["page"], 0) + count_words(b.get("text", ""))
    cap = WORD_CAP.get(density, 80)
    for page, words in sorted(per_page.items()):
        if words > cap:
            findings.append({
                "code": "PAGE_TOO_WORDY",
                "severity": "medium",
                "message": f"第 {page} 页约 {words} 字/词，超过 {density} 档 {cap} 的参考上限。",
                "fix": "把解释移到备注；一页只承担一个判断。",
            })

    for b in blocks:
        if b.get("role") in ("footer", "kicker"):
            continue
        x, y, w, h = b.get("x", 0), b.get("y", 0), b.get("w", 0), b.get("h", 0)
        if x < SAFE - 0.02 or y < 0.30 or x + w > W - SAFE + 0.02 or y + h > H - 0.20:
            findings.append({
                "code": "SAFE_AREA",
                "severity": "medium",
                "message": f"第 {b['page']} 页 `{b['role']}` 越出安全区：x={x:.2f}, y={y:.2f}, 右={x + w:.2f}, 下={y + h:.2f}",
                "fix": "5% 页宽（0.67in）是投影安全区；文字不要压边。",
            })

    for b in blocks:
        if "来源：来源：" in b.get("text", ""):
            findings.append({
                "code": "SOURCE_DOUBLE_PREFIX",
                "severity": "high",
                "message": f"第 {b['page']} 页来源前缀重复。",
                "fix": "来源字段只写机构与年份，渲染层统一加“来源：”。",
            })

    high = sum(1 for f in findings if f["severity"] == "high")
    medium = sum(1 for f in findings if f["severity"] == "medium")
    score = max(0, 100 - high * 20 - medium * 5)
    verdict = "FAIL" if high else ("WARN" if medium else "PASS")
    return {
        "deck": payload.get("deck", ""),
        "voice": payload.get("voice", ""),
        "density": density,
        "blocks": len(blocks),
        "pages": len(payload.get("slides", [])),
        "overflow": len(overflow),
        "findings": findings,
        "summary": {"high": high, "medium": medium},
        "score": score,
        "verdict": verdict,
    }


def to_md(result: dict) -> str:
    lines = [
        f"# Fit audit — {result['deck']}",
        "",
        f"- voice: `{result['voice']}` · density: `{result['density']}`",
        f"- pages: {result['pages']} · text blocks: {result['blocks']}",
        f"- score: **{result['score']}/100** · verdict: **{result['verdict']}**",
        "",
    ]
    if not result["findings"]:
        lines.append("No overflow, no undersized type, no table/chart overrun.")
    else:
        lines += ["| severity | code | page | detail |", "| --- | --- | --- | --- |"]
        for f in result["findings"]:
            page = ""
            m = re.search(r"第 (\d+) 页", f["message"])
            if m:
                page = m.group(1)
            lines.append(f"| {f['severity']} | {f['code']} | {page} | {f['message']} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx")
    ap.add_argument("--json")
    ap.add_argument("--md")
    args = ap.parse_args()

    pptx = Path(args.pptx)
    side = fit_path(pptx)
    if not side.exists():
        print(f"FAIL: missing fit sidecar {side}; rebuild the deck with build_deck.js.", file=sys.stderr)
        print(json.dumps({"score": 0, "verdict": "FAIL", "findings": [{
            "code": "FIT_SIDECAR_MISSING", "severity": "high",
            "message": f"缺少 {side.name}，无法证明排版适配。",
            "fix": "重新执行 build；旧版 builder 不生成 fit 契约。",
        }]}))
        sys.exit(1)

    payload = json.loads(side.read_text(encoding="utf-8"))
    result = audit(payload)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.json:
        Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.md:
        Path(args.md).write_text(to_md(result), encoding="utf-8")
    sys.exit(0 if result["verdict"] == "PASS" else (1 if result["verdict"] == "FAIL" else 0))


if __name__ == "__main__":
    main()

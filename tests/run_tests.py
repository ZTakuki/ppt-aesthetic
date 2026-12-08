#!/usr/bin/env python3
"""Regression tests for the build + audit pipeline.

Run:  python3 tests/run_tests.py
Each test prints PASS/FAIL; the process exits non-zero on any failure.
Fixtures are built into a temp directory from inline specs, so the tests do
not depend on anything in demo/.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail and not ok else ""))


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def build(spec: dict, out: Path) -> subprocess.CompletedProcess:
    spec_path = out.with_suffix(".json")
    spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    return run(["node", str(ROOT / "scripts" / "build_deck.js"), str(spec_path), str(out)])


def chart_xml(pptx: Path, index: int = 1) -> str:
    with zipfile.ZipFile(pptx) as z:
        return z.read(f"ppt/charts/chart{index}.xml").decode("utf-8")


def slide_xml(pptx: Path, index: int = 1) -> str:
    with zipfile.ZipFile(pptx) as z:
        return z.read(f"ppt/slides/slide{index}.xml").decode("utf-8")


def text_run_color(pptx: Path, needle: str) -> str | None:
    from pptx import Presentation
    prs = Presentation(str(pptx))
    for slide in prs.slides:
        for shape in slide.shapes:
            if not shape.has_text_frame or needle not in shape.text_frame.text:
                continue
            for paragraph in shape.text_frame.paragraphs:
                for run in paragraph.runs:
                    if run.text and needle in run.text:
                        try:
                            return str(run.font.color.rgb)
                        except Exception:
                            return None
    return None


def table_and_text_boxes(pptx: Path) -> tuple[object | None, list[object]]:
    from pptx import Presentation
    prs = Presentation(str(pptx))
    table_shape = None
    texts = []
    for shape in prs.slides[0].shapes:
        if shape.has_table:
            table_shape = shape
        elif shape.has_text_frame:
            texts.append(shape)
    return table_shape, texts


def add_title_rule(pptx: Path, out: Path, width_pt: float) -> None:
    """Add a synthetic full-width rule immediately below the title."""
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_CONNECTOR
    from pptx.util import Inches, Pt

    prs = Presentation(str(pptx))
    slide = prs.slides[0]
    title = slide.shapes.title
    y = title.top + title.height + Inches(0.06)
    line = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, title.left, y, title.left + title.width, y
    )
    line.line.width = Pt(width_pt)
    line.line.color.rgb = RGBColor(0x7B, 0x61, 0x45)
    prs.save(str(out))


BASE = {
    "meta": {"title": "Fixture", "subtitle": "FIXTURE / 00", "author": "T",
             "date": "2026-12-04", "language": "zh-CN", "canvas": "16:9"},
    "theme": {"palette": "palettes/archive-warm.json",
              "headingFont": "Noto Serif CJK SC", "bodyFont": "Noto Sans CJK SC",
              "monoFont": "Noto Sans Mono"},
    "direction": {
        "concept": "测试用最小结构。", "material": "纸与墨。", "signature": "一条线。",
        "typeVoice": "标题用宋，注释用黑。", "paletteLogic": "暖纸做 ground。",
        "rhythm": "深色封面 → 浅色图表。", "banned": ["3D 图表"],
    },
    "slides": [
        {"type": "poster", "tone": "dark", "kicker": "FIXTURE / 00",
         "title": "封面标题", "sub": "副标题", "foot": "2026-12"},
        {"type": "chart", "title": "柱图", "chart": {
            "type": "bar", "variant": "column", "categories": ["A", "B", "C"],
            "series": [{"name": "S1", "values": [1, 2, 3]}],
            "unit": "分", "source": "来源：测试", "showLegend": False}},
    ],
}


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="pptx-aesthetic-tests-"))
    good = tmp / "good.pptx"
    r = build(BASE, good)
    check("build: fixture builds", r.returncode == 0 and good.exists(), r.stderr[-300:])

    # --- title placeholder -------------------------------------------------
    from pptx import Presentation
    prs = Presentation(str(good))
    titles = [s.shapes.title.text if s.shapes.title is not None else None for s in prs.slides]
    check("title: every slide exposes shapes.title", all(titles), str(titles))
    check("title: text preserved", (titles[0] or "").startswith("封面标题") and titles[1] == "柱图", str(titles[:2]))

    # --- chart manual layout ----------------------------------------------
    xml = chart_xml(good)
    check("chart: manualLayout written", "<c:manualLayout>" in xml)
    check("chart: layoutTarget inner", '<c:layoutTarget val="inner"/>' in xml)

    pie = tmp / "pie.pptx"
    pie_spec = json.loads(json.dumps(BASE))
    pie_spec["slides"][1]["chart"] = {"type": "pie", "categories": ["A", "B"],
                                      "series": [{"name": "S", "values": [1, 2]}],
                                      "unit": "分", "source": "来源：测试"}
    build(pie_spec, pie)
    check("chart: pie skips manualLayout", "<c:manualLayout>" not in chart_xml(pie))

    # Eight categories in a 16:9 chart: labels must thin out rather than
    # rotate or shrink below the density floor.
    dense = json.loads(json.dumps(BASE))
    dense["slides"][1]["chart"] = {
        "type": "bar", "variant": "column",
        "categories": ["A", "B", "C", "D", "E", "F", "G", "H"],
        "series": [{"name": "S", "values": [1, 2, 3, 4, 5, 6, 7, 8]}],
        "unit": "个", "source": "来源：测试数据", "showLegend": False,
    }
    dense_deck = tmp / "dense-chart.pptx"
    build(dense, dense_deck)
    dense_xml = chart_xml(dense_deck)
    check("chart: >5 categories thin labels", '<c:tickLblSkip val="2"/>' in dense_xml,
          dense_xml[:200])

    # --- validate_spec -----------------------------------------------------
    example_dirs = [ROOT / "examples", ROOT / "tests" / "fixtures" / "examples"]
    for example in sorted(p for d in example_dirs if d.exists() for p in d.glob("*.json")):
        rr = run([PY, str(ROOT / "scripts" / "validate_spec.py"), str(example)])
        check(f"schema: {example.name}", rr.returncode == 0, rr.stdout[-200:] + rr.stderr[-200:])

    bad = json.loads(json.dumps(BASE))
    bad["slides"][1]["chart"]["series"] = [{"name": "S", "values": [1, 2]}]
    bad_path = tmp / "bad.json"
    bad_path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
    rr = run([PY, str(ROOT / "scripts" / "validate_spec.py"), str(bad_path)])
    check("schema: mismatched series length rejected", rr.returncode != 0)

    # --- histogram bins ----------------------------------------------------
    data = tmp / "vals.txt"
    data.write_text("\n".join(str(v) for v in [1, 5, 7, 9, 12, 12, 13, 20, 21, 34, 35, 36, 48, 49, 60, 61, 72, 88]))
    rr = run([PY, str(ROOT / "scripts" / "histogram_bins.py"), str(data)])
    check("histogram: emits zero-gap spec block", '"barGapWidthPct": 0' in rr.stdout, rr.stdout[-200:])

    # --- audit_chart negatives --------------------------------------------
    def audit_chart(pptx: Path, spec: dict) -> dict:
        sp = pptx.with_suffix(".spec.json")
        sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        jp = pptx.with_suffix(".audit.json")
        out = run([PY, str(ROOT / "scripts" / "audit_chart.py"), str(pptx), "--spec", str(sp), "--json", str(jp)])
        try:
            return json.loads(jp.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
        try:
            return json.loads(out.stdout)
        except json.JSONDecodeError:
            return {"score": -1, "findings": [{"rule": "PARSE_ERROR", "detail": out.stdout[-200:]}]}

    ax = tmp / "axis.pptx"
    build(BASE, ax)
    with zipfile.ZipFile(ax) as zin, zipfile.ZipFile(ax.with_suffix(".patched.pptx"), "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            blob = zin.read(item.filename)
            if item.filename == "ppt/charts/chart1.xml":
                blob = blob.replace(b'<c:min val="0"/>', b'<c:min val="10"/>')
            zout.writestr(item, blob)
    ax = ax.with_suffix(".patched.pptx")
    rules = {f.get("code") for f in audit_chart(ax, BASE).get("findings", [])}
    check("audit_chart: non-zero baseline flagged", "BAR_NON_ZERO_BASELINE" in rules, str(rules))

    bad_claim = json.loads(json.dumps(BASE))
    bad_claim["slides"][1]["chart"]["annotations"] = [
        {"index": 0, "text": "+30 分钟", "side": "above"}]
    claim = tmp / "claim.pptx"
    build(bad_claim, claim)
    rules = {f.get("code") for f in audit_chart(claim, bad_claim).get("findings", [])}
    check("audit_chart: unsupported claim number flagged", "CLAIM_NUMBER_UNSUPPORTED" in rules, str(rules))

    fake = json.loads(json.dumps(BASE))
    fake["slides"][1]["chart"].update({
        "source": "内部盲测（虚构示例）", "sourceUrl": "https://example.com/study",
        "retrieved": "2026-12-04", "sourceType": "academic"})
    fp = tmp / "fake.pptx"
    build(fake, fp)
    rules = {f.get("code") for f in audit_chart(fp, fake).get("findings", [])}
    check("audit_chart: fictional data flagged high", "CHART_FICTIONAL_DATA" in rules, str(rules))

    nosrc = json.loads(json.dumps(BASE))
    nosrc["slides"][1]["chart"].update({
        "source": "World Bank / ITU", "retrieved": "2026-12-04", "sourceType": "open-data"})
    np_ = tmp / "nosrc.pptx"
    build(nosrc, np_)
    rules = {f.get("code") for f in audit_chart(np_, nosrc).get("findings", [])}
    check("audit_chart: missing sourceUrl flagged", "CHART_SOURCE_URL_MISSING" in rules, str(rules))

    gap = tmp / "gap.pptx"
    build(BASE, gap)
    with zipfile.ZipFile(gap) as zin, zipfile.ZipFile(tmp / "gap2.pptx", "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            blob = zin.read(item.filename)
            if item.filename == "ppt/charts/chart1.xml":
                blob = blob.replace(b"<c:gapWidth val=", b'<c:gapWidth val="51"/><c:gapWidth val=', 1)
            zout.writestr(item, blob)
    hist_spec = json.loads(json.dumps(BASE))
    hist_spec["slides"][1]["chart"] = {"type": "histogram", "categories": ["0–20", "20–40"],
                                       "series": [{"name": "S", "values": [4, 6]}],
                                       "unit": "个", "source": "来源：测试"}
    rules = {f.get("code") for f in audit_chart(tmp / "gap2.pptx", hist_spec).get("findings", [])}
    check("audit_chart: histogram gap flagged", "HISTOGRAM_GAP" in rules, str(rules))

    # --- audit_color no longer self-exempts --------------------------------
    mono = tmp / "mono.pptx"
    mono_spec = json.loads(json.dumps(BASE))
    pal = json.loads((ROOT / "palettes" / "archive-warm.json").read_text(encoding="utf-8"))
    greys = {"accent": "#6B6B6B", "support": "#9A9A9A", "strong": "#3A3A3A",
             "solid": "#4A4A4A", "solidHover": "#333333", "borderStrong": "#5A5A5A"}
    for mode in ("light", "dark"):
        for key, val in greys.items():
            if key in pal["roles"][mode]:
                pal["roles"][mode][key] = val
    (ROOT / "palettes" / "mono-test.json").write_text(json.dumps(pal), encoding="utf-8")
    mono_spec["theme"]["palette"] = "palettes/mono-test.json"
    build(mono_spec, mono)
    cj = tmp / "color.json"
    out = run([PY, str(ROOT / "scripts" / "audit_color.py"), str(mono), "--json", str(cj)])
    try:
        col = json.loads(cj.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        col = {}
    codes = {f.get("code") for f in col.get("findings", [])}
    check("audit_color: mono deck is scored, not exempted",
          col.get("score") is not None and col.get("score") < 100 and "MONOCHROME" in codes,
          json.dumps(col, ensure_ascii=False)[:200])

    # A colour-carrying subject with the same grey palette must be called out,
    # not quietly accepted as "restrained".
    mono_food = tmp / "mono-food.pptx"
    mono_food_spec = json.loads(json.dumps(mono_spec))
    mono_food_spec["meta"]["subject"] = "food"
    mono_food_spec["meta"]["colorPolicy"] = "carry"
    build(mono_food_spec, mono_food)
    cfj = tmp / "color-food.json"
    run([PY, str(ROOT / "scripts" / "audit_color.py"), str(mono_food), "--json", str(cfj)])
    try:
        food_col = json.loads(cfj.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        food_col = {}
    food_codes = {f.get("code") for f in food_col.get("findings", [])}
    check("audit_color: food policy flags a neutral deck",
          "COLOUR_CARRY_NEUTRAL" in food_codes and food_col.get("color_policy") == "carry",
          json.dumps(food_col, ensure_ascii=False)[:200])
    try:
        (ROOT / "palettes" / "mono-test.json").unlink()
    except FileNotFoundError:
        pass

    # Subject and policy are readable from the file alone.
    meta_deck = tmp / "meta-subject.pptx"
    meta_spec = json.loads(json.dumps(BASE))
    meta_spec["meta"]["subject"] = "food"
    meta_spec["meta"]["colorPolicy"] = "carry"
    build(meta_spec, meta_deck)
    with zipfile.ZipFile(meta_deck) as z:
        core = z.read("docProps/core.xml").decode("utf-8") if "docProps/core.xml" in z.namelist() else ""
    check("metadata: subject and colour policy stamped",
          "subject=food" in core and "colorPolicy=carry" in core, core[:200])

    # --- label placement ---------------------------------------------------
    js = (
        "const {placeBox,rectsOverlap}=require(process.argv[1]);"
        "const obstacles=[{x:1,y:1,w:4,h:1}];"
        "const r=placeBox({cx:3,cy:1.5,w:1,h:0.4},{minX:0,minY:0,maxX:10,maxY:7},obstacles,[]);"
        "console.log(JSON.stringify({overlap:rectsOverlap(r,obstacles[0])>0,r}));"
    )
    out = run(["node", "-e", js, str(ROOT / "scripts" / "lib" / "label-place.js")])
    try:
        placed = json.loads(out.stdout)
    except json.JSONDecodeError:
        placed = {}
    check("label-place: avoids obstacle", placed.get("overlap") is False, out.stdout[:200])

    # --- stale preview directory regression --------------------------------
    stale = tmp / "stale-preview"
    stale.mkdir()
    (stale / "slide-01.png").write_bytes(b"old")
    (stale / "old.pdf").write_bytes(b"old")
    rr = run([PY, str(ROOT / "scripts" / "render_preview.py"), str(good), str(stale), "--width", "800"])
    pngs = sorted(stale.glob("slide-*.png"))
    check("render: stale directory is rebuilt", rr.returncode == 0 and len(pngs) == 2 and pngs[0].stat().st_size > 1000,
          rr.stderr[-200:])

    # --- v1.7: display page ------------------------------------------------
    disp = tmp / "display.pptx"
    disp_spec = json.loads(json.dumps(BASE))
    disp_spec["style"] = {"mode": "expressive", "family": "acid-rave"}
    disp_spec["slides"] = [{
        "type": "display", "tone": "light", "kicker": "TEST / DISPLAY",
        "lines": [{"text": "NOISE"}, {"text": "IS A", "color": "accent"}],
        "size": 120, "caption": "说明一句。",
    }]
    rr = build(disp_spec, disp)
    xml = slide_xml(disp) if disp.exists() else ""
    check("display: builds", rr.returncode == 0 and disp.exists(), rr.stderr[-300:])
    check("display: oversized type written", 'sz="12000"' in xml or 'sz="11900"' in xml or 'sz="11800"' in xml, xml[:200])
    check("display: title placeholder present", "<p:ph type=\"title\"" in xml)

    bad = json.loads(json.dumps(disp_spec))
    bad["slides"][0]["lines"] = [{"text": "  "}]
    rr = build(bad, tmp / "bad-display.pptx")
    check("display: empty line rejected", rr.returncode != 0 and "lines[0]" in (rr.stderr + rr.stdout))

    # --- v1.7: image treatment --------------------------------------------
    tr = tmp / "treated.pptx"
    tr_spec = json.loads(json.dumps(BASE))
    tr_spec["slides"] = [{
        "type": "image", "variant": "full", "image": str(ROOT / "assets" / "paper-tooth.jpg"),
        "title": "处理过的图",
        "treatment": {"type": "duotone", "shadows": "#1A0FBF", "highlights": "#FF9EBA", "grain": 0.03},
        "imageBrief": {"subject": "纸纹", "purpose": "测试", "sourceType": "ai-concept",
                       "alt": "纸纹", "disclosure": "测试用", "notEvidence": True},
    }]
    rr = build(tr_spec, tr)
    with zipfile.ZipFile(tr) as z:
        # Smooth duotones ship as JPEG by design; halftones as PNG. The test
        # cares that a treated bitmap was embedded, not which codec won.
        media = [n for n in z.namelist()
                 if n.startswith("ppt/media/") and n.lower().endswith((".png", ".jpg", ".jpeg"))]
        sizes = [z.getinfo(n).file_size for n in media]
    check("treatment: duotone bitmap embedded", rr.returncode == 0 and media and max(sizes) > 5000,
          f"{media} {sizes}"[:200])

    # --- v1.7: audit mode flag --------------------------------------------
    rr = run([PY, str(ROOT / "scripts" / "audit_color.py"), str(good), "--mode", "expressive", "--json", str(tmp / "c.json")])
    payload = json.loads((tmp / "c.json").read_text()) if (tmp / "c.json").exists() else {}
    check("audit: colour accepts --mode and reports it", rr.returncode == 0 and payload.get("mode") == "expressive",
          rr.stderr[-200:])

    # --- v2.1: cover-type + memo -----------------------------------------
    cover = tmp / "cover-type.pptx"
    cover_spec = json.loads(json.dumps(BASE))
    cover_spec["slides"] = [{
        "type": "cover-type", "kicker": "测试 / 封面",
        "title": "现金流\n断点。", "subtitle": "利润表看不见的时间差。",
        "meta": "信用备忘录 / 2026.12", "index": "01", "note": "测试",
    }]
    rr = build(cover_spec, cover)
    xml = slide_xml(cover) if cover.exists() else ""
    check("cover-type: builds", rr.returncode == 0 and cover.exists(), rr.stderr[-300:])
    check("cover-type: title is a real placeholder", "<p:ph type=\"title\"" in xml, xml[:200])
    check("cover-type: display size >= 120pt", 'sz="13200"' in xml or 'sz="13100"' in xml or 'sz="13000"' in xml, xml[:400])

    memo = tmp / "memo.pptx"
    memo_spec = json.loads(json.dumps(BASE))
    memo_spec["slides"] = [{
        "type": "memo", "kicker": "信用备忘录 / 02", "title": "同一家公司，两张表。",
        "rows": [
            {"label": "账面", "text": "利润表看起来没有问题。"},
            {"label": "时间", "text": "回款、工资、续贷不在同一张表里。"},
            {"label": "动作", "text": "把四件事放进一张周表。"},
        ],
        "takeaway": "不是利润问题，是时间差。",
    }]
    rr = build(memo_spec, memo)
    xml = slide_xml(memo) if memo.exists() else ""
    check("memo: builds", rr.returncode == 0 and memo.exists(), rr.stderr[-300:])
    check("memo: rows preserved", "账面" in xml and "动作" in xml, xml[:300])
    check("memo: title is a real placeholder", "<p:ph type=\"title\"" in xml, xml[:200])

    bad_memo = json.loads(json.dumps(memo_spec))
    bad_memo["slides"][0]["rows"] = [{"label": "唯一", "text": "一行不够。"}]
    rr = build(bad_memo, tmp / "bad-memo.pptx")
    check("memo: fewer than 2 rows rejected", rr.returncode != 0 and "rows" in (rr.stderr + rr.stdout))

    # --- v2.2.1: accessible memo labels + table geometry -------------------
    quiet_memo = json.loads(json.dumps(memo_spec))
    quiet_memo["meta"]["subject"] = "finance"
    quiet_memo["meta"]["colorPolicy"] = "neutral"
    quiet_memo["theme"]["palette"] = "palettes/quiet-luxe.json"
    quiet_memo["style"] = {"mode": "restrained", "family": "quiet-luxe"}
    quiet_path = tmp / "memo-quiet-luxe.pptx"
    rr = build(quiet_memo, quiet_path)
    quiet_color = text_run_color(quiet_path, "账面") if quiet_path.exists() else None
    check("memo: quiet-luxe 9.5pt label uses accessible border ink",
          rr.returncode == 0 and quiet_color == "7B6145", f"color={quiet_color} {rr.stderr[-200:]}")

    market_memo = json.loads(json.dumps(quiet_memo))
    market_memo["meta"]["subject"] = "retail"
    market_memo["meta"]["colorPolicy"] = "carry"
    market_memo["theme"]["palette"] = "palettes/market-pop.json"
    market_path = tmp / "memo-market-pop.pptx"
    rr = build(market_memo, market_path)
    market_color = text_run_color(market_path, "账面") if market_path.exists() else None
    check("memo: failing accent and strong border fall through to muted ink",
          rr.returncode == 0 and market_color == "717486", f"color={market_color} {rr.stderr[-200:]}")

    table_spec = json.loads(json.dumps(BASE))
    table_spec["slides"] = [{
        "type": "table", "variant": "editorial", "title": "五行的表，不能压住结论。",
        "headers": ["指标", "2025", "2024", "2023", "变化"],
        "rows": [[f"指标{i}", "1.0", "0.9", "0.8", "+1%"] for i in range(5)],
        "source": "来源：测试", "takeaway": "结论必须落在表底之外。",
    }]
    table_path = tmp / "table-five-rows.pptx"
    rr = build(table_spec, table_path)
    table_shape, boxes = table_and_text_boxes(table_path) if table_path.exists() else (None, [])
    takeaway = next((b for b in boxes if "结论必须" in b.text_frame.text), None)
    gap = None
    if table_shape is not None and takeaway is not None:
        gap = (takeaway.top - (table_shape.top + table_shape.height)) / 914400
    check("table: 5-row editorial takeaway sits below table",
          rr.returncode == 0 and gap is not None and gap >= 0.15,
          f"gap={gap} {rr.stderr[-200:]}")

    ragged = json.loads(json.dumps(table_spec))
    ragged["slides"][0]["rows"][0] = ragged["slides"][0]["rows"][0][:4]
    ragged_path = tmp / "table-ragged.json"
    ragged_path.write_text(json.dumps(ragged, ensure_ascii=False), encoding="utf-8")
    rr = run([PY, str(ROOT / "scripts" / "validate_spec.py"), str(ragged_path)])
    check("schema: ragged table rejected before build",
          rr.returncode != 0 and "ragged tables" in (rr.stdout + rr.stderr),
          (rr.stdout + rr.stderr)[-240:])
    rr = build(ragged, tmp / "table-ragged.pptx")
    check("build: ragged table rejected instead of blank cells",
          rr.returncode != 0 and "exactly 5 cells" in (rr.stderr + rr.stdout),
          (rr.stderr + rr.stdout)[-240:])

    # A 2pt full-width rule is structural; the same rule at 0.75pt is a
    # decorative underline and must be caught. Add the synthetic rule directly
    # under the title so this tests the detector, not memo's new header offset.
    thick = tmp / "memo-thick-rule.pptx"
    add_title_rule(memo, thick, 2.0)
    thick_json = tmp / "memo-thick-style.json"
    rr = run([PY, str(ROOT / "scripts" / "audit_style.py"), str(thick), "--json", str(thick_json)])
    payload = json.loads(thick_json.read_text()) if thick_json.exists() else {}
    codes = {f.get("code") for f in payload.get("details", [])}
    check("audit_style: 2pt wide title rule is structural",
          rr.returncode == 0 and "TITLE_UNDERLINE" not in codes, str(codes))

    thin = tmp / "memo-thin-rule.pptx"
    add_title_rule(memo, thin, 0.75)
    thin_json = tmp / "memo-thin-style.json"
    rr = run([PY, str(ROOT / "scripts" / "audit_style.py"), str(thin), "--json", str(thin_json)])
    payload = json.loads(thin_json.read_text()) if thin_json.exists() else {}
    codes = {f.get("code") for f in payload.get("details", [])}
    check("audit_style: 0.75pt title underline still flagged",
          rr.returncode == 0 and "TITLE_UNDERLINE" in codes, str(codes))

    # --- v2.2: strict schema and input-loss guards -------------------------
    def check_schema_rejects(name, mutate, needle):
        spec = json.loads(json.dumps(BASE))
        mutate(spec)
        path = tmp / f"{name}.json"
        path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        rr = run([PY, str(ROOT / "scripts" / "validate_spec.py"), str(path)])
        check(f"schema: {name}", rr.returncode != 0 and needle in (rr.stdout + rr.stderr), (rr.stdout + rr.stderr)[-240:])

    def set_canvas(spec):
        spec["meta"]["canvas"] = "4:3"

    def add_typo(spec):
        spec["slides"][0]["typoField"] = True

    def cover_type_without_title(spec):
        spec["slides"] = [{"type": "cover-type", "subtitle": "只有副标题"}]

    def memo_with_table_rows(spec):
        spec["slides"] = [{"type": "memo", "title": "备忘录", "rows": [["a", "b"], ["c", "d"]]}]

    check_schema_rejects("canvas-4x3-rejected", set_canvas, "4:3")
    check_schema_rejects("unknown-slide-field-rejected", add_typo, "typoField")
    check_schema_rejects("cover-type-title-required", cover_type_without_title, "title")
    check_schema_rejects("memo-row-shape", memo_with_table_rows, "rows")

    missing_img = json.loads(json.dumps(BASE))
    missing_img["slides"] = [{
        "type": "image", "title": "缺失图片",
        "image": str(tmp / "does-not-exist.jpg"),
        "imageBrief": {"subject": "不存在的图", "purpose": "测试缺失文件", "sourceType": "procedural",
                       "license": "测试", "alt": "不存在的图"},
    }]
    rr = build(missing_img, tmp / "missing-image.pptx")
    check("build: missing image file rejected", rr.returncode != 0 and "image not found" in (rr.stderr + rr.stdout),
          (rr.stderr + rr.stdout)[-240:])

    too_many = json.loads(json.dumps(memo_spec))
    too_many["slides"][0]["rows"] = [{"label": str(i), "text": f"第 {i} 行"} for i in range(1, 7)]
    rr = build(too_many, tmp / "too-many-memo.pptx")
    check("build: memo >5 rows rejected, not truncated", rr.returncode != 0 and "at most 5" in (rr.stderr + rr.stdout),
          (rr.stderr + rr.stdout)[-240:])

    # --- v2.2: portfolio labels and overlap --------------------------------
    portfolio_dir = tmp / "portfolio"
    portfolio_dir.mkdir()
    pa = json.loads(json.dumps(BASE))
    pa["meta"]["framework"] = "investment-memo"
    pa["meta"]["subject"] = "finance"
    pb = json.loads(json.dumps(pa))
    for name, spec in (("a", pa), ("b", pb)):
        (portfolio_dir / f"{name}.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    rr = run([PY, str(ROOT / "scripts" / "audit_portfolio.py"),
              str(portfolio_dir / "a.json"), str(portfolio_dir / "b.json"), "--strict"])
    out = rr.stdout + rr.stderr
    check("portfolio: same-directory specs keep two labels",
          "a:" in out and "b:" in out and rr.returncode != 0, out[-240:])
    check("portfolio: exact sequence reported at 100%", "100% same-position" in out and "DUPLICATE" in out, out[-240:])

    # A plain image page must be covered by the image audit, not skipped.
    rr = run([PY, str(ROOT / "scripts" / "audit_image.py"),
              str(ROOT / "examples" / "all-pages.example.json"), "--root", str(ROOT),
              "--json", str(tmp / "plain-image.json")])
    image_payload = json.loads((tmp / "plain-image.json").read_text()) if (tmp / "plain-image.json").exists() else {}
    check("audit_image: plain image page is counted", image_payload.get("summary", {}).get("images") == 1,
          json.dumps(image_payload, ensure_ascii=False)[:240])

    # The builder resolves assets against the skill root; image audit must use
    # the same candidates when called from a different cwd. Use a packaged
    # texture so the test remains self-contained in the install zip.
    other_cwd = tmp / "other-cwd"
    other_cwd.mkdir()
    root_spec = json.loads(json.dumps(BASE))
    root_spec["slides"] = [{
        "type": "image", "title": "Skill root asset",
        "image": "assets/paper-tooth.jpg",
        "imageBrief": {"subject": "paper texture", "purpose": "resolution test",
                       "sourceType": "procedural", "license": "original procedural texture",
                       "alt": "paper texture"},
    }]
    root_spec_path = tmp / "root-resolution.json"
    root_spec_path.write_text(json.dumps(root_spec, ensure_ascii=False), encoding="utf-8")
    rr = run([PY, str(ROOT / "scripts" / "audit_image.py"),
              str(root_spec_path), "--root", str(other_cwd),
              "--json", str(tmp / "root-resolution-out.json")],
             cwd=str(other_cwd))
    resolved = json.loads((tmp / "root-resolution-out.json").read_text()) if (tmp / "root-resolution-out.json").exists() else {}
    check("audit_image: skill-root asset resolution matches builder",
          rr.returncode == 0 and resolved.get("summary", {}).get("images") == 1,
          (rr.stdout + rr.stderr)[-240:])

    # --- v1.8: determinism ------------------------------------------------
    g1, g2 = tmp / "det-1.pptx", tmp / "det-2.pptx"
    build(BASE, g1)
    build(BASE, g2)
    def slides_hash(path):
        with zipfile.ZipFile(path) as z:
            return {n: hashlib.sha256(z.read(n)).hexdigest()
                    for n in sorted(z.namelist()) if n.startswith("ppt/slides/slide")}
    h1, h2 = slides_hash(g1), slides_hash(g2)
    check("determinism: two builds write identical slides", h1 == h2 and len(h1) == len(BASE["slides"]))

    # --- v1.8: mode stamp is readable from the file alone -----------------
    with zipfile.ZipFile(g1) as z:
        core = z.read("docProps/core.xml").decode("utf-8") if "docProps/core.xml" in z.namelist() else ""
    check("metadata: style mode stamped into core properties", "mode=restrained" in core or "mode=" in core)

    # --- v2.3: advertising aesthetics atlas + router -----------------------
    sys.path.insert(0, str(ROOT / "scripts"))
    import aesthetic_router

    atlas, sources = aesthetic_router.load()
    errors = aesthetic_router.validate_atlas(atlas, sources)
    check("atlas: every style/industry reference resolves", not errors, "; ".join(errors[:3]))
    check("atlas: counts are 20/24/14/12/7/12/83",
          len(atlas["styles"]) == 20 and len(atlas["industries"]) == 24
          and len(atlas["layouts"]) == 14 and len(atlas["line_systems"]) == 12
          and len(atlas["media"]) == 7 and len(atlas["palette_recipes"]) == 12
          and len(sources["sources"]) == 83)

    execs = [l.get("execution") for l in atlas["layouts"]]
    check("atlas: every layout declares builder executability",
          all(x in {"direct", "approximate", "conditional", "missing"} for x in execs))
    counts = {k: execs.count(k) for k in ("direct", "approximate", "conditional", "missing")}
    check("atlas: executability split is 9/3/2/0",
          counts == {"direct": 9, "approximate": 3, "conditional": 2, "missing": 0}, str(counts))
    check("atlas: every direct layout has a real builder page",
          all(l.get("builder_pages") for l in atlas["layouts"] if l.get("execution") == "direct"))

    finance = aesthetic_router.resolve("finance-insurance", "deck", "restrained")
    check("router: finance resolves to a valid executable family",
          finance["recommendation"]["style"]["family"] in aesthetic_router.VALID_FAMILIES,
          finance["recommendation"]["style"]["family"])
    check("router: finance keeps evidence and line limits",
          bool(finance["recommendation"]["evidence"]) and bool(finance["recommendation"]["line_system"]["limit"]))

    resolved = [aesthetic_router.resolve(i["id"], "deck") for i in atlas["industries"]]
    check("router: all 24 industries resolve", len(resolved) == 24 and all(r["recommendation"]["layout"] for r in resolved))
    check("router: every palette file exists",
          all((ROOT / "palettes" / f"{r['recommendation']['palette']['name']}.json").exists() for r in resolved))

    try:
        aesthetic_router.resolve("not-an-industry", "deck")
        unknown_ok = False
    except KeyError:
        unknown_ok = True
    check("router: unknown industry rejected", unknown_ok)

    # Every advertised style must be executable with the current builder.
    fonts = {
        "swiss-international": ("Archivo Black", "Noto Sans", "Noto Sans Mono"),
        "acid-rave": ("Archivo Black", "Noto Sans", "Noto Sans Mono"),
        "y2k-chrome": ("Archivo Black", "Noto Sans", "Noto Sans Mono"),
        "riso-zine": ("Archivo Black", "Noto Sans", "Noto Sans Mono"),
        "hyper-collage": ("Archivo Black", "Noto Sans", "Noto Sans Mono"),
        "electric-brights": ("Archivo Black", "Noto Sans", "Noto Sans Mono"),
        "ultraviolet-nocturne": ("Archivo Black", "Noto Sans", "Noto Sans Mono"),
        "quiet-luxe": ("Noto Serif", "Noto Sans", "Noto Sans Mono"),
        "editorial-mono": ("Noto Serif", "Noto Sans", "Noto Sans Mono"),
        "archive-warm": ("Noto Serif CJK SC", "Noto Sans CJK SC", "Noto Sans Mono"),
    }
    for style in atlas["styles"]:
        heading, body, mono = fonts[style["family"]]
        smoke = {
            "meta": {"title": "Style smoke", "subtitle": "STYLE / 01", "author": "T",
                     "date": "2026-12-04", "language": "zh-CN", "canvas": "16:9",
                     "subject": "consulting", "colorPolicy": "balanced", "framework": "agency-case"},
            "theme": {"palette": f"palettes/{style['palette']}.json",
                      "headingFont": heading, "bodyFont": body, "monoFont": mono},
            "style": {"mode": "expressive", "family": style["family"]},
            "direction": {"concept": "A smoke test for an executable style direction.",
                          "material": "Paper and ink.", "signature": "One structural rule.",
                          "typeVoice": "A single display face with a strong jump.",
                          "paletteLogic": "Ground, ink, one signal.",
                          "rhythm": "Poster then evidence.", "banned": ["gradient", "card wall"]},
            "slides": [{"type": "poster", "tone": "dark", "kicker": "STYLE / 01",
                        "title": style["name_zh"], "sub": "advertising aesthetic atlas",
                        "foot": "2026"}],
        }
        out = tmp / f"style-{style['id']}.pptx"
        rr = build(smoke, out)
        check(f"style executable: {style['id']}", rr.returncode == 0 and out.exists(),
              (rr.stderr + rr.stdout)[-220:])

    # --- v2.3.1: contrast-safe accent text on saturated fields ------------
    import audit_style
    check("style audit: CJK face collapses onto its Latin family",
          audit_style.font_family("Noto Serif CJK SC") == "Noto Serif"
          and audit_style.font_family("Noto Sans") == "Noto Sans")

    accent = {
        "meta": {"title": "Accent contrast", "subtitle": "TEST / 01", "author": "T",
                 "date": "2026-12-04", "language": "zh-CN", "canvas": "16:9",
                 "subject": "retail", "colorPolicy": "balanced", "framework": "agency-case"},
        "theme": {"palette": "palettes/market-pop.json",
                  "headingFont": "Archivo Black", "bodyFont": "Noto Sans", "monoFont": "Noto Sans Mono"},
        "style": {"mode": "restrained", "family": "electric-brights"},
        "direction": {"concept": "Amber field and paper both carry 9pt labels.",
                      "material": "Ink on amber and ink on paper.", "signature": "One amber field.",
                      "typeVoice": "Geometric display, neutral text.",
                      "paletteLogic": "Amber is the field; red is the signal.",
                      "rhythm": "Field then evidence.", "banned": ["gradient", "card wall"]},
        "slides": [
            {"type": "poster", "tone": "accent", "kicker": "TEST / 01",
             "title": "饱和色上的小字", "body": "标签必须可读。", "footnote": "fixture"},
            {"type": "editorial", "title": "纸上的强调色小字",
             "body": "编号也是正文。",
             "points": [{"title": "One", "detail": "first"}, {"title": "Two", "detail": "second"},
                        {"title": "Three", "detail": "third"}],
             "note": "fixture"},
        ],
    }
    accent_out = tmp / "accent-contrast.pptx"
    rr = build(accent, accent_out)
    cj = tmp / "accent-contrast.json"
    ok_build = rr.returncode == 0 and accent_out.exists()
    if ok_build:
        rr = run([PY, str(ROOT / "scripts" / "audit.py"), str(accent_out), "--json", str(cj)])
        score = json.loads(cj.read_text())["summary"]["score"] if cj.exists() else 0
    else:
        score = 0
    check("builder: 9pt accent text clears contrast on field and paper",
          ok_build and score == 100, f"geometry={score}")

    rr = run(["node", str(ROOT / "bin" / "pptx-aesthetic.js"), "direction", "--validate"])
    check("direction CLI: validate exits 0", rr.returncode == 0 and "OK 20 styles" in (rr.stdout + rr.stderr),
          (rr.stdout + rr.stderr)[-200:])

    rr = run(["node", str(ROOT / "bin" / "pptx-aesthetic.js"), "direction",
              "--industry", "food-beverage", "--medium", "ooh", "--json"])
    try:
        cli_payload = json.loads(rr.stdout)
    except json.JSONDecodeError:
        cli_payload = {}
    check("direction CLI: JSON output resolves",
          rr.returncode == 0 and cli_payload.get("recommendation", {}).get("style", {}).get("family"),
          (rr.stdout + rr.stderr)[-240:])

    # ---- v2.4: five structural page types, signatures, homogeneity audit ----
    five = {
        "meta": {"title": "Five skeletons", "subtitle": "V24 / 01", "author": "T",
                 "date": "2026-12-04", "language": "zh-CN", "canvas": "16:9",
                 "subject": "consulting", "colorPolicy": "balanced", "framework": "agency-case"},
        "theme": {"palette": "palettes/archive-warm.json",
                  "headingFont": "Noto Serif CJK SC", "bodyFont": "Noto Sans CJK SC",
                  "monoFont": "Noto Sans Mono"},
        "slides": [
            {"type": "cover-type", "title": "五种骨架", "subtitle": "FIVE / SKELETONS",
             "kicker": "V24"},
            {"type": "matrix", "kicker": "01", "title": "两条轴，四种位置。",
             "note": "横轴是证据，纵轴是距离。",
             "axes": {"y": {"high": "近", "low": "远"}, "x": {"low": "弱", "high": "强"}},
             "quadrants": [{"label": "A", "text": "左上。"}, {"label": "B", "text": "右上。"},
                           {"label": "C", "text": "左下。"}, {"label": "D", "text": "右下。"}]},
            {"type": "ledger", "kicker": "02", "title": "六行，一眼扫完。",
             "unitLabel": "口径", "colLabel": "指标", "valueLabel": "常被换成",
             "ledgerRows": [{"label": "营收", "value": "GMV"},
                            {"label": "毛利", "value": "收入"},
                            {"label": "用户", "value": "注册数"}],
             "total": {"label": "共同点", "value": "换个词就好看"},
             "takeaway": "口径不清，数字不可信。"},
            {"type": "stage", "object": "0.02", "objectSize": 230,
             "objectLabel": "公差不是风格，是承诺。",
             "annotations": [{"k": "01 量具", "text": "量具精度高于公差。"},
                             {"k": "02 抽样", "text": "抽多少，谁签字。"},
                             {"k": "03 漂移", "text": "刀具磨损后怎么补。"}]},
            {"type": "panel", "side": "left", "panelKicker": "03",
             "title": "边场放标题。", "body": "另一侧只放证据，不写第二篇文章。",
             "kicker": "三条证据",
             "points": [{"title": "一", "detail": "短。"}, {"title": "二", "detail": "短。"}]},
            {"type": "zine", "kicker": "04", "title": "错位两层就够。",
             "body": "三层错位带，角度不超过两度。",
             "annotation": "旁注：不做胶带、不做撕纸。", "rotate": -2.0},
            {"type": "statement", "title": "结构先不同，风格再统一。",
             "body": "风格是常量，版式是变量。"},
        ],
    }
    five_path = tmp / "five-skeletons.pptx"
    rr = build(five, five_path)
    check("builder: matrix/ledger/stage/panel/zine all build", rr.returncode == 0,
          (rr.stdout + rr.stderr)[-400:])

    if five_path.exists():
        import page_signature
        sigs = page_signature.deck_signatures(five_path)
        keys = [s["key"] for s in sigs]
        check("signature: five new page types get five distinct keys",
              len(set(keys[1:6])) == 5, str(keys))
        check("signature: matrix reads as a crossing-axis device",
              "cross" in keys[1], keys[1])
        rr = run([PY, str(ROOT / "scripts" / "audit.py"), str(five_path), "--json", str(tmp / "five.json")])
        fj = json.loads((tmp / "five.json").read_text()) if (tmp / "five.json").exists() else {}
        codes = [i["code"] for i in fj.get("deck_issues", [])]
        check("audit: a 5-skeleton deck raises no DUPLICATE_SKELETON",
              "DUPLICATE_SKELETON" not in codes, str(codes))
    else:
        check("signature: five new page types get five distinct keys", False, "build failed")
        check("signature: matrix reads as a quadrant device", False, "build failed")
        check("audit: a 5-skeleton deck raises no DUPLICATE_SKELETON", False, "build failed")

    # A deck that repeats one skeleton must fail SAME_SKELETON / DUPLICATE_SKELETON
    # — but only when the variation layer is frozen. With the layer on, four
    # two-column pages are four different skeletons, which is the point of it.
    mono = json.loads(json.dumps(five))
    mono["slides"] = [{"type": "cover-type", "title": "同一张脸", "subtitle": "MONO / 01"}]
    for i in range(4):
        mono["slides"].append({"type": "two-column", "title": f"第 {i + 1} 页也一样。",
                               "left": {"title": "左", "body": "同样的分栏。"},
                               "right": {"title": "右", "body": "同样的分栏。"}})
    mono["slides"].append({"type": "statement", "title": "收束。", "body": "一句。"})
    mono_frozen = json.loads(json.dumps(mono))
    mono_frozen["meta"]["variation"] = False
    frozen_path = tmp / "mono-skeleton-frozen.pptx"
    rr = build(mono_frozen, frozen_path)
    codes = []
    if frozen_path.exists():
        run([PY, str(ROOT / "scripts" / "audit.py"), str(frozen_path), "--json", str(tmp / "mono.json")])
        mj = json.loads((tmp / "mono.json").read_text()) if (tmp / "mono.json").exists() else {}
        codes = [i["code"] for i in mj.get("deck_issues", [])]
    check("audit: repeating one skeleton is caught when variation is frozen",
          rr.returncode == 0 and ("SAME_SKELETON" in codes or "DUPLICATE_SKELETON" in codes),
          str(codes))

    # With the variation layer on, the same four pages must not share geometry.
    mono_path = tmp / "mono-skeleton.pptx"
    rr = build(mono, mono_path)
    varied = False
    if mono_path.exists():
        sys.path.insert(0, str(ROOT / "scripts"))
        from page_signature import deck_signatures  # noqa: E402
        sigs = [s for s in deck_signatures(mono_path) if s["page"] in (2, 3, 4, 5)]
        geos = [tuple(tuple(r) for r in s["geometry"]) for s in sigs]
        varied = len(set(geos)) == len(geos)
    check("variation: four identical two-column pages get four geometries",
          rr.returncode == 0 and varied, "geometry vectors collided")

    # An unknown variation value must warn and fall back, never crash the build.
    odd = json.loads(json.dumps(five))
    odd["meta"]["variation"] = {"ratio": "11:3", "numbering": "roman"}
    odd["slides"][1]["composition"] = {"ratio": "1:1", "align": "left"}
    odd_path = tmp / "odd-variation.pptx"
    rr = build(odd, odd_path)
    side = odd_path.with_suffix(".fit.json")
    warned = False
    if side.exists():
        payload = json.loads(side.read_text())
        warned = any(w.get("type") == "UNKNOWN_VARIATION" for w in payload.get("warnings", []))
    check("variation: unknown value warns and falls back",
          rr.returncode == 0 and warned, (rr.stdout + rr.stderr)[-200:])

    # Schema must reject a matrix without named axes.
    bad = json.loads(json.dumps(five))
    bad["slides"][1] = {"type": "matrix", "title": "没有轴的矩阵。",
                        "quadrants": [{"label": "A", "text": "x"}] * 4}
    bad_path = tmp / "bad-matrix.pptx"
    rr = build(bad, bad_path)
    check("schema: matrix without axes is rejected", rr.returncode != 0,
          (rr.stdout + rr.stderr)[-200:])

    # Cross-deck audit: identical page-2 skeletons must fail the batch.
    trio = []
    for i in range(3):
        d = json.loads(json.dumps(five))
        d["meta"]["title"] = f"Batch {i}"
        trio.append(tmp / f"batch-{i}.pptx")
        build(d, trio[-1])
    rr = run([PY, str(ROOT / "scripts" / "audit_diversity.py"), *map(str, trio),
              "--json", str(tmp / "div.json")])
    div = json.loads((tmp / "div.json").read_text()) if (tmp / "div.json").exists() else {}
    check("diversity: three identical skeletons fail the batch",
          rr.returncode != 0 and div.get("pass") is False,
          f"exit={rr.returncode} pass={div.get('pass')}")

    # The shipped 7-deck validation set must pass, and page 2 must be unique per deck.
    val = ROOT / "reports" / "advertising-aesthetics" / "validation"
    if not (val / "specs").exists():
        val = ROOT.parent / "advertising-aesthetics-validation"
    decks = sorted((val / "decks").glob("*.pptx"))
    if len(decks) >= 3:
        rr = run([PY, str(ROOT / "scripts" / "audit_diversity.py"), *map(str, decks),
                  "--json", str(tmp / "valdiv.json")])
        vd = json.loads((tmp / "valdiv.json").read_text()) if (tmp / "valdiv.json").exists() else {}
        p2 = next((p for p in vd.get("positions", []) if p.get("page") == 2), {})
        check("diversity: shipped 7-deck series passes", rr.returncode == 0 and vd.get("pass") is True,
              f"pass={vd.get('pass')} findings={len(vd.get('findings', []))}")
        check("diversity: page 2 is not shared across the series",
              bool(p2) and p2.get("share", 1) <= 0.6, f"page2 share={p2.get('share')}")
        check("diversity: shipped series has no rigid cross-deck page pairs",
              vd.get("rigidity", {}).get("rigid_ratio", 1) <= 0.10,
              f"rigid={vd.get('rigidity')}")

    # The pre-2.6 decks are kept as evidence: the stricter metric must catch
    # them, otherwise the metric is not measuring what it claims to measure.
    archive = val / "decks-v2.5.2"
    if archive.exists() and len(list(archive.glob("*.pptx"))) >= 3:
        rr = run([PY, str(ROOT / "scripts" / "audit_diversity.py"),
                  *map(str, sorted(archive.glob("*.pptx"))),
                  "--json", str(tmp / "archivediv.json")])
        ad = json.loads((tmp / "archivediv.json").read_text()) if (tmp / "archivediv.json").exists() else {}
        codes = [f["code"] for f in ad.get("findings", [])]
        check("diversity: pre-2.6 series is caught by RIGID_TEMPLATE",
              "RIGID_TEMPLATE" in codes, str(codes))

    # --- voice + fit contract ---------------------------------------------
    voice_spec = json.loads(json.dumps(BASE))
    voice_spec["meta"]["density"] = "dual"
    voice_spec["theme"]["voice"] = "ledger"
    voice_spec["slides"] = [
        {"type": "table", "title": "一张三线表", "headers": ["项目", "数值"],
         "rows": [["A", "1"], ["B", "2"], ["C", "3"]], "source": "来源：测试年报"},
        {"type": "chart", "title": "柱图", "chart": {
            "type": "bar", "variant": "column", "categories": ["A", "B", "C", "D"],
            "series": [{"name": "S1", "values": [1, 2, 3, 4]}],
            "unit": "分", "source": "来源：测试"}},
    ]
    voice_deck = tmp / "voice-ledger.pptx"
    rv = build(voice_spec, voice_deck)
    fit_file = voice_deck.with_suffix(".fit.json")
    fit = json.loads(fit_file.read_text()) if fit_file.exists() else {}
    check("voice: ledger builds", rv.returncode == 0 and voice_deck.exists(), rv.stderr[-300:])
    check("voice: sidecar records voice and margin",
          fit.get("voice") == "ledger" and abs(fit.get("margin", 0) - 0.72) < 0.01,
          str({k: fit.get(k) for k in ("voice", "margin")}))
    fa = run([PY, str(ROOT / "scripts" / "audit_fit.py"), str(voice_deck), "--json", str(tmp / "fit.json")])
    check("fit: shipped table+chart deck passes", fa.returncode == 0, fa.stdout[-300:])

    bad_voice = json.loads(json.dumps(voice_spec))
    bad_voice["theme"]["voice"] = "not-a-voice"
    bad_voice_path = tmp / "bad-voice.json"
    bad_voice_path.write_text(json.dumps(bad_voice, ensure_ascii=False), encoding="utf-8")
    rb = run([PY, str(ROOT / "scripts" / "validate_spec.py"), str(bad_voice_path)])
    check("schema: unknown voice rejected", rb.returncode != 0,
          (rb.stderr + rb.stdout)[-200:])

    ghost = tmp / "ghost.pptx"
    ghost.with_suffix(".fit.json").write_text(json.dumps({
        "deck": "ghost.pptx", "voice": "studio", "density": "dual", "margin": 0.7,
        "slides": [{"page": 1, "type": "bullets"}],
        "structures": [],
        "blocks": [{"page": 1, "role": "body", "pt": 12, "min": 16, "lines": 4,
                    "needed": 1.6, "h": 0.6, "w": 4, "x": 1, "y": 1, "chars": 20,
                    "overflow": True, "text": "塞不下的正文"}],
        "warnings": [],
    }), encoding="utf-8")
    fg = run([PY, str(ROOT / "scripts" / "audit_fit.py"), str(ghost)])
    check("fit: overflow and undersized body fail", fg.returncode != 0 and "FIT_OVERFLOW" in fg.stdout,
          fg.stdout[:200])

    # Planner constraints: a 6-page programme keeps the 3-page window unique.
    rr = run([PY, str(ROOT / "scripts" / "plan_sequence.py"), "plan", "--pages", "6",
              "--subject", "finance", "--json"])
    try:
        plan = json.loads(rr.stdout)
    except json.JSONDecodeError:
        plan = {}
    types = [p["type"] for p in plan.get("sequence", [])]
    window_ok = all(len(set(types[i:i + 3])) == 3 for i in range(len(types) - 2))
    grid = sum(1 for t in types if t in {"table", "ledger", "matrix", "timeline"})
    check("planner: 3-page window has no repeated type", rr.returncode == 0 and window_ok, str(types))
    check("planner: at most two grid pages in six", grid <= 2, f"grid={grid}")

    if (val / "specs").exists():
        specs = sorted((val / "specs").glob("*.json"))
        rr = run([PY, str(ROOT / "scripts" / "plan_sequence.py"), "check", *map(str, specs)])
        check("planner: shipped specs satisfy the programme", rr.returncode == 0,
              (rr.stdout + rr.stderr)[-300:])
        rr = run([PY, str(ROOT / "scripts" / "plan_sequence.py"), "batch", *map(str, specs)])
        check("planner: shipped specs do not collide on page 2", rr.returncode == 0,
              (rr.stdout + rr.stderr)[-300:])

    # ---- v2.5.2: gate honesty and voice-margin regression ----
    from pptx import Presentation

    def stage_left(voice: str, margin: float) -> tuple[float, bool]:
        spec = {
            "meta": {"title": "Stage margin", "subtitle": "V251 / 01", "author": "T",
                     "date": "2026-12-05", "language": "zh-CN", "canvas": "16:9",
                     "subject": "culture", "colorPolicy": "carry", "framework": "editorial-feature"},
            "theme": {"palette": "palettes/midnight-amber.json", "voice": voice,
                      "headingFont": "Noto Serif CJK SC", "bodyFont": "Noto Sans CJK SC",
                      "monoFont": "Noto Sans Mono"},
            "slides": [{"type": "stage", "object": "芡", "objectSize": 220,
                        "objectLabel": "汤稠到能挂住面。",
                        "annotations": [{"k": "01 粉", "text": "地瓜粉。"}]}],
        }
        out = tmp / f"stage-{voice}.pptx"
        rr = build(spec, out)
        if rr.returncode != 0 or not out.exists():
            return -1.0, False
        prs = Presentation(str(out))
        for shape in prs.slides[0].shapes:
            if shape.has_text_frame and shape.text_frame.text.strip() == "芡":
                return shape.left / 914400, True
        return -1.0, False

    for voice, margin in (("grocery", 1.02), ("ledger", 0.72)):
        left, found = stage_left(voice, margin)
        check(f"stage: big glyph starts at voice margin ({voice})",
              found and abs(left - margin) <= 0.02, f"left={left:.2f} expected={margin}")

    # --- variation: a tint divider is a plate and must sit UNDER the column ---
    from pptx import Presentation

    def plate_covers_text(pptx: Path) -> tuple[bool, str]:
        prs = Presentation(str(pptx))
        for slide in prs.slides:
            shapes = list(slide.shapes)
            for i, shape in enumerate(shapes):
                if shape.shape_type is None or not shape.has_text_frame or shape.text_frame.text.strip():
                    continue
                try:
                    if shape.fill.type != 1:
                        continue
                except Exception:
                    continue
                box = (shape.left, shape.top, shape.left + shape.width, shape.top + shape.height)
                # Only a plate drawn AFTER the text hides it; a plate underneath is
                # exactly what a tint divider is supposed to be.
                for earlier in shapes[:i]:
                    if not earlier.has_text_frame or not earlier.text_frame.text.strip():
                        continue
                    cx = earlier.left + earlier.width / 2
                    cy = earlier.top + earlier.height / 2
                    if box[0] <= cx <= box[2] and box[1] <= cy <= box[3]:
                        return True, f"{shape.name} covers {earlier.text_frame.text.strip()[:12]!r}"
        return False, ""

    tint_spec = {
        "meta": {"title": "Tint plate", "subtitle": "V26 / 01", "author": "T", "date": "2026-12-05",
                 "language": "zh-CN", "canvas": "16:9", "subject": "technology", "colorPolicy": "balanced"},
        "theme": {"palette": "palettes/quiet-luxe.json", "voice": "atelier",
                  "headingFont": "Noto Sans CJK SC", "bodyFont": "Noto Sans CJK SC",
                  "monoFont": "Noto Sans Mono"},
        "slides": [{
            "type": "two-column", "title": "两种做法。",
            "left": {"heading": "留给区间", "body": "把恢复时间写进区间设计。", "bullets": ["甲", "乙"]},
            "right": {"heading": "留给调度", "body": "靠人工判断吸收误差。", "bullets": ["丙", "丁"]},
            "detail": {"divider": "tint"},
        }],
    }
    tint_out = tmp / "tint-plate.pptx"
    rr = build(tint_spec, tint_out)
    covered, why = plate_covers_text(tint_out) if rr.returncode == 0 else (True, rr.stderr[-200:])
    check("variation: tint divider plate sits under the column text", rr.returncode == 0 and not covered, why)

    # --- section: the corner label keeps its width on a big-folio voice ---
    sec_spec = {
        "meta": {"title": "Section label", "subtitle": "V26 / 02", "author": "T", "date": "2026-12-05",
                 "language": "zh-CN", "canvas": "16:9", "subject": "energy", "colorPolicy": "balanced"},
        "theme": {"palette": "palettes/steel-amber.json", "voice": "workshop",
                  "headingFont": "Noto Sans CJK SC", "bodyFont": "Noto Sans CJK SC",
                  "monoFont": "Noto Sans Mono"},
        "slides": [{"type": "section", "number": "02", "title": "装得下，不等于送得出。",
                    "subtitle": "屋顶面积决定能装多少。"}],
    }
    sec_out = tmp / "section-label.pptx"
    rr = build(sec_spec, sec_out)
    label_w = 0.0
    if rr.returncode == 0:
        for shape in Presentation(str(sec_out)).slides[0].shapes:
            if shape.has_text_frame and shape.text_frame.text.strip() == "SECTION":
                label_w = shape.width / 914400
    check("section: corner label is not squeezed by a folio that is not on the page",
          rr.returncode == 0 and label_w >= 0.9, f"width={label_w:.2f}")

    # --- config: every path an npm script names must exist ---
    import re as _re
    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    broken = []
    for name, cmd in pkg.get("scripts", {}).items():
        for ref in _re.findall(r"[\w./-]+\.(?:json|pptx|py|js)", cmd):
            if ref.startswith(("examples/", "demo/", "scripts/", "bin/", "reports/")) and not (ROOT / ref).exists():
                broken.append(f"{name} -> {ref}")
    check("config: no npm script points at a missing file", not broken, "; ".join(broken[:3]))

    rr = run(["node", str(ROOT / "bin" / "pptx-aesthetic.js"), "audit", str(tmp / "missing.pptx")])
    check("audit: a crashed audit exits 4", rr.returncode == 4 and "ERROR" in (rr.stdout + rr.stderr),
          f"exit={rr.returncode}")

    node_bin = shutil.which("node") or "node"
    env = dict(os.environ)
    env["PATH"] = ""
    rr = subprocess.run([node_bin, str(ROOT / "bin" / "pptx-aesthetic.js"), "doctor"],
                        capture_output=True, text=True, env=env)
    check("doctor: missing core python exits 1", rr.returncode == 1 and "MISS" in rr.stdout,
          f"exit={rr.returncode} out={rr.stdout[-120:]}")

    failed = [name for name, ok, _ in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

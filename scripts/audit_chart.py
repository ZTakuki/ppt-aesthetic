#!/usr/bin/env python3
"""Audit native PowerPoint charts in a PPTX deck.

This is a *native-chart* audit, not a screenshot review.  It checks the things
that can be verified from the chart XML:

- chart type and series/category counts;
- pie/doughnut category limits and single-series rule;
- bar/line category and series limits;
- 3D chart usage (always a warning);
- native data labels / legend / source / unit on the page;
- value length consistency and negative/zero pie values;
- chart area size.

It deliberately does not claim to judge whether a chart is *honest* or
beautiful.  Those need the rendered page and the underlying data.

Usage:
    python3 scripts/audit_chart.py deck.pptx
    python3 scripts/audit_chart.py deck.pptx --json out.json --md out.md --strict

Exit code is 1 only with --strict and a high finding or score below 85.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import sys
from pathlib import Path

from pptx import Presentation
from pptx.enum.chart import XL_CHART_TYPE

EMU = 914400.0
PAGE_W = 13.333
PAGE_H = 7.5
PAGE_AREA = PAGE_W * PAGE_H



FICTIONAL_DATA = re.compile(
    r"虚构|编造|假数据|示例数据|示意数据|模拟数据|假设数据|placeholder|demo\s*data|todo|待补|tbd", re.I)
SOURCE_TYPES = {"academic", "open-data", "public-domain", "self-measured", "client-provided", "official-statistics"}
URL_RE = re.compile(r"https?://", re.I)


PLACEHOLDER_SOURCE = re.compile(r"(来源|数据来源|source)\s*[:：]?\s*(待补|todo|tbd|xxx|无|略|n/?a)\s*$", re.I)


def has_real_source(text: str) -> bool:
    """A source line must name something; "来源：待补" is not a source."""
    for line in str(text).splitlines():
        line = line.strip()
        if not re.search(r"(来源|数据来源|source)", line, re.I):
            continue
        if PLACEHOLDER_SOURCE.search(line):
            continue
        return True
    return False


def has_real_unit(text: str) -> bool:
    for line in str(text).splitlines():
        line = line.strip()
        if re.search(r"(单位|unit)\s*[:：]", line, re.I):
            return not bool(re.search(r"(单位|unit)\s*[:：]\s*(待补|todo|无|略)\s*$", line, re.I))
        if re.search(r"(%|分钟|小时|人次|人数|人|元|万|亿|次|台|份)", line):
            return True
    return False


def hue_family(hex_color: str) -> str:
    try:
        r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except Exception:
        return "unknown"
    mx, mn = max(r, g, b), min(r, g, b)
    if mx - mn < 0.12:
        return "neutral"
    h = 0.0
    if mx == r:
        h = (60 * ((g - b) / (mx - mn))) % 360
    elif mx == g:
        h = 60 * ((b - r) / (mx - mn)) + 120
    else:
        h = 60 * ((r - g) / (mx - mn)) + 240
    for name, lo, hi in (("red", 330, 360), ("red", 0, 20), ("orange", 20, 45),
                         ("yellow", 45, 70), ("green", 70, 165), ("cyan", 165, 200),
                         ("blue", 200, 260), ("purple", 260, 330)):
        if lo <= h < hi:
            return name
    return "unknown"


def chart_colors(chart) -> list[str]:
    colors: list[str] = []
    try:
        xml = chart.part.blob.decode("utf-8", errors="ignore")
    except Exception:
        return colors
    for value in re.findall(r'<c:srgbClr val="([0-9A-Fa-f]{6})"', xml):
        value = value.upper()
        if value not in colors:
            colors.append(value)
    return colors


def numbers_in(text: str) -> list[float]:
    out: list[float] = []
    for raw in re.findall(r"(?<![\d.])(\d+(?:\.\d+)?)(?![\d.])", str(text)):
        value = float(raw)
        if 1900 <= value <= 2100 and float(raw).is_integer():
            continue  # years
        out.append(value)
    return out

def chart_type_name(chart) -> str:
    raw = str(getattr(chart, "chart_type", "UNKNOWN")).upper()
    return raw.split(".")[-1].split(" ")[0].strip("<>")


def is_pie_like(name: str) -> bool:
    return "PIE" in name or "DOUGHNUT" in name


def is_bar_like(name: str) -> bool:
    return "BAR" in name or "COLUMN" in name


def is_line_like(name: str) -> bool:
    return "LINE" in name


def is_3d(name: str) -> bool:
    return "THREE_D" in name or "3_D" in name or "3D" in name


def safe_float(value):
    try:
        return float(value)
    except Exception:
        return None


def series_values(series) -> list[float | None]:
    out: list[float | None] = []
    try:
        for value in series.values:
            out.append(safe_float(value))
    except Exception:
        pass
    return out


def category_labels(chart) -> list[str]:
    try:
        plot = chart.plots[0]
        labels = []
        for category in plot.categories:
            labels.append(str(category))
        return labels
    except Exception:
        return []


def data_label_flags(plot, chart) -> dict:
    flags = {"has": False, "value": False, "percent": False, "category": False, "series": False}
    try:
        if plot.has_data_labels:
            flags["has"] = True
            labels = plot.data_labels
            for key, attr in (
                ("value", "show_value"),
                ("percent", "show_percentage"),
                ("category", "show_category_name"),
                ("series", "show_series_name"),
            ):
                try:
                    flags[key] = bool(getattr(labels, attr))
                except Exception:
                    pass
    except Exception:
        pass
    # PptxGenJS writes per-point <c:dLbl> blocks rather than one plot-level
    # <c:dLbls>; python-pptx then reports has_data_labels=False. Read the chart
    # XML as a fallback so a correctly labelled pie is not flagged.
    try:
        xml = chart.part.blob.decode("utf-8", errors="ignore")
        for key, tag in (
            ("value", "showVal"),
            ("percent", "showPercent"),
            ("category", "showCatName"),
            ("series", "showSerName"),
        ):
            if f'<c:{tag} val="1"' in xml or f"<c:{tag} val='1'" in xml:
                flags[key] = True
                flags["has"] = True
    except Exception:
        pass
    return flags


def slide_text(slide) -> str:
    chunks: list[str] = []
    for shape in slide.shapes:
        if getattr(shape, "has_text_frame", False):
            try:
                text = shape.text_frame.text.strip()
                if text:
                    chunks.append(text)
            except Exception:
                pass
    return "\n".join(chunks)


def find_chart_shapes(slide):
    for shape in slide.shapes:
        if getattr(shape, "has_chart", False):
            yield shape


def chart_record(shape, slide_num: int, page_text: str) -> dict:
    chart = shape.chart
    name = chart_type_name(chart)
    plots = list(chart.plots)
    series_records = []
    values_by_series: list[list[float | None]] = []
    cats: list[str] = []

    for plot in plots:
        if not cats:
            cats = category_labels(chart)
        for series in plot.series:
            values = series_values(series)
            values_by_series.append(values)
            series_records.append({
                "name": str(getattr(series, "name", "") or ""),
                "values": values,
                "count": len(values),
            })

    cat_count = len(cats) if cats else (len(values_by_series[0]) if values_by_series else 0)
    series_count = len(series_records)
    labels = data_label_flags(plots[0], chart) if plots else {"has": False, "value": False, "percent": False, "category": False, "series": False}
    try:
        has_legend = bool(chart.has_legend)
    except Exception:
        has_legend = False
    try:
        min_scale = chart.value_axis.minimum_scale
        min_scale = float(min_scale) if min_scale is not None else None
    except Exception:
        min_scale = None

    has_source = has_real_source(page_text)
    has_unit = has_real_unit(page_text)
    area = 0.0
    try:
        area = (abs(shape.width) / EMU) * (abs(shape.height) / EMU)
    except Exception:
        pass

    fams = sorted({hue_family(c) for c in chart_colors(chart)} - {"neutral", "unknown"})
    return {
        "slide": slide_num,
        "type": name,
        "hue_families": fams,
        "is_pie": is_pie_like(name),
        "is_bar": is_bar_like(name),
        "is_line": is_line_like(name),
        "is_3d": is_3d(name),
        "series_count": series_count,
        "category_count": cat_count,
        "categories": cats,
        "series": series_records,
        "has_legend": has_legend,
        "value_axis_min": min_scale,
        "data_labels": labels,
        "has_source": has_source,
        "has_unit": has_unit,
        "area_sqin": round(area, 1),
    }


def audit(pptx: Path, spec: dict | None = None) -> dict:
    prs = Presentation(str(pptx))
    slides_out = []
    findings = []
    chart_count = 0
    pie_count = 0
    bar_count = 0
    line_count = 0
    source_ok = 0
    unit_ok = 0

    def add(code: str, severity: str, slide: int | None, chart_index: int | None, message: str):
        findings.append({
            "code": code,
            "severity": severity,
            "slide": slide,
            "chart": chart_index,
            "message": message,
        })

    spec_slides = (spec or {}).get("slides", [])

    for slide_num, slide in enumerate(prs.slides, start=1):
        text = slide_text(slide)
        charts = []
        spec_slide = spec_slides[slide_num - 1] if slide_num <= len(spec_slides) else None
        spec_chart = (spec_slide or {}).get("chart") if spec_slide else None
        for chart_index, shape in enumerate(find_chart_shapes(slide), start=1):
            chart_count += 1
            rec = chart_record(shape, slide_num, text)
            charts.append(rec)
            name = rec["type"]

            # ---- spec-aware checks (structured source/unit, claim vs data) ----
            if spec_chart:
                if not str(spec_chart.get("source", "")).strip():
                    add("CHART_NO_SOURCE", "high", slide_num, chart_index,
                        "chart.source is empty in the spec; name the dataset, not a placeholder")
                if not str(spec_chart.get("unit", "")).strip() and not is_pie_like(name):
                    add("CHART_NO_UNIT", "medium", slide_num, chart_index,
                        "chart.unit is empty in the spec; state the unit once")
                # ---- data integrity: every number must be traceable ----
                src_text = " ".join(str(x) for x in (
                    spec_chart.get("source", ""),
                    (spec_slide or {}).get("title", ""),
                    (spec_slide or {}).get("takeaway", ""),
                ) if x)
                if FICTIONAL_DATA.search(src_text):
                    add("CHART_FICTIONAL_DATA", "high", slide_num, chart_index,
                        "chart is labelled as fictional/placeholder data; a delivered deck must carry real, sourced numbers")
                url_text = " ".join(str(x) for x in (spec_chart.get("sourceUrl", ""), spec_chart.get("source", "")) if x)
                if not URL_RE.search(url_text):
                    add("CHART_SOURCE_URL_MISSING", "medium", slide_num, chart_index,
                        "chart.sourceUrl is missing; add the dataset URL so the number can be re-checked")
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(spec_chart.get("retrieved", "")).strip()):
                    add("CHART_RETRIEVED_MISSING", "low", slide_num, chart_index,
                        "chart.retrieved should record the YYYY-MM-DD the number was pulled")
                source_type = str(spec_chart.get("sourceType", "")).strip().lower()
                if source_type not in SOURCE_TYPES:
                    add("CHART_SOURCE_TYPE_INVALID", "medium", slide_num, chart_index,
                        f"chart.sourceType should be one of {sorted(SOURCE_TYPES)}; got {source_type or 'none'}")
                if source_type in {"open-data", "academic", "public-domain", "official-statistics"} and not str(spec_chart.get("license", "")).strip():
                    add("CHART_LICENSE_MISSING", "medium", slide_num, chart_index,
                        "third-party dataset without a licence note; state the terms (e.g. CC BY 4.0)")
                if str(spec_chart.get("type", "")).lower() == "histogram":
                    gap = 0.0
                    try:
                        xml = shape.chart.part.blob.decode("utf-8", errors="ignore")
                        m = re.search(r'<c:gapWidth val="(\d+)"', xml)
                        gap = float(m.group(1)) if m else 48.0
                    except Exception as exc:  # never fail the whole audit on one chart
                        print(f"warning: could not read gapWidth on slide {slide_num}: {exc}", file=sys.stderr)
                    if gap > 0:
                        add("HISTOGRAM_GAP", "high", slide_num, chart_index,
                            f"histogram bars have a {gap:.0f}% category gap; set barGapWidthPct to 0")
                all_values = [v for srs in rec["series"] for v in srs["values"] if v is not None]
                if all_values:
                    claim_text = " ".join(
                        str(x) for x in (
                            (spec_slide or {}).get("title"),
                            (spec_slide or {}).get("takeaway"),
                            *[a.get("text", "") for a in (spec_chart.get("annotations") or [])],
                            *[a.get("note", "") for a in (spec_chart.get("annotations") or [])],
                        ) if x
                    )
                    allowed = set()
                    for v in all_values:
                        allowed.update({round(v, 1), round(v), round(v * 100) / 100})
                    # any pairwise difference (deltas are the most common claim)
                    for i, a in enumerate(all_values):
                        for b in all_values[i + 1:]:
                            allowed.update({round(b - a, 1), round(abs(b - a), 1)})
                    if sum(all_values):
                        for v in all_values:
                            share = round(v / sum(all_values) * 100)
                            allowed.update({share, 100 - share})
                    # numbers that only name a bin or a category are not claims
                    for cat in rec["categories"]:
                        allowed.update(round(n, 1) for n in numbers_in(cat))
                    allowed.update(round(n, 1) for n in numbers_in(str(spec_chart.get("source", ""))))
                    rl = spec_chart.get("referenceLine") or {}
                    if rl.get("value") is not None:
                        allowed.add(round(float(rl["value"]), 1))
                    unsupported = []
                    for n in numbers_in(claim_text):
                        if any(abs(n - a) <= 0.51 for a in allowed):
                            continue
                        unsupported.append(n)
                    if unsupported:
                        add("CLAIM_NUMBER_UNSUPPORTED", "low", slide_num, chart_index,
                            f"numbers {sorted(set(unsupported))} in the title/takeaway/annotations are not in the data; check the claim")
            series_count = rec["series_count"]
            cat_count = rec["category_count"]

            if rec["is_pie"]:
                pie_count += 1
                if series_count > 1:
                    add("PIE_MULTI_SERIES", "high", slide_num, chart_index,
                        f"pie/doughnut has {series_count} series; use one series")
                if cat_count > 5:
                    add("PIE_TOO_MANY_CATEGORIES", "high", slide_num, chart_index,
                        f"pie/doughnut has {cat_count} categories; keep it to 5 or fewer")
                elif cat_count == 5:
                    add("PIE_CATEGORY_LIMIT", "low", slide_num, chart_index,
                        "pie/doughnut at 5 categories; 3–4 is easier to read")
                values = [v for s in rec["series"] for v in s["values"] if v is not None]
                if any(v < 0 for v in values):
                    add("PIE_NEGATIVE_VALUE", "high", slide_num, chart_index,
                        "pie/doughnut contains a negative value; pie charts cannot show negative parts")
                if any(v == 0 for v in values):
                    add("PIE_ZERO_VALUE", "medium", slide_num, chart_index,
                        "pie/doughnut contains a zero slice; remove it or explain it outside the chart")
                labels = rec["data_labels"]
                if not (labels["value"] or labels["percent"] or labels["category"]):
                    add("PIE_NO_DIRECT_LABEL", "medium", slide_num, chart_index,
                        "pie/doughnut has no value/percent/category labels; add direct labels")
                vals = [v for v in values if v is not None]
                total = sum(vals)
                if total > 0 and len(vals) >= 2:
                    shares = sorted([v / total * 100 for v in vals])
                    closest = min(b - a for a, b in zip(shares, shares[1:]))
                    if closest < 3:
                        add("PIE_SIMILAR_SLICES", "low", slide_num, chart_index,
                            f"two slices differ by only {closest:.1f} percentage points; merge them or use a bar chart")

            if rec["is_bar"]:
                bar_count += 1
                if rec["value_axis_min"] is not None and rec["value_axis_min"] > 0.001:
                    add("BAR_NON_ZERO_BASELINE", "high", slide_num, chart_index,
                        f"bar/column value axis starts at {rec['value_axis_min']}; bars must start at zero")
            if rec["is_line"]:
                line_count += 1

            if len(rec["hue_families"]) > 3:
                add("CHART_HUE_SPRAWL", "medium", slide_num, chart_index,
                    f"the chart uses {len(rec['hue_families'])} hue families ({', '.join(rec['hue_families'])}); keep 2–3 and use tints for the rest")
            if rec["is_3d"]:
                add("CHART_3D", "high", slide_num, chart_index,
                    "3D chart reduces readability; use a flat native chart")
            if series_count > 3:
                add("CHART_TOO_MANY_SERIES", "high", slide_num, chart_index,
                    f"{series_count} series; keep a slide chart to 3 or fewer")
            elif series_count == 3:
                add("CHART_SERIES_LIMIT", "low", slide_num, chart_index,
                    "3 series is the upper bound; check that the third earns its place")
            if cat_count > 8:
                add("CHART_TOO_MANY_CATEGORIES", "medium", slide_num, chart_index,
                    f"{cat_count} categories; a slide chart usually reads best at 8 or fewer")
            if cat_count == 0:
                add("CHART_NO_CATEGORIES", "high", slide_num, chart_index,
                    "no category labels; the chart cannot be read without them")
            if len(rec["categories"]) != len(set(rec["categories"])) and rec["categories"]:
                add("CHART_DUPLICATE_CATEGORY", "low", slide_num, chart_index,
                    "duplicate category labels; merge or rename them")
            if cat_count and any(s["count"] != cat_count for s in rec["series"]):
                add("CHART_LENGTH_MISMATCH", "high", slide_num, chart_index,
                    "series values do not match the category count")
            if any(any(v is None for v in s["values"]) for s in rec["series"]):
                add("CHART_NON_NUMERIC", "high", slide_num, chart_index,
                    "a series contains a non-numeric value")
            if rec["area_sqin"] < 12:
                add("CHART_TOO_SMALL", "low", slide_num, chart_index,
                    f"chart area is {rec['area_sqin']} sq in; give the data more room")
            if rec["has_source"]:
                source_ok += 1
            else:
                add("CHART_NO_SOURCE", "high", slide_num, chart_index,
                    "no source line found on the chart page")
            if rec["has_unit"]:
                unit_ok += 1
            else:
                add("CHART_NO_UNIT", "medium", slide_num, chart_index,
                    "no unit found on the chart page; add unit or % next to the labels")
            if series_count > 1 and not rec["has_legend"]:
                add("CHART_NO_LEGEND", "medium", slide_num, chart_index,
                    "multi-series chart has no legend; add one or label directly")

        if charts:
            slides_out.append({
                "slide": slide_num,
                "has_source": any(c["has_source"] for c in charts),
                "has_unit": any(c["has_unit"] for c in charts),
                "charts": charts,
            })

    score = 100
    for finding in findings:
        score -= {"high": 20, "medium": 8, "low": 2}.get(finding["severity"], 2)
    score = max(0, min(100, score))
    verdict = "PASS" if score >= 85 and not any(f["severity"] == "high" for f in findings) else ("WARN" if score >= 70 else "FAIL")

    return {
        "deck": str(pptx),
        "slide_count": len(prs.slides),
        "chart_count": chart_count,
        "score": score,
        "verdict": verdict,
        "summary": {
            "native_charts": chart_count,
            "pie_doughnut_charts": pie_count,
            "bar_column_charts": bar_count,
            "line_charts": line_count,
            "charts_with_source": source_ok,
            "charts_with_unit": unit_ok,
            "high": sum(1 for f in findings if f["severity"] == "high"),
            "medium": sum(1 for f in findings if f["severity"] == "medium"),
            "low": sum(1 for f in findings if f["severity"] == "low"),
        },
        "findings": findings,
        "slides": slides_out,
    }


def to_markdown(result: dict) -> str:
    s = result["summary"]
    lines = [
        f"# Native chart audit — {Path(result['deck']).name}",
        "",
        f"**Score {result['score']}/100 · {result['verdict']}**",
        "",
        "> Native chart XML only. Overlay annotations, leader lines and visual balance still need the rendered page. Source/unit checks are page-text heuristics.",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Slides | {result['slide_count']} |",
        f"| Native charts | {s['native_charts']} |",
        f"| Pie / doughnut | {s['pie_doughnut_charts']} |",
        f"| Bar / column | {s['bar_column_charts']} |",
        f"| Line | {s['line_charts']} |",
        f"| Charts with source | {s['charts_with_source']} |",
        f"| Charts with unit | {s['charts_with_unit']} |",
        f"| High / medium / low | {s['high']} / {s['medium']} / {s['low']} |",
        "",
    ]
    if result["findings"]:
        lines += ["## Findings", "", "| Severity | Code | Slide | Detail |", "|---|---|---:|---|"]
        for f in result["findings"]:
            where = f"slide {f['slide']}" + (f" / chart {f['chart']}" if f.get("chart") else "")
            lines.append(f"| {f['severity']} | `{f['code']}` | {where} | {f['message']} |")
        lines.append("")
    else:
        lines += ["## Findings", "", "No native-chart findings.", ""]

    lines += [
        "## Per chart",
        "",
        "| Slide | Type | Series | Categories | Labels | Legend | Source | Unit | Area (sq in) |",
        "|---:|---|---:|---:|---|---|---|---|---:|",
    ]
    for slide in result["slides"]:
        for chart in slide["charts"]:
            labels = chart["data_labels"]
            label_bits = [k for k in ("value", "percent", "category") if labels.get(k)]
            label_text = ", ".join(label_bits) if label_bits else "—"
            lines.append(
                f"| {chart['slide']} | `{chart['type']}` | {chart['series_count']} | {chart['category_count']} | "
                f"{label_text} | {'yes' if chart['has_legend'] else '—'} | "
                f"{'yes' if chart['has_source'] else 'MISSING'} | {'yes' if chart['has_unit'] else 'MISSING'} | {chart['area_sqin']} |"
            )
    lines += [
        "",
        "## Reading the numbers",
        "",
        "- Pie/doughnut: one series, 5 categories maximum, values must be positive; direct labels beat a distant legend.",
        "- Bar/column: start at zero, direct value labels, one accent bar when a single value is the point.",
        "- Line: keep series to 3 or fewer, label endpoints/key points rather than every point, and do not force a zero baseline when the variation is the story.",
        "- Every chart page needs a source and a unit. If the unit is obvious from the title, still write it once.",
        "",
        "Generated by `scripts/audit_chart.py`.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx")
    parser.add_argument("--json")
    parser.add_argument("--md")
    parser.add_argument("--spec", help="deck spec JSON; enables structured source/unit and claim-vs-data checks")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    spec = None
    if args.spec:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    result = audit(Path(args.pptx), spec)
    if args.json:
        Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.md:
        Path(args.md).write_text(to_markdown(result), encoding="utf-8")
    print(f"{Path(args.pptx).name}: charts {result['score']}/100 {result['verdict']} ({result['chart_count']} native charts)")
    for finding in result["findings"]:
        print(f"  [{finding['severity']}] {finding['code']}: slide {finding['slide']} — {finding['message']}")
    if args.strict and (result["score"] < 85 or any(f["severity"] == "high" for f in result["findings"])):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Validate a deck spec against schemas/deck-spec.schema.json.

Catching a bad spec here is much cheaper than catching it after a build:
unknown page types, a pie chart with six categories, a linework point outside
0–1, or a missing title all fail before any PPTX is written.

Usage:
    python3 scripts/validate_spec.py examples/line-chart-craft.example.json
    python3 scripts/validate_spec.py spec.json --quiet
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    import jsonschema
except ImportError:  # pragma: no cover
    jsonschema = None

SCHEMA = Path(__file__).resolve().parent.parent / "schemas" / "deck-spec.schema.json"


def semantic_errors(spec: dict) -> list[str]:
    """Cross-field checks that JSON Schema cannot express cleanly.

    A table with four headers and a three-cell row is schema-valid but visually
    wrong: the last column silently reads as empty. Fail before build.
    """
    errors: list[str] = []
    for i, slide in enumerate(spec.get("slides", [])):
        if slide.get("type") != "table":
            continue
        headers = slide.get("headers")
        rows = slide.get("rows")
        if not isinstance(headers, list) or not isinstance(rows, list):
            continue
        for j, row in enumerate(rows):
            if not isinstance(row, list):
                errors.append(f"slides/{i}/rows/{j}: table row must be an array")
            elif len(row) != len(headers):
                errors.append(
                    f"slides/{i}/rows/{j}: {len(row)} cells for {len(headers)} headers; "
                    "ragged tables hide missing data"
                )
    return errors


def validate(spec: dict) -> list[str]:
    errors: list[str] = []
    if jsonschema is not None:
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        validator = jsonschema.Draft202012Validator(schema)
        for error in sorted(validator.iter_errors(spec), key=lambda e: list(e.path)):
            where = "/".join(str(p) for p in error.path) or "<root>"
            errors.append(f"{where}: {error.message}")
    else:
        # Fallback when jsonschema is not installed: the structural essentials.
        allowed = {"cover", "cover-type", "statement", "section", "memo", "bullets",
                   "two-column", "metrics", "quote", "table", "chart", "image",
                   "closing", "poster", "editorial", "timeline", "contents",
                   "linework", "display"}
        if not spec.get("slides"):
            errors.append("slides: at least one slide is required")
        for i, slide in enumerate(spec.get("slides", [])):
            kind = slide.get("type")
            if kind not in allowed:
                errors.append(f"slides/{i}/type: unknown page type {kind!r}")
            required = {
                "cover": ("title",), "cover-type": ("title",), "section": ("title",),
                "statement": ("title",), "bullets": ("title", "bullets"),
                "two-column": ("title", "left", "right"), "memo": ("title", "rows"),
                "metrics": ("title", "metrics"), "chart": ("title", "chart"),
                "table": ("title", "headers", "rows", "source"), "quote": ("quote",),
                "closing": ("title",), "poster": ("title",), "editorial": ("title",),
                "timeline": ("title", "items"), "contents": ("title", "sections"),
                "linework": ("title", "linework"), "display": ("lines",),
            }.get(kind, ())
            for field in required:
                if slide.get(field) in (None, "", []):
                    errors.append(f"slides/{i}/{field}: required for type {kind!r}")
            if kind == "image":
                if not slide.get("imageBrief"):
                    errors.append(f"slides/{i}/imageBrief: required for image pages")
                if not slide.get("image") and len(slide.get("images") or []) != 2:
                    errors.append(f"slides/{i}: image page needs image or exactly 2 images")
            if kind == "cover" and slide.get("variant") == "image":
                if not slide.get("image"):
                    errors.append(f"slides/{i}/image: required for an image cover")
            chart = slide.get("chart") or {}
            cats = chart.get("categories") or []
            series = chart.get("series") or []
            if kind == "chart":
                if len(cats) > 8:
                    errors.append(f"Slides/{i}/chart/categories: {len(cats)} categories, maximum 8")
                if len(series) > 3:
                    errors.append(f"Slides/{i}/chart/series: {len(series)} series, maximum 3")
                if str(chart.get("type", "")).lower() in {"pie", "doughnut", "donut"}:
                    if len(cats) > 5:
                        errors.append(f"Slides/{i}/chart: pie/doughnut has {len(cats)} categories, maximum 5")
                    if len(series) > 1:
                        errors.append(f"Slides/{i}/chart: pie/doughnut must have one series")
                for j, s in enumerate(series):
                    if len(s.get("values", [])) != len(cats):
                        errors.append(f"Slides/{i}/chart/series/{j}: values length != categories length")
            if kind == "linework":
                lw = slide.get("linework") or {}
                for j, point in enumerate(lw.get("points", [])):
                    for axis in ("x", "y"):
                        if not 0 <= float(point.get(axis, 0)) <= 1:
                            errors.append(f"Slides/{i}/linework/points/{j}/{axis}: outside 0–1")
    errors.extend(semantic_errors(spec))
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("spec")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    if "slides" not in spec:
        # A palette/brand spec is not a deck spec; say so instead of failing.
        print(f"{Path(args.spec).name}: not a deck spec (no slides); nothing to validate")
        return 0
    errors = validate(spec)
    if errors:
        print(f"{Path(args.spec).name}: {len(errors)} spec error(s)")
        for error in errors[:20]:
            print(f"  - {error}")
        return 1
    if not args.quiet:
        print(f"{Path(args.spec).name}: spec OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

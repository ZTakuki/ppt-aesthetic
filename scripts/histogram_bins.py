#!/usr/bin/env python3
"""Bin raw observations into histogram categories.

The chart renderer does **not** bin for you: a histogram drawn from raw values
with auto-categories is just a bar chart with too many bars. This helper turns
a list of numbers into equal-width bins using a stated rule, and prints the
`categories` / `values` block you paste into the deck spec.

Rules:
  freedman-diaconis (default)  bin width = 2 * IQR / n^(1/3)
  sturges                       k = ceil(log2(n)) + 1
  square-root                   k = ceil(sqrt(n))
  width:<number>                a fixed bin width you choose

Usage:
    echo "[12,18,25,31,44,45,46,52,60,70]" | python3 scripts/histogram_bins.py
    python3 scripts/histogram_bins.py data.json --rule sturges --width 15
    python3 scripts/histogram_bins.py data.json --json

data.json may be a bare list or {"values": [...]}.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path


def read_values(source: str) -> list[float]:
    text = Path(source).read_text(encoding="utf-8") if Path(source).exists() else source
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # Plain numbers, one per line or comma separated, are accepted too.
        tokens = [t for t in re.split(r"[\s,;]+", text.strip()) if t]
        try:
            data = [float(t) for t in tokens]
        except ValueError:
            raise SystemExit("could not read values: pass JSON or plain numbers") from None
    if isinstance(data, dict):
        data = data.get("values") or data.get("data") or []
    values = [float(v) for v in data if v is not None]
    if not values:
        raise SystemExit("no values")
    return values


def choose_bins(values: list[float], rule: str, width: float | None) -> tuple[float, float, float]:
    lo, hi = min(values), max(values)
    n = len(values)
    if width:
        return lo, hi, width
    if rule == "sturges":
        k = math.ceil(math.log2(n)) + 1
    elif rule == "square-root":
        k = math.ceil(math.sqrt(n))
    else:  # freedman-diaconis
        ordered = sorted(values)
        def quantile(p):
            idx = (len(ordered) - 1) * p
            lower = math.floor(idx)
            upper = math.ceil(idx)
            if lower == upper:
                return ordered[int(idx)]
            return ordered[lower] + (ordered[upper] - ordered[lower]) * (idx - lower)
        iqr = quantile(0.75) - quantile(0.25)
        if iqr <= 0:
            k = math.ceil(math.sqrt(n))
        else:
            h = 2 * iqr / (n ** (1 / 3))
            if h <= 0:
                k = math.ceil(math.sqrt(n))
            else:
                return lo, hi, h
    return lo, hi, (hi - lo) / k if hi > lo else 1.0


def nice_width(w: float) -> float:
    """Snap a bin width to 1/2/2.5/5/10 x 10^k so the labels stay readable."""
    if w <= 0:
        return 1.0
    exponent = math.floor(math.log10(w))
    base = 10 ** exponent
    for multiplier in (1, 2, 2.5, 5, 10):
        if w <= multiplier * base:
            return multiplier * base
    return base * 10


def bin_values(values: list[float], rule: str, width: float | None, label_fmt: str):
    lo, hi, w = choose_bins(values, rule, width)
    if not width:
        w = nice_width(w)
    start = math.floor(lo / w) * w
    edges = [start]
    while edges[-1] <= hi:
        edges.append(edges[-1] + w)
    counts = [0] * (len(edges) - 1)
    for v in values:
        idx = min(len(counts) - 1, max(0, int((v - edges[0]) // w)))
        counts[idx] += 1
    categories = [label_fmt.format(a=edge, b=edges[i + 1]) for i, edge in enumerate(edges[:-1])]
    return categories, counts, edges


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", nargs="?", help="JSON file, JSON string, or '-' for stdin")
    parser.add_argument("--rule", default="freedman-diaconis",
                        choices=["freedman-diaconis", "sturges", "square-root"])
    parser.add_argument("--width", type=float, help="fixed bin width")
    parser.add_argument("--label", default="{a:g}–{b:g}", help="category label format")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    raw = sys.stdin.read() if args.source in (None, "-") else args.source
    values = read_values(raw)
    categories, counts, edges = bin_values(values, args.rule, args.width, args.label)

    block = {
        "type": "histogram",
        "categories": categories,
        "series": [{"name": "频数", "values": counts}],
        "unit": "次",
        "barGapWidthPct": 0,
    }
    if args.json:
        print(json.dumps({**block, "edges": edges, "n": len(values)}, ensure_ascii=False, indent=2))
    else:
        print(f"n={len(values)}  rule={args.rule}  bins={len(counts)}  width={edges[1] - edges[0]:.4g}")
        print(json.dumps(block, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

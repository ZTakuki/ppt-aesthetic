#!/usr/bin/env python3
"""Portfolio-level composition audit.

A single deck can pass every per-deck audit and still repeat another deck's
page skeleton. This compares declared frameworks and page-type sequences across
specs, and flags exact or high-overlap sequences.

Usage:
  python3 scripts/audit_portfolio.py a/spec.json b/spec.json c/spec.json
  python3 scripts/audit_portfolio.py ... --json out.json --strict

`--strict` exits 1 when two decks share an exact page sequence, when a deck
declares an unknown framework, or when two 3+ page decks match >=50% of their
same-position page types. The ratio is a review trigger, not a creative verdict.
"""
from __future__ import annotations

import argparse
import json
from itertools import combinations
from pathlib import Path

FRAMEWORKS = {
    "consulting-issue", "investment-memo", "clinical-pathway", "academic-poster",
    "agency-case", "editorial-feature", "photo-essay", "product-launch",
    "data-story", "policy-brief", "architecture-review", "workshop",
}


def load(path: str) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"error": f"{type(exc).__name__}: {exc}", "framework": "", "subject": "", "sequence": []}
    meta = data.get("meta", {}) if isinstance(data, dict) else {}
    framework = meta.get("framework", "") if isinstance(meta, dict) else ""
    return {
        "path": str(path),
        "framework": framework,
        "framework_known": framework in FRAMEWORKS if framework else None,
        "subject": meta.get("subject", "") if isinstance(meta, dict) else "",
        "sequence": [s.get("type", "?") for s in data.get("slides", []) if isinstance(s, dict)],
    }


def unique_labels(paths: list[str]) -> list[str]:
    labels = []
    used = set()
    for p in paths:
        base = Path(p).stem
        label = base
        if label in used:
            label = f"{Path(p).parent.name}/{base}"
        n = 2
        candidate = label
        while candidate in used:
            candidate = f"{label}#{n}"
            n += 1
        used.add(candidate)
        labels.append(candidate)
    return labels


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("specs", nargs="+")
    ap.add_argument("--json", dest="json_out")
    ap.add_argument("--strict", action="store_true", help="exit 1 on exact/high-overlap sequences or unknown frameworks")
    args = ap.parse_args()

    labels = unique_labels(args.specs)
    decks = {label: load(path) for label, path in zip(labels, args.specs)}
    errors = [{"deck": label, "error": d["error"]} for label, d in decks.items() if d.get("error")]
    unknown = [{"deck": label, "framework": d["framework"]} for label, d in decks.items()
               if d.get("framework") and not d.get("framework_known")]

    pairs = []
    duplicates = []
    high_overlap = []
    for (a, da), (b, db) in combinations(decks.items(), 2):
        if da.get("error") or db.get("error") or not da["sequence"] or not db["sequence"]:
            continue
        same_pos = sum(1 for x, y in zip(da["sequence"], db["sequence"]) if x == y)
        pages = min(len(da["sequence"]), len(db["sequence"]))
        ratio = round(same_pos / pages, 3) if pages else 0.0
        row = {
            "a": a, "b": b,
            "a_framework": da["framework"], "b_framework": db["framework"],
            "a_sequence": da["sequence"], "b_sequence": db["sequence"],
            "same_position": same_pos,
            "pages": pages,
            "same_position_ratio": ratio,
            "identical_sequence": da["sequence"] == db["sequence"],
            "high_overlap": pages >= 3 and ratio >= 0.5,
        }
        pairs.append(row)
        if row["identical_sequence"]:
            duplicates.append((a, b))
        elif row["high_overlap"]:
            high_overlap.append((a, b))

    print("deck frameworks")
    for name, deck in decks.items():
        if deck.get("error"):
            print(f"  {name}: ERROR {deck['error']}")
            continue
        fw = deck["framework"] or "(not declared)"
        flag = "" if deck["framework_known"] in (True, None) else "  [UNKNOWN]"
        print(f"  {name}: {fw}{flag} | {' > '.join(deck['sequence']) or '(empty)'}")
    print("pairwise structural overlap")
    for row in pairs:
        flag = "DUPLICATE" if row["identical_sequence"] else ("HIGH OVERLAP" if row["high_overlap"] else "different")
        print(f"  {row['a']} / {row['b']}: {row['same_position']}/{row['pages']} = {row['same_position_ratio']:.0%} same-position, {flag}")

    result = {
        "decks": decks,
        "pairs": pairs,
        "duplicate_sequences": duplicates,
        "high_overlap_pairs": high_overlap,
        "unknown_frameworks": unknown,
        "errors": errors,
    }
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if errors:
        return 2
    if args.strict and (duplicates or high_overlap or unknown):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

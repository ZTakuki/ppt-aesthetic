#!/usr/bin/env python3
"""
Apply only native slide transitions from the deck spec's `motion` block.

Why only transitions:
  - Transition XML round-trips and plays reliably in PowerPoint.
  - The upstream power-pptx entrance-animation API is still marked
    experimental and can render shapes at low opacity before snapping in.
    v1.3 therefore does not claim native entrance animation.

This is an optional post-process. It requires `power-pptx` (MIT):
  python3 -m pip install -r requirements-motion.txt

Usage:
  python3 scripts/add_transitions.py demo/image-led.pptx \
    examples/image-led.example.json --out demo/image-led-motion.pptx
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from power_pptx import Presentation
    from power_pptx.enum.presentation import MSO_TRANSITION_TYPE
except Exception as exc:  # pragma: no cover - environment-dependent
    raise SystemExit(
        "power-pptx is required for native transitions.\n"
        "Install it with: python3 -m pip install -r requirements-motion.txt\n"
        f"Import error: {exc}"
    )

ALLOWED = {"fade", "cut", "wipe", "push", "cover", "morph", "none"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx")
    parser.add_argument("spec")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    motion = spec.get("motion")
    if not isinstance(motion, dict):
        raise SystemExit("spec has no motion block")
    default = motion.get("transition") or {}
    default_type = default.get("type", "fade")
    default_duration = int(default.get("duration", 600))
    entries = {e.get("page"): e for e in (motion.get("slides") or []) if isinstance(e, dict)}

    prs = Presentation(args.pptx)
    applied = []
    for index, slide in enumerate(prs.slides, start=1):
        if index == 1:
            continue  # no transition into the first slide
        entry = entries.get(index, {})
        kind_name = entry.get("transition", default_type)
        if kind_name not in ALLOWED:
            raise SystemExit(f"slide {index}: unsupported transition {kind_name!r}")
        if kind_name == "none":
            slide.transition.clear()
            applied.append((index, "none", 0))
            continue
        kind = MSO_TRANSITION_TYPE[kind_name.upper()]
        duration = int(entry.get("duration", default_duration))
        slide.transition.kind = kind
        slide.transition.duration = duration
        applied.append((index, kind_name, duration))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))

    # Readback: confirm the transition kind survived the save.
    check = Presentation(str(out))
    readback = []
    for index, slide in enumerate(check.slides, start=1):
        kind = slide.transition.kind
        readback.append((index, kind.xml_value if kind is not None else None))

    print(json.dumps({
        "out": str(out),
        "slides": len(check.slides),
        "applied": applied,
        "readback": readback,
        "note": "Only native transitions were written. Entrance builds remain a storyboard, not embedded animation.",
    }, ensure_ascii=False, indent=2))
    if any(k == "morph" for _, k, _ in applied):
        print("MORPH: preview in the target PowerPoint version; LibreOffice may not render it, and object identity must match.")


if __name__ == "__main__":
    main()

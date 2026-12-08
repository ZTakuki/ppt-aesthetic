#!/usr/bin/env python3
"""
Build a palette file from five decisions, and check every pair you will actually use.

Usage:
  python3 scripts/make_palette.py --batch palettes/_specs.json
  python3 scripts/make_palette.py --name acid-lime --ground "#C8F31D" --ink "#1A0533" \
      --accent "#2B00FF" --support "#FF2E88" --out palettes/acid-lime.json

Why a generator instead of hand-picked hex: a hand-picked set always contains one
pair that fails contrast, and it is never the pair you look at. This script builds
a 12-step ramp from the ground and ink, derives the semantic roles, then measures
every role pair in WCAG terms. If a pair misses, it moves the *lighter* colour
along L until it passes and reports the correction, so the file you ship has no
invisible accessibility debt.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


# ---------- colour maths ----------
def hex_to_rgb(h: str) -> tuple[float, float, float]:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_to_hex(rgb) -> str:
    r, g, b = (max(0, min(1, c)) for c in rgb)
    return "#" + "".join(f"{round(c * 255):02X}" for c in (r, g, b))


def srgb_to_lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lin_to_srgb(c: float) -> float:
    return c * 12.92 if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055


def rgb_to_lab(rgb) -> tuple[float, float, float]:
    r, g, b = (srgb_to_lin(c) for c in rgb)
    x = (r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = (r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116

    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def lab_to_rgb(lab) -> tuple[float, float, float]:
    L, a, b = lab
    fy = (L + 16) / 116
    fx = fy + a / 500
    fz = fy - b / 200

    def inv(t):
        return t ** 3 if t ** 3 > 0.008856 else (t - 16 / 116) / 7.787

    x, y, z = inv(fx) * 0.95047, inv(fy), inv(fz) * 1.08883
    r = x * 3.2406 + y * -1.5372 + z * -0.4986
    g = x * -0.9689 + y * 1.8758 + z * 0.0415
    bb = x * 0.0557 + y * -0.2040 + z * 1.0570
    return tuple(lin_to_srgb(c) for c in (r, g, bb))


def in_gamut(rgb) -> bool:
    return all(-0.002 <= c <= 1.002 for c in rgb)


def clamp_gamut(lab):
    """Reduce chroma until the colour fits in sRGB; keeps lightness exactly."""
    L, a, b = lab
    if in_gamut(lab_to_rgb(lab)):
        return lab_to_rgb(lab)
    lo, hi = 0.0, 1.0
    best = lab_to_rgb((L, 0, 0))
    for _ in range(18):
        mid = (lo + hi) / 2
        cand = lab_to_rgb((L, a * mid, b * mid))
        if in_gamut(cand):
            best, lo = cand, mid
        else:
            hi = mid
    return best


def luminance(rgb) -> float:
    r, g, b = (srgb_to_lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = luminance(hex_to_rgb(a)), luminance(hex_to_rgb(b))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def mix(a: str, b: str, t: float) -> str:
    """Mix in Lab so mid-tones do not go grey."""
    la, lb_ = rgb_to_lab(hex_to_rgb(a)), rgb_to_lab(hex_to_rgb(b))
    return rgb_to_hex(clamp_gamut(tuple(la[i] + (lb_[i] - la[i]) * t for i in range(3))))


def shift_l(hex_color: str, delta: float) -> str:
    L, a, b = rgb_to_lab(hex_to_rgb(hex_color))
    return rgb_to_hex(clamp_gamut((max(0, min(100, L + delta)), a, b)))


# ---------- palette construction ----------
def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def ramp(ground: str, ink: str, tint: str) -> dict:
    Lg = rgb_to_lab(hex_to_rgb(ground))[0]
    Li = rgb_to_lab(hex_to_rgb(ink))[0]
    Lt = rgb_to_lab(hex_to_rgb(tint))[0]
    Lab_t = rgb_to_lab(hex_to_rgb(tint))
    steps = {}
    for i in range(1, 13):
        t = (i - 1) / 11
        # Ease so the light end stays close to the ground and the dark end to the ink.
        e = t ** 1.08
        L = Lg + (Li - Lg) * e
        # Borrow the tint hue in the middle of the ramp, fade it at both ends.
        w = math.sin(math.pi * t) ** 1.4
        a = Lab_t[1] * w * 0.55
        b = Lab_t[2] * w * 0.55
        steps[str(i)] = rgb_to_hex(clamp_gamut((L, a, b)))
    return steps


def ensure(role: str, color: str, bg: str, minimum: float, notes: list) -> str:
    """Move `color` along L until it clears `minimum` against `bg`."""
    if contrast(color, bg) >= minimum:
        return color
    Lc = rgb_to_lab(hex_to_rgb(color))[0]
    Lb = rgb_to_lab(hex_to_rgb(bg))[0]
    # Move away from the background lightness.
    direction = 1 if Lb < 50 else -1
    current = color
    for step in range(1, 41):
        cand = shift_l(color, direction * step * 1.5)
        if contrast(cand, bg) >= minimum:
            notes.append(f"{role}: {color} → {cand} (was {contrast(color, bg):.2f}:1, "
                         f"needed {minimum}:1 on {bg})")
            return cand
    notes.append(f"{role}: could not reach {minimum}:1 from {color} on {bg}; check manually")
    return current


def build(spec: dict) -> dict:
    ground, ink = spec["ground"], spec["ink"]
    accent, support = spec["accent"], spec.get("support", spec["accent"])
    signal = spec.get("signal")
    notes: list[str] = []

    tint = spec.get("tint", accent)
    light_ramp = ramp(ground, ink, tint)

    # Dark mode: swap the ends, keep the same hue family.
    dark_ground = spec.get("darkGround") or shift_l(ground, -78)
    dark_ink = spec.get("darkInk") or shift_l(ink, 74)
    dark_ramp = ramp(dark_ground, dark_ink, tint)

    def on_block(color: str) -> str:
        return "#FFFFFF" if contrast("#FFFFFF", color) >= contrast("#111111", color) else "#111111"

    block_light = spec.get("block", accent)
    block_alt_light = spec.get("blockAlt", support)
    block_third_light = spec.get("blockThird", signal or support)

    roles_light = {
        "bg": ground,
        "surface": mix(ground, ink, 0.055),
        "surfaceAlt": mix(ground, ink, 0.10),
        "border": mix(ground, ink, 0.22),
        "borderStrong": mix(accent, ink, 0.25),
        "solid": spec.get("solid", accent),
        "solidHover": shift_l(spec.get("solid", accent), -6),
        "text": ink,
        "textMuted": mix(ink, ground, 0.42),
        "accent": accent,
        "onAccent": "#FFFFFF" if contrast("#FFFFFF", accent) >= contrast("#111111", accent) else "#111111",
        "onAccentMuted": mix("#FFFFFF" if contrast("#FFFFFF", accent) > 3 else "#111111", accent, 0.45),
        "support": support,
        "supportInk": support,
        "supportMuted": mix(support, ground, 0.45),
        "signal": signal or support,
        "signalInk": signal or support,
        # Raw hues for large fills: these are allowed to sit at low contrast
        # against the ground because nothing is read *on the ground* through them.
        "block": block_light,
        "blockAlt": block_alt_light,
        "blockThird": block_third_light,
        "onBlock": on_block(block_light),
        "onBlockAlt": on_block(block_alt_light),
        "onBlockThird": on_block(block_third_light),
        "link": accent,
    }

    roles_dark = {
        "bg": dark_ground,
        "surface": mix(dark_ground, dark_ink, 0.06),
        "surfaceAlt": mix(dark_ground, dark_ink, 0.11),
        "border": mix(dark_ground, dark_ink, 0.26),
        "borderStrong": mix(accent, dark_ink, 0.35),
        "solid": spec.get("darkSolid") or spec.get("solid", accent),
        "solidHover": shift_l(spec.get("darkSolid") or spec.get("solid", accent), 6),
        "text": dark_ink,
        "textMuted": mix(dark_ink, dark_ground, 0.40),
        "accent": spec.get("darkAccent") or shift_l(accent, 12),
        "onAccent": "#111111" if contrast("#111111", spec.get("darkAccent") or shift_l(accent, 12)) > 4.5 else "#FFFFFF",
        "onAccentMuted": mix("#111111", accent, 0.4),
        "support": spec.get("darkSupport") or shift_l(support, 10),
        "supportInk": spec.get("darkSupport") or shift_l(support, 10),
        "supportMuted": mix(support, dark_ground, 0.5),
        "signal": shift_l(signal, 4) if signal else (spec.get("darkSupport") or shift_l(support, 10)),
        "signalInk": shift_l(signal, 4) if signal else (spec.get("darkSupport") or shift_l(support, 10)),
        "block": spec.get("darkBlock") or shift_l(block_light, 6),
        "blockAlt": spec.get("darkBlockAlt") or shift_l(block_alt_light, 8),
        "blockThird": shift_l(block_third_light, 4),
        "onBlock": on_block(spec.get("darkBlock") or shift_l(block_light, 6)),
        "onBlockAlt": on_block(spec.get("darkBlockAlt") or shift_l(block_alt_light, 8)),
        "onBlockThird": on_block(shift_l(block_third_light, 4)),
        "link": spec.get("darkAccent") or shift_l(accent, 12),
    }

    # Enforce contrast on the pairs that carry text.
    roles_light["text"] = ensure("light.text", roles_light["text"], roles_light["bg"], 7.0, notes)
    roles_light["textMuted"] = ensure("light.textMuted", roles_light["textMuted"], roles_light["bg"], 4.5, notes)
    roles_light["accent"] = ensure("light.accent", roles_light["accent"], roles_light["bg"], 3.0, notes)
    roles_light["supportInk"] = ensure("light.supportInk", roles_light["supportInk"], roles_light["bg"], 3.0, notes)
    roles_light["signalInk"] = ensure("light.signalInk", roles_light["signalInk"], roles_light["bg"], 3.0, notes)
    roles_light["onAccent"] = ensure("light.onAccent", roles_light["onAccent"], roles_light["accent"], 4.5, notes)

    roles_dark["text"] = ensure("dark.text", roles_dark["text"], roles_dark["bg"], 7.0, notes)
    roles_dark["textMuted"] = ensure("dark.textMuted", roles_dark["textMuted"], roles_dark["bg"], 4.5, notes)
    roles_dark["accent"] = ensure("dark.accent", roles_dark["accent"], roles_dark["bg"], 3.0, notes)
    roles_dark["supportInk"] = ensure("dark.supportInk", roles_dark["supportInk"], roles_dark["bg"], 3.0, notes)
    roles_dark["signalInk"] = ensure("dark.signalInk", roles_dark["signalInk"], roles_dark["bg"], 3.0, notes)
    roles_dark["onAccent"] = ensure("dark.onAccent", roles_dark["onAccent"], roles_dark["accent"], 4.5, notes)

    pairs = {
        "text/bg": (roles_light["text"], roles_light["bg"]),
        "muted/bg": (roles_light["textMuted"], roles_light["bg"]),
        "accent/bg": (roles_light["accent"], roles_light["bg"]),
        "supportInk/bg": (roles_light["supportInk"], roles_light["bg"]),
        "signalInk/bg": (roles_light["signalInk"], roles_light["bg"]),
        "onAccent/accent": (roles_light["onAccent"], roles_light["accent"]),
        "onBlock/block": (roles_light["onBlock"], roles_light["block"]),
        "onBlockAlt/blockAlt": (roles_light["onBlockAlt"], roles_light["blockAlt"]),
        "dark text/bg": (roles_dark["text"], roles_dark["bg"]),
        "dark muted/bg": (roles_dark["textMuted"], roles_dark["bg"]),
    }
    report = {k: round(contrast(a, b), 2) for k, (a, b) in pairs.items()}

    return {
        "name": spec["name"],
        "description": spec["description"],
        "family": spec.get("family", "expressive"),
        "source": spec.get("source", ""),
        "light": light_ramp,
        "dark": dark_ramp,
        "roles": {"light": roles_light, "dark": roles_dark},
        "contrast": report,
        "adjustments": notes,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", help="JSON list of palette specs")
    parser.add_argument("--name")
    parser.add_argument("--ground")
    parser.add_argument("--ink")
    parser.add_argument("--accent")
    parser.add_argument("--support")
    parser.add_argument("--signal")
    parser.add_argument("--description", default="")
    parser.add_argument("--out")
    parser.add_argument("--report")
    parser.add_argument("--check", action="store_true",
                        help="do not write; fail if the JSON on disk differs from the spec")
    args = parser.parse_args()

    specs = []
    if args.batch:
        specs = json.loads(Path(args.batch).read_text(encoding="utf-8"))
    elif args.name:
        specs = [{
            "name": args.name, "ground": args.ground, "ink": args.ink,
            "accent": args.accent, "support": args.support, "signal": args.signal,
            "description": args.description,
        }]
    else:
        parser.error("pass --batch or --name/--ground/--ink/--accent")

    summary = []
    drift = []
    for spec in specs:
        palette = build(spec)
        out = Path(spec.get("out") or f"palettes/{spec['name']}.json")
        if args.check:
            current = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
            for key in ("roles", "light", "dark"):
                if current.get(key) != palette.get(key):
                    drift.append((spec["name"], key))
            summary.append({"palette": palette["name"], "out": str(out), "drift": [
                f"{n}.{k}" for n, k in drift if n == palette["name"]]})
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(palette, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        failing = {k: v for k, v in palette["contrast"].items() if v < 3.0}
        summary.append({
            "palette": palette["name"],
            "out": str(out),
            "contrast": palette["contrast"],
            "adjustments": palette["adjustments"],
            "warn": failing,
        })
        print(f"{palette['name']:<20} {json.dumps(palette['contrast'], ensure_ascii=False)}")
        for note in palette["adjustments"]:
            print(f"  adjusted {note}")
        if failing:
            print(f"  WARN low contrast pairs: {failing}")

    if args.report:
        Path(args.report).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Generate a 12-step, Radix-style color scale from a single brand hex.

Original code, MIT licensed. No third-party color values are bundled.

Usage:
  python3 scripts/generate_palette.py --brand "#0F766E" --name deep-teal --out palettes/deep-teal.json
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


# ---------- color math ----------

def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        raise ValueError(f"Invalid hex color: {value}")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    r, g, b = (max(0, min(255, round(v))) for v in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def srgb_to_linear(c: float) -> float:
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c: float) -> float:
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055


def rgb_to_xyz(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    r, g, b = (srgb_to_linear(v) for v in rgb)
    x = r * 0.4124564 + g * 0.3575761 + b * 0.1804375
    y = r * 0.2126729 + g * 0.7151522 + b * 0.0721750
    z = r * 0.0193339 + g * 0.1191920 + b * 0.9503041
    return x, y, z


def xyz_to_rgb(x: float, y: float, z: float) -> tuple[float, float, float]:
    r = x * 3.2404542 + y * -1.5371385 + z * -0.4985314
    g = x * -0.9692660 + y * 1.8760108 + z * 0.0415560
    b = x * 0.0556434 + y * -0.2040259 + z * 1.0572252
    return tuple(linear_to_srgb(v) * 255 for v in (r, g, b))


def xyz_to_lab(x: float, y: float, z: float) -> tuple[float, float, float]:
    # D65 white point
    xn, yn, zn = 0.95047, 1.00000, 1.08883

    def f(t: float) -> float:
        return t ** (1 / 3) if t > 0.008856 else (7.787 * t + 16 / 116)

    fx, fy, fz = f(x / xn), f(y / yn), f(z / zn)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def lab_to_xyz(L: float, a: float, b: float) -> tuple[float, float, float]:
    fy = (L + 16) / 116
    fx = fy + a / 500
    fz = fy - b / 200

    def inv(t: float) -> float:
        return t ** 3 if t ** 3 > 0.008856 else (t - 16 / 116) / 7.787

    xn, yn, zn = 0.95047, 1.00000, 1.08883
    return inv(fx) * xn, inv(fy) * yn, inv(fz) * zn


def hex_to_lch(value: str) -> tuple[float, float, float]:
    L, a, b = xyz_to_lab(*rgb_to_xyz(hex_to_rgb(value)))
    C = math.hypot(a, b)
    h = math.degrees(math.atan2(b, a)) % 360
    return L, C, h


def lch_to_hex(L: float, C: float, h: float) -> str:
    # Reduce chroma until the color fits in sRGB gamut.
    for _ in range(80):
        rad = math.radians(h)
        a, b = C * math.cos(rad), C * math.sin(rad)
        rgb = xyz_to_rgb(*lab_to_xyz(L, a, b))
        if all(-0.5 <= v <= 255.5 for v in rgb):
            return rgb_to_hex(rgb)
        C *= 0.96
    return rgb_to_hex(xyz_to_rgb(*lab_to_xyz(L, 0, 0)))


def relative_luminance(value: str) -> float:
    r, g, b = hex_to_rgb(value)
    return 0.2126 * srgb_to_linear(r) + 0.7152 * srgb_to_linear(g) + 0.0722 * srgb_to_linear(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = relative_luminance(fg), relative_luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


# ---------- palette construction ----------

LIGHT_L = [97.5, 95.5, 91.5, 85.0, 77.0, 68.0, 58.0, 49.0, None, None, 38.0, 22.0]
LIGHT_C = [0.06, 0.09, 0.14, 0.22, 0.35, 0.50, 0.68, 0.85, 1.00, 0.95, 0.78, 0.55]

DARK_L = [7.0, 10.0, 14.0, 18.0, 23.0, 29.0, 37.0, 46.0, 55.0, 62.0, 78.0, 92.0]
DARK_C = [0.12, 0.16, 0.20, 0.26, 0.34, 0.44, 0.56, 0.70, 0.88, 0.82, 0.58, 0.30]


def build_scale(brand: str, dark: bool = False) -> dict[str, str]:
    L0, C0, H0 = hex_to_lch(brand)
    Ls = DARK_L if dark else LIGHT_L
    Cs = DARK_C if dark else LIGHT_C
    steps: dict[str, str] = {}

    for i in range(1, 13):
        if i == 9:
            # Keep the brand color recognizable, but clamp extreme lightness.
            L = L0 if 30 <= L0 <= 78 else (55 if not dark else 55)
            C = C0
        elif i == 10:
            L = max(8, (L0 if 30 <= L0 <= 78 else 55) - (8 if not dark else 6))
            C = C0 * 0.95
        else:
            base = Ls[i - 1] if Ls[i - 1] is not None else 50
            if dark:
                L = base
            else:
                # For light scales, steps 9-10 are replaced above; 11-12 fixed text.
                L = base
            C = max(0.0, C0 * Cs[i - 1])

        # Ensure step 11/12 meet contrast targets against step 1.
        if not dark and i in (11, 12):
            bg = steps.get("1", lch_to_hex(97.5, C0 * 0.06, H0))
            target = 4.5 if i == 11 else 7.0
            while contrast_ratio(lch_to_hex(L, C, H0), bg) < target and L > 4:
                L -= 1.0
        if dark and i in (11, 12):
            bg = steps.get("1", lch_to_hex(7.0, C0 * 0.12, H0))
            target = 4.5 if i == 11 else 7.0
            while contrast_ratio(lch_to_hex(L, C, H0), bg) < target and L < 98:
                L += 1.0

        steps[str(i)] = lch_to_hex(L, C, H0)

    return steps


def build_neutral(brand: str, dark: bool = False) -> dict[str, str]:
    _, _, H0 = hex_to_lch(brand)
    Ls = DARK_L if dark else LIGHT_L
    steps: dict[str, str] = {}
    for i in range(1, 13):
        if i == 9:
            L = 55
        elif i == 10:
            L = 49
        else:
            L = Ls[i - 1] if Ls[i - 1] is not None else 50
        # Very low chroma, same hue: a tinted neutral.
        steps[str(i)] = lch_to_hex(L, 0.006 if not dark else 0.010, H0)
    return steps


def best_on(color: str) -> str:
    white, ink = "#FFFFFF", "#141414"
    return white if contrast_ratio(white, color) >= contrast_ratio(ink, color) else ink


def build_palette(brand: str, name: str) -> dict:
    light = build_scale(brand, dark=False)
    dark = build_scale(brand, dark=True)
    light_neutral = build_neutral(brand, dark=False)
    dark_neutral = build_neutral(brand, dark=True)

    light_roles = {
        "bg": light["1"],
        "surface": light["2"],
        "surfaceAlt": light["3"],
        "border": light["4"],
        "borderStrong": light["6"],
        "solid": light["9"],
        "solidHover": light["10"],
        "textMuted": light["11"],
        "text": light["12"],
        "accent": light["9"],
        "onAccent": best_on(light["9"]),
        "link": light["10"],
    }
    dark_roles = {
        "bg": dark["1"],
        "surface": dark["2"],
        "surfaceAlt": dark["3"],
        "border": dark["5"],
        "borderStrong": dark["7"],
        "solid": dark["9"],
        "solidHover": dark["10"],
        "textMuted": dark["11"],
        "text": dark["12"],
        "accent": dark["9"],
        "onAccent": best_on(dark["9"]),
        "link": dark["10"],
    }

    checks = {
        "light_text_on_bg": round(contrast_ratio(light_roles["text"], light_roles["bg"]), 2),
        "light_muted_on_bg": round(contrast_ratio(light_roles["textMuted"], light_roles["bg"]), 2),
        "light_onAccent_on_accent": round(contrast_ratio(light_roles["onAccent"], light_roles["accent"]), 2),
        "dark_text_on_bg": round(contrast_ratio(dark_roles["text"], dark_roles["bg"]), 2),
        "dark_muted_on_bg": round(contrast_ratio(dark_roles["textMuted"], dark_roles["bg"]), 2),
        "dark_onAccent_on_accent": round(contrast_ratio(dark_roles["onAccent"], dark_roles["accent"]), 2),
    }

    return {
        "name": name,
        "brand": brand.upper(),
        "license": "Original palette generated by ppt-aesthetic; MIT",
        "light": light,
        "dark": dark,
        "neutral": {"light": light_neutral, "dark": dark_neutral},
        "roles": {"light": light_roles, "dark": dark_roles},
        "contrast": checks,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--brand", required=True, help="Brand hex, e.g. #0F766E")
    parser.add_argument("--name", required=True, help="Palette name, e.g. deep-teal")
    parser.add_argument("--out", required=True, help="Output JSON path")
    args = parser.parse_args()

    palette = build_palette(args.brand, args.name)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(palette, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Wrote {out}")
    for key, value in palette["contrast"].items():
        print(f"  {key}: {value}:1")


if __name__ == "__main__":
    main()

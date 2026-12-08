#!/usr/bin/env python3
"""
Duotone / riso image treatment for decks.

Usage:
  python3 scripts/duotone.py in.jpg out.png --shadows "#0078BF" --highlights "#FF6B8A"
  python3 scripts/duotone.py in.jpg out.png --shadows "#1A1A1A" --highlights "#E30613" --halftone 6
  python3 scripts/duotone.py in.jpg out.png --shadows "#0078BF" --highlights "#FF6B8A" --posterize 4 --grain 0.08

Why this exists: a two-ink image is the cheapest way to make a deck look art-directed
instead of stock-photo'd, and it is honest — it is a treatment, not a fake photograph.
The output stays a real photograph with a declared ink pair.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def srgb_to_lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lin_to_srgb(c: float) -> float:
    return c * 12.92 if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055


def build_lut(shadow: tuple[int, int, int], highlight: tuple[int, int, int]):
    """Map 0–255 luminance to the ink pair, interpolating in linear light."""
    s = [srgb_to_lin(c / 255) for c in shadow]
    h = [srgb_to_lin(c / 255) for c in highlight]
    tables = []
    for ch in range(3):
        table = []
        for i in range(256):
            t = i / 255
            # Slight ease so mid-tones keep separation instead of muddying.
            e = t ** 0.92
            v = s[ch] + (h[ch] - s[ch]) * e
            table.append(max(0, min(255, round(lin_to_srgb(v) * 255))))
        tables.append(table)
    return tables


def gradient_map(gray: Image.Image, shadow: str, highlight: str) -> Image.Image:
    r, g, b = build_lut(hex_rgb(shadow), hex_rgb(highlight))
    channels = [gray.point(t) for t in (r, g, b)]
    return Image.merge("RGB", channels)


def halftone(gray: Image.Image, shadow: str, highlight: str, cell: int) -> Image.Image:
    """Dot screen: one dot per cell, area follows the cell's mean darkness.

    Sampling at cell resolution keeps this O(cells) instead of O(pixels × cell²),
    which matters when the deck renderer calls it inline.
    """
    w, h = gray.size
    cols, rows = max(1, w // cell), max(1, h // cell)
    small = gray.resize((cols, rows), Image.BOX)
    scale = 2
    out = Image.new("RGB", (w * scale, h * scale), hex_rgb(shadow))
    draw = ImageDraw.Draw(out)
    ink = hex_rgb(highlight)
    px = small.load()
    radius_max = (cell / 2) * 1.08 * scale
    for gy in range(rows):
        for gx in range(cols):
            t = 1 - px[gx, gy] / 255.0
            if t <= 0.02:
                continue
            r = radius_max * math.sqrt(t)
            cx = (gx + 0.5) * cell * scale
            cy = (gy + 0.5) * cell * scale
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ink)
    return out.resize((w, h), Image.LANCZOS)


def ink_screen(mask: Image.Image, colour: str, cell: int) -> Image.Image:
    """One printing plate: dots whose radius follows ink coverage."""
    w, h = mask.size
    cols, rows = max(1, w // cell), max(1, h // cell)
    small = mask.resize((cols, rows), Image.BOX)
    scale = 2
    layer = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    ink = hex_rgb(colour) + (255,)
    px = small.load()
    rmax = (cell / 2) * 1.08 * scale
    for gy in range(rows):
        for gx in range(cols):
            t = px[gx, gy] / 255.0
            if t <= 0.02:
                continue
            r = rmax * math.sqrt(t)
            cx = (gx + 0.5) * cell * scale
            cy = (gy + 0.5) * cell * scale
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ink)
    return layer.resize((w, h), Image.LANCZOS)


def two_plate(gray: Image.Image, shadow: str, highlight: str,
              offset: tuple[int, int], paper: str = "", cell: int = 0) -> Image.Image:
    """Riso misregistration: two ink plates, the second one slightly off.

    A real riso print never lands both drums on the same pixel; the coloured
    fringe at every edge is the signature, so the treatment has to reproduce it
    rather than promise it in the docs.
    """
    w, h = gray.size
    shadow_mask = ImageOps.invert(gray)   # dark ink covers the shadows
    highlight_mask = gray                 # light ink covers the highlights
    if cell:
        sh = ink_screen(shadow_mask, shadow, cell)
        hi = ink_screen(highlight_mask, highlight, cell)
    else:
        sh = Image.new("RGBA", (w, h), hex_rgb(shadow) + (0,))
        sh.putalpha(shadow_mask)
        hi = Image.new("RGBA", (w, h), hex_rgb(highlight) + (0,))
        hi.putalpha(highlight_mask)

    canvas = Image.new("RGBA", (w, h), hex_rgb(paper) + (255,) if paper else (255, 255, 255, 255))
    canvas.alpha_composite(sh)
    if offset != (0, 0):
        shifted = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        shifted.paste(hi, offset)
        hi = shifted
    canvas.alpha_composite(hi)
    return canvas.convert("RGB")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--shadows", default="#1A1A1A")
    ap.add_argument("--highlights", default="#E30613")
    ap.add_argument("--halftone", type=int, default=0, help="dot pitch in px; 0 = smooth")
    ap.add_argument("--posterize", type=int, default=0, help="band the tone into N steps")
    ap.add_argument("--grain", type=float, default=0.0, help="0–0.25 noise strength")
    ap.add_argument("--contrast", type=float, default=1.06)
    ap.add_argument("--max-width", type=int, default=2200)
    ap.add_argument("--gamma", type=float, default=1.0, help=">1 darkens mid-tones, <1 lifts them")
    ap.add_argument("--paper", default="", help="composite over this paper colour (print simulation)")
    ap.add_argument("--ink", type=float, default=0.94, help="ink density when --paper is used")
    ap.add_argument("--offset", default="", help="riso misregistration in px, e.g. \"3,-2\"; empty = perfectly registered")
    ap.add_argument("--aspect", type=float, default=0.0, help="crop to this width/height before inking (0 = keep)")
    ap.add_argument("--focus", default="0.5,0.5", help="crop anchor in 0–1 image coords, e.g. \"0.35,0.4\" for a face")
    args = ap.parse_args()

    img = Image.open(args.src).convert("RGB")
    if img.width > args.max_width:
        img = img.resize((args.max_width, round(img.height * args.max_width / img.width)), Image.LANCZOS)

    if args.aspect > 0:
        fparts = args.focus.replace(" ", "").split(",")
        fx, fy = (float(fparts[0]), float(fparts[1])) if len(fparts) == 2 else (0.5, 0.5)
        fx, fy = min(1.0, max(0.0, fx)), min(1.0, max(0.0, fy))
        w, h = img.size
        if w / h > args.aspect:
            new_w = int(round(h * args.aspect))
            left = int(round((w - new_w) * fx))
            img = img.crop((left, 0, left + new_w, h))
        else:
            new_h = int(round(w / args.aspect))
            top = int(round((h - new_h) * fy))
            img = img.crop((0, top, w, top + new_h))

    gray = ImageOps.grayscale(img)
    gray = ImageOps.autocontrast(gray, cutoff=1)
    if args.gamma != 1.0:
        gray = gray.point(lambda v: max(0, min(255, round(255 * (v / 255) ** args.gamma))))
    if args.contrast != 1.0:
        gray = gray.point(lambda v: max(0, min(255, round((v - 128) * args.contrast + 128))))
    if args.posterize:
        gray = ImageOps.posterize(gray, max(1, min(8, args.posterize)))

    offset = (0, 0)
    if args.offset:
        parts = args.offset.replace(" ", "").split(",")
        if len(parts) != 2:
            ap.error("--offset must be dx,dy")
        offset = (int(parts[0]), int(parts[1]))

    if offset != (0, 0):
        out = two_plate(gray, args.shadows, args.highlights, offset, args.paper, args.halftone)
    elif args.halftone:
        out = halftone(gray, args.shadows, args.highlights, args.halftone)
    else:
        out = gradient_map(gray, args.shadows, args.highlights)

    if args.paper and offset == (0, 0):
        paper = Image.new("RGB", out.size, hex_rgb(args.paper))
        out = Image.blend(paper, out, max(0.0, min(1.0, args.ink)))

    if args.grain > 0:
        noise = Image.effect_noise(out.size, 22).convert("L")
        noise_rgb = Image.merge("RGB", (noise, noise, noise))
        out = Image.blend(out, noise_rgb, min(0.35, args.grain))

    out = out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=55, threshold=3))
    dst = Path(args.dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.suffix.lower() in (".jpg", ".jpeg"):
        # Photographs stay photographic: JPEG at 92 is ~8× smaller than PNG and
        # visually identical at slide scale. Halftone output keeps PNG (flat dots).
        out.save(dst, format="JPEG", quality=92, optimize=True, progressive=True)
    else:
        out.save(dst, format="PNG", optimize=True)
    print(f"{dst}  {out.width}×{out.height}  {args.shadows} → {args.highlights}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
Colour grade for decks that must stay in colour.

Why this exists: duotone is a strong house look, but it is wrong for subjects
whose value *is* colour — food, produce, flowers, textiles, festivals, product
colourways. Desaturating those makes the deck look designed and the subject look
dead. This script does the opposite of duotone: keep the colour, remove the
camera's colour cast, and pull several sources into one warm editorial key.

Usage:
  python3 scripts/color_grade.py in.jpg out.jpg --warm 0.18 --saturation 0.94
  python3 scripts/color_grade.py in.jpg out.jpg --aspect 1.3333 --focus "0.5,0.1"
  python3 scripts/color_grade.py in.jpg out.jpg --wb none --contrast 1.08
  python3 scripts/color_grade.py in.jpg out.jpg --min-width 1600 --aspect 1.3333

Notes:
  * `--wb auto` is a grey-world balance; it fixes fluorescent green and tungsten
    orange, but it can neutralise a deliberately warm scene. Check the result.
  * `--warm` is a small split-tone shift (warm highlights, neutral shadows).
  * `--focus` is the anchor inside the crop *slack*, not a source coordinate:
    0,0 keeps the top of the frame, 1,1 keeps the bottom.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter


def crop_to_aspect(img: Image.Image, aspect: float, focus: str) -> Image.Image:
    if aspect <= 0:
        return img
    parts = focus.replace(" ", "").split(",")
    fx, fy = (float(parts[0]), float(parts[1])) if len(parts) == 2 else (0.5, 0.5)
    fx, fy = min(1.0, max(0.0, fx)), min(1.0, max(0.0, fy))
    w, h = img.size
    if w / h > aspect:
        new_w = int(round(h * aspect))
        left = int(round((w - new_w) * fx))
        return img.crop((left, 0, left + new_w, h))
    new_h = int(round(w / aspect))
    top = int(round((h - new_h) * fy))
    return img.crop((0, top, w, top + new_h))


def grey_world(img: Image.Image) -> Image.Image:
    """Scale R/G/B so their means match; clamp hard to avoid wrecking skin."""
    r, g, b = img.split()
    means = [ch.resize((1, 1), Image.BOX).getpixel((0, 0)) for ch in (r, g, b)]
    target = sum(means) / 3
    gains = [max(0.82, min(1.18, target / max(1, m))) for m in means]
    channels = [ch.point(lambda v, k=k: max(0, min(255, round(v * k))))
                for ch, k in zip((r, g, b), gains)]
    return Image.merge("RGB", channels)


def warm_shift(img: Image.Image, amount: float) -> Image.Image:
    """Warm the highlights, leave shadows close to neutral (split tone)."""
    if abs(amount) < 1e-4:
        return img
    r, g, b = img.split()
    r = r.point(lambda v: max(0, min(255, round(v + 14 * amount * (v / 255)))))
    b = b.point(lambda v: max(0, min(255, round(v - 14 * amount * (v / 255)))))
    return Image.merge("RGB", (r, g, b))


def tone(img: Image.Image, contrast: float, gamma: float) -> Image.Image:
    def curve(v: int) -> int:
        x = v / 255
        if gamma != 1.0:
            x = x ** gamma
        x = (x - 0.5) * contrast + 0.5
        # Gentle S-curve: keep highlights from clipping on white plates.
        x = x + 0.06 * (x - x * x) * (1 if x > 0.5 else -1)
        return max(0, min(255, round(x * 255)))
    lut = [curve(i) for i in range(256)]
    return img.point(lut * 3)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--wb", choices=["auto", "none"], default="auto")
    ap.add_argument("--warm", type=float, default=0.15, help="-1 cool … +1 warm")
    ap.add_argument("--saturation", type=float, default=0.95)
    ap.add_argument("--contrast", type=float, default=1.05)
    ap.add_argument("--gamma", type=float, default=1.0)
    ap.add_argument("--grain", type=float, default=0.0, help="0–0.12, for print feel")
    ap.add_argument("--max-width", type=int, default=2200)
    ap.add_argument("--min-width", type=int, default=0, help="upscale to this width with Lanczos before grading")
    ap.add_argument("--aspect", type=float, default=0.0)
    ap.add_argument("--focus", default="0.5,0.5")
    args = ap.parse_args()

    img = Image.open(args.src).convert("RGB")
    if img.width > args.max_width:
        img = img.resize((args.max_width, round(img.height * args.max_width / img.width)), Image.LANCZOS)
    elif args.min_width and img.width < args.min_width:
        img = img.resize((args.min_width, round(img.height * args.min_width / img.width)), Image.LANCZOS)
    img = crop_to_aspect(img, args.aspect, args.focus)

    if args.wb == "auto":
        img = grey_world(img)
    img = warm_shift(img, args.warm)
    img = tone(img, args.contrast, args.gamma)
    if abs(args.saturation - 1.0) > 1e-4:
        img = ImageEnhance.Color(img).enhance(args.saturation)

    if args.grain > 0:
        noise = Image.effect_noise(img.size, 14).convert("L")
        noise_rgb = Image.merge("RGB", (noise, noise, noise))
        img = Image.blend(img, noise_rgb, min(0.12, args.grain))

    img = img.filter(ImageFilter.UnsharpMask(radius=1.1, percent=45, threshold=3))
    dst = Path(args.dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst, quality=92, optimize=True, progressive=True)
    print(f"{dst}  {img.width}×{img.height}  warm={args.warm} sat={args.saturation}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

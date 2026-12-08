#!/usr/bin/env python3
"""Procedural textures for tests and demos — zero third-party rights.

The package used to carry paper/concrete photographs of unknown origin. They
were replaced by these generators so the shipped assets have a provenance that
can actually be stated: generated here, from noise, with a fixed seed.

Usage:
    python3 scripts/make_texture.py paper assets/paper-tooth.jpg
    python3 scripts/make_texture.py concrete /tmp/concrete.jpg
"""
from __future__ import annotations

import sys

import numpy as np
from PIL import Image, ImageFilter


def _normalised(a: np.ndarray) -> np.ndarray:
    lo, hi = float(a.min()), float(a.max())
    return (a - lo) / (hi - lo + 1e-6)


def paper(width: int = 1881, height: int = 1254, seed: int = 11) -> Image.Image:
    """Cold-press paper: low-frequency cloudiness plus fine fibre noise."""
    rng = np.random.default_rng(seed)
    coarse = rng.normal(0, 1, (24, 36)).astype(np.float32)
    coarse_img = Image.fromarray((_normalised(coarse) * 255).astype(np.uint8)).resize(
        (width, height), Image.BICUBIC
    )
    cloud = np.asarray(coarse_img, dtype=np.float32) / 255

    fibre = rng.normal(0, 1, (height, width)).astype(np.float32)
    fibre_img = Image.fromarray((_normalised(fibre) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(0.6)
    )
    grain = np.asarray(fibre_img, dtype=np.float32) / 255

    value = np.clip(0.90 + 0.05 * (cloud - 0.5) + 0.06 * (grain - 0.5), 0, 1)
    rgb = np.stack([value, value * 0.985, value * 0.955], axis=-1)
    return Image.fromarray((rgb * 255).astype(np.uint8))


def concrete(width: int = 1254, height: int = 1881, seed: int = 7) -> Image.Image:
    """Cast concrete: fBm blotches, formwork lines, directional light."""
    rng = np.random.default_rng(seed)

    def fbm(octaves: int = 6, persistence: float = 0.55) -> np.ndarray:
        out = np.zeros((height, width), dtype=np.float32)
        amp, total = 1.0, 0.0
        for o in range(octaves):
            gh = max(2, height // (2 ** (octaves - o)))
            gw = max(2, width // (2 ** (octaves - o)))
            base = rng.normal(0, 1, (gh, gw)).astype(np.float32)
            img = Image.fromarray((_normalised(base) * 255).astype(np.uint8)).resize(
                (width, height), Image.BICUBIC
            )
            out += amp * np.asarray(img, dtype=np.float32) / 255
            total += amp
            amp *= persistence
        return out / total

    base = fbm()
    grain = rng.normal(0, 0.06, (height, width)).astype(np.float32)
    yy = np.arange(height).reshape(-1, 1)
    lines = 0.03 * np.sin(yy / 34.0) * np.ones((1, width), dtype=np.float32)
    texture = np.clip(0.55 + 0.55 * (base - 0.5) + grain + lines, 0, 1)

    xx = np.arange(width).reshape(1, -1)
    light = np.clip(0.85 + 0.25 * (xx / width) - 0.15 * (yy / height), 0, 1.2)
    value = np.clip(texture * light, 0, 1)
    rgb = np.stack([value * 0.98, value * 0.97, value * 0.94], axis=-1)
    return Image.fromarray((rgb * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.4))


def main() -> int:
    kind = (sys.argv[1] if len(sys.argv) > 1 else "paper").lower()
    out = sys.argv[2] if len(sys.argv) > 2 else f"{kind}.jpg"
    image = paper() if kind == "paper" else concrete()
    image.save(out, quality=92, optimize=True, progressive=True)
    print(f"{out}  {image.width}×{image.height}  procedural/{kind}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

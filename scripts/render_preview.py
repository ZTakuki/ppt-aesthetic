#!/usr/bin/env python3
"""
Render a PPTX to PNGs and a contact sheet.

Requires: LibreOffice (`soffice`) and `pdftoppm` (poppler-utils), Pillow.

Usage:
  python3 scripts/render_preview.py deck.pptx preview/
  python3 scripts/render_preview.py deck.pptx preview/ --width 1800 --cols 3
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(cmd)}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )


def find_soffice() -> str:
    for name in ("soffice", "libreoffice"):
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError("LibreOffice not found. Install libreoffice or add soffice to PATH.")


def find_pdftoppm() -> str:
    path = shutil.which("pdftoppm")
    if not path:
        raise RuntimeError("pdftoppm not found. Install poppler-utils.")
    return path


def render_pdf(pptx: Path, outdir: Path) -> Path:
    soffice = find_soffice()
    outdir.mkdir(parents=True, exist_ok=True)
    # A stale PDF from an earlier build makes LibreOffice skip conversion and
    # leaves pdftoppm with nothing to rasterise.
    for old in outdir.glob("*.pdf"):
        old.unlink()
    run([
        soffice,
        "--headless",
        "--convert-to", "pdf",
        "--outdir", str(outdir),
        str(pptx),
    ])
    pdf = outdir / (pptx.stem + ".pdf")
    if not pdf.exists():
        # Some LibreOffice versions write a sanitized name; pick the newest PDF.
        pdfs = sorted(outdir.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not pdfs:
            raise RuntimeError("LibreOffice did not produce a PDF.")
        pdf = pdfs[0]
    return pdf


def render_pngs(pdf: Path, outdir: Path, width: int) -> list[Path]:
    pdftoppm = find_pdftoppm()
    # Remove stale PNGs from a previous render; otherwise a shorter deck keeps
    # orphaned pages and the contact sheet silently includes them.
    stale = set(outdir.glob("slide-*.png")) | set(outdir.glob("slide*.png"))
    for old in sorted(stale):
        old.unlink()
    prefix = outdir / "slide"
    run([
        pdftoppm,
        "-png",
        "-scale-to-x", str(width),
        "-scale-to-y", "-1",
        str(pdf),
        str(prefix),
    ])
    files = sorted(outdir.glob("slide-*.png"))
    if not files:
        files = sorted(outdir.glob("slide*.png"))
    if not files:
        raise RuntimeError("pdftoppm did not produce PNGs.")
    # Normalize names to slide-01.png.
    normalized: list[Path] = []
    for i, f in enumerate(files, start=1):
        target = outdir / f"slide-{i:02d}.png"
        if f != target:
            f.replace(target)
        normalized.append(target)
    return normalized


def make_contact_sheet(images: list[Path], out: Path, cols: int = 3) -> None:
    if not images:
        return
    thumb_w = 480
    thumb_h = 270
    gap = 18
    label_h = 22
    rows = (len(images) + cols - 1) // cols
    width = cols * thumb_w + (cols + 1) * gap
    height = rows * (thumb_h + label_h) + (rows + 1) * gap

    sheet = Image.new("RGB", (width, height), (233, 231, 226))
    draw = ImageDraw.Draw(sheet)

    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 14)
    except Exception:
        font = ImageFont.load_default()

    for i, path in enumerate(images):
        r, c = divmod(i, cols)
        x = gap + c * (thumb_w + gap)
        y = gap + r * (thumb_h + label_h + gap)
        with Image.open(path) as im:
            im = im.convert("RGB")
            im.thumbnail((thumb_w, thumb_h), Image.LANCZOS)
            # Center on a white card.
            card = Image.new("RGB", (thumb_w, thumb_h), (255, 255, 255))
            card.paste(im, ((thumb_w - im.width) // 2, (thumb_h - im.height) // 2))
            sheet.paste(card, (x, y))
        draw.text((x, y + thumb_h + 4), f"{i + 1:02d}", fill=(90, 90, 90), font=font)

    sheet.save(out, quality=92)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx", help="Input .pptx")
    parser.add_argument("outdir", help="Output directory")
    parser.add_argument("--width", type=int, default=1600, help="PNG width in pixels")
    parser.add_argument("--cols", type=int, default=3, help="Contact sheet columns")
    args = parser.parse_args()

    pptx = Path(args.pptx).resolve()
    outdir = Path(args.outdir).resolve()
    if not pptx.exists():
        raise SystemExit(f"Not found: {pptx}")

    pdf = render_pdf(pptx, outdir)
    images = render_pngs(pdf, outdir, args.width)
    contact = outdir / "contact-sheet.jpg"
    make_contact_sheet(images, contact, cols=args.cols)

    manifest = {
        "source": str(pptx),
        "pdf": str(pdf),
        "slides": len(images),
        "images": [str(p) for p in images],
        "contact_sheet": str(contact),
    }
    (outdir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"Rendered {len(images)} slides to {outdir}")
    print(f"Contact sheet: {contact}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

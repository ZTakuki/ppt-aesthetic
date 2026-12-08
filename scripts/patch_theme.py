#!/usr/bin/env python3
"""
Patch a PPTX theme so PowerPoint's theme colors and fonts match the deck palette.

Why: most generators write explicit RGB on every shape, but the file's theme still
shows Office default blue. Anyone editing the deck then gets the wrong colors.

Usage:
  python3 scripts/patch_theme.py deck.pptx palettes/editorial-ink.json \
      --heading "Noto Sans CJK SC" --body "Noto Sans CJK SC"
"""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

ET.register_namespace("a", NS_A)
ET.register_namespace("p", NS_P)
ET.register_namespace("r", NS_R)


def qn(tag: str) -> str:
    return f"{{{NS_A}}}{tag}"


def replace_color(parent, tag: str, value: str | None) -> None:
    if not value:
        return
    child = parent.find(qn(tag))
    if child is None:
        return
    for sub in list(child):
        child.remove(sub)
    ET.SubElement(child, qn("srgbClr"), {"val": value.lstrip("#").upper()})


def set_font(parent, tag: str, typeface: str) -> None:
    node = parent.find(qn(tag))
    if node is None:
        node = ET.SubElement(parent, qn(tag))
    node.set("typeface", typeface)


def patch(pptx: Path, palette_path: Path, heading: str, body: str) -> None:
    palette = json.loads(palette_path.read_text(encoding="utf-8"))
    light = palette["roles"]["light"]
    dark = palette["roles"]["dark"]
    steps = palette["light"]

    mapping = {
        "dk1": light["text"],
        "lt1": light["bg"],
        "dk2": dark["text"],
        "lt2": dark["bg"],
        "accent1": light["accent"],
        "accent2": light["textMuted"],
        "accent3": light["borderStrong"],
        "accent4": dark["accent"],
        "accent5": steps["7"],
        "accent6": steps["8"],
        "hlink": light["link"],
        "folHlink": light["link"],
    }

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        with zipfile.ZipFile(pptx) as zin:
            zin.extractall(tmp_path)
            names = zin.namelist()

        theme_files = sorted((tmp_path / "ppt" / "theme").glob("theme*.xml"))
        if not theme_files:
            raise RuntimeError("No theme XML found in pptx.")

        for theme_file in theme_files:
            tree = ET.parse(theme_file)
            root = tree.getroot()
            clr = root.find(f".//{qn('clrScheme')}")
            if clr is not None:
                for tag, value in mapping.items():
                    replace_color(clr, tag, value)

            font_scheme = root.find(f".//{qn('fontScheme')}")
            if font_scheme is not None:
                major = font_scheme.find(qn("majorFont"))
                minor = font_scheme.find(qn("minorFont"))
                if major is not None:
                    set_font(major, "latin", heading)
                    set_font(major, "ea", heading)
                if minor is not None:
                    set_font(minor, "latin", body)
                    set_font(minor, "ea", body)

            theme_el = root if root.tag == qn("theme") else root.find(qn("theme"))
            if theme_el is not None:
                theme_el.set("name", f"ppt-aesthetic-{palette.get('name', 'theme')}")

            tree.write(theme_file, encoding="UTF-8", xml_declaration=True)

        # Rewrite the zip.
        backup = pptx.with_suffix(".pptx.bak")
        shutil.copy2(pptx, backup)
        try:
            with zipfile.ZipFile(pptx, "w", zipfile.ZIP_DEFLATED) as zout:
                for name in names:
                    zout.write(tmp_path / name, name)
            backup.unlink()
        except Exception:
            shutil.move(backup, pptx)
            raise


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx")
    parser.add_argument("palette")
    parser.add_argument("--heading", default="Noto Sans CJK SC")
    parser.add_argument("--body", default="Noto Sans CJK SC")
    args = parser.parse_args()

    patch(Path(args.pptx), Path(args.palette), args.heading, args.body)
    print(f"Patched theme: {args.pptx}")


if __name__ == "__main__":
    main()

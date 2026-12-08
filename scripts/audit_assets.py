#!/usr/bin/env python3
"""Audit the *asset strategy* of a deck — what kinds of material it is built
from, and whether that material is legally usable.

Why this exists: after v2.6 fixed page geometry, the next way two decks still
look alike is that they are made of the same stuff — every deck is type plus a
hairline, or every deck is one stock photo per page. Content homogeneity is
partly an asset problem. This script measures the asset mix and enforces the
licence half of the contract that `references/asset-sources.md` describes.

What it reads
  spec.json   declared material: imageBrief.sourceType / license / credit /
              disclosure, plus the page types that imply an asset class
  deck.pptx   what actually landed on the page: raster media, native charts,
              freeform linework, tables, oversized type, flat colour fields

Findings
  ASSET_STARVED            no asset class at all on a deck long enough to need one
  ASSET_MONOTONY           one class carries the whole deck
  ASSET_RECIPE_COLLISION   a batch shares one asset recipe
  LICENCE_MISSING          a licensed / public-domain / editorial image has no
                           license or credit recorded
  AI_UNDISCLOSED           an ai-concept image has no disclosure line
  PLACEHOLDER_SHIPPED      a placeholder image is still in the deck

Usage:
  python3 scripts/audit_assets.py spec.json [more.json ...]
  python3 scripts/audit_assets.py deck.pptx [more.pptx ...]
  python3 scripts/audit_assets.py specs/*.json --json out.json
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

# Which page types imply which asset class. This is the deck's *declared*
# recipe; the pptx pass measures the realised one.
TYPE_CLASS = {
    "image": "photo",
    "chart": "chart",
    "linework": "linework",
    "table": "table",
    "ledger": "table",
    "matrix": "diagram",
    "timeline": "diagram",
    "stage": "object",
    "poster": "colour-field",
    "display": "type-only",
    "cover-type": "type-only",
    "zine": "colour-field",
    "panel": "colour-field",
}

# A recipe is the set of classes a deck uses. Two decks with the same recipe
# are built from the same parts even when their page types differ.
CLASSES = ["photo", "chart", "linework", "table", "diagram", "object",
           "colour-field", "type-only"]

EMU_IN = 914400.0


def inches(v) -> float:
    try:
        return float(v) / EMU_IN
    except Exception:
        return 0.0


LICENCE_REQUIRED = {"licensed", "public-domain", "editorial"}
AI_TYPES = {"ai-concept"}


def spec_recipe(spec: dict) -> dict:
    """Declared asset classes + every image brief in the spec."""
    classes: set[str] = set()
    briefs: list[dict] = []
    slides = spec.get("slides", [])
    for slide in slides:
        t = slide.get("type", "")
        if t in TYPE_CLASS:
            classes.add(TYPE_CLASS[t])
        for key in ("imageBrief", "image"):
            b = slide.get(key)
            if isinstance(b, dict):
                briefs.append({"page": slides.index(slide) + 1, "field": key, **b})
        # an image can also sit inside a side panel or a cover
        for side in ("left", "right"):
            s = slide.get(side)
            if isinstance(s, dict) and isinstance(s.get("imageBrief"), dict):
                briefs.append({"page": slides.index(slide) + 1, "field": f"{side}.imageBrief",
                               **s["imageBrief"]})
    return {"classes": sorted(classes), "briefs": briefs, "pages": len(slides)}


def pptx_recipe(path: Path) -> dict:
    """Realised asset classes, measured from the file itself."""
    classes: set[str] = set()
    media = charts = 0
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
        media = len([n for n in names
                     if n.startswith("ppt/media/") and not n.endswith("/")])
        charts = len([n for n in names
                      if n.startswith("ppt/charts/chart") and not n.endswith("/")])
    except Exception:
        return {"classes": [], "media": 0, "charts": 0, "pages": 0, "error": "unreadable"}

    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    prs = Presentation(str(path))
    pages = len(prs.slides)
    for slide in prs.slides:
        for shape in slide.shapes:
            st = shape.shape_type
            if st == MSO_SHAPE_TYPE.PICTURE:
                classes.add("photo")
            elif getattr(shape, "has_chart", False):
                classes.add("chart")
            elif getattr(shape, "has_table", False):
                classes.add("table")
            elif st == MSO_SHAPE_TYPE.FREEFORM:
                classes.add("linework")
            elif st == MSO_SHAPE_TYPE.AUTO_SHAPE:
                # A hairline is linework; a big filled block is a colour field.
                thin = min(inches(shape.width), inches(shape.height)) < 0.12
                classes.add("linework" if thin else "colour-field")
            if shape.has_text_frame:
                sizes = [r.font.size.pt for p in shape.text_frame.paragraphs
                         for r in p.runs if r.font.size]
                if sizes and max(sizes) >= 54:
                    classes.add("type-only")
    if media:
        classes.add("photo")
    if charts:
        classes.add("chart")
    return {"classes": sorted(classes), "media": media, "charts": charts, "pages": pages}


def audit_one(path: Path) -> dict:
    findings: list[dict] = []
    if path.suffix.lower() == ".json":
        spec = json.loads(path.read_text(encoding="utf-8"))
        recipe = spec_recipe(spec)
        classes, pages = recipe["classes"], recipe["pages"]
        for b in recipe["briefs"]:
            page = b.get("page")
            st = b.get("sourceType", "")
            if st in LICENCE_REQUIRED and not (b.get("license") and b.get("credit")):
                findings.append({"code": "LICENCE_MISSING", "severity": "high", "page": page,
                                 "detail": f"第 {page} 页图片声明为 {st}，但缺 license 或 credit。"})
            if st in AI_TYPES and not b.get("disclosure"):
                findings.append({"code": "AI_UNDISCLOSED", "severity": "high", "page": page,
                                 "detail": f"第 {page} 页是 AI 生成图，未写 disclosure。"})
            if st == "placeholder":
                findings.append({"code": "PLACEHOLDER_SHIPPED", "severity": "high", "page": page,
                                 "detail": f"第 {page} 页仍是占位图，交付前必须替换。"})
            if not b.get("alt"):
                findings.append({"code": "ALT_MISSING", "severity": "medium", "page": page,
                                 "detail": f"第 {page} 页图片没有 alt 文本。"})
    else:
        recipe = pptx_recipe(path)
        classes, pages = recipe["classes"], recipe["pages"]

    # Class-level findings apply to both readings.
    real = [c for c in classes if c != "type-only"]
    if pages >= 5 and not real:
        findings.append({"code": "ASSET_STARVED", "severity": "medium",
                         "detail": f"{pages} 页只有文字和线条：没有任何图表、图片、表格或图形，"
                                   "观感会退化成纯文字稿。"})
    elif pages >= 5 and len(real) == 1:
        findings.append({"code": "ASSET_MONOTONY", "severity": "medium",
                         "detail": f"整份 deck 只有一类素材（{real[0]}）：换一类材料（图表 / 线稿 / "
                                   "图片 / 表格）比换配色更能拉开差距。"})

    return {"path": str(path), "pages": pages, "classes": classes,
            "recipe": "-".join(classes) or "none", "findings": findings,
            "pass": not any(f["severity"] == "high" for f in findings)}


def audit_batch(results: list[dict]) -> list[dict]:
    out: list[dict] = []
    recipes: dict[str, list[str]] = {}
    for r in results:
        recipes.setdefault(r["recipe"], []).append(Path(r["path"]).name)
    if len(results) >= 3:
        for recipe, names in sorted(recipes.items(), key=lambda kv: -len(kv[1])):
            if recipe != "none" and len(names) > len(results) / 2:
                out.append({"code": "ASSET_RECIPE_COLLISION", "severity": "medium",
                            "detail": f"{len(names)}/{len(results)} 份 deck 用同一套素材配方"
                                      f"（{recipe}）：{', '.join(names)}。"})
    return out


def audit_group(paths: list[Path]) -> dict:
    """One deck may be given as a spec, a pptx, or both. The declared recipe
    (page types, image briefs) and the realised one (media, charts, tables)
    are merged, because a matrix built from shapes is a diagram in the spec and
    invisible in the file."""
    results = [audit_one(p) for p in paths]
    base = dict(results[0])
    classes = set()
    for r in results:
        classes.update(r["classes"])
    base["classes"] = sorted(classes)
    base["recipe"] = "-".join(base["classes"]) or "none"
    base["findings"] = [f for r in results for f in r["findings"]]
    base["pass"] = not any(f["severity"] == "high" for f in base["findings"])
    base["path"] = str(next((p for p in paths if p.suffix.lower() == ".pptx"), paths[0]))
    base["sources"] = [str(p) for p in paths]
    return base


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json")
    args = ap.parse_args(argv)

    groups: dict[str, list[Path]] = {}
    for raw in args.paths:
        p = Path(raw)
        groups.setdefault(p.stem, []).append(p)
    results = [audit_group(g) for g in groups.values()]
    batch = audit_batch(results)
    every = [f for r in results for f in r["findings"]] + batch
    high = any(f["severity"] == "high" for f in every)
    medium = any(f["severity"] == "medium" for f in every)
    verdict = "FAIL" if high else ("WARN" if medium else "PASS")
    payload = {"decks": results, "batch": batch, "verdict": verdict,
               "pass": not high}

    for r in results:
        head = "PASS" if r["pass"] else "FAIL"
        print(f"[{head}] {Path(r['path']).name}：{r['pages']} 页，素材 {r['recipe']}")
        for f in r["findings"]:
            print(f"  - {f['code']}（{f['severity']}）{f['detail']}")
    for f in batch:
        print(f"[batch] {f['code']}（{f['severity']}）{f['detail']}")

    if args.json:
        Path(args.json).write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                                   encoding="utf-8")
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

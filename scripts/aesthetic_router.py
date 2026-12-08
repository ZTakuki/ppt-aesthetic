#!/usr/bin/env python3
"""Resolve an industry + medium + tone to an executable design direction.

The atlas is a *direction layer*, not a renderer. It returns one of the
existing style.family values, an existing palette, a layout and a line system
that the builder and audits already understand.

Examples:
  python3 scripts/aesthetic_router.py --industry finance-insurance --medium deck --tone restrained
  python3 scripts/aesthetic_router.py --industry food-beverage --medium ooh --json
  python3 scripts/aesthetic_router.py --all --json
  python3 scripts/aesthetic_router.py --validate
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ATLAS_PATH = ROOT / "references" / "aesthetic-atlas.json"
SOURCES_PATH = ROOT / "references" / "aesthetic-sources-2026.json"

PAGE_TYPES = {
    "cover", "cover-type", "section", "memo", "statement", "bullets",
    "two-column", "metrics", "chart", "table", "quote", "image", "closing",
    "poster", "editorial", "timeline", "contents", "linework", "display",
    "matrix", "ledger", "stage", "panel", "zine",
}

VALID_EXECUTION = {"direct", "approximate", "conditional", "missing"}

VALID_FAMILIES = {
    "swiss-international",
    "acid-rave",
    "y2k-chrome",
    "riso-zine",
    "hyper-collage",
    "electric-brights",
    "ultraviolet-nocturne",
    "quiet-luxe",
    "editorial-mono",
    "archive-warm",
}

TONE_PREFERENCE = {
    "restrained": ["quiet-material", "editorial-modern", "swiss-rational", "civic-modern", "archive-heritage"],
    "expressive": ["signal-pop", "maximal-collage", "kinetic-type", "night-stage", "memphis-play"],
    "premium": ["quiet-material", "art-deco-heritage", "beauty-atelier"],
    "warm": ["organic-sensory", "archive-heritage", "beauty-atelier"],
    "technical": ["data-editorial", "industrial-utility", "swiss-rational"],
    "playful": ["signal-pop", "memphis-play", "kinetic-type"],
    "civic": ["civic-modern", "editorial-modern", "data-editorial"],
    "night": ["night-stage", "kinetic-type", "y2k-chrome"],
}


def load() -> tuple[dict, dict]:
    atlas = json.loads(ATLAS_PATH.read_text(encoding="utf-8"))
    sources = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    return atlas, sources


def validate_atlas(atlas: dict | None = None, sources: dict | None = None) -> list[str]:
    atlas = atlas or json.loads(ATLAS_PATH.read_text(encoding="utf-8"))
    sources = sources or json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []

    styles = {s["id"]: s for s in atlas["styles"]}
    industries = {i["id"]: i for i in atlas["industries"]}
    layouts = {x["id"] for x in atlas["layouts"]}
    lines = {x["id"] for x in atlas["line_systems"]}
    media = {x["id"] for x in atlas["media"]}
    source_ids = {x["id"] for x in sources["sources"]}
    palette_ids = {p.stem for p in (ROOT / "palettes").glob("*.json") if p.name != "_specs.json"}

    if len(styles) != atlas["counts"]["styles"]:
        errors.append(f"style count: {len(styles)} != {atlas['counts']['styles']}")
    if len(industries) != atlas["counts"]["industries"]:
        errors.append(f"industry count: {len(industries)} != {atlas['counts']['industries']}")
    if len(layouts) != atlas["counts"]["layouts"]:
        errors.append("layout count drift")
    if len(lines) != atlas["counts"]["line_systems"]:
        errors.append("line-system count drift")
    if len(media) != atlas["counts"]["media"]:
        errors.append("media count drift")
    if len(source_ids) != atlas["counts"]["sources"]:
        errors.append(f"source count: {len(source_ids)} != {atlas['counts']['sources']}")

    for layout in atlas["layouts"]:
        if layout.get("execution") not in VALID_EXECUTION:
            errors.append(f"layout {layout['id']}: invalid execution status")
        pages = layout.get("builder_pages")
        if not isinstance(pages, list):
            errors.append(f"layout {layout['id']}: builder_pages must be a list")
        else:
            unknown_pages = [x for x in pages if x not in PAGE_TYPES]
            if unknown_pages:
                errors.append(f"layout {layout['id']}: unknown page types {unknown_pages}")
        if layout.get("execution") == "direct" and not pages:
            errors.append(f"layout {layout['id']}: direct execution needs a builder page")

    for sid, style in styles.items():
        if style["family"] not in VALID_FAMILIES:
            errors.append(f"{sid}: invalid family {style['family']}")
        if style["palette"] not in palette_ids:
            errors.append(f"{sid}: missing palette {style['palette']}")
        for p in style.get("palette_alt", []):
            if p not in palette_ids:
                errors.append(f"{sid}: missing alt palette {p}")
        for lid in style.get("layouts", []):
            if lid not in layouts:
                errors.append(f"{sid}: missing layout {lid}")
        if style["line_system"] not in lines:
            errors.append(f"{sid}: missing line system {style['line_system']}")
        for eid in style.get("evidence", []):
            if eid not in source_ids:
                errors.append(f"{sid}: missing source {eid}")

    for iid, industry in industries.items():
        if industry["default_climate"] not in {
            "sensory-warm", "trust-cool", "signal-bright", "quiet-luxe",
            "editorial-paper", "industrial-utility", "night-stage",
        }:
            errors.append(f"{iid}: invalid climate {industry['default_climate']}")
        if len(industry.get("styles", [])) < 2:
            errors.append(f"{iid}: needs at least two style seeds")
        for sid in industry.get("styles", []):
            if sid not in styles:
                errors.append(f"{iid}: unknown style {sid}")
        for pid in industry.get("palettes", []):
            if pid not in palette_ids:
                errors.append(f"{iid}: missing palette {pid}")
        for lid in industry.get("layouts", []):
            if lid not in layouts:
                errors.append(f"{iid}: missing layout {lid}")
        for lid in industry.get("lines", []):
            if lid not in lines:
                errors.append(f"{iid}: missing line system {lid}")
        for eid in industry.get("evidence", []):
            if eid not in source_ids:
                errors.append(f"{iid}: missing source {eid}")

    return errors


def _as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _pick_style(industry: dict, tone: str | None, style_id: str | None, styles: dict) -> dict:
    if style_id:
        if style_id not in styles:
            raise KeyError(f"unknown style: {style_id}")
        return styles[style_id]
    seeds = [styles[s] for s in industry["styles"]]
    if tone:
        preferred = TONE_PREFERENCE.get(tone, [])
        for wanted in preferred:
            for style in seeds:
                if style["id"] == wanted:
                    return style
    return seeds[0]


def _palette(name: str) -> dict:
    path = ROOT / "palettes" / f"{name}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return {
        "name": name,
        "path": f"palettes/{name}.json",
        "description": data.get("description") or data.get("concept") or "",
        "roles_light": data.get("roles", {}).get("light", {}),
        "roles_dark": data.get("roles", {}).get("dark", {}),
        "contrast": data.get("contrast", {}),
    }


def resolve(industry_id: str, medium_id: str = "deck", tone: str | None = None,
            style_id: str | None = None) -> dict:
    atlas, sources = load()
    errors = validate_atlas(atlas, sources)
    if errors:
        raise ValueError("atlas invalid: " + "; ".join(errors[:8]))

    industries = {i["id"]: i for i in atlas["industries"]}
    styles = {s["id"]: s for s in atlas["styles"]}
    layouts = {x["id"]: x for x in atlas["layouts"]}
    lines = {x["id"]: x for x in atlas["line_systems"]}
    media = {x["id"]: x for x in atlas["media"]}
    source_map = {x["id"]: x for x in sources["sources"]}

    if industry_id not in industries:
        raise KeyError(f"unknown industry: {industry_id}")
    if medium_id not in media:
        raise KeyError(f"unknown medium: {medium_id}")
    if tone and tone not in TONE_PREFERENCE:
        raise KeyError(f"unknown tone: {tone}")

    industry = industries[industry_id]
    style = _pick_style(industry, tone, style_id, styles)
    layout = layouts[style["layouts"][0]]
    line = lines[style["line_system"]]
    palette = _palette(style["palette"])

    evidence_ids = []
    for eid in [*style.get("evidence", []), *industry.get("evidence", [])]:
        if eid not in evidence_ids:
            evidence_ids.append(eid)

    return {
        "query": {
            "industry": industry_id,
            "medium": medium_id,
            "tone": tone,
            "style_override": style_id,
        },
        "recommendation": {
            "industry": {"id": industry_id, "name_zh": industry["name_zh"]},
            "medium": media[medium_id],
            "climate": industry["default_climate"],
            "style": {
                "id": style["id"],
                "name_zh": style["name_zh"],
                "name_en": style["name_en"],
                "family": style["family"],
                "type_voice": style["type_voice"],
                "image_policy": style["image_policy"],
                "use_for": style["use_for"],
                "avoid": style["avoid"],
            },
            "palette": palette,
            "layout": layout,
            "line_system": line,
            "alternatives": [
                {
                    "style": s,
                    "family": styles[s]["family"],
                    "palette": styles[s]["palette"],
                }
                for s in industry["styles"]
                if s != style["id"]
            ],
            "avoid": list(dict.fromkeys([*_as_list(style.get("avoid")), *industry.get("avoid", [])])),
            "evidence": [source_map[e] for e in evidence_ids if e in source_map],
        },
    }


def render_text(payload: dict) -> str:
    rec = payload["recommendation"]
    style = rec["style"]
    palette = rec["palette"]
    layout = rec["layout"]
    line = rec["line_system"]
    lines = [
        f"行业 / Industry: {rec['industry']['name_zh']} ({rec['industry']['id']})",
        f"媒介 / Medium: {rec['medium']['name_zh']} — {rec['medium']['reading']}",
        f"气候 / Climate: {rec['climate']}",
        f"风格 / Style: {style['name_zh']} ({style['id']}) → family={style['family']}",
        f"色板 / Palette: {palette['name']} ({palette['path']})",
        f"版式 / Layout: {layout['name_zh']} — {layout['grid']}",
        f"执行 / Execution: {layout.get('execution', 'unknown')} — {layout.get('execution_note', '')}"
        f" ({', '.join(layout.get('builder_pages', [])) or 'no builder page'})",
        f"线条 / Line: {line['name_zh']} — {line['weight']} — {line['function']}",
        "",
        "字体声音 / Type voice:",
        style["type_voice"],
        "",
        "图像政策 / Image policy:",
        style["image_policy"],
        "",
        "版式规则 / Layout rules:",
        f"  use: {layout['use_for']}",
        f"  avoid: {layout['avoid']}",
        "",
        "线条限制 / Line limits:",
        f"  {line['limit']}",
        "",
        "避免 / Avoid:",
        *[f"  - {x}" for x in rec["avoid"]],
        "",
        "证据 / Evidence:",
        *[f"  [{s['id']}] {s['publisher']} — {s['title']} — {s['url']}" for s in rec["evidence"]],
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Resolve an industry + medium to a design direction.")
    parser.add_argument("--industry", help="industry id, e.g. finance-insurance")
    parser.add_argument("--medium", default="deck", help="ooh/print/film/social/packaging/identity/deck")
    parser.add_argument("--tone", help="restrained/expressive/premium/warm/technical/playful/civic/night")
    parser.add_argument("--style", help="override a style id")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--all", action="store_true", help="resolve all industries for the given medium")
    parser.add_argument("--list-industries", action="store_true")
    parser.add_argument("--list-styles", action="store_true")
    parser.add_argument("--validate", action="store_true")
    args = parser.parse_args(argv)

    atlas, sources = load()
    if args.validate:
        errors = validate_atlas(atlas, sources)
        if errors:
            print("INVALID")
            for e in errors:
                print("-", e)
            return 1
        print(f"OK {len(atlas['styles'])} styles / {len(atlas['industries'])} industries / "
              f"{len(atlas['layouts'])} layouts / {len(atlas['line_systems'])} line systems / "
              f"{len(sources['sources'])} sources")
        return 0

    if args.list_industries:
        for item in atlas["industries"]:
            print(f"{item['id']:32s} {item['name_zh']}  default={item['default_climate']}")
        return 0

    if args.list_styles:
        for item in atlas["styles"]:
            print(f"{item['id']:24s} {item['name_zh']:8s} family={item['family']:20s} palette={item['palette']}")
        return 0

    try:
        if args.all:
            payloads = [resolve(i["id"], args.medium, args.tone, args.style) for i in atlas["industries"]]
            if args.json:
                print(json.dumps(payloads, ensure_ascii=False, indent=2))
            else:
                print("\n\n".join(render_text(p) for p in payloads))
            return 0
        if not args.industry:
            parser.error("--industry is required unless --all/--list-*/--validate is used")
        payload = resolve(args.industry, args.medium, args.tone, args.style)
    except (KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_text(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

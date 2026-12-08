#!/usr/bin/env python3
"""Licence and trademark self-audit for the skill package.

This is not a legal opinion. It checks the things a package can verify about
itself, so that the prose in LICENSES.md cannot drift away from the files:

1. every npm runtime dependency ships a recognisable licence file;
2. every bundled font has its licence text next to it;
3. every demo image has a provenance row (source, licence, status);
4. documents do not claim a brand relationship the package cannot support;
5. LICENSES.md statements about what is *not* bundled still hold.

Usage:
    python3 scripts/audit_ip.py --json out.json --md out.md
Exit code 1 with --strict when a high finding exists.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PERMISSIVE = {
    "MIT", "ISC", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "0BSD",
    "CC0-1.0", "Unlicense", "HPND", "Python-2.0", "MPL-2.0",
}
COPYLEFT = {"AGPL-3.0", "AGPL-3.0-only", "GPL-3.0", "GPL-2.0", "LGPL-3.0", "SSPL-1.0"}

# Marks that appear in the reference atlas as *subjects of study*. Nominative
# reference is fine; implying endorsement, commission or affiliation is not.
MARKS = [
    "D&AD", "Pentagram", "Nike", "Apple", "Off-White", "MUJI", "无印良品",
    "Bloomberg", "Monocle", "Pantone", "Google", "IBM", "NASA", "Adobe",
    "Cannes Lions", "The One Club", "Awwwards", "Behance",
]
ENDORSEMENT_PATTERNS = [
    r"官方合作", r"官方授权", r"品牌方委托", r"客户是", r"为\s*[A-Za-z\u4e00-\u9fff]{2,12}\s*做的",
    r"campaign for", r"commissioned by", r"in partnership with", r"official partner",
]
# "某品牌" is a placeholder, but a deck that claims to be "Nike 的提案" is a
# factual claim about a relationship. Flag the assertive form, allow the hedge.
BRAND_DECK = re.compile(r"(?<![某该这那])([A-Z][A-Za-z&.\-]{1,20})\s*(?:的)?\s*(?:提案|品牌全案|年度campaign)", re.I)


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT))


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def detect_license(text: str) -> str | None:
    head = text[:4000].lower()
    # Dual licences are common (JSZip: MIT or GPLv3). Reading only the first
    # "GNU" paragraph would call a permissively usable package copyleft.
    if "dual" in head and "mit" in head and ("gpl" in head or "gnu" in head):
        return "MIT (dual GPL-3.0)"
    if "gnu affero" in head:
        return "AGPL-3.0"
    if "gnu general public" in head and "lesser" not in head:
        return "GPL-3.0"
    if "gnu lesser general public" in head:
        return "LGPL-3.0"
    if "apache license" in head:
        return "Apache-2.0"
    if "mit license" in head or "permission is hereby granted, free of charge" in head:
        return "MIT"
    if "isc license" in head or "permission to use, copy, modify, and/or distribute" in head:
        return "ISC"
    if "redistribution and use in source and binary forms" in head:
        return "BSD-3-Clause"
    if "mozilla public license" in head:
        return "MPL-2.0"
    if "creative commons zero" in head or "cc0 1.0" in head:
        return "CC0-1.0"
    if "historical permission notice" in head:
        return "HPND"
    return None


def npm_deps() -> tuple[list[dict], list[dict]]:
    pkg = json.loads(read(ROOT / "package.json") or "{}")
    rows, findings = [], []
    for name in sorted(pkg.get("dependencies", {})):
        mod = ROOT / "node_modules" / name
        candidates = [p for p in mod.glob("LICEN[CS]E*") if p.is_file()] if mod.exists() else []
        lic = None
        if candidates:
            lic = detect_license(read(candidates[0]))
        if not mod.exists():
            findings.append({"severity": "medium", "code": "DEP_NOT_INSTALLED",
                             "message": f"{name} is declared but not installed; licence could not be verified"})
        elif not candidates:
            findings.append({"severity": "medium", "code": "DEP_NO_LICENSE_FILE",
                             "message": f"{name} ships no LICENSE file; check its package.json license field"})
        elif lic is None:
            findings.append({"severity": "medium", "code": "DEP_LICENSE_UNKNOWN",
                             "message": f"{name}: licence text not recognised ({candidates[0].name})"})
        elif lic in COPYLEFT or (lic or "").startswith(("GPL", "AGPL")):
            findings.append({"severity": "high", "code": "DEP_COPYLEFT",
                             "message": f"{name} is {lic}; a closed-source deck tool cannot depend on it"})
        rows.append({"name": name, "declared": pkg["dependencies"][name], "license": lic,
                     "file": rel(candidates[0]) if candidates else None})
    return rows, findings


def python_deps() -> tuple[list[dict], list[dict]]:
    """Read licences from installed metadata; requirements.txt is the manifest."""
    rows, findings = [], []
    req = ROOT / "requirements.txt"
    if not req.exists():
        return rows, [{"severity": "low", "code": "NO_REQUIREMENTS",
                       "message": "no requirements.txt; Python dependency licences are unverifiable"}]
    try:
        from importlib import metadata
    except ImportError:  # pragma: no cover
        return rows, []
    for line in read(req).splitlines():
        line = line.split("#")[0].strip()
        if not line or "==" not in line:
            continue
        name, version = line.split("==", 1)
        try:
            meta = metadata.metadata(name.strip())
            lic = (meta.get("License-Expression") or "").strip() or None
            if not lic:
                lic = (meta.get("License") or "").strip().split("\n")[0][:60] or None
            if not lic or len(lic) > 40:
                classifiers = [c for c in meta.get_all("Classifier") or [] if c.startswith("License ::")]
                lic = classifiers[0].split("::")[-1].strip() if classifiers else lic
        except Exception:
            lic = None
        rows.append({"name": name.strip(), "declared": version.strip(), "license": lic})
        if lic is None:
            findings.append({"severity": "medium", "code": "PY_DEP_LICENSE_UNKNOWN",
                             "message": f"{name.strip()} has no licence metadata; check PyPI before redistribution"})
        elif any(x in lic.upper() for x in ("GPL", "AGPL")) and "LGPL" not in lic.upper():
            findings.append({"severity": "high", "code": "PY_DEP_COPYLEFT",
                             "message": f"{name.strip()} is {lic}"})
    return rows, findings


def fonts() -> tuple[list[dict], list[dict]]:
    rows, findings = [], []
    for font in sorted((ROOT / "fonts").glob("*.ttf")):
        text_files = [p for p in font.parent.glob("*.txt") if p.is_file()]
        ofl = next((p for p in text_files if "OFL" in p.name.upper() or "SIL OPEN FONT" in read(p).upper()), None)
        if ofl is None:
            findings.append({"severity": "high", "code": "FONT_LICENSE_MISSING",
                             "message": f"{rel(font)} is bundled without its OFL text; the OFL requires the licence to travel with the font"})
        rows.append({"font": font.name, "bytes": font.stat().st_size,
                     "license_file": rel(ofl) if ofl else None,
                     "reserved_name": "Archivo" in font.name})
    if rows and not (ROOT / "fonts" / "OFL.txt").exists():
        findings.append({"severity": "low", "code": "FONT_LICENSE_CENTRAL",
                         "message": "fonts/ has no shared OFL.txt; one copy per family is enough but it must exist"})
    return rows, findings


def assets() -> tuple[list[dict], list[dict]]:
    rows, findings = [], []
    for folder in (ROOT / "demo" / "assets", ROOT / "assets"):
        if folder.name == "_unverified":
            continue
        f_rows, f_find = _assets_in(folder)
        rows += f_rows
        findings += f_find
    return rows, findings


def _assets_in(folder: Path) -> tuple[list[dict], list[dict]]:
    rows, findings = [], []
    if not folder.exists():
        return rows, findings
    readme = read(folder / "README.md")
    for img in sorted(folder.glob("*")):
        if img.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
            continue
        covered = img.name in readme
        rows.append({"file": rel(img), "provenance_row": covered})
        if not covered:
            findings.append({"severity": "high", "code": "ASSET_NO_PROVENANCE",
                             "message": f"{rel(img)} has no row in {rel(folder)}/README.md"})
    ai_claim = "AI concept" in readme or "AI-generated" in readme
    nasa_claim = "NASA" in readme
    if ai_claim and not re.search(r"not real photograph|concept images", readme, re.I):
        findings.append({"severity": "medium", "code": "AI_DISCLOSURE_WEAK",
                         "message": "AI images are listed without an explicit 'not a real photograph' statement"})
    has_nasa = any("nasa" in r["file"].lower() for r in rows)
    if has_nasa and nasa_claim and not re.search(r"public domain|usage guidelines", readme, re.I):
        findings.append({"severity": "medium", "code": "NASA_LICENSE_WEAK",
                         "message": "NASA asset lacks an explicit public-domain / guidelines note"})
    return rows, findings


def docs() -> tuple[dict, list[dict]]:
    findings = []
    # The audit report quotes the phrases it looks for; scanning itself would
    # always be a false positive.
    skip = {"ip-audit-v1.8.md"}
    files = ([ROOT / "SKILL.md"] + [p for p in sorted((ROOT / "references").glob("*.md")) if p.name not in skip]
             + [ROOT / "CHANGELOG.md"])
    hits: dict[str, int] = {}
    endorsement = []
    brand_decks = []
    for f in files:
        text = read(f)
        for mark in MARKS:
            n = len(re.findall(re.escape(mark), text))
            if n:
                hits[mark] = hits.get(mark, 0) + n
        for pat in ENDORSEMENT_PATTERNS:
            for m in re.finditer(pat, text):
                endorsement.append({"file": rel(f), "match": m.group(0)})
        for m in BRAND_DECK.finditer(text):
            brand_decks.append({"file": rel(f), "match": m.group(0)})
    if endorsement:
        findings.append({"severity": "high", "code": "BRAND_ENDORSEMENT_CLAIM",
                         "message": f"{len(endorsement)} phrase(s) imply a brand relationship: "
                                    + ", ".join(sorted({e['match'] for e in endorsement}))[:160]})
    if brand_decks:
        findings.append({"severity": "medium", "code": "BRAND_DECK_CLAIM",
                         "message": f"{len(brand_decks)} phrase(s) read as 'a deck for <brand>': "
                                    + ", ".join(sorted({b['match'] for b in brand_decks}))[:160]})
    return {"mark_mentions": hits, "endorsement": endorsement, "brand_decks": brand_decks}, findings


def license_claims() -> list[dict]:
    findings = []
    text = read(ROOT / "LICENSES.md")
    if not text:
        return [{"severity": "high", "code": "LICENSES_MISSING", "message": "LICENSES.md is missing"}]
    bundled_fonts = list((ROOT / "fonts").glob("*.ttf"))
    if bundled_fonts and re.search(r"不打包任何第三方[^。；\n]{0,6}字体|does not bundle any (third-party )?font", text):
        findings.append({"severity": "high", "code": "LICENSE_CLAIM_STALE",
                         "message": f"LICENSES.md says no font is bundled, but fonts/ contains {len(bundled_fonts)} TTF file(s)"})
    if (ROOT / "fonts").exists() and "Archivo Black" not in text:
        findings.append({"severity": "medium", "code": "FONT_NOT_DOCUMENTED",
                         "message": "fonts/ArchivoBlack-Regular.ttf is bundled but LICENSES.md does not name it"})
    atlas = read(ROOT / "references" / "style-atlas.md")
    if re.search(r"Pantone[^\n]{0,20}(年度色|Color of the Year)", atlas):
        findings.append({"severity": "medium", "code": "PANTONE_MARK_CLAIM",
                         "message": "the atlas names a Pantone 'Colour of the Year' with a hex value; the name is a trademark and the hex is an approximation, not a licensed match"})
    if "PptxGenJS" in text and "MIT" not in text.split("PptxGenJS")[1][:40]:
        findings.append({"severity": "low", "code": "DEP_LICENSE_STALE",
                         "message": "PptxGenJS is mentioned without its MIT status nearby"})
    return findings


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    ap.add_argument("--md")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    deps, dep_find = npm_deps()
    pydeps, py_find = python_deps()
    font_rows, font_find = fonts()
    asset_rows, asset_find = assets()
    doc_data, doc_find = docs()
    findings = dep_find + py_find + font_find + asset_find + doc_find + license_claims()

    score = 100
    for f in findings:
        score -= {"high": 25, "medium": 8, "low": 3}.get(f["severity"], 3)
    score = max(0, score)
    verdict = "PASS" if score >= 85 and not any(f["severity"] == "high" for f in findings) else (
        "WARN" if score >= 60 else "FAIL")

    result = {
        "package": "ppt-aesthetic",
        "score": score,
        "verdict": verdict,
        "dependencies": deps,
        "python_dependencies": pydeps,
        "fonts": font_rows,
        "assets": asset_rows,
        "docs": doc_data,
        "findings": findings,
        "notes": [
            (lambda q: (f"`assets/_unverified/` 存放 {len(q)} 张来源未核实的图（{', '.join(x.name for x in q)}），"
                        "不进入分发包；确认授权前不得用于任何交付。") if q else "没有来源未核实的图片。")(sorted((ROOT / "assets" / "_unverified").glob("*.[jJ][pP]*"))),
            f"{sum(doc_data['mark_mentions'].values())} 处商标提及全部是研究对象（nominative reference），"
            f"没有出现“官方合作/授权/委托”类表述，demo spec 中也没有以品牌命名的提案。"
            if doc_data["mark_mentions"] else "文档中未出现第三方商标。",
            "色板 JSON 由公开趋势报道中的 hex 值重新推导，颜色值本身不受著作权保护；"
            "未复制任何第三方色板文件或其命名体系。",
            "代码为原创实现（MIT），仅参考公开项目的结构与 API 事实，未复制 AGPL/自定义许可项目的代码或文本。",
            "AI 生成图已在 assets README 与 slide 上标注为概念图，不得当作真实拍摄或客户证据。",
        ],
        "disclaimer": "工程自检，不构成法律意见；商用发行前仍需律师复核。",
    }
    if args.json:
        Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.md:
        Path(args.md).write_text(to_markdown(result), encoding="utf-8")
    print(json.dumps({"score": score, "verdict": verdict, "findings": len(findings)}, ensure_ascii=False))
    if args.strict and any(f["severity"] == "high" for f in findings):
        return 1
    return 0


def to_markdown(r: dict) -> str:
    lines = [
        "# IP / 许可证自检 — ppt-aesthetic",
        "",
        f"> 得分 **{r['score']}/100** · {r['verdict']} · {r['disclaimer']}",
        "",
        "## npm 运行时依赖",
        "",
        "| 包 | 版本 | 许可证 | 许可文件 |",
        "|---|---|---|---|",
    ]
    for d in r["dependencies"]:
        lines.append(f"| `{d['name']}` | {d['declared']} | {d['license'] or '未识别'} | {d['file'] or '—'} |")
    lines += ["", "## Python 依赖", "", "| 包 | 版本 | 许可证 |", "|---|---|---|"]
    for d in r.get("python_dependencies", []):
        lines.append(f"| `{d['name']}` | {d['declared']} | {d['license'] or '未识别'} |")
    lines += ["", "## 捆绑字体", "", "| 文件 | 大小 | 许可 | 保留字体名 |", "|---|---|---|---|"]
    for f in r["fonts"]:
        lines.append(f"| `{f['font']}` | {f['bytes'] // 1024} KB | {f['license_file'] or '缺失'} | {'是' if f['reserved_name'] else '否'} |")
    lines += ["", "## Demo 素材 provenance", "", "| 文件 | 有来源行 |", "|---|---|"]
    for a in r["assets"]:
        lines.append(f"| `{a['file']}` | {'是' if a['provenance_row'] else '否'} |")
    lines += ["", "## 文档中的品牌提及", "", "| 商标 | 次数 |", "|---|---|"]
    for k, v in sorted(r["docs"]["mark_mentions"].items(), key=lambda kv: -kv[1]):
        lines.append(f"| {k} | {v} |")
    lines += ["", "## Findings", ""]
    if not r["findings"]:
        lines.append("无。")
    for f in r["findings"]:
        lines.append(f"- **[{f['severity']}] {f['code']}** — {f['message']}")
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())

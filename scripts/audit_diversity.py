#!/usr/bin/env python3
"""Cross-deck homogeneity audit.

`audit.py` looks at one deck. `audit_composition.py` compares pages inside one
deck. Neither can see the failure that matters when you deliver a *series*:
seven decks, each internally varied, all wearing the same five skeletons.

This script compares structural signatures across a batch and fails when

  * one signature owns more than 30% of all pages,
  * one signature owns more than 60% of any single page position (from page 2
    on — page 1 is a cover by definition and is allowed to rhyme),
  * two decks share more than half of their distinct skeletons.

Signatures come from page_signature.py, which reads geometry, not colour or
copy: two pages with different words and the same bones match.

Usage:
  python3 scripts/audit_diversity.py decks/*.pptx
  python3 scripts/audit_diversity.py decks/*.pptx --json out.json --md out.md
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from page_signature import deck_signatures  # noqa: E402

GLOBAL_SHARE_MAX = 0.30
POSITION_SHARE_MAX = 0.60
PAIR_OVERLAP_MAX = 0.50
# Two pages count as the *same page* when every text block lands within this
# fraction of the page in the same place. 0.02 of 13.33in is 0.27in — tighter
# than any deliberate variation, looser than a rounding difference.
GEOMETRY_TOLERANCE = 0.02
RIGID_PAIR_MAX = 0.10


def deck_voice(path: Path) -> dict:
    """Read the typographic voice from the fit sidecar written at build time."""
    side = path.with_suffix(".fit.json")
    if not side.exists():
        return {"voice": None, "margin": None, "density": None}
    try:
        payload = json.loads(side.read_text(encoding="utf-8"))
    except Exception:
        return {"voice": None, "margin": None, "density": None}
    return {
        "voice": payload.get("voice"),
        "margin": payload.get("margin"),
        "density": payload.get("density"),
        "variation": payload.get("variation"),
    }


def same_geometry(a: list, b: list, tol: float = GEOMETRY_TOLERANCE) -> bool:
    """True when two pages place the same number of text blocks in the same spots."""
    if len(a) != len(b):
        return False
    return all(abs(x - y) <= tol for ra, rb in zip(a, b) for x, y in zip(ra, rb))


def rigidity(decks: dict) -> dict:
    """How many cross-deck page pairs are literally the same page.

    The coarse signature answers "which skeleton?". This answers the question a
    client actually asks: "why does deck 2 look like deck 5?". Two pages with
    the same coarse key and the same normalised text geometry are one template
    with different words, whatever the diversity score says.
    """
    pairs = []
    rigid = []
    names = list(decks)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            for pa in decks[a]:
                for pb in decks[b]:
                    if pa["key"] != pb["key"]:
                        continue
                    pairs.append((a, pa["page"], b, pb["page"]))
                    if same_geometry(pa.get("geometry") or [], pb.get("geometry") or []):
                        rigid.append({
                            "a": a, "a_page": pa["page"],
                            "b": b, "b_page": pb["page"],
                            "key": pa["key"],
                        })
    return {
        "same_key_pairs": len(pairs),
        "rigid_pairs": len(rigid),
        "rigid_ratio": round(len(rigid) / len(pairs), 3) if pairs else 0.0,
        "examples": rigid[:12],
    }


def audit(paths: list[Path]) -> dict:
    decks = {p.name: deck_signatures(p) for p in paths}
    voices = {p.name: deck_voice(p) for p in paths}
    all_keys = [p["key"] for pages in decks.values() for p in pages]
    all_fine = [p.get("fine_key", p["key"]) for pages in decks.values() for p in pages]
    total = len(all_keys)
    unique = len(set(all_keys))
    unique_fine = len(set(all_fine))
    rigid = rigidity(decks)

    per_deck = []
    for name, pages in decks.items():
        keys = [p["key"] for p in pages]
        counts = Counter(keys)
        per_deck.append({
            "deck": name,
            "pages": len(pages),
            "unique": len(counts),
            "ratio": round(len(counts) / len(pages), 3) if pages else 0,
            "sequence": keys,
            "duplicates": {k: n for k, n in counts.items() if n > 1},
        })

    # Signature share across the batch.
    shares = [
        {"key": k, "count": n, "share": round(n / total, 3)}
        for k, n in Counter(all_keys).most_common()
    ]

    # Positional dominance. Page 1 is a cover; compare from page 2.
    depth = max((len(p) for p in decks.values()), default=0)
    positions = []
    for i in range(depth):
        keys = [p[i]["key"] for p in decks.values() if len(p) > i]
        if not keys:
            continue
        k, n = Counter(keys).most_common(1)[0]
        positions.append({
            "page": i + 1,
            "decks": len(keys),
            "dominant": k,
            "count": n,
            "share": round(n / len(keys), 3),
            "checked": i + 1 >= 2,
        })

    # Pairwise skeleton overlap: how much of the smaller deck's vocabulary the
    # other deck also uses.
    pairs = []
    for a, b in itertools.combinations(decks, 2):
        sa = {p["key"] for p in decks[a]}
        sb = {p["key"] for p in decks[b]}
        inter = len(sa & sb)
        denom = max(1, min(len(sa), len(sb)))
        pairs.append({
            "a": a, "b": b, "shared": inter,
            "overlap": round(inter / denom, 3),
            "shared_keys": sorted(sa & sb),
        })
    pairs.sort(key=lambda x: -x["overlap"])

    findings = []
    # Voice is the second axis of sameness: seven decks can use seven
    # skeletons and still feel like one template if margin, heading family,
    # folio and footer are identical. Each deck must declare a distinct voice.
    declared = [v["voice"] for v in voices.values() if v["voice"]]
    if len(voices) > 1 and len(set(declared)) < len(voices):
        findings.append({
            "code": "VOICE_DUPLICATE",
            "severity": "high",
            "message": f"{len(voices)} 份 deck 只有 {len(set(declared))} 种排版语气："
                       + "、".join(f"{k}={v['voice']}" for k, v in voices.items()),
        })
    if len(voices) > 1 and any(v["voice"] == "studio" for v in voices.values()):
        findings.append({
            "code": "VOICE_DEFAULT",
            "severity": "medium",
            "message": "有 deck 仍在用默认 `studio` 语气；批量交付应显式声明 voice。",
        })
    for s in shares:
        if s["share"] > GLOBAL_SHARE_MAX:
            findings.append({
                "code": "GLOBAL_SKELETON_SHARE",
                "severity": "high",
                "message": f"骨架 `{s['key']}` 占全部 {total} 页的 {s['share'] * 100:.0f}%（上限 {GLOBAL_SHARE_MAX * 100:.0f}%）。",
            })
    for p in positions:
        if p["checked"] and p["share"] > POSITION_SHARE_MAX:
            findings.append({
                "code": "POSITION_DOMINANCE",
                "severity": "high",
                "message": f"第 {p['page']} 页有 {p['count']}/{p['decks']} 份 deck 使用同一骨架 `{p['dominant']}`（{p['share'] * 100:.0f}%）。",
            })
    for pair in pairs:
        if pair["overlap"] > PAIR_OVERLAP_MAX:
            findings.append({
                "code": "PAIR_OVERLAP",
                "severity": "high",
                "message": f"{pair['a']} 与 {pair['b']} 的骨架重合 {pair['overlap'] * 100:.0f}%（{pair['shared']} 个共用骨架）。",
            })

    # Fine signatures: the same coarse skeleton with a different proportion,
    # scale, alignment, rhythm or ornament is a different page. A batch that is
    # diverse at the coarse level and uniform at the fine level is one template
    # with the corners moved.
    fine_shares = [
        {"key": k, "count": n, "share": round(n / total, 3)}
        for k, n in Counter(all_fine).most_common()
    ]
    for s in fine_shares[:1]:
        if s["share"] > GLOBAL_SHARE_MAX:
            findings.append({
                "code": "FINE_SKELETON_SHARE",
                "severity": "medium",
                "message": f"细粒度指纹 `{s['key']}` 占全部 {total} 页的 {s['share'] * 100:.0f}%：比例/字号/对齐/节奏/装饰都相同。",
            })

    if rigid["rigid_ratio"] > RIGID_PAIR_MAX:
        examples = "；".join(
            f"{e['a']}#{e['a_page']}↔{e['b']}#{e['b_page']}" for e in rigid["examples"][:4]
        )
        findings.append({
            "code": "RIGID_TEMPLATE",
            "severity": "high",
            "message": f"{rigid['rigid_pairs']}/{rigid['same_key_pairs']} 组同骨架跨 deck 页面几何完全相同（{rigid['rigid_ratio'] * 100:.0f}% > {RIGID_PAIR_MAX * 100:.0f}%）：{examples}",
        })

    return {
        "decks": len(decks),
        "pages": total,
        "unique_signatures": unique,
        "unique_ratio": round(unique / total, 3) if total else 0,
        "unique_fine_signatures": unique_fine,
        "fine_ratio": round(unique_fine / total, 3) if total else 0,
        "fine_signature_shares": fine_shares[:8],
        "rigidity": rigid,
        "per_deck": per_deck,
        "voices": voices,
        "distinct_voices": sorted(set(declared)),
        "signature_shares": shares,
        "positions": positions,
        "pairs": pairs,
        "findings": findings,
        "thresholds": {
            "global_share_max": GLOBAL_SHARE_MAX,
            "position_share_max": POSITION_SHARE_MAX,
            "pair_overlap_max": PAIR_OVERLAP_MAX,
            "rigid_pair_max": RIGID_PAIR_MAX,
            "geometry_tolerance": GEOMETRY_TOLERANCE,
        },
        "pass": not any(f["severity"] == "high" for f in findings),
    }


def to_markdown(result: dict) -> str:
    lines = [
        "# 跨 deck 同质化审计",
        "",
        f"- deck 数：{result['decks']}　页数：{result['pages']}　唯一骨架：{result['unique_signatures']}（{result['unique_ratio'] * 100:.0f}%）",
        f"- 细粒度指纹：{result['unique_fine_signatures']} 种（{result['fine_ratio'] * 100:.0f}%）；比例/字号/对齐/节奏/装饰都计入",
        f"- 刚性页面组：{result['rigidity']['rigid_pairs']}/{result['rigidity']['same_key_pairs']}（{result['rigidity']['rigid_ratio'] * 100:.0f}%，上限 {result['thresholds']['rigid_pair_max'] * 100:.0f}%）",
        f"- 结论：**{'PASS' if result['pass'] else 'FAIL'}**",
        "",
        "## 骨架份额",
        "",
        "| 份额 | 页数 | 骨架 |",
        "| --- | --- | --- |",
    ]
    for s in result["signature_shares"]:
        lines.append(f"| {s['share'] * 100:.0f}% | {s['count']} | `{s['key']}` |")
    lines += ["", "## 逐位主导率", "", "| 页位 | 主导数 | 主导率 | 骨架 |", "| --- | --- | --- | --- |"]
    for p in result["positions"]:
        mark = "" if p["checked"] else "（封面，不检查）"
        lines.append(f"| {p['page']} | {p['count']}/{p['decks']} | {p['share'] * 100:.0f}%{mark} | `{p['dominant']}` |")
    lines += ["", "## 排版语气", "", "| deck | voice | margin | density |", "| --- | --- | --- | --- |"]
    for name, v in result.get("voices", {}).items():
        lines.append(f"| {name} | `{v.get('voice') or '-'}` | {v.get('margin') if v.get('margin') is not None else '-'} | {v.get('density') or '-'} |")
    lines += ["", "## 两两重合", "", "| deck A | deck B | 重合 |", "| --- | --- | --- |"]
    for p in result["pairs"]:
        lines.append(f"| {p['a']} | {p['b']} | {p['overlap'] * 100:.0f}% |")
    if result["rigidity"]["examples"]:
        lines += ["", "## 几何完全相同的跨 deck 页面", "", "| A | B | 骨架 |", "| --- | --- | --- |"]
        for e in result["rigidity"]["examples"]:
            lines.append(f"| {e['a']} p{e['a_page']} | {e['b']} p{e['b_page']} | `{e['key']}` |")
    if result["findings"]:
        lines += ["", "## 问题", ""]
        for f in result["findings"]:
            lines.append(f"- **[{f['severity'].upper()}][{f['code']}]** {f['message']}")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx", nargs="+")
    ap.add_argument("--json", dest="json_out")
    ap.add_argument("--md", dest="md_out")
    args = ap.parse_args()

    paths = [Path(p) for p in args.pptx]
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        print(f"missing: {', '.join(missing)}", file=sys.stderr)
        return 2

    result = audit(paths)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.md_out:
        Path(args.md_out).write_text(to_markdown(result), encoding="utf-8")

    print(to_markdown(result))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

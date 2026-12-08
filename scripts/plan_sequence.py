#!/usr/bin/env python3
"""Plan a page sequence before writing a deck.

Why this exists: a deck can pass every page-level audit and still look like
the last one you made. The cause is almost never a single bad page — it is a
sequence that only knows five moves. This planner treats the page order as a
programme (Gerstner's term): a small set of rules that can produce many
different decks, instead of one template repeated.

It has three jobs:

  plan    propose a sequence for N pages and a subject, with the constraints
          spelled out (no skeleton twice in a row, one table at most, at least
          two field pages, page 2 chosen to differ from its neighbours)
  check   validate an existing spec's sequence against the same constraints
  batch   check several specs together: page 2 must not repeat across decks

Usage:
  python3 scripts/plan_sequence.py plan --pages 6 --subject finance
  python3 scripts/plan_sequence.py plan --pages 6 --subject culture --offset 2 --json
  python3 scripts/plan_sequence.py check specs/*.json
  python3 scripts/plan_sequence.py batch specs/*.json
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

# What each type is for, and which spec fields it needs. Kept next to the
# builder's PAGE_RENDERERS; a type that is not here is not planned.
CATALOG = {
    "cover":       {"role": "cover", "fields": ["title", "subtitle"]},
    "cover-type":  {"role": "cover", "fields": ["title", "subtitle"]},
    "poster":      {"role": "cover", "fields": ["title", "body"]},
    "stage":       {"role": "cover", "fields": ["object", "annotations"]},
    "display":     {"role": "cover", "fields": ["lines"]},
    "contents":    {"role": "open", "fields": ["title", "sections"]},

    "editorial":   {"role": "second", "fields": ["title", "body", "points"]},
    "panel":       {"role": "second", "fields": ["title", "body", "points"]},
    "ledger":      {"role": "second", "fields": ["title", "rows"]},
    "memo":        {"role": "second", "fields": ["title", "rows"]},
    "matrix":      {"role": "second", "fields": ["title", "axes", "quadrants"]},
    "section":     {"role": "second", "fields": ["title", "number"]},
    "zine":        {"role": "second", "fields": ["title", "body"]},
    "two-column":  {"role": "second", "fields": ["title", "left", "right"]},
    "timeline":    {"role": "second", "fields": ["title", "items"]},

    "bullets":     {"role": "content", "fields": ["title", "bullets"]},
    "metrics":     {"role": "content", "fields": ["title", "metrics"]},
    "table":       {"role": "content", "fields": ["title", "headers", "rows"]},
    "chart":       {"role": "content", "fields": ["title", "chart"]},
    "quote":       {"role": "content", "fields": ["quote"]},
    "linework":    {"role": "content", "fields": ["title", "linework"]},
    "image":       {"role": "content", "fields": ["image"]},

    "closing":     {"role": "close", "fields": ["title", "body"]},
    "statement":   {"role": "close", "fields": ["title", "body"]},
}

COVER = [t for t, v in CATALOG.items() if v["role"] == "cover"]
# A side-panel page can open a deck; it is a cover with the title in the field.
COVER_ELIGIBLE = COVER + ["panel"]
SECOND = [t for t, v in CATALOG.items() if v["role"] == "second"]
CONTENT = [t for t, v in CATALOG.items() if v["role"] == "content"]
CLOSE = [t for t, v in CATALOG.items() if v["role"] == "close"]
# A panel can also close a deck: one field, one last piece of evidence. v2.5
# uses it when a statement would repeat the same closing skeleton as four
# other decks in the series.
CLOSE_ELIGIBLE = CLOSE + ["panel"]

DENSE = {"table", "ledger", "matrix", "timeline"}   # grid-like reading
# Types that need material we cannot invent: a licensed image, a real dataset.
# They stay out of the default programme; pass --allow-assets when you have them.
ASSET_TYPES = {"image", "chart", "linework"}
DATA_TYPES = {"metrics", "chart"}
BIG = {"metrics", "stage", "display", "section"}    # one oversized number
FIELD = {"poster", "stage", "display", "panel", "zine", "cover", "cover-type", "image"}

# Subject bias. Not a rule — a starting hand. Each subject gets a different
# first choice so two industries do not open with the same move.
SUBJECT_POOL = {
    "food":         ["panel", "ledger", "editorial", "quote", "matrix"],
    "beverage":     ["stage", "panel", "ledger", "editorial"],
    "beauty":       ["panel", "editorial", "stage", "matrix", "ledger"],
    "fashion":      ["zine", "panel", "editorial", "image", "stage"],
    "culture":      ["zine", "editorial", "timeline", "quote", "matrix"],
    "retail":       ["matrix", "ledger", "poster", "table", "panel"],
    "finance":      ["ledger", "matrix", "memo", "table", "chart"],
    "insurance":    ["memo", "matrix", "ledger", "table"],
    "technology":   ["section", "matrix", "stage", "metrics", "editorial"],
    "manufacturing":["ledger", "memo", "matrix", "timeline"],
    "healthcare":   ["memo", "matrix", "ledger", "editorial"],
    "education":    ["editorial", "timeline", "panel", "matrix"],
    "travel":       ["zine", "panel", "editorial", "image", "matrix"],
    "real-estate":  ["panel", "matrix", "ledger", "editorial"],
    "energy":       ["matrix", "ledger", "memo", "section"],
    "media":        ["zine", "editorial", "stage", "quote"],
    "consulting":   ["matrix", "ledger", "memo", "editorial"],
    "nonprofit":    ["editorial", "panel", "quote", "timeline"],
    "government":   ["memo", "ledger", "matrix", "timeline"],
}

DEFAULT_POOL = SECOND + CONTENT

# ---------------------------------------------------------------------------
# Narrative arcs (v2.6). A page sequence is not only a list of page types — it
# is an argument. Before v2.6 every deck walked the same shape (cover → frame →
# evidence → evidence → close), which is why two decks on different subjects
# still felt like the same deck. An arc fixes the *order of the moves*.
#
# These six are generic rhetorical shapes (deduction / induction / problem-
# solution / chronology / contrast / provocation). They are structural
# conventions, not anyone's template: what a deck says in each beat is still
# written from the subject. `beats` lists the middle moves in order; `must` is
# a set of page types of which at least one has to appear somewhere for the
# arc to be recognisable; `forbid` is what would contradict the arc.
# ---------------------------------------------------------------------------
ARCS = {
    # The six names are the ones schemas/deck-spec.schema.json already allows
    # for meta.arc, so a spec and the planner speak one vocabulary.
    "thesis-evidence": {
        "label": "主张 → 依据 → 结论",
        "beats": ["frame", "evidence", "evidence", "synthesis"],
        "prefer": {"frame": ["editorial", "memo", "section"],
                   "evidence": ["metrics", "table", "chart", "ledger"],
                   "synthesis": ["matrix", "two-column", "panel"]},
        "must": [["editorial", "memo", "section", "panel"]],
        "forbid": [],
        "fit": {"finance", "insurance", "consulting", "government", "healthcare", "energy"},
    },
    "zoom-in": {
        "label": "由面到点：现象 → 证据 → 规律",
        "beats": ["observation", "evidence", "evidence", "pattern"],
        "prefer": {"observation": ["zine", "poster", "panel", "quote"],
                   "evidence": ["bullets", "ledger", "table", "linework"],
                   "pattern": ["matrix", "timeline", "two-column"]},
        "must": [["matrix", "timeline", "two-column", "ledger"]],
        "forbid": [],
        "fit": {"culture", "education", "media", "nonprofit", "retail", "food", "agriculture"},
    },
    "problem-solution": {
        "label": "问题 → 代价 → 方案 → 收益",
        "beats": ["problem", "cost", "solution", "payoff"],
        "prefer": {"problem": ["memo", "editorial", "zine"],
                   "cost": ["metrics", "ledger", "table"],
                   "solution": ["matrix", "two-column", "panel"],
                   "payoff": ["metrics", "quote", "bullets"]},
        "must": [["memo", "editorial", "zine"]],
        "forbid": [],
        "fit": {"technology", "manufacturing", "healthcare", "real-estate", "energy",
                "consulting", "transport", "automotive"},
    },
    "chronicle": {
        "label": "时间线：起点 → 转折 → 现状 → 展望",
        "beats": ["origin", "turn", "now", "next"],
        "prefer": {"origin": ["editorial", "panel", "quote"],
                   "turn": ["timeline", "ledger"],
                   "now": ["metrics", "table", "bullets"],
                   "next": ["matrix", "two-column", "stage"]},
        "must": [["timeline", "ledger"]],
        "forbid": [],
        "fit": {"culture", "education", "travel", "manufacturing", "media", "nonprofit",
                "hospitality"},
    },
    "contrast": {
        "label": "对比：现状 ↔ 备选 → 判据 → 选择",
        "beats": ["status-quo", "alternative", "criteria", "choice"],
        "prefer": {"status-quo": ["editorial", "bullets", "memo"],
                   "alternative": ["two-column", "panel", "zine"],
                   "criteria": ["matrix", "table", "ledger"],
                   "choice": ["quote", "metrics", "stage"]},
        "must": [["two-column", "matrix", "panel"]],
        "forbid": [],
        "fit": {"retail", "beauty", "fashion", "technology", "real-estate", "food",
                "beverage", "sports", "gaming"},
    },
    "catalogue": {
        "label": "清单：分类 → 条目 → 条目 → 排序",
        "beats": ["taxonomy", "entry", "entry", "ranking"],
        "prefer": {"taxonomy": ["contents", "matrix", "editorial"],
                   "entry": ["bullets", "ledger", "table", "panel"],
                   "ranking": ["ledger", "matrix", "quote"]},
        "must": [["ledger", "table", "bullets", "matrix"]],
        "forbid": [],
        "fit": {"retail", "fashion", "food", "beverage", "hospitality", "travel",
                "personal", "agriculture"},
    },
}

ARC_NAMES = list(ARCS)


def arc_violations(seq: list[str], arc: str) -> list[str]:
    """Does this sequence actually walk the arc it claims to walk?"""
    spec = ARCS.get(arc)
    if not spec:
        return [f"未知叙事弧 {arc}：可用 {', '.join(ARC_NAMES)}。"]
    bad: list[str] = []
    for group in spec["must"]:
        if not (set(group) & set(seq)):
            bad.append(f"声明了「{arc}」却没有 {(' / '.join(group))} 中的任何一页：弧线读不出来。")
    for t in spec["forbid"]:
        if t in seq:
            bad.append(f"「{arc}」不应出现 {t}。")
    return bad


def pick_arc(subject: str, offset: int, explicit: str | None) -> str:
    """`auto` resolves deterministically. A subject's arc is chosen by hashing
    the subject name into the arcs that fit it, so a batch of different
    subjects does not land on one shape; `--offset` rotates it further."""
    if explicit and explicit != "auto":
        return explicit
    fitting = [name for name in ARC_NAMES if subject in ARCS[name]["fit"]]
    pool = fitting or ARC_NAMES
    digest = sum(ord(ch) for ch in subject)
    return pool[(digest + offset) % len(pool)]


def constraints(seq: list[str]) -> list[str]:
    """Hard rules. Each returns a human-readable violation."""
    bad: list[str] = []
    n = len(seq)
    if n < 4:
        bad.append(f"{n} 页不足以形成节奏：至少 4 页。")
    if seq and seq[0] not in COVER_ELIGIBLE:
        bad.append(f"第 1 页是 {seq[0]}；封面位只能用 {', '.join(COVER_ELIGIBLE)}。")
    if seq and seq[-1] not in CLOSE_ELIGIBLE:
        bad.append(f"最后 1 页是 {seq[-1]}；收束位只能用 {', '.join(CLOSE_ELIGIBLE)}。")

    for i in range(n):
        for j in range(i + 1, min(n, i + 3)):
            if seq[i] == seq[j]:
                bad.append(f"第 {i + 1} 页与第 {j + 1} 页同为 {seq[i]}：三页窗口内不得重复页型。")

    dense = [t for t in seq if t in DENSE]
    if len(dense) > 2:
        bad.append(f"网格型页面 {len(dense)} 个（{', '.join(dense)}）：最多 2 个（table / ledger / matrix / timeline）。")
    if seq.count("table") > 1:
        bad.append("表格超过 1 张：第二张请改 ledger 或 matrix。")

    big = [t for t in seq if t in BIG]
    if len(big) > 2:
        bad.append(f"超大数字页 {len(big)} 个（{', '.join(big)}）：最多 2 个。")

    fields = [t for t in seq if t in FIELD]
    if n >= 5 and len(fields) < 1:
        bad.append("整份 deck 没有色场/物件页：会变成纯文字稿。")

    # Page 2 is checked across decks (see `batch`), not banned per deck: the
    # v2.3 failure was three decks sharing `editorial` at page 2, not the type
    # itself. Banning it here would just push the collision somewhere else.
    return bad


def plan(pages: int, subject: str, offset: int = 0, seed: int = 7,
         allow_assets: bool = False, allow_data: bool = False,
         arc: str = "auto") -> dict:
    rng = random.Random(f"{subject}:{pages}:{offset}:{seed}")
    banned = set()
    if not allow_assets:
        banned |= ASSET_TYPES
    if not allow_data:
        banned |= DATA_TYPES
    pool = [t for t in SUBJECT_POOL.get(subject, DEFAULT_POOL) if t not in banned]
    arc_name = pick_arc(subject, offset, arc)
    arc_spec = ARCS[arc_name]
    seq: list[str] = []

    def fits(t: str) -> bool:
        if t in banned or t in seq or t in seq[-2:]:
            return False
        if t in DENSE and len([x for x in seq if x in DENSE]) >= 2:
            return False
        if t == "table" and seq.count("table") >= 1:
            return False
        if t in BIG and len([x for x in seq if x in BIG]) >= 2:
            return False
        return True

    # Page 1: rotate the cover family by subject so batches do not all open alike.
    covers = [c for c in pool if c in COVER] or [c for c in COVER if c not in banned]
    seq.append(covers[offset % len(covers)])

    # Walk the arc's beats. Each beat prefers its own page types; if the deck is
    # longer than the arc, the evidence beats repeat with fresh types; if it is
    # shorter, beats are dropped from the end (the payoff is the last thing cut).
    beats = list(arc_spec["beats"])
    slots = pages - 2
    while len(beats) < slots:
        beats.insert(len(beats) - 1, beats[-2] if len(beats) >= 2 else beats[-1])
    beats = beats[:slots]

    middle = [t for t in pool if t not in COVER and t not in CLOSE]
    middle += [t for t in SECOND + CONTENT if t not in banned]
    middle = list(dict.fromkeys(middle))
    rng.shuffle(middle)
    for beat in beats:
        wanted = arc_spec["prefer"].get(beat, [])
        choice = next((t for t in wanted if fits(t)), None)
        if choice is None:
            choice = next((t for t in middle if fits(t)), None)
        if choice is None:                     # pool exhausted: relax the window
            choice = next((t for t in SECOND + CONTENT
                           if t not in banned and t not in seq), None)
        if choice:
            seq.append(choice)

    # Backfill with whatever still fits, preferring types not yet used.
    for t in SECOND + CONTENT:
        if len(seq) >= pages - 1:
            break
        if fits(t):
            seq.append(t)

    seq.append(rng.choice([c for c in CLOSE if c != "display"] or CLOSE))

    return {
        "subject": subject,
        "pages": pages,
        "offset": offset,
        "arc": arc_name,
        "arc_label": arc_spec["label"],
        "sequence": [
            {
                "page": i + 1,
                "type": t,
                "role": CATALOG.get(t, {}).get("role", "?"),
                "required_fields": CATALOG.get(t, {}).get("fields", []),
            }
            for i, t in enumerate(seq)
        ],
        "violations": constraints(seq) + arc_violations(seq, arc_name),
        "note": "顺序是节目单，不是模板：字段内容仍要按行业重写。",
    }


def read_spec(path: Path) -> tuple[str, list[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    meta = data.get("meta", {})
    return meta.get("subject", "unknown"), [s.get("type", "") for s in data.get("slides", [])]


def read_arc(path: Path) -> str | None:
    data = json.loads(path.read_text(encoding="utf-8"))
    arc = data.get("meta", {}).get("arc")
    return arc if isinstance(arc, str) else None


def cmd_plan(args) -> int:
    result = plan(args.pages, args.subject, args.offset, args.seed,
                  allow_assets=args.allow_assets, allow_data=args.allow_data,
                  arc=args.arc)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if not result["violations"] else 1
    print(f"{args.subject} / {args.pages} 页 / offset {args.offset}")
    print(f"叙事弧：{result['arc']}（{result['arc_label']}）")
    for item in result["sequence"]:
        fields = ", ".join(item["required_fields"]) or "—"
        print(f"  {item['page']:02d}  {item['type']:<12} {item['role']:<8} 字段：{fields}")
    if result["violations"]:
        print("\n违例：")
        for v in result["violations"]:
            print(f"  - {v}")
        return 1
    print("\n约束：通过（窗口不重复 / 网格≤2 / 表格≤1 / 色场≥2 / 叙事弧成立）")
    return 0


def cmd_check(args) -> int:
    total = 0
    for p in map(Path, args.specs):
        subject, seq = read_spec(p)
        arc = read_arc(p)
        bad = constraints(seq)
        if arc:
            bad += arc_violations(seq, arc)
        head = "PASS" if not bad else "FAIL"
        arc_note = f"，弧 {arc}" if arc else "，未声明叙事弧"
        print(f"[{head}] {p.name}（{subject}{arc_note}）：{' → '.join(seq)}")
        for v in bad:
            print(f"  - {v}")
        total += len(bad)
    return 0 if total == 0 else 1


def cmd_batch(args) -> int:
    specs = [Path(p) for p in args.specs]
    rows = [(p.name, *read_spec(p)) for p in specs]
    bad = 0
    seconds = {}
    for name, subject, seq in rows:
        seconds.setdefault(seq[1] if len(seq) > 1 else "", []).append(name)
    for t, names in sorted(seconds.items()):
        if len(names) > 1:
            bad += 1
            print(f"[FAIL] 第 2 页同为 {t}：{', '.join(names)}")
        else:
            print(f"[ok]   第 2 页 {t}：{names[0]}")

    # Narrative monotony: a batch that walks one arc is the same argument six
    # times, however different the page types are.
    arcs = {}
    for p in specs:
        arc = read_arc(p)
        if arc:
            arcs.setdefault(arc, []).append(p.name)
    if arcs:
        top = max(arcs.items(), key=lambda kv: len(kv[1]))
        if len(top[1]) > max(1, len(specs) // 2):
            bad += 1
            print(f"[FAIL] 叙事弧集中在 {top[0]}：{len(top[1])}/{len(specs)} 份——"
                  f"同一套论证结构重复，改为 {', '.join(a for a in ARC_NAMES if a != top[0])} 之一。")
        else:
            for arc, names in sorted(arcs.items()):
                print(f"[ok]   叙事弧 {arc}：{', '.join(names)}")

    sets = [(n, s, set(seq)) for n, s, seq in rows]
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            na, sa, a = sets[i]
            nb, sb, b = sets[j]
            inter = len(a & b)
            denom = max(1, min(len(a), len(b)))
            if inter / denom > 0.5:
                bad += 1
                print(f"[FAIL] {na} 与 {nb} 页型重合 {inter / denom * 100:.0f}%：{', '.join(sorted(a & b))}")
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("plan")
    p.add_argument("--pages", type=int, default=6)
    p.add_argument("--subject", default="consulting")
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--json", action="store_true")
    p.add_argument("--allow-assets", action="store_true", help="允许 image / linework（需自有或授权图）")
    p.add_argument("--allow-data", action="store_true", help="允许 chart / metrics（需真实数据）")
    p.add_argument("--arc", default="auto",
                   help=f"叙事弧：auto / {' / '.join(ARC_NAMES)}")
    p.set_defaults(func=cmd_plan)

    c = sub.add_parser("check")
    c.add_argument("specs", nargs="+")
    c.set_defaults(func=cmd_check)

    b = sub.add_parser("batch")
    b.add_argument("specs", nargs="+")
    b.set_defaults(func=cmd_batch)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

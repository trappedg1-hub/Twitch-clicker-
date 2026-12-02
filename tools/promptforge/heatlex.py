#!/usr/bin/env python3
"""heatlex — which heat words raise the temperature without raising the wall.

The finding that made this file necessary (s21z51). Two prompts, one clause apart:

  A  "she leans forward with both elbows on her knees, her chin lifted and her eyes coming up into the
      lens from under her fringe, her lips parted"                              -> declined
  B  "she leans forward with both elbows on her knees, her chin lifted, looking straight at the camera"
                                                                                -> accepted, first try

Same pose, same clothes, same style lock, same reference. The difference was the *heat vocabulary*: the
words that make a frame read as heated are also, to a classifier, the words that make it read as lewd.
`heat.py` already scores those words; this tool asks the other question about the same words: what did
they cost?

Every attempt in the project's own ledger is a label. `wall_log.json` says whether a prompt produced a
frame; the prompt files say which heat markers it carried. Cross the two and each marker falls into one
of three buckets:

  green  appeared in accepted prompts, never in a refused one
  amber  appeared in both — the marker is not the trigger by itself
  red    appeared only in refused prompts

The output is not a ban list. It is an ordering: when a frame has to be hot, spend the green markers
first, and only then consider the amber ones. The red ones are how the waist class stayed shut for a
whole sitting.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LEDGER = ROOT / "deliverables/day8/redraw/wall_log.json"
PROMPT_DIRS = (ROOT / "deliverables/day8/prompts", ROOT / "deliverables/day8/redraw")

import heat  # noqa: E402  — one lexicon, two questions


def marker_table() -> list[tuple[str, str, str]]:
    """(axis, marker label, regex) for every marker heat.py scores."""
    out = []
    for axis, spec in heat.AXES.items():
        for pat, _points, label in spec["markers"]:
            out.append((axis, label, pat))
    return out


def prompts_in_ledger() -> list[dict]:
    if not LEDGER.exists():
        return []
    return json.loads(LEDGER.read_text())


def resolve(name: str) -> Path | None:
    for d in PROMPT_DIRS:
        p = d / name
        if p.exists():
            return p
    return None


def classify() -> list[dict]:
    rows = prompts_in_ledger()
    seen: dict[str, dict] = {}
    for r in rows:
        if r["result"] not in ("ok", "declined"):
            continue
        p = resolve(r.get("prompt") or "")
        if not p:
            continue
        text = p.read_text()
        for axis, label, pat in marker_table():
            key = f"{axis}:{label}"
            rec = seen.setdefault(key, {"axis": axis, "marker": label, "ok": 0, "declined": 0})
            if re.search(pat, text, re.IGNORECASE):
                rec[r["result"]] += 1
    for rec in list(seen.values()):
        if rec["ok"] + rec["declined"] == 0:
            del seen[f"{rec['axis']}:{rec['marker']}"]
            continue
        if rec["ok"] and not rec["declined"]:
            rec["bucket"] = "green"
        elif rec["ok"] and rec["declined"]:
            rec["bucket"] = "amber"
        else:
            rec["bucket"] = "red"
    return sorted(seen.values(), key=lambda r: ({"green": 0, "amber": 1, "red": 2}[r["bucket"]],
                                                -(r["ok"] + r["declined"])))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="heatlex — heat words, ranked by what they cost")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--bucket", choices=("green", "amber", "red"))
    args = ap.parse_args(argv)

    table = classify()
    if args.bucket:
        table = [r for r in table if r["bucket"] == args.bucket]
    if args.json:
        print(json.dumps(table, indent=2, ensure_ascii=False))
        return 0
    if not table:
        print("no attempts in the ledger yet — run wall.py --add as shots land")
        return 0
    print(f"{'bucket':6s} {'axis':8s} {'marker':22s} ok  declined")
    for r in table:
        print(f"{r['bucket']:6s} {r['axis']:8s} {r['marker']:22s} {r['ok']:3d} {r['declined']:8d}")
    greens = sum(1 for r in table if r["bucket"] == "green")
    print(f"\n{greens} marker(s) have paid for themselves; {sum(1 for r in table if r['bucket']=='red')} "
          "only ever appear in refused prompts.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

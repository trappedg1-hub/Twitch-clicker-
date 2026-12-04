#!/usr/bin/env python3
"""attempts — the refusal ledger. Every generation slot, its prompt, and its outcome.

Ten calls a turn is the real constraint, and until now the only memory of what a call
cost was in the conversation. That is how the same phrasing gets tried twice, and how
a "blocked" combination stays invisible until it blocks again.

One JSONL line per attempt, append-only:

    python3 tools/promptforge/attempts.py --add --label s4_a --pose leg_over_armrest \\
        --wardrobe ring --verdict declined --note "foot on armrest as a body perch"

    python3 tools/promptforge/attempts.py --add --label s4_b --verdict ok \\
        --file deliverables/day8/explore/s4_b.png --qc

    python3 tools/promptforge/attempts.py --stats

verdict is one of: ok | declined | blocked (text stage) | artifact (came back broken) |
aborted. `--stats` ranks poses and wardrobe states by survival and prints the notes that
have failed more than once — those are the phrasings to rewrite, not to retry.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
LOG = ROOT / "deliverables" / "day8" / "explore" / "attempts.jsonl"

VERDICTS = ("ok", "declined", "blocked", "artifact", "aborted")

import qc  # noqa: E402  (sibling module, resolved by the path insert above)


def append(record: dict, path: Path = LOG) -> dict:
    record = dict(record)
    record.setdefault("at", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    verdict = record.get("verdict")
    if verdict not in VERDICTS:
        raise SystemExit(f"verdict must be one of {VERDICTS}, got {verdict!r}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def load(path: Path = LOG) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def stats(records: list[dict]) -> dict:
    total = len(records)
    verdicts = Counter(r.get("verdict", "?") for r in records)
    by_pose: dict[str, Counter] = defaultdict(Counter)
    by_wardrobe: dict[str, Counter] = defaultdict(Counter)
    for r in records:
        by_pose[r.get("pose", "?")][r.get("verdict", "?")] += 1
        by_wardrobe[r.get("wardrobe", "?")][r.get("verdict", "?")] += 1

    # notes that cost more than one slot without ever producing an accepted frame
    note_fail: Counter = Counter()
    note_ok: Counter = Counter()
    for r in records:
        note = (r.get("note") or "").strip().lower()
        if not note:
            continue
        if r.get("verdict") == "ok":
            note_ok[note] += 1
        elif r.get("verdict") in ("declined", "blocked", "artifact"):
            note_fail[note] += 1
    repeat_failures = {n: c for n, c in note_fail.items() if c >= 2 and n not in note_ok}

    # s19: a single refusal is not a wall. A byte-identical prompt was declined once and passed on
    # the retry, so at least part of the refusal rate is per-call, not per-phrasing. The ledger can
    # say which claims are that weak: one sample, and the sample was not an acceptance.
    seen: dict[str, list[str]] = defaultdict(list)
    for r in records:
        seen[r.get("label") or "?"].append(r.get("verdict", "?"))
    unsure = {lab: v for lab, v in seen.items()
              if len(v) == 1 and v[0] in ("declined", "blocked", "artifact")}

    return {
        "total": total,
        "unsure": unsure,
        "verdicts": dict(verdicts),
        "survival": round(verdicts.get("ok", 0) / total, 3) if total else 0.0,
        "by_pose": {k: dict(v) for k, v in sorted(by_pose.items())},
        # a refused call often has no wardrobe to name; sort it as a string, never as None
    "by_wardrobe": {k: dict(v) for k, v in sorted(by_wardrobe.items(), key=lambda kv: str(kv[0]))},
        "repeat_failures": repeat_failures,
    }


def render(st: dict) -> str:
    lines = [f"attempts: {st['total']}  survival: {st['survival']:.0%}  "
             + ", ".join(f"{k} {v}" for k, v in sorted(st['verdicts'].items()))]
    if st["by_pose"]:
        lines.append("by pose:")
        for pose, c in st["by_pose"].items():
            total = sum(c.values())
            ok = c.get("ok", 0)
            worst = ", ".join(f"{k} {v}" for k, v in sorted(c.items()) if k != "ok")
            lines.append(f"  {pose:18s} {ok}/{total} ok" + (f"   ({worst})" if worst else ""))
    if st["by_wardrobe"]:
        lines.append("by wardrobe: " + ", ".join(
            f"{w} {c.get('ok', 0)}/{sum(c.values())}" for w, c in st["by_wardrobe"].items()))
    if st.get("unsure"):
        lines.append(f"single-sample refusals: {len(st['unsure'])} — one draw is not a wall "
                     f"(`--unsure` lists them)")
    repeat = st["repeat_failures"]
    if repeat:
        lines.append("do not retry (failed twice, never produced a frame):")
        for note, count in sorted(repeat.items(), key=lambda kv: -kv[1]):
            lines.append(f"  x{count}  {note}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--add", action="store_true")
    ap.add_argument("--label")
    ap.add_argument("--pose")
    ap.add_argument("--wardrobe")
    ap.add_argument("--heat")
    ap.add_argument("--verdict")
    ap.add_argument("--note", default="")
    ap.add_argument("--file", default=None)
    ap.add_argument("--prompt-file", default=None)
    ap.add_argument("--qc", action="store_true", help="run qc.py on --file and store the numbers")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--unsure", action="store_true",
                    help="labels tried once and refused: not yet evidence of a wall")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--log", default=str(LOG))
    args = ap.parse_args()

    path = Path(args.log)

    if args.add:
        if not args.verdict:
            ap.error("--add needs --verdict")
        rec = {"label": args.label, "pose": args.pose, "wardrobe": args.wardrobe,
               "heat": args.heat, "verdict": args.verdict, "note": args.note, "file": args.file}
        if args.prompt_file:
            pf = Path(args.prompt_file)
            if not pf.is_absolute():
                pf = ROOT / pf
            if pf.exists():
                rec["prompt_chars"] = len(pf.read_text(encoding="utf-8"))
        if args.qc and args.file:
            img = Path(args.file)
            if not img.is_absolute():
                img = ROOT / img
            if img.exists():
                rep = qc.check(img)
                rec["qc"] = {"ok": rep.ok, "edge_green": rep.edge_green,
                             "detail": rep.detail, "notes": rep.notes}
        append(rec, path)
        print(json.dumps(rec, ensure_ascii=False))
        return 0

    st = stats(load(path))
    if args.unsure:
        if args.json:
            print(json.dumps(st["unsure"], indent=2, ensure_ascii=False))
        else:
            print(f"single-sample refusals: {len(st['unsure'])} of {st['total']} attempts")
            print("one draw is not a wall — a decline has to repeat before it is written down as one")
            for lab, verdicts in sorted(st["unsure"].items()):
                print(f"  {lab:24s} {verdicts[0]}")
        return 0
    print(json.dumps(st, indent=2, ensure_ascii=False) if args.json else render(st))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

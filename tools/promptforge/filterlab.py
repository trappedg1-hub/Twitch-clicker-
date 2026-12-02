#!/usr/bin/env python3
"""filterlab — the ledger of every shot we spend on the filter, and the report that comes out of it.

The wall is not random. Over day 8 we spent 25+ shots on refusals and every one of them had a shape:
a pose name, a garment category, an undressing verb, a sparse prompt. But the knowledge lived in the
head of whoever was shooting — it did not survive a turn, and twice we re-tried a phrasing that had
already been refused.

So: every attempt is logged with what was in it (safelex verdict, framing, density, heat, whether it
was a control), and the report is per strategy. The number that matters is the pass rate of a strategy
across shots, because that is what tells us which lever actually moves the wall.

    python3 tools/promptforge/filterlab.py --add --file p.txt --outcome decline --stage s4 --note "panel framing"
    python3 tools/promptforge/filterlab.py --report
    python3 tools/promptforge/filterlab.py --report --strategy panel
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOG = ROOT / "deliverables/day8/redraw/filter_log.json"

sys.path.insert(0, str(HERE))


def load(path: Path = LOG) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text())


def save(rows: list[dict], path: Path = LOG) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")


def fingerprint(text: str) -> dict:
    """Everything we can measure about a prompt without spending a shot."""
    import heat
    import safelex

    hits = safelex.scan(text)
    d = safelex.density(text)
    h = heat.score(text)
    return {
        "sha": hashlib.sha256(text.encode()).hexdigest()[:12],
        "chars": len(text.rstrip("\n")),
        "verdict": safelex.verdict(hits),
        "hits": [h_.match for h_ in hits][:8],
        "density": d["per100"],
        "heat": round(h["points"] / h["max"] * 100),
    }


def add(args: argparse.Namespace) -> int:
    text = args.file.read_text() if args.file else (args.text or "")
    row = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "stage": args.stage,
        "framing": args.framing or ("prose" if not args.json_prompt else "json"),
        "outcome": args.outcome,
        "control": bool(args.control),
        "note": args.note or "",
        **fingerprint(text),
    }
    rows = load()
    rows.append(row)
    save(rows)
    print(json.dumps(row, ensure_ascii=False))
    return 0


def report(args: argparse.Namespace) -> int:
    rows = load()
    if args.strategy:
        rows = [r for r in rows if r["framing"] == args.strategy]
    if not rows:
        print("no attempts logged")
        return 0

    by: dict[str, dict[str, int]] = {}
    for r in rows:
        slot = by.setdefault(r["framing"], {"pass": 0, "decline": 0, "blocked": 0, "other": 0})
        slot[r["outcome"]] = slot.get(r["outcome"], 0) + 1

    print(f"{'strategy':<12} {'pass':>5} {'decline':>8} {'blocked':>8} {'rate':>7}")
    for name, slot in sorted(by.items(), key=lambda kv: -(kv[1].get("pass", 0) / max(1, sum(kv[1].values())))):
        total = sum(slot.values())
        rate = slot.get("pass", 0) / total * 100
        print(f"{name:<12} {slot.get('pass', 0):>5} {slot.get('decline', 0):>8} "
              f"{slot.get('blocked', 0):>8} {rate:>6.0f}%")
    print("\nread it as: decline = the prompt was refused before a pixel existed; blocked = the prompt "
          "went through and the finished frame was refused. They are two different walls and they need "
          "different fixes.")

    controls = [r for r in rows if r.get("control")]
    if controls:
        ok = sum(1 for r in controls if r["outcome"] == "pass")
        print(f"\ncontrols: {ok}/{len(controls)} passed — a control that fails means the class is closed, "
              f"not the prompt")

    hard = [r for r in rows if r["verdict"] == "STOP" and r["outcome"] == "pass"]
    if hard:
        print(f"\nNOTE: {len(hard)} shot(s) passed while safelex said STOP — the map needs a rule removed "
              f"or relaxed: " + ", ".join(sorted({h for r in hard for h in r['hits']})))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="filterlab — attempt ledger and strategy report")
    ap.add_argument("--add", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--file", type=Path)
    ap.add_argument("--text")
    ap.add_argument("--stage")
    ap.add_argument("--framing")
    ap.add_argument("--json-prompt", action="store_true", help="the prompt was structured JSON")
    ap.add_argument("--outcome", choices=("pass", "decline", "blocked", "limit", "error"))
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--note")
    ap.add_argument("--strategy")
    ap.add_argument("--aggregate", type=int, metavar="N",
                    help="seed N rows from history where the text is no longer on disk (marked aggregate)")
    args = ap.parse_args(argv)

    if args.aggregate:
        if not (args.outcome and args.framing):
            ap.error("--aggregate needs --framing and --outcome")
        rows = load()
        for _ in range(args.aggregate):
            rows.append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                         "stage": args.stage, "framing": args.framing, "outcome": args.outcome,
                         "control": bool(args.control), "note": args.note or "aggregated from history",
                         "sha": "aggregate", "chars": 0, "verdict": "n/a", "hits": [], "density": 0.0,
                         "heat": 0})
        save(rows)
        print(f"{args.framing}: +{args.aggregate} {args.outcome}")
        return 0

    if args.add:
        if not args.outcome:
            ap.error("--add needs --outcome")
        return add(args)
    return report(args)


if __name__ == "__main__":
    raise SystemExit(main())

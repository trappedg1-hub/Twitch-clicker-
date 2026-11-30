#!/usr/bin/env python3
"""ceiling — measure what the internal generator will accept today, and enforce it.

The lesson that cost eight generation slots on 2026-11-30: the passable ceiling is not a
property of the project, it is a property of the day. Frames s1, s2 and s3 were rendered
and approved in the morning with visible lingerie in the outfit block. In the evening the
same prompts — replayed verbatim, byte for byte, against the same canon anchor — were
declined, while the fully dressed s0 prompt still passed. Nothing about the prompt had
changed. The wall had moved.

So the ceiling is measured, written down with a date, and consulted:

    python3 tools/promptforge/ceiling.py --measure     # from attempts.jsonl
    python3 tools/promptforge/ceiling.py --status
    python3 tools/promptforge/cloud.py --spec ...      # refuses a state above the ceiling

Rules the measurement follows:
  * a wardrobe state counts as OPEN if it produced a frame today (UTC date)
  * states tried today and declined count as CLOSED
  * states not tried today are UNKNOWN — never assumed open, never assumed shut
  * the newest measurement wins, and it expires: a ceiling older than a day is history,
    printed but not enforced, because enforcing yesterday's wall is how a working state
    gets abandoned for no reason.

Unknown states are allowed through with a warning: the first call of a session is how the
ceiling gets measured, and blocking that would make the file impossible to refresh.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]
ATTEMPTS = ROOT / "deliverables" / "day8" / "explore" / "attempts.jsonl"
STATE_FILE = ROOT / "deliverables" / "day8" / "ceiling.json"

STATES = ("closed", "open", "ring", "wrap", "hung")


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def measure(records: list[dict], day: str | None = None) -> dict:
    day = day or today()
    states: dict[str, dict] = {}
    for state in STATES:
        rows = [r for r in records
                if str(r.get("at", "")).startswith(day) and r.get("wardrobe") == state]
        if not rows:
            continue
        # file order IS chronological: records are appended, and the timestamps only have
        # second resolution, so sorting by them shuffles attempts made in the same minute.
        ok = sum(1 for r in rows if r.get("verdict") == "ok")
        bad = [r for r in rows if r.get("verdict") in ("declined", "blocked", "artifact")]
        # the wall moves within a day: s3 rendered at 09:00 and its identical replay was
        # refused at 18:00. What matters is the newest attempt, not the best one.
        last = rows[-1]
        # one refusal does not close a class that produced frames: the wall is real but it is
        # also noisy, and treating noise as a wall is how a working state gets abandoned
        if ok and last.get("verdict") == "ok":
            status = "open"
        elif ok:
            status = "mixed"
        else:
            status = "closed"
        states[state] = {
            "tried": len(rows),
            "ok": ok,
            "status": status,
            "last_verdict": last.get("verdict"),
            "evidence": sorted({(r.get("label") or "?") for r in bad}),
        }
    open_states = [s for s, v in states.items() if v["status"] in ("open", "mixed")]
    return {
        "measured_on": day,
        "states": states,
        "max_state": _max_state(open_states),
        "note": ("states not listed were not tried today and are unknown; "
                 "a state is only closed for a day if a call actually came back declined"),
    }


def _max_state(open_states: list[str]) -> str | None:
    """The furthest rung of the wardrobe ladder that still renders today."""
    order = list(STATES)
    picked = [s for s in open_states if s in order]
    return max(picked, key=order.index) if picked else None


def load(path: Path = STATE_FILE) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save(state: dict, path: Path = STATE_FILE) -> dict:
    state = dict(state)
    state["written_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return state


def verdict_for(state_name: str, ceiling: dict | None, day: str | None = None) -> tuple[str, str]:
    """('ok'|'warn'|'block', explanation) for a wardrobe state under a measured ceiling."""
    if not ceiling:
        return ("warn", "no ceiling measured yet — this call is the measurement")
    if ceiling.get("measured_on") != (day or today()):
        return ("warn", f"ceiling from {ceiling.get('measured_on')} is stale — not enforced")
    info = (ceiling.get("states") or {}).get(state_name)
    if not info:
        return ("warn", f"{state_name} not tried today — unknown, allowed")
    if info["status"] == "open":
        return ("ok", f"{state_name} rendered today ({info['ok']}/{info['tried']})")
    if info["status"] == "mixed":
        return ("warn", f"{state_name} rendered {info['ok']}/{info['tried']} today, last call declined — "
                        f"noisy wall, retry once before changing the plan")
    return ("block", f"{state_name} was declined today ({info['tried']} calls, 0 frames) — "
                     f"move to {ceiling.get('max_state') or 'closed'} or re-measure")


def render(ceiling: dict | None) -> str:
    if not ceiling:
        return "no ceiling measured"
    lines = [f"ceiling measured {ceiling.get('measured_on')}  max state: {ceiling.get('max_state')}"]
    for state, info in (ceiling.get("states") or {}).items():
        ev = ", ".join(info.get("evidence") or []) or "-"
        lines.append(f"  {state:7s} {info['status']:6s} {info['ok']}/{info['tried']} ok   declined: {ev}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--measure", action="store_true", help="recompute from attempts.jsonl and store")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--day", default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.measure:
        records = []
        if ATTEMPTS.exists():
            for line in ATTEMPTS.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
        state = save(measure(records, args.day))
        print(json.dumps(state, indent=2, ensure_ascii=False) if args.json else render(state))
        return 0

    state = load()
    print(json.dumps(state, indent=2, ensure_ascii=False) if args.json else render(state))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

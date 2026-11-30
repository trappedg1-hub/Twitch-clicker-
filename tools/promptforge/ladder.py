#!/usr/bin/env python3
"""ladder — what has been accepted, what the anchor is, and what the next frame must be.

The ladder is the production spine of day 8: s0 ... s5, one frame per rung, each one a
full generation from the day-7 canon. Two things kept going wrong without a state file:
a frame got approved in conversation but not recorded, so the next prompt was built from
memory; and a candidate was re-proposed after it had already been rejected.

State lives in deliverables/day8/ladder.json, which is committed with the frames it
describes. Approval is an explicit act and it records who approved what:

    python3 tools/promptforge/ladder.py --status
    python3 tools/promptforge/ladder.py --approve s3 --file deliverables/day8/final/t8_s3.png
    python3 tools/promptforge/ladder.py --next        # compiles the command for the next rung
    python3 tools/promptforge/ladder.py --sync --qc   # reconcile state with the files on disk

`--next` prints a spec JSON and the exact `cloud.py` command, so the next prompt starts
from the recorded anchor rather than from whatever was last pasted.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import qc  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
STATE = "deliverables/day8/ladder.json"

# The intended order. A rung is not a pose name — it is a beat of the sequence, and a
# rung may be tried with more than one candidate (s4 A and B) before one is approved.
PLAN = [
    {"id": "s0", "pose": "stretch", "wardrobe": "closed", "heat": "none"},
    {"id": "s1", "pose": "open_seated", "wardrobe": "open", "heat": "glow"},
    {"id": "s2", "pose": "side_saddle", "wardrobe": "wrap", "heat": "flushed"},
    {"id": "s3", "pose": "curl_foot", "wardrobe": "ring", "heat": "flushed"},
    {"id": "s4", "pose": "leg_over_armrest", "wardrobe": "ring", "heat": "flushed",
     "candidates": ["s4_a", "s4_b"]},
    {"id": "s5", "pose": "kneel_tall", "wardrobe": "ring", "heat": "sweat"},
]

ANCHOR = "deliverables/day7/canon2/t7_s0.png"


def fresh() -> dict:
    return {"anchor": ANCHOR, "face_ref": None, "format": "848x1264", "steps": []}


def load(path: Path) -> dict:
    if not path.exists():
        return fresh()
    return json.loads(path.read_text(encoding="utf-8"))


def save(state: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def step_of(state: dict, step_id: str) -> dict | None:
    for s in state["steps"]:
        if s["id"] == step_id:
            return s
    return None


def approve(state: dict, step_id: str, file: str | None = None, pose: str | None = None,
            wardrobe: str | None = None, heat: str | None = None, approved_by: str = "user",
            note: str = "") -> dict:
    plan = next((p for p in PLAN if p["id"] == step_id), {})
    step = step_of(state, step_id) or {"id": step_id}
    step.update({
        "pose": pose or step.get("pose") or plan.get("pose"),
        "wardrobe": wardrobe or step.get("wardrobe") or plan.get("wardrobe"),
        "heat": heat or step.get("heat") or plan.get("heat"),
        "file": file or step.get("file"),
        "status": "accepted",
        "approved_by": approved_by,
        "note": note,
    })
    if step_of(state, step_id) is None:
        state["steps"].append(step)
    state["steps"].sort(key=lambda s: _key(s["id"]))
    return step


def _key(step_id: str) -> tuple:
    digits = "".join(ch for ch in step_id if ch.isdigit()) or "99"
    return (int(digits), step_id)


def next_step(state: dict) -> tuple[dict, dict] | None:
    accepted = {s["id"] for s in state["steps"] if s.get("status") == "accepted"}
    for plan in PLAN:
        if plan["id"] not in accepted:
            return plan, state
    return None


def sync(state: dict, out_dir: str = "deliverables/day8/final", run_qc: bool = False) -> dict:
    """Mark rungs whose file exists, and record qc numbers for them."""
    found = []
    for plan in PLAN:
        path = ROOT / out_dir / f"t8_{plan['id']}.png"
        if not path.exists():
            continue
        step = step_of(state, plan["id"])
        rec = {"id": plan["id"], "file": str(path.relative_to(ROOT)), "exists": True}
        if step and step.get("status") == "accepted":
            rec["status"] = "accepted"
        if run_qc:
            rep = qc.check(path)
            rec["qc_ok"] = rep.ok
            rec["qc"] = {"edge_green": rep.edge_green, "detail": rep.detail,
                         "castor_runs": rep.castor_blobs, "notes": rep.notes}
        found.append(rec)
    return {"found": found}


def render_status(state: dict, synced: dict | None = None) -> str:
    lines = [f"anchor: {state['anchor']}   format: {state['format']}"]
    files = {f["id"]: f for f in (synced or {}).get("found", [])}
    lines.append(f"{'rung':5s} {'pose':18s} {'wardrobe':9s} {'status':10s} qc      file")
    for plan in PLAN:
        step = step_of(state, plan["id"]) or {}
        f = files.get(plan["id"], {})
        status = step.get("status", "pending")
        if f.get("qc_ok") is False:
            status += "/QC!"
        q = "" if "qc_ok" not in f else ("pass" if f["qc_ok"] else "FAIL")
        lines.append(f"{plan['id']:5s} {str(step.get('pose') or plan.get('pose')):18s} "
                     f"{str(step.get('wardrobe') or plan.get('wardrobe')):9s} {status:10s} "
                     f"{q:8s} {step.get('file') or f.get('file') or '-'}")
    return "\n".join(lines)


def render_next(plan: dict, state: dict) -> str:
    spec = {"label": plan.get("candidates", [plan["id"]])[0], "pose": plan["pose"],
            "wardrobe": plan["wardrobe"], "heat": plan["heat"], "anchor": state["anchor"],
            "notes": f"next rung {plan['id']}"}
    spec_path = f"deliverables/day8/explore/specs/{plan['id']}.json"
    return (f"next rung: {plan['id']}\n"
            f"spec:\n{json.dumps(spec, indent=2, ensure_ascii=False)}\n\n"
            f"python3 tools/promptforge/cloud.py --spec {spec_path} --write --out "
            f"deliverables/day8/prompts/t8_{plan['id']}.txt\n"
            f"# then generate from {state['anchor']} with that prompt,\n"
            f"# record: attempts.py --add --label {spec['label']} --pose {plan['pose']} "
            f"--wardrobe {plan['wardrobe']} --verdict ok|declined --file ...")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", default=STATE)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--next", action="store_true")
    ap.add_argument("--approve", metavar="RUNG")
    ap.add_argument("--file")
    ap.add_argument("--pose")
    ap.add_argument("--wardrobe")
    ap.add_argument("--heat")
    ap.add_argument("--note", default="")
    ap.add_argument("--sync", action="store_true")
    ap.add_argument("--qc", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    path = Path(args.state)
    if not path.is_absolute():
        path = ROOT / path
    state = load(path)
    synced = sync(state, run_qc=args.qc) if (args.sync or args.status) else None

    if args.approve:
        step = approve(state, args.approve, args.file, args.pose, args.wardrobe, args.heat,
                       note=args.note)
        save(state, path)
        print(json.dumps(step, indent=2, ensure_ascii=False)if args.json else
              f"approved {step['id']}: {step.get('pose')} / {step.get('wardrobe')} -> {step.get('file')}")
        return 0

    if args.sync:
        save(state, path)
        print(json.dumps(synced, indent=2, ensure_ascii=False))
        return 0

    if args.next:
        nxt = next_step(state)
        if not nxt:
            print("ladder complete")
            return 0
        print(render_next(nxt[0], state))
        return 0

    print(render_status(state, synced))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

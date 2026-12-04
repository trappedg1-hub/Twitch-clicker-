#!/usr/bin/env python3
"""artifacts — a risk score for stray limbs, built from the failures we actually had.

The literature on diffusion anatomy is consistent about the cause: an unpinned or overlapping
limb is ambiguous, and the model resolves the ambiguity by adding a copy. Every artefact we
have paid for is an instance of that sentence — a foot with no shin (e16), two feet floating
above a back (e28), a third arm (early L2), fused toes on a sole pushed into the lens (e19).

What can be done about it differs by environment. The usual advice — negative prompts,
inpainting, ControlNet pose skeletons, regional prompting, upscale-and-repair — needs a
negative field, a mask, a skeleton or a local pipeline. We have a single prompt field and one
reference image. So the whole mitigation budget goes into *positive, unambiguous geometry*,
and this module measures whether a prompt spends that budget:

    unpinned hand / foot      the limb has no place → the model invents a second one
    overlapping limbs         crossing, interlacing, limbs behind the body → merged forms
    limb toward the lens      foreshortening is the hardest case and the one that got e17 blocked
    joints at the frame edge  cropping at elbow/knee/wrist removes the context that anchors them
    second subject            any audience, mirror or second figure doubles the limb budget

The weights below are a heuristic fitted to 21 rendered frames, not a law: they say "this
sentence is shaped like the ones that came back wrong". Calibration is printed by `--calibrate`
so the claim stays checkable.

    python3 tools/promptforge/artifacts.py --file deliverables/day8/prompts/lab_e33.txt
    python3 tools/promptforge/artifacts.py --calibrate
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import anatomy  # noqa: E402
import corpus  # noqa: E402

ROOT = HERE.parents[1]

WEIGHTS = {
    "unpinned_hand": 30,
    "unpinned_foot": 25,
    "crossing": 15,
    "behind_body": 20,
    "toward_lens": 20,
    "joint_crop": 15,
    "dense_overlap": 10,
    "second_subject": 25,
}

CROSSING = re.compile(r"\b(cross(?:ed|es|ing)?|interlac\w+|tangled|knotted|braided)\b", re.I)
# "over her shoulder" is a gaze, not a limb: it was flagging every frame in which she looks
# back, which is most of the good ones
BEHIND = re.compile(r"\b(behind her (?:back|lower back)|behind her hips|behind her head)\b", re.I)
# the lens phrase only counts when a limb shares its clause — "her eyes come into the lens"
# is the face, and flagging it made the score useless
TOWARD_LENS = re.compile(r"\b(toward the lens|towards the lens|into the lens|to the camera|"
                         r"toward the camera|foreshorten\w*|toward the viewer)\b", re.I)
LIMB_WORD = re.compile(r"\b(foot|feet|toes|sole|soles|heel|heels|knee|knees|hand|hands|arm|arms|"
                       r"leg|legs|ankle|ankles|shin|shins|thigh|thighs)\b", re.I)


def _limb_toward_lens(pose: str) -> bool:
    # comma-level clauses: "her eyes come into the lens" and "her hands rest" are one sentence
    # but two clauses, and the lens phrase belongs to the eyes
    for clause in re.split(r"[;.,]", pose):
        if TOWARD_LENS.search(clause) and LIMB_WORD.search(clause):
            return True
    return False
CROP = re.compile(r"\b(out of frame|cropped|cut off by the frame|leaves the frame)\b", re.I)
SUBJECT = re.compile(r"\b(another|second figure|audience|mirror|reflection|two figures|"
                     r"someone else|viewer'?s hands|pov)\b", re.I)
OVERLAP = re.compile(r"\b(over|across|under|between|through|around|along)\b", re.I)

FIXES = {
    "unpinned_hand": "give each hand a place: 'her hands rest flat on the cushion', one clause per hand",
    "unpinned_foot": "chain each foot to its leg: 'the toes of both feet show behind her calves'",
    "crossing": "uncross: 'both knees folded back beside her hips' instead of crossed shins",
    "behind_body": "keep the limbs in front of the silhouette; a limb behind the back has no edges "
                   "of its own and gets duplicated",
    "toward_lens": "turn the foot in profile instead of into the lens — e17 was blocked this way",
    "joint_crop": "keep every joint inside the frame; a joint at the edge loses its anchors",
    "dense_overlap": "fewer spatial prepositions per clause: overlap is what merges forms",
    "second_subject": "one figure only; the audit is the limit, not the chair",
}


def score(text: str) -> dict:
    text = "\n".join(l for l in text.splitlines() if not l.startswith("#"))
    pose = corpus.split_blocks(text).get("POSE", text)
    anchors = anatomy.anchors(pose)

    hits: dict[str, int] = {}
    reasons: list[str] = []

    # the pin counts come from anatomy.check, which was validated against the frames that had
    # artefacts; counting them here again produced a second, worse opinion
    check = anatomy.check(pose) if pose else {"problems": ["no POSE block"]}
    pinned = {"arms": 2, "legs": 2}
    for problem in check.get("problems") or []:
        m = re.search(r"(arms|legs) pinned (\d)/(\d)", problem)
        if m:
            pinned[m.group(1)] = int(m.group(2))
        else:
            reasons.append(problem)
    if pinned["arms"] < 2:
        hits["unpinned_hand"] = 2 - pinned["arms"]
        reasons.append(f"hands pinned {pinned['arms']}/2")
    if pinned["legs"] < 2:
        hits["unpinned_foot"] = 2 - pinned["legs"]
        reasons.append(f"legs pinned {pinned['legs']}/2")

    if CROSSING.search(pose):
        hits["crossing"] = 1
        reasons.append("limbs cross or interlace: " + ", ".join(sorted({m.group(0).lower() for m in CROSSING.finditer(pose)})))
    behind = sorted({m.group(0).lower() for m in BEHIND.finditer(pose)})
    if behind:
        hits["behind_body"] = 1
        reasons.append("limbs placed behind the body: " + ", ".join(behind))
    if _limb_toward_lens(pose):
        hits["toward_lens"] = 1
        reasons.append("a limb points at the lens")
    if CROP.search(pose):
        hits["joint_crop"] = 1
        reasons.append("a joint sits at the frame edge")
    words = max(1, len(pose.split()))
    density = len(OVERLAP.findall(pose)) / words * 100
    if density > 6:
        hits["dense_overlap"] = 1
        reasons.append(f"overlap density {density:.1f} per 100 words")
    if SUBJECT.search(text):
        hits["second_subject"] = 1
        reasons.append("a second subject is implied")

    risk = min(100, sum(WEIGHTS[k] * v for k, v in hits.items()))
    level = "high" if risk >= 50 else ("medium" if risk >= 30 else "low")
    return {
        "risk": risk,
        "level": level,
        "reasons": reasons,
        "fixes": [FIXES[k] for k in hits],
        "anchors": anchors,
    }


def calibrate() -> list[dict]:
    """Score every prompt that rendered, next to the defect its frame actually had."""
    known = {
        "lab_e16": "dangling foot (no shin)",
        "lab_e28": "two feet floating above the back",
        "lab_e19": "fused toes on a sole toward the lens",
        "lab_e32": "pose drifted: legs crossed, not up",
    }
    rows = []
    for path in sorted((ROOT / "deliverables/day8/prompts").glob("lab_e*.txt")):
        label = path.stem
        if not (ROOT / "deliverables/day8/explore/lab" / f"{label.replace('lab_', '')}.png").exists():
            continue
        res = score(path.read_text(encoding="utf-8"))
        rows.append({"label": label, "risk": res["risk"], "level": res["level"],
                     "defect": known.get(label, ""), "reasons": res["reasons"]})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file")
    ap.add_argument("--text")
    ap.add_argument("--calibrate", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.calibrate:
        rows = calibrate()
        flawed = [r for r in rows if r["defect"]]
        clean = [r for r in rows if not r["defect"]]
        print(f"{'prompt':10s} {'risk':>4s} {'level':7s} defect")
        for r in sorted(rows, key=lambda r: -r["risk"]):
            print(f"{r['label']:10s} {r['risk']:4d} {r['level']:7s} {r['defect']}")
        if flawed:
            print(f"\nmean risk with a known defect: {sum(r['risk'] for r in flawed) / len(flawed):.0f}")
        if clean:
            print(f"mean risk without one:        {sum(r['risk'] for r in clean) / len(clean):.0f}")
        return 0

    text = args.text or ""
    if args.file:
        path = Path(args.file)
        text = (path if path.is_absolute() else ROOT / path).read_text(encoding="utf-8")
    if not text:
        ap.error("need --file, --text or --calibrate")

    res = score(text)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0
    print(f"artifact risk {res['risk']}/100 — {res['level']}")
    for r in res["reasons"]:
        print(f"  ! {r}")
    for f in res["fixes"]:
        print(f"  > {f}")
    return 1 if res["level"] == "high" else 0


if __name__ == "__main__":
    sys.exit(main())

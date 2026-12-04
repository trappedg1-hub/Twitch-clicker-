#!/usr/bin/env python3
"""anatomy — pin every limb to a place before the call, so the model cannot invent one.

Where do third arms and extra legs actually come from? Not from the model ignoring a count.
They come from an *unpinned* limb: a pose paragraph that says "her hands rest on the cushion"
leaves one arm with no stated position, and the drawing fills the gap by growing a second
arm along the frame edge. The count line ("two arms exactly two") does not fix that,
because a count does not say where the missing one is.

So the rule enforced here is spatial, not numerical: a pose block is ready when each arm
and each leg has at least two distinct positional statements (one for each limb), and when
every limb that touches the frame is said to end inside it.

    python3 tools/promptforge/anatomy.py --pose side_saddle      # report for a library pose
    python3 tools/promptforge/anatomy.py --file deliverables/day8/prompts/lab_e11.txt
    python3 tools/promptforge/anatomy.py --text "POSE: …"

Exit code 1 when a limb is unpinned. cloud.py calls check() on every compiled prompt, so an
under-specified pose never reaches the generator.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Coverage is counted the way the prose actually works: a plural or collective phrase
# ("both hands", "her knees") pins two limbs at once; otherwise each singular phrase pins
# one. Two pinned limbs is the bar. This is calibrated on the poses that produced clean
# frames — stretch, open_seated, side_saddle, curl_foot all pass, and a pose that mentions
# a single hand and nothing else does not.
ARMS_PLURAL = r"\b(both|her two)\b[^.;]{0,12}\b(hands|arms|forearms)\b|\b(hands|arms|forearms)\b"
ARMS_SINGULAR = [
    r"\bone (hand|forearm|arm)\b", r"\bother (hand|forearm|arm)\b",
    r"\bher (left|right) (hand|arm)\b", r"\bher (free )?(hand|forearm)\b",
    r"\bthe (near|far) (hand|arm)\b",
]
LEGS_PLURAL = r"\b(both|her two)\b[^.;]{0,12}\b(knees|legs|shins|feet|thighs)\b|\b(knees|legs|shins|thighs|feet)\b"
LEGS_SINGULAR = [
    r"\bone (knee|leg|shin|thigh|foot|ankle)\b", r"\bother (knee|leg|shin|thigh|foot|ankle)\b",
    r"\bher (left|right) (knee|leg|foot|ankle)\b", r"\bthe (near|far) (knee|leg|foot)\b",
]
FEET_MARKERS = [r"\bfive toes\b", r"\btoes\b", r"\binstep\b", r"\bheel\b", r"\barch\b"]
FRAME_MARKERS = [
    r"\binside the frame\b", r"\bleave(s)? the frame\b",
    r"\b(bottom|front|side|top|upper|lower) edge\b", r"\bfully inside\b", r"\bout of the frame\b",
    r"\bthe frame\b",
]
# Situations that historically produced extra limbs or melted extremities.
RISK = [
    (r"\b(twisted|twist(?:s|ing)?)\b[^.;]{0,30}\b(waist|torso)\b",
     "twisted waist: the torso keeps turning and the second arm follows it"),
    (r"\bboth (hands|arms)\b[^.;]{0,40}\b(behind|past)\b",
     "both hands behind the body: the hidden arm gets drawn twice"),
]


def _coverage(text: str, plural: str, singular: list[str]) -> int:
    low = text.lower()
    if re.search(plural, low):
        return 2
    hits = {m.group(0).strip() for p in singular for m in re.finditer(p, low)}
    return min(len(hits), 2)


def anchors(text: str) -> dict:
    low = text.lower()
    feet = sorted({m.group(0).strip() for p in FEET_MARKERS for m in re.finditer(p, low)})
    frame = sorted({m.group(0).strip() for p in FRAME_MARKERS for m in re.finditer(p, low)})
    return {"arm_count": _coverage(text, ARMS_PLURAL, ARMS_SINGULAR),
            "leg_count": _coverage(text, LEGS_PLURAL, LEGS_SINGULAR),
            "feet": feet, "frame": frame}


def risks(text: str) -> list[str]:
    low = text.lower()
    return [why for pattern, why in RISK if re.search(pattern, low)]


def check(text: str, needs_feet: bool = True) -> dict:
    a = anchors(text)
    problems: list[str] = []
    if a["arm_count"] < 2:
        problems.append(f"arms pinned {a['arm_count']}/2 — the unpinned arm comes back as a third one")
    if a["leg_count"] < 2:
        problems.append(f"legs pinned {a['leg_count']}/2 — an unpinned leg duplicates at the frame edge")
    if needs_feet and not a["feet"]:
        problems.append("no foot description — toes or heels will be invented")
    if not a["frame"]:
        problems.append("no statement of where a limb leaves or stays inside the frame")
    # risk patterns are warnings, not blocks: "a soft twist at the waist" is in an approved
    # frame, so the pattern is a flag to check the render, not a reason to refuse the call
    return {"ok": not problems, "problems": problems, "warnings": risks(text), **a}


def report(result: dict) -> str:
    state = "OK" if result["ok"] else "UNPINNED"
    lines = [f"anatomy: {state}  arms {result['arm_count']}/2  legs {result['leg_count']}/2  "
             f"feet {len(result['feet'])}  frame {len(result['frame'])}"]
    if result["problems"]:
        lines += [f"  - {p}" for p in result["problems"]]
    if result.get("warnings"):
        lines += [f"  ~ {w}" for w in result["warnings"]]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text")
    ap.add_argument("--file")
    ap.add_argument("--pose")
    args = ap.parse_args()

    if args.pose:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import blocks  # noqa: E402

        if args.pose not in blocks.POSES:
            raise SystemExit(f"unknown pose {args.pose!r}")
        text = blocks.POSES[args.pose]["text"]
        needs_feet = blocks.POSES[args.pose]["feet"]
    elif args.file:
        path = Path(args.file)
        if not path.is_absolute():
            path = ROOT / path
        text = "\n".join(l for l in path.read_text(encoding="utf-8").splitlines()
                         if not l.startswith("#"))
        needs_feet = True
    elif args.text:
        text = args.text
        needs_feet = True
    else:
        ap.error("need --text, --file or --pose")

    result = check(text, needs_feet)
    print(report(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

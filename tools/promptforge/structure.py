#!/usr/bin/env python3
"""structure — the two boxes, and the four motions that make a pose read as a body instead of a shape.

This file is not a list of adjectives. It is the set of *relationships* that decide whether a pose
holds together, because those are what a prompt can state as a fact and a renderer can honour:

    the pelvis is a box. The two points at the front of it — the anterior superior iliac spines —
    define its front plane. A line between them is the hip line, and every waistband, hem and
    stocking top in the frame has to sit on that line or the garment floats.

    the ribcage is the second box, and its tilt is almost always *opposite* the pelvis. That
    opposition is contrapposto; it is what makes a standing figure look alive rather than pasted.

    the two boxes also twist against each other. Four motions, and every pose is some mix of them:
    tilt (forward/back), lean (side to side), twist (ribcage and pelvis facing different ways), and
    foreshortening (a form coming at the lens compresses).

The measurements, from the construction literature (oboe's pelvis-first method, Proko's robo-bean,
the anime construction curriculum, artwod's paintover series):

    hip width       1.5-2 heads; wider than the ribcage in the genre's female build
    waist           about 1.5 thighs at the narrowest
    thigh : shin    the thigh (hip to knee) is roughly the shin (knee to heel), 1 : 1
    knee            a compact joint, not a length of pipe: the patella reads as two soft bumps
    ankle           narrow, inner malleolus higher than the outer
    thigh gap       exists only while the pelvis tilts and the femurs angle out — it is a
                    consequence of stance, never a default
    centre of gravity  a plumb line from the pit of the neck falls over the loaded foot

The two failures these exist to catch are the ones this project kept making:

    "knees and ankles like pipes" — parallel tubes with no taper and no turn, which is what a
    diffusion model draws when the prompt says "long legs" and nothing else;
    "shoulders and hips parallel" — the dead pin-up, limbs placed but weight never shifted.

    python3 tools/promptforge/structure.py --list
    python3 tools/promptforge/structure.py --anchor hip_line,weight --anchor thigh
    python3 tools/promptforge/structure.py --check deliverables/day8/prompts/t8_s16_a.txt
    python3 tools/promptforge/structure.py --contrapposto left
    python3 tools/promptforge/structure.py --proportion
"""

from __future__ import annotations

import argparse
import json
import re
import sys

# Each anchor is one relationship, written as a drawing fact in about 170-220 characters. They are
# composed by `block()` and, like everything else here, they compete for the 4000-character budget.
ANCHORS: dict[str, str] = {
    "hip_line": (
        "ANCHOR: the line across the two points at the front of her pelvis is the line every band "
        "answers to — the hem, the stocking top and the edge of the suit all sit on that tilt, not "
        "on the horizontal of the frame."),
    "shoulder_line": (
        "ANCHOR: her shoulder line and her hip line run at different angles and cross, the ribcage "
        "turned a little against the pelvis, so the torso twists between the two instead of standing "
        "as one flat board."),
    "weight": (
        "ANCHOR: her weight is on one side — that hip higher, that knee straighter, the other leg "
        "bent and taking none of it; a plumb line from the pit of her neck falls over the loaded "
        "foot, and the cushion gives under her seat on that side."),
    "thigh": (
        "ANCHOR: the thigh is a tapered cylinder, widest where it leaves the pelvis and narrowing "
        "to the knee; the quadriceps face is a flat plane turned to the lens and the hamstring "
        "behind it is the round curve, and the two meet at a soft edge, not a line."),
    "knee": (
        "ANCHOR: the knee is a compact joint, shorter than it feels — the patella two soft bumps "
        "with a dip between them, the mass of the calf starting below it, not a length of pipe from "
        "hip to ankle."),
    "calf": (
        "ANCHOR: the calf fills high and to the outside, then tapers hard into a narrow ankle; the "
        "inner ankle bone sits higher than the outer, so the leg has a front and a back."),
    "spine": (
        "ANCHOR: her spine keeps its S even seated — the lower back losing its curve into the "
        "cushion and the ribcage lifted off it, the neck coming forward over the chest."),
    "gap": (
        "ANCHOR: the gap between her thighs is a consequence of the stance — the femurs angled out "
        "from a tilted pelvis — and closes as soon as the legs come together."),
    "foreshortening": (
        "ANCHOR: what comes toward the lens compresses — the thigh turned to it shows its widest "
        "round contour and a short length, the one going away hides its curve behind the hip."),
    "torso_twist": (
        "ANCHOR: the ribcage and the pelvis face different directions; the waist between them is "
        "where the skin draws into a diagonal fold, and the navel has moved off the centre line "
        "toward the turn."),
}

REQUIRED = ("hip_line", "shoulder_line", "weight")

LANDMARKS: dict[str, str] = {
    "hip_line": r"hip line|line across (?:her|the) (?:hips|pelvis)|asi[s]?|points? at the front of",
    "shoulder_line": r"shoulder line|line across (?:her|the) shoulders|shoulders and hips",
    "weight": r"weight (?:is )?on|loaded (?:foot|leg|hip)|standing leg|plumb line|contrapposto",
    "taper": r"tapered|narrow(?:s|ing)? to|widest .{0,20}narrow",
    "joint": r"\bknee\b|patella|malleolus|ankle bone",
    "twist": r"twist(?:s|ed|ing)?|turned .{0,20}against|faces? the other",
}


def block(names: list[str] | None = None, limit: int = 3) -> str:
    """Two or three anchors, best first — the budget never allows more than three."""
    order = names or ["hip_line", "shoulder_line", "weight"]
    unknown = [n for n in order if n not in ANCHORS]
    if unknown:
        raise KeyError(f"unknown anchors {unknown}; try {sorted(ANCHORS)}")
    return "\n\n".join(ANCHORS[n] for n in order[:limit])


def check(text: str) -> dict:
    found = {name: bool(re.search(pattern, text, re.I)) for name, pattern in LANDMARKS.items()}
    return {"ok": all(found[n] for n in REQUIRED), "found": found,
            "missing": [n for n in REQUIRED if not found[n]]}


def contrapposto(side: str = "left") -> str:
    """The same fact as two sentences, for the poses where the tilt has to be named out loud."""
    other = "right" if side == "left" else "left"
    return (f"her weight is on the {side} hip, so that hip is the high one and her {other} knee is "
            f"the bent one; her ribcage tilts the other way and her {side} shoulder sits lower "
            f"than the {other}.")


# The canon numbers, in one place, so a prompt check and a sheet review use the same ones.
PROPORTION = {
    "hip_width_heads": (1.5, 2.0),
    "waist_to_thigh": 1.5,
    "thigh_to_shin": 1.0,
    "head_count": (6.5, 7.5),
    "shoulder_to_hip": 0.9,
    "knee_height_of_body": 0.28,
}


def main() -> int:
    ap = argparse.ArgumentParser(description="anatomy — the relationships a pose has to keep")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--anchor", action="append", metavar="NAME",
                    help="one or more anchors, in order (default: hip_line, shoulder_line, weight)")
    ap.add_argument("--check", metavar="PROMPT")
    ap.add_argument("--contrapposto", choices=("left", "right"))
    ap.add_argument("--proportion", action="store_true")
    args = ap.parse_args()

    if args.list:
        for name, text in ANCHORS.items():
            print(f"{name:15s} {len(text):4d}  {text[:66]}…")
        print("\nrequired:", ", ".join(REQUIRED))
        print("proportion:", json.dumps(PROPORTION))
        return 0
    if args.check:
        text = open(args.check, encoding="utf-8").read()
        result = check(text)
        print(f"{args.check}: {'ok' if result['ok'] else 'missing ' + ', '.join(result['missing'])}")
        return 0 if result["ok"] else 1
    if args.contrapposto:
        print(contrapposto(args.contrapposto))
        return 0
    if args.proportion:
        print(json.dumps(PROPORTION, indent=1))
        return 0
    # --anchor accepts repeats and comma lists: "hip_line,weight" is one argument on a shell
    names = [n.strip() for arg in (args.anchor or []) for n in arg.split(",") if n.strip()]
    print(block(names or None))
    return 0


if __name__ == "__main__":
    sys.exit(main())

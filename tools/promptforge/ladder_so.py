#!/usr/bin/env python3
"""ladder_so — the ladder Jack approved on `j19`.

`j19` was approved by eye ("s0 утверждаю") and it becomes the floor, not the ceiling:

    s0  j19 as shot — seated, knit rolled to a band on the chest, skirt unzipped on one hip,
        the stocking top reading across the thigh
    s1  + the soles turned square to the lens: legs folded up on the seat, toes spread
    s2  + the knit rolled all the way to the waist, sleeves still on, nothing under it
    s3  + the skirt pushed down to the hips and hanging off one thigh, both soles up,
        her hands behind her on the seat, the back arched

Every rung keeps the acceptance set: one figure, the whole chair, the crown clear of the top
edge, the castors above the bottom edge, flat green, close, no text. Nothing is taken off.

    python3 tools/promptforge/ladder_so.py --bar
    python3 tools/promptforge/ladder_so.py --build s1 --out deliverables/day10/prompts/t10_s1.txt
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import heat as heat_mod  # noqa: E402
import intensity as int_mod  # noqa: E402

BASE = ROOT / "deliverables/day10/prompts/t10_s0.txt"
BUDGET = 4000

KNIT_SLEEVES = ("the sleeves still on both arms, the cuffs at her wrists, nothing under the knit, "
                "the cloth see-through where it pulls and clinging, her shape showing through it")

FEET = ("both soles turned square to the lens with the toes spread and the arch taut, the pantyhose "
        "thin and see-through over the ball of the foot")

SIT = ("she sits back on the seat with her weight on her tailbone, both legs folded up and pulled in, "
       + FEET)

TAIL = ("her ribcage turned to the lens, her back arched and her head dropped back so the throat is "
        "one lit line, her chest lifted to the lens and open, no arm across it, both hands at the edge "
        "of the seat behind her with the knuckles pale, her thighs pressed hard together, her breath "
        "caught, her mouth open and panting, her heel lifted, a strip of bare skin at the hip, her "
       "toes curled, flushed to the ears")

SKIRT_ON_HIP = ("the skirt unzipped and hanging open, sliding down over one hip, still on, its "
                "waistband riding at the top of her thigh and the elastic biting into the flesh, the "
                "slit gaping open to the hip")

SKIRT_LOWER = ("the skirt pushed down over her hips and hanging off one thigh, still on, the "
               "waistband at the top of the thigh and the elastic biting into the flesh, the slit "
               "gaping to the hip")

RUNGS: dict[str, dict] = {
    "s0": {},
    "s1": {
        "camera": ("camera low at the level of the seat, very close, the lens a forearm from her "
                   "soles, tilted steeply up"),
        "pose": SIT + ", " + TAIL + ", one shoulder completely bare, her thighs trembling",
        "state": ("the knit three sizes too small, worn off both shoulders and rolled down to her "
                  "chest as a band, nothing under it, " + KNIT_SLEEVES + ", " + SKIRT_ON_HIP +
                  ", sheer pantyhose unbroken to the toes, both shoes on, each strap buckled"),
        "heat": ("her soles to the lens with the inner thigh flattened against the other, the seat "
                 "full behind her in two clear masses with the fold under each buttock, sweat beads "
                 "at the temple and the throat, the damp patch at the collar darker where it meets "
                 "the skin"),
    },
    "s2": {
        "camera": ("camera low at the level of the seat, very close, the lens a forearm from her "
                   "soles, tilted steeply up"),
        "pose": SIT + ", " + TAIL + ", one shoulder completely bare, her thighs trembling, "
                 "shivering, her eyes through her lashes",
        "state": ("the knit three sizes too small, worn off both shoulders and rolled down to her "
                  "waist and worn there as a band round her middle, nothing under it, " +
                  KNIT_SLEEVES + ", " + SKIRT_LOWER +
                  ", sheer pantyhose unbroken to the toes, both shoes on, each strap buckled"),
        "heat": ("her soles to the lens with the inner thigh flattened and the flesh of one "
                 "compressing on the other, the seat in two clear masses with the fold under each "
                 "buttock, sweat beads at the temple and the throat, sweat running down the throat, "
                 "the damp patch at the collar"),
    },
    "s3": {
        "camera": ("camera low at the level of the seat, very close, the lens a hand's width from "
                   "the sole of her near foot, tilted steeply up"),
        "pose": (SIT + ", " + TAIL +
                 ", gripping the seat edge, one shoulder completely bare, shivering, her thighs "
                 "trembling, her eyes through her lashes"),
        "state": ("the knit three sizes too small, worn off both shoulders and rolled down to her "
''                  "waist as a band, nothing under it, the sleeves still on both arms, the cloth "
                  "soaked and see-through where it pulls, clinging, her shape showing through, "
                  + SKIRT_LOWER +
                  ", sheer pantyhose unbroken to the toes, both shoes on, each strap buckled"),
        "heat": ("her near sole filling the corner of the frame, the skin reading through the "
                 "pantyhose, the inner thigh and the fold under each buttock, the seat in two clear "
                 "masses, her toes curled with the arch taut, sweat beads at the temple, the damp "
                 "patch at the collar darker where it meets the skin"),
    },
}

BLOCK = re.compile(r"(?m)^([A-Z][A-Z ]+): ?")


def split(text: str) -> list[tuple[str, str]]:
    marks = [(m.start(), m.group(1)) for m in BLOCK.finditer(text)]
    head = text[:marks[0][0]]
    out = [("", head)]
    for i, (start, name) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        body = text[start + len(name) + 2:end].rstrip()
        if body.endswith("."):
            body = body[:-1]
        out.append((name, body))
    return out


def build(rung: str, base: Path = BASE) -> str:
    rung = rung.lower()
    patch = RUNGS[rung]
    parts = []
    for name, body in split(base.read_text()):
        if name == "":
            parts.append(body.rstrip() + "\n")
            continue
        key = {"CAMERA": "camera", "POSE": "pose", "STATE": "state", "HEAT": "heat"}.get(name)
        if key and key in patch:
            body = patch[key]
        parts.append(f"\n{name}: {body}.")
    text = "".join(parts)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def score(text: str) -> dict:
    h = heat_mod.score(text)
    i = int_mod.score(text)
    return {"rung": None, "heat": round(sum(h["axes"][a]["points"] for a in h["axes"]) / h["max"] * 100),
            "intensity": i["total"], "level": i["name"], "chars": len(text),
            "budget_ok": len(text) <= BUDGET}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--bar", action="store_true")
    args = ap.parse_args()

    if args.build:
        text = build(args.build)
        s = score(text)
        if args.out:
            Path(args.out).write_text(text)
            print(f"{args.out}  {s['chars']} chars", file=sys.stderr)
        print(f"{args.build}: heat {s['heat']}  intensity {s['intensity']} {s['level']}  {s['chars']} chars")
        return 0

    for rung in RUNGS:
        s = score(build(rung))
        level = s["level"]
        print(f"{rung}  heat {s['heat']:3d}  intensity {s['intensity']:4.1f} {level:11s} "
              f"{s['chars']:4d} chars  budget {'ok' if s['budget_ok'] else 'OVER'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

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

KNIT_SLEEVES = ("sleeves still on both arms, cuffs at her wrists, the cloth clinging where it pulls, "
                "her shape showing through it")

FEET = ("both shoes off and out of frame, the pantyhose taut over her bare soles, the soles turned "
        "square to the lens, the toes spread, the arch taut")

# the drift guard: on `s1` the knit came back as a boat-neck band and the skirt lost its zip tape,
# i.e. a different costume with the same palette. s0 is the reference for the clothes, so every rung
# above it names the same two pieces before it changes their state.
FRAMING_RUNG = ("the whole figure in frame — green above her crown, both soles fully inside the "
                "bottom edge with green under the castors")

BODY_RUNG = ("exactly the build of reference 1 — full chest, a waist barely wider than one thigh, "
             "hips wide past the frame line, the seat full and heavy with a fold under each buttock, "
             "two clear masses and the crease between them, full thighs and calves")

MOOD_RUNG = ("her half-lowered lids on the lens, then shut, her mouth open and gasping, her lip "
             "caught between her teeth, holding her breath, flushed red to the ears, the heat in her "
             "cheeks, a bead of sweat running down the throat")

SAME_CLOTHES = ("the same two pieces as the reference — the turtleneck with its collar round her "
                "throat, sleeves to the wrists, the same wool skirt with its zip tape and slit, only "
                "their state changes, the knit three sizes too small")

SIT = ("she sits back on the seat with her weight on her tailbone, both legs folded up and pulled in, "
       + FEET)

TAIL = ("her ribcage turned to the lens, her back arched and her head dropped back, her eyes into the "
        "lens, her chest lifted to the lens and open, no arm across it, gripping the edge of the seat "
        "behind her, the knuckles pale, her thighs pressed hard together so the inner thigh flattens "
        "against the other, her breath caught, her mouth open and panting, a strip of bare skin at the "
        "hip, her toes curled, flushed to the ears")

SKIRT_ON_HIP = ("the skirt unzipped and hanging open over one hip, still on, its waistband at the "
                "top of her thigh, the elastic biting into the flesh, the slit gaping to the hip")

SKIRT_LOWER = ("the skirt pushed down over her hips, still on, the "
               "waistband at the top of the thigh, the elastic biting into the flesh, the slit gaping "
               "to the hip")

RUNGS: dict[str, dict] = {
    "s0": {},
    "s1": {
        "camera": ("camera low at the level of the seat, very close, the lens a forearm from her "
                   "soles, tilted steeply up"),
        "pose": SIT + ", " + TAIL + ", her heel lifted, one shoulder completely bare, her thighs trembling",
        "state": (SAME_CLOTHES + ", worn off both shoulders and rolled down to her chest as a band, "
                  "nothing under it, " + KNIT_SLEEVES + ", " + SKIRT_ON_HIP +
                  ", sheer pantyhose unbroken to the toes"),
        "count": ("two hands of four fingers and a thumb each, five castors, no shoes in frame, one "
                  "chair, nothing on her head but her hair — no headphones, no glasses"),
        "framing": FRAMING_RUNG,
        "mood": MOOD_RUNG,
        "body": BODY_RUNG,
        "light": ("a hard warm key from the lower left, a hot violet rim behind; speculars on the thigh "
                  "and the shin, sweat at the throat"),
        "heat": ("her soles to the lens with the inner thigh flattened against the other, her chest "
                 "flushed, the seat full behind her in two clear masses with the fold under each "
                 "buttock, sweat beads at the temple, the collar soaked and see-through at the throat"),
    },
    "s2": {
        "camera": ("camera low at the level of the seat, very close, the lens a forearm from her "
                   "soles, tilted steeply up"),
        "pose": SIT + ", " + TAIL + ", her heel lifted, one shoulder completely bare, her thighs "
                 "trembling, her eyes through her lashes",
        "state": (SAME_CLOTHES + ", worn off both shoulders and rolled to her waist as a band under "
                  "her breast, sleeves on both arms, cuffs at her wrists, the cloth clinging where it "
                  "pulls, her shape showing through it, " + SKIRT_LOWER +
                  ", sheer pantyhose unbroken to the toes"),
        "count": ("two hands of four fingers and a thumb each, five castors, no shoes in frame, one "
                  "chair, nothing on her head but her hair — no headphones, no glasses"),
        "framing": FRAMING_RUNG,
        "mood": MOOD_RUNG,
        "body": BODY_RUNG,
        "light": ("a hard warm key from the lower left, a hot violet rim behind; speculars on the thigh "
                  "and the shin, sweat at the throat"),
        "heat": ("her soles to the lens, the flesh of one thigh compressing on the other, the inner "
                 "thigh flattened, her chest flushed, the seat full behind her, two clear masses, "
                 "sweat beads at the temple, the collar soaked and see-through at the throat"),
    },

    "s3": {
        "camera": ("camera low at the level of the seat, very close, the lens a hand's width from "
                   "the sole of her near foot, tilted steeply up"),
        "pose": (SIT + ", " + TAIL + ", one shoulder completely bare, her thighs trembling, her eyes "
                 "through her lashes, her heel lifted"),
        "state": (SAME_CLOTHES + ", worn off both shoulders and rolled to her waist as a band, "
                  "sleeves on both arms, soaked and see-through where it pulls, clinging, " + SKIRT_LOWER +
                  ", sheer pantyhose unbroken to the toes"),
        "count": ("two hands of four fingers and a thumb each, five castors, no shoes in frame, one "
                  "chair, nothing on her head but her hair — no headphones, no glasses"),
        "framing": FRAMING_RUNG,
        "mood": MOOD_RUNG,
        "body": BODY_RUNG,
        "light": ("a hard warm key from the lower left, a hot violet rim behind; speculars on the thigh "
                  "and the shin, sweat at the throat"),
        "heat": ("her near sole filling the corner of the frame, the skin reading through the "
                 "pantyhose, the inner thigh and the fold under each buttock, the seat in two clear "
                 "masses, her toes curled with the arch taut, her chest flushed, sweat beads at the "
                 "temple, the damp patch at the collar"),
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
        key = {"CAMERA": "camera", "POSE": "pose", "STATE": "state", "HEAT": "heat",
               "COUNT": "count", "LIGHT": "light", "MOOD": "mood", "BODY": "body",
               "FRAMING": "framing"}.get(name)
        if key and key in patch:
            body = patch[key]
        parts.append(f"\n{name}: {body}.")
    text = "".join(parts)
    if rung != "s0":
        # the shoes come off on this ladder: leaving the heels in OUTFIT and "no shoes in frame" in
        # COUNT put two contradictions in one prompt, and the frame obeyed the OUTFIT line
        text = text.replace("black pointed-toe kitten heels with a strap across each instep",
                            "her feet out of the kitten heels, the shoes out of frame")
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

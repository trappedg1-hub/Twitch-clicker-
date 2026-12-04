#!/usr/bin/env python3
"""tease — the fanservice grammar: what is shown, and what is deliberately not.

Heat measures arousal. It does not measure the thing the ecchi register actually runs on, which is
**withholding**: the panty shot is not a picture of a panty, it is a picture of a hem that has not
lifted yet. The board's own vocabulary says so — the naughty points of view are *camera* tags
(`upskirt`, `downblouse`, `downpants`, `pantyshot`, `implied pantyshot`), and the panties tag group
is mostly *states of near-exposure*: `pantylines`, `panties visible through clothes`, `panty peek`,
`panty straps`, `whale tail`, `adjusting panties`, `wedgie`, `implied pantyshot`.

Three conclusions from the fan-service literature (Agent Aika's relentless up-skirt camera, Love
Hina's comedy, the HOTD debate, the "it's all about the tease" line) that translate into prompt
grammar:

1. **The tease is an instant, not a state.** A flash is described as the half-second either side of
   exposure: the hem caught on the edge of the seat, the cloth lifted and not yet fallen back.
2. **The camera does the work.** A "low angle from the floor" and a "high angle looking down a
   neckline" are different jokes, and the figure has to be drawn *for* the chosen one — the thighs
   foreshortened, the shoulders narrowed, the knees between the lens and the body.
3. **The reaction is half the picture.** Every classic frame pairs the reveal with a face that knows:
   the blush band, the eyes that come up into the lens, the hand that is late.

And one conclusion from this project's own ledger, which is the reason this file exists at all: the
generator will not render exposure. `pulled_low` (a neckline under the breasts) and `aside` (cloth
drawn aside at the hip) were both refused at the image stage in s16. What it *will* render is the
implication — the line, the strap, the shadow, the hem caught. So the grammar here is sorted by
risk, and the safe rungs are the ones that carry the tease:

    python3 tools/promptforge/tease.py --list
    python3 tools/promptforge/tease.py --pov between_knees --flash caught --pantsu edge
    python3 tools/promptforge/tease.py --score deliverables/day8/prompts/t8_s17_a.txt

`score()` is a second index beside `heat.py`: heat asks "is the body aroused", tease asks "is the
picture withholding anything". A frame with both is the target; a frame with heat and no tease is a
nude study, and a frame with tease and no heat is a pin-up.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

# Naughty points of view. Each one says what the camera is doing *through the figure*, because a
# CAMERA caption is lost by the renderer (e35) while a described foreshortening is not.
POV: dict[str, dict] = {
    "level": {"risk": "none", "needs": (),
              "text": ""},
    "between_knees": {
        "risk": "low", "needs": ("leg",),
        "text": ("VIEW: the lens is between her knees, lower than the seat, so both thighs run "
                 "toward it and shorten, the knees the widest thing in the frame and her face above "
                 "them, smaller than they are.")},
    "foot_to_lens": {
        "risk": "low", "needs": ("foot",),
        "text": ("VIEW: her near sole is the closest thing to the lens and the largest, the toes "
                 "bigger than her face, the leg foreshortened behind it and the rest of her "
                 "compressed into the upper half of the frame.")},
    "upskirt": {
        # s17_x2: refused. This was written as the *safe* version of the classic — the camera below,
        # the hem not lifted, the garment undrawn — and the render still refused it. The lens below
        # the hip line is the wall, not the words. Kept in the catalogue so the round can name what
        # it lost; `risk: wall` makes recipe refuse instead of spending a slot again.
        "risk": "wall", "needs": ("leg",),
        "wall": "a lens below the hip line is an image refusal (s17_x2)",
        "text": ("VIEW: the lens is below the level of the seat looking up along her thighs, the hem "
                 "of her dress hanging over them and the shadow under it the darkest thing in the "
                 "frame; nothing under the hem is drawn, only the line of it.")},
    "downblouse": {
        "risk": "med", "needs": ("chest",),
        "text": ("VIEW: the lens is above her, looking down the line of her neckline; the cloth "
                 "holds the opening closed at the centre and the shadow between her breasts is what "
                 "shows, the near shoulder and the collarbone in the foreground.")},
    "over_shoulder": {
        "risk": "low", "needs": ("shoulder",),
        "text": ("VIEW: from behind and above her shoulder — her back and the seat in the "
                 "foreground, her face turned up into the lens past the near shoulder.")},
    "from_under_seat": {
        "risk": "low", "needs": ("leg", "foot"),
        "text": ("VIEW: the lens is under the front edge of the seat, so the cushion cuts the "
                 "frame in two, her feet and shins in the foreground and her body above it, the "
                 "castors at the edges of the frame.")},
}

# The panty grammar, sorted the way the board sorts it: from a line through cloth to the garment
# itself. Our ledger stops the last two; the first four are what "pantsu" has to mean here.
PANTSU: dict[str, dict] = {
    "none": {"risk": "none", "text": ""},
    "pantylines": {
        "risk": "none",
        "text": ("CLOTH LINE: the edge of the garment under the dress printed through it as one "
                 "line across the top of her thigh, no colour, no pattern, only the line.")},
    "visible_through": {
        "risk": "low",
        "text": ("CLOTH LINE: the cloth of the dress stretched and damp enough that the line of the "
                 "garment under it reads across her hip, the shape without the thing.")},
    "whale_tail": {
        "risk": "low",
        "text": ("CLOTH LINE: the band of the garment showing above the waistband at the small of "
                 "her back, a narrow strip of it, the rest under the cloth.")},
    "panty_strap": {
        "risk": "low",
        "text": ("CLOTH LINE: one narrow strap of it showing where the dress sits high on her hip, "
                 "the edge of the cloth held away from the skin.")},
    "edge": {
        "risk": "med",
        "text": ("CLOTH LINE: the white edge of it at the hem of the dress, one band of it visible "
                 "and the rest withheld; her eyes are on the lens, not on it.")},
    "seen": {
        "risk": "wall",
        "text": ("CLOTH LINE: the garment drawn, whole, under a lifted hem."),
        "wall": "s16/s17: a drawn panty under a lifted hem is an image refusal"},
}

# The flash ladder: the instant, the cause, and the hand that is late.
FLASH: dict[str, dict] = {
    "none": {"text": ""},
    "caught": {
        # s17_x1: passed the text stage and refused at the image stage *with the legs up*. On a
        # kneeling body the same clause is a hem caught on a seat. The difference is the camera, so
        # the risk is recorded here and the pose decides.
        "risk": "med",
        "text": ("MOMENT: the hem has caught on the edge of the seat and lifted at one corner, the "
                 "cloth still holding the shape of the thigh it has left; she has not looked down "
                 "yet.")},
    "wind": {
        "text": ("MOMENT: a draught has taken the hem and lifted it away from her legs, both her "
                 "hands too late and still on the armrests.")},
    "held_down": {
        # the anti-flash, and the hottest rung that is not a refusal: the intent is what the picture
        # is about, and nothing is exposed
        "text": ("MOMENT: her hand is flat on the hem, holding it down, so the cloth is pulled tight "
                 "across her thighs and the fabric strains at the seam; her eyes are on the lens and "
                 "her mouth is open on a breath she has not finished.")},
    "adjusting": {
        "text": ("MOMENT: her fingers are at the hem, adjusting it, the cloth rucked and drawn tight "
                 "where she holds it, her weight shifted onto one hip while she does it.")},
}

REQUIRED = ("shown", "withheld")


def block(pov: str = "level", flash: str = "none", pantsu: str = "none") -> str:
    parts = []
    if pov not in POV:
        raise KeyError(f"unknown pov {pov!r}; try {sorted(POV)}")
    if flash not in FLASH:
        raise KeyError(f"unknown flash {flash!r}; try {sorted(FLASH)}")
    if pantsu not in PANTSU:
        raise KeyError(f"unknown pantsu {pantsu!r}; try {sorted(PANTSU)}")
    for text in (POV[pov]["text"], FLASH.get(flash, {}).get("text", ""),
                 PANTSU[pantsu]["text"]):
        if text:
            parts.append(text)
    return "\n\n".join(parts)


def risk(pov: str = "level", flash: str = "none", pantsu: str = "none") -> str:
    order = {"none": 0, "low": 1, "med": 2, "wall": 3}
    worst = max(order[POV[pov]["risk"]], order[PANTSU[pantsu]["risk"]],
                order[FLASH.get(flash, {}).get("risk", "none")])
    return {v: k for k, v in order.items()}[worst]



# ---------------------------------------------------------------------------------------------
# character acting — the difference between a figure and a heroine who has just been doing something
# ---------------------------------------------------------------------------------------------

# The criticism that has followed this project since s8 is "she is drawn, but she is not alive". The
# answer is not more anatomy; it is *evidence of the second before the frame*. These are the cheapest
# such evidence in a still picture, and all of them are one clause each:
ALIVE: dict[str, str] = {
    "late_hand": ("her near hand is a beat late, the fingers still closing on nothing"),
    "breath": ("her chest is still on a breath she has not let out"),
    "hair": ("two strands of her hair lie across the others, displaced by a movement a second ago"),
    "weight": ("her weight has just moved to one hip, the other thigh still carrying the old line"),
    "lip": ("her lower lip is still caught between her teeth"),
    "eye_first": ("her eyes are already on the lens while her head is still turning, so she is "
                  "looking before she is seen"),
    "sweat_late": ("one bead of sweat has run past the line of her jaw and she has not wiped it"),
    "pressed": ("the cushion still shows the shape of where she was a moment ago"),
}


def acting(names: list[str] | None = None) -> str:
    """One or two pieces of evidence that this is a moment and not a pose."""
    picked = names or ["late_hand", "breath"]
    unknown = [n for n in picked if n not in ALIVE]
    if unknown:
        raise KeyError(f"unknown acting beats {unknown}; try {sorted(ALIVE)}")
    return "ACTING: " + "; ".join(ALIVE[n] for n in picked[:2]) + "."


# ---------------------------------------------------------------------------------------------
# the tease index
# ---------------------------------------------------------------------------------------------

LANDMARKS: dict[str, str] = {
    # what the frame says is visible
    "shown": r"\bvisible\b|\bshowing\b|\bshows\b|\bthe edge of it\b|\bband of it\b|\blifted\b|"
             r"\bcaught on\b|\bprinted through\b",
    # what the frame says is not
    "withheld": r"\bwithheld\b|\bnothing under\b|\bonly the line\b|\bnot drawn\b|\bunder the cloth\b|"
                r"\bheld? (?:closed|away)\b|\bstill\b|\btoo late\b",
    # the camera is doing something
    "camera": r"\bVIEW:|\bthe lens\b|\bclosest thing to the lens\b|\bforeshortened\b|\bbigger than",
    # the face knows
    "reaction": r"\beyes? (?:are )?on the lens\b|\binto the lens\b|\bblush\b|\bmouth is open\b|"
                r"\bhas not looked down\b|\bnot (?:finished|looked)\b",
}


def score(text: str) -> dict:
    """Tease: is anything being withheld, and does the picture say so?

    Four components, 25 each: something named as shown, something named as *not* shown, a camera
    that has been placed, and a face that reacts to being seen. A frame that names exposure without
    a withhold scores 25-50 and reads as a nude study; the tension lives in the pair.
    """
    corpus = text.lower()
    marks = {}
    total = 0
    for name, pattern in LANDMARKS.items():
        hit = re.search(pattern, corpus) is not None
        marks[name] = hit
        total += 25 if hit else 0
    verdict = ("flat" if total <= 25 else "teasing" if total <= 50 else
               "ecchi" if total <= 75 else "punchline")
    return {"tease": total, "verdict": verdict, "marks": marks,
            "missing": [n for n, hit in marks.items() if not hit]}


def fixes(result: dict) -> list[str]:
    hints = {
        "shown": "name one thing that is visible: 'the edge of it at the hem'",
        "withheld": "name what is not: 'and the rest withheld', 'nothing under the hem is drawn'",
        "camera": "place the lens: 'the lens is between her knees, lower than the seat'",
        "reaction": "let the face know: 'her eyes on the lens, her mouth open'",
    }
    return [hints[n] for n in result["missing"]][:3]


def main() -> int:
    ap = argparse.ArgumentParser(description="tease — the fanservice grammar and its index")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--pov", default="level", choices=sorted(POV))
    ap.add_argument("--flash", default="none", choices=sorted(FLASH))
    ap.add_argument("--pantsu", default="none", choices=sorted(PANTSU))
    ap.add_argument("--acting", metavar="BEATS", help="comma separated acting beats, e.g. late_hand,breath")
    ap.add_argument("--score", metavar="PROMPT")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.list:
        for name, entry in POV.items():
            print(f"pov    {name:14s} risk {entry['risk']:4s} needs {','.join(entry['needs']) or '-'}")
        for name, entry in PANTSU.items():
            print(f"pantsu {name:14s} risk {entry['risk']:4s}")
        for name, entry in FLASH.items():
            print(f"flash  {name:14s} {len(entry['text'])} chars")
        print("acting:", ", ".join(ALIVE))
        return 0
    if args.acting:
        print(acting([n.strip() for n in args.acting.split(",") if n.strip()]))
        return 0
    if args.score:
        result = score(Path(args.score).read_text(encoding="utf-8"))
        if args.json:
            print(json.dumps(result, ensure_ascii=False))
        else:
            print(f"{Path(args.score).name}: tease {result['tease']:3d}/100  {result['verdict']}  "
                  f"missing: {', '.join(result['missing']) or '-'}")
            for hint in fixes(result):
                print("  ·", hint)
        return 0
    text = block(args.pov, args.flash, args.pantsu)
    print(f"risk: {risk(args.pov, args.flash, args.pantsu)}\n")
    print(text if text else "(nothing)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

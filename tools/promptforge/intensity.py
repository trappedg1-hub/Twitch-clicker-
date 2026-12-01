#!/usr/bin/env python3
"""intensity — the explicitness dial, measured on the prompt before a call is spent.

"More explicit" is not a word, it is a position on a ladder, and a ladder can be climbed one
rung at a time. This scores a compiled prompt on six rungs and says what the next rung would
cost:

    0  covered          kigurumi closed, no heat
    1  dressed          swimsuit/leotard, dry, glow
    2  textured         hosiery with a seam, flush, gaze at the lens
    3  caught           a garment state (hood down, sleeves at the elbows), wet or sweat
    4  bare-edge        high leg line, a strip of skin, choker or thigh strap, heat rung
    5  top of the class wardrobe at its most exposing class + wet + heat + accessories + access pose

The ceiling is the class, not the effort: `lace` does not reach 6, it reaches a refusal. What
this dial buys is the ability to aim at a level and check that the prompt actually asks for it,
instead of adding clauses and hoping.

Rung weights come from what the dump in docs/costumes-and-focus.md says is looked at, and from
the only four frames that read best at plate size (e33, e36, e22, e31).

    python3 tools/promptforge/intensity.py --file deliverables/day8/prompts/lab_e36.txt
    python3 tools/promptforge/intensity.py --file ... --target 5
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

LADDER = [
    (0, "covered", "the body is not the subject"),
    (1, "dressed", "swimsuit or leotard, dry, a little glow"),
    (2, "textured", "hosiery with a seam, flush, gaze at the lens"),
    (3, "caught", "a garment state or wet cloth — the frame looks interrupted"),
    (4, "bare-edge", "high leg line or a strip of skin, with accessories"),
    (5, "top of the class", "the most exposing class we can ask for, wet, heat, accessories, an open pose"),
]

SIGNALS = {
    "garment_class": [(r"one-piece swimsuit", 1.0), (r"leotard", 1.0), (r"bodysuit", 0.8),
                      (r"kigurumi|jumpsuit", 0.3)],
    "exposing_cut": [(r"high over the hips", 0.6), (r"highleg", 1.0), (r"low scoop", 0.4),
                     (r"thin straps?", 0.3), (r"strip of bare (?:thigh|skin)", 0.8)],
    "hosiery": [(r"twenty denier|20 denier|sheer", 0.5), (r"seam", 0.3),
                (r"sandalfoot|open sandal foot", 0.3), (r"fishnet", 0.4)],
    "wet": [(r"\bwet\b|from the rain|clinging", 0.9)],
    "heat": [(r"sweat beads", 0.6), (r"blush band", 0.5), (r"damp at the temple", 0.5),
             (r"lips parted|mouth open", 0.3), (r"breath", 0.3)],
    "gaze": [(r"into the lens", 0.5), (r"half-lowered lids", 0.3), (r"over her shoulder", 0.2)],
    "state": [(r"hood down|sleeves bunched|bunched at her elbows|worn off both shoulders|"
               r"hanging open|slipping from her shoulder", 0.7)],
    "accessory": [(r"choker", 0.4), (r"thigh strap", 0.4), (r"wrist cuffs", 0.4),
                  (r"o-ring", 0.3)],
    "pose": [(r"knees folded back|legs cross|knees up|soles", 0.6), (r"arch|hips at the level", 0.2)],
    "skin_focus": [(r"navel", 0.3), (r"collarbone|shoulders", 0.2), (r"thighs", 0.2),
                   (r"toes", 0.3)],
}

def _uncomment(text: str) -> str:
    return "\n".join(l for l in text.splitlines() if not l.startswith("#"))


_ANY_BLOCK = re.compile(r"(?m)^([A-Z][A-Z ]+)\s*[:—]")


def _split(text: str) -> dict[str, str]:
    """Split on any SHOUTING block label, not just the ones corpus.py profiles.

    corpus.split_blocks follows the production order and only knows the current labels; the
    continuity sheets (t8_s5) still use WARDROBE and STATE, and without them the whole garment
    paragraph hides inside LAYOUT and the dial reads zero.
    """
    text = _uncomment(text).strip()
    marks = [(m.start(), m.group(1).strip()) for m in _ANY_BLOCK.finditer(text)]
    if not marks:
        return {"HEADER": text}
    out: dict[str, str] = {}
    if marks[0][0] > 0:
        out["HEADER"] = text[:marks[0][0]].strip()
    for i, (start, name) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        out[name] = text[start:end].strip()
    return out


def erotic_text(text: str) -> str:
    blocks = _split(text)
    return "\n".join(blocks.get(b, "") for b in EROTIC_BLOCKS).strip() or _uncomment(text)


# calibrated on the accepted frames and the lab: s0 1.3 -> rung 1, s1/s3 3.x -> 3, e12 4.7 -> 4,
# e31 8.5 and e36 5.6 -> 5. A rung has to be earned by the blocks, not by the checklist.
CUTS = [(5.5, 5), (4.0, 4), (2.8, 3), (1.8, 2), (0.8, 1), (0.0, 0)]


# the level is set by these blocks only; ANATOMY, COUNT CHECK and STYLE mention seams, toes and
# sheen in every prompt, and scoring them lifted everything to the top rung. WARDROBE/STATE are
# the long-form aliases used by the continuity sheets (t8_s5), so they count as the same thing.
EROTIC_BLOCKS = ("OUTFIT", "POSE", "HEAT", "WARDROBE", "STATE")


def score(text: str) -> dict:
    # only the blocks that set the level: ANATOMY, COUNT CHECK and STYLE mention seams, toes and
    # sheen in every single prompt, and scoring them lifted everything to the top rung
    low = erotic_text(text).lower()
    hits: dict[str, float] = {}
    for group, patterns in SIGNALS.items():
        for pattern, weight in patterns:
            if re.search(pattern, low):
                hits[group] = round(hits.get(group, 0.0) + weight, 2)
    total = round(sum(hits.values()), 2)
    level = next(lvl for cut, lvl in CUTS if total >= cut)
    return {
        "total": total,
        "level": level,
        "name": next(name for cut, name, _why in LADDER if cut == level),
        "hits": hits,
        "notes": [f"{k}: {v}" for k, v in sorted(hits.items(), key=lambda kv: -kv[1])],
    }


MISSING_FOR = {
    3: ["wet cloth ('wet from the rain, the jersey clinging') or a garment state"],
    4: ["a high leg line ('cut high over the hips') or 'a strip of bare thigh'"],
    5: ["wet cloth", "the heat rung ('sweat beads', 'damp at the temple')",
        "one accessory: choker, thigh strap or wrist cuffs", "an open pose (knees apart or up)"],
}


# ---------------------------------------------------------------- the mix
#
# The house look is not "as little fabric as possible". It is the two axes at once: a costume
# built like a real garment (DRIP) on a body that is genuinely in play (SKIN). One axis alone is
# what the market already sells — bare skin with a swimsuit is forgettable, a great costume on a
# closed silhouette is a lookbook. The signature is both bars high, which is also what survives
# the filter: the prompt keeps naming fabric, seams and hardware while it opens the cut.

MIX_SIGNALS = {
    "drip": [
        (r"one-piece swimsuit|leotard|kigurumi|jumpsuit|swimsuit|china dress|cheongsam", 0.8),
        (r"matte|ribbed|jersey|knit|satin|velvet|mesh|opaque|worsted|chiffon", 0.4),
        (r"narrow (?:shoulder )?strap|thin straps?|underband|zip|buckle|o-ring|hardware", 0.4),
        (r"seam|hem|trim|piping|stitching|lacing|panel|cuff|gusset|denier|reinforced toe", 0.4),
        (r"choker|thigh strap|wrist cuffs|garter", 0.4),
        (r"black|nothing shiny|two values|palette", 0.3),
        (r"high over the hips|high leg opening|low scoop|plunging|cut low", 0.3),
    ],
    "skin": [
        (r"strip of bare|bare thigh|bare shoulders?|bare hip|bare back|bare legs?|exposed", 0.5),
        (r"small of her back|hip bone|navel|collarbone|inner thigh|thigh gap|underbust", 0.4),
        (r"her shoulders?\b(?! strap)|thighs|toes|soles|armpits?|side of her breast", 0.3),
        (r"cut high over the hips|highleg|high leg opening|low scoop|scoop", 0.4),
        (r"hanging open|worn off both shoulders|slipping|unzipped|hood down|pushed to her wrists", 0.6),
        (r"wet|clinging|sheer|twenty denier|20 denier", 0.4),
        (r"legs apart|knees apart|knees up|legs cross|soles toward|over her shoulder", 0.3),
    ],
}

# each axis is scored as the share of its own signals the prompt actually asks for, so the two
# bars mean the same thing on a kigurumi frame and on a swimsuit frame. Cuts sit on that share.
MIX_CUTS = [(0.80, 5), (0.66, 4), (0.50, 3), (0.34, 2), (0.16, 1), (0.0, 0)]

# what lifts a bar without spending the other one: skin moves that never thin the fabric, and
# craft moves that never close the cut. Each one carries the phrase that proves it is already
# there, so the plan only ever prints what the prompt is still missing.
MIX_PLAN = {
    "skin": [
        (r"strip of bare|bare thigh",
         "a strip of bare thigh between the hem and the stocking band"),
        (r"small of her back|hip bone",
         "the small of her back or one hip bone, named as the place the light falls"),
        (r"navel", "navel and collarbone left bare by the cut, not by removing the garment"),
        (r"bare shoulder|worn off both shoulders|slipping from her shoulder",
         "one bare shoulder while the costume still holds the other"),
        (r"knees apart|legs apart|inner thigh",
         "knees apart so the inner thigh line reads"),
        (r"wet|clinging", "wet fabric clinging, so the body shows through the costume"),
    ],
    "drip": [
        (r"one-piece|leotard|kigurumi|swimsuit|jumpsuit",
         "name the class out loud: one-piece swimsuit, leotard or kigurumi"),
        (r"seam|denier|reinforced toe",
         "one seam or a denier: twenty denier, a fine dark seam up the back of each calf"),
        (r"choker|thigh strap|wrist cuffs|garter", "one accessory: choker, thigh strap or wrist cuffs"),
        (r"o-ring|\bzip\b|buckle", "one piece of hardware: an o-ring, a zip, a buckle on the strap"),
        (r"nothing shiny|matte black", "two values only: matte black and skin, nothing shiny"),
    ],
}

# the bars are not symmetrical: drip has to be *high* (4+) because a costume is the whole point,
# skin only has to be *up* (3+) because once the body is in play the frame reads. A frame that is
# all skin and no garment is the market's cheap half, not ours.
MIX_LABELS = {
    (1, 1): "signature   — craft and skin at the same time, this is the house frame",
    (1, 0): "lookbook    — costume carries it, the body is not in play yet",
    (0, 1): "cheap skin  — skin without garment craft, the forgettable half of the market",
    (0, 0): "plain       — neither bar is up",
}
DRIP_BAR = 4
SKIN_BAR = 3
# saying it twice is how a prompt gets believed; the third mention of the same signal is worth
# a little, never a rung on its own
REPEAT_BONUS = 0.1
REPEAT_CAP = 0.3


def _level(total: float, cuts) -> int:
    return next(lvl for cut, lvl in cuts if total >= cut)


def mix(text: str) -> dict:
    low = erotic_text(text).lower()
    out: dict = {}
    for axis, patterns in MIX_SIGNALS.items():
        raw = 0.0
        hit = []
        for pattern, weight in patterns:
            found = re.findall(pattern, low)
            if found:
                raw += weight + min(REPEAT_CAP, REPEAT_BONUS * (len(found) - 1))
                hit.append(pattern.split("|")[0])
        share = round(min(1.0, raw / sum(w for _p, w in patterns)), 3)
        out[axis] = {"raw": round(raw, 2), "share": share,
                     "level": _level(share, MIX_CUTS), "hits": hit}
    drip_ok = out["drip"]["level"] >= DRIP_BAR
    skin_ok = out["skin"]["level"] >= SKIN_BAR
    out["label"] = MIX_LABELS[(int(drip_ok), int(skin_ok))]
    out["signature"] = drip_ok and skin_ok
    axis = "skin" if drip_ok else "drip"
    out["plan"] = [] if out["signature"] else [
        move for pattern, move in MIX_PLAN[axis] if not re.search(pattern, low)]
    return out


def plan(result: dict, target: int) -> list[str]:
    if result["level"] >= target:
        return []
    steps: list[str] = []
    for rung in range(result["level"] + 1, target + 1):
        steps += MISSING_FOR.get(rung, [])
    seen, out = set(), []
    for s in steps:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", required=True)
    ap.add_argument("--target", type=int, choices=[0, 1, 2, 3, 4, 5])
    ap.add_argument("--mix", action="store_true",
                    help="score the two axes — DRIP (garment craft) and SKIN (body in play)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    path = Path(args.file)
    text = (path if path.is_absolute() else ROOT / path).read_text(encoding="utf-8")
    res = score(text)
    mx = mix(text)
    if args.json:
        print({**res, "mix": mx})
        return 0

    print(f"{path.name}: intensity {res['level']}/5 — {res['name']}  (raw {res['total']})")
    for n in res["notes"]:
        print(f"  + {n}")
    if args.mix:
        print(f"  mix: drip {mx['drip']['level']}/5 ({mx['drip']['share']:.2f})"
              f"  ·  skin {mx['skin']['level']}/5 ({mx['skin']['share']:.2f})")
        print(f"  -> {mx['label']}")
        if res["level"] < 3:
            print("  (below the mix rung on purpose — a covered costume is not a lookbook failure)")
        for move in mx["plan"] if res["level"] >= 3 else []:
            print(f"  > {move}")
    if args.target:
        steps = plan(res, args.target)
        if steps:
            print(f"to reach {args.target}:")
            for s in steps:
                print(f"  > {s}")
        else:
            print(f"already at or above {args.target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

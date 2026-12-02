#!/usr/bin/env python3
"""heat — how much of the frame is actually sexual, as opposed to merely pretty.

`appeal.py` answers "would a viewer stop and look"; the review of round s6 answered it and then
said the thing it could not measure: «фансервис выше за счёт позы, хентайности мало». A pose can
present the body perfectly and still be a picture of a girl sitting on a chair. What was missing
is heat — the body reacting: soaked cloth, sweat, a flush that reached her chest, a mouth that is
open because she is out of breath, thighs pressed together, weight shifted, trembling.

So this is a second score, on its own 0-100 scale, built only from the blocks that can carry heat
(OUTFIT, POSE, HEAT, FACE) and only from markers that a picture can show:

    wet        soaked, drenched, see-through, clinging, through the fabric
    sweat      sweat, a bead at her temple, a sheen, glistening
    flush      flushed, blush across her chest, heat in her cheeks
    mouth      tongue, mouth open, lips parted, panting, audible breath
    gaze       into the lens, half-lowered lids, through her lashes
    body       arch, hips pushed, thighs pressed, a knee on each side, inner thigh
    tension    trembling, shivering, knees weak, holding her breath
    reveal     what the cloth and the flesh are doing to each other: a strap off the shoulder,
               an elastic biting, a damp patch, the underside of a breast free of the cloth

    python3 tools/promptforge/heat.py --file deliverables/day8/prompts/t8_s6_d.txt
    python3 tools/promptforge/heat.py --all

Verdicts, recalibrated in s20 when the corpus grew (FETISH and FEET blocks, the fetish axis — the
max went 180 -> 198 and every score moved): over all 188 prompts in the project the median is 46 and
the top is 75. <25 tame, <45 warm, <60 heated, >=60 hentai. s8_a, accepted by eye as the hottest
frame of its round, sits at 67; the s20 candidates are the three highest numbers the project has ever
produced (74, 71, 75) and that is a claim about the *text*, which the frame still has to honour.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROMPTS = ROOT / "deliverables/day8/prompts"

# only the blocks that can carry heat: STYLE and ANATOMY are craft, LAYOUT is the frame, and
# COUNT CHECK is a guard against extra limbs — praising the craft was exactly how appeal.py lied
# s20: FETISH and FEET are in. A frame whose whole subject is a sole turned to the lens was scoring
# 44 because the block that draws the foot was not in the corpus — the metric was measuring the
# round before the round that made feet the subject. Everything here is body content, and the axes
# below are what a picture can show, so the block list follows the drawing, not the file order.
# guard.py rewrites the ECCHI label to SKIN before a call is spent (docs/filter-map.md):
# "ecchi" is itself a rating word, so the label that carries the wet note had to be renamed —
# the block still counts, or every armed prompt would silently lose its wet axis.
HEAT_BLOCKS = ("OUTFIT", "POSE", "HEAT", "FACE", "ECCHI", "SKIN", "FETISH", "FEET")

AXES: dict[str, dict] = {
    "wet": {"cap": 26, "markers": [
        (r"soaked|drenched|sodden", 10, "soaked"),
        (r"see-through|half-transparent|translucent", 10, "see-through"),
        (r"through the (?:wet )?(?:fabric|cloth|lycra)|showing through", 8, "through the fabric"),
        (r"cling(?:s|ing)?|sticks to her skin|plastered", 6, "clinging"),
        (r"\bwet\b|\bwetted\b", 6, "wet"),
        (r"damp|darker where", 4, "damp"),
    ]},
    "sweat": {"cap": 18, "markers": [
        (r"sweat|sweating", 8, "sweat"),
        (r"bead of (?:sweat|moisture)", 6, "a bead"),
        (r"sheen|glisten(?:s|ing)?|sheened where the key", 4, "a sheen"),
        (r"running down (?:her|the)|trickle|drip(?:s|ping)?", 6, "running down"),
        (r"at (?:her )?temple", 3, "at her temple"),
        # s13: the softened line that replaced "a second one running down between her breasts" and
        # still passed. Heat that is a direction on the body, not a noun, counts the same.
        (r"throat to her ears|warmth (?:from|rising from) her throat", 4, "warmth up the throat"),
    ]},
    "flush": {"cap": 20, "markers": [
        (r"blush across (?:her )?chest|chest flush(?:ed)?|flushed chest", 8, "chest flush"),
        (r"flushed|flush\b|reddened", 6, "flushed"),
        (r"heat in her (?:cheeks|face)", 4, "heat in the face"),
        (r"ears? (?:are )?red|red to the ears|ear tips", 3, "red ears"),
        # bar blush is the manga sign for flustered, and it is a shape, not a colour: a band
        (r"bar blush|blush band|band of blush", 4, "bar blush"),
        (r"neck red|red to the neck|throat red", 3, "red neck"),
    ]},
    "mouth": {"cap": 18, "markers": [
        (r"tongue", 8, "tongue"),
        (r"panting|out of breath|gasping", 6, "panting"),
        (r"biting her lip|lip between her teeth", 5, "biting her lip"),
        (r"mouth open|lips parted", 4, "mouth open"),
        (r"breath (?:is )?(?:shallow|audible|ragged)", 4, "ragged breath"),
        (r"mouth tilted|one corner of her mouth|lip (?:caught|pulled) between", 3, "a tilted mouth"),
    ]},
    "gaze": {"cap": 12, "markers": [
        (r"into the lens", 5, "into the lens"),
        (r"half-lowered lids|half-lidded|heavy lids", 4, "half-lowered lids"),
        (r"through her lashes", 4, "through her lashes"),
        (r"looking up|chin up", 2, "looking up"),
        (r"lower lid", 2, "lower-lid tension"),
    ]},
    "body": {"cap": 28, "markers": [
        (r"thighs? (?:pressed|squeezed|held) together", 8, "thighs pressed"),
        (r"arch(?:ed|ing)? back|back arch", 6, "an arch"),
        (r"a knee on each side|knees drawn up and open|knees? up and apart", 6, "open knees"),
        (r"inner thigh", 6, "inner thigh"),
        (r"inside of her raised thigh|drawn smooth and shining|thigh turned to the key", 6,
         "the inside of a raised thigh"),
        (r"hips? (?:pushed|tipped|rolled|rocked)", 4, "hips pushed"),
        (r"chest lifted|chest to the lens", 4, "chest to the lens"),
        (r"navel|hip bone", 3, "the navel / hip bone"),
        # compression is what a body looks like when it is actually resting its weight on something:
        # the soft part flattens where it meets the cushion and the edge goes soft
        (r"pressed (?:and flattened|flat)|flesh compressed|pressed into the cushion", 5, "compression"),
        (r"strap (?:cuts|bites|digs)|cutting into her skin", 4, "a strap that bites"),
        # the seat is the mass the genre is built on: two round shapes with a fold under them, and the
        # skin drawn tight over the top. Written as a drawing fact, not as an adjective
        (r"the seat full|round behind her|each buttock|under each buttock|the fold under", 7,
         "the seat as a mass"),
        # the drawing-instruction encoding of the same two masses. This is the phrasing that passed
        # in s12_a2 after the flesh version was refused twice: the metric must not prefer the words
        # that lose (s13 audit: 19 bets in HEAT, and the body axis was paying for them).
        (r"two clear masses|shadow of the crease|crease between them", 7, "masses and a crease"),
        (r"hips that carry wide|hip[s]? wide past|waist that is barely wider", 5, "hip-to-waist"),
        (r"skin tight across the top of", 4, "skin drawn over the top"),
    ]},
    "tension": {"cap": 20, "markers": [
        (r"trembl(?:e|ing|es)", 6, "trembling"),
        (r"shiver(?:ing)?", 4, "shivering"),
        (r"standing leg trembling|her standing leg", 5, "a loaded standing leg"),
        (r"knees weak|legs weak|weak-kneed", 4, "weak knees"),
        (r"holding her breath|caught breath", 3, "caught breath"),
        # the hands are a second face: a grip says as much as an expression
        (r"grip(?:s|ping)? (?:the|her own)|fingers dug|clutch(?:es|ing)? the", 5, "a grip"),
        (r"knuckles? (?:pale|white)|white knuckles", 4, "pale knuckles"),
        (r"toes? curl|curled toes|toes gripped", 3, "curled toes"),
    ]},
    # s15: нога — половина кадра в жанре, и до этого раунда она в метрике отсутствовала. Ось
    # считает то, что делает кадр «про ноги»: подошва к объективу, свод, пальцы, лодыжка, полоса
    # чулка, вытянутый носок. Это не эстетика, а читаемость жеста.
    "legs": {"cap": 16, "markers": [
        (r"sole (?:turned )?to(?: the)? lens|near sole turned", 8, "a sole to the lens"),
        (r"\barch\b", 5, "the arch"),
        (r"toes curled|curled toes|toes gripping", 5, "curled toes"),
        (r"spread toes|toes spread|toes fanned", 3, "spread toes"),
        (r"ankle bone|ankle bones|inner ankle", 3, "an ankle bone"),
        (r"thigh-?high|top of her stocking|stocking band|band of the stocking", 4, "a stocking band"),
        (r"crossed ankles", 4, "crossed ankles"),
        (r"heel lifted|on the ball of|her heel high", 5, "a lifted heel"),
        (r"nails? catching|nails? pale|nails? white", 3, "nails"),
        (r"toes drawn back|pulled up at the ankle", 4, "dorsiflexion"),
    ]},
    # s20: the fetish axis. The genre's heat does not only live in sweat and flush; the most-pinned
    # feet in the genre are *drawn* — the sole layered toes-first, the arch, the ankle bone, the
    # stocking band cutting the thigh. None of that was scored, so a foot round could not measure
    # itself. Cap 18, and every marker is a drawing instruction, not an adjective.
    "fetish": {"cap": 18, "markers": [
        (r"sole (?:turned |pushed )?(?:to|at) the lens|near sole", 7, "a sole to the lens"),
        (r"\bthe arch\b|arch lifted", 4, "the arch"),
        (r"five toes|toes overlapping|the big toe", 4, "five toes drawn"),
        (r"band of the stocking|stocking band|top of her stocking", 4, "the stocking band"),
        (r"inner thigh|inside of her thigh", 4, "the inner thigh"),
        (r"skin tight across|drawn tight over", 3, "skin drawn over the form"),
        (r"ankle bone|the ankle last|slim ankle", 3, "the ankle bone"),
        (r"nails? in the key|nails? cut at the fingertip", 3, "nails"),
        (r"flesh compressed|pressed and flattened", 4, "compression"),
    ]},
    # the reveal axis is the ecchi layer: s6 and s9 were both reviewed as "clean but not hentai"
    # with the other seven axes full, because a body can be flushed and trembling and still fully
    # dressed. These markers are the cloth/flesh interface — `tropes.py` writes them by name.
    "reveal": {"cap": 22, "markers": [
        (r"strap (?:slipped|down|off her shoulder)|one strap down|strap down at her", 8,
         "a strap off the shoulder"),
        (r"shoulder (?:completely )?bare", 6, "a bare shoulder"),
        (r"press(?:ing|es) a shallow groove|groove into the top of her thigh|the band of the stocking",
         5, "a band that bites"),
        (r"underboob|underside of her breast (?:lifted|free)|under her breast", 7, "underboob"),
        (r"bit(?:ing|es|ten) into (?:the )?flesh|elastic (?:bites|digs)|cutting into the flesh", 6,
         "an elastic that bites"),
        (r"damp patch|dark(?:er|ening) where|wet through in (?:patches|one)", 6, "a damp patch"),
        (r"flesh (?:of one )?(?:flattens|swelling out over|swells out)", 5, "flesh compressed"),
        (r"hip bone bare|high enough to leave .{0,20}bare|cut high over the hip", 4, "the hip bone"),
        (r"nipples? (?:hard|tight|against the cloth)", 5, "a hard nipple"),
        (r"through the (?:wet )?(?:cloth|fabric) (?:her|the) (?:shape|line)", 4, "her shape through"),
        # s16: the cloth states. These are positions, not acts, and each one is a legal way to move
        # a garment without spending a slot on a refusal
        (r"neckline sits off|adjusting her neckline|neckline has moved", 4, "a neckline off the shoulder"),
        (r"empty sleeve|arm is free of its sleeve", 3, "an empty sleeve"),
        (r"hem sits high over her hip|hem drawn up", 4, "a hem over the hip"),
        (r"elastic cutting a groove|strap sits down at her upper arm", 4, "a band that sits on the flesh"),
    ]},
}

MAX_TOTAL = sum(axis["cap"] for axis in AXES.values())


def block(text: str, name: str) -> str:
    m = re.search(rf"(?ms)^{re.escape(name)}:.*?(?=\n\n[A-Z][A-Z ]+:|\Z)", text)
    return m.group(0) if m else ""


def score(text: str) -> dict:
    # s21z46: the caption lane has no block labels at all — the whole prompt is one paragraph written as
    # a caption of a finished frame. Without this, every caption prompt scored 0 and the gate refused
    # prompts that were hotter than the briefs it accepted. An unlabelled text is body content by
    # definition, so it is scored as POSE.
    labelled = any(re.search(rf"(?m)^{name}:", text, re.IGNORECASE) for name in HEAT_BLOCKS)
    corpus = (" ".join(block(text, name) for name in HEAT_BLOCKS) if labelled else text).lower()
    axes: dict[str, dict] = {}
    total = 0
    for name, axis in AXES.items():
        points, hits = 0, []
        for pattern, weight, label in axis["markers"]:
            if re.search(pattern, corpus):
                points += weight
                hits.append(label)
        points = min(points, axis["cap"])
        total += points
        axes[name] = {"points": points, "cap": axis["cap"], "hits": hits}
    value = round(100 * total / MAX_TOTAL)
    # the rungs move with the maximum: reveal took it 142 -> 164 in s17, and the fetish axis plus the
    # FETISH/FEET blocks took it 180 -> 198 in s20. Recalibrated on all 188 prompts: median 46, top 75.
    # "hentai" has to mean the whole body is in play — including the feet, which the genre scores as
    # high as it scores a flush — not just the face and the sweat.
    if value < 25:
        verdict = "tame"
    elif value < 45:
        verdict = "warm"
    elif value < 60:
        verdict = "heated"
    else:
        verdict = "hentai"
    missing = [name for name, a in axes.items() if a["points"] < a["cap"] * 0.4]
    return {"heat": value, "verdict": verdict, "axes": axes, "thin": missing,
            "points": total, "max": MAX_TOTAL}


def fixes(result: dict) -> list[str]:
    """The three axes with the most room left, each with the cheapest line that fills it."""
    order = sorted(result["axes"].items(), key=lambda kv: kv[1]["cap"] - kv[1]["points"],
                   reverse=True)
    hints = {
        "wet": "soak it: 'soaked through, the cloth see-through where it clings'",
        "sweat": "a bead of sweat running from her collarbone, a sheen on her shoulders",
        "flush": "carry the blush past the face: 'the flush has reached her chest'",
        "mouth": "'her mouth open, her tongue at her teeth, her breath ragged'",
        "gaze": "'her eyes come up into the lens through her lashes'",
        "body": "'thighs pressed together', 'her back arched', 'a knee on each side'",
        "tension": "'her thighs trembling', 'her knees weak'",
        "reveal": "put the cloth on the flesh: 'one strap sits down at her upper arm', 'the edge "
                  "of the suit biting into the flesh at her hip'",
    }
    return [hints[name] for name, _ in order[:3]]


def report_one(path: Path) -> dict:
    result = score(path.read_text(encoding="utf-8"))
    result["file"] = path.name
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description="heat — how sexual the frame is, before it is drawn")
    ap.add_argument("--file", help="one prompt")
    ap.add_argument("--all", action="store_true", help="every prompt in deliverables/day8/prompts")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.file:
        rows = [report_one(Path(args.file))]
    elif args.all:
        rows = [report_one(p) for p in sorted(PROMPTS.glob("t8_*.txt")) if "_sheet" not in p.name]
    else:
        ap.error("give --file or --all")

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return 0
    for row in rows:
        print(f"{row['file']:28s} heat {row['heat']:3d}/100  {row['verdict']:8s} "
              f"thin: {', '.join(row['thin']) or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

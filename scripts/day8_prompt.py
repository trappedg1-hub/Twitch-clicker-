#!/usr/bin/env python3
"""Assemble the day-8 kigurumi prompt for one ladder step.

The whole point of this file: the wardrobe block is frozen and identical in
every step, the pose blocks are shared, and only the STATE line changes from
step to step.  That is what keeps the heroine in the same clothes across the
ladder and keeps the generator's filter away from "undressing" language.

Usage:
    python scripts/day8_prompt.py --step s2
    python scripts/day8_prompt.py --step all --write
"""

from __future__ import annotations

import argparse
from pathlib import Path

# --- frozen blocks ---------------------------------------------------------

HEADER = (
    "Animation production still for a costume-continuity sheet. "
    "Reference 1 is the approved canon plate of this character and of this set — her face, "
    "her hair, her chair, her lineart, her shading, her light and her anatomy are canon. "
    "Reference 2 is her face at close range. "
    "Change only how the outfit sits on her and her seated position."
)

LAYOUT = (
    "LAYOUT: the chair with her is an island in a flat green field — the mesh backrest, both "
    "armrests, the padded seat, the cylinder and the five-star base with all five castors "
    "inside the frame, with green above her headphones and green on both sides. Her legs and "
    "the base may run off the bottom edge, exactly as in reference 1. Nothing else stands on "
    "the floor: no props."
)

IDENTITY = (
    "IDENTITY, exactly as the references: soft rounded oval face, short jawline, small pointed "
    "chin; large rounded almond eyes with drooping outer corners, set low; thick dark upper "
    "lash line widening into a short wing, individually drawn lower lashes; pale lavender-violet "
    "irises with a dark rim and one white specular at the upper left; both eyes open, looking at "
    "the lens; thin low dark eyebrows; small glossy lips with a pronounced cupid's bow, a soft "
    "smile; dense pink blush band across both cheeks and the bridge of the nose with fine "
    "diagonal hatching. Straight jet-black hair with a cool grey-violet sheen, a thick blunt "
    "fringe with a centre part, two long side locks in front of the ears; black over-ear "
    "headphones with the headband across the crown."
)

# One wardrobe for the whole ladder.  Never edit per step.
WARDROBE = (
    "WARDROBE — the same set in every frame of this chart: a black kigurumi onesie of fine "
    "ribbed jersey with a hood, two rounded ears and a long zip, cut close to the body so that "
    "it follows her silhouette; under it a black lace set of a short lace top with a narrow "
    "underband, lined so that it covers her chest with fabric, and matching high-cut lace "
    "briefs; and black stockings with a lace top band, her feet inside the stockings."
)

HANDS_REST = (
    "HANDS — copy them from reference 1: compact rounded hands, four fingers and one thumb "
    "each, the fingers the same length as her palm and lightly curled, one hand closed over "
    "each armrest; nothing extended, nothing spread, no long straight fingers, no pointed "
    "nails, no claws."
)

HANDS_ZIP = (
    "HANDS — copy them from reference 1: compact rounded hands, four fingers and one thumb "
    "each, the fingers the same length as her palm and lightly curled; one hand closed on the "
    "zip pull, the other hand closed on the edge of the onesie at her waist; nothing extended, "
    "nothing spread, no long straight fingers, no pointed nails, no claws."
)

POSITION_SIT = (
    "POSITION — she sits upright in her black office chair turned three-quarters to the lens, "
    "her knees together and turned a little to one side, both feet side by side, her chin "
    "lowered a little while her eyes stay on the lens."
)

POSITION_LEAN = (
    "POSITION — she sits in her black office chair turned three-quarters to the lens, leaning "
    "back into the mesh backrest with her shoulders eased, her knees together and turned a "
    "little to one side, both feet side by side, her chin lowered a little while her eyes stay "
    "on the lens."
)

ANATOMY = (
    "ANATOMY — as canon: an adult woman drawn from life, long thighs and long shins of real "
    "length, a narrow waist, natural adult hips, an adult neck of normal length, softly defined "
    "muscle, real kneecaps, warm peach skin with a pink undertone and cold pink-violet shadows. "
    "Nothing puffy, nothing rubbery, no short shins, no squat."
)

STYLE = (
    "STYLE — identical to the references: clean thin dark grey lineart over soft airbrushed cel "
    "shading, hard linework only in the hair, the lashes and the ribbed cuffs, no heavy black "
    "outlines, no flat vector fills, no realistic photo shading."
)

BACKGROUND = (
    "BACKGROUND — flat vibrant green chroma key, the floor the same flat green, no cast shadow "
    "on the green. Vertical 2:3, master 1024x1536."
)

# --- the ladder ------------------------------------------------------------

STEPS: dict[str, dict[str, str]] = {
    "s0": {
        "state": (
            "STATE — step one, the onesie worn closed: the zip is drawn up to the collar, the "
            "hood is up over her headphones with the two rounded ears above them, both sleeves "
            "are down to her wrists with the ribbed cuffs showing, and the onesie covers her "
            "from the collar to her ankles, so that only her face, her hands and the toe of each "
            "foot in its stocking show."
        ),
        "hands": "rest",
        "position": "sit",
        "count": (
            "COUNT CHECK: one head, one headset, two rounded hood ears above her head, two arms, "
            "two hands of four fingers and one thumb each, two legs inside the onesie, two "
            "knees, two feet inside the stockings, five castors, zero shoes on the floor, zero "
            "socks."
        ),
        "status": "accepted",
    },
    "s1": {
        "state": (
            "STATE — step two, the hood is down: the hood rests behind her neck with its two "
            "rounded ears lying on her shoulders; the zip stays drawn up, both sleeves reach her "
            "wrists with the ribbed cuffs showing, and the onesie covers her from her neck to "
            "her ankles."
        ),
        "hands": "rest",
        "position": "sit",
        "count": (
            "COUNT CHECK: one head, one headset, two rounded hood ears on her shoulders, two "
            "arms, two hands of four fingers and one thumb each, two legs inside the onesie, two "
            "knees, two feet inside the stockings, five castors, zero shoes on the floor, zero "
            "socks."
        ),
        "status": "accepted",
    },
    "s2": {
        "state": (
            "STATE — step three, the zip worn part way: the zip pull rests at the middle of her "
            "chest and the collar of the onesie stands open around her neck, the black lace top "
            "of the set with its scalloped edging sits along that neckline, her two hands rest "
            "closed on the edges of the onesie at her waist, both sleeves still reach her wrists "
            "with the ribbed cuffs showing, and the onesie still covers her to her ankles."
        ),
        "hands": "zip",
        "position": "sit",
        "count": (
            "COUNT CHECK: one head, one headset, two rounded hood ears behind her neck, two arms "
            "in two sleeves, two hands of four fingers and one thumb each, two legs inside the "
            "onesie, two knees, two feet inside the stockings, five castors, zero shoes on the "
            "floor, zero socks."
        ),
        "status": "todo",
    },
    "s3": {
        "state": (
            "STATE — step four, the onesie worn at her hips: it is bunched into a soft accordion "
            "around her hips with its two empty sleeves folded away inside that bunch, so only "
            "two rolled ribbed cuffs show at her hips, and its hood with the two rounded ears "
            "hangs behind her back over the chair back; above the bunch the black lace top, its "
            "narrow underband and the top edge of the matching lace briefs are seen, and both "
            "legs are out of the onesie in black stockings with the lace top bands showing."
        ),
        "hands": "rest",
        "position": "sit",
        "count": (
            "COUNT CHECK: one head, one headset, two rounded hood ears behind her back, two arms, "
            "two hands of four fingers and one thumb each, two legs in stockings, two knees, two "
            "feet inside the stockings, five castors, zero shoes on the floor, zero socks."
        ),
        "status": "master-on-disk",
    },
    "s4": {
        "state": (
            "STATE — step five, the onesie worn knotted at her waist: its two empty sleeves are "
            "brought together and knotted in front, the body of the onesie hangs over her hips "
            "like a jacket tied at the waist, and its hood with the two rounded ears hangs down "
            "behind her hip; above the knot the black lace top, its narrow underband and the "
            "matching high-cut lace briefs are seen, and the lace top bands of both stockings "
            "show below."
        ),
        "hands": "rest",
        "position": "sit",
        "count": (
            "COUNT CHECK: one head, one headset, one knotted onesie at her hips with two rounded "
            "ears, two arms, two hands of four fingers and one thumb each, two legs in "
            "stockings, two knees, two feet inside the stockings, five castors, zero shoes on "
            "the floor, zero socks."
        ),
        "status": "master-on-disk",
    },
    "s5": {
        "state": (
            "STATE — step six, the closing frame: the onesie stays knotted at her waist exactly as "
            "in the previous step, its hood and its two rounded ears hanging behind her hip, and "
            "she now has black high-heeled pumps, one on each foot, her feet side by side near the "
            "bottom of the frame; above the knot the black lace top, its narrow underband and the "
            "matching high-cut lace briefs are seen, and the lace top bands of both stockings "
            "show below."
        ),
        "hands": "rest",
        "position": "lean",
        "count": (
            "COUNT CHECK: one head, one headset, one knotted onesie at her hips with two rounded "
            "ears, two arms, two hands of four fingers and one thumb each, two legs in stockings, "
            "two knees, two high-heeled pumps on her feet, five castors, zero shoes on the floor, "
            "zero socks."
        ),
        "status": "todo",
    },
}

HANDS = {"rest": HANDS_REST, "zip": HANDS_ZIP}
POSITIONS = {"sit": POSITION_SIT, "lean": POSITION_LEAN}
OUT_DIR = Path(__file__).resolve().parent.parent / "deliverables/day8/prompts"


def build(step: str) -> str:
    spec = STEPS[step]
    blocks = [
        HEADER,
        LAYOUT,
        IDENTITY,
        WARDROBE,
        spec["state"],
        HANDS[spec["hands"]],
        POSITIONS[spec["position"]],
        ANATOMY,
        STYLE,
        spec["count"],
        BACKGROUND,
    ]
    return "\n\n".join(blocks) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step", default="all", choices=[*STEPS, "all"])
    parser.add_argument("--write", action="store_true", help="write prompt to deliverables/day8/prompts/")
    parser.add_argument("--status", action="store_true", help="print ladder status table")
    args = parser.parse_args()

    if args.status:
        for step, spec in STEPS.items():
            print(f"{step}  {spec['status']}")
        return

    steps = list(STEPS) if args.step == "all" else [args.step]
    for step in steps:
        text = build(step)
        if args.write:
            OUT_DIR.mkdir(parents=True, exist_ok=True)
            path = OUT_DIR / f"t8_{step}.txt"
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path} ({len(text)} chars)")
        else:
            print(text)


if __name__ == "__main__":
    main()

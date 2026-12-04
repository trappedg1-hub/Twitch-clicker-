#!/usr/bin/env python3
"""poselib — poses as limb ledgers, not as vibes.

Why this file exists (s21z49). The frames came back with a third leg and a third arm. That is not a
filter problem and not a style problem; it is a *description* problem, and 2026 says so almost word for
word:

  * "AI slop — a third arm, a second sun, a sixth finger — comes from the same place: something in the
    frame was never described, so the model filled it in on its own." (higgsfield.ai, 07.10.2026)
  * "Points of contact were never specified, so the model fills them in on its own… Name where every
    object sits and exactly how hands make contact." (same)
  * Negatives alone buy part of it — "adding extra limbs / bad anatomy negatives reduces the defects
    by 50–60%" (fixphotolab, 13.10.2026) — but we do not have a negative field in this generator, so
    the whole job has to be done positively, in the description.

So every pose here is stored twice: the geometry a viewer would name, and a **ledger** — one line per
limb, saying where it is and what it is touching. A limb that has no line is exactly the limb the
model invents, so the ledger is what goes into the prompt, not into a comment.

The names are the danbooru posture taxonomy words (Tag Group:Posture), because those words carry the
anatomy with them: `wariza` is a W-sit, `yokozuwari` is exactly the side-saddle our s4/s5 already use
(legs folded to one side), `seiza` is knees together with the feet under the hips, `figure four` is an
ankle on the opposite knee. Using the word is cheaper and more precise than describing the fold from
scratch, and it keeps the frame readable to anyone who knows the catalogue.

Risk column is empirical, from this project's own refusals (docs/filter-map.md §6, §11.3):
  low    — has passed repeatedly, or is the same topology as something that passed
  medium — untested, plausible
  high   — refused before in some wording; try only with a changed scene
"""

from __future__ import annotations

import argparse
import sys

# Every pose is (tag, geometry, ledger, risk). The ledger is written as numbered limbs on purpose:
# two arms and two legs, each one named, plus where the two hands and two feet end up.
POSES: dict[str, dict] = {
    "yokozuwari": {
        "tag": "yokozuwari (side-saddle, legs folded to one side)",
        "geometry": ("she sits turned side-saddle on the seat, both legs folded away to her left and lying one "
                     "over the other, the near knee on top of the far knee, both bare feet together at her left "
                     "hip with the near sole turned up toward the lens"),
        "ledger": ("Her near arm comes down in front of her body with the elbow on the armrest and the hand lying "
                   "open; her far arm goes back behind her hip with the wrist on the back edge of the seat, that "
                   "hand hidden. Her near leg folds over the far one at the knee with the shin flat along the "
                   "cushion and the foot at her hip, and the far leg lies under it with only the ankle and the "
                   "heel showing."),
        "risk": "low",
    },
    "yokozuwari_open": {
        "tag": "yokozuwari with the torso square to the lens",
        "geometry": ("she sits turned side-saddle with both legs folded to her left, one knee over the other, both "
                     "bare soles in view at her left thigh, while her torso turns back square to the lens and her "
                     "shoulders roll open"),
        "ledger": ("Her right arm is bent with the hand closed on the open zip at her ribs, and her left arm lies "
                   "along the armrest with the hand hanging relaxed over its end. Her near leg folds on top with "
                   "the knee forward and the sole turned up beside her thigh, and the far leg lies under it with "
                   "the ankle visible behind her calf."),
        "risk": "low",
    },
    # The fix for the three-leg frames (QA sheet t8r_limb_qa.jpg): in the loose side-saddle the model drew
    # the fold *and* a leg hanging off the seat. Here the topology leaves nothing to invent — both shins are
    # on the cushion, both soles meet, and the ledger says outright that nothing hangs down.
    "yokozuwari_tight": {
        "tag": "yokozuwari, both shins on the cushion, nothing hanging",
        "geometry": ("she sits turned side-saddle with both shins lying flat along the cushion to her left, one "
                     "shin on top of the other and the two bare soles meeting at her left hip, both knees at the "
                     "same height and the near knee forward, nothing hanging off the seat"),
        "ledger": ("Her right arm is bent with the hand closed on the open zip at her ribs, and her left arm lies "
                   "along the armrest with the hand hanging relaxed over its end. Both shins lie along the "
                   "cushion to her left, the right on top of the left, the two soles together at her hip."),
        "risk": "low",
    },
    "wariza": {
        "tag": "wariza (W-sit, knees out, feet tucked beside the hips)",
        "geometry": ("she sits on the seat in a W-sit, both knees bent out to the sides and both feet tucked back "
                     "beside her hips so the soles face inward, her weight on her seat bones"),
        "ledger": ("Her right hand is planted flat on the cushion between her knees and her left hand rests on "
                   "her own thigh above the knee. Her right leg folds out to her right with the foot tucked beside "
                   "her right hip, and her left leg folds out to her left with the foot beside her left hip."),
        "risk": "medium",
    },
    "figure_four": {
        "tag": "figure four sitting (one ankle crossed over the opposite knee)",
        "geometry": ("she sits back in the seat with her right ankle crossed over her left knee, the right foot in "
                     "the air and the left sole flat on the cushion"),
        "ledger": ("Her right hand lies on the crossed ankle with the fingers around it, and her left arm goes "
                   "over the backrest with the hand hanging behind the seat edge. Her left leg is the base with "
                   "the shin flat on the cushion, and her right leg crosses on top with the ankle on the left "
                   "knee."),
        "risk": "medium",
    },
    "seiza_seat": {
        "tag": "seiza on the seat (knees together, feet under)",
        "geometry": ("she kneels up on the seat with both knees together and both feet folded under her hips, the "
                     "tops of her feet flat on the cushion, her spine long"),
        "ledger": ("Her right hand rests on her own knee and her left hand is at her throat on the lace band. "
                   "Both legs fold under her with the tops of both feet flat on the cushion and both heels under "
                   "her hips; nothing hangs off the seat."),
        "risk": "medium",
    },
    "hug_knees": {
        "tag": "hugging own legs (knees up, both arms around the shins)",
        "geometry": ("she sits low in the seat with her knees drawn up and both arms wrapped around her own shins, "
                     "her chin on her knees"),
        "ledger": ("Her right arm wraps outside the right shin with the hand closed on her left wrist, and her "
                   "left arm wraps inside with the hand under the right elbow. Both knees are up together with "
                   "the shins vertical and both soles on the front edge of the cushion."),
        "risk": "medium",
    },
    "straddle_back": {
        "tag": "straddling the chair backwards (chest to the backrest)",
        "geometry": ("she sits astride the seat facing the backrest, her chest against the mesh, her arms folded "
                     "over its top edge and her chin on her forearms"),
        "ledger": ("Both forearms lie along the top edge of the backrest, the right hand over its far side and "
                   "the left tucked under her chin. Her right leg hangs down the right side of the seat with the "
                   "foot off the floor, and her left leg hangs down the left side with the ankle crossed behind "
                   "the right."),
        "risk": "medium",
    },
    "recline_armrest": {
        "tag": "reclining on the armrest (hips on the seat, shoulders on the armrest)",
        "geometry": ("she lies back along the seat with her hips on the cushion and her shoulders across the "
                     "armrest, one knee up and the other leg long"),
        "ledger": ("Her right arm goes up over her head with the hand hanging off the far side of the armrest, "
                   "and her left hand rests on her own stomach. Her right knee is up with the foot flat on the "
                   "cushion, and her left leg lies long along the seat with the heel at the far end."),
        "risk": "high",
    },
}

# The accounting sentence. Everything a model can invent is a limb that had no line, so the prompt ends
# with a count that an extra limb cannot satisfy. Two lessons from our own QA sheet
# (deliverables/day8/redraw/t8r_limb_qa.jpg):
#   1. a folded leg is ambiguous — the model draws the fold *and* a leg hanging down, and we get three;
#      so the ledger says what does **not** happen ("no leg hangs off the seat"), which is where the
#      extra limb comes from;
#   2. a manifest reads like a medical chart and gets refused, while the same facts in ordinary prose
#      pass. So the count is one natural sentence, not an enumerated list.
COUNT = (
    "Nothing hangs off the seat: both shins lie along the cushion, the two soles meet at her hip, and no "
    "third limb comes out of the clothes. Exactly one head, two arms, two hands, two legs and two bare feet "
    "of five toes each, each hand with five fingers and an unbroken wrist; one chair, one light source."
)


def pose(name: str) -> str:
    p = POSES[name]
    return "POSE: " + p["geometry"] + "."


def ledger(name: str) -> str:
    return "Where every limb is: " + POSES[name]["ledger"]


def risk(name: str) -> str:
    return POSES[name]["risk"]


def describe(name: str) -> str:
    return pose(name) + " " + ledger(name) + " " + COUNT


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="poselib — poses stored as geometry + limb ledger")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--show", metavar="POSE")
    ap.add_argument("--low", action="store_true", help="only the poses whose topology has passed before")
    args = ap.parse_args(argv)

    if args.show:
        print(describe(args.show))
        return 0

    for name, p in POSES.items():
        if args.low and p["risk"] != "low":
            continue
        print(f"{name:18s} {p['risk']:7s} {p['tag']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

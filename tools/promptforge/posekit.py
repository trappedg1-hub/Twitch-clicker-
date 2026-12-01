#!/usr/bin/env python3
"""posekit — build a pose out of parts that cannot go missing.

Every anatomical artefact we have paid for came from the same sentence-level hole: a limb that
was never given a place in the scene. Two feet floating above the back in e28, a foot with no
shin in e16, a third arm in the early L2 frames. The fix is mechanical — build the pose from
slots, require that each of them is filled, and refuse to compile a pose that leaves a hand or a
foot unplaced.

Three rules are baked in, each measured:

* **hips are placed against the chair, never against the frame** — "at the level of the two
  armrests" renders, "carried high" is refused (e26 vs e29), and the same trick is what keeps
  the five-star base in frame;
* **every hand and every foot gets a sentence position**, because the unpinned limb is the one
  the model invents a second copy of;
* **no adjective of degree** — the grammar has no slot for "wide", "high" or "as much as
  possible", because those are the words that get refused and, worse, that leave the drawing
  ambiguous.

    python3 tools/promptforge/posekit.py --preset wariza
    python3 tools/promptforge/posekit.py --preset on_stomach --hips front_edge --check
    python3 tools/promptforge/posekit.py --list
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anatomy  # noqa: E402
import artifacts  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BUDGET = 780  # the accepted corpus never exceeds this for a POSE block

SUPPORT = {
    "seated": "she sits on the front half of the cushion",
    "seated_back": "she leans back into the corner of the seat and the backrest",
    "on_stomach": "she lies forward along the front half of the cushion on her stomach, her chest "
                  "and her elbows on the seat",
    "reclined": "she lies back along the cushion with her shoulders at the top of the backrest",
    "kneeling": "she kneels upright on the cushion with both shins along the seat",
}

HIPS = {
    "armrests": "her hips at the level of the two armrests",
    "front_edge": "her hips at the front edge of the seat",
    "backrest": "her hips against the base of the backrest",
}

KNEES = {
    "wariza": "both knees folded back beside her hips with the inside of each knee flat on the seat",
    "together_side": "both knees folded together to one side, the lower shin along the seat",
    "up_crossed": "both knees up over her stomach so her shins cross above it",
    "up_behind": "both knees bend up behind her",
    "apart_kneel": "both knees apart on the cushion, her weight on her shins",
    "one_folded": "one knee folded under her and the other come up in front of her chest",
    # the s6 winner: knees up and apart with the whole leg in view, no leg dropping towards the
    # floor. Same physics as s6_d/s6_g, two encodings so a block has somewhere to go.
    "up_open": "both knees drawn up and open to the two sides of her body",
    "up_open_plain": "both knees up with a knee on each side of her body, the thighs apart",
    # s17: the tease angles. The whole difference is where the knee is relative to the chest: over
    # it, the thighs foreshorten toward the lens and the soles become the nearest object in frame.
    "up_to_lens": "both knees up over her chest and pointing at the lens, the thighs shortened and "
                  "the knees the widest thing in frame",
    "up_one_high": "one knee up over her chest with the foot in the air, the other leg folded low "
                   "along the seat",
    "up_pressed": "both knees drawn tight against her chest, the heels close to her seat and the "
                  "soles turned out to the lens",
}

FEET = {
    "behind_calves": "the toes of both feet show behind her calves, five on each foot",
    "heels_together": "the two feet lifted above her lower back with the heels touching and the "
                      "soles turned to the sides, five toes on each foot",
    "at_face": "her two feet sit at the level of her face with the soles facing each other, five "
               "toes on each foot",
    "on_cushion": "both feet rest on the cushion beside her hips with the toes pointing back, "
                  "five on each foot",
    "in_frame_lower": "both feet rest on the cushion in the lower third of the frame, the toes "
                      "toward the lens and the nails showing, five on each foot",
    # with a raised knee the old on_cushion wording was a contradiction — a knee in front of the
    # chest cannot have its foot beside her hip — and the model resolved it by inventing a third
    # leg down the middle of the frame (s5_a, s5_c, s5_d, all three)
    "raised_flat": "the raised foot flat on the cushion, toes turned outward, five toes on it, her "
                   "other foot tucked under her hip, five toes showing",
    # where a foot is put decides whether a second pair appears. In front of the hips the model
    # counts two and stops; beside or behind them it has to invent the pair it cannot see
    # (s6_b, s6_c: two bare feet at her hips and a third stockinged leg down the middle).
    "flat_in_front": "both feet flat on the cushion just in front of her hips, the toes turned up, "
                     "five toes on each foot",
    # the second face is in the hands and the feet: a grip and curled toes read as arousal with no
    # undressing and no arch, which is exactly the room the filter has left us
    "flat_in_front_curled": "both feet flat on the cushion in front of her hips, the toes curled "
                            "against the fabric, five toes on each foot",
    # s15: placements that put a sole in the frame, which is the one view where the arch is the
    # silhouette. `flat_in_front_curled` reads the gesture; these read the shape.
    "soles_to_lens": "both feet flat on the cushion in front of her hips with the soles turned up "
                     "toward the lens, five toes on each foot",
    "one_sole_up": "the near foot flat on the cushion with its sole turned to the lens, the far foot "
                   "tucked under her hip, five toes on each foot",
    "dangling_edge": "the near foot hanging off the front edge of the seat, the toes drooping, the "
                     "far foot tucked under her, five toes on each foot",
}

# front placements keep both feet in the silhouette; side and back ones are hidden behind the
# body and only read as a single pair under a long skirt
# s17: the foot as the nearest object. `soles_push` is the one that changes the composition —
# the sole is larger than the face and everything else compresses behind it.
FEET_EXTRA = {
    "soles_push": ("both soles pushed at the lens, the near one larger than her head and the far "
                   "foot half hidden behind it, five toes on each"),
    "soles_high": ("both soles turned up to the lens above the level of her knees, the heels "
                   "together and the toes apart, five toes on each foot"),
    "one_sole_forward": ("her near sole pushed at the lens with the toes curled back, the other "
                         "foot under her hip, five toes on each"),
}
FEET.update(FEET_EXTRA)

FEET_PLACE = {
    "behind_calves": "back",
    "heels_together": "back",
    "at_face": "front",
    "on_cushion": "side",
    "in_frame_lower": "front",
    "raised_flat": "mixed",
    "flat_in_front": "front",
    "flat_in_front_curled": "front",
    "soles_to_lens": "front",
    "one_sole_up": "mixed",
    "dangling_edge": "side",
    "soles_push": "front",
    "soles_high": "front",
    "one_sole_forward": "front",
}

ARMS = {
    # s20: the grip. A finished pose puts the hands somewhere; the hot pose puts them *in* something —
    # fingers dug into her own thigh hard enough to dent it. It is the same hand as `on_thighs` with
    # pressure in it, which is why it is a slot and not a different pose.
    # "the flesh dented where she holds it" rendered as two red patches on her knees in s20_hot_i and
    # s20_hot_j — the model draws a dent as a mark on the skin, not as a displacement of it. The grip
    # is carried by the fingers, the knuckles and the tendons instead: those are lines, and lines get
    # drawn. Same heat, no bruise.
    "grip_own_thigh": ("her hands grip her own thighs, the fingers dug in, the knuckles pale and the "
                       "tendons standing on the back of her hand"),
    "cushion_front": "her hands rest flat on the cushion in front of her knees with the fingers "
                     "together and the nails cut at the fingertip",
    "on_thighs": "her hands lie along her own thighs with the fingers together and the nails cut "
                 "at the fingertip",
    "behind_hip": "one hand behind her hip on the cushion, the other along her knee, the fingers "
                  "together and the nails cut at the fingertip",
    "chin": "her chin rests on one hand while the other lies on the seat beside her hip, the "
            "fingers together and the nails cut at the fingertip",
    "ankles": "both hands hold the outsides of her ankles with the fingers together and the nails "
              "cut at the fingertip",
    "grip_edge": "her hands grip the cushion edge either side of her hips, the knuckles pale, the "
                 "fingers together and the nails cut at the fingertip",
    "on_seat": "both hands rest on the seat beside her hips with the fingers together and the "
               "nails cut at the fingertip",
    # s17: the hand that is part of the tease. Without this slot the MOMENT clause and the ARMS
    # clause contradicted each other — one said the hand was on the hem, the other on the seat.
    "hem": "one hand flat on the hem of her dress holding it down, the other on the seat beside "
           "her hip, the fingers together and the nails cut at the fingertip",
}

# FIX for e35: a CAMERA block at the end of the prompt does not tilt anything. The angle has to
# be built out of the torso, the head and the hips — so it becomes a pose slot, not a caption.
TILT = {
    "level": "her torso upright over her hips",
    "back_into_seat": "her torso leaning back into the corner of the seat",
    "forward_over_knees": "her torso leaning forward over her knees",
    "up_to_the_lens": "her chest lifted toward the lens with her shoulders rolled back",
    "down_and_away": "her torso turned slightly away with her chin over one shoulder",
    # the s6 review said the pose was right and the heat was missing. An arch is the cheapest way
    # to put heat into the body itself instead of into the description of the body.
    "arched": "her chest lifted toward the lens, her back arched, her hips tipped forward",
}

HEAD = {
    "level": "her head level",
    "up": "her head tipped up",
    "down": "her chin down",
    "back": "her head tipped back",
    "over_shoulder": "her head turned over her shoulder",
}

CAMERA_PRESETS = {
    # what the camera should do, expressed through the figure
    "above": {"tilt": "down_and_away", "head": "down", "gaze": "up"},
    "below": {"tilt": "up_to_the_lens", "head": "up", "gaze": "up"},
    "level": {"tilt": "level", "head": "level", "gaze": "up"},
}

# The two halves of a pose that make it read: the twist between ribcage and pelvis, and where the
# weight actually is. Every preset before this round was flat (pose_theory.py scored them 13-34)
# because the slot vocabulary had no way of saying either of these things.
TWIST = {
    "none": "",
    "ribcage_to_lens": "her ribcage turned toward the lens, her pelvis square to the seat, the two "
                       "halves tilted against each other",
    "shoulders_away": "her shoulders turned away from the lens while her hips face the seat, the two "
                      "tilted opposite ways",
    "over_shoulder": "her shoulders turned away with her chin over the near shoulder",
}

WEIGHT = {
    "none": "",
    "one_hip": "her weight on her right hip, that hip pushed up, her left thigh relaxed across the seat",
    "forward": "her weight forward on her thighs, the seat taking only her hips",
    "into_backrest": "her weight into the backrest with her hips slid to the front edge",
    # heat the body instead of the description of the body: a tremble is the one marker of arousal
    # that reads in a still frame without undressing anyone further
    "one_hip_trembling": "her weight on her right hip, that hip pushed up, her thighs trembling",
}

GAZE = {
    "over_shoulder": "her eyes come over her shoulder into the lens under half-lowered lids",
    "up": "her eyes come up into the lens under half-lowered lids",
    "down": "her eyes stay down under half-lowered lids",
    "lashes": "her eyes come up into the lens through her lashes",
    "lashes_up": "her eyes lift into the lens from under her lashes, her chin up",
    # s19: the expression set had four states and only one of them could close an eye — a gaze slot
    # per lid position, not per mood. Shut is a different drawing (the lash line becomes the eye, the
    # lid crease moves, the brow follows) and it is the state the genre uses for the moment the body
    # wins. It is a *drawing*, not an act, so it costs nothing at the filter.
    "shut": "her eyes are squeezed shut, the lashes meeting in one dark line and the lower lids "
            "drawn up",
}

MOUTH = {"open": "her mouth open", "parted": "her lips parted", "closed": "her mouth closed",
         "open_tongue": "her mouth open with her tongue at her teeth",
         "open_breath": "her mouth open, her breath ragged"}

PIN = "both arms inside the frame"

# s21f: the pose library was a chair library. Every preset composed from support in
# {seated, seated_back, reclined, kneeling, on_stomach} — five ways to be on that chair and nothing
# else. Twenty rounds of "the same body on the same chair" is what the eye started to see. These are
# written whole rather than composed from slots, because a standing pose is not a variation of a seated
# one: it has its own support, its own contact and its own line from the heel to the crown. Adding
# "stand" as a sixth support would have produced sentences like "standing, her hips against the
# backrest, her knees apart on the cushion" — three contradictions in one clause.
STANDING = {
    "stand_foot_on_seat": (
        "she stands in front of the chair turned three-quarters away from the lens, her left foot flat "
        "on the seat cushion inside its high heel, her left knee bent and lifted, her right leg straight "
        "and bearing her weight with the heel of the right shoe on the floor; both hands on the top edge "
        "of the backrest; her hips pushed back and her back arched; her head turned over her shoulder to "
        "the lens"
    ),
    "stand_hand_on_backrest": (
        "she stands beside the chair in three-quarter to the lens, one hand on the top edge of the "
        "backrest, her weight on her right leg and her left knee bent so the left foot rests on its toe "
        "inside its high heel, five toes inside the shoe; her other arm hangs at her side with the hand "
        "open; her hips pushed to one side, her spine long, her shoulders back; her chin "
        "down and her eyes up into the lens"
    ),
    "lean_over_backrest": (
        "she stands behind the chair and leans forward over the top edge of the backrest, both forearms "
        "resting on it and her hands hanging loose on the far side; her feet apart on the floor inside "
        "their high heels with the heels lifted a little and the toes inside them; her hips pushed back and "
        "her back long, flat "
        "and arched at the waist; her head up and turned a little over her shoulder to the lens"
    ),
    "kneel_floor_beside": (
        "she kneels on the floor beside the chair, both knees together on the ground, her shins flat and "
        "her feet behind her with the toes pointing back, the high heels set neatly side by side on the "
        "floor beside her; her right hand on the edge of the seat and her left hand on her own thigh; "
        "her back straight and her shoulders down; her chin up and her eyes on the lens; both legs and "
        "both hands inside the frame, nothing cut by the edge"
    ),
    "sit_floor_backrest": (
        "she sits on the floor with her back against the base of the chair, both knees up and apart, both "
        "feet flat on the floor inside their high heels with the toes in them and the heels at the "
        "back; her hands braced on the floor behind her hips; her head tipped back against the seat and "
        "her eyes on the lens; both feet and both hands inside the frame"
    ),
    "stand_behind_chair": (
        "she stands behind the chair with both hands on the top edge of the backrest and her feet apart "
        "on the floor inside their high heels, the toes of both shoes visible in the front of the frame; "
        "her shoulders square to the lens and her chest lifted; her hips a little back; her chin down "
        "and her eyes up into the lens under half-lowered lids"
    ),
}

# s21g: «микс стоячих и сидячих, и даже можно лежачую на стуле». STANDING answered half of that and
# left the other half as a choice between two things that are not a choice: on the chair or off it.
# These four are the middle of the ladder — a perch with the tailbone off the cushion, a hip parked
# on the armrest with one foot still on the floor, and two ways to lie along the seat. Written whole
# for the same reason STANDING is: slots that say "hips on the armrest" and "knees on the cushion"
# at once produce a body solved as an average, which is the fault that invented the third foot.
MIXED = {
    "perch_front_edge": (
        "she sits on the very front edge of the seat, only the tops of her thighs on the cushion and her "
        "tailbone off it, her back straight and her shoulders turned a quarter to the lens; both legs "
        "together and dipped, both feet flat on the floor inside their high heels with the pointed toes in "
        "the front of the frame and the heels at the back; her hands on the edge of the seat beside her "
        "hips, the knuckles pale; her chin down and her eyes up into the lens"
    ),
    "hip_on_armrest": (
        "she is half sitting and half standing, one hip parked on the padded armrest: her right hip and "
        "the back of her right thigh down on it, her right knee bent and her right foot on the seat "
        "cushion inside its high heel; her left leg straight down to the floor with the left foot flat "
        "inside its shoe, the pointed toe in the front of the frame; both hands behind her on the "
        "backrest; her chest lifted and her head tipped back, her eyes down to the lens along her cheek"
    ),
    "lie_on_seat_side": (
        "she lies on her side along the seat, her hip at the front edge and her head laid on the padded "
        "armrest, one arm folded under her head and the other hand on the seat between her thighs; her "
        "upper knee drawn up and forward over the lower one, both legs together over the front edge of "
        "the seat, both feet down inside their high heels with the pointed toes in the frame; her back "
        "arched and her hips rolled toward the lens; her chin up and her eyes on the lens"
    ),
    "lie_back_on_seat": (
        "she lies back along the seat, her shoulders and the back of her head against the backrest and "
        "her hips at the front edge, both knees bent up and apart with both feet flat on the seat cushion "
        "inside their high heels, both shoes turned in profile with the pointed toes to the side and the "
        "soles turned away, both feet inside the frame; "
        "both hands gripping the front edge of the seat under her hips; her chin down on her chest and "
        "her eyes up into the lens"
    ),
    "straddle_seat_ride": (
        "she straddles the seat facing the lens, her hips down on the front of the cushion, the seat between "
        "her thighs, both knees "
        "wide on either side of it and turned out, the inside of each thigh to the key, the fold under "
        "each buttock drawn; her hips low and rocked forward, her shins hanging down in front of the "
        "seat and both bare feet off the floor, the toes pointed and spread with each sole turned to the "
        "lens, the arches high, the nails in a row, the band of the mesh across each shin; both hands "
        "white-knuckled and pale on the front edge of the cushion beside her hips, her arms straight "
        "and trembling, her shoulders hunched; her chin "
        "down and her eyes up into the lens from under her lashes; both feet and both hands inside "
        "the frame"
    ),
    "straddle_backrest_grind": (
        "she straddles the seat facing away from the lens, her chest down on the top of the backrest and her "
        "hips rocked back against it, her back long and arched, the fold under each buttock drawn; her "
        "head turned so her cheek rests on the backrest and her eyes come round into the lens; both "
        "knees on the cushion and both bare feet up behind her, each sole turned to the lens, the toes spread "
        "and the nails in a row, the ankle bones two small points, the arches drawn, the band of the "
        "mesh across each shin; both hands gripping the far edge of the backrest with the knuckles "
        "pale; both feet and both hands inside the frame"
    ),
    "kneel_over_seat_rock": (
        "she kneels over the seat with both knees on the cushion and her hips down and rocked back onto her "
        "heels, the backrest between her thighs, her chest low over the front edge of it; her lower back "
        "arched and the inside of both thighs turned to the key, the fold under each buttock drawn; her "
        "hands behind her on the cushion, her wrists side by side and her knuckles pale; both bare feet "
        "up behind her, each sole turned to the lens, the toes curled and the nails in a row, the arches "
        "lifted; her cheek on the backrest, her eyes into the lens, her mouth open; both feet and both "
        "hands inside the frame"
    ),
    "armrest_straddle": (
        "she sits astride one armrest, the padded bar pressed between her thighs and her hips rocked forward "
        "along it, her right leg down the inside of the armrest with the bare foot on the cushion, the "
        "sole turned to the lens and the arch lifted, her standing leg trembling, her left leg down the outside with the bare foot on the "
        "floor, the toes gripping and the ankle bones two small points; her chest turned to the lens and "
        "her lower back arched, the fold under each buttock drawn; both hands behind her gripping the "
        "armrest, her arms straight; her chin down and her eyes up into the lens; both feet and both "
        "hands inside the frame"
    ),
    "chair_legs_over_armrest": (
        "she lies back across the seat, her shoulders on the far end of the cushion and her hips on "
        "the near edge, both legs together and lifted over the near armrest so they hang down "
        "outside it, both bare feet in the air beyond it with each sole turned to the lens, the "
        "toes spread and the nails in a row; her back arched along the seat, the fold under each "
        "buttock drawn, the inside of her thighs to the key; one arm folded up under her hair with "
        "the elbow wide, the other hand flat on the cushion above her hip with the knuckles pale; "
        "her chin up and her eyes down into the lens; both feet and both hands inside the frame"
    ),
    "chair_backbend_over_backrest": (
        "she leans back over the top of the backrest, her hips on the front of the cushion and "
        "rolled up, her spine curved back over the bar so her chest and throat face the lens and "
        "her head hangs back beyond the chair, her hair falling straight down; both knees wide "
        "apart and both bare feet up on the cushion with the toes curled into it and the nails "
        "pale, the arches high, the inside of each thigh drawn smooth and shining, the fold under "
        "each buttock drawn; both arms straight and reaching back to grip the far edge of the seat "
        "with the knuckles pale and trembling; her eyes half closed and looking up into the lens through her "
        "lashes, her mouth open; "
        "both feet and both hands inside the frame"
    ),
    "chair_kneel_facing_backrest": (
        "she kneels on the seat facing the backrest, both knees on the cushion and her hips up and "
        "back, her chest down on the top of the backrest and her cheek on it; her lower back arched "
        "so the fold under each buttock is drawn tight and the inside of both thighs faces the key; "
        "both bare feet up behind her, each sole turned to the lens with the toes spread and the "
        "nails in a row, the arches lifted and the ankle bones two small points; both hands "
        "gripping the front edge of the cushion with the knuckles pale; her eyes come round over "
        "her shoulder into the lens; both feet and both hands inside the frame"
    ),
    "chair_hips_off_edge": (
        "she arches off the front edge of the seat, her hips clear of the cushion and only her "
        "shoulder blades and the back of her head resting on it, both legs bent and held up in the "
        "air with the knees apart, both bare feet with each sole turned to the lens, the heels "
        "drawn up and the toes spread; her lower back arched and her chest lifted, the fold under "
        "each buttock drawn; one hand gripping the near armrest with the knuckles pale, her other "
        "hand flat on her own belly; her chin down and her eyes up into the lens; both feet and "
        "both hands inside the frame"
    ),
    "chair_knees_over_armrests": (
        "she sits on the front of the seat with both knees hooked out over the two armrests, her "
        "thighs spread wide and both shins hanging outside the chair, both bare feet in the air "
        "below them, heels lifted, toes curled and spread, the nails pale in a row, the soles "
        "turned out to either side and the arches lifted; her hips rolled up off the cushion, the "
        "fold under each buttock drawn, the inside of each thigh drawn smooth and shining; her "
        "chest to the lens, both arms reaching back to the far edge of the seat, her hands flat on "
        "it, knuckles pale and trembling; her chin down and her eyes up into the lens; both feet "
        "and both hands inside the frame"
    ),
}

# s21i, «more sensual pose»: the two poses the last round did not have — an arch with both hands in
# her hair, and a sideways tuck with the knees together. Both keep the count cheap: the arch stands on
# two separated feet, the tuck keeps the two feet beside the hip rather than stowed under it.
MIXED.update({
    "arch_hands_in_hair": (
        "she stands beside the chair with her weight on her right leg, her left knee bent and the left "
        "foot resting on its toe inside its high heel with five toes in the shoe, the right foot flat "
        "on the floor; her hips pushed to one side so her waist bends in a long curve, her back arched "
        "and her chest lifted; both arms up and both hands in her hair, the elbows out and high; her "
        "shoulders rolled back; her chin up and her eyes down the line of her cheek into the lens; "
        "both feet and both hands inside the frame"
    ),
    # the first draft was "both feet tucked up on the cushion beside her hip", and the render put one
    # shoe where two belong: two feet in one place is the same fault as crossed shins — the pair
    # merges. The knees stay together, the feet come down where they can stand apart.
    "sit_sideways_legs_down": (
        "she sits sideways across the seat with her right hip against one armrest and both knees "
        "together over the corner of the seat, both shins hanging down and both feet on the floor in "
        "front of her, the near foot flat inside its high heel and the far foot a step behind on its "
        "toe inside its shoe, five toes in each shoe; her shoulders turned square to the lens and her "
        "chest lifted, one hand on the top edge of the backrest and the other on her own knee; her "
        "spine arched and her chin down, her eyes up into the lens; both feet and both hands inside "
        "the frame"
    ),
})

# s21k, «ломай стену»: the wall named in docs/s21-office-siren.md is the *presented* torso — hips back,
# chest lifted, hands out of the way. These four keep the stance and give her hands a job, which is the
# one thing the accepted frames all had in common.
MIXED.update({
    "stand_shoe_on_seat": (
        "she stands turned a quarter to the lens with her left foot flat on the seat cushion inside its "
        "high heel and her right foot on the floor inside its shoe, the pointed toe in the front of the "
        "frame; her left knee bent and carried forward, her weight on the right leg; both hands on her "
        "own left thigh, the fingers spread over it and the knuckles pale; her shoulders square to the "
        "lens and her chin down, her eyes up into the lens; both feet and both hands inside the frame"
    ),
    "stand_hands_on_hips": (
        "she stands beside the chair with her weight on her right leg, her left knee bent and the left "
        "foot resting on its toe inside its high heel, five toes in the shoe; both hands on her own hips "
        "with the elbows out and high, both thumbs on the front of her hip bones; her waist drawn in "
        "under her ribs and her shoulders rolled back; her head tipped a little to one side and her eyes "
        "on the lens under half-lowered lids; both feet and both hands inside the frame"
    ),
    "lean_forearms_chin": (
        "she stands behind the chair and folds both forearms on the top edge of the backrest, her chin "
        "resting on her own forearm and both hands hanging loose on the far side; her feet apart on the "
        "floor inside their high heels with the toes of both shoes inside them; her hips a little back "
        "and her back long, her waist dipped; her eyes up into the lens from under her lashes; both "
        "feet and both hands inside the frame"
    ),
    "lie_legs_on_backrest": (
        "she lies back along the seat with her shoulders and the back of her head against the cushion "
        "and her hips at the front edge, both legs raised and both calves resting on the top edge of the "
        "backrest, both knees a little apart, both feet in the air inside their high heels with the toes "
        "of both shoes turned to the side; both hands on her own stomach, the fingers spread below her "
        "ribs; her chin down on her chest and her eyes up into the lens; both feet and both hands inside "
        "the frame"
    ),
})

# s21l, «нога на стуле, перебирай стоячие позы»: one leg up on the seat is the genre's standing
# staple and we had exactly one version of it. These are the same lever at different angles: hands in
# her hair, elbow on her own knee, both hands on the thigh, and the toe-only version where the shoe
# rests on the cushion by its tip.
MIXED.update({
    "stand_seat_hands_hair": (
        "she stands with her left foot flat on the seat cushion inside its high heel, her left knee bent "
        "and carried out, her right leg straight on the floor inside its shoe with the pointed toe in the "
        "front of the frame; both arms up and both hands in her hair with the elbows out and high, so her "
        "chest is turned square to the lens; her waist drawn in and her hips a little to the side; her "
        "chin down and her eyes up into the lens under half-lowered lids; both feet and both hands inside "
        "the frame"
    ),
    "stand_seat_elbow_on_knee": (
        "she stands with her left foot flat on the seat cushion inside its high heel and her right foot "
        "flat on the floor inside its shoe, the pointed toe in the front of the frame; her left knee bent "
        "and carried forward, her left elbow on her own knee with her chin on her fist; her right hand on "
        "her own hip with the elbow out; her back long and her shoulders square to the lens; her eyes on "
        "the lens from under her lashes; both feet and both hands inside the frame"
    ),
    "stand_toe_on_seat": (
        "she stands with only the tip of her left shoe on the seat cushion, the heel lifted and the sole "
        "bent, her left knee carried high and out; her right leg straight on the floor inside its high "
        "heel with the pointed toe in the front of the frame; both hands on her own left thigh, the "
        "fingers spread over it; her chest turned a quarter to the lens and her chin down, her eyes up "
        "into the lens; both feet and both hands inside the frame"
    ),
})

# s21m, «туфли не фан-сервис»: the whole project draws the arch and the toes, and this wardrobe had
# been hiding both inside a pump. These three put a BARE foot on the chair — flat, on the toes only,
# and turned so the arch shows — with nothing on it at all.
MIXED.update({
    "stand_bare_foot_on_seat": (
        "she stands beside the chair with her left bare foot up on the seat cushion in outer three-quarter, "
        "the toe pointed and the heel lifted so the foot is one silhouette, a single curve from the ankle "
        "to the tip of the big toe, the arch high under it, the ankle narrow, the nails in a row; her "
        "left knee carried out; her hips clear of the seat, her weight on the right leg and that "
        "foot bare on the floor, the heel off the ground and the toes gripping; both hands on her left "
        "thigh, the fingers spread; her chin down and "
        "her eyes up into the lens; both feet and both hands inside the frame"
    ),
    "stand_bare_toes_on_seat": (
        "she stands beside the chair with only the toes of her left bare foot on the seat cushion, the heel "
        "lifted high and the arch drawn taut, the whole foot one curve from the toes to the ankle, the "
        "nails in a row on the cushion; her left knee carried out and up, the inside of that thigh "
        "turned to the key; her right foot bare on the floor in outer three-quarter with the heel "
        "raised and the toe pointed, the arch high, the ankle bones two small points and the skin tight "
        "across the top of the foot; her standing leg trembling, the toes gripping; both hands in her "
        "hair with the elbows out and the hem of the skirt drawn up over one hip; her chest "
        "lifted to the lens, her lower back arched, her chin down and her eyes up into the lens; both "
        "feet and both hands inside the frame"
    ),
    "stand_bare_foot_on_seat_elbow": (
        "she stands beside the chair with her left bare foot up on the seat cushion, the toe pointed and the "
        "ankle turned out so the arch is one long curve and the nails sit in a row along the edge; her "
        "right foot bare on the floor in outer three-quarter, the heel off the ground and the toes "
        "gripping, the instep one raised line, the skin tight across it; the inside of her raised thigh "
        "turned to the key; her left elbow on her own knee with her chin on her fist and her standing "
        "leg trembling, her right hand on her hip with the hem of the skirt drawn up over it; her chest "
        "lifted to the lens, her back long and her shoulders square; her eyes on the lens from under "
        "her lashes; both feet and both hands inside the frame"
    ),
})

# one lookup for both tables, so a caller never has to know which of them a name lives in
WRITTEN = {**{k: (v, "standing") for k, v in STANDING.items()},
           **{k: (v, "seated") for k, v in MIXED.items()}}

PRESETS = {
    "wariza": dict(support="seated", hips="armrests", knees="wariza", feet="behind_calves",
                   arms="cushion_front", gaze="up"),
    "side_saddle": dict(support="seated", hips="armrests", knees="together_side",
                        feet="on_cushion", arms="behind_hip", gaze="up"),
    "on_stomach": dict(support="on_stomach", hips="armrests", knees="up_behind",
                       feet="heels_together", arms="chin", gaze="over_shoulder"),
    "reclined_legs_up": dict(support="reclined", hips="front_edge", knees="up_crossed",
                             feet="at_face", arms="ankles", gaze="up"),
    "kneel_tall": dict(support="kneeling", hips="backrest", knees="apart_kneel",
                       feet="on_cushion", arms="on_thighs", gaze="up"),
    # s13: the one lever that broke a wall all round — same costume, same light, same register, and
    # the maid that kept dying on kneel_on_elbows passed the moment the torso was vertical. These
    # three presets are that lever being pulled in different directions, because a lever that works
    # once is a cell, and a lever that works four times is a rule.
    #   open:   contrapposto kneel, ribcage to the lens, seat under both hands
    #   reach:  the grip — hands on the cushion edge, knuckles pale (reads as arousal, dresses nobody)
    #   lean:   torso forward over the knees, hips high behind — the presenting line, upright head
    "kneel_tall_open": dict(support="kneeling", hips="backrest", knees="apart_kneel",
                            feet="on_cushion", arms="on_seat", gaze="lashes", head="down",
                            twist="ribcage_to_lens", weight="one_hip_trembling"),
    "kneel_tall_reach": dict(support="kneeling", hips="backrest", knees="apart_kneel",
                             feet="on_cushion", arms="grip_edge", gaze="lashes_up", head="up",
                             tilt="arched", weight="one_hip_trembling"),
    "kneel_tall_lean": dict(support="kneeling", hips="backrest", knees="apart_kneel",
                            feet="on_cushion", arms="cushion_front", gaze="up", head="up",
                            tilt="forward_over_knees", weight="forward"),
    # the tension presets: same chair, same slots, but the two halves work against each other
    "twist_knee_up": dict(support="seated", hips="front_edge", knees="one_folded",
                          feet="raised_flat", arms="behind_hip", gaze="up", head="down",
                          tilt="back_into_seat", twist="ribcage_to_lens", weight="one_hip"),
    "lean_twist": dict(support="seated", hips="front_edge", knees="one_folded",
                       feet="raised_flat", arms="behind_hip", gaze="over_shoulder",
                       head="over_shoulder", tilt="forward_over_knees", twist="over_shoulder",
                       weight="forward"),
    "side_saddle_twist": dict(support="seated", hips="armrests", knees="together_side",
                              feet="on_cushion", arms="behind_hip", gaze="up", head="down",
                              tilt="level", twist="shoulders_away", weight="one_hip"),
    # s6: the one composition that came back clean twice in a swimsuit — knees up and apart,
    # both feet in front of the hips, chest to the lens
    "knees_up_open": dict(support="seated", hips="armrests", knees="up_open",
                          feet="flat_in_front", arms="behind_hip", gaze="up",
                          head="down", tilt="back_into_seat", twist="ribcage_to_lens",
                          weight="one_hip"),
    "recline_twist": dict(support="reclined", hips="front_edge", knees="one_folded",
                          feet="raised_flat", arms="on_thighs", gaze="up", head="up",
                          tilt="back_into_seat", twist="ribcage_to_lens", weight="into_backrest"),
}


# slot values that cannot both be true; the model does not resolve them, it invents a limb
CONFLICTS = {
    ("one_folded", "on_cushion"): "the raised knee cannot have its foot beside her hip — use feet="
                                  "raised_flat",
    ("up_crossed", "on_cushion"): "knees over the stomach cannot have both feet beside her hips",
    ("up_behind", "on_cushion"): "knees bent up behind her cannot have both feet beside her hips",
}


# s17: four tease presets. They exist because the round's subject is the *camera placed in the
# body's space* — the legs up, the sole forward, the lens low — and a preset is the only place in
# this toolkit where a camera can be expressed as anatomy instead of as a caption.
PRESETS.update({
    "legs_up_to_lens": dict(support="seated_back", hips="front_edge", knees="up_to_lens",
                            feet="soles_push", arms="on_seat", gaze="lashes", head="down",
                            twist="ribcage_to_lens", weight="into_backrest"),
    "legs_up_tease": dict(support="seated_back", hips="front_edge", knees="up_one_high",
                          feet="one_sole_forward", arms="behind_hip", gaze="lashes_up", head="up",
                          twist="ribcage_to_lens"),
    "soles_forward": dict(support="reclined", hips="front_edge", knees="up_pressed",
                          feet="soles_high", arms="ankles", gaze="up", head="down",
                          weight="into_backrest"),
    "knees_up_low": dict(support="seated", hips="front_edge", knees="up_to_lens",
                         feet="soles_high", arms="grip_edge", gaze="up",
                         twist="ribcage_to_lens"),
})


def build(support: str, hips: str = "", knees: str = "", feet: str = "", arms: str = "",
          gaze: str = "",
          mouth: str = "open", tilt: str = "level", head: str = "level",
          camera: str | None = None, twist: str = "none", weight: str = "none",
          arch: bool = False) -> dict:
    """An angle is asked for through the figure, never through a CAMERA caption.

    `camera` expands to a torso tilt, a head position and a gaze, which is the only version of
    "from above" the model actually obeys — a caption lost to the pose text (e35).
    """
    if camera:
        if camera not in CAMERA_PRESETS:
            raise KeyError(f"unknown camera {camera!r}; try --list")
        preset = CAMERA_PRESETS[camera]
        tilt, head, gaze = preset["tilt"], preset["head"], preset["gaze"]
    # `arch` is applied after the camera on purpose: the camera decides where the chest points and
    # the arch decides what the spine does, and s6 proved the second cannot be left out
    if arch:
        tilt = "arched"
    if support in WRITTEN:
        # a whole written pose: the slots do not apply, and the text is already a sentence of its own
        body, family = WRITTEN[support]
        text = "POSE: " + body + "."
        check = anatomy.check(text)
        risk = artifacts.score(text)
        return {"text": text, "chars": len(text), "slots": {"support": support}, "check": check,
                "risk": risk, "problems": list(check.get("problems") or []),
                "notes": [f"artefact risk {risk['risk']}: {r}" for r in risk["reasons"]],
                "family": family}

    for name, table, key in (("support", SUPPORT, support), ("hips", HIPS, hips),
                             ("knees", KNEES, knees), ("feet", FEET, feet),
                             ("arms", ARMS, arms), ("gaze", GAZE, gaze),
                             ("mouth", MOUTH, mouth), ("tilt", TILT, tilt), ("head", HEAD, head),
                             ("twist", TWIST, twist), ("weight", WEIGHT, weight)):
        if key not in table:
            raise KeyError(f"unknown {name} {key!r}; try --list")

    # empty slots simply do not appear: a pose that does not ask for a twist should not say
    # "twist: none" to the model
    torso = "; ".join(x for x in (TILT[tilt], TWIST[twist], HEAD[head], WEIGHT[weight]) if x)
    text = (f"POSE: {SUPPORT[support]}, {HIPS[hips]}; {torso}; "
            f"{KNEES[knees]}; {FEET[feet]}; {ARMS[arms]}, {PIN}; {GAZE[gaze]}, {MOUTH[mouth]}.")
    check = anatomy.check(text)
    risk = artifacts.score(text)
    problems = list(check.get("problems") or [])
    # a medium risk is information, not a veto: crossed shins are a legitimate pose, they are
    # just the one that drifts (e32). Only a high score blocks.
    notes = [f"artefact risk {risk['risk']}: {r}" for r in risk["reasons"]]
    if risk["level"] == "high":
        problems.append("artefact risk high — pick a slot option that does not cross or point "
                        "at the lens")
    if FEET_PLACE[feet] in ("side", "back"):
        notes.append(f"feet are placed {FEET_PLACE[feet]} of her hips — legible as one pair only "
                     f"under a long skirt; bare-legged this became a third leg (s6_b, s6_c)")
    conflict = CONFLICTS.get((knees, feet))
    if conflict:
        problems.append(f"contradiction: {conflict}")
    if len(text) > BUDGET:
        problems.append(f"POSE is {len(text)} chars, budget {BUDGET}")
    return {
        "text": text,
        "chars": len(text),
        "anatomy": check.get("ok", False),
        "risks": check.get("risks") or [],
        "problems": problems,
        "notes": notes,
        "risk": risk["risk"],
        "risk_level": risk["level"],
        "ok": not problems,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", choices=sorted(PRESETS))
    ap.add_argument("--support", choices=sorted(SUPPORT))
    ap.add_argument("--hips", choices=sorted(HIPS))
    ap.add_argument("--knees", choices=sorted(KNEES))
    ap.add_argument("--feet", choices=sorted(FEET))
    ap.add_argument("--arms", choices=sorted(ARMS))
    ap.add_argument("--gaze", choices=sorted(GAZE), default="up")
    ap.add_argument("--mouth", choices=sorted(MOUTH), default="open")
    ap.add_argument("--tilt", choices=sorted(TILT), default="level")
    ap.add_argument("--head", choices=sorted(HEAD), default="level")
    ap.add_argument("--twist", choices=sorted(TWIST), default="none",
                    help="ribcage against pelvis: the axis every old preset was missing")
    ap.add_argument("--weight", choices=sorted(WEIGHT), default="none")
    ap.add_argument("--camera", choices=sorted(CAMERA_PRESETS),
                    help="build the angle into the figure instead of captioning it")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    if args.list:
        for title, table in (("support", SUPPORT), ("hips", HIPS), ("tilt", TILT),
                             ("head", HEAD), ("knees", KNEES),
                             ("feet", FEET), ("arms", ARMS), ("gaze", GAZE), ("mouth", MOUTH),
                             ("twist", TWIST), ("weight", WEIGHT)):
            print(f"{title}: " + ", ".join(table))
        print("presets: " + ", ".join(PRESETS))
        print("cameras: " + ", ".join(CAMERA_PRESETS) + "  (an angle is a torso, head and gaze)")
        return 0

    if args.preset:
        parts = dict(PRESETS[args.preset])
    else:
        missing = [n for n in ("support", "hips", "knees", "feet", "arms") if not getattr(args, n)]
        if missing:
            ap.error("missing slots: " + ", ".join(missing) + " (or use --preset)")
        parts = dict(support=args.support, hips=args.hips, knees=args.knees, feet=args.feet,
                     arms=args.arms)
    if args.camera and not args.preset:
        # an angle is geometry: it moves the torso, the head and the gaze together
        for slot, value in CAMERA_PRESETS[args.camera].items():
            parts[slot] = value
    parts.setdefault("gaze", args.gaze)
    parts.setdefault("mouth", args.mouth)
    parts.setdefault("tilt", args.tilt)
    parts.setdefault("head", args.head)
    parts.setdefault("twist", args.twist)
    parts.setdefault("weight", args.weight)

    result = build(**parts)
    import pose_theory  # local: pose_theory imports nothing from here, so no cycle
    tension = pose_theory.score(result["text"])
    print(result["text"])
    print(f"\nchars {result['chars']}/{BUDGET}  anatomy {'ok' if result['anatomy'] else 'FAIL'}"
          f"  tension {tension['tension']}/100 ({tension['verdict']})"
          f"  artefact risk {result['risk']} ({result['risk_level']})"
          + (f"  risks: {', '.join(result['risks'])}" if result["risks"] else ""))
    for n in result.get("notes") or []:
        print(f"  · {n}")
    if args.check:
        for p in result["problems"]:
            print(f"  - {p}")
        return 0 if result["ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

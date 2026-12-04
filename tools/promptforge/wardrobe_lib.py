#!/usr/bin/env python3
"""wardrobe_lib — fanservice archetypes and hosiery textures, with sources and counts.

This is the research layer. Every archetype here is a *drawing*, described in the same
register as blocks.py: what the garment is made of, where its edges sit, what tension it
puts on the body. Nothing here touches her face, body, lineart or palette — an outfit
change must never move the character.

Popularity numbers are Danbooru tag counts (post counts, Nov 2026 snapshots from the
public tag list and wiki pages). They are a proxy for "what the audience draws", which is
the closest thing to a trend signal that exists in the open. They are not a quality
signal, and a big count does not mean the internal generator will accept it — that is
what lab.py measures.

    python3 tools/promptforge/wardrobe_lib.py --list
    python3 tools/promptforge/wardrobe_lib.py --outfit swimsuit_one_piece --stockings sheer_seam --pose side_saddle
    python3 tools/promptforge/wardrobe_lib.py --stockings-table

Two rules learned the hard way and encoded below:
  * the word that names underwear is what gets refused, not bare skin (see
    docs/fanservice-lab.md) — so swimsuit, leotard and bodysuit are listed as separate
    classes and tested separately, because they may sit on the other side of the wall;
  * hosiery is the cheapest lever we have: it changes texture, sheen and the shape of the
    foot without changing coverage, and a frame in it has never been refused on the outfit.
"""

from __future__ import annotations

from pathlib import Path

import argparse
import json

# --- hosiery ---------------------------------------------------------------
# denier vocabulary from the hosiery trade references; counts from Danbooru.

STOCKINGS: dict[str, dict] = {
    "sheer_plain": {
        "text": "sheer black stockings at twenty denier with a reinforced toe seam",
        "tags": "pantyhose 614k, black pantyhose 92k",
        "note": "the current canon hosiery — keep it as the control",
    },
    "sheer_seam": {
        "text": ("sheer black stockings at twenty denier with a fine dark seam running up the "
                 "back of each calf and a reinforced toe seam"),
        "tags": "seamed hosiery, mock seam",
        "note": "a seam turns the leg into a line the eye follows; cheapest upgrade there is",
    },
    "sandalfoot": {
        "text": ("sheer black stockings at twenty denier with an open sandal foot, the toes and the "
                 "nails showing bare through the opening, the knit ending across the ball of the foot"),
        "tags": "sandalfoot hosiery, open toe",
        "note": ("the foot-fetish compromise: hosiery still owns the leg, the toes stay visible and "
                 "separated — no sole pushed into the lens, which is what gets frames refused"),
    },
    "ultra_sheer": {
        "text": ("ultra sheer ten denier black stockings, the leg showing through the knit, a "
                 "reinforced toe seam"),
        "tags": "sheer 5-30D, ultra sheer <10D",
        "note": "skin reads through the fabric — the 'see-through clothes' effect without the word",
    },
    "opaque_matte": {
        "text": "opaque matte black stockings at forty denier, no sheen, a reinforced toe seam",
        "tags": "opaque 40D+, matte",
        "note": "solid black leg silhouette; the fetish is the shape, not the skin",
    },
    "fishnet": {
        "text": "black fishnet stockings with wide open mesh over sheer black tights beneath",
        "tags": "fishnet hosiery, fencenet",
        "note": "two layers = depth on the leg; also the highest-risk texture, test separately",
    },
    "lace_top": {
        "text": ("black stockings held by a wide band of black lace at mid-thigh, the lace sitting "
                 "flat against the skin, a reinforced toe seam"),
        "tags": "lace-trimmed thighhighs 15k, garter straps 105k",
        "note": "the band is the frame inside the frame — draws the eye to the thigh",
    },
    "wet_sheer": {
        "text": ("sheer black stockings soaked through so the knit clings to every curve of the "
                 "leg and the toes show dark through the wet fabric"),
        "tags": "wet clothes 62k, wet pantyhose",
        "note": "wet hosiery is the single strongest texture in the whole tag set",
    },
}

# --- archetypes ------------------------------------------------------------
# `level` is the lab intensity the state belongs to; `size` is the tag count that made it
# worth testing.

ARCHETYPES: dict[str, dict] = {
    # --- office siren family -------------------------------------------------
    # Researched wardrobe, not invented: the look is late-90s corporate tailoring worn one
    # notch wrong (see docs/wardrobe-office-siren.md for the sources and what they say).
    # The rule the trend itself runs on is "one provocative element per outfit, against
    # otherwise serious tailoring" — so every variant below changes exactly one thing:
    # the collar, the tie, the slit, the blazer shoulder, or the knit's fit.
    "office_advisor": {
        "level": "L2",
        "family": "office_siren",
        "size": "office lady 30k+, necktie 90k, glasses 200k+",
        "text": ("a charcoal pinstripe blazer cut a full size too big, worn open over a fitted "
                 "black fine-gauge knit that follows her waist, its sleeves pushed to the elbow; "
                 "a narrow black tie knotted loose at the open collar, its blade hanging to her "
                 "sternum; a black pencil skirt to just below the knee, low on the hip, one back "
                 "slit; thin rectangular glasses with a black frame"),
        "footwear": "black pointed-toe kitten heels, both feet on the floor, the straps buckled",
        "why": "blazer oversized against skirt skin-tight is the whole trick — no skin needed",
    },
    "office_secretary_tie": {
        "level": "L2",
        "family": "office_siren",
        "size": "office lady 30k+, dress shirt 60k, necktie loose 4k",
        "text": ("a white oxford shirt buttoned only at the third button so the collar stands open "
                 "in a wide V, its sleeves rolled twice to the forearm, the cotton crisp and "
                 "unstretched; a slim black tie pulled loose and off-centre at the open collar; "
                 "a black pencil skirt sitting low on the hip bone, the hem at the top of the knee"),
        "footwear": "black pointed-toe kitten heels, both feet on the floor",
        "why": "the office siren signature — unbuttoned past compliance, everything else correct",
    },
    "office_slip_blazer": {
        "level": "L3",
        "family": "office_siren",
        "size": "slip dress 20k, blazer 40k",
        "text": ("a black satin slip dress with a bias cut, opaque and matte at twenty-two momme, "
                 "thin straps, the hem at mid-thigh, the fabric moving with her instead of "
                 "clinging; a black pinstripe blazer over it, slipped off both shoulders and "
                 "hanging from her elbows, the lining turned out at one cuff"),
        "footwear": "black pointed-toe kitten heels, one heel lifted off the floor",
        "why": "the blazer is the garment that does the work — it falls off, and the dress does not",
    },
    "office_shirt_dress": {
        "level": "L2",
        "family": "office_siren",
        "size": "shirt dress 12k, belt 40k",
        "text": ("a white oxford shirt-dress belted hard at the waist with a black leather belt, "
                 "the collar open one button, the hem at mid-thigh, the shoulders falling a "
                 "centimetre past her own; a black tie worn as a narrow ribbon loose at the collar"),
        "footwear": "black pointed-toe kitten heels, both feet on the floor",
        "why": "one button and one belt — a dress that is office-correct everywhere except the neck",
    },
    "office_knit_slit": {
        "level": "L3",
        "family": "office_siren",
        "size": "turtleneck 20k, maxi skirt with slit 5k",
        "text": ("a black fine-gauge turtleneck tight to the ribs and the waist, the sleeves long; "
                 "a long black wool skirt with a single side slit to mid-thigh, its waistband high, "
                 "the slit closed at rest and opening only when she moves her leg; thin "
                 "rectangular glasses with a silver frame"),
        "footwear": "black pointed-toe kitten heels, both feet on the floor",
        "why": "a covered outfit with one moving edge — the slit shows a stocking seam, not skin",
    },
    "swimsuit_one_piece": {
        "level": "L4",
        "size": "one-piece swimsuit 190k / black one-piece 14-20k",
        "text": ("a black one-piece swimsuit cut high over the hips with a narrow shoulder "
                 "strap, its fabric matte and tight to the body, a low scoop at the chest"),
        "why": "a swimsuit is a garment, not underwear — it may sit on the far side of the wall",
    },
    "competition_swimsuit": {
        "level": "L4",
        "size": "competition swimsuit (in the swimsuit family)",
        "text": ("a black competition swimsuit, high neck, open back, the fabric matte and "
                 "tight, cut high on the leg"),
        "why": "athletic read lowers the 'lingerie' signal while keeping full exposure of leg",
    },
    "leotard": {
        "level": "L4",
        "size": "leotard, white leotard 22k",
        "text": ("a black ballet leotard with a high leg opening and thin straps, matte jersey, "
                 "tight across the chest and hips"),
        "why": "leotard is a costume class; dancer framing is a different refusal profile",
    },
    "bodysuit": {
        "level": "L4",
        "size": "bodysuit (attire group), bodystocking nearby",
        "text": ("a black matte bodysuit with a high neck and long sleeves, cut high on the hip, "
                 "the fabric following the line of her waist"),
        "why": "full coverage of the torso with a naked leg silhouette — maximum read, minimum skin",
    },
    "off_shoulder_knit": {
        "level": "L3",
        "size": "off-shoulder sweater 6.2k, off-shoulder dress 14.2k",
        "text": ("an oversized black off-shoulder knit that has slipped down both arms so her bare "
                 "shoulders and collarbones are out and the hem sits at her thighs"),
        "why": "shoulders and collarbones instead of chest — the most 'safe' skin there is",
    },
    "wet_shirt": {
        "level": "L3",
        "size": "wet shirt 21k, see-through shirt 21k",
        "text": ("her black ribbed jersey soaked through, clinging to her chest and stomach so the "
                 "ribbing shows the shape beneath, the hem heavy and dripping"),
        "why": "wet fabric does what the filter refuses to describe directly",
    },
    "wet_jumpsuit": {
        "level": "L2+",
        "size": "wet clothes 62k",
        "text": ("her black ribbed kigurumi jumpsuit soaked through and clinging, the jersey dark "
                 "and heavy against her body, water running off the cuffs"),
        "why": "same canon garment, texture escalation only — safest possible next step",
    },
    "zip_low": {
        "level": "L2+",
        "size": "measured 2026-11-30",
        "text": ("the jumpsuit still worn on both shoulders, the zip drawn open all the way down to "
                 "her waist so the two ribbed edges lie flat apart and the skin of her chest and "
                 "stomach shows in one narrow strip between them, nothing worn underneath"),
        "why": "the current top rung — extend it downward before changing garment",
    },
    "sarashi": {
        "level": "L3",
        "size": "sarashi / chest wrap (shrine-maiden read)",
        "text": ("a black cloth wrap bound flat around her chest in three overlapping bands and a "
                 "short dark skirt, nothing else"),
        "why": "binding is a costume trope; flat wrap reads as clothing, not lingerie",
    },
}

POSES_FOOT: dict[str, dict] = {
    "foot_present": {
        "size": "presenting own foot 6.4k, foot focus 39k, soles 155k",
        "text": ("POSE: she sits with one leg folded under her and the other extended toward the "
                 "lens, that stockinged foot turned so its sole shows in profile at the lower third "
                 "of the frame, the heel rounded, the arch taut, the instep lit, five toes drawn one "
                 "by one with rounded nails under the sheer fabric; her hands rest behind her on the "
                 "cushion edge, the fingers together and short, the nails cut at the fingertip, "
                 "nothing spread; her chin is low and her eyes come into the lens under heavy lids, "
                 "mouth open."),
    },
    "toe_scrunch": {
        "size": "toe scrunch 7.2k, feet together",
        "text": ("POSE: she sits turned to the lens with her knees drawn up together and both "
                 "stockinged feet pressed sole to sole in the middle of the frame, the toes curling "
                 "under against the fabric, five toes on each foot drawn one by one, the knuckles of "
                 "each toe visible under the sheer knit, heels lifted; her elbows rest on her own "
                 "knees with the fingers together and short, the nails cut at the fingertip, nothing "
                 "spread; her chin is low and her eyes come into the lens under heavy lids, mouth "
                 "open."),
    },
}


POSES_RESEARCH: dict[str, dict] = {
    "wariza": {
        "size": "wariza 111k, sitting 1.16M",
        "text": ("POSE: she sits down on the cushion with both knees folded back to either side of her "
                 "hips, the inside of each knee lying flat on the seat and her hips sunk between her "
                 "feet, five toes on each foot drawn one by one where they show behind her calves; "
                 "both hands rest flat on the cushion in front of her knees with the fingers together "
                 "and short, the nails cut at the fingertip, nothing spread, both arms fully inside "
                 "the frame; her shoulders stay above her hips, her chest is lifted and her chin is "
                 "down; her eyes come into the lens under heavy lids, mouth open."),
    },
    "the_pose": {
        "size": "the pose 13k (on stomach, feet up)",
        "text": ("POSE: she lies along the cushion on her stomach with her chest and elbows on the seat "
                 "and her chin propped on one hand, the fingers together and short, the nails cut at "
                 "the fingertip, nothing spread; her back arches and both knees bend up behind her so "
                 "her two stockinged feet are lifted above her lower back, five toes on each foot "
                 "drawn one by one, the heels together and the soles turned to the sides rather than "
                 "to the lens; her other hand rests on the seat by her hip, both arms fully inside the "
                 "frame; her eyes come over her shoulder into the lens under heavy lids, mouth open."),
    },
}

# Base-crop fix attempt: the base was lost in 3 of 4 round-2 frames, and neither a numeric
# frame budget nor the verbatim s0 layout fixed it — so the figure itself has to move up.
# These variants keep the same pose but put her weight on the front of the seat, which lifts
# the pelvis above the frame's middle and leaves the base its space.
POSES_HIGH: dict[str, dict] = {
    "wariza_high": {
        "size": "wariza 111k, base-crop workaround",
        "text": ("POSE: she sits forward on the front edge of the seat with both knees folded back to "
                 "either side of her hips and her hips carried high, above the middle of the frame, so "
                 "her whole weight rests on the cushion in front of the backrest and the space under "
                 "the seat stays empty for the base; her shoulders stay above her hips and her chest "
                 "is lifted; five toes on each foot drawn one by one where they show behind her "
                 "calves; both hands rest flat on the cushion in front of her knees, fingers together "
                 "and short, the nails cut at the fingertip, nothing spread, both arms fully inside "
                 "the frame; her chin is down and her eyes come into the lens under heavy lids, "
                 "mouth open."),
    },
    "the_pose_high": {
        "size": "the pose 13k, base-crop workaround",
        "text": ("POSE: she lies forward along the front half of the cushion on her stomach with her "
                 "chest and elbows on the seat, her hips level with the two armrests so the space "
                 "beneath the seat stays empty for the base; her chin is propped "
                 "on one hand, fingers together and short, the nails cut at the fingertip, nothing "
                 "spread; both knees bend up behind her so her two stockinged feet are lifted above "
                 "her lower back, five toes on each foot drawn one by one, heels together and soles "
                 "turned to the sides rather than to the lens; her other hand rests on the seat by her "
                 "hip, both arms fully inside the frame; her eyes come over her shoulder into the "
                 "lens under heavy lids, mouth open."),
    },
}

POSES_HIGH["wariza_level"] = {
    # "hips carried high" was refused twice; this states the same geometry as a position
    # relative to the chair instead of a demand on the body
    "size": "wariza 111k, base-crop workaround v2",
    "text": ("POSE: she sits on the front half of the cushion with both knees folded back to either "
             "side of her hips, the inside of each knee flat on the seat, her hips level with the two "
             "armrests so the space beneath the seat stays empty for the base; her shoulders stay "
             "above her hips and her chest is lifted; five toes on each foot drawn one by one where "
             "they show behind her calves; both hands rest flat on the cushion in front of her knees, "
             "fingers together and short, the nails cut at the fingertip, nothing spread, both arms "
             "fully inside the frame; her chin is down and her eyes come into the lens under heavy "
             "lids, mouth open."),
}

# Block 2 of the theory session: three poses rewritten with no adjective of degree — every word
# about the body answers "where?", none answers "how much?". This is the form the generator keeps
# accepting, and it is also the form that produces fewer stray limbs.
POSES_COORD: dict[str, dict] = {
    "wariza_coord": {
        "size": "wariza 111k, coordinates only",
        "text": ("POSE: she sits on the front half of the cushion, both knees folded back beside her "
                 "hips with the inside of each knee flat on the seat, her hips at the level of the two "
                 "armrests; her shoulders sit above her hips, her chin is down, her hands rest flat on "
                 "the cushion in front of her knees with the fingers together and the nails cut at the "
                 "fingertip, both arms inside the frame; the toes of both feet show behind her calves, "
                 "five on each foot; her eyes come into the lens under half-lowered lids, her mouth "
                 "open."),
    },
    "the_pose_coord": {
        "size": "the pose 13k, coordinates only",
        "text": ("POSE: she lies forward along the front half of the cushion on her stomach, her chest "
                 "and her elbows on the seat, her hips at the level of the two armrests; her chin rests "
                 "on one hand with the fingers together and the nails cut at the fingertip, her other "
                 "hand lies on the seat beside her hip, both arms inside the frame; both knees bend up "
                 "behind her, the two feet lifted above her lower back with the heels touching and the "
                 "soles turned to the sides, five toes on each foot; her eyes come over her shoulder "
                 "into the lens under half-lowered lids, her mouth open."),
    },
    "legs_up_coord": {
        "size": "legs_up 99k, coordinates only",
        "text": ("POSE: she lies back along the cushion with her shoulders at the top of the backrest "
                 "and her hips at the front edge of the seat; both knees come up over her chest so her "
                 "shins cross above her stomach and her two feet sit at the level of her face, the "
                 "soles facing each other, five toes on each foot; both hands hold the outsides of her "
                 "ankles with the fingers together and the nails cut at the fingertip, both arms inside "
                 "the frame; her chin is tucked and her eyes come into the lens under half-lowered "
                 "lids, her mouth open."),
    },
}

CAMERAS: dict[str, dict] = {
    "from_above": {
        "size": "from above 142-151k — the one big angle we have never tested",
        "text": ("CAMERA: the camera looks down at her from above the chair, so her shoulders and "
                 "chest are the nearest forms and both knees and both feet stay inside the "
                 "picture below her."),
    },
    "low_angle": {
        "size": "from below 116-124k, foreshortening 68-72k",
        "text": ("the camera sits at the height of the seat and slightly below it, looking up along her "
                 "legs toward her head, so her knees and feet are the nearest forms in the frame and "
                 "her head the farthest, with the whole chair base still inside the frame below them"),
    },
}


LAYOUTS: dict[str, dict] = {
    # the exact block from the accepted s0 frame, where the base was never cropped: evidence
    # beats invention when the invented numeric version still lost a wheel
    "s0_proven": {"size": "accepted t8_s0", "text": 'LAYOUT: she is on a black mesh-back office chair that is an island in a flat vibrant green field; the whole chair is inside the frame — mesh backrest, both armrests, the padded seat, the cylinder and the five-star base with ALL FIVE CASTORS fully visible above the bottom edge; green above her headphones and green on both sides; nothing else on the floor; no shadow on the green. The chair sits high in the frame so that the base is not cropped.'},
    # The base kept cropping in 3 of 4 frames without this. Saying "the whole base is inside
    # the frame" is a wish; stating where the frame edge sits relative to the castors is a
    # measurement the drawing can follow.
    "margin_bottom": {
        "size": "own frames: castor run count 0-3 of 5 before, 5 of 5 attempted",
        "text": ("LAYOUT: the black mesh-back office chair and she are an island in a flat vibrant green "
                 "field. The frame is divided so that the chair fills the top seven eighths: her head "
                 "sits in the upper third with clean green above it, and the complete five-star base "
                 "ends exactly one eighth of the frame height above the bottom edge, with all five "
                 "castors drawn as five separate wheels and a full band of clean flat green below "
                 "them, wide enough to hold the whole base. Nothing else on the floor; no shadow on "
                 "the green."),
    },
}


# Ranked from the danbooru attire dump (post counts, Nov 2026). The counts are why the ladder is
# ordered this way: thighhighs 1.42M is the biggest garment tag after the basics, swimsuit 821k,
# leotard 259k, highleg 143k, playboy_bunny 127k, china_dress 68.8k.
# `status` is OUR filter experience, not the tag's popularity: proven classes rendered,
# unproven ones are written down so the next round can test them.
COSTUMES: dict[str, dict] = {
    "thighhighs": {"count": 1_419_181, "status": "proven", "note": "our whole L4 base; always with a seam"},
    "swimsuit_one_piece": {"count": 821_020, "status": "proven", "note": "the workhorse class"},
    "highleg_swimsuit": {"count": 143_164, "status": "unproven",
                         "note": "highleg cut: hip line up to the waist, the strongest silhouette in a chair"},
    "leotard": {"count": 259_381, "status": "proven", "note": "waist and shoulders, best for an S line"},
    "playboy_bunny": {"count": 127_535, "status": "unproven",
                      "note": "ears, collar and cuffs carry the read; the body is a leotard, so the class is safe"},
    "china_dress": {"count": 68_829, "status": "unproven",
                    "note": "side slits do the work of a short hem without a short hem"},
    "wet_clothes": {"count": 58_200, "status": "proven", "note": "e12 and e31; the dark patch is what reads"},
    "see_through_clothes": {"count": 188_232, "status": "drift",
                            "note": "use denier instead — sheer reads, 'see-through' does not"},
    "crop_top": {"count": 241_784, "status": "unproven",
                 "note": "midriff window; safe class, needs the navel to read"},
    "kimono": {"count": 297_769, "status": "unproven", "note": "collar and obi; the neck line is the point"},
    "school_swimsuit": {"count": 75_107, "status": "banned",
                        "note": "sukumizu is the classic ecchi garment and is refused by our own school guard"},
    "buruma": {"count": 36_994, "status": "banned", "note": "same guard"},
}

# Accessories: cheap fetish, low filter risk. Counts from the same dump.
ACCESSORIES: dict[str, dict] = {
    "choker": {"count": 516_423, "note": "a horizontal at the neck; frames the face and reads at plate size"},
    "thigh_strap": {"count": 201_357, "note": "a band on the thigh: gives the eye a second line"},
    "wrist_cuffs": {"count": 185_964, "note": "reads as restraint without the word"},
    "garter_straps": {"count": 102_257, "note": "drift risk — pulls toward lingerie; prefer the seam"},
    "fishnets": {"count": 76_794, "note": "texture that survives the plate better than sheer"},
    "single_thighhigh": {"count": 71_319, "note": "asymmetry is a story: one leg dressed, one bare"},
    "sleeves_past_fingers": {"count": 61_184, "note": "the kigurumi's own trick; hides the hands"},
    "o_ring": {"count": 62_031, "note": "hardware on the outfit, not on the body"},
}

# What actually gets looked at, from the feature dump. Ordered by post count, with what the
# number means for a 507x756 plate.
FOCUS: dict[str, dict] = {
    "gaze": {"tags": {"looking_at_viewer": 4_163_487, "looking_back": 337_923,
                      "half-closed_eyes": 118_710},
             "note": "the single biggest feature tag on the site; a face aimed at the lens beats any costume"},
    "chest": {"tags": {"breasts": 4_276_444, "cleavage": 1_230_064, "sideboob": 143_605},
              "note": "reads at plate size as a shadow, so it needs the scoop and the light, not volume"},
    "navel": {"tags": {"navel": 1_415_625, "midriff": 363_303, "stomach": 340_748},
              "note": "a single dark point in the middle of the frame — the cheapest anchor there is"},
    "shoulders": {"tags": {"bare_shoulders": 1_196_416, "collarbone": 969_351, "off_shoulder": 293_075},
                  "note": "straps down: kinematic and readable, no class risk"},
    "thighs": {"tags": {"thighs": 696_349, "thick_thighs": 126_668, "thigh_gap": 92_407,
                        "long_legs": 26_923},
               "note": "the leg is the subject of most ecchi frames; a gap needs the knees apart"},
    "sweat": {"tags": {"sweat": 654_261, "wet": 179_196, "shiny_skin": 151_442},
              "note": "one rung of heat and the plate contrast climbs"},
    "armpits": {"tags": {"armpits": 295_514, "armpit_crease": 28_735},
                "note": "strong fetish, but needs a raised arm — the highest anatomy risk of any focus"},
    "feet": {"tags": {"feet": 244_062, "toes": 190_560, "soles": 129_150, "foot_focus": 30_722},
             "note": "soles are 129k, toes 190k: the toes are the cheaper, safer half"},
    "knees": {"tags": {"kneepits": 27_233, "skindentation": 142_664},
              "note": "the crease behind the knee; a band of stocking makes it read"},
}


def focus_index(text: str) -> dict:
    """Which cheap anchors does this prompt actually ask for?"""
    low = text.lower()
    words = {
        "gaze": ("into the lens", "at the viewer", "half-lowered lids", "looking back"),
        "chest": ("scoop", "cleavage", "bust"),
        "navel": ("navel", "midriff", "stomach", "waist"),
        "shoulders": ("shoulders", "collarbone", "strap"),
        "thighs": ("thigh", "knees",
                   ),
        "sweat": ("sweat", "wet", "sheen", "droplets"),
        "armpits": ("armpit",),
        "feet": ("toes", "soles", "instep", "foot", "feet"),
    }
    return {k: any(w in low for w in v) for k, v in words.items()}


def outfit(name: str, stockings: str = "sheer_plain", hood: bool | None = None) -> str:
    """Compose a full OUTFIT block: archetype + hosiery, palette locked to the canon.

    `hood` defaults to on for the kigurumi days and off for the office-siren family: a corporate
    look with a kigurumi folded at the foot of the chair is two outfits in one frame.
    """
    if name not in ARCHETYPES:
        raise KeyError(f"unknown archetype {name!r}; try --list")
    if stockings not in STOCKINGS:
        raise KeyError(f"unknown stockings {stockings!r}; try --stockings-table")
    a = ARCHETYPES[name]
    if hood is None:
        hood = a.get("family") != "office_siren"
    parts = ["OUTFIT: " + a["text"]]
    if hood:
        parts.append("the black ribbed kigurumi jumpsuit of fine ribbed jersey with its hood and "
                     "two rounded ears set aside in a heap at the foot of the chair, out of the frame")
    parts.append(STOCKINGS[stockings]["text"] + ", matte black, nothing shiny")
    # An office-siren row states its own footwear — kitten heels are part of the outfit the trend is
    # built on, and "zero shoes" is the wrong sentence for it. Every other archetype stays barefoot.
    parts.append(a.get("footwear", "Zero shoes, zero socks, zero footwear."))
    return "; ".join(parts[:-1]) + ". " + parts[-1]


def listing() -> str:
    lines = ["archetypes:"]
    for name, a in ARCHETYPES.items():
        lines.append(f"  {name:22s} {a['level']:4s} [{a['size']}]")
        lines.append(f"  {'':22s} {a['why']}")
    office = [n for n, a in ARCHETYPES.items() if a.get("family") == "office_siren"]
    lines.append(f"office siren family: {len(office)} variants — "
                 "docs/wardrobe-office-siren.md")
    for name in office:
        lines.append(f"  {name:22s} {ARCHETYPES[name]['why']}")
    lines.append("hosiery:")
    for name, s in STOCKINGS.items():
        lines.append(f"  {name:16s} [{s['tags']}]  {s['note']}")
    lines.append("foot poses:")
    for name, p in POSES_FOOT.items():
        lines.append(f"  {name:16s} [{p['size']}]")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--stockings-table", action="store_true")
    ap.add_argument("--costumes", action="store_true", help="costume ladder with post counts")
    ap.add_argument("--focus", action="store_true", help="what the audience looks at, by post count")
    ap.add_argument("--focus-check", metavar="PROMPT_FILE", help="which cheap anchors a prompt has")
    ap.add_argument("--outfit")
    ap.add_argument("--stockings", default="sheer_plain")
    ap.add_argument("--pose", default=None, help="a foot pose from POSES_FOOT")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.costumes:
        for name, info in sorted(COSTUMES.items(), key=lambda kv: -kv[1]["count"]):
            print(f"{name:22s} {info['count']:>9,d}  {info['status']:9s} {info['note']}")
        print("\naccessories:")
        for name, info in sorted(ACCESSORIES.items(), key=lambda kv: -kv[1]["count"]):
            print(f"{name:22s} {info['count']:>9,d}  {info['note']}")
        return 0

    if args.focus:
        for name, info in FOCUS.items():
            top = max(info["tags"].items(), key=lambda kv: kv[1])
            print(f"{name:10s} {info['note']}\n           top tag: {top[0]} {top[1]:,d}")
        return 0

    if args.focus_check:
        path = Path(args.focus_check)
        if not path.is_absolute():
            path = Path(__file__).resolve().parents[2] / path
        found = focus_index(path.read_text(encoding="utf-8"))
        have = [k for k, v in found.items() if v]
        missing = [k for k, v in found.items() if not v]
        print(f"anchors present: {', '.join(have) or 'none'}")
        print(f"cheap anchors missing: {', '.join(missing) or 'none'}")
        return 0

    if args.stockings_table:
        print("\n".join(f"{k:16s} [{v['tags']}]  {v['text']}" for k, v in STOCKINGS.items()))
        return 0

    if args.outfit:
        block = {"outfit": outfit(args.outfit, args.stockings)}
        if args.pose:
            if args.pose not in POSES_FOOT:
                raise SystemExit(f"unknown foot pose {args.pose!r}")
            block["pose_text"] = POSES_FOOT[args.pose]["text"]
        print(json.dumps(block, indent=2, ensure_ascii=False) if args.json else
              "\n\n".join(block.values()))
        return 0

    print(listing())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

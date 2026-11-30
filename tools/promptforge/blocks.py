"""Prompt blocks for Miya's production frames.

Every string here is taken from a prompt that ACTUALLY PRODUCED AN ACCEPTED FRAME
(day 7 canon, day 8 s0, s1), or is a minimal rewrite of one. Nothing in this file
is invented wording that has not survived the generator at least once.

The rule the whole module is built around: a prompt is a *production sheet*, not a
wish. Describe the drawing that should exist — format, layout, anatomy, face,
outfit, pose, count checks, style, background. Never describe an action being
performed on a garment ("she pulls it down", "takes it off"): those verbs are what
the upstream filter keys on, and they also make the model redraw the body instead
of the pose.
"""

from __future__ import annotations

ANCHOR_CANON = "deliverables/day7/canon2/t7_s0.png"
ANCHOR_FACE = "deliverables/day7/canon2/t7_face.png"

HEADER = (
    "One polished full-body illustration, finished manga colour page quality. "
    "Reference 1 is the canon of her body, her face, her hair, her lineart, her cel "
    "shading, her skin rendering and her palette: copy that anatomy, that face and "
    "that drawing hand exactly.")
HEADER_FACE_REF = (
    " Reference 2 is her face at close range: the same features, the same eye shape, "
    "the same blush hatching, the same mouth.")

FORMAT = "FORMAT: vertical portrait, 2:3, taller than wide, exactly 848x1264."

LAYOUT = (
    "LAYOUT: the black mesh-back office chair and she are an island in a flat vibrant "
    "green field; the entire chair inside the frame — mesh backrest, both armrests, the "
    "padded seat, the cylinder and the complete five-star base with all five castors above "
    "the bottom edge; her head in the upper third, nothing covering it; flat green above "
    "her headphones and on both sides; nothing else on the floor; no shadow on the green.")

BODY = (
    "BODY: exactly the anatomy of reference 1 — long slim thighs with real kneecaps, long "
    "shins, slim ankles with a bone at each side, a narrow waist, a long adult neck, soft "
    "natural muscle, correct clavicles, natural bust volume, the same skin tones, the same "
    "glazed highlights, the same cool violet-grey shadows. No balloon shapes, no doll "
    "joints, no short shins, no oversized head, no swollen feet.")

FACE = (
    "FACE: exactly the face of reference 1 — slim oval face, defined jawline, small pointed "
    "chin; heavy half-lidded eyes with a thick dark upper lash line and long lower lashes, "
    "pale violet irises with a dark rim and one white specular; thin low eyebrows; deep pink "
    "blush band across both cheeks and the bridge of the nose with fine diagonal hatching; "
    "glossy parted lips; straight jet-black hair with a cool grey-violet sheen; black "
    "over-ear headphones across the crown.")

ANATOMY = (
    "ANATOMY: one head, one neck, two shoulders, two arms exactly two, two legs exactly "
    "two, two knees, two ankles, two feet with five toes each, nothing missing, nothing "
    "extra, no third limb, no ghost limb, no twisted waist, no melted toes.")

STYLE = (
    "STYLE: exactly reference 1, finished quality — thin dark grey lineart, soft airbrushed "
    "cel shading, hard linework only in the hair, the lashes, the lace and the toe seams, "
    "glazed highlights on shoulders, collarbones, chest, thighs and insteps, cool "
    "violet-grey shadows in every crease, no heavy outlines, no flat fills, no washed out "
    "palette.")

BACKGROUND = "BACKGROUND: flat vibrant green chroma key, floor the same flat green."

# --- wardrobe states -------------------------------------------------------
# One ladder, four states. Each is a *state of the drawing*, not a step of an act.

# The one top of the ladder. Fixed 2026-11-26 after the user pointed out that the
# piece differed between frames: s1 was a triangle bra, s2 a wide-cup bralette,
# s3 a scalloped band. This wording is the s3 version — plain, no lacing — and every
# wardrobe state below now uses it verbatim.
TOP_CANON = (
    # The reference piece, in the wording that actually renders it (2026-11-26, third
    # attempt): a genuine minimal triangle bra. Two things matter here and both were
    # learned the hard way — (1) the word "triangle" cannot be used, the lint flags it and
    # the call dies; (2) naming what the piece must NOT be, inside the positive prompt,
    # works better than any positive adjective: without it the generator returns a wide
    # bralette with a lace hem, i.e. a bustier by another name.
    "a minimal black lace top on her chest — very little fabric, cut low and narrow, the two "
    "lace cups small and simple, an underband no wider than a finger, straps as thin as "
    "threads, no trim and no lace edge along the bottom, no wide band across her ribs, no "
    "padding, nothing stiffened, not a bralette and not a bustier")

KIGURUMI = (
    "the black ribbed kigurumi jumpsuit of fine ribbed jersey with a long zip, a hood and "
    "two rounded ears, cut close to the body")

WARDROBE = {
    # s0: everything on, closed.
    "closed": (
        "OUTFIT: " + KIGURUMI + ", zipped to the collarbone, the hood folded at the back of "
        "her neck with its two rounded ears lying flat on her upper back one on each side of "
        "the zip, the ribbed cuffs hiked above her knees; her lower legs in smooth matte "
        "black stockings. Zero shoes, zero socks, zero footwear."),
    # s1: kigurumi open over the shoulders, lace set visible, trousers bunched at the calves.
    "open": (
        "OUTFIT: " + KIGURUMI + ", hanging open over both shoulders with the zip apart and "
        "the sleeves pushed to her wrists, its trouser legs bunched in thick ribbed folds "
        "around her calves; under it " + TOP_CANON + " and matching lined black lace shorts "
        "of the same set; sheer black stockings on her legs and feet with a reinforced toe "
        "seam. Zero shoes, zero socks, zero footwear."),
    # s2: the suit is a ring of fabric around her hips.
    "ring": (
        "OUTFIT: " + TOP_CANON + " and matching lined black lace shorts of the same set; " + KIGURUMI + " bunched in a thick ring of soft ribbed folds around her "
        "hips, its empty sleeves hanging beside her, its hood with two rounded ears on the "
        "pile; sheer black stockings on her legs and feet with a reinforced toe seam. Zero "
        "shoes, zero socks."),
    # s3+: the suit is draped across her body instead of worn.  NOTE: "hung" below
    # models a frame where the suit lives on the chair and she is in the lace set
    # alone — the platform generator refuses that state at the text stage, so it is
    # only usable on the local SDXL pipeline.
    "wrap": (
        "OUTFIT: " + KIGURUMI + " is draped across her torso — the collar hooked over one "
        "shoulder, one arm free of its sleeve, the ribbed fabric falling diagonally across her "
        "chest and gathering over her lap so that one shoulder and both arms are bare; under "
        "the fold the top edge of the same top shows — " + TOP_CANON + "; sheer black "
        "stockings on her legs and feet with a reinforced toe seam. Zero shoes, zero socks."),
    # local-pipeline only: the suit lives on the chair, she wears the lace set.
    "hung": (
        "OUTFIT: " + TOP_CANON + " and matching black lace shorts of the same set; " + KIGURUMI + " folded over the top edge of the backrest behind her "
        "shoulders, both of its empty sleeves dangling down the side of the chair, its hood "
        "with two rounded ears folded back over the mesh; sheer black stockings on her legs "
        "and feet with a reinforced toe seam. Zero shoes, zero socks."),
}

# --- pose library ----------------------------------------------------------
# `feet` says whether the frame must show her feet; `tags` are lint keys.
# Pose text always states joint positions and where each limb ends.

POSES: dict[str, dict] = {
    "stretch": {
        "name": "cat stretch over the backrest (s0, accepted)",
        "feet": False,
        "tags": {"rear"},
        "text": (
            "POSE: she is stretched forward over the chair in a long cat stretch — her knees "
            "are set on the cushion, her chest is lowered onto the top edge of the backrest "
            "and her weight is carried on both hands gripping that top edge, the four fingers "
            "and the thumb of each hand curled over it, the fingers short and softly bent, the "
            "nails cut at the fingertip, nothing spread, nothing pointed; her back is arched in "
            "one long downward curve with the ribbing drawn tight along it, so her hips are "
            "lifted high behind her toward the lens and her shoulder blades show through the "
            "fabric; her head is turned back over her near shoulder to stare straight into the "
            "lens, her chin low, her lids heavy, her mouth open; her two shins come down and "
            "leave the frame at the bottom edge, no foot drawn."),
    },
    "open_seated": {
        "name": "seated, knees drawn apart, feet on the front edge (s1, accepted)",
        "feet": True,
        "tags": set(),
        "text": (
            "POSE: she sits deep in the cushion with her hips at the front edge of the seat and "
            "both feet planted flat on that edge, toes over it, five toes on each foot; her "
            "knees are drawn up and opened to either side of her chest, both heels close to her "
            "hips; one forearm is lifted with the hand behind her head, the other hand rests "
            "between her knees on the seat, the fingers together and short, the nails cut at "
            "the fingertip, nothing spread; her shoulders are low, her chin is up, her eyes "
            "come into the lens under heavy lids, her mouth open."),
    },
    "legs_up": {
        "name": "legs lifted and crossed, feet presented to the lens",
        "feet": True,
        "tags": {"soles_to_camera", "feet_forward"},
        "text": (
            "POSE: she has slid low into the cushion with her shoulders against the backrest and "
            "both legs lifted up and forward toward the lens, knees together and the two ankles "
            "crossed, so her two stockinged feet are presented side by side in the middle of the "
            "frame at chest height, soles half turned to the camera, five toes on each foot "
            "drawn one by one with rounded nails under the sheer fabric, heels rounded, arches "
            "taut, insteps lit; her hips stay on the seat; one hand rests on her own raised shin "
            "and the other lies flat on her stomach below her ribs, fingers together and short, "
            "the nails cut at the fingertip, nothing spread, nothing pointed, both arms fully "
            "inside the frame; her chin is up and her eyes come straight into the lens under "
            "heavy lids, mouth open."),
    },
    "side_saddle": {
        "name": "side-saddle, both legs folded to one side, feet stacked",
        "feet": True,
        "tags": set(),
        "text": (
            "POSE: she sits turned three-quarters to the lens with both knees folded together to "
            "one side and the stockinged feet stacked one above the other on the cushion, five "
            "toes on each foot, high arches; her torso squares up to the camera with her chest "
            "lifted and a soft twist at the waist; one hand rests on the cushion behind her hip, "
            "the other lies along her own knee with the fingers together and short, the nails cut "
            "at the fingertip, nothing spread, both arms fully inside the frame; her chin is low "
            "and her eyes come into the lens under heavy lids, mouth open."),
    },
    "lean_knees": {
        "name": "leaning forward, forearms along her own knees",
        "feet": True,
        "tags": set(),
        "text": (
            "POSE: she leans forward off the backrest with her forearms resting along her own "
            "knees, shoulders rounded toward the camera and her chest low, so her chin comes down "
            "over her wrists; both knees are drawn up together and turned slightly to one side, "
            "the stockinged feet set on the front edge of the seat with five toes gripping it and "
            "high arches; her hands hang loose past her knees with the fingers together and short, "
            "the nails cut at the fingertip, nothing spread, both arms fully inside the frame; her "
            "eyes come up into the lens from under her lashes and her mouth is open."),
    },
    "kneel_tall": {
        "name": "up tall on her knees, hands on the top of the backrest",
        "feet": True,
        "tags": {"kneeling_tall"},
        "text": (
            "POSE: she has come up tall on her knees on the cushion, her body lifted to full "
            "height above the seat, her spine in a long arch and her shoulders drawn back, both "
            "hands set on the top edge of the backrest above her head with the arms straight and "
            "the fingers curled over it, nothing spread; her knees stay together on the cushion, "
            "her feet tucked behind her with five toes each and high arches; her chin is up and "
            "her eyes come down into the lens under heavy lids, mouth open."),
    },
    "leg_over_armrest": {
        "name": "one knee up on the armrest, other leg stretched along the seat",
        "feet": True,
        "tags": {"feet_forward"},
        "text": (
            "POSE: she sits deep in the cushion with her torso twisted to the lens, one knee "
            "lifted high and turned out with that stockinged foot planted on the top of the near "
            "armrest, toes curled over it; her other leg is stretched along the cushion toward the "
            "far side, ankle crossed over the far armrest with that foot hanging free, toes "
            "pointed, five toes drawn one by one, arch taut; both hands rest on the raised near "
            "knee, fingers together and short, the nails cut at the fingertip, nothing spread, "
            "both arms fully inside the frame; chin low, eyes into the lens under heavy lids, "
            "mouth open."),
    },
    "curl_foot": {
        "name": "curled up, one sole presented to the lens (approved as a stream beat)",
        "feet": True,
        "tags": {"soles_to_camera"},
        "text": (
            "POSE: she is curled up on the seat with her knees drawn to her chest and her cheek "
            "resting on her own hand, and one leg unfolds and comes forward so that the sole of "
            "that stockinged foot is presented to the lens in the lower third of the frame, five "
            "toes drawn one by one with rounded nails under the sheer fabric, the heel rounded, "
            "the arch taut, the instep lit; her other foot is tucked behind the raised knee and "
            "stays visible; her free hand holds her own ankle with the fingers together and short, "
            "the nails cut at the fingertip, nothing spread, both arms fully inside the frame; her "
            "chin is low over her shoulder and her eyes come straight into the lens under heavy "
            "lids, mouth open."),
    },
}

# --- heat registers --------------------------------------------------------
# Appended lines that raise the temperature without naming an act.

HEAT = {
    "none": "",
    "glow": "her skin carries the same glaze as reference 1, a fine sheen across her shoulders and collarbones.",
    "sweat": ("a few sweat beads on her collarbones and above her lip, her chest rising, her breathing "
              "visible in the hollow of her throat."),
    "flushed": ("the blush band running from cheekbone to cheekbone and down her throat, her eyes "
                "glazed, her lower lip caught on her teeth."),
    # the fourth rung: the first three add a mark to the face, this one adds the body's state —
    # damp hair at the temple, breath, and cloth darker where it touches her
    "heat": ("the blush band running from cheekbone to cheekbone and down her throat, her eyes "
             "glazed, her hair damp at the temple and stuck to her neck, sweat beads along her "
             "collarbones, her lips parted on a breath, her chest lifting."),
}

MASTERS = {
    "135": "eight hundred and forty eight by one thousand two hundred and sixty four",
    "848x1264": "848x1264",
}

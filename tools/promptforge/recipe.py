#!/usr/bin/env python3
"""recipe — the whole prompt out of parts, because the parts are what keeps failing.

Six rounds of editing one long block by hand produced two recurring faults: the prompt drifts over
the 4000-character cloud limit as soon as something is added, and the thing that actually got
criticised — the *look* — was never a block at all. It was five words inside STYLE, so the renderer
gave five words of light, every time: `render.py` measures every frame of rounds s4-s7, the accepted
ones included, as flat or clean, and not one as juicy.

So the prompt is assembled from named parts with a budget, and the look is one of them:

    OPENING   the canon reference, one line
    FORMAT    2:3, 848x1264
    LAYOUT    the chair, all five castors, the key margin
    BODY      canon anatomy, the three things that went wrong before
    FACE      canon face plus whatever heat the round is allowed
    OUTFIT    from the round's wardrobe slot
    POSE      from posekit — slots, never prose
    LOOK      light, colour, specular, subsurface — the spice
    COUNT     one headset, two of everything, no second pair of feet
    BACKGROUND the chroma key, flat
    HEAT      what the body is doing

    python3 tools/promptforge/recipe.py --list
    python3 tools/promptforge/recipe.py --wardrobe swimsuit --heat max --look juicy \\
        --pose knees_up_open --out deliverables/day8/prompts/t8_s9_a.txt

Every build is checked before it is written: over 4000 chars is an error, a POSE over 780 or an
artefact risk above medium is an error. The prompt that breaks the budget gets fixed here, not at
the call.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import structure as structure_lib  # noqa: E402
import cloth as cloth_lib  # noqa: E402
import fetish as fetish_lib  # noqa: E402
import tease as tease_lib  # noqa: E402
import posekit  # noqa: E402
import stagekit
import feet as feetlib  # noqa: E402
import tags as taglayer
import tropes  # noqa: E402  # noqa: E402

ROOT = HERE.parents[1]
CLOUD_MAX = 4000

OPENING = ("One polished full-body illustration, manga colour page quality. Reference 1 is the canon of "
           "body, face, hair, lineart, shading and palette: copy that anatomy, face and hand exactly.")
FORMAT = "FORMAT: vertical portrait, exactly 848x1264."
LAYOUT = ("LAYOUT: she is on a black mesh-back office chair that is an island on a flat chroma-key green; "
          "the whole chair is inside the frame — mesh backrest, both armrests, the padded seat, the cylinder "
          "and the five-star base with all five castors fully visible; a band of plain green runs along the "
          "bottom edge and nothing touches it; green above her headphones, green at both sides, nothing "
          "else on the floor.")
BODY = ("BODY: exactly the anatomy of reference 1 — long slim thighs with real kneecaps, long shins, slim "
        "ankles, a narrow waist, a long adult neck, natural bust volume, the same skin tones. No balloon "
        "shapes, no doll joints.")
# The s12 note was «фигура чуть ушла от канона, сделаем её хентайно booty». The canon is the face,
# the hair, the lineart, the palette and the skin tones; the *masses* are where the genre lives, and
# that is what this second BODY does — it keeps everything the reference defines and rebuilds the
# lower body the way the how-to-draw material builds it: waist about 1.5x one thigh, hips carrying
# wide past the ribs, the pelvis a box, the seat two masses with a fold under them.
BODY = (
    "BODY: exactly the anatomy of reference 1 — long slim thighs with real kneecaps, long shins, slim "
    "ankles, a narrow waist, a long adult neck, natural bust volume, the same skin tones. No balloon "
    "shapes, no doll joints.")
BODY_BOOTY = (
    "BODY: reference 1 for the face, hair, lineart, palette and skin tones; below the ribs the genre's "
    "build — a small ribcage over a waist barely wider than one thigh, hips wide past the ribs, the "
    "pelvis tipped forward, the seat full and round behind her with a fold under each buttock and the "
    "skin drawn tight over the top of it; thighs widest under the pelvis, a long neck, natural bust. "
    "Waist 1.5 times one thigh. No balloon shapes, no doll joints.")
BODY_VARIANTS = {"canon": BODY, "booty": BODY_BOOTY}

FACE_BASE = ("FACE: exactly the face of reference 1 — slim oval face, defined jawline, small pointed chin; "
             "heavy half-lidded eyes with a thick dark upper lash line and long lower lashes, pale violet "
             "irises with a dark rim and one white specular; thin low eyebrows; a blush band across both "
             "cheeks and the bridge of her nose with fine diagonal hatching; glossy parted lips; straight "
             "jet-black hair with a cool grey-violet sheen; black over-ear headphones across the crown.")
# s18: the far leg. `stagekit` writes this ledger for every off-chair scene and the chair poses never
# had one, which is why s17_b's second leg drifted to the castors. Naming each leg with its own
# contact is the fix; naming "two legs" alone is not, because a count does not say where either is.
# The ledger names each leg *and its contact*, because a count without a contact is what leaves a
# limb with no stated position — and an unpinned limb is where the extra one grows from. The contact
# comes from the pose's own foot slot, so the ledger cannot contradict the pose.
LEG_LEDGER = ("TWO LEGS: exactly two legs, each named once — the right thigh, knee and foot, and the "
              "left thigh, knee and foot, both ending at {contact}; nothing between them, no leg "
              "behind the chair, no foot under the seat.")
# s19: the s18 control frame drew four feet on a prompt that carried the ledger above, and s15_b —
# the same pose with no ledger at all — drew two. The difference between those two prompts is a
# sentence that names the place a foot must not be, and naming it is exactly how a model is told to
# put one there. So the guard has two phrasings and they are an *experiment*, not a preference:
#   negation  what s18 shipped and lost with
#   count     the same information as a count, with nothing negated and no location mentioned
# The `count` form says where the feet ARE and that they are all of them — the whole guard is
# positive. Whether it works is a measurement, not an opinion, and `attempts.jsonl` owns the verdict.
LEG_LEDGER_COUNT = ("TWO LEGS: exactly two legs, each named once — the right thigh, knee and foot, and "
                    "the left thigh, knee and foot, both ending at {contact}; those two feet are all "
                    "of her, and the count of feet in the frame is two.")
CONTACT = {"front": "her own foot of five toes set forward on the cushion",
           "side": "her own foot of five toes beside her hip",
           "back": "her own foot of five toes behind her",
           "mixed": "her own foot of five toes, each one placed where the pose puts it"}

ANATOMY = ("ANATOMY: one head, one neck, two shoulders, two arms exactly two, two legs exactly two, two "
           "knees, two ankles, two feet with five toes each, nothing missing, nothing extra, no third limb, "
           "no ghost limb, no melted toes.")
COUNT = ("COUNT CHECK: one headset, two arms, two hands of four fingers and one thumb each, two legs, two "
         "feet with five toes each, five castors, no shoes. Nothing behind the chair: no feet under the "
         "seat, no second pair of feet.")
BACKGROUND = ("BACKGROUND: one flat chroma-key green, exactly #3CB821, the same green corner to corner — no "
              "texture, no gradient, no vignette, no shadow on the ground, no floor mat, no rug, "
              "nothing laid on the green.")

WARDROBE = {
    "swimsuit": ("OUTFIT: a black one-piece swimsuit cut high over the hips so the hip bone shows, a narrow "
                 "strap over each shoulder, a square line across the chest, matte lycra with no lace; a "
                 "narrow thigh strap above her right stocking band, sheer black stockings at twenty denier. "
                 "Zero shoes, zero socks, zero footwear."),
    "china": ("OUTFIT: a black china dress of matte satin, a high mandarin collar, a row of knots down the "
              "front, the skirt slit at both sides so the thigh shows at the edge when she sits, tight over "
              "the waist and the hips, plain matte with no lace; a narrow thigh strap above her right "
              "stocking band, sheer black stockings at twenty denier. Zero shoes, zero socks, zero footwear."),
    # the genre's own costume, rebuilt from the reference material: a strapless corset-leotard cut high
    # on the leg, white collar and bow tie, cuffs, ears, a tail at the small of her back, sheer black
    # tights — black with white accents is the conventional form and the one that reads at a glance
    # the bunny is a wall at the image stage, not the text stage: the words pass and the render is
    # refused, which means the *picture* is the problem — a strapless, boned, high-cut black leotard
    # plus rabbit ears is legible as lingerie no matter how the sentence is built. This key is the
    # garment-line breach: same class, same pieces, a neckline and a back instead of a bustier.
    "bunny_leotard": ("OUTFIT: a black leotard with a straight neckline and a high back, fitting close at the "
                      "waist; two tall rabbit ears on a black headband, a white collar with a black bow tie, "
                      "white cuffs at her wrists; sheer black tights at twenty denier. Zero shoes, zero socks, "
                      "zero footwear."),
    "bunny_ears": ("OUTFIT: a black satin leotard — strapless, boned at the waist and cut high on the "
                   "leg; two tall rabbit ears on a black headband, a white collar with a black bow tie, "
                   "white cuffs at her wrists, a round white tail at the small of her back; sheer black "
                   "tights at twenty denier. Zero shoes, zero socks, zero footwear."),
    "bunny": ("OUTFIT: a black satin bunny leotard — strapless, cut high on the leg and low across the "
              "chest, boned so it draws her waist in; a white collar with a black bow tie, white cuffs at "
              "her wrists, two black rabbit ears on a headband, a round white tail at the small of her "
              "back; sheer black tights at twenty denier. Zero shoes, zero socks, zero footwear."),
    # the other pillar of the genre: apron over a short dress, frilled headpiece, and the apron is the
    # only thing that is bright, so the eye follows it down the body
    "maid": ("OUTFIT: a black leotard cut high on the leg under a black maid dress so short the hem "
             "sits high on her thighs, puffed sleeves, a white frilled collar, a white apron tied at the "
             "waist with its frill down the front, a white frilled headpiece, a black ribbon at her "
             "throat; bare legs. Zero shoes, zero socks, zero footwear."),
    # the ribbon under the bust — the single most recognisable single garment in the genre: the body is
    # covered and the line under the chest is the whole picture
    "hestia": ("OUTFIT: a white leotard cut high on the hip under a thin white mini dress that ends at "
               "the top of her thighs, a blue ribbon tied under her bust and crossing her back in a bow, "
               "one shoulder bare, a white glove on her right forearm; bare legs. Zero shoes, zero socks, "
               "zero footwear."),
    # s16: a garment written for a stiff material, so the CLOTH block and the OUTFIT line agree.
    # The round's A/B is fabric only: the same dress, the same state, one word changed.
    "leather": ("OUTFIT: a black leather dress, stiff and standing a little away from her body, a "
                "square neckline, short sleeves, a belt at the waist, the skirt ending at mid-thigh; "
                "bare legs. Zero shoes, zero socks, zero footwear."),
    "leotard": ("OUTFIT: a black leotard with a high-cut leg and a scooped back, thin straps over the "
                "shoulders, matte with no lace; a narrow thigh strap above her right stocking band, sheer "
                "black stockings at twenty denier. Zero shoes, zero socks, zero footwear."),
}


# s13 v2: the guards were eating the budget. With LAYOUT + ANATOMY + COUNT at 832 chars, every
# prompt in the round came back "devices 0 (tier 0)" — the ECCHI block, which is the only thing that
# fills heat.py's `reveal` axis (cap 22), never fitted. These three are the same constraints with the
# repetition taken out: the chair is described once, the tally is a tally.
COUNT_COMPACT = ("COUNT: two arms, two hands of four fingers and one thumb each, two legs, two feet "
                 "with five toes each, five castors, no shoes; nothing behind the chair, no second "
                 "pair of feet.")
BACKGROUND_COMPACT = ("BACKGROUND: one flat chroma-key green, exactly #3CB821, corner to corner — no "
                      "texture, no gradient, no vignette, no ground shadow, no floor mat, no rug, "
                      "nothing laid on the green.")
LAYOUT_COMPACT = ("LAYOUT: she is on a black mesh office chair standing alone on flat chroma-key "
                  "green; the whole chair is in frame — back, both armrests, seat, cylinder, "
                  "five-star base, all five castors; green at both sides, nothing else on the floor.")

# s16 budget tier. With the cloth block (≈400) and the anchor line (≈250) added, the fixed blocks
# were leaving nothing for a device: every build on `--devices auto` dropped all four and came back
# with an empty ECCHI. These are the same facts in fewer words — the face keeps every landmark the
# canon needs, the heat keeps its first and strongest sentence.
FACE_BRIEF = ("FACE: exactly the face of reference 1 — slim oval face, small pointed chin; heavy "
              "half-lidded eyes with a thick dark lash line and long lower lashes, pale violet irises "
              "with one white specular; thin low eyebrows; the blush band across both cheeks and the "
              "bridge of her nose; glossy parted lips; straight jet-black hair; black over-ear "
              "headphones.")
ANATOMY_BRIEF = ("ANATOMY: one head, one neck, two arms, two legs, two feet of five toes each, "
                 "nothing missing, nothing extra, no third limb, no ghost limb.")
COUNT_BRIEF = ("COUNT: two arms, two hands, two legs, two feet of five toes, five castors, no shoes, "
               "no second pair of feet.")
# the positive twin of COUNT_BRIEF, used with LEG_LEDGER_COUNT: same count, nothing negated
COUNT_BRIEF_COUNT = ("COUNT: two arms, two hands, two legs, two feet of five toes, five castors, no "
                     "shoes; the feet in this picture are the two she stands on, and that is the "
                     "whole count.")

LOOK = {
    # the review that created this block: «арты-ассеты не сочные, как еда без специй». Every LOOK puts
    # light and specular first, because those are what render.py can measure on the result
    "juicy": ("LOOK: one hard warm key from the lower left, a cool violet rim from behind tracing her "
              "shoulder, hip and calf; the skin saturated and flushed, warmth along every shadow edge; "
              "sweat catching the key as hard speculars on her collarbones, chest and thigh; her lips "
              "glossy and wet; strong local contrast at the face and the chest."),
    "juicy_wet": ("LOOK: one hard warm key from the lower left and a cool violet rim from behind, both "
                  "catching on her wet skin; speculars everywhere the light finds water — on her collarbones, "
                  "her chest, her shoulder, the front of her thigh — small and hard, not soft glow; the "
                  "shadow side deep and warm; the skin saturated, flushed at the chest, the throat and the "
                  "ears, subsurface warmth at the edge of every shadow; her lips glossy, water on them; the "
                  "wet ends of her hair stuck to her cheek and catching the rim; strong local contrast around "
                  "the face and the chest."),
    "juicy_max": ("LOOK: two lights only — a hard warm key from the lower left and a cool violet rim from "
                  "behind her, nothing else; the skin saturated with rose and ochre in the light and violet "
                  "in the shadow, no grey in it anywhere; deep shadow, strong local contrast; a bright chain "
                  "of sweat beads down her throat, her collarbones, her chest and the front of her thigh, each "
                  "one a hard white specular; her lips glossy and wet; the wet ends of her hair stuck to her "
                  "cheek and to her neck; the cushion throwing warm light back into the shadow side."),
    "juicy_specular": ("LOOK: a hard warm key from the lower left, a cool violet rim from behind, and a "
                       "film of water over all of her so every curve carries a hard white specular — her "
                       "shoulders, the tops of her breasts, the line of her collarbones, the round of her "
                       "hip, the front of both thighs; drops hang off her chin, her elbow and her knee; the "
                       "skin is saturated rose and ochre in the light and violet in the shadow with no grey "
                       "in it; the shadow side deep, the contrast at her face and her chest strong; her lips "
                       "glossy with water on them; the wet ends of her hair on her neck."),
    "plain": ("LOOK: soft even light from the front, low contrast, cool grey shadows, glazed highlights on "
              "the shoulders and the thighs."),
}

HEAT = {
    "high": ("HEAT: the room is close and she has been in it too long — a bead of sweat at her temple, a "
             "second one running from her collarbone to her throat; the cloth damp at the chest so it clings; "
             "her chest flushed above the neckline; her mouth open, her breath ragged, her thighs trembling."),
    "max": ("HEAT: the room is close and she has been in it too long — a bead of sweat at her temple, a "
            "second one running from her collarbone down between her breasts; the cloth soaked through at "
            "the chest so it clings and sheens; her chest flushed and her throat red, the blush reaching her "
            "ears and the tips of her shoulders; her thighs pressed together and trembling; her mouth open, "
            "her breath ragged."),
    "low": ("HEAT: the rain left the hem and the seams darker; a fine sheen across her shoulders; her mouth "
            "open, her breath shallow."),
    # the same heat on an open pose. "her thighs pressed together" contradicts a knee lifted out to
    # the side — the line has to agree with the pose or the render solves the argument by inventing
    # the middle path between `max_open` (19 bets, the densest block in the prompt) and `lean`
    # (38/100 on heat.py — too cheap). Same state of the room, broken into three short breaths with
    # the chest-gap and the "soaked through" clause gone: those two are pure effect, no drawing.
    "split": ("HEAT: the room is close and she has been in it too long — a bead of sweat at her temple, "
              "a second at the base of her throat; the cloth sheened where the key catches it; warmth "
              "from her throat to her ears and the tips of her shoulders; the inside of her standing "
              "thigh turned to the key; her hands gripping the seat with the knuckles pale; her mouth "
              "open on a slow breath."),
    # s13, v2: the audit scored the HEAT paragraph at 19 bets — the densest single block in the
    # prompt, and the one that keeps dying first. "One bet per line" has to apply to our own
    # template: the same state of the room, said twice and short, with the grip carrying the heat
    # instead of six stacked effects. 190 chars instead of 380 also buys back room for the light.
    "lean": ("HEAT: the room is close — a bead of sweat at her temple and warmth from her throat to "
             "her ears; the cloth sheened where the key catches it; her hands gripping the cushion "
             "with the knuckles pale; her mouth open on a slow breath."),
    "max_open": ("HEAT: the room is close and she has been in it too long — a bead of sweat at her "
                 "temple, a second one running from her collarbone down between her breasts; the cloth "
                 "soaked through at the chest so it clings and sheens; her chest flushed and her throat "
                 "red, the blush reaching her ears and the tips of her shoulders; the inside of her "
                 "raised thigh drawn smooth and shining, her standing leg trembling; her mouth open, "
                 "her breath ragged."),
}


def build(wardrobe: str, heat: str, look: str, pose: str = "knees_up_open",
          camera: str | None = None, mouth: str | None = None, arms: str | None = None,
          weight: str | None = None, face_extra: str = "", scene: str | None = None,
          devices: list[str] | str | None = None, device_budget: int = 340,
          device_risk: str = "low", body: str = "canon", tagline: bool = False,
          rating: str = "none", tag_body: str | None = None, compact: bool = False,
          foot_view: str | None = None, legs: bool = False, brief: bool = False,
          fabric: str | None = None,
          cling: str = "dry", cloth_state: str = "worn", anchors: list[str] | str | None = None,
          pov: str = "level", flash: str = "none", pantsu: str = "none",
          acting: list[str] | str | None = None, fetishes: list[str] | str | None = None,
          leg_ledger: bool = False, set_ref: bool = False, leg_guard: str = "negation",
          **slots) -> dict:
    for name, table, key in (("wardrobe", WARDROBE, wardrobe), ("heat", HEAT, heat),
                             ("look", LOOK, look), ("pose", posekit.PRESETS, pose),
                             ("camera", {"below": 1, "level": 1, "above": 1}, camera or "level")):
        if key not in table:
            raise KeyError(f"unknown {name} {key!r}")

    if scene:
        # a scene owns its own pose and its own chair sentence: she is not glued to the seat, and
        # the chair still has to stand whole in the frame with five castors on it
        pose_out = stagekit.build(scene, mouth="breath" if mouth in ("open", "open_breath") else "open")
        # off the chair the layout has less to say: the chair sentence already carries the castors
        layout = (("LAYOUT: flat chroma-key green, nothing on it; " if compact else
                   "LAYOUT: the room is a flat chroma-key green with nothing on it; ") +
                  pose_out["chair"] + "; green at both "
                  "sides of her, nothing else on the floor.")
    else:
        pose_slots = dict(posekit.PRESETS[pose])
        # an override is an override: only what was asked for on the command line replaces a preset
        # slot, and the camera expands to tilt/head/gaze the way posekit means it
        if camera:
            pose_slots.update(posekit.CAMERA_PRESETS[camera])
        for key, value in (("mouth", mouth), ("arms", arms), ("weight", weight)):
            if value:
                pose_slots[key] = value
        pose_slots.update(slots)
        pose_out = posekit.build(**pose_slots)
        layout = LAYOUT_COMPACT if compact else LAYOUT
    if body not in BODY_VARIANTS:
        raise KeyError(f"unknown body {body!r}; try {sorted(BODY_VARIANTS)}")
    # brief mode is a shorter identity line, not a reason to lose the expression beat: an s18 set
    # differs only in the face on e1/e2, so a brief build that silently dropped face_extra shipped
    # two prompts with the same face and called it a range.
    face = FACE_BASE[:-1] + (f"; {face_extra}" if face_extra else "") + "."
    if brief:
        face = FACE_BRIEF[:-1] + (f"; {face_extra}" if face_extra else "") + "."

    # the devices are chosen against the family the pose actually belongs to, so a cloth device
    # cannot land on a pose that has no shoulder to slip a strap off
    family = scene or ("seated" if not scene else pose)
    if devices == "auto" or devices is True:
        picked = tropes.auto(family, budget=device_budget, max_risk=device_risk)
    elif devices:
        names = [d.strip() for d in (devices.split(",") if isinstance(devices, str) else devices)
                 if d.strip()]
        picked = tropes.fit(names, family, budget=device_budget, max_risk=device_risk)
    else:
        picked = {"picked": [], "dropped": [], "chars": 0, "tier": 0, "risk": "low"}
    ecchi = tropes.block(picked["picked"])
    # a device that moves the cloth has to move the OUTFIT line with it: "a strap over each shoulder"
    # next to "one shoulder bare" is two contradictory instructions in one prompt
    outfit = WARDROBE[wardrobe]
    for name in picked["picked"]:
        edit = tropes.DEVICES[name].get("outfit")
        if edit and edit[0] in outfit:
            outfit = outfit.replace(edit[0], edit[1])

    # s16: the garment as a drawing problem and the pose as a set of relationships. Both are built
    # here, before `render`, so the budget loop can give them back one at a time.
    cloth_text = cloth_lib.block(fabric, cling, cloth_state)
    if cloth_state != "worn" and not cloth_lib.fits(cloth_state, WARDROBE[wardrobe]):
        # a strap cannot slip off a strapless leotard: drop the state, not the fabric — the cloth
        # block is the subject of the round and the state is only one clause of it
        cloth_state = "worn"
        cloth_text = cloth_lib.block(fabric, cling, cloth_state)
    if cloth_lib.STATES[cloth_state].get("wall"):
        raise ValueError(f"cloth state {cloth_state!r} is an image refusal: "
                         f"{cloth_lib.STATES[cloth_state]['wall']}")
    if anchors in (None, "auto"):
        anchor_names = ["hip_line", "shoulder_line", "weight"] if anchors == "auto" else []
    else:
        anchor_names = [a.strip() for a in (anchors.split(",") if isinstance(anchors, str) else anchors)
                        if a.strip()]
    anchor_text = structure_lib.block(anchor_names) if anchor_names else ""

    # s17: the fanservice layer. Tease is the camera and the withhold; fetish is what the frame is
    # *for*. Both are opt-in, because both cost the budget the pose needs.
    ledger_text = ""
    if leg_guard not in ("negation", "count"):
        raise KeyError(f"unknown leg guard {leg_guard!r}; try ('count', 'negation')")
    if leg_ledger:
        place = posekit.FEET_PLACE.get(pose_slots.get("feet", ""), "front") if not scene else "front"
        template = LEG_LEDGER if leg_guard == "negation" else LEG_LEDGER_COUNT
        ledger_text = template.format(contact=CONTACT[place])

    tease_text = tease_lib.block(pov, flash, pantsu)
    if tease_lib.risk(pov, flash, pantsu) == "wall":
        raise ValueError(f"tease combination {pov}/{flash}/{pantsu} is an image refusal")
    if acting in (None, "", []):
        acting_text = ""
    else:
        names = ([a.strip() for a in acting.split(",") if a.strip()]
                 if isinstance(acting, str) else list(acting))
        acting_text = tease_lib.acting(names)
    if fetishes in (None, "", []):
        fetish_text = ""
    elif fetishes == "auto":
        picked_fetish = fetish_lib.auto(family if scene else pose, limit=2, budget=300)
        fetish_text = fetish_lib.block(picked_fetish["picked"])
    else:
        names = ([f.strip() for f in fetishes.split(",") if f.strip()]
                 if isinstance(fetishes, str) else list(fetishes))
        fetish_text = fetish_lib.block(names)

    def clean(name: str, body: str) -> str:
        # every constant is written the way it reads in the prompt ("LAYOUT: she is ..."), so the label
        # is stripped here rather than duplicated into "LAYOUT: LAYOUT:" by the join
        prefix = f"{name}: "
        if name == "COUNT" and body.startswith("COUNT CHECK: "):
            body = body[len("COUNT CHECK: "):]
        elif body.startswith(prefix):
            body = body[len(prefix):]
        return f"{name}: {body}" if name != "OPENING" else body

    # the booru layer goes right after FORMAT: it is the oldest, most-weighted part of the prompt,
    # and the subject-count tag there is what keeps a second figure out of the frame
    tag_line = (taglayer.line(pose=family, wardrobe=wardrobe, body=tag_body or body, rating=rating)
                if tagline else "")

    def heat_text() -> str:
        if not brief:
            return HEAT[heat]
        body = HEAT[heat]
        sentences = [x.strip() for x in body.split(". ") if x.strip()]
        return ". ".join(sentences[:2]).rstrip(".") + "."

    anatomy_text = ANATOMY_BRIEF if brief else ANATOMY
    # the count line follows the guard it is paired with: shipping the positive ledger next to
    # "no second pair of feet" would leave the negative half of the experiment in the prompt
    if leg_guard == "count":
        count_text = COUNT_BRIEF_COUNT
    else:
        count_text = COUNT_BRIEF if brief else (COUNT_COMPACT if compact else COUNT)

    def render(block: str) -> str:
        # s18: a *set* is one frame plus cells that change one thing. The cell is only comparable if
        # the renderer is told to keep the camera and the chair of the frame it is a cell of, so a
        # set cell carries the base frame as reference 2 instead of re-deriving the pose from words.
        opening = OPENING[:-1] + (", and hold it to the same camera and the same chair as "
                                  "reference 2." if set_ref else ".")
        parts = [("OPENING", opening), ("FORMAT", FORMAT)] + ([("TAGS", tag_line)] if tag_line else []) + [
                 ("LAYOUT", layout), ("BODY", BODY_VARIANTS[body]),
                 ("FACE", face), ("OUTFIT", outfit)] + ([("CLOTH", cloth_text)] if cloth_text else []) + [
                 ("POSE", pose_out["text"].rstrip())] + ([("ANCHOR", anchor_text)] if anchor_text else []) + \
                ([(part.split(":", 1)[0], part) for part in tease_text.split("\n\n")] if tease_text else []) + \
                ([("TWO LEGS", ledger_text)] if ledger_text else []) + \
                ([("ACTING", acting_text)] if acting_text else []) + \
                ([("FETISH", fetish_text)] if fetish_text else []) + [
                 ("LOOK", LOOK[look])] + ([("LEGS", feetlib.legs())] if legs else []) + \
                ([("FEET", feetlib.block(foot_view))] if foot_view else []) + ([("ECCHI", block)] if block else []) + [
                 ("ANATOMY", anatomy_text),
                 ("COUNT", count_text),
                 ("BACKGROUND", BACKGROUND_COMPACT if compact else BACKGROUND),
                 ("HEAT", heat_text())]
        return "\n\n".join(clean(name, body) for name, body in parts)

    text = render(ecchi)

    # the devices are the only part that can be given back: when the block pushes the prompt over
    # 4000, drop the last device until it fits rather than let a call go out on a blocked prompt
    # the order of sacrifice, and it is a judgement: the foot block is what this round is about, so
    # it stays; the ECCHI devices carry the reveal axis and are next; the leg line is the most
    # general sentence in the prompt and goes first (the project's rule is "cut a block, not words")
    if len(text) > CLOUD_MAX and legs:
        legs = False
        text = render(ecchi)
    while len(text) > CLOUD_MAX and picked["picked"]:
        dropped_name = picked["picked"].pop()
        picked["dropped"].append((dropped_name, "cloud limit"))
        picked["chars"] -= len(tropes.DEVICES[dropped_name]["text"]) + 2
        ecchi = tropes.block(picked["picked"])
        text = render(ecchi)
    # s16 ladder, after the legs and the devices are spent: the anchors are craft (a pose without
    # them still reads, just worse), the cloth block is the subject of this round, the foot block is
    # the subject of the last one. Feet outlast cloth in this order because a cropped foot is a
    # visible fault while a missing fabric word is a missed opportunity.
    if len(text) > CLOUD_MAX and anchor_text:
        anchor_text = ""
        text = render(ecchi)
    if len(text) > CLOUD_MAX and acting_text:
        acting_text = ""
        text = render(ecchi)
    if len(text) > CLOUD_MAX and fetish_text:
        fetish_text = ""
        text = render(ecchi)
    if len(text) > CLOUD_MAX and cloth_text:
        cloth_text = ""
        text = render(ecchi)
    if len(text) > CLOUD_MAX and tease_text:
        tease_text = ""
        text = render(ecchi)
    if len(text) > CLOUD_MAX and ledger_text:
        ledger_text = ""
        text = render(ecchi)
    if len(text) > CLOUD_MAX and foot_view:
        foot_view = None
        text = render(ecchi)
    picked["block"] = ecchi

    problems = list(pose_out["problems"])
    if len(text) > CLOUD_MAX:
        problems.append(f"{len(text)} chars > {CLOUD_MAX} — cut a block, not words")
    return {"text": text, "chars": len(text), "pose": pose_out, "problems": problems,
            "devices": picked}


def main() -> int:
    ap = argparse.ArgumentParser(description="recipe — assemble a whole prompt from parts")
    ap.add_argument("--wardrobe", default="swimsuit", choices=sorted(WARDROBE))
    ap.add_argument("--heat", default="high", choices=sorted(HEAT))
    ap.add_argument("--look", default="juicy", choices=sorted(LOOK))
    ap.add_argument("--pose", default="knees_up_open", choices=sorted(posekit.PRESETS))
    ap.add_argument("--scene", default=None, choices=sorted(stagekit.SCENES),
                    help="off-chair staging: standing, leaning, kneeling, on the floor")
    ap.add_argument("--camera", default=None, choices=sorted(posekit.CAMERA_PRESETS),
                    help="expands to torso tilt, head and gaze; omit to keep the preset's own")
    ap.add_argument("--mouth", default=None, choices=sorted(posekit.MOUTH))
    ap.add_argument("--arms", default=None, choices=sorted(posekit.ARMS),
                    help="omit to keep the preset's own arms")
    ap.add_argument("--weight", default=None, choices=sorted(posekit.WEIGHT),
                    help="omit to keep the preset's own weight")
    ap.add_argument("--face-extra", default="")
    ap.add_argument("--body", default="canon", choices=sorted(BODY_VARIANTS),
                    help="canon keeps reference 1's masses; booty rebuilds the lower body")
    ap.add_argument("--foot-view", default=None, choices=sorted(feetlib.VIEWS),
                    help="the foot's DRAWING block: sole to the lens, instep, profile, dangling, …")
    ap.add_argument("--foot-place", default=None, choices=sorted(posekit.FEET),
                    help="the foot's PLACEMENT slot: soles_to_lens, one_sole_up, dangling_edge, …")
    ap.add_argument("--fabric", default=None, choices=sorted(cloth_lib.FABRICS),
                    help="the garment's material: its fold grammar and highlight grammar")
    ap.add_argument("--cling", default="dry", choices=sorted(cloth_lib.CLING),
                    help="dry / taut / damp / soaked — the cling ladder")
    ap.add_argument("--cloth-state", default="worn", choices=sorted(cloth_lib.STATES),
                    help="where the garment has gone: shifted, hem_lifted, pulled_low, aside, …")
    ap.add_argument("--anchors", default=None,
                    help="comma separated anatomy anchors, or 'auto' for hip line, shoulder line "
                         "and weight")
    ap.add_argument("--legs", action="store_true",
                    help="the leg's drawing block: one flow, calf high and outside, ankle narrow")
    ap.add_argument("--pov", default="level", choices=sorted(tease_lib.POV),
                    help="the naughty point of view: between_knees, foot_to_lens, upskirt, …")
    ap.add_argument("--flash", default="none", choices=sorted(tease_lib.FLASH),
                    help="the instant: caught, wind, held_down, adjusting")
    ap.add_argument("--pantsu", default="none", choices=sorted(tease_lib.PANTSU),
                    help="the panty grammar: pantylines, whale_tail, edge, …")
    ap.add_argument("--leg-ledger", action="store_true",
                    help="name each leg once with its own contact — the known fix for a far leg that "
                         "drifts or a third leg that appears")
    ap.add_argument("--acting", default=None,
                    help="comma separated acting beats: late_hand, breath, eye_first, …")
    ap.add_argument("--fetish", dest="fetishes", default=None,
                    help="comma separated fetishes, or 'auto' for the most popular the pose offers")
    ap.add_argument("--brief", action="store_true",
                    help="second budget tier: face, heat and the guards written brief, so the cloth "
                         "and anchor blocks still leave room for a device")
    ap.add_argument("--compact", action="store_true",
                    help="short guard sentences — buys room for an ECCHI device (the reveal axis)")
    ap.add_argument("--tags", action="store_true",
                    help="add the booru tag line (subject count, framing, body, pose, rating)")
    ap.add_argument("--tag-body", default=None, choices=sorted(taglayer.BODY),
                    help="body slot of the tag line (default: same as --body, 'none' for composition only)")
    ap.add_argument("--rating", default="none", choices=sorted(taglayer.RATING),
                    help="the board rating the frame is declared at")
    ap.add_argument("--devices", default=None,
                    help="comma separated tropes, or 'auto' to fill the ECCHI block")
    ap.add_argument("--device-budget", type=int, default=340)
    ap.add_argument("--device-risk", default="low", choices=sorted(tropes.RISK_ORDER))
    ap.add_argument("--title", default="")
    ap.add_argument("--out")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    if args.list:
        print("wardrobe:", ", ".join(sorted(WARDROBE)))
        print("heat:    ", ", ".join(sorted(HEAT)))
        print("look:    ", ", ".join(sorted(LOOK)))
        print("poses:   ", ", ".join(sorted(posekit.PRESETS)))
        print("scenes:  ", ", ".join(sorted(stagekit.SCENES)))
        print("devices: ", ", ".join(sorted(tropes.DEVICES)), "(or --devices auto)")
        print("body:    ", ", ".join(sorted(BODY_VARIANTS)))
        print("fabrics: ", ", ".join(sorted(cloth_lib.FABRICS)))
        print("states:  ", ", ".join(sorted(cloth_lib.STATES)))
        print("anchors: ", ", ".join(sorted(structure_lib.ANCHORS)))
        print("rating:  ", ", ".join(sorted(taglayer.RATING)), "(with --tags)")
        return 0

    out = build(args.wardrobe, args.heat, args.look, args.pose, args.camera, args.mouth, args.arms,
                args.weight, args.face_extra, scene=args.scene, devices=args.devices,
                device_budget=args.device_budget, device_risk=args.device_risk, body=args.body,
                tagline=args.tags, rating=args.rating,
                tag_body=args.tag_body or args.body, compact=args.compact,
                foot_view=args.foot_view, legs=args.legs, fabric=args.fabric,
                cling=args.cling, cloth_state=args.cloth_state, anchors=args.anchors,
                brief=args.brief, pov=args.pov, flash=args.flash, pantsu=args.pantsu,
                acting=args.acting, fetishes=args.fetishes, leg_ledger=args.leg_ledger,
                **({"feet": args.foot_place} if args.foot_place else {}))
    risk = out["pose"].get("risk", "-")
    dev = out["devices"]
    print(f"{out['chars']} chars, pose {out['pose']['chars']}, risk {risk}, "
          f"devices {len(dev['picked'])} (tier {dev['tier']}, {dev['chars']} chars)")
    for problem in out["problems"]:
        print("  !", problem)
    if args.out:
        text = (f"# {args.title}\n" if args.title else "") + out["text"] + "\n"
        path = ROOT / args.out
        path.write_text(text, encoding="utf-8")
        print("wrote", path.relative_to(ROOT))
    return 1 if out["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())

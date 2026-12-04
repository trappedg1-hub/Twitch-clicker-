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
# The first draft of this block was 679 chars of good art direction, and the budget answered it the
# way it answers everything: the FEET block and one ECCHI device fell off to pay for it. A body that
# costs the foot is the wrong trade in a project about feet, so the masses moved into a formula —
# four ratios and one fold — and the *pose* sells the seat instead.
BODY_BOOTY = (
    "BODY: reference 1 for the face, hair, lineart, palette and skin tones; below the ribs the genre's "
    "build — a small ribcage over a waist no wider than one thigh, hips wide past the ribs, the pelvis "
    "tipped forward, the seat full and heavy behind her with a fold under each buttock and the skin "
    "tight over the top of it, the thighs widest under the pelvis; the lower back arched. Waist 1.5 "
    "times one thigh. No balloon shapes, no doll joints."
)
# s21n: the booty body at full length costs 437 characters, and in a *heat* round that price was being
# paid by the ECCHI block — one device in the prompt and the rest on the floor, which is the same fault
# the first draft of BODY_BOOTY had, one round later. The tight version keeps every mass the formula
# names and drops the restatement of it, and the devices come back.
BODY_BOOTY_TIGHT = (
    "BODY: reference 1 for face, hair, lineart, palette and skin tones; below the ribs a waist no wider "
    "than one thigh, hips wide past the ribs, the seat full and heavy behind her with a fold under each "
    "buttock and the skin tight over the top of it; waist 1.5 times one thigh. No doll joints."
)
BODY_VARIANTS = {"canon": BODY, "booty": BODY_BOOTY, "booty_tight": BODY_BOOTY_TIGHT}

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
# s21m: the render had been drifting away from the canon — softer, painterly, a "nicer" drawing that is
# not this drawing. The canon is not a mood, it is a set of drawing decisions, so they are spelled out at
# the top of the prompt where they are read first: the line, the shading, the face.
STYLE = ("STYLE: reference 1's rendering exactly — thin dark lineart, skin airbrushed smooth under a "
         "glossy sheen, one long specular per limb and thigh, blush hatching on the cheeks and knees, its "
         "palette; no flat cel patches, no posterised bands, no 3D gloss.")
# s21n: the STYLE block is craft and the budget ladder never had a craft lever it could pull — so the
# moment STYLE became a real block every default build went 150-200 characters over and the devices
# were what fell off. The tight version says the same three things a renderer acts on (the line, the
# airbrushed skin, the palette) and costs 105 instead of 250; the ladder pulls it before it touches a
# device, because a cheaper style is still the same drawing and a dropped device is a lost frame.
STYLE_TIGHT = ("STYLE: reference 1's own rendering — thin lineart, airbrushed skin under a glossy sheen, "
               "its palette; no cel patches, no 3D gloss; no doll face, no glassy eyes, no porcelain skin.")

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
    # s21g: the office siren stops being a one-off prompt and becomes a wardrobe slot, because a look
    # that lives in a chat message cannot be rebuilt in three months. Note the last clause: every other
    # key here ends zero shoes — this project draws the arch — and this one spends the arch on a
    # stiletto, so the foot is drawn *inside* a shoe and COUNT has to stop saying "no shoes".
    "office_siren": (
        "OUTFIT: over a black one-piece swimsuit cut high on the leg she wears a black pencil skirt two "
        "sizes smaller than her, ending well above mid-thigh and pulling across her hips, with a deep "
        "slit at the back; a white silk blouse buttoned to the ribs, the collar open, the sleeves rolled "
        "to the elbow and the cuffs undone; thin-rimmed glasses; sheer black stockings at twenty denier "
        "with a seam up each calf, held at mid-thigh by a black suspender belt whose straps are left "
        "visible below the hem on purpose; black stiletto heels with a slim four-inch heel and a pointed "
        "toe, her foot inside it with five toes in the shoe and none outside it. Zero socks, zero "
        "boots, zero sneakers."),
    # «юбку выше, юбка карандаш, всё обтягивает, видно конец чулка на бедре» — the same class, one hem
    # higher and one size tighter. The hem is not "short": it is named against the stocking top, so the
    # two ends of the garment cannot drift apart in the render.
    "office_siren_mini": (
        "OUTFIT: over a black one-piece swimsuit cut high on the leg she wears a black pencil skirt a "
        "size and a half too tight, cut so short that the hem sits above the tops of her stockings and "
        "no cloth hangs over the thigh and the waistband cuts into her; a white silk blouse a "
        "size too small, pulling across the bust and taut over her "
        "shoulders, buttoned only to the ribs with the collar open, the sleeves rolled to the elbow; "
        "thin-rimmed glasses; sheer black stockings at twenty denier, the wide band of each stocking top "
        "and both suspender straps left out in the open; black stiletto "
        "heels with a slim four-inch heel and a pointed toe, her foot inside it with five toes in the shoe and none outside it. "
        "Zero socks, zero boots, zero sneakers."),
    # «и рубашка более transparent, stockings too». Transparency is written as a weave, never as
    # water: the s21f frame that said "wet, see-through shirt" was declined, and the difference is
    # exactly the word — a thin silk and a ten-denier stocking are a garment detail, while "wet"
    # asks for a state the filter reads as the beginning of a strip. Everything else is the mini.
    "office_siren_sheer": (
        "OUTFIT: over a black one-piece swimsuit cut high on the leg she wears a black pencil skirt a "
        "size and a half too tight, cut so short that the hem sits above the tops of her stockings and "
        "no cloth hangs over the thigh, the waistband cutting into her; a white silk blouse a size too "
        "small, unlined and thin as gauze, so the black swimsuit under it reads through the cloth as a "
        "soft dark shape, pulling across the bust and taut over her shoulders, buttoned only to the "
        "ribs with the collar open, the sleeves rolled to the elbow; thin-rimmed glasses; sheer black "
        "stockings at ten denier, the shade of her legs passing through the mesh, the wide band of "
        "each stocking top and both suspender straps left out in the open; "
        "black stiletto heels with a slim four-inch heel and a pointed toe, her foot inside it with five toes in the shoe and none outside it. "
        "Zero socks, zero boots, zero sneakers."),
    # s21i, «под рубашкой ничего нет»: the blouse stops being a layer over a swimsuit and becomes the
    # only garment above the waist. Written as an opening, not as a strip — the shirt is open in the
    # front because it is one buttoned button, which is a state of the garment, not a gesture.
    "office_siren_bare": (
        "OUTFIT: a white silk blouse worn as the only thing above her waist and nothing under it — "
        "unlined, the collar open, buttoned at the bottom only so the silk hangs open down her "
        "front, the sleeves rolled to the elbow; a black pencil skirt a size and a half too tight, "
        "cut so short that the hem sits above the tops of her stockings and the waistband cuts into "
        "her; thin-rimmed glasses; sheer black stockings at ten denier, the wide band of each "
        "stocking top and both suspender straps left out in the open; black stiletto heels with a "
        "slim four-inch heel and a pointed toe, her foot inside it with five toes in the shoe and none "
        "outside it. Zero socks, zero boots, zero sneakers."),
    # s21l, «юбка короче, чулки без подвязок, пусть будут в сетку»: the hem stops being measured
    # against a stocking top because there is no stocking top — the mesh starts at the waist and the
    # skirt is simply as short as a skirt gets. No garter word anywhere: it is a drift term, and with
    # a fishnet nothing has to hold anything up.
    "office_siren_fishnet": (
        "OUTFIT: a white silk blouse worn as the only thing above her waist and nothing under it — "
        "unlined, the collar open, buttoned at the bottom only so the silk hangs open down her front, "
        "the sleeves rolled to the elbow; a black pencil skirt cut so short that its hem ends at the "
        "very top of her thighs and a size and a half too tight, the waistband cutting into her; "
        "thin-rimmed glasses; black fishnet tights from the waist down, the diamond mesh the only thing "
        "drawn over her legs, nothing else holding them up; black stiletto heels with a slim four-inch "
        "heel and a pointed toe, her foot inside it with five toes in the shoe and none outside it. "
        "Zero socks, zero boots, zero sneakers."),
    # s21m, «туфли не фан-сервис … стиль ушёл от канона»: the shoes come off and the style lock goes in.
    # A pump hid the arch and the toes, the one thing this project draws; and the frames had been
    # drifting to a soft painterly render, so the prompt now carries the drawing as a constraint.
    # s21o / the office-siren day, cell s1: «одежды меньше, она может обтягивать и снимать». The same
    # garments as the barefoot set, one state further on — the blouse off the shoulders and hanging at
    # the elbows, the skirt rolled at the waist — so the strip is a *position*, not a verb the filter
    # reads as a removal instruction.
    # s21o: «снятие не раскрыто». This is the strip written as a *state of the garments*, so the frame
    # can show it happening without a removal verb: the blouse is off one side and hangs from the other
    # sleeve at the forearm, the skirt has slipped down one hip past the zip. Both are positions a still
    # frame can hold — the moment mid-way, which is the only part of undressing a still frame can show.
    "office_siren_off": (
        "OUTFIT: the white silk blouse off her right side entirely and hanging by the left sleeve from "
        "her left forearm, so her right shoulder, collarbone and the top curve of her right breast are "
        "bare and the silk is twisted at the elbow; the black pencil skirt unzipped and slipped down one "
        "hip, the waistband under her hip bone and the hem riding at the top of her thighs; thin-rimmed "
        "glasses; black fishnet stockings rolled down to mid-calf so her bare feet and ankles are clear "
        "of the mesh, the diamond mesh the only thing over her legs. Zero shoes, zero socks, zero boots, "
        "zero footwear."),
    # s21o, cell s2: the third state of the same garment. Both arms are out of the blouse, so it can only
    # hang from the collar — an open cape down her front, which is *more* undress than the strip state and
    # still a garment on the body, and the mesh is off one leg altogether. Positions again, not verbs.
    # s21o, cell s2b: the *cape* idea did not survive the renderer — "off both arms, hanging from the
    # collar" was drawn as an ordinary open blouse, and the frame lost the pose with it. So the undress
    # goes one step further inside the shape the renderer already obeys (s1's `_off`: blouse off one
    # side, hanging from the other sleeve) and the escalation moves to the legs: the mesh is gone from
    # one leg entirely, and the other is rolled to the shin.
    "office_siren_off2": (
                     "OUTFIT: the white silk blouse off her right side entirely and hanging by the left sleeve from "
                     "her left forearm, so her right shoulder is completely bare and the top curve of her right "
                     "breast is bare, the silk twisted at the elbow; the black pencil skirt still on her, unzipped "
                     "at the back and sitting low across one hip, its hem falling forward over her belly and hanging "
                     "down between her thighs, so the cloth covers her lap from the front and the hem drops over the "
                     "edge of the cushion — a skirt that covers her, not shorts; thin-rimmed glasses; black fishnet "
                     "on her left leg only, rolled to the shin, her right leg bare from hip to foot. Zero shoes, "
                     "zero socks, zero boots, zero footwear."),
    "office_siren_soaked": (
                     "OUTFIT: the white silk blouse soaked through, hanging open down her front and off her right "
                     "side entirely by the left sleeve from her left forearm, the wet silk clinging to her skin and "
                     "darker in the folds, the collar back off her right shoulder; the black pencil skirt unzipped "
                     "down the front and pushed low on her hips, its front panel fallen between her thighs, its hem "
                     "hanging below her; thin-rimmed glasses; black fishnet on her left leg only, rolled to the "
                     "shin, her right leg bare from hip to foot. Zero shoes, zero socks, zero boots, zero footwear."),
    "office_siren_off3": (
                     "OUTFIT: the white silk blouse off her right side entirely and hanging by the left sleeve from "
                     "her left forearm, her right shoulder and the top curve of her right breast bare, the silk "
                     "twisted at the elbow; the black pencil skirt worked down off her hips and caught around one "
                     "calf, the hem hanging loose below it, so her hips and the fold under each buttock are bare and "
                     "nothing crosses her lap — a skirt taken off, not shorts; thin-rimmed glasses; black fishnet on "
                     "her left leg only, rolled to the shin, her right leg bare from hip to foot. Zero shoes, zero "
                     "socks, zero boots, zero footwear."),
    "office_siren_off4": (
                     "OUTFIT: the white silk blouse off her right side entirely and hanging by the left sleeve from "
                     "her left forearm, her right shoulder and the top curve of her right breast bare, the silk "
                     "twisted at the elbow; the black pencil skirt rucked up over her hips and stretched taut across "
                     "the seat behind her, the cloth pulled tight so the two masses read through it with the seam "
                     "running down the crease, the hem caught between her thighs and its zip open at the back — a "
                     "skirt holding on, not shorts; thin-rimmed glasses; black fishnet on her left leg only, rolled "
                     "to the shin, her right leg bare from hip to foot. Zero shoes, zero socks, zero boots, zero "
                     "footwear."),
    "office_siren_off5": (
                     "OUTFIT: the white silk blouse slipped down off both shoulders and hanging at her elbows, both "
                     "shoulders and the tops of both breasts bare, the silk stretched between her arms and caught at "
                     "the crook of each elbow; the black pencil skirt unzipped down the front and pushed low on her "
                     "hips, its sides rucked up over her hip bones, the front panel fallen straight down between her "
                     "thighs onto the seat — a pencil skirt, not shorts; thin-rimmed glasses; black fishnet on her "
                     "left leg only, rolled to the shin, her right leg bare from hip to foot. Zero shoes, zero "
                     "socks, zero boots, zero footwear."),
    "office_siren_cape": (
        "OUTFIT: the white silk blouse off both arms, hanging from the collar down her front like an open "
        "cape, its halves falling either side of her waist, the silk damp where it lies across it, nothing "
        "under it; the black pencil skirt unzipped and pushed down onto her hips, its waistband low, its hem "
        "at the top of her thighs; thin-rimmed glasses; black fishnet stockings rolled to her shins on one "
        "leg and gone from the other, so one leg is bare to the hip, both feet and both ankles clear of the "
        "mesh. Zero shoes, zero socks, zero boots, zero footwear."),

    "office_siren_strip": (
        "OUTFIT: the white silk blouse slipped off both shoulders so her shoulders, collarbones and arms "
        "are bare, the silk hanging at her elbows, unbuttoned to the waist and open down her front "
        "with nothing under it; the black "
        "pencil skirt rolled at the waist and rucked up over her hips, the hem at the top of her thighs, "
        "the fabric see-through where it clings to her; thin-rimmed glasses; black fishnet stockings ending above "
        "the ankle so both feet are bare and clear of the mesh, the diamond mesh the only thing over her "
        "legs. Zero shoes, zero socks, zero boots, zero footwear."),
    "office_siren_barefoot": (
        "OUTFIT: a white silk blouse as the only thing above her waist and nothing under it — unlined, "
        "hanging open down her front, the sleeves rolled to the elbow; a black pencil skirt cut so short "
        "that its hem ends at the top of her thighs, a size and a half too tight, the waistband biting "
        "into her; thin-rimmed glasses; black fishnet stockings ending above the ankle so both feet are "
        "bare and clear of the mesh, the diamond mesh the only thing over her legs, the toes spread and "
        "the arches drawn. Zero shoes, zero socks, zero boots, zero footwear."),
}

# a wardrobe that covers the foot changes the count line: shipping "no shoes" beside four-inch heels
# asks the renderer for two contradictory frames, and the one it invents has a foot with no shoe in it
SHOED = {"office_siren", "office_siren_mini", "office_siren_sheer", "office_siren_bare",
         "office_siren_fishnet"}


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
# s21p: «никаких кукольных черт». The canon face is an adult woman drawn with a thin line, and every
# render that drifted to a doll did it the same way — porcelain-flat skin, glassy eyes, doll joints. Said
# in the guard block, because that block is read as a list of things not to draw.
ANATOMY_BRIEF = ("ANATOMY: one head, one neck, two arms, two legs, two feet of five toes each, "
                 "nothing missing, nothing extra, no third limb, no ghost limb.")
# s21d: the user looked at the frames and said «там по 2 ноги» — and the tool had no way to say it.
# The count named two legs and never said they are *two separate legs*: in the folded poses the model
# merges them into one mass, and the feet lying together become one toe block. The count now separates
# the pair — a gap, two ankles, two shins — because a count that only totals can be satisfied by one
# mass with ten toes.
LEG_PAIR = "two separate legs — a visible gap between the two shins, two ankles, two feet"
COUNT_BRIEF = ("COUNT: one head, two arms, two hands, " + LEG_PAIR + " of five toes each, five castors, "
               "no shoes, no second pair of feet, no third leg.")
# the positive twin of COUNT_BRIEF, used with LEG_LEDGER_COUNT: same count, nothing negated
COUNT_BRIEF_COUNT = ("COUNT: one head, two arms, two hands, " + LEG_PAIR + " of five toes each, five "
                     "castors, no shoes, no third leg; the feet in this picture are the two she stands on, drawn "
                     "apart from each other, and that is the whole count.")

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

# s21f: «она же не будет всегда мокрой». The cloth had a cling ladder (dry / taut / damp / soaked) but
# the *skin* did not: every HEAT block opened with a bead of sweat at the temple, so every frame of
# twenty rounds came out wet whatever the room was doing. Sweat is a state, not a mood — and a dry frame
# is not a colder frame, it is the same heat with the marks removed: flushed skin, a matte surface, the
# breath and the mouth doing the work.
SKIN = {
    "dry": ("the skin matte, only a dry sheen along her collarbones and the tops of her shoulders; "
            "her chest flushed above the neckline; her mouth open on a slow breath"),
    "sheen": ("a fine even sheen across her shoulders, her collarbones and the fronts of her thighs and "
              "not one drop running; her chest flushed; her lips wet, her mouth open"),
    "sweat": ("a bead of sweat at her temple and a second one running from her collarbone to her throat; "
              "her chest flushed and damp at the neckline; her mouth open, her breath ragged"),
    "soaked": ("sweat running from her temple to her jaw and from her collarbone down between her "
               "breasts; her hair damp at the neck; her chest flushed red to the collarbones; her "
               "mouth open, her breath ragged"),
}
SKIN_BASE = ("HEAT: the room is warm and she has been in it a while — {}; her thighs warm against each "
             "other, the light holding the shape of her hip.")

# s21h: the skin axis was half-wired. `--skin dry` rewrote the HEAT block and left the LOOK block saying
# "sweat catching the key as hard speculars" and "her lips glossy and wet", so the prompt asked for a dry
# body and a wet one in the same frame — the renderer picked the wet one, because it is the louder
# sentence. A state that is contradicted downstream is not a state, it is a suggestion.
LOOK_SKIN_EDITS = {
    "dry": [("sweat catching the key as hard speculars on her collarbones, chest and thigh",
             "the light breaking dry on her collarbones, her chest and the front of her thigh"),
            ("her lips glossy and wet", "her lips glossy")],
    "sheen": [("sweat catching the key as hard speculars on her collarbones, chest and thigh",
               "a fine even sheen catching the key along her collarbones, her chest and her thigh"),
              ("her lips glossy and wet", "her lips glossy")],
}


def look_for_skin(look: str, skin: str | None) -> str:
    """The LOOK block with its wet clauses pulled out when the skin is dry."""
    text = LOOK[look]
    for old, new in (LOOK_SKIN_EDITS.get(skin) or []):
        text = text.replace(old, new)
    return text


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
          foot_view: str | None = None, legs: bool = False, brief: bool = False, enforce: bool = True,
          fabric: str | None = None,
          skin: str | None = None,
          cling: str = "dry", cloth_state: str = "worn", anchors: list[str] | str | None = None,
          pov: str = "level", flash: str = "none", pantsu: str = "none",
          acting: list[str] | str | None = None, fetishes: list[str] | str | None = None,
          leg_ledger: bool = False, set_ref: bool = False, leg_guard: str = "negation",
          priority: str = "feet", **slots) -> dict:
    if skin is not None and skin not in SKIN:
        raise KeyError(f"unknown skin {skin!r}; try {sorted(SKIN)}")
    for name, table, key in (("wardrobe", WARDROBE, wardrobe), ("heat", HEAT, heat),
                             ("look", LOOK, look),
                             ("pose", {**posekit.PRESETS, **posekit.WRITTEN}, pose),
                             ("camera", {"below": 1, "level": 1, "above": 1}, camera or "level")):
        if key not in table:
            raise KeyError(f"unknown {name} {key!r}")

    pose_slots: dict = {}
    if scene:
        # a scene owns its own pose and its own chair sentence: she is not glued to the seat, and
        # the chair still has to stand whole in the frame with five castors on it
        pose_out = stagekit.build(scene, mouth="breath" if mouth in ("open", "open_breath") else "open")
        # off the chair the layout has less to say: the chair sentence already carries the castors
        layout = (("LAYOUT: flat chroma-key green, nothing on it; " if compact else
                   "LAYOUT: the room is a flat chroma-key green with nothing on it; ") +
                  pose_out["chair"] + "; green at both "
                  "sides of her, nothing else on the floor.")
    elif pose in posekit.WRITTEN:
        # s21g: a written pose (standing, perch, hip on the armrest, lying on the seat) is one finished
        # sentence. It has no slots to override — an override on it would be a second pose — so the
        # camera and the slot flags are refused out loud instead of being quietly dropped.
        for flag, value in (("camera", camera), ("mouth", mouth), ("arms", arms), ("weight", weight),
                            ("slots", slots or None)):
            if value:
                raise KeyError(f"pose {pose!r} is written whole; {flag} would be a second pose")
        pose_out = posekit.build(support=pose)
        pose_slots = {}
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
    # a device that needs a limb position the pose has already spent is dropped here, before the
    # budget, so the prompt never asks for two shapes of the same leg (see tropes.POSE_CONFLICTS)
    kept, conflicts = tropes.reconcile(picked["picked"], pose_slots)
    if conflicts:
        picked["picked"] = kept
        picked["dropped"] = list(picked["dropped"]) + conflicts
        picked["chars"] = len(tropes.block(kept))
    if not scene and pose_slots:
        # a device that owns a slot writes it into the pose before the pose is built, so the two
        # blocks cannot disagree; the command line still wins
        for name in picked["picked"]:
            for slot, value in tropes.DEVICE_SLOTS.get(name, {}).items():
                if slot in slots:
                    continue
                if slot == "arms" and arms:
                    continue
                pose_slots[slot] = value
        pose_out = posekit.build(**pose_slots)
        layout = LAYOUT_COMPACT if compact else LAYOUT
    elif not scene:
        # a written pose has no slots: it was built above, and the chair sentence still applies. A
        # device that wants to own a slot has nothing to write into, so it is dropped here rather
        # than shipped as a sentence that contradicts the pose it sits next to.
        movable = [d for d in picked["picked"] if tropes.DEVICE_SLOTS.get(d)]
        if movable:
            picked["picked"] = [d for d in picked["picked"] if d not in movable]
            picked["dropped"] = list(picked["dropped"]) + movable
            picked["chars"] = len(tropes.block(picked["picked"]))
        layout = LAYOUT_COMPACT if compact else LAYOUT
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
    if priority not in ("feet", "heat"):
        raise KeyError(f"unknown priority {priority!r}; try ('feet', 'heat')")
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
            return HEAT[heat] if skin is None else SKIN_BASE.format(SKIN[skin])
        body = HEAT[heat] if skin is None else SKIN_BASE.format(SKIN[skin])
        sentences = [x.strip() for x in body.split(". ") if x.strip()]
        return ". ".join(sentences[:2]).rstrip(".") + "."

    anatomy_text = ANATOMY_BRIEF if brief else ANATOMY
    # the count line follows the guard it is paired with: shipping the positive ledger next to
    # "no second pair of feet" would leave the negative half of the experiment in the prompt
    if leg_guard == "count":
        count_text = COUNT_BRIEF_COUNT
    else:
        count_text = COUNT_BRIEF if brief else (COUNT_COMPACT if compact else COUNT)
    if wardrobe in SHOED:
        # one shoe per foot, and nothing left standing on the floor: the fault this guards against is
        # a spare pair of pumps beside the chair, which reads as a third foot at a glance
        count_text = count_text.replace("no shoes", "one shoe on each foot, no spare pair of shoes")

    def ecchi_for(block: str) -> str:
        """The device block as this wardrobe can carry it.

        s21i: the bare-blouse outfit has no swimsuit in it, so a device that bites into one ("the edge
        of the suit biting into the flesh at her hip") is a sentence about a garment the frame does not
        contain. The pressure moves to the waistband of the skirt. Applied here, at render, because the
        budget ladder rebuilds the device block every time it spends one.
        """
        if wardrobe == "office_siren_bare":
            return block.replace("the edge of the suit", "the waistband of the skirt")
        # s21o: `hip_cut` writes about a swimsuit leg, and every siren wardrobe below `_bare` is a
        # skirt with nothing above it — a device that names a garment the frame does not contain is a
        # sentence the renderer has to invent a swimsuit to obey.
        if wardrobe in ("office_siren_mini", "office_siren_sheer", "office_siren_fishnet",
                        "office_siren_barefoot", "office_siren_strip", "office_siren_off",
                        "office_siren_cape", "office_siren_off2"):
            return block.replace("the leg of the suit", "the hem of the skirt")
        return block

    # the style the render starts from: full by default, tight when the caller already asked for the
    # brief tier — a build that has given up the long FACE has no room to also carry the long STYLE
    style_text = STYLE_TIGHT if brief else STYLE

    def render(block: str) -> str:
        # s18: a *set* is one frame plus cells that change one thing. The cell is only comparable if
        # the renderer is told to keep the camera and the chair of the frame it is a cell of, so a
        # set cell carries the base frame as reference 2 instead of re-deriving the pose from words.
        opening = OPENING[:-1] + (", and hold it to the same camera and the same chair as "
                                  "reference 2." if set_ref else ".")
        parts = [("OPENING", opening), ("FORMAT", FORMAT), ("STYLE", style_text)] + ([("TAGS", tag_line)] if tag_line else []) + [
                 ("LAYOUT", layout), ("BODY", BODY_VARIANTS[body]),
                 ("FACE", face), ("OUTFIT", outfit)] + ([("CLOTH", cloth_text)] if cloth_text else []) + [
                 ("POSE", pose_out["text"].rstrip())] + ([("ANCHOR", anchor_text)] if anchor_text else []) + \
                ([(part.split(":", 1)[0], part) for part in tease_text.split("\n\n")] if tease_text else []) + \
                ([("TWO LEGS", ledger_text)] if ledger_text else []) + \
                ([("ACTING", acting_text)] if acting_text else []) + \
                ([("FETISH", fetish_text)] if fetish_text else []) + [
                 ("LOOK", look_for_skin(look, skin))] + ([("LEGS", feetlib.legs())] if legs else []) + \
                ([("FEET", feetlib.block(foot_view))] if foot_view else []) + ([("ECCHI", ecchi_for(block))] if block else []) + [
                 ("ANATOMY", anatomy_text),
                 ("COUNT", count_text),
                 ("BACKGROUND", BACKGROUND_COMPACT if compact else BACKGROUND),
                 ("HEAT", heat_text())]
        # a block that was sacrificed by one of the ladders must leave nothing behind: an empty
        # "ANATOMY: " line is a label the renderer reads as an instruction with no content
        return "\n\n".join(clean(name, body) for name, body in parts if body and body.strip())

    text = render(ecchi)

    # s20: the sacrifice ladder is a statement about what the frame is *for*, and until now there was
    # only one ladder — the foot one — because every round was a foot round. A heat round cannot use
    # it: three ECCHI devices were dropped for the cloud limit on every candidate built with the foot
    # ladder, and the devices are the axis this round is buying. So the ladder is a parameter.
    #   feet  the s15-s19 order: the general leg sentence goes first, the foot block last
    #   heat  the ledger goes first (s19 measured that it does not prevent the fourth leg), then the
    #         general leg sentence, then the fabric block, then the anatomy duplicate — the devices
    #         come last and therefore survive
    # Both ladders keep the foot block and the key background until nothing else is left, because
    # those two are visible faults; everything a ladder trades away is a sentence, not a drawing.
    # the heat ladder spends its characters on the devices, so it gives up, in order: the fabric
    # block (craft, and this round buys heat), the general leg sentence, the ledger (s19 measured
    # that it does not prevent the fourth leg), and only after the devices are spent, the anatomy
    # duplicate — COUNT stays because a frame that comes back with four limbs costs a slot, not
    # characters, and that trade is always worth 108 of them
    def lever(name: str) -> bool:
        nonlocal legs, cloth_text, ledger_text, anatomy_text, style_text, look
        if name == "ledger" and ledger_text:
            ledger_text = ""
        elif name == "legs" and legs:
            legs = False
        elif name == "cloth" and cloth_text:
            cloth_text = ""
        elif name == "anatomy" and anatomy_text:
            anatomy_text = ""
        else:
            return False
        return True

    # One ordered plan per priority, applied until the prompt fits. A plan is a list of actions:
    # "device" gives back the last ECCHI device, anything else names a block.
    #
    #   feet  s15-s19: the general leg sentence first, the devices next, and the blocks that are the
    #         subject of a foot round last — the foot block goes last of all, because a cropped foot
    #         is a visible fault.
    #   heat  s20: the fabric block first (craft, and this round buys heat), the general leg sentence
    #         next, and the ledger third — s19 measured that the ledger does not prevent a fourth leg,
    #         so it is the cheapest 240 characters in the prompt. The devices come before the anatomy
    #         duplicate, which means a heat round keeps its ECCHI beats and gives up the guard instead.
    #         COUNT is never traded: a frame with four limbs costs a slot, not characters.
    PLAN = {
        "feet": ["legs", "style", "look", "style_off", "device", "device", "device", "anchor", "acting",
                 "fetish", "cloth", "tease", "ledger", "foot_view"],
        "heat": ["style", "look", "style_off", "cloth", "fetish", "ledger", "legs", "anatomy",
                 "device", "device", "device", "device",
                 "anchor", "acting", "tease", "foot_view"],
    }

    def spend(act: str) -> bool:
        nonlocal legs, cloth_text, ledger_text, anatomy_text, anchor_text, acting_text
        nonlocal style_text, look
        nonlocal fetish_text, tease_text, foot_view, ecchi
        if act == "device":
            if not picked["picked"]:
                return False
            name = picked["picked"].pop()
            picked["dropped"].append((name, "cloud limit"))
            picked["chars"] -= len(tropes.DEVICES[name]["text"]) + 2
            ecchi = tropes.block(picked["picked"])
            return True
        if act == "style":
            if style_text is not STYLE:
                return False
            style_text = STYLE_TIGHT
        elif act == "style_off":
            if not style_text:
                return False
            style_text = ""
        elif act == "look":
            if look == "juicy":
                return False
            look = "juicy"
        elif act == "legs":
            if not legs:
                return False
            legs = False
        elif act == "cloth":
            if not cloth_text:
                return False
            cloth_text = ""
        elif act == "ledger":
            if not ledger_text:
                return False
            ledger_text = ""
        elif act == "anatomy":
            if not anatomy_text:
                return False
            anatomy_text = ""
        elif act == "anchor":
            if not anchor_text:
                return False
            anchor_text = ""
        elif act == "acting":
            if not acting_text:
                return False
            acting_text = ""
        elif act == "fetish":
            if not fetish_text:
                return False
            fetish_text = ""
        elif act == "tease":
            if not tease_text:
                return False
            tease_text = ""
        elif act == "foot_view":
            if not foot_view:
                return False
            foot_view = None
        else:
            return False
        return True

    for act in PLAN[priority]:
        if len(text) <= CLOUD_MAX or not enforce:
            break
        before = len(text)
        if spend(act):
            text = render(ecchi)
            import os
            if os.environ.get("RECIPE_DEBUG"):
                print(f"  spend {act}: {before} -> {len(text)}")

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
    ap.add_argument("--pose", default="knees_up_open",
                    choices=sorted({**posekit.PRESETS, **posekit.WRITTEN}),
                    help="a slot preset, or a written pose: standing, perch, hip on the armrest, lying")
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
    ap.add_argument("--skin", default=None, choices=sorted(SKIN),
                    help="dry / sheen / sweat / soaked — the skin, apart from the cloth")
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
    ap.add_argument("--no-limit", action="store_false", dest="enforce",
                    help="build the prompt the tier says, without the budget ladder — for comparing "
                         "two tiers or inspecting an over-limit build")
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
        print("written: ", ", ".join(sorted(posekit.WRITTEN)))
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
                skin=args.skin, cling=args.cling, cloth_state=args.cloth_state, anchors=args.anchors,
                brief=args.brief, enforce=args.enforce, pov=args.pov, flash=args.flash, pantsu=args.pantsu,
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

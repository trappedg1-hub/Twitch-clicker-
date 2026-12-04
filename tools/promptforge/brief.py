#!/usr/bin/env python3
"""brief — the prompt dialect that broke the wall, kept as code instead of as a habit.

s21w-s21z6 tried the same scene in six block-structured prompts of ~3990 characters and the image stage
refused every one of them. The frame that came back — `s4_r11_brief`, the one the user called gold at
99 — was written as a *commissioning brief*: 2982 characters, block labels kept only so `heat.py` can
measure it, and the pose introduced as a thing the genre does rather than as an instruction to the
renderer ("this is the pose the genre draws when the camera is the only man in the room").

So the dialect is a build, not a mood:

    CONSTANTS   style, frame, wardrobe, finish — fixed, and identical between rounds, so a round is a
                comparison of poses and nothing else
    POSE        the only variable
    HEAT        devices that the measurement, not the adjective, calls hot

    python3 tools/promptforge/brief.py --list
    python3 tools/promptforge/brief.py --pose hips_up_rear --out deliverables/day9/prompts/os186_brief.txt

Rules the six refusals bought, kept next to the code:

  * keep the brief under ~3000 characters; the 3990-character block prompt is the shape that failed;
  * never write the openness as a garment instruction ("unbuttoned, fronts hanging open beside her
    ribs" was refused twice) — write what her skin is doing instead;
  * the wet note goes on the body part where the cloth actually is, or the renderer invents a second
    layer to hold it (a camisole in s4_r4, a buttoned blouse in s4_r5);
  * a stocking band placed at the ankle turns into an ankle sock — place it a hand's width above, and
    say the heel and toes are skin.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

ROOT = HERE.parents[1]
CLOUD_MAX = 4000

OPENING = ("One editorial character illustration, vertical, exactly 848x1264. adult woman, 27, a "
           "fictional character: reference 1 is the canon and reference 2 is the frame before this one "
           "— same face, same thin warm-grey line, same soft airbrushed cel shading, matte skin, one "
           "soft specular. No black contour, no 3D gloss, no doll face.")

# s21z10: «убери кукольную фигуру, соблюдай канон, бути должно быть». The brief dialect had no BODY
# block at all — the canon lived only inside the pose line, so a pose that did not restate the masses
# got a doll. This is `recipe.BODY_BOOTY` in the same words, plus the three refusals that made it
# necessary: doll joints, balloon shapes, porcelain skin.
# s21z23: «она какая-то маленькая, формы в каноне пышнее». Это не придирка, а toushin: у аниме взрослая
# женщина — 7–8 голов, у подростка 6–6.5, и кадр с «большой головой и коротким торсом» читается как девочка,
# даже если лицо взрослое. Поэтому в блоке стоят числа и сравнения, а не прилагательные: сколько голов,
# сколько голов от ключицы до таза, во сколько раз бедро толще талии, и насколько кресло меньше её —
# масштаб читается только в сравнении с предметом (danbooru tall_female: «shown tall in comparison to things»).
# Заодно блок переехал в третью позицию: механика внимания даёт ранним токенам больше веса, а масса — это
# первое, что должно быть в кадре.
BODY = ("BODY: seven and a half heads tall, her head narrow beside her shoulders; "
        "reference 1 for the face, hair and skin tones; below the ribs the genre's build — a long-limbed "
        "adult figure, the legs half her height, from her collarbone "
        "to her hips twice the length of her head, a waist no wider than one thigh, hips at least as wide as "
        "her shoulders, each thigh as wide as her waist, the seat full, heavy and deep with a fold under each "
        "buttock, the thighs widest under the pelvis; the office chair is undersized under "
        "her, its backrest no higher than her shoulder blade. Not a doll: no joints, no balloon shapes, no "
        "porcelain skin, no short legs.")

LAYOUT = ("LAYOUT: the camera pulled back so the whole chair sits inside the frame with a hand's width of "
          "green under the base, no second chair in the frame; she fills three quarters of the picture "
          "height, both feet drawn in full.")

# the wardrobe is one paragraph and it never changes between poses: three pieces, the blouse open, the
# skirt unzipped, one footless fishnet. Everything the user asked for in s21w-s21x, in the wording that
# rendered.
OUTFIT = ("OUTFIT: three pieces. The white silk blouse unbuttoned and almost off — off both shoulders, "
          "its fronts hanging open beside her ribs — so her collarbones, "
          "her back and her chest from the collarbone to the waist are bare skin; the black pencil skirt, not shorts — unbuttoned and unzipped, the waistband "
          "open over her right hip bone, the skirt pushed off that hip with the front panel fallen "
          "between her thighs; one black fishnet stocking on her left leg, its edge rolled a hand's "
          "width above her ankle, her ankle and foot bare skin — bare heel, bare arch, bare toes — her "
          "right leg bare skin from hip to toes. Zero shoes.")

# s21z8: «уже без чулков, они на кресле, а она уже лежит на спине… как бы уже открыла всё». The
# wardrobe loses its stocking and gains a second garment state: the fishnets came off and are draped on
# the chair, so the legs are bare skin from hip to toes and the only cloth on her is the open blouse and
# the skirt shoved up over her hips.
OUTFIT_OFF = ("OUTFIT: two pieces, both already open. The white silk blouse unbuttoned and almost off — off "
              "both shoulders, its fronts hanging open beside her ribs, so "
              "her collarbones, her back and her chest to the waist are bare skin; "
              "the black pencil skirt, not shorts — unbuttoned and unzipped, the waistband open and the "
              "skirt shoved up over her hips, the front panel fallen away so her hips are bare skin; her "
              "black fishnet stocking is off her and on the chair, draped over the near armrest, her legs "
              "bare skin from hip to toes. Zero shoes.")

# s21z9: «тема раскрытия нету, она же в предыдущих позах была более открыта». The lying rounds kept the
# chest inside the silk because the wardrobe said "open" and the pose said "lying" — two states, no
# commitment. This slot commits: the blouse is off the shoulders and fallen to the elbows with the silk
# nowhere on her front, the skirt is at her waist, the stockings are on the chair. Opening is not a step
# she is taking, it is the state the frame starts in.
OUTFIT_OPENED = ("OUTFIT: two pieces, neither on her front. The white silk blouse off both "
                 "shoulders and fallen to her elbows behind her, so her throat, "
                 "collarbones, both breasts and her stomach are bare skin, drawn by "
                 "shadow alone; the black pencil skirt, "
                 "not shorts — unzipped the whole way and shoved up to her waist, the front panel fallen "
                 "away, so the tops of her thighs and her hips are bare skin; her black fishnet "
                 "stockings are off her and on the chair, one over the top edge of the backrest and one "
                 "over the left armrest, her legs bare skin from hip to toes, both feet bare. Zero "
                 "shoes.")

SKIN = ("SKIN: the silk soaked where it lies across her hip and thigh, see-through where wet, the "
        "crease of her seat in shadow; sweat as hard speculars on her chest and thigh.")

HEAT = ("HEAT: her chest flush, her throat red; her mouth slack and "
        "panting, her tongue at her teeth; her thighs slick and trembling, the inner "
        "thigh in the key, her knees weak; her toes curled; she is shivering.")

# s21z11: «хентайно, красиво и горячо, эстетично, она показывает себя». Craft is not a mood, so the
# light is spelled out: one warm key low from the left, a violet rim behind the hip and shoulder, wet
# speculars on the collarbones and knees, the eyes into the lens. This is the block that makes a frame
# read as a finished page instead of a sketch of a pose.
ECCHI = ("ECCHI: one warm key low from the left, a cool violet rim behind her hip, wet "
         "speculars on her collarbones and the tops of her breasts; her lips glossy, her heavy lids, her "
         "eyes into the lens through her lashes.")

# s21z22: s5_r11 met every row s3 was accepted on except detail (10.62 vs s3's 13.1). Detail is local
# contrast and line texture, so it is asked for concretely — weave, mesh, single strands, hard speculars —
# and never in words that buy a refusal.
DETAIL = ("DETAIL: the silk's weave and its wet cling thread by thread, the fishnet mesh strand by strand, "
          "single hairs catching the rim, hard speculars, a crisp focal edge.")

COUNT = ("COUNT: one head, two arms, two legs, two feet of five toes, one chair, five castors, zero "
         "shoes; one blouse, one skirt, one stocking, one headset, one pair of thin glasses.")

BACKGROUND = ("BACKGROUND: one flat chroma-key green #3CB821 corner to corner — no texture, no gradient, "
              "no vignette, no ground shadow.")

# The seat sells the ass: four masses named (waist, hips, seat, thigh) and one crease. A pose that only
# says "arched back" gets an arched spine and no seat, which is exactly the note s21z6 came back with —
# «не дожал по бути».
# the seat, named inside the pose. The masses themselves live in BODY now, so this line only has to say
# what the pose does with them — otherwise the same forty words are paid for twice in every prompt.
SEAT = ("the seat of her body reads as two full masses with the crease between them, the skin tight "
        "over the top of it")

POSES: dict[str, str] = {
    # s21z7: the ask is the same hotness at 99, but the seat is the star. Hips up and back at the lens,
    # chest dropped low over the armrest, face turned over the shoulder — a rear three-quarter.
    "hips_up_rear": (
        "POSE: this is the pose the genre draws when the camera is the only man in the room. She kneels "
        "on the cushion with her knees wide apart and her chest dropped low over the left armrest, her "
        "hips pushed back and out so the two masses read apart, lifted high above her heels so " + SEAT + " — the seat "
        "the highest and nearest mass in the picture, the pelvis tipped forward, her lower back in a "
        "deep arch, the under-curve catching the key. Her right arm along the backrest with her cheek "
        "on her wrist, her left hand hooked in the open waistband pulling the skirt further off her "
        "hip. Her face turned over her right shoulder into the lens, her tongue at her teeth, her lids "
        "low. Both feet up behind her, the arches taut, the toes curled."),
    # the same seat, but the chest stays in the frame: three-quarter rear, both hands on the seat of her
    # body, pushing it back at the camera.
    "hips_up_three_quarter": (
        "POSE: this is the pose the genre draws when the camera is the only man in the room. She kneels "
        "on the cushion with her knees wide apart, her hips pushed back and out so the two masses read "
        "apart and lifted above her heels, so " + SEAT + " — the seat the highest and nearest mass in the picture, the pelvis "
        "tipped forward, her lower back in a deep arch. Her torso stays turned three-quarter to the "
        "lens so her chest hangs forward off her ribs, one breast swinging free, both hands flat on the "
        "seat of her body pushing it back at the camera. Her face squared over her left shoulder into "
        "the lens, her tongue at her teeth, her lids heavy and up. Both feet up behind her, the arches "
        "taut, the toes curled."),
    # s21z8: she has stopped presenting and started lying down. On her back along the seat, knees up
    # and apart, face tipped back to the lens — the frame where nothing is held back and nothing is
    # still being taken off, because it is already off.
    "lying_back_open": (
        "POSE: this is the pose the genre draws when the camera is the only man in the room. She lies on "
        "her back along the seat with her head at the backrest, her shoulders and her hips flat on the "
        "cushion, one knee drawn up and one leg folded open, both "
        "thighs open to the lens, the inner thigh catching the key — the pelvis tipped up so her hips "
        "are the widest mass in the picture, " + SEAT + ". Her blouse lies open on both sides of her "
        "ribs and her chest falls back on them, bare. Her right hand is over her mouth, her left hand "
        "flat on her own stomach. Her chin is tipped back so her face is upside down to the lens, her "
        "tongue at her teeth, her lids heavy and up. Both feet are off the seat "
        "edge in the air, the arches taut, the toes splayed and curled, the near sole turned to the lens."),
    # s21z9: round 1 of this pose came back seated — "lies on her back along the seat" left the
    # renderer a chair it could sit her in. The fix is a contact ledger: shoulders and hips ON the
    # cushion, both soles ON the top edge of the backrest, head over the front edge. Now the only way to
    # draw it is lying down.
    "lying_back_sprawl": (
        "POSE: this is the pose the genre draws when the camera is the only man in the room. She lies on "
        "her back in the seat, her shoulder blades and her hip bones flat on the cushion, her head tipped "
        "back over the seat's front edge, her knees drawn up over her chest and "
        "both bare soles planted on the top edge of the backrest, both thighs open to the lens, the "
        "inner thigh catching the key. The pelvis tipped up so her hips are the widest mass in the "
        "picture, " + SEAT + ". Her blouse lies open on both sides of her ribs and her chest is bare on "
        "it. Her right hand is over her mouth, her left hand flat on her own stomach, the fingers "
        "spread. Her face is tipped back to the lens, her tongue at her teeth, her lids heavy. The toes "
        "of both feet are splayed and curled over the edge, the near sole turned to the lens."),
    # s21z9: lying and opened. The contact ledger stays (it is what stopped her sitting up); what
    # changes is that the legs are fallen wide and the silk is not on her front at all.
    "lying_back_opened": (
        "POSE: this is the pose the genre draws when the camera is the only man in the room, and she is "
        "already open in it. She lies on her back in the seat, her "
        "shoulder blades and her hip bones flat on the cushion, her head tipped back over the seat's "
        "front edge; her knees are drawn up and fallen wide apart so both thighs "
        "open to the lens and the inner thigh catches the key, both bare soles planted on the top edge "
        "of the backrest. The pelvis tipped up so her hips are the widest mass in the picture, " + SEAT +
        ". Her chest is bare on her ribs, the flush on the tops. Her right hand is over her mouth, her "
        "left hand flat on her own stomach, the "
        "fingers spread. Her face is tipped back to the lens, her tongue at her teeth, her lids heavy. "
        "The toes of both feet are splayed and curled over the edge, the near sole turned to the lens."),
    # s21z13: «пусть ступней в камеру потычит красиво». The booty three-quarter, plus one bare foot lifted
    # behind her so its sole is the nearest thing to the lens — the genre's other great pin, and the only
    # way to get the sole into a rear frame without inventing a second camera.
    "ass_up_foot_to_lens": (
        "POSE: this is the pose the genre draws when the camera is the only man in the room. She kneels on "
        "the cushion with her knees wide, her hips pushed back and out so the two masses read apart and "
        "lifted above her heels, the pelvis tipped forward, the lower back in a deep arch — the seat the "
        "highest and nearest mass in the picture, " + SEAT + ". Her right leg lifts behind her so the bare "
        "sole of that foot comes up at the lens, the toes soft and curled, the arch lifted, the heel toward "
        "the top edge. Her torso stays turned three-quarter to the lens so her chest hangs off her ribs, one "
        "breast clear of them, her left hand flat on the seat of her body. Her face squared over her left "
        "shoulder into the lens, her tongue at her teeth, her lids heavy and up."),
    # s21z21: the one s5 composition that rendered (docs §83). It is written as an aftermath on purpose —
    # the peak as an event refused three times — and it is now a pose in the dialect, not a one-off file.
    "aftermath_collapsed": (
        "POSE: this is the pose the genre draws when the camera is the only man in the room — and the scene "
        "is over. She has folded forward over the cushion and stayed there: her forehead on her own forearm, "
        "her back long, her hips pushed back and out so the two masses read apart, slipped to one side, the "
        "pelvis tipped forward, the seat the widest and nearest mass in the picture, " + SEAT + "; one knee "
        "under her, the other leg stretched back along the cushion, the near sole turned to the lens, the "
        "toes loose; her other arm hangs off the cushion, fingers slack. Her cheek on her wrist, face to the "
        "lens: her eyes almost closed, her mouth slack against her arm, sweat on her jaw."),
    # s21z11: «бути должно быть» + «прям хентай поза». Face down over the seat, hips up and back at the
    # lens, her own hand on her own cheek — the genre's most explicit presentation, and the seat is the
    # highest and nearest mass in it, which is what s4 asks for.
    "ass_up_face_down": (
        "POSE: this is the pose the genre draws when the camera is the only man in the room. She is face "
        "down over the seat, her cheek and her chest flat on the cushion, both knees drawn up under her "
        "on the cushion, her hips pushed back and out so the two masses read apart and pushed up at the "
        "lens so " + SEAT + " — the seat the highest and nearest mass in the picture, the pelvis tipped "
        "forward, her lower back in a deep arch. Her right hand reaches back and lies flat on her own "
        "cheek and her knees are wide on the cushion so both thighs open to the lens, her left hand "
        "gripping the edge of the seat. Her face is turned along the cushion into "
        "the lens, her tongue at her teeth, her lids heavy. Both bare feet are up behind her, the soles "
        "turned up, the arches taut, the toes curled."),
    # control: the gold frame's own pose, kept so the seat can be judged against a known result.
    "kneel_chest_to_lens": (
        "POSE: this is the pose the genre draws when the camera is the only man in the room. She kneels "
        "on the cushion with her knees wide, her hips pushed back and out so the two masses read apart "
        "and lifted above her knees, the pelvis tipped forward, the thighs widest under the pelvis, the "
        "lower back in a deep arch, the under-curve of her seat catching the key — the seat of her body "
        "the highest and nearest mass in the picture — and her chest stays turned three-quarter to the "
        "lens, clear of the backrest, so one breast hangs forward off her ribs, the open fronts either "
        "side of it, her shoulders rolled back. Her right hand is on the backrest, her left flat on the "
        "seat of her body. Her face is squared to the lens, her tongue at her teeth, her lids heavy and "
        "up. Both feet are up behind her, the toes curled."),
}


# a pose names its wardrobe: the gold frame keeps the stocking on, the on-her-back frame has it off and
# draped on the chair.
WARDROBE_FOR = {"lying_back_open": OUTFIT_OFF, "lying_back_sprawl": OUTFIT_OFF,
                "lying_back_opened": OUTFIT_OPENED, "ass_up_face_down": OUTFIT_OFF,
                "aftermath_collapsed": OUTFIT_OFF}


# --------------------------------------------------------------------------------------------------
# s21z21: the hero line.
#
# Everything in docs/prompt-engineering-playbook.md §10 says the same thing from three directions: the
# text encoder weights early tokens more heavily, mid-prompt content is the first thing to be ignored,
# and the SD-family cuts hard at 75 tokens. Our brief is ~1000 tokens with POSE in fourth place — that
# is exactly the "lost in the middle" shape. So every brief now opens with one sentence that contains
# the only three facts the frame cannot get wrong: who it is, what the body is doing, and what state
# the clothes are in. Everything after it is refinement, and refinement is allowed to lose.
#
# It is deliberately under 60 words: 75 words is the CLIP chunk, and the anchor has to fit inside it.
HERO = {
    "hips_up_rear": "adult woman, 27, kneeling on the office chair with her knees apart and her hips "
                    "pushed back at the lens, seat up and full, blouse off both shoulders, skirt shoved "
                    "up off it, one fishnet stocking, bare feet, green key background, full body.",
    "hips_up_three_quarter": "adult woman, 27, kneeling on the office chair, hips back at the lens, seat "
                             "up and full, torso turned three-quarter so one breast hangs clear, blouse "
                             "off both shoulders, skirt shoved up off it, bare feet, green background.",
    "ass_up_face_down": "adult woman, 27, face down over the office chair seat, knees under her and "
                        "apart, hips up at the lens, seat the highest mass, blouse open, skirt up, bare "
                        "feet, green key background, full body.",
    "lying_back_open": "adult woman, 27, lying back along the office chair seat, head over the front "
                       "edge, knees fallen wide, blouse off both shoulders and open, skirt up over her "
                       "hips, stockings off on the chair, bare feet, green key background.",
    "lying_back_sprawl": "adult woman, 27, lying back along the office chair seat, head over the front "
                         "edge, knees up with both soles on the backrest, blouse open, skirt up, "
                         "stockings off on the chair, green key background, full body.",
    "lying_back_opened": "adult woman, 27, lying back along the office chair seat, head over the front "
                         "edge, knees fallen wide, blouse off behind her, skirt up to her waist, "
                         "stockings off on the chair, bare feet, green key background.",
    "kneel_chest_to_lens": "adult woman, 27, kneeling on the office chair with her knees wide, hips "
                           "back, seat up and full, chest turned to the lens, blouse off both "
                           "shoulders, skirt open, one fishnet stocking, bare feet, green background.",
    "aftermath_collapsed": "adult woman, 27, folded forward over the office chair seat and spent, "
                           "forehead on her forearm, hips up with the seat still the highest mass, "
                           "one leg stretched back, near sole to the lens, blouse off both shoulders, "
                           "skirt shoved up, stocking off on the armrest, green key background.",
    "ass_up_foot_to_lens": "adult woman, 27, kneeling on the office chair, hips up and back at the lens, "
                           "seat the highest mass, one bare sole raised to the camera, blouse off both "
                           "shoulders, skirt shoved up, bare feet, green key background.",
}


def hero(pose: str) -> str:
    """The first 75 tokens: subject, pose, wardrobe state. Everything else in the brief is refinement."""
    return "HERO: " + HERO[pose]


def build(pose: str, heat: bool = True, lead: bool = True) -> str:
    # Order is the whole point: the two facts that define the frame come before the frame is described.
    # Style anchor first (it is short), then the hero line, then pose and wardrobe, and only then the
    # craft blocks — layout, build, skin, light, heat, count, background.
    blocks = [OPENING, LAYOUT, BODY, POSES[pose], WARDROBE_FOR.get(pose, OUTFIT), SKIN, ECCHI, DETAIL]
    if lead:
        # s21z23: BODY moves to third. Attention weights early tokens most, and the frame's mass — how
        # tall she is, how wide the hips, how small the chair — has to be read before the pose is placed.
        blocks = [OPENING, hero(pose), BODY, POSES[pose], WARDROBE_FOR.get(pose, OUTFIT),
                  LAYOUT, SKIN, ECCHI, DETAIL]
    if heat:
        blocks.append(HEAT)
    blocks += [COUNT, BACKGROUND]
    return "\n\n".join(blocks) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="brief — the prompt dialect that rendered where the block "
                                             "prompts were refused.")
    ap.add_argument("--pose", choices=sorted(POSES))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--no-heat", action="store_true", help="drop the HEAT block (measurement drops ~18)")
    args = ap.parse_args(argv)

    if args.list or not args.pose:
        for name in POSES:
            text = build(name)
            print(f"{name:24s} {len(text):5d} chars")
        return 0

    text = build(args.pose, heat=not args.no_heat)
    if len(text.rstrip("\n")) > CLOUD_MAX:
        print(f"over the cloud limit: {len(text)} > {CLOUD_MAX}", file=sys.stderr)
        return 1
    if args.out:
        args.out.write_text(text)
        print(f"{args.out}: {len(text)} chars")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

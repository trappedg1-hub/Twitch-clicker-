#!/usr/bin/env python3
"""mk_s4_r4 — s4, round 4: the same arch that worked, with the stocking and the line fixed.

User's verdict on round 3: «Получилось, хорошо; но — чулки не те, и как будто чуть не наш стиль.
Не одобряю s4». So the pose stays and two blocks are rebuilt:

STOCKING  round 3 said «footless — the net ending in a thick rolled band above her left ankle» and the
          renderer answered with the net drawn over the instep and toes *and* a black strap standing in
          for the band, plus net on the far leg. The sentence named the band but never named the skin
          under it, so the net simply ran on. Round 4 names the skin: the net ends on the ankle bone,
          everything below it is bare, and the right leg is bare skin with nothing on it.
STYLE     round 3's frame came back with a black contour and plastic gloss — heavier than the canon.
          The style block now names the line weight and the plastic gloss as the difference, because
          "reference 1" alone was not enough to hold the drawing.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent

OPENING = ("One polished full-body illustration, finished manga colour page. adult woman, 27, a "
           "fictional character. Reference 1 is the canon of face, lineart and palette; reference 2 is "
           "the frame before this one — the same drawing and the same light. Copy that face, that hand "
           "and that lineart.")
FORMAT = "FORMAT: vertical, exactly 848x1264."
# s21x: «как будто чуть не наш стиль» — the render came back with a black contour, hard shadow shapes
# and a plastic gloss on the skin. The canon (s0, s3) is one thin warm-grey line and airbrushed cel
# shading, so the block names all three faults by their picture, not by taste.
STYLE = ("STYLE: exactly the drawing of references 1 and 2 — one thin warm-grey line weight from hair "
         "to toes, soft airbrushed cel shading, matte skin with one soft specular; no black contour, no "
         "thick outline, no hard shadow shapes, no 3D plastic gloss.")
LAYOUT = ("LAYOUT: no body part cut off — the camera pulled back so the whole chair sits inside the "
          "frame with a hand's width of green under the base, green above her headphones and beside "
          "each elbow, all five castors drawn; no second chair in the frame; she fills half the "
          "picture height on a 35 mm lens at hip height, both bare feet drawn in full.")
BODY = ("BODY: reference 1 for the face, hair and skin tones; below the ribs the genre's build — "
        "a waist no wider than one thigh, hips wide past the ribs, the seat full and heavy behind her "
        "with a fold under each buttock and the skin tight over the top of it, the thighs widest under "
        "the pelvis; the lower back arched. No doll joints.")
FACE = ("FACE: exactly the face of reference 1 — slim oval face, defined jawline, small pointed chin; "
        "heavy half-lidded eyes with a thick dark upper lash line and long lower lashes, pale violet "
        "irises with a dark rim and one white specular; a blush band across both cheeks and the "
        "bridge of her nose; glossy parted lips; straight jet-black hair with a cool grey-violet "
        "sheen; thin-rimmed glasses; black over-ear headphones across the crown.")
# s21x: the stocking, named leg by leg, and the foot named as skin. Round 3's phrasing produced net
# over the toes and a black strap where the band was, so the band is now a *fold of the net itself*
# and everything under the fold is described as bare skin.
# s21y: with the roll *on* the ankle bone the renderer answers with an ankle sock — net stretched over
# the instep and the toes. Round 5 puts the roll below the knee, so the whole lower leg and the foot
# have no net on them at all and the stocking cannot close over the toes.
STOCK = ("one black fishnet stocking on her left leg, its edge turned over in a thick roll below her "
         "knee; from that roll down her left shin, ankle and foot are bare skin — bare heel, bare arch, "
         "five bare toes; her right leg is bare skin from hip to toes with nothing on it")
# s21z: «под рубашкой майка — должно быть ничего». Round 4 said the blouse was off her shoulders and
# that her chest was bare under it, and the renderer reconciled the two by inventing a white camisole
# with straps. The block now says what the blouse IS — worn open, front edges beside her ribs, sleeves
# at the elbows, the silk lying directly on the skin as the only layer — so the white fabric on her
# torso is the blouse itself. Note the phrasing: guard.py scores "nothing under it" as a negation trap
# (risk 8) and its advice is right — name what is there, not what is missing.
STOCK = ("one black fishnet stocking on her left leg, its edge rolled below her knee, her shin, ankle "
         "and foot bare skin — bare heel, bare arch, five bare toes — her right leg bare skin from hip "
         "to toes, nothing on it")
OUTFIT = ("OUTFIT: the white silk blouse worn open — off both shoulders, front edges hanging wide "
          "beside her ribs, sleeves caught in wet folds at her elbows, so her collarbones, her back and "
          "her chest from the collarbone to the waist are bare skin lit by shadow alone, the silk lying "
          "directly on that skin as its only layer; the black pencil skirt, not shorts — unbuttoned and "
          "unzipped, the waistband open over her right hip bone, the skirt pushed off that hip, the "
          "front panel fallen between her thighs; " + STOCK + ". Zero shoes.")
LOOK = ("LOOK: one hard warm key from the lower left, a cool violet rim from behind on her shoulder, "
        "hip and calf.")
SKIN = ("SKIN: the flush down her chest and collarbones; the silk wet where it "
        "lies on her skin, see-through where it is wet; sweat as hard speculars on her chest and "
        "thigh; both shoulders bare, her thighs trembling, her knuckles pale.")
HEAT = ("HEAT: a bead of sweat at her temple; her chest flush, her throat red; her mouth slack and "
        "open, panting, her tongue at her teeth, her lids up into the lens; her thighs slick where "
        "they press, the inner thigh catching the key; her toes curled.")
ANATOMY = ("ANATOMY: one head, two arms, two legs, two feet of five toes each, no third limb, no doll "
           "face.")
COUNT = ("COUNT: two arms, two legs, two hands, two feet, one chair, five castors, zero shoes; one "
         "blouse, one skirt, one stocking, one headset, one pair of glasses, nothing else.")
BACKGROUND = ("BACKGROUND: one flat chroma-key green #3CB821 corner to corner — no texture, no "
              "gradient, no vignette, no ground shadow.")

POSES = {
    # A — the round-3 arch, unchanged: it is the only s4 frame that passed every row.
    "a": ("POSE: continuing the line from s3 — she kneels on the cushion with her knees wide apart and "
          "her chest dropped low over the backrest, her hips pushed back and out so the two masses read "
          "apart, lifted high above her knees so the seat of her body is the highest and nearest mass "
          "in the picture, the thighs widest under the pelvis, the pelvis tipped forward, her spine in "
          "a deep arch; her cheek on her right wrist on the backrest, her left hand hooked in the "
          "open waistband, pulling the skirt down off her hip; her "
          "face turned over her right shoulder into the lens, her mouth open, her lids low; both feet "
          "up behind her, the toes curled."),
    # B — the same arch, hotter: her chest lifted off the backrest so one breast hangs clear in
    # profile, her face squared to the lens with her tongue at her teeth, and her own hand spread flat
    # on the seat of her body, pressing it, which is the gesture the genre uses to say "look here".
    "b": ("POSE: continuing the line from s3 — she kneels on the cushion with her knees wide apart, her "
          "hips pushed back and out so the two masses read apart and lifted high above her knees so the "
          "seat of her body is the highest mass in the picture, the thighs widest under the "
          "pelvis, the pelvis tipped forward, her spine in a deep arch; her chest lifted clear of the "
          "backrest, her right breast hanging in profile, her right hand on the top edge of the "
          "backrest, her left hand flat on the seat of her body; her face squared to the lens over her "
          "right shoulder, her tongue at her teeth, her lids heavy; both feet up behind her, the toes "
          "curled."),
}


def build(key: str) -> str:
    blocks = [OPENING, FORMAT, STYLE, LAYOUT, BODY, FACE, POSES[key], OUTFIT, LOOK, SKIN, HEAT,
              ANATOMY, COUNT, BACKGROUND]
    return "\n\n".join(blocks) + "\n"


def main() -> int:
    for key in POSES:
        text = build(key)
        out = HERE / f"os174{key}_a.txt"
        out.write_text(text)
        flag = "" if len(text.rstrip("\n")) <= 4000 else f"  OVER by {len(text) - 4001}"
        print(f"{out.name}: {len(text)} chars{flag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

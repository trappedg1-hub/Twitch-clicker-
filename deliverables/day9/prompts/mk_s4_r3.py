#!/usr/bin/env python3
"""mk_s4_r3 — s4, round 3: the shirt almost off, one footless fishnet, the skirt unbuttoned.

s21w ask, in the user's words: «под рубашкой — ничего, позу давай более хентай интересную …
канон тела, канон всего, очень ярко выраженное бути … чулки без ступней, один чулок,
юбка-карандаш расстегнула, рубашка почти сняла».

The blocks below are os170's canon core (BODY_BOOTY, FACE, LOOK, SKIN, HEAT) with two blocks
rewritten — OUTFIT (both shoulders bare, one footless fishnet, skirt unbuttoned the whole way) and
POSE (three separate pose ideas, one file each) — because a round is a comparison of poses, not of
prose. Every prompt also carries the nine `standing`-family clauses of `s3bar.py`, since a candidate
is not shown until all nine rows pass.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent

OPENING = ("One polished full-body illustration, finished manga colour page. adult woman, 27, a "
           "fictional character. Reference 1 is the canon: copy that face, that hand and that lineart.")
FORMAT = "FORMAT: vertical, exactly 848x1264."
STYLE = ("STYLE: exactly reference 1 — thin dark grey lineart, soft airbrushed cel shading, glazed "
         "highlights on shoulders, collarbones, chest and thighs.")
LAYOUT = ("LAYOUT: no body part cut off — the camera pulled back so the whole chair sits inside the "
          "frame with a hand's width of green under the base, green above her headphones and beside "
          "each elbow, all five castors drawn; no second chair in the frame; she fills half the "
          "picture height on a 35 mm lens at her hip height, both bare feet drawn in full.")
BODY = ("BODY: reference 1 for face, hair, lineart and skin tones; below the ribs the genre's build — "
        "a waist no wider than one thigh, hips wide past the ribs, the seat full and heavy behind her "
        "with a fold under each buttock and the skin tight over the top of it, the thighs widest under "
        "the pelvis; the lower back arched. No doll joints.")
FACE = ("FACE: exactly the face of reference 1 — slim oval face, defined jawline, small pointed chin; "
        "heavy half-lidded eyes with a thick dark upper lash line and long lower lashes, pale violet "
        "irises with a dark rim and one white specular; a blush band across both cheeks and the "
        "bridge of her nose; glossy parted lips; straight jet-black hair with a cool grey-violet "
        "sheen; black over-ear headphones across the crown.")
# s21w: the shirt is a memory at her elbows; one stocking, and it has no foot. The net stops in a
# rolled band above the ankle, so heel, arch and toes are bare — «чулки без ступней, один чулок».
OUTFIT = ("OUTFIT: the white silk blouse almost off — off both shoulders and caught in wet folds at "
          "her elbows, so her collarbones and her back are bare and her chest is bare "
          "from the collarbone to the waist where the silk falls away, the skin there lit and drawn by "
          "shadow alone; the black pencil skirt, not shorts — unbuttoned and unzipped the whole way, "
          "the waistband open over her right hip bone and the skirt pushed down off that hip, the front "
          "panel fallen between her thighs, the back creased tight across her seat; thin-rimmed glasses "
          "and black over-ear headphones; black fishnet on her left leg only, footless — the net ending "
          "in a thick rolled band above her left ankle so her heel, arch and toes are bare, her left leg "
          "bare from the knee up, her right leg bare from hip to toes. Zero shoes, zero socks, zero "
          "footwear.")
LOOK = ("LOOK: one hard warm key from the lower left, a cool violet rim from behind on her shoulder, "
        "hip and calf; the skin saturated and glazed on the knuckles and kneecaps.")
SKIN = ("SKIN: the flush come down onto her chest and along the collarbones; the silk wet where it "
        "lies on her skin, see-through where it is wet; sweat as hard speculars on her collarbones, "
        "chest and thigh; both shoulders bare, the band of the stocking digging into her ankle, her "
        "thighs trembling, her knuckles pale.")
HEAT = ("HEAT: a bead of sweat at her temple; her chest flush, her throat red; her mouth slack and "
        "open, panting, her tongue at her teeth, her lids up into the lens; her thighs slick where "
        "they press, the inner thigh catching the key; her toes curled.")
ANATOMY = ("ANATOMY: one head, two arms, two legs, two feet of five toes each, no third limb, no doll "
           "face.")
COUNT = ("COUNT: two arms, two legs, two hands, two feet, one chair, five castors, zero shoes, no "
         "third leg.")
BACKGROUND = ("BACKGROUND: one flat chroma-key green #3CB821 corner to corner — no texture, no "
              "gradient, no vignette, no ground shadow.")

# Three pose ideas. All three: hips the highest, nearest mass; the seat read as two masses; the skirt
# pulled off by her own hand, so the exposure is something she does to herself on camera.
POSES = {
    # A — the arch: chest down, hips up and back at the lens. The classic presentation, seen from
    # behind at hip height, with the face turned over the shoulder so the lens still gets her eyes.
    "A": ("POSE: continuing the line from s3 — she kneels on the cushion with her knees wide apart and "
          "her chest dropped low over the backrest, her hips pushed back and out so the two masses read "
          "apart, lifted high above her knees so the seat of her body is the highest and nearest mass "
          "in the picture, the thighs widest under the pelvis, the pelvis tipped forward, her spine in "
          "a deep arch; her cheek on her folded right wrist "
          "on the backrest, her left hand reaching back with the fingers hooked in the open waistband, "
          "pulling the skirt down off her hip; her face turned over her right shoulder into the lens, "
          "her mouth open, her lids low; both feet up behind her, the toes curled."),
    # B — the seat: deep in the chair, both knees drawn up and crossed over one armrest, the hips
    # lifted off the cushion and rolled so the seat mass sits out to the side of the frame, the whole
    # front open to the lens — the shirt has nowhere left to hide.
    "B": ("POSE: continuing the line from s3 — she sits deep in the chair, both knees drawn up and "
          "crossed over her left armrest, her hips pushed back and out so the two masses read apart, "
          "lifted off the cushion and rolled to the right so the seat of her body is the heaviest, "
          "highest mass in frame, the thighs widest under the pelvis, the pelvis tipped forward, one "
          "buttock bearing on the seat edge, the fold under it deep; her shoulders rolled "
          "back and her chest lifted and open to the lens, her right hand behind her head, her left "
          "hand pushing the open skirt off her hip; her eyes up through the lashes into the "
          "lens, her mouth open; her bare right foot hooked over the "
          "armrest, the toes curled."),
    # C — the twist: kneeling on the cushion, hips swung out to one side, torso twisted the whole way
    # to the lens and the skirt shoved down with both hands — the booty in profile and the bare chest
    # square on, in one frame.
    "C": ("POSE: continuing the line from s3 — she kneels on the cushion with her knees together and "
          "her hips pushed back and out so the two masses read apart, swung to the left and up off her "
          "heels so the seat of her body is the heaviest mass in the picture and the highest point of "
          "her, read in full profile with the fold under it, the pelvis tipped forward; her torso "
          "twisted the whole way to the lens, her shoulders rolled back and her chest square on and "
          "lifted; both hands behind her at the open waistband shoving the skirt down over her seat; "
          "her chin on her shoulder, her eyes up into the lens, her mouth open and her tongue at her "
          "teeth; both feet up behind her, the toes curled."),
}


def build(key: str) -> str:
    blocks = [OPENING, FORMAT, STYLE, LAYOUT, BODY, FACE, POSES[key], OUTFIT, LOOK, SKIN, HEAT,
              ANATOMY, COUNT, BACKGROUND]
    return "\n\n".join(blocks) + "\n"


def main() -> int:
    for key in POSES:
        text = build(key)
        out = HERE / f"os171{key.lower()}_a.txt"
        out.write_text(text)
        flag = "" if len(text.rstrip("\n")) <= 4000 else f"  OVER by {len(text) - 4001}"
        print(f"{out.name}: {len(text)} chars{flag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

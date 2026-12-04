#!/usr/bin/env python3
"""Assemble the six day-10 prompt files from one canon block.

The canon block is written once and pasted into every stage: the body is the thing that drifts
first when a new costume arrives (a school uniform pulls the generator toward a generic anime
schoolgirl, which is a different body altogether), so the body, the face and the feet are stated
identically on all six plates and only OUTFIT, POSE and FACE-mood change.

The stockings are described by COVERAGE, not by what is on them. The first version of this file said
«rolled into thick rings below the knee», and the generator dutifully drew rings: a cuff, a garter,
a bare shin. See `docs/day10-webcam.md`, §12 — a garment is described by how much of the body it
covers, never by the ribbon on it.
"""
from pathlib import Path

HERE = Path(__file__).parent

CANON = """Reference 1 is the canon: the same woman, the same face, the same lineart, shading and palette. Only the clothes are different.

FRAMING: the whole figure fits the vertical frame — crown near the top, the feet on the floor with green beneath them; nothing cropped.

LAYOUT: black mesh office chair alone on flat chroma-key green; the whole chair in frame — back, both armrests, seat, cylinder, five-star base, all five castors.

BODY: exactly the build of reference 1 — full chest, a waist no wider than one thigh, wide soft hips, the pelvis tipped forward, the seat full and heavy with a fold under each buttock, full thighs and full calves, soft and not athletic, no muscle definition. The hip is the widest point of her and it is wider than her shoulders.

FACE: exactly the face of reference 1 — slim oval, small pointed chin, heavy half-lidded eyes with a thick dark upper lash line, long lower lashes, pale violet irises with a dark rim and one white specular, thin low eyebrows, a dense blush band across both cheeks and the bridge of her nose with fine diagonal hatching, glossy lips, straight jet-black hair with a cool grey-violet sheen, black over-ear headphones across the crown. Not a generic anime schoolgirl.

FEET: black nail polish on every toe, the arch high, the instep catching the key.
"""

WARDROBE = """a white cotton blouse with a navy sailor collar edged in two white stripes, a short navy neckerchief, short sleeves with a white stripe at the cuff; a black pleated skirt cut very short, the hem right at the top of her thighs, the pleats as flat knife folds, the waistband sitting on the hip bone; black stockings that cover each leg completely — from just below the knee down over the shin, the ankle and the whole foot to the toes, one continuous piece of matte dense cloth on each leg, never a band, a cuff or a garter; black low-heeled shoes with a rounded toe and a strap across the instep."""

STAGES = {
 0: ("камера включилась", """OUTFIT: {w} Both shoes are off and lie side by side on the floor beside a castor.
MOOD: calm and a little unfocused — her lids heavy, the blush warm on both cheeks, a small smile that is fading, her eyes on the lens.
POSE: she sits low on the cushion, her right knee up against the armrest, her left leg stretched out, her left foot bare with the toes curled against the front edge of the seat and the sole turned slightly to the viewer; her right hand on the skirt hem, her left hand hanging loose; head leaning back on the top of the backrest."""),
 1: ("гетра вниз", """OUTFIT: {w} The stocking on her left leg is rolled down and bunched in a thick ring at the ankle, the bare calf and shin above it; her right stocking is still up; her shoes are off on the floor.
MOOD: the smile has gone — her lips slightly apart on a breath, eyes half closed, the blush deeper, one strand of hair across her cheek.
POSE: she sits sideways on the front of the cushion with both knees together and turned to the left, her left leg extended so the ankle and the rolled ring face the lens, her right foot flat on the floor; one hand on the armrest, the other on her knee."""),
 2: ("воротник с плеча", """OUTFIT: {w} The sailor collar has slipped off her right shoulder and lies on her upper arm, the neckerchief untied and hanging down her chest in two ends; the blouse is unfastened at the throat and sits wide.
MOOD: half-lidded and turned away from her own state — her eyes on the lens but not quite reaching it, the blush saturating from cheekbone to cheekbone, the mouth closed.
POSE: she sits with her legs crossed at the knee, leaning her right shoulder toward the lens and away, both hands on the armrest, chin down, looking up."""),
 3: ("золото", """OUTFIT: {w} The blouse is off her right shoulder and hangs from the elbow of that arm, the collar riding on the upper arm, the neckerchief gone slack; the skirt hem is caught in her fingers and lifted a couple of centimetres.
MOOD: composure gone — her head tipped back on the top of the backrest, her gaze unfocused past the lens, the pupils wider than the light explains, the blush through the nose, one strand of hair stuck to her lips, her hand no longer holding anything tightly.
POSE: she sits deep in the chair with her shoulders dropped, her right arm hanging off the armrest with the sleeve around the elbow, her left hand at the skirt hem, her right knee fallen outward and her left foot bare on the floor, the toes curled."""),
 4: ("подол на поясе", """OUTFIT: {w} The blouse is down to her elbows and hangs behind her back, the collar around her upper arms; the skirt is gathered up at her waist in her fist so the pleats fold open and the tops of her thighs are bare.
MOOD: the face of the previous stage held one beat longer — eyes nearly closed, the mouth open on a slow breath, the blush coming down onto her neck and chest.
POSE: she sits with her legs through the armrests, both knees wide and the back of one thigh pressed to the armrest, her left foot up on the seat with the sole turned to the lens and the toes spread, her right foot on the floor; both hands hold the skirt at her waist."""),
 5: ("финал", """OUTFIT: {w} The blouse is off both shoulders and hangs around her forearms; both stockings are rolled to the ankles; the skirt is hiked to the hip bone.
MOOD: she is no longer posing — her head rolled back with the crown against the top of the backrest, her eyes all but closed, the lids wet at the lash line, the blush gone up her neck onto her chest, hair across her face, a hand hanging with the fingers open.
POSE: she has slid down in the chair, her back along the seat, one leg over each armrest, both bare feet hanging with the toes relaxed and the soles toward the lens."""),
}

TITLE = "One single illustration, one figure, vertical portrait. Not a sheet, not a grid, not several views — exactly one woman in one frame."

TAIL = """LIGHT: a hard warm key from the lower left, a cool violet rim from behind along her shoulder, hip and calf; saturated flushed skin; hard sweat speculars on the collarbones, chest and the front of her thigh; glossy lips; pink flush on the knees and behind them.

ECCHI: the hem of the skirt a straight line across the widest part of her thighs; the stocking ring pressing into the ankle; the arch of the bare foot taut, the instep catching the key.

ANATOMY: one head, one neck, two shoulders, two arms exactly two, two legs exactly two, two feet with five toes each, nothing missing, nothing extra, no third limb, no ghost limb, no melted toes.

COUNT: two arms, two hands of four fingers and one thumb each, two legs, two feet with five toes each, five castors, one shoe per foot at most, no spare pair of shoes.

BACKGROUND: one flat chroma-key green, exactly #3CB821, corner to corner — no texture, no gradient, no vignette, no ground shadow, nothing laid on the green."""

def main() -> None:
    for index, (name, body) in STAGES.items():
        text = "\n\n".join([TITLE, CANON, body.format(w=WARDROBE), TAIL]) + "\n"
        path = HERE / f"t10_s{index}.txt"
        path.write_text(text)
        print(f"{path.name}: {len(text)} chars — {name}")

if __name__ == "__main__":
    main()

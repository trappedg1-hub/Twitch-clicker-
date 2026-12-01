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

import posekit  # noqa: E402
import stagekit  # noqa: E402

ROOT = HERE.parents[1]
CLOUD_MAX = 4000

OPENING = ("One polished full-body illustration, finished manga colour page quality. Reference 1 is the "
           "canon of her body, face, hair, lineart, cel shading and palette: copy that anatomy, that face "
           "and that hand exactly.")
FORMAT = "FORMAT: vertical portrait, 2:3, taller than wide, exactly 848x1264."
LAYOUT = ("LAYOUT: she is on a black mesh-back office chair that is an island on a flat chroma-key green; "
          "the whole chair is inside the frame — mesh backrest, both armrests, the padded seat, the cylinder "
          "and the five-star base with all five castors fully visible; a band of plain green runs along the "
          "bottom edge and nothing touches it; green above her headphones, green at both sides, nothing "
          "else on the floor.")
BODY = ("BODY: exactly the anatomy of reference 1 — long slim thighs with real kneecaps, long shins, slim "
        "ankles, a narrow waist, a long adult neck, natural bust volume, the same skin tones. No balloon "
        "shapes, no doll joints.")
FACE_BASE = ("FACE: exactly the face of reference 1 — slim oval face, defined jawline, small pointed chin; "
             "heavy half-lidded eyes with a thick dark upper lash line and long lower lashes, pale violet "
             "irises with a dark rim and one white specular; thin low eyebrows; a blush band across both "
             "cheeks and the bridge of her nose with fine diagonal hatching; glossy parted lips; straight "
             "jet-black hair with a cool grey-violet sheen; black over-ear headphones across the crown.")
ANATOMY = ("ANATOMY: one head, one neck, two shoulders, two arms exactly two, two legs exactly two, two "
           "knees, two ankles, two feet with five toes each, nothing missing, nothing extra, no third limb, "
           "no ghost limb, no melted toes.")
COUNT = ("COUNT CHECK: one headset, two arms, two hands of four fingers and one thumb each, two legs, two "
         "feet with five toes each, five castors, no shoes. Nothing behind the chair: no feet under the "
         "seat, no second pair of feet.")
BACKGROUND = ("BACKGROUND: one flat chroma-key green, exactly #3CB821, the same green corner to corner — no "
              "grass, no blades, no texture, no gradient, no vignette, no shadow on the ground; a colour, "
              "not a field.")

WARDROBE = {
    "swimsuit": ("OUTFIT: a black one-piece swimsuit cut high over the hips so the hip bone shows, a narrow "
                 "strap over each shoulder, a square line across the chest, matte lycra with no lace; a "
                 "narrow thigh strap above her right stocking band, sheer black stockings at twenty denier. "
                 "Zero shoes, zero socks, zero footwear."),
    "china": ("OUTFIT: a black china dress of matte satin, a high mandarin collar, a row of knots down the "
              "front, the skirt slit at both sides so the thigh shows at the edge when she sits, tight over "
              "the waist and the hips, plain matte with no lace; a narrow thigh strap above her right "
              "stocking band, sheer black stockings at twenty denier. Zero shoes, zero socks, zero footwear."),
    "leotard": ("OUTFIT: a black leotard with a high-cut leg and a scooped back, thin straps over the "
                "shoulders, matte with no lace; a narrow thigh strap above her right stocking band, sheer "
                "black stockings at twenty denier. Zero shoes, zero socks, zero footwear."),
}

LOOK = {
    # the review that created this block: «арты-ассеты не сочные, как еда без специй». Every LOOK puts
    # light and specular first, because those are what render.py can measure on the result
    "juicy": ("LOOK: one hard warm key from the lower left, a cool violet rim light from behind tracing her "
              "shoulder, her hip and her calf; the shadow side deep and warm where the cushion throws light "
              "back; the skin saturated and flushed, with subsurface warmth along the edge of every shadow; "
              "sweat and water catch the key as small hard speculars on her collarbones, her chest, her "
              "shoulder and her thigh; her lips glossy and wet; the wet ends of her hair picking up the rim; "
              "strong local contrast around the face and the chest."),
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
}


def build(wardrobe: str, heat: str, look: str, pose: str = "knees_up_open",
          camera: str | None = "below", mouth: str = "open_breath", arms: str = "on_thighs",
          weight: str = "one_hip_trembling", face_extra: str = "", scene: str | None = None,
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
        layout = ("LAYOUT: the room is a flat chroma-key green with nothing on it; " +
                  pose_out["chair"] + "; green at both "
                  "sides of her, nothing else on the floor.")
    else:
        pose_out = posekit.build(**{**posekit.PRESETS[pose], "camera": camera, "mouth": mouth,
                                    "arms": arms, "weight": weight, **slots})
        layout = LAYOUT
    face = FACE_BASE[:-1] + (f"; {face_extra}" if face_extra else "") + "."

    parts = [("OPENING", OPENING), ("FORMAT", FORMAT), ("LAYOUT", layout), ("BODY", BODY),
             ("FACE", face), ("OUTFIT", WARDROBE[wardrobe]), ("POSE", pose_out["text"].rstrip()),
             ("LOOK", LOOK[look]), ("ANATOMY", ANATOMY), ("COUNT", COUNT), ("BACKGROUND", BACKGROUND), ("HEAT", HEAT[heat])]
    def clean(name: str, body: str) -> str:
        # every constant is written the way it reads in the prompt ("LAYOUT: she is ..."), so the label
        # is stripped here rather than duplicated into "LAYOUT: LAYOUT:" by the join
        prefix = f"{name}: "
        if name == "COUNT" and body.startswith("COUNT CHECK: "):
            body = body[len("COUNT CHECK: "):]
        elif body.startswith(prefix):
            body = body[len(prefix):]
        return f"{name}: {body}" if name != "OPENING" else body

    text = "\n\n".join(clean(name, body) for name, body in parts)

    problems = list(pose_out["problems"])
    if len(text) > CLOUD_MAX:
        problems.append(f"{len(text)} chars > {CLOUD_MAX} — cut a block, not words")
    return {"text": text, "chars": len(text), "pose": pose_out, "problems": problems}


def main() -> int:
    ap = argparse.ArgumentParser(description="recipe — assemble a whole prompt from parts")
    ap.add_argument("--wardrobe", default="swimsuit", choices=sorted(WARDROBE))
    ap.add_argument("--heat", default="high", choices=sorted(HEAT))
    ap.add_argument("--look", default="juicy", choices=sorted(LOOK))
    ap.add_argument("--pose", default="knees_up_open", choices=sorted(posekit.PRESETS))
    ap.add_argument("--scene", default=None, choices=sorted(stagekit.SCENES),
                    help="off-chair staging: standing, leaning, kneeling, on the floor")
    ap.add_argument("--camera", default="below")
    ap.add_argument("--mouth", default="open_breath")
    ap.add_argument("--arms", default="on_thighs")
    ap.add_argument("--weight", default="one_hip_trembling")
    ap.add_argument("--face-extra", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--out")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    if args.list:
        print("wardrobe:", ", ".join(sorted(WARDROBE)))
        print("heat:    ", ", ".join(sorted(HEAT)))
        print("look:    ", ", ".join(sorted(LOOK)))
        print("poses:   ", ", ".join(sorted(posekit.PRESETS)))
        return 0

    out = build(args.wardrobe, args.heat, args.look, args.pose, args.camera, args.mouth, args.arms,
                args.weight, args.face_extra, scene=args.scene)
    risk = out["pose"].get("risk", "-")
    print(f"{out['chars']} chars, pose {out['pose']['chars']}, risk {risk}")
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

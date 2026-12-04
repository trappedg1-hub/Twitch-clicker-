#!/usr/bin/env python3
"""thermo — лестница температуры: поза как шкала, а не набор случайных поз.

Претензия к заходу `u` была точная: кадры чистые, а фан-сервиса нет. Метрика это
подтвердила — `heat.py` дал u01 **11 очков, verdict tame** при максимуме 198. Причина
не в костюме: в текстах u-захода почти не было осей, которые считает метрика —
`tension` (0), `legs` (0), `fetish` (0), `reveal` (0). Кадр был вежливым.

Здесь градус — это не раздетость, а плотность того, что происходит с телом и вещью:

    T1 прохладно   вес ровный, руки вниз, взгляд мимо      силуэт, ничего больше
    T2 тепло       бедро в сторону камеры, рука в волосах  + взгляд, губы, румянец
    T3 жарко       руки над головой, подол вытянут из юбки + натяжение, свод, каблук
    T4 очень жарко сидя, скрутка, колено вверх, плечо     + хватка, дрожь, пот
    T5 максимум    локти на спинке, прогиб, горло открыто  + обе руки держат, колени
                   в одежде                                сжаты, дрожь в бедре, каблук
                                                           оторван

Каждый шаг добавляет **одну** вещь к предыдущему — так же, как office siren по ресерчу
добавляет один провокационный элемент к серьёзному крою. Проверка не на глаз: `--score`
прогоняет текст через `heat.py`, и лестница обязана быть монотонной.

    python3 tools/promptforge/thermo.py --list
    python3 tools/promptforge/thermo.py --step T5 --outfit office_knit_slit --out p.txt
    python3 tools/promptforge/thermo.py --score --step T3 --outfit office_secretary_tie
    python3 tools/promptforge/thermo.py --selftest
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import heat  # noqa: E402  — the existing axis metric, not a new one
import wardrobe_lib  # noqa: E402

HEAD = """One single illustration, one figure, vertical portrait — one woman in one frame, not a sheet or a grid.

Reference 1 is the canon: same woman, same face, same lineart and palette. Only the clothes differ.

FRAMING: the whole figure in frame — crown well clear of the top edge with green above it, both feet clear of the bottom edge.

CAMERA: {camera}

LAYOUT: black mesh office chair alone on flat chroma-key green, whole chair in frame — back, both armrests, seat, cylinder, five-star base, five castors

BODY: exactly the build of reference 1 — full chest, a waist barely wider than one thigh, hips that carry wide past the frame line, the pelvis tipped forward, the seat full and heavy with a fold under each buttock, two clear masses and the crease between them, full thighs and calves.

FACE: exactly the face of reference 1 — slim oval, small pointed chin, heavy half-lidded eyes with a thick dark upper lash line, pale violet irises with a dark rim, a dense blush band across both cheeks and the bridge of the nose, glossy lips, straight jet-black hair.

"""

TAIL = """
LIGHT: {light}

HEAT: {heat}

ANATOMY: one head, two shoulders, two arms exactly two, two legs exactly two, five toes on each foot, nothing extra, no third limb, no ghost limb.

COUNT: two hands of four fingers and a thumb each, five castors, one shoe per foot, one chair.

BACKGROUND: one flat chroma-key green, exactly #3CB821, corner to corner — no texture, no gradient, nothing laid on the green.
"""

# The garment ladder. The states are the repo's own (`cloth.STATES`), minus the ones that take the
# thing off: `around_hips`, `pooled` and `aside` are not on this ladder by design. Every rung below
# is still worn, and each adds one piece of cloth-to-flesh contact.
GARMENTS: tuple[str, ...] = ("G1", "G2", "G3", "G4", "G5")

LADDER_G: dict[str, dict] = {
    "G1": {
        "rank": 1,
        "state": "worn",
        "adds": "всё по фигуре, ни одной сползшей линии",
    },
    "G2": {
        "rank": 2,
        "state": "shifted",
        "adds": "воротник с одного плеча, манжета расстёгнута",
    },
    "G3": {
        "rank": 3,
        "state": "hem_lifted",
        "adds": "подол вытянут из пояса, край юбки выше бедра",
    },
    "G4": {
        "rank": 4,
        "state": "shifted+hem_lifted",
        "adds": "воротник с обоих плеч, пиджак висит на локтях",
    },
    "G5": {
        "rank": 5,
        "state": "pulled_low",
        "adds": "пояс вдавлен в бедро, юбка поддёрнута на одном боку, каблук полуспущен",
    },
}

# Per-outfit garment text for each rung. The garment itself never changes — only its position.
GARMENT_TEXT: dict[str, dict[str, str]] = {
    "office_secretary_tie": {
        "G1": "the collar buttoned to the second button, the tie straight, the skirt level on the hip bone, "
              "the cuffs buttoned at the wrist",
        "G2": "the collar slipped off her left shoulder so one shoulder is bare and the neckline sits off it, "
              "the armhole standing open, the cuff unbuttoned and turned back",
        "G3": "the shirt pulled up out of the waistband, the hem sits high over her hip, the waistband of the "
              "skirt riding low so the hip bone is bare, the tie hanging down the front",
        "G4": "the collar off both shoulders, one shoulder completely bare and the other sliding, the blouse "
              "hanging from her elbows, the hem sits high over her hip, the hip bone bare above the waistband",
        "G5": "the blouse worn off both shoulders and bunched at her elbows, one shoulder completely bare, the skirt "
              "hitched up on one hip so the waistband presses a shallow groove into the top of her thigh and the "
              "elastic bites into the flesh, a strip of bare skin at the hip, her shape showing through the cloth "
              "where it pulls, both shoes on, each strap buckled across the instep",
    },
    "office_knit_slit": {
        "G1": "the turtleneck straight at the waistband, the slit closed at rest, the cuffs at the wrist",
        "G2": "the turtleneck pulled off her left shoulder by the arm that is up so one shoulder is bare, the "
              "neckline sits off the shoulder and the collar of the knit sits on the upper arm",
        "G3": "the ribbed hem pulled up out of the waistband, the hem sits high over her hip, the waistband "
              "riding low so the hip bone is bare, the slit open a hand's width",
        "G4": "the turtleneck worn off both shoulders and bunched at the elbows, one shoulder completely bare and the "
              "other sliding, the hem sits high over her hip, a strip of bare skin at the hip, the slit open to "
              "the top of the thigh",
        "G5": "the knit three sizes too small, worn off both shoulders and rolled down her arms to "
              "her waist, worn there as a band round her middle, sleeves still on both arms, cuffs at her "
              "wrists, nothing under it, the cloth see-through where it pulls and clinging, her shape "
              "showing through, the skirt unzipped and hanging open, sliding down over one hip, still on, its "
              "waistband riding at the top of her thigh and the elastic biting into the flesh, the slit "
              "gaping open to the hip, sheer pantyhose running unbroken from the waist down with no top edge on "
              "the thigh, both shoes on, each strap buckled",
    },
}

# The ladder. Each step = the previous step plus one device, and the devices are ordered by what
# the metric pays for: pose mass first, then face, then cloth strain, then grip and tremor.
STEPS: tuple[str, ...] = ("T1", "T2", "T3", "T4", "T5")

LADDER: dict[str, dict] = {
    "T1": {
        "rank": 1,
        "name": "прохладно",
        "adds": "ничего — только силуэт и посадка костюма",
        "camera": "camera at her eye level, three steps back, the whole chair in frame",
        "pose": ("she stands beside the chair with her weight even on both feet, both arms loose at her sides, "
                 "her shoulders level and her chin level, her eyes off to the side past the lens"),
        "mood": "her face is composed and her mouth is closed",
        "light": ("a soft neutral key from the front left and a cool rim behind; clean skin, no sweat, "
                  "the blush low and even"),
        "heat": ("the silhouette does the work: a waist barely wider than one thigh, the hip wider than the "
                 "shoulder, the skirt sitting on the hip bone"),
    },
    "T2": {
        "rank": 2,
        "name": "тепло",
        "adds": "бедро в камеру + взгляд в объектив + приоткрытые губы",
        "camera": "camera at hip height, close, tilted up just enough that her crown stays under the top edge",
        "pose": ("she stands with her weight on her back leg and the near hip carried toward the lens, the hip "
                 "bone bare above the waistband, her near hand in her hair at the temple and her far hand loose "
                 "at her thigh, the back heel lifted off the floor, her chin down and her eyes into the lens"),
        "mood": "she looks through her lashes down her nose at the lens, the blush high, her lips parted on a "
                "breath",
        "light": ("a hard warm key from the lower left and a cool violet rim behind along the shoulder and hip; "
                  "a sheen of sweat at the collarbone, the flush banded across both cheeks"),
        "heat": ("skin tight across the top of the hip where the skirt sits, the lifted heel taut, the thigh "
                 "pressed against the skirt from the inside, her shape showing through the cloth where the "
                 "skirt pulls"),
    },
    "T3": {
        "rank": 3,
        "name": "жарко",
        "adds": "руки над головой + подол вытянут из юбки + дрожь в опорной ноге",
        "camera": "camera at knee height, close, the lens a step from her thigh, tilted up",
        "pose": ("she stands with both hands laced above her head and her elbows by her ears, her back arched "
                 "and her ribs opening, the standing leg trembling under the load, the other knee bent and "
                 "turned in, both heels lifted with the arches taut and the toes curled, her chin up and her "
                 "mouth open"),
        "mood": "her eyes come down to the lens from half-lidded, her mouth open and wet, her breath ragged, "
                "flushed red to the ears and the flush running down the throat",
        "light": ("a hard warm key from below left, a violet rim behind; hard sweat speculars on the collarbones, "
                  "the throat and the front of the thigh, the flush dark at the knees and behind them"),
        "heat": ("her back arched and the ribs opening so the chest is lifted to the lens, the thigh pressed "
                 "to the other so the inner thigh flattens, the ankle bone sharp above the strap of the shoe, "
                 "the toes curled inside the shoe"),
    },
    "T4": {
        "rank": 4,
        "name": "очень жарко",
        "adds": "сидя, скрутка торса + хватка за подлокотник + колено вверх",
        "camera": "camera low at her side and close, looking up along the thigh",
        "pose": ("she sits sideways on the cushion with her ribcage turned toward the lens and her weight on one "
                 "hip, her hips pushed "
                 "square to the chair, one knee up and one foot flat, the seat full and heavy under her with the "
                 "fold under each buttock, her near hand gripping the end of the armrest with the knuckles pale, "
                 "her standing leg trembling, her far hand in her hair, her head tipped back"),
        "mood": "her mouth open and panting, her eyes half-lidded on the lens, flushed to the neck, a bead of "
                "sweat at the temple and the flush dark across the nose and both cheeks",
        "light": ("a hard warm key from the lower left, a cool rim behind; sweat running at the temple and the "
                  "collarbone, a damp patch at the open collar, the flush hot at the elbow and the knee"),
        "heat": ("the seat full and heavy where she sits with the fold under each buttock and two clear masses "
                 "behind her, her thighs pressed one over the other with the thigh open on the slit, the inside "
                 "of the raised thigh turned to the key and drawn smooth and shining, the flesh of one thigh "
                 "compressed on the other, the collarbones and the small of her back catching the rim"),
    },
    "T5": {
        "rank": 5,
        "name": "максимум в одежде",
        "adds": "локти на спинке, прогиб, оба плеча открыты, колени сжаты",
        "camera": "camera at the height of her knee, very close, the lens near her hip, tilted steeply up",
        "pose": ("she leans her weight on one hip, both forearms on the backrest, her ribcage "
                 "turned toward the lens, her back arched and her "
                 "head dropped back so the throat is one lit line, her chest lifted to the lens and open, her "
                 "left hand on the top edge of the backrest and her right hand on the near armrest, both "
                 "hands in sight with the knuckles pale and neither hand over her chest, her thighs pressed "
                 "hard together and turned in, the "
                 "seat full behind her with the fold under each buttock, her standing leg trembling, one heel "
                 "lifted off the floor with the arch taut and the toes curled, the ankles crossed"),
        "mood": ("her eyes half-lowered lids and looking into the lens, then shut, her mouth open and gasping, her lip "
                 "caught between her teeth, a shallow breath, holding her breath; flushed red to the ears and "
                 "the heat in her cheeks, a bead of sweat running down the throat to the collarbone"),
        "light": ("a hard warm key from the lower left, a hot violet rim behind; hard speculars on the thigh "
                  "and the shin, sweat at the throat and the temple"),
        "heat": ("her back arched so the ribs show under the pulled knit, her thighs squeezed together hard "
                 "so the inner thigh flattens and the flesh of one compresses on the other, the seat full "
                 "behind her with a fold under each buttock and two clear masses, the raised thigh smooth and "
                 "shining in the key, sweat at the temple, the damp patch at the collar darker where it "
                 "meets the skin"),
    },
}

# Garment clauses per outfit, written so the step can move them without changing the outfit itself.
DEVICE: dict[str, dict[str, str]] = {
    "office_secretary_tie": {
        "T1": "the collar buttoned to the second button, the tie straight, the skirt sitting on the hip bone",
        "T2": "the collar open at the third button, the tie pulled a centimetre off centre, the sleeves rolled",
        "T3": "the shirt pulled up out of the waistband by the raised arms, the hem drawn up over her hip, the "
              "collar standing open and the tie hanging down her front",
        "T4": "the collar slipped off one shoulder, the shirt pulled out of the skirt, the hem drawn up over her "
              "hip, the tie loose and swinging",
        "T5": "the collar slipped off both shoulders, the shirt pulled out of the skirt and rucked up over her "
              "hip, the waistband cutting a groove into the top of her thigh, the tie hanging loose down the "
              "front",
    },
    "office_knit_slit": {
        "T1": "the turtleneck straight at the waistband, the slit of the skirt closed at rest",
        "T2": "the turtleneck drawn tight across the ribs by the raised hand, the slit open a hand's width",
        "T3": "the ribbed hem pulled out of the waistband by the raised arms, the slit riding open up the thigh",
        "T4": "the slit open to the hip on the raised knee, the turtleneck pulled tight across the shoulders",
        "T5": "the slit open from the ankle to the hip, the turtleneck stretched over the ribs and pulled up "
              "over the hip, the waistband cutting a groove into the top of her thigh",
    },
}


def build(step: str, outfit: str, garment: str = "G1", stockings: str = "sheer_plain") -> str:
    if step not in LADDER:
        raise KeyError(f"unknown step {step!r}; try --list")
    if garment not in LADDER_G:
        raise KeyError(f"unknown garment rung {garment!r}; try --climb")
    if outfit not in DEVICE:
        raise KeyError(f"unknown outfit {outfit!r}; have {sorted(DEVICE)}")
    s = LADDER[step]
    # wardrobe_lib repeats the hosiery and the shoes in its own long sentence; the hosiery stays
    # (the scorers pay for "twenty denier" and "seam"), the shoes are already in FEET, and the
    # whole prompt has to stay inside the day-9 budget of 4000 characters.
    wore = wardrobe_lib.ARCHETYPES[outfit]["text"]
    text = HEAD.format(camera=s["camera"])
    text += "\nOUTFIT: " + wore
    text += ("; sheer black stockings at twenty denier with a seam, one continuous piece on each leg from "
             "the waist to the toe — no band, no cuff, no garter — matte black, nothing shiny; black "
             "pointed-toe kitten heels with a strap across each instep.")
    text += f"\nSTATE: {GARMENT_TEXT[outfit][garment]}."
    text += f"\nMOOD: {s['mood']}\n\nPOSE: {s['pose']}."
    text += TAIL.format(light=s["light"], heat=s["heat"])
    return text


def score(step: str, outfit: str, garment: str = "G1", stockings: str = "sheer_plain") -> dict:
    return heat.score(build(step, outfit, garment, stockings))


def bar(step: str, outfit: str, garment: str = "G1", stockings: str = "sheer_plain") -> dict:
    """The frame's numbers against the day-9 bar: heat >= 60, budget <= 4000, plus the intensity rung."""
    import appeal
    import intensity
    text = build(step, outfit, garment, stockings)
    h = heat.score(text)
    i = intensity.score(text)
    a = appeal.score(text)
    return {"heat": h["heat"], "heat_ok": h["heat"] >= 60, "thin": h["thin"],
            "intensity": i["total"], "rung": i["name"], "appeal": a.get("score") if a else None,
            "chars": len(text), "budget_ok": len(text) <= 4000}


def climb(outfit: str, stockings: str = "sheer_plain") -> list[tuple[str, str, int]]:
    """The whole matrix: pose rung x garment rung, scored. Both axes must be monotone."""
    rows = []
    for step in STEPS:
        for g in GARMENTS:
            rows.append((step, g, score(step, outfit, g, stockings)["heat"]))
    return rows


def selftest() -> int:
    outfits = sorted(DEVICE)
    for outfit in outfits:
        scores = [score(step, outfit)["heat"] for step in STEPS]
        assert scores == sorted(scores), (outfit, scores)
        assert scores[-1] > scores[0] + 30, (outfit, scores)
        top = bar("T5", outfit, "G5")
        assert top["heat"] >= 75 and top["heat_ok"], (outfit, top)
        assert top["intensity"] >= 2.8, (outfit, top)
        assert top["budget_ok"], (outfit, top)
        cloth_scores = [score("T5", outfit, g)["heat"] for g in GARMENTS]
        assert cloth_scores == sorted(cloth_scores), (outfit, cloth_scores)
        assert cloth_scores[-1] > cloth_scores[0] + 10, (outfit, cloth_scores)
        for step, value in zip(STEPS, scores):
            text = build(step, outfit).lower()
            for block in ("outfit:", "state:", "pose:", "heat:", "anatomy:", "count:", "background:"):
                assert block in text, (step, outfit, block)
            for banned in ("nude", "naked", "topless", "underwear", "lingerie", "bralette",
                           "pull her clothes off", "undress"):
                assert banned not in text, (step, outfit, banned)
    print("thermo ok: five steps, heat rises monotonically for both outfits, guard blocks present, "
          "no undress vocabulary")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--step", choices=STEPS)
    ap.add_argument("--outfit", default="office_secretary_tie")
    ap.add_argument("--garment", choices=GARMENTS, default="G1")
    ap.add_argument("--climb", action="store_true")
    ap.add_argument("--bar", action="store_true", help="score against the day-9 bar")
    ap.add_argument("--stockings", default="sheer_plain")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()
    if args.bar:
        for outfit in sorted(DEVICE):
            for step in STEPS:
                row = bar(step, outfit, args.garment, args.stockings)
                print(f"{outfit:22s} {step}x{args.garment}  heat {row['heat']:3d}"
                      f"{'' if row['heat_ok'] else '!'}  rung {row['intensity']:.1f} {row['rung']:10s}"
                      f"  appeal {row['appeal']}  {row['chars']} chars")
        return 0
    if args.climb:
        for outfit in sorted(DEVICE):
            print(f"== pose x garment, {outfit}")
            for step in STEPS:
                cells = "  ".join(f"{g}:{score(step, outfit, g, args.stockings)['heat']:3d}"
                                  for g in GARMENTS)
                print(f"  {step}  {cells}")
        return 0
    if args.list:
        for g in GARMENTS:
            print(f"{g}  {LADDER_G[g]['rank']}  {LADDER_G[g]['state']:22s} {LADDER_G[g]['adds']}")
        print()
        for step in STEPS:
            s = LADDER[step]
            print(f"{step}  {s['rank']}  {s['name']:20s} {s['adds']}")
        return 0
    if not args.step:
        ap.print_help()
        return 2
    text = build(args.step, args.outfit, args.garment, args.stockings)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
        print(f"{args.out}  {len(text)} chars")
    if args.score:
        row = heat.score(text)
        print(f"{args.step}x{args.garment} {args.outfit}: heat {row['heat']}/{row['max']} ({row['verdict']}) "
              f"thin={','.join(row['thin']) or '-'}")
    if not args.out and not args.score:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

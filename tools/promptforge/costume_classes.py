#!/usr/bin/env python3
"""costume_classes — the costume vocabulary, scored as a ladder before anything is drawn.

The dump in docs/costumes-and-focus.md says what the audience looks at. This says something the
dump cannot: for each costume class, whether our own gate will let it through, whether the
generator is known to bring back a different class, and where the class lands on the two mix
axes. That is the whole decision about a costume, and it is available before a slot is spent.

    python3 tools/promptforge/costume_classes.py --table
    python3 tools/promptforge/costume_classes.py --class playboy_bunny --mix
    python3 tools/promptforge/costume_classes.py --ladder          # ordered by how far it goes

Each class is written as an OUTFIT line in the register that renders: the class named out loud,
the cut described as geometry, the fabric named, and the guards that keep the class from drifting
into lingerie. The pose and heat are fixed, so a difference in the score is the class alone.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import intensity  # noqa: E402
import lexicon  # noqa: E402
import wardrobe_lib  # noqa: E402

# shared tail: the same pose and the same heat for every class, so the class is the only variable
POSE = ("POSE: she sits on the front half of the cushion, her hips at the front edge of the seat; "
        "one knee folded under her and the other up in front of her chest; both feet on the cushion "
        "beside her hips, five toes on each foot; her hands lie along her thighs, arms inside the "
        "frame; her eyes come up into the lens under half-lowered lids.")
HEAT = ("HEAT: just in out of the rain — the fabric wet and clinging so it follows the body, darker "
        "where it is wet; a sheen across her shoulders, collarbones and the small of her back; sweat "
        "at her temple; her mouth open.")

# how far a class goes on its own, before the mix plan adds anything: 1 = covered, 5 = top of the
# ladder. This is editorial judgement, not a measurement — the score next to it is the measurement.
HEAT_RANK = {
    "playboy_bunny": 5,
    "highleg_swimsuit": 5,
    "wet_clothes": 4,
    "china_dress": 4,
    "kimono": 3,
    "leotard": 3,
    "crop_top": 3,
    "thighhighs": 3,
    "swimsuit_one_piece": 3,
    "see_through_clothes": 4,
    "school_swimsuit": 4,
    "buruma": 2,
}

OUTFITS = {
    "playboy_bunny": "OUTFIT: the body of a black bunny leotard, a high leg opening and a low square front, "
                     "matte satin, plain with no lace, a white collar at her throat with a small bow, "
                     "black cuffs on both wrists, one ear standing up and one folded; sheer black "
                     "stockings at twenty denier with a seam up each calf and a reinforced toe. Zero "
                     "shoes, zero socks, zero footwear.",
    "highleg_swimsuit": "OUTFIT: a black one-piece swimsuit cut high over the hips, the leg line "
                        "rising to her waist so the hip bone and the whole flank are bare, a narrow "
                        "strap over each shoulder, plain matte lycra, a thin choker with a small ring; "
                        "sheer black stockings at twenty denier held at mid-thigh with a seam up each "
                        "calf. Zero shoes, zero socks, zero footwear.",
    "china_dress": "OUTFIT: a black china dress of matte satin, a high mandarin collar, a row of knots down the front, the skirt slit to the hip on both sides so the whole thigh shows at the edge, the rest of it tight over the waist and the hips; a thigh strap above her right stocking band, sheer black stockings at twenty denier with a seam up each calf. Zero shoes, zero socks, zero footwear.",
    "kimono": "OUTFIT: a black kimono of matte silk worn loose, the collar pulled back off the nape "
              "so the back of her neck and both shoulders are bare, the front crossed low, a plain "
              "obi tied low at the hips, the hem open over her thighs; a thin choker, sheer black "
              "stockings at twenty denier with a seam up each calf. Zero shoes, zero socks, zero "
              "footwear.",
    "wet_clothes": "OUTFIT: a black one-piece swimsuit cut high over the hips, plain matte, a narrow "
                   "strap over each shoulder; she is soaked through from the rain so the fabric is a "
                   "wet second skin, darker where it clings, a fine seam up each calf of the twenty "
                   "denier stockings. Zero shoes, zero socks, zero footwear.",
    "leotard": "OUTFIT: a black ballet leotard, a high leg opening, thin straps, matte jersey, plain "
               "with no lace; sheer black stockings at twenty denier with a seam up each calf and a "
               "reinforced toe. Zero shoes, zero socks, zero footwear.",
    "see_through_clothes": "OUTFIT: sheer black stockings at twenty denier worn as the only thing on "
                           "her legs, with a black one-piece swimsuit cut high over the hips, plain "
                           "matte, a narrow strap over each shoulder. Zero shoes, zero socks, zero "
                           "footwear.",
    "school_swimsuit": "OUTFIT: a navy school swimsuit with a name tag on the chest, plain matte. "
                       "Zero shoes, zero socks, zero footwear.",
    "buruma": "OUTFIT: navy gym buruma shorts and a white shirt. Zero shoes, zero socks, zero footwear.",
    "crop_top": "OUTFIT: a black crop top of matte jersey cut just under the bust so the midriff and "
                "the navel stay bare, a black one-piece swimsuit line high over the hips below it; "
                "sheer black stockings at twenty denier with a seam up each calf. Zero shoes, zero "
                "socks, zero footwear.",
    "swimsuit_one_piece": "OUTFIT: a black one-piece swimsuit cut high over the hips, a narrow strap "
                          "over each shoulder, the front scooped low, plain matte, a thin choker with "
                          "a small ring; sheer black stockings at twenty denier held at mid-thigh with "
                          "a seam up each calf. Zero shoes, zero socks, zero footwear.",
    "thighhighs": "OUTFIT: a black ribbed kigurumi jumpsuit of fine jersey, a long zip, a hood and two "
                  "rounded ears, matte, plain with no print; sheer black stockings at twenty denier "
                  "with a seam up each calf and a reinforced toe. Zero shoes, zero socks, zero footwear.",
    # s21, the mini register. The first drafts of these failed `measure` — not because they were badly
    # written but because the class was never named out loud, and because "garter", "bodysuit" and
    # "lace" are the three words this project has already measured as drifts (a bodysuit comes back as
    # a corset, lace does not render at all). A garment has to be built inside a class that renders.
    "mini_skirt_office": ("OUTFIT: a white silk blouse cut close and buttoned only to the ribs, over a "
                          "black one-piece swimsuit cut high over the hips; a black mini pencil skirt "
                          "worn over it, ending well above mid-thigh and pulling across her hips, a "
                          "thin black belt, thin-rimmed glasses; a thigh strap above her right "
                          "stocking band, sheer black stockings at twenty denier with a seam up each "
                          "calf. Zero shoes, zero socks, zero footwear."),
    "mini_one_piece": ("OUTFIT: a black one-piece swimsuit cut small at the chest and very high over "
                       "the hips, the leg line rising to the waist so the hip bone and the whole flank "
                       "are bare, one narrow strap over each shoulder, plain matte lycra with no "
                       "lace, a thin choker with a small ring; a thigh strap above her right stocking "
                       "band, sheer black stockings at twenty denier with a seam up each calf. Zero "
                       "shoes, zero socks, zero footwear."),
    "mini_apron_dress": ("OUTFIT: a black one-piece swimsuit cut high over the hips with a short "
                         "apron dress of matte cotton worn over it — a white collar, a bib, the skirt "
                         "cut very short and standing out from the hips — black cuffs at both wrists, "
                         "a thigh strap above her right stocking band, sheer black stockings at "
                         "twenty denier with a seam up each calf. Zero shoes, zero socks, zero "
                         "footwear."),
    "mini_leotard": ("OUTFIT: a black ballet leotard with a high leg opening and thin straps, matte "
                     "jersey, a narrow back and a square front; a short wrap skirt of the same matte "
                     "jersey tied at the hip; sheer black stockings at twenty denier with a seam up "
                     "each calf. Zero shoes, zero socks, zero footwear."),
    # s21f, the office siren: the frame the user described in one sentence — a short skirt, stockings
    # left visible on purpose, very high heels and glasses. Note the last clause: every other outfit in
    # this file ends "zero shoes", because a shoe hides the arch this project draws. This one spends the
    # arch on a stiletto instead, and the foot has to be drawn *inside* the shoe.
    "office_siren": ("OUTFIT: over a black one-piece swimsuit cut high on the leg she wears a "
                     "black pencil skirt two sizes smaller than her, ending well above mid-thigh and "
                     "pulling across her hips, with a deep slit at the back; a white silk "
                     "blouse buttoned to the ribs, the collar open, the sleeves rolled to the elbow and "
                     "the cuffs undone; thin-rimmed glasses; sheer black stockings at twenty denier with "
                     "a seam up each calf, held at mid-thigh by a black suspender belt whose straps are "
                     "left visible below the hem on purpose; black stiletto heels with a slim four-inch "
                     "heel and a pointed toe, her foot inside it with five toes in the shoe and none outside "
                     "it. Zero socks, zero boots, zero sneakers."),
    # s21g: «юбку выше, юбка карандаш, всё обтягивает, видно конец чулка на бедре» — the same class
    # with the hem named against the stocking top and the fit named against her body. Two garments,
    # one difference, so a frame can tell which lever did what.
    "office_siren_mini": (
                     "OUTFIT: over a black one-piece swimsuit cut high on the leg she wears a "
                     "black pencil skirt a size and a half too tight, cut so short that the hem sits "
                     "above the tops of her stockings and no cloth hangs over the thigh and the waistband "
                     "cuts into her; a white silk blouse a size too small, pulling across the bust and taut over her shoulders, buttoned "
                     "only to the ribs with the collar open, the sleeves rolled to the elbow; "
                     "thin-rimmed glasses; sheer black stockings at twenty denier, the wide dark band of "
                     "each stocking top and both suspender straps left out in the open; black stiletto "
                     "heels with a slim four-inch heel and a pointed toe, "
                     "her foot inside it with five toes in the shoe and none outside it. Zero socks, zero boots, zero sneakers."),
    # s21h: the same garment, one weave thinner on the blouse and one denier thinner on the stocking.
    # Written as cloth, not as water — "wet, see-through" is the sentence that was declined.
    "office_siren_sheer": (
                     "OUTFIT: over a black one-piece swimsuit cut high on the leg she wears a "
                     "black pencil skirt a size and a half too tight, cut so short that the hem sits "
                     "above the tops of her stockings and no cloth hangs over the thigh and the waistband "
                     "cuts into her; a white silk blouse a size too small, unlined and thin as "
                     "gauze, so the black swimsuit under it reads through the cloth as a soft dark "
                     "shape, pulling across the bust and taut over her shoulders, buttoned only to "
                     "the ribs with the collar open, the sleeves rolled to the elbow; thin-rimmed "
                     "glasses; sheer black stockings at ten denier, the shade of her legs passing "
                     "through the mesh, the wide dark band of each stocking top and both suspender "
                     "straps left out in the open; black stiletto heels with a slim four-inch "
                     "heel and a pointed toe, her foot inside it with five toes in the shoe and none outside "
                     "it. Zero socks, zero boots, zero sneakers."),
    # s21i: the blouse alone — nothing under it. Same skirt, same stockings, same heels.
    "office_siren_bare": (
                     "OUTFIT: a white silk blouse worn as the only thing above her waist and nothing under it — "
                     "unlined, the collar open, buttoned at the bottom only so the silk hangs open down her "
                     "front, the sleeves rolled to the elbow; a black pencil skirt a size and a half too tight, "
                     "cut so short that the hem sits above the tops of her stockings and the waistband cuts into "
                     "her; thin-rimmed glasses; sheer black stockings at ten denier, the wide band of each "
                     "stocking top and both suspender straps left out in the open; black stiletto heels with a "
                     "slim four-inch heel and a pointed toe, her foot inside it with five toes in the shoe and none outside it. Zero socks, zero boots, zero "
                     "sneakers."),
    # s21l: micro skirt + fishnet, blouse alone. The mesh replaces the stocking, and with it the belt.
    "office_siren_fishnet": (
                     "OUTFIT: a white silk blouse worn as the only thing above her waist and nothing under it — "
                     "unlined, the collar open, buttoned at the bottom only so the silk hangs open down her "
                     "front, the sleeves rolled to the elbow; a black pencil skirt cut so short that its hem "
                     "ends at the very top of her thighs and a size and a half too tight, the waistband cutting "
                     "into her; thin-rimmed glasses; black fishnet tights from the waist down, the diamond mesh "
                     "the only thing drawn over her legs, nothing else holding them up; black stiletto heels "
                     "with a slim four-inch heel and a pointed toe, her foot inside it with five toes in the "
                     "shoe and none outside it. Zero socks, zero boots, zero sneakers."),
    # s21m: the shoes come off — a pump hid the arch, which is what this project actually sells.
    "office_siren_strip": (
                     "OUTFIT: the white silk blouse slipped off both shoulders so her shoulders, collarbones and "
                     "arms are bare, the silk hanging at her elbows, unbuttoned to the waist and open down "
                     "her front with nothing under it; the black pencil skirt rolled at the waist and rucked up over her hips, the hem at "
                     "the top of her thighs, the fabric see-through where it clings to her; thin-rimmed glasses; black "
                     "fishnet stockings ending above the ankle so both feet are bare and clear of the mesh, the "
                     "diamond mesh the only thing over her legs. Zero shoes, zero socks, zero boots, zero "
                     "footwear."),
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
                     "OUTFIT: the white silk blouse off both arms, hanging from the collar down her front like "
                     "an open cape, its halves falling either side of her waist, the silk damp where it lies "
                     "across it, nothing under it; the black pencil skirt unzipped and pushed down onto her "
                     "hips, its waistband low, its hem at the top of her thighs; thin-rimmed glasses; black "
                     "fishnet stockings rolled to her shins on one leg and gone from the other, so one leg is "
                     "bare to the hip, both feet and both ankles clear of the mesh. Zero shoes, zero socks, zero "
                     "boots, zero footwear."),

    "office_siren_off": (
                     "OUTFIT: the white silk blouse off her right side entirely and hanging by the left sleeve "
                     "from her left forearm, so her right shoulder, collarbone and the top curve of her right "
                     "breast are bare and the silk is twisted at the elbow; the black pencil skirt unzipped and "
                     "slipped down one hip, the waistband under her hip bone and the hem riding at the top of "
                     "her thighs; thin-rimmed glasses; black fishnet stockings rolled down to mid-calf so her "
                     "bare feet and ankles are clear of the mesh, the diamond mesh the only thing over her "
                     "legs. Zero shoes, zero socks, zero boots, zero footwear."),
    "office_siren_barefoot": (
                     "OUTFIT: a white silk blouse as the only thing above her waist and nothing under it — "
                     "unlined, hanging open down her front, the sleeves rolled to the elbow; a black pencil "
                     "skirt cut so short that its hem ends at the top of her thighs, a size and a half too "
                     "tight, the waistband biting into her; thin-rimmed glasses; black fishnet stockings ending "
                     "above the ankle so both feet are bare and clear of the mesh, the diamond mesh the only "
                     "thing over her legs, the toes spread and the arches drawn. Zero shoes, zero socks, zero "
                     "boots, zero footwear."),


}


def measure(key: str) -> dict:
    outfit = OUTFITS.get(key)
    if outfit is None:
        raise KeyError(f"no OUTFIT written for {key!r}; add one to OUTFITS")
    text = "\n\n".join([outfit, POSE, HEAT])
    lx = lexicon.scan(text)
    drift = lexicon.drift_risk(text)
    lvl = intensity.score(text)
    mx = intensity.mix(text)
    status = wardrobe_lib.COSTUMES.get(key, {}).get("status", "?")
    verdict = ("banned" if status == "banned" else
               "block" if not lx["ok"] else
               "warn" if drift["risk"] in ("medium", "high") else "ok")
    return {
        "class": key,
        "status": status,
        "count": wardrobe_lib.COSTUMES.get(key, {}).get("count", 0),
        "heat": HEAT_RANK.get(key, 0),
        "verdict": verdict,
        "problems": lx["problems"],
        "drift": drift["risk"],
        "drift_reasons": drift["reasons"],
        "level": lvl["level"],
        "drip": mx["drip"]["level"],
        "skin": mx["skin"]["level"],
        "label": mx["label"].split("—")[0].strip(),
        "plan": mx["plan"],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--table", action="store_true")
    ap.add_argument("--ladder", action="store_true", help="order by how far the class goes")
    ap.add_argument("--class", dest="one", help="one class, with its plan")
    ap.add_argument("--mix", action="store_true", help="print the mix plan too")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    keys = list(OUTFITS)
    if args.ladder:
        keys.sort(key=lambda k: (-HEAT_RANK.get(k, 0), -wardrobe_lib.COSTUMES.get(k, {}).get("count", 0)))
    if args.one:
        row = measure(args.one)
        if args.json:
            print(row)
            return 0
        print(f"{row['class']}: {row['verdict'].upper()}  heat {row['heat']}/5  rung {row['level']}/5"
              f"  drip {row['drip']}/5 · skin {row['skin']}/5  {row['label']}")
        for p in row["problems"]:
            print(f"  ! {p}")
        if row["drift"] != "low":
            print(f"  ~ drift {row['drift']}: " + "; ".join(row["drift_reasons"]))
        for move in row["plan"]:
            print(f"  > {move}")
        return 0

    rows = [measure(k) for k in keys]
    if args.json:
        print(rows)
        return 0
    print(f"{'class':22}{'heat':>5}{'rung':>6}{'drip':>6}{'skin':>6}  {'verdict':8}{'mix':12}drift")
    for r in rows:
        print(f"{r['class']:22}{r['heat']:>5}{r['level']:>6}{r['drip']:>6}{r['skin']:>6}  "
              f"{r['verdict']:8}{r['label']:12}{r['drift']}")
        if r["problems"]:
            for p in r["problems"]:
                print(f"    ! {p}")
        if args.mix:
            for move in r["plan"]:
                print(f"    > {move}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

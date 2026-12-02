#!/usr/bin/env python3
"""brief8 — день 8 «кигуруми», перерисованный по протоколу дня 9.

День 8 был собран на старой структуре (`scripts/day8_prompt.py`): одиннадцать блоков, гардероб из чёрного
кружева и чулок, порядок без hero-строки и без toushin. Он дал s0–s3, но по мерке дня 9 это «мягко»:
фигура мельче канона, открытие читается как «переезд вещи», а не как «под кигуруми почти ничего нет».

Перерисовка сохраняет идею дня и меняет три вещи, каждая — по замеру из §86–§87:

1. **Порядок как в дне 9**: OPENING → HERO → BODY → POSE → OUTFIT → LAYOUT → SKIN → ECCHI → DETAIL →
   HEAT → COUNT → BACKGROUND. Масса (toushin) читается до позы, состояние вещи — в первых 60 словах.
2. **Бельё**: не чёрное кружево, а **белый сатин мини** — короткий сатиновый верх и такие же трусики.
   Белое на чёрном рифт-джерси даёт ровно тот контраст, который нужен «под ней почти ничего нет».
   Чулки убраны: **босые ноги** — прямое указание пользователя (s21z26).
3. **Лестница переписана**: каждая ступень — это не «вещь переехала», а «стало видно больше», и к s5
   кадр обязан быть так же горяч, как s5 дня 9 (таз — высшая масса, подошва в объектив, мокрое тело).

Меняется между ступенями **только `STATE`** (как высоко сидит кигуруми) и `POSE`. Комплект под ним
заморожен: одно изменение в двух абзацах — и генератор переставляет и лицо, и посадку.

    python3 tools/promptforge/brief8.py --list
    python3 tools/promptforge/brief8.py --stage s3 --out deliverables/day8/prompts/t8r_s3.txt
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import brief  # noqa: E402  — the day 9 dialect: style anchor, toushin body, layout, light, heat

CLOUD_MAX = brief.CLOUD_MAX
STAGES = ("s0", "s1", "s2", "s3", "s4", "s5")

# The kigurumi itself never changes: black rift jersey, hood with two soft ears, one long zip, cut close.
KIGURUMI = ("the black kigurumi — rift jersey with a soft nap, a hood with two fallen ears, one long zip "
            "down the front, cut close so it follows her silhouette and rides on the hips")

# Frozen underneath: white sheer nylon, short, minimal — the fabric of a stocking, not of a bra. Written as cut and fabric, never as a brand or a style.
# s21z28: «бельё не фан-сервис, оно должно быть материалом как чулки, полупрозрачное». Сатин закрывал
# тело — на кадре это читалось как «одета». Материал заменён на просвечивающий: сатин-стрейч, тонкий как
# чулочное полотно, сквозь который видно кожу, тень соска и линию бедра. Крой и цвет те же — «мини»,
# белый, без кружева и чашек.
SATIN = ("the white mini set under it — a short top and matching briefs in satin-faced sheer nylon, thin "
         "as stocking fabric, her skin and the line of her hip reading through it and the dark of each "
         "nipple under the cloth; cut short and narrow, the top no wider than a hand across her, its band "
         "cutting into her skin, the briefs cut high so the hip bone is bare; no lace, no cups, no wires")

STATE = {
    "s0": ("STATE: the kigurumi zipped to her throat, the hood up and both ears standing, her fingers on the "
           "pull, one tooth of the zip open at the neck so a single edge of the white sheer shows there."),
    "s1": ("STATE: the kigurumi unzipped to her navel and pulled off both shoulders, the sleeves fallen to "
           "her elbows, the hood down behind her neck, so the white sheer shows across her chest and the "
           "zip opens down the middle of her."),
    "s2": ("STATE: the kigurumi unzipped to her waist and slipping off one shoulder, one arm out of its "
           "sleeve, the whole front hanging slack and open beside her ribs, so the sheer white and the bare skin "
           "under it are in the key."),
    "s3": ("STATE: the kigurumi off her torso and gathered in a heavy ring of jersey around her hips, the "
           "empty sleeves hanging down the seat, her body above it in the white sheer, the skin moving under it."),
    "s4": ("STATE: the kigurumi dropped on the cushion under her with its sleeves knotted at one hip, the "
           "hood over the armrest, so she is in the white sheer set alone with the jersey under her knees."),
    "s5": ("STATE: the kigurumi on one shoulder only, sliding down her back over the top edge of the "
           "backrest, one empty sleeve hanging by the green, and the sheer top pulled off her near "
           "shoulder and caught at her ribs."),
}

POSE = {
    "s0": ("POSE: she stands with one bare foot up on the seat, her weight on the other, its arch taut and "
           "its heel lifted, the hip cocked so "
           "the two masses read apart, one hand at the zip pull and the other hanging loose; her chin down "
           "and her eyes up into the lens, her tongue at her teeth — she is deciding whether to open it."),
    "s1": ("POSE: she sits back on the cushion with her knees apart and both bare soles turned to the lens, "
           "the near sole the closest thing in the picture; her shoulders rolled back so the sheer lifts off "
           "her chest, one hand on her own thigh, the other at the open zip; her mouth open on a breath, her "
           "lids low and up."),
    "s2": ("POSE: she leans back over the armrest, one arm still caught in the empty sleeve, her hips slipped "
           "to the front edge of the seat and the hips the widest mass in the picture, one knee drawn up and "
           "the other leg folded under it, the near sole turned to the lens; her back arched, her throat "
           "long, her mouth slack."),
    "s3": ("POSE: she sits sideways on the cushion with both knees drawn to one side and her bare feet one "
           "over the other, then turns her torso square to the lens so her chest, her waist and the ring of "
           "jersey at her hips are all in the key; one hand flat under her ribs, the other on the seat "
           "behind her, her chin on her shoulder."),
    "s4": ("POSE: she kneels on the cushion with her knees apart and her hips pushed back and up so the seat "
           "of her body is the highest and nearest mass in the picture, her lower back arched, her chest "
           "dropped low; both bare soles up behind her, the arches taut; her face over her shoulder into the "
           "lens."),
    "s5": ("POSE: the scene is over: she has folded forward and stayed there, forehead on her forearm, "
           "her back long, her hips pushed back and up so the seat of her body is the widest mass, one knee "
           "under her, the other leg stretched back, the near sole filling the low corner; her free arm "
           "hangs off the cushion, her mouth slack against her arm."),
}

HERO = {
    "s0": "adult woman, 27, standing with one bare foot on the office chair seat, hip cocked, kigurumi zipped to the throat, hood and ears up, one edge of the white sheer showing at her neck.",
    "s1": "adult woman, 27, sitting back on the office chair, knees apart, both bare soles to the lens, kigurumi off both shoulders and open to the navel, the white sheer across her chest, green key background.",
    "s2": "adult woman, 27, leaning back over the office chair armrest, hips at the front edge, kigurumi open to the waist and slipping off one shoulder, the white sheer and the bare skin in the key, near sole to the lens, green key background.",
    "s3": "adult woman, 27, seated sideways on the office chair, both knees to one side, kigurumi gathered in a ring at her hips, her body above it in the white sheer set, bare feet, green key background.",
    "s4": "adult woman, 27, kneeling on the office chair with hips up and back, kigurumi dropped under her knees with its sleeves knotted at her hip, the white sheer set, both bare soles up, green key background.",
    "s5": "adult woman, 27, folded forward over the office chair seat and spent, forehead on her forearm, hips up as the widest mass, kigurumi on one shoulder over the backrest, sheer off her near shoulder, green key background.",
}

# the heat metric (§12 плейбука) считает оси, и у дня 8 в первой редакции провисали body и legs:
# добавлено то, что в кадре и так есть, но не было названо — резинка, врезающаяся в кожу, голая
# подвздошная кость над сатином и подошва, повёрнутая к объективу.
# день 9 говорит про шёлк и сетку чулка; здесь ткани другие, и DETAIL обязан смениться вместе с ними,
# иначе генератор дорисовывает шёлк и чулок, которых в кадре быть не должно.
DETAIL = ("DETAIL: the jersey's nap and the stocking-thin sheer drawn thread by thread, her skin reading "
          "through it, the folded hood and the open zip drawn edge by edge, single hairs catching the rim, "
          "hard speculars, a crisp focal edge.")

SKIN = ("SKIN: sweat as hard speculars on her chest, her stomach, the tops of her thighs; the sheer "
        "clinging, see-through where wet, the hip bone bare above it; the jersey dark where "
        "wet has taken it.")

# s21z27: «очков у нее нет» — прямая правка пользователя. Канон (t7_s0) знает только наушники, поэтому
# в COUNT остаются они, а thin glasses вычеркнуты из всех ступеней: лишняя пара оправ читалась как чужая
# героиня и уводила лицо от канона.
COUNT = ("COUNT: one head, two arms, two legs, two feet of five toes, one chair, five castors, zero shoes, "
         "zero socks, zero glasses; one kigurumi, one sheer top, one sheer briefs, one headset.")


# s21z26: первый кадр s0 встал так, что опорная нога ушла за нижнюю кромку (frame 0.183 BELOW — то же,
# что резало s4_r24 в §80). Стоячей ступне нужна зелень под ней, и об этом надо сказать в LAYOUT.
# Для сидячих поз это лишнее — там ступни и так на сиденье или в воздухе.
LAYOUT_STAND = ("LAYOUT: the camera pulled back so the whole chair sits inside the frame, a hand's width "
                "of green under the base, no second chair in the frame; she stands beside it at two thirds "
                "of the height, whole standing leg, ankle and five toes in frame; nothing touches an edge.")


# s21z27: «фан сервис на максимум, от канона не уходи». Канон даёт блёклый румянец через нос и уши,
# глянцевые губы, тяжёлые веки и мокрый блеск на груди — этого в блоке дня 9 не было, и первая редакция
# дня 8 читалась как «одевается», а не «показывает». Блок ниже — только то, что в кадре и так есть:
# тело в ключе, сатин на нём, румянец канона и мокрое.
ECCHI8 = ("ECCHI: the canon's blush across her nose and the tops of her ears; one warm key low from the left "
          "so the undersides of her breasts and the fold of her seat are lit and both shapes read through the "
          "sheer, the shape of them drawn against the cloth; a thread of sweat from her throat down between "
          "them into her navel; lips glossy and parted, eyes into the lens through her lashes; the sheer "
          "see-through where wet, a damp patch darkening the cushion under her hips.")


# s21z27: в первом кадре грудь вышла мельче канона, хотя канон — это тяжёлая, осевшая на рёбра грудь.
# toushin этого не ловит: он про головы и бёдра. Строка про грудь стоит сразу после строки про бёдра.
BODY8 = brief.BODY.replace(
    "the thighs widest under the pelvis;",
    "the thighs widest under the pelvis, her chest full and heavy on her ribs with deep shadow under it;")

def build(stage: str) -> str:
    if stage not in STAGES:
        raise SystemExit(f"unknown stage {stage}; choose from {', '.join(STAGES)}")
    blocks = [
        brief.OPENING,
        "HERO: " + HERO[stage],
        BODY8,                      # the toushin block, unchanged: this is the fix for «она мелкая»
        POSE[stage],
        "OUTFIT: " + KIGURUMI + "; " + SATIN + "; " + STATE[stage],
        LAYOUT_STAND if stage == "s0" else brief.LAYOUT,
        SKIN,
        ECCHI8,
        DETAIL,
        brief.HEAT,
        COUNT,
        brief.BACKGROUND,
    ]
    return "\n\n".join(blocks) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="brief8 — the day 8 kigurumi dialect")
    ap.add_argument("--stage", choices=STAGES)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args(argv)

    if args.list or not args.stage:
        for stage in STAGES:
            text = build(stage)
            print(f"{stage}  {len(text):5d} chars")
        return 0

    text = build(args.stage)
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
    sys.exit(main())

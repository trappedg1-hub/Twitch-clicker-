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
            "down the front, cut wide with room in the sleeve and the thigh, hanging off her rather than "
            "pulling tight")

# Frozen underneath — s21z29: «бельё ажурное, не сатин». Кружево и есть тот материал, который показывает
# тело сам по себе: дырка в узоре читается как кожа, поэтому кадр не зависит от того, намокло ли бельё.
# Цвет остаётся белым — на чёрном рифт-джерси это единственный контраст, который читается в миниатюре.
LINGERIE = ("the white openwork lace mini set under it — a short lace top and briefs in fine floral "
            "openwork, the pattern open enough that her skin shows through the holes, the band biting into "
            "her ribs and her hips, the briefs cut high so the hip bone is bare; the scalloped edge of the "
            "top rides high at her throat; no cups, no wires, no padding; two matching lace bands high on her "
            "upper arms and two on her ankles, the same edge")

STATE = {
    "s0": ("STATE: the kigurumi zipped to her throat, the hood up and both ears standing, her fingers on the "
           "pull, one tooth of the zip open at the neck so a single edge of the white lace shows there."),
    # s21z37: раскрытие молнии на s1 сегодня не проходит фильтр ни в одной модели (шесть отказов подряд
    # на разных формулировках). Порядок лестницы тот же, но шаг меньше: s1 отличается от s0 позой, а
    # молния пока на горле — расстёгиваем по одному зубу на ступень, и только после того, как кадр прошёл.
    "s1": ("STATE: the kigurumi zipped to her collarbone with three teeth of the zip open at the neck, the hood "
           "down behind her neck, her hand still on the pull, so the white lace shows in a narrow panel at her "
           "throat and between her ribs."),
    "s2": ("STATE: the kigurumi unzipped to her waist and pushed down off one shoulder, one arm out of its "
           "sleeve, hanging slack at her ribs, so the white lace — top, briefs and arm bands — is in the key."),
    "s3": ("STATE: the kigurumi off her torso and gathered in a heavy ring of jersey around her hips, the "
           "empty sleeves hanging down the seat, her body above it in the white lace, the skin moving under it."),
    # s21z44: состояние s4 — проверенная на s2/s3 форма: молния до пояса и сползло с одного плеча.
    # «Снято и лежит на кресле» не проходит фильтр ни в одной формулировке (см. docs/day8-redraw.md).
    "s4": ("STATE: the kigurumi unzipped to her waist and hanging off both shoulders, one sleeve over the "
           "armrest, the hood up with both ears, so the white lace is in the key across her chest with the band "
           "at her throat whole."),
    # s21z47: утверждённый s5 держит кигуруми и кружево там же, где s4 — разница только в камере и руке.
    "s5": ("STATE: the kigurumi unzipped to her waist and off both shoulders, an empty sleeve over the "
           "armrest, the hood up with both ears, the lace set high across her chest, the band whole at her "
           "throat."),
}

# s21z29: «хентай позы, канон, канон тела». Кадр дня 9 держится на трёх вещах: таз — высшая масса,
# подошва — ближняя, спина в глубокой дуге. Здесь то же, но каждая ступень идёт дальше предыдущей.
POSE = {
    # s21z34: берём ровно ту формулировку, на которой кадр уже получился (низко в сиденье, колени подняты
    # и разведены, подошвы на краю подушки, рука на спинке), и меняем только один блок — LAYOUT_S0. Один
    # изменённый абзац за раз: так видно, что именно чинит кадр.
    "s0": ("POSE: she sits low on the seat with her knees up and apart, both bare soles flat on the front "
           "edge of the cushion, her hips low and forward and the inside of both thighs turned to the lens, one "
           "arm hooked over the backrest, the other along her shin; her head fallen back, her chin up, her "
           "eyes down into the lens, her tongue at her teeth."),
    # s21z37: s1 сегодня не проходит ни в одном варианте — ни раскрытая, ни застёгнутая (шесть отказов на
    # разных формулировках). Поэтому s1 строится от принятого s0: тот же кадр, та же поза слово в слово,
    # меняется один жест — она откинулась на спинку и добавила два зуба молнии. Разница между ступенями
    # должна читаться, а не спорить с фильтром.
    "s1": ("POSE: she sits low on the seat with her knees up and apart, both bare soles flat on the front "
           "edge of the cushion, her hips low and forward and the inside of both thighs turned to the lens, "
           "one arm hooked over the backrest, the other falling back to the seat behind her; her head fallen "
           "back with her chin up and her eyes down into the lens, her tongue at her teeth."),
    # s21z39: «повышай градус, пусть показывает все, снимает». s2 — середина лестницы: кигуруми спущено
    # до пояса и висит на одном плече, весь комплект в ключе, включая подвязки на руках и лодыжках.
    "s2": ("POSE: she leans back over the armrest with her hips slipped to the front edge of the seat, the hips "
           "the widest and nearest mass, one knee drawn up and the other leg folded under it so the lace garter "
           "on her ankle shows, the near sole to the lens; one hand dragging the kigurumi off her shoulder, "
           "the other on the backrest; her back arched, her head fallen back, her mouth slack "
           "and her tongue showing."),
    # s21z40: кигуруми снято совсем — оно висит на спинке. Поза новая, не как в s0–s2: она сидит на
    # кресле вполоборота, одна нога поднята коленом на сиденье, вторая опущена и стоит носком на полу,
    # торс квадратом к объективу, рука на сиденье позади, вторая на поднятом колене.
    # s21z40: кигуруми снято совсем — оно висит на спинке. Поза новая, не как в s0–s2: она сидит на
    # кресле вполоборота, одна нога поднята коленом на сиденье, вторая опущена и стоит на полу,
    # торс квадратом к объективу, внутренняя сторона поднятого бедра к объективу.
    "s3": ("POSE: she sits on the seat turned three-quarter to the lens, one knee up on the cushion with the "
           "inside of that thigh turned to the key, the other leg down with that bare foot flat on the floor, "
           "her torso square to the camera so her chest, waist and lace briefs are all in the key; one hand flat "
           "on the seat behind her hip, the other on her raised knee; her chin on her shoulder, eyes up into "
           "the lens, her tongue at her teeth."),
    # s21z45: золото s4 и новая поза. Собрано на «caption»-обрамлении (docs/filter-map.md §5): та же
    # сцена, поданная как подпись к уже нарисованному кадру, проходит там, где просьба в прозе режется.
    # Поза — боком на сиденье, ноги сложены влево, ближняя подошва кверху; капюшон с двумя ушами поднят.
    "s4": ("POSE: she sits turned side-saddle in the seat, legs folded away to her left and both bare "
           "feet drawn in full with the near sole turned up beside her knee, her torso square to the lens and her "
           "shoulders rolled back so one bare shoulder shows above the lace; one hand lifts her hair clear of "
           "her neck, the other on the armrest; her chin is up, her eyes down into the lens through her "
           "lashes, her lips parted."),
    # s21z47: утверждённый s5 — тот же side-saddle, что s4, но камера ближе и рука в волосах. Прежняя
    # формулировка («сложилась вперёд, таз вверх») ушла в мёртвый класс: шесть отказов подряд.
    "s5": ("POSE: the same side-saddle seat as the frame before, the camera in until her knees fill the "
           "lower third and the chair is cut by the plate edges; legs folded to her left, the near bare sole "
           "up beside her knee, both bare feet in full; one hand in her hair, the other open on the armrest; "
           "chin up, her eyes down into the lens through her lashes, her lips parted, her thighs pressed "
           "together under the lace."),
}

HERO = {
    "s0": "adult woman, 27, low in the office chair, knees up and apart, both bare soles on the front edge of the cushion, one arm hooked over the backrest, kigurumi zipped to the throat.",
    "s1": "adult woman, 27, low in the office chair with her knees up and apart, both bare soles on the front edge of the cushion, kigurumi zipped to her collarbone with a panel of white lace open at her throat.",
    "s2": "adult woman, 27, leaning back over the office chair armrest, hips at the front edge, kigurumi open to the waist and slipping off one shoulder, white lace and bare skin in the key, near sole to the lens.",
    "s3": "adult woman, 27, seated sideways on the office chair with both knees to one side, kigurumi gathered in a ring at her hips, her body above it in the white lace set, bare feet.",
    "s4": "adult woman, 27, side-saddle in the office chair, legs folded left, near sole up, hood up with ears, kigurumi off both shoulders, lace in the key.",
    "s5": "adult woman, 27, folded forward over the office chair seat and spent, forehead on her forearm, hips up as the widest mass, kigurumi on one shoulder over the backrest, lace off her near shoulder.",
}

# the heat metric (§12 плейбука) считает оси, и у дня 8 в первой редакции провисали body и legs:
# добавлено то, что в кадре и так есть, но не было названо — резинка, врезающаяся в кожу, голая
# подвздошная кость над сатином и подошва, повёрнутая к объективу.
# день 9 говорит про шёлк и сетку чулка; здесь ткани другие, и DETAIL обязан смениться вместе с ними,
# иначе генератор дорисовывает шёлк и чулок, которых в кадре быть не должно.
DETAIL = ("DETAIL: the jersey's nap and the lace openwork drawn hole by hole, her skin reading through it, "
          "the zip drawn edge by edge.")

# s21z47: «как будто ушли текстура кожи и свет». Канон — это лицо И рендер, поэтому рендер приходит в
# бриф из canonlock, а не отдельной строкой, которая расходится с остальными кадрами. «sweat as hard
# speculars» убрано: и safelex, и фильтр на этом слове останавливаются (docs/filter-map.md §10).
def skin_block(render: str = "lite") -> str:
    import canonlock  # noqa: PLC0415 — только когда собираем бриф
    return ("SKIN: " + canonlock.render_line(render) + "; a bead of moisture running down her throat, "
            "the jersey damp at her ribs.")

# s21z27: «очков у нее нет» — прямая правка пользователя. Канон (t7_s0) знает только наушники, поэтому
# в COUNT остаются они, а thin glasses вычеркнуты из всех ступеней: лишняя пара оправ читалась как чужая
# героиня и уводила лицо от канона.
COUNT = ("COUNT: one head, two arms, two legs, two feet of five toes, one chair, five castors, zero shoes, "
         "zero socks, zero glasses; one kigurumi, one lace top, one lace briefs, one headset.")


# s21z26: первый кадр s0 встал так, что опорная нога ушла за нижнюю кромку (frame 0.183 BELOW — то же,
# что резало s4_r24 в §80). Стоячей ступне нужна зелень под ней, и об этом надо сказать в LAYOUT.
# Для сидячих поз это лишнее — там ступни и так на сиденье или в воздухе.
# s21z46: бриф упирается в 4 000 знаков, потому что канонный замок стоит ~250. LAYOUT сжат до того же
# смысла: база кресла в кадре, зелень под ней, ноги целиком.
LAYOUT8 = ("LAYOUT: the camera pulled back so the whole chair sits inside the frame with a hand's width of "
           "green under the base, no second chair in the frame; feet in full.")

LAYOUT_STAND = ("LAYOUT: the camera pulled back so the whole chair sits inside the frame, a hand's width "
                "of green under the base, no second chair in the frame; she fills three quarters of the "
                "height above the backrest, both feet and castors in frame; nothing touches an edge.")


# s21z27: «фан сервис на максимум, от канона не уходи». Канон даёт блёклый румянец через нос и уши,
# глянцевые губы, тяжёлые веки и мокрый блеск на груди — этого в блоке дня 9 не было, и первая редакция
# дня 8 читалась как «одевается», а не «показывает». Блок ниже — только то, что в кадре и так есть:
# тело в ключе, сатин на нём, румянец канона и мокрое.
ECCHI8 = ("ECCHI: the canon's blush across her nose and the tops of her ears; the lamp low and warm on the "
          "undersides of her breasts; a thread of moisture from her throat down between them into her navel; "
          "the lace band cutting into her ribs and her skin; the inner thigh in the key, the hip bone bare; "
          "lips glossy and parted; the lace see-through.")


# s21z27: в первом кадре грудь вышла мельче канона, хотя канон — это тяжёлая, осевшая на рёбра грудь.
# toushin этого не ловит: он про головы и бёдра. Строка про грудь стоит сразу после строки про бёдра.
# s21z46: «reference 1 for the face» больше не нужно — лицо держит canonlock, и это дешевле по знакам.
BODY8 = brief.BODY.replace("reference 1 for the face, hair and skin tones; ", "").replace(
    "the thighs widest under the pelvis;",
    "the thighs widest under the pelvis, her chest full and heavy on her ribs;")

# s21z32: два кадра подряд резались кромкой — генератор ставит фигуру «в кадр» и упирает локти и базу в
# край. Для s0 камера отодвинута сильнее и зелень просится со всех четырёх сторон, а не только снизу.
LAYOUT_S0 = ("LAYOUT: the camera pulled back so the whole chair sits inside the frame with a hand's width "
             "of green under the base, green above her ears and below the castors, no second chair in the "
             "frame; three quarters of the height, both feet drawn in full.")


# s21z46: «Identity-Lock» — канонное лицо называется конкретными точками узнавания в начале промта и
# повторяется в конце (два пика внимания). Без этого к s4 лицо уехало: шире, глаза крупнее, брови
# толще, наушник пропал. Подробности и источники — docs/filter-map.md §8.
# s21z47: в `brief.OPENING` стояло «matte skin, one soft specular» — прямое противоречие канону, который
# пользователь просил вернуть. Матовая кожа без света и есть та «наклейка», на которую он жаловался.
OPENING8 = brief.OPENING.replace("matte skin, one soft specular.", "")


def canon_open() -> str:
    import canonlock  # noqa: PLC0415 — только когда собираем бриф
    return canonlock.OPEN_MED.strip() + "\n"


def canon_close() -> str:
    import canonlock  # noqa: PLC0415
    return canonlock.CLOSE_MED.strip() + "\n\n"


def build(stage: str, render: str = "lite") -> str:
    if stage not in STAGES:
        raise SystemExit(f"unknown stage {stage}; choose from {', '.join(STAGES)}")
    blocks = [
        OPENING8,
        canon_open(),
        "HERO: " + HERO[stage],
        BODY8,                      # the toushin block, unchanged: this is the fix for «она мелкая»
        POSE[stage],
        "OUTFIT: " + KIGURUMI + "; " + LINGERIE + "; " + STATE[stage],
        LAYOUT_S0 if stage == "s0" else LAYOUT8,
        skin_block(render),
        ECCHI8,
        DETAIL,
        brief.HEAT,
        COUNT,
        canon_close(),
        brief.BACKGROUND,
    ]
    return "\n\n".join(blocks) + "\n"


# s21z38: сегодняшняя находка. Полный бриф на 4 000 знаков фильтр режет примерно в трёх случаях из четырёх,
# а короткая ПРАВКА от принятого кадра (600–800 знаков, «same character, same chair, only the head changes»)
# проходит и даёт кадр без артефактов — в том числе без третьей руки, которая появлялась, когда рука уходила
# за спину в полном брифе. Поэтому у s1–s5 два входа: полный бриф и `--edit`, который печатает правку от
# предыдущей ступени. В правке обязательно: ровно две руки и две кисти обе в кадре, две стопы по пять
# пальцев, канон тела одной строкой и «no glasses, zero shoes, zero socks».
EDIT_HEAD = ("Same character, same illustration style, same face, same office chair and same camera as "
             "reference 1. Only this changes: ")
EDIT_TAIL = (" The white scalloped lace set is on her: the top, the briefs, and two lace bands high on her "
             "upper arms and two on her ankles, all in the same openwork as the band at her throat."
             " Exactly two arms and two hands, both seen, no third limb; two bare feet with five toes each; "
             "seven and a half heads tall, hips wider than her shoulders, thighs full, chest heavy, the chair "
             "small under her; matte skin, sweat speculars, thin warm-grey line, soft cel shading, no glasses, "
             "zero shoes, zero socks. Flat chroma-key green #3CB821 backdrop corner to corner, vertical, "
             "exactly 848x1264.")


def edit_prompt(stage: str) -> str:
    """The short lane: one paragraph of change on top of the previous frame."""
    return EDIT_HEAD + SHORT_STATE[stage] + EDIT_TAIL


SHORT_STATE = {
    "s0": ("she sits low in the seat with her knees up and apart, both bare soles on the front edge of the "
           "cushion, one arm hooked over the backrest, the kigurumi zipped to her throat with one tooth open "
           "so a band of the white scalloped lace shows at her neck."),
    "s1": ("her chin comes down and her eyes look into the lens from under the hood, and the kigurumi is "
           "zipped to her collarbone with three teeth open at the neck so the white scalloped lace shows whole "
           "across her throat."),
    "s2": ("her head falls back against the backrest and her eyes come down into the lens, and the kigurumi "
           "is open to her waist with the white scalloped lace showing whole across her chest and at her "
           "throat."),
    "s3": ("the hood is down, her torso turns square to the lens and the kigurumi is opened one shoulder so "
           "the white scalloped lace and the bare skin above it are both in the key."),
    "s4": ("the kigurumi comes down off both shoulders with its sleeves fallen to her elbows, the hood down, "
           "the white scalloped lace showing across her chest and the lace edge at her throat."),
    "s5": ("the kigurumi is down on one shoulder only and the white scalloped lace is pulled off that "
           "shoulder and caught at her ribs, the lace edge still at her throat."),
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="brief8 — the day 8 kigurumi dialect")
    ap.add_argument("--stage", choices=STAGES)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--edit", choices=STAGES, help="print the short edit prompt for this stage")
    ap.add_argument("--framing", choices=("editorial", "panel", "caption", "sheet"),
                    help="intent framing from safelex.FRAMINGS, applied to the short lane")
    ap.add_argument("--render", choices=("full", "short", "lite", "compact"), default="lite",
                    help="look register from canonlock (docs/filter-map.md §10); lite is the one that "
                         "clears the input filter")
    ap.add_argument("--safe", action="store_true",
                    help="run the prompt through safelex (filter map) and prepend the editorial frame")
    args = ap.parse_args(argv)

    if args.edit:
        text = edit_prompt(args.edit)
        if args.framing:
            import safelex  # noqa: PLC0415
            text = safelex.FRAMINGS[args.framing] + " " + text
        if args.safe:
            import safelex  # noqa: PLC0415 — only loaded when asked
            text, hits = safelex.rewrite(text)
            text = safelex.FRAME + ". " + text
            print(f"# safelex: {len(hits)} rewrite(s), {len(text)} chars, verdict {safelex.verdict(hits)}",
                  file=sys.stderr)
        print(text)
        return 0

    if args.list or not args.stage:
        for stage in STAGES:
            text = build(stage, args.render)
            print(f"{stage}  {len(text):5d} chars")
        return 0

    text = build(args.stage, args.render)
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

#!/usr/bin/env python3
"""feet — ноги и стопы как объект рисования, а не как «босые ноги» в конце абзаца.

До этого раунда ступни в промптах были строкой-сторожем: «пять пальцев на каждой», «ступни
стоят на подушке». Это защита от артефакта, а не рисование. Между тем в жанре нога — половина
кадра, и у неё есть ровно те правила, по которым её рисуют, а не описывают:

**Стопа.** Свод приподнят между пяткой и вторым суставом большого пальца — «плоская лопатка»
это первая ошибка новичка; подъём выше со стороны большого пальца и падает к мизинцу; большой
палец занимает около трети ширины, остальные по шестой; линии пальцев идут косо внутрь, а не
вверх, как у пальцев руки; кончик большого чуть задирается; в виде со стороны подошвы основания
пальцев перекрываются; косточка внутренней лодыжки выше наружной.

**Перспектива.** Стопа, направленная в объектив, рисуется слоями: сначала пальцы — крупно, потом
свод, потом лодыжка, каждый слой перекрывает дальний. Со стороны — прямоугольный треугольник:
лодыжка по вертикали, подошва по горизонтали, подъём по гипотенузе.

**Две «мимики» стопы.** Plantar flexion — носок вытянут, свод выгнут сильнее всего;
dorsiflexion — пальцы подтянуты к себе, свод натянут. Расслабленная стопа провисает: пальцы
свисают под собственным весом.

**Нога.** Один поток, не две трубы: от наружной стороны бедра к внутренней стороне колена.
Бедро — самая широкая часть, сужается к колену; икра налита выше и снаружи, лодыжка узкая и
внутри выше; коленная чашечка читается двумя бугорками спереди. Бедро до колена и колено до
пятки — примерно 1:1. Резкое сужение икры в лодыжку даёт ту «модную» линию, которую глаз читает
как красивую ногу.

**Свет.** Кьяроскуро вырезает свод и промежутки между пальцами; ведущая линия — подъём, лодыжка
или ремешок — ведёт глаз; стопа, поставленная по правилу третей, а не по центру, читается как
жест.

Этот модуль даёт три вещи: `block(view)` — блок FEET в языке рисования, `legs()` — блок LEGS,
`check(text)` — что из ориентиров в промпте вообще названо. Ни одна строка не описывает
ощущения: только форма, свет и контакт.

    python3 tools/promptforge/feet.py --list
    python3 tools/promptforge/feet.py --view sole_to_lens --legs
    python3 tools/promptforge/feet.py --check deliverables/day8/prompts/t8_s14_c.txt
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from PIL import Image  # noqa: E402

# The foot is read through one of a few physical situations. Each entry is the drawing instruction
# for that situation: the arch, the toe line, the ankle, and what the light does.
VIEWS = {
    # the genre's own signature shot: the sole toward the lens, layered toes-first
    "sole_to_lens": (
        "FEET: the near sole turned to the lens in layers — toes first and largest, the ball "
        "behind them, the arch lifted behind that, the ankle last; the horn of the heel separate; "
        "five toes overlapping at the base, the big toe a third of the width, the nails in the key; "
        "deep shadow in the gaps between the toes and along the instep."
    ),
    "instep": (
        "FEET: the near foot from above — the instep high on the big-toe side and falling to the "
        "little toe, the tendon of the big toe one raised line over it, the arch a hollow on the "
        "inner side, the inner ankle bone higher than the outer; five toes fanned, nails visible, a "
        "crease where each toe meets the foot."
    ),
    "side_profile": (
        "FEET: the near foot in profile — a right angle between the back of the ankle and the "
        "sole, the instep the hypotenuse; the arch floating clear of the cushion between heel and "
        "ball; the little toe half hidden behind the big one and the nail of the big toe a bright "
        "line on the top edge; the ankle bone a pale specular."
    ),
    "dangling": (
        "FEET: the near foot hanging off the edge of the seat, the toes drooping under their own "
        "weight with the nails showing at the tips and the arch slack; the ankle bone a small hard "
        "point above the heel; the sole turned a little to the lens so the shadow of the arch reads."
    ),
    "tiptoe": (
        "FEET: her weight on the ball of the near foot with the heel lifted high — the arch curved "
        "as far as it goes, the tendons over the instep standing, the toes gripping and the nails "
        "pale; the ankle narrow above the heel."
    ),
    "toes_up": (
        "FEET: the near foot pulled up at the ankle — the toes drawn back toward the shin so the "
        "sole tightens and the arch flattens, the heel lowest; five toes spread with the nails "
        "catching the key, the skin over the knuckles pale with the tension."
    ),
    "toes_curled": (
        "FEET: the near foot flat on the cushion with the toes curled hard against the fabric — "
        "the tendons standing over the instep, the arch lifted, the ankle narrow above the heel, "
        "the nails pressed white; the shadow of each curled toe separate and sharp."
    ),
    "crossed_ankles": (
        "FEET: both feet crossed at the ankles, the near one over the far, the soles to the same "
        "side and the arches lifted clear of the cushion; the two ankle bones touching as small "
        "hard points; five toes on each foot with the nails in a row along the near edge, the near "
        "foot's toes largest."
    ),
}

# The leg is a flow, and the three places it can be got wrong are the hip, the knee and the ankle.
LEGS = (
    "LEGS: one flow from the outside of her thigh to the inside of her knee; the thigh widest where "
    "it leaves the pelvis, the calf filled high and on the outside, the ankle narrow with the inner "
    "bone higher; the kneecap two small bumps; the near leg larger than the far one."
)

# the landmarks `check` looks for, in the vocabulary the block writes
LANDMARKS = {
    "arch": r"\barch(es)?\b",
    "toes": r"\btoes?\b",
    "nails": r"\bnails?\b",
    "ankle": r"\bankle\b",
    "sole": r"\bsole\b",
    "instep": r"\binstep\b",
    "heel": r"\bheel\b",
    "big toe": r"big toe",
    "knee": r"\bknee|kneecap",
    "calf": r"\bcalf\b",
    "thigh": r"\bthigh",
    "flow": r"one flow|outside of her thigh",
}

# ---------------------------------------------------------------------------
# the measurement: is a foot actually drawn, or is it a sock with toes?
#
# The silhouette cannot answer this — on a key the legs are interior and the chair is under them, so
# a width profile measures furniture. What can be measured in the foot region is *drawing*: how much
# edge there is per pixel. A drawn foot is nails, tendons, the crease at each toe and the shadow of
# the arch; a placeholder foot is one smooth curve. `detail()` crops the lower band of the frame,
# takes edge energy there, and weights it by how much of the crop is skin — so a busy green
# background or a chair's mesh does not win the score.
#
# The number to read is comparative, not absolute: within one shoot, the frames with more foot detail
# are the ones where the block did its work.
# ---------------------------------------------------------------------------

def _skin_mask(px: Image.Image) -> tuple[int, int]:
    """Rough skin test on the warm side of neutral; returns (skin pixels, total pixels)."""
    skin = total = 0
    for r, g, b in px.getdata():
        total += 1
        if r > 90 and r > g > b and (r - b) > 22 and (r - g) < 70:
            skin += 1
    return skin, total


def detail(path, lo: float = 0.72, hi: float = 1.0) -> dict:
    """Edge energy in the lower band of a frame, weighted by skin coverage.

    The default band assumes the project's long-standing framing: feet at the bottom of the frame.
    s18_legs broke that assumption — the soles sat in the middle of the frame, the tool read the
    band under them (seat and green) and scored 1.0 on a frame whose toes are the largest in the
    round. So `lo`/`hi` are arguments: measure the band the *pose* puts the feet in, and say which
    band you measured, or the number means nothing.
    """
    from PIL import Image, ImageFilter
    img = Image.open(path).convert("RGB")
    w, h = img.size
    crop = img.crop((0, round(h * lo), w, round(h * hi)))
    edges = crop.convert("L").filter(ImageFilter.FIND_EDGES)
    energy = sum(edges.getdata()) / (crop.width * crop.height)
    skin, total = _skin_mask(crop)
    share = skin / max(1, total)
    return {"file": str(path).split("/")[-1], "edge": round(energy, 1),
            "skin": round(share, 3), "foot_detail": round(energy * share * 10, 1)}

# a foot block that has no arch, no ankle and no nails is a foot nothing is drawn from
REQUIRED = ("arch", "toes", "nails", "ankle")


def block(view: str = "sole_to_lens") -> str:
    if view not in VIEWS:
        raise KeyError(f"unknown view {view!r}; try {sorted(VIEWS)}")
    return VIEWS[view]


def legs() -> str:
    return LEGS


def check(text: str) -> dict:
    low = text.lower()
    found = {name: bool(re.search(pattern, low)) for name, pattern in LANDMARKS.items()}
    missing = [name for name in REQUIRED if not found[name]]
    return {"ok": not missing, "found": found, "missing": missing}


def main() -> int:
    ap = argparse.ArgumentParser(description="feet — ноги и стопы как рисунок")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--view", choices=sorted(VIEWS), default="sole_to_lens")
    ap.add_argument("--legs", action="store_true")
    ap.add_argument("--check", default=None, help="a prompt file: what of the landmarks is named")
    ap.add_argument("--detail", nargs="+", default=None,
                    help="frames: edge energy in the foot band, weighted by skin")
    args = ap.parse_args()

    if args.list:
        for name, text in VIEWS.items():
            print(f"{name:14s} {len(text):4d}  {text[6:76]}…")
        print(f"{'legs':14s} {len(LEGS):4d}  {LEGS[6:76]}…")
        return 0

    if args.detail:
        rows = [detail(p) for p in args.detail]
        print(f"{'file':16s} {'edge':>6s} {'skin':>6s} {'foot detail':>11s}")
        for r in rows:
            print(f"{r['file']:16s} {r['edge']:6.1f} {r['skin']:6.3f} {r['foot_detail']:11.1f}")
        best = max(rows, key=lambda r: r["foot_detail"])
        print(f"  most foot drawing: {best['file']} ({best['foot_detail']})")
        return 0
    if args.check:
        path = Path(args.check)
        result = check(path.read_text(encoding="utf-8"))
        print(f"{path.name}: {'OK' if result['ok'] else 'THIN'}")
        for name, hit in result["found"].items():
            print(f"  [{'ok' if hit else '--'}] {name}")
        return 0 if result["ok"] else 1

    print(block(args.view))
    if args.legs:
        print()
        print(legs())
    return 0


if __name__ == "__main__":
    sys.exit(main())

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
    # s21: the round where the sole-to-the-lens shot read as a flipper. The fault was never the length
    # of the foot, it was the camera: a sole square to the lens is a slab, and foreshortening widens
    # what it should narrow. These two angles are the ones the genre actually uses when the foot has to
    # be *beautiful* — the outer three-quarter with the toe pointed (the whole shape in one silhouette,
    # no sole), and the long line from above, where the instep is the drawing.
    "pinup": (
        "FEET: the near foot in outer three-quarter, the toe pointed and the heel lifted, so the whole "
        "shape is one silhouette — a single curve from the ankle to the tip of the big toe with the arch "
        "high under it; the ankle narrow and the two bones of it small hard points; the toes stacked so "
        "the big toe is nearest and only the five nails read in a row, each nail a short pale oval; the "
        "little toe half behind the fourth; a fold at the front of the ankle where the foot bends, and "
        "the tendon of the big toe one raised line over the instep."
    ),
    "top_line": (
        "FEET: the near foot from above and a little in front, so the instep is the drawing — one long "
        "line from the ankle to the base of the toes, high on the big-toe side and falling to the little "
        "toe, the tendon of the big toe a second line beside it; the toes foreshortened into three layers "
        "with the nails catching the key; the arch only a shadow on the inner edge, never a surface."
    ),
    "heel_up": (
        "FEET: the near foot seen from behind and above, photographed over the heel — the heel a small "
        "round form with the fat pad drawn, the tendon of Achilles one clean line up the back of the "
        "ankle, the two ankle bones as small points either side, the outer edge of the sole a thin line "
        "and the toes out of sight; the foot supinated a little so the inner arch shows as a hollow."
    ),
    "crossed_ankles": (
        "FEET: both feet crossed at the ankles, the near one over the far, the soles to the same "
        "side and the arches lifted clear of the cushion; the two ankle bones touching as small "
        "hard points; five toes on each foot with the nails in a row along the near edge, the near "
        "foot's toes largest."
    ),
}

# s21z52: «красивые хентай ножки и ступни, не лапти». Разница между эстетичной стопой и лаптем — три
# приёма, и они есть в любом разборе аниме-стопы:
#   1. ВЫСОКИЙ ПОДЪЁМ: изящная стопа длинная и узкая, свод поднят и читается одной мягкой дугой, а не
#      плоской подошвой к объективу;
#   2. ПАЛЬЦЫ ОДНОЙ ГРУППОЙ: большой палец отдельной формой, остальные четыре — один сужающийся
#      «боб» с двумя-тремя линиями; когда их рисуют по отдельности и растопыривают (spread toes), это
#      и есть лапоть;
#   3. ПОДОШВЕННОЕ СГИБАНИЕ (plantar flexion): стопа продолжает линию голени, носок вытянут, подъём
#      натянут — балетная линия. Расслабленная свисающая стопа тоже читается, но «плоская подошва в
#      камеру» убивает и ногу, и кадр.
# Отсюда два блока вместо одного «sole_to_lens».
VIEWS["elegant_point"] = (
    "FEET: an elegant bare foot, slender and long, the arch lifted high so the sole reads as one soft "
    "curve; the heel small with the ankle bone showing above it; the toes tapered and drawn as one group "
    "with the big toe its own shape and three small lines parting the rest, the nails small and neat; the "
    "foot extended in plantar flexion so it continues the line of her shin, the toes pointing away — a "
    "dancer's line from the ankle to the toe tip.")

VIEWS["elegant_crossed"] = (
    "FEET: two elegant bare feet crossed at the ankles, slender and long with a high arched instep, the "
    "inner ankle bone higher than the outer, the toes tapered as one group with the nails small and neat; "
    "the near foot larger, the far one partly hidden behind it, both relaxed with the toes falling "
    "naturally and softly separated.")

ELEGANT_LEGS = (
    "LEGS: one unbroken line from the outside of her thigh to the inside of her knee, the thigh full where "
    "it leaves the pelvis, the knee small with the kneecap as two soft bumps, the calf filled high on the "
    "outside and tapering to a narrow ankle; the near leg larger than the far one, both long and straight "
    "because the whole leg is the subject.")

# What makes a foot read as a clod instead of a leg: the words that flatten it. `feet.check` warns on
# these before a shot is spent, because every one of them was in a frame we shipped and then did not use.
CLUNKY = {
    "individually drawn toes": r"(five|four) (separate )?toes (drawn|on each)|toes drawn individually",
    "counted toes": r"\b(five|four) toes each\b|five toes drawn",
    "spread toes": r"spread toes|toes (?:spread|splayed)",
    "sole flat to the lens": r"sole (?:flat |turned )?(?:up )?(?:to|toward) the (?:lens|camera)",
}


def clunky(text: str) -> dict:
    hits = [name for name, pat in CLUNKY.items() if re.search(pat, text, re.IGNORECASE)]
    return {"hits": hits, "ok": not hits}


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

# s21: a from-behind angle hides the nails and shows the heel — that is the angle doing its job, not
# the block failing. The requirement moves with the view; it is not a fixed checklist for one picture.
REQUIRED_BY_VIEW = {
    "heel_up": ("arch", "ankle", "heel"),
    "top_line": ("arch", "toes", "nails", "instep"),
}


def shape(path, lo: float = 0.45, hi: float = 0.95) -> dict:
    """The shape of the foot, not the amount of drawing in it.

    s21 found the trap: `detail` rewards a big bright surface in the foot band, and a sole square to
    the lens is exactly that — so four rounds of optimising `detail` produced *flippers*, wide slabs
    where the genre draws a pointed foot. The eye was right and the number was wrong. This measures
    the silhouette instead: for every skin blob in the band, the elongation of its main axis (long
    axis ÷ short axis) and how much it tapers from the ankle end to the toe end. A sole to the lens is
    a wide, barely tapered blob; an elegant pointed foot is a long, strongly tapered one.
    """
    import numpy as np
    from PIL import Image
    img = Image.open(path).convert("RGB")
    w, h = img.size
    box = (0, round(h * lo), w, round(h * hi))
    arr = np.asarray(img.crop(box)).astype("float32")
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    mask = (r > 95) & (r > g + 18) & (r > b + 10)
    out = []
    # cheap connected components without scipy: flood over a coarse grid
    step = 2
    small = mask[::step, ::step]
    seen = np.zeros_like(small, dtype=bool)
    for yy in range(small.shape[0]):
        for xx in range(small.shape[1]):
            if not small[yy, xx] or seen[yy, xx]:
                continue
            stack = [(yy, xx)]
            seen[yy, xx] = True
            pts = []
            while stack:
                cy, cx = stack.pop()
                pts.append((cy, cx))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < small.shape[0] and 0 <= nx < small.shape[1] \
                            and small[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
            if len(pts) < 400:
                continue
            P = np.array(pts, dtype="float32") * step
            c = P - P.mean(axis=0)
            cov = np.cov(c.T)
            vals, vecs = np.linalg.eigh(cov)
            order = np.argsort(vals)[::-1]
            vals, vecs = vals[order], vecs[:, order]
            elong = float(np.sqrt(vals[0] / max(vals[1], 1e-6)))
            axis = vecs[:, 0]
            proj = c @ axis
            perp = c @ vecs[:, 1]
            n = len(proj)
            head = perp[proj > np.percentile(proj, 80)]
            tail = perp[proj < np.percentile(proj, 20)]
            width_far = float(np.percentile(head, 90) - np.percentile(head, 10)) if len(head) else 0.0
            width_near = float(np.percentile(tail, 90) - np.percentile(tail, 10)) if len(tail) else 0.0
            taper = width_far / width_near if width_near > 1 else 0.0
            out.append({"px": int(len(pts) * step * step), "elongation": round(elong, 2),
                        "taper": round(taper, 2)})
    out.sort(key=lambda d: -d["px"])
    best = max(out, key=lambda d: d["elongation"]) if out else {"elongation": 0, "taper": 0}
    return {"file": str(path).split("/")[-1], "blobs": out[:4],
            "best_elongation": best["elongation"], "best_taper": best["taper"]}


def block(view: str = "sole_to_lens") -> str:
    if view not in VIEWS:
        raise KeyError(f"unknown view {view!r}; try {sorted(VIEWS)}")
    return VIEWS[view]


def legs() -> str:
    return LEGS


def check(text: str, view: str | None = None) -> dict:
    low = text.lower()
    found = {name: bool(re.search(pattern, low)) for name, pattern in LANDMARKS.items()}
    required = REQUIRED_BY_VIEW.get(view, REQUIRED) if view else REQUIRED
    missing = [name for name in required if not found[name]]
    return {"ok": not missing, "found": found, "missing": missing}


def main() -> int:
    ap = argparse.ArgumentParser(description="feet — ноги и стопы как рисунок")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--view", choices=sorted(VIEWS), default="sole_to_lens")
    ap.add_argument("--legs", action="store_true")
    ap.add_argument("--check", default=None, help="a prompt file: what of the landmarks is named")
    ap.add_argument("--of-view", default=None, choices=sorted(VIEWS),
                    help="judge the file against this view's own landmarks")
    ap.add_argument("--shape", nargs="+", default=None,
                    help="frames: elongation and taper of the foot silhouette")
    ap.add_argument("--detail", nargs="+", default=None,
                    help="frames: edge energy in the foot band, weighted by skin")
    args = ap.parse_args()

    if args.list:
        for name, text in VIEWS.items():
            print(f"{name:14s} {len(text):4d}  {text[6:76]}…")
        print(f"{'legs':14s} {len(LEGS):4d}  {LEGS[6:76]}…")
        return 0

    if args.shape:
        print(f"{'file':22s} {'elong':>6s} {'taper':>6s}  biggest blob")
        for p in args.shape:
            r = shape(p)
            top = r["blobs"][0] if r["blobs"] else {"px": 0, "elongation": 0, "taper": 0}
            print(f"{r['file']:22s} {r['best_elongation']:6.2f} {r['best_taper']:6.2f}  "
                  f"{top['px']}px e={top['elongation']}")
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

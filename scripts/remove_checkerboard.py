#!/usr/bin/env python3
"""Снимает запечённую в кадре шахматку «прозрачности» и делает настоящую альфу.

Почему так: генератор иногда рисует шахматку как узор внутри RGB-файла. Это не
альфа, и простое «убрать белое» съедает белые носки и блики на коже.

Алгоритм:
  1. Фон определяется заливкой от краёв кадра: заливка ходит по нейтральным
     светлым пикселям и упирается в контур персонажа. Внутренние белые области
     (носки, бельё, блики) до неё не достаются.
  2. Замкнутые участки шахматки (просветы в сетке кресла, щели между рукой и
     спинкой) ищутся отдельно — но только по настоящей периодичности узора:
     у пикселя должен быть «партнёр» через 6-14 px с другим тоном. Гладкая
     светлая ткань периодичности не даёт и остаётся нетронутой.
  3. Такие просветы не вырезаются, а закрашиваются тёмным тоном сетки кресла:
     дырки в спинке физически читаются как тень, а не как фон.
  4. Край альфы слегка размывается, чтобы не было пилы.

Использование:
    python3 scripts/remove_checkerboard.py in.png out.png
    python3 scripts/remove_checkerboard.py folder/     # *.png -> *_alpha.png
"""

from __future__ import annotations

import sys
from collections import deque
from pathlib import Path

try:
    from PIL import Image, ImageFilter
except ImportError:  # pragma: no cover
    sys.exit("нужен pillow: pip install --break-system-packages pillow")

MESH_FILL = (26, 26, 29)


def neutral(v: int, r: int, g: int, b: int) -> bool:
    return max(r, g, b) - min(r, g, b) <= 10 and v >= 150


def bg_candidate(p: tuple[int, int, int]) -> bool:
    r, g, b = p
    v = (r + g + b) / 3
    return neutral(int(v), r, g, b)


def periodic(px, w: int, h: int, x: int, y: int) -> bool:
    """Есть ли рядом (6-14 px) пиксель другого тона — признак сетки шахматки."""
    base = sum(px[x, y]) / 3
    for d in (6, 7, 8, 9, 10, 11, 12, 13, 14):
        for nx, ny in ((x + d, y), (x - d, y), (x, y + d), (x, y - d)):
            if 0 <= nx < w and 0 <= ny < h:
                q = px[nx, ny]
                if bg_candidate(q) and abs(sum(q) / 3 - base) >= 28:
                    return True
    return False


def cut(src: Image.Image) -> Image.Image:
    rgb = src.convert("RGB")
    w, h = rgb.size
    px = rgb.load()

    inside_bg = bytearray(w * h)  # 1 = фон, до которого дошла заливка
    q: deque[tuple[int, int]] = deque()

    def seed(x: int, y: int) -> None:
        i = y * w + x
        if not inside_bg[i] and bg_candidate(px[x, y]):
            inside_bg[i] = 1
            q.append((x, y))

    for x in range(w):
        seed(x, 0)
        seed(x, h - 1)
    for y in range(h):
        seed(0, y)
        seed(w - 1, y)

    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h:
                i = ny * w + nx
                if not inside_bg[i] and bg_candidate(px[nx, ny]):
                    inside_bg[i] = 1
                    q.append((nx, ny))

    alpha = Image.new("L", (w, h), 255)
    ap = alpha.load()
    filled = 0

    # 2-3. замкнутые участки шахматки -> тёмный тон сетки
    seen = bytearray(w * h)
    for sy in range(h):
        for sx in range(w):
            i = sy * w + sx
            if seen[i] or inside_bg[i] or not bg_candidate(px[sx, sy]):
                continue
            comp: list[tuple[int, int]] = []
            q2: deque[tuple[int, int]] = deque([(sx, sy)])
            seen[i] = 1
            per = 0
            while q2:
                cx, cy = q2.popleft()
                comp.append((cx, cy))
                if periodic(px, w, h, cx, cy):
                    per += 1
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < w and 0 <= ny < h:
                        j = ny * w + nx
                        if not seen[j] and not inside_bg[j] and bg_candidate(px[nx, ny]):
                            seen[j] = 1
                            q2.append((nx, ny))
            if len(comp) >= 24 and per / len(comp) > 0.55:
                for cx, cy in comp:
                    px[cx, cy] = MESH_FILL
                    filled += 1

    for y in range(h):
        for x in range(w):
            if inside_bg[y * w + x]:
                ap[x, y] = 0

    # 5. кайма: снимаем нейтрально-светлые пиксели, прилипшие к прозрачной зоне,
    #    и подрезаем контур на 1 px — это убирает белый ореол от шахматки,
    #    не задевая внутренние белые области (носки, топ), у которых соседи непрозрачны
    for _ in range(3):
        kill = []
        for y in range(h):
            for x in range(w):
                if ap[x, y] == 0:
                    continue
                r, g, b = px[x, y]
                v = (r + g + b) / 3
                if not neutral(int(v), r, g, b):
                    continue
                t = 0
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and ap[nx, ny] == 0:
                        t += 1
                if t >= 2 and v >= 170:
                    kill.append((x, y))
        if not kill:
            break
        for x, y in kill:
            ap[x, y] = 0

    alpha = alpha.filter(ImageFilter.MinFilter(3))
    alpha = alpha.filter(ImageFilter.GaussianBlur(0.5))
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    print(f"{src.filename or 'image'}: size={src.size} mesh_patches={filled}")
    return out


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    src = Path(sys.argv[1])
    files = sorted(src.glob("*.png")) if src.is_dir() else [src]
    for f in files:
        if f.name.endswith("_alpha.png"):
            continue
        dst = f.with_name(f.stem + "_alpha.png") if src.is_dir() else Path(sys.argv[2])
        out = cut(Image.open(f))
        out.save(dst)
        print(f"  -> {dst.name} alpha={out.getchannel('A').getextrema()} mode={out.mode}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

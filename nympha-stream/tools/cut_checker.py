#!/usr/bin/env python3
"""Вырезание спрайта с шахматного/ровного фона.

    python3 nympha-stream/tools/cut_checker.py in.png out.png

Алгоритм (без нейросетей, предсказуемый):
1. фон-кандидат = светлые пиксели с низкой насыщенностью ИЛИ цвет кромки кадра;
2. плюс плоская заливка, примыкающая к нижней кромке (нарисованная столешница);
3. остаются только связные с краем кадра области — светлые блики внутри
   персонажа не выедаются;
4. объект = компоненты в центре кадра; усадка на 1 px снимает светлый ореол;
5. альфа размывается на 0.8 px, чтобы край не был ступенькой.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

LIGHT_MEAN = 231.0
LIGHT_SAT = 12.0
RING_TOL = 20.0
FLAT_TOL = 28.0
FLAT_MIN_SHARE = 0.04


def _top_colors(pixels: np.ndarray, k: int = 3, step: int = 8) -> np.ndarray:
    q = (pixels // step * step)
    uniq, counts = np.unique(q, axis=0, return_counts=True)
    return uniq[np.argsort(-counts)[:k]].astype(np.float32)


def table_top(rgb: np.ndarray) -> int | None:
    """Верхняя кромка плоской столешницы у нижнего края кадра (или None)."""
    h, w, _ = rgb.shape
    band = rgb[:, int(w * 0.25):int(w * 0.75)]
    flat = np.zeros(h, bool)
    for y in range(h):
        row = band[y]
        if row.std() < 9 and row.mean() < 235:
            flat[y] = True
    y = h - 1
    while y >= 0 and flat[y]:
        y -= 1
    top = y + 1
    # стол должен быть заметным: не меньше 4% высоты
    return top if (h - top) > 0.04 * h else None


def build_bg_mask(rgb: np.ndarray) -> np.ndarray:
    sat = rgb.max(2) - rgb.min(2)
    ring = np.concatenate([
        rgb[0:2].reshape(-1, 3), rgb[-2:].reshape(-1, 3),
        rgb[:, 0:2].reshape(-1, 3), rgb[:, -2:].reshape(-1, 3),
    ])
    # фон — это только цвета рамки кадра, а не «всё светлое»:
    # иначе светлые складки одежды выедаются вместе с шахматкой
    colors = _top_colors(ring)
    cand = np.zeros(sat.shape, bool)
    for c in colors:
        # тёмный цвет рамки — это скруглённый угол, а не фон
        if float(np.mean(c)) < 170:
            continue
        cand |= np.linalg.norm(rgb - c, axis=2) < RING_TOL
    cand &= (sat < LIGHT_SAT) & (rgb.mean(2) > LIGHT_MEAN - 12)

    lab, n = ndimage.label(cand)
    edge = {int(v) for v in np.unique(np.concatenate([
        lab[0], lab[-1], lab[:, 0], lab[:, -1]])) if v}
    areas = ndimage.sum(cand, lab, range(1, n + 1))
    # крупные карманы шахматки внутри силуэта — тоже фон (мелкие блики не трогаем)
    big = {i + 1 for i, a in enumerate(areas) if a > 600}
    bg = np.isin(lab, list(edge | big))

    top = table_top(rgb)
    if top is not None:
        bg[top:] = True          # столешница рисуется отдельным слоем сцены
    return bg


def _edge_only(lab: np.ndarray) -> np.ndarray:
    """Только компоненты, касающиеся рамки кадра: внутренние «дыры» не фон."""
    edge = {int(v) for v in np.unique(np.concatenate([
        lab[0], lab[-1], lab[:, 0], lab[:, -1]])) if v}
    return np.isin(lab, list(edge))


def _fill_small_holes(fg: np.ndarray, max_area: int) -> np.ndarray:
    holes = ~fg
    lab, n = ndimage.label(holes)
    if n == 0:
        return fg
    areas = ndimage.sum(holes, lab, range(1, n + 1))
    keep = [i + 1 for i, a in enumerate(areas) if a <= max_area]
    fg = fg | np.isin(lab, keep)
    return fg


def clear_table_rows(rgb: np.ndarray, fg: np.ndarray) -> np.ndarray:
    """Срезает нарисованную столешницу: сплошные плоские строки у нижнего края."""
    h, w = fg.shape
    for y in range(h - 1, int(h * 0.55), -1):
        row = rgb[y]
        if fg[y].mean() > 0.9 and row.std() < 14 and row.mean() < 235:
            fg[y] = False
        else:
            break
    return fg


def cut(src: Path, dst: Path, feather: float = 0.8) -> dict:
    rgb = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
    bg = build_bg_mask(rgb)
    # border_value=1: морфология не должна «съедать» рамку кадра
    bg = ndimage.binary_closing(bg, np.ones((9, 9)), border_value=1)
    bg = _edge_only(ndimage.label(bg)[0])   # закрытие не должно создавать острова

    fg = ~bg
    lab2, n2 = ndimage.label(fg)
    areas = ndimage.sum(fg, lab2, range(1, n2 + 1))
    # оставляем компоненты, дотягивающиеся до середины по высоте (тело, волосы)
    fg = np.isin(lab2, [i + 1 for i, a in enumerate(areas) if a > 0.015 * fg.size])
    fg = ndimage.binary_closing(fg, np.ones((7, 7)), border_value=0)
    fg = _fill_small_holes(fg, 400)
    fg = clear_table_rows(rgb, fg)
    for _ in range(2):                       # усадка: снимает светлый ореол
        fg = ndimage.binary_erosion(fg, np.ones((3, 3)))

    alpha = Image.fromarray((fg * 255).astype(np.uint8))
    if feather > 0:
        alpha = alpha.filter(ImageFilter.GaussianBlur(feather))

    out = Image.open(src).convert("RGBA")
    out.putalpha(alpha)
    # окрашиваем бахрому в цвет тела: светлый ореол больше не читается
    arr = np.asarray(out).astype(np.float32)
    al = arr[:, :, 3] / 255.0
    tint = (0.72 + 0.28 * al)[:, :, None]
    arr[:, :, :3] *= tint
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst)

    a = np.asarray(out)[:, :, 3]
    return {
        "file": dst.name,
        "size": out.size,
        "transparent": round(float((a < 8).mean() * 100), 1),
        "soft_edge": round(float(((a > 8) & (a < 248)).mean() * 100), 1),
    }


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__)
        sys.exit(1)
    print(cut(Path(args[0]), Path(args[1])))


if __name__ == "__main__":
    main()

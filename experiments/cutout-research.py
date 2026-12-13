#!/usr/bin/env python3
"""Вырезание плейта с шахматного фона в настоящий RGBA.

Принцип: фон не угадывается, а **моделируется**. Шахматка AI-генератора —
это две яркости с дробным шагом клетки (кадр часто апскейлен, поэтому шаг не
целый: например 9.90 px при 843 px ширины вместо ровных 10). Модель подгоняется
по кромке кадра, затем синтетическая шахматка сравнивается с реальной картинкой.

Из этого следует главное свойство: **просветы сетки кресла внутри контура
тоже прозрачны** — они лежат на той же решётке, что и внешний фон, и заливка
от кромки им больше не нужна.

Белый носок и кремовый топ не страдают: их яркость не совпадает с ожидаемым
цветом клетки и они лежат не на решётке.

    python3 scripts/cutout.py in.png out.png
    python3 scripts/cutout.py <папка> <папка_результата>
    python3 scripts/cutout.py in.png out.png --debug
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi


# ------------------------------------------------------------------ модель


def _edge_bands(lum: np.ndarray, n: int = 14) -> list[np.ndarray]:
    return [lum[:n], lum[-n:], lum[:, :n].T, lum[:, -n:].T]


def estimate_lattice(lum: np.ndarray) -> tuple[float, float, float, float, float]:
    """(шаг клетки, ox, oy, тёмная яркость, светлая яркость) по кромке."""
    hist, be = np.histogram(lum[::3, ::3], bins=128, range=(0, 256))
    peaks = np.argsort(hist)[::-1]
    lobes: list[float] = []
    for p in peaks:
        v = float((be[p] + be[p + 1]) / 2)
        if all(abs(v - l) > 25 for l in lobes):
            lobes.append(v)
        if len(lobes) == 2:
            break
    if len(lobes) < 2:
        lobes = [float(np.percentile(lum, 3)), float(np.percentile(lum, 97))]
    low, high = sorted(lobes)

    best = (1e9, 10.0, 0.0, 0.0)
    for step in np.arange(8.0, 14.0, 0.05):
        for oy in np.arange(0.0, step, 2.0):
            for ox in np.arange(0.0, step, 2.0):
                err = 0.0
                for band in _edge_bands(lum):
                    ys = (np.arange(band.shape[0]) - oy) / step
                    xs = (np.arange(band.shape[1]) - ox) / step
                    par = (np.floor(ys)[:, None] + np.floor(xs)[None, :]).astype(int) % 2
                    synth = np.where(par == 0, low, high)
                    err += float(np.abs(band - ndi.gaussian_filter(synth, 0.8)).mean())
                if err < best[0]:
                    best = (err, float(step), float(ox), float(oy))
    _, step, ox, oy = best
    return step, ox, oy, low, high


def synth_checker(h: int, w: int, step: float, ox: float, oy: float,
                  low: float, high: float) -> np.ndarray:
    ys = (np.arange(h) - oy) / step
    xs = (np.arange(w) - ox) / step
    par = (np.floor(ys)[:, None] + np.floor(xs)[None, :]).astype(int) % 2
    return np.where(par == 0, low, high)


# ------------------------------------------------------------------- маска


def build_mask(rgb: np.ndarray, tol: float = 14, debug: bool = False) -> np.ndarray:
    lum = rgb.mean(axis=2)
    h, w = lum.shape
    step, ox, oy, low, high = estimate_lattice(lum)
    synth = ndi.gaussian_filter(synth_checker(h, w, step, ox, oy, low, high), 0.8)

    # Шахматка АХРОМАТИЧНА, кожа и кремовый топ — нет. Без этой проверки светлая
    # кожа попадает в допуск по яркости и вырезается изнутри (проверено).
    spread = rgb.max(axis=2) - rgb.min(axis=2)

    # Апскейл размывает часть фона неравномерно (одни клетки резкие, другие
    # размазаны до 223/235 вместо 194/246). Поэтому сравниваем с несколькими
    # уровнями размытия модели и берём лучшее совпадение по каждому пикселю.
    base = synth_checker(h, w, step, ox, oy, low, high)
    err = np.full((h, w), 1e9, np.float32)
    for sigma in (0.8, 1.6, 2.6, 4.0, 6.0):
        err = np.minimum(err, np.abs(lum - ndi.gaussian_filter(base, sigma)))
    on = (err < tol) & (spread < 7)

    # 1 px дилатации смыкает переходную кайму между клетками: без этого маска
    # рассыпается на тысячи кусочков и заливка от кромки не проходит
    bgish = ndi.binary_dilation(on, np.ones((2, 2)))

    lbl, _ = ndi.label(bgish)
    ring = np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]))
    ring = ring[ring != 0]
    bg = np.isin(lbl, ring)

    fig = ~bg
    fig = ndi.binary_opening(fig, np.ones((3, 3)))
    lbl, n = ndi.label(fig)
    if n == 0:
        return np.ones((h, w), bool)
    sizes = ndi.sum(fig, lbl, range(1, n + 1))
    # все заметные куски фигуры: руки и пряди волос бывают отдельными островами
    keep = [i + 1 for i, s in enumerate(sizes) if s >= 3000]
    main = np.isin(lbl, keep) if keep else lbl == (int(np.argmax(sizes)) + 1)

    # просветы сетки: решётка внутри главного объекта, не связанная с внешним фоном
    inner = on & ~bg & ndi.binary_dilation(main, np.ones((9, 9)))
    inner = ndi.binary_opening(inner, np.ones((2, 2)))
    inner = ndi.binary_closing(inner, np.ones((3, 3)))
    mask = ndi.binary_fill_holes(main | inner)

    # Прямоугольники фона, замкнутые рукой/креслом, попадают в `main` как
    # внутренняя область и fill_holes их сохраняет. Поэтому вычитаем пиксели,
    # которые строго лежат на решётке, уже после заливки.
    mask = mask & ~on

    # Оставшиеся внутренние «дырки» решаются по содержимому: фон ахроматичен и
    # по яркости попадает в диапазон шахматки, блик на теле — нет. Иначе
    # fill_holes заклеивает кусок фона между рукой, волосами и подлокотником.
    holes = ndi.binary_fill_holes(mask) & ~mask
    hl, hn = ndi.label(holes)
    if hn:
        sums = ndi.sum(holes, hl, range(1, hn + 1))
        keep_hole = np.zeros(hn + 1, bool)
        for i in range(1, hn + 1):
            if sums[i - 1] < 120:
                keep_hole[i] = False          # мусор — закрасить
                continue
            sel = hl == i
            hole_spread = float(spread[sel].mean())
            hole_lum = float(lum[sel].mean())
            is_background = hole_spread < 8.0 and (low - 35) <= hole_lum <= (high + 35)
            keep_hole[i] = is_background      # True = оставить прозрачным
        holes_to_fill = np.isin(hl, [i for i in range(1, hn + 1) if not keep_hole[i]])
        mask = mask | holes_to_fill

    print(f'  решётка: шаг {step:.2f}px, фаза ({ox:.0f},{oy:.0f}), '
          f'яркости {low:.0f}/{high:.0f}, фон {100 * bg.mean():.1f}%')
    if debug:
        Image.fromarray((mask * 255).astype(np.uint8)).save('/tmp/_cutout_mask.png')
    return mask


# -------------------------------------------------------------------- край


def refine_edge(rgb: np.ndarray, mask: np.ndarray, scale: float = 0.5,
                iterations: int = 300) -> np.ndarray:
    try:
        from skimage.filters import gaussian
        from skimage.segmentation import active_contour
    except Exception:
        return mask

    h, w, _ = rgb.shape
    sw, sh = max(int(w * scale), 32), max(int(h * scale), 32)
    small = np.asarray(Image.fromarray(rgb).resize((sw, sh), Image.LANCZOS))
    gray = gaussian(small.mean(axis=2) / 255.0, 1.2)

    m = np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).resize((sw, sh), Image.BILINEAR)) > 127
    if not m.any():
        return mask
    boundary = m & ~ndi.binary_erosion(m, np.ones((3, 3)))
    ys, xs = np.nonzero(boundary)
    if ys.size < 80:
        return mask
    ang = np.arctan2(ys - ys.mean(), xs - xs.mean())
    order = np.argsort(ang)
    ys, xs = ys[order], xs[order]
    idx = np.linspace(0, len(ys) - 1, min(len(ys), 1400)).astype(int)
    snake = np.stack([ys[idx], xs[idx]], axis=1).astype(float)

    try:
        snake = active_contour(gray, snake, alpha=0.012, beta=14, gamma=0.002,
                               max_num_iter=iterations)
    except Exception:
        return mask

    canvas = Image.new('L', (sw, sh), 0)
    ImageDraw.Draw(canvas).polygon([(float(x), float(y)) for y, x in snake], fill=255)
    up = np.asarray(canvas.resize((w, h), Image.BILINEAR)) > 127
    # контур может откусить тонкие пряди — возвращаем всё, что было в маске
    # и лежит не дальше 3 px от нового контура
    near = ndi.binary_dilation(up, np.ones((5, 5)))
    return ndi.binary_fill_holes(up | (mask & near))


# -------------------------------------------------------------------- альфа


def to_rgba(rgb: np.ndarray, mask: np.ndarray, bg_level: float,
            feather: float = 1.0) -> Image.Image:
    m = ndi.gaussian_filter(mask.astype(np.float32), feather)
    m = np.clip((m - 0.30) / 0.50, 0.0, 1.0)
    alpha = (m * 255).astype(np.uint8)

    out = rgb.astype(np.float32).copy()
    edge = (m > 0.02) & (m < 0.98)
    if edge.any():
        a = m[edge][:, None]
        out[edge] = np.clip((rgb[edge].astype(np.float32) - (1 - a) * bg_level)
                            / np.maximum(a, 0.20), 0, 255)

    # Светлая «пыль» по кромке сетки кресла: ахроматичные яркие пиксели вплотную
    # к прозрачности — это остатки шахматки, а не ткань. Белый носок при этом
    # цел: он не граничит с прозрачностью (вокруг кожа и кресло).
    # Действуем не по пикселям, а по связным пятнам: белый носок — крупная
    # область, а мусор шахматки — россыпь точек до ~100 px. Так носок цел.
    bright_neutral = (rgb.mean(axis=2) > 168) & ((rgb.max(axis=2) - rgb.min(axis=2)) < 12)
    near_hole = ndi.binary_dilation(alpha == 0, np.ones((5, 5)))
    cand = bright_neutral & near_hole & (alpha > 0)
    lbl, n = ndi.label(cand)
    if n:
        sizes = ndi.sum(cand, lbl, range(1, n + 1))
        speck = np.isin(lbl, [i + 1 for i, sz in enumerate(sizes) if sz <= 120])
        alpha = np.where(speck, 0, alpha).astype(np.uint8)

    rgba = np.dstack([out.astype(np.uint8), alpha])
    rgba[alpha == 0] = 0
    return Image.fromarray(rgba, 'RGBA')


def flat_background(rgb: np.ndarray) -> bool:
    """Ровная заливка вместо шахматки: разброс яркости по кромке кадра мал."""
    band = np.concatenate([rgb[:8].reshape(-1, 3), rgb[-8:].reshape(-1, 3),
                           rgb[:, :8].reshape(-1, 3), rgb[:, -8:].reshape(-1, 3)])
    lum = band.mean(axis=1)
    return float(np.percentile(lum, 97) - np.percentile(lum, 3)) < 40


def build_flat_mask(rgb: np.ndarray) -> np.ndarray:
    """Вырезание с ровной заливки: заливка от кромки + заливка замкнутых зон."""
    h, w, _ = rgb.shape
    band = np.concatenate([rgb[:8].reshape(-1, 3), rgb[-8:].reshape(-1, 3),
                           rgb[:, :8].reshape(-1, 3), rgb[:, -8:].reshape(-1, 3)])
    base = np.median(band, axis=0)
    dist = np.abs(rgb - base).max(axis=2)
    tol = max(12.0, float(np.percentile(dist[:8], 98)) + 6)

    flat = dist < tol
    lbl, _ = ndi.label(flat)
    ring = np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]))
    ring = ring[ring != 0]
    bg = np.isin(lbl, ring)

    fig = ndi.binary_opening(~bg, np.ones((3, 3)))
    lbl, n = ndi.label(fig)
    if n == 0:
        return np.ones((h, w), bool)
    sizes = ndi.sum(fig, lbl, range(1, n + 1))
    keep = [i + 1 for i, sz in enumerate(sizes) if sz >= 3000]
    main = np.isin(lbl, keep) if keep else lbl == (int(np.argmax(sizes)) + 1)

    # замкнутые куски фона внутри контура (между ногами, под креслом)
    holes = ndi.binary_fill_holes(main) & ~main
    hl, hn = ndi.label(holes)
    if hn:
        sums = ndi.sum(holes, hl, range(1, hn + 1))
        fill = np.isin(hl, [i + 1 for i, sz in enumerate(sums) if sz < 120])
        main = main | fill
    print(f'  ровный фон: эталон {base.round(0)}, допуск {tol:.0f}')
    return main


def cut(src: Path, dst: Path, debug: bool = False) -> None:
    rgb = np.asarray(Image.open(src).convert('RGB'))
    lum = rgb.mean(axis=2)

    if flat_background(rgb):
        mask = build_flat_mask(rgb)
        out = to_rgba(rgb, mask, bg_level=float(np.median(lum[:8])))
        dst.parent.mkdir(parents=True, exist_ok=True)
        out.save(dst)
        a = np.asarray(out)[..., 3]
        ring = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
        print(f'{src.name}: прозрачно {100 * (a == 0).mean():.1f}% | '
              f'кромка кадра пуста на {100 * (ring == 0).mean():.1f}% -> {dst}')
        return

    step, ox, oy, low, high = estimate_lattice(lum)
    mask = build_mask(rgb, debug=debug)
    # refine_edge отключён: active_contour на этой картинке срезает тонкие
    # ножки кресла и пряди. Маска по решётке даёт более честный край.
    # mask = refine_edge(rgb, mask)
    out = to_rgba(rgb, mask, bg_level=(low + high) / 2)
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst)

    a = np.asarray(out)[..., 3]
    ring = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    print(f'{src.name}: прозрачно {100 * (a == 0).mean():.1f}% | '
          f'мягкий край {100 * ((a > 0) & (a < 255)).mean():.1f}% | '
          f'кромка кадра пуста на {100 * (ring == 0).mean():.1f}% -> {dst}')


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    debug = '--debug' in sys.argv
    if len(args) != 2:
        print(__doc__)
        return 1
    s, d = Path(args[0]), Path(args[1])
    if s.is_dir():
        for f in sorted(s.glob('*.png')):
            cut(f, d / f.name, debug=debug)
    else:
        cut(s, d, debug=debug)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

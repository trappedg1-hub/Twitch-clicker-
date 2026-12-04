#!/usr/bin/env python3
"""Chroma-key a generated concept plate into the game's canonical plate box.

    green-screen master -> connected-background matte -> despill -> 1024x1526 WebP

Why not a per-pixel threshold: the leather chair and the black hair pick up a
green bounce from the screen, so a naive key punches holes in them, and an
un-premultiply pass then turns those holes magenta. Instead the matte is built
from green-dominant *connected regions*: every border-connected background region
AND every enclosed green pocket (between hair locks, arm and torso, chair spokes)
at least MIN_POCKET_AREA pixels large becomes transparent, while tiny green bounce
specks inside dark hair stay solid. A 1px alpha erosion plus clamping green to the
neighbouring red/blue level removes the edge fringe.

The final box is not negotiable: `HeroineRig.PLATE_W/H` is 1024x1526 and four
test files reject any plate that is not 1024x1526 with an alpha layer.

Usage:
    python3 scripts/key_plate.py IN.png OUT.webp [--preview OUT_preview.png]
"""
from __future__ import annotations

import argparse
from collections import deque
import sys

from PIL import Image, ImageChops, ImageFilter

PLATE_W, PLATE_H = 1024, 1526

# g - max(r, b) above this is a green-screen candidate.
GREEN_CANDIDATE = 25
# Enclosed green pockets smaller than this are hair/leather green bounce, not key holes.
MIN_POCKET_AREA = 24
# An enclosed pocket must contain at least one PURE chroma-key seed pixel. Dark olive
# mesh weave on a chair backrest mixes green spill with black threads (g ~ 60-130),
# whereas true key between chair spokes / arm and torso is saturated #00FF00.
PURE_SEED_G = 180
PURE_SEED_DOMINANCE = 120
# Headroom added before clamping the green channel (kills the bounce).
DESPILL_HEADROOM = 8


def build_matte(img: Image.Image) -> Image.Image:
    r, g, b = img.split()
    dominance = ImageChops.subtract(g, ImageChops.lighter(r, b))
    w, h = img.size
    dom_bytes = dominance.tobytes()
    g_bytes = g.tobytes()
    cand = bytearray(1 if v > GREEN_CANDIDATE else 0 for v in dom_bytes)
    pure = bytearray(
        1 if (gv >= PURE_SEED_G and dv >= PURE_SEED_DOMINANCE) else 0
        for gv, dv in zip(g_bytes, dom_bytes)
    )

    visited = bytearray(w * h)
    bg = bytearray(w * h)
    for start in range(w * h):
        if not cand[start] or visited[start]:
            continue
        comp: list[int] = []
        touches_border = False
        has_pure_seed = False
        visited[start] = 1
        queue = deque([start])
        while queue:
            idx = queue.popleft()
            comp.append(idx)
            if pure[idx]:
                has_pure_seed = True
            y, x = divmod(idx, w)
            if x == 0 or y == 0 or x == w - 1 or y == h - 1:
                touches_border = True
            if x > 0:
                nb = idx - 1
                if cand[nb] and not visited[nb]:
                    visited[nb] = 1
                    queue.append(nb)
            if x + 1 < w:
                nb = idx + 1
                if cand[nb] and not visited[nb]:
                    visited[nb] = 1
                    queue.append(nb)
            if y > 0:
                nb = idx - w
                if cand[nb] and not visited[nb]:
                    visited[nb] = 1
                    queue.append(nb)
            if y + 1 < h:
                nb = idx + w
                if cand[nb] and not visited[nb]:
                    visited[nb] = 1
                    queue.append(nb)
        if touches_border or (has_pure_seed and len(comp) >= MIN_POCKET_AREA):
            for idx in comp:
                bg[idx] = 255

    background = Image.frombytes("L", (w, h), bytes(bg))
    alpha = ImageChops.invert(background)
    # 1px inward erode removes the bright green rim pixel before feathering.
    alpha = alpha.filter(ImageFilter.MinFilter(3))
    return alpha.filter(ImageFilter.GaussianBlur(0.6))


def despill(img: Image.Image) -> Image.Image:
    r, g, b = img.split()
    ceiling = ImageChops.lighter(r, b).point(lambda v: min(255, v + DESPILL_HEADROOM))
    return Image.merge("RGB", (r, ImageChops.darker(g, ceiling), b))


def fit_box(img: Image.Image) -> Image.Image:
    """Scale to the plate height, then pad the width with transparent pixels.

    Padding rather than cropping keeps the whole figure, both shoes and the chair
    base inside the frame — the acceptance rule for every shipped plate. Resampling
    happens in premultiplied alpha so the keyed edge keeps no dark fringe.
    """
    w, h = img.size
    scale = PLATE_H / h
    new_w = max(1, round(w * scale))
    resized = img.convert("RGBa").resize((new_w, PLATE_H), Image.LANCZOS).convert("RGBA")

    canvas = Image.new("RGBA", (PLATE_W, PLATE_H), (0, 0, 0, 0))
    canvas.paste(resized, ((PLATE_W - resized.width) // 2, 0), resized)
    return canvas


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("out_webp")
    ap.add_argument("--preview", default=None)
    ap.add_argument(
        "--native",
        action="store_true",
        help="Pinup cut-in: keep source aspect/size without the 1024x1526 seat fit_box",
    )
    args = ap.parse_args(argv)

    img = Image.open(args.source).convert("RGB")
    keyed = despill(img).convert("RGBA")
    keyed.putalpha(build_matte(img))

    plate = keyed if args.native else fit_box(keyed)
    if str(args.out_webp).lower().endswith(".png"):
        plate.save(args.out_webp, "PNG")
    else:
        plate.save(args.out_webp, "WEBP", quality=92, method=6, exact=True)

    if args.preview:
        bg = Image.new("RGBA", plate.size, (11, 11, 13, 255))
        bg.alpha_composite(plate)
        bg.convert("RGB").save(args.preview, "PNG")

    print(f"{args.out_webp}: {plate.width}x{plate.height} RGBA")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

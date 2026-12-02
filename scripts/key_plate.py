#!/usr/bin/env python3
"""Chroma-key a generated concept plate into the game's canonical plate box.

    green-screen master -> connected-background matte -> despill -> 1024x1526 WebP

Why not a per-pixel threshold: the leather chair and the black hair pick up a
green bounce from the screen, so a naive key punches holes in them, and an
un-premultiply pass then turns those holes magenta. Instead the matte is built
from the background *region* (flood fill from the four corners), which keeps
solid interiors opaque, and the green cast is removed by clamping the green
channel to the neighbouring red/blue level.

The final box is not negotiable: `HeroineRig.PLATE_W/H` is 1024x1526 and four
test files reject any plate that is not 1024x1526 with an alpha layer.

Usage:
    python3 scripts/key_plate.py IN.png OUT.webp [--preview OUT_preview.png]
"""
from __future__ import annotations

import argparse
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

PLATE_W, PLATE_H = 1024, 1526

# g - max(r, b) above this is a green-screen candidate.
GREEN_CANDIDATE = 25
# Headroom added before clamping the green channel (kills the bounce).
DESPILL_HEADROOM = 8
# A green this dominant is the screen, even when it is walled in by the prop:
# seen through a mesh backrest or trapped between the armrest and the seat, the
# screen is unreachable from the border flood and would stay opaque otherwise.
TRAPPED_DOMINANCE = 90


def build_matte(
    img: Image.Image, trapped: int = TRAPPED_DOMINANCE, mesh_alpha: float = 0.0
) -> Image.Image:
    r, g, b = img.split()
    dominance = ImageChops.subtract(g, ImageChops.lighter(r, b))
    mask = dominance.point(lambda v: 255 if v > GREEN_CANDIDATE else 0)

    # One background region: flood the four corners, keep only what was reached.
    ImageDraw.floodfill(mask, (0, 0), 128, thresh=0)
    w, h = mask.size
    for corner in ((w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if mask.getpixel(corner) != 128:
            ImageDraw.floodfill(mask, corner, 128, thresh=0)

    background = mask.point(lambda v: 255 if v == 128 else 0)
    # Enclosed pockets: the screen shows through the mesh of the backrest or in
    # the gap between the armrest and the seat, and no border flood reaches it.
    leftover = mask.point(lambda v: 255 if v == 255 else 0)
    strong = dominance.point(lambda v: 255 if v > trapped else 0)
    enclosed = ImageChops.darker(leftover, strong)
    background = ImageChops.lighter(background, ImageChops.darker(leftover, strong))
    alpha = ImageChops.invert(background)
    if mesh_alpha > 0:
        # A mesh backrest drawn over the screen should read as translucent mesh, not as a
        # hole: the enclosed pockets keep a share of opacity so the lattice survives.
        alpha = ImageChops.lighter(alpha, enclosed.point(lambda v: round(255 * mesh_alpha) if v else 0))
    return alpha.filter(ImageFilter.GaussianBlur(0.6))


def despill(img: Image.Image) -> Image.Image:
    r, g, b = img.split()
    ceiling = ImageChops.lighter(r, b).point(lambda v: min(255, v + DESPILL_HEADROOM))
    return Image.merge("RGB", (r, ImageChops.darker(g, ceiling), b))


def fit_box(img: Image.Image, box: tuple[int, int] = (PLATE_W, PLATE_H)) -> Image.Image:
    """Scale to the plate height, then pad the width with transparent pixels.

    Padding rather than cropping keeps the whole figure, both shoes and the chair
    base inside the frame — the acceptance rule for every shipped plate. Resampling
    happens in premultiplied alpha so the keyed edge keeps no dark fringe.
    """
    w, h = img.size
    box_w, box_h = box
    scale = min(box_w / w, box_h / h)
    new_w = max(1, round(w * scale))
    new_h = max(1, round(h * scale))
    resized = img.convert("RGBa").resize((new_w, new_h), Image.LANCZOS).convert("RGBA")

    canvas = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    canvas.paste(resized, ((box_w - resized.width) // 2, (box_h - resized.height) // 2), resized)
    return canvas


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("out_webp")
    ap.add_argument("--preview", default=None)
    ap.add_argument(
        "--crisp",
        type=float,
        default=0.0,
        help="unsharp percent applied after the box resize, 0 = off. A source drawn at 848x1264 "
        "is upscaled 1.21x into the plate and lands soft (detail 0.17-0.21 against a 0.22 floor); "
        "a light USM is the normal last step of a Lanczos resize and puts the frame back over the "
        "line without inventing linework. Use it only for sources with no 5K master.",
    )
    ap.add_argument(
        "--box",
        default=f"{PLATE_W}x{PLATE_H}",
        help="output plate box; the shipped heroine plates stay 1024x1526, the "
        "two-character day 8 scene plate is 1526x1024 landscape",
    )
    ap.add_argument(
        "--trapped",
        type=int,
        default=TRAPPED_DOMINANCE,
        help="dominance that punches an enclosed green pocket even when the border "
        "flood cannot reach it; 90 keeps the day-7 leather intact, ~40 opens a "
        "mesh backrest that was drawn showing the green screen through it",
    )
    ap.add_argument(
        "--mesh-alpha",
        type=float,
        default=0.0,
        help="opacity kept in enclosed green pockets (the mesh backrest); 0 punches them "
        "clean through, ~0.45 leaves a translucent lattice",
    )
    args = ap.parse_args(argv)

    img = Image.open(args.source).convert("RGB")
    keyed = despill(img).convert("RGBA")
    keyed.putalpha(build_matte(img, args.trapped, args.mesh_alpha))

    box_w, box_h = (int(v) for v in args.box.lower().split("x"))
    plate = fit_box(keyed, (box_w, box_h))
    if args.crisp > 0:
        rgb = plate.convert("RGB").filter(
            ImageFilter.UnsharpMask(radius=1.4, percent=int(args.crisp), threshold=2)
        )
        rgb.putalpha(plate.getchannel("A"))
        plate = rgb
    plate.save(args.out_webp, "WEBP", quality=92, method=6, exact=True)

    if args.preview:
        bg = Image.new("RGBA", plate.size, (11, 11, 13, 255))
        bg.alpha_composite(plate)
        bg.convert("RGB").save(args.preview, "PNG")

    print(f"{args.out_webp}: {plate.width}x{plate.height} RGBA")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

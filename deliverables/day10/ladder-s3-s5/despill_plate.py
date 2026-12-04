#!/usr/bin/env python3
"""Remove chroma-green bleed *inside* a keyed plate.

`scripts/key_plate.py` builds the matte by flooding the background region from the four corners.
That is right for the silhouette, but it does not touch anything enclosed by the figure — and on
day 10 the office chair is mesh, so the green screen reads straight through the back and the seat
and survives the key as bright green patches inside the matte.

This pass is deliberately narrow: it only neutralises pixels that are already green-dominant and
already inside the alpha, by clamping the green channel to the stronger of red and blue. It cannot
create new transparency, so it cannot punch holes in hair or dark cloth.

    python3 despill_plate.py PLATE.webp [--threshold 25] [--write]
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
from PIL import Image

GREEN_DOMINANCE = 25


def despill(img: Image.Image, threshold: int = GREEN_DOMINANCE) -> tuple[Image.Image, int]:
    arr = np.array(img.convert("RGBA"), dtype=np.int16)
    r, g, b, a = (arr[..., i] for i in range(4))
    dominance = g - np.maximum(r, b)
    hit = (dominance > threshold) & (a > 0)
    capped = np.maximum(r, b)
    g_new = np.where(hit, np.minimum(g, capped), g)
    out = arr.copy()
    out[..., 1] = g_new
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA"), int(hit.sum())


def hue_despill(img: Image.Image, hue_lo: int = 55, hue_hi: int = 175,
                sat_floor: float = 0.10, keep: float = 0.12,
                region: tuple[int, int, int, int] | None = None) -> tuple[Image.Image, int]:
    """Neutralise green *casts* inside the matte, not just bright screen green.

    The chair is mesh, so the screen shows through it as olive rather than #3CB821 — green-dominant
    but already darkened. Clamping the channel does not fix an olive. Here the green hue band is
    desaturated to a fraction of its saturation and the value is kept, which turns the cast into the
    dark neutral a black mesh should read as. Skin, hair and the violet rim sit outside the band.
    """
    rgba = img.convert("RGBA")
    arr = np.array(rgba, dtype=np.float32)
    rgb = arr[..., :3].astype(np.uint8)
    alpha = arr[..., 3]

    hsv_img = Image.fromarray(rgb, "RGB").convert("HSV")
    hsv = np.array(hsv_img, dtype=np.float32)
    hue = hsv[..., 0] * (360.0 / 255.0)  # PIL stores hue as 0..255 over 0..360 deg
    sat = hsv[..., 1] / 255.0

    mask = (hue >= hue_lo) & (hue <= hue_hi) & (sat > sat_floor) & (alpha > 0)
    if region is not None:
        # Restrict the pass to one rectangle. The hue band covers olives as well as
        # skin in the shade, so on a finished frame the fix is scoped to the patch
        # that actually carries the cast (here: the gap under the chair seat).
        y0, y1, x0, x1 = region
        box = np.zeros_like(mask)
        box[max(0, y0):y1, max(0, x0):x1] = True
        mask &= box
    hsv[..., 1] = np.where(mask, hsv[..., 1] * keep, hsv[..., 1])

    out_rgb = np.array(Image.fromarray(np.clip(hsv, 0, 255).astype(np.uint8), "HSV").convert("RGB"))
    out = np.dstack([out_rgb, alpha.astype(np.uint8)]).astype(np.uint8)
    return Image.fromarray(out, "RGBA"), int(mask.sum())


def olive_despill(img: Image.Image, sat_floor: float = 0.30, keep: float = 0.15,
                  region: tuple[int, int, int, int] | None = None) -> tuple[Image.Image, int]:
    """Take the chroma-green out of the chair mesh.

    The mesh is a real object, so it cannot be punched out of the matte: what has to
    go is the green *cast* the screen put on it. Skin, tights and hair sit at other
    hues and at lower saturation, so the mask is narrowed to strongly saturated
    olive/green only, and the hue band is desaturated instead of the channel clamped.
    """
    rgba = img.convert("RGBA")
    arr = np.array(rgba, dtype=np.float32)
    rgb = arr[..., :3].astype(np.uint8)
    alpha = arr[..., 3]
    hsv = np.array(Image.fromarray(rgb, "RGB").convert("HSV"), dtype=np.float32)
    hue = hsv[..., 0] * (360.0 / 255.0)  # PIL hue is 0..255 over 0..360 deg
    sat = hsv[..., 1] / 255.0
    r, g, b = rgb[..., 0].astype(np.int16), rgb[..., 1].astype(np.int16), rgb[..., 2].astype(np.int16)
    mask = (hue >= 55) & (hue <= 175) & (sat > sat_floor) & (g >= r) & (alpha > 0)
    if region is not None:
        y0, y1, x0, x1 = region
        box = np.zeros_like(mask)
        box[max(0, y0):y1, max(0, x0):x1] = True
        mask &= box
    hsv[..., 1] = np.where(mask, hsv[..., 1] * keep, hsv[..., 1])
    shifted = np.array(Image.fromarray(np.clip(hsv, 0, 255).astype(np.uint8), "HSV").convert("RGB"))
    # Only masked pixels are written back: the uint8 RGB->HSV->RGB round trip shifts
    # every pixel a little, and a whole-frame shift is exactly the "gamma is off" bug.
    out_rgb = rgb.copy()
    out_rgb[mask] = shifted[mask]
    out = np.dstack([out_rgb, alpha.astype(np.uint8)]).astype(np.uint8)
    return Image.fromarray(out, "RGBA"), int(mask.sum())


def punch_holes(img: Image.Image, region: tuple[int, int, int, int],
                feather: int = 1, strength: int = 12) -> tuple[Image.Image, int]:
    """Open the matte where the screen was seen *through* a gap in the chair.

    The gap between the seat and the pedestal is real background, but the corner
    flood never reaches it, so it survives as an olive patch inside the mate.
    Inside the given rectangle, green-leaning pixels become transparent; the edge
    is feathered by a pixel so the cut does not read as a hard sticker.
    """
    arr = np.array(img.convert("RGBA"), dtype=np.int16)
    r, g, b, a = (arr[..., i] for i in range(4))
    mask = (g - b > strength) & (g >= r) & (a > 0)
    scoped = np.zeros_like(mask)
    y0, y1, x0, x1 = region
    scoped[max(0, y0):y1, max(0, x0):x1] = True
    mask &= scoped
    out = arr.copy()
    out[..., 3] = np.where(mask, 0, a)
    n = int(mask.sum())
    out_img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")
    if feather and n:
        from PIL import ImageFilter
        alpha = out_img.split()[3].filter(ImageFilter.GaussianBlur(feather))
        out_img.putalpha(alpha)
    return out_img, n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("plate")
    ap.add_argument("--threshold", type=int, default=GREEN_DOMINANCE)
    ap.add_argument("--hue", action="store_true", help="also neutralise olive/green cast (mesh bleed)")
    ap.add_argument("--region", default=None, metavar="Y0,Y1,X0,X1",
                    help="limit the --hue pass to one rectangle (keeps skin out of it)")
    ap.add_argument("--out", default=None, help="write to this path instead of overwriting")
    ap.add_argument("--olive", type=float, default=None, metavar="SAT",
                    help="desaturate saturated olive/green only (mesh cast); SAT e.g. 0.30")
    ap.add_argument("--olive-region", default=None, metavar="Y0,Y1,X0,X1")
    ap.add_argument("--hole-strength", type=int, default=12, metavar="D",
                    help="green dominance required to open a hole (raise it to keep olive-tinted chair)")
    ap.add_argument("--holes", default=None, metavar="Y0,Y1,X0,X1",
                    help="inside this rectangle turn green-leaning pixels transparent (chair gaps)")
    ap.add_argument("--write", action="store_true", help="overwrite the plate in place")
    args = ap.parse_args()

    img = Image.open(args.plate)
    region = tuple(int(v) for v in args.region.split(",")) if args.region else None
    fixed, n = despill(img, args.threshold)
    if args.hue:
        fixed, n_hue = hue_despill(fixed, region=region)
        n += n_hue
        print(f"{args.plate}: hue band neutralised on {n_hue} px")
    if args.olive is not None:
        oreg = tuple(int(v) for v in args.olive_region.split(",")) if args.olive_region else None
        fixed, n_olive = olive_despill(fixed, sat_floor=args.olive, region=oreg)
        n += n_olive
        print(f"{args.plate}: olive cast neutralised on {n_olive} px")
    if args.holes:
        fixed, n_holes = punch_holes(fixed, tuple(int(v) for v in args.holes.split(",")),
                                     strength=args.hole_strength)
        n += n_holes
        print(f"{args.plate}: {n_holes} px opened as background")
    total = img.size[0] * img.size[1]
    print(f"{args.plate}: {n} px neutralised ({n / total * 100:.2f} % of the canvas)")

    if args.out:
        fixed.save(args.out)
        print(f"written: {args.out}")
    elif args.write:
        fixed.save(args.plate)
        print(f"written: {args.plate}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

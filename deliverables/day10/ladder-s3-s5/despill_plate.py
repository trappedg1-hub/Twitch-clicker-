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
                sat_floor: float = 0.10, keep: float = 0.12) -> tuple[Image.Image, int]:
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
    hue = hsv[..., 0] * (255.0 / 360.0)  # PIL stores hue as 0..255
    sat = hsv[..., 1] / 255.0

    mask = (hue >= hue_lo) & (hue <= hue_hi) & (sat > sat_floor) & (alpha > 0)
    hsv[..., 1] = np.where(mask, hsv[..., 1] * keep, hsv[..., 1])

    out_rgb = np.array(Image.fromarray(np.clip(hsv, 0, 255).astype(np.uint8), "HSV").convert("RGB"))
    out = np.dstack([out_rgb, alpha.astype(np.uint8)]).astype(np.uint8)
    return Image.fromarray(out, "RGBA"), int(mask.sum())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("plate")
    ap.add_argument("--threshold", type=int, default=GREEN_DOMINANCE)
    ap.add_argument("--hue", action="store_true", help="also neutralise olive/green cast (mesh bleed)")
    ap.add_argument("--write", action="store_true", help="overwrite the plate in place")
    args = ap.parse_args()

    img = Image.open(args.plate)
    fixed, n = despill(img, args.threshold)
    if args.hue:
        fixed, n_hue = hue_despill(fixed)
        n += n_hue
        print(f"{args.plate}: hue band neutralised on {n_hue} px")
    total = img.size[0] * img.size[1]
    print(f"{args.plate}: {n} px neutralised ({n / total * 100:.2f} % of the canvas)")

    if args.write:
        fixed.save(args.plate)
        print(f"written: {args.plate}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Re-seat an already keyed plate into the canonical plate box.

`scripts/key_plate.py` scales the *whole source* to the plate height, so any
green margin the generator left above the head becomes extra empty space at the
top: the figure ends up short (s5_pick: 81.8 %) or sitting too low in the frame
(s3_v5: 93.4 % but starting 94 px down instead of ~35).

This tool keys nothing. It takes the RGBA plate, crops to the alpha bounding
box and re-seats the figure to a stated height and top offset, keeping the
whole chair, both soles and both shoulders inside 1024x1526.

Usage:
    python3 fit_plate.py IN.webp OUT.webp [--height 0.94] [--top 35] [--preview out.png]

Canon (measured on the shipped day-1..day-9 plates): figure height 93-97 % of
the plate, crown top edge at ~34-35 px.
"""
from __future__ import annotations

import argparse

from PIL import Image

PLATE_W, PLATE_H = 1024, 1526


def fit(src: Image.Image, height_frac: float, top: int) -> Image.Image:
    a = src.split()[3]
    box = a.point(lambda v: 255 if v > 16 else 0).getbbox()
    if box is None:
        raise SystemExit("plate is empty")
    figure = src.crop(box)
    target_h = round(PLATE_H * height_frac)
    scale = target_h / figure.height
    target_w = max(1, round(figure.width * scale))
    if target_w > PLATE_W:
        # Width is the binding constraint: keep the figure whole, give up height.
        scale = PLATE_W / figure.width
        target_w = PLATE_W
        target_h = max(1, round(figure.height * scale))
        print(f"  width-limited: figure height {target_h / PLATE_H * 100:.1f} %")
    resized = figure.convert("RGBa").resize((target_w, target_h), Image.LANCZOS).convert("RGBA")
    canvas = Image.new("RGBA", (PLATE_W, PLATE_H), (0, 0, 0, 0))
    canvas.paste(resized, ((PLATE_W - target_w) // 2, top), resized)
    print(f"  figure {target_w}x{target_h}, top {top}, height {target_h / PLATE_H * 100:.1f} %")
    return canvas


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("out")
    ap.add_argument("--height", type=float, default=0.94)
    ap.add_argument("--top", type=int, default=35)
    ap.add_argument("--preview", default=None)
    args = ap.parse_args()

    src = Image.open(args.source).convert("RGBA")
    out = fit(src, args.height, args.top)
    out.save(args.out, "WEBP", quality=92, method=6)
    print(f"{args.out}: {out.size[0]}x{out.size[1]} RGBA")
    if args.preview:
        bg = Image.new("RGBA", out.size, (28, 26, 32, 255))
        bg.alpha_composite(out)
        bg.convert("RGB").save(args.preview, quality=90)


if __name__ == "__main__":
    main()

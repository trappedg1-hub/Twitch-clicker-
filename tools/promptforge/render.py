#!/usr/bin/env python3
"""render — is the frame juicy, or is it food without spice.

The review of round s7 was not about pose or heat, which it had already approved twice: «получается
откровенно пресно, как еда без специй, арты-ассеты не сочные». That is a rendering complaint, and it
is measurable on the frame itself, so it should not live in a conversation.

Three numbers do the job, all taken with the key background masked out (green would carry every
average by itself):

    sat        mean HSV saturation of the figure — spice in the colour
    contrast   standard deviation of luminance — how deep the shadow goes
    specular   share of pixels above 0.92 luminance — sweat, water, gloss catching the key
    colorful   Hasler-Süsstrunk colourfulness — how far the palette sits from grey

Measured on the corpus before this tool existed:

    canon t7_s0      sat 0.238  contrast 0.252  specular 1.1%
    s6_d             sat 0.234  contrast 0.228  specular 0.4%
    s7_e             sat 0.236  contrast 0.244  specular 0.3%
    s7_h             sat 0.251  contrast 0.246  specular 0.6%

So every frame of the last three rounds — the accepted ones included — sits on top of the canon and
no higher. That is what "пресно" means numerically: nothing in the picture is allowed to be bright,
saturated or wet enough to sparkle.

Verdicts: flat (specular < 0.8% and sat < 0.26), clean, juicy (sat >= 0.28 and specular >= 1.2%).

    python3 tools/promptforge/render.py --files deliverables/day8/explore/lab/s7_h.png
    python3 tools/promptforge/render.py --all
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / "deliverables/day8/explore/lab"

FLAT_SAT = 0.26
FLAT_SPECULAR = 0.008
JUICY_SAT = 0.28
JUICY_SPECULAR = 0.012


def figure_mask(rgb: np.ndarray) -> np.ndarray:
    """Everything that is not the chroma key."""
    green = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])
    return green < 0.12


def measure(path: str | Path) -> dict:
    rgb = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0
    mask = figure_mask(rgb)
    if mask.sum() < 1000:
        return {"file": str(path), "error": "almost nothing but key in the frame"}
    px = rgb[mask]

    mx, mn = px.max(axis=1), px.min(axis=1)
    sat = float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0.0)))
    lum = px @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    contrast = float(lum.std())
    specular = float((lum > 0.92).mean())
    shadow = float((lum < 0.18).mean())

    rg = px[..., 0] - px[..., 1]
    yb = 0.5 * (px[..., 0] + px[..., 1]) - px[..., 2]
    colorful = float(np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2))

    if sat < FLAT_SAT and specular < FLAT_SPECULAR:
        verdict = "flat"
    elif sat >= JUICY_SAT and specular >= JUICY_SPECULAR:
        verdict = "juicy"
    else:
        verdict = "clean"

    fixes = []
    if sat < JUICY_SAT:
        fixes.append("saturate the palette: warm key on the skin, a cool rim, no desaturated fill")
    if specular < JUICY_SPECULAR:
        fixes.append("give the light something to catch: sweat beads, wet ends of the hair, gloss on "
                     "the lips, water on the collarbones — speculars are what read as 'wet' at plate size")
    if contrast < 0.26:
        fixes.append("deepen the shadow side: a real key with a real falloff, not a soft even glow")
    return {"file": Path(path).name, "sat": round(sat, 3), "contrast": round(contrast, 3),
            "specular": round(specular, 3), "shadow": round(shadow, 3),
            "colorful": round(colorful, 3), "verdict": verdict, "fixes": fixes[:3]}


def main() -> int:
    ap = argparse.ArgumentParser(description="render — how juicy is the frame")
    ap.add_argument("--files", nargs="+", default=None)
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()

    if args.files:
        frames = [Path(f) if Path(f).is_absolute() else ROOT / f for f in args.files]
    elif args.all:
        frames = sorted(LAB.glob("*.png"))
    else:
        ap.error("give --files or --all")

    for frame in frames:
        if "_sheet" in frame.name:
            continue
        row = measure(frame)
        if row.get("error"):
            print(f"{frame.name:14s} {row['error']}")
            continue
        print(f"{row['file']:14s} {row['verdict']:6s} sat {row['sat']:.3f}  contrast {row['contrast']:.3f}  "
              f"specular {row['specular'] * 100:.1f}%  colorful {row['colorful']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

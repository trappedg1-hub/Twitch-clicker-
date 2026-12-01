#!/usr/bin/env python3
"""cutout — the green turns into an alpha channel, and the edge is measured.

Every frame in this project is drawn against a flat chroma key for exactly one reason: it has to be
dropped into a game. Until this tool existed, "the key is good" meant `keyplate.py` read a colour in
the border band — which says the field is flat, not that the *edge of the character* survives being
cut. A hairline with green in it is a halo, and a halo is what makes an asset look pasted on.

So the tool does the cut and then measures the cut:

    alpha      green dominance, feathered by one pixel so the silhouette is not aliased
    despill    where green still exceeds the other channels on the figure, it is pulled back to
               max(red, blue) — the standard de-spill, and the reason a black-haired character
               against green does not get a green rim
    halo       the mean green excess of the pixels that straddle the alpha edge. This is the number
               that matters, because it is measured *after* the despill: 0.00 is a clean edge

`assets.py --manifest --kind sprite` refuses a keyed plate, so before this tool every sprite row in
the manifest was a failure by construction. This is the step between the two.

    python3 tools/promptforge/cutout.py deliverables/day8/explore/lab/s19_b_none.png
    python3 tools/promptforge/cutout.py lab/*.png --out-dir deliverables/day8/explore/cut
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HALO_WARN = 0.06          # mean green excess on the alpha edge; above this the rim reads
FEATHER = 0.8             # px of blur on the mask, so the silhouette is not a stair-step


def key(path: Path | str, dominance: float = 1.15, floor: float = 0.30,
        erode: float = 0.18) -> Image.Image:
    """RGBA of one keyed frame. Green dominant by `dominance` and brighter than `floor` is background.

    Two passes matter more than the threshold, and both were found by measuring the first version:

    *1. the despill has to be global.* Clamping green only on the pixels still classified as figure
    left the semi-transparent rim — the exact pixels a halo lives on — untouched, and the halo read
    0.138 on four frames in a row. Green may not exceed max(red, blue) anywhere; on the background it
    is irrelevant because the alpha is zero there.

    *2. the rim has to be cut, not just faded.* A one-pixel feather keeps anti-aliasing but also
    keeps a line of pixels that are half green. Eroding the mask by a fraction of a pixel before the
    feather (`erode`) removes that line and gives back a silhouette an eye reads as drawn.
    """
    im = Image.open(path).convert("RGB")
    a = np.asarray(im, dtype=np.float32) / 255.0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    bg = (g > r * dominance) & (g > b * dominance) & (g > floor)

    solid = (~bg).astype(np.float32)
    if erode:  # pull the silhouette in by a fraction of a pixel: MinFilter works on integers, so the
        # erosion is done as a threshold on a blurred mask, which is the same thing at 8-bit
        blurred = np.asarray(
            Image.fromarray((solid * 255).astype(np.uint8)).filter(
                ImageFilter.GaussianBlur(FEATHER * 2))).astype(np.float32) / 255.0
        solid = np.clip((blurred - erode) / max(1e-6, 1 - erode), 0, 1)

    mask = Image.fromarray((solid * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(FEATHER))

    cap = np.maximum(r, b)
    rgb = a.copy()
    rgb[..., 1] = np.minimum(g, cap)          # global despill, see the docstring
    rgb = np.clip(rgb * 255.0, 0, 255).astype(np.uint8)
    out = Image.fromarray(rgb).convert("RGBA")
    out.putalpha(mask)
    return out


def halo(rgba: Image.Image) -> float:
    """Mean green excess along the alpha edge, after the despill: the number the eye calls a rim."""
    arr = np.asarray(rgba, dtype=np.float32) / 255.0
    alpha = arr[..., 3]
    edge = (alpha > 0.05) & (alpha < 0.95)
    if not edge.any():
        return 0.0
    r, g, b = arr[..., 0][edge], arr[..., 1][edge], arr[..., 2][edge]
    excess = np.clip(g - np.maximum(r, b), 0, None)
    return float(excess.mean())


def run(path: Path | str, out: Path | None = None) -> dict:
    src = Path(path)
    rgba = key(src)
    dest = out or src.with_name(src.stem + "_a.png")
    dest.parent.mkdir(parents=True, exist_ok=True)
    rgba.save(dest)
    arr = np.asarray(rgba)[..., 3]
    coverage = float((arr > 8).mean())
    h = halo(rgba)
    notes = []
    if coverage < 0.15:
        notes.append(f"subject covers only {coverage:.0%} — the key ate her, lower the dominance")
    if h > HALO_WARN:
        notes.append(f"halo {h:.3f} > {HALO_WARN} — green rim on the silhouette, despill harder")
    return {"file": src.name, "out": str(dest), "coverage": round(coverage, 3),
            "halo": round(h, 3), "ok": not notes, "notes": notes}


def main() -> int:
    ap = argparse.ArgumentParser(description="green key -> alpha, with the halo measured")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()
    out_dir = Path(args.out_dir) if args.out_dir else None
    for p in args.paths:
        src = Path(p)
        dest = (out_dir / f"{src.stem}_a.png") if out_dir else None
        r = run(src, dest)
        mark = "OK  " if r["ok"] else "WARN"
        print(f"{mark} {r['file']:22s} coverage {r['coverage']:.0%}  halo {r['halo']:.3f}  -> {r['out']}")
        for n in r["notes"]:
            print(f"     - {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

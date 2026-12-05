#!/usr/bin/env python3
"""Deterministic #00FF00 canvas translation for hosted pinup cut-ins (v4.6.2).

Why: hosted generators (Nano Banana / Gemini image) render at a fixed 848x1264 and
often place the highest point (crown or crossed wrists) at ~3-5% from the top even
when asked for 14-16% headroom (runs 108, 111). For intentional bottom-cropped
`pinup` cowboy/bust cut-ins, the bottom edge already cuts through mid-thigh/waist,
so translating the raw RGB plate downward on a pure #00FF00 canvas restores the
>=14% top green band with ZERO inpainting, ZERO resampling blur and exact #00FF00
background uniformity before `key_plate.py` / `upscale_5k.py`.

Refuses to shift when the bottom of the subject is NOT an intentional crop
(i.e. bottom margin > 8px) unless `--allow-bottom-trim` is explicitly passed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def green_bbox(rgb: np.ndarray) -> tuple[int, int, int, int]:
    r = rgb[..., 0].astype(np.int16)
    g = rgb[..., 1].astype(np.int16)
    b = rgb[..., 2].astype(np.int16)
    bg = (g > 180) & (r < 90) & (b < 90) & ((g - np.maximum(r, b)) > 110)
    fg = ~bg
    ys, xs = np.where(fg)
    if not ys.size:
        raise ValueError("no non-green foreground found")
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())



def trim_chair_hardware(arr: np.ndarray, max_width_frac: float = 0.34) -> dict[str, int]:
    """Chroma-fill narrow bottom-connected chair hardware (gas-lift column / tilt lever)
    below the wide seat cushion without resampling or inpainting body pixels."""
    h, w = arr.shape[:2]
    r = arr[..., 0].astype(np.int16); g = arr[..., 1].astype(np.int16); b = arr[..., 2].astype(np.int16)
    bg = (g > 180) & (r < 90) & (b < 90) & ((g - np.maximum(r, b)) > 110)
    fg = ~bg
    widths = fg.sum(axis=1)
    wide_rows = np.where(widths >= 0.55 * max(1, widths.max()))[0]
    if not wide_rows.size:
        return {"trimmed_px": 0}
    cushion_bottom = int(wide_rows[-1])
    fill = tuple(int(v) for v in np.median(np.concatenate([arr[:8, :8].reshape(-1, 3), arr[:8, -8:].reshape(-1, 3)]), axis=0))
    cleared = 0
    for yy in range(cushion_bottom + 1, h):
        xx = np.where(fg[yy])[0]
        if not xx.size:
            continue
        # All runs below the wide cushion band are chair hardware unless wide (body/feet).
        runs = np.split(xx, np.where(np.diff(xx) > 1)[0] + 1)
        for run in runs:
            if run.size < max_width_frac * w:
                arr[yy, run[0]:run[-1] + 1] = fill
                cleared += run.size
    return {"cushion_bottom_y": cushion_bottom, "trimmed_px": int(cleared)}

def reframe_green(
    source: Path,
    out: Path,
    target_top_pct: float = 15.0,
    allow_bottom_trim: bool = False,
    trim_hardware: bool = False,
) -> dict[str, object]:
    im = Image.open(source).convert("RGB")
    arr = np.asarray(im)
    h, w = arr.shape[:2]
    x0, y0, x1, y1 = green_bbox(arr)
    bottom_margin = h - 1 - y1
    if bottom_margin > 8 and not allow_bottom_trim:
        raise ValueError(
            f"bottom margin is {bottom_margin}px (not an intentional bottom crop); "
            "refusing to trim feet/chair — pass --allow-bottom-trim only for cowboy/bust cut-ins"
        )
    target_top = round(h * target_top_pct / 100.0)
    dy = max(0, target_top - y0)
    # Pure chroma green sampled from the dominant corner colour (never guess if tinted).
    corners = np.concatenate([arr[:8, :8].reshape(-1, 3), arr[:8, -8:].reshape(-1, 3)])
    fill = tuple(int(v) for v in np.median(corners, axis=0))
    canvas = np.empty_like(arr)
    canvas[:] = fill
    src_end = h - dy
    canvas[dy:, :] = arr[:src_end, :]
    hw_info = trim_chair_hardware(canvas) if trim_hardware else {}
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(canvas).save(out)
    nx0, ny0, nx1, ny1 = green_bbox(canvas)
    return {
        "source": str(source),
        "out": str(out),
        "size": [w, h],
        "shift_y_px": dy,
        "chroma_fill": fill,
        "before_bbox": [x0, y0, x1, y1],
        "after_bbox": [nx0, ny0, nx1, ny1],
        "after_top_pct": round(100.0 * ny0 / h, 2),
        "hardware_trim": hw_info,
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--target-top-pct", type=float, default=15.0)
    p.add_argument("--allow-bottom-trim", action="store_true")
    p.add_argument("--trim-hardware", action="store_true")
    args = p.parse_args()
    print(json.dumps(reframe_green(
        args.source, args.out, args.target_top_pct, args.allow_bottom_trim, trim_hardware=args.trim_hardware,
    ), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

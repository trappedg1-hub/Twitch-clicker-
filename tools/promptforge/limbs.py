#!/usr/bin/env python3
"""limbs — the count the other gates cannot make.

s18_legs passed every number the project owns: 848x1264, key 1.00, detail 9.3, five castors. It
also had **four feet** — two soles at the lens and two more, toes down, behind her hips. The
duplicate-limb fault is the one failure in this project that arrives through the image and not
through the prompt, and no global statistic sees it: a fourth leg adds pixels, and every gate here
counts averages.

So this tool does not pretend to count legs. It does the two things that actually shorten the eye
pass:

    1. crops the band where feet live and blows it up, so the check is one look and not a hunt
    2. finds the skin-coloured blobs in that band and draws them numbered, so the eye is pointed
       at the candidates instead of sweeping the whole frame

On the honest limits: a thigh and a foot merge into one blob, and a foot in shadow is not skin by
any hue window. The blob list is a **map, not a verdict** — s18_legs returns three blobs and has
four feet. If the tool ever claims to have counted the legs, it has started lying.

    python3 tools/promptforge/limbs.py deliverables/day8/explore/lab/s18_legs.png
    python3 tools/promptforge/limbs.py lab/*.png --band 0.55 0.95 --out-dir /tmp/limbs
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
MIN_BLOB = 1200          # smaller than this is a highlight on the seat, not a body part
BAND = (0.55, 0.95)      # where feet live in this project's framing


def _skin(arr: np.ndarray) -> np.ndarray:
    """Coarse skin window: warm hue, some saturation, not black. Deliberately loose."""
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    mx = arr.max(-1)
    mn = arr.min(-1)
    d = mx - mn + 1e-6
    hue = np.zeros_like(mx)
    m = mx == r
    hue[m] = ((g - b) / d)[m] % 6
    m2 = (mx == g) & ~m
    hue[m2] = ((b - r) / d)[m2] + 2
    m3 = (mx == b) & ~m & ~m2
    hue[m3] = ((r - g) / d)[m3] + 4
    hue *= 60
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return (hue > 5) & (hue < 45) & (sat > 0.12) & (mx > 0.18)


def blobs(path: Path | str, band: tuple[float, float] = BAND,
          min_px: int = MIN_BLOB) -> dict:
    im = Image.open(path).convert("RGB")
    w, h = im.size
    y0, y1 = int(h * band[0]), int(h * band[1])
    crop = im.crop((0, y0, w, y1))
    arr = np.asarray(crop, dtype=np.float32) / 255.0
    mask = _skin(arr)

    # iterative flood fill on a boolean mask, 8-connected
    seen = np.zeros(mask.shape, dtype=bool)
    out = []
    ys, xs = np.nonzero(mask)
    for sy, sx in zip(ys, xs):
        if seen[sy, sx]:
            continue
        stack = [(sy, sx)]
        seen[sy, sx] = True
        pts = []
        while stack:
            cy, cx = stack.pop()
            pts.append((cy, cx))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1] \
                            and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        if len(pts) >= min_px:
            pys = [p[0] for p in pts]
            pxs = [p[1] for p in pts]
            out.append({"px": len(pts),
                        "box": (min(pxs), min(pys) + y0, max(pxs), max(pys) + y0)})
    out.sort(key=lambda b: -b["px"])
    return {"path": str(path), "size": (w, h), "band": (y0, y1), "blobs": out}


def crop_for_eye(path: Path | str, dest: Path, band: tuple[float, float] = BAND,
                 scale: int = 2) -> Path:
    """The blast-up of the band with the blob boxes drawn on it."""
    info = blobs(path, band)
    im = Image.open(path).convert("RGB")
    w, h = im.size
    y0, y1 = info["band"]
    tile = im.crop((0, y0, w, y1)).resize((w * scale, (y1 - y0) * scale), Image.LANCZOS)
    d = ImageDraw.Draw(tile)
    for i, b in enumerate(info["blobs"], 1):
        x0, by0, x1, by1 = b["box"]
        d.rectangle([x0 * scale, (by0 - y0) * scale, x1 * scale, (by1 - y0) * scale],
                    outline=(255, 40, 120), width=3)
        d.text((x0 * scale + 6, (by0 - y0) * scale + 4), f"{i} ({b['px']}px)",
               fill=(255, 255, 255))
    dest.parent.mkdir(parents=True, exist_ok=True)
    tile.save(dest)
    return dest


def _plain(obj):
    """numpy ints are not JSON — the eye report has been silently un-dumpable since s18."""
    if isinstance(obj, dict):
        return {str(k): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    if hasattr(obj, "item"):
        return obj.item()
    return obj


def main() -> int:
    ap = argparse.ArgumentParser(description="the crop the eye checks the limb count on")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--band", nargs=2, type=float, default=list(BAND),
                    help="top and bottom of the crop band, 0-1")
    ap.add_argument("--out-dir", default=None, help="where to write the crops")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    band = (args.band[0], args.band[1])
    out_dir = Path(args.out_dir) if args.out_dir else None
    for p in args.paths:
        path = Path(p)
        info = blobs(path, band)
        if out_dir:
            dest = crop_for_eye(path, out_dir / f"limbs_{path.stem}.png", band)
            info["crop"] = str(dest)
        if args.json:
            print(json.dumps(_plain(info)))
        else:
            boxes = ", ".join(f"#{i} {b['px']}px" for i, b in enumerate(info["blobs"], 1))
            print(f"{path.name}: {len(info['blobs'])} skin blobs in band "
                  f"{band[0]:.2f}-{band[1]:.2f} — {boxes or 'none'}")
            print("  a map, not a verdict: legs merge, shadowed feet are not skin — look at the crop")
    return 0


if __name__ == "__main__":
    sys.exit(main())

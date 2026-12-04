#!/usr/bin/env python3
"""keyplate — is the background actually a key, or is it a picture of a field?

Every frame we accept has to be cut out and dropped into the game, which means one thing about the
background: it must be a **flat chroma key**, uniform enough that a keyer removes it without eating
the edge of her hair. "Flat vibrant green field" is a sentence the generator is happy to read as
grass — and it did, on s5_a, which then had texture, blades and a gradient where the key should be.

The measurement is simple and separates cleanly on our own frames: in a border band where nothing
but background can live (the top strip and both side columns), count the deviation of the green
channel.

    flat green   sd(G) 2.3–2.7, mean RGB ≈ (45, 178, 37)
    grass        sd(G) 17.9, mean RGB ≈ (110, 179, 69)

    python3 tools/promptforge/keyplate.py --files deliverables/day8/explore/lab/s5_*.png
    python3 tools/promptforge/keyplate.py --calibrate
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]

# calibrated on the accepted frames: a key is flat green with almost no variance, grass is not
GREEN_SD_MAX = 6.0        # a flat key; the accepted frames never exceed 5.5
GREEN_SD_SOFT = 10.0      # a gradient or a soft shadow: keyable with care, not clean
GREEN_SHARE_MIN = 0.85    # how much of that band must be green at all
MEAN_R_MAX = 90           # grass lifts red a lot (110 vs 45): a field is not a key

# composites made in the repo, not frames from the generator
_NOT_FRAMES = ("sheet", "strip", "in_game", "_ab", "batch", "candidates", "plate", "proof", "log")


def _border_pixels(im: Image.Image, step: int = 3):
    w, h = im.size
    px = im.load()
    for y in range(0, max(1, int(h * 0.10)), step):
        for x in range(0, w, step):
            yield px[x, y]
    cols = list(range(0, max(1, int(w * 0.04)), step)) + list(range(int(w * 0.96), w, step))
    for y in range(0, h, step):
        for x in cols:
            yield px[x, y]


def measure(path: str | Path) -> dict:
    im = Image.open(path).convert("RGB")
    pts = list(_border_pixels(im))
    greens = [p for p in pts if p[1] > 90 and p[1] > p[0] + 25 and p[1] > p[2] + 25]
    share = len(greens) / len(pts) if pts else 0.0
    if greens:
        sd = statistics.pstdev([p[1] for p in greens])
        mean = tuple(round(statistics.fmean(p[i] for p in greens)) for i in range(3))
    else:
        sd, mean = 0.0, (0, 0, 0)

    problems = []
    soft = []
    if share < GREEN_SHARE_MIN:
        problems.append(f"only {share:.2f} of the border band is green — the figure or the shadow "
                        f"reaches into the key")
    if sd > GREEN_SD_SOFT:
        problems.append(f"green varies by {sd:.1f} in the border band (a key is under "
                        f"{GREEN_SD_MAX:.0f}) — that is texture, grass or a gradient, not a key")
    elif sd > GREEN_SD_MAX:
        soft.append(f"green varies by {sd:.1f} — keyable, but the edge of her hair will need care")
    if mean[0] > MEAN_R_MAX:
        problems.append(f"mean red {mean[0]:.0f} in the border band — a field of grass raises it")

    return {
        "file": str(path),
        "green_share": round(share, 3),
        "green_sd": round(sd, 1),
        "mean_rgb": mean,
        "ready": not problems,
        "clean": not problems and not soft,
        "problems": problems + soft,
    }


def calibrate() -> dict:
    frames = sorted((ROOT / "deliverables/day8").rglob("*.png"))
    rows = [measure(f) for f in frames
            if not any(tag in f.name for tag in _NOT_FRAMES)]
    ready = [r for r in rows if r["ready"]]
    dirty = [r for r in rows if not r["ready"]]
    return {
        "frames": len(rows),
        "ready": len(ready),
        "dirty": [(r["file"].split("/")[-1], r["green_sd"], r["mean_rgb"]) for r in dirty],
        "sd_ready_max": max((r["green_sd"] for r in ready), default=None),
        "sd_dirty_min": min((r["green_sd"] for r in dirty), default=None),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--files", nargs="*")
    ap.add_argument("--calibrate", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.calibrate:
        print(json.dumps(calibrate(), indent=2))
        return 0
    if not args.files:
        ap.error("give --files or --calibrate")
    rows = [measure(f) for f in args.files]
    if args.json:
        print(rows)
        return 0
    for r in rows:
        mark = "READY" if r["ready"] else "TEXTURED"
        print(f"{r['file'].split('/')[-1]:16} {mark:9} share {r['green_share']:.3f}  "
              f"sd {r['green_sd']:5.1f}  mean {r['mean_rgb']}")
        for p in r["problems"]:
            print(f"   ! {p}")
    return 0 if all(r["ready"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""figure — measure the silhouette, so "the figure has drifted from canon" becomes a number.

The s12 note was «фигура чуть ушла от канона» — a judgement made by eye after six rounds of posing.
Every other property in this project is measured before it is argued about: saturation, contrast,
specular, artefacts, heat, appeal. The figure itself was the last thing left to the eye, and it is
the thing that matters most, because it is the one part of the reference that must not drift.

So: segment the figure from the flat chroma-key, take the width of the silhouette row by row, and
read five landmarks off that profile — shoulders, the narrowest waist, the widest hip, the widest
single thigh, the head. From those, four ratios that describe a *type* of body rather than a body:

    hip/shoulder   how far the hips carry past the shoulder line (canon is female: > 1)
    waist/hip      how deep the waist cut is — the smaller, the more "hentai booty"
    thigh/waist    the research's 1 : 1.5 waist-to-thigh rule, read the other way
    hip level      how low the widest point sits; a low hip reads as a bottom, a high one as a hip

None of this replaces looking at the frame. It stops the eye from arguing about something a number
can settle, and it makes "booty" a direction with a size.

    python3 tools/promptforge/figure.py                      # canon + every lab frame
    python3 tools/promptforge/figure.py --files a.png b.png
    python3 tools/promptforge/figure.py --json

The segmentation is the same green test `keyplate.py` uses, so a frame that is not on the key is
reported as unmeasurable rather than measured wrongly.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CANON = ROOT / "deliverables/day7/canon2/t7_s0.png"
LAB = ROOT / "deliverables/day8/explore/lab"

WIDTH = 320  # every frame is measured at the same width, so the ratios are comparable


def mask(image: Image.Image) -> list[list[bool]]:
    """True where the pixel belongs to the figure, False where it is key green."""
    small = image.convert("RGB").resize((WIDTH, round(WIDTH * image.height / image.width)),
                                        Image.LANCZOS)
    px = small.load()
    rows = []
    for y in range(small.height):
        row = []
        for x in range(WIDTH):
            r, g, b = px[x, y][:3]
            # the key is a saturated green: high green, low red and blue. Everything else — skin,
            # black cloth, the chair's grey — fails at least one of these
            green = g > 90 and g - max(r, b) > 45
            row.append(not green)
        rows.append(row)
    return rows


def profile(rows: list[list[bool]]) -> list[int]:
    out = []
    for row in rows:
        xs = [x for x, on in enumerate(row) if on]
        out.append(xs[-1] - xs[0] + 1 if xs else 0)
    return out


def smooth_widths(widths: list[int], window: int = 7) -> list[int]:
    """Median filter. Single rows spike where hair, a hand or the chair touch the body; the landmarks
    are shapes that live over ten or twenty rows, so the filter is what makes them readable."""
    half = window // 2
    out = []
    for y in range(len(widths)):
        window_vals = [w for w in widths[max(0, y - half):y + half + 1] if w]
        out.append(sorted(window_vals)[len(window_vals) // 2] if window_vals else 0)
    return out


def runs(row: list[bool]) -> list[tuple[int, int]]:
    """Contiguous stretches of figure in one row — two legs give two runs, one skirt gives one."""
    out, start = [], None
    for x, on in enumerate(row):
        if on and start is None:
            start = x
        elif not on and start is not None:
            out.append((start, x - 1))
            start = None
    if start is not None:
        out.append((start, len(row) - 1))
    return out


def measure(path: Path) -> dict:
    image = Image.open(path)
    rows = mask(image)
    widths = smooth_widths(profile(rows))
    body = [y for y, w in enumerate(widths) if w > 0]
    if not body:
        return {"file": path.name, "ok": False, "why": "nothing on the key"}
    top, bottom = body[0], body[-1]
    height = bottom - top + 1
    if height < WIDTH * 0.8:
        return {"file": path.name, "ok": False,
                "why": f"figure only {height}px tall at {WIDTH}px wide — check the crop"}

    def band(lo: float, hi: float) -> tuple[int, int]:
        return top + round(height * lo), top + round(height * hi)

    shoulder = max(widths[slice(*band(0.18, 0.26))])
    # the waist is the narrowest row between the ribs and the hip, not the narrowest row anywhere:
    # a neck or an ankle would win that contest
    waist_lo, waist_hi = band(0.30, 0.44)
    waist_rows = [(widths[y], y) for y in range(waist_lo, waist_hi) if widths[y]]
    waist, waist_y = min(waist_rows)
    hip_lo, hip_hi = band(0.44, 0.62)
    hip_rows = [(widths[y], y) for y in range(hip_lo, hip_hi) if widths[y]]
    hip, hip_y = max(hip_rows)
    # one thigh: the widest single run in the top of the leg, so two legs side by side are not
    # counted as one thigh
    thigh_lo, thigh_hi = band(0.58, 0.70)
    thigh = max((max((b - a + 1 for a, b in runs(rows[y])), default=0)
                 for y in range(thigh_lo, thigh_hi)), default=0)
    return {"file": path.name, "ok": True, "height": height,
            "shoulder": shoulder, "waist": waist, "hip": hip, "thigh": thigh,
            "hip_shoulder": round(hip / shoulder, 3),
            "waist_hip": round(waist / hip, 3),
            "thigh_waist": round(thigh / waist, 3),
            "taper": round(shoulder / waist, 3),
            "hip_level": round((hip_y - top) / height, 3),
            "waist_level": round((waist_y - top) / height, 3)}


def rows_for(paths: list[Path]) -> list[dict]:
    return [measure(p) for p in paths]


def main() -> int:
    ap = argparse.ArgumentParser(description="figure — silhouette ratios, canon against the lab")
    ap.add_argument("--files", nargs="*")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.files:
        paths = [Path(f) for f in args.files]
    else:
        paths = [CANON] + sorted(LAB.glob("s1[01]_*.png"))
    data = rows_for(paths)

    if args.json:
        print(json.dumps(data, indent=1, ensure_ascii=False))
        return 0

    head = (f"{'file':18s} {'taper':>6s} {'hip/sh*':>8s} {'waist/hip*':>11s} {'thigh/wa*':>9s} "
            f"{'waist lvl':>10s}")
    print(head)
    print("-" * len(head))
    canon = next((d for d in data if d["file"] == CANON.name and d["ok"]), None)
    for d in data:
        if not d["ok"]:
            print(f"{d['file']:18s}  not measured: {d['why']}")
            continue
        print(f"{d['file']:18s} {d['taper']:6.3f} {d['hip_shoulder']:8.3f} {d['waist_hip']:11.3f} "
              f"{d['thigh_waist']:9.3f} {d['waist_level']:10.3f}")
    print("\n* hip, waist/hip and thigh/waist include whatever the figure overlaps — in this project "
          "that is the chair.\n  taper (shoulder/waist) and waist level are read from the torso, "
          "which the chair does not touch.")
    if canon:
        print(f"canon = {canon['file']}: taper {canon['taper']}, waist level {canon['waist_level']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

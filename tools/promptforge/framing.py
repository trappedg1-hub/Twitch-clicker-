#!/usr/bin/env python3
"""framing — does anything touch the edge of the frame?

Every frame of s18–t9 was asked for with "the whole chair, all five castors" in the LAYOUT line, and
`qc` has been printing the truth underneath for rounds: `bottom-row 0.09 … 0.33`. Nine per cent of the
last rows of the image is figure. That is the castors being cut off, and no machine check ever looked
at it, so every round shipped it and every round the eye found it afterwards.

The count line is the one part of the prompt the model has never ignored. So the fix is three things
and only the third is a prompt: a number for the defect, a line in the count, and a rule that a frame
is not accepted while the number is above zero.

    python3 tools/promptforge/framing.py deliverables/day9/lab/*.png
    python3 tools/promptforge/framing.py --json f.png
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image

KEY = (0x3C, 0xB8, 0x21)
ROWS = 14  # how many rows count as "the edge"
# the gate: antialiasing plus the curve of one wheel is allowed, half a castor is not
ACCEPT = 0.07


def _is_key(r: int, g: int, b: int) -> bool:
    # the same test keyplate/QC use: saturated green, low red and blue
    return g > 90 and g - max(r, b) > 45


def edges(path: Path | str, rows: int = ROWS) -> dict:
    img = Image.open(path).convert("RGB")
    w, h = img.size
    px = img.load()
    bands = {"top": range(0, rows), "bottom": range(h - rows, h),
             "left": range(0, rows), "right": range(w - rows, w)}
    out = {"file": Path(path).name, "size": [w, h], "rows": rows}
    for name, idx in bands.items():
        hit = total = 0
        for i in idx:
            for j in range(w if name in ("top", "bottom") else h):
                x, y = (j, i) if name in ("top", "bottom") else (i, j)
                total += 1
                if not _is_key(*px[x, y][:3]):
                    hit += 1
        out[name] = round(hit / max(1, total), 3)
    out["clean"] = out["bottom"] <= ACCEPT and out["left"] <= ACCEPT and out["right"] <= ACCEPT
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--rows", type=int, default=ROWS)
    args = ap.parse_args()
    rows = [edges(p, args.rows) for p in args.paths]
    if args.json:
        print(json.dumps(rows, indent=1))
        return 0
    print(f"{'file':26s} {'bottom':>7s} {'left':>6s} {'right':>6s} {'top':>6s}  edge")
    for r in rows:
        verdict = "clean" if r["clean"] else ("BOTTOM CUT" if r["bottom"] else "side cut")
        print(f"{r['file']:26s} {r['bottom']:7.3f} {r['left']:6.3f} {r['right']:6.3f} {r['top']:6.3f}  {verdict}")
    cut = [r["file"] for r in rows if not r["clean"]]
    print(f"  {len(rows) - len(cut)}/{len(rows)} clean; {len(cut)} cut"
          + (f" — {', '.join(cut[:6])}" if cut else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())

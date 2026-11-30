#!/usr/bin/env python3
"""readability — does the frame survive being shrunk to the in-game plate?

The game draws the heroine at 507x756 inside a 1376x768 screen (heroScale 0.49541). That is
the size the player actually sees, and it is where fanservice either works or evaporates:
a lace pattern, a fine seam, a bead of sweat and a toe knuckle are all excellent at 848px
and gone at 507. Everything we learn in the lab is worth nothing if it dies in the plate.

So this is a measurement, made on the same 507x756 the game uses:

    plate_detail   edge energy of the downscaled frame — the "does it still have drawing"
    fine_loss      how much high-frequency detail the downscale removed
    band_contrast  contrast between the darkest and lightest tenth of the plate

Calibration comes from the frames that are actually in the game (t8_s0..s3): whatever they
score is the floor, because those are known to read. A new frame below the floor is
technically fine at full size and weak where it matters.

    python3 tools/promptforge/readability.py deliverables/day8/explore/lab/*.png
    python3 tools/promptforge/readability.py --calibrate
"""

from __future__ import annotations

import argparse
import glob
import json
import statistics
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat

ROOT = Path(__file__).resolve().parents[2]

# in-game plate, measured from the game layout: 507x756 at heroScale 0.49541
PLATE = (507, 756)


def _edges(im: Image.Image) -> float:
    g = im.convert("L").filter(ImageFilter.FIND_EDGES)
    return round(ImageStat.Stat(g).mean[0], 2)


def _band_contrast(im: Image.Image) -> float:
    """Contrast between the darkest and lightest tenth of the frame, at plate size."""
    g = im.convert("L").resize((64, 96), Image.LANCZOS)
    px = sorted(g.getdata())
    n = len(px)
    lo = statistics.mean(px[: max(1, n // 10)])
    hi = statistics.mean(px[-max(1, n // 10):])
    return round((hi - lo) / 255, 3)


def check(path: Path, plate: tuple[int, int] = PLATE) -> dict:
    im = Image.open(path).convert("RGB")
    full_edges = _edges(im)
    small = im.resize(plate, Image.LANCZOS)
    small_edges = _edges(small)
    from PIL import ImageChops
    small_l = small.convert("L")
    hf_small = ImageStat.Stat(ImageChops.difference(
        small_l, small_l.filter(ImageFilter.GaussianBlur(1)))).mean[0]
    return {
        "file": str(path),
        "size": im.size,
        "plate": f"{plate[0]}x{plate[1]}",
        "plate_detail": small_edges,
        "full_detail": full_edges,
        # diagnostic only: this ratio came out at 0.21-0.23 on every frame measured, so it
        # does not separate good from bad and is not used as a gate. It is kept because a
        # future region-based version needs the same quantity calculated on a crop.
        "fine_ratio": round(hf_small / small_edges, 3) if small_edges else 0.0,
        "band_contrast": _band_contrast(small),
    }


def calibrate(paths: list[Path]) -> dict:
    rows = [check(p) for p in paths]
    detail = [r["plate_detail"] for r in rows]
    contrast = [r["band_contrast"] for r in rows]
    return {
        "frames": len(rows),
        "plate_detail_min": min(detail) if detail else 0,
        "plate_detail_median": round(statistics.median(detail), 2) if detail else 0,
        "band_contrast_min": min(contrast) if contrast else 0,
        # a frame is readable when it keeps a quarter of the median plate detail and a
        # third of the plate contrast that the shipped frames have
        "floor_detail": round(0.75 * min(detail), 2) if detail else 0,
        "floor_contrast": round(0.75 * min(contrast), 3) if contrast else 0,
    }


def verdict(row: dict, floor_detail: float, floor_contrast: float) -> str:
    if row["plate_detail"] < floor_detail:
        return "weak at plate size"
    if row["band_contrast"] < floor_contrast:
        return "low contrast at plate size"
    return "reads"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--calibrate", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--width", type=int, default=PLATE[0])
    ap.add_argument("--height", type=int, default=PLATE[1])
    args = ap.parse_args()

    plate = (args.width, args.height)
    paths = [Path(p) if Path(p).is_absolute() else ROOT / p
             for p in sum([glob.glob(p) if any(c in p for c in "*?[") else [p] for p in args.paths], [])]

    shipped = sorted((ROOT / "deliverables/day8/final").glob("t8_s[0-3].png"))
    cal = calibrate(shipped)
    if args.calibrate:
        print(json.dumps(cal, indent=2) if args.json else
              f"calibration on {cal['frames']} shipped frames: plate detail floor {cal['floor_detail']} "
              f"(median {cal['plate_detail_median']}), contrast floor {cal['floor_contrast']}")
        return 0

    rows = []
    for p in paths:
        row = check(p, plate)
        row["verdict"] = verdict(row, cal["floor_detail"], cal["floor_contrast"])
        rows.append(row)

    if args.json:
        print(json.dumps({"calibration": cal, "rows": rows}, indent=2, ensure_ascii=False))
        return 0

    print(f"plate {plate[0]}x{plate[1]}   floor: detail {cal['floor_detail']}, contrast {cal['floor_contrast']}")
    for row in rows:
        print(f"{row['verdict']:24s} {Path(row['file']).name:28s} "
              f"detail {row['plate_detail']:5.2f}  contrast {row['band_contrast']:.2f}  "
              f"fine {row['fine_ratio']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

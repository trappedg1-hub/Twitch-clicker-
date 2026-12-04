#!/usr/bin/env python3
"""squint — the test the eye does, made executable.

An illustration "reads at plate size" if the shapes still separate when it is small. Artists
squint to check this; a machine can do something better: downscale to the plate width, bring it
back up without smoothing, and look at what survived.

    python3 tools/promptforge/squint.py --files a.png b.png --px 120 --out sq_sheet.png

Two numbers per file, both measured on the downscaled image:

- `contrast`  — standard deviation of luminance at squint size. Our accepted frames sit at
  0.155-0.192 at 120 px, which is why the floor is *calibrated* (`--calibrate`) instead of
  guessed: a green field dominates the mean, so absolute numbers are smaller than intuition says.
- `edge`      — mean gradient magnitude, accepted frames 7.7-10.9 at 120 px. This is the number
  that actually separates a readable silhouette from a mush.

`--compare` prints the squint numbers next to readability.py's plate numbers for the same files,
so a disagreement between "the metric says it reads" and "it does not read" becomes visible
instead of being a matter of taste.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageStat

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PX = 120


def squint_image(path: Path, px: int = DEFAULT_PX) -> Image.Image:
    img = Image.open(path).convert("RGB")
    w, h = img.size
    small = img.resize((px, max(1, round(px * h / w))), Image.LANCZOS)
    return small.resize((w, h), Image.NEAREST)


def measure(path: Path, px: int = DEFAULT_PX) -> dict:
    small = Image.open(path).convert("L").resize(
        (px, max(1, round(px * Image.open(path).height / Image.open(path).width))), Image.LANCZOS)
    flat = ImageStat.Stat(small)
    edges = small.filter(ImageFilter.FIND_EDGES)
    return {
        "file": path.name,
        "px": px,
        "contrast": round(flat.stddev[0] / 255, 3),
        "edge": round(ImageStat.Stat(edges).mean[0] / 255 * 100, 2),
        "mean": round(flat.mean[0] / 255, 3),
    }


def sheet(files: list[Path], px: int, out: Path, cols: int = 3) -> Path:
    tiles = []
    for f in files:
        img = Image.open(f).convert("RGB")
        w, h = img.size
        thumb = img.resize((px, max(1, round(px * h / w))), Image.LANCZOS)
        thumb = thumb.resize((thumb.width * 2, thumb.height * 2), Image.NEAREST)
        tiles.append((f.name, thumb))
    tw, th = tiles[0][1].size
    rows = (len(tiles) + cols - 1) // cols
    pad, label = 6, 14
    canvas = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad + label) + pad), (24, 24, 28))
    for i, (name, thumb) in enumerate(tiles):
        x = pad + (i % cols) * (tw + pad)
        y = pad + (i // cols) * (th + pad + label)
        canvas.paste(thumb, (x, y))
    canvas.save(out)
    return out


DEFAULT_FLOOR = {"contrast": 0.150, "edge": 7.70}


def plate_numbers(files: list[Path]) -> dict[str, dict]:
    sys.path.insert(0, str(ROOT / "tools/promptforge"))
    import readability  # noqa: E402

    out = {}
    for f in files:
        try:
            out[f.name] = readability.check(f)
        except Exception as exc:  # pragma: no cover - measurement is advisory
            out[f.name] = {"error": str(exc)}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--files", nargs="+", required=True)
    ap.add_argument("--px", type=int, default=DEFAULT_PX)
    ap.add_argument("--out", help="squint sheet to write")
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--compare", action="store_true", help="show plate numbers beside squint numbers")
    ap.add_argument("--calibrate", action="store_true", help="print the floor these files imply")
    args = ap.parse_args()

    files = [Path(f) if Path(f).is_absolute() else ROOT / f for f in args.files]
    rows = [measure(f, args.px) for f in files]
    plate = plate_numbers(files) if args.compare else {}

    for r in rows:
        line = f"{r['file']:14s} squint {r['px']}px  contrast {r['contrast']:5.3f}  edge {r['edge']:6.2f}"
        if args.compare and r["file"] in plate:
            p = plate[r["file"]]
            if "detail" in p:
                line += f"   | plate detail {p['detail']:5.2f} contrast {p['contrast']:5.3f}"
            else:
                line += f"   | plate {p}"
        print(line)

    if args.calibrate:
        floor = {"contrast": min(r["contrast"] for r in rows),
                 "edge": min(r["edge"] for r in rows)}
        print(f"floor from {len(rows)} files: contrast {floor['contrast']:.3f}  edge {floor['edge']:.2f}")
        return 0

    weak = [r["file"] for r in rows
            if r["contrast"] < DEFAULT_FLOOR["contrast"] or r["edge"] < DEFAULT_FLOOR["edge"]]
    print("squint: " + ("all shapes separate" if not weak else "dissolves: " + ", ".join(weak)))

    if args.out:
        out = Path(args.out) if Path(args.out).is_absolute() else ROOT / args.out
        print(f"sheet: {sheet(files, args.px, out, args.cols)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

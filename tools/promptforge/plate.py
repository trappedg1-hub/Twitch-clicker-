#!/usr/bin/env python3
"""plate — the cutout placed on the canvas the manifest demands.

`assets.py` describes five canvases and refuses any PNG that is not on one of them, which is right:
a sprite that is 848x1264 will not line up with the sprite it is a cell of. What was missing is the
step between the frame and the canvas. `cutout.py` produces an alpha at the frame's own size; this
tool puts that figure on the declared canvas at the declared height.

The spec is the contract (`assets.SPECS`): a sprite is 1080x1920 with feet at 92 % of the height and
head at 6 %, never touching either edge. So the tool scales the subject so its height is exactly the
span between those two lines, and drops it so the lowest opaque pixel sits on the 92 % line, then
centres it horizontally on the subject's own centre of mass rather than on the bounding box — a figure
balanced on a chair leans, and the bounding box centres the chair while the body sits off to one side.

    python3 tools/promptforge/plate.py deliverables/day8/explore/cut/s19_b_none_a.png --kind sprite
    python3 tools/promptforge/plate.py cut/*_a.png --kind sprite --out-dir deliverables/day8/explore/set
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import assets  # noqa: E402  (the canvas table is the contract; do not duplicate the numbers)


def subject_box(rgba: Image.Image, alpha_floor: int = 8) -> tuple[int, int, int, int]:
    a = np.asarray(rgba)[..., 3]
    ys, xs = np.nonzero(a > alpha_floor)
    if not len(ys):
        raise ValueError("empty alpha — nothing to place")
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def _body(src: Path | str) -> Image.Image:
    rgba = Image.open(src).convert("RGBA")
    x0, y0, x1, y1 = subject_box(rgba)
    return rgba.crop((x0, y0, x1, y1))


def plate_set(paths: list[Path | str], kind: str = "sprite", out_dir: Path | None = None) -> list[dict]:
    """One scale for the whole set.

    s19 measured why this has to be its own function: plated frame by frame, the four chair frames
    fitted by width (the armrests are the widest thing) and the one narrow pose fitted by height, so
    the set arrived with heads at 0.099 and 0.060 — a 0.039 drift against a 0.03 tolerance, produced
    entirely by the plater. The scale is a property of the *set*, so it is computed once, from the
    member that needs the smallest one, and every cell uses it.
    """
    spec = assets.SPECS[kind]
    cw, ch = spec["size"]
    margin = spec.get("margin", 0.02)
    top_line = int(round(ch * spec.get("head", 0.06)))
    foot_line = int(round(ch * spec.get("foot", 0.92)))
    bodies = [_body(p) for p in paths]
    scale = min(
        min((foot_line - top_line) / b.height for b in bodies),
        min((cw * (1 - 2 * margin)) / b.width for b in bodies),
    )
    out = []
    for src, body in zip(paths, bodies):
        out.append(_place(src, body, kind, scale, out_dir))
    return out


def _place(src: Path | str, body: Image.Image, kind: str, scale: float,
           out_dir: Path | None) -> dict:
    spec = assets.SPECS[kind]
    cw, ch = spec["size"]
    foot_line = int(round(ch * spec.get("foot", 0.92)))
    new_w = max(1, round(body.width * scale))
    new_h = max(1, round(body.height * scale))
    scaled = body.resize((new_w, new_h), Image.LANCZOS)
    arr = np.asarray(scaled)[..., 3].astype(np.float64)
    xs = arr.sum(axis=0)
    mass_x = int(round((xs * np.arange(len(xs))).sum() / max(1e-9, xs.sum())))
    left = int(round(cw / 2 - mass_x))
    left = max(0, min(cw - new_w, left)) if new_w <= cw else 0
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    canvas.alpha_composite(scaled, (left, foot_line - new_h))
    dest = (out_dir / f"{Path(src).stem}.png") if out_dir else \
        Path(src).with_name(f"{Path(src).stem}_{kind}.png")
    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dest)
    a = np.asarray(canvas)[..., 3]
    ys, xs2 = np.nonzero(a > 8)
    return {"file": Path(src).name, "kind": kind, "out": str(dest), "size": f"{cw}x{ch}",
            "top": round(ys.min() / ch, 3), "bottom": round((ys.max() + 1) / ch, 3),
            "left": round(xs2.min() / cw, 3), "right": round((xs2.max() + 1) / cw, 3),
            "scale": round(scale, 4)}


def plate(src: Path | str, kind: str = "sprite", out: Path | None = None) -> dict:
    spec = assets.SPECS[kind]
    cw, ch = spec["size"]
    rgba = Image.open(src).convert("RGBA")
    x0, y0, x1, y1 = subject_box(rgba)
    body = rgba.crop((x0, y0, x1, y1))

    top_line = int(round(ch * spec.get("head", 0.06)))       # 6 % — the contract in assets.SPECS
    foot_line = int(round(ch * spec.get("foot", 0.92)))      # 92 %
    # the vertical contract is 6 % -> 92 %, but a subject wider than the canvas has to be fitted by
    # its width first: the chair's armrests reach the frame edges at the vertical scale, and a sprite
    # touching both edges is exactly what assets.py refuses. So the scale is the smaller of the two
    # and the head lands *below* 6 % on a wide subject. Deterministic, which is what a set needs.
    margin = spec.get("margin", 0.02)
    scale_v = (foot_line - top_line) / body.height
    scale_h = (cw * (1 - 2 * margin)) / body.width
    scale = min(scale_v, scale_h)
    new_w = max(1, round(body.width * scale))
    new_h = max(1, round(body.height * scale))
    scaled = body.resize((new_w, new_h), Image.LANCZOS)

    # centre on the subject's own mass, not on its bounding box: a figure on a chair has a wide base
    arr = np.asarray(scaled)[..., 3].astype(np.float64)
    xs = arr.sum(axis=0)
    mass_x = int(round((xs * np.arange(len(xs))).sum() / max(1e-9, xs.sum())))
    left = int(round(cw / 2 - mass_x))
    left = max(0, min(cw - new_w, left)) if new_w <= cw else 0

    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    canvas.alpha_composite(scaled, (left, foot_line - new_h))

    dest = out or Path(src).with_name(f"{Path(src).stem}_{kind}.png")
    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dest)

    a = np.asarray(canvas)[..., 3]
    ys, xs2 = np.nonzero(a > 8)
    return {"file": Path(src).name, "kind": kind, "out": str(dest), "size": f"{cw}x{ch}",
            "top": round(ys.min() / ch, 3), "bottom": round((ys.max() + 1) / ch, 3),
            "left": round(xs2.min() / cw, 3), "right": round((xs2.max() + 1) / cw, 3),
            "fit": "width" if scale_h < scale_v else "height"}


def main() -> int:
    ap = argparse.ArgumentParser(description="place a cutout on a declared canvas")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--kind", default="sprite", choices=sorted(assets.SPECS))
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--set", action="store_true",
                    help="one shared scale for all the frames (a set, not a pile of sprites)")
    args = ap.parse_args()
    out_dir = Path(args.out_dir) if args.out_dir else None
    if args.set:
        for r in plate_set(args.paths, args.kind, out_dir):
            print(f"{r['file']:24s} -> {r['out']}  {r['size']}  head {r['top']:.3f} "
                  f"feet {r['bottom']:.3f}  x {r['left']:.3f}-{r['right']:.3f}  "
                  f"scale {r['scale']}")
        return 0
    for p in args.paths:
        src = Path(p)
        dest = (out_dir / f"{src.stem}.png") if out_dir else None
        r = plate(src, args.kind, dest)
        print(f"{r['file']:24s} -> {r['out']}  {r['size']}  head {r['top']:.3f} "
              f"feet {r['bottom']:.3f}  x {r['left']:.3f}-{r['right']:.3f}  fit {r['fit']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

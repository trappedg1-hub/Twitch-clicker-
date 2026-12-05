#!/usr/bin/env python3
"""Build a pure #00FF00 layout/framing reference from an approved or near-pass cutout.

Why (GitHub research -> tool calibration, v4.5.0):
- Google Gemini Image / Nano Banana docs & OpenAI Cookbook: complex poses and exact framing
  converge far more reliably with an explicit layout/pose reference than with percentage prose.
- Bananavision bucket split: Image 1 = Character identity + illustration medium;
  Image 2 = Layout / composition / camera distance / scale lock.
- Runs 75/77/78 (`heat_27` bunny): text-only `12% / 18% headroom` was ignored 3x in a row
  because Image 1's full-body vertical template pulled shins to y=H and ears to y=0.

Usage:
    python3 scripts/make_layout_ref.py keyed_or_raw.png out_layout.png \
        --fill-pct 74 --top-margin-pct 14 [--raw-green]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

CHROMA = (0, 255, 0, 255)


def build_layout_ref(
    source: Path,
    out_path: Path,
    size: tuple[int, int] = (848, 1264),
    fill_pct: float = 74.0,
    top_margin_pct: float = 14.0,
    silhouette: bool = False,
    max_width_pct: float = 80.0,
    trim_column: bool = False,
    crop_below_pct: float | None = None,
) -> dict[str, int | tuple[int, int]]:
    img = Image.open(source).convert("RGBA")
    w, h = size
    if img.size != size:
        # Raw 2:3 plates may differ slightly; resize proportionally onto target canvas first.
        scale = min(w / img.width, h / img.height)
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.Resampling.LANCZOS)
    if img.getextrema()[3] == (255, 255):
        # Raw green-screen input: import the repo keyer so green becomes transparent first.
        import importlib.util

        spec = importlib.util.spec_from_file_location("key_plate", Path(__file__).with_name("key_plate.py"))
        if spec is None or spec.loader is None:
            raise RuntimeError("cannot load key_plate.py")
        kp = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kp)
        rgb = img.convert("RGB")
        keyed = kp.despill(rgb)
        keyed.putalpha(kp.build_matte(rgb))
        img = keyed

    if crop_below_pct is not None:
        from PIL import ImageDraw as _ID
        a = img.getchannel("A")
        _ID.Draw(a).rectangle((0, round(img.height * crop_below_pct / 100.0), img.width, img.height), fill=0)
        img.putalpha(a)
    if trim_column:
        # v4.6.1 (run 97 gas-lift leak): game sprites carry a narrow central chair column below
        # the wide seat cushion; erase central runs < 26% width below the seat row so Image 2
        # stops pulling the gas-lift cylinder into pinup cut-ins while keeping off-center feet.
        import numpy as np
        a = np.asarray(img.getchannel("A")).copy()
        opaque = a >= 32
        widths = opaque.sum(axis=1)
        wide_rows = np.where(widths >= 0.55 * max(1, widths.max()))[0]
        if wide_rows.size:
            seat_bottom = int(wide_rows[-1])
            hh, ww = opaque.shape
            for yy in range(seat_bottom + max(2, hh // 60), hh):
                row = opaque[yy]
                xx = np.where(row)[0]
                if not xx.size:
                    continue
                splits = np.where(np.diff(xx) > 1)[0] + 1
                for run in np.split(xx, splits):
                    cx = 0.5 * (run[0] + run[-1])
                    if run.size < 0.26 * ww and abs(cx - 0.5 * ww) < 0.16 * ww:
                        a[yy, run] = 0
            img.putalpha(Image.fromarray(a, "L"))

    bbox = img.getchannel("A").getbbox()
    if bbox is None:
        raise ValueError("source has an empty alpha mask")
    subj = img.crop(bbox)
    target_h = round(h * fill_pct / 100.0)
    scale = target_h / subj.height
    target_w = round(subj.width * scale)
    if target_w > round(w * max_width_pct / 100.0):
        scale = (w * max_width_pct / 100.0) / subj.width
        target_w = round(subj.width * scale)
        target_h = round(subj.height * scale)
    subj = subj.resize((target_w, target_h), Image.Resampling.LANCZOS)
    if silhouette:
        # v4.5.1 (run 81 input_declined postmortem): hosted filters inspect reference
        # images too — a bare string-bikini rear ref primes `rear-bikini` declines.
        # A flat graphite mannequin preserves exact pose/framing geometry with zero skin cues.
        # v4.5.2: WebP cutouts (e.g. Day-3 sprites) carry tiny interior alpha=0 pinholes
        # between hair strands/toes that read as green speckles inside a flat mannequin.
        # Flood-fill exterior background from a 1px padded border: any background pixel
        # NOT reachable from outside is an enclosed hole and becomes opaque graphite.
        alpha = subj.getchannel("A")
        bg = Image.new("L", (subj.width + 2, subj.height + 2), 255)
        bg.paste(alpha.point(lambda a: 0 if a >= 32 else 255), (1, 1))
        ImageDraw.floodfill(bg, (0, 0), 128)
        holes = bg.crop((1, 1, subj.width + 1, subj.height + 1)).point(lambda v: 255 if v == 255 else 0)
        solid_alpha = ImageChops.lighter(alpha, holes)
        mannequin = Image.new("RGBA", subj.size, (44, 44, 52, 255))
        mannequin.putalpha(solid_alpha)
        subj = mannequin

    canvas = Image.new("RGBA", size, CHROMA)
    x = (w - target_w) // 2
    y = round(h * top_margin_pct / 100.0)
    if y + target_h > h - round(h * 0.04):
        y = max(0, h - round(h * 0.04) - target_h)
    canvas.alpha_composite(subj, (x, y))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path)
    return {"canvas": size, "placed_box": (x, y, x + target_w, y + target_h)}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--width", type=int, default=848)
    p.add_argument("--height", type=int, default=1264)
    p.add_argument("--fill-pct", type=float, default=74.0)
    p.add_argument("--top-margin-pct", type=float, default=14.0)
    p.add_argument("--silhouette", action="store_true", help="Flatten subject to a neutral graphite mannequin")
    p.add_argument("--trim-column", action="store_true", help="Erase narrow central chair gas-lift column below seat cushion")
    p.add_argument("--crop-below", type=float, default=None, help="Zero alpha below this %% of source height before scaling")
    args = p.parse_args()
    info = build_layout_ref(args.source, args.out, (args.width, args.height), args.fill_pct, args.top_margin_pct, silhouette=args.silhouette, trim_column=args.trim_column, crop_below_pct=args.crop_below)
    print(info)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

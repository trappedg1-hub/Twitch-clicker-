#!/usr/bin/env python3
"""Fit a keyed RGBA pinup cutout onto its native transparent canvas with guaranteed margins (v4.6.2).

Hosted generators often let wide T-armrests touch x=0 / x=W (run 124 rear lookback).
Scaling the ALREADY-KEYED RGBA down onto a transparent canvas avoids any green-screen
resampling halo (unlike scaling raw RGB on #00FF00) while preserving every armrest,
finger and hair wisp inside >= `side_pct` margins and >= `top_pct` headroom.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image


def fit_cutout(
    source: Path,
    out: Path,
    size: tuple[int, int] = (848, 1264),
    top_pct: float = 15.0,
    side_pct: float = 8.0,
    bottom_pct: float = 0.0,
    upscale_to_source: bool = True,
) -> dict[str, object]:
    im = Image.open(source).convert("RGBA")
    w, h = im.size if not upscale_to_source else size
    bbox = im.getchannel("A").point(lambda a: 255 if a >= 24 else 0).getbbox()
    if bbox is None:
        raise ValueError("empty alpha channel")
    subj = im.crop(bbox)
    top_pad = round(h * top_pct / 100.0)
    side_pad = round(w * side_pct / 100.0)
    bot_pad = round(h * bottom_pct / 100.0)
    avail_w = w - 2 * side_pad
    avail_h = h - top_pad - bot_pad
    # Never upscale beyond the cutout's native size; only shrink when margins are violated.
    scale = min(1.0, avail_w / subj.width, avail_h / subj.height)
    nw = max(1, round(subj.width * scale))
    nh = max(1, round(subj.height * scale))
    resized = subj.resize((nw, nh), Image.Resampling.LANCZOS) if scale < 1.0 else subj
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x = (w - nw) // 2
    y = top_pad + max(0, (avail_h - nh) // 2 if bottom_pct > 0 else 0)
    if y + nh > h - bot_pad:
        y = h - bot_pad - nh
    canvas.alpha_composite(resized, (x, y))
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, format="WEBP", quality=97, method=6)
    return {
        "source": str(source),
        "out": str(out),
        "size": [w, h],
        "scale": round(scale, 4),
        "before_bbox": list(bbox),
        "after_bbox": [x, y, x + nw, y + nh],
        "top_pct": round(100.0 * y / h, 2),
        "side_pct": round(100.0 * min(x, w - (x + nw)) / w, 2),
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--top-pct", type=float, default=15.0)
    p.add_argument("--side-pct", type=float, default=8.0)
    p.add_argument("--bottom-pct", type=float, default=0.0)
    args = p.parse_args()
    print(json.dumps(fit_cutout(args.source, args.out, top_pct=args.top_pct, side_pct=args.side_pct, bottom_pct=args.bottom_pct), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

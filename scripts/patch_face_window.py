#!/usr/bin/env python3
"""Take one generated face variant and put ONLY the window it was generated for back onto the plate.

This is `build_face_states.py` for a different job. That script rebuilds an *eye* patch from a generated
frame; this one removes an accessory (Day 9 shipped with thin glasses; the character canon has none) by
replacing a feathered ellipse around the frames with the same face, redrawn without them.

Why not regenerate the plate: the game plate is approved art. Image generation redraws hair, hands, blush
and background a little every time, so swapping the whole frame is a visible change to a frame nobody
complained about. Only the glasses window is touched here; every other pixel is the original.

Registration is a brute-force search over a small scale range and integer shifts, scored on the *ring*
just outside the window — skin, brow and hair that both images should agree on. The window itself is
excluded from the score, because that is exactly where they are supposed to differ.

    python3 scripts/patch_face_window.py \
        --plate public/art/heroine_t9_s1.webp \
        --gen deliverables/day9/glasses/t9_s1_noglass_raw.png \
        --crop 600,120,900,360 --center 715,205 --radius 108,60 \
        --out /tmp/t9_s1_patched.png --check /tmp/t9_s1_check.jpg [--apply]

Registration search
    `--scale-min/--scale-max/--scale-step` and `--shift-max/--shift-step` widen the brute-force sweep for
    a generator that re-framed the crop (the pilot needed nothing; the step-2 crop came back at a
    different zoom). A coarse sweep runs first, then a five-times finer sweep around its winner.
    `--crop` must be the exact region the generator was shown — the ring score only means something if
    both images cover the same pixels.

Cropping for the generator
    Give it the eyes and nothing else. A crop that reaches the collarbones is refused upstream by the
    image content filter even when the prompt is only "remove the glasses"; the same prompt on a
    face-only crop of the same plate goes through.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plate", required=True)
    ap.add_argument("--gen", required=True)
    ap.add_argument("--crop", required=True, help="x0,y0,x1,y1 of the region the generator was shown")
    ap.add_argument("--center", required=True, help="cx,cy of the window, plate pixels")
    ap.add_argument("--radius", required=True, help="rx,ry of the window, plate pixels")
    ap.add_argument("--out", required=True, help="patched PNG (RGBA if the plate has alpha)")
    ap.add_argument("--check", default=None, help="side-by-side JPEG for review")
    ap.add_argument("--apply", action="store_true", help="write --out over --plate (webp, same bytes)")
    ap.add_argument("--feather", type=float, default=6.0)
    ap.add_argument("--scale-min", type=float, default=0.985)
    ap.add_argument("--scale-max", type=float, default=1.015)
    ap.add_argument("--scale-step", type=float, default=0.005)
    ap.add_argument("--shift-max", type=int, default=8, help="shift search radius, plate pixels")
    ap.add_argument("--shift-step", type=int, default=2)
    return ap.parse_args(argv)


def pairs(spec: str) -> tuple[float, float]:
    a, b = spec.split(",")
    return float(a), float(b)


def quad(spec: str) -> tuple[int, int, int, int]:
    x0, y0, x1, y1 = (int(v) for v in spec.split(","))
    return x0, y0, x1, y1


def ellipse(shape: tuple[int, int], cx: float, cy: float, rx: float, ry: float, feather: float) -> np.ndarray:
    yy, xx = np.mgrid[0 : shape[0], 0 : shape[1]]
    inside = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
    mask = Image.fromarray((inside * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(feather))
    return np.asarray(mask).astype(np.float32) / 255.0


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    plate = Image.open(args.plate).convert("RGBA")
    x0, y0, x1, y1 = quad(args.crop)
    cw, ch = x1 - x0, y1 - y0
    gen = Image.open(args.gen).convert("RGB")
    gen = gen.resize((cw, ch), Image.LANCZOS) if gen.size != (cw, ch) else gen

    plate_np = np.asarray(plate).astype(np.float32)
    crop_plate = plate_np[y0:y1, x0:x1, :3]
    gen_np = np.asarray(gen).astype(np.float32)

    cx, cy = pairs(args.center)
    rx, ry = pairs(args.radius)
    win = ellipse((ch, cw), cx - x0, cy - y0, rx, ry, args.feather)
    # Score on the ring outside the window but inside the crop, where the two images must agree.
    ring = (ellipse((ch, cw), cx - x0, cy - y0, rx * 1.35, ry * 1.55, 1.0) < 0.05) & (win < 0.02)
    if ring.sum() < 400:
        raise SystemExit("registration ring is empty — the window is too big for the crop")

    gray_p = crop_plate.mean(axis=2)
    gray_g = gen_np.mean(axis=2)

    def search(scale_lo: float, scale_hi: float, scale_step: float, shift: int, step: int, seed):
        best = seed
        scale = scale_lo
        scales = []
        while scale <= scale_hi + 1e-9:
            scales.append(round(scale, 4))
            scale += scale_step
        for sc in scales:
            sw, sh = int(round(cw * sc)), int(round(ch * sc))
            cand = np.asarray(gen.resize((sw, sh), Image.LANCZOS)).astype(np.float32)
            for dy in range(-shift, shift + 1, step):
                for dx in range(-shift, shift + 1, step):
                    # Place the scaled candidate so its centre lands on the crop centre + shift.
                    ox = (sw - cw) // 2 + dx
                    oy = (sh - ch) // 2 + dy
                    gx0, gy0 = max(0, ox), max(0, oy)
                    sx0, sy0 = max(0, -ox), max(0, -oy)
                    w = min(cw - gx0, sw - sx0)
                    h = min(ch - gy0, sh - sy0)
                    if w <= 0 or h <= 0:
                        continue
                    diff = np.abs(cand[sy0 : sy0 + h, sx0 : sx0 + w].mean(axis=2) - gray_p[gy0 : gy0 + h, gx0 : gx0 + w])
                    m = ring[gy0 : gy0 + h, gx0 : gx0 + w]
                    if m.sum() < 200:
                        continue
                    score = float(diff[m].mean())
                    if score < best[0]:
                        best = (score, sc, dx, dy)
        return best

    # Coarse sweep, then a fine sweep around the winner (a generator that re-frames the crop lands well
    # outside the +/-1.5 % window that was enough for the pilot).
    best = search(args.scale_min, args.scale_max, args.scale_step, args.shift_max, max(1, args.shift_step), (float("inf"), 1.0, 0, 0))
    if best[1] is not None:
        sc0, dx0, dy0 = best[1], best[2], best[3]
        fine_lo = max(0.8, sc0 - args.scale_step)
        fine_hi = min(1.2, sc0 + args.scale_step)
        best = search(fine_lo, fine_hi, args.scale_step / 5, max(1, args.shift_step), 1, best)
    score, scale, dx, dy = best
    print(f"registration: scale {scale}, shift ({dx},{dy}), ring residual {score:.2f}/255")

    sw, sh = int(round(cw * scale)), int(round(ch * scale))
    cand = np.asarray(gen.resize((sw, sh), Image.LANCZOS)).astype(np.float32)
    ox, oy = (sw - cw) // 2 + dx, (sh - ch) // 2 + dy
    # Compose the candidate onto a crop-sized canvas.
    canvas = np.zeros((ch, cw, 3), np.float32)
    valid = np.zeros((ch, cw), bool)
    gx0, gy0 = max(0, ox), max(0, oy)
    sx0, sy0 = max(0, -ox), max(0, -oy)
    w = min(cw - gx0, sw - sx0)
    h = min(ch - gy0, sh - sy0)
    canvas[gy0 : gy0 + h, gx0 : gx0 + w] = cand[sy0 : sy0 + h, sx0 : sx0 + w]
    valid[gy0 : gy0 + h, gx0 : gx0 + w] = True

    # Tone match on the ring: the generated frame's skin has to sit in the plate's colour space, or the
    # seam shows up as a brightness step even when the geometry is perfect.
    ring_use = ring & valid
    for c in range(3):
        p_vals = crop_plate[..., c][ring_use]
        g_vals = canvas[..., c][ring_use]
        if g_vals.size < 50:
            continue
        canvas[..., c] = (canvas[..., c] - g_vals.mean()) * (p_vals.std() / max(1e-3, g_vals.std())) + p_vals.mean()

    alpha = (win * valid)[..., None]
    merged = crop_plate * (1 - alpha) + canvas * np.clip(alpha, 0, 1)
    out_np = plate_np.copy()
    out_np[y0:y1, x0:x1, :3] = merged
    out = Image.fromarray(np.clip(out_np, 0, 255).astype(np.uint8), "RGBA")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.save(args.out)

    if args.check:
        left = plate.crop((x0, y0, x1, y1)).convert("RGB")
        right = out.crop((x0, y0, x1, y1)).convert("RGB")
        w2, h2 = left.size
        sheet = Image.new("RGB", (w2 * 2 + 8, h2), (18, 18, 20))
        sheet.paste(left, (0, 0))
        sheet.paste(right, (w2 + 8, 0))
        d = ImageDraw.Draw(sheet)
        d.text((4, h2 - 14), "before", fill=(255, 220, 120))
        d.text((w2 + 12, h2 - 14), "after", fill=(140, 255, 180))
        Path(args.check).parent.mkdir(parents=True, exist_ok=True)
        sheet.save(args.check, quality=92)

    if args.apply:
        # Re-encode the plate in place, same canvas and same alpha channel: the game loads this file.
        out.save(args.plate, "WEBP", quality=94, method=6, exact=True)
        print(f"applied to {args.plate}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))

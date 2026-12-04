#!/usr/bin/env python3
"""Day 8: proof a plate inside the real stream frame.

Mirrors StreamStage's layout maths instead of guessing it: the plate is 1024x1526 and
`heroScale = (768 - 12) / 1526 = 0.49541`, so it lands as 507x756 at x=434, y=6 and the
foreground desk covers its last 184 px of screen height.

    python3 scripts/day8_plate_proof.py \
        --plate deliverables/day8/plates/t8_s0.webp \
        --out deliverables/day8/s0_in_game.png
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "public/art"
VIRTUAL_W, VIRTUAL_H, CANVAS_H = 1376, 768, 753
PLATE_W, PLATE_H = 1024, 1526


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plate", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--scale", type=float, default=0.42, help="output scale of the 1376x753 frame")
    args = ap.parse_args()

    scale = (VIRTUAL_H - 12) / PLATE_H
    box_w, box_h = round(PLATE_W * scale), round(PLATE_H * scale)
    box_x, box_y = round((VIRTUAL_W - box_w) * 0.5), round((VIRTUAL_H - box_h) * 0.5)

    scene = Image.new("RGBA", (VIRTUAL_W, CANVAS_H), (10, 8, 12, 255))
    room = Image.open(ART / "bg_room_t1.webp").convert("RGBA")
    scene.alpha_composite(room.resize((VIRTUAL_W + 24, VIRTUAL_H + 16), Image.Resampling.LANCZOS), (-12, -8))
    plate = Image.open(args.plate).convert("RGBA")
    scene.alpha_composite(plate.resize((box_w, box_h), Image.Resampling.LANCZOS), (box_x, box_y))
    desk = Image.open(ART / "fg_desk_t1.webp").convert("RGBA")
    scene.alpha_composite(desk.resize((VIRTUAL_W + 28, VIRTUAL_H + 12), Image.Resampling.LANCZOS), (-14, -2))

    crop = scene.crop((190, 0, 1000, CANVAS_H)).convert("RGB")
    k = args.scale * 1.0
    out = crop.resize((round(crop.width * k * 1.5), round(crop.height * k * 1.5)), Image.Resampling.LANCZOS)
    out.save(args.out)
    print(f"plate {plate.size} -> {box_w}x{box_h} at ({box_x},{box_y}), scale {scale:.5f}")
    print(f"desk hides the plate's last {round(184 / scale)} px = {184 / box_h:.0%} of its screen height")
    print(f"wrote {args.out} {out.size}")


if __name__ == "__main__":
    main()

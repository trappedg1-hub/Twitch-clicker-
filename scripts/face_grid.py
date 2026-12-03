#!/usr/bin/env python3
"""Draw a labelled measuring grid over one plate's face, so the eye and mouth boxes can be read off.

`detect_face.py` finds the face on frontal plates and is useless on the tilted and lying poses of
Days 8 and 9 — the boxes for those twelve plates were measured by hand on a grid overlay, and this
is that overlay as a script instead of a one-off. It draws the plate's current manifest boxes on
top, so a wrong box is visible immediately: an eye box that lands on her cheek, a mouth box that
lands on her chin.

    python3 scripts/face_grid.py --art t9_s2                    # /tmp/t9_s2_grid.png
    python3 scripts/face_grid.py --art t8_s5 --scale 4 --step 20 --out /tmp/s5.png

Reading the output: green lines every `--step` plate pixels, red lines every 100, the number on
each red line is the plate coordinate. Boxes: eyes red, mouth blue, face magenta.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

ART = Path("public/art")
MANIFEST = ART / "face_kit" / "manifest.json"


def draw(art: str, scale: int, step: int, pad: int, out: Path) -> Path:
    entry = json.loads(MANIFEST.read_text())[f"heroine_{art}"]
    im = Image.open(ART / f"heroine_{art}.webp").convert("RGB")

    face = entry.get("face") or [300, 120, 720, 480]
    box = (
        max(0, face[0] - pad), max(0, face[1] - pad),
        min(im.width, face[2] + pad), min(im.height, face[3] + pad),
    )
    im = im.crop(box)
    x0, y0 = box[0], box[1]
    im = im.resize((im.width * scale, im.height * scale), Image.LANCZOS)

    d = ImageDraw.Draw(im)
    for x in range(x0 - x0 % step, box[2], step):
        px = (x - x0) * scale
        major = x % 100 == 0
        d.line([(px, 0), (px, im.height)], fill=(255, 60, 60) if major else (0, 190, 0), width=1)
        if x % (step * 2) == 0:
            d.text((px + 2, 2), str(x), fill=(255, 235, 60))
    for y in range(y0 - y0 % step, box[3], step):
        py = (y - y0) * scale
        major = y % 100 == 0
        d.line([(0, py), (im.width, py)], fill=(255, 60, 60) if major else (0, 190, 0), width=1)
        if y % (step * 2) == 0:
            d.text((2, py + 2), str(y), fill=(255, 235, 60))

    def rect(b, colour, width=2):
        d.rectangle(
            [(b[0] - x0) * scale, (b[1] - y0) * scale, (b[2] - x0) * scale, (b[3] - y0) * scale],
            outline=colour, width=width,
        )

    if entry.get("face"):
        rect(entry["face"], (255, 0, 255), 2)
    for b in entry.get("eyes", []):
        rect(b, (255, 0, 0), 2)
    if entry.get("mouth"):
        rect(entry["mouth"], (0, 150, 255), 2)
    for name, p in (entry.get("patches") or {}).items():
        rect([p["cx"] - p["w"] / 2, p["cy"] - p["h"] / 2,
              p["cx"] + p["w"] / 2, p["cy"] + p["h"] / 2], (0, 255, 255), 2)

    d.text((6, im.height - 16), f"{art}  grid {step}px  box {box}", fill=(255, 255, 255))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    print(f"{out}  ({im.width}x{im.height} from {box})")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--art", required=True, help="art key, e.g. t9_s2")
    ap.add_argument("--scale", type=int, default=3)
    ap.add_argument("--step", type=int, default=20)
    ap.add_argument("--pad", type=int, default=30)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    out = Path(args.out) if args.out else Path(f"/tmp/{args.art}_grid.png")
    draw(args.art, args.scale, args.step, args.pad, out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

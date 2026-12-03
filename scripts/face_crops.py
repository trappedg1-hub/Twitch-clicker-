#!/usr/bin/env python3
"""Cut the eyes and mouth windows a generator needs, from the manifest boxes, for many arts at once.

Every face patch starts as an image-to-image generation: "same frame, same hair, only the eyes are
closed" on one crop, "only the lips part" on another. Two rules came out of Days 8 and 9, and both
are enforced here instead of being remembered by hand:

- the crop is the eyes (or the lips) and nothing else — a crop that reaches the collarbones is
  refused upstream by the image content filter even when the prompt only asks for closed eyes;
- the crop is generous, ~230x115 for the eyes and ~170x110 for the mouth. A narrow mouth crop drags
  her chin into frame, and the generator answers with an open mouth on a light background.

    python3 scripts/face_crops.py --art t8_s3                 # one art
    python3 scripts/face_crops.py --art t8_s3,t8_s5,t9_s0     # a list
    python3 scripts/face_crops.py --missing                   # every art without patches

Output goes to `deliverables/concept/face_kit/gen/crops/<art>_eyes.png` and `<art>_mouth.png`, with
the exact crop box printed so `patch_face_window.py --crop` can be handed the same numbers.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

ART = Path("public/art")
MANIFEST = ART / "face_kit" / "manifest.json"
OUT = Path("deliverables/concept/face_kit/gen/crops")

# Window sizes measured on the approved plates: the smallest crop the filter still accepts, wide
# enough that the lids and the lip corners have room to move without eating hair.
EYES_MIN = (230, 112)
MOUTH_MIN = (168, 108)


def window(boxes: list[tuple[int, int, int, int]], min_size: tuple[int, int], pad: int = 18):
    x0 = min(b[0] for b in boxes) - pad
    y0 = min(b[1] for b in boxes) - pad
    x1 = max(b[2] for b in boxes) + pad
    y1 = max(b[3] for b in boxes) + pad
    w, h = max(min_size[0], x1 - x0), max(min_size[1], y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return (round(cx - w / 2), round(cy - h / 2), round(cx + w / 2), round(cy + h / 2))


def clamp(box, w: int, h: int):
    bw, bh = box[2] - box[0], box[3] - box[1]
    x0 = max(0, min(box[0], w - bw))
    y0 = max(0, min(box[1], h - bh))
    return (x0, y0, x0 + bw, y0 + bh)


def cut(art: str, entry: dict, outdir: Path) -> list[str]:
    plate = Image.open(ART / f"heroine_{art}.webp").convert("RGB")
    made = []
    for name, boxes, scale in (
        ("eyes", [tuple(b) for b in entry["eyes"]], EYES_MIN),
        ("mouth", [tuple(entry["mouth"])], MOUTH_MIN),
    ):
        box = clamp(window(boxes, scale), plate.width, plate.height)
        crop = plate.crop(box)
        path = outdir / f"{art}_{name}.png"
        crop.save(path)
        print(f"{path}  {crop.width}x{crop.height}  crop={','.join(str(v) for v in box)}")
        made.append(str(path))
    return made


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--art", default=None, help="comma-separated art keys, e.g. t8_s3,t9_s0")
    ap.add_argument("--missing", action="store_true", help="every art with boxes but no patches")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)

    data = json.loads(MANIFEST.read_text())
    if args.missing:
        arts = [k.replace("heroine_", "") for k, v in sorted(data.items())
                if v.get("eyes") and v.get("mouth") and not v.get("patches")]
    elif args.art:
        arts = [a.strip() for a in args.art.split(",") if a.strip()]
    else:
        ap.error("pass --art or --missing")

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    for art in arts:
        cut(art, data[f"heroine_{art}"], outdir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

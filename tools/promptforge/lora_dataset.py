#!/usr/bin/env python3
"""Build the character-LoRA dataset out of the frames that were actually approved.

This is the durable fix for "the style drifts between generations". Prompt blocks keep
a *single* frame on-model; they cannot keep twenty frames on-model, because every call
is an independent draw. A LoRA trained on the approved frames does keep her on-model,
and it is what the local pipeline is expecting in `--lora`.

Layout follows kohya_ss conventions:

    art-studio/lora/miya/10_miya/  miya t8 s3.png
    art-studio/lora/miya/10_miya/  miya t8 s3.txt     <- caption

Repeats live in the folder name (`10_miya`). Caption style: a trigger word, then the
mutable content only (pose, outfit state, framing). Do NOT caption what must never
change — hair colour, eye colour, face — or the LoRA learns it as removable.

    python3 tools/promptforge/lora_dataset.py            # plan only
    python3 tools/promptforge/lora_dataset.py --write
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRIGGER = "miya"
REPEATS = 10
OUT = ROOT / "art-studio" / "lora" / "miya" / f"{REPEATS}_{TRIGGER}"

# What each approved frame teaches, in caption form. Mutable content only.
CAPTIONS = {
    "t8_s0": "seated kneeling on an office chair, hips to camera, black ribbed kigurumi zipped closed, black stockings, green chroma background",
    "t8_s1": "seated deep in an office chair, knees apart, feet on the front edge, kigurumi open over both shoulders, black lace set, black stockings, green chroma background",
    "t8_s2": "seated sideways on an office chair, legs folded to one side, feet stacked, jumpsuit draped across the torso over one shoulder, green chroma background",
    "t8_s3": "seated sideways on an office chair, knees to one side, legs forward, jumpsuit gathered around the hips, black lace set, thigh-high stockings, green chroma background",
}


def collect() -> list[tuple[Path, str]]:
    fin = ROOT / "deliverables" / "day8" / "final"
    canon = ROOT / "deliverables" / "day7" / "canon2"
    items: list[tuple[Path, str]] = []
    for stem, caption in CAPTIONS.items():
        src = fin / f"{stem}.png"
        if src.exists():
            items.append((src, caption))
    for src in sorted(canon.glob("*.png")):
        items.append((src, "seated in an office chair, canon reference plate, green chroma background"))
    return items


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    items = collect()
    if not items:
        print("no frames found")
        return 1
    print(f"{len(items)} frames -> {args.out}")
    for src, caption in items:
        name = f"{TRIGGER} {src.stem}"
        print(f"  {src.name:16s} -> {name}.png   | {caption[:60]}...")
    if not args.write:
        print("\nplan only; add --write to copy. Training needs 20-30 frames with variety —"
              " this dataset is the day-7/8 set and will grow with every approved frame.")
        return 0
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for src, caption in items:
        name = f"{TRIGGER} {src.stem}"
        shutil.copyfile(src, out / f"{name}.png")
        (out / f"{name}.txt").write_text(f"{TRIGGER}, {caption}\n", encoding="utf-8")
    print(f"written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

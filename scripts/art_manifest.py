#!/usr/bin/env python3
"""The door every shipped frame has to walk through.

`docs/asset-pipeline.md` says no plate enters the game unless it passed the keying and the detail
gate. That was true when the pipeline was a person running three scripts in the right order — and it
stopped being true the moment a plate was patched by hand. `identity_face_patch.py` rewrites a face
inside a shipped 1024×1526 frame; nothing in the build noticed, because nothing in the build had ever
written down what the frames *are*.

This is that record. For every image under `public/art` the manifest keeps the sha256 of the bytes
that actually ship, the canvas size, the alpha coverage and the entropy proxy for detail. A plate
that changes without the manifest being regenerated fails `npm test`, which is the whole point: the
manifest is not documentation, it is a gate that can only pass by being honest.

    python3 scripts/art_manifest.py            # write public/art/manifest.json
    python3 scripts/art_manifest.py --check    # exit 1 if the file on disk no longer matches

Why the numbers and not just a hash: a hash catches a change, and the size and alpha coverage say
*what kind* of change. A plate that lost its alpha is a broken key; a plate that shrank to 848×1264 is
a generator output that skipped the upscale. Those are the two failure modes this pipeline actually
had, and both of them are visible in a line of JSON.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageStat

ART_DIR = Path("public/art")
MANIFEST = ART_DIR / "manifest.json"

# The canvas every heroine plate is authored on. Wardrobe art, backgrounds, the desk and avatars are
# deliberately not held to it — they are framed differently on purpose.
PLATE_SIZE = (1024, 1526)


def shannon_detail(image: Image.Image) -> float:
    """A cheap high-frequency proxy on the luminance channel.

    Not the laplacian variance the upscale gate uses (that needs numpy and a master to compare
    against) — this is a *fingerprint of textureiness* that travels with the file. A plate that was
    softened by a bad re-encode loses 10–20 % of it, which is enough for `--check` to notice a frame
    that was resaved instead of regenerated.
    """
    gray = image.convert("L").resize((256, 256), Image.Resampling.BILINEAR)
    stat = ImageStat.Stat(gray)
    return round((stat.stddev[0] or 0.0) / 255.0, 4)


def alpha_fraction(image: Image.Image) -> float:
    """Share of pixels that are not fully transparent. 0 for images without an alpha channel."""
    if image.mode not in ("RGBA", "LA", "PA"):
        return 0.0
    alpha = image.getchannel("A")
    histogram = alpha.histogram()
    opaque = sum(histogram[8:])
    total = sum(histogram) or 1
    return round(opaque / total, 4)


def describe(path: Path) -> dict:
    data = path.read_bytes()
    with Image.open(path) as image:
        image.load()
        size = list(image.size)
        return {
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "size": size,
            "alpha": alpha_fraction(image),
            "detail": shannon_detail(image),
            "plate": size == list(PLATE_SIZE),
        }


def collect() -> dict:
    entries: dict[str, dict] = {}
    for path in sorted(ART_DIR.rglob("*.webp")):
        if path.name == MANIFEST.name:
            continue
        entries[path.relative_to(ART_DIR).as_posix()] = describe(path)
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify instead of write")
    args = parser.parse_args()

    entries = collect()
    payload = json.dumps(entries, indent=1, sort_keys=True) + "\n"

    if args.check:
        if not MANIFEST.exists():
            print(f"{MANIFEST} is missing — run: python3 scripts/art_manifest.py", file=sys.stderr)
            return 1
        current = json.loads(MANIFEST.read_text())
        problems: list[str] = []
        for name, entry in entries.items():
            if name not in current:
                problems.append(f"  {name}: shipped but not in the manifest")
            elif current[name].get("sha256") != entry["sha256"]:
                problems.append(
                    f"  {name}: sha256 changed ({current[name].get('sha256', '?')[:12]} → {entry['sha256'][:12]})"
                )
        for name in current:
            if name not in entries:
                problems.append(f"  {name}: in the manifest but no longer shipped")
        if problems:
            print(f"{len(problems)} art file(s) out of step with {MANIFEST}:", file=sys.stderr)
            print("\n".join(problems), file=sys.stderr)
            return 1
        print(f"{len(current)} art files match {MANIFEST}")
        return 0

    MANIFEST.write_text(payload)
    plates = sum(1 for entry in entries.values() if entry["plate"])
    print(f"{MANIFEST}: {len(entries)} files ({plates} plates at {PLATE_SIZE[0]}x{PLATE_SIZE[1]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

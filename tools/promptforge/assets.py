#!/usr/bin/env python3
"""assets — the frame is not the asset; the set is.

Everything else in this toolkit produces one good picture. A game needs a *set*: one character,
eight expressions, four states of dress, one CG per scene, and every member of that set has to be
interchangeable with the others — same canvas, same framing, same light direction, same palette,
same feet at the same height, or the compositor in the engine will show the seams.

That is a different failure mode from everything the rounds so far have chased. A single frame can
be beautiful and still be useless in a set, and the ways it goes useless are mechanical:

    wrong canvas       a sprite at 1024x1536 next to one at 848x1264 cannot be swapped
    drift in framing   head at 8% from the top in one file, 14% in the next: the face jumps
    cropped feet       the bottom row of the figure is the bottom row of the canvas
    no alpha           a chroma-green plate is not a sprite; the green is not a background
    palette drift      the same character rendered 3% more saturated per file reads as a different
                       girl by the eighth expression

The asset kinds and their specifications come from how visual novels and 2D hentai games are actually
built (Ren'Py / Unity sprite sets on itch and ArtStation: transparent PNG, consistent expression
framing, a base with modular clothing on separate layers, PSD for the painter and PNG for the
engine; CG galleries rendered per scene rather than per character).

    python3 tools/promptforge/assets.py --specs
    python3 tools/promptforge/assets.py --plan mira --expressions 8 --states 4
    python3 tools/promptforge/assets.py --manifest deliverables/day8/explore/lab
    python3 tools/promptforge/assets.py --manifest deliverables/day8/explore/lab --kind cg

`--plan` prints the shot list for one character as a set, with the identity lock that every member
has to repeat verbatim. `--manifest` measures an existing folder and reports what would break a set.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

SPECS: dict[str, dict] = {
    "cg": {
        "size": (848, 1264), "alpha": False, "feet_in_frame": True, "margin": 0.015,
        "what": "one scene illustration for the gallery: the chair, the canon body, a full page",
        "notes": "rendered as a page, keyed green for compositing over a room plate"},
    "sprite": {
        "size": (1080, 1920), "alpha": True, "feet_in_frame": True, "margin": 0.02,
        "head": 0.06, "foot": 0.92,
        "what": "a full-body character standing in the dialogue layer",
        "notes": "feet at 92% of the height, head at 6%, never touching either edge"},
    "bust": {
        "size": (1024, 1024), "alpha": True, "feet_in_frame": False, "margin": 0.03,
        "what": "a chest-up variant for close dialogue and the gallery thumbnail",
        "notes": "same head position as the sprite, cropped at mid-torso"},
    "expression": {
        "size": (1080, 1920), "alpha": True, "feet_in_frame": False, "margin": 0.02,
        "head": 0.06, "foot": 0.92,
        "what": "one face state over the sprite's own body",
        "notes": "identical framing to the base sprite; only the face and the blush move"},
    "state": {
        "size": (1080, 1920), "alpha": True, "feet_in_frame": True, "margin": 0.02,
        "head": 0.06, "foot": 0.92,
        "what": "one rung of the undress ladder for the same body",
        "notes": "same pose, same light; the cloth moves and nothing else does"},
    "cutout": {
        "size": (848, 1264), "alpha": False, "feet_in_frame": True, "margin": 0.015,
        "what": "a keyplate: the figure on flat chroma green, ready for the keyer",
        "notes": "no ground shadow, no gradient, nothing laid on the green"},
}

# The identity lock is the part of a set that must never change. It is written once and repeated in
# every prompt of the set, in the same words, because a paraphrase is a re-render.
IDENTITY = (
    "IDENTITY LOCK: the same face, the same hair, the same body masses and the same palette as the "
    "base frame of this set; the light comes from the same side at the same height in every image; "
    "the camera is at the same distance and the figure sits at the same height in the canvas.")


def plan(name: str, expressions: int = 8, states: int = 4, kind: str = "sprite") -> dict:
    """The shot list for one character, ordered the way it has to be rendered.

    The base first, because everything else is a variation on it; then the states of dress from
    most to least, because each rung has to be reachable from the one above it; expressions last,
    because they are the cheapest and the ones most likely to need a redo.
    """
    spec = SPECS[kind]
    states_order = ["worn", "shifted", "hem_lifted", "pulled_low", "one_arm_out",
                    "around_hips", "aside"]
    shots = [{"id": f"{name}_base", "kind": kind, "of": "base", "repeat": IDENTITY}]
    for i in range(states):
        rung = states_order[min(i, len(states_order) - 1)]
        shots.append({"id": f"{name}_state_{rung}", "kind": "state", "of": rung,
                      "repeat": IDENTITY})
    for i in range(expressions):
        shots.append({"id": f"{name}_expr_{i + 1:02d}", "kind": "expression", "of": f"expression {i + 1}",
                      "repeat": IDENTITY})
    return {"character": name, "canvas": f"{spec['size'][0]}x{spec['size'][1]}",
            "alpha": spec["alpha"], "feet_in_frame": spec["feet_in_frame"],
            "shots": shots,
            "rules": ["never change the light side between shots",
                      "never change the head height between expressions",
                      "the alpha edge must be clean: no green fringe, no grey halo",
                      "feet stay inside the canvas, 2-8% above the bottom edge"]}


# ---------------------------------------------------------------------------------------------
# manifest: what would break a set
# ---------------------------------------------------------------------------------------------

def _measure(path: Path) -> dict:
    from PIL import Image
    import numpy as np
    image = Image.open(path)
    rgb = np.asarray(image.convert("RGB")).astype(np.float32)
    h, w, _ = rgb.shape
    if "A" in image.getbands():
        mask = np.asarray(image.getchannel("A")) > 8
        alpha = True
    else:
        g = rgb
        green = ((g[:, :, 1] > 120) & (g[:, :, 1] > g[:, :, 0] * 1.6) & (g[:, :, 1] > g[:, :, 2] * 1.6))
        mask = ~green
        alpha = False
    rows = np.where(mask.any(axis=1))[0]
    cols = np.where(mask.any(axis=0))[0]
    body = rgb[mask] if mask.any() else rgb.reshape(-1, 3)
    sat = float(((body.max(axis=1) - body.min(axis=1)) / np.maximum(body.max(axis=1), 1)).mean())
    contrast = float(body.mean(axis=1).std() / 255)
    if not len(rows):
        return {"file": path.name, "size": f"{w}x{h}", "alpha": alpha, "empty": True}
    return {
        "file": path.name, "size": f"{w}x{h}", "alpha": alpha,
        "top": round(float(rows[0]) / h, 3), "bottom": round(float(rows[-1]) / h, 3),
        "left": round(float(cols[0]) / w, 3), "right": round(float(cols[-1]) / w, 3),
        "sat": round(sat, 3), "contrast": round(contrast, 3),
    }


def manifest(folder: Path, kind: str | None = None, pattern: str | None = None,
             lock: bool = False, skip: list[str] | None = None) -> dict:
    files = sorted(p for p in folder.glob("*.png") if not p.name.endswith("_sheet.png"))
    if pattern:
        files = [p for p in files if re.search(pattern, p.name)]
    # s18: the round that produces a *set* also produces frames that are deliberately outside it
    # (a control pose, a diagnostic). The lock is a promise about the cells of one shot, so a
    # member that was never meant to be a cell has to be excludable — otherwise the check fires on
    # the one frame that was correct by design and the reviewer learns to ignore it.
    if skip:
        files = [p for p in files if not any(re.search(s, p.name) for s in skip)]
    rows = [_measure(p) for p in files]
    issues: list[str] = []
    if not rows:
        return {"folder": str(folder), "rows": [], "issues": ["no PNGs matched"]}
    sizes = {r["size"] for r in rows}
    if len(sizes) > 1:
        issues.append(f"canvas drift: {sorted(sizes)}")
    spec = SPECS.get(kind) if kind else None
    if spec:
        want = spec["size"]
        for r in rows:
            w, h = (int(x) for x in r["size"].split("x"))
            if (w, h) != want:
                issues.append(f"{r['file']}: {r['size']} is not the {kind} canvas {want[0]}x{want[1]}")
            if spec["alpha"] and not r["alpha"]:
                issues.append(f"{r['file']}: {kind} needs alpha, this is a keyed plate")
    # edge and crop checks only apply to the assets that have to float on their own canvas. A CG
    # is a page: the chair's base is *supposed* to reach the bottom edge, and flagging that would
    # train the reviewer to ignore the check that matters for sprites.
    floating = spec is not None and spec["alpha"]
    for r in rows:
        if r.get("empty"):
            issues.append(f"{r['file']}: no subject found")
            continue
        if floating:
            if r["bottom"] > 0.995:
                issues.append(f"{r['file']}: subject touches the bottom edge — feet cropped")
            if min(r["top"], r["left"], 1 - r["right"]) < 0.005:
                issues.append(f"{r['file']}: subject touches the frame edge")
        if not r["alpha"] and kind in ("sprite", "bust", "expression", "state"):
            issues.append(f"{r['file']}: no alpha channel — this is a keyed plate, not a sprite")
    # the identity lock, measured: the same shot means the same head height, the same feet height
    # and the same palette. A set can be beautiful and unusable; this is the check that says so.
    if lock and len(rows) >= 2:
        for key, label, tol in (("top", "head height", 0.03), ("bottom", "feet height", 0.03)):
            values = [r[key] for r in rows if key in r]
            if values and max(values) - min(values) > tol:
                issues.append(f"{label} drifts {min(values):.3f}-{max(values):.3f} across the set "
                              f"(tolerance {tol})")
        sats_lock = [r["sat"] for r in rows if "sat" in r]
        if sats_lock and max(sats_lock) - min(sats_lock) > 0.03:
            issues.append(f"saturation spreads {min(sats_lock):.3f}-{max(sats_lock):.3f} — "
                          "the light or the palette moved between shots")
    # palette drift: the set's own mean, so a set that is uniformly different is not flagged
    sats = [r["sat"] for r in rows if "sat" in r]
    if len(sats) >= 3:
        mean = sum(sats) / len(sats)
        for r in rows:
            if "sat" in r and mean > 0 and abs(r["sat"] - mean) / mean > 0.18:
                issues.append(f"{r['file']}: saturation {r['sat']:.3f} is "
                              f"{abs(r['sat'] - mean) / mean:.0%} off the set mean {mean:.3f}")
    return {"folder": str(folder), "kind": kind, "rows": rows, "issues": issues}


def silhouette(path: Path | str, size: tuple[int, int] = (216, 384)) -> "np.ndarray":
    """Alpha mask at a fixed size, for comparing a cell's silhouette with the base frame's.

    s18 measured head and feet height and called the lock held; s19's `e4` then shipped with the
    arms somewhere else entirely and the lock still read clean, because "same head, same feet" says
    nothing about what the middle of the body is doing. The silhouette is the thing the eye sees:
    IoU of the two alpha masks is 1.0 for a cell that only moved the face, and drops by roughly the
    area the arms swept.
    """
    import numpy as np
    from PIL import Image
    im = Image.open(path).convert("RGBA").resize(size, Image.LANCZOS)
    a = np.asarray(im)[..., 3]
    return a > 24


def silhouette_agreement(paths: list[Path | str], size: tuple[int, int] = (216, 384)) -> dict:
    import numpy as np
    base = silhouette(paths[0], size)
    rows = []
    for p in paths:
        m = silhouette(p, size)
        inter = float((base & m).sum())
        union = float((base | m).sum())
        rows.append({"file": Path(p).name, "iou": round(inter / union, 3) if union else 0.0})
    return {"base": str(paths[0]), "rows": rows}


def main() -> int:
    ap = argparse.ArgumentParser(description="assets — the set, not the frame")
    ap.add_argument("--specs", action="store_true")
    ap.add_argument("--plan", metavar="CHARACTER")
    ap.add_argument("--kind", choices=sorted(SPECS))
    ap.add_argument("--expressions", type=int, default=8)
    ap.add_argument("--states", type=int, default=4)
    ap.add_argument("--manifest", metavar="FOLDER")
    ap.add_argument("--pattern", default=None, help="only files matching this regex")
    ap.add_argument("--except", dest="skip", action="append", default=[],
                    help="regex of filenames to leave out of the lock (a control pose, a diagnostic)")
    ap.add_argument("--silhouette", action="store_true",
                    help="IoU of each cutout's alpha against the first: did the body actually stay")
    ap.add_argument("--lock", action="store_true",
                    help="also check the identity lock: head height, feet height and palette across "
                         "the set")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.specs:
        for name, spec in SPECS.items():
            print(f"{name:10s} {spec['size'][0]}x{spec['size'][1]}  "
                  f"{'alpha' if spec['alpha'] else 'keyed':5s}  {spec['what']}")
            print(f"{'':10s} {spec['notes']}")
        return 0
    if args.plan:
        result = plan(args.plan, args.expressions, args.states, args.kind or "sprite")
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=1))
            return 0
        print(f"{result['character']}: {len(result['shots'])} shots on a {result['canvas']} "
              f"canvas ({'alpha' if result['alpha'] else 'keyed'})")
        for shot in result["shots"]:
            print(f"  {shot['id']:28s} {shot['kind']:11s} {shot['of']}")
        print("\n" + result["shots"][0]["repeat"])
        for rule in result["rules"]:
            print("  ·", rule)
        return 0
    if args.silhouette:
        files = sorted(p for p in Path(args.manifest).glob("*.png")
                       if not p.name.endswith("_sheet.png") and re.search(args.pattern or "", p.name))
        if len(files) < 2:
            print("silhouette: need at least two cutouts")
            return 1
        res = silhouette_agreement(files)
        print(f"silhouette against {Path(res['base']).name}:")
        for r in res["rows"]:
            verdict = "same body" if r["iou"] >= 0.98 else \
                      ("moved" if r["iou"] >= 0.93 else "DIFFERENT BODY")
            print(f"  {r['file']:24s} IoU {r['iou']:.3f}  {verdict}")
        return 0

    if args.manifest:
        result = manifest(Path(args.manifest), args.kind, args.pattern, lock=args.lock,
                          skip=args.skip)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=1))
            return 0
        print(f"{'file':24s} {'size':10s} {'alpha':5s} {'top':>5s} {'bottom':>6s} {'sat':>6s} {'con':>5s}")
        for row in result["rows"]:
            if row.get("empty"):
                print(f"{row['file']:24s} {row['size']:10s} {'-':5s}  (no subject)")
                continue
            print(f"{row['file']:24s} {row['size']:10s} {str(row['alpha']):5s} {row['top']:5.3f} "
                  f"{row['bottom']:6.3f} {row['sat']:6.3f} {row['contrast']:5.3f}")
        for issue in result["issues"]:
            print("  !", issue)
        if not result["issues"]:
            print("  set OK")
        return 0
    ap.error("give --specs, --plan or --manifest")
    return 2


if __name__ == "__main__":
    sys.exit(main())

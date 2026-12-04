#!/usr/bin/env python3
"""Intercept a failed generation before it costs another shot.

The expensive failure mode in this project is not "the wall said no" — it is a
frame that came back with something measurable wrong (too far, two women, the
crown cut by the top edge, the castors outside the frame) and then got thrown
away, because noticing it by eye costs a message and re-shooting costs a
generation. Most of those frames are *repairable*: the pixels are there, the
box is wrong.

So this tool runs the gate the moment a frame lands, names the defect by number,
and repairs the classes that can be repaired in post:

    far         subject height < 80% of the frame      -> crop to the subject,
                                                          refit to 95%, green padded
    two         the subject mask splits into columns    -> keep the dominant woman,
                                                          crop with margin, refit
    tight_top   the subject touches the top edge        -> pad green above, refit
                (crown grazes the border, nothing lost)
    tight_side  the subject touches a side edge         -> pad green, refit
    cut_bottom  the subject touches the bottom edge     -> NOT repairable: the feet
                or the castors are missing pixels. Diverted instead: `--salvage`
                writes a waist-up close crop so the frame is not wasted.
    no_green    the background is not the screen        -> NOT repairable, re-shoot.
    extra_object a second chair, a caption block or a
                prop fills a corner of the screen      -> NOT repairable, re-shoot: the
                                                          frame is a composition that a
                                                          crop cannot rescue
    dup_frame   the silhouette is a near-copy of a frame
                already shot (or already rejected)     -> NOT repairable, re-shoot a
                                                          *different* pose
    ok          nothing to do, the frame passes as-is

Nothing here touches the content of the prompt: the tool never rewrites wording to
sneak past a filter. It intercepts *composition* failures, which is where the
generations were actually being lost. What it cannot fix, it names — so the next
shot is a different shot, not a guess.

    python3 tools/promptforge/intercept.py --gate deliverables/day10/cand/*.png
    python3 tools/promptforge/intercept.py --repair IN.png --out OUT.png
    python3 tools/promptforge/intercept.py --batch deliverables/day10/cand
    python3 tools/promptforge/intercept.py --selftest

Gate numbers are calibrated on the day-10 plates: a passing master is 2:3, the
figure fills 92-97% of the height, and the four edges are screen green.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

# The master frame the plate pipeline consumes, before `key_plate.py`.
MASTER = (848, 1264)
TARGET_FILL = 0.95     # subject height as a share of the frame after a refit
MIN_FILL = 0.80        # below this the figure reads as "she is far away"
MARGIN = 0.03          # green breathing room left around the subject on a refit
GREEN_DOM = 35         # g - max(r, b) at or above this is screen, not paint
# A column run narrower than this share of the subject width is a stray arm, not a woman.
FIGURE_SHARE = 0.35
# The plate contract leaves green in every corner. A corner this full is not the woman and not
# the chair — it is a second chair, a caption block, or a prop. Calibrated on the day-10 set:
# every good frame measures 0.000 in all four corners; the frame with a second chair in the
# bottom-left measures 0.81.
CORNER = 0.08          # the corner square is this share of each side
CORNER_LOUD = 0.15     # reshoot: a corner is genuinely occupied
# Skin share is the only signal that says a woman is in the frame at all — an empty chair keys
# perfectly. The floor was 0.02 while the wardrobe left both legs bare; a full-coverage outfit
# (shirt, skirt, twenty-denier tights, shoes) drops it to 0.005-0.014, and 0.02 then called every
# office frame "prop only". An empty chair measures 0.000, so the floor sits just above zero.
MIN_SKIN = 0.0025
CORNER_HINT = 0.02     # note only: something grazes a corner, look at it before keying
# Frame signature: 24x24 silhouette of the subject box, squared off and normalised, so a re-roll
# of the same pose at another zoom of the same proportions still matches. Calibrated on the
# day-10 plates: distinct plates sit 0.087-0.21 apart, and a plate against the source frame it
# was cut from measured 0.003.
SIG_GRID = 24
DUP_LOUD = 0.035       # below this the shot is the same shot again
SIG_LEDGER = Path(__file__).resolve().parents[2] / "deliverables/day10/redraw/rejects.jsonl"


@dataclass
class Frame:
    path: str
    size: tuple[int, int]
    green_share: float
    white_border: float
    fill: float
    touches: dict[str, bool]
    figures: int
    verdict: str                 # ok | repairable | salvage | reshoot
    repair: str                  # the class, see the module docstring
    notes: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- measurement

def _arr(im: Image.Image) -> np.ndarray:
    return np.asarray(im.convert("RGB")).astype(int)


def green_mask(im: Image.Image) -> np.ndarray:
    """Boolean screen mask: green dominant AND not a dark paint green."""
    a = _arr(im)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (g - np.maximum(r, b) >= GREEN_DOM) & (g >= 80)


def subject_mask(im: Image.Image) -> np.ndarray:
    return ~green_mask(im)


def subject_from_alpha(im: Image.Image) -> np.ndarray | None:
    """A keyed plate has no screen left in it — its subject is whatever kept its alpha.

    Signatures and corner checks have to work on both ends of the pipeline (raw green frame in,
    keyed master out), and a plate run through the green mask comes back as "everything is the
    subject", which makes every plate look like every other plate.
    """
    if im.mode not in ("RGBA", "LA", "PA") and "transparency" not in im.info:
        return None
    alpha = np.asarray(im.convert("RGBA"))[..., 3]
    if alpha.min() > 8:          # fully opaque: nothing was keyed out
        return None
    return alpha > 128


def body_mask(im: Image.Image) -> np.ndarray:
    """The subject on either side of the key: alpha when the frame is keyed, else the screen."""
    alpha = subject_from_alpha(im)
    return alpha if alpha is not None else subject_mask(im)


def green_fill(im: Image.Image) -> tuple[int, int, int]:
    """The screen colour as it actually came back, sampled from the frame corners."""
    a = _arr(im)
    m = green_mask(im)
    edge = np.zeros_like(m)
    band = max(2, im.width // 12)
    edge[:band, :] = edge[-band:, :] = True
    edge[:, :band] = edge[:, -band:] = True
    sample = a[m & edge]
    if sample.size < 3:
        sample = a[m]
    if sample.size < 3:
        return (60, 190, 55)
    return tuple(int(v) for v in np.median(sample, axis=0))


def white_border_share(im: Image.Image) -> float:
    a = _arr(im)
    band = 4
    border = np.concatenate([
        a[:band].reshape(-1, 3), a[-band:].reshape(-1, 3),
        a[:, :band].reshape(-1, 3), a[:, -band:].reshape(-1, 3),
    ])
    return float((np.abs(border - 255).sum(axis=1) < 45).mean())


def column_runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """Vertical runs of occupied columns, wide enough to be a body."""
    cols = mask.mean(axis=0) > 0.02
    runs: list[tuple[int, int]] = []
    start = None
    for x, on in enumerate(cols):
        if on and start is None:
            start = x
        elif not on and start is not None:
            runs.append((start, x - 1))
            start = None
    if start is not None:
        runs.append((start, len(cols) - 1))
    if not runs:
        return []
    widest = max(r[1] - r[0] for r in runs)
    return [r for r in runs if (r[1] - r[0]) >= max(24, int(widest * FIGURE_SHARE))]


def subject_box(mask: np.ndarray) -> tuple[int, int, int, int] | None:
    ys, xs = np.where(mask)
    if ys.size < 64:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def corner_share(im: Image.Image, k: float = CORNER) -> dict[str, float]:
    """Subject share inside each of the four corner squares."""
    subj = body_mask(im)
    h, w = subj.shape
    ch, cw = max(1, int(h * k)), max(1, int(w * k))
    return {
        "top_left": float(subj[:ch, :cw].mean()),
        "top_right": float(subj[:ch, -cw:].mean()),
        "bottom_left": float(subj[-ch:, :cw].mean()),
        "bottom_right": float(subj[-ch:, -cw:].mean()),
    }


def frame_signature(im: Image.Image, n: int = SIG_GRID) -> list[int] | None:
    """Scale- and zoom-independent silhouette: subject box, squared off, resampled to n x n.

    The box is padded to a square before the resize, so the *shape* survives: a narrow upright
    figure and a wide one must not collapse into the same solid block once the crop is stretched
    to fill a square.
    """
    subj = body_mask(im)
    ys, xs = np.nonzero(subj)
    if ys.size < 64:
        return None
    crop = subj[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    side = max(crop.shape)
    square = np.zeros((side, side), dtype=bool)
    top = (side - crop.shape[0]) // 2
    left = (side - crop.shape[1]) // 2
    square[top:top + crop.shape[0], left:left + crop.shape[1]] = crop
    small = Image.fromarray((square * 255).astype("uint8")).resize((n, n), Image.BILINEAR)
    return [int(v) for v in (np.asarray(small) > 127).ravel()]


def signature_distance(a: list[int], b: list[int]) -> float:
    return float(np.mean(np.asarray(a, dtype=np.int8) != np.asarray(b, dtype=np.int8)))


def load_signatures(path: Path = SIG_LEDGER) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row.get("sig"), list) and row["sig"]:
            rows.append(row)
    return rows


def record_signature(path: Path, label: str, verdict: str, ledger: Path = SIG_LEDGER) -> dict:
    """Append one frame to the signature ledger. Idempotent on (label, signature)."""
    sig = frame_signature(Image.open(path))
    if sig is None:
        raise SystemExit(f"{path}: no subject in the frame, nothing to record")
    row = {"label": label, "source": Path(path).name, "verdict": verdict, "sig": sig}
    rows = load_signatures(ledger)
    for old in rows:
        if old.get("label") == label and old.get("sig") == sig:
            return old
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a") as fh:
        fh.write(json.dumps(row, separators=(",", ":")) + "\n")
    return row


def nearest_frame(sig: list[int], rows: list[dict]) -> tuple[dict | None, float]:
    """Closest recorded frame to this signature, and its distance."""
    best, dist = None, 1.0
    for row in rows:
        d = signature_distance(sig, row["sig"])
        if d < dist:
            best, dist = row, d
    return best, dist


# ---------------------------------------------------------------------- gate

def classify(im: Image.Image) -> tuple[str, str, list[str]]:
    a = _arr(im)
    h, w, _ = a.shape
    mask = subject_mask(im)
    notes: list[str] = []
    box = subject_box(mask)
    share = float(green_mask(im).mean())

    if box is None or share < 0.05:
        return "reshoot", "no_green", [f"green share {share:.2f}"]
    # An empty chair keys perfectly and passes every geometric check — but there is nobody in
    # it. Skin is the one signal that says a woman is in the frame at all.
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    skin = ((r > 140) & (r - g > 8) & (g - b > 2)).mean()
    if skin < MIN_SKIN:
        return "reshoot", "no_figure", [f"skin share {skin:.4f} — prop only"]

    l, t, r, b = box
    fill = (b - t + 1) / h
    touches = {
        "top": t <= 1, "bottom": b >= h - 2,
        "left": l <= 1, "right": r >= w - 2,
    }
    runs = column_runs(mask)
    figures = len(runs)

    if w / h > 0.80:
        # A landscape frame is never a full-figure plate: the sheet came back wide and the
        # figure is one column of it. Crop to the widest woman, then refit.
        notes.append(f"{w}x{h} is landscape ({w / h:.2f}), a plate is 0.67")
        return "repairable", "landscape", notes
    if figures > 1:
        widths = [x[1] - x[0] for x in runs]
        notes.append(f"{figures} column runs, widths {widths}")
        return "repairable", "two", notes
    # One woman, one chair, green in every corner. When a corner is full, the frame carries a
    # second object — and no crop saves a composition that was never asked for.
    corners = corner_share(im)
    worst_side, worst = max(corners.items(), key=lambda kv: kv[1])
    if worst >= CORNER_LOUD:
        notes.append(f"{worst_side} corner is {worst:.2f} filled — a second object is in frame")
        return "reshoot", "extra_object", notes
    if worst >= CORNER_HINT:
        notes.append(f"{worst_side} corner {worst:.2f} — check it is a castor, not a second chair")
    if fill < MIN_FILL:
        notes.append(f"figure fills {fill:.2f} of the height")
        return "repairable", "far", notes
    if touches["bottom"]:
        notes.append("subject touches the bottom edge (feet / castors missing)")
        return "salvage", "cut_bottom", notes
    if touches["top"]:
        notes.append("crown touches the top edge")
        return "repairable", "tight_top", notes
    if touches["left"] or touches["right"]:
        notes.append("subject touches a side edge")
        return "repairable", "tight_side", notes
    if fill > 0.99:
        return "repairable", "far", ["figure is clipped, not floating"]
    return "ok", "none", notes


def gate(path: Path, ledger: Path | None = SIG_LEDGER) -> Frame:
    im = Image.open(path)
    im.load()
    verdict, repair, notes = classify(im)
    # A shot is not only wrong or right — it can be the *same* shot again. The signature is
    # normalised to the subject box, so a re-roll of one pose at another zoom still matches, and
    # the ledger keeps every frame that was already spent, approved or rejected.
    sig = frame_signature(im)
    if sig is not None and ledger is not None:
        # The frame's own ledger row is not a duplicate of itself.
        rows = [r for r in load_signatures(ledger)
                if r.get("source") != Path(path).name]
        near, dist = nearest_frame(sig, rows)
        if near is not None:
            notes.append(f"silhouette {dist:.3f} from {near['label']} ({near['verdict']})")
            if dist < DUP_LOUD and verdict in ("ok", "repairable"):
                verdict, repair = "reshoot", "dup_frame"
                notes.append("this is the same shot again — change the pose, not the seed")
    mask = subject_mask(im)
    box = subject_box(mask)
    h = im.height
    fill = round((box[3] - box[1] + 1) / h, 3) if box else 0.0
    l, t, r, b = box if box else (0, 0, -1, -1)
    return Frame(
        path=str(path),
        size=im.size,
        green_share=round(float(green_mask(im).mean()), 3),
        white_border=round(white_border_share(im), 3),
        fill=fill,
        touches={
            "top": t <= 1, "bottom": b >= h - 2,
            "left": l <= 1, "right": r >= im.width - 2,
        },
        figures=len(column_runs(mask)),
        verdict=verdict,
        repair=repair,
        notes=notes,
    )


# -------------------------------------------------------------------- repair

def _green_canvas(size: tuple[int, int], rgb: tuple[int, int, int]) -> Image.Image:
    return Image.new("RGB", size, rgb)


def _crop_subject(im: Image.Image, margin: float = MARGIN) -> Image.Image:
    mask = subject_mask(im)
    box = subject_box(mask)
    if box is None:
        return im
    l, t, r, b = box
    w, h = im.size
    mx = int((r - l) * margin)
    my = int((b - t) * margin)
    return im.crop((max(0, l - mx), max(0, t - my), min(w, r + mx + 1), min(h, b + my + 1)))


def refit(im: Image.Image, fill: float = TARGET_FILL, size: tuple[int, int] = MASTER) -> Image.Image:
    """Scale the subject to `fill` of the target height and centre it on screen green."""
    subject = _crop_subject(im)
    rgb = green_fill(im)
    W, H = size
    mask = subject_mask(subject)
    box = subject_box(mask)
    if box is None:
        return subject.resize(size, Image.LANCZOS)
    l, t, r, b = box
    sh, sw = b - t + 1, r - l + 1
    # Fit BOTH axes: scaling by height alone makes a wide subject touch the side edges, which
    # is its own defect (tight_side) and used to bounce straight back out of the gate.
    scale = min(H * fill / max(sh, 1), W * (1 - 2 * MARGIN) / max(sw, 1))
    new_w = max(1, int(subject.width * scale))
    new_h = max(1, int(subject.height * scale))
    scaled = subject.resize((new_w, new_h), Image.LANCZOS)
    canvas = _green_canvas(size, rgb)
    x = (W - new_w) // 2
    y = (H - new_h) // 2
    canvas.paste(scaled, (x, y))
    return canvas


def normalise(im: Image.Image, size: tuple[int, int] = MASTER) -> Image.Image:
    """A frame that already passes, but came back at 896x1200 or 768x1376. Crop to the target
    aspect around the subject, then resize — no bars, no lost fill."""
    W, H = size
    target = W / H
    w, h = im.size
    box = subject_box(subject_mask(im))
    cx = (box[0] + box[2]) // 2 if box else w // 2
    cy = (box[1] + box[3]) // 2 if box else h // 2
    if abs(w / h - target) < 0.01:
        return im.resize(size, Image.LANCZOS)
    if w / h > target:
        # wider than a plate: crop the sides, the figure is complete and centred
        new_w = int(h * target)
        l = max(0, min(w - new_w, cx - new_w // 2))
        return im.crop((l, 0, l + new_w, h)).resize(size, Image.LANCZOS)
    # taller than a plate: crop the bottom and the feet go with it. Scale down and pad instead —
    # a slightly smaller full figure beats a big one without legs.
    scaled = im.resize((int(w * H / h), H), Image.LANCZOS)
    canvas = _green_canvas(size, green_fill(im))
    canvas.paste(scaled, ((W - scaled.width) // 2, 0))
    return canvas


def dominant_window(im: Image.Image, margin: float = MARGIN) -> Image.Image:
    """Keep only the widest woman: crop to the dominant column run, full height."""
    mask = subject_mask(im)
    runs = column_runs(mask)
    if not runs:
        return im
    best = max(runs, key=lambda r: mask[:, r[0]:r[1] + 1].sum())
    pad = int((best[1] - best[0]) * margin)
    l = max(0, best[0] - pad)
    r = min(im.width, best[1] + pad + 1)
    cropped = im.crop((l, 0, r, im.height))
    # drop the other woman's leftovers: anything outside the run becomes screen
    keep = subject_mask(im)
    keep[:, :l] = False
    keep[:, r:] = False
    keep = strip_footnote(im, keep)
    rgb = green_fill(im)
    canvas = _green_canvas(im.size, rgb)
    arr = np.asarray(im.convert("RGB")).copy()
    arr[~keep] = rgb
    canvas.paste(Image.fromarray(arr.astype("uint8")), (0, 0))
    return canvas.crop((l, 0, r, im.height))


def strip_footnote(im: Image.Image, keep: np.ndarray, gap: float = 0.012) -> np.ndarray:
    """Contact sheets come with a caption line under the figures. Cropping to the woman keeps
    her column, and the caption sits inside that column — so the rescue would ship a plate with
    a sentence across the bottom. A caption is a thin, isolated band of ink under a real gap:
    find content blocks by row, and drop a trailing block that is short and separated."""
    rows = keep.sum(axis=1)
    on = rows > max(4, int(im.width * 0.004))
    h = im.height
    blocks: list[tuple[int, int]] = []
    start = None
    for y, v in enumerate(on):
        if v and start is None:
            start = y
        elif not v and start is not None:
            blocks.append((start, y - 1))
            start = None
    if start is not None:
        blocks.append((start, h - 1))
    if len(blocks) < 2:
        return keep
    last = blocks[-1]
    prev = blocks[-2]
    short = (last[1] - last[0] + 1) <= 0.10 * h
    separated = (last[0] - prev[1]) >= max(6, gap * h)
    if short and separated:
        keep = keep.copy()
        keep[last[0]:last[1] + 1, :] = False
    return keep


def trim_dark_band(im: Image.Image, band: float = 0.25) -> Image.Image:
    """Some sheets come back with a footer: a black strip carrying the caption. It is a
    contiguous run of near-black rows at the bottom, and it is not part of the picture."""
    a = np.asarray(im.convert("RGB")).astype(int)
    h = a.shape[0]
    dark = (a.mean(axis=2) < 60).mean(axis=1) > 0.85
    y = h - 1
    while y >= 0 and dark[y]:
        y -= 1
    cut = h - 1 - y
    if cut >= 3 and cut <= h * band:
        return im.crop((0, 0, im.width, h - cut))
    return im


def trim_footnote(im: Image.Image, max_band: float = 0.12) -> Image.Image:
    """Contact sheets carry a caption line under the figures, and it usually sits inside the
    column of the woman we keep, so a crop to her still ships a plate with a sentence across
    the bottom. Two attempts failed before this: repainting "dark" pixels took the vignetted
    green for ink, and repainting "non-green" pixels left the anti-aliased halo as smudges.

    What works is structural, not per-pixel: the caption is a band of sparse ink separated
    from the figure by clean screen. Find the last row that carries a body (>= 30% non-green),
    require clean rows right below it, and cut everything under that row — only when the cut
    is short enough to be a caption and not a leg.
    """
    a = np.asarray(im.convert("RGB")).astype(int)
    h, w, _ = a.shape
    nongreen = (a[:, :, 1] - np.maximum(a[:, :, 0], a[:, :, 2])) < 25
    share = nongreen.mean(axis=1)
    last_body = -1
    for y in range(h - 1, -1, -1):
        if share[y] >= 0.30:
            last_body = y
            break
    if last_body < 0 or last_body >= h - 4:
        return im
    below = share[last_body + 1:]
    if below.size / h > max_band:
        return im
    if below[:3].max() > 0.02:            # legs continue: not a caption
        return im
    if below.max() < 0.004:               # nothing there: nothing to cut
        return im
    return im.crop((0, 0, w, last_body + 1))


def pad_for(im: Image.Image, verdict: str, repair: str) -> Image.Image:
    """Give a clipped-but-complete subject breathing room on the side that is tight."""
    mask = subject_mask(im)
    box = subject_box(mask)
    if box is None:
        return im
    l, t, r, b = box
    rgb = green_fill(im)
    pad_x = int(im.width * 0.06)
    pad_y = int(im.height * 0.06)
    left = pad_x if l <= 1 else 0
    right = pad_x if r >= im.width - 2 else 0
    top = pad_y if t <= 1 else 0
    bottom = pad_y if b >= im.height - 2 else 0
    if not any((left, right, top, bottom)):
        return im
    canvas = _green_canvas((im.width + left + right, im.height + top + bottom), rgb)
    canvas.paste(im, (left, top))
    return canvas


def salvage(im: Image.Image, size: tuple[int, int] = MASTER) -> Image.Image:
    """A frame whose feet are cut cannot be a full-figure plate — but the upper body is
    intact, so it becomes a waist-up crop instead of a wasted generation."""
    mask = subject_mask(im)
    box = subject_box(mask)
    if box is None:
        return refit(im, 0.98, size)
    l, t, r, b = box
    head_to_waist = t + int((b - t) * 0.52)
    return refit(im.crop((l, t, r + 1, head_to_waist)), 0.98, size)


def repair(path: Path, out: Path, allow_salvage: bool = False) -> dict:
    im = Image.open(path).convert("RGB")
    before = gate(path, None)
    result = im
    applied = before.repair

    if before.repair == "no_green":
        return {"path": str(path), "before": before.__dict__, "after": None,
                "applied": "none", "reason": "no screen to rebuild the background from"}
    if before.repair == "cut_bottom":
        if not allow_salvage:
            return {"path": str(path), "before": before.__dict__, "after": None,
                    "applied": "none",
                    "reason": "feet / castors are missing pixels — pass --salvage for a waist-up crop"}
        result = salvage(im)
        applied = "salvage"
    elif before.repair in ("two", "landscape"):
        result = refit(trim_footnote(dominant_window(trim_dark_band(im))))
        applied = "dominant_figure" if before.repair == "two" else "crop_landscape"
    elif before.repair == "far":
        result = refit(im)
        applied = "refit"
    elif before.repair in ("tight_top", "tight_side"):
        result = refit(pad_for(im, before.verdict, before.repair))
        applied = "pad_then_refit"
    else:
        result = normalise(im) if im.size != MASTER else im
        applied = "none" if im.size == MASTER else "normalise"

    out.parent.mkdir(parents=True, exist_ok=True)
    result.save(out)
    after = gate(out)
    # Second pass: a repair can leave the subject against the edge it was pushed to (a tight
    # crop after a crop). One more pad+refit either clears it or proves it needs a re-shoot.
    if after.verdict != "ok" and after.repair in ("tight_side", "tight_top", "far"):
        again = refit(pad_for(Image.open(out).convert("RGB"),
                              after.verdict, after.repair))
        again.save(out)
        after = gate(out)
        applied += "+pass2"
    return {"path": str(path), "before": before.__dict__, "after": after.__dict__,
            "applied": applied, "out": str(out)}


# ----------------------------------------------------------------------- cli

def _fmt(fr: dict | Frame) -> str:
    d = fr if isinstance(fr, dict) else fr.__dict__
    return (f"{Path(d['path']).name:22s} {d['size'][0]}x{d['size'][1]} "
            f"fill={d['fill']:.2f} green={d['green_share']:.2f} "
            f"figs={d['figures']} {d['repair']:11s} {d['verdict']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gate", nargs="*", type=Path, help="report on frames, no changes")
    ap.add_argument("--repair", type=Path, help="one frame to intercept and repair")
    ap.add_argument("--out", type=Path, help="where the repaired master goes")
    ap.add_argument("--batch", type=Path, help="directory of frames: repair everything it can")
    ap.add_argument("--salvage", action="store_true", help="waist-up crops allowed")
    ap.add_argument("--record", nargs=2, metavar=("LABEL", "FILE"),
                    help="remember this frame's silhouette in the ledger")
    ap.add_argument("--near", type=Path, help="closest recorded frame to this one")
    ap.add_argument("--ledger", type=Path, default=SIG_LEDGER, help="signature ledger")
    ap.add_argument("--verdict", default="recorded",
                    help="what happened to the frame being recorded (rejected / approved / …)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    rows: list[dict] = []
    if args.record:
        label, file = args.record
        row = record_signature(Path(file), label, args.verdict, args.ledger)
        print(f"recorded {label} <- {row['source']}")
        return 0
    if args.near:
        sig = frame_signature(Image.open(args.near))
        if sig is None:
            print(f"{args.near}: no subject")
            return 1
        near, dist = nearest_frame(sig, load_signatures(args.ledger))
        if near is None:
            print("ledger is empty")
            return 0
        print(f"{args.near.name}: nearest {near['label']} ({near['verdict']}) at {dist:.3f}"
              f"{' — same shot' if dist < DUP_LOUD else ''}")
        return 0
    if args.gate:
        for p in args.gate:
            rows.append(gate(p, args.ledger).__dict__)
    if args.repair:
        out = args.out or args.repair.with_name(args.repair.stem + "_fixed.png")
        rows.append(repair(args.repair, out, args.salvage))
    if args.batch:
        dest = args.batch / "intercepted"
        for p in sorted(args.batch.glob("*.png")):
            r = repair(p, dest / p.name, args.salvage)
            if r["applied"] == "none":
                continue
            rows.append(r)
    if not rows:
        ap.print_help()
        return 2
    if args.json:
        print(json.dumps(rows, indent=1, ensure_ascii=False))
        return 0
    for r in rows:
        if "before" in r:
            print(_fmt(r["before"]), "->", (r["after"]["verdict"] if r["after"] else "—"),
                  f"[{r['applied']}]", r.get("reason", ""))
        else:
            print(_fmt(r), " ".join(r.get("notes") or []))
    return 0


def selftest() -> int:
    import tempfile

    green = (60, 190, 55)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)

        def canvas(size=(848, 1264), box=(300, 60, 560, 1180), extra=None):
            im = Image.new("RGB", size, green)
            from PIL import ImageDraw
            d = ImageDraw.Draw(im)
            d.rectangle(box, fill=(232, 214, 205))
            if extra:
                d.rectangle(extra, fill=(232, 214, 205))
            return im

        good = td / "good.png"
        canvas().save(good)
        assert gate(good, None).verdict == "ok", gate(good, None)

        far = td / "far.png"
        canvas(box=(360, 400, 500, 800)).save(far)
        assert gate(far, None).repair == "far"
        r = repair(far, td / "far_fixed.png")
        assert r["after"]["verdict"] == "ok", r["after"]
        assert r["after"]["fill"] > 0.9

        two = td / "two.png"
        canvas(extra=(640, 200, 800, 1120)).save(two)
        assert gate(two, None).repair == "two"
        r = repair(two, td / "two_fixed.png")
        assert r["after"]["figures"] == 1, r["after"]
        assert r["after"]["verdict"] in ("ok", "salvage"), r["after"]

        cut = td / "cut.png"
        canvas(box=(300, 40, 560, 1263)).save(cut)
        assert gate(cut, None).repair == "cut_bottom"
        r = repair(cut, td / "cut_salvaged.png", allow_salvage=True)
        assert r["applied"] == "salvage", r
        assert r["after"]["verdict"] == "ok", r["after"]

        crown = td / "crown.png"
        canvas(box=(300, 0, 560, 1180)).save(crown)
        assert gate(crown, None).repair == "tight_top"
        r = repair(crown, td / "crown_fixed.png")
        assert r["after"]["touches"]["top"] is False, r["after"]

        land = td / "land.png"
        canvas(size=(1408, 768), box=(380, 40, 700, 730),
               extra=(760, 40, 1080, 730)).save(land)
        assert gate(land, None).repair == "landscape", gate(land)
        r = repair(land, td / "land_fixed.png")
        assert r["after"]["size"] == MASTER, r["after"]

        sheet = td / "sheet.png"
        im_s = canvas(size=(1408, 768), box=(380, 40, 700, 700))
        from PIL import ImageDraw as _D
        _D.Draw(im_s).rectangle((400, 745, 690, 760), fill=(20, 20, 20))
        im_s.save(sheet)
        r = repair(sheet, td / "sheet_fixed.png")
        assert r["applied"] == "crop_landscape", r
        fixed = Image.open(td / "sheet_fixed.png")
        assert gate(td / "sheet_fixed.png", None).verdict in ("ok", "salvage"), gate(td / "sheet_fixed.png", None)
        assert r["after"]["verdict"] in ("ok", "salvage"), r["after"]

        nogreen = td / "nogreen.png"
        Image.new("RGB", (848, 1264), (240, 236, 230)).save(nogreen)
        assert gate(nogreen, None).verdict == "reshoot"

        # An empty chair keys perfectly. No skin anywhere in the frame is the tell.
        empty = td / "empty.png"
        from PIL import ImageDraw as _DD
        im_e = Image.new("RGB", (848, 1264), green)
        _DD.Draw(im_e).rectangle((300, 400, 560, 900), fill=(28, 28, 30))
        im_e.save(empty)
        fr = gate(empty, None)
        assert fr.repair == "no_figure", fr

        # A second chair in a corner: the gate must refuse it, because no crop turns two chairs
        # into one. This is the k04 failure, rebuilt as a test case.
        corner = td / "corner.png"
        canvas(extra=(0, 1150, 70, 1263)).save(corner)  # narrow: a prop, not a second woman
        fr = gate(corner, None)
        assert fr.verdict == "reshoot" and fr.repair == "extra_object", fr
        assert any("corner" in n for n in fr.notes), fr.notes

        # A re-roll of a frame already spent: same silhouette, different file. The ledger is what
        # turns "this looks familiar" into a number.
        led = td / "sig.jsonl"
        record_signature(good, "good", "ok", led)
        dup = td / "dup.png"
        canvas().save(dup)
        fr = gate(dup, led)
        assert fr.repair == "dup_frame", fr
        assert any("silhouette" in n for n in fr.notes), fr.notes
    print("selftest ok: gate names the defect, repair fixes far/two/tight, cut_bottom is "
          "diverted, no_green is refused, a corner object and a duplicate silhouette are caught")
    return 0


if __name__ == "__main__":
    sys.exit(main())

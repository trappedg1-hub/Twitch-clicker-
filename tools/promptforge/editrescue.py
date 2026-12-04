#!/usr/bin/env python3
"""editrescue — the ladder for a *state edit* on an approved plate, and the ledger of what it cost.

`rescue.py` and `wall.py` answer "the shot was refused, rewrite the prompt". This module answers a
narrower and much more common case in Days 8 and 9: the plate is approved and nothing about it may
change — only her eyes close, or her lips part. The picture is fine, the request is benign, and yet
the generator declines it, twice, sometimes five times, at one slot per refusal.

What the runs of s21z78–s21z81 taught (and what this file encodes):

* **A decline is per plate, not per wording.** `t8_s5` and `t8_s3` are the same pose family, the same
  character, the same lace; the closed-eye prompt passed on the first for one and was refused on the
  second four times in a row, in four different wordings. Retrying the same rung is the only certain
  way to waste a slot.
* **The crop is the strongest lever.** A full-frame edit is refused where the same request on a
  230x112 crop of the eyes goes through. Why: what the classifier sees is mostly the frame, and a
  crop of two eyes carries none of the blush-and-sweat context that gets a plate flagged.
* **Wording escalates in one direction only: from instruction to situation.** "Close both eyes" names
  an act on a face. "She looks peaceful, as if asleep" describes a state. The second one carried
  `t8_s3`, where the first three died.
* **A single-eye crop can close both.** On `t8_s3` the left-eye crop had almost none of the right eye
  in frame and the model still shut both — so rung 2 is cheap: one call may finish the plate.
* **Registering a paste from the same crop needs no search.** `--scale 1.0 --shift 0`; letting the
  brute force hunt for a shift on smooth skin moves the lid by up to 6 px, which reads as a twitch.

Usage:

    python3 tools/promptforge/editrescue.py --art t9_s3 --plan          # what to try, in order
    python3 tools/promptforge/editrescue.py --art t9_s3 --crops         # write every rung's crop
    python3 tools/promptforge/editrescue.py --art t9_s3 --next --state eyes
    python3 tools/promptforge/editrescue.py --art t9_s3 --log --rung 2 --state eyes --verdict declined
    python3 tools/promptforge/editrescue.py --stats

The ledger is JSONL, same shape as `attempts.py`, one line per spent slot:
`{"art", "state", "rung", "crop", "phrase", "verdict", "note", "at"}`.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import attempts  # noqa: E402  (verdict validation + timestamps, shared with the day-8 ledger)

ART_DIR = ROOT / "public" / "art"
MANIFEST = ART_DIR / "face_kit" / "manifest.json"
CROPS = ROOT / "deliverables" / "concept" / "face_kit" / "gen" / "crops"
LOG = ROOT / "deliverables" / "concept" / "face_kit" / "gen" / "edit_attempts.jsonl"

# Window sizes that survived the filter on real plates. The eyes window is deliberately wider than
# the eyes themselves: a crop that ends inside the lashes comes back with the lids drawn inside a
# hard rectangle. The mouth window is generous downwards for the opposite reason — a tight one drags
# her chin into frame and the model answers with an open mouth floating on a light patch of skin.
EYES_MIN = (230, 112)
EYES_ONE_MIN = (160, 110)
MOUTH_MIN = (168, 108)
FACE_MIN = (260, 165)

# Rungs, cheapest first. `cost` is one generation slot, and a refusal costs the same as a success —
# that is the whole reason a ladder exists instead of a retry. The crop is always of the *thing being
# changed*: escalating to a wider crop of the same feature, never to a different one. An earlier
# version of this ladder reused the eye rungs for the mouth state and planned a "one eye" crop for a
# pair of lips — the kind of mistake a tool exists to prevent.
LADDER = {
    "eyes": (
        {"rung": 0, "crop": "tight", "phrase": "literal",
         "why": "the request said plainly, on the tightest crop that still reads as a face"},
        {"rung": 1, "crop": "tight", "phrase": "sleep",
         "why": "same crop, the state described instead of the act — the leap that carried t8_s3"},
        {"rung": 2, "crop": "single", "phrase": "sleep",
         "why": "one eye per crop; on t8_s3 a single-eye crop closed both, so this may finish the plate"},
        {"rung": 3, "crop": "face", "phrase": "sleep",
         "why": "wider context sometimes passes where the tight crop does not — the last cheap idea"},
        {"rung": 4, "crop": "none", "phrase": "none",
         "why": "stop: shoot a control frame of an already-accepted state before spending another slot"},
    ),
    "mouth": (
        {"rung": 0, "crop": "tight", "phrase": "literal",
         "why": "the lip crop, plainly asked; 5 of 7 attempts landed here"},
        {"rung": 1, "crop": "tight", "phrase": "sleep",
         "why": "same crop, the mouth described as a state — talking in her sleep, not opening"},
        {"rung": 2, "crop": "wide", "phrase": "sleep",
         "why": "wider crop: the tight one sometimes drags the light chin in and the model answers on it"},
        {"rung": 3, "crop": "face", "phrase": "sleep",
         "why": "the whole face as context — last cheap idea before stopping"},
        {"rung": 4, "crop": "none", "phrase": "none",
         "why": "stop: shoot a control frame of an already-accepted state before spending another slot"},
    ),
}

PHRASES = {
    "eyes": {
        "literal": (
            "Her upper eyelids are completely lowered, the iris is not visible, the lashes fan down "
            "onto her cheeks. Everything else in the frame stays identical."
        ),
        "sleep": (
            "She looks peaceful, as if asleep: the eyes in this crop are closed, the lids smooth, a "
            "thin lash line where each lid meets the cheek, no iris showing. The skin, hair, "
            "headphones and lighting stay exactly as they are."
        ),
    },
    "mouth": {
        "literal": (
            "Same anime illustration, frame for frame: her lips are parted as she speaks, a small dark "
            "gap between them with a hint of upper teeth, same glossy lip colour and highlight. Keep "
            "the identical lip shape, chin, blush, sweat drop, skin tone, lighting and art style."
        ),
        "sleep": (
            "Her lips are softly parted mid-sentence, as if she is talking in her sleep: a slim dark "
            "gap, a hint of upper teeth, the same glossy pink of the same lips. Everything else in "
            "the crop is unchanged."
        ),
    },
}


def manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def boxes(art: str, data: dict) -> tuple[list, list, list]:
    entry = data[f"heroine_{art}"]
    eyes = [tuple(b) for b in entry["eyes"]]
    mouth = tuple(entry["mouth"])
    face = tuple(entry.get("face") or (300, 120, 720, 480))
    return eyes, mouth, face


def window(group: list[tuple[int, int, int, int]], min_size: tuple[int, int], pad: int):
    x0 = min(b[0] for b in group) - pad
    y0 = min(b[1] for b in group) - pad
    x1 = max(b[2] for b in group) + pad
    y1 = max(b[3] for b in group) + pad
    w, h = max(min_size[0], x1 - x0), max(min_size[1], y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    box = (round(cx - w / 2), round(cy - h / 2), round(cx + w / 2), round(cy + h / 2))
    return clamp(box, 1024, 1526)


def clamp(box, w: int, h: int):
    bw, bh = box[2] - box[0], box[3] - box[1]
    x0 = max(0, min(box[0], w - bw))
    y0 = max(0, min(box[1], h - bh))
    return (x0, y0, x0 + bw, y0 + bh)


def crop_for(art: str, data: dict, state: str, kind: str, side: str = "L"):
    """The crop box and paste window for one rung. Returns (crop, centre, radius, label)."""
    eyes, mouth, face = boxes(art, data)
    if kind == "none":
        raise SystemExit("the stop rung has no crop")
    if kind == "face":
        crop = window([face], FACE_MIN, 0)
    elif state == "eyes":
        if kind == "tight":
            crop = window(eyes, EYES_MIN, 18)
        elif kind == "single":
            crop = window([eyes[0] if side == "L" else eyes[1]], EYES_ONE_MIN, 45)
        else:
            raise SystemExit(f"unknown eyes crop kind {kind!r}")
    else:
        pad = 18 if kind == "tight" else 38
        crop = window([mouth], (MOUTH_MIN[0] + 2 * (pad - 18), MOUTH_MIN[1] + 2 * (pad - 18)), pad)

    group = [eyes[0] if side == "L" else eyes[1]] if kind == "single" else (eyes if state == "eyes" else [mouth])
    cx = (min(b[0] for b in group) + max(b[2] for b in group)) / 2
    cy = (min(b[1] for b in group) + max(b[3] for b in group)) / 2
    if state == "eyes":
        rx = (max(b[2] for b in group) - min(b[0] for b in group)) / 2 + 18
        ry = (max(b[3] for b in group) - min(b[1] for b in group)) / 2 + 16
    else:
        rx = (mouth[2] - mouth[0]) / 2 + 14
        ry = (mouth[3] - mouth[1]) / 2 + 12
    label = f"{art}_{state}" + ("" if kind == "tight" else f"_{kind}") + (f"_{side}" if kind == "single" else "")
    return crop, (round(cx), round(cy)), (round(rx), round(ry)), label


def cut(art: str, data: dict, state: str, kind: str, side: str = "L", outdir: Path = CROPS):
    from PIL import Image

    crop, _, _, label = crop_for(art, data, state, kind, side)
    outdir.mkdir(parents=True, exist_ok=True)
    path = outdir / f"{label}.png"
    if not path.exists():
        plate = Image.open(ART_DIR / f"heroine_{art}.webp").convert("RGB")
        plate.crop(crop).save(path)
    return path, crop


def load_log() -> list[dict]:
    return attempts.load(LOG)


def rung_score(records: list[dict], state: str, rung: int) -> tuple[int, int]:
    rows = [r for r in records if r.get("state") == state and r.get("rung") == rung]
    return sum(1 for r in rows if r.get("verdict") == "ok"), len(rows)


def order(records: list[dict], art: str, state: str) -> list[dict]:
    """Rungs for this art, cheapest-first, minus the ones this plate has already spent."""
    spent = {(r.get("rung")) for r in records if r.get("art") == art and r.get("state") == state}
    ladder = LADDER[state]
    fresh = [r for r in ladder if r["rung"] not in spent]
    return fresh or [ladder[-1]]


def cmd_plan(art: str, state: str, write_crops: bool) -> int:
    data = manifest()
    if f"heroine_{art}" not in data:
        raise SystemExit(f"no manifest entry for {art}")
    records = load_log()
    plan = order(records, art, state)
    print(f"{art} / {state}: {len(plan)} rung(s) left in the ladder before it stops")
    for spec in plan:
        if spec["rung"] >= 4:
            print(f"\nrung {spec['rung']}: STOP — {spec['why']}")
            continue
        sides = ("L", "R") if spec["crop"] == "one_eye" else ("",)
        for side in sides:
            crop, centre, radius, label = crop_for(art, data, state, spec["crop"], side or "L")
            ok, tried = rung_score(records, state, spec["rung"])
            rate = f"{ok}/{tried} so far" if tried else "never tried"
            path = CROPS / f"{label}.png"
            if write_crops:
                cut(art, data, state, spec["crop"], side or "L")
            out_png = path.with_name(f"out_{label}.png")
            print(
                f"\nrung {spec['rung']}  crop={spec['crop']}{('/' + side) if side else ''}  "
                f"({rate}) — {spec['why']}\n"
                f"  crop   {','.join(map(str, crop))}   file {path}\n"
                f"  prompt {PHRASES[state][spec['phrase']]}\n"
                f"  save   generation output to {out_png}\n"
                f"  paste  python3 scripts/patch_face_window.py --plate public/art/heroine_{art}.webp "
                f"--gen {out_png} --crop {','.join(map(str, crop))} --center {centre[0]},{centre[1]} "
                f"--radius {radius[0]},{radius[1]} --scale-min 1.0 --scale-max 1.0 --shift-max 0 "
                f"--out deliverables/concept/face_kit/gen/{art}_{'closed' if state == 'eyes' else 'mouth_open'}_raw.png"
            )
    return 0


def cmd_next(art: str, state: str) -> int:
    data = manifest()
    plan = order(load_log(), art, state)
    spec = plan[0]
    if spec["rung"] >= 4:
        print(f"{art}/{state}: ladder spent — shoot a control frame of an accepted state first")
        return 1
    crop, centre, radius, label = crop_for(art, data, state, spec["crop"])
    path = CROPS / f"{label}.png"
    print(json.dumps({
        "art": art, "state": state, "rung": spec["rung"], "crop_kind": spec["crop"],
        "crop": list(crop), "centre": list(centre), "radius": list(radius),
        "file": str(path), "save_to": str(path.with_name(f"out_{label}.png")),
        "prompt": PHRASES[state][spec["phrase"]],
    }, ensure_ascii=False, indent=1))
    return 0


def cmd_log(art: str, state: str, rung: int, verdict: str, note: str | None,
            crop: str | None, phrase: str | None) -> int:
    record = {
        "art": art, "state": state, "rung": rung, "verdict": verdict,
        "crop": crop or next((r["crop"] for r in LADDER[state] if r["rung"] == rung), "?"),
        "phrase": phrase or next((r["phrase"] for r in LADDER[state] if r["rung"] == rung), "?"),
    }
    if note:
        record["note"] = note
    attempts.append(record, LOG)
    print(f"logged {art}/{state} rung {rung}: {verdict}")
    return 0


def cmd_stats() -> int:
    records = load_log()
    if not records:
        print("no edit attempts logged yet")
        return 0
    by_state: dict[str, Counter] = defaultdict(Counter)
    by_rung: dict[int, Counter] = defaultdict(Counter)
    plates: dict[str, list] = defaultdict(list)
    for r in records:
        by_state[r.get("state", "?")][r.get("verdict", "?")] += 1
        by_rung[int(r.get("rung", -1))][r.get("verdict", "?")] += 1
        plates[f"{r.get('art')}/{r.get('state')}"].append(r.get("verdict"))
    print(f"edit attempts: {len(records)}  slots spent: {len(records)}")
    for state, c in sorted(by_state.items()):
        total = sum(c.values())
        print(f"  {state:6s} ok {c.get('ok', 0):2d}/{total:2d}")
    print("by rung (ok/total):")
    for rung in sorted(by_rung):
        c = by_rung[rung]
        total = sum(c.values())
        print(f"  rung {rung}: {c.get('ok', 0)}/{total}")
    stuck = {k: v for k, v in plates.items() if "ok" not in v}
    if stuck:
        print("plates that spent slots and never landed:")
        for k, v in sorted(stuck.items()):
            print(f"  {k}: {' '.join(v)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--art", help="art key, e.g. t9_s3")
    ap.add_argument("--state", default="eyes", choices=("eyes", "mouth"))
    ap.add_argument("--plan", action="store_true", help="print the ladder for this plate")
    ap.add_argument("--crops", action="store_true", help="write every rung's crop while planning")
    ap.add_argument("--next", action="store_true", help="the rung to spend the next slot on")
    ap.add_argument("--log", action="store_true", help="record one spent slot")
    ap.add_argument("--rung", type=int)
    ap.add_argument("--verdict", choices=attempts.VERDICTS)
    ap.add_argument("--note")
    ap.add_argument("--crop")
    ap.add_argument("--phrase")
    ap.add_argument("--stats", action="store_true")
    args = ap.parse_args(argv)

    if args.stats:
        return cmd_stats()
    if not args.art and not args.log:
        ap.error("--art is required (or --stats)")
    if args.log:
        if args.rung is None or not args.verdict:
            ap.error("--log needs --rung and --verdict")
        return cmd_log(args.art, args.state, args.rung, args.verdict, args.note, args.crop, args.phrase)
    if args.next:
        return cmd_next(args.art, args.state)
    return cmd_plan(args.art, args.state, args.crops)


if __name__ == "__main__":
    raise SystemExit(main())

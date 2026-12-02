#!/usr/bin/env python3
"""qcheck — the one-second verdict on a render, before it costs another shot.

Why this exists
---------------
`s3bar.py` scores *text* (heat, clauses, budget) and a few frame rows (chroma key, chair base, detail).
It cannot tell us the two things we actually lose shots on:

* **fanservice** — how much of the picture is skin, i.e. did the wardrobe state survive the render;
* **subject scale** — is she a subject or a prop next to a chair (the "she reads small" complaint, §77).

Both are measurable from pixels in well under a second, and both are stable enough across our own frames to
use as a tripwire. So this tool computes four numbers and compares them with the approved canon:

    skin      share of the subject's pixels inside a broad skin range — a proxy for how open the frame is
    subject   share of the frame she occupies — the "not a prop" row
    detail    edge energy over the subject — softness, which is how a refused-and-reworded render degrades
    key       how clean the chroma-key border is — if this drops, the frame is not cuttable

Calibrated on `s3` (accepted), `s4_r32` (approved) and the s5 aftermath frames; the baselines live in
`deliverables/day9/set/qc_baseline.json` and are written by `--calibrate`.

This is not a taste detector. It is a tripwire: if a render arrives with skin at half the canon, the
wardrobe state was ignored and there is no point spending a second shot on the same prompt text.

    python3 tools/promptforge/qcheck.py --calibrate s3=… s4=…
    python3 tools/promptforge/qcheck.py --file deliverables/day9/lab/s5_r11_hero_aftermath.png
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "deliverables" / "day9" / "set" / "qc_baseline.json"
KEY = (0x3C, 0xB8, 0x21)  # the chroma-key green the briefs ask for
KEY_TOL = 60


def _is_key(px: tuple[int, int, int]) -> bool:
    return all(abs(px[i] - KEY[i]) <= KEY_TOL for i in range(3))


def _is_skin(px: tuple[int, int, int]) -> bool:
    """A deliberately broad skin range: we are measuring exposure, not ethnicity."""
    r, g, b = px
    return r > 95 and g > 40 and b > 20 and r > g > b and (max(px) - min(px)) > 15 and abs(r - g) > 15


def measure(path: Path) -> dict:
    im = Image.open(path).convert("RGB")
    w, h = im.size
    small = im.resize((w // 2, h // 2))
    w, h = small.size
    px = small.load()

    subject_px = 0
    skin_px = 0
    xs, ys = [], []
    border_key = 0
    border_total = 0
    for y in range(h):
        for x in range(w):
            c = px[x, y]
            on_border = x < 4 or y < 4 or x >= w - 4 or y >= h - 4
            if on_border:
                border_total += 1
                border_key += 1 if _is_key(c) else 0
                continue
            if _is_key(c):
                continue
            subject_px += 1
            xs.append(x)
            ys.append(y)
            skin_px += 1 if _is_skin(c) else 0

    if subject_px == 0:
        return {"file": path.name, "error": "no subject pixels — the frame is all key"}

    box = (min(xs), min(ys), max(xs), max(ys))
    crop = small.crop(box)
    detail = ImageStat.Stat(crop.convert("L").filter(ImageFilter.FIND_EDGES)).var[0]

    return {
        "file": path.name,
        "size": im.size,
        "skin": round(skin_px / subject_px, 3),
        "subject": round(subject_px / (w * h), 3),
        "detail": round(detail, 1),
        "key": round(border_key / border_total, 3) if border_total else 0.0,
        "box": box,
    }


def load_baseline() -> dict:
    if not BASELINE.exists():
        return {}
    return json.loads(BASELINE.read_text(encoding="utf-8"))


def compare(m: dict, baseline: dict) -> list[tuple[str, str, str, bool]]:
    """Rows are (name, value, gate, ok). A row fails when it drops more than 20% under the canon."""
    rows = []
    tol = 0.20
    for name in ("detail",):
        ref = baseline.get(name)
        if not ref:
            continue
        ok = m[name] >= ref * (1 - tol)
        rows.append((name, f"{m[name]:.1f} vs canon {ref:.1f}", f">= {ref * (1 - tol):.1f}", ok))
    # s21z22: skin and subject are REPORTED, not gated. Calibration proved they do not separate good
    # from bad in our own set — the frame that failed by eye (s4_r24, dressed and sitting) measured
    # skin 0.272 and subject 0.451, both *above* the approved s5_r11 (0.204 / 0.368). A heuristic that
    # rates a bad frame above a good one is not a gate. It stays in the report as a diagnostic only.
    rows.append(("key", f"{m['key']:.2f}", ">= 0.95", m["key"] >= 0.95))
    rows.append(("size", f"{m['size'][0]}x{m['size'][1]}", "848x1264",
                 m["size"] == (848, 1264)))
    for name in ("skin", "subject"):
        ref = baseline.get(name)
        if ref:
            rows.append((name + " *", f"{m[name]:.3f} vs canon {ref:.3f}", "info", True))
    return rows


def calibrate(pairs: list[str]) -> None:
    """Average the accepted frames into one canon row."""
    samples = []
    for pair in pairs:
        path = pair.split("=", 1)[1]
        m = measure(Path(path))
        samples.append(m)
        print(f"  {pair.split('=')[0]:8s} skin {m['skin']:.3f}  subject {m['subject']:.3f}  detail {m['detail']:.1f}")
    if not samples:
        return
    canon = {k: round(sum(s[k] for s in samples) / len(samples), 3) for k in ("skin", "subject", "detail")}
    canon["sources"] = [s["file"] for s in samples]
    BASELINE.parent.mkdir(parents=True, exist_ok=True)
    BASELINE.write_text(json.dumps(canon, indent=2) + "\n", encoding="utf-8")
    print(f"  canon written to {BASELINE}: {canon}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="qcheck — pixels, in one second")
    ap.add_argument("--file", type=Path, action="append", default=[])
    ap.add_argument("--calibrate", nargs="+", default=[], metavar="NAME=PATH")
    args = ap.parse_args(argv)

    if args.calibrate:
        calibrate(args.calibrate)
        return 0

    if not args.file:
        ap.print_help()
        return 2

    baseline = load_baseline()
    bad = 0
    for path in args.file:
        m = measure(path)
        if "error" in m:
            print(f"{path.name}: {m['error']}")
            bad += 1
            continue
        print(f"{path.name}  skin {m['skin']:.3f}  subject {m['subject']:.3f}  "
              f"detail {m['detail']:.1f}  key {m['key']:.2f}")
        for name, value, gate, ok in compare(m, baseline):
            tag = "OK  " if ok else "FAIL"
            if gate == "info":
                tag = "info"
            print(f"   {tag} {name:8s} {value:24s} {gate}")
            bad += 0 if ok else 1
        print()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

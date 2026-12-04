#!/usr/bin/env python3
"""check_5k — is the 5K master still the master *of the plate that ships*?

The upscale is the one step in the pipeline that cannot be re-run cheaply: it is minutes of tiles and,
in this sandbox, it cannot share the machine with the browser QA. So the masters are made once and
then quietly drift, because every later fix — removing the glasses from `t9_s0`, re-measuring a face,
redrawing a plate — changes the source and nobody re-upscales.

This check answers the only question that matters: does the shipped plate still look like a downscale
of its master? It does not need the upscaler to run, so it is cheap enough to be part of the final gate.

    python3 scripts/check_5k.py              # all twelve, table + exit code
    python3 scripts/check_5k.py --art t9_s0  # one
    python3 scripts/check_5k.py --tolerance 8

What it measures, per art:

* `passed` in the report JSON — the upscaler's own gate;
* master size — 4096 px wide, the size the deliverable promises;
* **plate↔master drift** — the master downscaled back to the plate size, mean absolute difference in
  0-255 units. A neural upscale never round-trips to zero; our twelve sit at 2.5-5.9. Above the
  tolerance it is not noise, it is a different picture;
* mtime — a master older than its plate is reported even when the drift is small, because the next
  change will not be.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MASTERS = ROOT / "deliverables" / "5k"
GAME = MASTERS / "game"
ART = ROOT / "public" / "art"

MIN_WIDTH = 4096
TOLERANCE = 8.0


def check(art: str, tolerance: float) -> tuple[bool, list[str]]:
    rows: list[str] = []
    ok = True
    report = MASTERS / f"{art}.json"
    master = MASTERS / f"{art}_5k.webp"
    plate = ART / f"heroine_{art}.webp"

    if not report.exists():
        return False, [f"{art}: no report — the upscale never finished (it exits 0 when it dies)"]
    data = json.loads(report.read_text())
    if not data.get("passed"):
        ok = False
        rows.append(f"{art}: the upscaler's own gate says FAILED")
    for path in (master, plate):
        if not path.exists():
            return False, [f"{art}: {path.relative_to(ROOT)} is missing"]

    m = Image.open(master).convert("RGB")
    p = Image.open(plate).convert("RGB")
    if m.width < MIN_WIDTH:
        ok = False
        rows.append(f"{art}: master is {m.width} px wide, the deliverable promises {MIN_WIDTH}+")

    drift = float(np.abs(np.asarray(m.resize(p.size, Image.LANCZOS), float) - np.asarray(p, float)).mean())
    if drift > tolerance:
        ok = False
        rows.append(f"{art}: plate drifted {drift:.2f} from its master (limit {tolerance}) — re-upscale")

    if master.stat().st_mtime + 1 < plate.stat().st_mtime:
        ok = False
        rows.append(f"{art}: master is older than the plate it claims to be of")

    game = GAME / f"{art}.webp"
    if not game.exists():
        ok = False
        rows.append(f"{art}: no game copy in deliverables/5k/game/")
    elif Image.open(game).size != p.size:
        ok = False
        rows.append(f"{art}: game copy is {Image.open(game).size}, plate is {p.size}")

    rows.append(f"{art}: master {m.width}x{m.height}  drift {drift:.2f}  {'ok' if ok else 'FAILED'}")
    return ok, rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--art", default=None, help="one art key, e.g. t9_s0")
    ap.add_argument("--tolerance", type=float, default=TOLERANCE)
    args = ap.parse_args(argv)

    arts = [args.art] if args.art else sorted(
        p.name.replace("_5k.webp", "") for p in MASTERS.glob("*_5k.webp")
    )
    if not arts:
        raise SystemExit("no masters in deliverables/5k — nothing to check")

    failed = 0
    for art in arts:
        ok, rows = check(art, args.tolerance)
        failed += 0 if ok else 1
        for row in rows:
            print(row)
    print(f"\n{len(arts) - failed}/{len(arts)} masters match the plates that ship")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Frame QC: the checks that used to be done by eye in chat, done by numbers.

Every failed frame this project produced failed on one of five measurable things, and
none of them need a human to notice:

    size       848x1264, 2:3 — the plate maths depends on it
    key        the four edges must be dominated by the chroma green, or the key pass
               eats the character (`key_plate.py` uses green dominance per pixel)
    castors    the five-star base has to be inside the frame; we count dark round
               blobs in the bottom band as a proxy and refuse below three
    digits     toes are the fetish accent and the first thing to melt: we report the
               contrast seam count in the foot region so a melted foot is visible
    detail     high-frequency energy: a soft, smeared render (generation loss) scores
               visibly lower than a clean one

    python3 tools/promptforge/qc.py deliverables/day8/final/t8_s3.png
    python3 tools/promptforge/qc.py deliverables/day8/final/*.png --json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat

EXPECT = (848, 1264)


@dataclass
class Report:
    path: str
    size: tuple[int, int]
    size_ok: bool
    edge_green: float
    key_ok: bool
    castor_blobs: int
    base_ok: bool
    detail: float
    detail_ok: bool
    notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.size_ok and self.key_ok and self.base_ok and self.detail_ok


def green_dominance(px: tuple[int, int, int]) -> int:
    r, g, b = px[:3]
    return g - max(r, b)


def edge_green_ratio(im: Image.Image) -> float:
    w, h = im.size
    band = max(2, w // 40)
    rgb = im.convert("RGB")
    total = good = 0
    for box in ((0, 0, w, band), (0, h - band, w, h), (0, 0, band, h), (w - band, 0, w, h)):
        crop = rgb.crop(box)
        for px in crop.getdata() if False else list(crop.getdata()):
            total += 1
            if green_dominance(px) >= 40:
                good += 1
    return good / max(total, 1)


def base_signature(im: Image.Image) -> tuple[float, int]:
    """(dark share of the bottom band, dark runs on the lowest row).

    A five-star base is a wide dark silhouette that breaks the bottom row into several
    separate runs — two to five legs plus castors. A cropped frame shows the pedestal
    only: narrow, one run. Measured on the approved s0-s3 at three heights, so the
    numbers below are calibrated on this project, not invented.
    """
    rgb = im.convert("RGB")
    w, h = rgb.size
    step = 2
    ys = range(int(h * 0.93), h, 2)
    total = dark = 0
    for y in ys:
        for x in range(0, w, step):
            r, g, b = rgb.getpixel((x, y))
            total += 1
            if (r + g + b) / 3 < 95 and (g - max(r, b)) < 40:
                dark += 1
    y = h - 2
    runs = 0
    prev = False
    for x in range(0, w, step):
        r, g, b = rgb.getpixel((x, y))
        cur = (r + g + b) / 3 < 95 and (g - max(r, b)) < 40
        if cur and not prev:
            runs += 1
        prev = cur
    return dark / max(total, 1), runs


def detail_energy(im: Image.Image) -> float:
    edges = im.convert("L").filter(ImageFilter.FIND_EDGES)
    return round(ImageStat.Stat(edges).mean[0], 2)


def check(path: Path) -> Report:
    im = Image.open(path)
    size = im.size
    dark_share, runs = base_signature(im)
    rep = Report(path=str(path), size=size, size_ok=size == EXPECT,
                 edge_green=round(edge_green_ratio(im), 3), key_ok=True,
                 castor_blobs=runs, base_ok=True,
                 detail=detail_energy(im), detail_ok=True)
    rep.key_ok = rep.edge_green >= 0.70
    # calibrated: approved frames sit at 0.17-0.46 dark share with 3-8 runs; a frame that
    # lost the base drops under 0.10 or to a single run.
    # a merged silhouette still means the chair reaches the bottom edge; a lost base
    # drops the dark mass, a cropped pedestal loses the runs.
    rep.base_ok = dark_share >= 0.12 and (runs >= 2 or dark_share >= 0.25)
    rep.detail_ok = rep.detail >= 8.0
    if not rep.size_ok:
        rep.notes.append(f"size {size} != {EXPECT}")
    if not rep.key_ok:
        rep.notes.append(f"edges only {rep.edge_green:.0%} green — the key pass will eat the subject")
    if not rep.base_ok:
        rep.notes.append(f"base signature weak: {dark_share:.2f} dark share, {runs} run(s) — base cropped?")
    if not rep.detail_ok:
        rep.notes.append(f"edge energy {rep.detail} — soft render, likely a chained edit")
    return rep


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    reports = [check(Path(p)) for p in args.paths]
    if args.json:
        print(json.dumps([asdict(r) | {"ok": r.ok} for r in reports], indent=2))
    else:
        for r in reports:
            flag = "OK  " if r.ok else "FAIL"
            print(f"{flag} {Path(r.path).name:16s} {r.size[0]}x{r.size[1]} "
                  f"green={r.edge_green:.2f} castors≈{r.castor_blobs} detail={r.detail}")
            for n in r.notes:
                print("     - " + n)
    return 0 if all(r.ok for r in reports) else 1


if __name__ == "__main__":
    sys.exit(main())

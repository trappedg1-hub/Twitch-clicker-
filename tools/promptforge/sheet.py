#!/usr/bin/env python3
"""sheet — put candidate frames on one labelled page so a choice can be made.

The generator returns one image per call, and the decision that matters ("this one,
not that one") is a comparison. Doing that comparison by opening files one by one
loses the thing being judged, because the frames end up at different scales, in
different windows, with no record of which prompt produced which.

`sheet.py` lays candidates out at identical width, in a fixed order, with the label,
the file and the acceptance check printed under each tile. The sheet is the artifact
that gets approved, and it is committed next to the frames it compares.

    python3 tools/promptforge/sheet.py --out deliverables/day8/explore/s4_sheet.png \\
        --label A=deliverables/day8/explore/s4_a.png \\
        --label B=deliverables/day8/explore/s4_b.png --title "s4 — two candidates"

    python3 tools/promptforge/sheet.py --from-glob 'deliverables/day8/final/t8_s*.png' --qc

`--qc` runs qc.py on every tile and prints PASS/FAIL under it — a frame that fails the
frame check is never worth a comparison slot, and this makes that visible on the sheet
rather than in a log nobody reads.
"""

from __future__ import annotations

import argparse
import glob
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import qc  # noqa: E402  (sibling module, resolved by the path insert above)


# A sheet is read for its labels, and PIL's bundled font has no em dash and no Cyrillic, so a
# title with a dash came out as a box. A real text font first, the bundled one only as a fallback.
_FONTS = ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
          "/usr/share/fonts/dejavu/DejaVuSans.ttf",
          "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf")


def _font(size: int):
    for path in _FONTS:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10
        return ImageFont.load_default()


def collect(labels: list[str], pattern: str | None) -> list[tuple[str, Path]]:
    out: list[tuple[str, Path]] = []
    for item in labels:
        if "=" in item:
            label, raw = item.split("=", 1)
        else:
            label, raw = Path(item).stem, item
        out.append((label.strip(), (ROOT / raw) if not Path(raw).is_absolute() else Path(raw)))
    if pattern:
        for i, raw in enumerate(sorted(glob.glob(pattern)), start=1):
            out.append((Path(raw).stem, (ROOT / raw) if not Path(raw).is_absolute() else Path(raw)))
    return out


def build(tiles: list[tuple[str, Path]], out: Path, cols: int = 2, tile_w: int = 460,
          title: str = "", run_qc: bool = False) -> dict:
    if not tiles:
        raise SystemExit("no tiles")
    pad, cap_h, title_h = 18, 64, 54 if title else 0
    rows = (len(tiles) + cols - 1) // cols
    tiles_h = int(tile_w * 1264 / 848)
    width = pad + cols * (tile_w + pad)
    height = title_h + pad + rows * (tiles_h + cap_h + pad)
    page = Image.new("RGB", (width, height), (24, 24, 28))
    draw = ImageDraw.Draw(page)

    f_title, f_label, f_meta = _font(28), _font(22), _font(17)
    if title:
        draw.text((pad, 14), title, fill=(238, 238, 242), font=f_title)

    report = []
    for i, (label, path) in enumerate(tiles):
        r, c = divmod(i, cols)
        x = pad + c * (tile_w + pad)
        y = title_h + pad + r * (tiles_h + cap_h + pad)
        if not path.exists():
            draw.rectangle([x, y, x + tile_w, y + tiles_h], outline=(200, 70, 70), width=3)
            draw.text((x + 16, y + 16), f"MISSING\n{path.name}", fill=(240, 120, 120), font=f_meta)
            report.append({"label": label, "file": str(path), "missing": True})
            continue
        im = Image.open(path).convert("RGB")
        im = im.resize((tile_w, int(tile_w * im.height / im.width)), Image.LANCZOS)
        page.paste(im, (x, y))
        draw.rectangle([x, y, x + im.width, y + im.height], outline=(70, 70, 80), width=1)

        dims = f"{Image.open(path).width}x{Image.open(path).height}"
        line2 = f"{path.name}  {dims}"
        verdict = ""
        if run_qc:
            try:
                res = qc.check(path)
                ok = bool(res.ok)
                verdict = "  QC PASS" if ok else "  QC FAIL"
                report.append({"label": label, "file": str(path), "qc_ok": ok,
                               "qc": {"edge_green": res.edge_green, "detail": res.detail,
                                      "castor_runs": res.castor_blobs, "notes": res.notes}})
            except Exception as exc:  # qc must never stop the sheet from being built
                verdict = f"  QC ERROR {type(exc).__name__}"
                report.append({"label": label, "file": str(path), "qc_error": str(exc)})
        else:
            report.append({"label": label, "file": str(path)})
        draw.text((x, y + im.height + 8), label, fill=(250, 250, 250), font=f_label)
        colour = (140, 220, 150) if "PASS" in verdict else ((240, 130, 130) if "FAIL" in verdict else (160, 160, 170))
        draw.text((x, y + im.height + 34), line2 + verdict, fill=colour, font=f_meta)

    out.parent.mkdir(parents=True, exist_ok=True)
    page.save(out)
    return {"sheet": str(out), "size": page.size, "tiles": report}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--label", action="append", default=[], help="LABEL=path (repeatable)")
    ap.add_argument("--from-glob", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--tile-width", type=int, default=460)
    ap.add_argument("--title", default="")
    ap.add_argument("--qc", action="store_true")
    args = ap.parse_args()

    tiles = collect(args.label, args.from_glob)
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    result = build(tiles, out, args.cols, args.tile_width, args.title, args.qc)
    print(f"sheet: {result['sheet']} {result['size'][0]}x{result['size'][1]}, {len(result['tiles'])} tiles")
    if args.qc:
        for t in result["tiles"]:
            state = "MISSING" if t.get("missing") else ("PASS" if t.get("qc_ok") else "FAIL")
            print(f"  {state:7s} {t['label']:12s} {Path(t['file']).name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

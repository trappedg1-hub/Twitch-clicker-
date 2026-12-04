#!/usr/bin/env python3
"""proportions — «она какая-то маленькая» превращается в три числа.

Проблема из §86б: кадры проходят бар s3, но фигура читается мельче канона и менее пышной. Глазами это
спор, числами — нет. Инструмент снимает силуэт (по хромакею), строит профиль ширины по строкам и считает
три величины, которые не зависят от позы так сильно, как «рост в головах»:

    head   ширина головы / высота силуэта   → чем больше, тем «мельче» и кукольнее фигура
    mass   макс. ширина силуэта / ширина головы → во сколько раз самая широкая масса шире головы
    fill   высота силуэта / высота кадра   → насколько фигура занимает кадр

Ориентир — канон `t7_s0` и утверждённый s4: они задают «норму пышности». Всё, что ниже нормы по `mass` и
выше по `head`, читается как «она маленькая», и это уже не мнение, а дельта.

    python3 tools/promptforge/proportions.py --reference deliverables/day7/canon2/t7_s0.png \
        deliverables/day9/lab/s5_r16_state.png deliverables/day9/lab/s5_r18_hipheight.png
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "promptforge"))

from framing import _is_key  # noqa: E402  the same chroma test the frame gate uses

HEAD_BAND = 0.09   # the top ninth of the silhouette is head and hair, not shoulders


def silhouette(path: Path) -> tuple[list[tuple[int, int]], int, int]:
    img = Image.open(path).convert("RGB")
    w, h = img.size
    px = img.load()
    rows: list[tuple[int, int]] = []
    for y in range(h):
        left = right = None
        for x in range(w):
            if not _is_key(*px[x, y][:3]):
                if left is None:
                    left = x
                right = x
        rows.append((left, right) if left is not None else (0, 0))
    return rows, w, h


def measure(path: Path) -> dict:
    rows, w, h = silhouette(path)
    filled = [(y, l, r) for y, (l, r) in enumerate(rows) if r > l]
    if not filled:
        return {"file": path.name, "error": "no subject found"}
    top, bottom = filled[0][0], filled[-1][0]
    height = bottom - top + 1
    widths = {y: (r - l + 1) for y, l, r in filled}
    head_rows = [widths[y] for y in range(top, top + max(3, int(height * HEAD_BAND))) if y in widths]
    head = sorted(head_rows)[len(head_rows) // 2] if head_rows else 0
    widest = max(widths.values())
    # honesty gate: on a lying or curled frame the top of the silhouette is the chair's backrest, not a
    # head — that is why the first run reported "head +159%" for three good frames. A head is never
    # 45% of the widest mass, so past that the upright metric is simply not applicable.
    if head and head / widest > 0.45:
        return {"file": path.name, "invalid": "top of silhouette is a prop (seated/lying frame); "
                                              "head/mass do not apply"}
    span = max((r for _y, _l, r in filled)) - min((l for _y, l, _r in filled))
    return {
        "file": path.name,
        "size": f"{w}x{h}",
        "height": height,
        "head_w": head,
        "max_w": widest,
        "head": round(head / height, 3),
        "mass": round(widest / head, 2) if head else 0.0,
        "fill": round(height / h, 3),
        "span_fill": round(span / w, 3),
    }


def show(results: list[dict], ref: dict | None) -> None:
    print(f"{'file':32s} head   mass  fill  | vs ref (head/mass)")
    for r in results:
        if "error" in r or "invalid" in r:
            print(f"{r['file']:32s} {r.get('error') or r.get('invalid')}")
            continue
        delta = ""
        if ref and r["file"] != ref["file"]:
            dh = (r["head"] - ref["head"]) / ref["head"] * 100
            dm = (r["mass"] - ref["mass"]) / ref["mass"] * 100
            delta = f" | head {dh:+.0f}%  mass {dm:+.0f}%"
            if dh > 6 or dm < -6:
                delta += "   <-- reads smaller than canon"
        print(f"{r['file']:32s} {r['head']:.3f} {r['mass']:5.2f} {r['fill']:.2f}{delta}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="proportions — head/mass/fill against the canon")
    ap.add_argument("--reference", type=Path, help="the canon frame that defines the norm")
    ap.add_argument("files", nargs="+", type=Path)
    args = ap.parse_args(argv)

    ref = measure(args.reference) if args.reference else None
    results = [measure(p) for p in args.files]
    if ref:
        results.insert(0, ref)
    show(results, ref)
    return 0


if __name__ == "__main__":
    sys.exit(main())

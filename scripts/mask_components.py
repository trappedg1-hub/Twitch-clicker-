#!/usr/bin/env python3
"""Dependency-free connected components on boolean masks (numpy + stdlib only).

Why: `siren_post_qc.py` promised a pure-numpy fallback when `cv2` / `scipy` are absent,
but had none, so 3 post-QC tests failed with ModuleNotFoundError in minimal sandboxes.
Row-run union-find labels an 848x1264 mask in tens of milliseconds with exact 4- or
8-connectivity (half-open run overlap: 4-conn `px1 > x0 and px0 < x1`; 8-conn
`px1 >= x0 and px0 <= x1`). Verified against brute-force BFS in `test_mask_components.py`.

Used by:
  - `siren_post_qc.py` (keyed RGBA skin islands / orphan limbs);
  - `cutout_raw_qa.py` (border-connected chroma key vs enclosed interior leaks,
    bottom-edge crop / hardware islands, caster / extra-shoe candidate blobs).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class Component:
    label: int
    area: int
    x: int
    y: int
    w: int
    h: int
    sum_x: int
    sum_y: int
    touches_border: bool = False

    @property
    def cx(self) -> float:
        return self.sum_x / max(1, self.area)

    @property
    def cy(self) -> float:
        return self.sum_y / max(1, self.area)

    def as_dict(self, width: int, height: int) -> dict[str, Any]:
        return {
            "area_px": int(self.area),
            "cx": round(self.cx / width, 4),
            "cy": round(self.cy / height, 4),
            "x0": round(self.x / width, 4),
            "y0": round(self.y / height, 4),
            "x1": round((self.x + self.w) / width, 4),
            "y1": round((self.y + self.h) / height, 4),
            "touches_border": bool(self.touches_border),
        }


def _row_runs(row: np.ndarray) -> list[tuple[int, int]]:
    """Half-open [start, end) True runs in a 1-D boolean row."""
    padded = np.empty(row.size + 2, dtype=np.int8)
    padded[0] = 0
    padded[-1] = 0
    padded[1:-1] = row
    diff = np.diff(padded)
    starts = np.flatnonzero(diff == 1)
    ends = np.flatnonzero(diff == -1)
    return list(zip(starts.tolist(), ends.tolist()))


def connected_components(mask: np.ndarray, *, connectivity: int = 8) -> list[Component]:
    """Label True pixels of a 2-D bool mask, sorted by descending pixel area."""
    if mask.ndim != 2:
        raise ValueError(f"expected 2-D mask, got shape {mask.shape}")
    if connectivity not in (4, 8):
        raise ValueError("connectivity must be 4 or 8")
    mask = np.asarray(mask, dtype=bool)
    h, w = mask.shape
    parent = [0]

    def find(a: int) -> int:
        root = a
        while parent[root] != root:
            root = parent[root]
        while parent[a] != root:
            parent[a], a = root, parent[a]
        return root

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            if ra < rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    all_runs: list[tuple[int, int, int, int]] = []
    prev: list[tuple[int, int, int]] = []
    eight = connectivity == 8
    for y in range(h):
        cur: list[tuple[int, int, int]] = []
        j = 0
        for x0, x1 in _row_runs(mask[y]):
            lab = 0
            if eight:
                while j < len(prev) and prev[j][1] < x0:
                    j += 1
            else:
                while j < len(prev) and prev[j][1] <= x0:
                    j += 1
            k = j
            while k < len(prev) and (prev[k][0] <= x1 if eight else prev[k][0] < x1):
                plab = prev[k][2]
                if lab == 0:
                    lab = plab
                else:
                    union(lab, plab)
                k += 1
            if lab == 0:
                lab = len(parent)
                parent.append(lab)
            cur.append((x0, x1, lab))
            all_runs.append((y, x0, x1, lab))
        prev = cur

    acc: dict[int, list[int]] = {}
    for y, x0, x1, lab in all_runs:
        root = find(lab)
        n = x1 - x0
        st = acc.get(root)
        if st is None:
            acc[root] = [n, x0, y, x1 - x0, 1, n * (x0 + x1 - 1) // 2, n * y]
        else:
            st[0] += n
            left = min(st[1], x0)
            right = max(st[1] + st[3], x1)
            st[1], st[3] = left, right - left
            st[4] = y - st[2] + 1
            st[5] += n * (x0 + x1 - 1) // 2
            st[6] += n * y

    out = [
        Component(
            root, int(area), int(x), int(y), int(bw), int(bh), int(sx), int(sy),
            x == 0 or y == 0 or (x + bw) == w or (y + bh) == h,
        )
        for root, (area, x, y, bw, bh, sx, sy) in acc.items()
    ]
    out.sort(key=lambda c: (-c.area, c.y, c.x))
    return out


def non_background_islands(
    candidate_bg: np.ndarray,
    *,
    min_area: int = 400,
    connectivity: int = 8,
) -> tuple[list[Component], list[Component]]:
    """Split `~candidate_bg` into (border_touching, enclosed) components >= min_area."""
    comps = connected_components(~np.asarray(candidate_bg, dtype=bool), connectivity=connectivity)
    big = [c for c in comps if c.area >= min_area]
    return [c for c in big if c.touches_border], [c for c in big if not c.touches_border]

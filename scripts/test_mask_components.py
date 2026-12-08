"""Unit tests for dependency-free run-based union-find connected components."""
from __future__ import annotations

import time
import unittest
from collections import deque

import numpy as np

from mask_components import connected_components, non_background_islands


def bfs_reference(mask: np.ndarray, connectivity: int) -> list[dict]:
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    steps = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if connectivity == 8:
        steps += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    out = []
    for y in range(h):
        for x in range(w):
            if not mask[y, x] or seen[y, x]:
                continue
            q = deque([(y, x)])
            seen[y, x] = True
            pts = []
            while q:
                cy, cx = q.popleft()
                pts.append((cy, cx))
                for dy, dx in steps:
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        q.append((ny, nx))
            ys = [p[0] for p in pts]
            xs = [p[1] for p in pts]
            out.append({
                "area": len(pts),
                "bbox": (min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1),
                "sum": (sum(xs), sum(ys)),
                "border": min(xs) == 0 or min(ys) == 0 or max(xs) == w - 1 or max(ys) == h - 1,
            })
    out.sort(key=lambda d: (-d["area"], d["bbox"][1], d["bbox"][0]))
    return out


class MaskComponentsTests(unittest.TestCase):
    def test_diagonal_4_vs_8_connectivity(self) -> None:
        m = np.zeros((4, 4), dtype=bool)
        m[0, 0] = True
        m[1, 1] = True
        self.assertEqual(len(connected_components(m, connectivity=4)), 2)
        c8 = connected_components(m, connectivity=8)
        self.assertEqual(len(c8), 1)
        self.assertEqual(c8[0].area, 2)
        self.assertTrue(c8[0].touches_border)

    def test_two_runs_merging_via_later_bridge(self) -> None:
        m = np.zeros((5, 7), dtype=bool)
        m[0, 1:3] = True
        m[0, 5:6] = True
        m[1, 1:6] = True  # bridge joins both top runs into one component
        comps = connected_components(m, connectivity=4)
        self.assertEqual(len(comps), 1)
        self.assertEqual(comps[0].area, 2 + 1 + 5)

    def test_matches_bfs_on_random_masks(self) -> None:
        rng = np.random.default_rng(20261204)
        for p in (0.18, 0.42, 0.65):
            for conn in (4, 8):
                for _ in range(6):
                    m = rng.random((22, 19)) < p
                    got = connected_components(m, connectivity=conn)
                    ref = bfs_reference(m, conn)
                    self.assertEqual(len(got), len(ref))
                    for g, r in zip(got, ref):
                        self.assertEqual(g.area, r["area"])
                        self.assertEqual((g.x, g.y, g.w, g.h), r["bbox"])
                        self.assertEqual((g.sum_x, g.sum_y), r["sum"])
                        self.assertEqual(g.touches_border, r["border"])

    def test_non_background_islands_splits_border_and_enclosed(self) -> None:
        bg = np.ones((30, 30), dtype=bool)
        bg[0:3, 10:14] = False    # border leak
        bg[12:16, 12:16] = False  # enclosed island (16 px)
        border, enclosed = non_background_islands(bg, min_area=4, connectivity=4)
        self.assertEqual([c.area for c in border], [12])
        self.assertEqual([c.area for c in enclosed], [16])

    def test_full_plate_speed_budget(self) -> None:
        rng = np.random.default_rng(7)
        m = np.zeros((1264, 848), dtype=bool)
        m[120:1150, 150:700] = True
        m ^= rng.random((1264, 848)) < 0.002
        t0 = time.perf_counter()
        comps = connected_components(m, connectivity=8)
        dt = time.perf_counter() - t0
        self.assertGreater(comps[0].area, 540_000)
        self.assertLess(dt, 1.5, f"too slow: {dt:.3f}s")


if __name__ == "__main__":
    unittest.main()

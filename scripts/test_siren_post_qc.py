from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import build_pose_mannequin as bpm
import siren_post_qc as qc

ROOT = Path(__file__).resolve().parents[1]
KEYED = ROOT / "deliverables/ecchi-siren-v46/keyed"
DRAFTS = ROOT / "deliverables/ecchi-siren-v46/drafts"


class PostQcTests(unittest.TestCase):
    def test_r237_extra_leg_is_blocked(self) -> None:
        p = DRAFTS / "siren_06_sheer_over_bust_fukan_run237_keyed.webp"
        if not p.exists():
            self.skipTest("r237 draft not in checkout")
        rep = qc.audit_plate_pixels(p, view="front")
        self.assertFalse(rep["passed"])
        self.assertIn("front_orphan_limb", [i["rule_id"] for i in rep["issues"]])

    def test_r245_braced_hand_on_cushion_is_not_blocked(self) -> None:
        p = DRAFTS / "siren_04_edge_arch_palm_back_run245_keyed.webp"
        if not p.exists():
            self.skipTest("r245 draft not in checkout")
        rep = qc.audit_plate_pixels(p, view="front")
        self.assertTrue(rep["passed"], rep["issues"])
        self.assertIn("low_outer_hand_check", [i["rule_id"] for i in rep["issues"]])

    def test_promoted_plates_have_zero_orphan_limb_false_positives(self) -> None:
        fronts = {"siren_01", "siren_03", "siren_04", "siren_06", "siren_10"}
        plates = sorted(KEYED.glob("siren_*.webp"))
        self.assertEqual(len(plates), 10)
        for p in plates:
            view = "front" if p.stem[:8] in fronts else "rear"
            rep = qc.audit_plate_pixels(p, view=view)
            self.assertTrue(rep["passed"], (p.name, rep["issues"]))

    def test_set_diversity_flags_five_front_overhead_clones(self) -> None:
        pre_v2 = KEYED / "siren_10_finale_open_knee_max_heat.webp"
        v1_clones = [
            DRAFTS / "siren_04_sheer_over_bust_rose_run234_keyed.webp",
            DRAFTS / "siren_03_sheer_over_bust_aori_run235_keyed.webp",
            DRAFTS / "siren_02_sheer_over_bust_swivel34_run238_keyed.webp",
            DRAFTS / "siren_06_fukan_overhead_pressed_run230_keyed.webp",
            pre_v2,
        ]
        if not all(p.exists() for p in v1_clones):
            self.skipTest("v1 clone drafts not in checkout")
        rep = qc.set_diversity(v1_clones, max_cluster=2)
        self.assertFalse(rep["passed"])
        self.assertEqual(rep["distinct_silhouettes"], 1)
        self.assertEqual(len(rep["oversized_clusters"][0]), 5)

    def test_promoted_set_has_ten_distinct_silhouettes(self) -> None:
        plates = sorted(KEYED.glob("siren_*.webp"))
        rep = qc.set_diversity(plates, max_cluster=2)
        self.assertTrue(rep["passed"], rep["oversized_clusters"])
        self.assertEqual(rep["distinct_silhouettes"], 10)

    def test_mannequin_render_is_848x1264_green_and_fills_frame(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = bpm.render_pose("glasses_push", Path(td))
            from PIL import Image
            import numpy as np

            arr = np.array(Image.open(p).convert("RGB"))
            self.assertEqual(arr.shape, (1264, 848, 3))
            fg = ~((arr[..., 0] < 12) & (arr[..., 1] > 243) & (arr[..., 2] < 12))
            ys = np.where(fg.any(axis=1))[0]
            height_frac = (ys.max() - ys.min()) / 1264.0
            self.assertGreater(height_frac, 0.72)


if __name__ == "__main__":
    unittest.main()

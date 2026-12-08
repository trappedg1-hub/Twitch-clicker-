"""Tests for raw-RGB cutout QA (synthetic pixel facts + real W14-W16 & mannequin calibration)."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

import cutout_raw_qa as rqa

ROOT = Path(__file__).resolve().parents[1]
HL = ROOT / "deliverables/ecchi-siren-v46/heat_lab"
D12 = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard"
S0 = D12 / "wild_leopard_day12_s0_run729.png"


def block_ids(rep: dict) -> set[str]:
    return {i["rule_id"] for i in rep["issues"] if i["severity"] == "block"}


def make_plate(td: Path, name: str, *, white_hole: bool = False, cut_bottom: bool = False,
               touch_right: bool = False, green_chair: bool = False) -> Path:
    a = np.zeros((400, 270, 3), dtype=np.uint8)
    a[..., 1] = 255
    # Simple upright figure: head + torso + two legs + two dark shoes, all inside margins.
    a[45:85, 115:155] = (30, 28, 36)      # hair/head
    a[85:190, 105:165] = (232, 182, 158)  # warm torso
    a[190:320, 112:130] = (196, 160, 110)  # left leg
    a[190:320, 140:158] = (196, 160, 110)  # right leg
    a[320:338, 104:132] = (32, 32, 36)     # left shoe
    a[320:338, 138:166] = (32, 32, 36)     # right shoe
    # Whole flat disc to the left on one column.
    a[200:330, 48:54] = (40, 40, 44)
    a[328:336, 28:76] = (40, 40, 44)
    if white_hole:
        a[90:300, 175:255] = (246, 244, 240)  # enclosed studio wall inside green frame
    if cut_bottom:
        a[330:400, 128:142] = (40, 40, 44)     # column runs off bottom
    if touch_right:
        a[210:225, 240:270] = (40, 40, 44)     # armrest bleeds to right edge
    if green_chair:
        a[150:330, 30:95] = (24, 72, 28)       # large green-spilled black chair mass
    p = td / name
    Image.fromarray(a).save(p)
    return p


class SyntheticRawQATests(unittest.TestCase):
    def test_clean_fullbody_plate_passes_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = make_plate(Path(td), "clean.png")
            rep = rqa.audit_raw(p)
            self.assertTrue(rep["passed"], rep["issues"])
            self.assertEqual(block_ids(rep), set())
            self.assertIn("semantic_eye_check", {i["rule_id"] for i in rep["issues"]})

    def test_enclosed_white_wall_blocked_even_with_perfect_green_border(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = make_plate(Path(td), "white_hole.png", white_hole=True)
            rep = rqa.audit_raw(p)
            self.assertFalse(rep["passed"])
            self.assertIn("interior_white_leak", block_ids(rep))
            self.assertGreater(rep["metrics"]["border_soft_green"], 0.99)

    def test_bottom_column_crop_and_right_armrest_bleed_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = make_plate(Path(td), "crop.png", cut_bottom=True, touch_right=True)
            rep = rqa.audit_raw(p)
            self.assertFalse(rep["passed"])
            self.assertTrue({"bottom_edge_crop", "side_edge_crop"}.issubset(block_ids(rep)))

    def test_green_spilled_black_chair_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = make_plate(Path(td), "spill.png", green_chair=True)
            rep = rqa.audit_raw(p)
            self.assertFalse(rep["passed"])
            self.assertIn("chroma_spill_on_black", block_ids(rep))

    def test_pose_break_clone_blocked_only_above_threshold_and_not_self(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            s0 = make_plate(Path(td), "s0.png")
            clone = make_plate(Path(td), "clone.png")
            other = make_plate(Path(td), "other.png")
            a = np.array(Image.open(other))
            a[45:85, 115:155] = (0, 255, 0)
            a[45:90, 60:110] = (30, 28, 36)  # shifted head/torso silhouette
            a[85:190, 60:110] = (232, 182, 158)
            Image.fromarray(a).save(other)
            self.assertTrue(rqa.audit_raw(s0, s0_path=s0, pose_break=True)["passed"])
            rep_clone = rqa.audit_raw(clone, s0_path=s0, pose_break=True)
            self.assertIn("mknees_attractor_clone", block_ids(rep_clone))
            rep_other = rqa.audit_raw(other, s0_path=s0, pose_break=True)
            self.assertNotIn("mknees_attractor_clone", block_ids(rep_other))

    def test_strip_is_written_with_three_panels(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = make_plate(Path(td), "clean.png")
            sp = Path(td) / "strip.jpg"
            rqa.audit_raw(p, strip_path=sp)
            self.assertTrue(sp.exists())
            with Image.open(sp) as im:
                self.assertGreater(im.width, 1400)
                self.assertGreater(im.height, 850)


@unittest.skipUnless(S0.exists(), "Day-12 calibration raws not present in clean checkout")
class CalibratedLeopardRawQATests(unittest.TestCase):
    def one(self, run: int) -> Path:
        hits = list(HL.glob(f"run{run}_*.png"))
        self.assertEqual(len(hits), 1, f"run {run}")
        return hits[0]

    def test_white_interior_leaks_are_blocked_including_green_framed_r690(self) -> None:
        for run in (690, 707, 741, 758):
            rep = rqa.audit_raw(self.one(run), s0_path=S0, pose_break=True)
            self.assertIn("interior_white_leak", block_ids(rep), (run, rep["metrics"]))

    def test_mknees_w15_clones_blocked_by_pose_break_iou(self) -> None:
        for run in (762, 766, 767):
            rep = rqa.audit_raw(self.one(run), s0_path=S0, pose_break=True)
            self.assertIn("mknees_attractor_clone", block_ids(rep), (run, rep["metrics"]["upper_iou_vs_s0"]))
            self.assertGreaterEqual(rep["metrics"]["upper_iou_vs_s0"], 0.885)

    def test_r779_blocked_on_crop_side_bleed_and_green_spill(self) -> None:
        rep = rqa.audit_raw(self.one(779), s0_path=S0, pose_break=True)
        self.assertTrue({"bottom_edge_crop", "side_edge_crop", "chroma_spill_on_black"}.issubset(block_ids(rep)), rep["issues"])
        self.assertGreater(rep["metrics"]["dark_green_spill_frac"], 0.25)
        cal = D12 / "qa" / "w14_w16_raw_qa_calibration.json"
        if cal.exists():
            import json

            saved = json.loads(cal.read_text(encoding="utf-8"))
            by_run = {r["run_id"]: r for r in saved["reports"]}
            self.assertIn("chroma_spill_on_black", {i["rule_id"] for i in by_run[779]["issues"] if i["severity"] == "block"})

    def test_r750_and_r768_pass_hard_pixel_gates_without_approving_semantics(self) -> None:
        for run in (750, 768):
            rep = rqa.audit_raw(self.one(run), s0_path=S0, pose_break=True)
            self.assertTrue(rep["passed"], (run, rep["issues"]))
            self.assertIn("semantic_eye_check", {i["rule_id"] for i in rep["issues"]})

    def test_live_w17_ab_r780_3ref_clone_blocked_r788_2ref_standing_passes(self) -> None:
        r780 = list(HL.glob("run780_*_compact.png"))
        r788 = list(HL.glob("run788_*_compact.png"))
        if not (r780 and r788):
            self.skipTest("W17 live probe raws not present in clean checkout")
        a = rqa.audit_raw(r780[0], s0_path=S0, pose_break=True)
        self.assertIn("mknees_attractor_clone", block_ids(a))
        self.assertTrue({"bottom_edge_crop", "side_edge_crop"}.issubset(block_ids(a)))
        self.assertGreater(a["metrics"]["upper_iou_vs_s0"], 0.99)
        b = rqa.audit_raw(r788[0], s0_path=S0, pose_break=True)
        self.assertTrue(b["passed"], b["issues"])
        self.assertLess(b["metrics"]["upper_iou_vs_s0"], 0.65)
        m = b["metrics"]
        self.assertEqual((m["bottom_touch_px"], m["top_touch_px"], m["left_touch_px"], m["right_touch_px"]), (0, 0, 0, 0))
        self.assertGreaterEqual(m["border_soft_green"], 0.99)

    def test_standing_mannequins_pass_with_zero_blocks_and_zero_warns(self) -> None:
        paths = sorted((D12 / "layouts").glob("mannequin_stand_*.png"))
        self.assertEqual(len(paths), 10)
        for p in paths:
            rep = rqa.audit_raw(p, s0_path=S0, pose_break=True)
            self.assertTrue(rep["passed"], (p.name, rep["issues"]))
            self.assertEqual(rep["warn_count"], 0, (p.name, rep["issues"]))
            self.assertEqual(rep["metrics"]["bottom_touch_px"], 0)
            self.assertGreaterEqual(rep["metrics"]["margins"]["bottom"], 0.10)
        wrep = rqa.wave_report([rqa.audit_raw(p) for p in paths])
        self.assertTrue(wrep["set_diversity_passed"], wrep["clone_clusters_ge_092"])


if __name__ == "__main__":
    unittest.main()

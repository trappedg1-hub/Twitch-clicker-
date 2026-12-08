"""Tests for role-separated Wild Leopard reference inputs & full-body standing mannequins."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

import build_leopard_refs as blr
import build_pose_mannequin as bpm
from cutout_raw_qa import soft_green_mask

ROOT = Path(__file__).resolve().parents[1]


class LeopardRefTests(unittest.TestCase):
    def test_identity_crop_is_native_520x600_without_knees_or_feet(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rep = blr.build_refs(out_dir=Path(td))
            id_ref = next(r for r in rep["references"] if r["role"] == "identity_only")
            self.assertFalse(id_ref["resampled"])
            self.assertEqual(id_ref["crop_box_xyxy"], [300, 40, 820, 640])
            pg = id_ref["pixel_guard"]
            self.assertEqual(pg["size"], [520, 600])
            self.assertTrue(pg["short_side_ge_512"])
            self.assertTrue(pg["no_knee_or_foot_band"], pg)
            self.assertEqual(pg["bottom_5pct_skin_frac"], 0.0)
            # Exact native pixel equality on non-streak pixels against read-only canon.
            src = np.array(Image.open(blr.CANON).convert("RGB").crop(blr.IDENTITY_BOX))
            got = np.array(Image.open(Path(td) / "miya_identity_head_native520.png").convert("RGB"))
            changed = int((src != got).any(axis=-1).sum())
            self.assertEqual(changed, pg["background_streak_px_cleaned"])
            self.assertLess(changed, 800)
            # Lossless s0 copy matches user-approved SHA.
            self.assertEqual(blr.sha256(Path(td) / "wild_leopard_s0_r729_costume_anchor.png"), blr.S0_SHA256)

    def test_full_chair_guard_rejects_wide_skin_knee_blob(self) -> None:
        arr = np.zeros((600, 520, 3), dtype=np.uint8)
        arr[100:250, 180:340] = (235, 180, 160)  # face
        arr[500:590, 40:260] = (235, 180, 160)   # wide bare knee blob at bottom-left
        chk = blr.inspect_identity_crop(arr)
        self.assertFalse(chk["no_knee_or_foot_band"])

    def test_refs_for_pose_sends_only_identity_and_mannequin(self) -> None:
        refs = blr.refs_for_pose("stand_contrapposto_left_bow")
        self.assertEqual(len(refs), 2)
        for p in refs:
            self.assertTrue(p.exists(), p)
        self.assertIn("identity", refs[0].name)
        self.assertTrue(refs[1].name.startswith("mannequin_stand_"))
        with self.assertRaises(KeyError):
            blr.refs_for_pose("not_a_pose")

    def test_manifest_keeps_s0_copy_offline_only(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rep = blr.build_refs(out_dir=Path(td))
            self.assertEqual(rep["send_order"], ["canon_t1_s2_readonly"])
            active = [r for r in rep["references"] if r.get("send_as_pixel_ref")]
            self.assertEqual([r["path"] for r in active], ["public/art/heroine_t1_s2.webp"])
            s0_entry = next(r for r in rep["references"] if "s0_r729_costume_anchor" in r.get("path", ""))
            self.assertFalse(s0_entry["send_as_pixel_ref"])
            self.assertEqual(s0_entry["blocked_by_preflight_rule"], "fullbody_character_ref_sent")
            mann = next(r for r in rep["references"] if r["role"] == "pose_camera_chair_geometry")
            self.assertFalse(mann["send_as_pixel_ref"])
            self.assertEqual(mann["status"], "dropped_by_user")

    def test_full_chair_disc_is_flat_not_spherical_capsule_ball(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = bpm.render_standing_pose("stand_contrapposto_left_bow", Path(td))
            a = np.array(Image.open(p).convert("RGB"))
            h, w = a.shape[:2]
            fg = ~soft_green_mask(a)
            ys, xs = np.nonzero(fg)
            self.assertGreaterEqual(ys.min() / h, 0.18)   # twin-tail headroom above skull
            self.assertGreaterEqual((h - 1 - ys.max()) / h, 0.10)
            self.assertEqual(int(fg[-2:, :].sum()), 0)
            # Dark disc near bottom-left: much wider than tall (flat ellipse, not r=0.46 sphere).
            ri, gi, bi = [a[..., i].astype(np.int16) for i in range(3)]
            dark = fg & (ri < 95) & (gi < 95) & (bi < 105)
            widths = dark[int(h * 0.80) :, : int(w * 0.50)].sum(axis=1)
            nz = np.flatnonzero(widths)
            self.assertGreater(len(nz), 40)
            # Bottom 40 rows up to the lowest left-half dark pixel isolate the floor disc
            # from cushion/backrest above: flat disc ~189x28px (>=4:1), capsule ball ~1:1.
            tail = widths[max(0, int(nz[-1]) - 39) : int(nz[-1]) + 1]
            disc_h = int((tail > 0).sum())
            disc_w = int(tail.max())
            self.assertGreater(disc_w / max(1, disc_h), 4.0, (disc_w, disc_h))


if __name__ == "__main__":
    unittest.main()

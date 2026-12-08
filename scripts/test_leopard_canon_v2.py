"""Tests for W20d canon gal-game hand + s0 booties + restored R729 clear optics (R811-R820)."""
from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

import leopard_canon_v2 as lc2
import leopard_compact as lc

ROOT = Path(__file__).resolve().parents[1]
D12 = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard"
CANON_SHA = "f1d239e17779b2261b754e17be010544c3043485c19f04d0b6dbae881fc15b0f"
TRIGGER_RE = re.compile(r"\b(?:open|parted|wide)\s+knees|knees\s+(?:open|parted)|hooked\b", re.I)


class LeopardCanonV2Tests(unittest.TestCase):
    def test_grid_optics_booties_and_filter_calm_poses(self) -> None:
        self.assertEqual([s.run_id for s in lc2.CANON_V2_SPECS], list(range(811, 821)))
        self.assertEqual([s.run_id for s in lc2.ACTIVE_SPECS], [811, 812, 813])
        self.assertEqual(
            {st: [s.run_id for s in lc2.CANON_V2_SPECS if s.stage == st] for st in ("s1", "s2", "s3", "s4", "s5")},
            {"s1": [811, 812], "s2": [813, 814], "s3": [815, 816], "s4": [817, 818], "s5": [819, 820]},
        )
        self.assertEqual(hashlib.sha256(lc2.CANON_REF.read_bytes()).hexdigest(), CANON_SHA)
        for spec in lc2.CANON_V2_SPECS:
            with self.subTest(run=spec.run_id):
                self.assertEqual(lc2.refs_for_run(spec), [lc2.CANON_REF])
                txt = lc2.build_prompt(spec)
                self.assertIsNone(lc2.FORBIDDEN_RE.search(txt))
                self.assertIsNone(TRIGGER_RE.search(spec.pose_sentences), spec.pose_sentences)
                self.assertNotIn("cheek", spec.pose_sentences.lower())
                self.assertIn("follow the POSE & CAMERA block directly", txt)
                self.assertIn("74 to 78 percent", txt)
                self.assertIn("smooth and wrinkle-free", txt)
                self.assertIn("Over eighty percent", txt.replace("over eighty percent", "Over eighty percent"))
                self.assertIn("resting directly on continuous warm-peach shading from sternum to hem", txt)
                self.assertNotIn("smooth single surface", txt)
                self.assertNotIn("glossy colorless silicone", txt)
                self.assertIn("peep-toe platform ankle booties", txt)
                self.assertIn("CLOSED black heel counter", txt)
                self.assertIn("continues seamlessly over each instep and all five toes", txt)
                self.assertIn("BOLD LARGE black rosettes", txt)
                self.assertIn("plush three-quarter sleeves", txt)
                self.assertIn("Japanese gal-game", txt)
                self.assertLess(txt.index("POSE & CAMERA:"), 1500)
                self.assertTrue(re.search(r"\b(?:sits|Seated|seated|lounges seated)\b", spec.pose_sentences))

    def test_all_ten_pass_heat_lab_unique_vs_prior_and_never_resend_56(self) -> None:
        declined = lc.load_declined_pose_blocks()
        self.assertGreaterEqual(len(declined), 57)
        rep = lc2.build_wave(lc2.CANON_V2_SPECS, write=False)
        prior_shas = set()
        for line in (ROOT / "scripts/ecchi_runs.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if "_w20d_" not in str(row.get("prompt_file", "")):
                    prior_shas.add(row.get("prompt_sha256"))
        seen = set()
        for r in rep["rows"]:
            with self.subTest(run=r["run_id"]):
                self.assertTrue(r["heat_lab_passed"], r["heat_lab_blocks"])
                self.assertEqual(r["heat_lab_blocks"], [])
                self.assertEqual(r["heat_lab_warns"], [])
                self.assertEqual(r["negations"], 0)
                self.assertGreaterEqual(r["ecchi_index"], 60.0)
                self.assertGreaterEqual(r["heat_axes"], 5)
                self.assertNotIn(r["prompt_sha256"], prior_shas)
                self.assertNotIn(r["prompt_sha256"], seen)
                seen.add(r["prompt_sha256"])
                # Sent W20d runs (811-813) were checked pre-send against the 56-entry pool (<811);
                # paused unsent runs (814-820, superseded by Wave 21) must also clear the full pool.
                pool = [(rid, t) for rid, t in declined if rid < 811] if r["run_id"] <= 813 else declined
                s = lc.declined_pose_similarity(
                    lc2.build_prompt(next(x for x in lc2.CANON_V2_SPECS if x.run_id == r["run_id"])),
                    pool, exclude_run_id=r["run_id"],
                )
                self.assertTrue(s["passed"], s)
                self.assertLess(s["max_sequence_ratio"], 0.40)

    def test_written_w20d_prompts_match_builder(self) -> None:
        ready = D12 / "qa/wave20d_canon_v2_preflight_ready.json"
        if not ready.exists():
            self.skipTest("W20d preflight JSON absent in clean checkout")
        rep = json.loads(ready.read_text(encoding="utf-8"))
        self.assertTrue(rep["all_passed"])
        by_run = {r["run_id"]: r for r in rep["rows"]}
        for spec in lc2.ACTIVE_SPECS:
            txt = (ROOT / by_run[spec.run_id]["prompt_file"]).read_text(encoding="utf-8")
            self.assertEqual(txt, lc2.build_prompt(spec), spec.run_id)
            self.assertEqual(hashlib.sha256(txt.encode("utf-8")).hexdigest(), by_run[spec.run_id]["prompt_sha256"])


if __name__ == "__main__":
    unittest.main()

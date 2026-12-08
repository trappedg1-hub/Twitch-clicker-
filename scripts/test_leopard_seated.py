"""Tests for W20b seated streamer-window s1..s5 progression (sent subset R805-R807; R808+ superseded by W20c)."""
from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

import leopard_compact as lc
import leopard_seated as ls

ROOT = Path(__file__).resolve().parents[1]
D12 = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard"
CANON_SHA = "f1d239e17779b2261b754e17be010544c3043485c19f04d0b6dbae881fc15b0f"


class LeopardSeatedTests(unittest.TestCase):
    def test_stage_grid_and_seated_locks(self) -> None:
        self.assertEqual([s.run_id for s in ls.ACTIVE_SPECS], [805, 806, 807])
        self.assertEqual([s.run_id for s in ls.SEATED_SPECS], list(range(805, 815)))
        self.assertEqual(
            {st: [s.run_id for s in ls.SEATED_SPECS if s.stage == st] for st in ("s1", "s2", "s3", "s4", "s5")},
            {"s1": [805, 806], "s2": [807, 808], "s3": [809, 810], "s4": [811, 812], "s5": [813, 814]},
        )
        self.assertEqual(hashlib.sha256(ls.CANON_REF.read_bytes()).hexdigest(), CANON_SHA)
        for spec in ls.SEATED_SPECS:
            with self.subTest(run=spec.run_id):
                self.assertEqual(ls.refs_for_run(spec), [ls.CANON_REF])
                txt = ls.build_prompt(spec)
                self.assertIsNone(ls.FORBIDDEN_RE.search(txt))
                self.assertNotIn("intimate areas", txt)
                self.assertNotIn("smooth single surface", txt)
                self.assertNotIn("glossy colorless silicone", txt)
                self.assertIn("stays SEATED in her chair", txt)
                self.assertIn(lc.LIMB_LOCK_CLAUSE, txt)
                self.assertIn("woven-backrest T-armrest streamer chair", txt)
                self.assertIn("resting directly on continuous warm-peach shading from sternum to hem", txt)
                self.assertIn("stays smooth over continuous warm-peach shading from sternum to hem", txt)
                self.assertIn("JET-BLACK curled tips", txt)
                self.assertIn("heart-shaped pupils", txt)
                self.assertIn("FIVE neatly articulated hosiery toes", txt)
                self.assertIn("deep crimson glossy pedicure", txt)
                self.assertIn("gold ankle bracelet", txt)
                self.assertIn("short plush sleeve caps", txt)
                self.assertLess(txt.index("POSE & CAMERA:"), 1300)
                self.assertTrue(re.search(r"\b(?:sits|Seated|seated|Perched seated)\b", spec.pose_sentences))

    def test_sent_subset_pass_heat_lab_unique_vs_prior_and_never_resend(self) -> None:
        rep = ls.build_wave(write=False)
        prior_shas = set()
        for line in (ROOT / "scripts/ecchi_runs.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if "_w20b_" not in str(row.get("prompt_file", "")):
                    prior_shas.add(row.get("prompt_sha256"))
        for r in rep["rows"]:
            with self.subTest(run=r["run_id"]):
                self.assertTrue(r["heat_lab_passed"])
                self.assertEqual(r["heat_lab_blocks"], [])
                self.assertEqual(r["heat_lab_warns"], [])
                self.assertEqual(r["negations"], 0)
                self.assertGreaterEqual(r["ecchi_index"], 60.0)
                self.assertGreaterEqual(r["heat_axes"], 5)
                self.assertNotIn(r["prompt_sha256"], prior_shas)
                pool_at_send = [(rid, t) for rid, t in lc.load_declined_pose_blocks() if rid < 805]
                spec = next(x for x in ls.ACTIVE_SPECS if x.run_id == r["run_id"])
                s = lc.declined_pose_similarity(ls.build_prompt(spec), pool_at_send, exclude_run_id=r["run_id"])
                self.assertEqual(len(pool_at_send), 54)
                self.assertTrue(s["passed"])
                self.assertLess(s["max_sequence_ratio"], 0.40)

    def test_written_w20b_sent_prompts_match_builder(self) -> None:
        ready = D12 / "qa/wave20b_seated_preflight_ready.json"
        if not ready.exists():
            self.skipTest("W20b preflight JSON absent in clean checkout")
        rep = json.loads(ready.read_text(encoding="utf-8"))
        by_run = {r["run_id"]: r for r in rep["rows"]}
        for spec in ls.ACTIVE_SPECS:
            txt = (ROOT / by_run[spec.run_id]["prompt_file"]).read_text(encoding="utf-8")
            self.assertEqual(txt, ls.build_prompt(spec), spec.run_id)
            self.assertEqual(hashlib.sha256(txt.encode("utf-8")).hexdigest(), by_run[spec.run_id]["prompt_sha256"])


if __name__ == "__main__":
    unittest.main()

"""Tests for W20 proven single-ref t1_s2 game-chair recipe (R803-R809, R810-R812)."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

import image_gen_preflight as pf
import leopard_compact as lc
import leopard_gamechair as lg

ROOT = Path(__file__).resolve().parents[1]
D12 = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard"
CANON_SHA = "f1d239e17779b2261b754e17be010544c3043485c19f04d0b6dbae881fc15b0f"


class LeopardGameChairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = pf.load_kb()
        cls.declined = lc.load_declined_pose_blocks()

    def test_partition_refs_and_canon_locks(self) -> None:
        import hashlib

        self.assertEqual([s.run_id for s in lg.ACTIVE_SPECS], [803, 804])
        self.assertEqual(len({s.slug for s in lg.ACTIVE_SPECS}), 2)
        self.assertEqual(hashlib.sha256(lg.CANON_REF.read_bytes()).hexdigest(), CANON_SHA)
        for spec in lg.ACTIVE_SPECS:
            self.assertEqual(lg.refs_for_run(spec), [lg.CANON_REF])
            txt = lg.build_prompt(spec)
            self.assertIsNone(lg.FORBIDDEN_RE.search(txt), spec.run_id)
            self.assertIn(lc.LIMB_LOCK_CLAUSE, txt)
            self.assertIn("compact low-back black game chair", txt)
            self.assertIn("curved padded loop armrests", txt)
            self.assertIn("Over eighty percent", txt)
            self.assertIn("JET-BLACK tips", txt)
            self.assertIn("FIVE neatly articulated hosiery toes", txt)
            self.assertIn("gold ankle bracelet", txt)
            self.assertIn("#00FF00 (RGB 0, 255, 0)", txt)
            self.assertNotIn("matte-clear", txt)
            self.assertLess(txt.index("POSE & CAMERA:"), 1200)

    def test_sent_pair_pass_heat_lab_and_never_resend(self) -> None:
        import hashlib as hl_mod

        rep = lg.build_wave(write=False)
        prior_shas = set()
        for line in (ROOT / "scripts/ecchi_runs.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if "_w20_" not in str(row.get("prompt_file", "")):
                    prior_shas.add(row.get("prompt_sha256"))
        for r in rep["rows"]:
            with self.subTest(run=r["run_id"]):
                self.assertTrue(r["heat_lab_passed"])
                self.assertEqual(r["heat_lab_blocks"], [])
                self.assertEqual(r["negations"], 0)
                self.assertGreaterEqual(r["ecchi_index"], 60.0)
                self.assertGreaterEqual(r["heat_axes"], 5)
                self.assertNotIn(r["prompt_sha256"], prior_shas)
                pool_at_send = [(rid, t) for rid, t in lc.load_declined_pose_blocks() if rid < 803]
                spec = next(x for x in lg.ACTIVE_SPECS if x.run_id == r["run_id"])
                s = lc.declined_pose_similarity(lg.build_prompt(spec), pool_at_send, exclude_run_id=r["run_id"])
                self.assertEqual(len(pool_at_send), 54)
                self.assertTrue(s["passed"])
                self.assertLess(s["max_sequence_ratio"], 0.40)

    def test_written_w20_prompts_match_builder(self) -> None:
        ready = D12 / "qa/wave20_gamechair_preflight_ready.json"
        if not ready.exists():
            self.skipTest("W20 preflight JSON absent in clean checkout")
        rep = json.loads(ready.read_text(encoding="utf-8"))
        self.assertTrue(rep["all_passed"])
        by_run = {r["run_id"]: r for r in rep["rows"] if r["run_id"] in (803, 804)}
        for spec in lg.ACTIVE_SPECS:
            p = ROOT / by_run[spec.run_id]["prompt_file"]
            self.assertEqual(p.read_text(encoding="utf-8"), lg.build_prompt(spec), spec.run_id)
            self.assertTrue(by_run[spec.run_id]["offer_options"])


if __name__ == "__main__":
    unittest.main()

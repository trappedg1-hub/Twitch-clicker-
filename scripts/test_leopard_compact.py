"""Tests for the compact role-split Wild Leopard builder & never-resend pose guard."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

import build_leopard_refs as blr
import image_gen_preflight as pf
import leopard_compact as lc

ROOT = Path(__file__).resolve().parents[1]


class LeopardCompactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = pf.load_kb()
        cls.declined = lc.load_declined_pose_blocks()

    def test_all_ten_compact_prompts_pass_both_profiles_with_zero_issues(self) -> None:
        self.assertEqual(len(lc.WAVE17_SPECS), 10)
        self.assertEqual([s.run_id for s in lc.WAVE17_SPECS], list(range(780, 790)))
        self.assertEqual([s.run_id for s in lc.ACTIVE_SPECS], [782, 783, 784, 785, 787, 789])
        self.assertEqual(len({s.pose for s in lc.ACTIVE_SPECS}), 6)
        for spec in lc.ACTIVE_SPECS:
            with self.subTest(run=spec.run_id):
                txt = lc.build_prompt(spec)
                refs = blr.refs_for_pose(spec.pose)
                nb = len(txt.encode("utf-8"))
                self.assertGreaterEqual(nb, 2500)
                self.assertLessEqual(nb, 3600)
                self.assertIsNone(lc.FORBIDDEN_COMPACT_RE.search(txt))
                self.assertIn(lc.LIMB_LOCK_CLAUSE, txt)
                self.assertNotIn("Image 3", txt)
                self.assertIn("Follow Image 2 exactly", txt)
                self.assertIsNone(re.search(r"[.!?]\s+[a-z]", txt))
                for prof in ("wild_leopard_compact", "heat_lab"):
                    rep = pf.evaluate_prompt(txt, stage="fresh", images=refs, kb=self.kb, profile=prof)
                    self.assertTrue(rep["passed"], (prof, rep["issues"]))
                    self.assertEqual(rep["issues"], [], (prof, rep["issues"]))
                    self.assertEqual(rep["negations"], 0)
                    self.assertLessEqual(rep["pose_char_offset"], 300)
                    self.assertGreaterEqual(rep["heat_axis_count"], 4)

    def test_validator_rejects_long_sentence_and_lowercase_fragment(self) -> None:
        with self.assertRaises(ValueError):
            lc.split_sentences("TASK: " + " ".join(["word"] * 40) + ".")
        with self.assertRaises(ValueError):
            lc.split_sentences("CHAIR & CHROMA VOID: Draw the disc on the same. ground plane as both heels.")
        with self.assertRaises(ValueError):
            lc.split_sentences("COSTUME: " + " ".join(["Short sentence here."] * 30))

    def test_never_resend_guard_blocks_declined_copy_and_admits_new_poses(self) -> None:
        self.assertGreaterEqual(len(self.declined), 40)
        declined_copy = next((lc.PROMPT_DIR.glob("run778_*.txt")), None)
        if declined_copy is not None:
            sim = lc.declined_pose_similarity(declined_copy.read_text(encoding="utf-8"), self.declined)
            self.assertFalse(sim["passed"])
            self.assertEqual(sim["nearest_declined_run_seq"], 778)
        for spec in lc.ACTIVE_SPECS:
            sim = lc.declined_pose_similarity(lc.build_prompt(spec), self.declined)
            self.assertTrue(sim["passed"], (spec.run_id, sim))
            # Shared compact frame sentences (Follow Image 2 / Frame a wide full-length / empty cushion)
            # lift seq to ~0.35-0.42 & j4 to ~0.15-0.21 vs r781/r786 while leg+hand mechanics are distinct;
            # hard guard stays seq<0.72 & j4<0.30 (self-copy = 1.0/1.0).
            self.assertLess(sim["max_sequence_ratio"], 0.50)
            self.assertLess(sim["max_4gram_jaccard"], 0.25)

    def test_dry_build_wave_writes_nothing_unless_asked(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            rep = lc.build_wave(lc.ACTIVE_SPECS[:2], write=False, out_dir=out)
            self.assertTrue(rep["all_compact_passed"], rep["rows"])
            self.assertEqual(list(out.glob("*.txt")), [])
            rep2 = lc.build_wave(lc.ACTIVE_SPECS[:2], write=True, out_dir=out)
            self.assertTrue(rep2["all_compact_passed"])
            self.assertEqual(len(list(out.glob("run78*_compact.txt"))), 2)

    def test_written_wave17_prompts_match_current_builder(self) -> None:
        import json

        ready = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard/qa/wave17_compact_preflight_ready.json"
        if not ready.exists():
            self.skipTest("W17 prompts not materialized in clean checkout")
        rep = json.loads(ready.read_text(encoding="utf-8"))
        self.assertTrue(rep["all_compact_passed"] and rep["all_heat_lab_passed"])
        by_run = {r["run_id"]: r for r in rep["rows"]}
        for consumed in lc.CONSUMED_PROBE_RUNS:
            self.assertNotIn(consumed, by_run)
        for spec in lc.ACTIVE_SPECS:
            p = ROOT / by_run[spec.run_id]["prompt_file"]
            self.assertTrue(p.exists(), p)
            self.assertEqual(p.read_text(encoding="utf-8"), lc.build_prompt(spec), spec.run_id)
            self.assertTrue(by_run[spec.run_id]["declined_similarity"]["passed"])
            self.assertEqual(len(by_run[spec.run_id]["images"]), 2)
        # Sent r780 probe file stays frozen as actually transmitted (3-ref diagnostic).
        sent780 = next(lc.PROMPT_DIR.glob("run780_*_compact.txt")).read_text(encoding="utf-8")
        self.assertIn("Follow Image 3 exactly", sent780)


if __name__ == "__main__":
    unittest.main()

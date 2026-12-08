"""Tests for W19 mannequin-free s0-parity editorial builder (R800-R809) & its preflight guards."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import image_gen_preflight as pf
import leopard_compact as lc
import leopard_editorial as le

ROOT = Path(__file__).resolve().parents[1]
D12 = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard"


class LeopardEditorialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = pf.load_kb()
        cls.declined = lc.load_declined_pose_blocks()

    def test_ten_distinct_runs_pose_first_and_single_head_ref(self) -> None:
        self.assertEqual([s.run_id for s in le.ACTIVE_SPECS], list(range(800, 810)))
        self.assertEqual(len({s.slug for s in le.ACTIVE_SPECS}), 10)
        for spec in le.ACTIVE_SPECS:
            txt = le.build_prompt(spec)
            self.assertTrue(txt.startswith("POSE & CAMERA:"))
            self.assertIsNone(le.FORBIDDEN_RE.search(txt), spec.run_id)
            self.assertIn(lc.LIMB_LOCK_CLAUSE, txt)
            self.assertIn("one to five and a half", txt)
            self.assertIn("half-lidded", txt)
            self.assertIn("FIVE hosiery toes", txt)
            self.assertIn("pedicure", txt)
            self.assertIn("ankle bracelet", txt)
            self.assertIn("#00FF00 (RGB 0, 255, 0)", txt)
            self.assertNotIn("Image 2", txt)
            self.assertEqual(le.refs_for_run(spec), [le.HEAD_REF])

    def test_all_ten_pass_editorial_and_heat_lab_with_zero_blocks(self) -> None:
        for spec in le.ACTIVE_SPECS:
            with self.subTest(run=spec.run_id):
                txt = le.build_prompt(spec)
                nb = len(txt.encode("utf-8"))
                self.assertGreaterEqual(nb, 3000)
                self.assertLessEqual(nb, 5600)
                for prof in ("wild_leopard_editorial", "heat_lab"):
                    rep = pf.evaluate_prompt(txt, stage="fresh", images=le.refs_for_run(spec), kb=self.kb, profile=prof)
                    blocks = [i["rule_id"] for i in rep["issues"] if i["severity"] == "block"]
                    self.assertEqual(blocks, [], (prof, spec.run_id, rep["issues"]))
                    self.assertTrue(rep["passed"])
                    self.assertEqual(rep["negations"], 0)
                    self.assertEqual(rep["pose_char_offset"], 0)
                ed = pf.evaluate_prompt(txt, stage="fresh", images=le.refs_for_run(spec), kb=self.kb, profile="wild_leopard_editorial")
                self.assertGreaterEqual(ed["ecchi_index"], 62.0)
                self.assertGreaterEqual(ed["heat_axis_count"], 5)
                sim = lc.declined_pose_similarity(txt, self.declined, exclude_run_id=spec.run_id)
                self.assertTrue(sim["passed"], (spec.run_id, sim))
                self.assertLess(sim["max_sequence_ratio"], 0.40)
                self.assertLess(sim["max_4gram_jaccard"], 0.10)

    def test_editorial_profile_blocks_mannequin_fullbody_and_missing_locks(self) -> None:
        txt = le.build_prompt(le.ACTIVE_SPECS[0])
        mann = D12 / "layouts/mannequin_stand_contrapposto_left_bow.png"
        s0 = D12 / "refs/wild_leopard_s0_r729_costume_anchor.png"
        if mann.exists():
            r = pf.evaluate_prompt(txt, stage="fresh", images=[le.HEAD_REF, mann], kb=self.kb, profile="wild_leopard_editorial")
            ids = {i["rule_id"] for i in r["issues"] if i["severity"] == "block"}
            self.assertIn("mannequin_ref_dropped_by_user", ids)
        if s0.exists():
            r = pf.evaluate_prompt(txt, stage="fresh", images=[le.HEAD_REF, s0], kb=self.kb, profile="wild_leopard_editorial")
            ids = {i["rule_id"] for i in r["issues"] if i["severity"] == "block"}
            self.assertLessEqual({"fullbody_character_ref_sent", "editorial_single_head_ref_required"}, ids)
        no_contact = re.sub(r"Her perched left hip presses[^.]*\.", "The chair stands nearby.", txt)
        r = pf.evaluate_prompt(no_contact, stage="fresh", images=[le.HEAD_REF], kb=self.kb, profile="wild_leopard_editorial")
        self.assertIn("missing_tactile_chair_contact", {i["rule_id"] for i in r["issues"] if i["severity"] == "block"})
        no_feet = re.sub(r"pedicure", "shine", txt, flags=re.I)
        r = pf.evaluate_prompt(no_feet, stage="fresh", images=[le.HEAD_REF], kb=self.kb, profile="wild_leopard_editorial")
        self.assertIn("missing_foot_arch_pedicure_lock", {i["rule_id"] for i in r["issues"] if i["severity"] == "block"})
        matte = txt.replace("unprinted translucent", "matte-clear translucent")
        r = pf.evaluate_prompt(matte, stage="fresh", images=[le.HEAD_REF], kb=self.kb, profile="wild_leopard_editorial")
        self.assertIn("matte_clear_frosting", {i["rule_id"] for i in r["issues"] if i["severity"] == "block"})

    def test_written_w19_prompts_match_builder(self) -> None:
        ready = D12 / "qa/wave19_editorial_preflight_ready.json"
        if not ready.exists():
            self.skipTest("W19 preflight JSON absent in clean checkout")
        rep = json.loads(ready.read_text(encoding="utf-8"))
        self.assertTrue(rep["all_editorial_passed"] and rep["all_heat_lab_passed"])
        by_run = {r["run_id"]: r for r in rep["rows"]}
        for spec in le.ACTIVE_SPECS:
            p = ROOT / by_run[spec.run_id]["prompt_file"]
            self.assertEqual(p.read_text(encoding="utf-8"), le.build_prompt(spec), spec.run_id)
            self.assertTrue(by_run[spec.run_id]["offer_options"])


if __name__ == "__main__":
    unittest.main()

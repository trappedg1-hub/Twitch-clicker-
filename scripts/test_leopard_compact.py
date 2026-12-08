"""Tests for compact role-split Wild Leopard builders (W17 frozen sent + W18 transparency v2) & never-resend guard."""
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

    def test_wave_partition_preserves_sent_w17_and_activates_ten_w18(self) -> None:
        self.assertEqual([s.run_id for s in lc.WAVE17_SPECS], list(range(780, 790)))
        self.assertEqual([s.run_id for s in lc.WAVE18_SPECS], list(range(790, 800)))
        self.assertEqual(lc.ACTIVE_SPECS, lc.WAVE18_SPECS)
        self.assertEqual(lc.CONSUMED_PROBE_RUNS, (780, 781, 786, 788))
        self.assertEqual(lc.SUPERSEDED_UNSENT_RUNS, (782, 783, 784, 785, 787, 789))
        self.assertEqual(len({s.pose for s in lc.WAVE18_SPECS}), 10)

    def test_sent_w17_prompts_remain_byte_identical(self) -> None:
        by_run = {s.run_id: s for s in lc.WAVE17_SPECS}
        sent780 = next(lc.PROMPT_DIR.glob("run780_*_compact.txt")).read_text(encoding="utf-8")
        self.assertIn("Follow Image 3 exactly", sent780)
        for rid in (781, 786, 788):
            p = ROOT / f"deliverables/ecchi-siren-v46/prompts/heat_lab/{lc.prompt_name(by_run[rid])}"
            if p.exists():
                self.assertEqual(p.read_text(encoding="utf-8"), lc.build_prompt(by_run[rid]), rid)

    def test_all_ten_w18_prompts_pass_both_profiles_with_zero_issues(self) -> None:
        for spec in lc.WAVE18_SPECS:
            with self.subTest(run=spec.run_id):
                txt = lc.build_prompt(spec)
                refs = blr.refs_for_pose(spec.pose)
                self.assertEqual(len(refs), 2)
                nb = len(txt.encode("utf-8"))
                self.assertGreaterEqual(nb, 3200)
                self.assertLessEqual(nb, 3600)
                self.assertIsNone(lc.FORBIDDEN_COMPACT_RE.search(txt))
                self.assertIsNone(re.search(r"[.!?]\s+[a-z]", txt))
                self.assertIn(lc.LIMB_LOCK_CLAUSE, txt)
                self.assertIn("Follow Image 2 exactly", txt)
                self.assertNotIn("Image 3", txt)
                # Transparency v2 regressions (r788 matte -> cream satin lesson):
                self.assertNotIn("matte", txt.lower())
                self.assertNotIn("modest", txt.lower())
                self.assertIn("Over eighty percent of each clear zone keeps unaltered warm-peach", txt)
                self.assertIn("two short offset specular dashes", txt)
                self.assertIn("RGB 0, 255, 0", txt)
                self.assertIn("black vamps", txt)
                for prof in ("wild_leopard_compact", "heat_lab"):
                    rep = pf.evaluate_prompt(txt, stage="fresh", images=refs, kb=self.kb, profile=prof)
                    self.assertTrue(rep["passed"], (prof, rep["issues"]))
                    self.assertEqual(rep["issues"], [], (prof, rep["issues"]))
                    self.assertEqual(rep["negations"], 0)
                    self.assertLessEqual(rep["pose_char_offset"], 300)
                    self.assertGreaterEqual(rep["heat_axis_count"], 5)
                    self.assertGreaterEqual(rep["ecchi_index"], 60.0)

    def test_validator_rejects_long_sentence_and_lowercase_fragment(self) -> None:
        with self.assertRaises(ValueError):
            lc.split_sentences("TASK: " + " ".join(["word"] * 40) + ".")
        with self.assertRaises(ValueError):
            lc.split_sentences("CHAIR & CHROMA VOID: Draw the disc on the same. ground plane as both heels.")
        with self.assertRaises(ValueError):
            lc.split_sentences("COSTUME: " + " ".join(["Short sentence here."] * 30))

    def test_never_resend_guard_blocks_declined_copy_and_admits_w18(self) -> None:
        self.assertGreaterEqual(len(self.declined), 54)
        declined_runs = {r for r, _ in self.declined}
        self.assertLessEqual({781, 786, 790, 793, 794, 795, 796}, declined_runs)
        self.assertNotIn(799, declined_runs)  # output_blocked != input_declined

    def test_wave18_closed_rejected_and_s0_linter_audit_recorded(self) -> None:
        import hashlib
        import json

        self.assertEqual(lc.CONSUMED_WAVE18_RUNS, tuple(range(790, 800)))
        self.assertEqual(lc.USER_REJECTED_WAVE18_RUNS, (791, 792, 797, 798))
        d12 = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard"
        diag_p = d12 / "qa/wave18_vs_s0_diagnostic.json"
        if not diag_p.exists():
            self.skipTest("W18 closeout artifacts absent in clean checkout")
        rows = [json.loads(l) for l in (ROOT / "scripts/ecchi_runs.jsonl").read_text().splitlines() if l.strip()]
        w18 = [r for r in rows if "run79" in (r.get("prompt_file") or "") and 790 <= int(re.search(r"run(\d+)", r["prompt_file"]).group(1)) <= 799]
        self.assertEqual(len(w18), 10)
        man = json.loads((d12 / "manifest.json").read_text())
        self.assertEqual(man["approved_slots"]["s0"]["run"], 729)
        # User explicitly selected R821 as s1 in W21; s2..s5 remain user-only selections.
        s1 = man["approved_slots"]["s1"]
        if s1 is not None:
            self.assertEqual(s1["run"], 821)
            s1_sha = hashlib.sha256((d12 / "wild_leopard_day12_s1_run821.png").read_bytes()).hexdigest()
            self.assertEqual(s1_sha, s1["sha256"])
        for s in ("s2", "s3", "s4", "s5"):
            self.assertIsNone(man["approved_slots"][s])
        self.assertIsNone(man["waves"]["wave18"]["slot_selected"])
        s0_sha = hashlib.sha256((d12 / "wild_leopard_day12_s0_run729.png").read_bytes()).hexdigest()
        self.assertEqual(s0_sha, blr.S0_SHA256)
        diag = json.loads(diag_p.read_text())
        self.assertGreater(diag["framing_and_optics"]["s0_R729"]["subject_fraction"], 0.60)
        for r in (791, 792, 797, 798):
            self.assertLess(diag["framing_and_optics"][f"R{r}"]["subject_fraction"], 0.34)
        cb = {b["rule_id"] for b in diag["s0_prompt_preflight_parity"]["wild_leopard_compact"]["blocks"]}
        self.assertLessEqual({"silicone_optic_gloss_priming", "ignored_lens_numbers", "prompt_wall_bytes"}, cb)
        declined_copy = next(lc.PROMPT_DIR.glob("run778_*.txt"), None)
        if declined_copy is not None:
            sim = lc.declined_pose_similarity(declined_copy.read_text(encoding="utf-8"), self.declined)
            self.assertFalse(sim["passed"])
            self.assertEqual(sim["nearest_declined_run_seq"], 778)
        for spec in lc.WAVE18_SPECS:
            sim = lc.declined_pose_similarity(lc.build_prompt(spec), self.declined, exclude_run_id=spec.run_id)
            self.assertTrue(sim["passed"], (spec.run_id, sim))
            self.assertLess(sim["max_sequence_ratio"], 0.62)
            self.assertLess(sim["max_4gram_jaccard"], 0.15)
            if spec.run_id in (790, 793, 794, 795, 796):
                # Verbatim resend detection still catches an exact copy when self-exclusion is NOT applied.
                exact = lc.declined_pose_similarity(lc.build_prompt(spec), self.declined)
                self.assertFalse(exact["passed"])
                self.assertEqual(exact["nearest_declined_run_seq"], spec.run_id)

    def test_mechanics_core_separates_frame_boilerplate_from_real_pose_copy(self) -> None:
        a = lc.build_prompt(lc.WAVE18_SPECS[0])
        b = lc.build_prompt(lc.WAVE18_SPECS[1])
        ca, cb = lc._mechanics_core(pf.pose_section(a)[1]), lc._mechanics_core(pf.pose_section(b)[1])
        self.assertNotIn("Follow Image 2", ca)
        self.assertNotIn("cushion empty", ca)
        sim_diff = lc.declined_pose_similarity(a, [(9000, cb)])
        self.assertTrue(sim_diff["passed"], sim_diff)
        # Same mechanics wrapped in a different camera/frame sentence must still be caught.
        cloned = re.sub(r"Frame a [^.]*\.", "Frame a distant eye-level editorial vertical.", a)
        sim_clone = lc.declined_pose_similarity(cloned, [(9001, pf.pose_section(a)[1])])
        self.assertFalse(sim_clone["passed"], sim_clone)

    def test_dry_build_wave_writes_nothing_unless_asked(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            rep = lc.build_wave(lc.WAVE18_SPECS[:2], write=False, out_dir=out)
            self.assertTrue(rep["all_compact_passed"], rep["rows"])
            self.assertEqual(rep["optics_version"], 2)
            self.assertEqual(list(out.glob("*.txt")), [])
            rep2 = lc.build_wave(lc.WAVE18_SPECS[:2], write=True, out_dir=out)
            self.assertTrue(rep2["all_compact_passed"])
            self.assertEqual(len(list(out.glob("run79*_compact.txt"))), 2)

    def test_written_wave18_prompts_match_current_builder(self) -> None:
        import json

        ready = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard/qa/wave18_compact_preflight_ready.json"
        if not ready.exists():
            self.skipTest("W18 prompts not materialized in clean checkout")
        rep = json.loads(ready.read_text(encoding="utf-8"))
        self.assertTrue(rep["all_compact_passed"] and rep["all_heat_lab_passed"])
        by_run = {r["run_id"]: r for r in rep["rows"]}
        self.assertEqual(sorted(by_run), list(range(790, 800)))
        for spec in lc.WAVE18_SPECS:
            p = ROOT / by_run[spec.run_id]["prompt_file"]
            self.assertTrue(p.exists(), p)
            self.assertEqual(p.read_text(encoding="utf-8"), lc.build_prompt(spec), spec.run_id)
            self.assertTrue(by_run[spec.run_id]["declined_similarity"]["passed"])
            self.assertEqual(len(by_run[spec.run_id]["images"]), 2)


if __name__ == "__main__":
    unittest.main()

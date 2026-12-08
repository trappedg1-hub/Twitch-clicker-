"""Tests for W20c canon gal-game style + exact s0 outfit seated progression (R808-R817)."""
from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

import leopard_canon as lcanon
import leopard_compact as lc

ROOT = Path(__file__).resolve().parents[1]
D12 = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard"
CANON_SHA = "f1d239e17779b2261b754e17be010544c3043485c19f04d0b6dbae881fc15b0f"


class LeopardCanonTests(unittest.TestCase):
    def test_stage_grid_canon_style_and_s0_outfit_locks(self) -> None:
        self.assertEqual([s.run_id for s in lcanon.ACTIVE_SPECS], [808, 809, 810])
        self.assertEqual([s.run_id for s in lcanon.CANON_SPECS], list(range(808, 818)))
        self.assertEqual(
            {st: [s.run_id for s in lcanon.CANON_SPECS if s.stage == st] for st in ("s1", "s2", "s3", "s4", "s5")},
            {"s1": [808, 809], "s2": [810, 811], "s3": [812, 813], "s4": [814, 815], "s5": [816, 817]},
        )
        self.assertEqual(hashlib.sha256(lcanon.CANON_REF.read_bytes()).hexdigest(), CANON_SHA)
        for spec in lcanon.CANON_SPECS:
            with self.subTest(run=spec.run_id):
                self.assertEqual(lcanon.refs_for_run(spec), [lcanon.CANON_REF])
                self.assertTrue(lcanon.prompt_name(spec).endswith(f"{spec.slug}.txt"))
                txt = lcanon.build_prompt(spec)
                self.assertIsNone(lcanon.FORBIDDEN_RE.search(txt))
                self.assertNotIn("intimate areas", txt)
                self.assertNotIn("smooth single surface", txt)
                self.assertNotIn("glossy colorless silicone", txt)
                self.assertNotIn("door-knocker", txt)
                self.assertIn("stays SEATED in her chair", txt)
                self.assertIn("Japanese gal-game", txt)
                self.assertIn("broad cool violet-grey ribbon highlight", txt)
                self.assertIn(lc.LIMB_LOCK_CLAUSE, txt)
                self.assertIn("resting directly on continuous warm-peach shading from sternum to hem", txt)
                self.assertIn("stays smooth over continuous warm-peach shading from sternum to hem", txt)
                self.assertIn("peep-toe platform ankle booties", txt)
                self.assertIn("CLOSED black heel counter", txt)
                self.assertIn("snug black ankle collar strap", txt)
                self.assertIn("BOLD LARGE black leopard rosettes", txt)
                self.assertIn("WIDE SMOOTH DARK-BROWN elastic top bands", txt)
                self.assertIn("plush three-quarter sleeves", txt)
                self.assertIn("Small slim gold hoop earrings", txt)
                self.assertIn("tiny dangling gold heart pendant", txt)
                self.assertIn("slim gold bangles on ONE wrist", txt)
                self.assertIn("FIVE neatly articulated hosiery-covered toes", txt)
                self.assertIn("deep crimson glossy pedicure", txt)
                self.assertIn("gold ankle chain", txt)
                self.assertLess(txt.index("POSE & CAMERA:"), 1400)
                self.assertTrue(re.search(r"\b(?:sits|Seated|seated)\b", spec.pose_sentences))

    def test_all_ten_pass_heat_lab_unique_vs_prior_and_never_resend(self) -> None:
        rep = lcanon.build_wave(write=False)
        self.assertFalse(rep["offer_options"])
        prior_shas = set()
        for line in (ROOT / "scripts/ecchi_runs.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if "_w20c_" not in str(row.get("prompt_file", "")):
                    prior_shas.add(row.get("prompt_sha256"))
        for name in ("wave20_gamechair_preflight_ready.json", "wave20b_seated_preflight_ready.json"):
            p = D12 / "qa" / name
            if p.exists():
                for r in json.loads(p.read_text(encoding="utf-8"))["rows"]:
                    if r["run_id"] <= 807:
                        prior_shas.add(r["prompt_sha256"])
        prior_shas = {s for s in prior_shas if s}
        seen = set()
        for r in rep["rows"]:
            with self.subTest(run=r["run_id"]):
                self.assertTrue(r["heat_lab_passed"], r["heat_lab_blocks"])
                self.assertEqual(r["heat_lab_blocks"], [])
                self.assertEqual(r["negations"], 0)
                self.assertGreaterEqual(r["ecchi_index"], 60.0)
                self.assertGreaterEqual(r["heat_axes"], 5)
                self.assertNotIn(r["prompt_sha256"], prior_shas)
                self.assertNotIn(r["prompt_sha256"], seen)
                seen.add(r["prompt_sha256"])
                pool_at_send = [(rid, t) for rid, t in lc.load_declined_pose_blocks() if rid < 808]
                spec = next(x for x in lcanon.ACTIVE_SPECS if x.run_id == r["run_id"])
                s = lc.declined_pose_similarity(lcanon.build_prompt(spec), pool_at_send, exclude_run_id=r["run_id"])
                self.assertEqual(len(pool_at_send), 54)
                self.assertTrue(s["passed"])
                self.assertLess(s["max_sequence_ratio"], 0.40)

    def test_written_w20c_prompts_match_builder(self) -> None:
        ready = D12 / "qa/wave20c_canon_preflight_ready.json"
        if not ready.exists():
            self.skipTest("W20c preflight JSON absent in clean checkout")
        rep = json.loads(ready.read_text(encoding="utf-8"))
        by_run = {r["run_id"]: r for r in rep["rows"] if r["run_id"] in (808, 809, 810)}
        for spec in lcanon.ACTIVE_SPECS:
            txt = (ROOT / by_run[spec.run_id]["prompt_file"]).read_text(encoding="utf-8")
            self.assertEqual(txt, lcanon.build_prompt(spec), spec.run_id)
            self.assertEqual(hashlib.sha256(txt.encode("utf-8")).hexdigest(), by_run[spec.run_id]["prompt_sha256"])


if __name__ == "__main__":
    unittest.main()

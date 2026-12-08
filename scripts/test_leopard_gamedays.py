"""Tests for Wave 21 (`leopard_gamedays.py`, R814-R823): game-days t1..t6 + Salad D11 s0..s5 spirit."""
from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

import leopard_compact as lc
import leopard_gamedays as lg

ROOT = Path(__file__).resolve().parents[1]
D12 = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard"
CANON_SHA = "f1d239e17779b2261b754e17be010544c3043485c19f04d0b6dbae881fc15b0f"


class LeopardGameDaysTests(unittest.TestCase):
    def test_stage_grid_game_echoes_and_s0_costume_continuity(self) -> None:
        self.assertEqual([s.run_id for s in lg.ACTIVE_SPECS], list(range(814, 841)))
        self.assertEqual(
            {st: [s.run_id for s in lg.ACTIVE_SPECS if s.stage == st] for st in ("s1", "s2", "s3", "s4", "s5")},
            {
                "s1": [814, 815, 827],
                "s2": [816, 817, 824, 828, 830, 831, 832, 833, 834, 835, 836, 837, 838],
                "s3": [818, 819, 825],
                "s4": [820, 821, 826, 839, 840],
                "s5": [822, 823, 829],
            },
        )
        self.assertEqual(
            [s.heat_step for s in lg.ACTIVE_SPECS],
            [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 2, 3, 4, 1, 2, 5, 2, 2, 2, 2, 2, 2, 2, 2, 2, 4, 4],
        )
        self.assertEqual(lg.UNSENT_QUEUE_RUN_IDS, ())
        self.assertEqual(lg.USER_SELECTED_SLOTS, {"s0": 729, "s1": 821})  # manual user Select only
        self.assertIn(831, lg.SENT_V3_DECLINED_SHA256)  # sent first this turn -> input_declined
        self.assertEqual(set(lg.SENT_V4_SAVED_SHA256), {832, 833, 834})  # 3/3 v4 saved; over-smoothed anatomy per user
        self.assertEqual(set(lg.SENT_V5_DECLINED_SHA256), {835})
        self.assertEqual(set(lg.SENT_V5_SAVED_SHA256), {836, 837, 838, 839, 840})
        self.assertEqual(hashlib.sha256(lg.CANON_REF.read_bytes()).hexdigest(), CANON_SHA)
        for spec in lg.ACTIVE_SPECS:
            with self.subTest(run=spec.run_id):
                self.assertTrue(spec.game_echo)
                self.assertEqual(lg.refs_for_run(spec), [lg.CANON_REF])
                txt = lg.build_prompt(spec)
                self.assertIsNone(lg.FORBIDDEN_RE.search(txt))
                self.assertIsNone(lg.GAME_TRIGGER_RE.search(spec.pose_sentences), spec.pose_sentences)
                self.assertLess(txt.index("POSE & CAMERA:"), 1400)
                # Close game-window framing (Salad D11 / t1..t3 / s0=R729), NOT whole-disc distant pull-back.
                self.assertIn("body-scaled", spec.pose_sentences)
                self.assertRegex(spec.pose_sentences, r"at least [78]%")
                self.assertNotIn("whole fixed disc", txt.lower())
                self.assertNotIn("68%", txt)
                # Restored R729 warm clear optics + nothing-under-dress positive lock (neg=0).
                self.assertIn("single unlined layer", txt)
                self.assertIn("over eighty percent", txt.lower())
                self.assertIn("ONE subtle natural navel", txt)
                self.assertIn("continuous warm-peach shading from sternum to hem", txt)
                self.assertNotIn("transparent membrane", txt)
                self.assertNotIn("glossy colorless silicone", txt)
                # Exact s0 costume kept ON across all stages: bolero, bold rosettes, small hoops, s0 booties.
                self.assertIn("BOLD LARGE black rosettes", txt)
                self.assertIn("plush three-quarter sleeves", txt)
                self.assertIn("WIDE SMOOTH DARK-BROWN elastic top bands", txt)
                self.assertIn("outer LEFT upper thigh", txt)
                self.assertIn("Small slim gold hoop earrings", txt)
                self.assertIn("tiny dangling gold heart pendant", txt)
                self.assertIn("slim gold bangles on ONE wrist", txt)
                if lg.builder_rev(spec) == "v5":
                    self.assertIn(spec.foot_action, txt)
                    self.assertIn("Exactly TWO complete solid-black booties total", txt)
                    self.assertIn("whether inside a bootie or freed from one", txt)
                else:
                    self.assertIn("kept securely fastened throughout", txt)
                self.assertIn("CLOSED solid-black heel counter", txt)
                self.assertIn("SOLID-BLACK vamp", txt)
                self.assertIn("FIVE neatly articulated hosiery-covered toes", txt)
                self.assertIn("deep crimson glossy pedicure", txt)
                self.assertIn("gold ankle chain", txt)
                # Canon face / heart-gaze escalation stays non-explicit.
                self.assertIn("heart-shaped pupils", txt)
                self.assertIn("Japanese gal-game", txt)
                if spec.stage in ("s4", "s5"):
                    self.assertIn("close", spec.pose_sentences.lower())
                if spec.stage == "s5":
                    self.assertIn("bolero eases", spec.pose_sentences)
                    self.assertIn("Peak mature heart-gaze", spec.expression)
                rev = lg.builder_rev(spec)
                if spec.run_id in lg.SENT_FROZEN_RUN_IDS:
                    self.assertEqual(
                        hashlib.sha256(txt.encode("utf-8")).hexdigest(),
                        lg.SENT_FROZEN_SHA256[spec.run_id],
                    )
                if rev == "v2":
                    self.assertIn("#00FF00", spec.pose_sentences)
                    self.assertIn("about 9% below the top edge", spec.pose_sentences)
                    self.assertIn("follow the POSE & CAMERA block directly", txt)
                    self.assertIn("fully enclosing heel", txt)
                    self.assertIn("short central black column ends cleanly inside green", txt)
                elif rev == "v3":
                    self.assertTrue(txt.startswith("TASK: Create one vertical 2:3 isolated finished full-color"))
                    self.assertIn("at least 8% flat pure #00FF00 green on every side", spec.pose_sentences)
                    self.assertIn("short central column ends inside green just below the cushion", txt)
                    self.assertNotIn("fully enclosing heel", txt)
                    self.assertNotIn("living in her stream chair", txt)
                    self.assertNotIn("heated", spec.expression.lower())
                    self.assertLess(len(spec.pose_sentences), 1150)
                elif rev == "v4":
                    self.assertTrue(txt.startswith("TASK: Create one vertical 2:3 isolated finished full-color"))
                    self.assertIn("at least 8% flat pure #00FF00 green on every side", spec.pose_sentences)
                    # Pure both-shins-on-cushion kneel grammar; extended-leg / lip triggers blocked.
                    self.assertIn("both shins folded straight back", spec.pose_sentences)
                    self.assertIsNone(lg.EXTENDED_LEG_TRIGGER_RE.search(spec.pose_sentences), spec.pose_sentences)
                    # User lock: "под платьем вообще - ничего" — bare torso interior + edge-only silicone read.
                    self.assertIn("one continuous bare warm-peach torso surface", txt)
                    self.assertIn("identical in hue, brightness and coral shadow to her bare shoulders and upper thighs", txt)
                    self.assertIn("hairline clear cross-section", txt)
                    self.assertIn("two tiny offset white specular dashes", txt)
                    self.assertIn("drum-smooth", txt)
                    self.assertNotIn("short central column ends inside green", txt)  # v3 contradiction removed
                    self.assertNotIn("fully enclosing heel", txt)
                    self.assertLess(len(spec.pose_sentences), 1300)
                elif rev == "v5":
                    self.assertIn("at least 8% flat pure #00FF00 green on every side", spec.pose_sentences)
                    self.assertIn("both shins folded straight back", spec.pose_sentences)
                    self.assertIsNone(lg.EXTENDED_LEG_TRIGGER_RE.search(spec.pose_sentences), spec.pose_sentences)
                    # User correction: v4 flattened anatomy -> v5 keeps FULL crisp torso lineart under clear film.
                    self.assertIn("FULL crisp adult anime anatomical definition", txt)
                    self.assertIn("distinct lower-rib taper, subtle upper-ab centerline", txt)
                    self.assertIn("every rib, waist, ab and navel line crisp and fully readable through the film", txt)
                    self.assertIn("water-clear translucent colorless silicone", txt)
                    self.assertIn("clear of milky sheets, under-chest bands, garment creases and doubled hem panels", txt)
                    self.assertNotIn("drum-smooth", txt)
                    self.assertNotIn("short central column ends inside green", txt)
                    self.assertLess(len(spec.pose_sentences), 1500)

    def test_s3_is_rear_lookback_and_s4_s5_have_near_lens_or_forward_kneel(self) -> None:
        by_id = {s.run_id: s for s in lg.ACTIVE_SPECS}
        for rid in (818, 819, 825):
            self.assertIn("over her left shoulder", by_id[rid].pose_sentences)
            self.assertIn("kneel", by_id[rid].pose_sentences.lower())
        self.assertIn("toward the close low wide-angle", by_id[820].pose_sentences)
        self.assertIn("leans forward", by_id[821].pose_sentences)
        self.assertIn("down-stage toward lower-right", by_id[826].pose_sentences)
        self.assertIn("finale", by_id[822].pose_sentences)
        self.assertIn("squared boldly", by_id[823].pose_sentences)

    def test_all_twentyseven_pass_heat_lab_zero_warn_unique_and_never_resend_full_pool(self) -> None:
        declined = lc.load_declined_pose_blocks()
        self.assertGreaterEqual(len(declined), 68)
        rep = lg.build_wave(write=False)
        self.assertFalse(rep["offer_options"])
        self.assertTrue(rep["all_passed"])
        pre_w21_shas: set[str] = set()
        all_ledger_shas: set[str] = set()
        for line in (ROOT / "scripts/ecchi_runs.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                pf_name = str(row.get("prompt_file", ""))
                sha = row.get("prompt_sha256")
                if not sha:
                    continue
                all_ledger_shas.add(sha)
                if "_w21_" not in pf_name:
                    pre_w21_shas.add(sha)
        for target_shas in (pre_w21_shas, all_ledger_shas):
            for name in ("wave20c_canon_preflight_ready.json", "wave20d_canon_v2_preflight_ready.json"):
                p = D12 / "qa" / name
                if p.exists():
                    target_shas.update(r["prompt_sha256"] for r in json.loads(p.read_text(encoding="utf-8"))["rows"])
        seen: set[str] = set()
        for r in rep["rows"]:
            with self.subTest(run=r["run_id"]):
                self.assertTrue(r["passed"], r)
                self.assertTrue(r["fresh_unique_vs_ledger"])
                self.assertEqual(r["heat_lab_blocks"], [])
                self.assertEqual(r["heat_lab_warns"], [])
                self.assertEqual(r["negations"], 0)
                self.assertGreaterEqual(r["ecchi_index"], 60.0)
                self.assertGreaterEqual(r["heat_axes"], 5)
                if r["run_id"] in lg.SENT_FROZEN_RUN_IDS:
                    self.assertEqual(r["prompt_sha256"], lg.SENT_FROZEN_SHA256[r["run_id"]])
                    self.assertNotIn(r["prompt_sha256"], pre_w21_shas)
                else:
                    self.assertNotIn(r["prompt_sha256"], all_ledger_shas)
                    self.assertNotIn(r["prompt_sha256"], set(lg.SENT_FROZEN_SHA256.values()))
                self.assertNotIn(r["prompt_sha256"], seen)
                seen.add(r["prompt_sha256"])
                s = r["declined_similarity"]
                self.assertTrue(s["passed"], s)
                self.assertLess(s["max_sequence_ratio"], 0.40)
                self.assertLess(s["max_4gram_jaccard"], 0.28)  # repo never-resend guard: <0.30
                if r["run_id"] not in lg.SENT_FROZEN_RUN_IDS:
                    sf = r["declined_similarity_full_pool"]
                    self.assertTrue(sf["passed"], sf)
                    self.assertLess(sf["max_sequence_ratio"], 0.40)
                    self.assertLess(sf["max_4gram_jaccard"], 0.28)

    def test_written_w21_prompts_match_builder(self) -> None:
        ready = D12 / "qa/wave21_gamedays_preflight_ready.json"
        if not ready.exists():
            self.skipTest("W21 preflight JSON absent in clean checkout")
        rep = json.loads(ready.read_text(encoding="utf-8"))
        self.assertTrue(rep["all_passed"])
        by_run = {r["run_id"]: r for r in rep["rows"]}
        for spec in lg.ACTIVE_SPECS:
            txt = (ROOT / by_run[spec.run_id]["prompt_file"]).read_text(encoding="utf-8")
            self.assertEqual(txt, lg.build_prompt(spec), spec.run_id)
            self.assertEqual(hashlib.sha256(txt.encode("utf-8")).hexdigest(), by_run[spec.run_id]["prompt_sha256"])


if __name__ == "__main__":
    unittest.main()

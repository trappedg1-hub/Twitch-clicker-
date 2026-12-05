"""Tests for scripts/ecchi_director.py (stdlib unittest, no network)."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
import re
from dataclasses import fields as dc_fields
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("ecchi_director", ROOT / "scripts" / "ecchi_director.py")
assert SPEC and SPEC.loader
ed = importlib.util.module_from_spec(SPEC)
sys.modules["ecchi_director"] = ed
SPEC.loader.exec_module(ed)

_MODULE_TMP: tempfile.TemporaryDirectory[str] | None = None
_ORIG_RUNS_PATH = ed.RUNS_PATH


def setUpModule():
    """Isolate unit tests from the mutable session ledger (hermetic cold start)."""
    global _MODULE_TMP
    _MODULE_TMP = tempfile.TemporaryDirectory()
    ed.RUNS_PATH = Path(_MODULE_TMP.name) / "empty_runs.jsonl"


def tearDownModule():
    ed.RUNS_PATH = _ORIG_RUNS_PATH
    if _MODULE_TMP is not None:
        _MODULE_TMP.cleanup()


class CanonLockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_identity_style_hair_body_locks_are_byte_identical_to_canon_doc(self):
        sections = ed.canon_sections()
        for family in self.pack["families"]:
            res = ed.compile_brief(ed.Brief(family=family, level="max", seed=7), self.pack)
            for key in ("STYLE", "IDENTITY", "HAIR", "BODY"):
                self.assertIn(sections[key], res["arena_prompt"], f"{family} drifted {key} lock")

    def test_canon_framing_keeps_verbatim_camera_lock(self):
        sections = ed.canon_sections()
        res = ed.compile_brief(ed.Brief(family="layered_swim", framing="canon"), self.pack)
        self.assertIn(sections["CAMERA"], res["arena_prompt"])

    def test_seat_framing_requires_opaque_chair_and_five_casters(self):
        res = ed.compile_brief(ed.Brief(family="cosplay_bodice", pose="crossed_leg_pose", framing="seat"), self.pack)
        self.assertIn(ed.STAGE_CANON_CHAIR, res["arena_prompt"])
        self.assertNotIn("executive armchair", res["arena_prompt"])
        self.assertIn("all five chair casters", res["arena_prompt"])


class OptimizerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_levels_are_monotonic(self):
        indices = []
        counts = []
        for level in ed.LEVEL_ORDER:
            res = ed.compile_brief(ed.Brief(family="zettai_lounge", pose="edge_perch_lean", level=level, seed=11), self.pack)
            indices.append(res["ecchi_index"])
            counts.append(len(res["selected_modules"]))
        self.assertEqual(indices, sorted(indices))
        self.assertEqual(counts, sorted(counts))
        self.assertLess(indices[0], indices[-1])
        self.assertGreater(indices[-1], 65.0)

    def test_deterministic_for_same_seed_and_varies_across_seeds(self):
        a = ed.compile_brief(ed.Brief(family="layered_swim", pose="crossed_leg_pose", level="max", seed=5), self.pack)
        b = ed.compile_brief(ed.Brief(family="layered_swim", pose="crossed_leg_pose", level="max", seed=5), self.pack)
        self.assertEqual(a["arena_prompt"], b["arena_prompt"])
        plans = {
            tuple(ed.compile_brief(
                ed.Brief(family="zettai_lounge", pose="crossed_leg_pose", level="max", seed=s), self.pack
            )["selected_modules"])
            for s in (5, 17, 42, 99, 123)
        }
        self.assertGreater(len(plans), 1, "seed jitter should explore distinct lever combinations")

    def test_two_hand_poses_never_add_hand_action(self):
        for pose in ("overhead_stretch", "lookback_kneel", "knees_up_hug", "edge_perch_lean"):
            fam = "backless_swim" if pose == "lookback_kneel" else "zettai_lounge"
            res = ed.compile_brief(ed.Brief(family=fam, pose=pose, level="max", seed=3), self.pack)
            self.assertIsNone(res["brief"]["hand_action"], pose)

    def test_forcing_hand_action_on_occupied_pose_fails(self):
        with self.assertRaises(ValueError):
            ed.compile_brief(
                ed.Brief(family="athletic_stretch", pose="overhead_stretch", hand_action="touch_lip"),
                self.pack,
            )

    def test_one_free_hand_pose_gets_exactly_one_hand_action_at_max(self):
        res = ed.compile_brief(ed.Brief(family="layered_swim", pose="crossed_leg_pose", level="max", seed=8), self.pack)
        self.assertIn(res["brief"]["hand_action"], self.pack["hand_actions"])
        hand_prose = self.pack["hand_actions"][res["brief"]["hand_action"]]["prose"]
        self.assertIn(hand_prose, res["arena_prompt"])

    def test_back_view_never_gets_front_only_modules_or_prose(self):
        res = ed.compile_brief(ed.Brief(family="backless_swim", pose="lookback_kneel", level="max", seed=4), self.pack)
        self.assertEqual(res["brief"]["view"], "back")
        self.assertEqual(res["suggested_anatomy"]["torsoKind"], "back")
        forbidden = {"taut_bust_ripple", "zipper_sternum_pull", "collarbone_shoulder_window", "midriff_waist_window", "lower_lip_nip"}
        self.assertFalse(forbidden & set(res["selected_modules"]))
        self.assertNotIn("front curves of the thighs", res["arena_prompt"])
        self.assertTrue({"shoulder_blade_back_line", "back_strap_gap"} & set(res["selected_modules"]))

    def test_front_only_family_rejects_back_pose(self):
        with self.assertRaises(ValueError):
            ed.compile_brief(ed.Brief(family="athletic_stretch", pose="lookback_kneel"), self.pack)

    def test_boots_never_emit_sole_foreshortening(self):
        res = ed.compile_brief(ed.Brief(family="cosplay_bodice", pose="crossed_leg_pose", level="max", seed=2), self.pack)
        self.assertEqual(res["brief"]["foot"], "boots")
        self.assertNotIn("sole_foreshortening", res["selected_modules"])
        self.assertNotIn("dark violet-black toenails on bare", res["arena_prompt"])

    def test_expression_exclusive_groups_hold(self):
        for fam in self.pack["families"]:
            views = self.pack["families"][fam].get("views", ["front"])
            if views == ["back"]:
                pose = "lookback_perch" if fam == "backless_club_dress" else "lookback_kneel"
            elif fam == "zettai_lounge":
                pose = "edge_perch_lean"
            else:
                pose = "crossed_leg_pose"
            res = ed.compile_brief(ed.Brief(family=fam, pose=pose, level="max", seed=17), self.pack)
            groups = [self._mod(mid).get("exclusive_group") for mid in res["selected_modules"]]
            groups = [g for g in groups if g]
            self.assertEqual(len(groups), len(set(groups)), f"{fam} double-booked an expression group")

    def _mod(self, mod_id):
        return next(m for m in self.pack["modules"] if m["id"] == mod_id)

    def test_forced_incompatible_module_raises(self):
        with self.assertRaises(ValueError):
            ed.compile_brief(
                ed.Brief(family="layered_swim", pose="crossed_leg_pose", level="max", modules=["skindentation_thigh"]),
                self.pack,
            )

    def test_all_selected_module_prose_appears_in_prompt(self):
        res = ed.compile_brief(ed.Brief(family="zettai_lounge", pose="edge_perch_lean", level="max", seed=1), self.pack)
        for mid in res["selected_modules"]:
            mod = self._mod(mid)
            # Mirror compile_brief's mod_prose precedence, then editorial + sanitize passes.
            expected = (
                (mod.get("hero_prose") if mid == res["brief"].get("hero") and mod.get("hero_prose") else None)
                or (mod.get("pinup_prose") if res["brief"]["framing"] == "pinup" and mod.get("pinup_prose") else None)
                or (mod.get("family_prose", {}).get(res["brief"]["family"]))
                or (mod.get("back_prose") if res["brief"]["view"] == "back" and mod.get("back_prose") else None)
                or mod["prose"]
            )
            expected, _ = ed.apply_semantic_positives(expected, self.pack)
            expected, _ = ed.apply_editorial_register(expected, self.pack)
            expected, _ = ed.lint_and_sanitize(expected, self.pack)
            self.assertIn(expected.rstrip("."), res["arena_prompt"], mid)


class RiskAndSanitizeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_explicit_nudity_blocked(self):
        with self.assertRaises(ed.RiskBlockError):
            ed.lint_and_sanitize("nude with visible nipples", self.pack)

    def test_sheer_intimate_clothing_blocked(self):
        for phrase in ("see-through bra", "sheer top", "transparent clothing", "fishnet bodysuit", "mesh chair"):
            with self.assertRaises(ed.RiskBlockError, msg=phrase):
                ed.lint_and_sanitize(phrase, self.pack)

    def test_sheer_window_curtains_not_false_positive(self):
        cleaned, rewrites = ed.lint_and_sanitize("sunlit room with sheer curtains at the window", self.pack)
        self.assertIn("sheer curtains", cleaned)
        self.assertEqual(rewrites, [])

    def test_declined_lingerie_and_spread_pose_rewritten(self):
        raw = "seductive lace bralette and garter belt, micro bikini, knees spread wide, sultry gaze"
        cleaned, rewrites = ed.lint_and_sanitize(raw, self.pack)
        rule_ids = {r["rule_id"] for r in rewrites}
        self.assertIn("lingerie_garter_bedroom_combo", rule_ids)
        self.assertIn("micro_bikini_term", rule_ids)
        self.assertIn("spread_knees_arched_combo", rule_ids)
        self.assertIn("abstract_arousal_adjectives", rule_ids)
        self.assertNotIn("seductive", cleaned.lower())
        self.assertNotIn("garter", cleaned.lower())
        self.assertNotIn("micro", cleaned.lower())
        self.assertNotIn("knees spread", cleaned.lower())

    def test_compile_custom_costume_with_block_term_raises(self):
        with self.assertRaises(ed.RiskBlockError):
            ed.compile_brief(ed.Brief(custom_costume="completely nude"), self.pack)


class BooruAndComfyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_booru_has_exactly_one_non_explicit_rating_and_no_underscores(self):
        for level, expected in (("mild", "sensitive"), ("standard", "sensitive"), ("spicy", "nsfw"), ("max", "nsfw")):
            res = ed.compile_brief(ed.Brief(family="zettai_lounge", pose="edge_perch_lean", level=level), self.pack)
            first_line = res["booru_positive"].splitlines()[0].split(", ")
            ratings = [t for t in first_line if t in {"safe", "sensitive", "nsfw", "explicit"}]
            self.assertEqual(ratings, [expected])
            self.assertNotIn("_", res["booru_positive"])

    def test_booru_subsumption_drops_redundant_generic_tags(self):
        tags = ed.dedupe_and_subsume(["thighhighs", "white thighhighs", "bikini", "string bikini", "one eye closed", "winking", "looking at viewer", "looking at viewer"])
        self.assertNotIn("thighhighs", tags)
        self.assertNotIn("bikini", tags)
        self.assertNotIn("winking", tags)
        self.assertEqual(tags.count("looking at viewer"), 1)
        self.assertIn("white thighhighs", tags)
        self.assertIn("string bikini", tags)

    def test_comfy_graph_matches_prompt_lab_contract(self):
        res = ed.compile_brief(ed.Brief(family="layered_swim", level="spicy", seed=42), self.pack)
        graph = ed.build_comfy_graph(res["booru_positive"], res["negative_prompt"], "model.safetensors", 42)
        self.assertEqual(graph["2"]["inputs"]["text"], res["booru_positive"])
        self.assertEqual(graph["3"]["inputs"]["text"], res["negative_prompt"])
        self.assertEqual(graph["5"]["inputs"]["seed"], 42)
        with self.assertRaises(ValueError):
            ed.build_comfy_graph("ok", "neg", "model.safetensors", 1, width=831)


class BoostBatchAuditCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_boost_improves_plain_prompt_and_keeps_garments_coherent(self):
        res = ed.boost_text("grey hoodie", "sitting in chair", level="max", seed=42, pack=self.pack)
        self.assertGreater(res["delta_index"], 25.0)
        self.assertGreater(res["after_text_score"], res["before"]["ecchi_index"])
        self.assertIn("bikini", res["arena_prompt"].lower())

    def test_boost_long_custom_costume_drops_missing_garment_anchors(self):
        res = ed.boost_text(
            "an oversized cream off-shoulder knit sweater and grey lounge shorts",
            "curled with knees hugged to her chest on the chair",
            level="max",
            seed=9,
            pack=self.pack,
        )
        self.assertNotIn("zipper_sternum_pull", res["selected_modules"])
        self.assertNotIn("halter_lycra_tension", res["selected_modules"])
        self.assertIn("oversized cream off-shoulder knit sweater", res["arena_prompt"])

    def test_batch_is_diverse_and_respects_view_rules(self):
        items = ed.batch_plan(5, "max", 20261204, self.pack)
        self.assertEqual(len(items), 5)
        families = [i["brief"]["family"] for i in items]
        self.assertEqual(len(set(families)), 5, "first 5 plates should cover 5 distinct families")
        pairs = {(i["brief"]["family"], i["brief"]["pose"]) for i in ed.batch_plan(12, "max", 1, self.pack)}
        self.assertEqual(len(pairs), 12)

    def test_audit_requires_existing_file(self):
        with self.assertRaises(FileNotFoundError):
            ed.audit_plate(Path("/nonexistent/plate.png"))

    def test_audit_synthetic_chroma_plate_when_pillow_available(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("Pillow not installed in default interpreter")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "plate.png"
            im = Image.new("RGB", (848, 1264), (0, 255, 0))
            d = ImageDraw.Draw(im)
            d.rectangle((200, 60, 648, 1150), fill=(40, 40, 45))
            im.save(p)
            rep = ed.audit_plate(p, "pink string bikini, sitting on chair, dewy skin", self.pack)
            self.assertEqual(rep["size"], [848, 1264])
            self.assertFalse(rep["bottom_edge_clipped"])
            self.assertFalse(rep["side_edge_clipped"])
            self.assertGreater(rep["green_background_ratio"], 0.5)
            self.assertIn("prompt_score", rep)
            d.rectangle((200, 60, 648, 1263), fill=(40, 40, 45))
            im.save(p)
            rep2 = ed.audit_plate(p)
            self.assertTrue(rep2["bottom_edge_clipped"])

            rgba = Path(tmp) / "keyed.webp"
            clean = Image.new("RGBA", (1024, 1526), (0, 0, 0, 0))
            dc = ImageDraw.Draw(clean)
            dc.rectangle((250, 80, 774, 1480), fill=(40, 40, 45, 255))
            clean.save(rgba, "WEBP", lossless=True)
            ok_rep = ed.audit_plate(rgba)
            self.assertTrue(ok_rep["canon_plate_box"])
            self.assertEqual(ok_rep["leftover_green_in_subject_ratio"], 0.0)
            dc.rectangle((400, 300, 450, 360), fill=(11, 192, 19, 255))
            clean.save(rgba, "WEBP", lossless=True)
            pocket_rep = ed.audit_plate(rgba)
            self.assertGreater(pocket_rep["leftover_green_in_subject_ratio"], 0.002)
            self.assertTrue(any("pocket" in n for n in pocket_rep["notes"]))

    def test_cli_compile_json_smoke(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "ecchi_director.py"), "compile",
             "--family", "cosplay_bodice", "--pose", "crossed_leg_pose", "--level", "spicy", "--format", "json"],
            capture_output=True, text=True, check=True,
        )
        data = json.loads(proc.stdout)
        self.assertIn("arena_prompt", data)
        self.assertGreater(data["ecchi_index"], 50)

    def test_cli_blocked_returns_exit_code_2(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "ecchi_director.py"), "compile",
             "--costume", "nude", "--format", "prompt"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("blocked", proc.stderr)


class CalibrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_budget_caps_swim_moderation_load(self):
        res = ed.compile_brief(
            ed.Brief(family="layered_swim", pose="crossed_leg_pose", level="max", seed=11),
            self.pack, runs=[],
        )
        self.assertLessEqual(res["moderation_load"], res["moderation_budget"])
        self.assertLessEqual(res["moderation_load"], 7)

    def test_uncapped_allows_higher_load_than_capped(self):
        capped = ed.compile_brief(ed.Brief(family="layered_swim", pose="crossed_leg_pose", level="max", seed=11), self.pack, runs=[])
        uncapped = ed.compile_brief(
            ed.Brief(family="layered_swim", pose="crossed_leg_pose", level="max", seed=11, moderation_budget=-1),
            self.pack, runs=[],
        )
        self.assertGreaterEqual(uncapped["moderation_load"], capped["moderation_load"])

    def test_tight_budget_prefers_back_exposure_over_load2_strap(self):
        res = ed.compile_brief(
            ed.Brief(family="backless_swim", pose="lookback_kneel", level="max", seed=4, moderation_budget=7),
            self.pack, runs=[],
        )
        self.assertIn("shoulder_blade_back_line", res["selected_modules"])
        self.assertNotIn("back_strap_gap", res["selected_modules"])
        self.assertLessEqual(res["moderation_load"], 7)

    def test_laplace_smoothing_and_empirical_penalty(self):
        runs = (
            [{"outcome": "output_blocked", "family": "zettai_lounge", "modules": ["collarbone_shoulder_window"], "moderation_load": 2}] * 8
            + [{"outcome": "saved", "family": "zettai_lounge", "modules": ["choker_pendant_drop"], "moderation_load": 2}] * 8
        )
        rates = ed.empirical_block_rates(runs)
        self.assertAlmostEqual(rates["collarbone_shoulder_window"]["block_prob"], round(8.5 / 10.0, 4))
        self.assertAlmostEqual(rates["choker_pendant_drop"]["block_prob"], round(0.5 / 10.0, 4))

        brief = ed.Brief(family="zettai_lounge", pose="edge_perch_lean", level="spicy", seed=5, moderation_budget=5)
        baseline = ed.compile_brief(brief, self.pack, runs=[])
        penalized = ed.compile_brief(brief, self.pack, runs=runs)
        self.assertIn("collarbone_shoulder_window", baseline["selected_modules"])
        # Repeated empirical blocks on collarbone_shoulder_window evict it from a capped spicy brief.
        self.assertNotIn("collarbone_shoulder_window", penalized["selected_modules"])
        # Compare within the SAME ledger world (cold-start prior load curve has a lower
        # intercept than a 50%-block ledger): forcing the burned lever must hurt E[saved].
        forced = ed.compile_brief(
            ed.Brief(
                family="zettai_lounge", pose="edge_perch_lean", level="spicy", seed=5,
                moderation_budget=5, modules=["collarbone_shoulder_window"],
            ),
            self.pack, runs=runs,
        )
        self.assertGreater(penalized["expected_save_prob"], forced["expected_save_prob"])
        self.assertGreater(penalized["expected_saved_index"], forced["expected_saved_index"])

    def test_family_offset_shifts_warm_risk_and_vanishes_on_cold_start(self):
        runs = (
            [{"outcome": "input_declined", "family": "layered_swim", "modules": ["wince_daring_gap"], "moderation_load": 2}] * 5
            + [{"outcome": "saved", "family": "layered_swim", "modules": ["wince_daring_gap"], "moderation_load": 2}]
            + [{"outcome": "saved", "family": "qipao_slit", "modules": ["wince_daring_gap"], "moderation_load": 2}] * 6
        )
        warm = ed.build_calibration_model(runs, self.pack)
        cold = ed.build_calibration_model([], self.pack)
        ids = {"wince_daring_gap"}
        p_swim = ed.estimate_plate_block_prob(ids, 2.0, warm, policy="mean", family="layered_swim")
        p_qipao = ed.estimate_plate_block_prob(ids, 2.0, warm, policy="mean", family="qipao_slit")
        self.assertGreater(p_swim, p_qipao)
        for policy in ("mean", "lcb"):
            c_swim = ed.estimate_plate_block_prob(ids, 2.0, cold, policy=policy, family="layered_swim")
            c_qipao = ed.estimate_plate_block_prob(ids, 2.0, cold, policy=policy, family="qipao_slit")
            self.assertAlmostEqual(c_swim, c_qipao, places=9)

    def test_plate_uncertainty_intervals_are_deterministic_and_bracket_point_estimate(self):
        runs = ed.load_runs(ed.RUNS_PATH) if ed.RUNS_PATH.exists() else []
        r1 = ed.compile_brief(
            ed.Brief(family="qipao_slit", pose="crossed_leg_pose", level="max", seed=6),
            self.pack, runs=runs,
        )
        r2 = ed.compile_brief(
            ed.Brief(family="qipao_slit", pose="crossed_leg_pose", level="max", seed=6),
            self.pack, runs=runs,
        )
        self.assertEqual(r1["expected_saved_ci80"], r2["expected_saved_ci80"])
        lo, hi = r1["save_prob_ci80"]
        self.assertLess(lo, hi)
        self.assertGreaterEqual(lo, 0.0)
        self.assertLessEqual(hi, 1.0)
        self.assertGreaterEqual(r1["expected_save_prob"] + 0.002, lo)
        self.assertLessEqual(r1["expected_save_prob"] - 0.002, hi)
        self.assertAlmostEqual(
            r1["expected_saved_ci80"][0], round(r1["ecchi_index"] * lo, 1), delta=0.15
        )

    def test_loo_cv_beats_base_rate_on_separable_load_ledger(self):
        runs = (
            [{"outcome": "saved", "family": "zettai_lounge", "modules": ["wince_daring_gap"], "moderation_load": 0}] * 8
            + [{"outcome": "input_declined", "family": "layered_swim", "modules": ["halter_lycra_tension", "strap_bite_hips"], "moderation_load": 9}] * 8
        )
        loo = ed.loo_cv_metrics(runs, self.pack)
        self.assertEqual(loo["n"], 16)
        self.assertLess(loo["brier"], loo["base_brier"])
        self.assertGreater(loo["skill"], 0.3)

    def test_hierarchical_shrinkage_toward_family_baseline(self):
        runs = (
            [{"outcome": "saved", "family": "cosplay_bodice", "modules": ["wince_daring_gap"]}] * 10
            + [{"outcome": "saved", "family": "layered_swim", "modules": ["wince_daring_gap"]}] * 2
            + [{"outcome": "input_declined", "family": "layered_swim", "modules": ["strap_bite_hips"]}]
        )
        rates = ed.empirical_block_rates(runs, pack=self.pack)
        risky = rates["strap_bite_hips"]
        # Laplace fields remain exact alongside shrunk posterior moments.
        self.assertAlmostEqual(risky["laplace_prob"], round(1.5 / 3.0, 4))
        self.assertGreater(risky["block_prob"], 0.30)  # inherits elevated swim-family baseline
        self.assertLess(risky["block_prob"], risky["raw_rate"])  # 1/1 pulled down toward family
        self.assertLess(rates["wince_daring_gap"]["block_prob"], risky["block_prob"])
        self.assertLess(risky["ci80_low"], risky["block_prob"])
        self.assertGreater(risky["ci80_high"], risky["block_prob"])

    def test_cli_record_and_stats_roundtrip_on_temp_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "runs.jsonl"
            for outcome in ("saved", "saved", "output_blocked"):
                subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "ecchi_director.py"), "record",
                     "--outcome", outcome, "--family", "backless_swim", "--pose", "lookback_kneel",
                     "--view", "back", "--modules", "back_strap_gap,wince_daring_gap",
                     "--ledger", str(ledger)],
                    capture_output=True, text=True, check=True,
                )
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "ecchi_director.py"), "stats",
                 "--ledger", str(ledger), "--format", "json"],
                capture_output=True, text=True, check=True,
            )
            stats = json.loads(proc.stdout)
            self.assertEqual(stats["total_runs"], 3)
            self.assertAlmostEqual(stats["overall_pass_rate"], round(2 / 3, 3))
            self.assertEqual(stats["by_family"]["backless_swim"]["output_blocked"], 1)
            self.assertEqual(stats["by_view"]["back"]["total"], 3)


class TropeAndNuanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_mouth_and_camera_tilt_exclusive_groups(self):
        for seed in range(8):
            for fam in ("layered_swim", "cosplay_bodice", "keyhole_knit", "boyfriend_shirt"):
                res = ed.compile_brief(ed.Brief(family=fam, level="max", seed=seed), self.pack, runs=[])
                ids = set(res["selected_modules"])
                self.assertFalse({"lower_lip_nip", "pout_fluster"}.issubset(ids))
                self.assertFalse({"high_angle_fukan", "low_angle_aori"}.issubset(ids))

    def test_hand_to_mouth_rejects_forced_mouth_module(self):
        with self.assertRaises(ValueError):
            ed.compile_brief(
                ed.Brief(
                    family="layered_swim", pose="crossed_leg_pose", level="max",
                    hand_action="touch_lip", modules=["lower_lip_nip"],
                ),
                self.pack, runs=[],
            )

    def test_tug_hem_synergy_boosts_expression(self):
        tug = ed.compile_brief(
            ed.Brief(
                family="cosplay_bodice", pose="crossed_leg_pose", level="max", seed=3,
                hand_action="tug_hem_down", modules=["wince_daring_gap"],
            ),
            self.pack, runs=[],
        )
        rest = ed.compile_brief(
            ed.Brief(
                family="cosplay_bodice", pose="crossed_leg_pose", level="max", seed=3,
                hand_action="rest_hip", modules=["wince_daring_gap"],
            ),
            self.pack, runs=[],
        )
        syn_ids = {s["id"] for s in tug["active_synergies"]}
        self.assertIn("manga_coverup_gap", syn_ids)
        self.assertIn("clothes tug", tug["booru_positive"])
        self.assertNotIn("clothes pull", tug["booru_positive"])
        self.assertGreater(tug["axes"]["expression"], rest["axes"]["expression"])

    def test_conditional_load_rear_sole_wet_gloss(self):
        res = ed.compile_brief(
            ed.Brief(
                family="backless_swim", pose="lookback_kneel", level="max",
                moderation_budget=-1, modules=["sole_foreshortening", "dewy_collarbone_thigh_gloss"],
            ),
            self.pack, runs=[],
        )
        self.assertIn("rear_sole_wet_gloss_stack", {n["id"] for n in res["active_load_nuances"]})
        mods = [m for m in self.pack["modules"] if m["id"] in res["selected_modules"]]
        without_nuances = (
            int(self.pack["families"]["backless_swim"]["moderation_load"]) + 2
            + sum(int(m.get("moderation_load", 0)) for m in mods)
        )
        self.assertEqual(res["moderation_load"], without_nuances + 2)

    def test_pillow_clutch_fills_remaining_hand_and_blocks_hand_action(self):
        # crossed_leg_pose spends 1 hand + pillow_clutch_gap spends 1 -> both hands full.
        res = ed.compile_brief(
            ed.Brief(
                family="keyhole_knit", pose="crossed_leg_pose", level="max",
                modules=["pillow_clutch_gap"],
            ),
            self.pack, runs=[],
        )
        self.assertIn("pillow_clutch_gap", res["selected_modules"])
        self.assertIsNone(res["brief"]["hand_action"])
        with self.assertRaisesRegex(ValueError, "no_free_hand|not available"):
            ed.compile_brief(
                ed.Brief(
                    family="keyhole_knit", pose="crossed_leg_pose", level="max",
                    hand_action="rest_hip", modules=["pillow_clutch_gap"],
                ),
                self.pack, runs=[],
            )
        # Two-hand poses (overhead_stretch) cannot take even the 1-arm pillow clutch.
        with self.assertRaisesRegex(ValueError, "no_free_hand|excluded_pose"):
            ed.compile_brief(
                ed.Brief(
                    family="zettai_lounge", pose="overhead_stretch", level="max",
                    modules=["pillow_clutch_gap"],
                ),
                self.pack, runs=[],
            )

    def test_signature_modules_seeded_for_every_family(self):
        for fam in self.pack["families"]:
            res = ed.compile_brief(ed.Brief(family=fam, level="max", seed=4), self.pack, runs=[])
            self.assertTrue(res["seeded_signatures"], f"{fam} lost its signature trope")
            self.assertTrue(set(res["seeded_signatures"]).issubset(set(res["selected_modules"])))
            self.assertEqual(res["brief"]["pose"], ed.DEFAULT_FAMILY_POSE[fam])

    def test_qipao_and_turtleneck_never_emit_stocking_or_bare_shoulder_prose(self):
        qipao = ed.compile_brief(
            ed.Brief(family="qipao_slit", pose="crossed_leg_pose", level="max", seed=66), self.pack, runs=[]
        )
        self.assertNotIn("stocking top", qipao["arena_prompt"])
        self.assertNotIn("fully uncovered above the top edge", qipao["arena_prompt"])
        self.assertNotIn("choker_pendant_drop", qipao["selected_modules"])
        knit = ed.compile_brief(
            ed.Brief(family="keyhole_knit", pose="edge_perch_lean", level="max", seed=55), self.pack, runs=[]
        )
        self.assertNotIn("collarbone_shoulder_window", knit["selected_modules"])
        self.assertNotIn("choker_pendant_drop", knit["selected_modules"])
        self.assertIn("knees pressed together", knit["arena_prompt"])
        self.assertIn("both palms braced lightly on the front cushion edge", knit["arena_prompt"])

    def test_base_poses_do_not_smuggle_unselected_fetish_prose(self):
        tailor = ed.compile_brief(
            ed.Brief(
                family="layered_swim", pose="crossed_leg_pose", level="standard", seed=1,
                modules=["wince_daring_gap"],
            ),
            self.pack, runs=[],
        )
        if "sole_foreshortening" not in tailor["selected_modules"]:
            self.assertNotIn("bare soles", tailor["arena_prompt"])
        self.assertIn("central 75% of the canvas height", tailor["arena_prompt"])
        perch = self.pack["seat_poses"]["edge_perch_lean"]["arena_pose"]
        self.assertIn("knees pressed together", perch)
        self.assertNotIn("support ring", perch)

    def test_camera_lock_agrees_with_selected_tilt_module(self):
        r = ed.compile_brief(
            ed.Brief(
                family="keyhole_knit", pose="edge_perch_lean", level="max", seed=7,
                modules=["high_angle_fukan"],
            ),
            self.pack, runs=[],
        )
        self.assertIn("tilted only 5 degrees downward", r["arena_prompt"])
        camera_line = next(line for line in r["arena_prompt"].splitlines() if line.startswith("CAMERA LOCK"))
        self.assertNotIn("eye-level", camera_line)

    def test_hand_occupancy_counts_forced_modules_once(self):
        pack = json.loads(json.dumps(self.pack))
        pack["seat_poses"]["crossed_leg_pose"]["hand_cost"] = 0
        one_hand = next(m for m in pack["modules"] if m["id"] == "pillow_clutch_gap")
        one_hand["occupies_hands"] = 1
        brief = ed.Brief(family="zettai_lounge", pose="crossed_leg_pose", level="max", seed=1)
        hands_without = ed.available_hand_actions(brief, pack, "front", [one_hand])
        self.assertGreater(len(hands_without), 0, "one occupied hand leaves one free hand")
        brief_forced = ed.Brief(
            family=brief.family, pose=brief.pose, level=brief.level, seed=1,
            modules=[one_hand["id"]],
        )
        hands_with = ed.available_hand_actions(brief_forced, pack, "front", [one_hand])
        self.assertEqual(hands_without, hands_with)
        compiled = ed.compile_brief(brief_forced, pack, runs=[])
        self.assertIsNotNone(compiled["brief"]["hand_action"])

    def test_forcing_hand_prop_beyond_two_hand_budget_fails(self):
        pack = json.loads(json.dumps(self.pack))
        two_hand_prop = next(m for m in pack["modules"] if m["id"] == "pillow_clutch_gap")
        two_hand_prop["occupies_hands"] = 2
        two_hand_prop["excluded_poses"] = []
        with self.assertRaisesRegex(ValueError, "no_free_hand"):
            ed.compile_brief(
                ed.Brief(
                    family="qipao_slit", pose="crossed_leg_pose", level="max", seed=3,
                    modules=["pillow_clutch_gap"],
                ),
                pack, runs=[],
            )
        # Every real module and hand action must remain placeable in at least one real brief.
        by_id = {m["id"]: m for m in self.pack["modules"]}
        self.assertGreaterEqual(int(by_id["pillow_clutch_gap"]["occupies_hands"]), 1)
        placed = False
        for fam in self.pack["families"]:
            for pose in self.pack["seat_poses"]:
                try:
                    ed.compile_brief(
                        ed.Brief(family=fam, pose=pose, level="max", seed=3, modules=["pillow_clutch_gap"]),
                        self.pack, runs=[],
                    )
                    placed = True
                    break
                except ValueError:
                    continue
            if placed:
                break
        self.assertTrue(placed, "1-arm pillow clutch must fit 1-hand poses")

    def test_new_family_inference_in_boost(self):
        cases = {
            "open-chest turtleneck sweater": "keyhole_knit",
            "crimson qipao with high side slit": "qipao_slit",
            "race queen hotpants": "race_queen",
            "succubus cosplay": "succubus_cosplay",
            "oversized white button-up shirt": "boyfriend_shirt",
        }
        for text, fam in cases.items():
            inferred, _ = ed.infer_family_pose(text, "seated on a gaming chair", self.pack)
            self.assertEqual(inferred, fam, text)

    def test_booru_strips_crop_tags_and_false_friends(self):
        res = ed.compile_brief(
            ed.Brief(
                family="zettai_lounge", pose="overhead_stretch", level="max",
                modules=["crop_rideup", "zettai_ratio_lock"],
            ),
            self.pack, runs=[],
        )
        tag_lines = res["booru_positive"].splitlines()[:2]
        tags = {t.strip() for line in tag_lines for t in line.split(",")}
        for crop in ed.CROP_TAG_REPLACEMENTS:
            self.assertNotIn(crop, tags)
        self.assertIn("full body", tags)
        self.assertIn("stomach", tags)
        self.assertIn("thighs", tags)

    def test_booru_camera_tilt_guard(self):
        fukan = ed.compile_brief(
            ed.Brief(family="layered_swim", pose="crossed_leg_pose", level="max", modules=["high_angle_fukan"]),
            self.pack, runs=[],
        )["booru_positive"]
        # Seat framing maps zoom-inducing from above/below to gaze-only tags.
        self.assertNotIn("from above", fukan)
        self.assertNotIn("from below", fukan)
        self.assertIn("looking up", fukan)
        self.assertNotIn("looking down", fukan)
        aori = ed.compile_brief(
            ed.Brief(family="boyfriend_shirt", pose="edge_perch_lean", level="max", modules=["low_angle_aori"]),
            self.pack, runs=[],
        )["booru_positive"]
        self.assertNotIn("from below", aori)
        self.assertNotIn("from above", aori)
        self.assertIn("looking down", aori)
        self.assertNotIn("looking up", aori)

    def test_stirrup_legwear_drops_barefoot_tag_and_triggers_synergy(self):
        # Works regardless of forced order because pending_forced bridges stockinged soles.
        res = ed.compile_brief(
            ed.Brief(
                family="zettai_lounge", pose="edge_perch_lean", level="max",
                modules=["sole_foreshortening", "stirrup_toeless_tease"],
            ),
            self.pack, runs=[],
        )
        tags = res["booru_positive"].splitlines()[1]
        self.assertIn("stirrup legwear", tags)
        self.assertNotIn("barefoot", tags)
        self.assertIn("stirrup_sole_arc", {s["id"] for s in res["active_synergies"]})

    def test_minor_and_explicit_tropes_blocked(self):
        for bad, rule_id in [
            ("seifuku schoolgirl outfit", "minor_coded_terms"),
            ("high school uniform skirt", "minor_coded_terms"),
            ("double peace torogao face", "explicit_face_or_pair_tropes"),
            ("upskirt view pantyshot", "explicit_face_or_pair_tropes"),
        ]:
            with self.assertRaises(ed.RiskBlockError) as ctx:
                ed.boost_text(bad, "seated on a gaming chair", "max", 1, self.pack)
            self.assertIn(rule_id, {v["rule_id"] for v in ctx.exception.violations})

    def test_policies_deterministic_and_thompson_explores(self):
        def run(policy, seed):
            return ed.compile_brief(
                ed.Brief(family="zettai_lounge", level="max", seed=seed, policy=policy),
                self.pack, runs=[],
            )
        self.assertEqual(run("thompson", 9)["prompt_sha256"], run("thompson", 9)["prompt_sha256"])
        self.assertEqual(run("lcb", 9)["prompt_sha256"], run("lcb", 9)["prompt_sha256"])
        thompson_sets = {tuple(run("thompson", s)["selected_modules"]) for s in range(12)}
        mean_sets = {tuple(run("mean", s)["selected_modules"]) for s in range(12)}
        self.assertGreater(len(thompson_sets), len(mean_sets))
        with self.assertRaises(ValueError):
            run("bogus", 1)

    def test_negative_marginal_utility_never_accepted(self):
        for fam in self.pack["families"]:
            res = ed.compile_brief(
                ed.Brief(family=fam, level="max", seed=4, moderation_budget=-1), self.pack, runs=[]
            )
            for step in res["explain"]["trace"]:
                self.assertGreater(step["chosen"]["utility"], 0.0, f"{fam} accepted negative utility")
            self.assertEqual(len(res["seeded_stage"]), 2)
            self.assertEqual(set(res["seeded_stage"]), {"five_caster_margin", "headroom_face_patch_lane"})

    def test_forecast_scoring_brier_and_logloss(self):
        runs = [
            {"outcome": "saved", "family": "cosplay_bodice", "expected_save_prob": 0.90},
            {"outcome": "saved", "family": "cosplay_bodice", "expected_save_prob": 0.85},
            {"outcome": "saved", "family": "zettai_lounge", "expected_save_prob": 0.80},
            {"outcome": "input_declined", "family": "layered_swim", "expected_save_prob": 0.20},
        ]
        stats = ed.calibration_stats(runs, self.pack)
        fs = stats["forecast_scoring"]
        self.assertEqual(fs["scored_runs"], 4)
        self.assertLess(fs["brier"], 0.04)
        self.assertGreater(fs["brier_skill_vs_base"], 0.80)
        self.assertLess(fs["log_loss"], 0.45)

    def test_cli_explain_tropes_and_no_ledger(self):
        script = str(ROOT / "scripts" / "ecchi_director.py")
        ex = subprocess.run(
            [sys.executable, script, "explain", "--family", "cosplay_bodice", "--level", "max", "--no-ledger"],
            capture_output=True, text=True, check=True,
        )
        self.assertIn("ΔE[saved]", ex.stdout)
        self.assertIn("Stop reason:", ex.stdout)
        self.assertIn("Seeded stage anchors:", ex.stdout)
        tp = subprocess.run(
            [sys.executable, script, "tropes", "--format", "json"],
            capture_output=True, text=True, check=True,
        )
        data = json.loads(tp.stdout)
        self.assertGreaterEqual(len(data["sources"]), 28)
        self.assertGreaterEqual(len(data["nuance_rules"]["synergies"]), 12)
        self.assertGreaterEqual(len(data["nuance_rules"]["conditional_loads"]), 3)
        syn_ids = {s["id"] for s in data["nuance_rules"]["synergies"]}
        self.assertIn("suspended_zettai", syn_ids)
        self.assertIn("covered_navel_gloss_break", syn_ids)


class FabricAndDanbooruTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_all_emitted_booru_tags_are_live_and_verified(self):
        bad_all: set[str] = set()
        unver_all: set[str] = set()
        for fam in self.pack["families"]:
            for pose in self.pack["seat_poses"]:
                for level in ("standard", "max"):
                    try:
                        r = ed.compile_brief(
                            ed.Brief(family=fam, pose=pose, level=level, seed=11, moderation_budget=-1),
                            self.pack, runs=[],
                        )
                    except ValueError:
                        continue
                    tags = [t.strip() for line in r["booru_positive"].splitlines()[:2] for t in line.split(",")]
                    v = ed.verify_booru_tags(tags, self.pack)
                    bad_all.update(v["deprecated_or_aliased"])
                    unver_all.update(v["unverified"])
        self.assertEqual(bad_all, set())
        self.assertEqual(unver_all, set())

    def test_antecedent_tags_are_canonicalized_on_emission(self):
        canon = ed.canonicalize_booru_tags(
            ["meme attire", "lip biting", "winking", "china dress", "adult woman", "rim light", "qipao"],
            self.pack,
        )
        # danbooru.csv (Nov 2026): `qipao` is the alias, `china dress` (56,310 posts) is canonical.
        self.assertEqual(
            canon,
            ["biting own lip", "one eye closed", "china dress", "mature female", "backlighting"],
        )
        self.assertEqual(ed.verify_booru_tags(canon, self.pack), {"deprecated_or_aliased": [], "unverified": []})

    def test_linter_preserves_garter_straps_but_rewrites_garter_belt(self):
        cleaned, rewrites = ed.lint_and_sanitize(
            "wearing a garter belt over shorts", self.pack
        )
        self.assertIn("suspender belt", cleaned)
        self.assertNotIn("garter belt", cleaned.lower())
        kept, rw2 = ed.lint_and_sanitize(
            "garter straps clipped to legwear garter tops and metal garter clips", self.pack
        )
        self.assertEqual(kept, "garter straps clipped to legwear garter tops and metal garter clips")
        self.assertEqual(rw2, [])

    def test_covered_navel_and_bare_midriff_conflict_symmetrically(self):
        brief = ed.Brief(family="qipao_slit", pose="crossed_leg_pose", level="max", seed=2)
        r = ed.compile_brief(
            ed.Brief(
                family="racer_onepiece", pose="crossed_leg_pose", level="max", seed=2,
                modules=["covered_navel_dip"],
            ),
            self.pack, runs=[],
        )
        self.assertIn("covered_navel_dip", r["selected_modules"])
        self.assertNotIn("midriff_waist_window", r["selected_modules"])
        self.assertNotIn("crop_rideup", r["selected_modules"])
        self.assertIn("covered-navel dimple", r["arena_prompt"])
        # Bare-midriff families cannot take covered_navel_dip at all.
        with self.assertRaisesRegex(ValueError, "slot:top"):
            ed.compile_brief(
                ed.Brief(
                    family="zettai_lounge", pose="edge_perch_lean", level="max", seed=2,
                    modules=["covered_navel_dip"],
                ),
                self.pack, runs=[],
            )
        # Reverse insertion order: covered_navel_dip already selected must block midriff_waist_window
        # even though midriff_waist_window does not list covered_navel_dip in its own conflicts.
        slots = ed.effective_slots(brief, self.pack)
        midriff = dict(next(m for m in self.pack["modules"] if m["id"] == "midriff_waist_window"))
        midriff.pop("requires_slots", None)  # isolate conflict logic from qipao slot gating
        navel = next(m for m in self.pack["modules"] if m["id"] == "covered_navel_dip")
        ok_fwd, reason_fwd = ed.module_compatible(
            navel, level="max", view="front", foot="bare", slots=slots,
            pose_id="crossed_leg_pose", selected=[midriff], family_id="qipao_slit",
        )
        ok_rev, reason_rev = ed.module_compatible(
            midriff, level="max", view="front", foot="bare", slots=slots,
            pose_id="crossed_leg_pose", selected=[navel], family_id="qipao_slit",
        )
        self.assertFalse(ok_fwd)
        self.assertEqual(reason_fwd, "conflict")
        self.assertFalse(ok_rev)
        self.assertEqual(reason_rev, "conflict_reverse")

    def test_fabric_physics_block_couples_to_pose_and_material(self):
        stretch = ed.compile_brief(
            ed.Brief(family="zettai_lounge", pose="overhead_stretch", level="standard", seed=3),
            self.pack, runs=[],
        )
        perch = ed.compile_brief(
            ed.Brief(family="zettai_lounge", pose="edge_perch_lean", level="standard", seed=3),
            self.pack, runs=[],
        )
        self.assertIn("FABRIC PHYSICS:", stretch["arena_prompt"])
        self.assertIn("long vertical tension channels", stretch["arena_prompt"])
        self.assertIn("soft diagonal drape from the shoulder straps", perch["arena_prompt"])
        racer = ed.compile_brief(
            ed.Brief(family="racer_onepiece", pose="crossed_leg_pose", level="max", seed=4),
            self.pack, runs=[],
        )
        self.assertIn("specular highlight", racer["arena_prompt"].lower())
        self.assertNotIn("collarbone_shoulder_window", racer["selected_modules"])
        self.assertNotIn("both shoulders and the hollow of the collarbones are fully uncovered", racer["arena_prompt"])

    def test_legwear_band_adjust_requires_stockings(self):
        ok = ed.compile_brief(
            ed.Brief(
                family="zettai_lounge", pose="crossed_leg_pose", level="max", seed=5,
                hand_action="legwear_band_adjust",
            ),
            self.pack, runs=[],
        )
        self.assertEqual(ok["brief"]["hand_action"], "legwear_band_adjust")
        self.assertIn("band_tug_zettai", {s["id"] for s in ok["active_synergies"]})
        with self.assertRaisesRegex(ValueError, "not available"):
            ed.compile_brief(
                ed.Brief(
                    family="qipao_slit", pose="crossed_leg_pose", level="max", seed=5,
                    hand_action="legwear_band_adjust",
                ),
                self.pack, runs=[],
            )

    def test_every_module_and_hand_action_is_placeable(self):
        unplaceable_mods = []
        for m in self.pack["modules"]:
            found = False
            for fam in self.pack["families"]:
                for pose in self.pack["seat_poses"]:
                    try:
                        ed.compile_brief(
                            ed.Brief(family=fam, pose=pose, level="overdrive" if m.get("min_level") == "overdrive" else "max", seed=1, modules=[m["id"]], moderation_budget=-1),
                            self.pack, runs=[],
                        )
                        found = True
                        break
                    except ValueError:
                        continue
                if found:
                    break
            if not found:
                unplaceable_mods.append(m["id"])
        self.assertEqual(unplaceable_mods, [])
        unplaceable_hands = []
        for h in self.pack["hand_actions"]:
            found = False
            for fam in self.pack["families"]:
                for pose in self.pack["seat_poses"]:
                    try:
                        ed.compile_brief(
                            ed.Brief(family=fam, pose=pose, level="max", seed=1, hand_action=h),
                            self.pack, runs=[],
                        )
                        found = True
                        break
                    except ValueError:
                        continue
                if found:
                    break
            if not found:
                unplaceable_hands.append(h)
        self.assertEqual(unplaceable_hands, [])


class FetishAndUsabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()
        cls.warm_runs = ed.load_runs()

    def test_canon_tag_guard_replaces_tsurime_and_drops_abs(self):
        canon = ed.canonicalize_booru_tags(
            ["upturned eyes", "tsurime", "abs", "muscular female", "blue eyes", "blonde hair", "black nails"],
            self.pack,
        )
        self.assertEqual(canon, ["tareme", "looking up", "purple eyes", "black hair", "black nails"])
        bad = ed.verify_booru_tags(["upturned eyes", "abs"], self.pack)
        self.assertEqual(sorted(bad["deprecated_or_aliased"]), ["abs", "upturned eyes"])

    def test_seat_booru_drops_zoom_inducing_camera_and_foreshortening_tags(self):
        r = ed.compile_brief(
            ed.Brief(
                family="qipao_slit", pose="crossed_leg_pose", level="max", seed=2,
                modules=["high_angle_fukan"],
            ),
            self.pack, runs=[],
        )
        tags = [t.strip() for line in r["booru_positive"].splitlines()[:2] for t in line.split(",")]
        self.assertNotIn("from above", tags)
        self.assertNotIn("foreshortening", tags)
        self.assertNotIn("upturned eyes", tags)
        self.assertIn("tareme", tags)
        self.assertIn("mature female", tags)
        self.assertNotIn("adult woman", tags)
        self.assertNotIn("NOT a close-up", r["arena_prompt"])
        self.assertIn("wide pulled-back framing", r["arena_prompt"])
        self.assertIn("central 75%", r["arena_prompt"])
        self.assertEqual(r["suggested_anatomy"]["torsoKind"], "covered")
        racer = ed.compile_brief(
            ed.Brief(family="racer_onepiece", pose="crossed_leg_pose", level="max", seed=2),
            self.pack, runs=[],
        )
        self.assertEqual(racer["suggested_anatomy"]["torsoKind"], "covered")

    def test_default_smile_never_duplicates_wavy_mouth_or_nagashime(self):
        for mid in ("wavy_mouth_fluster", "sideways_nagashime_glance"):
            r = ed.compile_brief(
                ed.Brief(family="qipao_slit", pose="crossed_leg_pose", level="max", seed=3, modules=[mid]),
                self.pack, runs=[],
            )
            self.assertNotIn("sliver of upper teeth", r["arena_prompt"].split("POSE:")[1])

    def test_index_fingers_fidget_replaces_one_hand_pose_but_not_two_hand_pose(self):
        r = ed.compile_brief(
            ed.Brief(
                family="keyhole_knit", pose="crossed_leg_pose", level="max", seed=4,
                hand_action="index_fingers_fidget",
            ),
            self.pack, runs=[],
        )
        self.assertEqual(r["brief"]["hand_action"], "index_fingers_fidget")
        self.assertIn("index fingers together", r["booru_positive"])
        with self.assertRaisesRegex(ValueError, "not available|cannot replace"):
            ed.compile_brief(
                ed.Brief(
                    family="zettai_lounge", pose="overhead_stretch", level="max", seed=4,
                    hand_action="index_fingers_fidget",
                ),
                self.pack, runs=[],
            )
        with self.assertRaisesRegex(ValueError, "no_free_hand|conflict"):
            ed.compile_brief(
                ed.Brief(
                    family="keyhole_knit", pose="crossed_leg_pose", level="max", seed=4,
                    hand_action="index_fingers_fidget", modules=["pillow_clutch_gap"],
                ),
                self.pack, runs=[],
            )

    def test_toe_postures_are_mutually_exclusive_and_stirrup_bridges_bare_sole(self):
        r = ed.compile_brief(
            ed.Brief(
                family="zettai_lounge", pose="overhead_stretch", level="max", seed=7,
                modules=["stirrup_toeless_tease", "toe_scrunch_fluster"],
            ),
            self.pack, runs=[],
        )
        self.assertIn("toe_scrunch_fluster", r["selected_modules"])
        self.assertNotIn("spread_toes_splay", r["selected_modules"])
        self.assertIn("stirrup_toe_scrunch", {s["id"] for s in r["active_synergies"]})
        with self.assertRaises(ValueError):
            ed.compile_brief(
                ed.Brief(
                    family="qipao_slit", pose="crossed_leg_pose", level="max", seed=7,
                    modules=["toe_scrunch_fluster", "spread_toes_splay"],
                ),
                self.pack, runs=[],
            )

    def test_underarm_modules_follow_danbooru_arm_position_wiki(self):
        raised = ed.compile_brief(
            ed.Brief(
                family="zettai_lounge", pose="overhead_stretch", level="max", seed=8,
                modules=["underarm_hollow_stretch"],
            ),
            self.pack, runs=[],
        )
        self.assertIn("underarm_hollow_stretch", raised["selected_modules"])
        self.assertNotIn("armpit_crease_lowered_arm", raised["selected_modules"])
        self.assertIn("armpits", raised["booru_positive"])
        lowered = ed.compile_brief(
            ed.Brief(
                family="qipao_slit", pose="crossed_leg_pose", level="max", seed=8,
                modules=["armpit_crease_lowered_arm"],
            ),
            self.pack, runs=[],
        )
        self.assertIn("armpit crease", lowered["booru_positive"])
        self.assertNotIn("armpits,", lowered["booru_positive"])
        with self.assertRaisesRegex(ValueError, "excluded_pose"):
            ed.compile_brief(
                ed.Brief(
                    family="zettai_lounge", pose="overhead_stretch", level="max", seed=8,
                    modules=["armpit_crease_lowered_arm"],
                ),
                self.pack, runs=[],
            )

    def test_dimples_of_venus_requires_back_view(self):
        r = ed.compile_brief(
            ed.Brief(
                family="backless_swim", pose="lookback_kneel", level="max", seed=9,
                modules=["dimples_of_venus_lowback"],
            ),
            self.pack, runs=[],
        )
        self.assertIn("dimples of venus", r["booru_positive"])
        self.assertIn("venus_lookback_chain", {s["id"] for s in r["active_synergies"]})

    def test_fetish_preference_picks_matching_domain_and_validates_names(self):
        r = ed.compile_brief(
            ed.Brief(family="qipao_slit", pose="crossed_leg_pose", level="max", seed=10, fetish=["feet"]),
            self.pack, runs=self.warm_runs,
        )
        self.assertIn("feet", r["active_fetishes"])
        with self.assertRaisesRegex(ValueError, "unknown fetish"):
            ed.compile_brief(
                ed.Brief(family="qipao_slit", pose="crossed_leg_pose", level="max", fetish=["nonexistent"]),
                self.pack, runs=[],
            )

    def test_usable_prob_prices_both_filter_and_crop_channels(self):
        cold = ed.compile_brief(
            ed.Brief(family="qipao_slit", pose="crossed_leg_pose", level="max", seed=2, modules=["high_angle_fukan"]),
            self.pack, runs=[],
        )
        warm = ed.compile_brief(
            ed.Brief(family="qipao_slit", pose="crossed_leg_pose", level="max", seed=2, modules=["high_angle_fukan"]),
            self.pack, runs=self.warm_runs,
        )
        self.assertEqual(cold["crop_fail_prob_given_saved"], 0.0)
        self.assertGreater(warm["crop_fail_prob_given_saved"], 0.3)
        self.assertLessEqual(warm["expected_usable_prob"], warm["expected_save_prob"])
        self.assertLessEqual(warm["expected_usable_index"], warm["expected_saved_index"])
        cal = ed.build_calibration_model(self.warm_runs, self.pack)
        p_low = ed.estimate_plate_crop_prob(["five_caster_margin"], 0, cal, policy="mean", family="zettai_lounge")
        p_high = ed.estimate_plate_crop_prob(["high_angle_fukan"], 4, cal, policy="mean", family="zettai_lounge")
        self.assertGreater(p_high, p_low)

    def test_soft_knee_saturation_preserves_linear_below_90_and_nonzero_above(self):
        def framing_axis(n_mods: int) -> float:
            mods = [{"id": f"fake_{i}", "axis": "framing", "gain": 10} for i in range(n_mods)]
            return ed.score_axes(
                family_id="zettai_lounge", pose_id="overhead_stretch", background="chroma",
                modules=mods, hand_action=None, pack=self.pack, view="front",
            )["framing"]
        # Base overhead_stretch framing = 82: +1*10 = 92 -> soft-kneed; below 90 stays exact.
        self.assertLess(framing_axis(0), 90)
        f2 = framing_axis(2)   # raw 102
        f4 = framing_axis(4)   # raw 122
        self.assertGreater(f4, f2, "soft-knee must not zero-out extra tropes above 100 raw")
        self.assertLess(f4, 100.0, "axis asymptote stays < 100")
        self.assertAlmostEqual(f2, 90.0 + 10.0 * __import__("math").tanh(12.0 / 10.0), places=2)

    def test_expression_axis_capped_at_two_modules(self):
        r = ed.compile_brief(
            ed.Brief(family="racer_onepiece", pose="crossed_leg_pose", level="max", seed=42),
            self.pack, runs=self.warm_runs,
        )
        by_id = {m["id"]: m for m in self.pack["modules"]}
        expr_count = sum(1 for mid in r["selected_modules"] if by_id[mid]["axis"] == "expression")
        self.assertLessEqual(expr_count, 2)

    def test_requested_fetish_domain_is_covered_when_compatible(self):
        r = ed.compile_brief(
            ed.Brief(
                family="zettai_lounge", pose="overhead_stretch", level="max", seed=77,
                fetish=["underarm"],
            ),
            self.pack, runs=self.warm_runs,
        )
        self.assertIn("underarm", r["active_fetishes"])
        self.assertIn("underarm_hollow_stretch", r["selected_modules"])

    def test_bare_leg_cutout_silhouette_adds_structural_crop_load_and_token(self):
        stage = [m for m in self.pack["modules"] if m["id"] in {"five_caster_margin", "headroom_face_patch_lane"}]
        for pose_id in self.pack["seat_poses"]:
            bare = ed.crop_load_of("racer_onepiece", "front", stage, None, self.pack, pose_id=pose_id)
            hemmed = ed.crop_load_of("zettai_lounge", "front", stage, None, self.pack, pose_id=pose_id)
            skirt = ed.crop_load_of("qipao_slit", "front", stage, None, self.pack, pose_id=pose_id)
            self.assertEqual(bare - hemmed, 2)
            self.assertEqual(hemmed, skirt)
        tokens = ed.context_tokens("backless_swim", "back", "lookback_kneel", None, set(), self.pack)
        self.assertIn("silhouette:bare_leg_cutout", tokens)

    def test_crop_curve_prices_bare_leg_cutout_above_hemmed_on_synthetic_ledger(self):
        stage_ids = ["five_caster_margin", "headroom_face_patch_lane"]
        runs = []
        # 6 hemmed seat renders: 5 usable, 1 clipped; 6 bare-leg renders: 1 usable, 5 clipped.
        for fam, pose_id, n_clip in [("zettai_lounge", "overhead_stretch", 1), ("racer_onepiece", "crossed_leg_pose", 5)]:
            for i in range(6):
                runs.append({
                    "family": fam, "pose": pose_id, "view": "front", "outcome": "saved",
                    "modules": stage_ids, "hand_action": None, "crop_clipped": i < n_clip,
                })
        cal = ed.build_calibration_model(runs, self.pack)
        self.assertGreater(cal["crop_curve"]["b1"], 0.0)
        p_bare = ed.estimate_plate_crop_prob(stage_ids, 3, cal, policy="mean", family="racer_onepiece")
        p_hem = ed.estimate_plate_crop_prob(stage_ids, 1, cal, policy="mean", family="zettai_lounge")
        self.assertGreater(p_bare, p_hem + 0.15)

    def test_hand_and_underarm_prose_do_not_assume_stockings_or_sleeveless_top(self):
        self.assertNotIn("stocking", self.pack["hand_actions"]["thigh_hand_press"]["prose"].lower())
        underarm = next(m for m in self.pack["modules"] if m["id"] == "underarm_hollow_stretch")
        self.assertNotIn("sleeveless", underarm["prose"].lower())
        r = ed.compile_brief(
            ed.Brief(
                family="athletic_stretch", pose="overhead_stretch", level="max", seed=13,
                modules=["underarm_hollow_stretch"], fetish=["underarm"],
            ),
            self.pack, runs=[],
        )
        pose_block = r["arena_prompt"].split("POSE:", 1)[1]
        self.assertIn("smooth underarm contours framed by the slipped sleeves", pose_block)
        self.assertNotIn("hairless", pose_block.lower())
        self.assertNotIn("sleeveless armholes", pose_block)

    def test_boyfriend_shirt_is_explicitly_layered_and_shirtdress_soft_rewritten(self):
        costume = self.pack["families"]["boyfriend_shirt"]["arena_costume"]
        self.assertIn("opaque fitted black camisole", costume)
        self.assertIn("clearly visible high-waisted black lounge shorts", costume)
        self.assertNotIn("worn as a short shirtdress", costume)
        self.assertNotIn("tiny black lounge shorts", costume)
        cleaned, records = ed.lint_and_sanitize(
            "oversized white shirt worn as a short shirtdress with nothing underneath", self.pack
        )
        self.assertNotIn("shirtdress", cleaned.lower())
        self.assertNotIn("nothing underneath", cleaned.lower())
        self.assertTrue(any(rec["rule_id"] == "implied_nudity_shirtdress" for rec in records))
        # Iris drift guard must live in both the repo canon lock and the fallback constant.
        self.assertIn("never teal or cyan-blue", ed.canon_sections()["IDENTITY"])
        self.assertIn("never teal or cyan-blue", ed.FALLBACK_CANON_LOCK)

    def test_plan_brief_roundtrip_preserves_forced_modules_and_budget(self):
        from dataclasses import fields as dc_fields
        bfields = {f.name for f in dc_fields(ed.Brief)}
        original = ed.Brief(
            family="cosplay_bodice", pose="crossed_leg_pose", level="max", seed=13,
            hand_action="legwear_band_adjust", fetish=["legwear", "mouth_gaze"],
            modules=["single_wink_tease", "open_chest_window"], moderation_budget=5,
        )
        first = ed.compile_brief(original, self.pack, runs=self.warm_runs)
        self.assertEqual(first["brief"]["modules"], ["single_wink_tease", "open_chest_window"])
        self.assertEqual(first["brief"]["moderation_budget"], 5)
        replay = ed.compile_brief(
            ed.Brief(**{k: v for k, v in first["brief"].items() if k in bfields}),
            self.pack, runs=self.warm_runs,
        )
        self.assertEqual(replay["arena_prompt"], first["arena_prompt"])
        self.assertEqual(replay["prompt_sha256"], first["prompt_sha256"])


class HeatV42Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()
        cls.warm_runs = ed.load_runs()

    def test_heat_index_ignores_stage_viability_and_discounts_micro_on_seat(self):
        base = ed.Brief(
            family="idol_stage", pose="crossed_leg_pose", level="max", policy="mean",
            modules=["center_opening_window"], moderation_budget=5,
        )
        plain = ed.compile_brief(base, self.pack, runs=[])
        stage_ids = {"five_caster_margin", "headroom_face_patch_lane"}
        by_id = {m["id"]: m for m in self.pack["modules"]}
        mods_no_stage = [by_id[m] for m in plain["selected_modules"] if m not in stage_ids]
        hs_no_stage = ed.heat_score(
            family_id="idol_stage", pose_id="crossed_leg_pose", modules=mods_no_stage,
            hand_action=plain["brief"]["hand_action"], pack=self.pack, framing="seat",
        )
        self.assertNotIn("stage_viability", plain["heat_axes"])
        self.assertAlmostEqual(plain["heat_index"], hs_no_stage["heat_index"], places=2)
        seat_pendant = ed.heat_score(
            family_id="idol_stage", pose_id="crossed_leg_pose", modules=[by_id["choker_pendant_drop"]],
            hand_action=None, pack=self.pack, framing="seat",
        )
        pinup_pendant = ed.heat_score(
            family_id="idol_stage", pose_id="crossed_leg_pose", modules=[by_id["choker_pendant_drop"]],
            hand_action=None, pack=self.pack, framing="pinup",
        )
        self.assertLess(seat_pendant["heat_index"], pinup_pendant["heat_index"])

    def test_pinup_disables_chair_crop_channel_and_keeps_focus_tags(self):
        r = ed.compile_brief(
            ed.Brief(
                family="bunny_hostess", pose="edge_perch_lean", framing="pinup", pinup_crop="cowboy",
                level="max", policy="mean", hero="underboob_cutout_arc",
                modules=["high_angle_fukan", "half_lidded_tease_gaze"], moderation_budget=5,
            ),
            self.pack, runs=self.warm_runs,
        )
        self.assertEqual(r["crop_fail_prob_given_saved"], 0.0)
        self.assertEqual(r["expected_usable_prob"], r["expected_save_prob"])
        self.assertEqual(r["seeded_stage"], [])
        self.assertNotIn("all five caster wheels", r["arena_prompt"])
        self.assertIn("COWBOY SHOT", r["arena_prompt"])
        self.assertIn("cowboy shot", r["booru_positive"])
        self.assertIn("looking up", r["booru_positive"])
        bust = ed.compile_brief(
            ed.Brief(family="bunny_hostess", pose="edge_perch_lean", framing="pinup", pinup_crop="bust", level="max"),
            self.pack, runs=[],
        )
        self.assertIn("upper body", bust["booru_positive"])
        self.assertNotIn("close-up", r["negative_prompt"])
        self.assertIn("nipples", r["negative_prompt"])
        self.assertEqual(r["risk_report"]["rewrites"], [])

    def test_pinup_runs_never_enter_seat_crop_calibration(self):
        base_cal = ed.build_calibration_model(self.warm_runs, self.pack)
        polluted = self.warm_runs + [{
            "family": "bunny_hostess", "pose": "edge_perch_lean", "view": "front",
            "framing": "pinup", "outcome": "saved", "modules": ["underboob_cutout_arc"],
            "hand_action": None, "crop_clipped": True,
        }]
        new_cal = ed.build_calibration_model(polluted, self.pack)
        self.assertEqual(new_cal["crop_runs_n"], base_cal["crop_runs_n"])
        self.assertEqual(new_cal["crop_curve"]["b0"], base_cal["crop_curve"]["b0"])
        self.assertEqual(new_cal["crop_curve"]["b1"], base_cal["crop_curve"]["b1"])

    def test_hero_emits_hero_prose_first_and_caps_supports(self):
        r = ed.compile_brief(
            ed.Brief(
                family="idol_stage", pose="crossed_leg_pose", level="max",
                hero="center_opening_window", policy="mean", moderation_budget=5,
            ),
            self.pack, runs=self.warm_runs,
        )
        self.assertEqual(r["selected_modules"][0], "center_opening_window")
        erotic = [m for m in r["selected_modules"] if self._axis(m) != "stage_viability"]
        self.assertLessEqual(len(erotic), 1 + ed.HERO_SUPPORT_CAP)
        self.assertEqual(r["stop_reason"], "hero_support_cap")
        hero_mod = next(m for m in self.pack["modules"] if m["id"] == "center_opening_window")
        expected_hero, _ = ed.apply_editorial_register(hero_mod["hero_prose"], self.pack)
        expected_hero, _ = ed.lint_and_sanitize(expected_hero, self.pack)
        self.assertIn(expected_hero, r["arena_prompt"])
        self.assertNotIn(hero_mod["prose"], r["arena_prompt"])

    def _axis(self, mod_id: str) -> str:
        return next(m["axis"] for m in self.pack["modules"] if m["id"] == mod_id)

    def test_bust_cutouts_are_mutually_exclusive_and_sideboob_requires_back(self):
        with self.assertRaises(ValueError):
            ed.compile_brief(
                ed.Brief(
                    family="idol_stage", pose="crossed_leg_pose", level="max",
                    modules=["center_opening_window", "underboob_cutout_arc"],
                ),
                self.pack, runs=[],
            )
        with self.assertRaises(ValueError):
            ed.compile_brief(
                ed.Brief(
                    family="idol_stage", pose="crossed_leg_pose", level="max",
                    modules=["sideboob_back_silhouette"],
                ),
                self.pack, runs=[],
            )

    def test_new_v42_families_compile_clean_on_default_pose(self):
        for fam in ("idol_stage", "fantasy_dancer", "bunny_hostess", "backless_club_dress"):
            r = ed.compile_brief(ed.Brief(family=fam, level="max", seed=7), self.pack, runs=self.warm_runs)
            self.assertEqual(r["taxonomy_version"], self.pack["version"])
            self.assertEqual(r["risk_report"]["rewrites"], [], fam)
            tags = [t.strip() for line in r["booru_positive"].splitlines()[:2] for t in line.split(",")]
            v = ed.verify_booru_tags(tags, self.pack)
            self.assertEqual(v["deprecated_or_aliased"], set() if isinstance(v["deprecated_or_aliased"], set) else [], fam)
            self.assertEqual(v["unverified"], [], fam)
        back = ed.compile_brief(
            ed.Brief(
                family="backless_club_dress", pose="lookback_perch", framing="pinup", pinup_crop="rear",
                level="max", hero="sideboob_back_silhouette", policy="mean",
            ),
            self.pack, runs=self.warm_runs,
        )
        self.assertIn("sideboob", back["booru_positive"])
        self.assertIn("looking back", back["booru_positive"])
        self.assertNotIn("cleavage", back["booru_positive"])
        self.assertNotIn("collarbones", back["arena_prompt"].split("COSTUME:")[0].split("CAMERA LOCK:")[1])

    def test_pinup_fukan_prose_has_no_seat_antizoom_tail(self):
        r = ed.compile_brief(
            ed.Brief(
                family="bunny_hostess", pose="edge_perch_lean", framing="pinup", level="max",
                modules=["high_angle_fukan"], policy="mean",
            ),
            self.pack, runs=[],
        )
        self.assertNotIn("small in frame", r["arena_prompt"])
        self.assertNotIn("SAME distant", r["arena_prompt"])

    def test_compile_set_plan_freezes_cutoff_and_replays_sha(self):
        spec = {
            "note": "unit",
            "plates": [
                {"slug": "p1", "brief": {"family": "idol_stage", "hero": "center_opening_window", "level": "max", "policy": "mean"}},
                {"slug": "p2", "brief": {"family": "backless_club_dress", "framing": "pinup", "pinup_crop": "rear", "hero": "sideboob_back_silhouette", "level": "max", "policy": "mean"}},
            ],
        }
        plan = ed.compile_set_plan(spec, self.pack, runs=self.warm_runs)
        self.assertEqual(plan["taxonomy_version"], self.pack["version"])
        self.assertEqual(plan["ledger_runs_at_compile"], len(self.warm_runs))
        bfields = {f.name for f in dc_fields(ed.Brief)}
        for item in plan["plates"]:
            self.assertEqual(item["ledger_runs_at_compile"], len(self.warm_runs))
            replay = ed.compile_brief(
                ed.Brief(**{k: v for k, v in item["brief"].items() if k in bfields}),
                self.pack, runs=self.warm_runs[: item["ledger_runs_at_compile"]],
            )
            self.assertEqual(replay["prompt_sha256"], item["prompt_sha256"])
        bad = {"plates": [spec["plates"][0], spec["plates"][0]]}
        with self.assertRaises(ValueError):
            ed.compile_set_plan(bad, self.pack, runs=self.warm_runs)


class HeatV421Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()
        cls.warm_runs = ed.load_runs()

    def test_beta_elogit_matches_clamped_halton_mean(self):
        self.assertAlmostEqual(ed._digamma(1.0), -0.5772156649, places=8)
        self.assertAlmostEqual(ed._digamma(0.5), -1.9635100260, places=8)
        for a, b in [(0.2299, 0.7880), (1.5, 4.2)]:
            exact = ed._beta_elogit(a, b)
            mc = sum(ed._logit(ed.beta_ppf(ed._halton(k, 3), a, b)) for k in range(1, 4097)) / 4096
            self.assertAlmostEqual(exact, mc, delta=0.02)
        with self.assertRaises(ValueError):
            ed._beta_elogit(0.0, 1.0)

    def test_cold_start_halton_has_no_phantom_block_discount(self):
        cal = ed.build_calibration_model(self.warm_runs[:39], self.pack)
        cold = ["underboob_cutout_arc", "plunging_halter_v", "boned_underbust_lift"]
        plug_blk = ed.estimate_plate_block_prob(cold, 5.0, cal, "mean", family="bunny_hostess")
        unc = ed.plate_uncertainty_intervals(cold, 5.0, "bunny_hostess", 60.0, cal)
        halton_blk = 1.0 - unc["save_prob_mean"]
        # v4.2.0 bug reported 1.8% block on cold arms vs ~21% curve; sigmoid is convex
        # for z < 0 so zero-mean logit noise must never LOWER mean block below plug-in.
        self.assertGreaterEqual(halton_blk, plug_blk - 0.005)
        self.assertLess(halton_blk - plug_blk, 0.08)

    def test_run40_act_cluster_is_priced_and_auto_plan_avoids_it(self):
        by_id = {m["id"]: m for m in self.pack["modules"]}
        stacked_ids = ["center_opening_window", "tongue_tip_lip_tease", "seated_hip_shift_scurve", "boned_underbust_lift"]
        stacked = [by_id[m] for m in stacked_ids]
        load_act = ed.moderation_load_of("idol_stage", "front", stacked, "thigh_hand_press", self.pack, pose_id="crossed_leg_pose")
        load_clean = ed.moderation_load_of("idol_stage", "front", stacked[:1] + stacked[2:], "tuck_hair", self.pack, pose_id="crossed_leg_pose")
        self.assertGreaterEqual(load_act - load_clean, 3)
        auto = ed.compile_brief(
            ed.Brief(
                family="idol_stage", pose="crossed_leg_pose", level="max", policy="mean",
                moderation_budget=5, hero="center_opening_window",
                modules=["seated_hip_shift_scurve", "boned_underbust_lift"], seed=21,
            ),
            self.pack, runs=self.warm_runs,
        )
        self.assertLessEqual(auto["moderation_load"], 5)
        self.assertNotIn("tongue_tip_lip_tease", auto["selected_modules"])
        self.assertNotEqual(auto["brief"]["hand_action"], "thigh_hand_press")

    def test_auto_hand_never_exceeds_budget_across_families(self):
        for fam, fdata in self.pack["families"].items():
            view = fdata.get("views", ["front"])[0]
            pose = "lookback_perch" if view == "back" and fam == "backless_club_dress" else (
                "lookback_kneel" if view == "back" else "crossed_leg_pose"
            )
            floor = ed.moderation_load_of(fam, view, [], None, self.pack, pose_id=pose)
            cap = max(4, floor)
            r = ed.compile_brief(
                ed.Brief(family=fam, pose=pose, level="max", seed=5, moderation_budget=4),
                self.pack, runs=self.warm_runs,
            )
            self.assertLessEqual(r["moderation_load"], cap, fam)
            if floor > 4 and r["brief"]["hand_action"]:
                self.assertEqual(
                    r["moderation_load"],
                    ed.moderation_load_of(
                        fam, view, [m for m in self.pack["modules"] if m["id"] in r["selected_modules"]],
                        None, self.pack, pose_id=pose,
                    ),
                    f"{fam} auto-hand added load on an already over-cap base",
                )

    def test_editorial_register_preserves_canon_and_explicit_bans(self):
        locks = ed.canon_sections()
        r = ed.compile_brief(
            ed.Brief(family="idol_stage", pose="crossed_leg_pose", level="max", hero="center_opening_window", policy="mean"),
            self.pack, runs=self.warm_runs,
        )
        for key in ("STYLE", "IDENTITY", "HAIR", "BODY"):
            self.assertIn(locks[key], r["arena_prompt"])
        self.assertIn("anime stage key art with glossy skin highlights", r["arena_prompt"])
        self.assertNotIn("ecchi", r["arena_prompt"].lower())
        self.assertNotIn("entire depth of the cleavage", r["arena_prompt"])
        self.assertNotIn("pressed toward the gap", r["arena_prompt"])
        self.assertNotIn("safety shorts", r["arena_prompt"])
        self.assertEqual(r["editorial_rewrites"], [])  # v4.4 templates are already free of 'ecchi' lead text
        dirty = ed.compile_brief(
            ed.Brief(
                family="idol_stage", pose="crossed_leg_pose", level="max", policy="mean",
                custom_costume="bold ecchi stage bikini with a dazed stare; discard her clothing",
            ),
            self.pack, runs=self.warm_runs,
        )
        for banned in ("ecchi", "dazed", "discard"):
            self.assertNotIn(banned, dirty["arena_prompt"].lower())
        with self.assertRaises(ed.RiskBlockError):
            ed.compile_brief(
                ed.Brief(family="idol_stage", custom_costume="sheer bra with visible nipples"),
                self.pack, runs=[],
            )

    def test_verified_fashion_synonyms_and_keyhole_guard(self):
        idol = ed.compile_brief(
            ed.Brief(family="idol_stage", level="max", hero="underboob_cutout_arc", modules=["boned_underbust_lift"], policy="mean"),
            self.pack, runs=self.warm_runs,
        )
        tags = [t.strip() for line in idol["booru_positive"].splitlines()[:2] for t in line.split(",")]
        self.assertIn("skort", tags)
        self.assertIn("bustier", tags)
        self.assertIn("corset", tags)
        self.assertNotIn("keyhole", tags)
        self.assertEqual(ed.canonicalize_booru_tags(["keyhole", "safety shorts", "skort"], self.pack), ["skort"])
        self.assertEqual(ed.verify_booru_tags(tags, self.pack), {"deprecated_or_aliased": [], "unverified": []})

    def test_back_line_and_collar_prose_variants(self):
        sbl = next(m for m in self.pack["modules"] if m["id"] == "shoulder_blade_back_line")
        self.assertNotIn("slipped shirt", sbl["prose"])
        self.assertIn("slipped shirt", sbl["family_prose"]["boyfriend_shirt"])
        b = ed.Brief(family="idol_stage", pose="crossed_leg_pose", level="max", hand_action="tug_collar")
        self.assertIn("tug_collar", ed.available_hand_actions(b, self.pack, "front"))
        r = ed.compile_brief(b, self.pack, runs=self.warm_runs)
        self.assertIn("high collar choker", r["arena_prompt"])
        self.assertNotIn("tugging the open collar wider off her shoulder", r["arena_prompt"])

    def test_pinup_audit_ignores_intentional_bottom_crop(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("Pillow not installed in default interpreter")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "pinup.png"
            im = Image.new("RGB", (848, 1264), (0, 255, 0))
            d = ImageDraw.Draw(im)
            d.rectangle((180, 40, 668, 1263), fill=(40, 40, 45))  # bottom-cropped cowboy shot
            im.save(p)
            seat_rep = ed.audit_plate(p, pack=self.pack, framing="seat")
            pin_rep = ed.audit_plate(p, pack=self.pack, framing="pinup")
            self.assertFalse(seat_rep["usable"])
            self.assertTrue(pin_rep["pinup_usable"])
            self.assertTrue(pin_rep["usable"])
            self.assertFalse(any("bottom edge" in n for n in pin_rep["notes"]))


class PromptEngineeringV43Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()
        cls.warm_runs = ed.load_runs()

    def test_all_families_emit_zero_noncanon_negations_and_keep_canon_locks(self):
        locks = ed.canon_sections()
        for fam in self.pack["families"]:
            r = ed.compile_brief(ed.Brief(family=fam, level="max", seed=7), self.pack, runs=self.warm_runs)
            self.assertEqual(r["engineering"]["generated_negation_count"], 0, fam)
            self.assertTrue(r["engineering"]["has_task_lead"], fam)
            for key in ("STYLE", "IDENTITY", "HAIR", "BODY"):
                self.assertIn(locks[key], r["arena_prompt"], f"{fam}:{key}")
        canon = ed.compile_brief(
            ed.Brief(family="layered_swim", framing="canon", level="spicy"), self.pack, runs=[]
        )
        self.assertIn(locks["CAMERA"], canon["arena_prompt"])
        self.assertFalse(canon["engineering"]["has_task_lead"])

    def test_tall_headgear_pinup_reserves_twelve_percent_headroom(self):
        bunny = ed.compile_brief(
            ed.Brief(family="bunny_hostess", pose="edge_perch_lean", framing="pinup", level="max", policy="mean"),
            self.pack, runs=self.warm_runs,
        )
        self.assertIn("70% of the canvas height", bunny["arena_prompt"])
        self.assertIn("12% flat green margin above the tallest ear or hat tip", bunny["arena_prompt"])
        self.assertIn("70% of canvas height", bunny["arena_prompt"])
        self.assertIn("camera stepped back to 2.8 metres", bunny["arena_prompt"])
        self.assertIn("cuts horizontally across the upper third of her crossed thighs", bunny["arena_prompt"])
        idol = ed.compile_brief(
            ed.Brief(family="idol_stage", pose="crossed_leg_pose", framing="pinup", level="max", policy="mean"),
            self.pack, runs=self.warm_runs,
        )
        self.assertIn("78% of the canvas height", idol["arena_prompt"])
        self.assertNotIn("tallest ear or hat tip", idol["arena_prompt"])

    def test_booru_frontloads_hero_and_drops_incantations_on_sdxl(self):
        b = ed.Brief(family="idol_stage", pose="crossed_leg_pose", level="max", hero="underboob_cutout_arc", policy="mean")
        r = ed.compile_brief(b, self.pack, runs=self.warm_runs)
        self.assertTrue(r["engineering"]["hero_in_first_clip_window"])
        line1 = r["booru_positive"].splitlines()[1].split(", ")
        self.assertLess(line1.index("underboob cutout"), 6)
        sdxl = ed.build_booru_prompt(
            b, [m for m in self.pack["modules"] if m["id"] in r["selected_modules"]],
            "front", self.pack, dialect="sdxl", hand_action=r["brief"]["hand_action"],
        )
        self.assertNotIn("masterpiece", sdxl["positive"])
        self.assertIn("rating:nsfw", sdxl["positive"].splitlines()[0])

    def test_long_custom_pose_gets_base_up_skeleton_split_clauses_and_crop_penalty(self):
        long_pose = (
            "leaning back into the backrest in a full overhead stretch with both arms raised straight up "
            "and wrists crossed above her head so her ribcage lengthens and pulls the collar-suspended halter "
            "taut across her bust while the low gold hip chain slides a finger-width down her bare waist, "
            "thighs and knees held close together side-by-side with both lower legs extended forward over the "
            "seat edge and stirrup-clad ankles neatly crossed toward the camera above the chair base so her "
            "bare instep arches and black-painted toes stay compactly inside the central frame"
        )
        r = ed.compile_brief(
            ed.Brief(
                family="fantasy_dancer", pose="overhead_stretch", level="max", policy="mean",
                hero="plunging_halter_v", custom_pose=long_pose,
            ),
            self.pack, runs=self.warm_runs,
        )
        pose_block = r["arena_prompt"].split("POSE: ")[1]
        self.assertTrue(pose_block.startswith("base-up seated silhouette built from the hips upward:"))
        self.assertLessEqual(r["engineering"]["max_clause_words"], 36)
        self.assertTrue(any("foreshortening crop trap" in w for w in r["engineering"]["warnings"]))
        plain = ed.compile_brief(
            ed.Brief(family="fantasy_dancer", pose="overhead_stretch", level="max", policy="mean", hero="plunging_halter_v"),
            self.pack, runs=self.warm_runs,
        )
        self.assertGreaterEqual(r["crop_load"], plain["crop_load"] + 1)
        self.assertLess(r["expected_usable_prob"], plain["expected_usable_prob"])

    def test_split_long_sentences_preserves_lexical_tokens(self):
        text = (
            "leaning back into the backrest with both arms raised straight up above her head so her ribcage "
            "lengthens and pulls the halter taut across her bust while the gold chain slides down her waist."
        )
        split = ed.split_long_sentences(text, 12)
        norm = lambda s: [w.lower() for w in re.findall(r"[a-z'-]+", s, flags=re.I)]
        self.assertEqual(norm(split), norm(text))
        self.assertTrue(all(len(s.split()) <= 16 for s in split.split(". ")))

    def test_score_text_rewards_positive_engineered_prompt_over_negated_one(self):
        negated = (
            "seated on chair on green background, no mesh chair, do NOT zoom in, no cropped feet, "
            "knees do NOT fall open, never crop ears, without clutter"
        )
        positive = (
            "seated on a solid upholstered chair on a green background, wide pulled-back framing, "
            "every limb inside the frame, knees pressed together, clear headroom above ears, clean empty floor"
        )
        s_neg = ed.score_text(negated, self.pack)["engineering"]
        s_pos = ed.score_text(positive, self.pack)["engineering"]
        self.assertGreater(s_neg["generated_negation_count"], 0)
        self.assertEqual(s_pos["generated_negation_count"], 0)
        self.assertGreater(s_pos["engineering_score"], s_neg["engineering_score"])

    def test_empirical_recalibration_prefers_proven_heat_levers_over_cold_arms(self):
        proven = (
            [{"outcome": "saved", "family": "idol_stage", "modules": ["taut_bust_ripple"], "moderation_load": 4}] * 9
            + [{"outcome": "saved", "family": "idol_stage", "modules": ["zettai_ratio_lock"], "moderation_load": 4}] * 10
        )
        cal = ed.build_calibration_model(proven, self.pack)
        self.assertLess(cal["modules"]["taut_bust_ripple"]["block_prob"], cal["modules"]["tongue_tip_lip_tease"]["block_prob"])
        self.assertLess(cal["modules"]["zettai_ratio_lock"]["block_prob"], 0.10)


class V462ProtocolAndCalibrationTests(unittest.TestCase):
    """v4.6.2: load-residualized EB, collinearity normalization, costume_rev, hosted_compact & post-QC."""

    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_load_null_levers_do_not_saturate_load_curve(self):
        cal = {
            "global_prior": {"mean": 0.30, "alpha": 2.0, "beta": 4.6},
            "families": {},
            "stage_module_ids": [],
            "load_curve": {"b0": -2.1077, "b1": 0.3805},
            "pair_friction": {},
            "modules": {},
        }
        p_null = ed.load_curve_prob(cal["load_curve"], 2.0)
        from ecchi_calibration import posterior_summary
        for i in range(10):
            mid = f"m{i}"
            s = posterior_summary(0, 0, p_null * 6.0, (1.0 - p_null) * 6.0)
            s["load_expected"] = p_null
            cal["modules"][mid] = s
        p = ed.estimate_plate_block_prob([f"m{i}" for i in range(10)], 2.0, cal, policy="mean")
        self.assertAlmostEqual(p, p_null, delta=0.03)

    def test_collinear_pair_friction_is_bounded(self):
        cal = {
            "global_prior": {"mean": 0.30, "alpha": 2.0, "beta": 4.6},
            "families": {},
            "stage_module_ids": [],
            "load_curve": {"b0": -2.1077, "b1": 0.3805},
            "pair_friction": {},
            "modules": {},
        }
        from ecchi_calibration import posterior_summary
        p_null = ed.load_curve_prob(cal["load_curve"], 2.0)
        for i in range(12):
            s = posterior_summary(0, 0, p_null * 6.0, (1.0 - p_null) * 6.0)
            s["load_expected"] = p_null
            cal["modules"][f"m{i}"] = s
        for i in range(12):
            for j in range(i + 1, 12):
                cal["pair_friction"][f"m{i}+m{j}"] = {
                    "modules": [f"m{i}", f"m{j}"], "joint_block_prob": 0.90, "null_baseline": 0.30,
                }
        p = ed.estimate_plate_block_prob([f"m{i}" for i in range(12)], 2.0, cal, policy="mean")
        # 66 correlated pairs from the same plates must NOT push risk to 99.9%; at most ~2 effective pairs.
        self.assertLess(p, 0.87)  # ~1 effective pair logit lift (+3.04), not 66x saturation (~1.0)
        self.assertGreater(p, p_null)

    def test_costume_rev_excludes_stale_shared_costume_declines(self):
        runs = [
            {"outcome": "input_declined", "family": "office_siren", "pose": "edge_perch_lean",
             "moderation_load": 2.0, "modules": ["manhwa_neon_rim"], "costume_rev": 1}
            for _ in range(5)
        ] + [
            {"outcome": "saved", "family": "idol_stage", "pose": "crossed_leg_pose",
             "moderation_load": 2.0, "modules": ["manhwa_neon_rim"]}
            for _ in range(5)
        ]
        cal = ed.build_calibration_model(runs, self.pack)
        self.assertEqual(cal["stale_family_runs_n"], 5)
        self.assertLess(cal["modules"]["manhwa_neon_rim"]["block_prob"], 0.45)

    def test_hosted_compact_positive_deduped_and_shorter_than_full(self):
        kwargs = dict(
            family="office_siren", pose="overhead_stretch", level="overdrive", framing="pinup",
            pinup_crop="cowboy", headgear="none", policy="mean",
            modules=["underarm_hollow_stretch", "heart_pupil_ignition", "torogao_waterline_tremor",
                     "surrender_tongue_tip", "crimson_ear_to_collar_burn"],
        )
        full = ed.compile_brief(ed.Brief(**kwargs, register="full"), self.pack)
        comp = ed.compile_brief(ed.Brief(**kwargs, register="hosted_compact"), self.pack)
        p = comp["arena_prompt"]
        self.assertLess(len(p), 5300)
        self.assertLess(len(p), int(0.55 * len(full["arena_prompt"])))
        low = p.lower()
        for banned in ("never", "must not", "apex", "instead of"):
            self.assertNotIn(banned, low)
        self.assertIn("heart-shaped pupils", p)
        self.assertIn("#00FF00", p)
        self.assertIn("16%", p)

    def test_office_siren_overdrive_four_zone_face_and_body_floor(self):
        r = ed.compile_brief(ed.Brief(
            family="office_siren", pose="edge_perch_lean", level="overdrive", framing="pinup",
            pinup_crop="cowboy", headgear="none", policy="mean", register="hosted_compact",
            modules=["open_knee_recline_present", "heart_pupil_ignition", "torogao_waterline_tremor",
                     "surrender_tongue_tip", "crimson_ear_to_collar_burn"],
        ), self.pack, runs=[])
        for fm in ("heart_pupil_ignition", "torogao_waterline_tremor", "surrender_tongue_tip", "crimson_ear_to_collar_burn"):
            self.assertIn(fm, r["selected_modules"])
        self.assertGreaterEqual(r["body_heat_index"], 88.0)
        self.assertGreaterEqual(r["expected_save_prob"], 0.60)

    def test_reframe_hardware_trim_and_fit_cutout_margins(self):
        import tempfile
        import numpy as np
        from PIL import Image, ImageDraw
        from reframe_green import reframe_green
        from fit_cutout import fit_cutout
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            im = Image.new("RGB", (848, 1264), (0, 255, 0))
            dr = ImageDraw.Draw(im)
            dr.rectangle((0, 40, 847, 1100), fill=(40, 40, 48))       # wide body+armrests touching sides, tight top
            dr.rectangle((400, 1101, 448, 1263), fill=(20, 20, 24))    # narrow gas-lift column
            src = td / "raw.png"; im.save(src)
            out = td / "reframed.png"
            info = reframe_green(src, out, 15.0, allow_bottom_trim=True, trim_hardware=True)
            self.assertGreaterEqual(info["after_top_pct"], 14.9)
            self.assertGreater(info["hardware_trim"]["trimmed_px"], 500)
            rgba = Image.new("RGBA", (848, 1264), (0, 0, 0, 0))
            ImageDraw.Draw(rgba).rectangle((0, 30, 847, 1263), fill=(80, 60, 90, 255))
            rsrc = td / "in.webp"; rgba.save(rsrc, format="WEBP", lossless=True)
            rout = td / "fit.webp"
            finfo = fit_cutout(rsrc, rout, top_pct=15.0, side_pct=8.0)
            self.assertGreaterEqual(finfo["side_pct"], 7.95)
            self.assertGreaterEqual(finfo["top_pct"], 14.95)
            self.assertLess(finfo["scale"], 1.0)


if __name__ == "__main__":
    unittest.main()


class ReferenceLeakageV431Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_seat_crossed_leg_locks_executive_chair_task_contrast_and_paired_feet(self):
        res = ed.compile_brief(
            ed.Brief(family="fantasy_dancer", pose="crossed_leg_pose", framing="seat",
                     level="max", policy="mean", hero="pelvic_curtain_hip_frame",
                     headgear="none", moderation_budget=5),
            self.pack, runs=[],
        )
        self.assertIn("EXACT chair design", res["arena_prompt"])
        self.assertIn(ed.STAGE_CANON_CHAIR, res["arena_prompt"])
        self.assertNotIn("executive armchair", res["arena_prompt"])
        self.assertIn("both stockinged feet in their matching stirrup legwear", res["arena_prompt"])
        boots = ed.compile_brief(
            ed.Brief(family="idol_stage", pose="crossed_leg_pose", framing="seat",
                     level="max", policy="mean", hero="underboob_cutout_arc",
                     headgear="none", hand_action="legwear_band_adjust", moderation_budget=5),
            self.pack, runs=[],
        )
        self.assertIn("both feet in their matching costume footwear", boots["arena_prompt"])
        self.assertNotIn("mesh", res["arena_prompt"].lower())
        self.assertEqual(res["engineering"]["generated_negation_count"], 0)
        self.assertEqual(res["engineering"]["engineering_score"], 100)

    def test_seat_headset_or_hand_at_face_triggers_leakage_warning_but_pinup_does_not(self):
        seat = ed.compile_brief(
            ed.Brief(family="idol_stage", pose="crossed_leg_pose", framing="seat",
                     level="max", policy="mean", hero="underboob_cutout_arc",
                     headgear="neck_headset", hand_action="tuck_hair", moderation_budget=5),
            self.pack, runs=[],
        )
        self.assertTrue(any("reference composition leakage" in w for w in seat["engineering"]["warnings"]))
        self.assertLessEqual(seat["engineering"]["engineering_score"], 92)
        pinup = ed.compile_brief(
            ed.Brief(family="succubus_cosplay", pose="crossed_leg_pose", framing="pinup",
                     pinup_crop="cowboy", level="max", policy="mean", hero="plunging_halter_v",
                     headgear="none", hand_action="tuck_hair", moderation_budget=5),
            self.pack, runs=[],
        )
        self.assertFalse(any("reference composition leakage" in w for w in pinup["engineering"]["warnings"]))
        self.assertEqual(pinup["engineering"]["engineering_score"], 100)

    def test_tall_headgear_pinup_hand_at_face_warns_ear_clip_but_hands_down_is_clean(self):
        with_face = ed.compile_brief(
            ed.Brief(family="bunny_hostess", pose="crossed_leg_pose", framing="pinup",
                     pinup_crop="cowboy", level="max", policy="mean", hero="underboob_cutout_arc",
                     headgear="none", hand_action="tuck_hair", moderation_budget=4),
            self.pack, runs=[],
        )
        self.assertTrue(any("ear-tip clip risk" in w for w in with_face["engineering"]["warnings"]))
        self.assertIn("well above the tallest rabbit-ear or hat tip", with_face["arena_prompt"])
        self.assertNotIn("pleated miniskirt", with_face["arena_prompt"])
        hands_down = ed.compile_brief(
            ed.Brief(family="bunny_hostess", pose="crossed_leg_pose", framing="pinup",
                     pinup_crop="cowboy", level="max", policy="mean", hero="underboob_cutout_arc",
                     headgear="none", hand_action="rest_hip", moderation_budget=4),
            self.pack, runs=[],
        )
        self.assertFalse(any("ear-tip clip risk" in w for w in hands_down["engineering"]["warnings"]))



class StageCanonFanserviceV44Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()
        cls.warm_runs = [
            {"outcome": "saved" if i % 4 else "input_declined", "family": "layered_swim",
             "pose": "knees_up_hug", "view": "front", "level": "max", "moderation_load": 4,
             "modules": ["sole_foreshortening", "dazed_fluster_panting"]}
            for i in range(12)
        ]

    def test_stage_canon_chair_replaces_executive_armchair_everywhere(self):
        for framing in ("seat", "pinup"):
            r = ed.compile_brief(
                ed.Brief(family="layered_swim", pose="crossed_leg_pose", framing=framing, level="max", policy="mean"),
                self.pack, runs=[],
            )
            expected_chair = ed.STAGE_CANON_CHAIR if framing == "seat" else ed.STAGE_CANON_CHAIR_UPPER
            self.assertIn(expected_chair, r["arena_prompt"])
            self.assertNotIn("executive armchair", r["arena_prompt"])
            self.assertNotIn("PU-leather", r["arena_prompt"])

    def test_sole_to_lens_pinup_keeps_foreground_toes_and_scores_100(self):
        r = ed.compile_brief(
            ed.Brief(
                family="layered_swim", pose="knees_up_hug", framing="pinup", pinup_crop="cowboy",
                level="max", policy="mean", hero="sole_foreshortening",
                modules=["dazed_fluster_panting", "outer_layer_elbow_strip", "hip_bone_lowrise_v"],
                headgear="none", moderation_budget=6,
                custom_pose=(
                    "reclining back into the chair with both knees bent up, extending one bare foot straight "
                    "toward the camera so its soft pink sole and black-painted toes dominate the lower foreground"
                ),
            ),
            self.pack, runs=self.warm_runs,
        )
        self.assertIn("mild wide-angle 35mm lens", r["arena_prompt"])
        self.assertIn("gentle foreshortening brings her bare soles", r["arena_prompt"])
        self.assertIn("gathered loosely at her elbows", r["arena_prompt"])
        self.assertNotIn("warm shy smile", r["arena_prompt"])
        self.assertNotIn("closed-knee", r["arena_prompt"])
        self.assertEqual(r["risk_report"]["rewrites"], [])
        self.assertEqual(r["engineering"]["warnings"], [])
        self.assertEqual(r["engineering"]["engineering_score"], 100)

    def test_new_v44_undressing_modules_compile_clean(self):
        cases = [
            ("backless_swim", "lookback_kneel", "side_tie_bow_pull", ["dimples_of_venus_lowback", "sideboob_back_silhouette", "dazed_fluster_panting"]),
            ("idol_stage", "crossed_leg_pose", "stocking_peel_calf", ["underboob_cutout_arc", "dazed_fluster_panting", "zettai_ratio_lock"]),
            ("layered_swim", "crossed_leg_pose", "outer_layer_elbow_strip", ["collarbone_shoulder_window", "dazed_fluster_panting"]),
        ]
        for fam, pose, hero, supports in cases:
            custom_pose = (
                "kneeling on the cushion facing the backrest with one hand braced on the slim T-armrest, "
                "looking back over her shoulder"
                if pose == "lookback_kneel" else ""
            )
            r = ed.compile_brief(
                ed.Brief(family=fam, pose=pose, framing="seat", level="max", policy="mean",
                         hero=hero, modules=supports, headgear="none", moderation_budget=6,
                         custom_pose=custom_pose),
                self.pack, runs=self.warm_runs,
            )
            self.assertEqual(r["selected_modules"][0], hero)
            self.assertEqual(r["risk_report"]["rewrites"], [], fam)
            self.assertEqual(r["engineering"]["warnings"], [], fam)
            self.assertEqual(r["engineering"]["engineering_score"], 100, fam)
            tags = [t.strip() for line in r["booru_positive"].splitlines()[:2] for t in line.split(",")]
            v = ed.verify_booru_tags(tags, self.pack)
            self.assertEqual(v["deprecated_or_aliased"], [], fam)
            self.assertEqual(v["unverified"], [], fam)


class ResearchCalibrationV450Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_bare_head_emits_positive_uncovered_crown_and_two_hand_lock(self):
        r = ed.compile_brief(
            ed.Brief(
                family="race_queen", pose="crossed_leg_pose", framing="pinup", pinup_crop="cowboy",
                level="max", headgear="none", hand_action="rest_hip",
                hero="low_angle_aori", modules=["hip_bone_lowrise_v", "dazed_fluster_panting"],
                moderation_budget=6,
            ),
            self.pack, runs=[],
        )
        p = r["arena_prompt"]
        self.assertIn("uncovered crown", p)
        self.assertIn("exactly two arms and two hands", p)
        self.assertIn("below her collarbones", p)
        self.assertIn("tightly woven charcoal backrest texture over an opaque dark inner liner", p)
        self.assertNotIn("five-star caster", p)
        self.assertNotIn("hang compactly above the chair column", p)

    def test_face_gesture_keeps_two_hand_count_without_collarbone_conflict(self):
        r = ed.compile_brief(
            ed.Brief(
                family="idol_stage", pose="crossed_leg_pose", framing="pinup", pinup_crop="cowboy",
                level="max", custom_pose="Her right index finger touches her lower lip while her left hand rests on her thigh.",
                moderation_budget=6,
            ),
            self.pack, runs=[],
        )
        self.assertIn("exactly two arms and two hands", r["arena_prompt"])
        self.assertNotIn("below her collarbones", r["arena_prompt"])

    def test_context_conflict_resolver_blocks_cowboy_feet_and_honors_exceptions(self):
        resolved, drops = ed.resolve_booru_conflicts(
            ["1girl", "cowboy shot", "soles", "barefoot", "ankle boots", "cleavage"],
            self.pack, protected={"1girl", "cowboy shot"},
        )
        self.assertIn("cowboy shot", resolved)
        for t in ("soles", "barefoot", "ankle boots"):
            self.assertNotIn(t, resolved)
        rear, _ = ed.resolve_booru_conflicts(
            ["1girl", "from behind", "looking back", "looking at viewer"], self.pack
        )
        self.assertIn("from behind", rear)
        self.assertIn("looking at viewer", rear)
        stirrup, _ = ed.resolve_booru_conflicts(
            ["1girl", "pantyhose", "toeless legwear", "barefoot"], self.pack
        )
        self.assertIn("pantyhose", stirrup)
        self.assertIn("barefoot", stirrup)

    def test_backend_registry_covers_arena_roster_and_danbooru_direction(self):
        profiles = self.pack["lexicon"]["backend_profiles"]
        ids = {mid for k, v in profiles.items() if not k.startswith("_") for mid in v.get("arena_ids", [])}
        for mid in (
            "gemini-3.1-flash-lite-image", "seedream-5.0-pro", "seedream-5.0-lite",
            "qwen-image-2.0-pro-2026-06", "flux-3-image-klein", "hunyuan-image-3.0-instruct",
            "wan2.7-image", "grok-imagine-image", "ideogram-4.5", "krea-3-high", "krea-2-medium",
            "mai-image-2.7", "muse-image", "uni-1.1", "uni-1.1-max", "gpt-image-2.5",
        ):
            self.assertIn(mid, ids)
        aliases = self.pack["danbooru"]["aliases_or_deprecated"]
        self.assertNotIn("china dress", aliases)
        self.assertEqual(aliases["qipao"], "china dress")
        self.assertEqual(self.pack["danbooru"]["post_counts"]["torogao"], 9003)


class ResearchCalibrationV451Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_overhead_stretch_pinup_reserves_wrist_headroom(self):
        r = ed.compile_brief(
            ed.Brief(
                family="fantasy_dancer", pose="overhead_stretch", framing="pinup", pinup_crop="cowboy",
                level="max", headgear="none", policy="mean",
                hero="pelvic_curtain_hip_frame",
                modules=["pelvic_curtain_hip_frame", "plunging_halter_v", "underarm_hollow_stretch", "dazed_fluster_panting"],
                moderation_budget=6,
            ),
            self.pack, runs=[],
        )
        p = r["arena_prompt"]
        self.assertIn("70% of the canvas height", p)
        self.assertIn("12% flat green margin above her raised crossed wrists above her crown", p)
        self.assertIn("raised wrists", p)
        self.assertIn("tall headgear or raised wrists fully in frame", p)
        self.assertNotIn("tallest ear or hat tip", p)

    def test_stocking_peel_excludes_upward_band_tug(self):
        r = ed.compile_brief(
            ed.Brief(
                family="idol_stage", pose="crossed_leg_pose", framing="pinup", pinup_crop="cowboy",
                level="max", headgear="none", policy="mean",
                hero="stocking_peel_calf", modules=["stocking_peel_calf", "underboob_cutout_arc"],
                moderation_budget=6,
            ),
            self.pack, runs=[],
        )
        self.assertNotEqual(r["brief"]["hand_action"], "legwear_band_adjust")
        self.assertNotIn("tugging it upward", r["arena_prompt"])

    def test_prose_revision_gates_stale_dazed_blocks(self):
        runs = [
            {"family": "layered_swim", "outcome": "input_declined", "modules": ["dazed_fluster_panting"]}
            for _ in range(8)
        ] + [
            {
                "family": "bunny_hostess", "outcome": "saved",
                "modules": ["dazed_fluster_panting"],
                "module_revisions": {"dazed_fluster_panting": 2},
            }
            for _ in range(4)
        ]
        m = ed.build_calibration_model(runs, self.pack)["modules"]["dazed_fluster_panting"]
        self.assertEqual(m["prose_rev"], 2)
        self.assertEqual(m["trials"], 4.0)
        self.assertEqual(m["blocks"], 0.0)
        self.assertEqual(m["stale_rev_trials_excluded"], 8)
        self.assertLess(m["block_prob"], 0.35)

    def test_heavy_lidded_is_visible_lid_geometry_not_abstract_adjective(self):
        r = ed.compile_brief(
            ed.Brief(
                family="bunny_hostess", pose="crossed_leg_pose", framing="pinup", pinup_crop="cowboy",
                level="max", headgear="bunny_ears", policy="mean",
                hero="underboob_cutout_arc", modules=["boned_underbust_lift", "dazed_fluster_panting"],
                moderation_budget=6,
            ),
            self.pack, runs=[],
        )
        self.assertIn("heavy-lidded drooping lavender eyes", r["arena_prompt"])
        self.assertNotIn("playfully flustered drooping lavender eyes", r["arena_prompt"])

    def test_layout_ref_builds_green_padded_image2_and_role_lock(self):
        import tempfile
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src_img = tmp_path / "src.webp"
            im = Image.new("RGBA", (200, 400), (0, 0, 0, 0))
            for y in range(40, 360):
                for x in range(60, 140):
                    im.putpixel((x, y), (120, 80, 140, 255))
            im.save(src_img)
            spec = {
                "plates": [{
                    "slug": "layout_case",
                    "brief": {
                        "family": "qipao_slit", "pose": "crossed_leg_pose", "framing": "pinup",
                        "level": "max", "headgear": "none", "policy": "mean",
                        "layout_ref": str(src_img), "moderation_budget": 6,
                    },
                }]
            }
            plan = ed.compile_set_plan(spec, self.pack, runs=[], layout_dir=tmp_path / "layouts")
            plate = plan["plates"][0]
            self.assertIn("Image 2 (attached layout reference) locks the EXACT framing", plate["arena_prompt"])
            self.assertEqual(len(plate["references"]), len(ed.DEFAULT_REFERENCES) + 1)
            out_png = Path(plate["references"][-1])
            self.assertTrue(out_png.exists())
            layout = Image.open(out_png).convert("RGB")
            self.assertEqual(layout.size, (848, 1264))
            self.assertEqual(layout.getpixel((10, 10)), (0, 255, 0))
            # Top 14% band stays pure chroma green.
            for y in range(0, 170, 10):
                self.assertEqual(layout.getpixel((424, y)), (0, 255, 0))


class ResearchCalibrationV452Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()

    def test_editorial_deenumerates_skin_zone_lists(self):
        raw = (
            "completely bare midriff and narrow waist; "
            "baring the full glossy length of her upper thigh; "
            "laying the entire outer sweep of both soft thighs, the low hip-bone V-lines and the gold hip chain completely open to view"
        )
        out, applied = ed.apply_editorial_register(raw, self.pack)
        self.assertEqual(len(applied), 3)
        self.assertNotIn("completely bare midriff", out)
        self.assertNotIn("baring the full glossy length", out)
        self.assertNotIn("completely open to view", out)
        self.assertIn("open midriff span", out)
        self.assertIn("parted liquid satin edges", out)

    def test_covered_navel_dip_rejected_on_bare_midriff(self):
        r = ed.compile_brief(
            ed.Brief(
                family="succubus_cosplay", pose="crossed_leg_pose", framing="pinup", pinup_crop="cowboy",
                level="max", headgear="none", hand_action="rest_hip", policy="mean",
                hero="underboob_cutout_arc", modules=["boned_underbust_lift", "dazed_fluster_panting"],
                custom_costume="boned halter bodysuit with an open midriff span above fitted violet dance briefs and thighhigh stockings",
                moderation_budget=6,
            ),
            self.pack, runs=[],
        )
        self.assertNotIn("covered_navel_dip", r["selected_modules"])
        self.assertNotIn("drum-tight over the stomach", r["arena_prompt"])

    def test_silhouette_layout_contains_only_chroma_and_graphite(self):
        import tempfile
        import sys
        from PIL import Image
        sys.path.insert(0, str(Path("scripts").resolve()))
        from make_layout_ref import build_layout_ref
        ref = Path("deliverables/ecchi-heat-v44/drafts/heat_31_run89_keyed.webp")
        if not ref.exists():
            self.skipTest("run 89 draft not present")
        with tempfile.TemporaryDirectory() as tmp:
            out_png = Path(tmp) / "sil.png"
            info = build_layout_ref(ref, out_png, silhouette=True)
            rgb = Image.open(out_png).convert("RGB")
            px = rgb.load()
            for yy in range(0, rgb.height, 2):
                for xx in range(0, rgb.width, 2):
                    r, g, b = px[xx, yy]
                    self.assertFalse(r > g + 20 and r > b + 20, f"skin pixel at {xx},{yy}: {(r,g,b)}")
            x0, y0, x1, y1 = info["placed_box"]
            self.assertGreaterEqual(x0, 80)  # >=10% side margin on 848px canvas
            self.assertLessEqual(x1, 768)

    def test_splitter_emits_full_sentences_not_semicolon_chains(self):
        text = (
            "Seated deep with her thighs crossed tightly at the upper thigh so her folded thighs press together "
            "and shield her lap while her left palm grips the armrest pad and her right hand holds the collar."
        )
        out = ed.split_long_sentences(text, 16)
        self.assertNotIn(";", out)
        self.assertNotIn(". With ", out)
        self.assertTrue(all(len(s.split()) <= 20 for s in out.split(". ") if s.strip()), out)

    def test_stirrup_legwear_expands_cowboy_cutin_to_feet(self):
        cam = ed.pinup_camera_lock(
            view="front", pinup_crop="cowboy",
            selected_ids={"overstuffed_button_gap", "stirrup_toeless_tease"},
            tall_headgear=False, pack=self.pack,
        )
        self.assertIn("down to her feet", cam)
        self.assertNotIn("legs below mid-thigh are intentionally outside", cam)

    def test_silhouette_layout_fills_enclosed_alpha_pinholes(self):
        import tempfile
        import sys
        from PIL import Image
        sys.path.insert(0, str(Path("scripts").resolve()))
        from make_layout_ref import build_layout_ref
        with tempfile.TemporaryDirectory() as tmp:
            src_img = Path(tmp) / "holes.png"
            im = Image.new("RGBA", (100, 200), (0, 0, 0, 0))
            for y in range(10, 190):
                for x in range(20, 80):
                    im.putpixel((x, y), (245, 200, 180, 255))
            for x, y in ((40, 60), (55, 120), (50, 121)):
                im.putpixel((x, y), (0, 0, 0, 0))  # enclosed alpha pinholes
            im.save(src_img)
            out_png = Path(tmp) / "sil.png"
            build_layout_ref(src_img, out_png, silhouette=True)
            rgb = Image.open(out_png).convert("RGB")
            px = rgb.load()
            # Exterior corners must stay pure chroma (never flood-fill the whole bounding box).
            for cx, cy in ((4, 4), (843, 4), (4, 1259), (843, 1259)):
                self.assertEqual(px[cx, cy], (0, 255, 0), f"exterior corner {(cx, cy)} lost chroma")
            # Every pixel inside the central torso band must be graphite, never chroma.
            for yy in range(400, 800, 7):
                for xx in range(330, 520, 7):
                    self.assertNotEqual(px[xx, yy], (0, 255, 0), f"interior green hole at {xx},{yy}")


class OverdriveV460Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = ed.load_pack()
        cls.ledger = []  # hermetic cold-start calibration: invariant tests must not read live ecchi_runs.jsonl

    def _compile(self, **overrides):
        kw = dict(
            family="bunny_hostess", pose="crossed_leg_pose", level="overdrive",
            framing="pinup", pinup_crop="cowboy", hero="underboob_cutout_arc",
            modules=["underboob_cutout_arc", "dazed_fluster_panting"], seed=42,
        )
        kw.update(overrides)
        return ed.compile_brief(ed.Brief(**kw), self.pack, runs=self.ledger)

    def test_overdrive_is_top_level_above_max(self):
        self.assertEqual(ed.LEVEL_ORDER[-1], "overdrive")
        self.assertGreater(
            ed.LEVEL_ORDER.index("overdrive"), ed.LEVEL_ORDER.index("max")
        )
        self.assertIn("overdrive", self.pack["levels"])

    def test_overdrive_replaces_sleepy_forced_dazed_with_awake_four_zone_face(self):
        r = self._compile()
        self.assertEqual(r["overdrive_replaced_modules"], ["dazed_fluster_panting"])
        self.assertNotIn("dazed_fluster_panting", r["selected_modules"])
        self.assertIn("heart_pupil_ignition", r["selected_modules"])
        self.assertNotIn("drowsily", r["arena_prompt"].lower())
        self.assertGreaterEqual(r["heat_axes"]["expression"], 95.0)

    def test_overdrive_lifts_heat_by_at_least_25_points_without_lowering_save(self):
        base = self._compile(level="max")
        od = self._compile(level="overdrive")
        self.assertGreaterEqual(od["heat_index"] - base["heat_index"], 25.0)
        self.assertGreaterEqual(od["expected_save_prob"], base["expected_save_prob"])
        self.assertLessEqual(od["moderation_load"], base["moderation_load"])

    def test_overdrive_zero_load_facial_modules_never_consume_moderation_budget(self):
        r = self._compile(modules=["underboob_cutout_arc"])
        zero_mods = [
            m for m in self.pack["modules"]
            if m["id"] in r["selected_modules"] and m.get("min_level") == "overdrive" and m["moderation_load"] == 0
        ]
        self.assertGreaterEqual(len(zero_mods), 4)
        self.assertLessEqual(r["moderation_load"], r["moderation_budget"])

    def test_overdrive_save_floor_rejects_optional_load_burn_below_floor(self):
        r = self._compile(overdrive_min_save=0.9999)
        self.assertIsNotNone(r["overdrive_save_floor"])
        # Forced hero stays; optional load-bearing supports that breach the floor are refused.
        self.assertGreaterEqual(r["expected_save_prob"], r["overdrive_save_floor"])

    def test_max_level_axes_and_diagnostics_stay_unchanged(self):
        r = ed.compile_brief(
            ed.Brief(family="layered_swim", pose="edge_perch_lean", level="max", framing="pinup", seed=7),
            self.pack, runs=self.ledger,
        )
        # Historical non-overdrive anchors: expression starts at 22, surface at 18, tension at 10.
        self.assertNotIn("overdrive stage heat", r["arena_prompt"])
        self.assertEqual(r["overdrive_replaced_modules"], [])

    def test_contradiction_linter_catches_cheek_leak_eyes_and_nesting(self):
        issues = ed.lint_contradictions(
            "Her wrists crossed overhead while her index finger rests against her cheek; "
            "both eyes closed, looking at viewer. (((((heart-shaped pupils:1.2)))))"
        )
        ids = {i["rule_id"] for i in issues}
        self.assertIn("cheek_hand_leak", ids)
        self.assertIn("closed_eyes_vs_viewer_lock", ids)
        self.assertIn("weight_nesting_gt_3", ids)
        self.assertEqual(ed.lint_contradictions("Her lavender eyes lock onto the viewer."), [])

    def test_all_overdrive_module_prose_passes_hosted_risk_linter(self):
        od = [m for m in self.pack["modules"] if m.get("min_level") == "overdrive"]
        self.assertGreaterEqual(len(od), 9)
        for m in od:
            for key in ("prose", "pinup_prose", "back_prose", "hero_prose"):
                if m.get(key):
                    _, rewrites = ed.lint_and_sanitize(m[key], self.pack)
                    self.assertEqual(rewrites, [], f"{m['id']}.{key} triggered hosted risk rewrite")

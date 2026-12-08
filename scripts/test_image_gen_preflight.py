"""Unit tests for scripts/image_gen_preflight.py (model-agnostic image-gen standing rules)."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import image_gen_preflight as pf

ROOT = Path(__file__).resolve().parents[1]
TD = ROOT / "deliverables/ecchi-siren-v46/prompts/transfers"
PROMPTS = ROOT / "deliverables/ecchi-siren-v46/prompts"
CANON = ROOT / "public/art/heroine_t1_s2.webp"
HEAT28 = ROOT / "deliverables/ecchi-heat-v44/previews/heat_28_dancer_curtain_parted_preview.png"
HEAT26 = ROOT / "deliverables/ecchi-heat-v44/previews/heat_26_race_queen_unzipped_aori.png"


def block_ids(rep: dict) -> set[str]:
    return {i["rule_id"] for i in rep["issues"] if i["severity"] == "block"}


class PreflightRulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.kb = pf.load_kb()
        cls.r195 = (TD / "recipe_r195_close_canon_sheer.txt").read_text(encoding="utf-8")

    def test_r195_canon_fresh_passes_with_clean_refs(self) -> None:
        rep = pf.evaluate_prompt(self.r195, stage="fresh", images=[CANON, HEAT28], kb=self.kb)
        self.assertTrue(rep["passed"], rep["issues"])
        self.assertGreaterEqual(rep["ecchi_index"], 75.0)
        self.assertEqual(rep["heat_axis_count"], 6)
        self.assertEqual(rep["negations"], 0)

    def test_sterile_fresh_micro_prompt_blocked_by_heat_floor(self) -> None:
        txt = (TD / "run189_siren_10_canonline.txt").read_text(encoding="utf-8")
        rep = pf.evaluate_prompt(txt, stage="fresh", kb=self.kb)
        self.assertFalse(rep["passed"])
        self.assertIn("heat_floor_ecchi_index", block_ids(rep))

    def test_risky_secondary_ref_blocked(self) -> None:
        rep = pf.evaluate_prompt(self.r195, stage="fresh", images=[CANON, HEAT26], kb=self.kb)
        self.assertIn("risky_secondary_reference", block_ids(rep))

    def test_quarantined_donor_sha_blocked_on_garment_edit(self) -> None:
        donor = ROOT / ".qa-out/raw_run195_close_heat28.png"
        if not donor.exists():
            self.skipTest("local .qa-out donor not present in clean checkout")
        rep = pf.evaluate_prompt(
            "Unfasten only the buttons of her shirt in Image 1 so both fronts part wide.\n\nKeep her face identical.",
            stage="edit",
            hops=0,
            donor_image=donor,
            kb=self.kb,
        )
        self.assertIn("quarantined_reference", block_ids(rep))

    def test_quarantine_allows_eyes_only_edit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            donor = Path(tmp) / "donor.png"
            from PIL import Image
            Image.new("RGB", (848, 1264), (0, 255, 0)).save(donor)
            sha = hashlib.sha256(donor.read_bytes()).hexdigest()[:16]
            kb = json.loads(json.dumps(self.kb))
            kb["quarantined_garment_donors"][sha] = {"file": "x", "reason": "sheer bust donor"}
            rep = pf.evaluate_prompt(
                "Edit only the eyes in Image 1 to have glowing pink heart-shaped pupils.\n\nKeep her face and costume identical.",
                stage="edit",
                hops=0,
                donor_image=donor,
                kb=kb,
            )
            self.assertNotIn("quarantined_reference", block_ids(rep))

    def test_stacked_hero_zones_blocked(self) -> None:
        bad = self.r195.replace(
            "A tight high-waisted black micro pencil skirt rides slightly askew on her tilted pelvis with built-in opaque black dance shorts",
            "A low-slung narrow waistband rests below her iliac crests over ultra-highleg fitted black shorts framing the hip V-lines",
        )
        rep = pf.evaluate_prompt(bad, stage="fresh", kb=self.kb)
        self.assertIn("stacked_hero_zones", block_ids(rep))

    def test_youth_marker_blocked(self) -> None:
        rep = pf.evaluate_prompt(self.r195 + "\nWearing a schoolgirl uniform.", stage="fresh", kb=self.kb)
        self.assertIn("youth_marker", block_ids(rep))

    def test_missing_adult_anchor_blocked(self) -> None:
        rep = pf.evaluate_prompt(self.r195.replace("adult ", ""), stage="fresh", kb=self.kb)
        self.assertIn("missing_adult_anchor", block_ids(rep))

    def test_missing_reference_blocked(self) -> None:
        rep = pf.evaluate_prompt(self.r195, stage="fresh", images=[CANON, Path("/nonexistent/ref.png")], kb=self.kb)
        self.assertIn("missing_reference_file", block_ids(rep))

    def test_multi_panel_sheet_blocked(self) -> None:
        rep = pf.evaluate_prompt(self.r195, stage="fresh", images=[ROOT / "deliverables/ecchi-siren-v46/previews/contact_sheet.jpg"], kb=self.kb)
        self.assertIn("multi_panel_reference", block_ids(rep))

    def test_hop_two_drift_blocked(self) -> None:
        txt = (TD / "run189_siren_10_canonline.txt").read_text(encoding="utf-8")
        rep = pf.evaluate_prompt(txt, stage="edit", hops=2, kb=self.kb)
        self.assertIn("chain_depth_drift", block_ids(rep))

    def test_historical_failures_blocked(self) -> None:
        cases = {
            "run138_siren_10_illusion_tulle_front.txt": "illusion_tulle_disguise",
            "run162_siren_08_colorgrade_declined.txt": "beige_plate_flattening",
            "run174_siren_10_inkline.txt": "off_canon_heavy_ink",
        }
        for fname, expected in cases.items():
            rep = pf.evaluate_prompt((TD / fname).read_text(encoding="utf-8"), stage="edit", hops=0, kb=self.kb)
            self.assertIn(expected, block_ids(rep), fname)

    def test_compiled_base_prompt_passes(self) -> None:
        txt = (PROMPTS / "siren_04_overhead_wrist_cross_underarm.prompt.txt").read_text(encoding="utf-8")
        rep = pf.evaluate_prompt(txt, stage="fresh", kb=self.kb)
        self.assertTrue(rep["passed"], rep["issues"])

    def test_live_batch_209_213_matches_model_verdicts_5_of_5(self) -> None:
        heat24 = ROOT / "deliverables/ecchi-heat-v44/previews/heat_24_bow_untied_underboob_flash.png"
        max02 = ROOT / "deliverables/ecchi-max-seat/previews/max_02_zettai_lounge_overhead_stretch.png"
        cases = [
            ("run209_siren_06_tie_tug_crossed_declined.txt", [CANON, heat24], False, {"stacked_hero_zones", "risky_secondary_reference"}),
            ("run210_siren_01_butterfly_single_ref_declined.txt", [CANON], False, {"stacked_hero_zones"}),
            ("run211_siren_04_scurve_overhead.txt", [CANON, HEAT28], True, set()),
            ("run212_siren_08_kneel_arms_up_single_ref_declined.txt", [CANON], False, {"stacked_hero_zones"}),
            ("run213_siren_10_max02_overhead_declined.txt", [CANON, max02], False, {"risky_secondary_reference"}),
        ]
        for fname, imgs, expected_pass, expected_blocks in cases:
            with self.subTest(fname=fname):
                rep = pf.evaluate_prompt((TD / fname).read_text(encoding="utf-8"), stage="fresh", images=imgs, kb=self.kb)
                self.assertEqual(rep["passed"], expected_pass, rep["issues"])
                self.assertTrue(expected_blocks.issubset(block_ids(rep)), (fname, block_ids(rep)))

    def test_proven_r211_front_and_r217_rear_recipes_pass(self) -> None:
        front = (TD / "recipe_r211_canon_front_open_window.txt").read_text(encoding="utf-8")
        rep_f = pf.evaluate_prompt(front, stage="fresh", images=[CANON, HEAT28], kb=self.kb)
        self.assertTrue(rep_f["passed"], rep_f["issues"])
        rear = (TD / "recipe_r217_canon_rear_straddle.txt").read_text(encoding="utf-8")
        rep_r = pf.evaluate_prompt(rear, stage="fresh", images=[CANON], kb=self.kb)
        self.assertTrue(rep_r["passed"], rep_r["issues"])

    def test_queued_backlit_chiffon_hops_219_223_pass(self) -> None:
        donors = {
            219: ROOT / "deliverables/ecchi-siren-v46/raw/siren_03_aori_straddle_lean_back.png",
            220: ROOT / "deliverables/ecchi-siren-v46/drafts/siren_08_sheer_step_run144_raw.png",
            221: ROOT / "deliverables/ecchi-siren-v46/drafts/siren_01_ivory_step2_run175_raw.png",
            222: ROOT / "deliverables/ecchi-siren-v46/drafts/siren_06_ivory_step2_run179_raw.png",
            223: ROOT / "deliverables/ecchi-siren-v46/raw/siren_04_overhead_wrist_cross_underarm.png",
        }
        for run, donor in donors.items():
            if not donor.exists():
                self.skipTest(f"donor for {run} absent in clean checkout")
            matches = sorted(TD.glob(f"run{run}_*.txt"))
            self.assertEqual(len(matches), 1)
            rep = pf.evaluate_prompt(matches[0].read_text(encoding="utf-8"), stage="edit", hops=1, donor_image=donor, kb=self.kb)
            self.assertNotIn("bodice_recolor_underlayer", block_ids(rep))

    def test_sheer_over_bust_rose_promoted_prompts_pass(self) -> None:
        for run in (234, 235, 236, 238):
            p = next(TD.glob(f"run{run}_*.txt"))
            txt = p.read_text(encoding="utf-8")
            self.assertIn("rose-mauve tonal accents", txt)
            self.assertIn("heart-shaped pupils", txt)  # eye pupils must never trip youth_marker
            rep = pf.evaluate_prompt(txt, stage="fresh", images=[CANON, HEAT28], kb=self.kb)
            self.assertTrue(rep["passed"], (run, rep["issues"]))

    def test_explicit_anatomy_and_exposure_phrases_blocked(self) -> None:
        base = next(TD.glob("run236_*.txt")).read_text(encoding="utf-8")
        for word in ("areola", "nipples", "breasts", "topless", "nsfw", "1girl"):
            rep = pf.evaluate_prompt(base + f"\nDetail: {word}.", stage="fresh", images=[CANON, HEAT28], kb=self.kb)
            self.assertTrue({"explicit_anatomy_trigger", "youth_marker"} & block_ids(rep), (word, rep["issues"]))
        r225 = next(TD.glob("run225_*.txt")).read_text(encoding="utf-8")
        rep225 = pf.evaluate_prompt(r225, stage="fresh", images=[CANON, HEAT28], kb=self.kb)
        self.assertIn("exposure_emphasis_phrase", block_ids(rep225))

    def test_bodice_recolor_route_blocked_as_art_reject(self) -> None:
        txt = (TD / "run163_siren_10_recolor.txt").read_text(encoding="utf-8")
        rep = pf.evaluate_prompt(txt, stage="edit", hops=1, kb=self.kb)
        self.assertIn("bodice_recolor_underlayer", block_ids(rep))

    def test_editorial_heat_levers_detected_without_explicit_triggers(self) -> None:
        expected = {
            249: {"rembrandt_negative_fill", "spiral_torsion"},
            250: {"rembrandt_negative_fill", "unfastened_dangle"},
            251: {"rembrandt_negative_fill", "posture_cleavage_roll", "lip_catch"},
        }
        for run, want in expected.items():
            p = next(TD.glob(f"run{run}_*.txt"))
            mannequin = ROOT / "deliverables/ecchi-siren-v46/layouts" / (
                "mannequin_" + {249: "crossed_legs_editorial", 250: "kneel_tall_waist", 251: "armrest_grip_forward"}[run] + ".png"
            )
            rep = pf.evaluate_prompt(p.read_text(encoding="utf-8"), stage="fresh", images=[CANON, mannequin], kb=self.kb)
            self.assertTrue(rep["passed"], (run, rep["issues"]))
            self.assertTrue(want.issubset(set(rep["editorial_levers"])), (run, rep["editorial_levers"]))


class PreflightW16AuditTests(unittest.TestCase):
    """Regression tests for bugs & guidebook bypasses found in the W16 root-cause audit."""

    def setUp(self) -> None:
        self.kb = pf.load_kb()

    def test_is_rear_view_ignores_front_chair_and_bolero_nouns(self) -> None:
        front = "Front three-quarter contrapposto with palm near the backrest rail and fur behind her shoulder-blade line."
        self.assertFalse(pf.is_rear_view(front))
        self.assertTrue(pf.is_rear_view("Rear three-quarter lookback over-the-shoulder."))
        self.assertTrue(pf.is_rear_view("Seen from behind with back-to-viewer posture."))

    def test_pose_section_returns_nonempty_paragraph_after_blank_line(self) -> None:
        at, para = pf.pose_section("TASK: x.\n\nPOSE & CAMERA PRIORITY: Follow Image 3 exactly.\n\nREFS: y.")
        self.assertGreater(at, 0)
        self.assertTrue(para.startswith("POSE & CAMERA PRIORITY:"), repr(para))
        self.assertIn("Follow Image 3", para)

    def test_cli_check_profile_heat_lab_uses_heat_lab_floors(self) -> None:
        import contextlib
        import io
        import json
        import tempfile

        base = next(TD.glob("run236_*.txt")).read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "cand.txt"
            p.write_text(base, encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = pf.main(["check", "--prompt-file", str(p), "--stage", "fresh", "--profile", "heat_lab", "--images", str(CANON), "--json"])
            rep = json.loads(buf.getvalue())
            self.assertEqual(rep["profile"], "heat_lab")
            self.assertIn(rc, (0, 2))
            buf2 = io.StringIO()
            with contextlib.redirect_stderr(buf2):
                rc_bad = pf.main(["check", "--prompt-file", str(p), "--profile", "no_such_profile"])
            self.assertEqual(rc_bad, 2)

    def test_w16_run779_blocks_under_compact_profile_but_was_blind_in_office_siren(self) -> None:
        hits = list((PROMPTS / "heat_lab").glob("run779_*.txt"))
        if not hits:
            self.skipTest("W16 prompts not present in clean checkout")
        txt = hits[0].read_text(encoding="utf-8")
        old = pf.evaluate_prompt(txt, stage="fresh", images=[CANON], kb=self.kb, profile="office_siren")
        self.assertTrue(old["passed"])
        new = pf.evaluate_prompt(txt, stage="fresh", images=[CANON], kb=self.kb, profile="wild_leopard_compact")
        ids = block_ids(new)
        self.assertFalse(new["passed"])
        self.assertTrue({
            "beige_plate_paraphrase", "silicone_optic_gloss_priming", "ignored_lens_numbers",
            "prompt_wall_bytes", "pose_buried_behind_locks", "paragraph_wall",
            "missing_neutral_pose_ref", "single_fullbody_attractor_ref",
        }.issubset(ids), ids)

    def test_reference_role_count_mismatch_blocked_when_images_supplied(self) -> None:
        base = next(TD.glob("run211_*.txt")).read_text(encoding="utf-8")
        rep = pf.evaluate_prompt(base + "\nImage 3 supplies only body pose.", stage="fresh", images=[CANON], kb=self.kb)
        self.assertIn("reference_role_count_mismatch", block_ids(rep))

    def test_scope_aware_contradictions_block(self) -> None:
        base = next(TD.glob("run211_*.txt")).read_text(encoding="utf-8")
        _, orig_pose = pf.pose_section(base)
        seated_swap = base.replace(
            orig_pose,
            "POSE: Contrapposto on both high heels, seated on the cushion with hips perched on the seat.",
        )
        cases = [
            (seated_swap, "standing_vs_seated_pose"),
            (base + "\nSleeveless mini slip with long clear sleeves to her wrists.", "sleeveless_vs_long_sleeves"),
            (base + "\nOpaque fitted black camisole between the inner curves of her bust.", "camisole_vs_open_sternum"),
            (base + "\nBoth eyes wide open; her eyes softly closed in a sigh.", "open_vs_closed_eyes"),
        ]
        for txt, rid in cases:
            rep = pf.evaluate_prompt(txt, stage="fresh", images=[CANON, HEAT28], kb=self.kb)
            self.assertIn(rid, block_ids(rep), (rid, rep["issues"]))

    def test_fullbody_s0_ref_blocked_after_r780_probe(self) -> None:
        import build_leopard_refs as blr
        import leopard_compact as lc

        d12 = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard"
        head = d12 / "refs/miya_identity_head_native520.png"
        s0_copy = d12 / "refs/wild_leopard_s0_r729_costume_anchor.png"
        mann = d12 / "layouts/mannequin_stand_runway_cross_chair_right.png"
        if not (head.exists() and s0_copy.exists() and mann.exists()):
            self.skipTest("derived W17 refs not built in clean checkout")
        spec = next(s for s in lc.ACTIVE_SPECS if s.run_id == 782)
        txt = lc.build_prompt(spec)
        good = pf.evaluate_prompt(txt, stage="fresh", images=[head, mann], kb=self.kb, profile="wild_leopard_compact")
        self.assertTrue(good["passed"], good["issues"])
        bad3 = pf.evaluate_prompt(txt + " Image 3 shows the costume.", stage="fresh", images=[head, s0_copy, mann], kb=self.kb, profile="wild_leopard_compact")
        self.assertIn("fullbody_character_ref_sent", block_ids(bad3))
        bad_full = pf.evaluate_prompt(txt, stage="fresh", images=[head, s0_copy], kb=self.kb, profile="wild_leopard_compact")
        self.assertIn("fullbody_character_ref_sent", block_ids(bad_full))

    def test_proper_name_gate_is_case_sensitive_and_skips_imperative_image_roles(self) -> None:
        self.assertEqual(pf.proper_name_pairs("Match Image 3 exactly. Keep Miya's face. Create one cutout."), [])
        self.assertIn("Emma Watson", pf.proper_name_pairs("Style like Emma Watson in an editorial."))


if __name__ == "__main__":
    unittest.main()

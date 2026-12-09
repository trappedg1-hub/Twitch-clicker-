"""Tests for the Wild Leopard D12 ecchi/pin-up pose & adult female anime-anatomy atlas."""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

import leopard_gamedays as lg
import leopard_pose_atlas as lpa

ROOT = Path(__file__).resolve().parents[1]


class LeopardPoseAtlasTests(unittest.TestCase):
    def test_twentytwo_distinct_families_and_clean_positive_lexicon(self) -> None:
        rep = lpa.validate_atlas()
        self.assertEqual(rep["families"], 22)
        self.assertEqual(rep["distinct_signatures"], 22)
        self.assertGreaterEqual(len(rep["support_classes"]), 18)
        supports = [f["signature"][0] for f in lpa.POSE_FAMILIES.values()]
        # upright_one_leg has several variants, but every other support class is used at most twice.
        self.assertLessEqual(supports.count("upright_one_leg"), 3)

    def test_anatomy_and_anti_vstring_rules_are_explicit(self) -> None:
        a = lpa.ANATOMY_SPEC
        self.assertIn("25-year-old adult", a["adult_gate"])
        self.assertAlmostEqual(a["proportions"]["rig_ratios"]["thigh_over_shin"], 1.14, places=2)
        self.assertIn("DORSIFLEXED", a["angle_conventions_from_rig"]["ankle_deg"])
        blob = json.dumps(a, ensure_ascii=False)
        self.assertIn("ONE shallow", blob)
        self.assertIn("V-string", blob)
        self.assertIn("FIVE individually articulated", blob)
        self.assertGreaterEqual(len(lpa.TENSION_MECHANICS), 8)

    def test_written_atlas_matches_module_and_sources_are_attributed(self) -> None:
        md_path = lpa.ATLAS_DIR / "ATLAS.md"
        js_path = lpa.ATLAS_DIR / "pose_atlas.json"
        if not (md_path.exists() and js_path.exists()):
            self.skipTest("atlas artifacts absent in clean checkout (run leopard_pose_atlas.py --write)")
        payload = lpa.atlas_payload()
        self.assertEqual(md_path.read_text(encoding="utf-8"), lpa.render_markdown(payload))
        on_disk = json.loads(js_path.read_text(encoding="utf-8"))
        self.assertEqual(on_disk["pose_families"], json.loads(json.dumps(lpa.POSE_FAMILIES)))
        repos = {s["repo"] for s in lpa.SOURCES}
        self.assertIn("https://github.com/grio43/danbooru-implication-map", repos)
        self.assertIn("https://github.com/ZhUyU1997/open-pose-editor", repos)
        self.assertIn("https://github.com/BaixuanZhu/danbooru-tag-mcp", repos)

    def test_local_research_snapshot_pins_if_present(self) -> None:
        csv_path = lpa.QA_RESEARCH / "danbooru-tag-mcp/internal/vocab/data/wd-eva02-large-tagger-v3.csv"
        if not csv_path.exists():
            self.skipTest(".qa-out research cache absent (vendored upstream SHA pin still asserted)")
        self.assertEqual(hashlib.sha256(csv_path.read_bytes()).hexdigest(), lpa.WD14_EVA02_SHA256)
        feat = lpa.QA_RESEARCH / "pose_features.json"
        if feat.exists():
            self.assertEqual(json.loads(feat.read_text())["valid_count"], 407)

    def test_v8_results_and_v9_queue_reference_unique_families_and_keep_slots_unapproved(self) -> None:
        v8 = [s for s in lg.ACTIVE_SPECS if lg.builder_rev(s) == "v8"]
        v9 = [s for s in lg.ACTIVE_SPECS if lg.builder_rev(s) == "v9"]
        self.assertEqual([s.run_id for s in v8], list(range(857, 864)))
        self.assertEqual([s.run_id for s in v9], list(range(864, 871)))
        self.assertEqual(len({s.atlas_family for s in v8}), len(v8))
        self.assertEqual(len({s.atlas_family for s in v9}), len(v9))
        # v9 deploys all five previously unused families plus calm re-probes of F06 & F12.
        self.assertEqual({s.atlas_family for s in v8} - {s.atlas_family for s in v9}, {
            "F01_profile_rail_forearm_lookback", "F02_stepup_pigeon_support",
            "F04_supported_high_leg_hold", "F05_feline_arch_rail_lookback", "F07_tripod_leanback_downstage_sole",
        })
        res = {r["run"]: r["outcome"] for r in lpa.V8_BATCH_RESULTS}
        self.assertEqual(sorted(res), list(range(857, 864)))
        self.assertEqual([r for r, o in res.items() if o == "saved_reject"], [857, 858, 862])
        self.assertEqual([r for r, o in res.items() if o == "input_declined"], [859, 860, 861])
        self.assertEqual([r for r, o in res.items() if o == "transport_error"], [863])
        self.assertGreaterEqual(len(lpa.V9_POSITIVE_PATCHES), 6)
        self.assertGreaterEqual(len(lpa.V10_POSITIVE_PATCHES), 6)
        self.assertEqual(lg.USER_SELECTED_SLOTS, {"s0": 729, "s1": 821})
        for s in [*v8, *v9]:
            self.assertIsNone(lg.USER_FRONT_RUNNER_NOT_APPROVED.get(s.run_id))
            self.assertNotIn(s.run_id, lg.USER_SELECTED_SLOTS.values())

    def test_v10_batch_uses_extreme_families_unique_and_keeps_slots_unapproved(self) -> None:
        v10 = [s for s in lg.ACTIVE_SPECS if lg.builder_rev(s) == "v10"]
        self.assertEqual([s.run_id for s in v10], list(range(871, 881)))
        self.assertEqual(len({s.atlas_family for s in v10}), len(v10))
        self.assertTrue(all(s.atlas_family[:4] in ("F13_", "F14_", "F15_", "F16_", "F17_", "F18_", "F19_", "F20_", "F21_", "F22_") for s in v10))
        for s in v10:
            self.assertIn(s.atlas_family, lpa.POSE_FAMILIES)
            self.assertEqual(lg.refs_for_run(s), [lg.FACE_REF])  # identity-only face crop, not full canon
            self.assertIsNone(lg.USER_FRONT_RUNNER_NOT_APPROVED.get(s.run_id))
            self.assertNotIn(s.run_id, lg.USER_SELECTED_SLOTS.values())
        self.assertEqual(lg.USER_SELECTED_SLOTS, {"s0": 729, "s1": 821})  # user Select only


if __name__ == "__main__":
    unittest.main()

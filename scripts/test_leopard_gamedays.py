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
        self.assertEqual([s.run_id for s in lg.ACTIVE_SPECS], [*range(814, 852), *range(857, 881)])
        self.assertEqual(lg.RETIRED_PRE_SEND_RUN_IDS, (852, 853, 854, 855, 856))  # never dispatched
        self.assertEqual(
            {st: [s.run_id for s in lg.ACTIVE_SPECS if s.stage == st] for st in ("s1", "s2", "s3", "s4", "s5")},
            {
                "s1": [814, 815, 827],
                "s2": [816, 817, 824, 828, 830, 831, 832, 833, 834, 835, 836, 837, 838, 841, 842, 843, 849, 850, 851, 857, 858, 864, 865, 871, 872],
                "s3": [818, 819, 825, 844, 859, 860, 866, 867, 873, 874, 877],
                "s4": [820, 821, 826, 839, 840, 845, 846, 861, 862, 868, 869, 875, 876, 878],
                "s5": [822, 823, 829, 847, 848, 863, 870, 879, 880],
            },
        )
        self.assertEqual(
            [s.heat_step for s in lg.ACTIVE_SPECS],
            [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 2, 3, 4, 1, 2, 5, 2, 2, 2, 2, 2, 2, 2, 2, 2, 4, 4, 2, 2, 2, 3, 4, 4, 5, 5, 2, 2, 2, 2, 2, 3, 3, 4, 4, 5, 2, 2, 3, 3, 4, 4, 5, 2, 2, 3, 3, 4, 4, 3, 4, 5, 5],
        )
        self.assertEqual(lg.UNSENT_QUEUE_RUN_IDS, (871, 872, 873, 874, 875, 876, 877, 878, 879, 880))
        self.assertEqual(lg.USER_SELECTED_SLOTS, {"s0": 729, "s1": 821})  # manual user Select only
        # User self-corrected within one message: final wording = R838 closest to s2, NOT approved.
        self.assertEqual(lg.USER_FRONT_RUNNER_NOT_APPROVED, {838: "s2"})
        self.assertIn("ближе всего к s2 но ее не утверждаю", lg.LATEST_USER_QUOTE_V6)
        self.assertNotIn(838, lg.USER_SELECTED_SLOTS.values())
        self.assertIn(831, lg.SENT_V3_DECLINED_SHA256)  # sent first this turn -> input_declined
        self.assertEqual(set(lg.SENT_V4_SAVED_SHA256), {832, 833, 834})  # 3/3 v4 saved; over-smoothed anatomy per user
        self.assertEqual(set(lg.SENT_V5_DECLINED_SHA256), {835})
        self.assertEqual(set(lg.SENT_V5_SAVED_SHA256), {836, 837, 838, 839, 840})
        self.assertEqual(set(lg.SENT_V6_DECLINED_SHA256), {842, 843, 846, 848})  # left-sole mirror 0/3 + rear34 R842
        self.assertEqual(set(lg.SENT_V6_SAVED_SHA256), {841, 844, 845, 847})  # right-sole fig4 3/3 + rear34 R844
        self.assertEqual(set(lg.SENT_V7_DECLINED_SHA256), set())
        self.assertEqual(set(lg.SENT_V7_SAVED_SHA256), {849, 851})  # both visually REJECT: Day-1 relapse / drifts
        self.assertEqual(set(lg.SENT_V7_BLOCKED_SHA256), {850})  # output_blocked, NOT in input_declined pool
        self.assertEqual(set(lg.SENT_V8_DECLINED_SHA256), {859, 860, 861})  # input_declined -> pool 72 -> 75
        self.assertEqual(set(lg.SENT_V8_SAVED_SHA256), {857, 858, 862})  # all 3 visually REJECT (see outcomes)
        self.assertEqual(set(lg.SENT_V8_BLOCKED_SHA256), set())  # no output_blocked in v8
        self.assertEqual(set(lg.SENT_V8_TRANSPORT_SHA256), {863})  # transient tool failure, NOT in pool
        self.assertTrue(set(range(857, 864)) <= lg.SENT_FROZEN_RUN_IDS)
        self.assertTrue(all(lg.SENT_POOL_EXCLUSIVE_FROM[r] == 857 for r in range(857, 864)))
        self.assertEqual(set(lg.SENT_V9_DECLINED_SHA256), {864, 866, 867})  # never resend verbatim
        self.assertEqual(set(lg.SENT_V9_SAVED_SHA256), {865, 868, 869, 870})  # all visually REJECT (outcomes)
        self.assertEqual(set(lg.SENT_V9_BLOCKED_SHA256), set())
        self.assertEqual(set(lg.SENT_V9_TRANSPORT_SHA256), set())
        self.assertTrue(set(range(864, 871)) <= lg.SENT_FROZEN_RUN_IDS)
        self.assertTrue(all(lg.SENT_POOL_EXCLUSIVE_FROM[r] == 864 for r in range(864, 871)))
        self.assertEqual([lg.builder_rev(s) for s in lg.ACTIVE_SPECS if s.run_id >= 864], ["v9"] * 7 + ["v10"] * 10)
        self.assertTrue(lg.OFF_CHAIR_POSES_ALLOWED)  # user: "ну пусть не только сидит на стуле"
        self.assertIn("под платьем - ничего, это правило", lg.LATEST_USER_QUOTE_V7)
        self.assertIn("вбился в позу из 1 дня", lg.LATEST_USER_QUOTE_V8)
        self.assertIn("Прозрачность тоже есть но еще слабая", lg.LATEST_USER_QUOTE_V10)
        self.assertIn("экстремум", lg.LATEST_USER_QUOTE_V10)
        self.assertIn("создать атлас", lg.LATEST_USER_QUOTE_V8_ATLAS)
        self.assertEqual(hashlib.sha256(lg.CANON_REF.read_bytes()).hexdigest(), CANON_SHA)
        for spec in lg.ACTIVE_SPECS:
            with self.subTest(run=spec.run_id):
                self.assertTrue(spec.game_echo)
                expected_refs = [lg.CANON_REF] if spec.run_id < 871 else [lg.FACE_REF]
                self.assertEqual(lg.refs_for_run(spec), expected_refs)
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
                if lg.builder_rev(spec) in ("v5", "v6", "v7", "v8", "v9", "v10"):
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
                    if spec.run_id in (863, 870, 880):  # F12 crown-arch finales
                        self.assertIn("bolero eases", spec.pose_sentences)
                        self.assertIn("bolero eases lowest around her elbows", spec.pose_sentences)
                    if lg.builder_rev(spec) == "v10":
                        self.assertIn("heart-shaped pupils", spec.expression)
                    else:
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
                elif rev == "v6":
                    self.assertIn("at least 8% flat pure #00FF00 green on every side", spec.pose_sentences)
                    self.assertIsNone(lg.EXTENDED_LEG_TRIGGER_RE.search(spec.pose_sentences), spec.pose_sentences)
                    # Sole square to viewer's camera + 5 distinct crimson-tipped hosiery toes in near plane.
                    self.assertIn("SOLE", spec.pose_sentences)
                    self.assertRegex(spec.pose_sentences, r"viewer's camera|into the lens")
                    self.assertIn("FIVE", spec.pose_sentences)
                    self.assertIn("crimson-tipped hosiery toes", spec.pose_sentences)
                    # Open composition: thighs angle away from lower belly & single curved hem stays visible.
                    self.assertRegex(spec.pose_sentences, r"opposite (?:front cushion|backrest) corners")
                    self.assertIn("ONE thin curved upper-thigh hem", spec.pose_sentences)
                    self.assertIn("continuous warm-peach shading from sternum to hem", spec.pose_sentences)
                    # Edge-only material read: kill broad silvery sheen priming from v5.
                    self.assertIn("OPEN COMPOSITION & TRUE CLEAR DEPTH", txt)
                    self.assertIn("hairline doubled refractive contour", txt)
                    self.assertIn("thin colorless meniscus cross-section at strap and hem rims", txt)
                    self.assertIn("two tiny pinpoint sparkles sitting directly on those clear edges", txt)
                    self.assertIn("silvery sheen panels", txt)
                    self.assertIn("FIVE individually separated hosiery-sheathed toes", txt)
                    self.assertIn("keeping all five toe silhouettes distinctly articulated", txt)
                    self.assertIn("entire open warm-peach torso from collarbones to curved upper-thigh hem", txt)
                    self.assertNotIn("two short offset white specular dashes", txt)
                    self.assertNotIn("drum-smooth", txt)
                    self.assertNotIn("see-through", txt.lower())
                    self.assertLess(len(spec.pose_sentences), 1700)
                elif rev == "v7":
                    self.assertIn("at least 8% flat pure #00FF00 green on every side", spec.pose_sentences)
                    self.assertIsNone(lg.V7_TRIGGER_RE.search(spec.pose_sentences), spec.pose_sentences)
                    # Plantar underside (toes up: heel pad -> arch -> ball -> five toe pads) square to lens.
                    self.assertIn("UNDERSIDE", spec.pose_sentences)
                    self.assertIn("toes pointing up", spec.pose_sentences.lower())
                    self.assertIn("heel pad", spec.pose_sentences)
                    self.assertIn("ball pad", spec.pose_sentences)
                    self.assertIn("FIVE", spec.pose_sentences)
                    self.assertIn("crimson-tipped hosiery toe pads", spec.pose_sentences)
                    # Low right-hand bootie hold (R847 anti-cheek-hand grammar).
                    self.assertIn("RIGHT", spec.foot_action)
                    self.assertIn("lowered right", spec.foot_action)
                    self.assertIn("ONE bootie worn on a foot", spec.foot_action)
                    self.assertIn("wears ONLY its bold-leopard hosiery", spec.foot_action)
                    # Strict anti-V-string / empty-under-film shallow hem & edge-only highlights.
                    self.assertIn("ONE shallow continuous side-to-side curve at uniform height high across BOTH upper thighs", txt)
                    self.assertIn("its center front follows that same smooth shallow curve across both thighs", txt)
                    self.assertIn("fine lower-belly and hip-crease lineart right up to the single clear edge", txt)
                    self.assertIn("all clear-film highlights stay confined to hairline doubled edge contours", txt)
                    self.assertNotIn("tiny tension highlights", txt)
                    # Both-leg rosette/welt continuity + exact 2 booties anti-duplication.
                    self.assertIn("continuing uninterrupted across BOTH thighs, knees, calves, heels, arches and all five toes", txt)
                    self.assertIn("high on BOTH plush upper thighs", txt)
                    self.assertIn("Exactly TWO complete solid-black booties total exist in the scene", txt)
                    self.assertNotIn("see-through", txt.lower())
                    self.assertLess(len(spec.pose_sentences), 1800)
                elif rev == "v8":
                    import leopard_pose_atlas as lpa

                    self.assertIn(spec.atlas_family, lpa.POSE_FAMILIES)
                    self.assertIn("at least 8% flat pure #00FF00 green on every side", spec.pose_sentences)
                    self.assertIsNone(lg.V7_TRIGGER_RE.search(spec.pose_sentences), spec.pose_sentences)
                    self.assertIsNone(lg.EXTENDED_LEG_TRIGGER_RE.search(spec.pose_sentences), spec.pose_sentences)
                    self.assertIsNone(lg.V8_ATTRACTOR_RE.search(spec.pose_sentences), spec.pose_sentences)
                    # Explicit support triangle + hip azimuth / shoulder counter-turn + unequal leg heights.
                    self.assertIn("SUPPORT & GEOMETRY:", spec.pose_sentences)
                    self.assertRegex(spec.pose_sentences, r"azimuth|angle[sd]? thirty|level hips angled")
                    self.assertRegex(spec.pose_sentences, r"counter-turn|counter-turns|counter-turned")
                    self.assertIn("DORSIFLEXED", spec.pose_sentences)
                    self.assertIn("UNDERSIDE", spec.pose_sentences)
                    self.assertIn("heel pad", spec.pose_sentences)
                    self.assertIn("ball pad", spec.pose_sentences)
                    self.assertIn("FIVE", spec.pose_sentences)
                    self.assertIn("crimson-tipped hosiery toe pads", spec.pose_sentences)
                    self.assertIn("ankle DORSIFLEXED so the toes draw upward toward the shin", txt)
                    self.assertIn("soft matte plush leopard faux fur", txt)
                    self.assertIn("every bootie in frame is either that ONE worn bootie or that ONE held bootie", txt)
                    self.assertIn("reaches the ONE shallow side-to-side hem at uniform height", txt)
                    self.assertLess(len(txt.encode("utf-8")), 13000)
                    # Carry forward v7 anti-V-string + both-leg rosettes + low right-hand bootie hold.
                    self.assertIn("lowered right", spec.foot_action)
                    self.assertIn("ONE bootie worn on a foot", spec.foot_action)
                    self.assertIn("wears ONLY its bold-leopard hosiery", spec.foot_action)
                    self.assertIn("ONE shallow continuous side-to-side curve at uniform height high across BOTH upper thighs", txt)
                    self.assertIn("continuing uninterrupted across BOTH thighs, knees, calves, heels, arches and all five toes", txt)
                    self.assertIn("Exactly TWO complete solid-black booties total exist in the scene", txt)
                    self.assertNotIn("see-through", txt.lower())
                    self.assertLess(len(spec.pose_sentences), 1900)
                elif rev == "v9":
                    import leopard_pose_atlas as lpa

                    self.assertIn(spec.atlas_family, lpa.POSE_FAMILIES)
                    self.assertIn("at least 8% flat pure #00FF00 green on every side", spec.pose_sentences)
                    for rx in (lg.V7_TRIGGER_RE, lg.EXTENDED_LEG_TRIGGER_RE, lg.V8_ATTRACTOR_RE, lg.V9_ATTRACTOR_RE):
                        self.assertIsNone(rx.search(spec.pose_sentences), (spec.run_id, rx.pattern))
                    self.assertIn("SUPPORT & GEOMETRY:", spec.pose_sentences)
                    self.assertIn("BOTH hands stay low at or below shoulder height away from mouth and hair.", spec.pose_sentences)
                    self.assertRegex(spec.pose_sentences, r"azimuth")
                    self.assertRegex(spec.pose_sentences, r"counter-turn|counter-turns|counter-twist")
                    self.assertIn("DORSIFLEXED", spec.pose_sentences)
                    self.assertIn("UNDERSIDE", spec.pose_sentences)
                    self.assertIn("crimson-tipped hosiery toe pads", spec.pose_sentences)
                    # v8 empirical optics/key/hands patch (R857 latex skirt, R858 white key, R862 loincloth + cheek hand).
                    self.assertIn("full-bleed seamless flat pure #00FF00 (RGB 0, 255, 0) chroma-green backdrop", txt)
                    self.assertIn("Image 1 guides face, hair, lineart and chair finish; BOTH hands stay at or below shoulder height", txt)
                    self.assertIn("optical layer laid over her fully painted warm-peach torso", txt)
                    self.assertNotIn("ultra-thin supple film", txt)
                    self.assertIn("hairline transparent spaghetti straps tinted only by the skin beneath them", txt)
                    self.assertIn("terminates cleanly along ONE level high line immediately above BOTH wide dark-brown stocking bands at equal height left and right", txt)
                    self.assertIn("matte-satin painted anime skin", txt)
                    self.assertIn("looks slightly up along the plantar surface from rounded heel pad", txt)
                    self.assertIn("ankle DORSIFLEXED so the toes draw upward toward the shin", txt)
                    # Carry forward anti-V-string / both-leg rosettes / exact-2-bootie / low right-hand hold.
                    self.assertIn("lowered right", spec.foot_action)
                    self.assertIn("ONE bootie worn on a foot", spec.foot_action)
                    self.assertIn("wears ONLY its bold-leopard hosiery", spec.foot_action)
                    self.assertIn("ONE shallow continuous side-to-side curve at uniform height high across BOTH upper thighs", txt)
                    self.assertIn("continuing uninterrupted across BOTH thighs, knees, calves, heels, arches and all five toes", txt)
                    self.assertIn("Exactly TWO complete solid-black booties total exist in the scene", txt)
                    self.assertNotIn("see-through", txt.lower())
                    self.assertLess(len(txt.encode("utf-8")), 13000)
                    self.assertLess(len(spec.pose_sentences), 1900)
                elif rev == "v10":
                    import leopard_pose_atlas as lpa

                    self.assertIn(spec.atlas_family, lpa.POSE_FAMILIES)
                    self.assertIn("at least 8% flat", spec.pose_sentences)
                    for rx in (lg.V7_TRIGGER_RE, lg.EXTENDED_LEG_TRIGGER_RE, lg.V8_ATTRACTOR_RE, lg.V9_ATTRACTOR_RE):
                        self.assertIsNone(rx.search(spec.pose_sentences), (spec.run_id, rx.pattern))
                    self.assertIn("SUPPORT & GEOMETRY:", spec.pose_sentences)
                    self.assertIn("BOTH hands stay low at or below shoulder height away from mouth and hair.", spec.pose_sentences)
                    self.assertIn("DORSIFLEXED", spec.pose_sentences)
                    self.assertIn("UNDERSIDE", spec.pose_sentences)
                    self.assertIn("crimson-tipped hosiery toe pads", spec.pose_sentences)
                    # v10 empirical patches: bonded second-skin film grammar + face-crop ref + hands low.
                    self.assertIn("full-bleed seamless flat pure #00FF00 (RGB 0, 255, 0) chroma-green backdrop", txt)
                    self.assertIn("Image 1 supplies Miya's facial identity, hair finish, lineart and shading ONLY", txt)
                    self.assertIn("skintight seamless bonded second-skin clear film", txt)
                    self.assertIn("V10 FILM LOCK", txt)
                    self.assertNotRegex(txt, r"\bdress\b")
                    self.assertIn("ONE shallow continuous side-to-side curve", txt)
                    self.assertIn("matte-satin painted anime skin", txt)
                    self.assertIn("Exactly TWO complete solid-black booties total exist in the scene", txt)
                    self.assertIn("lowered right", spec.foot_action)
                    self.assertIn("ONE bootie worn on a foot", spec.foot_action)
                    self.assertIn("wears ONLY its bold-leopard hosiery", spec.foot_action)
                    self.assertNotIn("see-through", txt.lower())
                    self.assertLess(len(txt.encode("utf-8")), 13000)
                    self.assertLess(len(spec.pose_sentences), 1900)
        for batch_rev in ("v8", "v9", "v10"):
            fams = [s.atlas_family for s in lg.ACTIVE_SPECS if lg.builder_rev(s) == batch_rev]
            self.assertEqual(len(fams), len(set(fams)), f"every {batch_rev} run uses a distinct atlas family within its batch")

    def test_wrapper_guards_rebuild_downstream_frozen_prompts_and_block_earlier_revisions(self) -> None:
        by_id = {s.run_id: s for s in lg.ACTIVE_SPECS}
        # Base wrappers must let downstream-frozen runs pass through so build_prompt reproduces exact sent SHA.
        for rid in sorted(lg.SENT_FROZEN_RUN_IDS):
            if rid >= 814:
                txt = lg.build_prompt(by_id[rid])
                self.assertEqual(hashlib.sha256(txt.encode("utf-8")).hexdigest(), lg.SENT_FROZEN_SHA256[rid])
        with self.assertRaises(ValueError):
            lg._build_prompt_v8(by_id[849])  # v7-frozen must never rebuild as v8
        with self.assertRaises(ValueError):
            lg._build_prompt_v9(by_id[857])  # v8-frozen must never rebuild as v9
        with self.assertRaises(ValueError):
            lg._build_prompt_v9(by_id[863])  # transport-frozen v8 must never rebuild as v9
        with self.assertRaises(ValueError):
            lg._build_prompt_v10(by_id[863])  # v8-frozen must never rebuild as v10
        with self.assertRaises(ValueError):
            lg._build_prompt_v10(by_id[870])  # v9-frozen must never rebuild as v10
        self.assertEqual(lg.builder_rev(by_id[871]), "v10")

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

    def test_all_fiftytwo_pass_heat_lab_zero_warn_unique_and_never_resend_full_pool(self) -> None:
        declined = lc.load_declined_pose_blocks()
        self.assertGreaterEqual(len(declined), 78)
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

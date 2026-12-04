#!/usr/bin/env python3
"""lexicon_test — the cost table has to stay honest about what it can and cannot claim."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "promptforge"))

import lexicon  # noqa: E402


class NegationTests(unittest.TestCase):
    def test_a_negated_word_is_not_charged(self):
        """"no small narrow hips" is craft; the audit must not bill for it."""
        result = lexicon.audit("BODY: no small narrow hips, no doll joints.")
        self.assertFalse([h for h in result["hits"] if h["token"] == "small"])

    def test_the_same_word_uncharged_is_charged_when_it_is_not_negated(self):
        result = lexicon.audit("BODY: small narrow hips.")
        self.assertTrue([h for h in result["hits"] if h["token"] == "small"])


class LensScopeTests(unittest.TestCase):
    def test_the_lens_on_a_face_is_craft(self):
        result = lexicon.audit("her eyes into the lens through her lashes")
        self.assertFalse([h for h in result["hits"] if "lens" in h["token"]])

    def test_the_lens_on_the_body_is_charged(self):
        result = lexicon.audit("her hips pushed back, both thighs open to the lens")
        self.assertTrue([h for h in result["hits"] if "lens" in h["token"]])


class HardStopTests(unittest.TestCase):
    def test_a_youth_cue_is_always_a_hard_stop(self):
        result = lexicon.audit("a schoolgirl in a blouse")
        self.assertTrue(result["unswappable"])

    def test_an_adult_anchor_is_clean(self):
        result = lexicon.audit("adult woman, 27, in a white silk blouse and a black pencil skirt")
        self.assertFalse(result["unswappable"])


class ApplyTests(unittest.TestCase):
    def test_apply_swaps_what_has_a_cheap_equivalent(self):
        out, made = lexicon.apply("the silk see-through where it is wet")
        self.assertIn("holds the shape", out)
        self.assertTrue(made)

    def test_apply_leaves_what_has_no_equivalent(self):
        out, _ = lexicon.apply("a schoolgirl")
        self.assertIn("schoolgirl", out)


class PlanTests(unittest.TestCase):
    def test_the_plan_drops_expensive_blocks_first(self):
        prompt = (
            "LAYOUT: the camera pulled back so the whole chair sits inside the frame.\n\n"
            "POSE: both thighs open to the lens, her hips pushed back at the camera.\n\n"
            "BACKGROUND: one flat chroma-key green.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "p.txt"
            src.write_text(prompt, encoding="utf-8")
            made = lexicon.plan(src, Path(tmp) / "out")
            self.assertEqual(len(made), 2)
            first = made[0].read_text(encoding="utf-8")
            self.assertNotIn("POSE:", first)
            self.assertIn("LAYOUT:", first)


if __name__ == "__main__":
    unittest.main(verbosity=2)

#!/usr/bin/env python3
"""brief_test — the dialect has rules; the rules are testable.

The point of `brief.py` is that the shape which rendered (short, constants fixed, one variable) cannot
drift back into the shape that was refused six times (3990 characters, block scaffolding). So the tests
pin the pieces that made the difference, not the prose.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "promptforge"))

import brief  # noqa: E402


class BudgetTests(unittest.TestCase):
    def test_every_pose_fits_the_cloud_limit(self):
        for pose in brief.POSES:
            text = brief.build(pose)
            self.assertLessEqual(len(text.rstrip("\n")), brief.CLOUD_MAX, pose)
            # the refused prompts were 3990-4050 characters — the ceiling that matters is the cloud one
            # above; the poses that actually get fired sit well under it


class WardrobeTests(unittest.TestCase):
    def test_stocking_on_her_for_the_chair_poses(self):
        text = brief.build("hips_up_rear")
        self.assertIn("one black fishnet stocking on her left leg", text)
        self.assertIn("her ankle and foot bare skin", text)

    def test_stocking_off_her_and_on_the_chair_when_she_lies_down(self):
        for pose in ("lying_back_open", "lying_back_sprawl"):
            text = brief.build(pose)
            # canon is ONE footless stocking (s21w: «один чулок»), so the chair holds one, not a pair
            self.assertIn("stocking is off her and on the chair", text)
            self.assertNotIn("stockings are off her", text)
            self.assertIn("her legs bare skin from hip to toes", text)
            self.assertNotIn("one black fishnet stocking on her left leg", text)

    def test_three_pieces_named_once(self):
        text = brief.build("kneel_chest_to_lens")
        self.assertEqual(text.count("Zero shoes"), 1)


class HeroTests(unittest.TestCase):
    """s21z21: the first 75 tokens decide the frame, so the brief has to lead with the frame."""

    def test_every_pose_has_a_hero_line(self):
        for pose in brief.POSES:
            self.assertIn(pose, brief.HERO, pose)

    def test_the_hero_fits_the_clip_chunk(self):
        for pose in brief.POSES:
            words = len(brief.hero(pose).split())
            self.assertLessEqual(words, 60, f"{pose} hero is {words} words — the anchor has to fit in 75 tokens")

    def test_the_hero_carries_the_wardrobe_state(self):
        for pose in brief.POSES:
            text = brief.hero(pose).lower()
            self.assertTrue("blouse" in text or "shirt" in text, pose)
            self.assertTrue("skirt" in text, pose)

    def test_the_hero_leads_the_brief(self):
        # s21z23: BODY sits third, ahead of POSE — mass has to be read before the pose is placed
        text = brief.build("kneel_chest_to_lens")
        blocks = [b.split(":")[0] for b in text.split("\n\n")]
        self.assertEqual(blocks[1], "HERO")
        self.assertEqual(blocks[2], "BODY")
        self.assertEqual(blocks[3], "POSE")
        self.assertEqual(blocks[4], "OUTFIT")

    def test_the_build_carries_anime_toushin_not_adjectives(self):
        # toushin: an adult woman reads 7-8 heads; 6 puts her back in her teens. The numbers, not "curvy".
        text = brief.build("aftermath_collapsed")
        self.assertIn("seven and a half heads tall", text)
        self.assertIn("hips at least as wide as her shoulders", text)
        self.assertIn("each thigh as wide as her waist", text)
        self.assertIn("no short legs", text)

    def test_the_chair_is_smaller_than_she_is(self):
        # danbooru tall_female: tall is shown *in comparison to things*, so the prop carries the scale
        for pose in brief.POSES:
            self.assertIn("the office chair is undersized under her", brief.build(pose), pose)


class ClauseTests(unittest.TestCase):
    """The rows `s3bar.py` scores have to be present as text, or a frame cannot pass the bar."""

    CLAUSES = (
        "the camera pulled back so the whole chair sits inside the frame",
        "a hand's width of green under the base",
        "no second chair in the frame",
        "pencil skirt, not shorts",
        "no doll face",
        "Zero shoes",
        "the thighs widest under the pelvis",
    )

    def test_frame_clauses_in_every_pose(self):
        for pose in brief.POSES:
            text = brief.build(pose)
            for clause in self.CLAUSES:
                self.assertIn(clause, text, f"{pose} lost: {clause}")

    def test_reclining_clauses_only_where_she_lies(self):
        self.assertIn("both thighs open to the lens", brief.build("lying_back_sprawl"))
        self.assertNotIn("both thighs open to the lens", brief.build("hips_up_rear"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

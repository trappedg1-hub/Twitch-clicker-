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
            # the refused prompts were 3990-4050 characters; the brief can carry the canon BODY block and
            # still stay well under the shape that was refused
            self.assertLessEqual(len(text), 3800, f"{pose} drifted back toward the refused length")


class WardrobeTests(unittest.TestCase):
    def test_stocking_on_her_for_the_chair_poses(self):
        text = brief.build("hips_up_rear")
        self.assertIn("one black fishnet stocking on her left leg", text)
        self.assertIn("her ankle and foot bare skin", text)

    def test_stocking_off_her_and_on_the_chair_when_she_lies_down(self):
        for pose in ("lying_back_open", "lying_back_sprawl"):
            text = brief.build(pose)
            self.assertIn("have been", text.replace("are off her and on the chair", "have been"))
            self.assertIn("her legs bare skin from hip to toes", text)
            self.assertNotIn("one black fishnet stocking on her left leg", text)

    def test_three_pieces_named_once(self):
        text = brief.build("kneel_chest_to_lens")
        self.assertEqual(text.count("Zero shoes"), 1)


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

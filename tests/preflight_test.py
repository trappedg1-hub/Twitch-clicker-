#!/usr/bin/env python3
"""Tests for preflight — the five checks that stop a shot before it is spent.

The one that matters most is the duplicate rule: we burned three shots in §79/§82 rewording a refused
prompt by a word and calling it new. A test for that is worth more than a test for the char count.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "promptforge"))

import brief      # noqa: E402
import preflight  # noqa: E402

PROMPTS = ROOT / "deliverables" / "day9" / "prompts"


class DuplicateTests(unittest.TestCase):
    def test_a_refused_prompt_rewritten_by_one_word_is_caught(self):
        name = "os225_s5_sprawl.txt"
        text = (PROMPTS / name).read_text(encoding="utf-8")
        twin = text.replace("chair", "seat", 1)          # exactly what we used to do
        found = preflight.near_duplicate(twin)
        self.assertIsNotNone(found, "a one-word reword of a refused text must not pass")
        self.assertEqual(found[0], name)
        self.assertGreaterEqual(found[1], preflight.DUPLICATE_BLOCK)

    def test_a_templated_revision_warns_but_does_not_block(self):
        # the dialect is templated: a fresh pose still scores ~0.97 against a refused sibling. Blocking at
        # that level would freeze the whole tool, so a revision is reported as a row and stays GO.
        result = preflight.check(brief.build("aftermath_collapsed"), "tpl")
        dup = [r for r in result["rows"] if r[0] == "duplicate"][0]
        self.assertTrue(dup[3])
        self.assertEqual(result["verdict"], "GO")

    def test_verdict_on_a_refused_twin_is_no_go(self):
        text = (PROMPTS / "os226_s5_sprawl.txt").read_text(encoding="utf-8")
        self.assertEqual(preflight.check(text, "twin")["verdict"], "NO-GO")


class RowTests(unittest.TestCase):
    def test_approved_s4_prompt_is_go(self):
        result = preflight.check((PROMPTS / "os208_brief.txt").read_text(encoding="utf-8"), "s4")
        self.assertEqual(result["verdict"], "GO")
        self.assertTrue(all(r[3] for r in result["rows"]))

    def test_over_budget_is_no_go(self):
        result = preflight.check((PROMPTS / "os232_s4_hero.txt").read_text(encoding="utf-8") + "x" * 100)
        self.assertEqual(result["verdict"], "NO-GO")
        self.assertIn("budget", [r[0] for r in result["failed"]])

    def test_bar_row_reports_clause_count(self):
        have, total, hard, missing = preflight.bar_rows(
            (PROMPTS / "os233_s5_hero_wetfix.txt").read_text(encoding="utf-8"), "standing")
        self.assertEqual((have, total), (9, 9))
        self.assertEqual(hard, [])

    def test_known_refusal_clause_warns_instead_of_blocking(self):
        # reclining asks for "both thighs open to the lens"; we cannot say it and live (§82)
        have, total, hard, missing = preflight.bar_rows(
            (PROMPTS / "os233_s5_hero_wetfix.txt").read_text(encoding="utf-8"), "reclining")
        self.assertEqual(have, 8)
        self.assertEqual(hard, [])
        self.assertTrue(missing)


class RankTests(unittest.TestCase):
    def test_rank_prefers_the_pose_with_most_heat_per_cost(self):
        scored = []
        for pose in brief.POSES:
            r = preflight.check(brief.build(pose), pose)
            scored.append((r["heat"] - r["cost"] / 4, pose))
        best = max(scored)[1]
        self.assertEqual(best, "aftermath_collapsed",
                         "the approved s5 pose should win its own rank")

    def test_every_pose_builds_and_fits(self):
        for pose in brief.POSES:
            self.assertLessEqual(len(brief.build(pose)), brief.CLOUD_MAX, pose)


if __name__ == "__main__":
    unittest.main(verbosity=2)

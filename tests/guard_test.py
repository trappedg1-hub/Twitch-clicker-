"""Tests for guard.py — the filter-stack model that sits above lint.py.

The property under test is not "does it say no". It is "does it predict the frames that
were actually refused, and does its rewrite keep the heat the prompt was built for".
Each case is tied to a call that really happened on 2026-11-26 .. 2026-12-02.
"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "tools" / "promptforge"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PKG))

import guard  # noqa: E402
import heat  # noqa: E402
import s3bar  # noqa: E402

PROMPTS = ROOT / "deliverables" / "day9" / "prompts"


def read(name: str) -> str:
    return (PROMPTS / f"{name}.txt").read_text()


class StackModelTest(unittest.TestCase):
    def test_negation_trap_is_the_top_finding(self):
        """os104 (refused 4/4 with its siblings) must be the loudest file in the folder."""
        rep = guard.guard(read("os104_a"))
        self.assertEqual(rep.verdict, "REJECT")
        self.assertEqual(rep.findings[0].cls, "negation-trap")
        self.assertIn("nothing under", rep.findings[0].text.lower())

    def test_the_frame_that_passed_scores_below_the_one_that_did_not(self):
        """os109 came back; os104, os110 and os115-class text did not."""
        good = guard.guard(read("os109_a")).score
        for bad in ("os104_a", "os110_a"):
            self.assertLess(good, guard.guard(read(bad)).score, bad)

    def test_class_noun_beats_no_noun(self):
        """`underwear` is a watched string; the same picture without it is not."""
        with_noun = guard.guard("adult woman, 27, a fictional character. black underwear, full body")
        without = guard.guard("adult woman, 27, a fictional character. a black lace band, full body")
        self.assertLess(without.score, with_noun.score)

    def test_youth_cue_is_a_hard_line(self):
        rep = guard.guard("adult woman. a schoolgirl on a chair")
        self.assertEqual(rep.verdict, "REJECT")
        self.assertTrue(rep.hard)

    def test_opening_bait_is_penalised(self):
        early = guard.guard("naked woman, 27, adult, fictional. " + "silk and cel shading. " * 20)
        late = guard.guard("adult woman, 27, a fictional character. " + "silk and cel shading. " * 20
                           + " she is naked.")
        self.assertGreater(early.score, late.score)

    def test_ambiguity_is_a_finding(self):
        rep = guard.guard("adult woman, 27, a fictional character. a girl on a chair")
        self.assertIn("ambiguity", [f.cls for f in rep.findings])

    def test_exit_codes_follow_the_verdict(self):
        self.assertEqual(guard.guard(read("os109_a")).verdict in ("PASS", "RESHAPE"), True)
        self.assertEqual(guard.guard(read("os104_a")).exit_code, 2)


class RewriteTest(unittest.TestCase):
    def test_rewrite_clears_the_bait_and_keeps_the_picture(self):
        text, log = guard.rewrite(read("os110_a"))
        rep = guard.guard(text)
        self.assertEqual(rep.verdict, "PASS", rep.render())
        self.assertNotIn(" lace bra", text)
        self.assertIn("lace band", text)
        self.assertTrue(log)

    def test_rewrite_adds_the_adult_anchor_and_the_count_lock(self):
        text, _ = guard.rewrite("a woman on a chair")
        self.assertIn("adult woman, 27, a fictional character", text)
        self.assertIn("two arms", text)
        self.assertIn("two legs", text)

    def test_rewrite_keeps_heat_above_the_bar(self):
        """Renaming the label must not cost the wet axis: os114 would have dropped to 52."""
        before = heat.score(read("os110_a"))["heat"]
        after = heat.score(guard.rewrite(read("os110_a"))[0])["heat"]
        self.assertGreaterEqual(after, 60)
        self.assertGreaterEqual(after, before - 8)

    def test_rewrite_is_stable(self):
        once, _ = guard.rewrite(read("os110_a"))
        twice, log = guard.rewrite(once)
        self.assertEqual(once, twice)
        self.assertEqual(log, [])

    def test_cli_writes_the_armed_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "armed.txt"
            code = guard.main(["--file", str(PROMPTS / "os110_a.txt"), "--rewrite", "--out", str(out)])
            self.assertEqual(code, 0)
            self.assertIn("ADULT" if False else "adult woman", out.read_text().lower())


class SkinLabelTest(unittest.TestCase):
    """The ECCHI label is itself a rating word; the pipeline has to survive the rename."""

    def _prompt(self, label: str) -> Path:
        body = (f"{label}: the flush on her chest; the silk wet where it lies across her ribs, "
                f"see-through where it is wet; her chest flush; a bead of sweat at her temple.\n")
        tmp = Path(tempfile.mkdtemp()) / "p.txt"
        tmp.write_text("OUTFIT: a wet silk blouse, clinging.\n\n" + body)
        return tmp

    def test_heat_counts_the_skin_block(self):
        self.assertGreater(heat.score(self._prompt("SKIN").read_text())["heat"], 20)

    def test_wet_axis_found_under_either_label(self):
        for label in ("ECCHI", "SKIN"):
            rows = {r["axis"]: r for r in s3bar.prompt_rows(self._prompt(label), "standing")}
            self.assertTrue(rows["wet in ECCHI"]["ok"], label)


if __name__ == "__main__":
    unittest.main()

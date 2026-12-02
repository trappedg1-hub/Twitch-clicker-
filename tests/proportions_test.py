#!/usr/bin/env python3
"""proportions_test — the tool must not lie about frames it cannot measure.

The first version of `proportions.py` reported "head +159%, mass -62%" for three good s5 frames, because
on a seated frame the top of the silhouette is the chair's backrest. A measurement that fails loudly on a
prop is worse than no measurement: it would have sent the art direction chasing a head size that does not
exist. These tests pin the honesty gate as hard as the numbers.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "promptforge"))

import proportions  # noqa: E402

CANON = ROOT / "deliverables/day7/canon2/t7_s0.png"
GOLD = ROOT / "deliverables/day9/lab/s4_r32_control208.png"
S3 = ROOT / "deliverables/day9/lab/os20_a_kneel_booty_framed.png"
SEATED = ROOT / "deliverables/day9/lab/s5_r21_sole_corner.png"


class UprightTests(unittest.TestCase):
    def test_canon_is_measurable(self):
        m = proportions.measure(CANON)
        self.assertNotIn("invalid", m)
        self.assertGreater(m["mass"], 3.0)

    def test_s3_and_gold_sit_on_the_canon_norm(self):
        ref = proportions.measure(CANON)
        for path in (S3, GOLD):
            m = proportions.measure(path)
            self.assertNotIn("invalid", m, path.name)
            self.assertLess(abs(m["mass"] - ref["mass"]) / ref["mass"], 0.10, path.name)


class HonestyGateTests(unittest.TestCase):
    def test_a_seated_frame_is_refused_not_scored(self):
        m = proportions.measure(SEATED)
        self.assertIn("invalid", m)
        self.assertNotIn("head", m, "a frame whose top is the backrest must not report a head")


if __name__ == "__main__":
    unittest.main(verbosity=2)

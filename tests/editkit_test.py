"""Tests for editkit.py — the edit register that returned 6 frames out of 10 (§63)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "promptforge"))

import editkit  # noqa: E402


class EditRegisterTest(unittest.TestCase):
    def test_the_instruction_that_returned_a_frame(self):
        """os151, verbatim: the same shape must still check out."""
        text = editkit.instruction("the black pencil skirt",
                                   "its hem sits two fingers higher on her thigh")
        rep = editkit.check(text)
        self.assertTrue(rep["ok"], rep["problems"])
        self.assertEqual(rep["words"] <= 60, True)

    def test_a_wish_is_not_an_edit(self):
        rep = editkit.check("a woman on a chair, silk open, adult woman, 27, a fictional character.")
        self.assertFalse(rep["ok"])
        self.assertTrue(any("Edit" in p for p in rep["problems"]))
        self.assertTrue(any("keep" in p.lower() for p in rep["problems"]))

    def test_negative_framing_is_caught(self):
        text = ("Edit this illustration. Image 1 is the finished plate: keep the chair. "
                "Change only the blouse: it hangs open with nothing under it. adult woman, 27, a fictional character.")
        rep = editkit.check(text)
        self.assertFalse(rep["ok"])
        self.assertTrue(any("negative framing" in p for p in rep["problems"]))

    def test_the_keep_list_can_be_tailored(self):
        text = editkit.instruction("the light", "a warm rim comes from behind through the mesh",
                                   keep="its drawing, the green background and her face")
        self.assertIn("a warm rim", text)
        self.assertTrue(editkit.check(text)["ok"])

    def test_cli_codes(self):
        self.assertEqual(editkit.main(["--scope", "her mouth", "--change", "her lips part wider"]), 0)


if __name__ == "__main__":
    unittest.main()

"""Regression tests for plan-free `ecchi_director.py record` metadata persistence."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import ecchi_director as ed

ROOT = Path(__file__).resolve().parents[1]
TD = ROOT / "deliverables/ecchi-siren-v46/prompts/transfers"
KEYED = ROOT / "deliverables/ecchi-siren-v46/keyed/siren_04_overhead_wrist_cross_underarm.webp"


class PlanFreeRecordTest(unittest.TestCase):
    def test_saved_pinup_without_plan_persists_provenance_and_audits_keyed(self) -> None:
        if not KEYED.exists():
            self.skipTest("keyed plate absent in clean checkout")
        prompt = next(TD.glob("run249_*.txt"))
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "runs.jsonl"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = ed.main([
                    "record", "--slug", "siren_04_overhead_wrist_cross_underarm",
                    "--outcome", "saved", "--family", "office_siren", "--pose", "crossed_legs_editorial",
                    "--framing", "pinup", "--prompt-file", str(prompt), "--keyed-image", str(KEYED),
                    "--note", "run 249: unit", "--ledger", str(ledger),
                ])
            self.assertEqual(rc, 0)
            row = json.loads(ledger.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(row["slug"], "siren_04_overhead_wrist_cross_underarm")
            self.assertEqual(row["framing"], "pinup")
            self.assertEqual(row["prompt_file"], str(prompt))
            self.assertEqual(row["keyed_image"], str(KEYED))
            self.assertIn("prompt_sha256", row)
            self.assertTrue(row["pinup_usable"])
            self.assertGreater(row["top_margin_px"], 0)

    def test_declined_without_plan_persists_slug_and_prompt(self) -> None:
        prompt = next(TD.glob("run252_*_declined.txt"))
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "runs.jsonl"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = ed.main([
                    "record", "--slug", "siren_01_open_knee_bralette_recline",
                    "--outcome", "input_declined", "--family", "office_siren", "--pose", "backrest_arm_torsion",
                    "--prompt-file", str(prompt), "--note", "run 252: unit", "--ledger", str(ledger),
                ])
            self.assertEqual(rc, 0)
            row = json.loads(ledger.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(row["slug"], "siren_01_open_knee_bralette_recline")
            self.assertEqual(row["prompt_file"], str(prompt))
            self.assertNotIn("pinup_usable", row)


if __name__ == "__main__":
    unittest.main()

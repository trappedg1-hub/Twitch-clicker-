"""Unit tests for scripts/siren_rater.py (human-in-the-loop 0–5 ecchi heat rater)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import siren_rater as sr

ROOT = Path(__file__).resolve().parents[1]


class ScoreAndParserTest(unittest.TestCase):
    def test_score_steps_and_bounds(self) -> None:
        self.assertEqual(sr.parse_score("4/5"), 4.0)
        self.assertEqual(sr.parse_score("3,5"), 3.5)
        self.assertEqual(sr.verdict_for(5.0), "hot")
        self.assertEqual(sr.verdict_for(4.0), "hot")
        self.assertEqual(sr.verdict_for(3.5), "borderline")
        self.assertEqual(sr.verdict_for(3.0), "borderline")
        self.assertEqual(sr.verdict_for(2.5), "not_hot")
        self.assertEqual(sr.verdict_for(0.0), "not_hot")
        self.assertEqual(sr.parse_score("3.6"), 3.6)
        for bad in ("6", "-1", "3.33"):
            with self.assertRaises(ValueError, msg=bad):
                sr.parse_score(bad)

    def test_parse_compact_user_reply_with_cyrillic_and_latin_axes(self) -> None:
        items = sr.parse_batch(
            "249=4 250: 1/5, r251 = 5(н=4.5,с=4,в=5,ф=4.5)\n"
            "252=x 253-4.5[n=4, s=3.5, v=5, f=4] 257=0"
        )
        self.assertEqual([x["run"] for x in items], [249, 250, 251, 252, 253, 257])
        self.assertTrue(items[3]["skip"])
        self.assertEqual(items[2]["axes"], {"н": 4.5, "с": 4.0, "в": 5.0, "ф": 4.5})
        self.assertEqual(items[4]["axes"], {"н": 4.0, "с": 3.5, "в": 5.0, "ф": 4.0})
        self.assertEqual(items[5]["verdict"] if "verdict" in items[5] else sr.verdict_for(items[5]["score"]), "not_hot")

    def test_parser_rejects_out_of_range_and_garbage(self) -> None:
        for bad in ("249=10", "249=4 maybe 250=3", "no numbers here"):
            with self.assertRaises(ValueError, msg=bad):
                sr.parse_batch(bad)

    def test_run_selector(self) -> None:
        self.assertEqual(sr.parse_run_selector("258-264"), [258, 259, 260, 261, 262, 263, 264])
        self.assertEqual(sr.parse_run_selector("249, 251, 260..262"), [249, 251, 260, 261, 262])


class LedgerAndReportTest(unittest.TestCase):
    def test_latest_rating_wins_and_user_isolated_from_priors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            led = Path(tmp) / "ratings.jsonl"
            sr.append_ratings([
                {"ts": "t1", "judge": "user", "run": 249, "score": 2.0},
                {"ts": "t2", "judge": "assistant_prior", "run": 249, "score": 5.0},
                {"ts": "t3", "judge": "user", "run": 249, "score": 5.0},
                {"ts": "t4", "judge": "user", "run": 250, "score": 1.0},
            ], led)
            user = sr.latest_ratings(led, judge="user")
            self.assertEqual(user[249]["score"], 5.0)
            self.assertEqual(len(user), 2)
            self.assertEqual(sr.latest_ratings(led, judge="assistant_prior")[249]["score"], 5.0)

    def test_spearman_and_tag_lift_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            led = tmp_p / "ratings.jsonl"
            runs = tmp_p / "runs.jsonl"
            priors = tmp_p / "priors.json"
            pdir = tmp_p / "prompts"
            pdir.mkdir()
            runs_rows = []
            rating_rows = []
            for i, run in enumerate((301, 302, 303, 304)):
                txt = (
                    "heart-shaped pupils "
                    + ("her glossy lower lip caught lightly between her teeth " if run in (301, 303) else "wet pink tip of her tongue grazing her lower lip ")
                    + "high-contrast editorial Rembrandt key"
                )
                (pdir / f"run{run}_x.txt").write_text(txt, encoding="utf-8")
                runs_rows.append({
                    "note": f"run {run}: test", "slug": f"s_{run}", "outcome": "saved",
                    "pose": "crossed_legs_editorial", "view": "front", "ecchi_index": 70.0 + i,
                    "prompt_file": str(pdir / f"run{run}_x.txt"),
                })
                rating_rows.append({"judge": "user", "run": run, "score": [2.0, 3.0, 4.0, 5.0][i]})
            runs.write_text("".join(json.dumps(r) + "\n" for r in runs_rows), encoding="utf-8")
            sr.append_ratings(rating_rows, led)
            priors.write_text(json.dumps({"_note": "meta", "301": {"score": 5.0}, "302": {"score": 4.0}, "304": {"score": 1.0}}), encoding="utf-8")
            self.assertEqual(sr.load_priors(priors), {301: {"score": 5.0}, 302: {"score": 4.0}, 304: {"score": 1.0}})
            rep = sr.build_report(led, runs, priors)
            self.assertEqual(rep["rated_runs"], 4)
            self.assertEqual(rep["verdicts"], {"hot": 2, "borderline": 1, "not_hot": 1})
            self.assertEqual(rep["spearman_director_vs_user"], 1.0)
            self.assertEqual(rep["spearman_prior_vs_user"], -1.0)
            self.assertAlmostEqual(rep["prior_mae"], 8.0 / 3.0, places=3)
            by_tag = {t["tag"]: t for t in rep["by_tag"]}
            self.assertEqual(by_tag["expr:lip_bite"]["mean"], 3.0)
            self.assertEqual(by_tag["lever:rembrandt_negative_fill"]["n"], 4)

    def test_real_queue_and_sheet_smoke(self) -> None:
        if not sr.RUNS_PATH.exists():
            self.skipTest("runs ledger absent")
        priors = sr.load_priors()
        self.assertIn(251, priors)
        idx = sr.runs_index()
        self.assertIn(264, idx)
        rec = sr.make_rating_record(251, 5.0, axes={"в": 5.0}, note="smoke", idx=idx)
        self.assertEqual(rec["slug"], "siren_06_butterfly_fukan_tie_cleavage")
        self.assertTrue(rec["keyed_image"].endswith("run251_keyed.webp"))
        with tempfile.TemporaryDirectory() as tmp:
            out = sr.render_sheet([249, 251], Path(tmp) / "sheet.jpg", ratings={251: rec}, idx=idx, priors=priors, cols=2)
            self.assertTrue(out.exists())
            self.assertGreater(out.stat().st_size, 10_000)


if __name__ == "__main__":
    unittest.main()

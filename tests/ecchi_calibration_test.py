"""Closed-form and behavioral tests for scripts/ecchi_calibration.py (stdlib only)."""
from __future__ import annotations

import importlib.util
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

SPEC = importlib.util.spec_from_file_location("ecchi_calibration", ROOT / "scripts" / "ecchi_calibration.py")
assert SPEC and SPEC.loader
ec = importlib.util.module_from_spec(SPEC)
sys.modules["ecchi_calibration"] = ec
SPEC.loader.exec_module(ec)

import ecchi_director as ed  # noqa: E402


class BetaMathTests(unittest.TestCase):
    def test_beta_ppf_matches_closed_forms_to_machine_precision(self):
        cases = [
            (1.0, 1.0, lambda q: q),
            (2.0, 1.0, math.sqrt),
            (1.0, 2.0, lambda q: 1.0 - math.sqrt(1.0 - q)),
            (0.5, 0.5, lambda q: math.sin(math.pi * q / 2.0) ** 2),
        ]
        for a, b, exact in cases:
            for q in (0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99):
                self.assertAlmostEqual(ec.beta_ppf(q, a, b), exact(q), places=12, msg=f"Beta({a},{b}) q={q}")

    def test_regularized_beta_roundtrip_for_asymmetric_shapes(self):
        for a, b in ((3.5, 2.0), (0.3, 4.2), (12.0, 1.7), (5.0, 5.0)):
            for x in (0.02, 0.15, 0.4, 0.65, 0.9, 0.99):
                cdf = ec.regularized_beta(x, a, b)
                self.assertGreaterEqual(cdf, 0.0)
                self.assertLessEqual(cdf, 1.0)
                self.assertAlmostEqual(ec.beta_ppf(cdf, a, b), x, places=9)

    def test_beta_moments_exact_formulas(self):
        m = ec.beta_moments(2.0, 3.0)
        self.assertAlmostEqual(m["mean"], 0.4)
        self.assertAlmostEqual(m["var"], 6.0 / (25.0 * 6.0))
        self.assertAlmostEqual(m["std"], math.sqrt(0.04))
        self.assertAlmostEqual(m["skewness"], 2.0 * (1.0) * math.sqrt(6.0) / (7.0 * math.sqrt(6.0)))
        self.assertAlmostEqual(ec.beta_moments(4.0, 4.0)["skewness"], 0.0)

    def test_invalid_parameters_raise(self):
        with self.assertRaises(ValueError):
            ec.regularized_beta(0.5, 0.0, 1.0)
        with self.assertRaises(ValueError):
            ec.beta_ppf(-0.1, 1.0, 1.0)
        with self.assertRaises(ValueError):
            ec.beta_ppf(1.1, 1.0, 1.0)

    def test_posterior_summary_mean_matches_laplace_for_default_prior(self):
        for k, n in ((0, 0), (0, 5), (2, 5), (6, 6), (3, 12)):
            s = ec.posterior_summary(k, n, 0.5, 1.5)
            self.assertAlmostEqual(s["block_prob"], round((k + 0.5) / (n + 2.0), 4))
            self.assertEqual(s["laplace_prob"], s["block_prob"])
            self.assertLess(s["ci80_low"], s["block_prob"])
            self.assertGreater(s["ci80_high"], s["block_prob"])

    def test_credible_interval_tightens_with_more_data(self):
        small = ec.posterior_summary(1, 2, 0.5, 1.5)
        large = ec.posterior_summary(10, 20, 0.5, 1.5)
        w_small = small["ci80_high"] - small["ci80_low"]
        w_large = large["ci80_high"] - large["ci80_low"]
        self.assertLess(w_large, w_small * 0.6)
        self.assertLess(large["block_var"], small["block_var"])


class ShrinkageTests(unittest.TestCase):
    def test_mle_prior_recovers_symmetric_grand_mean(self):
        a, b = ec.fit_shared_beta_prior([(0, 10), (1, 10), (2, 10), (5, 10), (8, 10), (9, 10), (10, 10)])
        self.assertAlmostEqual(a / (a + b), 0.5, places=6)
        self.assertAlmostEqual(a, b, places=6)

    def test_mle_prior_falls_back_on_tiny_or_degenerate_ledgers(self):
        self.assertEqual(ec.fit_shared_beta_prior([]), (0.5, 1.5))
        self.assertEqual(ec.fit_shared_beta_prior([(1, 1), (0, 1)]), (0.5, 1.5))
        a, b = ec.fit_shared_beta_prior([(0, 5)] * 6)
        self.assertLess(a, b)  # all-saved ledger implies low block prior

    def test_noisy_arm_shrinks_more_than_precise_arm(self):
        runs = (
            [{"outcome": "output_blocked", "family": "layered_swim", "modules": ["noisy", "precise"]}] * 1
            + [{"outcome": "output_blocked", "family": "zettai_lounge", "modules": ["precise"]}] * 11
            + [{"outcome": "saved", "family": "zettai_lounge", "modules": ["baseline"]}] * 12
        )
        pack = ed.load_pack()
        model = ec.hierarchical_block_model(runs, pack)
        noisy = model["modules"]["noisy"]
        precise = model["modules"]["precise"]
        # Both have 100% raw block rate, but 1/1 must shrink much harder than 12/12.
        self.assertEqual(noisy["raw_rate"], 1.0)
        self.assertEqual(precise["raw_rate"], 1.0)
        self.assertLess(noisy["block_prob"], precise["block_prob"] - 0.10)
        self.assertLess(noisy["block_prob"], noisy["raw_rate"])
        self.assertLess(noisy["data_weight"], precise["data_weight"])
        self.assertGreater(noisy["block_std"], precise["block_std"])

    def test_unobserved_arm_gets_global_prior_and_wide_interval(self):
        pack = ed.load_pack()
        runs = [{"outcome": "saved", "family": "zettai_lounge", "modules": ["wince_daring_gap"]}] * 8
        model = ec.hierarchical_block_model(runs, pack)
        unseen = model["modules"]["manhwa_neon_rim"]
        self.assertEqual(unseen["trials"], 0.0)
        self.assertAlmostEqual(unseen["block_prob"], model["global_prior"]["mean"], places=3)
        self.assertEqual(unseen["shrinkage"], "global_eb")

    def test_family_shrinkage_pulls_small_family_toward_global(self):
        pack = ed.load_pack()
        runs = (
            [{"outcome": "output_blocked", "family": "backless_swim", "modules": []}] * 1
            + [{"outcome": "saved", "family": "cosplay_bodice", "modules": []}] * 15
        )
        model = ec.hierarchical_block_model(runs, pack)
        fam = model["families"]["backless_swim"]
        self.assertLess(fam["block_prob"], 0.5)  # 1/1 raw = 1.0, shrunk well below coin flip


class LoadCurveAndFrictionTests(unittest.TestCase):
    def test_load_curve_monotonic_on_separable_data(self):
        pts = [(2, 0)] * 12 + [(4, 0)] * 8 + [(7, 1)] * 6 + [(9, 1)] * 12
        lc = ec.fit_load_curve(pts)
        self.assertTrue(lc["fitted"])
        self.assertGreater(lc["b1"], 0.2)
        vals = [lc["curve"][str(i)] for i in range(13)]
        self.assertEqual(vals, sorted(vals))
        self.assertLess(lc["curve"]["2"], 0.15)
        self.assertGreater(lc["curve"]["9"], 0.85)

    def test_load_curve_empty_fallback(self):
        lc = ec.fit_load_curve([])
        self.assertFalse(lc["fitted"])
        self.assertAlmostEqual(lc["odds_ratio_per_point"], round(math.exp(0.15), 4))

    def test_pair_friction_ignores_two_trial_coincidence(self):
        posts = {
            "a": {"block_prob": 0.2}, "b": {"block_prob": 0.2},
        }
        runs = [{"outcome": "output_blocked", "modules": ["a", "b"]}] * 2
        self.assertEqual(ec.pair_friction(runs, posts), {})

    def test_pair_friction_ignores_ubiquitous_stage_anchor(self):
        posts = {"stage": {"block_prob": 0.2}, "risky": {"block_prob": 0.3}, "clean": {"block_prob": 0.1}}
        runs = (
            [{"outcome": "output_blocked", "modules": ["stage", "risky"]}] * 4
            + [{"outcome": "saved", "modules": ["stage", "clean"]}] * 6
        )
        self.assertEqual(ec.pair_friction(runs, posts), {})

    def test_pair_friction_flags_true_low_load_excess_but_not_load_explained(self):
        posts = {
            "a": {"block_prob": 0.15}, "b": {"block_prob": 0.15}, "c": {"block_prob": 0.15},
            "x": {"block_prob": 0.25}, "y": {"block_prob": 0.25},
        }
        runs = (
            [{"outcome": "output_blocked", "modules": ["a", "b"]}] * 5
            + [{"outcome": "saved", "modules": ["c"]}] * 10
            + [{"outcome": "output_blocked", "modules": ["x", "y"]}] * 3
            + [{"outcome": "saved", "modules": ["x", "y"]}]
        )
        lc = {"b0": -3.0, "b1": 0.45}
        # a+b blocks at load 2 (curve expects only ~0.11) -> real friction.
        # x+y blocks 3/4 at load 10 (curve expects ~0.76) -> explained by load, NOT pair friction.
        loads = [2.0] * 5 + [2.0] * 10 + [10.0] * 4
        fr = ec.pair_friction(runs, posts, run_loads=loads, load_curve=lc)
        self.assertIn("a+b", fr)
        self.assertNotIn("x+y", fr)
        self.assertGreater(fr["a+b"]["joint_ci80_low"], fr["a+b"]["null_baseline"])


class HDIAndHigherMomentTests(unittest.TestCase):
    def test_excess_kurtosis_matches_closed_forms(self):
        # Uniform Beta(1,1) has excess kurtosis -6/5; Beta(2,2) has -6/7.
        self.assertAlmostEqual(ec.beta_moments(1.0, 1.0)["excess_kurtosis"], -1.2, places=12)
        self.assertAlmostEqual(ec.beta_moments(2.0, 2.0)["excess_kurtosis"], -6.0 / 7.0, places=12)

    def test_hdi_has_nominal_mass_and_is_never_wider_than_equal_tailed(self):
        for a, b in ((2.0, 2.0), (2.0, 8.0), (8.0, 2.0), (0.5, 4.0), (4.0, 0.5), (3.5, 6.2)):
            lo, hi = ec.beta_hdi(a, b, 0.80)
            mass = ec.regularized_beta(hi, a, b) - ec.regularized_beta(lo, a, b)
            self.assertAlmostEqual(mass, 0.80, places=4, msg=f"Beta({a},{b})")
            eq_lo = ec.beta_ppf(0.10, a, b)
            eq_hi = ec.beta_ppf(0.90, a, b)
            self.assertLessEqual((hi - lo) - (eq_hi - eq_lo), 1e-4)

    def test_hdi_symmetry_and_boundary_clipping(self):
        lo, hi = ec.beta_hdi(3.0, 3.0, 0.80)
        self.assertAlmostEqual(lo + hi, 1.0, places=6)
        self.assertAlmostEqual(lo, ec.beta_ppf(0.10, 3.0, 3.0), places=6)
        # Monotone decreasing Beta(0.5, 4): HDI starts exactly at 0.
        lo_b, hi_b = ec.beta_hdi(0.5, 4.0, 0.80)
        self.assertEqual(lo_b, 0.0)
        self.assertAlmostEqual(hi_b, ec.beta_ppf(0.80, 0.5, 4.0), places=12)
        # Monotone increasing Beta(4, 0.5): HDI ends exactly at 1.
        lo_c, hi_c = ec.beta_hdi(4.0, 0.5, 0.80)
        self.assertEqual(hi_c, 1.0)

    def test_load_slope_ci80_separates_signal_from_noise(self):
        strong = ec.fit_load_curve([(1, 0)] * 15 + [(2, 0)] * 10 + [(8, 1)] * 10 + [(9, 1)] * 15)
        self.assertTrue(strong["slope_positive_80"])
        self.assertGreater(strong["b1_ci80"][0], 0.0)
        self.assertGreater(strong["se_b1"], 0.0)
        # Pure 50/50 coin flips regardless of load -> CI80 includes 0.
        noise = ec.fit_load_curve([(x, y) for x in range(10) for y in (0, 1)])
        self.assertFalse(noise["slope_positive_80"])
        self.assertLessEqual(noise["b1_ci80"][0], 0.0)
        self.assertGreaterEqual(noise["b1_ci80"][1], 0.0)


if __name__ == "__main__":
    unittest.main()

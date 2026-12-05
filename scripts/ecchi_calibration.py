#!/usr/bin/env python3
"""Pure-stdlib Bayesian calibration for ecchi prompt selection.

Implements from first principles (no SciPy / NumPy):
  * Regularized incomplete Beta I_x(a, b) via modified Lentz continued fraction
    + log-gamma, and Beta quantiles (PPF) via bracketed bisection.
  * Beta posterior moments (mean, variance, std, skewness) and equal-tailed
    credible intervals.
  * Empirical-Bayes shared Beta(alpha0, beta0) prior fit by maximizing the
    Beta-Binomial marginal log-likelihood (coarse-to-fine deterministic search),
    in the spirit of `ebbr` / `bayes-ab-kit` (both MIT; no code copied).
  * Two-level hierarchical shrinkage: global prior -> outfit family -> module,
    keeping classic Laplace (blocks + 0.5) / (trials + 2) alongside for audit.
  * Regularized logistic load curve logit P(block) = b0 + b1 * moderation_load
    fit by Newton-Raphson with weak Gaussian priors.
  * Pairwise module "friction": co-occurring levers whose joint block rate
    exceeds both marginals beyond shrinkage noise.

All statistics are standard published formulas; implementation is original.
"""
from __future__ import annotations

import math
from functools import lru_cache
from itertools import combinations
from typing import Any, Iterable

OUTCOMES = ("saved", "input_declined", "output_blocked")


def is_block(outcome: str) -> int:
    return 0 if outcome == "saved" else 1


# --------------------------------------------------------------------------- #
# Beta special functions
# --------------------------------------------------------------------------- #
def _beta_continued_fraction(a: float, b: float, x: float) -> float:
    """Modified Lentz evaluation of the incomplete-beta continued fraction."""
    tiny = 1e-300
    eps = 1e-14
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, 201):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def regularized_beta(x: float, a: float, b: float) -> float:
    """CDF of Beta(a, b) at x in [0, 1]."""
    if a <= 0 or b <= 0:
        raise ValueError("Beta parameters must be positive")
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    log_front = (
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log1p(-x)
    )
    front = math.exp(log_front)
    # Symmetry switch keeps the continued fraction in its fast-converging region.
    if x < (a + 1.0) / (a + b + 2.0):
        return min(1.0, max(0.0, front * _beta_continued_fraction(a, b, x) / a))
    return min(1.0, max(0.0, 1.0 - front * _beta_continued_fraction(b, a, 1.0 - x) / b))


def beta_ppf(q: float, a: float, b: float) -> float:
    """Quantile of Beta(a, b): smallest x with CDF(x) >= q (bisection, 1e-12 tol)."""
    if not 0.0 <= q <= 1.0:
        raise ValueError("q must lie in [0, 1]")
    if q == 0.0:
        return 0.0
    if q == 1.0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(56):
        mid = 0.5 * (lo + hi)
        if regularized_beta(mid, a, b) < q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


Z80 = 1.2815515655446004  # NormalDist().inv_cdf(0.90)


def beta_moments(a: float, b: float) -> dict[str, float]:
    """First four standardized moments of Beta(a, b) (mean, var, std, skew, excess kurtosis)."""
    s = a + b
    mean = a / s
    var = (a * b) / (s * s * (s + 1.0))
    skew = 2.0 * (b - a) * math.sqrt(s + 1.0) / ((s + 2.0) * math.sqrt(a * b))
    ex_kurt = (
        6.0 * (((a - b) ** 2) * (s + 1.0) - a * b * (s + 2.0))
        / (a * b * (s + 2.0) * (s + 3.0))
    )
    return {
        "mean": mean,
        "var": var,
        "std": math.sqrt(var),
        "skewness": skew,
        "excess_kurtosis": ex_kurt,
    }


@lru_cache(maxsize=512)
def beta_hdi(a: float, b: float, ci: float = 0.80) -> tuple[float, float]:
    """Shortest (highest-density) credible interval for Beta(a, b).

    Unlike equal-tailed intervals on small skewed counts (e.g. 0/2 blocks), HDI hugs
    the mode and clips at 0/1 when the density is monotone at a boundary. Unimodal
    cases minimize interval width W(q) = F^-1(q + ci) - F^-1(q) by golden-section
    search, which is convex on (0, 1 - ci) for unimodal Beta densities.
    """
    if not 0.0 < ci < 1.0:
        raise ValueError("ci must lie in (0, 1)")
    if a < 1.0 and b >= 1.0:
        return 0.0, beta_ppf(ci, a, b)
    if b < 1.0 and a >= 1.0:
        return beta_ppf(1.0 - ci, a, b), 1.0
    if a < 1.0 and b < 1.0:
        # U-shaped density: shortest interval collapses onto whichever boundary holds >= ci mass.
        if regularized_beta(0.5, a, b) >= ci:
            return 0.0, beta_ppf(ci, a, b)
        return beta_ppf(1.0 - ci, a, b), 1.0

    span = 1.0 - ci
    lo, hi = 0.0, span
    inv_phi = (math.sqrt(5.0) - 1.0) / 2.0

    def width(q: float) -> float:
        q = min(span, max(0.0, q))
        return beta_ppf(q + ci, a, b) - beta_ppf(q, a, b)

    x1 = hi - inv_phi * (hi - lo)
    x2 = lo + inv_phi * (hi - lo)
    f1, f2 = width(x1), width(x2)
    for _ in range(22):
        if f1 < f2:
            hi, x2, f2 = x2, x1, f1
            x1 = hi - inv_phi * (hi - lo)
            f1 = width(x1)
        else:
            lo, x1, f1 = x1, x2, f2
            x2 = lo + inv_phi * (hi - lo)
            f2 = width(x2)
    q_best = 0.5 * (lo + hi)
    # Equal-tailed midpoint is the exact analytic optimum for symmetric Beta(a, a).
    if abs(a - b) < 1e-9:
        q_best = span / 2.0
    return beta_ppf(q_best, a, b), beta_ppf(q_best + ci, a, b)


def posterior_summary(
    blocks: float,
    trials: float,
    alpha0: float,
    beta0: float,
    ci: float = 0.80,
) -> dict[str, float]:
    """Conjugate Beta-Binomial update with Beta(alpha0, beta0) prior on P(block)."""
    a = alpha0 + blocks
    b = beta0 + (trials - blocks)
    m = beta_moments(a, b)
    tail = (1.0 - ci) / 2.0
    hdi = beta_hdi(a, b, ci)
    strength = alpha0 + beta0
    return {
        "trials": float(trials),
        "blocks": float(blocks),
        "raw_rate": round(blocks / trials, 4) if trials > 0 else 0.0,
        "laplace_prob": round((blocks + 0.5) / (trials + 2.0), 4),
        "alpha": round(a, 4),
        "beta": round(b, 4),
        "prior_mean": round(alpha0 / strength, 4),
        "prior_strength": round(strength, 4),
        "data_weight": round(trials / (trials + strength), 4) if trials + strength > 0 else 0.0,
        "block_prob": round(m["mean"], 4),
        "block_var": round(m["var"], 6),
        "block_std": round(m["std"], 4),
        "skewness": round(m["skewness"], 4),
        "excess_kurtosis": round(m["excess_kurtosis"], 4),
        "ci80_low": round(beta_ppf(tail, a, b), 4),
        "ci80_high": round(beta_ppf(1.0 - tail, a, b), 4),
        "hdi80_low": round(hdi[0], 4),
        "hdi80_high": round(hdi[1], 4),
    }


# --------------------------------------------------------------------------- #
# Empirical-Bayes shared Beta prior
# --------------------------------------------------------------------------- #
def _beta_binomial_loglik(mu: float, kappa: float, counts: list[tuple[int, int]]) -> float:
    a = max(1e-6, mu * kappa)
    b = max(1e-6, (1.0 - mu) * kappa)
    total = 0.0
    for k, n in counts:
        total += (
            math.lgamma(k + a) + math.lgamma(n - k + b) - math.lgamma(n + a + b)
            + math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        )
    return total


def fit_shared_beta_prior(
    counts: Iterable[tuple[int, int]],
    default: tuple[float, float] = (0.5, 1.5),
) -> tuple[float, float]:
    """Fit shared Beta(alpha0, beta0) across binomial arms (k blocks out of n trials).

    Deterministic coarse-to-fine grid refinement over (mean mu, concentration kappa).
    Falls back to Jeffreys-smoothed Laplace prior `default` when < 4 observations or
    all outcomes are identical (zero between-arm information).
    """
    data = [(int(k), int(n)) for k, n in counts if n > 0 and 0 <= k <= n]
    if len(data) < 4:
        return default
    total_n = sum(n for _, n in data)
    total_k = sum(k for k, _ in data)
    if total_k == 0 or total_k == total_n:
        return (default[0] + total_k, default[1] + total_n - total_k)

    best_mu = (total_k + 0.5) / (total_n + 1.0)
    best_kappa = default[0] + default[1]
    best_ll = _beta_binomial_loglik(best_mu, best_kappa, data)
    mu_lo, mu_hi = 0.02, 0.98
    kap_lo, kap_hi = 0.4, 60.0
    # Log-kappa grid handles both near-Laplace (kappa=2) and tight priors smoothly.
    for step in range(4):
        mus = [mu_lo + (mu_hi - mu_lo) * i / 10.0 for i in range(11)]
        l_lo, l_hi = math.log(kap_lo), math.log(kap_hi)
        kaps = [math.exp(l_lo + (l_hi - l_lo) * i / 10.0) for i in range(11)]
        for mu in mus:
            mu_c = min(0.98, max(0.02, mu))
            for kap in kaps:
                ll = _beta_binomial_loglik(mu_c, kap, data)
                # Mild regularization against runaway concentration on tiny ledgers.
                ll -= 0.02 * math.log(kap)
                if ll > best_ll:
                    best_ll, best_mu, best_kappa = ll, mu_c, kap
        d_mu = (mu_hi - mu_lo) / 10.0
        l_span = (l_hi - l_lo) / 10.0
        mu_lo, mu_hi = max(0.02, best_mu - d_mu), min(0.98, best_mu + d_mu)
        kap_lo = max(0.4, best_kappa * math.exp(-l_span))
        kap_hi = min(60.0, best_kappa * math.exp(l_span))
        if step == 0:
            # Center subsequent refinements on the incumbent too.
            mu_lo, mu_hi = max(0.02, best_mu - d_mu * 2), min(0.98, best_mu + d_mu * 2)
    return (best_mu * best_kappa, (1.0 - best_mu) * best_kappa)


# --------------------------------------------------------------------------- #
# Hierarchical module block model
# --------------------------------------------------------------------------- #
def hierarchical_block_model(
    runs: list[dict[str, Any]],
    pack: dict[str, Any] | None = None,
    outcome_fn: Callable[[dict[str, Any]], int] | None = None,
    load_expectations: dict[str, float] | None = None,
    stale_family_runs: set[int] | None = None,
) -> dict[str, Any]:
    """Two-level empirical Bayes: global -> family -> module.

    Returns dict with `global_prior`, `families`, and `modules` (posterior summaries).
    Modules never observed still receive the global prior so LCB/Thompson policies
    can price unexplored levers honestly.
    """
    label = outcome_fn or (lambda r: is_block(r["outcome"]))
    total_n = len(runs)
    total_k = sum(int(label(r)) for r in runs)
    # Single Bernoulli runs identify the mean but not concentration; fit global prior
    # across binomial family counts instead, defaulting to Laplace strength 2.
    raw_mu = (total_k + 0.5) / (total_n + 2.0) if total_n else 0.25

    known_families = set(pack["families"]) if pack else set()
    fam_k: dict[str, int] = {}
    fam_n: dict[str, int] = {}
    mod_k: dict[str, int] = {}
    mod_n: dict[str, int] = {}
    mod_fams: dict[str, set[str]] = {}
    stale_rev_n: dict[str, int] = {}
    # v4.5.1: when a module's prose is rewritten to remove a proven filter trigger
    # (e.g. `dazed_fluster_panting` rev 1 "drowsily/dazed" -> rev 2 `torogao_warm`),
    # old-revision runs still inform family priors + load curve, but must NOT poison
    # the rewritten module's own arm posterior (covariate shift on prompt text).
    mod_rev: dict[str, int] = {
        m["id"]: int(m.get("prose_rev", 1)) for m in (pack or {}).get("modules", [])
    }
    stale_fam = stale_family_runs or set()
    for run_idx, rec in enumerate(runs):
        y = int(label(rec))
        fam = rec.get("family", "")
        # v4.6.2: a rewritten fixed shared costume (`costume_rev`) shifts the prompt text of
        # every module in that plate (runs 102-106). Keep the run in global_prior + load_curve,
        # but never blame its co-occurring modules or the revised family baseline for it.
        if run_idx in stale_fam:
            continue
        in_fam = fam in known_families
        if in_fam:
            fam_k[fam] = fam_k.get(fam, 0) + y
            fam_n[fam] = fam_n.get(fam, 0) + 1
        rec_revs = rec.get("module_revisions") or {}
        for mid in set(rec.get("modules", [])):
            cur_rev = mod_rev.get(mid, 1)
            if int(rec_revs.get(mid, 1)) != cur_rev:
                stale_rev_n[mid] = stale_rev_n.get(mid, 0) + 1
                continue
            mod_k[mid] = mod_k.get(mid, 0) + y
            mod_n[mid] = mod_n.get(mid, 0) + 1
            if in_fam:
                mod_fams.setdefault(mid, set()).add(fam)

    g_a, g_b = fit_shared_beta_prior(
        [(fam_k[f], fam_n[f]) for f in fam_n], default=(raw_mu * 2.0, (1.0 - raw_mu) * 2.0)
    )
    g_conc = min(8.0, max(1.0, g_a + g_b))
    g_mean = g_a / (g_a + g_b)

    # Level 1: family posteriors shrunk toward global prior.
    families: dict[str, dict[str, float]] = {}
    for fam in sorted(set(fam_n) | known_families):
        families[fam] = posterior_summary(
            fam_k.get(fam, 0), fam_n.get(fam, 0), g_mean * g_conc, (1.0 - g_mean) * g_conc
        )

    # Level 2: across-module overdispersion estimates concentration around family mean.
    m_a, m_b = fit_shared_beta_prior(
        [(mod_k[m], mod_n[m]) for m in mod_n], default=(g_mean * 3.0, (1.0 - g_mean) * 3.0)
    )
    mod_conc = min(12.0, max(1.5, m_a + m_b))

    def prior_for(mid: str) -> tuple[float, float]:
        # v4.6.2: shrink levers toward their OWN load-conditional null (mean P_curve(load_r)
        # over the runs where the lever appeared), not the unconditional/cross-family mean.
        # Otherwise high-load plates make every co-occurring zero-load lever look risky and
        # double-count the load effect already carried by `z_load`.
        if load_expectations and mid in load_expectations:
            p_mean = min(0.95, max(0.02, float(load_expectations[mid])))
            return (p_mean * mod_conc, (1.0 - p_mean) * mod_conc)
        fams = mod_fams.get(mid)
        if fams:
            p_mean = sum(families[f]["block_prob"] for f in fams) / len(fams)
            return (p_mean * mod_conc, (1.0 - p_mean) * mod_conc)
        return (g_mean * g_conc, (1.0 - g_mean) * g_conc)

    module_ids = set(mod_n)
    if pack:
        module_ids |= {m["id"] for m in pack["modules"]}
    modules: dict[str, dict[str, float]] = {}
    for mid in sorted(module_ids):
        a0, b0 = prior_for(mid)
        s = posterior_summary(mod_k.get(mid, 0), mod_n.get(mid, 0), a0, b0)
        if load_expectations and mid in load_expectations:
            s["shrinkage"] = "load_eb"
            s["load_expected"] = round(float(load_expectations[mid]), 4)
            s["excess_over_load"] = round(float(s["block_prob"]) - float(load_expectations[mid]), 4)
        else:
            s["shrinkage"] = "family_eb" if mid in mod_fams else "global_eb"
        s["prose_rev"] = mod_rev.get(mid, 1)
        if mid in stale_rev_n:
            s["stale_rev_trials_excluded"] = stale_rev_n[mid]
        modules[mid] = s

    return {
        "global_prior": {
            "alpha": round(g_a, 4),
            "beta": round(g_b, 4),
            "mean": round(g_mean, 4),
            "concentration": round(g_a + g_b, 4),
        },
        "families": families,
        "modules": modules,
    }


# --------------------------------------------------------------------------- #
# Moderation load curve: logit P(block) = b0 + b1 * load
# --------------------------------------------------------------------------- #
def fit_load_curve(
    points: Iterable[tuple[float, int]],
    *,
    prior_b0: float = -1.2,
    prior_b1: float = 0.15,
) -> dict[str, Any]:
    """Fit logistic P(block | load) with weak priors b0 ~ N(-1, 4), b1 ~ N(0.15, 0.09).

    `points` yields (moderation_load, is_block). Regularization keeps slope sane
    when only a handful of runs carry load metadata.
    """
    data = [(float(x), int(y)) for x, y in points if x >= 0]
    if not data:
        se0_prior = math.sqrt(1.0 / 0.5)
        se1_prior = math.sqrt(1.0 / 3.0)
        return {
            "fitted": False, "b0": prior_b0, "b1": prior_b1,
            "se_b0": round(se0_prior, 4), "se_b1": round(se1_prior, 4), "cov_b0_b1": 0.0,
            "b1_ci80": [round(prior_b1 - Z80 * se1_prior, 4), round(prior_b1 + Z80 * se1_prior, 4)],
            "slope_positive_80": False,
            "odds_ratio_per_point": round(math.exp(prior_b1), 4),
            "buckets": {}, "curve": {},
        }
    # Newton-Raphson on posterior mode with Gaussian priors; Hessian at MAP gives
    # Laplace-approximate covariance for slope/intercept uncertainty.
    b0, b1 = prior_b0, prior_b1
    prior_prec0, prior_prec1 = 0.5, 3.0
    h00, h01, h11 = prior_prec0, 0.0, prior_prec1
    for _ in range(25):
        g0 = prior_prec0 * (b0 - prior_b0)
        g1 = prior_prec1 * (b1 - prior_b1)
        h00, h01, h11 = prior_prec0, 0.0, prior_prec1
        for x, y in data:
            z = max(-30.0, min(30.0, b0 + b1 * x))
            p = 1.0 / (1.0 + math.exp(-z))
            w = max(1e-6, p * (1.0 - p))
            g0 += p - y
            g1 += (p - y) * x
            h00 += w
            h01 += w * x
            h11 += w * x * x
        det = h00 * h11 - h01 * h01
        if det <= 1e-9:
            break
        d0 = (h11 * g0 - h01 * g1) / det
        d1 = (-h01 * g0 + h00 * g1) / det
        b0 -= d0
        b1 -= d1
        b1 = max(-0.2, min(1.2, b1))
        if abs(d0) + abs(d1) < 1e-7:
            break

    det = max(1e-9, h00 * h11 - h01 * h01)
    var_b0 = h11 / det
    var_b1 = h00 / det
    cov_01 = -h01 / det
    se_b0, se_b1 = math.sqrt(var_b0), math.sqrt(var_b1)

    def prob_at(load: float) -> float:
        z = max(-30.0, min(30.0, b0 + b1 * load))
        return 1.0 / (1.0 + math.exp(-z))

    # Observed load buckets with Jeffreys-Laplace smoothing for honest reporting.
    bucket_defs = [("0-3", 0, 3), ("4-5", 4, 5), ("6-7", 6, 7), ("8+", 8, 999)]
    buckets: dict[str, dict[str, Any]] = {}
    for label, lo, hi in bucket_defs:
        sub = [y for x, y in data if lo <= x <= hi]
        if sub:
            k, n = sum(sub), len(sub)
            buckets[label] = {
                "trials": n,
                "blocks": k,
                "raw_rate": round(k / n, 3),
                "laplace_prob": round((k + 0.5) / (n + 2.0), 3),
            }
    half_point = (-b0 / b1) if b1 > 0.02 else None
    return {
        "fitted": True,
        "n_points": len(data),
        "b0": round(b0, 4),
        "b1": round(b1, 4),
        "se_b0": round(se_b0, 4),
        "se_b1": round(se_b1, 4),
        "cov_b0_b1": round(cov_01, 5),
        "b1_ci80": [round(b1 - Z80 * se_b1, 4), round(b1 + Z80 * se_b1, 4)],
        "slope_positive_80": bool(b1 - Z80 * se_b1 > 0.0),
        "odds_ratio_per_point": round(math.exp(b1), 4),
        "load_half_point": round(half_point, 2) if half_point is not None else None,
        "buckets": buckets,
        "curve": {str(load): round(prob_at(load), 4) for load in range(0, 13)},
    }


# --------------------------------------------------------------------------- #
# Pairwise friction (co-occurrence nuances learned from ledger)
# --------------------------------------------------------------------------- #
def pair_friction(
    runs: list[dict[str, Any]],
    module_posteriors: dict[str, dict[str, float]],
    run_loads: list[float] | None = None,
    load_curve: dict[str, Any] | None = None,
    min_trials: int = 3,
) -> dict[str, dict[str, Any]]:
    """Detect module pairs whose joint block rate exceeds a load-adjusted null.

    Naive co-occurrence flags ubiquitous stage anchors (e.g. caster margin) paired
    with any lever that appeared in heavy swim briefs. The null baseline here is
        base = max(P(A), P(B), mean P_curve(load_i) over the pair's runs)
    with prior strength 3. A pair is only flagged when n >= `min_trials`, posterior
    excess >= 0.12, AND the 10th-percentile lower bound clears `base` (credible
    separation rather than 2-run coincidence).
    """
    def curve_p(load: float) -> float:
        if not load_curve:
            return 0.0
        z = max(-30.0, min(30.0, float(load_curve["b0"]) + float(load_curve["b1"]) * load))
        return 1.0 / (1.0 + math.exp(-z))

    pair_k: dict[tuple[str, str], int] = {}
    pair_runs: dict[tuple[str, str], list[int]] = {}
    total_runs = max(1, len(runs))
    mod_freq: dict[str, int] = {}
    for idx, rec in enumerate(runs):
        y = is_block(rec["outcome"])
        mods = sorted(set(rec.get("modules", [])))
        for m in mods:
            mod_freq[m] = mod_freq.get(m, 0) + 1
        for pair in combinations(mods, 2):
            pair_k[pair] = pair_k.get(pair, 0) + y
            pair_runs.setdefault(pair, []).append(idx)

    out: dict[str, dict[str, Any]] = {}
    for (m1, m2), idxs in sorted(pair_runs.items()):
        n = len(idxs)
        if n < min_trials:
            continue
        # Ubiquitous anchors (>80% of ledger) carry no discriminative pair information.
        if mod_freq.get(m1, 0) / total_runs > 0.8 or mod_freq.get(m2, 0) / total_runs > 0.8:
            continue
        p1 = module_posteriors.get(m1, {}).get("block_prob", 0.25)
        p2 = module_posteriors.get(m2, {}).get("block_prob", 0.25)
        base = max(p1, p2)
        load_expected = 0.0
        if run_loads is not None and load_curve:
            valid_loads = [run_loads[i] for i in idxs if i < len(run_loads) and run_loads[i] >= 0]
            if valid_loads:
                load_expected = sum(curve_p(x) for x in valid_loads) / len(valid_loads)
                base = max(base, load_expected)
        s = posterior_summary(pair_k[(m1, m2)], n, base * 3.0, (1.0 - base) * 3.0)
        excess = s["block_prob"] - base
        if excess >= 0.12 and s["ci80_low"] > base:
            key = f"{m1}+{m2}"
            out[key] = {
                "modules": [m1, m2],
                "trials": float(n),
                "joint_block_prob": s["block_prob"],
                "joint_ci80_low": s["ci80_low"],
                "expected_max_marginal": round(max(p1, p2), 4),
                "expected_from_load": round(load_expected, 4),
                "null_baseline": round(base, 4),
                "excess_block_prob": round(excess, 4),
            }
    return out

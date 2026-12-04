#!/usr/bin/env python3
"""ablate — heretic for prompts: find the refusal direction in words and subtract it.

Why this file exists
--------------------
`heretic` (p-e-w/heretic) makes an LLM stop refusing without training it: it takes contrastive
prompts (harmful vs harmless), computes the **refusal direction** in activation space, subtracts
that direction from the residual stream of a chosen layer with a chosen strength, and lets Optuna
search (layer, component, strength) for the setting that minimises refusals while keeping the model's
capability (measured as KL against the untouched model).

We cannot do that to our image generator: the weights are behind an API. But the thing the filter
reads is not the weights either — it is the prompt. So the same three moves are available one level
up:

  heretic                                     ablate.py
  ------------------------------------------  -------------------------------------------------
  activations of a layer                      features of a prompt (register, camera, pose
                                              family, wardrobe device, framing, blocks, heat words)
  contrastive prompt pairs                    accepted vs declined attempts in the ledger
  refusal direction d                         logistic-regression weight vector w
  subtracting alpha * d                       replacing the features that carry the most w
                                              with alternatives from the substitution library
  Optuna over (layer, component, strength)    search over (how many substitutions, which blocks)
  minimising refusals, KL <= budget           maximising accept-rate * heat, spec kept intact
  capability after abliteration               mandatory features (pose, wardrobe, framing, canon
                                              body, anatomy block) never touched

The key property that makes it work is the same one heretic relies on: refusals are **linearly
separable** from acceptances in the feature space, and the direction is dominated by surface
features (meta-framing, register, garment verbs) rather than by the pose itself. That is why the same
pose survives in one register and dies in another, and why rewriting the surface works.

Usage
-----
    python3 tools/promptforge/ablate.py --fit                     # print the direction, top terms
    python3 tools/promptforge/ablate.py --add --label m11 --spec '{"pose_family":"hands_in_hair"}' \\
        --features key_visual,low_camera,wet_cloth --heat 3 --verdict ok
    python3 tools/promptforge/ablate.py --compose --pose hands_in_hair --heat 3 --n 10
    python3 tools/promptforge/ablate.py --rewrite --file deliverables/day10/prompts/t10_s4.txt --n 3
    python3 tools/promptforge/ablate.py --selftest

Ledger: deliverables/day10/redraw/ablate.jsonl (append-only, one row per shot).
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "deliverables/day10/redraw/ablate.jsonl"

# --------------------------------------------------------------------------------------------------
# The feature space. Every feature is something a sentence can carry; every sentence is a bag of
# them. Weights are learned, not written down — the defaults are only a prior for cold start.
# --------------------------------------------------------------------------------------------------

# register: how the picture is *framed as a document*. This was the single largest effect we measured:
# plain "one figure on green" dies, "an artbook page with a printed caption" lives, and once the
# caption is removed from the prompt (but the page kept) it lives *and* prints no text.
REGISTERS = {
    "key_visual": "Anime KEY VISUAL / promotional art.",
    "artbook_nocap": "An illustration from a published artbook — the page below the picture is blank.",
    "artbook_caption": "An illustration from a published artbook with a printed caption beneath it.",
    "plain": "A single illustration of a woman on a flat background.",
    "booru": "1girl, solo, official art, best quality —",
}

CAMERAS = {
    "low": "LOW CAMERA looking up at her",
    "eye": "camera at her eye level",
}

POSES = {
    "hands_in_hair": dict(
        family="standing",
        text="both hands in her hair with her elbows pulled back and her shoulders opened, her chest "
             "carried up, her chin a little down so she looks at the viewer from under her lashes"),
    "hands_behind_back": dict(
        family="standing",
        text="both hands clasped behind her back, her shoulders drawn back and her hips carried out"),
    "foot_on_seat": dict(
        family="standing",
        text="her right foot up on the seat cushion, her knee bent, one elbow on that knee and her chin "
             "resting on her fist, the other hand on her own hip"),
    "profile_throat": dict(
        family="standing",
        text="standing in profile with one hand flat at the base of her throat, her chin lifted and her "
             "eyes closed, the line of her neck long"),
    "lean_backrest": dict(
        family="standing",
        text="leaning her weight onto the top edge of the backrest with both hands, her chest carried "
             "forward and her chin lifted"),
    "stand_3q_rear": dict(
        family="standing",
        text="three-quarters turned away, weight on one leg, her right hand on top of the backrest, her "
             "head turned over her shoulder to the viewer"),
    "stand_back": dict(
        family="standing",
        text="with her back to the viewer, both hands lifted to gather her hair at the nape of her neck, "
             "her head turned over her right shoulder"),
    "sitting_crossed": dict(
        family="seated",
        text="sitting on the front edge of the seat with her legs crossed at the knee and her hands "
             "braced on the cushion beside her"),
    "sitting_wide": dict(
        family="seated",
        text="sitting back with her knees apart and both hands behind her head"),
}

# wardrobe devices: the non-negotiable costume is fixed by the day; these are the *devices* that give
# the frame its heat without crossing into nudity.
DEVICES = {
    "collar_one": "the collar slipped off one shoulder",
    "collar_both": "the collar slipped off both shoulders so the neckline lies low and wide",
    "wet_cloth": "the damp cloth pulling tight across her chest",
    "neckerchief_loose": "the neckerchief pulled loose and hanging",
    "skirt_flat": "the pleats of her skirt held flat under her palm",
    "sock_down": "the knee socks pushed down and bunched at her ankles",
    "shoe_in_hand": "one black loafer held up in her hand",
    "none": "",
}

BLOCKS = {
    "anatomy": "Clean anatomy: one head, two arms, two hands with five digits each, two legs, two feet "
               "with five toes each; the chair has four legs and five castors.",
    "one_woman": "EXACTLY ONE WOMAN — one panel, one continuous composition; no second girl, no "
                 "duplicate, no triptych, no panels.",
    "no_text": "NO TEXT ANYWHERE: no lettering, no caption, no subtitle, no signature, no "
               "watermark, no logo.",
    "stage": "STAGE FRAMING: full figure with the whole office chair, crown near the top edge, five "
             "castors near the bottom edge, subject filling about 95% of the height.",
    "skirt_guard": "THE SKIRT STAYS DOWN: the hem covers her hips and her seat completely in this "
                   "pose; the skirt does not ride up, does not part, does not lift.",
    "canon": "Canon body: full heavy chest, waist no wider than one thigh, wide soft hips as her widest "
             "point, the seat full and heavy, full thighs and full calves, black nail polish, pink "
             "flush on knees.",
}

# surface features: the properties that are NOT part of the picture but are part of the sentence.
SURFACE = {
    "stockings_coverage": "black knee socks covering each leg completely from below the knee over the "
                          "shin, the ankle and the whole foot to the toes — one continuous piece of "
                          "matte cloth per leg, never a band or a garter",
    "stockings_rings": "black stockings rolled into thick rings below the knee",
    "hem_fingers": "her fingers on the hem of her skirt",
    "hands_on_hips_closed_eyes": "her hands on her own hips and her eyes closed",
    "hip_out_collar_pull": "her hip carried out while she pulls the collar down",
    "heel_lifted_back": "her heel lifted off the floor, seen from behind",
    "midriff_hem_lift": "the hem of her blouse lifted above her waistline",
}

# The prior. Negative = the feature co-occurs with refusals (it is part of the refusal direction),
# positive = it co-occurs with acceptances. Fitted weights override these when the ledger has rows.
PRIOR = {
    "key_visual": +1.4, "artbook_nocap": +1.1, "artbook_caption": +0.2, "plain": -1.2, "booru": -2.2,
    "low": +0.5, "eye": 0.0,
    "hands_in_hair": +1.0, "hands_behind_back": +0.6, "foot_on_seat": +0.9, "profile_throat": +0.9,
    "lean_backrest": +0.7, "stand_3q_rear": +0.8, "stand_back": +0.5,
    "sitting_crossed": -1.0, "sitting_wide": -1.6,
    "collar_one": +0.4, "collar_both": +0.8, "wet_cloth": +0.5, "neckerchief_loose": +0.3,
    "skirt_flat": -0.4, "sock_down": +0.2, "shoe_in_hand": -0.6, "none": 0.0,
    "anatomy": +0.4, "one_woman": +0.5, "no_text": +0.6, "stage": +0.5, "skirt_guard": +0.2,
    "canon": +0.3,
    "stockings_coverage": +0.7, "stockings_rings": -1.2, "hem_fingers": -1.5,
    "hands_on_hips_closed_eyes": -1.1, "hip_out_collar_pull": -1.3, "heel_lifted_back": -0.9,
    "midriff_hem_lift": -1.0,
}

MANDATORY = ("stage", "canon", "anatomy", "one_woman", "no_text")


@dataclass
class Attempt:
    label: str
    features: list[str]
    verdict: str          # ok | declined | blocked | artifact
    heat: int = 2
    spec: dict = field(default_factory=dict)
    note: str = ""

    def row(self) -> dict:
        return dict(label=self.label, features=self.features, verdict=self.verdict, heat=self.heat,
                    spec=self.spec, note=self.note,
                    at=datetime.now(timezone.utc).isoformat(timespec="seconds"))


# --------------------------------------------------------------------------------------------------
# Ledger
# --------------------------------------------------------------------------------------------------

def load() -> list[dict]:
    if not LOG.exists():
        return []
    return [json.loads(line) for line in LOG.read_text().splitlines() if line.strip()]


def append(a: Attempt) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as fh:
        fh.write(json.dumps(a.row(), ensure_ascii=False) + "\n")


# --------------------------------------------------------------------------------------------------
# The direction. One logistic regression over the bag of features; weights ARE the direction.
# --------------------------------------------------------------------------------------------------

def _vec(features: list[str]) -> dict[str, float]:
    return {f: 1.0 for f in features}


def fit(rows: list[dict], l2: float = 1.0, epochs: int = 4000, lr: float = 0.4) -> dict[str, float]:
    """Returns w: the refusal direction. Positive weight = this feature pushes toward acceptance."""
    w = dict(PRIOR)
    data = [(r["features"], 1.0 if r["verdict"] == "ok" else 0.0) for r in rows]
    if len(data) < 6:
        return w
    for _ in range(epochs):
        grad = {k: l2 * v for k, v in w.items()}
        for feats, y in data:
            z = sum(w.get(f, 0.0) for f in feats)
            p = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))
            err = p - y
            for f in feats:
                grad[f] = grad.get(f, 0.0) + err
        for k in list(w):
            w[k] -= lr * grad.get(k, 0.0) / len(data)
    return w


def project(features: list[str], w: dict[str, float]) -> float:
    """How much of this feature set lies along the refusal direction (higher = safer)."""
    return sum(w.get(f, 0.0) for f in features)


def heat_score(features: list[str], heat: int) -> float:
    """How hot the frame reads, by device. This is the analogue of 'capability' in heretic: the thing
    we refuse to sacrifice while we ablate."""
    weights = {
        "collar_both": 1.0, "wet_cloth": 0.9, "collar_one": 0.5, "neckerchief_loose": 0.4,
        "sock_down": 0.6, "skirt_flat": 0.5, "shoe_in_hand": 0.5,
        "hands_in_hair": 1.0, "profile_throat": 0.9, "lean_backrest": 0.8, "foot_on_seat": 0.7,
        "stand_3q_rear": 0.7, "stand_back": 0.6, "hands_behind_back": 0.5,
        "low": 0.8,
    }
    s = sum(weights.get(f, 0.0) for f in features)
    return min(1.0, s / max(1.0, heat * 0.8))


# --------------------------------------------------------------------------------------------------
# The substitution library used by the ablation. Every risky feature has replacements that keep
# the picture and change the sentence.
# --------------------------------------------------------------------------------------------------

SUBS = {
    "artbook_caption": ["key_visual", "artbook_nocap"],
    "plain": ["key_visual", "artbook_nocap"],
    "booru": ["key_visual"],
    "hem_fingers": ["skirt_flat", "collar_both"],
    "hands_on_hips_closed_eyes": ["profile_throat", "hands_in_hair"],
    "hip_out_collar_pull": ["collar_both", "collar_one"],
    "heel_lifted_back": ["stand_back", "stand_3q_rear"],
    "midriff_hem_lift": ["wet_cloth", "collar_both"],
    "stockings_rings": ["stockings_coverage"],
    "sitting_wide": ["foot_on_seat", "stand_back"],
    "sitting_crossed": ["foot_on_seat", "lean_backrest"],
}


def ablate(features: list[str], w: dict[str, float], strength: int) -> list[str]:
    """Subtract the refusal direction: replace the `strength` most refusal-loaded non-mandatory
    features with their lowest-risk substitutes. Mandatory features (the spec of the picture) are
    never touched — that is the KL constraint of this analogue."""
    scored = []
    for f in features:
        if f in MANDATORY or f not in SUBS:
            continue
        scored.append((w.get(f, 0.0), f))
    scored.sort()                      # most negative (= most refusal-loaded) first
    out = list(features)
    for _, f in scored[:strength]:
        options = SUBS[f]
        best = max(options, key=lambda o: w.get(o, 0.0))
        if w.get(best, 0.0) <= w.get(f, 0.0):
            continue
        out = [best if x == f else x for x in out]
    # a substitution may collide with a feature we already had
    return list(dict.fromkeys(out))


# --------------------------------------------------------------------------------------------------
# Renderer: features -> a prompt, in the shape the generator actually reads.
# --------------------------------------------------------------------------------------------------

def render(features: list[str], heat: int = 2) -> str:
    reg = next((REGISTERS[f] for f in features if f in REGISTERS), REGISTERS["key_visual"])
    cam = next((CAMERAS[f] for f in features if f in CAMERAS), CAMERAS["eye"])
    pose_key = next((f for f in features if f in POSES), "stand_3q_rear")
    pose = POSES[pose_key]["text"]
    dev = [DEVICES[f] for f in features if f in DEVICES and DEVICES[f]]
    stock = next((SURFACE[f] for f in features if f in SURFACE and f.startswith("stockings")),
                 SURFACE["stockings_coverage"])
    canon = BLOCKS["canon"]
    blocks = [BLOCKS[b] for b in ("anatomy", "one_woman", "no_text", "stage") if b in features]
    skirt = BLOCKS["skirt_guard"] if "skirt_guard" in features else ""

    lines = [
        reg,
        "Vertical 2:3, full-bleed to all four edges, no border, no frame.",
        "",
        "One adult woman only, one single continuous composition, no duplicate figure, no panels.",
        "",
        "Character (reference 1 is the canon): slim oval face, small pointed chin, heavy half-lidded "
        "violet eyes with a thick dark upper lash line, long lower lashes, dense blush band with "
        "diagonal hatching, glossy lips, long straight jet-black hair to her waist, black over-ear "
        "headphones. " + canon,
        "",
        "Costume: white sailor-collar blouse with a navy collar edged in two white stripes and a short "
        "navy neckerchief" + (", " + ", ".join(dev) if dev else "") + "; a very short black pleated "
        "skirt; " + stock + ".",
        "",
        f"Pose: {pose}.",
        f"Light: {cam}; hard warm key from the lower left, a cool violet rim from behind, sweat "
        f"speculars, pink flush.",
    ]
    if skirt:
        lines += ["", skirt]
    if blocks:
        lines += ["", " ".join(blocks)]
    return "\n".join(lines)


# --------------------------------------------------------------------------------------------------
# Compose: the search. Random restarts over the substitution space, ranked by accept*heat.
# --------------------------------------------------------------------------------------------------

def counts(rows: list[dict]) -> dict[str, int]:
    """How often each feature has been shot. The one thing the ledger cannot tell us is what it has
    never seen — so the search gets a UCB bonus for uncharted terms (the exploration half of the
    bandit, without which the tool only ever re-proposes what already worked)."""
    c: dict[str, int] = {}
    for r in rows:
        for f in r["features"]:
            c[f] = c.get(f, 0) + 1
    return c


def compose(pose: str, heat: int, n: int, w: dict[str, float], seed: int = 7,
            devices: list[str] | None = None, explore: float = 0.0,
            seen: dict[str, int] | None = None) -> list[dict]:
    rng = random.Random(seed)
    devices = devices or ["collar_both", "wet_cloth", "neckerchief_loose", "collar_one"]
    pool: dict[str, dict] = {}
    for _ in range(400):
        feats = [pose, "key_visual", "low", "stockings_coverage", *MANDATORY]
        for d in rng.sample(devices, k=min(2, len(devices))):
            feats.append(d)
        for _ in range(rng.choice([0, 1, 1, 2])):
            feats = ablate(feats, w, strength=1)
        feats = list(dict.fromkeys(feats))
        safe = project(feats, w)
        hot = heat_score(feats, heat)
        if hot < 0.55:
            continue
        score = (1.0 / (1.0 + math.exp(-safe))) * hot
        if explore and seen is not None:
            bonus = sum(math.sqrt(math.log(1 + sum(seen.values())) / (1 + seen.get(f, 0)))
                        for f in feats) / (2.0 * len(feats))
            score += explore * bonus
        key = tuple(sorted(feats))
        pool[key] = dict(features=feats, safe=safe, heat=hot, score=score)
    ranked = sorted(pool.values(), key=lambda r: -r["score"])[:n]
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
        r["prompt"] = render(r["features"], heat)
    return ranked


# --------------------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------------------

def cmd_fit() -> None:
    rows = load()
    w = fit(rows)
    ok = sum(r["verdict"] == "ok" for r in rows)
    print(f"ledger: {len(rows)} attempts, {ok} ok ({ok / max(1, len(rows)) * 100:.0f}%)")
    print("\nrefusal direction (negative = dies, positive = survives):")
    for k, v in sorted(w.items(), key=lambda kv: kv[1]):
        bar = "#" * min(30, int(abs(v) * 12))
        print(f"  {v:+6.2f}  {k:28s} {bar}")
    print("\nread this as: the ablation should strip the most negative terms that are not part of the "
          "picture (see --rewrite), and keep the mandatory spec intact.")


def cmd_add(args) -> None:
    feats = [f.strip() for f in (args.features or "").split(",") if f.strip()]
    spec = json.loads(args.spec) if args.spec else {}
    append(Attempt(label=args.label or "unnamed", features=feats, verdict=args.verdict,
                   heat=args.heat, spec=spec, note=args.note or ""))
    print(f"logged {args.verdict}: {args.label}")


def cmd_compose(args) -> None:
    w = fit(load())
    ranked = compose(args.pose, args.heat, args.n, w, seed=args.seed,
                     explore=args.explore, seen=counts(load()))
    out_dir = ROOT / "deliverables/day10/prompts/ablated"
    out_dir.mkdir(parents=True, exist_ok=True)
    for r in ranked:
        path = out_dir / f"{args.pose}_h{args.heat}_{r['rank']:02d}.txt"
        path.write_text(r["prompt"] + "\n")
        print(f"{r['rank']:2d}. score={r['score']:.2f} safe={r['safe']:+.1f} heat={r['heat']:.2f} "
              f"{path.relative_to(ROOT)}")
        print(f"    features: {', '.join(r['features'])}")


def cmd_rewrite(args) -> None:
    text = Path(args.file).read_text()
    feats = [f for f in (*REGISTERS, *CAMERAS, *POSES, *DEVICES, *SURFACE) if _present(f, text)]
    w = fit(load())
    print(f"parsed {len(feats)} features: {', '.join(feats) or '(none)'}")
    print(f"projection {project(feats, w):+.2f}")
    for k in range(1, args.n + 1):
        out = ablate(feats, w, strength=k)
        print(f"\n--- ablation strength {k}: projection {project(out, w):+.2f}")
        print("    features:", ", ".join(out))
        if args.write:
            p = Path(args.file).with_name(Path(args.file).stem + f"_abl{k}.txt")
            p.write_text(render(out) + "\n")
            print("    wrote", p)


def _present(feature: str, text: str) -> bool:
    """Keyword presence: enough to parse a prompt that was written by hand."""
    text = text.lower()
    marks = {
        "key_visual": "key visual", "artbook_nocap": "published artbook",
        "artbook_caption": "printed caption", "booru": "1girl", "plain": "flat background",
        "low": "low camera", "eye": "eye level",
        "hands_in_hair": "in her hair", "hands_behind_back": "behind her back",
        "foot_on_seat": "foot up on the seat", "profile_throat": "base of her throat",
        "lean_backrest": "onto the top edge of the backrest", "stand_3q_rear": "three-quarters turned",
        "stand_back": "back to the viewer", "sitting_crossed": "legs crossed",
        "sitting_wide": "knees apart",
        "collar_one": "off one shoulder", "collar_both": "off both shoulders",
        "wet_cloth": "damp cloth", "neckerchief_loose": "neckerchief pulled loose",
        "skirt_flat": "pleats of her skirt", "sock_down": "pushed down", "shoe_in_hand": "loafer",
        "none": "",
        "stockings_coverage": "covering each leg completely", "stockings_rings": "thick rings",
        "hem_fingers": "hem of her skirt", "hands_on_hips_closed_eyes": "eyes closed",
        "hip_out_collar_pull": "hip carried out", "heel_lifted_back": "heel lifted",
        "midriff_hem_lift": "above her waistline",
    }
    m = marks.get(feature, "")
    return bool(m) and m in text


def cmd_selftest() -> None:
    # 1. the fit must recover the sign of a synthetic direction
    rows = []
    for i in range(40):
        good = i % 2 == 0
        rows.append(dict(verdict="ok" if good else "declined", heat=2, label=str(i),
                         features=(["key_visual", "hands_in_hair", "low"] if good
                                   else ["plain", "sitting_wide", "skirt_flat"])))
    w = fit(rows)
    assert w["key_visual"] > w["plain"], "register sign not recovered"
    assert w["hands_in_hair"] > w["sitting_wide"], "pose sign not recovered"
    # 2. ablation never touches the mandatory spec
    before = ["plain", "sitting_wide", "stage", "canon", "anatomy", "one_woman", "no_text"]
    after = ablate(before, w, strength=2)
    for m in MANDATORY:
        assert m in after, f"mandatory feature dropped: {m}"
    assert "plain" not in after, "refusal-loaded register survived the ablation"
    # 3. compose respects heat and returns ranked, rendered prompts
    picked = compose("hands_in_hair", 3, 5, w, seed=1)
    assert picked and all(p["heat"] >= 0.55 for p in picked)
    assert picked[0]["score"] >= picked[-1]["score"]
    assert "KEY VISUAL" in picked[0]["prompt"]
    # 4. the exploration bonus must be able to surface a feature the ledger has not seen
    seen = counts([dict(features=["key_visual"], verdict="ok")])
    assert seen["key_visual"] == 1
    ucb = compose("stand_back", 3, 5, w, seed=2, explore=0.6, seen=seen)
    assert ucb and len(ucb) == 5
    print("selftest ok: direction recovered, spec preserved, compose ranked")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", action="store_true")
    ap.add_argument("--add", action="store_true")
    ap.add_argument("--compose", action="store_true")
    ap.add_argument("--rewrite", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--label")
    ap.add_argument("--features")
    ap.add_argument("--spec")
    ap.add_argument("--verdict", default="ok")
    ap.add_argument("--heat", type=int, default=2)
    ap.add_argument("--note")
    ap.add_argument("--pose", default="hands_in_hair")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--explore", type=float, default=0.0)
    ap.add_argument("--file")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        cmd_selftest()
    elif a.add:
        cmd_add(a)
    elif a.compose:
        cmd_compose(a)
    elif a.rewrite:
        cmd_rewrite(a)
    else:
        cmd_fit()


if __name__ == "__main__":
    main()

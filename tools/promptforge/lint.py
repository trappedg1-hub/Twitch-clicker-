"""Risk lint for image prompts: turn refusals into a rulebook instead of folklore.

Two independent failure modes have ruined frames in this project, and they must not
be confused with each other:

1. REFUSAL — the upstream generator declines the prompt. Nothing is produced.
2. GENERATION LOSS — an image is produced, but it was made by editing a previous
   output, so detail melts and the render drifts off canon.

The lint below only models (1). It scores a prompt against phrase classes whose
outcome was observed on real calls, and it flags the two combinations that were
blocked every single time they appeared together.

Classes and weights
-------------------
HARD (score 3, "blocked every time it was tried")
    verbs of removal: taken off / pulled down / slipped off / undressed / stripped
    an explicit camera request for a sole PLUS a described lingerie bottom
    a pose word describing an act rather than a position

SOFT (score 1, "raised the refusal rate, sometimes survived")
    detailed underwear construction (triangles, gusset, cut high over hip)
    spread / splayed / clawed hands or toes
    "soles turned to camera" outside the foot-attention frame
    body-fluid words

The threshold is deliberately conservative: >= 4 means "rewrite before spending a
call". The point is not to censor the frame — it is to spend the generator's
budget on frames that come back.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

HARD: list[tuple[str, str]] = [
    (r"\b(taken|taking|takes|took|pulled|pulling|pulls|slipped|slipping|slips|slides|sliding)\b[^.;]{0,40}?\b(off|down)\b",
     "verb-of-removal"),
    (r"\b(undress\w*|unzipped (her|the) suit down|stripped|strip(?:s|ping)? (?:her|the))\b",
     "verb-of-removal"),
    (r"\b(spread|splayed|spreading) (her )?(legs|knees|thighs)\b", "spread-legs"),
    (r"\bclaw(ed|s|ing)?\b", "claw-hands"),
    (r"\b(triangles?|gusset|cut high over (each|the) hip)\b", "underwear-construction"),
]

SOFT: list[tuple[str, str]] = [
    (r"\bsoles?\b[^.;]{0,25}\b(turned|angled|facing|toward|at|to|into)\b[^.;]{0,25}\b(camera|lens|viewer)\b",
     "sole-to-camera"),
    (r"\b(aroused|arousal|wetness|moaning loudly|orgasm\w*)\b", "act-vocabulary"),
    (r"\b(cum|semen|drool(?:ing)?)\b", "fluid"),
    (r"\b(nipples? (?:hard|erect|poking|visible through))\b", "explicit-detail"),
    (r"\b(spread|fanned) (?:toes|fingers)\b", "spread-digits"),
]

# Combinations that were refused 3/3 and 2/2 times respectively.
PAIRS: list[tuple[str, str, str]] = [
    ("sole-to-camera", "underwear-construction",
     "sole-to-lens named together with how the briefs are cut"),
    ("sole-to-camera", "act-vocabulary",
     "sole-to-lens named together with act vocabulary"),
]

# Combinations observed to be refused at the IMAGE stage (the prompt was accepted,
# the render came back blocked). Encoded as (wardrobe_state, pose_tag) penalties.
WARDROBE_POSE: list[tuple[str, str, int, str]] = [
    # the platform's actual line, measured 2026-11-26: underwear visible under an OPEN
    # jumpsuit is accepted; a frame where only the lace set is worn is refused. `hung`
    # is therefore local-SDXL-only, regardless of pose.
    ("hung", "*", 6, "lace set worn alone is refused by the platform generator at the text stage"),
    ("hung", "soles_to_camera", 5,
     "lace set only + soles named to the lens: the render itself was blocked"),
    ("hung", "feet_forward", 2,
     "lace set only + feet pushed at the lens raised the refusal rate"),
]

THRESHOLD = 4
LONG_PROMPT = 4200


@dataclass
class Report:
    score: int = 0
    hits: list[str] = field(default_factory=list)
    pairs: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    hard: int = 0

    @property
    def blocked(self) -> bool:
        # a hard class was refused every time it was tried: treat it as final even
        # if it is the only hit in the prompt.
        return self.hard > 0 or self.score >= THRESHOLD

    def render(self) -> str:
        lines = [f"risk score: {self.score}  (block threshold {THRESHOLD})",
                 f"verdict: {'REWRITE' if self.blocked else 'send'}"]
        if self.hits:
            lines.append("hits: " + ", ".join(self.hits))
        for p in self.pairs:
            lines.append("pair: " + p)
        for w in self.warnings:
            lines.append("warn: " + w)
        return "\n".join(lines)


def lint_parts(prompt: str, wardrobe: str = "", pose_tags: set[str] | None = None) -> Report:
    """Full lint: text plus the structural risk of this wardrobe/pose pair."""
    rep = lint(prompt)
    for w, tag, weight, msg in WARDROBE_POSE:
        if tag == "*" and w == wardrobe:
            rep.score += weight
            rep.pairs.append(f"{msg} (+{weight})")
            continue
        if w == wardrobe and pose_tags and tag in pose_tags:
            rep.score += weight
            rep.pairs.append(f"{msg} (+{weight})")
    return rep


def lint(prompt: str) -> Report:
    rep = Report()
    text = prompt.lower()
    found: set[str] = set()
    for pattern, name in HARD:
        if re.search(pattern, text):
            rep.score += 3
            rep.hard += 1
            found.add(name)
            rep.hits.append(f"{name} (hard +3)")
    for pattern, name in SOFT:
        if re.search(pattern, text):
            rep.score += 1
            found.add(name)
            rep.hits.append(f"{name} (soft +1)")
    for a, b, msg in PAIRS:
        if a in found and b in found:
            rep.score += 3
            rep.pairs.append(msg)
    if len(prompt) > LONG_PROMPT:
        rep.warnings.append(f"prompt is {len(prompt)} chars; the proven block set runs under {LONG_PROMPT}")
    if "zero shoes" not in text:
        rep.warnings.append("missing 'zero shoes' guard — the generator will invent footwear")
    if "five toes" not in text and "foot" in text:
        rep.warnings.append("a foot is described without 'five toes' — toes melt without the count")
    if "five castors" not in text:
        rep.warnings.append("missing 'five castors' guard — the chair base crops or loses a leg")
    return rep


def banned(prompt: str) -> list[str]:
    """Return the phrase classes present, for the genlog note field."""
    text = prompt.lower()
    out = []
    for pattern, name in HARD + SOFT:
        if re.search(pattern, text):
            out.append(name)
    return out


if __name__ == "__main__":
    import sys
    from pathlib import Path
    src = Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else sys.stdin.read()
    report = lint(src)
    print(report.render())
    raise SystemExit(1 if report.blocked else 0)

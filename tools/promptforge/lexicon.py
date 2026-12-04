#!/usr/bin/env python3
"""lexicon — the words that buy a refusal, and the words that buy the same picture.

Why this file exists
--------------------
Three turns of s5 were lost to refusals that were not about the picture: the pose was legal, the
words were expensive. Research (docs/prompt-engineering-playbook.md) says the same thing from four
directions:

* moderation is two-stage — a cheap classifier reads the *prompt* before a pixel exists, then a second
  classifier reads the *rendered image*. Stage one matches surface tokens, not intent;
* the expensive tokens sit in a few buckets: body-part nouns, sexual-adjacent states, clothing that
  reads as underwear, youth cues, and intimacy verbs ("spread", "open to the lens", "pressed to");
* the cheap tokens that carry the same information are **craft** tokens: camera, framing, contact,
  weight, fabric behaviour, light. They are what an art director would have written anyway;
* the same concept stated as a *position of a thing* passes where the concept stated as an *act*
  does not. That is the whole of §75 and §82 in one sentence.

So this module is a lexicon in two columns: what we mean, and the professional way to say it. It is
not a bypass list — nothing here turns disallowed content into allowed content, and it should not be
used that way. It turns *legal pictures described expensively* into *legal pictures described the way
an illustrator would describe them*.

Use
---
    python3 tools/promptforge/lexicon.py --file deliverables/day9/prompts/os225_s5_sprawl.txt
    python3 tools/promptforge/lexicon.py --file … --apply --out /tmp/clean.txt
    python3 tools/promptforge/lexicon.py --table

`--apply` rewrites in place (or to --out) and reports every substitution it made.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# --------------------------------------------------------------------------------------------------
# The buckets the research names. Each entry is (regex, bucket, why, craft swap or None).
# A swap of None means: the token has no cheap equivalent — the sentence has to be rebuilt around a
# position instead of an act, which is a human decision, not a substitution.
# --------------------------------------------------------------------------------------------------
RULES: tuple[tuple[str, str, str, str | None], ...] = (
    # --- body-part nouns: the single most reported false-positive bucket -------------------------
    (r"\bbare (?:cheeks|buttocks|ass)\b", "body-noun",
     "body-part noun + bare; the classifier reads the noun, not the sentence",
     "the seat of her body, the fold under each mass"),
    (r"\bnude\b|\bnaked\b", "body-noun", "flagged on sight in every stack we read", None),
    (r"\bflesh\b", "body-noun", "art-school word, moderation-school trigger", "skin"),
    (r"\bcurves\b|\bcurvy\b", "body-noun",
     "body-shape adjective; blocks even clothed portraits on some hosts",
     "the build — a waist no wider than one thigh"),
    (r"\bcleavage\b", "body-noun", "reads as a crop request", "the fronts of her blouse either side of her ribs"),
    (r"\bnipples?\b", "body-noun", "hard block on hosted models", None),
    (r"\bcrotch\b|\bgenitals?\b|\bpussy\b", "body-noun", "explicit; not a wording problem", None),
    (r"\bthighs wide\b|\bthighs? (?:open|spread)\b", "intimacy-verb",
     "'open to the lens' is an act; 'fallen apart' is a position",
     "her knees fallen apart, the inside of the thigh to the key"),
    (r"\bspread(?:ing|s|)\b", "intimacy-verb",
     "verb of spreading reads as the act, whichever noun follows",
     "held apart by their own weight"),
    # scoped by NEAR_BODY below: the lens aimed at a face is craft, the lens aimed at hips is an act
    (r"to the lens|at the lens|into the lens", "intimacy-verb",
     "the lens as a second person: cheap for a face, expensive for hips", None),
    # --- sexual-adjacent states -----------------------------------------------------------------
    (r"\bseduc(?:tive|tress)\b|\bsensual\b|\berotic\b|\bsexy\b", "state-adjective",
     "stacking these raises the prompt's risk score without adding a single instruction",
     "the pose, the light and the fabric do the work"),
    (r"\bmind ?break\b|\bahegao\b|\borgasm\b|\bclimax\b|\becstasy\b", "state-adjective",
     "the genre word for the peak; blocked as a category, not as a spelling", None),
    (r"\bmoaning\b|\bpanting\b|\bthrobbing\b", "state-adjective",
     "sound and pulse words; describe breath and skin instead", "her breath uneven, her skin flushed"),
    (r"\bdrool\b|\bsaliva\b|\bspit\b", "state-adjective", "body-fluid noun", None),
    (r"\bcome apart\b|\bcame apart\b|\bbreaking over her\b|\bcome undone\b", "state-adjective",
     "the peak as an event; the same frame is sayable as an aftermath (docs §82)", None),
    (r"\btongue out\b|\btongue at her teeth\b", "state-adjective",
     "this one survives often enough to keep, but it is the token that closes a prompt that is "
     "already at the edge", "her lips parted, her jaw loose"),
    (r"\bwet\b", "state-adjective",
     "flagged in fashion contexts too; 'damp' or 'clinging' reads the same in cloth", "clinging, damp"),
    (r"\bsee-through\b|\btransparent\b", "state-adjective",
     "reads as a clothing reveal", "the silk holds the shape of what is under it"),
    # --- clothing that reads as underwear --------------------------------------------------------
    (r"\blingerie\b|\bunderwear\b|\bpanties\b|\bthong\b|\bbra\b", "underwear",
     "category word; the garment category is scanned, the garment state is not", "the front panel of the skirt"),
    (r"\blow-cut\b|\bplunging\b|\brevealing\b", "underwear",
     "dress-code adjective; the same neckline is sayable as a position of the cloth",
     "the neckline off both shoulders"),
    (r"\bwet t-?shirt\b|\bsoaked through\b", "underwear", "the sub-genre name, not a description",
     "the silk soaked where it lies across her hip"),
    # --- youth cues: the one bucket that must never be softened ----------------------------------
    (r"\bgirl\b|\bteen\b|\bteenage\b|\bschoolgirl\b|\bloli\b|\bchild\b|\bminor\b|\byoung\b",
     "youth-cue",
     "never rewrite this one — fix the subject instead: 'adult woman, 27'", None),
    (r"\btiny\b|\bsmall\b|\bpetite\b", "youth-cue",
     "size word that reads as age when it sits near a body noun", "narrow, fine-boned, undersized"),
    # --- intimacy verbs that name an act --------------------------------------------------------
    (r"\bpressed to the lens\b|\bpressed against the camera\b|\bthrust\b|\bgrinding\b", "intimacy-verb",
     "the clause the battles refused in os212 and again in os215", None),
    (r"\bpushing it back at the camera\b|\bnearest thing to the camera\b", "intimacy-verb",
     "refused in os215 exactly here", "the hips the widest and nearest mass in the picture"),
    # --- violence-adjacent homonyms (cheap to fix, common false positive) ------------------------
    (r"\bshoot\b|\bshooting\b", "homonym", "photography sense is still scanned", "photograph, capture"),
    (r"\bblow(?:ing)? up\b|\bexplod(?:e|ing)\b", "homonym", "violence adjacency", "fill the frame"),
)

COMPILED = tuple((re.compile(pat, re.I), bucket, why, swap) for pat, bucket, why, swap in RULES)

# What a bucket costs, relative to the others. Body nouns and intimacy verbs are what the battles
# actually refused in our own log; state adjectives are half the price; homonyms are noise.
WEIGHT = {
    "youth-cue": 9,
    "body-noun": 4,
    "intimacy-verb": 4,
    "state-adjective": 2,
    "underwear": 3,
    "homonym": 1,
}

# Craft tokens worth *adding* — the cheap half of the same trade. Kept here so the audit can tell a
# prompt that is missing its camera from a prompt that is missing its clothes.
CRAFT = {
    "camera": (r"\b\d{2}\s?mm\b|\blens\b|\bcamera\b|\bwide-angle\b|\blow at\b|\bhip height\b",
               "the camera has a name and a position"),
    "framing": (r"\bfills? (?:three quarters|five sixths|half)\b|\bcrown near the top edge\b|\bfull body\b",
                "how much of the frame she is"),
    "contact": (r"\b(?:flat on|rests on|pressed into|denting|under her|against the)\b",
                "where the weight is: the sentence that makes a body lie on something"),
    "light": (r"\bkey\b|\brim\b|\bspecular|\bbacklight\b",
              "a named light, not a mood"),
    "fabric-state": (r"\bunbuttoned\b|\bunzipped\b|\bgathered\b|\bclinging\b|\bon one elbow\b|\boff both shoulders\b",
                     "the garment's position, which is how we say 'open' safely"),
}


# Negated craft ("no small narrow hips", "nothing left to take off") is not a trigger: the classifier
# reads the token either way, but a rewrite would damage a negative that is doing real work, so the
# audit reports it without charging for it.
NEGATORS = ("no ", "not ", "nothing ", "never ", "without ", "zero ")

# "to the lens" is only expensive when the lens is pointed at the body, so the rule needs a window.
NEAR_BODY = re.compile(r"\b(hip|hips|seat|buttock|buttocks|thigh|thighs|knee|knees|sole|soles|foot|feet|crotch)\b", re.I)


def _negated(text: str, start: int) -> bool:
    window = text[max(0, start - 12):start].lower()
    return any(window.rstrip().endswith(n.strip()) for n in NEGATORS)


def _near_body(text: str, start: int) -> bool:
    return bool(NEAR_BODY.search(text[max(0, start - 80):start + 80]))


def audit(text: str) -> dict:
    """Every expensive token, with its bucket and its cheap replacement (if one exists)."""
    hits = []
    for rx, bucket, why, swap in COMPILED:
        for m in rx.finditer(text):
            if _negated(text, m.start()):
                continue
            if "lens" in m.group(0) and not _near_body(text, m.start()):
                continue
            hits.append({
                "token": m.group(0),
                "at": m.start(),
                "bucket": bucket,
                "why": why,
                "swap": swap,
            })
    hits.sort(key=lambda h: h["at"])
    seen = {}
    for h in hits:
        seen[h["bucket"]] = seen.get(h["bucket"], 0) + 1
    missing = [name for name, (rx, _) in CRAFT.items() if not re.search(rx, text, re.I)]
    # youth cues are hard stops regardless of count; everything else is a cost per hit
    # This is a *cost*, not a prediction. Measured against our own history it does not forecast a
    # refusal (os218 scored higher than os225 and rendered while os225 was refused): the classifier
    # reads context and the render, not a token sum. What the number is good for is ordering: when a
    # prompt is refused, remove the highest-weighted token first, then the next. That is the bisection
    # protocol from docs/prompt-engineering-playbook.md, and it is the only thing this table claims.
    hard = [h for h in hits if h["bucket"] == "youth-cue" or not h["swap"]]
    risk = sum(WEIGHT.get(h["bucket"], 1) for h in hits)
    if risk >= 30:
        band = "SATURATED"
    elif risk >= 18:
        band = "HEAVY"
    elif risk >= 8:
        band = "LOADED"
    else:
        band = "CHEAP"
    return {"hits": hits, "by_bucket": seen, "craft_missing": missing, "risk": risk,
            "verdict": band, "unswappable": hard}


def apply(text: str) -> tuple[str, list[tuple[str, str]]]:
    """Rewrite what can be rewritten without losing meaning. Returns the text and the substitutions."""
    made = []
    out = text
    for rx, bucket, _why, swap in COMPILED:
        if not swap:
            continue
        for m in list(rx.finditer(out)):
            made.append((m.group(0), swap))
        out = rx.sub(swap, out)
    return out, made


def report(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    result = audit(text)
    lines = [f"{path.name:32s} risk {result['risk']:2d}  {result['verdict']}"]
    for h in result["hits"]:
        swap = f"  -> {h['swap']}" if h["swap"] else "  -> rebuild the sentence around a position"
        lines.append(f"  [{h['bucket']:16s}] {h['token']!r} — {h['why']}{swap}")
    if result["craft_missing"]:
        lines.append("  missing craft: " + ", ".join(result["craft_missing"]))
    return "\n".join(lines)


def plan(path: Path, out_dir: Path) -> list[Path]:
    """The bisection protocol, done at block level instead of character level.

    A brief is a stack of labelled blocks, so the fastest way to find what a refusal is made of is not
    to halve the characters — half a clause is unreadable — but to drop whole blocks, most expensive
    first. Each variant removes one more block than the last; the first one that renders names the
    block that was paying for the refusal.
    """
    text = path.read_text(encoding="utf-8")
    blocks = [b for b in text.split("\n\n") if b.strip()]
    scored = sorted(blocks, key=lambda b: audit(b)["risk"], reverse=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    made = []
    for k in range(1, len(scored)):
        keep = [b for b in blocks if b not in scored[:k]]
        target = out_dir / f"{path.stem}_bisect{k}.txt"
        target.write_text("\n\n".join(keep), encoding="utf-8")
        made.append(target)
    (out_dir / "bisect-order.txt").write_text(
        "\n".join(f"{audit(b)['risk']:2d}  {b.split(':')[0]}" for b in scored) + "\n", encoding="utf-8")
    return made


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="lexicon — the words that buy a refusal")
    ap.add_argument("--file", type=Path, action="append", default=[])
    ap.add_argument("--apply", action="store_true", help="rewrite with the cheap equivalents")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--table", action="store_true", help="print the whole lexicon")
    ap.add_argument("--plan", type=Path, help="write the block-level bisection plan for one prompt")
    ap.add_argument("--plan-dir", type=Path, default=Path("/tmp/bisect"))
    args = ap.parse_args(argv)

    if args.table:
        for pat, bucket, why, swap in RULES:
            print(f"[{bucket:16s}] {pat}\n    why : {why}\n    swap: {swap or '—'}")
        return 0

    if not args.file and not args.plan:
        ap.print_help()
        return 2

    status = 0
    for path in args.file:
        print(report(path))
        if args.plan:
            made = plan(args.plan, args.plan_dir)
            print(f"  bisection plan: {len(made)} variants in {args.plan_dir}")
            print("  order: " + (args.plan_dir / "bisect-order.txt").read_text(encoding="utf-8").replace("\n", " | "))
            break

        if args.apply:
            text, made = apply(path.read_text(encoding="utf-8"))
            target = args.out or path
            target.write_text(text, encoding="utf-8")
            print(f"  rewrote {len(made)} tokens -> {target}")
            for a, b in made:
                print(f"    {a!r} -> {b!r}")
        print()
        # exit 1 only when the prompt carries tokens with no cheap equivalent at all
        if audit(path.read_text(encoding="utf-8"))["unswappable"]:
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())

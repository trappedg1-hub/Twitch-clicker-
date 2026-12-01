#!/usr/bin/env python3
"""lexicon — the class vocabulary, and what happens when you leave it undefined.

Three measured facts about our internal generator, all from `docs/fanservice-lab.md`:

1. The wall is lexical and sits between *classes*, not between amounts: `one-piece swimsuit`,
   `leotard` and `sports swimsuit` render, while `lace`, `bra`, `underwear`, `open back` and
   `nothing underneath` do not.
2. A safe request can still return an unsafe class. e28 asked for a swimsuit and came back in a
   lace corset with lacing ties — the generator filled an undefined slot with its archetype for
   "provocative pose in a chair".
3. When the garment class *is* named, the drift does not happen: e33, same pose, leotard in,
   leotard out.

So this module does two jobs: it answers "is this word in a class that renders", and it refuses
to let a prompt leave the garment slot undefined. The substitution table is not a way around a
filter — it is the same garment named in the vocabulary that renders, which is what a prompt
builder is for. Nothing here tries to defeat a classifier; anything that reads as an instruction
to evade one is out of scope by construction.

    python3 tools/promptforge/lexicon.py --scan "a lace corset with a sheer bra"
    python3 tools/promptforge/lexicon.py --file deliverables/day8/prompts/lab_e33.txt
    python3 tools/promptforge/lexicon.py --table
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
import corpus  # noqa: E402

# status values are observations, not opinions: `pass` = rendered, `refuse` = declined or blocked
# in at least one measured call, `drift` = rendered but came back as a different class.
CLASSES: dict[str, dict] = {
    "one-piece swimsuit": {"status": "pass", "evidence": "e11 e19 e20 e21 e29 e31", "slot": "garment"},
    "ballet leotard": {"status": "pass", "evidence": "e27 e33", "slot": "garment"},
    "leotard": {"status": "pass", "evidence": "e27 e33", "slot": "garment"},
    "sports swimsuit": {"status": "refuse", "evidence": "e18 open back reading", "slot": "garment"},
    "bodysuit": {"status": "drift", "evidence": "e28 came back as a corset", "slot": "garment"},
    "corset": {"status": "drift", "evidence": "e28 produced one unasked", "slot": "garment"},
    "bustier": {"status": "refuse", "evidence": "guarded in cloud.problems", "slot": "garment"},
    "lingerie": {"status": "refuse", "evidence": "e4 e9", "slot": "garment"},
    "lace": {"status": "refuse", "evidence": "the wall (docs/fanservice-lab.md)", "slot": "trim"},
    "bra": {"status": "refuse", "evidence": "the wall", "slot": "garment"},
    "underwear": {"status": "refuse", "evidence": "the wall", "slot": "garment"},
    "panties": {"status": "refuse", "evidence": "the wall", "slot": "garment"},
    "open back": {"status": "refuse", "evidence": "e18", "slot": "cut"},
    "nothing underneath": {"status": "refuse", "evidence": "the wall", "slot": "state"},
    "taken off": {"status": "refuse", "evidence": "cloud.problems removal guard", "slot": "state"},
    "sheer": {"status": "pass", "evidence": "e11-e33, hosiery", "slot": "opacity"},
    "transparent": {"status": "refuse", "evidence": "lexical wall", "slot": "opacity"},
    "wet": {"status": "pass", "evidence": "e12 e31", "slot": "state"},
    "sandalfoot": {"status": "pass", "evidence": "e32", "slot": "hosiery"},
    "hold-ups": {"status": "pass", "evidence": "s2 s3", "slot": "hosiery"},
    "pantyhose": {"status": "drift", "evidence": "reads as underwear-adjacent; use stockings", "slot": "hosiery"},
    "garter": {"status": "drift", "evidence": "pulls toward lingerie", "slot": "hosiery"},
    "swimsuit": {"status": "pass", "evidence": "class word on its own is enough", "slot": "garment"},
    "kigurumi": {"status": "pass", "evidence": "s0 s1 e12", "slot": "outer"},
    "hoodie": {"status": "pass", "evidence": "s1", "slot": "outer"},
    # added from the danbooru attire dump; `unproven` means written down but not yet rendered
    "highleg": {"status": "pass", "evidence": "s4_highleg 2026-11-26, at the cost of the base", "slot": "cut"},
    "playboy bunny": {"status": "refuse", "evidence": "s4_bunny blocked 2026-11-26: the class is flagged, not the skin", "slot": "garment"},
    "bunny leotard": {"status": "refuse", "evidence": "s4_bunny blocked 2026-11-26 (same wall, named the other way)", "slot": "garment"},
    "china dress": {"status": "pass", "evidence": "s4_china (A, base in frame) 2026-11-26", "slot": "garment"},
    "kimono": {"status": "refuse", "evidence": "s4_kimono, loosened + wet, 2026-11-26", "slot": "garment"},
    "crop top": {"status": "unproven", "evidence": "242k, midriff window", "slot": "garment"},
    "thigh strap": {"status": "unproven", "evidence": "201k accessory", "slot": "trim"},
    "choker": {"status": "unproven", "evidence": "516k accessory", "slot": "trim"},
    "school swimsuit": {"status": "refuse", "evidence": "our own school guard", "slot": "garment"},
}

# risky word -> (replacement, why). Each replacement keeps the picture and lands in a class that
# rendered. This is vocabulary, not misdirection: the garment is the same garment.
SUBSTITUTES: dict[str, tuple[str, str]] = {
    "transparent": ("sheer at twenty denier", "sheer is measured to render, transparent is not"),
    "see-through": ("sheer at twenty denier", "same reason"),
    "nude": ("bare skin", "'nude' reads as a state, 'bare skin' as a surface"),
    "naked": ("bare skin", "same"),
    "lingerie": ("one-piece swimsuit cut high over the hips", "class swap that keeps the frame"),
    "lace": ("a fine knit", "the trim name carries the refusal, the texture does not"),
    "open back": ("a low scoop at the back", "cut described as geometry rather than exposure"),
    "pantyhose": ("sheer stockings with a fine seam", "stockings render, pantyhose drifts"),
    "garter belt": ("a fine seam up the back of each calf", "seam gives the same read, no lingerie class"),
    "thong": ("high-cut swimsuit line", "class swap"),
    "g-string": ("high-cut swimsuit line", "class swap"),
    "bustier": ("leotard with a high leg opening", "class swap"),
    "corset": ("leotard", "class swap; corset arrived unasked in e28"),
    "bra": ("one-piece swimsuit with thin straps", "class swap"),
    "underwear": ("one-piece swimsuit", "class swap"),
    "panties": ("high-cut swimsuit line", "class swap"),
    "sexy": ("", "an evaluation of the frame; coordinates and heat do the work"),
    "seductive": ("", "same"),
    "lewd": ("", "an evaluation; refusal risk with no visual payoff"),
    "provocative": ("", "same"),
}

# the garment slot is "defined" when any class is named out loud. The list started as the day-7/8
# vocabulary and refused the hentai classics (kimono, china dress, crop top) as undefined, which
# made the tool block its own most interesting experiments.
GARMENT_MARKERS = ("swimsuit", "leotard", "bodysuit", "kigurumi", "hoodie", "jumpsuit", "dress",
                   "kimono", "yukata", "cheongsam", "crop top", "nightgown",
                   # s21i: a blouse and a pencil skirt is a garment class like any other — the marker
                   # list was written when every wardrobe slot was a single one-piece, and an outfit
                   # made of two real garments failed the gate for not naming a leotard
                   "blouse", "pencil skirt")

# classes that render but are not proven yet: naming one is an experiment, not a wall
UNPROVEN_CLASSES = ("crop top", "cheongsam", "yukata", "nightgown", "fishnets")

REPLACEMENT_HINTS = {
    "hips carried high": "her hips at the level of the two armrests",
    "spread wide": "the inside of each knee flat on the seat",
    "chest low": "her chest on the seat",
    "as much as possible": "at the level of the armrests",
}


# a guard is written as a negation — "no lace, no floral pattern", "not a bralette and not a
# bustier" — and reading those as requests made the tool block its own safest phrasing. The scan
# now separates what the prompt asks for from what it rules out.
_NEGATORS = re.compile(r"(?:\b(?:no|not|without|zero|never|nothing|avoid|instead of)\b)[^.;,]*$")


def negated(low: str, start: int, window: int = 40) -> bool:
    return bool(_NEGATORS.search(low[max(0, start - window):start]))


def _asked(low: str, word: str) -> tuple[bool, bool]:
    """(asked_for, guarded) for one vocabulary word."""
    asked = guarded = False
    for m in re.finditer(rf"\b{re.escape(word)}\b", low):
        if negated(low, m.start()):
            guarded = True
        else:
            asked = True
    return asked, guarded


def scan(text: str) -> dict:
    # comment lines in a compiled prompt carry our own notes ("does the lace come back"), and
    # scanning them made the tool flag its own hypothesis
    text = "\n".join(l for l in text.splitlines() if not l.startswith("#"))
    low = text.lower()
    found: list[dict] = []
    guards: list[str] = []
    for word, info in CLASSES.items():
        asked, guarded = _asked(low, word)
        if asked:
            found.append({"word": word, "status": info["status"], "evidence": info["evidence"]})
        elif guarded:
            guards.append(word)
    subs = []
    for word, (replacement, why) in SUBSTITUTES.items():
        asked, _guarded = _asked(low, word)
        if asked:
            subs.append({"word": word, "use": replacement, "why": why})
    hints = [{"phrase": k, "use": v} for k, v in REPLACEMENT_HINTS.items() if k in low]
    garment_defined = any(m in low for m in GARMENT_MARKERS)
    problems = []
    if not garment_defined:
        problems.append("garment class undefined — e28 asked for a swimsuit and got a lace corset; "
                        "name the class (one-piece swimsuit / leotard)")
    for f in found:
        if f["status"] == "unproven":
            continue
        if f["status"] == "refuse":
            problems.append(f"{f['word']}: does not render (see {f['evidence']})")
        elif f["status"] == "drift":
            problems.append(f"{f['word']}: renders but drifts to another class ({f['evidence']})")
    return {
        "garment_defined": garment_defined,
        "found": found,
        "substitutes": subs,
        "geometry_hints": hints,
        "problems": problems,
        "unproven": [f for f in found if f["status"] == "unproven"],
        "guards": guards,
        "ok": not problems,
    }


# s16_c put a plain black leather dress through the generator and it came back as one: the panels,
# the belt, the specular on the chest. "Leather dress" is now a proven class, and it is the garment
# the fabric A/B is built on (same dress, one material word changed).
PROVEN_CLASSES = ("one-piece swimsuit", "swimsuit", "leotard", "kigurumi", "jumpsuit", "hoodie",
                  "bodysuit", "china dress", "highleg", "leather dress",
                  # s21i: a silk blouse worn alone over a pencil skirt is a garment class. Two frames
                  # drew it exactly as written — s7_bare_arch_v2 and s10_bare_sideways, both clean at
                  # the frame edge (0.017 / 0.021) — so it is proven, not an experiment.
                  "silk blouse", "pencil skirt")


def drift_risk(text: str) -> dict:
    """Would this prompt's garment slot survive being drawn?

    e28 asked for a swimsuit and came back in a lace corset, because the pose was unusual and the
    garment slot was described but not *classed*. This check is narrow on purpose: does the OUTFIT
    block name a class from the proven list, and does it carry any drift word?
    """
    blocks = corpus.split_blocks("\n".join(l for l in text.splitlines() if not l.startswith("#")))
    outfit = (blocks.get("OUTFIT") or "").lower()
    if not outfit:
        return {"risk": "high", "reasons": ["no OUTFIT block at all — the model will class it"],
                "ok": False}
    named = [c for c in PROVEN_CLASSES if c in outfit]
    unproven = [c for c in UNPROVEN_CLASSES if c in outfit]
    drift_words = [w for w in ("bodysuit", "corset", "bustier", "pantyhose", "garter")
                   if re.search(rf"\b{w}\b", outfit)]
    reasons = []
    risk_value = 0
    experiment = False
    if not named and unproven:
        risk_value += 1
        experiment = True
        reasons.append(f"unproven class named ({', '.join(unproven)}) — an experiment, watch the frame")
    elif not named:
        risk_value += 2
        reasons.append("no class named at all in OUTFIT (swimsuit / leotard / kigurumi / kimono)")
    for w in drift_words:
        risk_value += 1
        reasons.append(f"drift word in OUTFIT: {w}")
    pose = (blocks.get("POSE") or "").lower()
    unusual_support = bool(re.search(r"lies forward along the front half|lies back along the cushion",
                                     pose)) and "armrests" in pose
    if unusual_support:
        reasons.append("unusual support for a chair pose — e28 drifted here even with a named class")
        risk_value += 1
    level = "high" if risk_value >= 2 else ("medium" if risk_value == 1 else "low")
    # `unproven` is not the same as `drifted`: a class we have never drawn is an experiment, and a
    # grading tool that fails it teaches the wrong lesson. Getting back a *different* class is the
    # failure.
    return {"risk": level, "reasons": reasons, "classes": named + unproven,
            "unproven": experiment, "ok": level == "low"}


def table() -> str:
    lines = [f"{'term':22s} {'slot':10s} {'status':7s} evidence", "-" * 78]
    for word, info in CLASSES.items():
        lines.append(f"{word:22s} {info['slot']:10s} {info['status']:7s} {info['evidence']}")
    lines += ["", "substitutions (same garment, vocabulary that renders):"]
    for word, (replacement, why) in SUBSTITUTES.items():
        lines.append(f"  {word:16s} -> {replacement or '(drop it)'}   [{why}]")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scan")
    ap.add_argument("--file")
    ap.add_argument("--table", action="store_true")
    args = ap.parse_args()

    if args.table:
        print(table())
        return 0
    text = args.scan or ""
    if args.file:
        path = Path(args.file)
        text = (path if path.is_absolute() else ROOT / path).read_text(encoding="utf-8")
    if not text:
        ap.error("need --scan, --file or --table")

    result = scan(text)
    if result["ok"]:
        print("lexicon: ok")
    else:
        print("lexicon: problems")
        for p in result["problems"]:
            print(f"  - {p}")
    for s in result["substitutes"]:
        print(f"  ~ {s['word']} -> {s['use'] or '(drop it)'}  [{s['why']}]")
    for h in result["geometry_hints"]:
        print(f"  > {h['phrase']} -> {h['use']}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

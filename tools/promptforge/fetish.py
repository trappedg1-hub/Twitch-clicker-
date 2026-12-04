#!/usr/bin/env python3
"""fetish — the ranked catalogue, because the genre's popularity is measurable.

Every round before this one guessed which part of a frame the audience is actually looking at. It is
not a guess: the board counts it. The numbers below are post counts from the danbooru tag dump
(2024 dump and the live wiki pages), and they sort the genre's attention by a factor of a hundred:

    breasts / cleavage   5.2M      barefoot   519k      soles      155k
    navel                1.32M     armpits    300k      bare legs  185k
    thighhighs           1.30M     feet       282k      thigh gap   56k
    collarbone           908k      toes       248k      legs up     49k
    ass                  820k      skin tight  51k      foot focus  39k

Two things follow, and they are the reason this file exists:

1. **The mid-frequency fetishes are where the value is.** Cleavage is table stakes and the image
   filter hates it; `navel`, `collarbone`, `armpits`, `thighhighs` and `soles` are each worth 250k to
   1.3M posts, they are legal at every stage we have tested, and none of them were in the toolkit.
2. **Popularity is not the same as drawability.** `breasts` is the most-tagged thing in the corpus
   and the least usable here; `soles` is 155k and it was the round that finally drew a foot (s15).

Each entry carries the drawing directive, not the word: the count tells you what people look at, the
directive tells the renderer what to draw. A fetish named without a directive is a tag, and a tag is
what a model ignores.

    python3 tools/promptforge/fetish.py --rank
    python3 tools/promptforge/fetish.py --block navel,thighhighs
    python3 tools/promptforge/fetish.py --auto --pose kneel_tall --limit 2
    python3 tools/promptforge/fetish.py --check deliverables/day8/prompts/t8_s17_a.txt
"""

from __future__ import annotations

import argparse
import json
import re
import sys

# pop: post count from the tag dump; slot: which part of the body the pose has to offer; risk: what
# the ledger has shown about the encoding (none / low / med / wall)
FETISHES: dict[str, dict] = {
    "navel": {
        "pop": 1_320_000, "slot": "waist", "risk": "none",
        "text": ("her navel a small vertical shadow in the flat of her waist, the skin drawn tight "
                 "around it, the light breaking across the ridge above it"),
        "why": "the single most-tagged non-explicit feature after clothing: it reads as midriff and "
               "costs no risk"},
    "thighhighs": {
        "pop": 1_300_000, "slot": "leg", "risk": "none",
        "text": ("the band of the stocking cutting a shallow groove into the top of her thigh, the "
                 "sheer black above and below it holding two different tones of the same skin"),
        "why": "the compression line is the genre's most reliable reveal: it shows flesh by showing "
               "what holds it"},
    "collarbone": {
        "pop": 908_000, "slot": "shoulder", "risk": "none",
        "text": ("her collarbones standing out as two straight ridges with a hollow between them, the "
                 "light running along the near one and the far one in shadow"),
        "why": "the classic ecchi lighting surface: cheap, legal, and it makes the neck read as long"},
    "armpits": {
        "pop": 300_000, "slot": "shoulder", "risk": "low",
        "text": ("one arm lifted so the hollow of her armpit reads as one soft crease with a small "
                 "shadow, the skin there two tones paler than the arm beside it"),
        "why": "needs a lifted arm, which the poses can give; never drawn as anatomy, always as a "
               "crease"},
    "feet": {
        "pop": 282_000, "slot": "foot", "risk": "none",
        "text": ("both bare feet in the frame, five toes each and two of them apart, the key along "
                 "the top of each foot and the arch in shadow"),
        "why": "s15: the frame that finally drew a foot raised foot-detail 2.8 -> 14.4"},
    "toes": {
        "pop": 248_000, "slot": "foot", "risk": "none",
        "text": ("the toes separated so the gap between each pair reads, the nails catching the key "
                 "as five small planes"),
        "why": "toes with nails is the difference between a foot and a wedge; feet.py enforces it"},
    "bare_legs": {
        "pop": 185_000, "slot": "leg", "risk": "none",
        "text": ("both legs bare from the hip to the foot, the outside contour of the near thigh one "
                 "long unbroken line down to the knee and the rim light tracing all of it"),
        "why": "the largest smooth lit plane in the figure and the cheapest way to fill the frame"},
    "soles": {
        "pop": 155_000, "slot": "foot", "risk": "none",
        "text": ("the near sole turned to the lens in five layers — toes largest, then the ball, the "
                 "arch lifted in shadow, the ankle smallest"),
        "why": "s15 measured it: the sole-to-lens view scores higher than any other, because the "
               "model cannot bluff four layers"},
    "thigh_gap": {
        "pop": 56_000, "slot": "leg", "risk": "none",
        "text": ("a narrow gap of lit green between her thighs at the top, two fingers wide, with "
                 "the inner thigh of each leg in shadow beside it"),
        "why": "a consequence of stance, never a default; drawn as a lit strip of green between them"},
    "legs_up": {
        "pop": 49_000, "slot": "leg", "risk": "low",
        "text": ("both legs up, the knees over her chest and the soles turned to the lens, five toes "
                 "on each, the thighs foreshortened with the key down the front of each"),
        "why": "the pose the round adds: the tease angle, with the foot as the nearest object"},
    "skin_tight": {
        "pop": 51_000, "slot": "waist", "risk": "low",
        "text": ("the cloth so tight it prints her body through itself — the navel one dent in the "
                 "fabric, the ribs as soft ridges each with a small shadow under it"),
        "why": "the whole idea of a bodysuit: the garment as a second skin, no exposure needed"},
    "nape": {
        "pop": 120_000, "slot": "head", "risk": "none",
        "text": ("the back of her neck bare under the hair gathered up, two fine tendons and the "
                 "little hollow at the base of the skull, both in a cool fall of shadow"),
        "why": "the one fetish that also solves hair: the gathered hair keeps the neck in the frame"},
}


def rank(limit: int | None = None) -> list[tuple[str, dict]]:
    return sorted(FETISHES.items(), key=lambda kv: kv[1]["pop"], reverse=True)[:limit]


def block(names: list[str]) -> str:
    parts = []
    for name in names:
        if name not in FETISHES:
            raise KeyError(f"unknown fetish {name!r}; try {sorted(FETISHES)}")
        parts.append(FETISHES[name]["text"])
    return ("FETISH: " + "; ".join(parts) + ".") if parts else ""


def auto(pose: str, limit: int = 2, budget: int = 240) -> dict:
    """The most popular fetishes the pose can actually offer, inside the character budget."""
    import tropes  # the pose offers live there, and one source of truth is enough
    offers = tropes.POSE_OFFERS.get(pose, {"any"})
    picked, dropped, total = [], [], 0
    for name, entry in rank():
        if entry["slot"] not in offers and "any" not in offers:
            dropped.append((name, f"pose has no {entry['slot']}"))
            continue
        cost = len(entry["text"]) + 2
        if total + cost > budget:
            dropped.append((name, "budget"))
            continue
        picked.append(name)
        total += cost
        if len(picked) == limit:
            break
    return {"picked": picked, "dropped": dropped, "chars": total,
            "risk": max((FETISHES[n]["risk"] for n in picked), key=lambda r: ("none", "low", "med",
                                                                            "wall").index(r),
                        default="none")}


LANDMARKS = {
    "part": r"\bnavel\b|\bcollarbone|\barmpit|\bthigh\b|\bsole|\btoes?\b|\bneck\b|\bwaist\b|\brib",
    "light": r"\blight\b|\bshadow\b|\bkey\b|\bhighlight\b|\bton(?:e|es)\b|\bpaler\b",
    "specific": r"\btwo\b|\bthree\b|\bfive\b|\bnarrow\b|\blong\b|\bsmall\b|\bshallow\b|\bvertical\b",
}


def check(text: str) -> dict:
    found = {name: bool(re.search(pattern, text, re.I)) for name, pattern in LANDMARKS.items()}
    return {"ok": all(found.values()), "found": found,
            "missing": [n for n, hit in found.items() if not hit]}


def main() -> int:
    ap = argparse.ArgumentParser(description="fetish — the ranked catalogue with drawing directives")
    ap.add_argument("--rank", action="store_true")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--block", metavar="NAMES")
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--pose", default="kneel_tall")
    ap.add_argument("--check", metavar="PROMPT")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.rank or not (args.block or args.auto or args.check):
        for name, entry in rank(args.limit):
            print(f"{name:12s} {entry['pop']:>9,}  {entry['slot']:9s} {entry['risk']:4s}  "
                  f"{entry['text'][:58]}…")
        return 0
    if args.auto:
        result = auto(args.pose, args.limit or 2)
        print(json.dumps(result, ensure_ascii=False) if args.json else
              f"{args.pose}: {result['picked']} (risk {result['risk']}, {result['chars']} chars)")
        return 0
    if args.check:
        result = check(open(args.check, encoding="utf-8").read())
        print(f"{args.check}: {'ok' if result['ok'] else 'missing ' + ', '.join(result['missing'])}")
        return 0 if result["ok"] else 1
    print(block([n.strip() for n in args.block.split(",") if n.strip()]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

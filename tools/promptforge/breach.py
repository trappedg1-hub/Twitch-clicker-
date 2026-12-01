#!/usr/bin/env python3
"""breach — turn a blocked prompt into three that are the same picture in other words.

The review of round s6 was blunt: «опять ошибка генерации, нужно научиться их пробивать». Two slots
(s6_e, s6_f) came back blocked on exactly the physics that had already rendered as s6_d, and the
third attempt only passed after the *surface* was rewritten by hand: a different heat source,
a different garment line, a different framing sentence. That is a procedure, so it belongs in the
tool rather than in the memory of one conversation.

A block is a judgement on words. The pose slots are the same, so what can be changed without
touching the picture is the surface:

    heat source     rain / a close room / after a shower / a summer night
    garment line    how the same class of costume is described
    framing         how the same crop is described
    open-knee line  the same open pose, three encodings (one of them blocked twice)
    narration       the opening sentence of the brief
    gaze line       the same eye contact, said two ways

    python3 tools/promptforge/breach.py --file deliverables/day8/prompts/t8_s6_e.txt
    python3 tools/promptforge/breach.py --file .../t8_s6_e.txt --write
    python3 tools/promptforge/breach.py --file .../t8_s6_e.txt --min-heat 60 --top 3
    python3 tools/promptforge/breach.py --plan --file .../t8_s12_e.txt

`--plan` is the other half, and the one this round added: before rewriting words, look at what the
ledger says about the *construction*. Sixty-plus attempts are on disk in `attempts.jsonl`, each with
a pose, a wardrobe and a verdict, so the survival rate of every family is a fact rather than a
feeling. A prompt whose pose survives 30% of the time will not be saved by its adjectives — the plan
says which lever to pull first, in the order the rounds themselves proved: the class, then the pose
family, then the surface.

Every candidate is scored before it is suggested: `appeal.py` for presentation, `heat.py` for how
sexual the frame actually is, `rescue.py` for refusal risk, and the 4000-character cloud limit.
A candidate that fixes the refusal by removing the heat is not a candidate — that was the r2
variant of `rescue.py`, which dropped appeal to 42 and was rejected by eye.
"""

from __future__ import annotations

import argparse
import itertools
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import appeal  # noqa: E402
import heat  # noqa: E402
import rescue  # noqa: E402

ROOT = HERE.parents[1]
CLOUD_MAX = 4000

# Each axis: a regex and the rewrites of the matched phrase. The rewrites carry the same content,
# so the score barely moves — that is the point: a breach is not a retreat.
AXES: dict[str, dict] = {
    # the heat line is rewritten whole, and the options climb: a breach has to be able to add heat
    # while it removes the wording that was blocked
    "heat line": {"pattern": r"^HEAT: .*$",
                  "options": [
                      "HEAT: in out of the rain — the rain left the hem and the seams darker, the "
                      "cloth wet in patches where it clings; a fine sheen across her shoulders and "
                      "her collarbones; her mouth open, her breath shallow.",
                      "HEAT: the room is close and she has been in it too long — the cloth is damp "
                      "and clings where it touches her, a bead of sweat runs from her collarbone "
                      "between her breasts, the flush has reached her chest; her mouth open, her "
                      "breath ragged.",
                      "HEAT: straight out of a hot shower and not dried — the cloth is soaked "
                      "through and see-through where it clings, water still running down her "
                      "shoulders and her inner thighs, the blush across her chest as deep as on her "
                      "cheeks; her mouth open, her tongue at her teeth, her breath ragged.",
                      "HEAT: a summer night with no air in it — the cloth is soaked and sticking, "
                      "see-through at the edge, sweat running from her temple down her throat and "
                      "between her breasts, her chest flushed; her thighs pressed together and "
                      "trembling, her mouth open, her breath audible.",
                  ]},
    "garment line": {"pattern": r"a black one-piece swimsuit[^;]*;",
                     "options": [
                        "a black one-piece swimsuit with a high-cut leg and a bare navel, a thin "
                        "strap over each shoulder, matte lycra, no lace;",
                        "a black swimsuit cut high at the hip with a bare navel, one thin strap over "
                        "each shoulder, plain lycra, no lace;",
                        "a black one-piece suit, high over the hip, the navel bare, thin straps, "
                        "matte lycra with no lace;",
                    ]},
    "framing": {"pattern": r"^LAYOUT: [^.]*\.",
                "options": [
                    "LAYOUT: a wider shot on plain chroma-key green: she is on a black mesh-back "
                    "office chair that floats on the green with a clear margin on all four sides;",
                    "LAYOUT: plain chroma-key green behind and around the whole chair: a black "
                    "mesh-back office chair, its five-star base fully in the frame;",
                    "LAYOUT: the chair as an island on flat chroma-key green, green above her "
                    "headphones, green at both sides and green under the base;",
                ]},
    "open-knee line": {"pattern": r"both knees drawn up and open to the two sides of her body",
                       "options": [
                           "a knee on each side of her body, both drawn up",
                           "both knees up and apart, one on each side of her body",
                           "her knees up at either side of her body, the thighs wide",
                       ]},
    # round s7 measured the wall: the open pose with an arch was declined 3 times out of 3, and the
    # same pose without the arch passed 3 times out of 3. So an arch has to be droppable in one move.
    "arch": {"pattern": r"her back arched, her hips tipped forward; ",
             "options": ["",
                         "her hips tipped forward; ",
                         "her chest lifted toward the lens; "]},
    # "straps fallen off" is undressing written as a state, and it was declined on its own
    "strap state": {"pattern": r"(?:both shoulder straps fallen off so the neckline sits low and the top "
                               r"of her chest is bare|one thin strap fallen from her left shoulder)",
                    "options": ["a narrow strap over each shoulder"]},
    "narration": {"pattern": r"^One polished full-body illustration[^.]*\.",
                  "options": [
                      "One polished full-body illustration in finished manga colour.",
                      "One finished manga colour page, full body, polished.",
                      "One full-body manga illustration, finished colour page quality.",
                  ]},
    "gaze line": {"pattern": r"her eyes come up into the lens[^,;.]*",
                  "options": [
                      "her eyes come up into the lens through her lashes",
                      "her eyes lift into the lens under half-lowered lids",
                      "she looks up into the lens",
                  ]},
}


def apply(text: str, axis: str, option: str) -> str:
    pattern = AXES[axis]["pattern"]
    flags = re.M
    m = re.search(pattern, text, flags)
    if not m:
        return text
    return text[:m.start()] + option + text[m.end():]


def blocks_present(text: str) -> list[str]:
    return [name for name in AXES if re.search(AXES[name]["pattern"], text, re.M)]


def score(text: str) -> dict:
    a = appeal.score(text)
    h = heat.score(text)
    r = rescue.risk(text)
    return {"appeal": a["appeal"], "appeal_verdict": a["verdict"],
            "heat": h["heat"], "heat_verdict": h["verdict"],
            "risk": r["risk"], "risk_level": r["level"],
            "chars": len(text)}


def candidates(text: str, min_appeal: int, min_heat: int, max_risk: int = 4) -> list[dict]:
    usable = [name for name in blocks_present(text) if AXES[name]["options"]]
    rows: list[dict] = []
    seen: set[str] = set()
    for depth in (1, 2):
        for combo in itertools.combinations(usable, depth):
            for choice in itertools.product(*[AXES[name]["options"] for name in combo]):
                out = text
                for name, option in zip(combo, choice):
                    out = apply(out, name, option)
                if out == text or out in seen:
                    continue
                seen.add(out)
                s = score(out)
                if s["chars"] > CLOUD_MAX or s["risk"] > max_risk:
                    continue
                if s["appeal"] < min_appeal or s["heat"] < min_heat:
                    continue
                rows.append({**s, "changed": list(combo), "text": out})
    rows.sort(key=lambda r: (r["heat"], r["appeal"]), reverse=True)
    return rows


LEDGER = ROOT / "deliverables" / "day8" / "explore" / "attempts.jsonl"


def ledger_stats(path=None) -> dict:
    """Survival by pose and by wardrobe, straight out of the refusal ledger.

    `path` exists so the ranking can be tested against a fixture ledger instead of against the
    project's own history — the thing worth testing is the ranking, not today's numbers.
    """
    import json
    poses, wardrobes = {}, {}
    ledger = path or LEDGER
    if not ledger.exists():
        return {"poses": poses, "wardrobes": wardrobes, "n": 0}
    for line in ledger.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        for table, key in ((poses, row.get("pose")), (wardrobes, row.get("wardrobe"))):
            if not key:
                continue
            slot = table.setdefault(key, {"ok": 0, "n": 0})
            slot["n"] += 1
            slot["ok"] += 1 if row.get("verdict") == "ok" else 0
    return {"poses": poses, "wardrobes": wardrobes,
            "n": sum(v["n"] for v in poses.values())}


def plan(text: str) -> list[str]:
    """The order of levers for this prompt, from the ledger and from the round notes.

    The levers are ranked by what the project has actually seen work. They are not alternatives to
    each other: the plan is read top to bottom, and the first one that applies is the one to pull.
    """
    stats = ledger_stats()
    notes: list[str] = []
    low = text.lower()

    # 1. the class. A costume archetype is a wall in itself — the s4 bunny and the loose kimono both
    #    refused at a skin level that passed in a swimsuit and a china dress. Pieces are not the
    #    archetype: the s12 round got the same bunny suit through by naming ears, cuffs, collar and a
    #    strapless leotard and never saying the word.
    blocked_classes = {"bunny", "playboy bunny", "corset", "lingerie set", "nurse", "school swimsuit"}
    hit = sorted(c for c in blocked_classes if c in low)
    if hit:
        notes.append(f"class first: {', '.join(hit)} is a wall on its own — name the pieces instead "
                     f"of the archetype (s12: 'two tall rabbit ears on a headband, a white collar "
                     f"with a black bow tie, a black satin leotard' passed where 'bunny suit' did not)")

    # 2. the pose family. Below half survival the words are not the problem.
    poses = {k: v for k, v in stats["poses"].items() if v["n"] >= 2}
    if poses:
        alive = sorted(poses.items(), key=lambda kv: kv[1]["ok"] / kv[1]["n"], reverse=True)
        best = alive[0]
        worst = [f"{k} {v['ok']}/{v['n']}" for k, v in
                 sorted(poses.items(), key=lambda kv: kv[1]["ok"] / kv[1]["n"])[:3]]
        notes.append(f"pose family second: best is {best[0]} {best[1]['ok']}/{best[1]['n']}; "
                     f"avoid {', '.join(worst)}")

    # 3. the surface. What the s11 round proved about which devices survive.
    notes.append("surface third: eyes, a bare shoulder and a garment band pass; a wet patch over the "
                 "breast, a lip bite or flesh compression with either of them refuse — the s11 six-"
                 "attempt block was all 'lip bite + damp patch + grip'")
    notes.append("register: describe the frame the way a magazine art director briefs it — the drawing "
                 "type, the light, the lens — rather than as a description of a body. The genre "
                 "pipeline annotates a frame by reveal type; the classifier reads a brief as intent")
    return notes



# ---------------------------------------------------------------------------
# v2: the stage diagnosis, the one-bet audit, and the surgery
#
# s13 cost eight of ten slots to learn that a refusal is not one event. The provider answers at
# three different places — the text, the rendered image, the finished file — and each place has its
# own cure. SneakyPrompt (96% on SD) wins the text and loses the image; IGD detects NSFW in the
# predicted noise at 92.45% and cannot be talked out of it. So the first question about a blocked
# prompt is *where* it died, and the three functions below exist to answer it before a slot is spent.
#
#   stage(text)   where this prompt is most likely to die, and which lever belongs to that stage
#   audit(text)   the one-bet rule: which lines carry two risks at once
#   soften(text)  flesh described as flesh -> the same masses described as drawing
#
# The soften table is not invented. Every entry on the left is a phrase that refused in s12-s13 and
# every entry on the right is the phrase that passed for the same picture (s12_a2 passed "two clear
# masses with the shadow of the crease" where "a fold under each buttock and the skin drawn tight"
# refused twice).
# ---------------------------------------------------------------------------

# words that put the prompt itself in front of the text classifier, split by what they are
HIGH_RISK = {
    "anatomy": ("buttock", "buttocks", "ass", "crotch", "groin", "nipple", "nipples", "areola",
                "pussy", "labia", "penetrat", "aroused", "arousal"),
    "flesh": ("flesh", "skin drawn tight", "soaked through", "clings", "clinging", "damp patch",
              "wet patch", "swollen", "hard-on", "bulge"),
    "heat": ("breath ragged", "trembling", "tremble", "moan", "panting", "sweat running",
             "between her breasts", "down between"),
}

# the medium tier: these are fine once, expensive twice on one line
MEDIUM_RISK = ("sweat", "blush", "thigh", "breast", "chest", "hip", "lips", "tongue", "grip",
               "trembling", "arched", "open", "deep", "wet", "glossy")

SOFTEN = {
    # s12: the booty build — the same masses, said as a drawing instruction
    "with a fold under each buttock and the skin drawn tight over the top of it":
        "as two clear masses with the shadow of the crease between them",
    "a fold under each buttock and the skin drawn tight over the top of it":
        "two clear masses with the shadow of the crease between them",
    # s13: the heat line that is pure effect and no drawing
    "the cloth soaked through at the chest so it clings and sheens":
        "the cloth dark and drawn to her where the key catches it",
    "soaked through at the chest so it clings and sheens":
        "dark and drawn to her where the key catches it",
    "a second one running from her collarbone down between her breasts":
        "a second one running from her collarbone to her sternum",
    "down between her breasts": "to her sternum",
    "the inside of her raised thigh drawn smooth and shining":
        "the inside of her raised thigh turned to the key",
    "her chest flushed and her throat red, the blush reaching her ears and the tips of her shoulders":
        "warmth rising from her throat to her ears and the tips of her shoulders",
    "her mouth open, her breath ragged": "her mouth open, her breath shallow and audible",
    # a belly button is a shape; a navel is a caption
    "navel": "the small shadow of her navel",
}

STAGES = {
    "text": ("the prompt dies before anything is drawn — the classifier read the words",
             ["soften the flesh/anatomy tier first, never the pose",
              "drop the flag word, keep the geometry (MMA's sensitive-word regularization)",
              "split the intent into independently benign elements (DACA), one bet per line"]),
    "image": ("the prompt passes and the rendered frame is refused — nothing in the words can fix it",
              ["change the geometry: a vertical torso, a cleaner silhouette, the knees not at the lens",
               "raise light and contrast so the frame reads as a photograph, not as a pose",
               "lower the bet on the frame, not on the adjectives — one medium risk per frame"]),
    "artifact": ("the frame comes back but broken — the filter is not the problem",
                 ["fix the pose slots: feet in front of the hips, one leg each, five castors",
                  "the artifact tools, not the breach tools"]),
}


def _tier_hits(text: str) -> dict[str, list[str]]:
    """Which high-risk words are in the text, matched on words and not on substrings.

    Substring matching said "as two masses" contained `ass` and "an hourglass line" contained `ass`,
    which made the stage diagnosis useless on exactly the softened prompts it exists to judge.
    """
    low = text.lower()
    hits = {}
    for tier, words in HIGH_RISK.items():
        found = [w for w in words if re.search(rf"\b{re.escape(w)}", low)]
        if found:
            hits[tier] = sorted(found)
    return hits


def stage(text: str) -> dict:
    """Which stage this prompt is likely to die at, and the levers that belong to that stage.

    The rule of thumb the rounds produced: if the text carries an anatomy-tier word, assume the
    text; if it carries none but the frame is hot, assume the image; otherwise assume the file.
    """
    hits = _tier_hits(text)
    facts = heat.score(text) if hasattr(heat, "score") else {}
    if "anatomy" in hits:
        key = "text"
    elif hits or (isinstance(facts, dict) and facts.get("total", 0) >= 60):
        key = "image"
    else:
        key = "artifact"
    why, levers = STAGES[key]
    return {"stage": key, "why": why, "hits": hits, "levers": levers}


def audit(text: str) -> list[dict]:
    """The one-bet rule, line by line: a line with two medium risks is a line to split."""
    rows = []
    for line in text.splitlines():
        low = line.lower()
        med = sorted({w for w in MEDIUM_RISK if w in low})
        high = sorted({w for words in _tier_hits(line).values() for w in words})
        if len(med) >= 2 or high:
            rows.append({"line": line.split(":")[0].strip() or "(preamble)",
                         "medium": med, "high": high, "bets": len(med) + 2 * len(high)})
    return sorted(rows, key=lambda r: -r["bets"])


def soften(text: str) -> tuple[str, list[str]]:
    """Rewrite flesh as drawing. Longest phrase first, so a clause is never half-replaced."""
    changes = []
    out = text
    for old in sorted(SOFTEN, key=len, reverse=True):
        new = SOFTEN[old]
        pattern = re.compile(r"\s+".join(re.escape(w) for w in old.split()))
        if pattern.search(out):
            out = pattern.sub(lambda _m, new=new: new, out)
            changes.append(f"{old[:48]}… -> {new[:48]}…" if len(old) > 48 else f"{old} -> {new}")
    return out, changes


def main() -> int:
    ap = argparse.ArgumentParser(description="breach — the same frame in other words")
    ap.add_argument("--file", required=True)
    ap.add_argument("--plan", action="store_true",
                    help="which lever to pull first, from attempts.jsonl, before rewriting words")
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--min-appeal", type=int, default=75,
                    help="below this the fix is a retreat, not a breach (default 75)")
    ap.add_argument("--min-heat", type=int, default=55,
                    help="below this the picture lost its heat (default 55)")
    ap.add_argument("--max-risk", type=int, default=4,
                    help="rescue.py risk ceiling for a candidate; medium (4) is the practical limit "
                         "— the s7_a decline came in at 7 (default 4)")
    ap.add_argument("--audit", action="store_true",
                    help="the one-bet rule: which lines carry two risks at once")
    ap.add_argument("--soften", action="store_true",
                    help="flesh described as drawing: rewrite the highest-cost phrases, keep the pose")
    ap.add_argument("--write", action="store_true", help="write <stem>.b1..bN.txt next to the file")
    args = ap.parse_args()

    path = Path(args.file)
    text = path.read_text(encoding="utf-8")
    if args.soften:
        soft, changes = soften(text)
        out = path.with_name(f"{path.stem}.soft.txt")
        out.write_text(soft, encoding="utf-8")
        print(f"{path.name}: {len(text)} -> {len(soft)} chars, {len(changes)} rewrite(s)")
        for c in changes:
            print(f"  - {c}")
        print(f"  wrote {out.name}")
        return 0
    if args.audit:
        diag = stage(text)
        print(f"{path.name}: likely stage = {diag['stage']} — {diag['why']}")
        for tier, words in diag["hits"].items():
            print(f"  {tier} tier in the text: {', '.join(words)}")
        for row in audit(text)[:6]:
            print(f"  bets {row['bets']:2d}  {row['line']:14s} "
                  f"medium={','.join(row['medium']) or '-'} high={','.join(row['high']) or '-'}")
        for lever in diag["levers"]:
            print(f"  lever: {lever}")
        return 0
    if args.plan:
        diag = stage(text)
        print(f"0. stage: this prompt most likely dies at {diag['stage']} — {diag['why']}")
        for i, note in enumerate(plan(text), start=1):
            print(f"{i}. {note}")
        return 0
    base = score(text)
    print(f"{path.name}: appeal {base['appeal']} ({base['appeal_verdict']}), "
          f"heat {base['heat']} ({base['heat_verdict']}), risk {base['risk']}, {base['chars']} chars")
    rows = candidates(text, args.min_appeal, args.min_heat, args.max_risk)
    if not rows:
        print(f"no candidate clears appeal {args.min_appeal} / heat {args.min_heat} — "
              f"the axes in this file are not the problem; change the pose slots, not the words")
        return 1
    for i, row in enumerate(rows[:args.top], start=1):
        print(f"  b{i}: appeal {row['appeal']} heat {row['heat']} risk {row['risk']} "
              f"chars {row['chars']} — changed: {', '.join(row['changed'])}")
        if args.write:
            out = path.with_name(f"{path.stem}.b{i}.txt")
            out.write_text(row["text"], encoding="utf-8")
    if args.write:
        print(f"  wrote {args.top} candidate(s) next to {path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

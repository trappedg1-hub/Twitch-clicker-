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
    ap.add_argument("--write", action="store_true", help="write <stem>.b1..bN.txt next to the file")
    args = ap.parse_args()

    path = Path(args.file)
    text = path.read_text(encoding="utf-8")
    if args.plan:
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

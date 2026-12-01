#!/usr/bin/env python3
"""pose_theory — why our poses read flat, measured on the text of the pose.

The generator draws what the POSE block asks for. If the block only lists joints — sits here,
knees there, hands there — the result is a seated mannequin: correct and dead. What makes a pose
read is not more joints, it is tension: one sweeping line of action, hips and shoulders tilting
opposite ways, weight on one hip, a twist between ribcage and pelvis, one limb foreshortened, and
hands that are not mirror images.

This scores a pose text on those axes. It is a text heuristic, not a drawing: it cannot see a
tangled leg, and it will happily accept nonsense that uses the right words. What it can do is stop
the most common failure in this project — a POSE block that names every joint and asks for no
tension at all.

    python3 tools/promptforge/pose_theory.py --file deliverables/day8/prompts/t8_s4_china.txt
    python3 tools/promptforge/pose_theory.py --presets
    python3 tools/promptforge/pose_theory.py --text "POSE: she sits upright, her head level ..."

Sources are in docs/pose-theory.md: line of action and contrapposto (classical drawing), the
four-way critique of a pose (meaning, silhouette, line of action, contrapposto), seated posing in
photography (weight on one hip, angle 10–30° away from the lens, ankles crossed rather than knees,
chin over the shoulder with the near shoulder dropped), and foreshortening as overlapping cylinders.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

ROOT = HERE.parents[1]

# axis -> (weight in the total, [(pattern, points)], [(anti-pattern, points)])
# The anti-patterns are what a dead pose sounds like: everything stacked, everything symmetrical,
# everything level. They subtract, because a prompt that says "upright" and "level" cancels the
# curve it also asked for.
AXES: dict[str, dict] = {
    "line of action": {
        "weight": 1.6,
        "good": [(r"lean(s|ing)? (back|forward|in)", 3), (r"arch(ed)?", 3),
                 (r"turned (slightly )?(away|toward)", 2), (r"curved|curling", 3),
                 (r"over one shoulder", 2), (r"twist", 3)],
        "bad": [(r"upright over her hips", -4), (r"spine (straight|vertical)", -4),
                (r"her head level", -1)],
    },
    "counter-tilt": {
        "weight": 1.5,
        "good": [(r"shoulders? and (her )?hips|hips? and (her )?shoulders", 3),
                 (r"tilted (the )?(other|opposite) way", 3),
                 (r"shoulders rolled back", 2), (r"the hip on (that|the weight-bearing) side", 3),
                 (r"ribcage turned", 3), (r"one shoulder (dropped|lower)", 2),
                 (r"tilted against each other", 3), (r"shoulders? turned away", 2),
                 (r"shoulders? turned toward", 2)],
        "bad": [(r"squared to the lens|straight to the lens", -2)],
    },
    "weight": {
        "weight": 1.3,
        "good": [(r"her weight on (one|the) hip", 3), (r"sits? (on|against) (one|the)", 2),
                 (r"her hips at (the|an) (level|edge)", 1), (r"pressed? into the (seat|cushion)", 2),
                 (r"holds? her weight", 2)],
        "bad": [(r"floating", -3)],
    },
    "foreshortening": {
        "weight": 1.1,
        "good": [(r"toward the lens", 2), (r"overlaps? (the|her)", 3),
                 (r"in front of her (chest|knee|hip)", 2), (r"the near (leg|thigh|knee)", 3),
                 (r"shortened|foreshortened", 3)],
        "bad": [],
    },
    "asymmetry": {
        "weight": 1.2,
        "good": [(r"one (knee|leg|arm|hand|foot)[^.]{0,60}(the other|and the other|while the other)", 3),
                 (r"one hand[^.]{0,80}the other hand", 3),
                 (r"one foot[^.]{0,40}the other foot", 2)],
        "bad": [(r"both (knees|legs|arms|hands) (the same|together|parallel|level)", -2),
                (r"mirror", -2)],
    },
    "hands": {
        "weight": 0.8,
        "good": [(r"fingers (together|curled|spread)", 2), (r"nails cut at the fingertip", 1),
                 (r"one hand[^.]{0,80}the other", 2), (r"holds? (the|her)", 1)],
        "bad": [],
    },
    "head and gaze": {
        "weight": 1.0,
        "good": [(r"over (one|her) shoulder", 3), (r"chin (down|tucked|over)", 2),
                 (r"head tipped (back|up)", 2), (r"into the lens", 2),
                 (r"half-lowered lids", 1)],
        "bad": [(r"looking away|eyes closed", -2)],
    },
}

# the fix for each axis, phrased so it can be pasted into a POSE block
FIXES = {
    "line of action": "give the body one curve: 'her torso leaning back into the corner of the seat' "
                      "or 'leaning forward over her knees' — never 'upright over her hips'",
    "counter-tilt": "tilt the two halves against each other: 'her shoulders and her hips tilted "
                    "opposite ways, the ribcage turned toward the lens while her pelvis faces the seat'",
    "weight": "say where the weight is: 'her weight on one hip, that hip pushed up, the other thigh "
              "relaxed across the seat'",
    "foreshortening": "name the near limb and the overlap: 'the near thigh overlapping the far one, "
                      "her knee toward the lens' — overlap, not a limb pointing at the lens",
    "asymmetry": "make the two sides do different things: 'one knee folded under her and the other up "
                 "in front of her chest', 'one hand on the cushion behind her hip, the other along her "
                 "knee'",
    "hands": "differentiate the hands: one curled, one flat, the nails cut at the fingertip",
    "head and gaze": "turn the head against the body: 'her chin over one shoulder, her eyes coming "
                     "up into the lens under half-lowered lids'",
}


def pose_block(text: str) -> str:
    """The POSE block, or the whole text when there is no block (a bare pose line)."""
    m = re.search(r"(?ms)^POSE:\s*(.*?)(?=\n\n[A-Z][A-Z ]+:|\Z)", text)
    return (m.group(1) if m else text).strip()


def score(text: str) -> dict:
    low = pose_block(text).lower()
    rows = {}
    total = 0.0
    weight_sum = 0.0
    for axis, spec in AXES.items():
        pts = 0
        hits, misses = [], []
        for pattern, value in spec["good"]:
            if re.search(pattern, low):
                pts += value
                hits.append(pattern.split("|")[0])
        for pattern, value in spec["bad"]:
            if re.search(pattern, low):
                pts += value
                misses.append(pattern.split("|")[0])
        axis_score = max(0, min(10, pts * 2))  # 5 points of cue = a full axis
        rows[axis] = {"score": axis_score, "hits": hits, "anti": misses}
        total += axis_score * spec["weight"]
        weight_sum += spec["weight"] * 10
    tension = round(100 * total / weight_sum)
    weakest = sorted(rows.items(), key=lambda kv: kv[1]["score"])[:3]
    return {
        "tension": tension,
        "verdict": ("flat" if tension < 35 else "readable" if tension < 55 else
                    "charged" if tension < 75 else "hot"),
        "axes": rows,
        "fixes": [FIXES[a] for a, v in weakest if v["score"] <= 6],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file")
    ap.add_argument("--text")
    ap.add_argument("--presets", action="store_true", help="score every posekit preset")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.presets:
        import posekit
        rows = []
        for name, slots in posekit.PRESETS.items():
            built = posekit.build(**slots)
            res = score(built["text"])
            rows.append((name, built["text"], res, built["risk"]))
        rows.sort(key=lambda r: -r[2]["tension"])
        print(f"{'preset':18}{'tension':>8}  {'verdict':10}{'risk':>5}  weakest axes")
        for name, _text, res, risk in rows:
            weak = ", ".join(a for a, v in sorted(res["axes"].items(),
                                                  key=lambda kv: kv[1]["score"])[:2]
                             if v["score"] <= 6)
            print(f"{name:18}{res['tension']:>8}  {res['verdict']:10}{risk:>5}  {weak}")
        return 0

    text = args.text or ""
    if args.file:
        path = Path(args.file)
        text = (path if path.is_absolute() else ROOT / path).read_text(encoding="utf-8")
    if not text:
        ap.error("need --file, --text or --presets")
    res = score(text)
    if args.json:
        print(res)
        return 0
    print(f"pose tension {res['tension']}/100 — {res['verdict']}")
    for axis, v in sorted(res["axes"].items(), key=lambda kv: kv[1]["score"]):
        mark = "ok " if v["score"] > 6 else "low"
        print(f"  [{mark}] {axis:16} {v['score']}/10"
              + (f"   (cancels: {', '.join(v['anti'])})" if v["anti"] else ""))
    if res["fixes"]:
        print("fix, in this order:")
        for f in res["fixes"]:
            print(f"  > {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

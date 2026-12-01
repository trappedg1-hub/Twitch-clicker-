#!/usr/bin/env python3
"""appeal — is the frame actually fan service, or is it just a clean drawing of a girl in a chair?

The s5 round made this necessary: the frames came back anatomically clean and completely unsexy.
"Fanservice" is not one thing, so it is not one word. The dump in docs/costumes-and-focus.md puts
the weight in a clear order — the gaze into the lens first (4.16M tags), then the bare skin
anchors (navel 1.42M, collarbone 969k, thighs 696k), then sweat and heat (654k), then the feet
(191k toes, 129k soles). The pose adds the rest: a line of action, weight on one hip, an angle that
lifts the chest toward the lens.

This scores the prompt on those, before the call, and says what to add. It is deliberately built
from things we have measured — the tag dump, the accepted frames, the pose theory — not from taste.

    python3 tools/promptforge/appeal.py --file deliverables/day8/prompts/t8_s5_e.txt
    python3 tools/promptforge/appeal.py --all
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import intensity  # noqa: E402
import pose_theory  # noqa: E402

# only the blocks that decide how the body is presented. STYLE and ANATOMY say "glazed highlights
# on thighs" and "sheen on the insteps" in every single prompt, and scoring them lifted the whole
# corpus into "hot" — the same trap as the intensity dial.
BLOCKS = ("OUTFIT", "POSE", "HEAT", "FACE")

ROOT = HERE.parents[1]

# (regex, points, what to call it in the report)
SIGNALS = {
    "gaze": [(r"into the lens", 10, "her eyes into the lens"),
             (r"half-lowered lids", 3, "half-lowered lids"),
             (r"over (one|her) shoulder", 2, "the look over the shoulder")],
    "face": [(r"mouth open|lips parted", 4, "mouth open"),
             (r"blush", 2, "the blush band"),
             (r"breath shallow|breathing", 1, "shallow breath")],
    "skin": [(r"navel", 6, "the navel"),
             (r"collarbones?", 4, "the collarbones"),
             (r"thighs?", 4, "the thighs"),
             (r"small of her back|hip bone", 3, "the small of her back"),
             (r"toes|soles", 3, "the feet"),
             (r"shoulders? bare|bare shoulder", 3, "a bare shoulder")],
    "heat": [(r"sweat|damp at", 5, "sweat"),
             (r"\bwet\b|clinging|droplets", 5, "wet cloth"),
             (r"sheen|glazed", 3, "the sheen")],
    "presentation": [(r"turned toward the lens|toward the lens", 6, "the body turned to the lens"),
                     (r"chest lifts? toward the lens|lifted toward the lens", 5, "the chest to the lens"),
                     # "thighs apart" is the same picture as "knees apart" and was scored as nothing
                     (r"knees? (?:drawn up and )?apart|legs apart|thighs apart", 3, "open knees")],
    "pose": [(r"weight on her (right|left) hip|hip pushed up", 5, "weight on one hip"),
             (r"arch|leaning back", 4, "the curve of the back"),
             (r"ribcage turned|turned toward the lens", 4, "the twist toward the lens"),
             (r"chest lifts toward the lens|lifted toward the lens", 4, "the chest toward the lens"),
             (r"slit|scooped low|high over the hips|high leg opening", 4, "the cut line"),
             (r"strap|garter", 2, "the strap on the thigh")],
}

CAP = 100
# the sum of every signal, plus the rung and the tension contribution: used to normalise, so that
# "100" means the frame asks for all of it, not "the boilerplate mentions thighs"
MAX_TOTAL = sum(v for pats in SIGNALS.values() for _p, v, _n in pats) + 5 * 4 + 8
# what the frame loses when the body is turned away from the lens or stands straight up: the
# s5_e frame was clean, well drawn and completely unsexy for exactly this reason
PENALTIES = [(r"shoulders? turned away|her back to the lens", 12, "turned away from the lens"),
             (r"upright over her hips", 14, "the torso stacked straight over the hips")]
FIXES = {
    "gaze": "turn the eyes into the lens — it is the single strongest tag in the dump (4.16M) and it "
            "costs one clause: 'her eyes come up into the lens under half-lowered lids'",
    "face": "open the mouth and keep the blush: 'her mouth open, her breath shallow'",
    "skin": "name one skin anchor the light can land on: the navel, the collarbones, the small of her "
            "back, the toes",
    "heat": "add heat: 'sweat at her temple', 'wet and clinging', 'a sheen across her collarbones'",
    "presentation": "present the body to the lens — 'her ribcage turned toward the lens, her chest "
                    "lifting toward the lens' beats any amount of skin turned away",
    "pose": "give the pose a line toward the lens: 'weight on her right hip, that hip pushed up, her "
            "chest lifting toward the lens'",
}


def _blocks(text: str) -> str:
    import re
    parts = []
    for name in BLOCKS:
        m = re.search(rf"(?ms)^{name}:\s*(.*?)(?=\n\n[A-Z][A-Z ]+:|\Z)", text)
        if m:
            parts.append(m.group(1))
    return "\n".join(parts) or text


def score(text: str) -> dict:
    low = _blocks(text).lower()
    rows, total = {}, 0
    for axis, patterns in SIGNALS.items():
        pts, hits, missing = 0, [], []
        for pattern, value, name in patterns:
            if __import__("re").search(pattern, low):
                pts += value
                hits.append(name)
            else:
                missing.append(name)
        rows[axis] = {"points": pts, "hits": hits, "missing": missing}
        total += pts
    # the two measured axes join in: how far up the ladder the prompt sits, and how charged the pose
    # is. A perfect word list on a flat pose with a covered costume still reads as a portrait.
    level = intensity.score(text)
    tension = pose_theory.score(text)
    total += level["level"] * 4
    total += round(tension["tension"] / 12)
    applied = []
    for pattern, value, why in PENALTIES:
        import re
        if re.search(pattern, low):
            applied.append((why, value))
    total -= sum(value for _why, value in applied)
    value = max(0, min(CAP, round(100 * total / MAX_TOTAL)))
    verdict = ("portrait" if value < 35 else "fan service" if value < 55 else
               "charged" if value < 75 else "hot")
    weakest = sorted(((a, r) for a, r in rows.items() if r["missing"]),
                     key=lambda kv: kv[1]["points"])[:3]
    return {
        "appeal": value,
        "verdict": verdict,
        "axes": rows,
        "intensity": level["level"],
        "tension": tension["tension"],
        # only the penalties that actually matched: the report used to list both of them on every
        # prompt, which read as if 26 points had been taken off a frame that never said either thing
        "penalties": applied,
        "fixes": [FIXES[a] for a, _r in weakest],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    files = ([Path(p) for p in sorted((ROOT / "deliverables/day8/prompts").glob("*.txt"))]
             if args.all else [])
    if args.file:
        files = [Path(args.file) if Path(args.file).is_absolute() else ROOT / args.file]
    if not files:
        ap.error("need --file or --all")

    for path in files:
        res = score(path.read_text(encoding="utf-8"))
        if args.json:
            print({**res, "file": path.name})
            continue
        print(f"{path.stem:16} appeal {res['appeal']:3}/100  {res['verdict']:10} "
              f"(rung {res['intensity']}, tension {res['tension']})")
        if args.file:
            for axis, row in sorted(res["axes"].items(), key=lambda kv: kv[1]["points"]):
                print(f"   {axis:6} {row['points']:3}  hits: {', '.join(row['hits']) or '—'}")
            for f in res["fixes"]:
                print(f"   > {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

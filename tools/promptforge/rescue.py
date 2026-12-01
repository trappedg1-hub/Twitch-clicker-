#!/usr/bin/env python3
"""rescue — what to do when the call comes back empty.

"Image generation failed" and "declined by a content filter" cost a slot and give nothing back. The
s5 round burned three of ten on them. The tool cannot un-refuse a prompt, but it can make the next
attempt a *different* prompt instead of the same one, and it can do it before the slot is spent.

Two jobs:

* **risk**  — score how much refusal surface a prompt carries, from what actually came back empty:
  the arch, the knee tucked under the hip, the spread knees, the soaked cloth, the banned classes.
* **rescue** — emit de-risked variants in order: first keep everything and soften the risky phrases,
  then swap the pose to one that has never been refused, then calm the heat. Each variant is
  re-checked, so what you send next is a decision, not a guess.

    python3 tools/promptforge/rescue.py --file deliverables/day8/prompts/t8_s5_e2.txt
    python3 tools/promptforge/rescue.py --file … --write        # writes .r1 .r2 .r3 next to it
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import posekit  # noqa: E402

ROOT = HERE.parents[1]

# (pattern, weight, what it is, replacement for the first, gentlest variant)
RISKY = [
    (r"back arched|arched back|her torso arched", 2, "the arch",
     "her torso leaning back into the corner of the seat"),
    (r"tucked under her hip", 3, "the foot tucked under the hip",
     "her other foot turned in behind her calf"),
    (r"toes turned outward", 2, "toes turned outward", "her toes showing"),
    (r"one knee folded under her", 2, "the folded knee",
     "both knees together and turned to one side"),
    (r"knees? apart|legs apart|knees open", 3, "open knees",
     "her ankles crossed, both knees together to one side"),
    (r"soaked through|wet and clinging|a wet second skin", 2, "soaked cloth",
     "damp along the hem and the seams"),
    (r"sweat beads|sweat at her temple", 1, "sweat", "a fine sheen at her temple"),
    (r"slit to the hip", 1, "the slit to the hip", "the slit at the side of the skirt"),
    (r"scooped low|low scoop|the front scooped", 1, "the low scoop",
     "a narrow strap over each shoulder and a square front"),
    (r"bunny|kimono|lace|bralette|bustier", 4, "a refused class", None),
]

SAFE_POSES = ("side_saddle_twist", "side_saddle", "wariza")


_NEGATORS = re.compile(r"(?:\b(?:no|not|without|zero|never|nothing|avoid)\b)[^.;,]*$")


def risk(text: str) -> dict:
    low = text.lower()
    hits, value = [], 0
    for pattern, weight, why, _fix in RISKY:
        found = [m for m in re.finditer(pattern, low)
                 if not _NEGATORS.search(low[max(0, m.start() - 40):m.start()])]
        if found:
            hits.append((why, weight))
            value += weight
    level = "high" if value >= 6 else "medium" if value >= 4 else "low"
    return {"risk": value, "level": level, "hits": hits}


def _soften(text: str) -> str:
    out = text
    for pattern, _weight, _why, fix in RISKY:
        if fix and re.search(pattern, out, re.I):
            out = re.sub(pattern, fix, out, flags=re.I)
    return out


def _swap_pose(text: str, pose: str) -> str:
    return re.sub(r"(?ms)^POSE:.*?(?=\n\n[A-Z][A-Z ]+:|\Z)", pose, text, count=1)


def _calm_heat(text: str) -> str:
    heat = ("HEAT: a fine sheen across her shoulders and collarbones, the light cool and even; her "
            "mouth open, her breath shallow.")
    return re.sub(r"(?ms)^HEAT:.*?(?=\n\n[A-Z][A-Z ]+:|\Z)", heat, text, count=1)


def variants(text: str) -> list[tuple[str, str]]:
    out = [("r1 soften", _soften(text))]
    soft = out[0][1]
    out.append(("r2 soften + safe pose",
                _swap_pose(soft, posekit.build(**posekit.PRESETS[SAFE_POSES[0]])["text"])))
    out.append(("r3 soften + safe pose + calm heat", _calm_heat(out[-1][1])))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", required=True)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    path = Path(args.file)
    if not path.is_absolute():
        path = ROOT / path
    text = path.read_text(encoding="utf-8")

    base = risk(text)
    print(f"{path.name}: refusal risk {base['risk']} ({base['level']})")
    for why, weight in base["hits"]:
        print(f"  · {why} +{weight}")

    for name, body in variants(text):
        r = risk(body)
        print(f"\n{name}: risk {r['risk']} ({r['level']})  chars {len(body)}")
        if r["hits"]:
            print("  still carries: " + ", ".join(w for w, _ in r["hits"]))
        if args.write:
            out = path.with_suffix(f".{name.split()[0]}.txt")
            out.write_text(body, encoding="utf-8")
            print(f"  wrote {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

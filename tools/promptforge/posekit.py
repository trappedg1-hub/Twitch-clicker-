#!/usr/bin/env python3
"""posekit — build a pose out of parts that cannot go missing.

Every anatomical artefact we have paid for came from the same sentence-level hole: a limb that
was never given a place in the scene. Two feet floating above the back in e28, a foot with no
shin in e16, a third arm in the early L2 frames. The fix is mechanical — build the pose from
slots, require that each of them is filled, and refuse to compile a pose that leaves a hand or a
foot unplaced.

Three rules are baked in, each measured:

* **hips are placed against the chair, never against the frame** — "at the level of the two
  armrests" renders, "carried high" is refused (e26 vs e29), and the same trick is what keeps
  the five-star base in frame;
* **every hand and every foot gets a sentence position**, because the unpinned limb is the one
  the model invents a second copy of;
* **no adjective of degree** — the grammar has no slot for "wide", "high" or "as much as
  possible", because those are the words that get refused and, worse, that leave the drawing
  ambiguous.

    python3 tools/promptforge/posekit.py --preset wariza
    python3 tools/promptforge/posekit.py --preset on_stomach --hips front_edge --check
    python3 tools/promptforge/posekit.py --list
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anatomy  # noqa: E402
import artifacts  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BUDGET = 780  # the accepted corpus never exceeds this for a POSE block

SUPPORT = {
    "seated": "she sits on the front half of the cushion",
    "seated_back": "she leans back into the corner of the seat and the backrest",
    "on_stomach": "she lies forward along the front half of the cushion on her stomach, her chest "
                  "and her elbows on the seat",
    "reclined": "she lies back along the cushion with her shoulders at the top of the backrest",
    "kneeling": "she kneels upright on the cushion with both shins along the seat",
}

HIPS = {
    "armrests": "her hips at the level of the two armrests",
    "front_edge": "her hips at the front edge of the seat",
    "backrest": "her hips against the base of the backrest",
}

KNEES = {
    "wariza": "both knees folded back beside her hips with the inside of each knee flat on the seat",
    "together_side": "both knees folded together to one side, the lower shin along the seat",
    "up_crossed": "both knees up over her stomach so her shins cross above it",
    "up_behind": "both knees bend up behind her",
    "apart_kneel": "both knees apart on the cushion, her weight on her shins",
    "one_folded": "one knee folded under her and the other come up in front of her chest",
}

FEET = {
    "behind_calves": "the toes of both feet show behind her calves, five on each foot",
    "heels_together": "the two feet lifted above her lower back with the heels touching and the "
                      "soles turned to the sides, five toes on each foot",
    "at_face": "her two feet sit at the level of her face with the soles facing each other, five "
               "toes on each foot",
    "on_cushion": "both feet rest on the cushion beside her hips with the toes pointing back, "
                  "five on each foot",
    "in_frame_lower": "both feet rest on the cushion in the lower third of the frame, the toes "
                      "toward the lens and the nails showing, five on each foot",
}

ARMS = {
    "cushion_front": "her hands rest flat on the cushion in front of her knees with the fingers "
                     "together and the nails cut at the fingertip",
    "on_thighs": "her hands lie along her own thighs with the fingers together and the nails cut "
                 "at the fingertip",
    "behind_hip": "one hand rests on the cushion behind her hip while the other lies along her "
                  "knee, the fingers together and the nails cut at the fingertip",
    "chin": "her chin rests on one hand while the other lies on the seat beside her hip, the "
            "fingers together and the nails cut at the fingertip",
    "ankles": "both hands hold the outsides of her ankles with the fingers together and the nails "
              "cut at the fingertip",
    "on_seat": "both hands rest on the seat beside her hips with the fingers together and the "
               "nails cut at the fingertip",
}

# FIX for e35: a CAMERA block at the end of the prompt does not tilt anything. The angle has to
# be built out of the torso, the head and the hips — so it becomes a pose slot, not a caption.
TILT = {
    "level": "her torso upright over her hips",
    "back_into_seat": "her torso leaning back into the corner of the seat",
    "forward_over_knees": "her torso leaning forward over her knees",
    "up_to_the_lens": "her chest lifted toward the lens with her shoulders rolled back",
    "down_and_away": "her torso turned slightly away with her chin over one shoulder",
}

HEAD = {
    "level": "her head level",
    "up": "her head tipped up",
    "down": "her chin down",
    "back": "her head tipped back",
    "over_shoulder": "her head turned over her shoulder",
}

CAMERA_PRESETS = {
    # what the camera should do, expressed through the figure
    "above": {"tilt": "down_and_away", "head": "down", "gaze": "up"},
    "below": {"tilt": "up_to_the_lens", "head": "up", "gaze": "up"},
    "level": {"tilt": "level", "head": "level", "gaze": "up"},
}

GAZE = {
    "over_shoulder": "her eyes come over her shoulder into the lens under half-lowered lids",
    "up": "her eyes come up into the lens under half-lowered lids",
    "down": "her eyes stay down under half-lowered lids",
}

MOUTH = {"open": "her mouth open", "parted": "her lips parted", "closed": "her mouth closed"}

PIN = "both arms inside the frame"

PRESETS = {
    "wariza": dict(support="seated", hips="armrests", knees="wariza", feet="behind_calves",
                   arms="cushion_front", gaze="up"),
    "side_saddle": dict(support="seated", hips="armrests", knees="together_side",
                        feet="on_cushion", arms="behind_hip", gaze="up"),
    "on_stomach": dict(support="on_stomach", hips="armrests", knees="up_behind",
                       feet="heels_together", arms="chin", gaze="over_shoulder"),
    "reclined_legs_up": dict(support="reclined", hips="front_edge", knees="up_crossed",
                             feet="at_face", arms="ankles", gaze="up"),
    "kneel_tall": dict(support="kneeling", hips="backrest", knees="apart_kneel",
                       feet="on_cushion", arms="on_thighs", gaze="up"),
}


def build(support: str, hips: str, knees: str, feet: str, arms: str, gaze: str,
          mouth: str = "open", tilt: str = "level", head: str = "level",
          camera: str | None = None) -> dict:
    """An angle is asked for through the figure, never through a CAMERA caption.

    `camera` expands to a torso tilt, a head position and a gaze, which is the only version of
    "from above" the model actually obeys — a caption lost to the pose text (e35).
    """
    if camera:
        if camera not in CAMERA_PRESETS:
            raise KeyError(f"unknown camera {camera!r}; try --list")
        preset = CAMERA_PRESETS[camera]
        tilt, head, gaze = preset["tilt"], preset["head"], preset["gaze"]
    for name, table, key in (("support", SUPPORT, support), ("hips", HIPS, hips),
                             ("knees", KNEES, knees), ("feet", FEET, feet),
                             ("arms", ARMS, arms), ("gaze", GAZE, gaze),
                             ("mouth", MOUTH, mouth), ("tilt", TILT, tilt), ("head", HEAD, head)):
        if key not in table:
            raise KeyError(f"unknown {name} {key!r}; try --list")

    text = (f"POSE: {SUPPORT[support]}, {HIPS[hips]}; {TILT[tilt]}, {HEAD[head]}; "
            f"{KNEES[knees]}; {FEET[feet]}; {ARMS[arms]}, {PIN}; {GAZE[gaze]}, {MOUTH[mouth]}.")
    check = anatomy.check(text)
    risk = artifacts.score(text)
    problems = list(check.get("problems") or [])
    # a medium risk is information, not a veto: crossed shins are a legitimate pose, they are
    # just the one that drifts (e32). Only a high score blocks.
    notes = [f"artefact risk {risk['risk']}: {r}" for r in risk["reasons"]]
    if risk["level"] == "high":
        problems.append("artefact risk high — pick a slot option that does not cross or point "
                        "at the lens")
    if len(text) > BUDGET:
        problems.append(f"POSE is {len(text)} chars, budget {BUDGET}")
    return {
        "text": text,
        "chars": len(text),
        "anatomy": check.get("ok", False),
        "risks": check.get("risks") or [],
        "problems": problems,
        "notes": notes,
        "risk": risk["risk"],
        "risk_level": risk["level"],
        "ok": not problems,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", choices=sorted(PRESETS))
    ap.add_argument("--support", choices=sorted(SUPPORT))
    ap.add_argument("--hips", choices=sorted(HIPS))
    ap.add_argument("--knees", choices=sorted(KNEES))
    ap.add_argument("--feet", choices=sorted(FEET))
    ap.add_argument("--arms", choices=sorted(ARMS))
    ap.add_argument("--gaze", choices=sorted(GAZE), default="up")
    ap.add_argument("--mouth", choices=sorted(MOUTH), default="open")
    ap.add_argument("--tilt", choices=sorted(TILT), default="level")
    ap.add_argument("--head", choices=sorted(HEAD), default="level")
    ap.add_argument("--camera", choices=sorted(CAMERA_PRESETS),
                    help="build the angle into the figure instead of captioning it")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    if args.list:
        for title, table in (("support", SUPPORT), ("hips", HIPS), ("tilt", TILT),
                             ("head", HEAD), ("knees", KNEES),
                             ("feet", FEET), ("arms", ARMS), ("gaze", GAZE), ("mouth", MOUTH)):
            print(f"{title}: " + ", ".join(table))
        print("presets: " + ", ".join(PRESETS))
        print("cameras: " + ", ".join(CAMERA_PRESETS) + "  (an angle is a torso, head and gaze)")
        return 0

    if args.preset:
        parts = dict(PRESETS[args.preset])
    else:
        missing = [n for n in ("support", "hips", "knees", "feet", "arms") if not getattr(args, n)]
        if missing:
            ap.error("missing slots: " + ", ".join(missing) + " (or use --preset)")
        parts = dict(support=args.support, hips=args.hips, knees=args.knees, feet=args.feet,
                     arms=args.arms)
    if args.camera and not args.preset:
        # an angle is geometry: it moves the torso, the head and the gaze together
        for slot, value in CAMERA_PRESETS[args.camera].items():
            parts[slot] = value
    parts.setdefault("gaze", args.gaze)
    parts.setdefault("mouth", args.mouth)
    parts.setdefault("tilt", args.tilt)
    parts.setdefault("head", args.head)

    result = build(**parts)
    print(result["text"])
    print(f"\nchars {result['chars']}/{BUDGET}  anatomy {'ok' if result['anatomy'] else 'FAIL'}"
          f"  artefact risk {result['risk']} ({result['risk_level']})"
          + (f"  risks: {', '.join(result['risks'])}" if result["risks"] else ""))
    for n in result.get("notes") or []:
        print(f"  · {n}")
    if args.check:
        for p in result["problems"]:
            print(f"  - {p}")
        return 0 if result["ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

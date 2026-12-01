#!/usr/bin/env python3
"""stagekit — the chair is a prop, not the only place she can be.

Six rounds of poses were all variations of sitting on the same office chair, and the brief for the
character is a stream: she is alive in the frame, she stands up, she pushes the chair aside, she
kneels on the floor next to it. Every pose family that is *not* the seated one was missing, and the
rounds where a leg left the seat are exactly the rounds that came back with an extra leg, because a
body with one support named and the other left to the renderer is a body the renderer finishes by
inventing a limb for.

So this module separates the two things that were tangled in `POSE`:

    SCENE   where she is in the room and what the chair is doing (a LAYOUT fragment plus the
            support of the body), and
    LEDGER  both legs, named one at a time, each with its own contact — the seat, the floor, the
            base of the chair. No pose leaves here without a ledger line, and the ledger line is
            what keeps a two-legged figure at two legs.

    python3 tools/promptforge/stagekit.py --list
    python3 tools/promptforge/stagekit.py --scene standing_beside --gaze up

Each scene returns POSE text plus the LAYOUT sentence for the chair, so a frame can put her on her
feet and still keep the five castors in frame, which the game plate needs.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

BUDGET = 780  # the accepted corpus never exceeds this for a POSE block

GAZE = {
    "up": "her eyes come up into the lens under half-lowered lids",
    "flat": "her eyes stay in the lens, half-lowered",
    "over_shoulder": "her eyes come over her shoulder into the lens",
    "down": "her eyes stay down under half-lowered lids",
}
MOUTH = {
    "open": "her mouth open",
    "breath": "her mouth open, her breath ragged",
    "parted": "her lips parted",
}

# LAYOUT fragments: the chair has to stay whole in the frame (all five castors) even when she is
# not on it, because the plate is the game asset
CHAIR = {
    "beside_left": ("the chair stands at her left, whole and upright, all five castors inside the "
                    "frame, and she stands beside it with her right hand on the top of the backrest"),
    "beside_right": ("the chair stands at her right, whole and upright, all five castors inside the "
                     "frame, and she stands beside it with her left hand on the top of the backrest"),
    "behind_her": ("the chair is behind her and she leans back against the top of its backrest, all "
                   "five castors inside the frame"),
    "pushed_back": ("the chair is pushed half a step behind her, tipped a little on its castors, all "
                    "five of them inside the frame, and she stands clear of the seat"),
    "floor_front": ("the chair stands behind her on the green, whole, all five castors inside the "
                    "frame, and she sits on the floor in front of its base"),
    "seat_front": ("the chair stands in front of her on the green, whole and upright, all five "
                   "castors inside the frame, and her right foot is up on its seat"),
    "kneel_front": ("the chair stands in front of her on the green, whole, all five castors inside "
                    "the frame, and she kneels on the floor facing it"),
}

SCENES = {
    # 1. standing contrapposto, hand on the backrest — the classic pin-up S-curve, and the only
    #    family in which the whole body is a single diagonal from the floor to the crown
    "standing_beside": {
        "chair": "beside_left",
        "pose": ("she stands beside the chair with her weight on her right leg, that hip pushed up "
                 "and out, the left knee relaxed, the left foot crossed a little in front of the right so "
                 "only its toes touch the floor; her shoulders back, her chest lifted toward the "
                 "lens, her ribs turned the opposite way to her hips; her right hand on the top of "
                 "the backrest, her left hand in her hair; LEDGER_R; LEDGER_L"),
    },
    # 2. leaning on the top of the backrest, hips pushed back — the S-curve seen from behind, and
    #    the cheapest way to keep the chair in frame while she is on her feet
    "lean_on_backrest": {
        "chair": "behind_her",
        "pose": ("she stands with her forearms crossed on the top of the backrest, her chin over "
                 "them, her hips pushed back and away from the chair so the line of her back is "
                 "long; her weight on her right leg, her left knee bent and her left foot up on its "
                 "toes behind her, five toes bent; LEDGER_R; LEDGER_L"),
    },
    # 3. one knee on the seat, the other foot on the floor — the pose that produces a third leg
    #    when the ledger is missing
    "perch_one_knee": {
        "chair": "beside_right",
        "pose": ("she perches on the edge of the seat with her right knee up on the cushion, the "
                 "right shin lying back along it so the right foot sits behind her right hip, the toes of "
                 "that foot flat on the cushion; her left leg hangs down beside the chair, the left "
                 "foot flat on the floor, five toes spread; her chest "
                 "lifted toward the lens, her weight on her left hip; her hands on her right thigh; "
                 "LEDGER_R; LEDGER_L"),
    },
    # 4. on the floor in front of the chair, back against its base, knees up and apart
    "floor_back_to_base": {
        "chair": "floor_front",
        "pose": ("she sits on the green with her back against the base of the chair, her right knee up "
                 "and out to one side of her body and her left knee up and out to the other; her "
                 "right foot flat on the ground in front of her right hip, five toes turned up, her "
                 "left foot flat on the ground in front of her left hip, five toes turned up; her "
                 "arms behind her, her palms on the ground; her chest lifted toward the lens; "
                 "LEDGER_R; LEDGER_L"),
    },
    # 5. kneeling on the floor, elbows on the seat, hips high
    "kneel_on_elbows": {
        "chair": "kneel_front",
        "pose": ("she kneels on the green with her elbows on the front edge of the seat and her chin "
                 "on her hands, her hips high and her back long; her right knee on the ground with "
                 "the right foot behind it, toes down; her left knee beside it, the left foot behind "
                 "it, five toes down on the ground, the two shins parallel; LEDGER_R; LEDGER_L"),
    },
    # 6. she has pushed the chair away and stands clear — the stream frame where nothing is hidden
    "stood_up_pushed_chair": {
        "chair": "pushed_back",
        "pose": ("she stands clear of the chair with her feet apart, her weight on her left leg, "
                 "that hip pushed up, the right knee bent and that foot turned out, five toes spread on the "
                 "green; her hips tipped to one side and her shoulders the other way, her chest lifted "
                 "toward the lens; her right hand still on the backrest behind her, her left hand at the "
                 "back of her neck; her chin down; LEDGER_R; LEDGER_L"),
    },
    # 7. one foot up on the seat — the construction that survived s10 and made the most colourful
    #    frame of the corpus (.194): the lifted thigh is a second lit plane at a second depth
    "foot_on_seat": {
        "chair": "seat_front",
        "pose": ("she stands on her left leg with her right foot up on the seat in front of her, the "
                 "right knee high and open to the side, the right heel on the cushion and five toes "
                 "spread; her weight on her left leg, the left foot flat on the green with five toes "
                 "spread, that hip pushed out, her shoulders back, her chest lifted toward the lens; "
                 "her right forearm on her right knee, her left hand behind her neck, both arms "
                 "outside her body; LEDGER_R; LEDGER_L"),
    },
}
# one clause, not two: the ledger has to fit inside the 780 budget the corpus accepts, and a
# two-legged figure needs the left and the right named in the same breath to read as two legs
LEDGER = ("exactly two legs — the right thigh, knee and foot and the left thigh, knee and foot, one "
          "leg each and nothing between them")


def _fill(pose: str) -> str:
    return pose.replace("LEDGER_R; LEDGER_L", LEDGER).replace("LEDGER", LEDGER)


def build(scene: str, gaze: str = "up", mouth: str = "breath", **extra: str) -> dict:
    if scene not in SCENES:
        raise KeyError(f"unknown scene {scene!r}; try --list")
    spec = dict(SCENES[scene])
    spec["pose"] = _fill(spec["pose"])
    for key, value in extra.items():
        spec["pose"] = spec["pose"].replace("{" + key + "}", value)
    # the chair sentence belongs to LAYOUT: said in both blocks it was repeated verbatim in the
    # prompt and ate 190 characters of a 4000 budget
    # anatomy.check only reads the POSE block, so the framing statement must live here or the
    # preflight blocks a prompt whose layout already says it
    text = f"POSE: {spec['pose']}; {GAZE[gaze]}, {MOUTH[mouth]}; the whole of her inside the frame."
    problems = []
    if len(text) > BUDGET:
        problems.append(f"POSE is {len(text)} chars, budget {BUDGET}")
    return {"scene": scene, "text": text, "chars": len(text),
            "chair": CHAIR[spec["chair"]], "problems": problems}


def main() -> int:
    ap = argparse.ArgumentParser(description="stagekit — she is not glued to the chair")
    ap.add_argument("--scene")
    ap.add_argument("--gaze", default="up", choices=sorted(GAZE))
    ap.add_argument("--mouth", default="breath", choices=sorted(MOUTH))
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    if args.list or not args.scene:
        for name in SCENES:
            out = build(name)
            print(f"{name:24s} {out['chars']:4d} chars  {', '.join(out['problems']) or 'ok'}")
        return 0

    out = build(args.scene, args.gaze, args.mouth)
    print(out["text"])
    print(f"\n{out['chars']} chars")
    for problem in out["problems"]:
        print("  !", problem)
    return 1 if out["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())

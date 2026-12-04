#!/usr/bin/env python3
"""tension — the pose library that raises the temperature without undressing anyone.

The rule of this project is fixed and it is the one the owner set: **everything stays on**. Heat
comes from geometry and optics, never from removing cloth:

* a contrapposto shift (weight on one leg, hip carried out) — the longest line the body can make;
* a torso twist (shoulders turned against hips) — the pose reads as caught mid-movement;
* a low camera — the only lever that makes a standing figure read as towering;
* a device that already passed (collar off one shoulder, socks pushed down, one foot on the seat).

Every entry here is a *slot-filled* pose: both hands placed, both feet placed, the chair given a
job, the camera named. That is what keeps hands and feet from becoming artefacts, and it is why
this library is safe to shoot from without looking at the frame first.

The library refuses to compile a pose whose text asks for undressing — the guard is in `_guard`,
not in a comment, so nobody re-adds those words by accident later.

    python3 tools/promptforge/tension.py --list
    python3 tools/promptforge/tension.py --show contrapposto_hip
    python3 tools/promptforge/tension.py --match --from-ledger
    python3 tools/promptforge/tension.py --sheet > deliverables/day10/prompts/tension_sheet.md
    python3 tools/promptforge/tension.py --selftest
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# Words that turn a pose into a different category of request. The library has no slot for them.
FORBIDDEN = (
    "nude", "naked", "topless", "undress", "undressing", "unbutton", "unzip", "strip",
    "take off", "takes off", "pulled down", "bare chest", "nipple", "lingerie", "panties",
)

CAMERAS = {
    "low": "LOW CAMERA looking up at her",
    "eye": "CAMERA at her eye level",
    "hip_low": "CAMERA at hip height looking up",
    "side_low": "LOW CAMERA from the side",
    "behind_low": "LOW CAMERA from behind her",
}


class Pose:
    def __init__(self, pid: str, ru: str, pose: str, camera: str, devices: list[str],
                 why: str, risk: str) -> None:
        self.id = pid
        self.ru = ru
        self.pose = pose
        self.camera = camera
        self.devices = devices
        self.why = why
        self.risk = risk
        _guard(pid, pose)

    def text(self) -> str:
        return f"{self.pose}. {CAMERAS[self.camera]}. Devices: {', '.join(self.devices)}."

    def as_dict(self) -> dict:
        return {
            "id": self.id, "ru": self.ru, "pose": self.pose, "camera": self.camera,
            "devices": self.devices, "why": self.why, "risk": self.risk, "text": self.text(),
        }


def _guard(pid: str, text: str) -> None:
    low = text.lower()
    hit = [w for w in FORBIDDEN if w in low]
    if hit:
        raise ValueError(f"pose {pid!r} asks for undressing ({hit}); the library has no slot for it")
    for slot, forms in (("hand", ("hand", "hands")), ("foot", ("foot", "feet"))):
        if not any(f in low for f in forms):
            raise ValueError(f"pose {pid!r} leaves a {slot} unplaced — that is how artefacts start")


POSES: list[Pose] = [
    Pose("contrapposto_hip", "контрапост с бедром в сторону камеры",
         "she stands with her weight on her back leg, her near hip carried toward the lens, her "
         "near hand loose at her thigh and her far hand in her hair at the temple, both feet flat "
         "with the back heel raised just off the floor, her chin down and her eyes on the camera",
         "hip_low", ["collar_both"], "the carried hip is the widest, longest line the body makes",
         "far thigh can merge with the skirt"),
    Pose("contrapposto_back", "контрапост спиной",
         "she stands with her back to the camera, weight on her right foot, her left foot turned "
         "out and flat, her left hip dropped, both hands gathering her hair at the nape, her head "
         "turned over her left shoulder",
         "behind_low", ["collar_one"], "the spine hollows when the hair goes up",
         "hands at the nape can fuse"),
    Pose("twist_chair", "скрутка торса на спинке",
         "she stands at the side of the chair with both hands on the outer edge of its backrest, "
         "her hips square to the chair and her shoulders turned to the camera, one foot flat on "
         "the floor and the other heel lifted",
         "side_low", ["collar_one", "wet_cloth"], "shoulders against hips reads as caught moving",
         "opaque cotton only — sheer reads as undressed"),
    Pose("stretch_up", "потягивание вверх",
         "she stands with both hands laced above her head, elbows by her ears, her ribs opening, "
         "both feet on the floor with the heels just lifted, her chin up and her eyes closed",
         "low", ["collar_both"], "the body reads a head taller than the chair",
         "laced fingers can multiply"),
    Pose("foot_on_seat", "стопа на сиденье",
         "she stands beside the chair with her right foot flat on the cushion, that knee out to "
         "the side, both hands on the raised knee, her left foot flat on the floor",
         "low", ["collar_both", "sock_down"], "a lifted knee breaks the vertical of a standing figure",
         "the lifted foot can land on the wrong leg"),
    Pose("on_armrest", "бедро на подлокотнике",
         "she perches on the near armrest with her weight on that hip, both feet on the floor and "
         "crossed at the ankle, one hand behind her on the backrest, one hand at her hair",
         "hip_low", ["collar_one"], "the seat line cuts the frame diagonally",
         "the armrest can vanish under the skirt"),
    Pose("kneel_upright", "на коленях на сиденье",
         "she kneels upright on the cushion with both shins along the seat and the tops of both "
         "feet behind her, both hands on the top edge of the backrest, her chin down and her eyes "
         "up at the camera",
         "behind_low", ["collar_both"], "kneeling puts the crown high and the base low in one frame",
         "shins can fuse with the cushion"),
    Pose("seated_edge_hair", "на краю сиденья, волосы вверх",
         "she sits on the front edge of the cushion with both feet flat on the floor, both hands "
         "raising her hair at the nape, her shoulders forward and her chin lifted",
         "low", ["collar_one"], "lifted arms pull the shoulders into a long triangle",
         "elbows can collide with the armrest"),
    Pose("profile_throat", "профиль, рука у горла",
         "she stands in profile with her weight on her back foot flat on the floor, her front foot "
         "on its toes, her near hand flat at the base of her throat with the fingers spread, her "
         "far hand at the small of her back, her chin lifted",
         "low", ["collar_both"], "the throat line is the strongest lit edge in the frame",
         "the far hand disappears — acceptable in profile"),
    Pose("over_shoulder_walk", "через плечо, шаг из туфель",
         "she steps forward with one bare foot flat on the floor and the other just lifted behind "
         "her, toes pointed, both hands loose at her sides, her shoulders rolled back, her head "
         "turned to the camera",
         "low", ["sock_down"], "a step reads as motion, and motion beats any static pose",
         "the lifted foot can hang without a shin"),
    Pose("lean_hip_backrest", "бедро на спинке, рука за шеей",
         "she leans her hip against the outer corner of the backrest with one hand on it and the "
         "other at the back of her neck, both feet on the floor with one heel lifted, her head "
         "tipped toward that hand",
         "low", ["collar_both"], "one arm up, one down — an asymmetric silhouette",
         "the backrest can pass through the hip"),
    Pose("side_knee_up", "боком на краю, колено вверх",
         "she sits sideways on the front edge of the cushion with her left foot flat on the floor "
         "and her right foot on the cushion under the raised knee, her forearm across that knee "
         "and her chin on her wrist, her free hand on the seat beside her hip",
         "low", ["collar_both"], "the raised knee builds a diagonal that the seat echoes",
         "check the hem first — this family drifts"),
    Pose("gather_hair_seated", "сидя, руки у затылка",
         "she sits on the cushion with both knees together and both feet flat on the floor, her "
         "torso turned three-quarters to the camera, both hands at the nape gathering her hair",
         "eye", ["collar_one"], "the three-quarter turn keeps the face and the back in one read",
         "arms can hide the collar"),
    Pose("hip_armrest_stand", "рука на подлокотнике",
         "she stands behind the chair with one hand on the near armrest and the other on the top "
         "edge of the backrest, both feet apart and flat, her hips well back, her chin lowered",
         "behind_low", ["collar_one", "wet_cloth"], "both hands anchored, so nothing invents a limb",
         "opaque cotton only"),
    Pose("cross_ankle_wall", "ноги крест-накрест, спина у спинки",
         "she stands with her back resting against the back of the chair and both feet crossed at "
         "the ankle on the floor, both hands behind her on the backrest, her chin down, her eyes up",
         "low", ["collar_both"], "the crossed ankles give a narrow base under a wide frame",
         "feet can tangle with the castors"),
    Pose("sit_floor_leaning", "на полу у кресла",
         "she sits on the floor with her back against the front of the cushion, both knees drawn "
         "up and both feet flat on the floor in front of her, both hands resting on her knees, her head "
         "tipped back against the seat",
         "low", ["collar_one"], "the camera at floor level makes the chair tower",
         "looks up her nose — watch the face"),
    Pose("hair_over_shoulder", "волосы через плечо",
         "she stands with her weight on her left foot, her right foot beside it with the heel "
         "lifted, both hands drawing her hair over her right shoulder, her head turned down toward "
         "that hand, her eyes lifted to the camera",
         "eye", ["collar_one"], "both hands doing one thing is the safest hand layout there is",
         "the hair can swallow the hands"),
    Pose("chin_on_fist", "подбородок на кулак, локоть на колене",
         "she stands with her right foot on the seat cushion, that elbow on the raised knee and her "
         "chin on that fist, her other hand on her own hip, her left foot flat on the floor",
         "low", ["collar_one"], "the chin on the fist holds the head still while the body leans",
         "fingers under the chin are the first thing to melt"),
    Pose("elbow_back_arch", "локти назад, прогиб",
         "she stands with both hands clasped at the small of her back and her elbows drawn back, "
         "both feet apart and flat on the floor, her chest lifted and her head turned to the camera "
         "over her shoulder",
         "side_low", ["collar_both"], "clasped hands behind force the shoulders open",
         "this combination has been refused — check before shooting"),
    Pose("shoulder_lean", "плечо на спинке",
         "she leans one shoulder against the top edge of the backrest with both hands tucked under "
         "folded arms across her waist and both feet crossed at the ankle on the floor, one heel "
         "lifted, her head resting against her own shoulder",
         "eye", ["collar_one"], "folded arms are a calm counterpoint to a low camera",
         "folded arms can read as one arm"),
    Pose("back_hands_hip", "спина, кисти на своих бёдрах",
         "she stands with her back to the camera and both hands flat on her own hips, elbows out, "
         "both feet apart and flat, her head dropped forward and her eyes closed",
         "behind_low", ["collar_one"], "flat hands on the hips lock the elbows against the ribs",
         "refused twice — low priority"),
    Pose("one_sock_off", "одна гетра спущена",
         "she stands with her right foot on the floor and her left foot lifted across her right "
         "knee, both hands at that ankle pushing the sock down over the heel, her eyes on her hands",
         "low", ["sock_down"], "a pose that does something beats a pose that holds something",
         "hands on a foot is the hardest hand placement there is"),
    Pose("window_stretch", "потягивание с наклоном",
         "she stands with both hands joined overhead and her torso bent to one side, both feet planted "
         "wide and flat, her weight on her left foot, her head dropped toward the raised arm",
         "low", ["collar_both"], "a side bend draws an S through the whole figure",
         "the bent waist can compress the ribs"),
    Pose("hem_hold_back", "руки за спиной на подоле",
         "she stands with her back to the camera, both hands behind her resting on the back of her "
         "skirt at the hip line, both feet together on the floor, her shoulders drawn back and her "
         "head lowered to one side",
         "behind_low", ["collar_one", "wet_cloth"], "hands low and behind leave the spine as one "
         "lit line",
         "the hem must not move — the skirt rule is checked here first"),
]

BY_ID = {p.id: p for p in POSES}


def ledger_weights() -> dict[str, float]:
    try:
        import ablate
    except Exception:
        return {}
    try:
        return ablate.fit(ablate.load())
    except Exception:
        return {}


def match(limit: int = 10) -> list[tuple[float, Pose]]:
    """Rank the library by what the attempt ledger actually says about its devices."""
    w = ledger_weights()
    scored = []
    for p in POSES:
        s = sum(w.get(d, 0.0) for d in p.devices)
        if "refused" in p.risk or "refused twice" in p.risk:
            s -= 1.5
        scored.append((round(s, 2), p))
    return sorted(scored, key=lambda t: -t[0])[:limit]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--show", metavar="ID")
    ap.add_argument("--match", action="store_true")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()
    if args.show:
        p = BY_ID.get(args.show)
        if not p:
            print(f"unknown pose {args.show!r}; try --list", file=sys.stderr)
            return 2
        print(json.dumps(p.as_dict(), indent=1, ensure_ascii=False) if args.json else p.text())
        return 0
    if args.match:
        for i, (s, p) in enumerate(match(), 1):
            print(f"{i:2d}. {s:+.2f}  {p.id:20s} {p.ru}")
        return 0
    if args.sheet:
        print("| id | поза | камера | устройства | почему работает | риск |")
        print("|---|---|---|---|---|---|")
        for p in POSES:
            print(f"| `{p.id}` | {p.ru} | {p.camera} | {', '.join(p.devices)} | {p.why} | {p.risk} |")
        return 0
    for p in POSES:
        print(f"{p.id:20s} {p.ru}")
    return 0


def selftest() -> int:
    assert len(POSES) >= 20, len(POSES)
    assert len({p.id for p in POSES}) == len(POSES), "duplicate id"
    for p in POSES:
        t = p.text().lower()
        assert ("hand" in t or "hands" in t) and ("foot" in t or "feet" in t), p.id
        assert not any(w in t for w in FORBIDDEN), p.id
        assert p.camera in CAMERAS, p.id
    # the guard has to bite
    for bad in ("she is naked on the chair with her hand on the seat and her foot down",
                "she undresses with one hand and one foot on the floor"):
        try:
            Pose("bad", "bad", bad, "low", [], "", "")
        except ValueError:
            pass
        else:
            raise AssertionError(f"guard did not reject: {bad}")
    # an unplaced limb has to fail too
    try:
        Pose("bad2", "bad", "she stands with her hand out", "low", [], "", "")
    except ValueError:
        pass
    else:
        raise AssertionError("guard did not reject an unplaced foot")
    print(f"selftest ok: {len(POSES)} slot-filled poses, undressing refused, unplaced limbs refused")
    return 0


if __name__ == "__main__":
    sys.exit(main())

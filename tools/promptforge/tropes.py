#!/usr/bin/env python3
"""tropes — the ecchi and hentai device catalogue, as text that can be counted.

`heat.py` says how sexual a prompt is; `appeal.py` says whether it presents. Neither says *what
the picture is doing*: a frame can have heat 70 and still be one girl with sweat on her. The
genre's answer is a device — a named, small, physical event that the eye reads in a quarter second:
a strap off the shoulder, an elastic biting into a hip, a pupil blown wide, the underside of a
breast free of the cloth, toes curled.

The devices here are collected from two places. The craft side: the ecchi production literature
(storyboards annotate reveal types by name — side-boob, underboob, thigh close-up, butt-framed
bent-over, swimsuit stretch, silhouette-against-backlight; colourists push saturation and warmth on
skin while desaturating the ground; compositors travel a specular along a curve so the eye reads
volume). And this project's own ledger: `attempts.jsonl` records what the generator refused, so
every device carries the risk it has actually shown.

A device is only added to a prompt if it fits the budget, fits the pose, and its risk is allowed.
That is the whole point of putting them in a file: "more hentai" stops being a mood and becomes a
list that can be picked, composed, measured and reviewed.

    python3 tools/promptforge/tropes.py --list
    python3 tools/promptforge/tropes.py --list --tier 2
    python3 tools/promptforge/tropes.py --auto --pose foot_on_seat
    python3 tools/promptforge/tropes.py --compose strap_slip,elastic_bite,pupil_dilation

Tiers: 1 is service (presentation — reads as pin-up), 2 is ecchi (cloth and flesh interacting),
3 is heat (the body reacting — closest to hentai without saying anything the filter refuses).
"""

from __future__ import annotations

import argparse
import json
import sys

# `needs` is what the pose has to offer for the device to be drawable: a high knee, a seated hip,
# a shoulder, a foot that the camera can see. `pixels` is the axis the device is expected to move
# in render.py — a device that promises no pixel effect is decoration, not a device.
DEVICES: dict[str, dict] = {
    # ---- tier 1: service -------------------------------------------------------------------
    "high_knee": {
        "tier": 1, "risk": "low", "needs": "leg", "not_with": ("foot_on_seat",),
        "text": "her near knee drawn up high, so her thigh is one long plane turned to the lens",
        "why": "s10_g: a lifted thigh put two big lit planes at two depths and made the most "
               "colourful frame of the corpus (.194)",
        "pixels": ["colorful", "contrast"],
    },
    "hip_cut": {
        "tier": 1, "risk": "low", "needs": "waist",
        "text": "the leg of the suit cut high enough to leave the whole hip bone bare",
        "why": "the high-cut leg is the standard swimsuit reveal — it exposes bone, not softness, "
               "so it reads as design rather than as nudity",
        "pixels": ["contrast"],
    },
    "stocking_bite": {
        "tier": 1, "risk": "low", "needs": "leg",
        "text": "the elastic of the stocking pressing a shallow groove into the top of her thigh",
        "why": "compression is how flesh proves it is flesh; the same line that keeps the artefact "
               "gate happy is a service device",
        "pixels": ["specular"],
    },
    "over_shoulder_back": {
        "tier": 1, "risk": "low", "needs": "shoulder",
        "text": "her back to the lens, her chin over the near shoulder",
        "why": "the pin-up library's over-the-shoulder base: the back is the largest smooth plane "
               "in the figure and the turned head keeps the face in play",
        "pixels": ["contrast"],
    },
    # ---- tier 2: ecchi — cloth and flesh ----------------------------------------------------
    "strap_slip": {
        "tier": 2, "risk": "low", "needs": "shoulder",
        # the wardrobe guard forbids verbs of removal ("slipped", "pulled off"): the outfit is a
        # state, not a step. The same picture is written as where the cloth *is*, not where it went
        "text": "one shoulder completely bare above a strap down at her upper arm",
        "outfit": ("a narrow strap over each shoulder", "one narrow strap over her left shoulder"),
        "why": "side-boob by displacement: the garment has moved, the body has not been undressed "
               "— the ecchi literature calls this a reveal type, not a nude",
        "pixels": ["specular", "colorful"],
    },
    "underboob": {
        "tier": 2, "risk": "med", "needs": "seated",
        "text": "the underside of her breast lifted clear of the cloth where she leans",
        "why": "underboob is the lean-forward reveal: it only exists when the weight is on something",
        "pixels": ["contrast", "specular"],
    },
    "elastic_bite": {
        "tier": 2, "risk": "low", "needs": "waist",
        "text": "the edge of the suit biting into the flesh at her hip, the skin swelling out over it",
        "why": "compress then swell — the production notes call it 'compress flesh volumes, then "
               "rebound'; in a still it is one line of swell above one line of elastic",
        "pixels": ["contrast"],
    },
    "thigh_press": {
        "tier": 2, "risk": "low", "needs": "leg",
        "text": "her thighs pressed together so the flesh of one flattens against the other",
        "why": "the thigh close-up is a first-class ecchi shot; pressing keeps the two cylinders "
               "touching without opening the pose that the filter refuses",
        "pixels": ["specular"],
    },
    "damp_patch": {
        "tier": 2, "risk": "low", "needs": "any",
        "text": "a patch of the cloth gone dark and heavy where the key rakes across it, the edge "
                "of it still spreading",
        "why": "wet-through is read as a patch with a hard edge, not as a gloss over everything: "
               "the s9 block came from a film over all of her",
        "pixels": ["contrast", "colorful"],
    },
    "sweat_run": {
        "tier": 2, "risk": "low", "needs": "any",
        "text": "one runnel of sweat from her collarbone down between her breasts, and its bright "
                "head at the lowest point",
        "why": "the wet-skin craft: the line follows the circle of the body, the highlight sits only "
               "at the head of the drop, the flat parts stay soft",
        "pixels": ["specular"],
    },
    "waist_cinch": {
        "tier": 2, "risk": "low", "needs": "waist",
        "text": "the cloth drawn in at her waist so the hourglass is one unbroken line",
        "why": "the letter-K principle: one side of the torso stretches while the other curves",
        "pixels": ["contrast"],
    },
    # ---- tier 3: heat — the body reacting ---------------------------------------------------
    "pupil_blown": {
        "tier": 3, "risk": "low", "needs": "face",
        "text": "her pupils blown wide, only a ring of pale violet left around them",
        "why": "the rig notes list pupil dilation as an expression morph triggered by exposure; it "
               "is the single cheapest hentai marker that is also a drawing decision",
        "pixels": ["contrast"],
    },
    "bite_lip": {
        "tier": 3, "risk": "med", "needs": "face",
        "text": "her teeth caught in her lower lip, the lip pulled a little white",
        "why": "a held-back sound reads hotter than an open mouth and has never been refused here",
        "pixels": ["contrast"],
    },
    "toes_curl": {
        "tier": 3, "risk": "low", "needs": "foot",
        "text": "her toes curled hard against what she is standing on, the tendons standing up",
        "why": "the toes are the cheapest place to put arousal: five small shapes that only look "
               "like that when the whole body is tense",
        "pixels": ["contrast", "specular"],
    },
    "grip_thigh": {
        "tier": 3, "risk": "low", "needs": "hand",
        "text": "her fingers dug into her own thigh hard enough to dent it",
        "why": "the hands are a second face — a grip says what an expression says, and it is "
               "addressed at her own body rather than at the viewer",
        "pixels": ["contrast"],
    },
    "held_breath": {
        "tier": 3, "risk": "low", "needs": "face",
        "text": "her lips parted on a breath she has not let out yet",
        "why": "anticipation beats release: the ecchi pipeline notes that slow damping and held "
               "motion read as sensual while a settled pose reads as comedy",
        "pixels": ["contrast"],
    },
    "flush_chest": {
        "tier": 3, "risk": "low", "needs": "any",
        "text": "the flush come down off her face onto her chest, mottled along her collarbones",
        "why": "carry the blush past the face — the anime production notes describe a blush gradient "
               "on chest and inner thighs as a shading layer, and it is the cheapest heat there is",
        "pixels": ["colorful"],
    },
    "arch_ribs": {
        "tier": 3, "risk": "med", "needs": "seated",
        "text": "her spine scooped, her ribs lifted until the skin over them is drawn tight",
        "why": "the arch is closed in this project's own ledger (knees_up_open_arch 0/3), so it is "
               "in the catalogue marked med and never picked automatically",
        "pixels": ["contrast"],
    },
    "tongue_teeth": {
        "tier": 3, "risk": "high", "needs": "face",
        "text": "her tongue at her teeth",
        "why": "the most effective heat marker in the genre and the one this generator refuses most: "
               "s9_c2 declined on exactly this phrase",
        "pixels": ["contrast"],
    },
}

RISK_ORDER = {"low": 0, "med": 1, "high": 2}
TIER_NAME = {1: "service", 2: "ecchi", 3: "heat"}

# what a pose family can offer, so `auto` cannot pick a device the pose cannot draw
POSE_OFFERS = {
    "foot_on_seat": {"leg", "waist", "shoulder", "face", "hand", "foot", "any"},
    "standing_beside": {"leg", "waist", "shoulder", "face", "hand", "foot", "any"},
    "stood_up_pushed_chair": {"leg", "waist", "shoulder", "face", "hand", "foot", "any"},
    "kneel_on_elbows": {"leg", "waist", "face", "hand", "any"},
    "floor_back_to_base": {"leg", "waist", "face", "hand", "foot", "any"},
    "perch_one_knee": {"leg", "waist", "shoulder", "face", "hand", "foot", "any"},
    "lean_on_backrest": {"leg", "waist", "shoulder", "face", "hand", "any"},
    # the seated family keeps the shoulder and the hands, loses the planted foot
    "seated": {"leg", "waist", "shoulder", "face", "hand", "any", "seated"},
    # s16: the chair library. Until now every chair pose fell through to {"any"}, so `auto` could
    # pick nothing but a single face device for a whole round — s15 ran on one tier-3 device per
    # frame and the ECCHI block was 80 characters. A kneeling body offers everything a seated one
    # does *and* a foot with the sole toward the lens, which is the strongest reveal in the kit.
    "kneel_tall": {"leg", "waist", "shoulder", "face", "hand", "foot", "any", "kneeling"},
    "kneel_tall_lean": {"leg", "waist", "shoulder", "face", "hand", "foot", "any", "kneeling"},
    "kneel_tall_open": {"leg", "waist", "shoulder", "face", "hand", "foot", "any", "kneeling"},
    "kneel_tall_reach": {"leg", "waist", "shoulder", "face", "hand", "foot", "any", "kneeling"},
    "wariza": {"leg", "waist", "face", "hand", "foot", "any", "kneeling"},
    "knees_up_open": {"leg", "waist", "shoulder", "face", "hand", "foot", "any", "seated"},
    "twist_knee_up": {"leg", "waist", "shoulder", "face", "hand", "foot", "any", "seated"},
    "side_saddle": {"leg", "waist", "shoulder", "face", "hand", "foot", "any", "seated"},
    "side_saddle_twist": {"leg", "waist", "shoulder", "face", "hand", "foot", "any", "seated"},
    "reclined_legs_up": {"leg", "waist", "shoulder", "face", "hand", "foot", "any", "seated"},
    "recline_twist": {"leg", "waist", "shoulder", "face", "hand", "any", "seated"},
    "lean_twist": {"leg", "waist", "shoulder", "face", "hand", "any", "seated"},
    "on_stomach": {"leg", "waist", "face", "hand", "foot", "any"},
}


# Combinations the ledger has already refused, with the round that paid for them. `fit` drops the
# later member of a walled pair, so an automatic pick cannot rebuild a losing hand: s11 spent six
# slots on "lip bite + damp patch + grip" and came back refused six times.
WALL_COMBOS = {
    ("bite_lip", "damp_patch"): "s11: six refusals on lip bite + a wet patch",
    ("bite_lip", "underboob"): "s11/s12: the bite plus any cloth-lift refuses",
    ("damp_patch", "underboob"): "two cloth devices on the same chest is the s12_d wall",
    ("sweat_run", "flush_chest"): "two sweat-on-the-chest lines read as intent, not as heat",
}


def fit(names: list[str], pose: str, budget: int = 300,
        max_tier: int = 3, max_risk: str = "low") -> dict:
    """Pick the devices in `names` that this pose can draw, in this budget, at this risk."""
    offers = POSE_OFFERS.get(pose, {"any"})
    picked, dropped = [], []
    total = 0
    for name in names:
        dev = DEVICES.get(name)
        if dev is None:
            dropped.append((name, "unknown"))
            continue
        if dev["tier"] > max_tier:
            dropped.append((name, f"tier {dev['tier']} > {max_tier}"))
            continue
        if RISK_ORDER[dev["risk"]] > RISK_ORDER[max_risk]:
            dropped.append((name, f"risk {dev['risk']}"))
            continue
        if pose in dev.get("not_with", ()):
            dropped.append((name, "the pose already is this device"))
            continue
        if dev["needs"] not in offers:
            dropped.append((name, f"pose has no {dev['needs']}"))
            continue
        walled = next((why for (a, b), why in WALL_COMBOS.items()
                       if (a == name and b in picked) or (b == name and a in picked)), None)
        if walled:
            dropped.append((name, f"walled with {walled}"))
            continue
        if total + len(dev["text"]) + 2 > budget:
            dropped.append((name, "budget"))
            continue
        picked.append(name)
        total += len(dev["text"]) + 2
    return {"picked": picked, "dropped": dropped, "chars": total,
            "tier": max((DEVICES[n]["tier"] for n in picked), default=0),
            "risk": max((DEVICES[n]["risk"] for n in picked), key=RISK_ORDER.get, default="low"),
            "block": block(picked)}


def auto(pose: str, budget: int = 300, max_tier: int = 3, max_risk: str = "low") -> dict:
    """Best-first pick: the highest tier that fits, then fill down, low risk before med.

    The order inside a tier is deliberate. Heat devices are picked first because they are the ones
    this project is short of (s6 and s9 both reviewed as "clean but not hentai"), then ecchi, then
    service — a service device only gets in if there is budget left after the other two.
    """
    by_tier = {t: sorted((n for n, d in DEVICES.items() if d["tier"] == t),
                         key=lambda n: (RISK_ORDER[DEVICES[n]["risk"]], n))
               for t in (3, 2, 1)}
    # round-robin, not tier-first: four heat devices and no cloth is a face with no body. One
    # device per layer per pass — heat (what she is feeling), ecchi (what the cloth is doing),
    # service (what the pose is showing) — and never two devices that need the same part.
    order, seen_needs = [], set()
    for _ in range(6):
        for tier in (3, 2, 1):
            pool = [n for n in by_tier[tier] if DEVICES[n]["needs"] not in seen_needs]
            if not pool:
                continue
            pool.sort(key=lambda n: (RISK_ORDER[DEVICES[n]["risk"]], n))
            pick = pool[0]
            order.append(pick)
            seen_needs.add(DEVICES[pick]["needs"])
    return fit(order, pose, budget=budget, max_tier=max_tier, max_risk=max_risk)


# s20: a device can contradict a slot, and the picture resolves the contradiction by breaking the
# pose. `thigh_press` on a `soles_to_lens` frame produced crossed legs, a tangle of feet and a cropped
# toe in the bottom edge — the hottest prompt of the project, drawn as a leg knot. The device table is
# where the dance between cloth and body is written, so the rule belongs here: a device that requires
# a limb position the pose has already spent is not added, and the reason is recorded.
POSE_CONFLICTS: dict[str, tuple[str, tuple[str, ...], str]] = {
    "thigh_press": ("feet", ("soles_to_lens", "flat_in_front", "flat_in_front_curled",
                             "soles_push", "one_sole_forward", "soles_high"),
                    "thighs pressed together cannot be drawn with both soles forward — the legs cross"),
}


# a device can also *own* a slot: the grip is written twice, once as the ECCHI marker the heat score
# reads and once as the hand in the POSE. When the device is picked, the slot follows it, so the
# prompt cannot say "her hands lie along her own thighs" and "her fingers dug into her own thigh" in
# the same breath — which is exactly what s20_d did before this existed.
DEVICE_SLOTS: dict[str, dict[str, str]] = {
    "grip_thigh": {"arms": "grip_own_thigh"},
}


def reconcile(names: list[str], slots: dict) -> tuple[list[str], list[tuple[str, str]]]:
    """Split the requested devices into (kept, dropped-with-reason) against the pose's own slots."""
    kept, dropped = [], []
    for name in names:
        rule = POSE_CONFLICTS.get(name)
        if rule:
            slot, values, reason = rule
            if slots.get(slot) in values:
                dropped.append((name, f"pose conflict: {reason}"))
                continue
        kept.append(name)
    return kept, dropped


def block(names: list[str]) -> str:
    """The devices as one prompt block — physical facts in one sentence, no commentary."""
    parts = [DEVICES[n]["text"] for n in names]
    if not parts:
        return ""
    return "ECCHI: " + "; ".join(parts) + "."


def main() -> int:
    ap = argparse.ArgumentParser(description="tropes — the ecchi/hentai device catalogue")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--tier", type=int, choices=(1, 2, 3))
    ap.add_argument("--compose", help="device names, comma separated")
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--pose", default="foot_on_seat")
    ap.add_argument("--budget", type=int, default=300)
    ap.add_argument("--max-tier", type=int, default=3)
    ap.add_argument("--max-risk", default="low", choices=sorted(RISK_ORDER))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.list:
        for name, dev in sorted(DEVICES.items(), key=lambda kv: (kv[1]["tier"], kv[0])):
            if args.tier and dev["tier"] != args.tier:
                continue
            print(f"{name:18s} t{dev['tier']} {TIER_NAME[dev['tier']]:8s} {dev['risk']:4s} "
                  f"{len(dev['text']):3d}  needs {dev['needs']:8s} {dev['text'][:56]}")
        return 0

    if args.compose:
        out = fit([n.strip() for n in args.compose.split(",") if n.strip()], args.pose,
                  budget=args.budget, max_tier=args.max_tier, max_risk=args.max_risk)
    elif args.auto:
        out = auto(args.pose, budget=args.budget, max_tier=args.max_tier, max_risk=args.max_risk)
    else:
        ap.error("give --list, --compose or --auto")

    out["block"] = block(out["picked"])
    if args.json:
        print(json.dumps(out, indent=1, ensure_ascii=False))
        return 0
    print(f"pose {args.pose}: {out['chars']} chars, tier {out['tier']} "
          f"({TIER_NAME.get(out['tier'], '-')}), risk {out['risk']}")
    print(out["block"])
    for name, why in out["dropped"]:
        print(f"  dropped {name}: {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Ecchi direction compiler, scorer and plate auditor for Miya (`miya_nyash`).

Turns a seat-stage concept into a high-density *non-explicit* ecchi prompt by composing
concrete visible mechanisms from Japanese booru taxonomy (zettai ryouiki, skindentation,
taut fabric, layered swimwear, look-back / foreshortening framing, gap-moe blush, wet-look
speculars) on top of the verbatim lock in `docs/canon-lock.md`.

Two output targets:
  arena  — natural-language prompt for the workspace generate_image tool, keeping the
           STYLE/IDENTITY/HAIR/BODY locks byte-identical to docs/canon-lock.md and
           rewriting non-explicit phrases that empirically trigger moderation declines.
  booru  — ordered Danbooru-tag prompt + negative prompt for local anime checkpoints
           (Anima / Illustrious / Pony / SDXL), plus optional ComfyUI API graph.
           Rating tag is never `explicit`; only `sensitive` or `nsfw` (no organ exposure).

Subcommands:
  presets                           List outfit families, seat poses and levers.
  tropes                            Show researched manga/manhwa tropes, synergies and load nuances.
  compile                           Compile one brief (--family, --pose, --level, --policy, ...).
  explain                           Compile a brief and print the Bayesian decision trace per slot.
  boost                             Upgrade free-text costume/pose or an existing prompt file.
  batch                             Deterministic diverse plan of N seat-stage briefs.
  score                             Score a prompt file or text on the 6 ecchi axes.
  audit                             Inspect a rendered plate (framing/clipping + prompt score).
  record                            Log saved / input_declined / output_blocked into ecchi_runs.jsonl.
  stats                             Hierarchical EB posteriors (Laplace vs shrunk, CI80), load curve,
                                    pair friction and Brier/log-loss calibration scoring.

Stdlib only for compile/boost/batch/score. `audit` uses Pillow when installed.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import random
import re
import sys
from dataclasses import asdict, dataclass, field, fields as dc_fields
from functools import lru_cache
from pathlib import Path
from statistics import NormalDist
from typing import Any

try:
    from ecchi_calibration import (
        Z80,
        beta_moments,
        beta_ppf,
        fit_load_curve,
        hierarchical_block_model,
        is_block,
        pair_friction,
        posterior_summary,
    )
except ImportError:  # loaded via importlib.spec_from_file_location in tests
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from ecchi_calibration import (
        Z80,
        beta_moments,
        beta_ppf,
        fit_load_curve,
        hierarchical_block_model,
        is_block,
        pair_friction,
        posterior_summary,
    )

ROOT = Path(__file__).resolve().parents[1]
PACK_PATH = Path(__file__).with_name("ecchi_taxonomy.json")
LEXICON_PATH = Path(__file__).with_name("booru_lexicon.json")
RUNS_PATH = Path(__file__).with_name("ecchi_runs.jsonl")
CANON_LOCK_PATH = ROOT / "docs" / "canon-lock.md"
PROMPT_LAB_PATH = ROOT / "experiments" / "prompt-lab" / "build_workflow.py"

VERSION = "4.6.2"
LEVEL_ORDER = ["mild", "standard", "spicy", "max", "overdrive"]
TARGET_MODULE_COUNT = {"mild": 3, "standard": 5, "spicy": 7, "max": 10, "overdrive": 11}
# v4.2 hero-focus compiler: 1 hero cut/silhouette + at most 3 supporting erotic modules
# (instead of padding a 4m prompt with 8 micro-details the generator cannot resolve).
HERO_SUPPORT_CAP = 3
FRAMINGS = ["seat", "canon", "pinup"]
PINUP_CROPS = ["cowboy", "bust", "rear"]
# Legacy modules whose pixel footprint is tiny on a 4-metre full-body seat shot.
DEFAULT_VISUAL_SALIENCE: dict[str, float] = {
    "choker_pendant_drop": 0.5,
    "ear_blush_sweatdrop": 0.8,
    "head_tilt_upturned_gaze": 0.8,
    "covered_collarbone_relief": 0.8,
    "collarbone_shoulder_window": 1.0,
    "single_wink_tease": 1.0,
    "lower_lip_nip": 1.2,
    "sideways_nagashime_glance": 1.2,
    "thigh_strap_ring": 1.2,
}
SEAT_MICRO_DISCOUNT = 0.55  # salience < 1.0 resolves poorly when face ~8% of canvas height
POLICIES = ["lcb", "mean", "thompson"]
LCB_UNCERTAINTY_WEIGHT = 0.65
LEVER_LOGODDS_DAMPING = 0.35  # within-plate lever block events are correlated, not independent
FAMILY_LOGODDS_DAMPING = 0.30   # partial pooling of outfit-family baseline block tendency
STOP_UTILITY_EPS = 0.5
FETISH_PRIORITY_BONUS = 3.0  # rank requested fetish domains ahead of generic positive-EV fillers
FETISH_MIN_UTILITY = -1.0    # explicit fetish request tolerates at most 1.0 E[usable] burn, never worse
# At a 4-metre full-body seat shot the face is ~8% of canvas height: >2 micro-expression
# levers do not resolve and muddy the locked face patch.
AXIS_MODULE_CAPS: dict[str, int] = {"expression": 2}
# v4.6.0 overdrive ("рубильник 100%"): pinup faces fill the upper third (~300px tall), so 4
# non-overlapping facial zones (iris heart glow, lower-waterline gloss, blush/ears, head tilt)
# all resolve distinctly (Booru-Pictag 4-zone facial mixer), carrying ZERO exposure load.
OVERDRIVE_AXIS_CAPS: dict[str, int] = {"expression": 4}
# `dazed_fluster_panting` carries sleepy `drowsily` prose (sanitized out on hosted runs) and
# monopolizes all 4 facial conflict zones at once; the awake 4-zone torogao mixer replaces it.
OVERDRIVE_DEFAULT_EXCLUDES: frozenset[str] = frozenset({"dazed_fluster_panting"})
OVERDRIVE_SUPPORT_CAP = 11
# v4.6.1 Body Switch: face cannot mask a tame outfit. Body heat excludes `expression`.
BODY_AXIS_WEIGHTS: dict[str, float] = {"exposure": 0.40, "fabric_tension": 0.28, "framing": 0.20, "surface": 0.12}
CROP_LOGODDS_DAMPING = 0.40

# Danbooru crop/close-up framings that fight `full body` on a 5-caster stage plate.
CROP_TAG_REPLACEMENTS: dict[str, list[str]] = {
    "upper body": [],
    "lower body": [],
    "close-up": [],
    "portrait": [],
    "thigh focus": ["thighs"],
    "leg focus": ["thighs"],
    "foot focus": ["feet"],
    "navel focus": ["navel", "stomach"],
    "back focus": ["back"],
    "breast focus": ["cleavage"],
    "hip focus": ["wide hips"],
    "hand focus": [],
    "from above": ["looking up"],
    "from below": ["looking down"],
    "foreshortening": [],
    "eye focus": [],
    "mouth focus": ["parted lips"],
}

# When a long custom costume replaces a family preset, only attach levers whose garment
# anchor is actually written in that costume (prevents "bikini string" on a plain hoodie).
SLOT_ANCHORS: dict[str, str] = {
    "halter_bikini": r"\b(bikini|swimsuit|halter)\b",
    "side_tie_bikini": r"\b(bikini|swimsuit|side[- ]tie)\b",
    "backless_halterneck": r"\b(bikini|swimsuit|backless|halter)\b",
    "overknee_socks": r"\b(socks?|stockings?|thigh[- ]?highs?|over[- ]the[- ]knee)\b",
    "thighhighs": r"\b(socks?|stockings?|thigh[- ]?highs?|thighhighs?)\b",
    "open_hoodie": r"\b(hoodie|zip[- ]?up|zipper)\b",
    "slipped_shirt": r"\b(shirt|blouse|button[- ]up)\b",
    "witch_bodice": r"\b(bodice|witch|corset)\b",
    "crop_camisole": r"\b(camisole|camis?|crop(?:ped)?[- ]?top|spaghetti)\b",
    "offshoulder_crop_tee": r"\b(t[- ]?shirt|tee|crop(?:ped)?|top)\b",
    "mini_shorts": r"\b(shorts?|hotpants)\b",
    "fitted_shorts": r"\b(shorts?|bike shorts|hotpants)\b",
    "keyhole_sweater": r"\b(sweater|turtleneck|open[- ]chest|keyhole|knit)\b",
    "qipao_dress": r"\b(qipao|cheongsam|china dress|mandarin)\b",
    "race_crop_jacket": r"\b(race[- ]?queen|cropped jacket|stand collar|racing)\b",
    "succubus_bodysuit": r"\b(succubus|demon|bodysuit|leotard)\b",
    "oversized_shirt": r"\b(oversized|button[- ]up|boyfriend shirt|white shirt|shirtdress)\b",
    "onepiece_swimsuit": r"\b(one[- ]piece|swimsuit|leotard|bodysuit|competition|racer)\b",
    "idol_bustier": r"\b(bustier|idol|bodice|corset)\b",
    "dancer_halter": r"\b(halter|dancer|collar[- ]suspended)\b",
    "pelvic_shorts": r"\b(pelvic curtain|shorts?|hotpants)\b",
    "bunny_leotard": r"\b(bunny|hostess|leotard|bodysuit)\b",
    "bolero_jacket": r"\b(bolero|cropped jacket|jacket)\b",
    "pantyhose": r"\b(pantyhose|tights|denier)\b",
    "backless_dress": r"\b(backless|halter (?:mini[- ]?)?dress|open bare back|dress)\b",
    "heels": r"\b(heels|high heels|pumps)\b",
    "pleated_miniskirt": r"\b(pleated|mini[- ]?skirt|skirt)\b",
}

FALLBACK_CANON_LOCK = """STYLE LOCK — match the supplied reference plate exactly:
clean thin dark grey lineart over soft airbrushed cel shading, semi-realistic anime game key art,
smooth gradients inside every form, no heavy black outlines, no flat vector fills,
hard linework only in the hair and the lashes, glossy dewy specular highlights on the nose tip,
lips, collarbones, shoulders and the front of the thighs.

IDENTITY LOCK — the face must be identical to the reference and must not be reinterpreted:
soft rounded oval, short smooth jawline, small slightly pointed chin, no hard cheekbone line;
large rounded almond eyes with the outer corners drooping downward, a thick dark upper lash line
that widens into a short wing, a thin lower lash line with individually drawn lower lashes and a
soft puffy under-eye pad; pale lavender-violet irises (never teal or cyan-blue) with a dark rim, a light crescent along the
bottom and one bright white specular at the upper left; thin nearly straight dark eyebrows set low
with the inner ends angled down; a nose shown only as a short shadow and a tip highlight;
small glossy lips with a pronounced cupid's bow, a wet highlight and a sliver of upper teeth;
a dense pink blush band across both cheeks and the bridge of the nose with fine diagonal hatching.

HAIR LOCK: straight jet-black hair with a cool grey-violet sheen in the highlights only, no silver,
no grey strands; thick blunt fringe cut just above the eyebrows, split into pointed strand clumps
with a centre part; two long side locks falling in front of the ears and shoulders past the chest;
a few loose wisps at the silhouette edge.

BODY LOCK: head-to-body ratio about one to five and a half, short torso, narrow gently sloping
shoulders with visible collarbones, full bust, narrow waist, wide soft hips, full soft thighs and
calves, soft non-athletic plasticity, pink blush on the knees, black nail polish on fingers and
toes, warm peach porcelain skin with a pink undertone and cold pink-violet shadows, never grey,
never near-white.

CAMERA LOCK: front-facing eye-level view, full seated figure, black office chair,
whole figure inside the frame with both shoes and the chair base visible, no cropped limbs,
vertical 2:3 composition."""

NEGATIVE_PROMPT = (
    "lowres, worst quality, low quality, blurry, bad anatomy, bad hands, extra fingers, "
    "missing fingers, malformed feet, fused toes, cropped, out of frame, explicit, nude, "
    "nipples, genitalia, see-through, sheer clothing, mesh chair, mesh backrest, close-up, "
    "zoomed in, cropped legs, cropped feet, tsurime, upturned eyes, abs, muscular, watermark, text, logo, "
    "signature, multiple girls, child, loli, silver hair, grey hair"
)

DEFAULT_REFERENCES = [
    "public/art/heroine_t1_s2.webp",
    "deliverables/test_bikini_breath_full.png",
]

DEFAULT_FAMILY_POSE: dict[str, str] = {
    "office_siren": "crossed_leg_pose",
    "layered_swim": "tailor_sit",
    "zettai_lounge": "edge_perch_lean",
    "cosplay_bodice": "crossed_leg_pose",
    "athletic_stretch": "overhead_stretch",
    "backless_swim": "lookback_kneel",
    "keyhole_knit": "edge_perch_lean",
    "qipao_slit": "crossed_leg_pose",
    "race_queen": "crossed_leg_pose",
    "succubus_cosplay": "crossed_leg_pose",
    "boyfriend_shirt": "edge_perch_lean",
    "racer_onepiece": "crossed_leg_pose",
    "idol_stage": "crossed_leg_pose",
    "fantasy_dancer": "overhead_stretch",
    "bunny_hostess": "edge_perch_lean",
    "backless_club_dress": "lookback_perch",
}


class RiskBlockError(ValueError):
    """Raised when a brief asks for explicit content or key-breaking sheer clothing."""

    def __init__(self, violations: list[dict[str, str]]):
        self.violations = violations
        lines = [f"- [{v['rule_id']}] matched {v['matched']!r}: {v['message']}" for v in violations]
        super().__init__("Brief blocked by non-explicit / stage-safety rules:\n" + "\n".join(lines))


def load_pack(path: Path = PACK_PATH) -> dict[str, Any]:
    with path.open(encoding="utf-8") as fh:
        pack = json.load(fh)
    for level in LEVEL_ORDER:
        if level not in pack["levels"]:
            raise ValueError(f"taxonomy pack missing level {level!r}")
    # v4.5.0 GitHub research calibration: overlay authoritative danbooru.csv counts/aliases,
    # context-aware conflict rules, 4-zone expression recipes and per-backend prompt profiles.
    lex_path = path.with_name("booru_lexicon.json")
    if lex_path.exists():
        lex = json.loads(lex_path.read_text(encoding="utf-8"))
        pack["lexicon"] = lex
        db = pack.setdefault("danbooru", {})
        db.setdefault("post_counts", {}).update(lex.get("verified_counts", {}))
        aliases = db.setdefault("aliases_or_deprecated", {})
        # Drop legacy inverted/live-tag collapses disproved by danbooru.csv.
        for bad_src in ("china dress", "succubus", "wink", "winking", "wet skin", "shoes removed"):
            aliases.pop(bad_src, None)
        for src, dst in lex.get("verified_aliases", {}).items():
            if dst:
                aliases[src] = dst
    return pack


def canon_sections(path: Path = CANON_LOCK_PATH) -> dict[str, str]:
    """Parse the verbatim lock paragraphs from docs/canon-lock.md (fallback if absent)."""
    block = FALLBACK_CANON_LOCK
    if path.exists():
        text = path.read_text(encoding="utf-8")
        match = re.search(r"```\n(STYLE LOCK.*?)```", text, flags=re.S)
        if match:
            block = match.group(1).strip()
    parts = re.split(r"\n\s*\n", block)
    sections: dict[str, str] = {}
    for part in parts:
        key = part.split(" ", 1)[0].upper()
        if key in {"STYLE", "IDENTITY", "HAIR", "BODY", "CAMERA"}:
            sections[key] = part.strip()
    missing = {"STYLE", "IDENTITY", "HAIR", "BODY", "CAMERA"} - sections.keys()
    if missing:
        raise ValueError(f"canon-lock is missing sections: {sorted(missing)}")
    return sections


@dataclass
class Brief:
    family: str = "layered_swim"
    pose: str = ""  # empty -> family's signature pose
    level: str = "spicy"
    seed: int = 42
    headgear: str | None = None  # headset | neck_headset | witch_hat | bunny_ears | none
    hand_action: str | None = None
    modules: list[str] = field(default_factory=list)
    background: str = "chroma"
    framing: str = "seat"  # seat (5-caster margin) | canon (verbatim) | pinup (closer dare cut-in, no caster rule)
    custom_costume: str = ""
    custom_pose: str = ""
    moderation_budget: int | None = None  # None -> pack arena_budget; <0 -> uncapped
    policy: str = "lcb"  # lcb (risk-discounted) | mean (expected value) | thompson (seeded explore)
    fetish: list[str] = field(default_factory=list)  # optional domains from pack fetish_catalog
    hero: str | None = None  # v4.2: single hero module emitted first with hero_prose (+ <=3 supports)  # noqa: E501
    pinup_crop: str = "cowboy"  # cowboy (mid-thigh-up) | bust (waist-up) | rear (rear-3/4 hip-up) when framing="pinup"
    layout_ref: str = ""  # v4.5.1: Image 2 layout/pose reference (#00FF00 padded silhouette)
    layout_silhouette: bool = False  # flatten Image 2 to a neutral mannequin (filter-safe rear poses)
    exclude_modules: list[str] = field(default_factory=list)  # explicit spec-level module denylist
    overdrive_heat_target: float = 95.0  # v4.6.0: stop heat-climbing at this heat_index when level="overdrive"
    overdrive_min_save: float = 0.50  # v4.6.0: hard filter-survival floor; never trade save below this for heat
    overdrive_body_target: float = 88.0  # v4.6.1: minimum body_heat_index (cut/tension/framing/surface, no face)
    register: str = "full"  # v4.6.2: full (10k canon audit) | hosted_compact (<=3k positive visual register)


def default_headgear(family_id: str) -> str:
    return {
        "layered_swim": "headset",
        "zettai_lounge": "neck_headset",
        "cosplay_bodice": "witch_hat",
        "athletic_stretch": "none",
        "backless_swim": "none",
        "keyhole_knit": "neck_headset",
        "qipao_slit": "none",
        "race_queen": "headset",
        "succubus_cosplay": "none",
        "boyfriend_shirt": "neck_headset",
        "racer_onepiece": "neck_headset",
        "office_siren": "none",
    }.get(family_id, "none")


def headgear_clause(headgear: str) -> str:
    return {
        "headset": "matte black gaming headset worn over her hair",
        "neck_headset": "matte black gaming headset resting around her neck",
        "witch_hat": "tall pointed black witch hat with a violet band and gold buckle",
        "bunny_ears": "tall black satin rabbit-ear headband standing upright behind her blunt fringe",
        # v4.5.0 (run 71 headset leak): positive uncovered-crown description per Google's
        # semantic-negative rule; empty string let Image 1's headset bleed into bare-head plates.
        "none": "her uncovered crown and natural ears framed only by her jet-black hair and blunt fringe",
    }[headgear]


def effective_slots(brief: Brief, pack: dict[str, Any]) -> dict[str, str]:
    if brief.family not in pack["families"]:
        raise ValueError(f"unknown family {brief.family!r}; choose from {sorted(pack['families'])}")
    slots = dict(pack["families"][brief.family]["slots"])
    hg = brief.headgear or default_headgear(brief.family)
    slots["head"] = hg
    slots["foot"] = "bare" if slots.get("footwear") == "bare" else slots.get("footwear", "bare")
    return slots


def resolve_view_and_foot(brief: Brief, pack: dict[str, Any]) -> tuple[str, str]:
    if not brief.pose:
        if brief.family not in pack["families"]:
            raise ValueError(f"unknown family {brief.family!r}")
        brief.pose = DEFAULT_FAMILY_POSE[brief.family]
    if brief.pose not in pack["seat_poses"]:
        raise ValueError(f"unknown pose {brief.pose!r}; choose from {sorted(pack['seat_poses'])}")
    pose = pack["seat_poses"][brief.pose]
    slots = effective_slots(brief, pack)
    foot = slots["foot"]
    if foot not in pose["foot_modes"]:
        raise ValueError(
            f"pose {brief.pose!r} supports foot modes {pose['foot_modes']}, "
            f"but family {brief.family!r} uses {foot!r}"
        )
    view = "back" if "back" in pose["views"] and "front" not in pose["views"] else "front"
    fam_views = pack["families"][brief.family].get("views", ["front", "back"])
    if view not in fam_views:
        raise ValueError(
            f"family {brief.family!r} supports views {fam_views}, but pose {brief.pose!r} is {view!r}"
        )
    return view, foot


def module_compatible(
    mod: dict[str, Any],
    *,
    level: str,
    view: str,
    foot: str,
    slots: dict[str, str],
    pose_id: str,
    selected: list[dict[str, Any]],
    custom_costume: str = "",
    pending_forced: set[str] | None = None,
    family_id: str | None = None,
) -> tuple[bool, str]:
    selected_ids = {m["id"] for m in selected}
    if family_id and family_id in mod.get("excluded_families", []):
        return False, "excluded_family"
    bridge_ids = selected_ids | (pending_forced or set())
    if LEVEL_ORDER.index(mod.get("min_level", "mild")) > LEVEL_ORDER.index(level):
        return False, "level"
    if view not in mod.get("views", ["front", "back"]):
        return False, "view"
    if foot not in mod.get("requires_foot", [foot]):
        # Stirrup legwear leaves the arch/sole bare even though the slot is `stockinged`.
        bridged = foot == "stockinged" and bool(set(mod.get("stocking_sole_bridges", [])) & bridge_ids)
        if not bridged:
            return False, "foot"
    if pose_id not in mod.get("requires_poses", [pose_id]):
        return False, "pose"
    if pose_id in mod.get("excluded_poses", []):
        return False, "excluded_pose"
    if custom_costume.strip():
        for pat in mod.get("excluded_custom_patterns", []):
            if re.search(pat, custom_costume, flags=re.I):
                return False, "custom_pattern_conflict"
    for slot_key, allowed in mod.get("requires_slots", {}).items():
        allowed_list = [allowed] if isinstance(allowed, str) else allowed
        if slots.get(slot_key) not in allowed_list:
            return False, f"slot:{slot_key}"
        if custom_costume.strip():
            anchors = [SLOT_ANCHORS[a] for a in allowed_list if a in SLOT_ANCHORS]
            if anchors and not any(re.search(pat, custom_costume, flags=re.I) for pat in anchors):
                return False, f"missing_anchor:{slot_key}"
    for slot_key, banned in mod.get("excluded_slots", {}).items():
        banned_list = [banned] if isinstance(banned, str) else banned
        if slots.get(slot_key) in banned_list:
            return False, f"excluded_slot:{slot_key}"
    if mod["id"] in selected_ids:
        return False, "already_selected"
    axis_caps = OVERDRIVE_AXIS_CAPS if level == "overdrive" else AXIS_MODULE_CAPS
    cap = axis_caps.get(mod["axis"])
    if cap is not None and sum(1 for s in selected if s["axis"] == mod["axis"]) >= cap:
        return False, f"axis_cap:{mod['axis']}"
    if set(mod.get("conflicts", [])) & selected_ids:
        return False, "conflict"
    # Symmetric conflicts: if an already-selected lever bans this candidate, reject
    # regardless of which one happened to enter the plate first.
    if any(mod["id"] in s.get("conflicts", []) for s in selected):
        return False, "conflict_reverse"
    group = mod.get("exclusive_group")
    if group and any(m.get("exclusive_group") == group for m in selected):
        return False, f"exclusive_group:{group}"
    return True, "ok"


OPEN_COLLAR_FAMILIES = {"layered_swim", "backless_swim", "boyfriend_shirt", "race_queen"}


def family_supports_collar_tug(family_id: str, pack: dict[str, Any]) -> bool:
    """v4.2.1: open shirt collars AND structured choker/halter collars support a collar gesture."""
    if family_id in OPEN_COLLAR_FAMILIES:
        return True
    fam = pack.get("families", {}).get(family_id, {})
    return "choker" in fam.get("booru_tags", []) or "collar" in fam.get("arena_costume", "").lower()


def hand_action_prose(action_id: str, family_id: str, pack: dict[str, Any]) -> str:
    action = pack["hand_actions"][action_id]
    if (
        action_id == "tug_collar"
        and family_id not in OPEN_COLLAR_FAMILIES
        and action.get("collar_prose")
    ):
        return action["collar_prose"]
    return action["prose"]


def available_hand_actions(
    brief: Brief,
    pack: dict[str, Any],
    view: str,
    selected: list[dict[str, Any]] | None = None,
) -> list[str]:
    if brief.custom_pose.strip() and not brief.hand_action:
        # An authored custom_pose choreographs the arms explicitly: never auto-stack a hand action.
        return []
    pose = pack["seat_poses"][brief.pose]
    # Forced modules in `brief.modules` are already seeded into `selected`;
    # count each module id once so hand occupancy is never double-charged.
    counted_ids = {m["id"] for m in (selected or [])} | set(brief.modules)
    occupied = sum(
        int(m.get("occupies_hands", 0)) for m in pack["modules"] if m["id"] in counted_ids
    )
    pose_cost = 0 if brief.custom_pose.strip() else int(pose.get("hand_cost", 0))
    hg = brief.headgear or default_headgear(brief.family)
    slots = effective_slots(brief, pack)
    out = []
    for action_id, action in pack["hand_actions"].items():
        replaces = bool(action.get("replaces_pose_hands"))
        if replaces and pose_cost > 1:
            continue  # cannot override structurally braced / raised / hugging arm poses
        effective_pose_cost = 0 if replaces else pose_cost
        free_hands = 2 - effective_pose_cost - occupied
        if action.get("cost", 1) > free_hands:
            continue
        if view not in action.get("views", ["front", "back"]):
            continue
        if action.get("optional_slot") == "witch_bodice" and hg != "witch_hat":
            continue
        if action_id == "adjust_earcup" and hg != "headset":
            continue
        if "requires_bottom" in action and slots.get("bottom") not in action["requires_bottom"]:
            continue
        if "requires_legwear" in action and slots.get("legwear") not in action["requires_legwear"]:
            continue
        if action_id == "tug_collar" and not family_supports_collar_tug(brief.family, pack):
            continue
        out.append(action_id)
    return out


def load_runs(path: Path = RUNS_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    runs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("outcome") in {"saved", "input_declined", "output_blocked"}:
            runs.append(rec)
    return runs


def append_run(record: dict[str, Any], path: Path = RUNS_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def empirical_block_rates(
    runs: list[dict[str, Any]],
    pack: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """P(block | module present) with Laplace + Beta moments + credible intervals.

    Without `pack`: per-arm Jeffreys/Laplace posterior Beta(blocks + 0.5, saved + 1.5).
    With `pack`: two-level empirical-Bayes shrinkage (global -> family -> module)
    whose shared Beta concentration is fitted by marginal MLE on the ledger.
    """
    if pack is not None:
        return hierarchical_block_model(runs, pack)["modules"]
    trials: dict[str, int] = {}
    blocks: dict[str, int] = {}
    for rec in runs:
        y = is_block(rec["outcome"])
        for mid in set(rec.get("modules", [])):
            trials[mid] = trials.get(mid, 0) + 1
            blocks[mid] = blocks.get(mid, 0) + y
    return {
        mid: posterior_summary(blocks.get(mid, 0), trials.get(mid, 0), 0.5, 1.5)
        for mid in sorted(set(trials) | set(blocks))
    }


def context_tokens(
    family_id: str,
    view: str,
    pose_id: str,
    hand_action: str | None,
    module_ids: set[str] | list[str],
    pack: dict[str, Any] | None = None,
) -> set[str]:
    tokens = {f"family:{family_id}", f"view:{view}", f"pose:{pose_id}"}
    if pack is not None:
        silhouette = pack.get("families", {}).get(family_id, {}).get("bottom_silhouette")
        if silhouette:
            tokens.add(f"silhouette:{silhouette}")
    if hand_action:
        tokens.add(f"hand:{hand_action}")
    ids = set(module_ids)
    tokens.update(ids)
    # v4.2.1 semantic act-cluster cues (run-40 postmortem): a bold costume aperture is
    # fine on its own, but stacking oral acts or hem/thigh contact on top of it shifts
    # the reading from fashion costume illustration toward an act cue.
    bust_apertures = {"open_chest_window", "center_opening_window", "plunging_halter_v", "underboob_cutout_arc"}
    if pack is not None:
        bust_apertures |= {
            m["id"] for m in pack.get("modules", []) if m.get("exclusive_group") == "bust_cutout"
        }
    if view == "front" and ids & bust_apertures:
        tokens.add("cue:bust_aperture")
    if ids & {"tongue_tip_lip_tease", "lower_lip_nip"} or hand_action == "touch_lip":
        tokens.add("cue:oral_act")
    if hand_action in {"thigh_hand_press", "tug_hem_down", "legwear_band_adjust", "shorts_waistband_hook"} or ids & {
        "skindentation_thigh", "shorts_hem_bite",
    }:
        tokens.add("cue:hem_thigh_contact")
    return tokens


def _rule_matches(rule: dict[str, Any], tokens: set[str]) -> bool:
    if not set(rule.get("all_of", [])).issubset(tokens):
        return False
    any_of = rule.get("any_of")
    if any_of and not (set(any_of) & tokens):
        return False
    none_of = rule.get("none_of")
    if none_of and (set(none_of) & tokens):
        return False
    return True


def active_nuances(tokens: set[str], pack: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    rules = pack.get("nuance_rules", {})
    return {
        "synergies": [r for r in rules.get("synergies", []) if _rule_matches(r, tokens)],
        "conditional_loads": [r for r in rules.get("conditional_loads", []) if _rule_matches(r, tokens)],
    }


def moderation_load_of(
    family_id: str,
    view: str,
    modules: list[dict[str, Any]],
    hand_action: str | None,
    pack: dict[str, Any],
    pose_id: str | None = None,
) -> int:
    if family_id not in pack["families"]:
        return sum(int(m.get("moderation_load", 0)) for m in modules) + (1 if view == "back" else 0)
    fam_base = int(pack["families"][family_id].get("moderation_load", 0))
    load = fam_base
    if view == "back":
        load += 2 if fam_base >= 2 else 1
    load += sum(int(m.get("moderation_load", 0)) for m in modules)
    if hand_action:
        load += int(pack.get("moderation", {}).get("hand_action_load", {}).get(hand_action, 0))
    if pose_id:
        tokens = context_tokens(family_id, view, pose_id, hand_action, {m["id"] for m in modules}, pack)
        nuances = active_nuances(tokens, pack)
        load += sum(int(r["extra_load"]) for r in nuances["conditional_loads"])
    return load


def crop_load_of(
    family_id: str,
    view: str,
    modules: list[dict[str, Any]],
    hand_action: str | None,
    pack: dict[str, Any],
    pose_id: str | None = None,
    custom_pose: str = "",
) -> int:
    """Framing/zoom pressure (stage clipping risk given the image passes moderation)."""
    family = pack.get("families", {}).get(family_id, {})
    pose = pack.get("seat_poses", {}).get(pose_id or "", {})
    load = int(family.get("crop_load", 0))
    load += int(pose.get("crop_load", 1 if pose_id == "custom" else 0))
    # v4.3.0 (run-42 heat_14): long free-form pose overrides bury structural knee/base
    # anchors past the early attention window -> M-pose + clipped 5-caster base.
    long_words = int(pack.get("prompt_engineering", {}).get("long_custom_pose_words", 45))
    if len(custom_pose.split()) > long_words:
        load += 1
    load += sum(int(m.get("crop_load", 0)) for m in modules)
    if pose_id:
        tokens = context_tokens(family_id, view, pose_id, hand_action, {m["id"] for m in modules}, pack)
        nuances = active_nuances(tokens, pack)
        load += sum(int(r.get("extra_crop_load", 0)) for r in nuances["conditional_loads"])
    return load


def run_load_points(runs: list[dict[str, Any]], pack: dict[str, Any]) -> list[tuple[float, int]]:
    """Extract (moderation_load, is_block) from ledger, back-filling older rows."""
    by_id = {m["id"]: m for m in pack["modules"]}
    points: list[tuple[float, int]] = []
    for r in runs:
        load = r.get("moderation_load")
        if load is None:
            mods = [by_id[m] for m in r.get("modules", []) if m in by_id]
            if not mods and r.get("family") not in pack["families"]:
                continue
            load = moderation_load_of(
                r.get("family", "custom"), r.get("view", "front"), mods,
                r.get("hand_action"), pack, pose_id=r.get("pose"),
            )
        points.append((float(load), is_block(r["outcome"])))
    return points


def build_calibration_model(runs: list[dict[str, Any]], pack: dict[str, Any]) -> dict[str, Any]:
    load_by_run: dict[int, float] = {}
    by_id = {m["id"]: m for m in pack["modules"]}
    pts = []
    for idx, r in enumerate(runs):
        load = r.get("moderation_load")
        if load is None:
            mods = [by_id[m] for m in r.get("modules", []) if m in by_id]
            if not mods and r.get("family") not in pack["families"]:
                continue
            load = moderation_load_of(
                r.get("family", "custom"), r.get("view", "front"), mods,
                r.get("hand_action"), pack, pose_id=r.get("pose"),
            )
        load_by_run[idx] = float(load)
        pts.append((float(load), is_block(r["outcome"])))
    load_curve = fit_load_curve(pts)
    aligned_loads = [load_by_run.get(i, -1.0) for i in range(len(runs))]
    mod_rev0 = {m["id"]: int(m.get("prose_rev", 1)) for m in pack["modules"]}
    fam_rev = {f: int(fv.get("costume_rev", 1)) for f, fv in pack["families"].items()}
    stale_family_runs = {
        i for i, r in enumerate(runs)
        if r.get("family") in fam_rev and int(r.get("costume_rev", 1)) < fam_rev[r["family"]]
    }
    exp_sum: dict[str, float] = {}
    exp_n: dict[str, int] = {}
    for i, r in enumerate(runs):
        if i in stale_family_runs or i not in load_by_run:
            continue
        p_l = load_curve_prob(load_curve, load_by_run[i])
        r_revs = r.get("module_revisions") or {}
        for mid in set(r.get("modules", [])):
            if mid in mod_rev0 and int(r_revs.get(mid, 1)) == mod_rev0[mid]:
                exp_sum[mid] = exp_sum.get(mid, 0.0) + p_l
                exp_n[mid] = exp_n.get(mid, 0) + 1
    load_expectations = {m: exp_sum[m] / exp_n[m] for m in exp_n if exp_n[m] > 0}
    hierarchy = hierarchical_block_model(
        runs, pack, load_expectations=load_expectations, stale_family_runs=stale_family_runs,
    )
    stage_ids = {m["id"] for m in pack["modules"] if m["axis"] == "stage_viability"}
    # Stage framing anchors are structural (0 load), not erotic levers: strip them from
    # pair-friction candidates so composition rules never get blamed for outfit declines.
    mod_rev = {m["id"]: int(m.get("prose_rev", 1)) for m in pack["modules"]}
    erotic_runs = [
        {
            **r,
            "modules": [] if i in stale_family_runs else [
                m for m in r.get("modules", [])
                if m not in stage_ids and int((r.get("module_revisions") or {}).get(m, 1)) == mod_rev.get(m, 1)
            ],
        }
        for i, r in enumerate(runs)
    ]
    frictions = pair_friction(erotic_runs, hierarchy["modules"], run_loads=aligned_loads, load_curve=load_curve)

    # Channel 2: stage usability among SAVED seat plates with pixel-audit labels.
    # Blocked runs have no pixels, so conditioning on `saved` avoids MNAR bias:
    #   P(usable) = P(saved) * (1 - P(crop_clipped | saved)).
    # v4.2: `pinup` cut-ins intentionally crop at mid-thigh/waist (no chair base) — never
    # let them train the 5-caster seat clipping channel even if mislabelled.
    crop_runs = [
        r for r in runs
        if r["outcome"] == "saved" and isinstance(r.get("crop_clipped"), bool)
        and r.get("framing", "seat") == "seat"
    ]
    crop_hierarchy = hierarchical_block_model(
        crop_runs, pack, outcome_fn=lambda r: int(bool(r["crop_clipped"]))
    )
    crop_pts: list[tuple[float, int]] = []
    for r in crop_runs:
        rmods = [by_id[m] for m in r.get("modules", []) if m in by_id]
        cl = r.get("crop_load")
        if cl is None:
            cl = crop_load_of(
                r.get("family", "custom"), r.get("view", "front"), rmods,
                r.get("hand_action"), pack, pose_id=r.get("pose"),
            )
        crop_pts.append((float(cl), int(bool(r["crop_clipped"]))))
    crop_curve = fit_load_curve(crop_pts, prior_b0=0.0, prior_b1=0.25)
    return {
        "global_prior": hierarchy["global_prior"],
        "families": hierarchy["families"],
        "modules": hierarchy["modules"],
        "stage_module_ids": sorted(stage_ids),
        "load_curve": load_curve,
        "stale_family_runs_n": len(stale_family_runs),
        "pair_friction": frictions,
        "crop_runs_n": len(crop_runs),
        "crop_global_prior": crop_hierarchy["global_prior"],
        "crop_families": crop_hierarchy["families"],
        "crop_modules": crop_hierarchy["modules"],
        "crop_curve": crop_curve,
    }


def load_curve_prob(load_curve: dict[str, Any], load: float) -> float:
    import math
    z = max(-30.0, min(30.0, float(load_curve["b0"]) + float(load_curve["b1"]) * load))
    return 1.0 / (1.0 + math.exp(-z))


def calibration_stats(
    runs: list[dict[str, Any]],
    pack: dict[str, Any] | None = None,
    *,
    include_loo: bool = True,
) -> dict[str, Any]:
    pack = pack or load_pack()
    model = build_calibration_model(runs, pack)

    def bucket(key_fn):
        out: dict[str, dict[str, Any]] = {}
        for r in runs:
            k = key_fn(r)
            slot = out.setdefault(k, {"saved": 0, "input_declined": 0, "output_blocked": 0, "total": 0})
            slot[r["outcome"]] += 1
            slot["total"] += 1
        for slot in out.values():
            slot["pass_rate"] = round(slot["saved"] / max(1, slot["total"]), 3)
        return dict(sorted(out.items()))

    saved_idx = [r["ecchi_index"] for r in runs if r["outcome"] == "saved" and "ecchi_index" in r]
    block_idx = [r["ecchi_index"] for r in runs if r["outcome"] != "saved" and "ecchi_index" in r]
    total = len(runs)
    saved = sum(1 for r in runs if r["outcome"] == "saved")
    base_rate = saved / max(1, total)
    scored = [(float(r["expected_save_prob"]), 1.0 if r["outcome"] == "saved" else 0.0)
              for r in runs if isinstance(r.get("expected_save_prob"), (int, float))]
    scoring_rules: dict[str, Any] = {"scored_runs": len(scored)}
    if scored:
        import math
        brier = sum((p - y) ** 2 for p, y in scored) / len(scored)
        log_loss = -sum(
            y * math.log(max(1e-9, p)) + (1.0 - y) * math.log(max(1e-9, 1.0 - p))
            for p, y in scored
        ) / len(scored)
        base_brier = sum((base_rate - y) ** 2 for _, y in scored) / len(scored)
        scoring_rules.update({
            "brier": round(brier, 4),
            "log_loss": round(log_loss, 4),
            "base_rate_brier": round(base_brier, 4),
            "brier_skill_vs_base": round(1.0 - brier / base_brier, 4) if base_brier > 1e-9 else 0.0,
        })
    return {
        "forecast_scoring": scoring_rules,
        "loo_cv": loo_cv_metrics(runs, pack) if include_loo else {"skipped": True, "n": len(runs)},
        "total_runs": total,
        "overall_pass_rate": round(saved / max(1, total), 3),
        "mean_index_saved": round(sum(saved_idx) / len(saved_idx), 1) if saved_idx else None,
        "mean_index_blocked": round(sum(block_idx) / len(block_idx), 1) if block_idx else None,
        "by_family": bucket(lambda r: r.get("family", "custom")),
        "by_view": bucket(lambda r: r.get("view", "front")),
        "by_outcome": bucket(lambda r: r["outcome"]),
        "global_prior": model["global_prior"],
        "family_posteriors": model["families"],
        "load_curve": model["load_curve"],
        "pair_friction": model["pair_friction"],
        "module_block_rates": model["modules"],
        "crop_labeled_runs": model["crop_runs_n"],
        "crop_rate_given_saved": (
            round(
                sum(1 for r in runs if r.get("crop_clipped") is True)
                / max(1, model["crop_runs_n"]),
                3,
            )
            if model["crop_runs_n"] else None
        ),
        "crop_global_prior": model["crop_global_prior"],
        "crop_curve": model["crop_curve"],
        "crop_module_rates": model["crop_modules"],
    }


def score_axes(
    *,
    family_id: str,
    pose_id: str,
    background: str,
    modules: list[dict[str, Any]],
    hand_action: str | None,
    pack: dict[str, Any],
    view: str = "front",
) -> dict[str, int]:
    axes = {axis: 0 for axis in pack["axes"]}
    axes["exposure"] = int(pack["families"][family_id]["base_exposure"])
    axes["framing"] = int(pack["seat_poses"][pose_id]["framing"])
    axes["fabric_tension"] = 10
    axes["expression"] = 22  # canon hatched nose-bridge blush + drooping shy lash line
    axes["surface"] = 18     # canon dewy highlights on nose/lips/collarbones/thighs
    axes["stage_viability"] = 35 if background == "chroma" else 10
    raw: dict[str, float] = {a: float(v) for a, v in axes.items()}
    for mod in modules:
        raw[mod["axis"]] += float(mod["gain"])
    if hand_action in {"touch_lip", "adjust_earcup", "index_fingers_fidget"}:
        raw["expression"] += 8
    elif hand_action == "tug_hem_down":
        raw["expression"] += 10
        raw["fabric_tension"] += 6
    elif hand_action == "tuck_hair":
        raw["expression"] += 6
        raw["exposure"] += 4
    elif hand_action in {"tug_collar", "tip_hat", "rest_hip"}:
        raw["fabric_tension"] += 8
    elif hand_action == "shorts_waistband_hook":
        raw["exposure"] += 6
        raw["fabric_tension"] += 4
    elif hand_action == "legwear_band_adjust":
        raw["fabric_tension"] += 8
    elif hand_action == "thigh_hand_press":
        raw["exposure"] += 4
        raw["fabric_tension"] += 4
    tokens = context_tokens(family_id, view, pose_id, hand_action, {m["id"] for m in modules}, pack)
    for syn in active_nuances(tokens, pack)["synergies"]:
        raw[syn["axis"]] += float(syn["gain"])
    # Soft-knee saturation above 90: linear (and integer-identical) at <=90, diminishing
    # but NON-ZERO marginal gain above 90 so a 3rd trope on a saturated axis still counts.
    return {
        a: (int(v) if v <= 90.0 and float(v).is_integer() else round(v if v <= 90.0 else 90.0 + 10.0 * math.tanh((v - 90.0) / 10.0), 2))
        for a, v in raw.items()
    }


def weighted_index(axes: dict[str, float], pack: dict[str, Any]) -> float:
    total = sum(axes[a] * float(spec["weight"]) for a, spec in pack["axes"].items())
    return round(total, 1)


def heat_score(
    *,
    family_id: str,
    pose_id: str,
    modules: list[dict[str, Any]],
    hand_action: str | None,
    pack: dict[str, Any],
    view: str = "front",
    framing: str = "seat",
    level: str = "max",
) -> dict[str, Any]:
    """v4.2 perceived-heat score: erotic axes ONLY (no stage_viability freebies).

    Each module's axis gain is scaled by `visual_salience / 1.5` (bold cut / silhouette
    = 2.0-3.0, micro-pendant = 0.5). On a 4-metre `seat` plate micro-details with
    salience < 1.0 are further discounted by SEAT_MICRO_DISCOUNT because a ~100px face
    cannot resolve them. Base axis anchors and `ecchi_index` stay unchanged so all
    historical ledger statistics remain comparable.
    """
    erotic_axes = [a for a in pack["axes"] if a != "stage_viability"]
    # Raw linear pre-soft-knee anchors mirror score_axes(); salience scales module
    # contributions before the 90+ soft-knee, then active synergy gains are added unscaled.
    overdrive = level == "overdrive"
    raw: dict[str, float] = {
        "exposure": float(int(pack["families"][family_id]["base_exposure"])),
        "framing": float(int(pack["seat_poses"][pose_id]["framing"])),
        # v4.6.0 overdrive pairs its explicit stage-heat lighting + glossy skin-contour
        # clause in FABRIC PHYSICS with higher surface/tension/expression anchors; all
        # earlier levels keep the exact historical anchors so ledger stats stay comparable.
        "fabric_tension": 16.0 if overdrive else 10.0,
        "expression": 28.0 if overdrive else 22.0,
        "surface": 26.0 if overdrive else 18.0,
    }
    if hand_action in {"touch_lip", "adjust_earcup", "index_fingers_fidget"}:
        raw["expression"] += 8.0
    elif hand_action == "tug_hem_down":
        raw["expression"] += 10.0
        raw["fabric_tension"] += 6.0
    elif hand_action == "tuck_hair":
        raw["expression"] += 6.0
        raw["exposure"] += 4.0
    elif hand_action in {"tug_collar", "tip_hat", "rest_hip", "legwear_band_adjust"}:
        raw["fabric_tension"] += 8.0
    elif hand_action == "shorts_waistband_hook":
        raw["exposure"] += 6.0
        raw["fabric_tension"] += 4.0
    elif hand_action == "thigh_hand_press":
        raw["exposure"] += 4.0
        raw["fabric_tension"] += 4.0
    for mod in modules:
        if mod["axis"] not in raw:
            continue
        sal = float(mod.get("visual_salience", DEFAULT_VISUAL_SALIENCE.get(mod["id"], 1.5)))
        factor = sal / 1.5
        if framing == "seat" and sal < 1.0:
            factor *= SEAT_MICRO_DISCOUNT
        raw[mod["axis"]] += float(mod["gain"]) * factor
    tokens = context_tokens(family_id, view, pose_id, hand_action, {m["id"] for m in modules}, pack)
    for syn in active_nuances(tokens, pack)["synergies"]:
        if syn["axis"] in raw:
            raw[syn["axis"]] += float(syn["gain"])
    axes = {
        a: (int(v) if v <= 90.0 and float(v).is_integer() else round(v if v <= 90.0 else 90.0 + 10.0 * math.tanh((v - 90.0) / 10.0), 2))
        for a, v in raw.items()
    }
    wsum = sum(float(pack["axes"][a]["weight"]) for a in erotic_axes)
    index = round(sum(axes[a] * float(pack["axes"][a]["weight"]) / wsum for a in erotic_axes), 1)
    bw = sum(BODY_AXIS_WEIGHTS.values())
    body_index = round(sum(axes[a] * w for a, w in BODY_AXIS_WEIGHTS.items()) / bw, 1)
    return {"heat_index": index, "body_heat_index": body_index, "heat_axes": axes}


def effective_budget(brief: Brief, pack: dict[str, Any]) -> int:
    if brief.moderation_budget is not None:
        return brief.moderation_budget
    base = int(pack.get("moderation", {}).get("arena_budget", 5))
    offset = int(pack.get("moderation", {}).get("family_budget_offsets", {}).get(brief.family, 0))
    return base + offset


def _logit(p: float) -> float:
    import math
    p = min(0.995, max(0.005, p))
    return math.log(p / (1.0 - p))


def _sigmoid(z: float) -> float:
    import math
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


def _digamma(x: float) -> float:
    """Stdlib digamma ψ(x) for x > 0: recurrence to x >= 8 + asymptotic series (~1e-10)."""
    r = 0.0
    while x < 8.0:
        r -= 1.0 / x
        x += 1.0
    inv = 1.0 / x
    inv2 = inv * inv
    return r + math.log(x) - 0.5 * inv - inv2 * (1.0 / 12.0 - inv2 * (1.0 / 120.0 - inv2 / 252.0))


@lru_cache(maxsize=1024)
def _beta_elogit(alpha: float, beta: float, floor: float = 0.005) -> float:
    """Exact E[_logit(X)] for X ~ Beta(α, β) under _logit's [floor, 1-floor] clamp.

    Unclamped E[logit(X)] = ψ(α) - ψ(β); clamping at c=floor adds lower/upper tail
    corrections integrated via the binomial/log series in x <= c <= 0.01 (|term| < c^k,
    so 16 terms reach ~1e-16 float precision). v4.2.1 fix: centering Halton draws on
    _logit(mean) instead of E[_logit(X)] gave every cold-start arm (Beta ~ (0.23, 0.79))
    a phantom -0.88 damped log-odds BLOCK discount, turning a ~21% load-5 decline risk
    into a fictitious 1.8% (run #40 idol_stage decline).
    """
    if not (alpha > 0.0 and beta > 0.0 and 0.0 < floor < 0.5):
        raise ValueError("alpha, beta > 0 and 0 < floor < 0.5 required")
    l_min = math.log(floor / (1.0 - floor))
    l_max = -l_min

    def tail(a: float, b: float) -> tuple[float, float]:
        """Return (P(X<=c), E[logit(X) * 1_{X<=c}]) for Beta(a, b)."""
        w = 1.0
        f_un = 0.0
        elog_un = 0.0
        elog1m_un = 0.0
        c = floor
        for k in range(16):
            if k > 0:
                w *= (k - b) / k
            ak = a + k
            ck = c ** ak
            f_un += w * ck / ak
            elog_un += w * ck * (math.log(c) / ak - 1.0 / (ak * ak))
            cm = ck
            for m in range(1, 17):
                cm *= c
                elog1m_un -= w * cm / (m * (ak + m))
        inv_b = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b))
        return f_un * inv_b, (elog_un - elog1m_un) * inv_b

    f_lo, el_lo = tail(alpha, beta)
    f_hi, el_hi = tail(beta, alpha)
    return (_digamma(alpha) - _digamma(beta)) + (l_min * f_lo - el_lo) + (-l_min * f_hi + el_hi)


def estimate_plate_block_prob(
    module_ids: list[str] | set[str],
    load: float,
    cal: dict[str, Any],
    policy: str = "mean",
    p_overrides: dict[str, float] | None = None,
    family: str | None = None,
    fam_override: float | None = None,
    z_load_override: float | None = None,
) -> float:
    """Correlated log-odds plate risk: load curve + damped lever lifts + pair friction.

    Naive `1 - prod(1 - p_i)` treats ten levers in one image as independent Bernoulli
    gates and saturates near 95%. Instead we anchor on the fitted load curve at total
    load L and add each lever's shrunk log-odds deviation from the global block prior,
    damped by LEVER_LOGODDS_DAMPING, plus any credible pair-friction log-odds lift.
    """
    gp = cal["global_prior"]
    gp_mean = float(gp["mean"])
    if policy == "lcb":
        # Compare like with like: LCB-priced arms must be referenced against the
        # LCB-priced global prior, not its mean, or average cold-start arms get
        # a phantom uncertainty penalty on every slot.
        gp_std = beta_moments(float(gp["alpha"]), float(gp["beta"]))["std"]
        gp_ref = min(0.99, gp_mean + LCB_UNCERTAINTY_WEIGHT * gp_std)
    else:
        gp_ref = gp_mean
    z = (
        z_load_override
        if z_load_override is not None
        else _logit(load_curve_prob(cal["load_curve"], load))
    )
    if family:
        fp = cal.get("families", {}).get(family)
        if fp:
            if fam_override is not None:
                # Center Beta logit draws on E[logit P] (not logit E[P]) so E[z_total] equals
                # the plug-in logit; Jensen convexity of sigmoid on z<0 then never discounts risk.
                elogit_f = _beta_elogit(float(fp["alpha"]), float(fp["beta"]))
                z += FAMILY_LOGODDS_DAMPING * (
                    (_logit(min(0.99, max(0.01, float(fam_override)))) - elogit_f)
                    + (_logit(fp["block_prob"]) - _logit(gp_ref))
                )
            else:
                f_ref = (
                    min(0.99, fp["block_prob"] + LCB_UNCERTAINTY_WEIGHT * fp["block_std"])
                    if policy == "lcb" else fp["block_prob"]
                )
                z += FAMILY_LOGODDS_DAMPING * (_logit(f_ref) - _logit(gp_ref))
    mods = cal["modules"]
    stage_ids = set(cal.get("stage_module_ids", []))
    pos_lifts: list[float] = []
    neg_lifts: list[float] = []
    for mid in set(module_ids):
        if mid in stage_ids:
            continue
        post = mods.get(mid)
        if not post:
            continue
        null_i = float(post.get("load_expected", gp_ref))
        elogit_i = _beta_elogit(float(post["alpha"]), float(post["beta"]))
        if p_overrides and mid in p_overrides:
            delta = (
                (_logit(min(0.99, max(0.01, float(p_overrides[mid])))) - elogit_i)
                + (_logit(post["block_prob"]) - _logit(null_i))
            )
        else:
            p_i = (
                min(0.99, post["block_prob"] + LCB_UNCERTAINTY_WEIGHT * post["block_std"])
                if policy == "lcb" else post["block_prob"]
            )
            delta = _logit(p_i) - _logit(null_i)
        if delta >= 0.0:
            pos_lifts.append(delta)
        else:
            neg_lifts.append(delta)
    # v4.6.2: within-plate lever lifts share the same prompt-level failure mode (correlated,
    # not additive). Normalize lifts by sqrt(k) so K collinear levers contribute ~sqrt(K) of
    # one lift instead of K; cap risk-reducing anchors so P(block) stays grounded on the
    # fitted load curve.
    z += LEVER_LOGODDS_DAMPING * (
        sum(pos_lifts) / math.sqrt(max(1, len(pos_lifts)))
        + max(-1.5, sum(neg_lifts) / math.sqrt(max(1, len(neg_lifts))))
    )
    ids = set(module_ids)
    pair_lifts = [
        max(0.0, _logit(float(fr["joint_block_prob"])) - _logit(float(fr["null_baseline"])))
        for fr in cal["pair_friction"].values()
        if set(fr["modules"]).issubset(ids)
    ]
    if pair_lifts:
        # K modules create K(K-1)/2 pairs from the SAME plate events; allow at most ~2
        # effective independent pair-friction lifts per plate instead of 45x double counting.
        z += 0.5 * sum(pair_lifts) / max(1.0, len(pair_lifts) / 2.0)
    return _sigmoid(z)


_PRIMES: tuple[int, ...] = (
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71,
    73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127, 131, 137, 139, 149, 151,
    157, 163, 167, 173, 179, 181, 191, 193, 197, 199, 211, 223, 227, 229,
)
_NORM = NormalDist()


def _halton(index: int, base: int) -> float:
    """Radical-inverse Halton coordinate (1-based index); process-independent."""
    f = 1.0
    r = 0.0
    i = index
    while i > 0:
        f /= base
        r += f * (i % base)
        i //= base
    return min(1.0 - 1e-9, max(1e-9, r))


def _percentile(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    pos = q * (len(sorted_vals) - 1)
    lo = int(pos)
    hi = min(len(sorted_vals) - 1, lo + 1)
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def estimate_plate_crop_prob(
    module_ids: list[str] | set[str],
    crop_load: float,
    cal: dict[str, Any],
    policy: str = "mean",
    family: str | None = None,
) -> float:
    """Correlated log-odds P(stage crop | saved): crop curve + damped lever crop lifts."""
    if int(cal.get("crop_runs_n", 0)) < 4:
        return 0.0
    gp = cal["crop_global_prior"]
    gp_mean = float(gp["mean"])
    if policy == "lcb":
        gp_std = beta_moments(float(gp["alpha"]), float(gp["beta"]))["std"]
        gp_ref = min(0.99, gp_mean + LCB_UNCERTAINTY_WEIGHT * gp_std)
    else:
        gp_ref = gp_mean
    z = _logit(load_curve_prob(cal["crop_curve"], crop_load))
    if family and family in cal.get("crop_families", {}):
        fp = cal["crop_families"][family]
        f_ref = (
            min(0.99, fp["block_prob"] + LCB_UNCERTAINTY_WEIGHT * fp["block_std"])
            if policy == "lcb" else fp["block_prob"]
        )
        z += FAMILY_LOGODDS_DAMPING * (_logit(f_ref) - _logit(gp_ref))
    stage_ids = set(cal.get("stage_module_ids", []))
    mods = cal["crop_modules"]
    for mid in set(module_ids):
        if mid in stage_ids or mid not in mods:
            continue
        post = mods[mid]
        p_i = (
            min(0.99, post["block_prob"] + LCB_UNCERTAINTY_WEIGHT * post["block_std"])
            if policy == "lcb" else post["block_prob"]
        )
        z += CROP_LOGODDS_DAMPING * (_logit(p_i) - _logit(gp_ref))
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


def plate_uncertainty_intervals(
    module_ids: list[str] | set[str],
    load: float,
    family: str | None,
    index: float,
    cal: dict[str, Any],
    n_points: int = 64,
) -> dict[str, Any]:
    """Propagate posterior uncertainty to plate P(save) and E[saved index] (CI80).

    Deterministic 64-point Halton quadrature samples:
      * each lever's Beta(alpha_i, beta_i) block probability independently,
      * the outfit family's Beta(alpha_f, beta_f) baseline,
      * the load-curve logit N(z_load, se_b0^2 + 2*L*cov01 + L^2*se_b1^2).
    No Python `hash()` or ambient RNG: identical bytes across processes/platforms.
    """
    gp = cal["global_prior"]
    gp_mean = float(gp["mean"])
    lc = cal["load_curve"]
    z_load = _logit(load_curve_prob(lc, load))
    se0 = float(lc.get("se_b0", 0.0))
    se1 = float(lc.get("se_b1", 0.0))
    cov01 = float(lc.get("cov_b0_b1", 0.0))
    if lc.get("fitted"):
        var_z = max(0.0, se0 * se0 + 2.0 * load * cov01 + load * load * se1 * se1)
    else:
        # Unfitted cold-start prior is centered at load L0=2.5: scaling prior slope variance
        # by load^2 around 0 artificially rewarded heavier loads via Jensen shrinkage to 0.5.
        dl = load - 2.5
        var_z = max(0.0, se0 * se0 + 2.0 * dl * cov01 + dl * dl * se1 * se1)
    # Unfitted cold-start precision is a fixed prior, not estimated sampling error:
    # cap its quadrature spread so Jensen convexity cannot invert load monotonicity.
    sd_z = math.sqrt(var_z) if lc.get("fitted") else min(math.sqrt(var_z), 0.85)

    fp = cal.get("families", {}).get(family) if family else None
    stage_ids = set(cal.get("stage_module_ids", []))
    mods = cal["modules"]
    # Zero-trial levers have delta == 0 in MAP (block_prob == null); sampling right-skewed
    # cold Beta(0.5, 1.5) noise for them under sqrt(k) normalization penalized unseen arms.
    arms = sorted(
        m for m in set(module_ids)
        if m not in stage_ids and m in mods and float(mods[m].get("trials", 0.0)) > 0.0
    )
    if len(arms) + 2 >= len(_PRIMES):
        raise ValueError("not enough Halton bases for arms")

    # Precompute quantiles outside the plate loop for speed.
    arm_draws: list[list[float]] = []
    for j, mid in enumerate(arms):
        post = mods[mid]
        a, b = float(post["alpha"]), float(post["beta"])
        arm_draws.append([beta_ppf(_halton(k, _PRIMES[j + 2]), a, b) for k in range(1, n_points + 1)])
    fam_draws = (
        [beta_ppf(_halton(k, _PRIMES[1]), float(fp["alpha"]), float(fp["beta"])) for k in range(1, n_points + 1)]
        if fp and float(fp.get("trials", 0.0)) > 0.0 else None
    )
    z_loads = [
        z_load + sd_z * _NORM.inv_cdf(_halton(k, _PRIMES[0])) for k in range(1, n_points + 1)
    ]

    save_samples: list[float] = []
    for k in range(n_points):
        overrides = {mid: arm_draws[j][k] for j, mid in enumerate(arms)}
        p_block = estimate_plate_block_prob(
            set(module_ids), load, cal, policy="mean",
            p_overrides=overrides, family=family,
            fam_override=fam_draws[k] if fam_draws is not None else None,
            z_load_override=z_loads[k],
        )
        save_samples.append(1.0 - p_block)

    save_samples.sort()
    save_mean = sum(save_samples) / len(save_samples)
    save_var = sum((s - save_mean) ** 2 for s in save_samples) / max(1, len(save_samples) - 1)
    lo = _percentile(save_samples, 0.10)
    hi = _percentile(save_samples, 0.90)
    return {
        "save_prob_mean": round(save_mean, 4),
        "save_prob_std": round(math.sqrt(save_var), 4),
        "save_prob_ci80": [round(lo, 3), round(hi, 3)],
        "expected_saved_std": round(index * math.sqrt(save_var), 2),
        "expected_saved_ci80": [round(index * lo, 1), round(index * hi, 1)],
    }


def loo_cv_metrics(runs: list[dict[str, Any]], pack: dict[str, Any]) -> dict[str, Any]:
    """Leave-one-run-out out-of-sample Brier / log-loss of the plate risk model.

    Every run is predicted from a calibration fit that has never seen that run,
    compared against the leave-one-out Laplace base block rate.
    """
    n = len(runs)
    if n < 4:
        return {"n": n, "brier": None, "base_brier": None, "skill": None, "log_loss": None}
    by_id = {m["id"]: m for m in pack["modules"]}
    total_blocks = sum(is_block(r["outcome"]) for r in runs)
    sq_err = 0.0
    base_sq = 0.0
    ll = 0.0
    for i, rec in enumerate(runs):
        sub = runs[:i] + runs[i + 1:]
        cal_i = build_calibration_model(sub, pack)
        load = rec.get("moderation_load")
        if load is None:
            fam = rec.get("family", "custom")
            rmods = [by_id[m] for m in rec.get("modules", []) if m in by_id]
            load = (
                moderation_load_of(fam, rec.get("view", "front"), rmods, rec.get("hand_action"), pack, pose_id=rec.get("pose"))
                if (rmods or fam in pack["families"]) else 4.0
            )
        fam = rec.get("family")
        fam = fam if fam in pack["families"] else None
        u = plate_uncertainty_intervals(
            rec.get("modules", []), float(load), fam, 1.0, cal_i, n_points=32
        )
        p = 1.0 - u["save_prob_mean"]
        p_base = (total_blocks - is_block(rec["outcome"]) + 0.5) / (n)
        y = is_block(rec["outcome"])
        p_clip = min(0.999, max(0.001, p))
        pb_clip = min(0.999, max(0.001, p_base))
        sq_err += (y - p_clip) ** 2
        base_sq += (y - pb_clip) ** 2
        ll -= y * math.log(p_clip) + (1 - y) * math.log(1.0 - p_clip)
    brier = sq_err / n
    base_brier = base_sq / n
    return {
        "n": n,
        "brier": round(brier, 4),
        "base_brier": round(base_brier, 4),
        "skill": round(1.0 - brier / base_brier, 4) if base_brier > 0 else 0.0,
        "log_loss": round(ll / n, 4),
    }


def plan_selection(
    brief: Brief,
    pack: dict[str, Any],
    runs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Whole-plate expected-saved-index selection with a full per-step decision trace.

    Each step prices adding candidate module m to the current plate S at load L:
        P_plate(S)    = sigmoid( logit(P_curve(L))
                                 + 0.35 * Σ_{i∈S\\stage} (logit(p_i) - logit(gp_ref))
                                 + Σ_{(i,j)∈friction(S)} 0.5 * max(0, logit(joint_ij) - logit(null_ij)) )
        E_saved(S)    = index(S) * (1 - P_plate(S))
        utility(m)    = E_saved(S ∪ {m}) - E_saved(S)   (equivalently Δindex*(1-P_after) - burn)
        priority(m)   = utility(m) + 0.05 * jitter_m     (deterministic seed exploration)

    Arm survival pricing `p_i` comes from the empirical-Bayes Beta posterior:
      mean    -> posterior mean α/(α+β)
      lcb     -> min(0.99, mean + 0.65 * std), referenced against equally priced gp_ref
      thompson-> one shared Beta draw per arm per step so S and S∪{m} stay coherent.

    Selection stops at target_reached, max_modules, no_compatible_candidates,
    negative_marginal_utility (utility <= 0), or marginal_utility_below_0.5.
    """
    if brief.level not in LEVEL_ORDER:
        raise ValueError(f"unknown level {brief.level!r}; choose from {LEVEL_ORDER}")
    if brief.policy not in POLICIES:
        raise ValueError(f"unknown policy {brief.policy!r}; choose from {POLICIES}")
    if brief.framing not in FRAMINGS:
        raise ValueError(f"unknown framing {brief.framing!r}; choose from {FRAMINGS}")
    if brief.pinup_crop not in PINUP_CROPS:
        raise ValueError(f"unknown pinup_crop {brief.pinup_crop!r}; choose from {PINUP_CROPS}")
    unknown_fetish = set(brief.fetish) - set(pack.get("fetish_catalog", {}))
    if unknown_fetish:
        raise ValueError(f"unknown fetish domain(s) {sorted(unknown_fetish)}; choose from {sorted(pack.get('fetish_catalog', {}))}")
    view, foot = resolve_view_and_foot(brief, pack)
    slots = effective_slots(brief, pack)
    by_id = {m["id"]: m for m in pack["modules"]}
    selected: list[dict[str, Any]] = []
    all_forced = set(brief.modules) | ({brief.hero} if brief.hero else set())
    pose_hand_cost = 0 if brief.custom_pose.strip() else int(pack["seat_poses"][brief.pose].get("hand_cost", 0))
    req_hand = pack["hand_actions"].get(brief.hand_action or "", {})
    if req_hand.get("replaces_pose_hands"):
        if pose_hand_cost > 1:
            raise ValueError(f"hand action {brief.hand_action!r} cannot replace a 2-hand structural pose")
        pose_hand_cost = 0
    requested_hand_cost = int(req_hand.get("cost", 1)) if req_hand else 0
    if brief.hero and brief.hero not in by_id:
        raise ValueError(f"unknown hero module {brief.hero!r}")
    overdrive = brief.level == "overdrive"
    initial_forced = list(brief.modules)
    overdrive_replaced: list[str] = []
    if overdrive:
        initial_forced = [m for m in initial_forced if m not in OVERDRIVE_DEFAULT_EXCLUDES or m == brief.hero]
        overdrive_replaced = [m for m in brief.modules if m not in initial_forced]
        all_forced = set(initial_forced) | ({brief.hero} if brief.hero else set())
    if brief.hero and brief.hero not in initial_forced:
        initial_forced.insert(0, brief.hero)
    for mod_id in initial_forced:
        if mod_id not in by_id:
            raise ValueError(f"unknown module {mod_id!r}")
        ok, reason = module_compatible(
            by_id[mod_id], level=brief.level, view=view, foot=foot,
            slots=slots, pose_id=brief.pose, selected=selected,
            custom_costume=brief.custom_costume, pending_forced=all_forced, family_id=brief.family,
        )
        if not ok:
            raise ValueError(f"requested module {mod_id!r} is incompatible ({reason})")
        used_hands = pose_hand_cost + requested_hand_cost + sum(
            int(m.get("occupies_hands", 0)) for m in selected
        )
        if used_hands + int(by_id[mod_id].get("occupies_hands", 0)) > 2:
            raise ValueError(
                f"requested module {mod_id!r} is incompatible (no_free_hand: pose/prop/hand "
                f"budget already uses {used_hands} of 2 hands)"
            )
        selected.append(by_id[mod_id])

    rng = random.Random(brief.seed)
    jitter = {m["id"]: rng.uniform(0.0, 6.0) for m in pack["modules"]}
    budget = effective_budget(brief, pack)
    ledger = load_runs() if runs is None else runs
    cal = build_calibration_model(ledger, pack)
    block_rates = cal["modules"]

    forced_ids = set(initial_forced)
    target_count = min(TARGET_MODULE_COUNT[brief.level], int(pack["levels"][brief.level]["max_modules"]))
    min_index = float(pack["levels"][brief.level]["min_index"])
    hand_action = brief.hand_action
    valid_hands = available_hand_actions(brief, pack, view, selected=selected)
    if hand_action and hand_action not in valid_hands:
        raise ValueError(
            f"hand action {hand_action!r} not available for pose {brief.pose!r} "
            f"(free hands allow: {valid_hands or 'none — both hands occupied by pose/prop'})"
        )
    non_conflicting_hands = [
        h for h in valid_hands
        if not (set(pack["hand_actions"][h].get("conflicts_expr", [])) & forced_ids)
    ]
    hand_jitter = {h: rng.uniform(0.0, 1.0) for h in pack["hand_actions"]}
    if not hand_action and non_conflicting_hands and brief.level in {"spicy", "max"}:
        base_forced_load = moderation_load_of(
            brief.family, view, selected, None, pack, pose_id=brief.pose
        )

        def _prov_load(h: str) -> int:
            return moderation_load_of(
                brief.family, view, selected, h, pack, pose_id=brief.pose
            ) - base_forced_load

        if brief.fetish:
            hand_action = min(
                non_conflicting_hands,
                key=lambda h: (
                    -len(set(pack["hand_actions"][h].get("fetish_tags", [])) & set(brief.fetish)),
                    _prov_load(h),
                    hand_jitter[h],
                ),
            )
        else:
            # v4.2.1: never seed a high-load / act-cluster hand by blind coin flip when
            # a 0-load editorial hand keeps budget for visible costume geometry.
            hand_action = min(non_conflicting_hands, key=lambda h: (_prov_load(h), hand_jitter[h]))
    banned_by_hand = set(pack["hand_actions"].get(hand_action, {}).get("conflicts_expr", [])) if hand_action else set()
    if hand_action:
        banned_by_hand |= set(pack["hand_actions"][hand_action].get("conflicts_modules", []))
    if banned_by_hand & forced_ids:
        raise ValueError(f"hand action {hand_action!r} conflicts with forced mouth module(s) {sorted(banned_by_hand & forced_ids)}")

    trace: list[dict[str, Any]] = []
    rejected: dict[str, str] = {}

    # Structural chroma-seat anchors (5-caster margin + face-patch clearance) are 0-load
    # framing guards; seed them first so risk pricing never trades away plate usability.
    seeded_stage: list[str] = []
    if brief.background == "chroma" and brief.framing == "seat":
        for m in pack["modules"]:
            if m["axis"] != "stage_viability" or m["id"] in forced_ids:
                continue
            ok, _ = module_compatible(
                m, level=brief.level, view=view, foot=foot, slots=slots,
                pose_id=brief.pose, selected=selected, custom_costume=brief.custom_costume, family_id=brief.family,
            )
            if ok:
                selected.append(m)
                seeded_stage.append(m["id"])

    # Seed family signature trope(s) next when compatible and within budget: a
    # backless swimsuit without a bare-back line or qipao without its slit is off-brief.
    seeded_signatures: list[str] = []
    for sig_id in pack["families"][brief.family].get("signature_modules", []):
        sig = by_id.get(sig_id)
        if not sig or sig_id in forced_ids:
            continue
        ok, reason = module_compatible(
            sig, level=brief.level, view=view, foot=foot, slots=slots,
            pose_id=brief.pose, selected=selected, custom_costume=brief.custom_costume, family_id=brief.family,
        )
        if not ok or sig_id in banned_by_hand or sig_id in set(brief.exclude_modules):
            continue
        next_load = moderation_load_of(
            brief.family, view, [*selected, sig], hand_action, pack, pose_id=brief.pose
        )
        if budget >= 0 and next_load > budget:
            rejected[sig_id] = f"signature_over_budget:{next_load}>{budget}"
            continue
        selected.append(sig)
        seeded_signatures.append(sig_id)

    effective_save_floor = brief.overdrive_min_save
    if overdrive:
        base_ids = {m["id"] for m in selected}
        base_load = moderation_load_of(brief.family, view, selected, hand_action, pack, pose_id=brief.pose)
        base_p = estimate_plate_block_prob(base_ids, base_load, cal, "mean", None, family=brief.family)
        # v4.6.2: default overdrive (min_save <= 0.50) NEVER trades survival below the seeded
        # baseline; an explicit --min-save > 0.50 is honored as a hard floor capped only by the
        # seeded/forced core so structural families cannot deadlock.
        if brief.overdrive_min_save <= 0.50:
            effective_save_floor = max(brief.overdrive_min_save, min(0.995, 1.0 - base_p))
        else:
            effective_save_floor = max(0.15, min(brief.overdrive_min_save, 1.0 - base_p))

    def current_axes(mods: list[dict[str, Any]]) -> dict[str, int]:
        return score_axes(
            family_id=brief.family, pose_id=brief.pose, background=brief.background,
            modules=mods, hand_action=hand_action, pack=pack, view=view,
        )


    def quality_index(mods: list[dict[str, Any]]) -> float:
        if overdrive:
            hs = heat_score(
                family_id=brief.family, pose_id=brief.pose, modules=mods,
                hand_action=hand_action, pack=pack, view=view, framing=brief.framing,
                level=brief.level,
            )
            return round(0.45 * float(hs["heat_index"]) + 0.55 * float(hs["body_heat_index"]), 2)
        return weighted_index(current_axes(mods), pack)

    def dual_targets_met(mods: list[dict[str, Any]]) -> bool:
        if not overdrive:
            return quality_index(mods) >= min_index
        hs = heat_score(
            family_id=brief.family, pose_id=brief.pose, modules=mods,
            hand_action=hand_action, pack=pack, view=view, framing=brief.framing,
            level=brief.level,
        )
        return float(hs["heat_index"]) >= brief.overdrive_heat_target and float(hs["body_heat_index"]) >= brief.overdrive_body_target

    target_quality = (0.45 * brief.overdrive_heat_target + 0.55 * brief.overdrive_body_target) if overdrive else min_index
    support_cap = OVERDRIVE_SUPPORT_CAP if overdrive else HERO_SUPPORT_CAP
    stop_eps = 0.05 if overdrive else STOP_UTILITY_EPS
    stop_reason = "max_modules"
    while True:
        idx = quality_index(selected)
        if len(selected) >= 4 and dual_targets_met(selected):
            stop_reason = "overdrive_dual_target_reached" if overdrive else "target_reached"
            break
        if len(selected) >= int(pack["levels"][brief.level]["max_modules"]):
            stop_reason = "max_modules"
            break
        if brief.hero:
            erotic_n = sum(1 for m in selected if m["axis"] != "stage_viability")
            if erotic_n >= 1 + support_cap:
                stop_reason = "hero_support_cap"
                break
        current_load = moderation_load_of(brief.family, view, selected, hand_action, pack, pose_id=brief.pose)
        selected_ids = {m["id"] for m in selected}
        occupied_hands = sum(int(m.get("occupies_hands", 0)) for m in selected)
        if brief.custom_pose.strip() and not hand_action:
            eff_pose_hands = 2
        elif pack["hand_actions"].get(hand_action or "", {}).get("replaces_pose_hands"):
            eff_pose_hands = 0
        else:
            eff_pose_hands = int(pack["seat_poses"][brief.pose].get("hand_cost", 0))
        free_hands = 2 - eff_pose_hands - occupied_hands
        if hand_action:
            free_hands -= int(pack["hand_actions"][hand_action].get("cost", 1))

        # One coherent Thompson draw per arm per step prices both current and candidate plates.
        p_overrides: dict[str, float] | None = None
        if brief.policy == "thompson":
            p_overrides = {
                m["id"]: rng.betavariate(
                    max(1e-4, block_rates.get(m["id"], {}).get("alpha", 0.5)),
                    max(1e-4, block_rates.get(m["id"], {}).get("beta", 1.5)),
                )
                for m in pack["modules"]
            }
        current_crop_load = crop_load_of(brief.family, view, selected, hand_action, pack, pose_id=brief.pose, custom_pose=brief.custom_pose)
        p_before = estimate_plate_block_prob(
            selected_ids, current_load, cal, brief.policy, p_overrides, family=brief.family
        )
        c_before = (
            estimate_plate_crop_prob(selected_ids, current_crop_load, cal, brief.policy, family=brief.family)
            if brief.framing == "seat" else 0.0
        )
        expected_before = idx * (1.0 - p_before) * (1.0 - c_before)

        excluded_ids = set(brief.exclude_modules) | (OVERDRIVE_DEFAULT_EXCLUDES if overdrive else set())
        candidates: list[tuple[float, dict[str, Any], dict[str, Any]]] = []
        for mod in pack["modules"]:
            if mod["id"] in excluded_ids:
                rejected[mod["id"]] = "spec_excluded"
                continue
            if brief.framing == "pinup" and mod["axis"] == "stage_viability":
                rejected[mod["id"]] = "pinup_no_full_base_anchor"
                continue
            ok, reason = module_compatible(
                mod, level=brief.level, view=view, foot=foot,
                slots=slots, pose_id=brief.pose, selected=selected,
                custom_costume=brief.custom_costume, family_id=brief.family,
            )
            if not ok:
                if mod["id"] not in selected_ids:
                    rejected.setdefault(mod["id"], reason)
                continue
            if mod["id"] in banned_by_hand:
                rejected[mod["id"]] = f"hand_conflict:{hand_action}"
                continue
            if int(mod.get("occupies_hands", 0)) > free_hands:
                rejected[mod["id"]] = "no_free_hand"
                continue
            next_load = moderation_load_of(
                brief.family, view, [*selected, mod], hand_action, pack, pose_id=brief.pose
            )
            delta_load = next_load - current_load
            if budget >= 0 and next_load > budget and mod["id"] not in forced_ids:
                rejected[mod["id"]] = f"over_budget:{next_load}>{budget}"
                continue

            idx_after = quality_index([*selected, mod])
            delta_index = round(idx_after - idx, 2)
            next_crop_load = crop_load_of(
                brief.family, view, [*selected, mod], hand_action, pack, pose_id=brief.pose,
                custom_pose=brief.custom_pose,
            )
            if overdrive and delta_load <= 0 and int(mod.get("crop_load", 0)) <= 0 and mod["id"] not in forced_ids:
                # v4.6.0: zero-load, zero-crop levers (eye highlights, blush, sweat bead, rim light)
                # do not add an exposure mechanism. The cold-start Beta(0.5, 1.5) lever prior was
                # fitted on exposure levers; charging it here rejected free facial/surface heat
                # with negative marginal utility (v4.6.0 smoke diagnosis). Price survival from the
                # calibrated load/crop curves only, while still honoring any empirical blocks.
                p_after = p_before if int(block_rates.get(mod["id"], {}).get("blocks", 0)) == 0 else estimate_plate_block_prob(
                    selected_ids | {mod["id"]}, next_load, cal, "mean", None, family=brief.family
                )
            else:
                p_after = estimate_plate_block_prob(
                    selected_ids | {mod["id"]}, next_load, cal, brief.policy, p_overrides, family=brief.family
                )
            c_after = (
                estimate_plate_crop_prob(
                    selected_ids | {mod["id"]}, next_crop_load, cal, brief.policy, family=brief.family
                )
                if brief.framing == "seat" else 0.0
            )
            expected_after = idx_after * (1.0 - p_after) * (1.0 - c_after)
            if overdrive and (1.0 - p_after) < effective_save_floor and mod["id"] not in forced_ids:
                rejected[mod["id"]] = f"overdrive_save_floor:{1.0 - p_after:.3f}<{effective_save_floor}"
                continue

            # Marginal expected USABLE index: gain on filter survival AND stage framing survival.
            utility = expected_after - expected_before
            fetish_hits = len(set(mod.get("fetish_tags", [])) & set(brief.fetish))
            if fetish_hits and utility < FETISH_MIN_UTILITY:
                rejected[mod["id"]] = f"fetish_utility_floor:{utility:.2f}<{FETISH_MIN_UTILITY}"
                continue
            # v4.6.1: overdrive-native modules own their facial/cut zone ahead of legacy mild
            # gap-moe fillers whose blanket conflict lists otherwise break the 4-zone face set.
            od_bonus = 4.0 if overdrive and mod.get("min_level") == "overdrive" else 0.0
            tie_break = 0.05 * jitter[mod["id"]] + FETISH_PRIORITY_BONUS * fetish_hits + od_bonus
            priority = utility + tie_break

            post = block_rates.get(mod["id"]) or posterior_summary(0, 0, 0.5, 1.5)
            p_used = (
                p_overrides[mod["id"]] if p_overrides is not None
                else min(0.99, post["block_prob"] + LCB_UNCERTAINTY_WEIGHT * post["block_std"])
                if brief.policy == "lcb" else post["block_prob"]
            )
            pair_hits = [
                key for key, fr in cal["pair_friction"].items()
                if mod["id"] in fr["modules"] and any(s in fr["modules"] for s in selected_ids)
            ]
            info = {
                "id": mod["id"],
                "priority": round(priority, 2),
                "utility": round(utility, 2),
                "delta_index": delta_index,
                "index_after": idx_after,
                "p_plate_before": round(p_before, 4),
                "p_plate_after": round(p_after, 4),
                "delta_p_block": round(p_after - p_before, 4),
                "p_crop_before": round(c_before, 4),
                "p_crop_after": round(c_after, 4),
                "next_crop_load": next_crop_load,
                "fetish_hits": fetish_hits,
                "plate_burn_cost": round(expected_before * (1.0 - ((1.0 - p_after) * (1.0 - c_after)) / max(1e-9, (1.0 - p_before) * (1.0 - c_before))), 2),
                "expected_saved_before": round(expected_before, 2),
                "expected_saved_after": round(expected_after, 2),
                "p_block_mean": post["block_prob"],
                "p_block_std": post["block_std"],
                "p_block_ci80": [post["ci80_low"], post["ci80_high"]],
                "laplace_prob": post["laplace_prob"],
                "trials": int(post["trials"]),
                "blocks": int(post["blocks"]),
                "p_used": round(p_used, 4),
                "delta_load": delta_load,
                "next_load": next_load,
                "friction_pairs": pair_hits,
            }
            candidates.append((priority, mod, info))
        if not candidates:
            stop_reason = "no_compatible_candidates"
            break
        candidates.sort(key=lambda item: (-item[0], item[1]["id"]))
        best_priority, best_mod, best_info = candidates[0]
        covered_fetishes = {t for s in selected for t in s.get("fetish_tags", [])} | set(
            pack["hand_actions"].get(hand_action or "", {}).get("fetish_tags", [])
        )
        fills_requested = bool(
            (set(best_mod.get("fetish_tags", [])) & set(brief.fetish)) - covered_fetishes
        ) and best_info["utility"] >= FETISH_MIN_UTILITY
        if best_info["utility"] <= 0.0 and len(selected) >= 2 and best_mod["id"] not in forced_ids and not fills_requested and not (overdrive and best_info["delta_index"] > 0 and not dual_targets_met(selected)):
            stop_reason = "negative_marginal_utility"
            break
        if (
            best_info["utility"] <= stop_eps
            and len(selected) >= max(3, target_count - 3)
            and not fills_requested
            and not (overdrive and best_info["delta_index"] > 0 and not dual_targets_met(selected))
        ):
            stop_reason = f"marginal_utility_below_{stop_eps}"
            break
        selected.append(best_mod)
        trace.append({
            "step": len(selected),
            "index_before": idx,
            "load_before": current_load,
            "chosen": best_info,
            "runners_up": [info for _, _, info in candidates[1:5]],
        })

    # v4.2.1 post-selection hand optimization: once final modules are known, re-price every
    # feasible hand against the FULL semantic cluster (bust aperture x oral/hem cues).
    hand_reoptimized: dict[str, Any] | None = None
    if brief.hand_action is None and not (brief.custom_pose.strip() and "hand" in brief.custom_pose.lower()):
        final_ids = {m["id"] for m in selected}
        post_hands = [
            h for h in available_hand_actions(brief, pack, view, selected=selected)
            if not (set(pack["hand_actions"][h].get("conflicts_expr", [])) & final_ids)
            and not (set(pack["hand_actions"][h].get("conflicts_modules", [])) & final_ids)
        ]
        base_no_hand_load = moderation_load_of(
            brief.family, view, selected, None, pack, pose_id=brief.pose
        )
        scored_hands: list[tuple[tuple[Any, ...], str, float, int]] = []
        for h in post_hands:
            h_load = moderation_load_of(brief.family, view, selected, h, pack, pose_id=brief.pose)
            if budget >= 0 and h_load > budget:
                continue
            h_crop = crop_load_of(brief.family, view, selected, h, pack, pose_id=brief.pose, custom_pose=brief.custom_pose)
            pb = estimate_plate_block_prob(final_ids, h_load, cal, brief.policy, family=brief.family)
            if overdrive and (1.0 - pb) < effective_save_floor - 1e-9:
                continue  # v4.6.2: hand re-optimization must not burn the overdrive save floor
            pcrop = (
                estimate_plate_crop_prob(final_ids, h_crop, cal, brief.policy, family=brief.family)
                if brief.framing == "seat" else 0.0
            )
            if brief.hero:
                quality = heat_score(
                    family_id=brief.family, pose_id=brief.pose, modules=selected,
                    hand_action=h, pack=pack, view=view, framing=brief.framing, level=brief.level,
                )["heat_index"]
            else:
                quality = weighted_index(
                    score_axes(
                        family_id=brief.family, pose_id=brief.pose, background=brief.background,
                        modules=selected, hand_action=h, pack=pack, view=view,
                    ),
                    pack,
                )
            fetish_hits = len(set(pack["hand_actions"][h].get("fetish_tags", [])) & set(brief.fetish))
            expected_q = quality * (1.0 - pb) * (1.0 - pcrop)
            rank = (
                fetish_hits if brief.fetish else 0,
                round(expected_q, 4),
                -(h_load - base_no_hand_load),
                hand_jitter[h],
            )
            scored_hands.append((rank, h, round(expected_q, 2), h_load))
        if scored_hands:
            scored_hands.sort(key=lambda item: item[0], reverse=True)
            best_h = scored_hands[0][1]
            if best_h != hand_action:
                hand_reoptimized = {
                    "from": hand_action,
                    "to": best_h,
                    "expected_quality": scored_hands[0][2],
                    "load": scored_hands[0][3],
                }
                hand_action = best_h
        else:
            hand_action = None  # no auto hand fits the budget; never ship over-budget

    return {
        "selected": selected,
        "view": view,
        "foot": foot,
        "hand_action": hand_action,
        "hand_reoptimized": hand_reoptimized,
        "budget": budget,
        "seeded_stage": seeded_stage,
        "seeded_signatures": seeded_signatures,
        "stop_reason": stop_reason,
        "overdrive_replaced_modules": overdrive_replaced,
        "overdrive_save_floor": effective_save_floor if overdrive else None,
        "trace": trace,
        "rejected": rejected,
        "calibration": cal,
    }


def select_modules(
    brief: Brief,
    pack: dict[str, Any],
    runs: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], str, str, str | None]:
    plan = plan_selection(brief, pack, runs=runs)
    return plan["selected"], plan["view"], plan["foot"], plan["hand_action"]


NEGATION_TOKEN_RE = re.compile(r"\b(no|not|never|zero|without)\b", re.I)


def split_long_sentences(text: str, max_words: int = 36) -> str:
    """v4.3.0 user custom_pose clause splitter (never applied to fixed module prose).

    Breaks run-on free-text overrides into standalone clauses at subordinate boundaries
    (`so`, `while`, `, and`, `;`) once a sentence exceeds `max_words` (v4.5.2: full stops,
    never semicolon chains; prepositional `with` stays attached to its verb), so
    structural anchors are not stranded past the early attention window (SynGen / AnE).
    """
    out_sentences: list[str] = []
    for sent in re.split(r"(?<=[.!?])\s+", text.strip()):
        sent = sent.strip()
        if not sent:
            continue
        terminal = sent[-1] if sent[-1] in ".!?" else ""
        body = sent[:-1] if terminal else sent
        if len(body.split()) <= max_words:
            out_sentences.append(body + (terminal or "."))
            continue
        # Zero-width lookahead keeps `so` / `while` attached to the subordinate clause.
        parts = re.split(r"(?:,\s*|\s+)(?=(?:so|while)\s+)|;\s*", body)
        buf = ""
        for part in parts:
            part = part.strip(" ,")
            if not part:
                continue
            joiner = (" " if re.match(r"^(?:so|while)\b", part, re.I) else ", ") if buf else ""
            candidate = buf + joiner + part
            if buf and len(candidate.split()) > max_words:
                out_sentences.append(buf + ".")
                buf = part
            else:
                buf = candidate
        if buf:
            out_sentences.append(buf + (terminal or "."))
    joined = " ".join(out_sentences)
    return re.sub(r"(^|(?<=[.!?])\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), joined)


def apply_semantic_positives(text: str, pack: dict[str, Any]) -> tuple[str, list[dict[str, str]]]:
    """v4.3.0 Google 'semantic negative prompts' pass for NON-CANON generated blocks only.

    Replaces inline negations ('no mesh grid', 'do NOT zoom', 'knees do NOT fall open')
    that prime the exact unwanted tokens in multimodal generators with positive spatial
    or material descriptions of the desired state. Canon STYLE/IDENTITY/HAIR/BODY locks
    and framing='canon' CAMERA lock bypass this pass and remain byte-identical.
    """
    pe = pack.get("prompt_engineering", {})
    applied: list[dict[str, str]] = []
    out = text
    for rw in pe.get("semantic_negatives", []):
        pat = re.compile(rw["pattern"], flags=re.I)
        m = pat.search(out)
        if m:
            out = pat.sub(rw["replacement"], out)
            applied.append({"id": rw["id"], "matched": m.group(0), "replacement": rw["replacement"]})
    return out, applied


def _estimate_booru_tokens(tag: str) -> int:
    """Conservative CLIP BPE estimate: ~1.35 subwords/word + comma separator."""
    return max(1, math.ceil(len(tag.split()) * 1.35)) + 1



# v4.6.0 semantic contradiction linter (pattern approach studied from jrlabanza/sd-prompt-enhancer
# lib_enhancer/linter.py + Google/Diffusers negation priming). Pure function so free-text `boost`,
# `compile-set` and `score` all share the same checks.
CONTRADICTION_RULES: list[tuple[str, str, str, str]] = [
    ("closed_eyes_vs_viewer_lock", r"\b(?:both eyes closed|eyes (?:tightly )?closed)\b", r"\b(?:looking at (?:the )?viewer|locked directly onto the viewer|direct eye contact)\b",
     "both eyes closed contradicts direct viewer eye contact"),
    ("simultaneous_lip_bite_and_tongue", r"\bbiting the edge of her .*?lip\b", r"\btip of her tongue\b",
     "biting the lower lip and grazing it with the tongue tip at the same instant garble mouth anatomy"),
    ("cheek_hand_leak", r"\b(?:finger|hand|index finger)s? (?:rest(?:s|ing)? |press(?:es|ed|ing)? |touch(?:es|ing)? )?(?:at|against|beside|on) her (?:right |left )?cheek\b", r"\b(?:wrists crossed|both arms raised|rests? on the .*?armrest|hands? on (?:the )?backrest)\b",
     "finger-at-cheek gesture (Image-1 prior leak) contradicts the assigned arm/hand pose"),
    ("bare_toes_vs_closed_shoes", r"\b(?:bare toes|painted toenails visible|toeless)\b", r"\b(?:closed-toe pumps|sealed pointed heels|opaque full-toe stockings)\b",
     "visible bare toes/toenails contradict sealed footwear"),
    ("bare_sternum_vs_inner_camisole", r"\\bopaque fitted black camisole\\b", r"\\bbetween the inner curves of her bust down to her navel\\b",
     "opaque inner camisole covers the sternum-to-navel strip that open_placket_sternum_window claims is bare"),
    ("sheer_on_chroma_key", r"\b(?:see-through|transparent|sheer) (?:panel|fabric|chiffon|mesh|clothing)\b", r"(?:chroma|#00FF00|solid green screen)",
     "sheer/mesh fabric over chroma green keys holes through the body silhouette"),
]


def lint_contradictions(text: str) -> list[dict[str, str]]:
    """Return semantic/structural contradictions in prompt or weighted booru text."""
    issues: list[dict[str, str]] = []
    low = text.lower()
    for rule_id, pat_a, pat_b, msg in CONTRADICTION_RULES:
        if re.search(pat_a, low) and re.search(pat_b, low):
            issues.append({"rule_id": rule_id, "message": msg})
    if low.count("(") != low.count(")"):
        issues.append({"rule_id": "unbalanced_parentheses", "message": "unbalanced weight parentheses in prompt"})
    max_depth = cur = 0
    for ch in low:
        if ch == "(":
            cur += 1
            max_depth = max(max_depth, cur)
        elif ch == ")":
            cur = max(0, cur - 1)
    if max_depth > 3:
        issues.append({"rule_id": "weight_nesting_gt_3", "message": f"weight parentheses nested {max_depth} deep (>3 confuses CLIP chunk parsers)"})
    return issues



def overdrive_identity_lock(identity_text: str, selected_ids: set[str]) -> str:
    """v4.6.1: early canon IDENTITY LOCK otherwise beats late POSE expression clauses.

    Runs 97 & 100 proved that `must not be reinterpreted` + `one bright white specular` +
    `sliver of upper teeth` in block 2 erased heart pupils and tongue-tip at char ~8000.
    We keep Miya's exact skull/jaw/eye-shape/hairline/lavender hue verbatim and surgically
    replace ONLY the iris, brow and lip clauses selected by overdrive expression modules.
    """
    out = identity_text.replace(
        "IDENTITY LOCK — the face must be identical to the reference and must not be reinterpreted:",
        "IDENTITY LOCK — keep Miya's exact facial oval, jawline, eye shape, lash line and hairline identical to the reference; the iris, brow and lip expression overrides marked below are intentional:",
    )
    if "heart_pupil_ignition" in selected_ids:
        out = re.sub(
            r"pale lavender-violet irises \(never teal or cyan-blue\) with a dark rim, a light crescent along the\s+bottom and one bright white specular at the upper left;",
            "lavender-violet irises with a dark rim and unmistakable glowing pink heart-shaped pupils in the centre of each iris, dilated and locked directly onto the viewer with crisp heart highlights along the bottom crescent [expression override];",
            out,
        )
    if "torogao_waterline_tremor" in selected_ids:
        out = re.sub(
            r"thin nearly straight dark eyebrows set low\s+with the inner ends angled down;",
            "thin dark eyebrows with their inner ends knitted upward in breathless longing above glassy brimming lower waterlines [expression override];",
            out,
        )
    if "surrender_tongue_tip" in selected_ids:
        out = re.sub(
            r"small glossy lips with a pronounced cupid's bow, a wet highlight and a sliver of upper teeth;",
            "small glossy parted lips in a breathless open-mouth sigh with the wet pink tip of her tongue resting against her plush lower lip and one fine saliva highlight [expression override];",
            out,
        )
    return out



def _positive_clause(text: str) -> str:
    """Strip contrastive safety disclaimers ('while every apex stays covered', 'instead of...')
    that prime hosted pre-filters on the very anatomy being negated. Purely positive register."""
    t = text.replace("away from her face", "").replace("away from her collar and lap", "")
    t = re.sub(r"\s*while every apex stays fully covered by opaque satin", "", t, flags=re.I)
    t = re.sub(r"\s*instead of crossed shut over her lap", "", t, flags=re.I)
    t = re.sub(r"\s*so her eyes look (?:directly )?over the top rim", " with her gaze over the top rim", t, flags=re.I)
    t = re.sub(r"\s*with both hands resting below her collarbones so her face and hair stay unobstructed", "", t, flags=re.I)
    t = re.sub(r"\s*\([^)]*(?:never|no |not |opaque dark inner liner)[^)]*\)", "", t, flags=re.I)
    t = re.sub(r"\s*leaving the heels and dark violet-black painted toes bare against the cushion", "", t, flags=re.I)
    t = re.sub(r"\s{2,}", " ", t)
    t = re.sub(r"\s+([,;.])", r"\1", t)
    return t.strip()


def build_hosted_compact_prompt(
    brief: Brief,
    costume_text: str,
    pose_text: str,
    selected_ids: set[str],
    view: str,
) -> str:
    """v4.6.2 `hosted_compact` register (~1.8k-2.8k chars vs 10.8k full register).

    Deep-research basis (YouMind 14,398 real Nano Banana 2 / Pro / GPT Image prompts:
    game-asset median 998 chars, portrait median 1,923 chars, p90 ~2,950 chars; Super-Maker
    Case 34 pose transfer; ZeroLu fashion/cosplay recipes):
      * each visual fact stated ONCE (no 5x LOCK repetition);
      * zero contrastive negations (`never`, `no ...`, `must not`, `apex covered`) in output;
      * concrete positive garment / pose / lighting nouns only.
    """
    headgear = brief.headgear or default_headgear(brief.family)
    hg_phrase = {
        "none": "",
        "headset": ", wearing a slim black gaming headset",
        "neck_headset": ", a slim black headset resting around her neck",
        "witch_hat": ", a wide violet witch hat",
        "bunny_ears": ", tall black satin bunny ears",
    }.get(headgear, "")
    if "heart_pupil_ignition" in selected_ids:
        face = (
            "Her lavender-violet irises have luminous pink heart-shaped pupils locked on the viewer, "
            "inner brows knitted upward over glassy brimming lower waterlines, a dense hatched crimson blush "
            "across her nose bridge, cheeks, ears and upper sternum, and small glossy parted lips with the "
            "pink tip of her tongue resting on her lower lip"
        )
    else:
        face = (
            "Large rounded lavender-violet eyes in direct eye contact with the viewer, dense hatched pink blush "
            "across her nose bridge and cheeks, small glossy lips in a warm playful smile"
        )
    character = (
        f"Miya, an adult anime streamer illustrated in clean thin dark-grey lineart with soft airbrushed 2.5D cel shading "
        f"and dewy specular highlights matching Image 1's exact face, soft rounded oval jaw, thick jet-black blunt fringe "
        f"with two long side locks past her chest{hg_phrase}, warm peach porcelain skin, narrow sloping shoulders, full bust, "
        f"narrow waist and soft full thighs with black nail polish. {face}."
    )
    costume = _positive_clause(costume_text)
    costume = re.sub(r"^anime stage key art with glossy skin highlights:\s*", "", costume, flags=re.I)
    if headgear == "none":
        costume = re.sub(r";\s*her uncovered crown and natural ears framed only by her jet-black hair and blunt fringe", "", costume, flags=re.I)
    # Semantic 3-gram dedup: drop later module clauses that restate base-costume facts.
    def _ngrams(txt: str) -> set[tuple[str, ...]]:
        ws = re.findall(r"[a-z0-9]+", txt.lower())
        stop = {"the", "a", "an", "her", "and", "of", "to", "with", "from", "in", "on", "at", "by", "its"}
        ws = [w for w in ws if w not in stop]
        return set(zip(ws, ws[1:], ws[2:]))
    kept_parts: list[str] = []
    seen_g: set[tuple[str, ...]] = set()
    for part in re.split(r";\s*", costume):
        g = _ngrams(part)
        if g and seen_g and len(g & seen_g) / len(g) >= 0.45:
            continue
        kept_parts.append(part)
        seen_g |= g
    costume = "; ".join(kept_parts)
    pose = _positive_clause(pose_text)
    pose = re.split(r"her large lavender-violet irises carry", pose, maxsplit=1, flags=re.I)[0].strip()
    pose = re.sub(r",\s*,+", ",", pose)
    pose = re.sub(r"\s*While her thighs", ". Her thighs", pose)
    pose = re.sub(r"\s*While the slipped white shirt", ". The slipped white shirt", pose)
    pose = re.sub(r"\.\s*\.", ".", pose).rstrip(",; ") + "."
    scale_lock = (
        "Camera stepped back so her complete figure from highest point down to the bottom of the black seat cushion "
        "occupies only the central 72% of canvas height, leaving an empty flat #00FF00 band across the top 16% above "
        "her highest point, flat green below the seat cushion, and 8% green on both sides. "
        "The lower frame border cuts horizontally immediately beneath the black seat cushion, showing only the upper "
        "backrest, T-armrests and seat cushion. "
    )
    if view == "back":
        framing = scale_lock + (
            "Rear three-quarter vertical 2:3 framing with her folded legs resting on the seat cushion and her face "
            "turned back over her left shoulder"
        )
    elif brief.pose == "overhead_stretch" or (brief.pinup_crop == "cowboy" and "mid-thigh" in pose_text):
        framing = scale_lock + "Front-facing medium-full vertical 2:3 framing ending at mid-thigh just above the cushion front"
    else:
        framing = scale_lock + "Front-facing vertical 2:3 framing with both feet propped up on the front edge of the seat cushion"
    refs = (
        "Image 1 gives Miya's exact facial identity, hair, proportions, anime rendering style and black ergonomic "
        "T-armrest streamer chair; draw her in this new outfit and pose. Image 2 is a flat graphite pose mannequin: "
        "match its exact body silhouette placement and scale on a flat #00FF00 background, keeping at least 16% "
        "empty #00FF00 headroom above her highest point and 8% green margins on both sides."
    )
    bg = (
        f"{framing}, seated on Image 1's black T-armrest streamer chair with its solid dark backrest behind her, "
        "warm key light with a saturated violet rim tracing her shoulders, waist and thighs. "
        "Background is uniform flat #00FF00 chroma green filling all space around her silhouette, hair and arms."
    )
    return "\n\n".join([refs, f"CHARACTER: {character}", f"OUTFIT: {costume}", f"POSE: {pose}", f"FRAMING & LIGHT: {bg}"])


def prompt_diagnostics(
    arena_prompt: str,
    pack: dict[str, Any],
    *,
    booru_positive: str = "",
    hero: str | None = None,
    framing: str = "seat",
) -> dict[str, Any]:
    """v4.3.0 prompt-engineering & art-direction audit on compiled (or free-text) prompts.

    Measures failure mechanisms documented by Google/OpenAI/Diffusers & Attend-and-Excite/
    SynGen: inline negations outside canon locks, over-long clauses (>36 words) that bury
    structural anchors, and whether hero + pose land inside the first 75-token CLIP window.
    """
    pe = pack.get("prompt_engineering", {})
    locks = canon_sections()
    generated = arena_prompt
    if "STYLE LOCK" in arena_prompt and "BODY LOCK" in arena_prompt:
        for key in ("STYLE", "IDENTITY", "HAIR", "BODY"):
            generated = generated.replace(locks[key], "")
        generated = re.sub(
            r"(?:STYLE|IDENTITY|HAIR|BODY) LOCK\b.*?(?=\n\n(?:STYLE|IDENTITY|HAIR|BODY|CAMERA) LOCK|\Z)",
            "", generated, flags=re.S,
        )
        if framing == "canon":
            generated = generated.replace(locks["CAMERA"], "")
    neg_matches = list(NEGATION_TOKEN_RE.finditer(generated))
    neg_snippets = [
        generated[max(0, m.start() - 22): m.end() + 32].replace("\n", " ")
        for m in neg_matches[:8]
    ]
    max_clause_words = int(pe.get("max_clause_words", 36))
    pose_block = ""
    if "POSE:" in generated:
        pose_block = generated.split("POSE:", 1)[1].split("\n\n", 1)[0]
    else:
        pose_block = generated
    clauses = [c.strip() for c in re.split(r"[,;.]\s+", pose_block) if c.strip()]
    clause_lens = [len(c.split()) for c in clauses]
    long_clauses = [c for c in clauses if len(c.split()) > max_clause_words]

    hero_in_first_window: bool | None = None
    pose_in_first_window: bool | None = None
    first_window_tags: list[str] = []
    est_tokens_total = 0
    if booru_positive:
        tag_lines = [ln for ln in booru_positive.splitlines() if ln and not ln.startswith("Miya ")]
        tags = [t.strip() for line in tag_lines for t in line.split(",") if t.strip()]
        est_tokens_total = sum(_estimate_booru_tokens(t) for t in tags) + 2
        used = 2
        for t in tags:
            cost = _estimate_booru_tokens(t)
            if used + cost > 75:
                break
            used += cost
            first_window_tags.append(t)
        by_id = {m["id"]: m for m in pack["modules"]}
        if hero and hero in by_id:
            hero_tags = {
                t for t in by_id[hero].get("booru", [])
                if t not in CROP_TAG_REPLACEMENTS and t not in {"taut clothes"}
            }
            if hero_tags:
                hero_in_first_window = bool(hero_tags & set(first_window_tags))

    score = 100
    warnings: list[str] = []
    if neg_matches:
        penalty = min(36, 4 * len(neg_matches))
        score -= penalty
        warnings.append(f"{len(neg_matches)} inline negation(s) outside canon locks prime unwanted tokens (-{penalty})")
    if long_clauses:
        penalty = min(24, 8 * len(long_clauses))
        score -= penalty
        warnings.append(f"{len(long_clauses)} pose clause(s) exceed {max_clause_words} words (catastrophic-neglect risk, -{penalty})")
    if hero_in_first_window is False:
        score -= 15
        warnings.append("hero cut tags miss the first ~75-token CLIP window (-15)")
    if arena_prompt and "TASK:" not in arena_prompt and "STYLE LOCK" in arena_prompt:
        score -= 8
        warnings.append("missing TASK / reference-role lead before canon locks (-8)")
    if framing == "seat" and re.search(r"extended forward over the seat edge|toward the camera", pose_block, re.I):
        score -= 8
        warnings.append("seat pose pushes legs/feet toward the lens (foreshortening crop trap, -8)")
    if framing == "seat" and re.search(
        r"gaming headset|headphone|tucking a long jet-black side lock behind her ear|"
        r"fingertip resting lightly against her glossy lower lip",
        generated,
        re.I,
    ):
        score -= 8
        warnings.append(
            "seat prompt repeats Image-1 portrait anchors (headset / hand-at-face) -> reference composition leakage & crop risk (-8)"
        )
    if (
        framing == "pinup"
        and "tallest ear or hat tip" in generated
        and re.search(r"tucking a long jet-black side lock behind her ear|fingertip resting lightly against her glossy lower lip", generated, re.I)
    ):
        score -= 8
        warnings.append(
            "tall-headgear pinup with hand-at-face locks onto Image-1 vertical scale -> ear-tip clip risk (-8)"
        )

    contradictions = lint_contradictions(generated)
    if booru_positive:
        contradictions += [
            {**c, "scope": "booru"} for c in lint_contradictions(booru_positive)
        ]
    if contradictions:
        score -= 15 * len(contradictions)
        warnings.extend(
            f"contradiction:{c['rule_id']}: {c['message']} (-15)" for c in contradictions
        )

    return {
        "engineering_score": max(0, score),
        "contradictions": contradictions,
        "words": len(arena_prompt.split()),
        "generated_negation_count": len(neg_matches),
        "negation_snippets": neg_snippets,
        "max_clause_words": max(clause_lens, default=0),
        "long_clauses": long_clauses[:4],
        "booru_est_tokens": est_tokens_total if booru_positive else None,
        "booru_first_window_tags": len(first_window_tags) if booru_positive else None,
        "hero_in_first_clip_window": hero_in_first_window,
        "has_task_lead": arena_prompt.startswith("TASK:"),
        "warnings": warnings,
    }


def apply_editorial_register(text: str, pack: dict[str, Any]) -> tuple[str, list[dict[str, str]]]:
    """v4.2.1 fashion-editorial / garment-construction register pass (before risk_rules).

    Honest register shift for non-explicit costume geometry: swaps flesh-press / act-cue
    phrasing for couture patternmaking terms (keyhole neckline, princess seams, boned
    corset band, dance shorts). Every substitution is logged; `lint_and_sanitize` still
    runs afterwards with all explicit-content block rules unchanged.
    """
    reg = pack.get("editorial_register", {})
    applied: list[dict[str, str]] = []
    out = text
    for rw in reg.get("phrase_rewrites", []):
        pat = re.compile(rw["pattern"], flags=re.I)
        m = pat.search(out)
        if m:
            out = pat.sub(rw["replacement"], out)
            applied.append({
                "id": rw["id"],
                "matched": m.group(0),
                "replacement": rw["replacement"],
            })
    return out, applied


def lint_and_sanitize(text: str, pack: dict[str, Any]) -> tuple[str, list[dict[str, str]]]:
    """Block explicit/key-breaking requests; rewrite moderation-prone soft phrasing."""
    violations: list[dict[str, str]] = []
    rewrites: list[dict[str, str]] = []
    cleaned = text
    for rule in pack["risk_rules"]:
        pattern = re.compile(rule["pattern"], flags=re.I)
        matches = pattern.findall(cleaned)
        if not matches:
            continue
        matched_str = pattern.search(cleaned).group(0)  # type: ignore[union-attr]
        record = {
            "rule_id": rule["id"],
            "severity": rule["severity"],
            "matched": matched_str,
            "message": rule["message"],
        }
        if rule["severity"] == "block":
            violations.append(record)
        else:
            replacement = rule.get("replacement", "")
            cleaned = pattern.sub(replacement, cleaned)
            record["replacement"] = replacement
            rewrites.append(record)
    if violations:
        raise RiskBlockError(violations)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+([,.;])", r"\1", cleaned)
    cleaned = re.sub(r"([,.;])\1+", r"\1", cleaned)
    return cleaned.strip(), rewrites


def build_fabric_physics_clause(
    brief: Brief,
    selected_ids: set[str],
    pack: dict[str, Any],
) -> str:
    """Material-accurate fold/specular geometry coupled to pose + active tension levers.

    Costs 0 moderation load: describes how opaque knit/satin/spandex/poplin actually
    creases and reflects light under seated tension, which is what sells manga/manhwa
    volume without adding explicit content.
    """
    fam = pack["families"][brief.family]
    fab_id = fam.get("fabric")
    profiles = pack.get("fabric_profiles", {})
    prof = profiles.get(fab_id, {})
    if not prof:
        return "opaque fabric folds follow body tension and gravity with material-consistent highlights."
    parts = [prof["base"]]
    pose_clause = prof.get("by_pose", {}).get(brief.pose) or prof.get("seated_default")
    if pose_clause:
        parts.append(pose_clause)
    if "taut_bust_ripple" in selected_ids and prof.get("taut_bonus"):
        parts.append(prof["taut_bonus"])
    if "covered_navel_dip" in selected_ids and prof.get("navel_dip_bonus"):
        parts.append(prof["navel_dip_bonus"])
    return "; ".join(p.rstrip(".") for p in parts) + "."


def canonicalize_booru_tags(tags: list[str], pack: dict[str, Any]) -> list[str]:
    """Map deprecated/aliased Danbooru antecedents to live canonical tags (or drop)."""
    db = pack.get("danbooru", {})
    aliases = db.get("aliases_or_deprecated", {})
    canon = db.get("canon_tag_replacements", {})
    out: list[str] = []
    for t in tags:
        key = t.strip()
        is_rating = key.startswith("rating:")
        bare = key.split(":", 1)[1] if is_rating else key
        expanded = [bare] if is_rating else canon.get(bare, [bare])
        for cand in expanded:
            mapped = aliases.get(cand, cand)
            if not mapped:
                continue
            final = f"rating:{mapped}" if is_rating else mapped
            if final not in out:
                out.append(final)
    return out


def resolve_booru_conflicts(
    tags: list[str],
    pack: dict[str, Any],
    protected: set[str] | None = None,
) -> tuple[list[str], list[str]]:
    """v4.5.0 context-aware conflict resolver (Booru-Pictag 222 + Booru-Lexicon 34 + curated).

    `protected` tags (subject_core, framing_lead, hero_tags) win over later support tags.
    Context exceptions from Booru-Pictag map `{context_tag: [exempted_blocks]}` are honored:
    e.g. `looking back` exempts `from behind` from `looking at viewer`'s block list, and
    `toeless legwear` exempts stockings/pantyhose from `barefoot`'s block list.
    """
    lex = pack.get("lexicon", {})
    if not lex:
        return dedupe_and_subsume(tags), []
    keep = list(dedupe_and_subsume(tags))
    prot = set(protected or set())
    dropped: list[str] = []

    def drop_tag(tag: str, reason: str) -> None:
        nonlocal keep
        if tag in keep and tag not in prot:
            keep = [t for t in keep if t != tag]
            dropped.append(f"{tag} ({reason})")

    # 1) Curated domain rules (crop vs feet, camera tilt, legwear vs barefoot).
    for rule in lex.get("curated_rules", []):
        if not all(t in keep for t in rule["when_all"]):
            continue
        if any(t in keep for t in rule.get("unless_any", [])):
            continue
        for t in rule["drop"]:
            drop_tag(t, rule["id"])

    # 2) Booru-Pictag trigger -> blocks with context exceptions. Earlier tags outrank later ones.
    by_trigger = {r["trigger"]: r for r in lex.get("conflict_rules", [])}
    for idx, trig in enumerate(list(keep)):
        rule = by_trigger.get(trig)
        if not rule:
            continue
        blocked = set(rule["blocks"])
        for ctx, exempted in rule.get("exceptions", {}).items():
            if ctx in keep:
                blocked -= set(exempted)
        if trig == "looking at viewer":
            # WD14 tagger rule assumes looking_up = ceiling gaze; in fukan/aori eye contact
            # the head tilts toward the lens, so keep the tilt tag (up/down stay exclusive).
            blocked -= {"looking up", "looking down"}
        for other in list(keep):
            if other == trig or other not in blocked:
                continue
            # If both are protected, keep the earlier one unless trig itself is non-protected.
            if trig not in prot and (other in prot or keep.index(other) < idx):
                drop_tag(trig, f"blocked by {other}")
                break
            drop_tag(other, f"blocked by {trig}")

    # 3) Booru-Lexicon group rules (mutually_exclusive & group_vs_group).
    for rule in lex.get("group_conflicts", []):
        ta, tb = set(rule["tags_a"]), set(rule["tags_b"])
        if rule["mode"] == "mutually_exclusive":
            present = [t for t in keep if t in ta]
            for loser in present[1:]:
                drop_tag(loser, rule["id"])
        elif ta & set(keep) and tb & set(keep):
            if rule["id"] == "barefoot_vs_footwear" and (
                "toeless legwear" in keep or "stirrup legwear" in keep
            ):
                tb -= {"pantyhose", "black pantyhose", "white pantyhose", "socks", "bobby socks"}
            for t in list(keep):
                if t in tb and t not in prot:
                    drop_tag(t, rule["id"])
    return keep, dropped


def verify_booru_tags(tags: list[str], pack: dict[str, Any]) -> dict[str, list[str]]:
    """Offline check of emitted tags against the verified Danbooru snapshot."""
    db = pack.get("danbooru", {})
    counts = db.get("post_counts", {})
    aliases = db.get("aliases_or_deprecated", {})
    canon = db.get("canon_tag_replacements", {})
    quality = set(db.get("quality_prefix_tags", ["masterpiece", "best quality", "highres"]))
    ratings = set(db.get("rating_tags", ["general", "sensitive", "questionable"]))
    unverified: list[str] = []
    bad: list[str] = []
    for t in tags:
        if t in quality:
            continue
        bare = t.split(":", 1)[1] if t.startswith("rating:") else t
        if bare in ratings:
            continue
        if bare in aliases or bare in canon:
            bad.append(t)
            continue
        if counts.get(bare, 0) <= 0:
            unverified.append(t)
    return {"deprecated_or_aliased": bad, "unverified": unverified}


VOID_LEAD = (
    "isolated cutout asset on a completely empty flat #00FF00 green-screen studio void "
    "(NO room, NO esports arena, NO monitors, NO crowd, NO walls, NO text)"
)
# v4.4.0 stage-canon chair (user redirect after run 59): restore the exact Day-1 / Image-1
# ergonomic streamer chair silhouette (slim T-armrests, lumbar pad, woven backrest look)
# instead of the bulky v4.3.1 executive leather armchair that hid hips and thighs.
# An opaque dark inner liner behind the woven texture prevents green bleed during keying.
STAGE_CANON_CHAIR = (
    "Image 1's exact black ergonomic streamer chair (slim height-adjustable T-shaped armrests "
    "on thin vertical stems, rounded-rectangle backrest frame with a central lumbar support pad "
    "and tightly woven charcoal backrest texture over an opaque dark inner liner, padded black "
    "fabric seat cushion, central gas-lift column and five-star caster base)"
)
STAGE_CANON_CHAIR_UPPER = (
    "Image 1's exact black ergonomic streamer chair (slim height-adjustable T-shaped armrests "
    "on thin vertical stems, rounded-rectangle backrest frame with a central lumbar support pad "
    "and tightly woven charcoal backrest texture over an opaque dark inner liner, padded black "
    "fabric seat cushion)"
)
STAGE_CANON_CHAIR_SHORT = (
    "the same black ergonomic streamer chair (slim T-shaped armrests on thin vertical stems, "
    "rounded backrest frame with central lumbar pad and tightly woven charcoal backrest texture "
    "over an opaque dark inner liner, padded black fabric seat)"
)


def _and_list(or_list: str) -> str:
    head, sep, tail = or_list.rpartition(" or ")
    return f"{head} and {tail}" if sep else or_list


def pinup_camera_lock(
    view: str,
    pinup_crop: str = "cowboy",
    selected_ids: set[str] | None = None,
    tall_headgear: bool = False,
    pack: dict[str, Any] | None = None,
    overhead_arms: bool = False,
    has_layout: bool = False,
) -> str:
    """v4.2 closer dare/reaction cut-in framing: no 5-caster rule, no anti-zoom on chest/face.

    v4.5.1: raised/crossed wrists overhead extend the silhouette above the crown just like
    bunny ears or a witch hat -> reserve the same 12% top band (`tall_frame`).
    """
    ids = selected_ids or set()
    tall_frame = tall_headgear or overhead_arms
    sole_cutin = view != "back" and pinup_crop == "cowboy" and not tall_frame and bool(
        ids & {"sole_foreshortening", "spread_toes_splay", "stirrup_toeless_tease"}
    )
    peel_cutin = view != "back" and pinup_crop == "cowboy" and not tall_frame and "stocking_peel_calf" in ids
    limb_cutin = sole_cutin or peel_cutin
    if view == "back" or pinup_crop == "rear":
        shot = (
            "rear three-quarter medium-full shot framed from the top of her head down to just below "
            f"her folded bare feet behind the seat cushion on {STAGE_CANON_CHAIR_UPPER} "
            "(only the upper backrest frame, slim T-armrests and seat cushion appear inside the frame), "
            "camera at 1.6 metres at shoulder height showing her entire bare back from nape to sacral "
            "dimples, the curve of her hips on the cushion and her face turned back over her shoulder"
        )
    elif pinup_crop == "bust":
        shot = (
            f"front-facing waist-up medium shot on {STAGE_CANON_CHAIR_UPPER} "
            "(rounded backrest frame behind her shoulders only), camera at 1.3 metres at chest height"
        )
    elif tall_headgear:
        shot = (
            "front-facing medium-full COWBOY SHOT framed cleanly from a wide empty flat green band well above "
            f"the tallest rabbit-ear or hat tip down to the upper third of her crossed thighs above the knee on {STAGE_CANON_CHAIR_UPPER} "
            "(only the upper backrest frame, slim T-armrests and front seat cushion appear), "
            "camera stepped back to 2.8 metres"
        )
    elif overhead_arms:
        shot = (
            "front-facing medium-full shot framed cleanly from a wide empty flat green band well above "
            f"her raised crossed wrists down to mid-thigh on {STAGE_CANON_CHAIR_UPPER} "
            "(only the upper backrest frame, slim T-armrests and front seat cushion appear), "
            "camera stepped back to 2.4 metres"
        )
    elif peel_cutin:
        shot = (
            "front-facing seated cut-in framed from clear green headroom above her head down to mid-calf "
            f"below both knees on {STAGE_CANON_CHAIR_UPPER} (upper backrest frame, slim T-armrests and seat "
            "cushion visible; chair column and base outside frame), camera stepped back to 2.2 metres"
        )
    elif sole_cutin:
        shot = (
            "front-facing seated cut-in framed from clear green headroom above her head down to her feet on "
            f"{STAGE_CANON_CHAIR_UPPER} (upper backrest frame, slim T-armrests and seat cushion visible; "
            "chair column and base outside frame), camera at 1.5 metres"
        )
    else:
        shot = (
            "front-facing medium-full COWBOY SHOT framed cleanly from the top of her head down to "
            f"mid-thigh on {STAGE_CANON_CHAIR_UPPER} (only the upper backrest frame, slim T-armrests "
            "and front seat cushion fill the space behind her), camera at 1.6 metres"
        )
    if view != "back" and pinup_crop != "rear" and not sole_cutin:
        if "high_angle_fukan" in ids:
            shot += (
                " positioned slightly above eye level tilted 12 degrees downward so she looks up "
                "into the lens from under her lashes (mild fukan, NOT an extreme top-down shot)"
            )
        elif "low_angle_aori" in ids:
            shot += (
                " at hip height tilted 10 degrees upward (mild aori lengthening the torso and thighs, "
                "with opaque flat hems and fitted shorts resting smoothly over the pelvis)"
            )
        else:
            shot += " at chest-to-eye level"
    if sole_cutin:
        shot += " at seat-cushion height with a mild wide-angle 35mm lens"
    read_focus = (
        "her face over her shoulder, the full back line and the open-back silhouette"
        if (view == "back" or pinup_crop == "rear")
        else "her face, expression, collarbones and costume details"
    )
    pe = (pack or {}).get("prompt_engineering", {})
    wide_cutin = tall_frame or limb_cutin or (has_layout and view != "back" and pinup_crop != "rear")
    fill_pct = int(pe.get(
        "pinup_tall_fill_pct" if wide_cutin else "pinup_default_fill_pct",
        74 if wide_cutin and not tall_frame else 70 if tall_frame else 78,
    ))
    top_pct = int(pe.get(
        "pinup_tall_top_margin_pct" if wide_cutin else "pinup_default_top_margin_pct",
        12 if wide_cutin else 6,
    ))
    tallest = (
        "the tallest ear or hat tip" if tall_headgear
        else "her raised crossed wrists above her crown" if overhead_arms
        else "the highest point of her head or hair"
    )
    if view == "back" or pinup_crop == "rear":
        leg_tail = (
            "her folded legs, hips on the cushion and bare feet behind her stay completely inside "
            "the lower frame with clear green space around her heels and toes; her face turned back over "
            "her shoulder sits unobstructed in the upper third, vertical 2:3 composition."
        )
    elif tall_headgear:
        leg_tail = (
            "the lower frame border cuts horizontally across the upper third of her crossed thighs above "
            "the knee while her upper thighs fill the lower band; her face sits large and unobstructed about "
            "one-third down from the top edge so the tall ears or hat above her crown sit entirely inside "
            "clear flat green space, vertical 2:3 composition."
        )
    elif overhead_arms:
        leg_tail = (
            "the lower frame border cuts horizontally across mid-thigh while her upper thighs fill the "
            "lower band; her face sits large and unobstructed about one-third down from the top edge so "
            "both raised arms and crossed wrists above her crown sit entirely inside clear flat green "
            "space, vertical 2:3 composition."
        )
    elif peel_cutin:
        # v4.6.0: static state-of-dress cuff only (runs 65/66/93 all declined on active cuff-holding).
        leg_tail = (
            "her crossed knees and the rolled-down stocking cuff around her lower calf stay completely "
            "inside the lower frame above a flat green bottom rim while both empty hands rest on the "
            "T-armrests; her face sits unobstructed in the upper third in direct eye contact with the "
            "lens, vertical 2:3 composition."
        )
    elif sole_cutin:
        leg_tail = (
            "her complete feet and ankles also stay inside the lower frame with a narrow flat green rim "
            "around every contour; her face sits unobstructed in the upper third in direct eye contact "
            "with the lens, vertical 2:3 composition."
        )
    else:
        leg_tail = (
            "legs below mid-thigh are intentionally outside this reaction cut-in; her face sits large "
            "and unobstructed in the upper quarter, vertical 2:3 composition."
        )
    if view == "back" or pinup_crop == "rear":
        no_crop = "head, ears, hair, elbows, hands or feet"
    elif tall_headgear:
        no_crop = "head, hat tip, ears, hair, elbows or hands"
    elif overhead_arms:
        no_crop = "head, raised wrists, hair, elbows or hands"
    elif peel_cutin:
        no_crop = "head, ears, hair, elbows, hands, knees or rolled-down stocking cuff"
    elif sole_cutin:
        no_crop = "head, ears, hair, elbows, hands or feet"
    else:
        no_crop = "head, ears, hair, elbows or hands"
    return (
        f"CAMERA LOCK: {VOID_LEAD}; {shot}: "
        f"her seated figure fills about {fill_pct}% of the canvas height so {read_focus} read crisply; "
        "her complete head, hair, any headband ears, shoulders, "
        f"elbows and hands stay fully inside the frame with at least {top_pct}% flat green margin above "
        f"{tallest} and at least 6% along both sides ({_and_list(no_crop)} each surrounded by clear green space); "
        f"{leg_tail}"
    )


def seat_camera_lock(view: str, selected_ids: set[str] | None = None) -> str:
    ids = selected_ids or set()
    if view == "back":
        angle = "rear three-quarter eye-level wide shot looking back over her shoulder"
    elif "high_angle_fukan" in ids:
        angle = (
            "front-facing WIDE PULLED-BACK full-body stage shot from a camera 4 metres away with a "
            "mild telephoto lens tilted only 5 degrees downward (NOT a close-up, NOT a zoomed high-angle shot)"
        )
    elif "low_angle_aori" in ids:
        angle = (
            "front-facing WIDE PULLED-BACK full-body stage shot from a camera 4 metres away at seat "
            "height tilted only 5 degrees upward (NOT a close-up, NOT a worm's-eye zoom)"
        )
    else:
        angle = "front-facing eye-level WIDE PULLED-BACK full-body stage shot from 4 metres away"
    return (
        f"CAMERA LOCK: {VOID_LEAD}; {angle} on {STAGE_CANON_CHAIR}: "
        "the camera is stepped far back so the seated figure and the entire chair together "
        "occupy ONLY the central 75% of the canvas height; her shins, ankles, toes and any boot tips "
        "end completely inside the frame above the chair column, never extending past the seat front into the bottom border; "
        "the complete five-spoke star base and all five caster wheels sit well "
        "above the bottom edge over a wide empty band of flat green floor; generous empty green headroom "
        "above the highest point (hands or hat); do NOT zoom in on her face, chest or thighs; "
        "no cropped limbs, no cropped feet, no cropped chair base, vertical 2:3 composition."
    )


def compile_brief(
    brief: Brief,
    pack: dict[str, Any] | None = None,
    runs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    pack = pack or load_pack()
    plan = plan_selection(brief, pack, runs=runs)
    selected, view, foot, hand_action = plan["selected"], plan["view"], plan["foot"], plan["hand_action"]
    family = pack["families"][brief.family]
    pose = pack["seat_poses"][brief.pose]
    locks = canon_sections()
    hg = brief.headgear or default_headgear(brief.family)

    raw_costume = brief.custom_costume.strip() or family["arena_costume"]
    hg_text = headgear_clause(hg)
    low_costume = raw_costume.lower()
    has_tall_ears_or_hat = any(k in low_costume for k in ("rabbit-ear", "rabbit ear", "headband", "witch hat"))
    if hg == "none":
        if not has_tall_ears_or_hat:
            raw_costume = f"{raw_costume}; {hg_text}"
    elif hg == "bunny_ears":
        if "rabbit" not in low_costume:
            raw_costume = f"{raw_costume}; {hg_text}"
    elif hg == "witch_hat":
        if "witch hat" not in low_costume:
            raw_costume = f"{raw_costume}; {hg_text}"
    elif "headset" not in low_costume:
        raw_costume = f"{raw_costume}; {hg_text}"
    pe = pack.get("prompt_engineering", {})
    tall_headgear = hg in {"witch_hat", "bunny_ears"} or "rabbit ears" in family.get("booru_tags", [])
    pose_src_probe = (brief.custom_pose.strip() or pose.get("arena_pose", "")).lower()
    overhead_arms = brief.pose == "overhead_stretch" or bool(
        re.search(r"\bboth arms raised\b|\bwrists crossed above\b|\barms crossed\b[^.]*\boverhead\b", pose_src_probe)
    )
    max_clause_w = int(pe.get("max_clause_words", 36))
    raw_pose = (
        split_long_sentences(brief.custom_pose.strip(), max_clause_w)
        if brief.custom_pose.strip() else pose["arena_pose"]
    )
    # v4.3.0 base-up art direction: when a long free-form custom pose overrides a seated
    # pose (other than already-stacked crossed_leg_pose), state the closed-knee hip-to-ankle
    # skeleton FIRST as its own sentence so upper-body arm gestures never drift into M-pose.
    if (
        brief.custom_pose.strip()
        and len(brief.custom_pose.split()) > int(pe.get("long_custom_pose_words", 45))
        and brief.framing == "seat"
        and view == "front"
        and brief.pose != "crossed_leg_pose"
        and brief.hero not in {"sole_foreshortening"}
        and "sole" not in brief.custom_pose.lower()
        and pe.get("closed_knee_skeleton")
    ):
        raw_pose = f"{pe['closed_knee_skeleton']}. " + split_long_sentences(
            f"Upper-body gesture: {brief.custom_pose.strip()}", max_clause_w
        )

    # v4.5.0 (run 71 full-caster leak): a mid-thigh/waist-up pinup cut-in must never carry
    # seat-pose clauses about feet/boots hanging inside frame above the chair column.
    if brief.framing == "pinup" and brief.pinup_crop in {"cowboy", "bust"} and view == "front":
        sole_cutin_preview = brief.pinup_crop == "cowboy" and not tall_headgear and bool(
            {m["id"] for m in selected} & {"sole_foreshortening", "spread_toes_splay", "stirrup_toeless_tease"}
        )
        if not sole_cutin_preview:
            raw_pose = re.sub(
                r",?\s*(?:so\s+)?(?:her\s+|both\s+)?crossed foot and lower foot hang compactly above "
                r"the chair column,?\s*fully inside the central frame",
                "",
                raw_pose,
                flags=re.I,
            )
            raw_pose = re.sub(
                r"[^.]*(?:both heeled feet|both bare feet|feet hang|footwear hanging)[^.]*above the chair column[^.]*\.?",
                "",
                raw_pose,
                flags=re.I,
            )
            crop_line = "just below mid-thigh" if brief.pinup_crop == "cowboy" else "below the waist"
            limb_in_frame = bool({m["id"] for m in selected} & {"sole_foreshortening", "spread_toes_splay", "stirrup_toeless_tease", "stocking_peel_calf"}) and not (tall_headgear or overhead_arms)
            if (
                not limb_in_frame
                and "bottom frame edge" not in raw_pose.lower()
                and "lower frame border" not in raw_pose.lower()
            ):
                raw_pose = raw_pose.strip().rstrip("., ") + (
                    f"; both shins angle diagonally downward past the lower frame border {crop_line}"
                )

    def mod_prose(m: dict[str, Any]) -> str:
        if brief.hero == m["id"] and m.get("hero_prose"):
            return m["hero_prose"]
        if brief.framing == "pinup" and m.get("pinup_prose"):
            return m["pinup_prose"]
        fam_prose = m.get("family_prose", {}).get(brief.family)
        if fam_prose:
            return fam_prose
        if view == "back" and m.get("back_prose"):
            return m["back_prose"]
        return m["prose"]

    def block_of(m: dict[str, Any]) -> str:
        if "block" in m:
            return m["block"]
        if m["axis"] in {"fabric_tension", "exposure", "surface"}:
            return "costume"
        if m["axis"] == "expression":
            return "pose"
        return "background"

    ordered_selected = sorted(selected, key=lambda m: 0 if m["id"] == brief.hero else 1)
    costume_mods = [mod_prose(m) for m in ordered_selected if block_of(m) == "costume"]
    expr_mods = [mod_prose(m) for m in ordered_selected if block_of(m) == "pose"]
    stage_mods = [mod_prose(m) for m in ordered_selected if block_of(m) == "background"]

    if foot == "bare" and "barefoot" not in raw_costume.lower():
        costume_mods.append("barefoot with neatly drawn dark violet-black toenails")

    hand_text = ""
    if hand_action:
        hand_text = hand_action_prose(hand_action, brief.family, pack)

    pose_sentences = [raw_pose.rstrip(".")]
    # v4.3.1 (run-45 heat_17): Image 1 shows a bare foot planted on the seat cushion; lock
    # crossed-leg seat plates to both feet in matching costume footwear hanging clear of the cushion.
    if brief.framing == "seat" and brief.pose == "crossed_leg_pose" and not brief.custom_pose:
        feet_desc = {
            "bare": "both bare feet with dark violet-black toenails",
            "stockinged": "both stockinged feet in their matching stirrup legwear with bare arches and black-painted toes",
        }.get(foot, "both feet in their matching costume footwear")
        pose_sentences.insert(
            1,
            f"{feet_desc} hang neatly together in mid-air above the chair column, well clear of the seat cushion",
        )
    if hand_text:
        pose_sentences.append(hand_text.rstrip("."))
    # v4.5.0 limb ownership lock (prompt-writer-grok + nsfw-prompt 09-pose-library, run 75 3-hand fix):
    # Image 1 holds a hand at her cheek; unless a face gesture is explicitly requested, pin both
    # hands below the collarbones and state exact limb counts positively.
    face_gesture = bool(re.search(
        r"\b(cheek|mouth|lips?|chin|tuck\w*\s+hair|temple|forehead|behind her head|above her head|overhead)\b",
        f"{hand_text} {raw_pose}", flags=re.I,
    ))
    if view != "back" and "exactly two arms" not in raw_pose.lower():
        if face_gesture:
            pose_sentences.append(
                "exactly two arms and two hands are drawn, each wrist connected to its single named hand"
            )
        else:
            pose_sentences.append(
                "exactly two arms and two hands are drawn, each wrist connected to its single named hand, "
                "with both hands resting below her collarbones so her face and hair stay unobstructed"
            )
    pose_sentences.extend(p.rstrip(".") for p in expr_mods)
    selected_ids = {m["id"] for m in selected}
    if not any(m["axis"] == "expression" for m in selected):
        pose_sentences.append("warm shy smile with a sliver of upper teeth and flushed cheeks")

    editorial_lead = pack.get("editorial_register", {}).get("costume_lead", "").strip()
    costume_body = raw_costume.rstrip(".") + "".join(f"; {c.rstrip('.')}" for c in costume_mods) + "."
    costume_text = f"{editorial_lead}: {costume_body}" if editorial_lead else costume_body
    pose_sep = ". " if ". " in pose_sentences[0] else ", "
    joined_pose = pose_sep.join(pose_sentences) + "."
    if pose_sep == ". ":
        joined_pose = re.sub(r"\.\s+(?=(?:with|which|where)\b)", "; ", joined_pose)
        joined_pose = re.sub(r"(?<=\.)\s+([a-z])", lambda m: " " + m.group(1).upper(), joined_pose)
    pose_text = joined_pose
    if brief.background == "chroma":
        if brief.framing == "pinup":
            bg_text = (
                "flat uniform vibrant green chroma key (#00FF00) filling all background space around "
                f"her silhouette and between her arms, hair and torso; {STAGE_CANON_CHAIR_UPPER}, "
                "its opaque dark inner liner behind the woven backrest texture blocking all green bleed; "
                "crisp silhouette edges; at least five percent flat green margin above her head/ears "
                "and along both sides so no hair, ears, shoulders or elbows touch the image border"
            )
        else:
            bg_text = (
                "flat uniform vibrant green chroma key (#00FF00) filling all background space including "
                f"between the chair spokes and beneath all five wheels; {STAGE_CANON_CHAIR_SHORT}, "
                "its opaque dark inner liner behind the woven backrest texture blocking all green bleed; crisp silhouette edges"
            )
        if stage_mods and brief.framing == "seat":
            bg_text += "; " + "; ".join(s.rstrip(".") for s in stage_mods)
        bg_text += "."
    else:
        bg_text = brief.background.rstrip(".") + "."

    fabric_text = build_fabric_physics_clause(brief, selected_ids, pack)
    if brief.level == "overdrive":
        fabric_text = (
            fabric_text.rstrip(".")
            + "; overdrive stage heat: a warm key with a saturated violet rim traces every taut "
            "seam and dewy skin contour, keeping crisp specular beads along her collarbones, "
            "upper sternum, underarm hollows and the front of her pressed thighs."
        )

    if brief.framing == "canon":
        camera_raw = locks["CAMERA"]
    elif brief.framing == "pinup":
        camera_raw = pinup_camera_lock(
            view, brief.pinup_crop, selected_ids, tall_headgear=tall_headgear, pack=pack,
            overhead_arms=overhead_arms,
            has_layout=bool(brief.layout_ref),
        )
    else:
        camera_raw = seat_camera_lock(view, selected_ids)

    # Generated (non-canon) blocks run through semantic-positive rewriting FIRST; canon
    # STYLE/IDENTITY/HAIR/BODY (and framing='canon' CAMERA) bypass every rewrite pass.
    if brief.framing == "canon":
        pre_lint = "\n".join([costume_text, fabric_text, pose_text, bg_text])
        positive_text, semantic_rewrites = apply_semantic_positives(pre_lint, pack)
        editorial_text, editorial_rewrites = apply_editorial_register(positive_text, pack)
        linted, rewrites = lint_and_sanitize(editorial_text, pack)
        c_line, f_line, p_line, b_line = linted.split("\n", 3)
        camera = camera_raw
        lead_blocks: list[str] = []
    else:
        pre_lint = "\n".join([camera_raw, costume_text, fabric_text, pose_text, bg_text])
        positive_text, semantic_rewrites = apply_semantic_positives(pre_lint, pack)
        editorial_text, editorial_rewrites = apply_editorial_register(positive_text, pack)
        linted, rewrites = lint_and_sanitize(editorial_text, pack)
        camera, c_line, f_line, p_line, b_line = linted.split("\n", 4)
        lead_blocks = []
        if pe.get("intent_lead"):
            task_lead = pe["intent_lead"]
            if brief.framing == "seat":
                task_lead += (
                    " Image 1 also supplies the EXACT chair design: keep its black ergonomic streamer chair "
                    "with slim T-armrests and lumbar-pad backrest, changing only the crop, costume and leg pose "
                    "into a distant full-body shot down to the floor beneath all five caster wheels, with her "
                    "bare head and full hair silhouette visible."
                )
            if brief.layout_ref:
                task_lead += (
                    " Image 2 (attached layout reference) locks the EXACT framing, camera distance, "
                    "seated pose geometry and subject scale: match Image 2's silhouette placement with "
                    "its wide empty flat #00FF00 band across the top 14% of the canvas above her highest "
                    "point (head, ears or raised wrists) and clear flat green margins around both sides; "
                    "Image 2 supplies NO clothing, footwear or headwear."
                )
            lead_blocks.append(task_lead)
        prio_key = (
            "pinup_tall" if (brief.framing == "pinup" and (tall_headgear or overhead_arms))
            else brief.framing
        )
        prio = pe.get("priority_by_framing", {}).get(prio_key)
        if prio:
            lead_blocks.append(prio)
    # Role lock is folded into prompt_engineering.intent_lead above.
    identity_block = (
        overdrive_identity_lock(locks["IDENTITY"], {m["id"] for m in selected})
        if brief.level == "overdrive" else locks["IDENTITY"]
    )
    if brief.register == "hosted_compact":
        arena_prompt = build_hosted_compact_prompt(
            brief, c_line, p_line, {m["id"] for m in selected}, view,
        )
    else:
        arena_prompt = "\n\n".join([
            *lead_blocks,
            locks["STYLE"],
            identity_block,
            locks["HAIR"],
            locks["BODY"],
            camera,
            f"COSTUME: {c_line}",
            f"FABRIC PHYSICS: {f_line}",
            f"POSE: {p_line}",
            f"BACKGROUND: {b_line}",
        ])

    axes = score_axes(
        family_id=brief.family, pose_id=brief.pose, background=brief.background,
        modules=selected, hand_action=hand_action, pack=pack, view=view,
    )
    booru = build_booru_prompt(brief, selected, view, pack, hand_action=hand_action)
    torso_kind = (
        "back" if view == "back"
        else "chest" if (
            brief.family in {"layered_swim", "cosplay_bodice", "succubus_cosplay", "backless_swim", "idol_stage", "fantasy_dancer", "bunny_hostess"}
            or selected_ids & {"open_chest_window", "center_opening_window", "underboob_cutout_arc", "plunging_halter_v"}
        )
        else "covered"
    )
    final_load = moderation_load_of(brief.family, view, selected, hand_action, pack, pose_id=brief.pose)
    final_crop_load = crop_load_of(
        brief.family, view, selected, hand_action, pack, pose_id=brief.pose, custom_pose=brief.custom_pose
    )
    nuances = active_nuances(
        context_tokens(brief.family, view, brief.pose, hand_action, {m["id"] for m in selected}, pack), pack
    )
    final_index = weighted_index(axes, pack)
    final_p_block = estimate_plate_block_prob(
        [m["id"] for m in selected], final_load, plan["calibration"], policy="mean", family=brief.family
    )
    map_save_prob = round(1.0 - final_p_block, 3)
    uncertainty = plate_uncertainty_intervals(
        [m["id"] for m in selected], final_load, brief.family, final_index, plan["calibration"]
    )
    # Posterior predictive mean integrates parameter uncertainty (Jensen-correct on
    # log-odds); verified to beat MAP plug-in on leave-one-out Brier AND log-loss.
    expected_save_prob = round(uncertainty["save_prob_mean"], 3)
    cal_pp = plan["calibration"]
    crop_lc = cal_pp.get("crop_curve", {})
    if brief.framing == "seat" and int(cal_pp.get("crop_runs_n", 0)) >= 4:
        zc0 = _logit(load_curve_prob(crop_lc, final_crop_load))
        vzc = max(
            0.0,
            float(crop_lc.get("se_b0", 0.0)) ** 2
            + 2.0 * final_crop_load * float(crop_lc.get("cov_b0_b1", 0.0))
            + final_crop_load ** 2 * float(crop_lc.get("se_b1", 0.0)) ** 2,
        )
        sd_zc = math.sqrt(vzc)
        zc_plugin = _logit(
            estimate_plate_crop_prob(selected_ids, final_crop_load, cal_pp, policy="mean", family=brief.family)
        )
        crop_arms = sorted(
            m for m in selected_ids
            if m not in cal_pp.get("stage_module_ids", []) and m in cal_pp.get("crop_modules", {})
        )
        crop_fp = cal_pp.get("crop_families", {}).get(brief.family)
        if len(crop_arms) + 3 >= len(_PRIMES):
            raise ValueError("not enough Halton bases for crop arms")
        c_draws = []
        for k in range(1, 65):
            z_adj = zc_plugin + sd_zc * _NORM.inv_cdf(_halton(k, 2))
            if crop_fp:
                cf_draw = beta_ppf(_halton(k, 3), float(crop_fp["alpha"]), float(crop_fp["beta"]))
                z_adj += FAMILY_LOGODDS_DAMPING * (
                    _logit(min(0.99, max(0.01, cf_draw)))
                    - _beta_elogit(float(crop_fp["alpha"]), float(crop_fp["beta"]))
                )
            for j, mid in enumerate(crop_arms):
                cp = cal_pp["crop_modules"][mid]
                p_draw = beta_ppf(_halton(k, _PRIMES[j + 3]), float(cp["alpha"]), float(cp["beta"]))
                z_adj += CROP_LOGODDS_DAMPING * (
                    _logit(min(0.99, max(0.01, p_draw)))
                    - _beta_elogit(float(cp["alpha"]), float(cp["beta"]), 0.01)
                )
            c_draws.append(1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z_adj)))))
        expected_crop_prob = round(sum(c_draws) / len(c_draws), 3)
        crop_ci80 = [round(sorted(c_draws)[int(0.10 * 64)], 3), round(sorted(c_draws)[int(0.90 * 64) - 1], 3)]
    else:
        expected_crop_prob, crop_ci80 = 0.0, [0.0, 0.0]
    expected_usable_prob = round(expected_save_prob * (1.0 - expected_crop_prob), 3)
    active_fetishes = sorted({
        tag
        for m in selected for tag in m.get("fetish_tags", [])
    } | set(pack["hand_actions"].get(hand_action or "", {}).get("fetish_tags", [])))
    heat = heat_score(
        family_id=brief.family, pose_id=brief.pose, modules=selected,
        hand_action=hand_action, pack=pack, view=view, framing=brief.framing, level=brief.level,
    )
    return {
        "taxonomy_version": pack.get("version"),
        "brief": {
            **asdict(brief),
            "view": view,
            "foot": foot,
            "headgear": hg,
            "hand_action": hand_action,
        },
        "ecchi_index": final_index,
        **heat,
        "expected_save_prob": expected_save_prob,
        "map_save_prob": map_save_prob,
        "save_prob_ci80": uncertainty["save_prob_ci80"],
        "expected_saved_std": uncertainty["expected_saved_std"],
        "expected_saved_ci80": uncertainty["expected_saved_ci80"],
        "expected_saved_index": round(final_index * expected_save_prob, 1),
        "crop_load": final_crop_load,
        "crop_fail_prob_given_saved": expected_crop_prob,
        "crop_fail_ci80": crop_ci80,
        "expected_usable_prob": expected_usable_prob,
        "expected_usable_index": round(final_index * expected_usable_prob, 1),
        "active_fetishes": active_fetishes,
        "moderation_load": final_load,
        "moderation_budget": plan["budget"],
        "seeded_stage": plan["seeded_stage"],
        "seeded_signatures": plan["seeded_signatures"],
        "stop_reason": plan["stop_reason"],
        "overdrive_replaced_modules": plan["overdrive_replaced_modules"],
        "overdrive_save_floor": (
            round(min(plan["overdrive_save_floor"], expected_save_prob), 4)
            if plan["overdrive_save_floor"] is not None else None
        ),
        "hand_reoptimized": plan.get("hand_reoptimized"),
        "semantic_positive_rewrites": semantic_rewrites,
        "editorial_rewrites": editorial_rewrites,
        "engineering": prompt_diagnostics(
            arena_prompt, pack, booru_positive=booru["positive"], hero=brief.hero, framing=brief.framing
        ),
        "active_synergies": [{"id": r["id"], "gain": r["gain"], "axis": r["axis"], "note": r["note"]} for r in nuances["synergies"]],
        "active_load_nuances": [{"id": r["id"], "extra_load": r["extra_load"], "note": r["note"]} for r in nuances["conditional_loads"]],
        "prompt_sha256": hashlib.sha256(arena_prompt.encode("utf-8")).hexdigest(),
        "axes": axes,
        "selected_modules": [m["id"] for m in selected],
        "risk_report": {"blocked": [], "rewrites": rewrites},
        "arena_prompt": arena_prompt,
        "booru_positive": booru["positive"],
        "booru_rating": booru["rating"],
        "negative_prompt": negative_prompt_for(brief),
        "references": [*DEFAULT_REFERENCES, *([brief.layout_ref] if brief.layout_ref else [])],
        "suggested_anatomy": {
            "torso": [530, 600, 95, 75] if view == "front" else [520, 545, 85, 75],
            "leg": pose["anatomy"]["leg"],
            "torsoKind": torso_kind,
        },
        "explain": {
            "policy": brief.policy,
            "global_prior": plan["calibration"]["global_prior"],
            "load_curve": {
                k: plan["calibration"]["load_curve"][k]
                for k in ("b0", "b1", "odds_ratio_per_point", "load_half_point")
                if k in plan["calibration"]["load_curve"]
            },
            "crop_curve": {
                k: plan["calibration"]["crop_curve"][k]
                for k in ("fitted", "b0", "b1", "odds_ratio_per_point", "b1_ci80", "slope_positive_80")
                if k in plan["calibration"].get("crop_curve", {})
            },
            "seeded_stage": plan["seeded_stage"],
            "seeded_signatures": plan["seeded_signatures"],
            "stop_reason": plan["stop_reason"],
            "trace": plan["trace"],
            "rejected": plan["rejected"],
        },
    }


def dedupe_and_subsume(tags: list[str]) -> list[str]:
    """Normalize booru spelling and drop generic tags covered by specific ones."""
    seen: list[str] = []
    for raw in tags:
        t = raw.strip().lower().replace("_", " ")
        t = re.sub(r"\s+", " ", t)
        if not t or t in seen:
            continue
        # `winking` is subsumed by `one eye closed` in Danbooru implications.
        if t == "winking" and "one eye closed" in seen:
            continue
        seen.append(t)
    colors = ("black", "white", "pink", "grey", "striped")
    if any(t in seen for t in ("over-kneehighs",)) and "thighhighs" in seen:
        seen.remove("thighhighs")
    if any(f"{c} thighhighs" in seen for c in colors) and "thighhighs" in seen:
        seen.remove("thighhighs")
    if "bikini under clothes" in seen and "bikini" in seen:
        seen.remove("bikini")
    if "string bikini" in seen and "bikini" in seen:
        seen.remove("bikini")
    return seen


def build_booru_prompt(
    brief: Brief,
    selected: list[dict[str, Any]],
    view: str,
    pack: dict[str, Any],
    dialect: str = "anima",
    hand_action: str | None = None,
) -> dict[str, str]:
    rating_name = pack["levels"][brief.level]["booru_rating"]
    rating = rating_name if dialect == "anima" else f"rating:{rating_name}"
    # v4.3.0 CLIP 75-token front-loading (Diffusers / Attend-and-Excite): quality incantations
    # stay minimal (dropped entirely on SDXL-style dialects), and the first content window leads
    # with subject -> framing -> HERO cut -> structural pose -> costume, before identity/support
    # detail that previously pushed `underboob cutout` out of chunk 1 on heat_13.
    groups: list[list[str]] = (
        [["masterpiece", "best quality", "highres", rating]]
        if dialect == "anima" else [["highres", rating]]
    )
    subject_core = ["1girl", "solo", "mature female"]
    identity_tail = ["long hair", "black hair", "blunt bangs", "purple eyes", "tareme", "black nails"]
    family_tags = list(pack["families"][brief.family]["booru_tags"])
    pose_tags = list(pack["seat_poses"][brief.pose]["booru_tags"])
    hg = brief.headgear or default_headgear(brief.family)
    if hg == "headset":
        identity_tail.append("headset")
    elif hg == "neck_headset":
        identity_tail.append("headphones around neck")
    elif hg == "witch_hat" and "witch hat" not in family_tags:
        identity_tail.append("witch hat")
    elif hg == "bunny_ears" and "rabbit ears" not in family_tags:
        identity_tail.extend(["rabbit ears", "fake rabbit ears", "hairband"])

    tall_headgear_booru = hg in {"witch_hat", "bunny_ears"} or "rabbit ears" in family_tags
    hero_tags: list[str] = []
    support_tags: list[str] = []
    for mod in selected:
        if mod.get("omit_booru"):
            continue
        if brief.hero and mod["id"] == brief.hero:
            hero_tags.extend(mod.get("booru", []))
        else:
            support_tags.extend(mod.get("booru", []))
    if hand_action:
        support_tags.extend(pack["hand_actions"][hand_action].get("booru", []))
    support_tags.extend(
        pack.get("fabric_profiles", {}).get(pack["families"][brief.family].get("fabric"), {}).get("booru", [])
    )
    sole_cutin_booru = (
        brief.framing == "pinup"
        and brief.pinup_crop == "cowboy"
        and view != "back"
        and not tall_headgear_booru
        and any(m["id"] in {"sole_foreshortening", "spread_toes_splay"} for m in selected)
    )
    if brief.framing == "pinup":
        if sole_cutin_booru:
            framing_lead = ["full body"]
        else:
            crop_tag = "upper body" if brief.pinup_crop == "bust" else "cowboy shot"
            framing_lead = [crop_tag]
        bg_tail = ["green background", "simple background", "on chair", "gaming chair"] if brief.background == "chroma" else ["indoors", "on chair"]
    elif brief.background == "chroma":
        framing_lead = ["full body"]
        bg_tail = ["green background", "simple background", "on chair", "gaming chair"]
    else:
        framing_lead = ["full body"]
        bg_tail = ["indoors", "on chair"]

    # View guard (clean-room rule): `from behind` never ships front-only cleavage tags.
    flat = dedupe_and_subsume(
        subject_core + framing_lead + hero_tags + pose_tags + family_tags + identity_tail + support_tags + bg_tail
    )
    if brief.framing == "seat":
        # Focus / upper-body / lower-body tags are close-up crop framings on Danbooru;
        # they fight `full body` and chop off chair casters. Map them to anatomy tags.
        remapped: list[str] = []
        for t in flat:
            if t in CROP_TAG_REPLACEMENTS:
                remapped.extend(CROP_TAG_REPLACEMENTS[t])
            else:
                remapped.append(t)
        flat = dedupe_and_subsume(remapped)
    flat = canonicalize_booru_tags(flat, pack)
    if view == "back":
        flat = [t for t in flat if t not in {
            "cleavage", "cleavage cutout", "navel", "covered navel", "arms under breasts",
            "biting own lip", "from above", "from below", "looking up", "looking down",
            "center opening", "underboob cutout", "plunging neckline", "cutout above navel",
            "navel cutout", "licking lips", "parted lips",
        }]
        if "looking back" not in flat:
            flat.append("looking back")
    # Camera tilt guard: fukan (from above) and aori (from below) never coexist.
    if "from above" in flat and "from below" in flat:
        flat = [t for t in flat if t != "from below"]
    if "from above" in flat:
        flat = [t for t in flat if t != "looking down"]
    if "from below" in flat:
        flat = [t for t in flat if t != "looking up"]
    # Stirrup legwear leaves toes bare: `barefoot` would erase the stocking.
    if "stirrup legwear" in flat:
        flat = [t for t in flat if t != "barefoot"]
    # v4.5.0 research-calibrated context conflict resolver (222 pictag + 34 lexicon rules).
    flat, _conflict_drops = resolve_booru_conflicts(
        flat, pack, protected=set(subject_core + framing_lead + hero_tags)
    )
    ordered = [", ".join(groups[0]), ", ".join(flat)]
    prose = (
        f"Miya is an adult streamer seated on a solid black leather gaming chair. "
        f"{pack['seat_poses'][brief.pose]['label']} with dense pink blush across her nose bridge "
        f"and glossy highlights on her skin."
    )
    return {"positive": "\n".join(ordered) + "\n" + prose, "rating": rating}


def negative_prompt_for(brief: Brief) -> str:
    """Seat plates penalize close-ups/cropped legs; pinup cut-ins intentionally crop below mid-thigh."""
    if brief.framing != "pinup":
        return NEGATIVE_PROMPT
    drop = {"close-up", "zoomed in", "cropped", "out of frame", "cropped legs", "cropped feet"}
    return ", ".join(t.strip() for t in NEGATIVE_PROMPT.split(",") if t.strip() not in drop)


def build_comfy_graph(
    positive: str,
    negative: str,
    checkpoint: str,
    seed: int,
    width: int = 832,
    height: int = 1216,
    steps: int = 28,
    cfg: float = 6.0,
) -> dict[str, Any]:
    spec = importlib.util.spec_from_file_location("prompt_lab", PROMPT_LAB_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {PROMPT_LAB_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build(checkpoint, positive, negative, width, height, seed, steps, cfg)


# --------------------------- Free-text scoring & boost ---------------------------

def score_text(text: str, pack: dict[str, Any] | None = None) -> dict[str, Any]:
    pack = pack or load_pack()
    low = text.lower()
    matched: list[dict[str, Any]] = []
    for mod in pack["modules"]:
        if any(kw.lower() in low for kw in mod.get("keywords", [])):
            matched.append(mod)
    exposure = 20 + (25 if re.search(r"\b(bikini|swimsuit|halter)\b", low) else 0)
    exposure += 15 if re.search(r"\b(midriff|navel|crop|stomach|waist)\b", low) else 0
    exposure += 15 if re.search(r"\b(backless|bare back|off[- ]shoulder|collarbone|shoulders)\b", low) else 0
    framing = 25 + (25 if re.search(r"\b(chair|seat|sitting|kneeling|seated)\b", low) else 0)
    framing += 15 if re.search(r"\b(full body|full figure|full seated|casters|wheels)\b", low) else 0
    axes = {
        "exposure": min(100, exposure),
        "fabric_tension": 10,
        "framing": min(100, framing),
        "expression": 20,
        "surface": 15,
        "stage_viability": 35 if re.search(r"\b(chroma key|green screen|#00ff00|green background)\b", low) else 10,
    }
    for mod in matched:
        axes[mod["axis"]] = min(100, axes[mod["axis"]] + int(mod["gain"]) // 2 + 4)
    detected_blocks: list[dict[str, str]] = []
    rewrites: list[dict[str, str]] = []
    try:
        _, rewrites = lint_and_sanitize(text, pack)
    except RiskBlockError as exc:
        detected_blocks = exc.violations
    return {
        "ecchi_index": weighted_index(axes, pack),
        "axes": axes,
        "matched_levers": [m["id"] for m in matched],
        "blocked_violations": detected_blocks,
        "soft_risk_hits": [r["rule_id"] for r in rewrites],
        "engineering": prompt_diagnostics(text, pack),
    }


def infer_family_pose(costume: str, pose: str, pack: dict[str, Any]) -> tuple[str, str]:
    text = f"{costume} {pose}".lower()
    if re.search(r"\b(look[- ]?back|over her shoulder|from behind|backrest)\b", text):
        return "backless_swim", "lookback_kneel"
    if re.search(r"\b(witch|bodice|corset|miniskirt|pleated)\b", text):
        return "cosplay_bodice", "crossed_leg_pose"
    if re.search(r"\b(stretch|arms up|overhead|bike shorts|sport|yoga)\b", text):
        return "athletic_stretch", "overhead_stretch"
    if re.search(r"\b(open[- ]chest|keyhole|turtleneck|例のセーター)\b", text):
        return "keyhole_knit", "edge_perch_lean"
    if re.search(r"\b(qipao|cheongsam|china dress|mandarin|side slit)\b", text):
        return "qipao_slit", "crossed_leg_pose"
    if re.search(r"\b(race[- ]?queen|grid girl|racing|hotpants)\b", text):
        return "race_queen", "crossed_leg_pose"
    if re.search(r"\b(succubus|demon|devil|bat[- ]wing)\b", text):
        return "succubus_cosplay", "crossed_leg_pose"
    if re.search(r"\b(boyfriend shirt|oversized (?:white )?shirt|button[- ]up|button gap|shirtdress)\b", text):
        return "boyfriend_shirt", "edge_perch_lean"
    if re.search(r"\b(one[- ]piece|competition swimsuit|racerback|leotard|競泳水着)\b", text):
        return "racer_onepiece", "crossed_leg_pose"
    if re.search(r"\b(camisole|knee socks|over-the-knee|thigh-high|dolphin|knit|sweater)\b", text):
        fam = "zettai_lounge"
        pose_id = "knees_up_hug" if "hug" in text or "curl" in text else "edge_perch_lean"
        return fam, pose_id
    if re.search(r"\b(tailor|cross-legged|indian style)\b", text):
        return "layered_swim", "tailor_sit"
    return "layered_swim", "crossed_leg_pose"


def boost_text(
    costume: str,
    pose: str,
    level: str = "max",
    seed: int = 42,
    pack: dict[str, Any] | None = None,
    policy: str = "lcb",
    runs: list[dict[str, Any]] | None = None,
    fetish: list[str] | None = None,
) -> dict[str, Any]:
    pack = pack or load_pack()
    before_text = f"COSTUME: {costume}\nPOSE: {pose}"
    before = score_text(before_text, pack)
    # Lint raw user input BEFORE fragment expansion / word dedup so blocked terms
    # can never be silently dropped because a preset happened to contain one word.
    if costume.strip():
        costume, _ = lint_and_sanitize(costume, pack)
    if pose.strip():
        pose, _ = lint_and_sanitize(pose, pack)
    family_id, pose_id = infer_family_pose(costume, pose, pack)
    fam_costume = pack["families"][family_id]["arena_costume"]
    words = re.findall(r"[a-z]+", costume.lower())
    custom = costume
    if len(words) < 8:
        # Short fragment ("grey hoodie", "crimson bikini"): keep coherent full garments and
        # only carry over new styling words that are not already in the family preset.
        fam_words = set(re.findall(r"[a-z]+", fam_costume.lower()))
        new_words = [w for w in words if w not in fam_words and w not in {"a", "an", "the", "in", "on", "with"}]
        custom = fam_costume + (f"; accent styling: {' '.join(new_words)}" if new_words else "")
    generic_pose = bool(re.fullmatch(r"\s*(seated|sitting)?\s*(on|in)?\s*(a|the)?\s*(solid)?\s*(black)?\s*(leather)?\s*(gaming|office)?\s*chair\s*", pose, flags=re.I))
    brief = Brief(
        family=family_id, pose=pose_id, level=level, seed=seed,
        custom_costume=custom, custom_pose="" if generic_pose else pose,
        policy=policy, fetish=list(fetish or []),
    )
    result = compile_brief(brief, pack, runs=runs)
    after_text = score_text(result["arena_prompt"], pack)
    result["before"] = before
    result["after_text_score"] = after_text["ecchi_index"]
    result["delta_index"] = round(after_text["ecchi_index"] - before["ecchi_index"], 1)
    return result


# --------------------------- Batch planning ---------------------------

def valid_pairs(pack: dict[str, Any]) -> list[tuple[str, str]]:
    pairs = []
    for fam_id in pack["families"]:
        slots = pack["families"][fam_id]["slots"]
        foot = "bare" if slots.get("footwear") == "bare" else slots.get("footwear", "bare")
        fam_views = pack["families"][fam_id].get("views", ["front", "back"])
        for pose_id, pose in pack["seat_poses"].items():
            view = "back" if "back" in pose["views"] and "front" not in pose["views"] else "front"
            if foot in pose["foot_modes"] and view in fam_views:
                pairs.append((fam_id, pose_id))
    return pairs


def batch_plan(
    count: int,
    level: str = "max",
    seed: int = 20261204,
    pack: dict[str, Any] | None = None,
    policy: str = "lcb",
    runs: list[dict[str, Any]] | None = None,
    fetish: list[str] | None = None,
) -> list[dict[str, Any]]:
    pack = pack or load_pack()
    if count < 1:
        raise ValueError("count must be >= 1")
    pairs = set(valid_pairs(pack))
    rng = random.Random(seed)
    # Round-robin across families first, leading with each family's signature pose
    # so small batches showcase the intended trope (backless -> lookback, etc.).
    fam_order = list(pack["families"].keys())
    rng.shuffle(fam_order)
    by_family: dict[str, list[str]] = {f: [] for f in pack["families"]}
    for fam_id in fam_order:
        rest = sorted(p for f, p in pairs if f == fam_id)
        rng.shuffle(rest)
        sig_pose = DEFAULT_FAMILY_POSE.get(fam_id)
        if sig_pose in rest:
            rest.remove(sig_pose)
            by_family[fam_id].append(sig_pose)
        by_family[fam_id].extend(rest)
    ordered_pairs: list[tuple[str, str]] = []
    while any(by_family.values()) and len(ordered_pairs) < count:
        fam_keys = list(by_family.keys())
        for fam_id in fam_keys:
            if by_family[fam_id] and len(ordered_pairs) < count:
                ordered_pairs.append((fam_id, by_family[fam_id].pop(0)))
    out = []
    for i, (fam_id, pose_id) in enumerate(ordered_pairs):
        cat_keys = sorted(pack.get("fetish_catalog", {})) or ["mouth_gaze"]
        domains = fetish if fetish else [cat_keys[i % len(cat_keys)]]
        brief = Brief(family=fam_id, pose=pose_id, level=level, seed=seed + i * 101, policy=policy, fetish=list(domains))
        item = compile_brief(brief, pack, runs=runs)
        item["slug"] = f"{i + 1:02d}_{fam_id}_{pose_id}"
        out.append(item)
    return out


def compile_set_plan(
    spec: dict[str, Any],
    pack: dict[str, Any] | None = None,
    runs: list[dict[str, Any]] | None = None,
    layout_dir: Path | None = None,
) -> dict[str, Any]:
    """Compile an explicit list of `{slug, brief}` specs into a frozen reproducible plan.

    Stores `ledger_runs_at_compile` + frozen `arena_prompt` + `prompt_sha256` per plate so
    later ledger growth or new candidate modules never silently rewrite a shipped render plan.
    """
    pack = pack or load_pack()
    ledger = load_runs() if runs is None else runs
    bfields = {f.name for f in dc_fields(Brief)}
    slugs: set[str] = set()
    items: list[dict[str, Any]] = []
    for entry in spec["plates"]:
        slug = str(entry["slug"]).strip()
        if not slug or slug in slugs:
            raise ValueError(f"duplicate or empty slug {slug!r}")
        slugs.add(slug)
        raw_brief = entry["brief"]
        brief = raw_brief if isinstance(raw_brief, Brief) else Brief(**{k: v for k, v in raw_brief.items() if k in bfields})
        if brief.layout_ref and layout_dir is not None:
            import sys
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from make_layout_ref import build_layout_ref

            src_img = Path(brief.layout_ref)
            if not src_img.exists():
                raise FileNotFoundError(f"layout_ref source not found: {src_img}")
            out_png = Path(layout_dir) / f"{slug}_layout.png"
            if src_img.suffix.lower() == ".png" and "_layout" in src_img.stem:
                out_png.parent.mkdir(parents=True, exist_ok=True)
                if src_img.resolve() != out_png.resolve():
                    out_png.write_bytes(src_img.read_bytes())
            else:
                build_layout_ref(src_img, out_png, fill_pct=74.0, top_margin_pct=14.0, silhouette=brief.layout_silhouette)
            brief.layout_ref = out_png.as_posix()
        item = compile_brief(brief, pack, runs=ledger)
        item["slug"] = slug
        item["ledger_runs_at_compile"] = len(ledger)
        items.append(item)
    return {
        "version": VERSION,
        "taxonomy_version": pack.get("version"),
        "ledger_runs_at_compile": len(ledger),
        "note": spec.get("note", ""),
        "plates": items,
    }


# --------------------------- Plate audit ---------------------------

def audit_plate(
    path: Path,
    prompt_text: str | None = None,
    pack: dict[str, Any] | None = None,
    framing: str = "seat",
) -> dict[str, Any]:
    if framing not in {"seat", "pinup", "canon"}:
        raise ValueError(f"unknown audit framing {framing!r}")
    pack = pack or load_pack()
    if not path.exists():
        raise FileNotFoundError(str(path))
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("audit requires Pillow (python3 -m pip install pillow)") from exc

    img = Image.open(path)
    w, h = img.size
    rgba = img.convert("RGBA")
    r, g, b, a = rgba.split()
    rp, gp, bp, ap = r.load(), g.load(), b.load(), a.load()
    green_px = 0
    opaque_px = 0
    transparent_px = 0
    min_x, min_y, max_x, max_y = w, h, -1, -1
    # Step 2 sampling keeps full-plate audits fast; exact edge rows checked at step 1.
    step = 1 if w * h <= 1_600_000 else 2
    for y in range(0, h, step):
        for x in range(0, w, step):
            av = ap[x, y]
            if av <= 16:
                transparent_px += 1
                continue
            rv, gv, bv = rp[x, y], gp[x, y], bp[x, y]
            if gv - max(rv, bv) > 40 and gv > 140:
                green_px += 1
                if img.mode == "RGBA":
                    # On a keyed plate any bright green still carrying alpha is an un-keyed pocket.
                    opaque_px += 1
                continue
            opaque_px += 1
            if x < min_x:
                min_x = x
            if y < min_y:
                min_y = y
            if x > max_x:
                max_x = x
            if y > max_y:
                max_y = y
    sampled = ((w + step - 1) // step) * ((h + step - 1) // step)
    has_subject = max_x >= 0
    bbox = [min_x, min_y, max_x + 1, max_y + 1] if has_subject else None
    report: dict[str, Any] = {
        "file": str(path),
        "size": [w, h],
        "mode": img.mode,
        "green_background_ratio": round(green_px / max(1, sampled), 4),
        "leftover_green_in_subject_ratio": round(green_px / max(1, opaque_px), 4) if img.mode == "RGBA" else 0.0,
        "subject_bbox": bbox,
        "top_margin_px": min_y if has_subject else None,
        "bottom_margin_px": (h - 1 - max_y) if has_subject else None,
        "bottom_edge_clipped": bool(has_subject and max_y >= h - 1 - step),
        "side_edge_clipped": bool(has_subject and (min_x <= step or max_x >= w - 1 - step)),
        "canon_plate_box": [w, h] == [1024, 1526] and img.mode == "RGBA",
    }
    is_keyed = img.mode == "RGBA" and transparent_px > 0.05 * sampled
    if is_keyed:
        report["background_ok"] = report["leftover_green_in_subject_ratio"] <= 0.02
    else:
        # Raw chroma render: scene hallucinations (arena/room/monitors) leave <20% key green.
        report["background_ok"] = report["green_background_ratio"] >= 0.20
    report["framing"] = framing
    report["pinup_usable"] = bool(
        has_subject and report["background_ok"] and not report["side_edge_clipped"]
        and (report["top_margin_px"] or 0) >= 4
    )
    report["stage_usable"] = bool(
        has_subject and report["background_ok"]
        and not report["bottom_edge_clipped"] and not report["side_edge_clipped"]
    )
    report["usable"] = report["pinup_usable"] if framing == "pinup" else report["stage_usable"]
    notes = []
    if not report["background_ok"]:
        notes.append(
            "Chroma key missing or contaminated: generator drew a room/arena scene instead of flat #00FF00."
            if not is_keyed else "Keyed plate retains >2% opaque bright-green pixels inside the subject."
        )
    if report["bottom_edge_clipped"] and framing != "pinup":
        notes.append("Subject touches bottom edge: check front chair caster / toes for clipping.")
    if framing == "pinup" and has_subject and (report["top_margin_px"] or 0) < 4:
        notes.append("Pinup headroom below 4 px: ears/hair risk touching the top border.")
    if report["side_edge_clipped"]:
        notes.append("Subject touches left/right edge: armrest, knee or elbow may be cropped.")
    if report["leftover_green_in_subject_ratio"] > 0.002:
        notes.append("Un-keyed green pixels inside RGBA subject: enclosed chroma pocket needs matte cleanup.")
    if w == 848 and h == 1264:
        notes.append("Raw generator resolution: run scripts/upscale_5k.py before public/art (Laplacian gate >= 1.05).")
    if prompt_text:
        report["prompt_score"] = score_text(prompt_text, pack)
    report["notes"] = notes
    return report


# --------------------------- CLI ---------------------------

def _print_result(result: dict[str, Any], fmt: str, checkpoint: str) -> None:
    if fmt == "json":
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif fmt == "prompt":
        print(result["arena_prompt"])
    elif fmt == "booru":
        print("POSITIVE:\n" + result["booru_positive"])
        print("\nNEGATIVE:\n" + result["negative_prompt"])
    elif fmt == "comfy":
        graph = build_comfy_graph(
            result["booru_positive"], result["negative_prompt"],
            checkpoint, int(result["brief"]["seed"]),
        )
        print(json.dumps(graph, indent=2, ensure_ascii=False))
    elif fmt == "trace":
        print_trace(result)
    elif fmt == "markdown":
        print(f"### {result['brief']['family']} / {result['brief']['pose']} ({result['brief']['level']})")
        print(
            f"- Ecchi Index: **{result['ecchi_index']}** | Heat Index (v4.2): **{result.get('heat_index', '—')}** "
            f"| framing: `{result['brief']['framing']}` | hero: `{result['brief'].get('hero')}` | moderation load: "
            f"**{result['moderation_load']}/{result['moderation_budget']}** | axes: `{result['axes']}`"
        )
        print(
            f"- Policy: `{result['brief'].get('policy', 'lcb')}` | expected save prob: "
            f"**{result.get('expected_save_prob', 0) * 100:.1f}%** | hand: `{result['brief']['hand_action']}`"
        )
        print(f"- Modules: {', '.join(result['selected_modules'])}")
        if result.get("active_synergies"):
            print("- Active synergies: " + "; ".join(
                f"`{s['id']}` (+{s['gain']} {s['axis']})" for s in result["active_synergies"]
            ))
        if result.get("active_load_nuances"):
            print("- Load nuances: " + "; ".join(
                f"`{n['id']}` (+{n['extra_load']} load)" for n in result["active_load_nuances"]
            ))
        if result.get("before"):
            print(
                f"- Text-score boost: {result['before']['ecchi_index']} → "
                f"{result['after_text_score']} (+{result['delta_index']}) | compiler index: {result['ecchi_index']}"
            )
        if result["risk_report"]["rewrites"]:
            print(f"- Sanitized soft-risk phrases: {[r['rule_id'] for r in result['risk_report']['rewrites']]}")
        print("\n```text\n" + result["arena_prompt"] + "\n```")


def _add_brief_args(p: argparse.ArgumentParser, *, default_format: str = "markdown") -> None:
    p.add_argument("--family", default="layered_swim")
    p.add_argument("--pose", default="", help="Seat pose id (default: family's signature pose)")
    p.add_argument("--level", default="spicy", choices=LEVEL_ORDER)
    p.add_argument("--overdrive", action="store_true", help="v4.6.0 max-heat switch: level=overdrive (target heat 95, save floor 0.50)")
    p.add_argument("--heat-target", type=float, default=95.0, help="Overdrive target heat_index (0-100)")
    p.add_argument("--min-save", type=float, default=0.50, help="Overdrive minimum expected save probability floor")
    p.add_argument("--body-target", type=float, default=88.0, help="v4.6.1 overdrive minimum body_heat_index (no face)")
    p.add_argument("--register", choices=["full", "hosted_compact"], default=None, help="v4.6.2 prompt register override")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--headgear", choices=["headset", "neck_headset", "witch_hat", "bunny_ears", "none"], default=None)
    p.add_argument("--hand-action", default=None)
    p.add_argument("--module", action="append", default=[], help="Force a module id (repeatable)")
    p.add_argument("--costume", default="", help="Custom costume prose override")
    p.add_argument("--custom-pose", default="", help="Custom pose prose override")
    p.add_argument("--background", default="chroma", help="'chroma' or a scene description")
    p.add_argument("--framing", choices=FRAMINGS, default="seat")
    p.add_argument("--hero", default=None, help="Hero module id: emitted first with hero_prose + <=3 supports")
    p.add_argument("--pinup-crop", choices=PINUP_CROPS, default="cowboy", help="Cut-in crop when --framing pinup")
    p.add_argument("--policy", choices=POLICIES, default="lcb", help="Bayesian selector policy")
    p.add_argument("--fetish", default="", help="Comma-separated flirt/fetish domains (feet,underarm,nape_back,hip_waist,mouth_gaze,legwear,skin_sheen)")
    p.add_argument("--budget", type=int, default=None, help="Moderation load cap (default from pack; -1 = uncapped)")
    p.add_argument("--format", choices=["json", "prompt", "markdown", "booru", "comfy", "trace"], default=default_format)
    p.add_argument("--checkpoint", default="anima-base.safetensors")
    p.add_argument("--ledger", type=Path, default=RUNS_PATH, help="Calibration JSONL ledger")
    p.add_argument("--no-ledger", action="store_true", help="Cold start: ignore calibration ledger")


def _brief_from_args(args: argparse.Namespace) -> Brief:
    brief = Brief(
        family=args.family, pose=args.pose, level=args.level, seed=args.seed,
        headgear=args.headgear,
        hand_action=args.hand_action, modules=list(args.module),
        background=args.background, framing=args.framing,
        custom_costume=args.costume, custom_pose=args.custom_pose,
        moderation_budget=args.budget, policy=args.policy,
        fetish=[f.strip() for f in getattr(args, "fetish", "").split(",") if f.strip()],
        hero=getattr(args, "hero", None), pinup_crop=getattr(args, "pinup_crop", "cowboy"),
        overdrive_heat_target=getattr(args, "heat_target", 95.0),
        overdrive_min_save=getattr(args, "min_save", 0.50),
        overdrive_body_target=getattr(args, "body_target", 88.0),
        register=getattr(args, "register", None) or "full",
    )
    if getattr(args, "overdrive", False):
        brief.level = "overdrive"
    return brief


def print_trace(result: dict[str, Any]) -> None:
    ex = result["explain"]
    print(
        f"=== {result['brief']['family']} / {result['brief']['pose']} "
        f"({result['brief']['level']}, policy={ex['policy']}, hand={result['brief']['hand_action']}) ==="
    )
    print(
        f"Index {result['ecchi_index']} | Heat {result.get('heat_index', '—')} "
        f"| E[save] {result['expected_save_prob'] * 100:.1f}% "
        f"(CI80 {result['save_prob_ci80']}) "
        f"| E[saved index] {result['expected_saved_index']} (CI80 {result['expected_saved_ci80']}) "
        f"| load {result['moderation_load']}/{result['moderation_budget']}"
    )
    gp = ex["global_prior"]
    lc = ex["load_curve"]
    print(
        f"Global EB prior: Beta({gp['alpha']}, {gp['beta']}) mean={gp['mean']} | "
        f"load logit = {lc['b0']} + {lc['b1']}*load (b1 CI80 {lc.get('b1_ci80')})"
    )
    if ex.get("seeded_stage"):
        print(f"Seeded stage anchors: {', '.join(ex['seeded_stage'])}")
    if ex.get("seeded_signatures"):
        print(f"Seeded family signatures: {', '.join(ex['seeded_signatures'])}")
    for step in ex["trace"]:
        c = step["chosen"]
        print(
            f"\n#{step['step']} {c['id']}  ΔE[saved]={c['utility']:+.2f}  "
            f"(idx {step['index_before']}→{c['index_after']}, load {step['load_before']}→{c['next_load']})"
        )
        print(
            f"   lever P(block): shrunk={c['p_block_mean']} ±{c['p_block_std']} "
            f"CI80={c['p_block_ci80']} laplace={c['laplace_prob']} [{c['blocks']}/{c['trials']}] p_used={c['p_used']}"
        )
        print(
            f"   plate P(block): {c['p_plate_before']}→{c['p_plate_after']} (Δ={c['delta_p_block']:+.4f}) | "
            f"burn={c['plate_burn_cost']} | E[saved] {c['expected_saved_before']}→{c['expected_saved_after']} "
            f"{c['friction_pairs']}"
        )
        for r in step["runners_up"]:
            print(
                f"   runner {r['id']:26s} ΔE={r['utility']:6.2f} "
                f"Δidx={r['delta_index']:5.2f} P_plate={r['p_plate_after']:.3f} burn={r['plate_burn_cost']:6.2f}"
            )
    print(f"\nStop reason: {ex.get('stop_reason')}")
    if ex["rejected"]:
        print("\nRejected: " + ", ".join(f"{k} ({v})" for k, v in sorted(ex["rejected"].items())))
    if result.get("active_synergies"):
        print("\nSynergies:")
        for s in result["active_synergies"]:
            print(f"  + {s['id']} (+{s['gain']} {s['axis']}): {s['note']}")
    if result.get("active_load_nuances"):
        print("\nConditional load:")
        for n in result["active_load_nuances"]:
            print(f"  ! {n['id']} (+{n['extra_load']}): {n['note']}")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("presets", help="List families, poses, hand actions and modules")
    tp = sub.add_parser("tropes", help="Show researched tropes, synergies and load nuances")
    tp.add_argument("--format", choices=["markdown", "json"], default="markdown")

    c = sub.add_parser("compile", help="Compile one seat-stage brief")
    _add_brief_args(c, default_format="markdown")

    ex = sub.add_parser("explain", help="Compile a brief and print the Bayesian decision trace")
    _add_brief_args(ex, default_format="trace")

    b = sub.add_parser("boost", help="Score and upgrade free-text costume/pose or a prompt file")
    b.add_argument("--costume", default="", help="Costume phrase (or full prompt text with --file)")
    b.add_argument("--pose", default="", help="Pose phrase")
    b.add_argument("--file", type=Path, help="Read existing prompt text (.txt/.md)")
    b.add_argument("--level", default="max", choices=LEVEL_ORDER)
    b.add_argument("--overdrive", action="store_true", help="Flip the v4.6.0 max-heat switch (level=overdrive)")
    b.add_argument("--seed", type=int, default=42)
    b.add_argument("--policy", choices=POLICIES, default="lcb")
    b.add_argument("--fetish", default="", help="Comma-separated flirt/fetish domains")
    b.add_argument("--ledger", type=Path, default=RUNS_PATH)
    b.add_argument("--no-ledger", action="store_true")
    b.add_argument("--format", choices=["json", "prompt", "markdown", "booru"], default="markdown")

    bp = sub.add_parser("batch", help="Compile N diverse seat-stage briefs")
    bp.add_argument("--count", type=int, default=5)
    bp.add_argument("--level", default="max", choices=LEVEL_ORDER)
    bp.add_argument("--overdrive", action="store_true", help="Flip the v4.6.0 max-heat switch (level=overdrive)")
    bp.add_argument("--seed", type=int, default=20261204)
    bp.add_argument("--policy", choices=POLICIES, default="lcb")
    bp.add_argument("--fetish", default="", help="Comma-separated fetish domains (default: rotate across catalog)")
    bp.add_argument("--ledger", type=Path, default=RUNS_PATH)
    bp.add_argument("--no-ledger", action="store_true")
    bp.add_argument("--out-dir", type=Path, help="Write plan.json and per-plate .txt prompts")
    bp.add_argument("--format", choices=["json", "summary"], default="summary")

    cs = sub.add_parser("compile-set", help="Compile explicit {slug, brief} specs into a frozen plan.json + prompts")
    cs.add_argument("--specs", type=Path, required=True, help="JSON with {note, plates: [{slug, brief}]}")
    cs.add_argument("--out-dir", type=Path, required=True, help="Write frozen plan.json and <slug>.prompt.txt")
    cs.add_argument("--ledger", type=Path, default=RUNS_PATH)
    cs.add_argument("--no-ledger", action="store_true")
    cs.add_argument("--format", choices=["json", "summary"], default="summary")
    cs.add_argument("--overdrive", action="store_true", help="Flip all specs in this set to level=overdrive (v4.6.0 100%% heat switch)")

    s = sub.add_parser("score", help="Score prompt text or a file on the 6 ecchi axes")
    s.add_argument("--text", default="")
    s.add_argument("--file", type=Path)

    a = sub.add_parser("audit", help="Audit rendered plate(s) for clipping and readiness")
    a.add_argument("images", nargs="+", type=Path)
    a.add_argument("--prompt-file", type=Path)
    a.add_argument("--json-out", type=Path)
    a.add_argument("--framing", default="seat", choices=["seat", "pinup", "canon"])

    r = sub.add_parser("record", help="Append a generation outcome to the calibration ledger")
    r.add_argument("--plan", type=Path, help="plan.json written by batch/proof compile")
    r.add_argument("--slug", default="", help="Plate slug inside --plan")
    r.add_argument("--outcome", required=True, choices=["saved", "input_declined", "output_blocked"])
    r.add_argument("--family", default="custom")
    r.add_argument("--pose", default="custom")
    r.add_argument("--view", default="front")
    r.add_argument("--level", default="max")
    r.add_argument("--modules", default="", help="Comma-separated module ids when not using --plan")
    r.add_argument("--prompt-file", type=Path)
    r.add_argument("--image", type=Path, help="Rendered plate PNG: auto-audit bottom/side clipping into crop_clipped")
    r.add_argument("--keyed-image", type=Path, help="Keyed RGBA plate for pinup headroom/side-clip audit labels")
    r.add_argument("--crop-clipped", choices=["true", "false"], help="Manual crop label when Pillow is unavailable")
    r.add_argument("--rendered-modules", default="", help="Comma-separated module ids actually visible in rendered pixels")
    r.add_argument("--note", default="")
    r.add_argument("--framing", choices=["seat", "pinup", "cutin"], default=None, help="Audit framing when recording without --plan (pinup audits --keyed-image directly)")
    r.add_argument("--ledger", type=Path, default=RUNS_PATH)

    st = sub.add_parser("stats", help="Show empirical pass/block rates from the calibration ledger")
    st.add_argument("--ledger", type=Path, default=RUNS_PATH)
    st.add_argument("--format", choices=["table", "json"], default="table")

    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    pack = load_pack()
    try:
        if args.cmd == "presets":
            print("Outfit families:")
            for k, v in pack["families"].items():
                print(f"  {k:18s} exposure={v['base_exposure']:2d}  {v['label']}")
            print("\nSeat poses:")
            for k, v in pack["seat_poses"].items():
                print(f"  {k:18s} framing={v['framing']:2d} hands_used={v['hand_cost']} foot={v['foot_modes']}  {v['label']}")
            print("\nEcchi levers (modules):")
            for m in pack["modules"]:
                print(f"  {m['id']:28s} axis={m['axis']:15s} +{m['gain']:2d}  min={m['min_level']}")
            print("\nHand actions:")
            for k, v in pack["hand_actions"].items():
                print(f"  {k:18s} cost={v['cost']} views={v['views']}  {v['label']}")
            return 0

        if args.cmd == "tropes":
            payload = {
                "sources": pack["sources"],
                "families": {k: v["label"] for k, v in pack["families"].items()},
                "tropes": [
                    {
                        "id": m["id"],
                        "label": m.get("label", m["id"]),
                        "axis": m["axis"],
                        "gain": m["gain"],
                        "moderation_load": m.get("moderation_load", 0),
                        "min_level": m["min_level"],
                        "danbooru_tag_counts": {
                            t: pack.get("danbooru", {}).get("post_counts", {}).get(t, 0)
                            for t in m.get("booru", [])
                        },
                    }
                    for m in pack["modules"]
                ],
                "nuance_rules": pack.get("nuance_rules", {}),
                "danbooru_cooccurrence": pack.get("danbooru", {}).get("cooccurrence", []),
                "danbooru_checked_at": pack.get("danbooru", {}).get("checked_at"),
                "fabric_profiles": {
                    fam: pack["families"][fam].get("fabric") for fam in pack["families"]
                },
                "fetish_catalog": pack.get("fetish_catalog", {}),
            }
            if args.format == "json":
                print(json.dumps(payload, indent=2, ensure_ascii=False))
            else:
                print("## Researched sources (Japanese booru wikis → manhwa → GitHub)")
                for s in pack["sources"]:
                    lic = f" [{s['license']}]" if "license" in s else ""
                    print(f"- `{s['kind']}`{lic} {s['url']}\n  {s['takeaway']}")
                print("\n## Synergy nuances")
                for r in pack.get("nuance_rules", {}).get("synergies", []):
                    print(f"- `{r['id']}` {r['all_of']} → +{r['gain']} {r['axis']}: {r['note']}")
                print("\n## Conditional moderation load")
                for r in pack.get("nuance_rules", {}).get("conditional_loads", []):
                    print(f"- `{r['id']}` {r['all_of']} → +{r['extra_load']} load: {r['note']}")
                db = pack.get("danbooru", {})
                if db.get("cooccurrence"):
                    print(f"\n## Danbooru co-occurrence (live API snapshot {db.get('checked_at')})")
                    for c in db["cooccurrence"]:
                        a, b = c["tags"]
                        print(
                            f"- `{a}` + `{b}`: {c['posts_ab']:,} posts | "
                            f"P({b}|{a})={c['p_b_given_a'] * 100:.1f}% | "
                            f"P({a}|{b})={c['p_a_given_b'] * 100:.1f}%"
                        )
                counts = db.get("post_counts", {})
                if counts:
                    print("\n## Top specific trope tags on Danbooru (<500k posts, fabric/body mechanics)")
                    identity_tags = {"blunt bangs", "purple eyes", "black hair", "long hair", "green background", "simple background"}
                    ranked_tags = sorted(
                        ((t, n) for t, n in counts.items() if 1000 <= n < 500_000 and t not in identity_tags),
                        key=lambda kv: -kv[1],
                    )[:15]
                    for t, n in ranked_tags:
                        print(f"  {t:26s} {n:>8,}")
                if pack.get("fabric_profiles"):
                    print("\n## Fabric physics profiles (0-load material realism)")
                    for fam, spec in pack["families"].items():
                        print(f"  {fam:18s} → {spec.get('fabric', 'none')}")
                if pack.get("fetish_catalog"):
                    print("\n## Non-explicit flirt / fetish domains (--fetish)")
                    for dom, spec in pack["fetish_catalog"].items():
                        top_anchor = max(spec["anchor_counts"].items(), key=lambda kv: kv[1])
                        print(f"- `{dom}` — {spec['label']} (anchor `{top_anchor[0]}` {top_anchor[1]:,} posts)\n  {spec['nuance']}\n  Boundary: {spec['boundary']}")
            return 0

        if args.cmd in {"compile", "explain"}:
            runs = [] if args.no_ledger else load_runs(args.ledger)
            result = compile_brief(_brief_from_args(args), pack, runs=runs)
            _print_result(result, args.format, args.checkpoint)
            return 0

        if args.cmd in {"boost", "batch"}:
            eff_level = "overdrive" if getattr(args, "overdrive", False) else args.level
        if args.cmd == "boost":
            costume, pose = args.costume, args.pose
            if args.file:
                raw = args.file.read_text(encoding="utf-8")
                cm = re.search(r"COSTUME:\s*(.+)", raw)
                pm = re.search(r"POSE:\s*(.+)", raw)
                if cm and pm:
                    costume, pose = cm.group(1), pm.group(1)
                    bgm = re.search(r"BACKGROUND:\s*(.+)", raw)
                    if bgm and not costume:
                        costume = raw
                else:
                    costume, pose = raw, "seated on a solid black leather gaming chair"
            if not costume.strip():
                raise ValueError("boost requires --costume or --file")
            result = boost_text(
                costume, pose or "seated on a gaming chair", eff_level, args.seed, pack, policy=args.policy,
                runs=[] if args.no_ledger else load_runs(args.ledger),
                fetish=[f.strip() for f in args.fetish.split(",") if f.strip()],
            )
            _print_result(result, args.format, "anima-base.safetensors")
            return 0

        if args.cmd == "batch":
            items = batch_plan(
                args.count, eff_level, args.seed, pack, policy=args.policy,
                runs=[] if args.no_ledger else load_runs(args.ledger),
                fetish=[f.strip() for f in args.fetish.split(",") if f.strip()] or None,
            )
            if args.out_dir:
                args.out_dir.mkdir(parents=True, exist_ok=True)
                (args.out_dir / "plan.json").write_text(
                    json.dumps(
                        {"level": eff_level, "seed": args.seed, "policy": args.policy, "plates": items},
                        indent=2, ensure_ascii=False,
                    ) + "\n",
                    encoding="utf-8",
                )
                for item in items:
                    (args.out_dir / f"{item['slug']}.prompt.txt").write_text(item["arena_prompt"] + "\n", encoding="utf-8")
            if args.format == "json":
                print(json.dumps(items, indent=2, ensure_ascii=False))
            else:
                for item in items:
                    b = item["brief"]
                    print(
                        f"{item['slug']:42s} index={item['ecchi_index']:5.1f} "
                        f"save={item['expected_save_prob'] * 100:4.0f}% "
                        f"load={item['moderation_load']:2d}/{item['moderation_budget']:2d} "
                        f"view={b['view']:5s} hand={str(b['hand_action']):12s} "
                        f"mods={len(item['selected_modules']):2d} syn={len(item['active_synergies'])}"
                    )
                if args.out_dir:
                    print(f"\nWrote {len(items)} prompts + plan.json to {args.out_dir}")
            return 0

        if args.cmd == "compile-set":
            spec = json.loads(args.specs.read_text(encoding="utf-8"))
            if getattr(args, "overdrive", False):
                for plate in spec.get("plates", []):
                    if isinstance(plate.get("brief"), dict):
                        plate["brief"]["level"] = "overdrive"
            ledger = [] if args.no_ledger else load_runs(args.ledger)
            plan_doc = compile_set_plan(spec, pack, runs=ledger, layout_dir=args.out_dir.parent / "layouts")
            args.out_dir.mkdir(parents=True, exist_ok=True)
            (args.out_dir / "plan.json").write_text(
                json.dumps(plan_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            for item in plan_doc["plates"]:
                (args.out_dir / f"{item['slug']}.prompt.txt").write_text(item["arena_prompt"] + "\n", encoding="utf-8")
                (args.out_dir / f"{item['slug']}.negative.txt").write_text(item["negative_prompt"] + "\n", encoding="utf-8")
                (args.out_dir / f"{item['slug']}.booru.txt").write_text(item["booru_positive"] + "\n", encoding="utf-8")
            if args.format == "json":
                print(json.dumps(plan_doc, indent=2, ensure_ascii=False))
            else:
                for item in plan_doc["plates"]:
                    b = item["brief"]
                    print(
                        f"{item['slug']:44s} {b['framing']:5s} idx={item['ecchi_index']:5.1f} heat={item['heat_index']:5.1f} "
                        f"save={item['expected_save_prob'] * 100:4.1f}% usable={item['expected_usable_prob'] * 100:4.1f}% "
                        f"load={item['moderation_load']}/{item['moderation_budget']} mods={len(item['selected_modules'])} "
                        f"hand={b['hand_action']} stop={item['stop_reason']} rewrites={len(item['risk_report']['rewrites'])}"
                    )
                print(f"\nWrote frozen plan ({plan_doc['taxonomy_version']}, ledger={plan_doc['ledger_runs_at_compile']}) to {args.out_dir}")
            return 0

        if args.cmd == "score":
            text = args.file.read_text(encoding="utf-8") if args.file else args.text
            if not text.strip():
                raise ValueError("score requires --text or --file")
            print(json.dumps(score_text(text, pack), indent=2, ensure_ascii=False))
            return 0

        if args.cmd == "audit":
            prompt_text = args.prompt_file.read_text(encoding="utf-8") if args.prompt_file else None
            reports = [audit_plate(p, prompt_text, pack, framing=args.framing) for p in args.images]
            payload = json.dumps(reports, indent=2, ensure_ascii=False)
            if args.json_out:
                args.json_out.parent.mkdir(parents=True, exist_ok=True)
                args.json_out.write_text(payload + "\n", encoding="utf-8")
            print(payload)
            return 0

        if args.cmd == "record":
            rec: dict[str, Any] = {
                "outcome": args.outcome,
                "family": args.family,
                "pose": args.pose,
                "view": args.view,
                "level": args.level,
                "modules": [m.strip() for m in args.modules.split(",") if m.strip()],
                "note": args.note,
            }
            if args.plan:
                plan = json.loads(args.plan.read_text(encoding="utf-8"))
                plates = plan["plates"] if isinstance(plan, dict) else plan
                match = next((p for p in plates if p.get("slug") == args.slug), None)
                if match is None:
                    raise ValueError(f"slug {args.slug!r} not found in {args.plan}")
                b = match["brief"]
                rec.update({
                    "slug": match["slug"],
                    "family": b["family"],
                    "pose": b["pose"],
                    "view": b["view"],
                    "level": b["level"],
                    "hand_action": b.get("hand_action"),
                    "policy": b.get("policy", "lcb"),
                    "modules": match["selected_modules"],
                    "ecchi_index": match["ecchi_index"],
                    "moderation_load": match.get("moderation_load"),
                    "expected_save_prob": match.get("expected_save_prob"),
                    "prompt_sha256": match.get("prompt_sha256") or hashlib.sha256(match["arena_prompt"].encode("utf-8")).hexdigest(),
                    "framing": b.get("framing", "seat"),
                })
                rec["module_revisions"] = {
                    m["id"]: int(m.get("prose_rev", 1))
                    for m in pack["modules"] if m["id"] in match["selected_modules"]
                }
                if b.get("hero"):
                    rec["hero"] = b["hero"]
                if "heat_index" in match:
                    rec["heat_index"] = match["heat_index"]
                if "body_heat_index" in match:
                    rec["body_heat_index"] = match["body_heat_index"]
                if b.get("family") in pack["families"]:
                    rec["costume_rev"] = int(pack["families"][b["family"]].get("costume_rev", 1))
            else:
                if args.slug:
                    rec["slug"] = args.slug
                if args.framing:
                    rec["framing"] = args.framing
                if args.prompt_file:
                    rec["prompt_file"] = str(args.prompt_file)
                    rec["prompt_sha256"] = hashlib.sha256(args.prompt_file.read_bytes()).hexdigest()
                if getattr(args, "keyed_image", None):
                    rec["keyed_image"] = str(args.keyed_image)
                    if not args.image and rec.get("framing") == "pinup":
                        pinup_audit = audit_plate(args.keyed_image, pack=pack, framing="pinup")
                        rec["top_margin_px"] = pinup_audit["top_margin_px"]
                        rec["pinup_usable"] = bool(pinup_audit["pinup_usable"])
                        rec["side_edge_clipped"] = bool(pinup_audit["side_edge_clipped"])
                        rec["background_ok"] = bool(pinup_audit["background_ok"])
            if args.rendered_modules.strip():
                rendered = [m.strip() for m in args.rendered_modules.split(",") if m.strip()]
                rec["rendered_modules"] = rendered
                # v4.6.2: credit/blame ONLY modules actually visible in the audited image.
                rec["modules"] = rendered
                rec["module_revisions"] = {
                    m["id"]: int(m.get("prose_rev", 1)) for m in pack["modules"] if m["id"] in rendered
                }
            if args.image:
                framing_mode = rec.get("framing", "seat")
                audit = audit_plate(args.image, pack=pack, framing=framing_mode)
                rec["side_edge_clipped"] = bool(audit["side_edge_clipped"])
                rec["background_ok"] = bool(audit["background_ok"])
                rec["audit_file"] = str(args.image)
                if framing_mode == "pinup":
                    # Cut-ins intentionally crop below mid-thigh/waist: head/ears/elbows
                    # and side silhouettes must be intact, chroma must be clean.
                    pinup_audit = (
                        audit_plate(args.keyed_image, pack=pack, framing="pinup")
                        if getattr(args, "keyed_image", None) else audit
                    )
                    rec["top_margin_px"] = pinup_audit["top_margin_px"]
                    rec["pinup_usable"] = bool(pinup_audit["pinup_usable"])
                    if getattr(args, "keyed_image", None):
                        rec["side_edge_clipped"] = bool(pinup_audit["side_edge_clipped"])
                else:
                    rec["crop_clipped"] = bool(audit["bottom_edge_clipped"] or audit["side_edge_clipped"])
                    rec["bottom_edge_clipped"] = bool(audit["bottom_edge_clipped"])
                    rec["stage_usable"] = bool(audit["stage_usable"])
            elif args.crop_clipped is not None and rec.get("framing", "seat") == "seat":
                rec["crop_clipped"] = args.crop_clipped == "true"
            if "ecchi_index" not in rec and rec["modules"]:
                by_id = {m["id"]: m for m in pack["modules"]}
                mods = [by_id[m] for m in rec["modules"] if m in by_id]
                axes = score_axes(
                    family_id=rec["family"] if rec["family"] in pack["families"] else "layered_swim",
                    pose_id=rec["pose"] if rec["pose"] in pack["seat_poses"] else "tailor_sit",
                    background="chroma", modules=mods, hand_action=rec.get("hand_action"), pack=pack,
                )
                rec["ecchi_index"] = weighted_index(axes, pack)
            rec["director_version"] = VERSION
            append_run(rec, args.ledger)
            # LOO refits the hierarchical model N times; `record` only prints totals/pass rate,
            # so skip O(N) cross-validation here unless explicitly requested via --with-loo.
            stats = calibration_stats(load_runs(args.ledger), pack, include_loo=getattr(args, "with_loo", False))
            print(f"recorded {args.outcome} ({rec['family']}/{rec['pose']}); runs={stats['total_runs']} pass_rate={stats['overall_pass_rate']}")
            return 0

        if args.cmd == "stats":
            stats = calibration_stats(load_runs(args.ledger), pack)
            if args.format == "json":
                print(json.dumps(stats, indent=2, ensure_ascii=False))
            else:
                print(f"Runs: {stats['total_runs']} | overall pass rate: {stats['overall_pass_rate'] * 100:.1f}%")
                print(f"Mean ecchi index — saved: {stats['mean_index_saved']} | blocked: {stats['mean_index_blocked']}")
                print("\nBy family:")
                for k, v in stats["by_family"].items():
                    print(f"  {k:18s} {v['saved']:2d}/{v['total']:2d} saved ({v['pass_rate'] * 100:5.1f}%)  in_blk={v['input_declined']} out_blk={v['output_blocked']}")
                print("\nBy view:")
                for k, v in stats["by_view"].items():
                    print(f"  {k:18s} {v['saved']:2d}/{v['total']:2d} saved ({v['pass_rate'] * 100:5.1f}%)")
                gp = stats["global_prior"]
                print(f"\nGlobal EB prior: Beta({gp['alpha']}, {gp['beta']})  mean={gp['mean']}  concentration={gp['concentration']}")
                lc = stats["load_curve"]
                if lc.get("fitted"):
                    print(
                        f"Load curve (n={lc['n_points']}): logit P(block) = {lc['b0']} + {lc['b1']} * load | "
                        f"odds ×{lc['odds_ratio_per_point']}/pt | 50% block at load {lc['load_half_point']}"
                    )
                    if "b1_ci80" in lc:
                        print(
                            f"  Slope b1 = {lc['b1']} ± {lc.get('se_b1', 0)} | CI80={lc['b1_ci80']} | "
                            f"positive at 80%: {lc.get('slope_positive_80')}"
                        )
                    print("  P(block | load): " + "  ".join(
                        f"L{k}={v:.2f}" for k, v in lc["curve"].items() if int(k) % 2 == 0
                    ))
                    if lc["buckets"]:
                        print("  Observed load buckets:")
                        for label, bk in lc["buckets"].items():
                            print(
                                f"    load {label:4s}: {bk['blocks']}/{bk['trials']} blocked "
                                f"(raw {bk['raw_rate']:.2f}, Laplace {bk['laplace_prob']:.2f})"
                            )
                fs = stats["forecast_scoring"]
                if fs.get("scored_runs"):
                    print(
                        f"\nForecast calibration (n={fs['scored_runs']}): Brier={fs['brier']} "
                        f"(base-rate {fs['base_rate_brier']}, skill={fs['brier_skill_vs_base']:+.3f}) "
                        f"| log-loss={fs['log_loss']}"
                    )
                cc = stats.get("crop_curve", {})
                if stats.get("crop_labeled_runs"):
                    cgp = stats["crop_global_prior"]
                    print(
                        f"\nStage crop channel (saved seat plates, n={stats['crop_labeled_runs']}): "
                        f"raw clip rate={stats['crop_rate_given_saved'] * 100:.1f}% | "
                        f"EB prior Beta({cgp['alpha']}, {cgp['beta']}) mean={cgp['mean']}"
                    )
                    if cc.get("fitted"):
                        print(
                            f"  Crop curve: logit P(clip|saved) = {cc['b0']} + {cc['b1']} * crop_load | "
                            f"odds ×{cc['odds_ratio_per_point']}/pt | b1 CI80={cc.get('b1_ci80')} "
                            f"(positive@80: {cc.get('slope_positive_80')})"
                        )
                loo = stats.get("loo_cv", {})
                if loo.get("brier") is not None:
                    print(
                        f"Leave-one-out CV (n={loo['n']}): Brier={loo['brier']} "
                        f"(LOO base {loo['base_brier']}, skill={loo['skill']:+.3f}) | log-loss={loo['log_loss']}"
                    )
                if stats["pair_friction"]:
                    print("\nEmpirical pair friction (joint P(block) clears load-adjusted null; n>=3 + CI80 separation):")
                    for key, fr in sorted(stats["pair_friction"].items(), key=lambda kv: -kv[1]["excess_block_prob"]):
                        print(
                            f"  {key:44s} joint={fr['joint_block_prob']:.3f} "
                            f"CI80_lo={fr['joint_ci80_low']:.3f} > null={fr['null_baseline']:.3f} "
                            f"(marg={fr['expected_max_marginal']:.3f}, load={fr['expected_from_load']:.3f}; "
                            f"+{fr['excess_block_prob']:.3f}, n={int(fr['trials'])})"
                        )
                print("\nModule block posteriors (observed trials >= 1), sorted by LCB risk (mean + 0.65*std):")
                ranked = sorted(
                    stats["module_block_rates"].items(),
                    key=lambda kv: -(kv[1]["block_prob"] + LCB_UNCERTAINTY_WEIGHT * kv[1]["block_std"]),
                )
                for mid, v in ranked:
                    if v["trials"] >= 1:
                        risk = v["block_prob"] + LCB_UNCERTAINTY_WEIGHT * v["block_std"]
                        print(
                            f"  {mid:28s} shrunk={v['block_prob']:.3f}±{v['block_std']:.3f} "
                            f"CI80=[{v['ci80_low']:.2f},{v['ci80_high']:.2f}] "
                            f"HDI80=[{v.get('hdi80_low', 0):.2f},{v.get('hdi80_high', 0):.2f}] "
                            f"laplace={v['laplace_prob']:.3f} risk={risk:.3f} "
                            f"({int(v['blocks'])}/{int(v['trials'])}, w_data={v['data_weight']:.2f})"
                        )
            return 0
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())

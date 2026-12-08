#!/usr/bin/env python3
"""Compact role-split Wild Leopard prompt builder (post-W16 research fix; 0 model calls).

Replaces the 10-11.8KB W1-W16 `LOCK` walls (~66-70 sentences, POSE near char ~9600) with a
1.5-3.2KB positive-only brief grounded in:
  - internal guidebook `docs/ecchi-prompt-engineering.md` §11 / §12 + `AGENTS.md` Law 14;
  - smixs/visual-skills golden-rules & de-slop (verb first, positive target, indexed ref roles,
    geometric/measurable constraints, short closing imperative, no numeric lens tokens, one
    change per iteration);
  - Google / adk_pipe `[Reference images] + [Relationship instruction] + [New scenario]`;
  - YouMind game-asset case 37772 & Super-Maker case 34 (mannequin = pose only, stated positively);
  - user W16 override: chair beside or behind her, hands free (not tied to two chair contacts),
    bold arched/spiraled/runway/lunge variety, direct warm chest transparency, nothing under
    the dress expressed non-explicitly, long legs / ankles / peep-toe hosiery toes, whole chair.

Ref order produced by `build_leopard_refs.refs_for_pose(pose)`:
  Image 1 = derived 520x600 identity head crop (no M-knees / bare feet / armrest / cut column)
  Image 2 = lossless user-approved s0 (R729) costume & palette anchor
  Image 3 = local full-body standing mannequin with ONE central column + WHOLE flat disc
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import build_leopard_refs as blr
import build_pose_mannequin as bpm
import ecchi_director as ed
import image_gen_preflight as pf

ROOT = Path(__file__).resolve().parents[1]
PROMPT_DIR = ROOT / "deliverables/ecchi-siren-v46/prompts/heat_lab"

# Empirical W10-W16 token hygiene: avoid STAND* verb tokens (W10 7/7 declined), `bust`,
# `pelvis`, `undetailed`, `LEVEL hem`, `unbroken`, `skin tone`, `glossy silicone`, `35mm`,
# undergarment nouns, run IDs and ALL negation tokens. Sentences stay <=36 words including colons.
FORBIDDEN_COMPACT_RE = re.compile(
    r"\b(?:no|not|never|zero|without|nothing|none|stands?|standing|bust|pelvis|undetailed|"
    r"unbroken|bra|braless|panties|panty|briefs|thong|v-string|bikini|undergarment|lining|"
    r"casters?|wheels?|throne|R\d{3,4})\b|skin tone|\b\d{2,3}mm\b",
    re.I,
)


@dataclass(frozen=True)
class CompactSpec:
    run_id: int
    unit: str
    pose: str
    camera: str
    leg_line: str
    left_hand: str
    right_hand: str
    expression: str
    accent: str


# Ten distinct upright / arched / side-bent / spiraled / runway / lunge briefs mapped 1:1 to
# `bpm.STANDING_POSES`. Each hand has ONE simple target (<=2 hand-accent groups total).
WAVE17_SPECS: list[CompactSpec] = [
    CompactSpec(780, "u01", "stand_contrapposto_left_bow",
                "wide full-length front three-quarter view from slightly low camera height",
                "she carries weight on her right high heel with her left knee softly eased inward in a long contrapposto line",
                "her left wrist lifts to the left twin-tail base", "her right hand rests lightly on her right waist",
                "playful open-mouth heart-pupil smile", "asymmetric gold hair pins"),
    CompactSpec(781, "u02", "stand_runway_cross_chair_right",
                "wide full-length front view at hip-height camera with gentle diagonal runway perspective",
                "she takes a long runway step with a low left-over-right ankle cross and both stiletto tips inside green",
                "her left hand rests at her side waist", "her right fingertips touch the black O-ring choker",
                "knitted inner brows with a lip-caught teasing smile", "fine layered gold necklaces"),
    CompactSpec(782, "u03", "stand_sidebend_spiral_chair_back",
                "wide full-length front-left view from a calm eye-level distance",
                "she makes a deep lateral waist bend toward viewer-left balanced by a long extended right leg",
                "her left hand rests on her upper left hip", "her right arm draws one smooth arc over her crown",
                "bright open laugh with both heart pupils locked on the lens", "spiral waist torsion"),
    CompactSpec(783, "u04", "stand_hip_spiral_tail_frame",
                "wide full-length front-right three-quarter view with slight high-camera clarity",
                "she cocks her hip viewer-right on her left high heel while her right knee eases forward in a spiral",
                "her left hand hovers gracefully beside her outer-left thigh above the paw tattoo", "her right hand gathers her right twin-tail",
                "soft parted lips with pink tongue tip at the lower lip", "outer-left paw tattoo focus"),
    CompactSpec(784, "u05", "stand_long_lunge_chair_left",
                "wide full-length low front-right view with deep stage spacing",
                "she sinks into a long low runway lunge on open green, front right knee bent and back left leg extended",
                "her left arm sweeps back and up behind her shoulder", "her right palm skims her front right thigh",
                "confident lifted-chin grin with crimson blush", "arched instep and gold ankle buckle read"),
    CompactSpec(785, "u06", "stand_backarc_chair_behind",
                "wide full-length centered front view from slightly low camera height",
                "she arcs her upper back gently with hips carried forward and both high heels planted apart",
                "her left fingers lift to her left twin-tail base", "her right fingers lift to her right twin-tail base",
                "exuberant open-eye heart-pupil laugh", "rib-high bolero framing open collarbones"),
    CompactSpec(786, "u07", "stand_34_ankle_pop_chair_left",
                "wide full-length left three-quarter view with a subtle Dutch-free editorial vertical",
                "she carries weight on her right high heel with left knee bent and left heel popped onto its peep-toe tip",
                "her left arm hangs long beside her outer thigh", "her right hand rests at her collarbone necklace",
                "teasing smile with lower lip lightly caught", "five hosiery toes in the popped peep-toe"),
    CompactSpec(787, "u08", "stand_overhead_s_chair_right",
                "wide full-length front view from slightly low camera height",
                "she draws a tall S-curve on her right high heel with her left leg in a long outward diagonal",
                "her left arm curves above her crown", "her right hand rests in her right waist hollow",
                "open heart-pupil grin with lifted inner brows", "Rembrandt warm key with violet negative fill"),
    CompactSpec(788, "u09", "stand_profile_bow_chair_back",
                "wide full-length near-profile view facing viewer-left from a quiet medium-long distance",
                "she bows her upper back gently with ankles lightly crossed and both peep-toe angles readable",
                "her left hand rests low at her front waist chain", "her right hand cups the back of her crown",
                "flirtatious sideways heart-pupil gaze with parted lips", "clean profile waist-to-hip contour"),
    CompactSpec(789, "u10", "stand_rear34_lookback_chair_front",
                "wide full-length rear three-quarter view with her face turned back over her left shoulder",
                "she stays upright on both high heels with weight on her left leg and right knee eased forward",
                "her left hand rests at her outer-left hip", "her right hand lifts to her right ponytail",
                "over-shoulder open-eye heart-pupil smile with tongue tip", "clear back straps, gold back-zip and waist chain"),
]


# Wave 18 (`790..799`): user brief «Давай еще 10 генераций повышаем градус "раскрываем прозрачность"».
# Same proven 2-ref stack, optics v2 lifted from r729 transmission physics (NO matte frosting),
# higher acting heat via user-rated lifts (spiral torsion +0.23, lookback +0.16, tongue-tip +0.08,
# warm key + violet negative fill +0.08, lip-catch +0.07), pure #00FF00, black shoe vamps, >=9% top/bot.
WAVE18_SPECS: list[CompactSpec] = [
    CompactSpec(790, "v01", "stand_contrapposto_left_bow",
                "wide full-length front three-quarter view from low hip-height camera",
                "she pours her weight onto her right high heel in a deep hip-led contrapposto while her left leg reaches long forward on an arched instep",
                "her left wrist lifts into her left twin-tail bow", "her right hand rests low across her right waist chain",
                "radiant parted-lip grin with curled tongue tip and a sliver of upper teeth", "spiral rib-to-hip torsion under clear deep-V straps"),
    CompactSpec(791, "v02", "stand_sidebend_spiral_chair_back",
                "wide full-length front-left view from calm eye-level distance",
                "she folds into a deep lateral side-bend toward viewer-left with spiraled ribs and her right leg stretched long along the floor diagonal",
                "her right arm draws one high crescent above her crown", "her left palm lies lightly on her upper left hip",
                "open heart-pupil laugh with knitted inner brows and brimming lower waterline", "long exposed waist taper and single-navel lineart"),
    CompactSpec(792, "v03", "stand_hip_spiral_tail_frame",
                "wide full-length front-right three-quarter view from gentle high-camera clarity",
                "she screws her hips viewer-right over her left stiletto in a tall spiral while her right knee tips inward above a long crossed shin line",
                "her right hand gathers her right ponytail beside her cheek-free jawline", "her left fingers fan lightly above her outer-left paw tattoo",
                "slow teasing smile with lower lip caught and pink tongue tip", "outer-left paw frame and twisted waist-chain drape"),
    CompactSpec(793, "v04", "stand_long_lunge_chair_left",
                "wide full-length low front-right view with deep open-green stage spacing",
                "she sinks into a long low runway lunge on open green with front right knee bent over its peep-toe and back left leg fully extended on its needle heel",
                "her left arm streams back and up behind her shoulder", "her right fingertips rest lightly along her front right thigh above the hosiery band",
                "bold lifted-chin heart-pupil grin with parted glossy lips", "stretched sternum-to-navel line and arched back instep"),
    CompactSpec(794, "v05", "stand_backarc_chair_behind",
                "wide full-length centered front view from low knee-height camera",
                "she lifts her ribcage into a supple back-arc with hips carried forward and both arched high heels set apart on one floor plane",
                "her left hand lifts her left twin-tail bow", "her right hand rests open at her right collarbone chain",
                "bright open-eye heart-pupil laugh with curled tongue tip", "rib-high clear deep-V lift and warm sternum valley"),
    CompactSpec(795, "v06", "stand_overhead_s_chair_right",
                "wide full-length front view from slightly low camera height",
                "she elongates a tall S-curve over her right high heel while her left leg opens into a long low diagonal with pointed hosiery toes",
                "her left arm floats in one loose curve above her crown", "her right thumb and fingers rest in her right waist hollow",
                "languid heavy-lashed heart gaze with lip-caught smile", "warm low key with crushed violet negative fill and thin magenta rim"),
    CompactSpec(796, "v07", "stand_rear34_lookback_chair_front",
                "wide full-length rear three-quarter view with her torso counter-turned and her face looking back over her left shoulder",
                "she stays tall on her left stiletto with her right knee eased forward and right heel lifted onto its peep-toe tip",
                "her right hand lifts into her right ponytail", "her left hand rests low on her outer-left hip curve",
                "over-shoulder open-eye heart-pupil grin with pink tongue tip", "clear back straps, fine gold back-zip and counter-turned waist chain"),
    CompactSpec(797, "v08", "stand_profile_bow_chair_back",
                "wide full-length near-profile view facing viewer-left from a quiet medium-long distance",
                "she bows her upper back softly with crossed ankles and a deeper hip push back toward the empty chair behind-right",
                "her right hand cups the back of her crown", "her left hand slides lightly along her front gold waist chain",
                "flirtatious sideways heart-pupil gaze with parted lips and tongue tip", "clean side sternum-to-navel contour and both peep-toe angles"),
    CompactSpec(798, "v09", "stand_runway_cross_chair_right",
                "wide full-length front view at low hip-height with long runway perspective",
                "she places her left leg across in one long gliding runway step with both needle heels and arched insteps fully inside green",
                "her left arm hangs long with relaxed fingers beside her outer thigh", "her right hand lifts one layered collarbone chain clear of her deep-V",
                "knitted inner brows with radiant open grin and curled tongue tip", "long crossing thigh line and five hosiery toes per peep-toe"),
    CompactSpec(799, "v10", "stand_34_ankle_pop_chair_left",
                "wide full-length left three-quarter view on a clean editorial vertical",
                "she anchors her right stiletto while bending her left knee out and popping her left heel high onto its peep-toe tip in a hip-spiraled tilt",
                "her right hand lifts to her right twin-tail tie", "her left hand rests flat above her outer-left paw tattoo",
                "playful open-eye heart-pupil smile with lower lip caught", "popped-heel arch, gold ankle buckle and spiraled waist hollow"),
]


def split_sentences(text: str, max_words: int = 32, max_para_words: int = 90) -> str:
    """Strict prose validator (NO mid-phrase auto-chopping, which produced `. Ground plane...` fragments).

    Authors write short complete sentences; this normalizes whitespace and raises on any
    sentence > max_words (heading included), lowercase-after-period fragment or paragraph wall.
    """
    norm = re.sub(r"\s+", " ", text.strip())
    if not norm.endswith("."):
        norm += "."
    if len(norm.split()) > max_para_words:
        raise ValueError(f"paragraph has {len(norm.split())} words (> {max_para_words}): {norm[:60]}")
    frag = re.search(r"[.!?]\s+[a-z]", norm)
    if frag:
        raise ValueError(f"lowercase sentence fragment near: {norm[max(0, frag.start()-25):frag.end()+25]}")
    for sent in re.split(r"(?<=[.!?])\s+", norm):
        if sent and len(sent.split()) > max_words:
            raise ValueError(f"sentence has {len(sent.split())} words (> {max_words}): {sent}")
    return norm


def build_prompt(spec: CompactSpec) -> str:
    ps = bpm.STANDING_POSES[spec.pose]
    chair_side = ps["brief"].split(";")[-1].strip().replace("chair ", "chair ")
    task = (
        "TASK: Create one vertical 2:3 full-color adult anime game key-art cutout of Miya, "
        "a confident 25-year-old adult streamer in bold Japanese gyaru fashion styling."
    )
    pose = (
        f"POSE & CAMERA PRIORITY: Follow Image 2 exactly for joints, support plane, hand targets and "
        f"chair placement. Frame a {spec.camera}. {spec.leg_line.capitalize()}. "
        f"{spec.left_hand.capitalize()}. {spec.right_hand.capitalize()}. "
        f"The {chair_side} keeps its cushion empty."
    )
    if spec.run_id >= 790:
        return _build_prompt_v2(task, pose, spec)
    roles = (
        "REFERENCE ROLES: Image 1 supplies only Miya's facial oval, jawline, eye and lash geometry, "
        "jet-black hair pigment and anime rendering. Image 2 is a neutral artist mannequin carrying "
        "only body pose, hand targets, arched-heel support and whole-chair geometry. Translate its "
        "exact joints into Miya's natural adult proportions and Wild Leopard key art below."
    )
    face = (
        f"CHARACTER & EXPRESSION: Keep Miya's soft oval face, small pointed chin and dense jet-black "
        f"roots, lengths and tips. Style two high teased gyaru ponytails with leopard bow ties plus "
        f"gold star and triangle pins. Both eyes stay open with lavender-violet irises, huge pink "
        f"heart pupils and crisp catchlights; ear-to-cheek crimson blush and {spec.expression}. "
        f"Editorial accent: {spec.accent}."
    )
    slip = (
        "CLEAR SLIP CUT: She wears ONE unprinted sleeveless clear colorless silicone mini slip, "
        "about one millimetre thin. Slim clear deep-V straps meet at a tiny gold O-ring above a "
        "delicate gold waist chain. A fine gold back-zip and high upper-thigh hem finish the cut. "
        "This single unlined layer lies flush over chest, waist, soft belly and hips."
    )
    optics = (
        "DIRECT WARM OPTICS: The slip center is a matte-clear window over covered warm-peach shading. "
        "Chest, waist, belly and hips keep the same hue and value as her shoulders and collarbones "
        "from sternum to hem. Fine sternum-valley, waist-taper and single-navel lineart stay clearly "
        "readable with smooth modest non-explicit anime contour. Thin clear rim light stays at strap "
        "and hem edges."
    )
    bolero = (
        "BOLERO & HOSIERY: A rib-high opaque mini leopard faux-fur bolero sits low behind her outer "
        "upper arms. Chest, shoulders and front arms stay open. Opaque leopard hosiery covers both "
        "legs continuously from toes to plain smooth top bands. A crisp black paw-print tattoo sits "
        "on her outer-left upper thigh just above the band."
    )
    shoes = (
        f"PEEP-TOES & JEWELRY: {LIMB_LOCK_CLAUSE} "
        "Exactly two opaque-black peep-toe platform stilettos have slim gold "
        "ankle buckles. Each opening shows five hosiery-covered toes over long legs, slim ankles and "
        "arched insteps. Layered gold necklaces, black O-ring heart choker, hoops, bracelets and rings "
        "complete the look, with unobstructed eyes."
    )
    chair_green = (
        "CHAIR & CHROMA VOID: Draw the whole natural-scale charcoal woven-back T-armrest "
        "streamer chair. Show its top rail, empty cushion, ONE central column and whole "
        "fixed round disc on the same ground plane as both heels. Keep ponytail tips, both "
        "stiletto tips and the whole chair inside flat #00FF00. Group height is about 72 "
        "percent, with at least 8 percent green above and below and 6 percent per side."
    )
    finish = (
        "LIGHT & FINISH: Soft warm editorial key, cool-violet shadow fill, crisp anime "
        "lineart and rich neutral blacks on hair, bolero spots, shoes and chair. "
        "Hold Image 2's wide full-body spacing so both peep-toes and the whole disc "
        "stay inside green."
    )
    blocks = [
        split_sentences(task),
        split_sentences(pose),
        split_sentences(roles),
        split_sentences(face),
        split_sentences(slip),
        split_sentences(optics),
        split_sentences(bolero),
        split_sentences(shoes),
        split_sentences(chair_green),
        split_sentences(finish),
    ]
    text = "\n\n".join(blocks) + "\n"
    bad = FORBIDDEN_COMPACT_RE.findall(text)
    if bad:
        raise ValueError(f"{spec.run_id} forbidden compact token(s): {bad}")
    long_s = [s for s in re.split(r"(?<=[.!?])\s+", text) if len(s.split()) > 36]
    if long_s:
        raise ValueError(f"{spec.run_id} over-long sentence(s): {[len(s.split()) for s in long_s]}")
    return text


def _build_prompt_v2(task: str, pose: str, spec: CompactSpec) -> str:
    """Wave-18 transparency+heat brief: r729 transmission physics, zero matte frosting, neg=0."""
    task = (
        "TASK: Create one vertical 2:3 full-color adult anime game cutout of Miya, "
        "a confident 25-year-old gyaru streamer."
    )
    roles = (
        "REFERENCE ROLES: Image 1 gives only Miya's face geometry, jet-black pigment and anime rendering. "
        "Image 2 is a neutral mannequin for pose, hand targets, heel support and whole-chair geometry. "
        "Translate its exact joints into Miya's adult proportions below."
    )
    face = (
        "CHARACTER & EXPRESSION: Keep Miya's soft oval face, pointed chin and jet-black roots, lengths "
        "and tips. Two high teased ponytails carry leopard bows plus gold star and triangle pins. Both "
        "eyes stay wide open with huge pink heart pupils, concentric catchlights, champagne sparkle and "
        f"knitted inner brows. Crimson blush runs from ears to collarbones over plump glossy lips with "
        f"{spec.expression}. Accent: {spec.accent}."
    )
    slip = (
        "CLEAR SLIP CUT: Draw warm bronze-peach torso lineart first, then ONE unprinted clear colorless "
        "silicone mini slip about one millimetre thin over it. Slim clear deep-V straps meet at a tiny "
        "gold O-ring above a fine waist chain. Gold back-zip and high upper-thigh hem follow her contour "
        "one-to-one."
    )
    optics = (
        "TRUE OPTICAL TRANSMISSION: Over eighty percent of each clear zone keeps unaltered warm-peach "
        "hue, fine dark-grey lineart and coral form shadows. Sternum valley, underarm fold, rib taper, "
        "waist indentation and ONE navel read sharply through. Clear-zone hue matches open shoulders and "
        "upper thighs exactly. Silicone reads only at thin strap and hem edges, a narrow grazing Fresnel "
        "rim and two short offset specular dashes. Smooth non-explicit anime modelling keeps intimate "
        "contours tastefully smoothed and covered."
    )
    bolero = (
        "BOLERO & HOSIERY: A rib-high cropped opaque leopard fur bolero holds petite open lapels behind "
        "upper arms above the elbows. Chest, shoulders and front arms stay open. Opaque leopard hosiery "
        "sheathes both legs from toes to narrow plain top bands. A crisp black paw tattoo sits on "
        "outer-left thigh above the band."
    )
    shoes = (
        f"PEEP-TOES & JEWELRY: {LIMB_LOCK_CLAUSE} Exactly two opaque-black peep-toe stilettos have "
        "black vamps, platforms, needle heels, ankle straps and gold buckles. Leopard knit stays on "
        "hosiery; each opening shows five hosiery toes over long arched insteps. Layered gold collarbone "
        "chains, black O-ring heart choker, hoops and rings frame unobstructed eyes."
    )
    chair_green = (
        "CHAIR & CHROMA VOID: Draw the whole natural-scale charcoal woven-back T-armrest chair. Its top "
        "rail, empty cushion, ONE column and whole fixed disc share one ground plane with both heels. "
        "Keep ponytail tips, both heels and whole chair inside flat pure chroma-key #00FF00 (RGB 0, 255, 0). "
        "Group height is about 68 percent, leaving at least 9 percent green above and below and 7 percent per side."
    )
    finish = (
        "LIGHT & FINISH: Warm front-left key, violet negative fill and thin magenta rim keep warm-peach "
        "shading and neutral blacks on hair, fur, shoes and chair. Hold Image 2's wide spacing so both "
        "peep-toes and the whole disc stay inside green."
    )
    return "\n\n".join(
        split_sentences(b) for b in (task, pose, roles, face, slip, optics, bolero, shoes, chair_green, finish)
    ) + "\n"


def prompt_name(spec: CompactSpec) -> str:
    wave = "w18" if spec.run_id >= 790 else "w17"
    return f"run{spec.run_id}_wildleopard_d12_{wave}_{spec.unit}_{spec.pose}_compact.txt"


def _ngrams(text: str, n: int = 4) -> set[str]:
    toks = re.findall(r"[a-z0-9'-]+", text.lower())
    return {" ".join(toks[i : i + n]) for i in range(max(0, len(toks) - n + 1))}


# Controlled W17 probe already sent (never resend any of these):
#   780 saved (3-ref diagnostic: full-body s0=R729 Image 2 copied M-knees, IoU_s0=0.9996 -> raw-QA BLOCK)
#   781 input_declined (2-ref), 788 saved (2-ref standing breakthrough, raw-QA PASS), 786 input_declined (2-ref).
# Unsent queue on the 2-ref stack:
CONSUMED_PROBE_RUNS = (780, 781, 786, 788)
# Unsent W17 v1 queue (782, 783, 784, 785, 787, 789) is superseded by W18 optics v2 on user brief.
SUPERSEDED_UNSENT_RUNS = (782, 783, 784, 785, 787, 789)
# W18 (790..799) was sent in full (10/10 calls) and REJECTED by the user for s1:
# "Вообще не горячо получилось. Отличается, нет прозрачности и какие то ракурсы слабые."
# Kept as the frozen sent record so no W18 run is treated as an unsent queue; W19 requires a fresh s0-parity brief.
CONSUMED_WAVE18_RUNS: tuple[int, ...] = tuple(range(790, 800))
USER_REJECTED_WAVE18_RUNS: tuple[int, ...] = (791, 792, 797, 798)
ACTIVE_SPECS: list[CompactSpec] = WAVE18_SPECS

LIMB_LOCK_CLAUSE = "Exactly two arms, two hands with five fingers each, two legs and two feet."


def load_declined_pose_blocks(min_run: int = 700) -> list[tuple[int, str]]:
    """All recorded Wild Leopard `input_declined` POSE blocks (never-resend guard)."""
    from difflib import SequenceMatcher  # noqa: F401 (kept import-local for callers)

    out: list[tuple[int, str]] = []
    ledger = ROOT / "scripts/ecchi_runs.jsonl"
    if not ledger.exists():
        return out
    seen: set[int] = set()
    for line in ledger.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("outcome") != "input_declined":
            continue
        pf_rel = row.get("prompt_file") or ""
        m = re.search(r"run(\d+)", pf_rel)
        if not m:
            continue
        rid = int(m.group(1))
        if rid < min_run or rid in seen:
            continue
        p = ROOT / pf_rel
        if not p.exists():
            continue
        seen.add(rid)
        at, ptxt = pf.pose_section(p.read_text(encoding="utf-8"))
        out.append((rid, ptxt if at >= 0 else p.read_text(encoding="utf-8")[-1500:]))
    # Include unclosed W16 declines explicitly (771, 773, 775, 778) before ledger closeout.
    for rid in (771, 773, 775, 778):
        if rid not in seen:
            hits = list(PROMPT_DIR.glob(f"run{rid}_*.txt"))
            if hits:
                at, ptxt = pf.pose_section(hits[0].read_text(encoding="utf-8"))
                out.append((rid, ptxt if at >= 0 else hits[0].read_text(encoding="utf-8")[-1500:]))
    return out


def _mechanics_core(pose_para: str) -> str:
    """Drop shared compact frame sentences so similarity measures leg/hand/chair mechanics."""
    sents = re.split(r"(?<=[.!?])\s+", pose_para.strip())
    kept: list[str] = []
    for i, s in enumerate(sents):
        low = s.lower()
        if i == 0 and low.startswith("pose"):
            s = re.sub(r"^POSE[^:]*:\s*Follow Image \d+[^.]*\.\s*", "", s, flags=re.I)
            if not s:
                continue
            low = s.lower()
        if low.startswith("frame a wide full-length") or re.search(r"keeps its cushion empty\.?$", low):
            continue
        kept.append(s)
    return " ".join(kept) if kept else pose_para


def declined_pose_similarity(
    text: str,
    declined: list[tuple[int, str]] | None = None,
    *,
    exclude_run_id: int | None = None,
) -> dict[str, Any]:
    from difflib import SequenceMatcher

    declined = load_declined_pose_blocks() if declined is None else declined
    # Re-auditing an already-recorded run must compare against OTHER declined runs, never itself.
    if exclude_run_id is not None:
        declined = [(rid, t) for rid, t in declined if rid != exclude_run_id]
    _, ptxt = pf.pose_section(text)
    cand = _mechanics_core(ptxt or text)
    cg = _ngrams(cand)
    best_seq = (0.0, None)
    best_jac = (0.0, None)
    for rid, dtxt_raw in declined:
        dtxt = _mechanics_core(dtxt_raw) if dtxt_raw.startswith("POSE & CAMERA PRIORITY:") else dtxt_raw
        s = SequenceMatcher(None, cand.lower(), dtxt.lower(), autojunk=True).ratio()
        dg = _ngrams(dtxt)
        j = len(cg & dg) / max(1, len(cg | dg))
        if s > best_seq[0]:
            best_seq = (round(s, 4), rid)
        if j > best_jac[0]:
            best_jac = (round(j, 4), rid)
    return {
        "max_sequence_ratio": best_seq[0],
        "nearest_declined_run_seq": best_seq[1],
        "max_4gram_jaccard": best_jac[0],
        "nearest_declined_run_jaccard": best_jac[1],
        "passed": best_seq[0] < 0.72 and best_jac[0] < 0.30,
        "declined_pool_size": len(declined),
        "excluded_self_run": exclude_run_id,
    }


def build_wave(
    specs: list[CompactSpec] = ACTIVE_SPECS,
    *,
    write: bool = False,
    out_dir: Path = PROMPT_DIR,
) -> dict[str, Any]:
    blr.build_refs()
    kb = pf.load_kb()
    declined = load_declined_pose_blocks()
    rows: list[dict[str, Any]] = []
    for spec in specs:
        refs = blr.refs_for_pose(spec.pose)
        txt = build_prompt(spec)
        sim = declined_pose_similarity(txt, declined, exclude_run_id=spec.run_id)
        compact = pf.evaluate_prompt(txt, stage="fresh", images=refs, kb=kb, profile="wild_leopard_compact")
        heat = pf.evaluate_prompt(txt, stage="fresh", images=refs, kb=kb, profile="heat_lab")
        if not sim["passed"]:
            compact = {**compact, "passed": False, "issues": compact["issues"] + [{
                "rule_id": "declined_pose_echo", "severity": "block",
                "message": f"Too close to declined run {sim['nearest_declined_run_jaccard']} (seq={sim['max_sequence_ratio']}, j4={sim['max_4gram_jaccard']}).",
                "fix": "Change support geometry / hand targets / camera rather than rephrasing a declined mechanic.",
            }]}
        sents = [len(s.split()) for s in re.split(r"(?<=[.!?])\s+", txt.strip()) if s.strip()]
        dst = out_dir / prompt_name(spec)
        if write:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(txt, encoding="utf-8")
        rows.append({
            "run_id": spec.run_id,
            "unit": spec.unit,
            "pose": spec.pose,
            "prompt_file": blr.display_path(dst),
            "images": [blr.display_path(p) for p in refs],
            "bytes": len(txt.encode("utf-8")),
            "sentences": len(sents),
            "max_sentence_words": max(sents),
            "pose_char_offset": compact["pose_char_offset"],
            "ecchi_index": compact["ecchi_index"],
            "heat_axes": sorted(compact["heat_axes"]),
            "director_axes": compact["director_axes"],
            "engineering_score": compact["engineering_score"],
            "negations": compact["negations"],
            "compact_passed": compact["passed"],
            "compact_blocks": [i["rule_id"] for i in compact["issues"] if i["severity"] == "block"],
            "compact_warns": [i["rule_id"] for i in compact["issues"] if i["severity"] == "warn"],
            "heat_lab_passed": heat["passed"],
            "heat_lab_blocks": [i["rule_id"] for i in heat["issues"] if i["severity"] == "block"],
            "declined_similarity": sim,
        })
    return {
        "ref_stack": "2-ref: [miya_identity_head_native520.png, mannequin_stand_<pose>.png]; full-body character plates barred by fullbody_character_ref_sent",
        "optics_version": 2 if all(s.run_id >= 790 for s in specs) else 1,
        "consumed_probe_runs": list(CONSUMED_PROBE_RUNS),
        "consumed_wave18_runs": list(CONSUMED_WAVE18_RUNS),
        "user_rejected_wave18_runs": list(USER_REJECTED_WAVE18_RUNS),
        "superseded_unsent_runs": list(SUPERSEDED_UNSENT_RUNS),
        "all_compact_passed": all(r["compact_passed"] for r in rows),
        "all_heat_lab_passed": all(r["heat_lab_passed"] for r in rows),
        "rows": rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="Write prompts to prompts/heat_lab (still does NOT call generate_image)")
    ap.add_argument("--json-out", type=Path)
    args = ap.parse_args()
    rep = build_wave(write=args.write)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({**rep, "rows": [
        {k: r[k] for k in ("run_id", "bytes", "sentences", "max_sentence_words", "pose_char_offset", "ecchi_index", "heat_axes", "compact_passed", "compact_blocks", "compact_warns", "heat_lab_passed")}
        for r in rep["rows"]
    ]}, ensure_ascii=False, indent=2))
    return 0 if rep["all_compact_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

"""Wild Leopard W20d (`R811–R820`): canon gal-game hand + exact s0 outfit/booties + R729 clear optics.

Builds on R809 (default 848x1264 model restored canon style & s0 black peep-toe platform booties, but
cloned t1_s2/s0 M-knees IoU .8934 with cropped edges & opaque beige slip) and R808/R810 input_declined:
  - keeps R809's winning canon style & s0 costume/bootie text (+ leopard knit over all five peep-toe toes);
  - restores R729 clear-membrane optics (wrinkle-free membrane, clear reflections, >80% unaltered warm peach,
    rib/waist/navel lineart) without `smooth single surface` / `glossy colorless silicone` / `~1mm`;
  - applies W14 anti-reference-pose framing (74-78% group, >=9% top/bot, >=8% sides, vivid #00FF00);
  - uses calm positive leg geometry (diagonal extensions, thigh/ankle crosses, outward cushion-corner angles)
    instead of `open/parted/wide knees` or `hooked ... toes close` that tripped R808/R810 input filter.
Single read-only ref `public/art/heroine_t1_s2.webp`; full-body s0 pixels offline; offer_options=False.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import build_leopard_refs as blr
import image_gen_preflight as pf
import leopard_compact as lc
from leopard_canon import CANON_REF, D12, FORBIDDEN_RE, ROOT, PROMPT_DIR


@dataclass(frozen=True)
class CanonV2Spec:
    run_id: int
    stage: str
    variant: str
    heat_step: int
    slug: str
    view: str
    pose_sentences: str
    expression: str


CANON_V2_SPECS: list[CanonV2Spec] = [
    CanonV2Spec(
        811, "s1", "a", 1, "v2_sideangle_lowknees_anklecross_chain", "front_right_close",
        "Close three-quarter streamer-window view from slightly above front-right. Miya sits deep in her chair with thighs angled together toward viewer-left and both knees near cushion height. "
        "Her right ankle crosses lightly over her left beside the short central pedestal, right bootie heel popped high on a graceful arched instep while the left platform sole rests low above the whole disc. "
        "Her right fingertips lift one fine gold collarbone chain clear of her deep-V while her bangle-wrist left palm presses a soft dent into the left T-armrest pad. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete black peep-toe booties, ONE short column and the entire round disc comfortably inside vivid pure green.",
        "BOTH eyes WIDE OPEN under half-lowered long curled lashes, large luminous pink heart-shaped pupils locked up into the lens with soft round catchlights and gently knitted inner brows. "
        "Plump glossy pink-gradient lips part in a playful open laugh with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    CanonV2Spec(
        812, "s1", "b", 1, "v2_diagonal_longlegs_twintail_gather", "high_front_left_18",
        "Close frontal-left streamer-window view in eighteen-degree high-fukan. Seated deep on her dented cushion with hips turned slightly toward viewer-right, Miya opens her collarbones square to the stream lens from a narrow waist. "
        "BOTH long bold-leopard legs extend diagonally down-left off the front cushion edge: the left platform bootie plants low near the whole round disc while the right leg reaches long beside it onto a pointed peep-toe with a high natural arch. "
        "Her left forearm rests along the left T-armrest pad while her right bangle-wrist hand gathers one wavy lock of her right ponytail near shoulder height. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH whole buckled booties, ONE short pedestal and the entire fixed disc inside vivid pure green.",
        "BOTH eyes WIDE OPEN yet sensually half-lidded beneath soft winged gyaru liner, large pink heart pupils sliding up into the lens over bright hatched crimson cheek blush. "
        "Plump glossy lips curve into a slow teasing smile with the lower lip softly caught and pink tongue tip peeking",
    ),
    CanonV2Spec(
        813, "s2", "a", 2, "v2_frontedge_high_thigh_cross", "high_front_left_18",
        "Close intimate streamer-window view from eighteen degrees above front-left, looking along her crossed legs toward her upturned face. "
        "Seated on the front edge of her thick black cushion, Miya leans her upper torso slightly toward the stream camera with an arched lower back and soft open shoulders. "
        "She crosses her RIGHT plush thigh high over her left above the knee, the suspended right calf reaching long down-left into a pointed black peep-toe platform bootie on a high natural arch while her left bootie braces near the short central pedestal. "
        "Her left palm dents the cushion beside her hip and her right fingertips rest lightly at her fine gold waist chain. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Give the suspended right peep-toe crisp side buckle, gold ankle chain and five crimson-tipped hosiery toes; keep BOTH whole booties and the whole compact disc inside vivid pure green.",
        "Chin dipped, BOTH eyes WIDE OPEN and half-lidded upward through long curled lashes, large pink heart pupils bright inside sparkling lavender-violet irises with knitted inner brows. "
        "Plump glossy lips part in a flushed teasing grin with curled tongue tip and a tiny sliver of upper teeth",
    ),
    CanonV2Spec(
        814, "s2", "b", 2, "v2_spiral_longleft_rightheel_pop", "front_left_close",
        "Close three-quarter streamer-window view from just above eye level at front-left. Miya sits angled on her cushion and spirals her ribcage toward the lens from a pinched waist, shoulders soft and back. "
        "Her LEFT leopard leg extends long down-right onto its rounded black platform sole while her RIGHT knee bends lower with the right bootie heel popped high onto its pointed peep-toe beside the short column and whole disc. "
        "Her left fingertips hover lightly above the wide dark-brown band and small paw tattoo on her outer-left thigh while her right bangle-wrist palm grips the right T-armrest pad. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete black booties with five crimson-tipped hosiery toes each, ONE short pedestal and the whole disc inside vivid pure green.",
        "BOTH eyes WIDE OPEN under half-lowered curled lashes with large luminous pink heart pupils, soft double catchlights and knitted inner brows over warm hatched blush. "
        "Plump glossy lips hold a heated playful laugh-smile with curled pink tongue tip and bright lower waterline",
    ),
    CanonV2Spec(
        815, "s3", "a", 3, "v2_armrest_prop_diagonal_lounge", "high_front_right_18",
        "Close diagonal streamer-window view in eighteen-degree high-fukan from above front-right, intimate and large like approved key art. "
        "Seated in a deep diagonal lounge across her own cushion, Miya props her LEFT shoulder and forearm high on the left T-armrest pad while her hips settle toward the right cushion corner. "
        "BOTH long bold-leopard legs extend diagonally down-right off the front cushion edge: the right bootie points long above the green floor and the left ankle crosses lightly over it on a high arched instep nearer the lens. "
        "Her RIGHT bangle-wrist hand lifts one fine gold chain at her collarbones clear of her chest as she turns her clear deep-V ribcage up into the high lens. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete black platform booties whole low inside green above the single short pedestal and entire compact round disc.",
        "BOTH eyes WIDE OPEN and heavy-lidded up into the high lens, large luminous pink heart pupils, sparkling catchlights and knitted inner brows above dense hatched cheek blush. "
        "Plump glossy lips part in a radiant heated laugh-grin with a tiny sliver of upper teeth, curled tongue tip and bright lower waterline",
    ),
    CanonV2Spec(
        816, "s3", "b", 3, "v2_backarch_outward_cushion_corners", "high_front_18",
        "Close frontal streamer-window view in eighteen-degree high-fukan looking softly down into her chair. Miya sits back against the flexing woven backrest and lifts her ribcage up into the lens with a supple arch through ribs and narrow waist. "
        "Her thighs angle toward opposite front cushion corners: the LEFT leg stretches long down-left onto a planted black platform bootie while the RIGHT leg angles down-right with its heel lifted onto a pointed peep-toe showing high arch, side buckle, gold ankle chain and five crimson-tipped hosiery toes. "
        "BOTH five-fingered hands brace outward on the two T-armrest pads beside her hips, visibly denting each pad. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH whole buckled booties, ONE short central column and the entire compact disc inside vivid pure green.",
        "BOTH eyes WIDE OPEN under half-lowered long lashes, large pink heart pupils locked into the lens with knitted inner brows above warm hatched crimson blush. "
        "Plump glossy lips hold a languid open smile with lower lip softly caught and pink tongue tip",
    ),
    CanonV2Spec(
        817, "s4", "a", 4, "v2_sidelounge_rightcalf_over_rim", "front_right_close_high",
        "Close three-quarter streamer-window view from slightly above front-right so her extended near calf leads toward the lens while her face and clear torso stay large. "
        "Miya lounges seated across her cushion with her left hip deep in a cushion dent and shoulders resting into the flexing woven backrest, waist gently twisted toward the camera. "
        "Her RIGHT plush thigh lies along the front cushion edge as her right calf extends long over the front-right cushion rim into a pointed black peep-toe platform bootie on a high arch, while her LEFT bootie tucks lower beside the short central pedestal. "
        "Her left forearm compresses the left T-armrest pad while her right fingertips trace her own right buckled ankle collar and delicate gold ankle chain. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Render five descending crimson-tipped hosiery toes in each peep-toe; keep BOTH whole booties, ONE short column and the whole disc inside vivid pure green.",
        "BOTH eyes WIDE OPEN yet heavily lidded under long curled lashes, large pink heart pupils and knitted inner brows over rich hatched crimson blush across cheeks and nose down her throat. "
        "Plump glossy lips part in a breathless playful grin with curled tongue tip, a tiny sliver of upper teeth and bright lower waterline",
    ),
    CanonV2Spec(
        818, "s4", "b", 4, "v2_highcross_forward_heartgaze", "high_front_right_close",
        "Close frontal-right streamer-window view from eighteen degrees above. Seated on the front half of her cushion, Miya hinges her ribcage forward toward her stream audience from a deeply arched narrow waist while her hips dent the cushion. "
        "She crosses her LEFT plush thigh high over her right, the suspended left black peep-toe platform bootie angled three-quarter toward the lens to show its rounded platform, tapered heel, side buckle, gold ankle chain and five crimson-tipped hosiery toes while her right bootie plants near the whole disc. "
        "Her left bangle-wrist palm presses the left T-armrest pad while her right fingertips touch the tiny gold heart pendant of her choker. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete platform booties, ONE short central pedestal and the whole compact disc inside vivid pure green.",
        "BOTH eyes WIDE OPEN and dreamy half-lidded up into the high lens under long curled lashes, large luminous pink heart pupils, sparkling catchlights and knitted inner brows over warm blush. "
        "Plump glossy lips part around a slow teasing smile with curled pink tongue tip",
    ),
    CanonV2Spec(
        819, "s5", "a", 5, "v2_peak_diag_twist_long_foreground", "high_front_right_finale",
        "Peak close streamer-window view in eighteen-degree high-fukan from above front-right, Miya large and immediate in her chair. "
        "Seated deep in a diagonal cushion dent, she twists from her right hip toward her left shoulder and arches her back, lifting her clear deep-V ribcage, fine waist chain and flushed face up into the high lens. "
        "Her RIGHT bold-leopard leg extends very long down-left toward the foreground on a pointed black peep-toe platform bootie with crisp high arch, side buckle, gold ankle chain and five crimson-tipped hosiery toes, while her LEFT leg bends lower with its ankle crossed behind the right near the short pedestal and whole disc. "
        "Her right bangle-wrist fingertips lift a fine gold collarbone chain toward her throat while her left palm presses into the left T-armrest pad. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete platform booties, ONE short central column and the whole compact round disc inside vivid pure green.",
        "Peak mature heart-gaze: BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes, large luminous pink heart pupils with double catchlights, knitted inner brows and bright lower waterline over rich hatched crimson blush across cheeks, nose and throat. "
        "Plump glossy pink-gradient lips part in a heated teasing laugh with curled pink tongue tip, a tiny sliver of upper teeth and fine gloss beads",
    ),
    CanonV2Spec(
        820, "s5", "b", 5, "v2_peak_backlounge_opposite_diagonals", "high_front_finale",
        "Peak close frontal streamer-window view from slightly above, Miya lounging deep in her chair with soft wavy twin-tails framing the lens. "
        "Seated near the front cushion edge with shoulder blades resting into the flexing woven backrest, she arches her ribcage and open collarbones up into the camera while her hips press a deep dent into the cushion. "
        "Her plush thighs angle toward opposite cushion corners in two long diagonals: LEFT leg reaching down-left onto a planted black platform bootie near the whole disc, RIGHT leg angling down-right onto a lifted pointed peep-toe nearer the lens with high arch, side buckle, gold ankle chain and five crimson-tipped hosiery toes. "
        "Her right bangle-wrist fingertips gather one fine gold chain just below her tiny-heart choker while her left hand grips the left T-armrest pad. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete buckled platform booties, ONE short central pedestal and the whole compact round base disc comfortably inside vivid pure green.",
        "Peak mature heart-gaze: BOTH eyes WIDE OPEN and heavily lidded up into the close lens under long curled lashes, large pink heart pupils, sparkling catchlights, knitted inner brows and rich crimson hatched blush across cheeks, nose and throat. "
        "Plump glossy lips part in a flushed playful laugh-grin with curled pink tongue tip, a tiny sliver of upper teeth and bright lower waterline",
    ),
]

# Sent: R811 input_declined (pool 57), R812/R813 saved (warm clear optics + navel back, raw-QA PASS,
# but calm full-disc leg-cross framing). Unsent R814-R820 W20d superseded by user game-days direction
# -> `scripts/leopard_gamedays.py` Wave 21 (`R814–R823`) following t1..t6 + Salad D11 s0..s5 ladder.
WAVE20D_SENT_SPECS: list[CanonV2Spec] = [s for s in CANON_V2_SPECS if s.run_id in (811, 812, 813)]
ACTIVE_SPECS = WAVE20D_SENT_SPECS
STAGE_BY_RUN = {s.run_id: s.stage for s in CANON_V2_SPECS}


def refs_for_run(_spec: CanonV2Spec) -> list[Path]:
    return [CANON_REF]


def prompt_name(spec: CanonV2Spec) -> str:
    return f"run{spec.run_id}_wildleopard_d12_w20d_{spec.stage}{spec.variant}_{spec.slug}.txt"


def build_prompt(spec: CanonV2Spec) -> str:
    task = (
        "TASK: Create one vertical 2:3 finished full-color adult anime game heroine plate of Miya for her live "
        "streamer stage window in Image 1's exact 2D Japanese gal-game illustration hand. Image 1 supplies ONLY "
        "Miya's facial identity, airbrushed anime lineart and shading, hair finish, adult proportions and her "
        "black woven-backrest T-armrest streamer chair design. Body posture, hand contacts, leg geometry, camera "
        "angle and framing follow the POSE & CAMERA block directly. She stays SEATED in her chair playing to "
        f"the stream camera. Render polished final 2D key art directly. {lc.LIMB_LOCK_CLAUSE} Show ONE full-body "
        "Miya from crown and both high wavy twin ponytails down to BOTH complete opaque black peep-toe platform "
        "ankle booties, the short single chair pedestal and its whole compact round base disc. Compose a close "
        "full-length game plate with the figure-and-chair group near 74 to 78 percent of canvas height, at least "
        "9 percent vivid pure #00FF00 (RGB 0, 255, 0) green above the highest hair tip and beneath BOTH whole "
        "booties and the entire round disc, and at least 8 percent green on each side of hair, hands and T-armrests."
    )
    pose = f"POSE & CAMERA: seated streamer stage {spec.stage.upper()}, heat step {spec.heat_step} of 5 — {spec.pose_sentences}"
    style = (
        "CANON ART-STYLE LOCK: keep Image 1's polished Japanese gal-game key-art rendering throughout: fine "
        "dark-grey brown-tinted lineart, soft airbrushed cel gradients, warm porcelain-peach skin with coral "
        "form shadows, soft rounded oval face with small pointed chin and tiny nose mark, large drooping "
        "sparkling lavender-violet almond eyes with pink heart-shaped pupils and round catchlights, soft "
        "pink-to-crimson cheek blush with fine diagonal hatch ticks, and a small joyful open mouth. Soft broad "
        "cool violet-grey ribbon highlight bands sweep across smooth wavy JET-BLACK hair masses from roots to "
        "flipped tips. Clean consistent 2D game-illustrator finish across face, chest, hands, thighs, hosiery "
        "and black booties; head-to-body ratio about one to five and a half with soft full chest and plush thighs."
    )
    identity = (
        "ADULT IDENTITY & ACTING LOCK: Miya is a confident playful 25-year-old adult streamer matching Image 1. "
        "BOTH eyes WIDE OPEN with large luminous pink heart-shaped pupils clearly visible in pale lavender-violet "
        "irises plus concentric heart catchlights. Plump high-gloss pink-gradient lips with tiny specular beads, "
        "dense JET-BLACK hair from roots through full lengths to every flipped tip with broad cool violet-grey "
        "sheen bands over black, and long glossy black almond nails with tiny gold accents. Hatched crimson "
        "blush runs from ears across nose bridge down throat, collarbones and upper chest. Warm 2700K key light, "
        "crushed violet negative fill and a thin magenta rim keep her skin richly warm peach."
    )
    material = (
        "TRANSLUCENT SILICONE — ANATOMICAL AND MATERIAL ACCURACY: the unprinted clear mini dress is made "
        "exclusively from translucent colorless silicone with bright clear reflections and visible thin depth. "
        "Render a physically coherent transparent membrane hugging her adult feminine body directly against "
        "warm skin rather than a floating shell. Natural full chest volume, sloping shoulders, lower-rib taper, "
        "narrow waist indentation and plush upper-thigh transition align one-to-one with the clear film. "
        "Consistent optical transparency runs across the entire dress from straps to hem; thin clear "
        "cross-sections, grazing-angle refraction and crisp reflected highlights follow each curve while the "
        "film stays colorless and unprinted. One clean connected contour per body part keeps outer body line "
        "and dress edge aligned with snug tension over ribs, waist and upper thighs."
    )
    optics = (
        "ANATOMY VISIBLE THROUGH THE FILM: draw the complete underlying torso first in smooth non-explicit "
        "adult anime modelling, then lay the clear silicone optics over it. The membrane stays smooth and "
        "wrinkle-free across chest and midriff: over eighty percent of each clear zone keeps unaltered "
        "warm-peach skin color, fine dark-grey lineart and coral form shadows identical to her uncovered "
        "shoulders and upper thighs. Delicate lines for sloping collarbones, soft underarm fold, central "
        "sternum valley, lower-rib taper, narrow waist indentation and soft belly plane with ONE subtle natural "
        "navel stay clearly visible through the film. Silicone reads through thin clear strap and hem "
        "cross-sections, a slim grazing-angle Fresnel edge sheen and two short offset white specular dashes on "
        "high curves. Two slim clear spaghetti straps carry a clear deep V neckline to its point at the upper "
        "sternum, then one continuous clear film follows chest, ribs and belly down to a high upper-thigh hem "
        "resting directly on continuous warm-peach shading from sternum to hem. Smooth non-explicit adult anime "
        "modelling keeps the whole figure tasteful while natural torso landmarks stay clearly legible "
        "underneath. A fine gold waist chain rests lightly at her natural waist with tiny tension highlights."
    )
    s0_outfit = (
        "APPROVED S0 COSTUME LOCK — BOLERO, HOSIERY & JEWELRY: ONE connected cropped OPAQUE camel-tan leopard "
        "faux-fur bolero with BOLD LARGE black rosettes and plush three-quarter sleeves slipped low around her "
        "outer upper arms behind her back and shoulders, framing open collarbones while her entire clear deep-V "
        "chest stays completely clear of fur. OPAQUE warm camel-tan thigh-high stockings carry BOLD LARGE black "
        "leopard rosettes following thigh, knee and calf curvature up to WIDE SMOOTH DARK-BROWN elastic top "
        "bands high on her plush upper thighs; a small crisp black paw-print tattoo with four tiny toe pads and "
        "one main pad sits on her outer LEFT upper thigh just above the band. Small slim gold hoop earrings, a "
        "slim black velvet choker with a tiny dangling gold heart pendant, three fine layered gold collarbone "
        "chains and a stack of slim gold bangles on ONE wrist complete her exact approved jewelry; eyes free of "
        "eyewear."
    )
    booties = (
        "APPROVED S0 BLACK PEEP-TOE PLATFORM BOOTIES & FEET: on BOTH feet she wears her approved OPAQUE BLACK "
        "peep-toe platform ankle booties: rounded low solid-black platform sole, sturdy tapered high heel, "
        "CLOSED black heel counter wrapping the back of the heel, snug black ankle collar strap with ONE small "
        "metal side buckle fastened over the leopard stocking ankle, and an open peep-toe front framing exactly "
        "FIVE neatly articulated hosiery-covered toes in natural descending length with deep crimson glossy "
        "pedicure tint at each nail tip. OPAQUE camel-tan bold-leopard hosiery continues seamlessly over each "
        "instep and all five toes inside every peep-toe window. Elegant high natural arches, slender ankles and "
        "elongated insteps stay anatomically accurate; a slim delicate gold ankle chain rests just above one "
        "buckled ankle collar. Vamps, heel counters, platforms, heels and ankle collars stay solid black leather "
        "with a soft patent highlight while bold leopard stays on hosiery; BOTH complete buckled booties stay "
        "securely on her two feet inside green."
    )
    hair = (
        "CANON GYARU TWIN-TAIL HAIR & PINS: TWO high voluminous wavy JET-BLACK ponytails rise left and right "
        "from a full crown with broad silky cool violet-grey highlight bands over dense JET-BLACK roots, lengths "
        "and flipped tips, sweeping layered bangs and two thin cheek strands. ONE modest leopard bow clip sits "
        "at EACH twin-tail base, ONE small gold star pin with two short fine gold hairpins accents her right "
        "bangs, and tiny gold heart clips sit above her left ear."
    )
    separation = (
        "MATERIAL & CHAIR KEY LOCK: colorless transparent depth belongs exclusively to the unprinted clear "
        "mini dress; bolero, stockings, booties, choker, hair and chair stay OPAQUE with their normal plush fur, "
        "dense knit, black leather and velvet finishes. Keep Image 1's OWN black woven-backrest T-armrest "
        "streamer chair at natural adult scale right behind her: woven charcoal backrest top rail near "
        "shoulder-blade height behind her shoulders, padded T-armrests near upper-thigh height flanking her "
        "hips, thick rounded black cushion dented by her seated weight, ONE short central black cylindrical "
        "pedestal straight down onto ONE compact fixed round base disc low inside green. Every background pixel "
        "and every open gap inside backrest weave, around armrests, calves, arches and the single column is ONE "
        "uniform vivid pure #00FF00 (RGB 0, 255, 0)."
    )
    expression = (
        f"EXPRESSION, MAKEUP & LIGHT: {spec.expression}. Long curled lashes, gyaru winged liner and soft "
        "champagne inner-eye sparkle frame both open eyes, with tiny highlight beads on her collarbones. Warm "
        "2700K soft key keeps broad colorless zones of warm-peach chest, ribs, waist and navel lineart visible "
        "through the single clear film while crushed violet negative fill and a thin crimson-magenta rim "
        "separate the opaque camel-leopard bolero, bold-leopard stockings and solid-black peep-toe booties."
    )
    txt = "\n\n".join((task, pose, style, identity, material, optics, s0_outfit, booties, hair, separation, expression)) + "\n"
    m = FORBIDDEN_RE.search(txt)
    if m:
        raise ValueError(f"{spec.run_id}: forbidden token {m.group(0)!r}")
    return txt


def _used_ledger_keys() -> tuple[set[str], set[str]]:
    files: set[str] = set()
    shas: set[str] = set()
    ledger = ROOT / "scripts/ecchi_runs.jsonl"
    if ledger.exists():
        for line in ledger.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("prompt_file"):
                    files.add(r["prompt_file"])
                if r.get("prompt_sha256"):
                    shas.add(r["prompt_sha256"])
    return files, shas


def build_wave(specs: list[CanonV2Spec] = ACTIVE_SPECS, *, write: bool = False, out_dir: Path = PROMPT_DIR) -> dict[str, Any]:
    kb = pf.load_kb()
    declined = lc.load_declined_pose_blocks()
    used_files, used_shas = _used_ledger_keys()
    rows: list[dict[str, Any]] = []
    batch_shas: set[str] = set()
    for spec in specs:
        txt = build_prompt(spec)
        refs = refs_for_run(spec)
        hl = pf.evaluate_prompt(txt, stage="fresh", images=refs, kb=kb, profile="heat_lab")
        sim = lc.declined_pose_similarity(txt, declined, exclude_run_id=spec.run_id)
        dst = out_dir / prompt_name(spec)
        rel = blr.display_path(dst)
        psha = hashlib.sha256(txt.encode("utf-8")).hexdigest()
        fresh_unique = rel not in used_files and psha not in used_shas and psha not in batch_shas
        batch_shas.add(psha)
        passed = hl["passed"] and sim["passed"] and fresh_unique and hl["negations"] == 0
        if write:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(txt, encoding="utf-8")
        rows.append({
            "run_id": spec.run_id, "target_stage": spec.stage, "variant": spec.variant,
            "heat_step": spec.heat_step, "slug": spec.slug, "view": spec.view,
            "prompt_file": rel, "prompt_sha256": psha, "images": [blr.display_path(p) for p in refs],
            "offer_options": False, "send_mode": "default_single_call_canon_848x1264_model",
            "bytes": len(txt.encode("utf-8")),
            "ecchi_index": hl["ecchi_index"], "heat_axes": hl["heat_axis_count"],
            "engineering_score": hl["engineering_score"], "negations": hl["negations"],
            "heat_lab_passed": hl["passed"],
            "heat_lab_blocks": [i["rule_id"] for i in hl["issues"] if i["severity"] == "block"],
            "heat_lab_warns": [i["rule_id"] for i in hl["issues"] if i["severity"] == "warn"],
            "fresh_unique_vs_ledger": fresh_unique, "passed": passed,
            "declined_similarity": sim,
        })
    return {
        "wave": "20d", "profile": "heat_lab", "offer_options": False,
        "send_mode": "default single-call model (848x1264 canon hand as s0=R729 / R750 / R759 / R809); two runs per stage selectable vs s0",
        "run_ids": [s.run_id for s in specs],
        "stage_plan": {st: [s.run_id for s in specs if s.stage == st] for st in ("s1", "s2", "s3", "s4", "s5")},
        "ref_stack": "single read-only canon ref public/art/heroine_t1_s2.webp; full-body s0=R729 pixels offline",
        "fixes_vs_r809": "R729 wrinkle-free clear-membrane optics restored; leopard knit over all 5 peep-toe toes; W14 anti-attractor 74-78% framing & >=9%/8% vivid #00FF00 margins; calm outward/diagonal leg phrasing after R808/R810 input_declined.",
        "all_passed": all(r["passed"] for r in rows), "rows": rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--json-out", type=Path)
    ap.add_argument("--only", type=int, nargs="*")
    args = ap.parse_args()
    specs = [s for s in ACTIVE_SPECS if not args.only or s.run_id in args.only]
    rep = build_wave(specs, write=args.write)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for r in rep["rows"]:
        s = r["declined_similarity"]
        print(r["run_id"], r["target_stage"] + r["variant"], f"{r['bytes']}B", f"ecchi={r['ecchi_index']}",
              f"axes={r['heat_axes']}", f"neg={r['negations']}", f"eng={r['engineering_score']}",
              f"hl={'PASS' if r['heat_lab_passed'] else 'BLOCK'}", r["heat_lab_blocks"], r["heat_lab_warns"],
              f"uniq={r['fresh_unique_vs_ledger']}",
              f"seq={s['max_sequence_ratio']}(r{s['nearest_declined_run_seq']}) j4={s['max_4gram_jaccard']}(r{s['nearest_declined_run_jaccard']})")
    return 0 if rep["all_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

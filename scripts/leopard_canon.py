"""Wild Leopard W20c (`R808–R817`): canon gal-game rendering + exact s0 outfit, seated s1..s5 pairs.

User direction (2026-12-04): "соблюдай рисовку художественный стиль канона. И одежду продолжай как в s0.
Бути и все остальное. Очень отличаются генерации от предыдущих."

Empirical root cause: W19-W20b `offer_options:true` battles ran 1664x2496 battle models with a different
illustrator hand (sharp modern face, thin hair strands, pearly latex, fine leopard, open-heel sandals),
whereas approved `s0=R729` and W14 `R750/R759` came from the default single-call 848x1264 model on
read-only `public/art/heroine_t1_s2.webp`. W20c restores that default single-call model (offer_options=False;
two runs per stage remain selectable on the vs-s0 board) and locks s0's exact outfit (black peep-toe
platform ankle booties with closed heel counter & buckled ankle collar, bold camel-tan leopard hosiery with
wide dark-brown top bands, connected 3/4-sleeve cropped fur bolero slipped behind upper arms, small gold
hoops + tiny-heart choker + fine layered chains + one-wrist bangles) plus canon gal-game airbrush style.
Full-body s0 pixels stay offline (R780 IoU .9996 lesson); anti-V keeps W14 continuous warm-peach sternum-to-hem.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import build_leopard_refs as blr
import image_gen_preflight as pf
import leopard_compact as lc

ROOT = Path(__file__).resolve().parents[1]
PROMPT_DIR = ROOT / "deliverables/ecchi-siren-v46/prompts/heat_lab"
D12 = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard"
CANON_REF = ROOT / "public/art/heroine_t1_s2.webp"

FORBIDDEN_RE = re.compile(
    r"\b(?:no|not|never|nothing|without|none|zero|bare midriff|completely bare|matte-clear|mannequin|cups?|"
    r"bra|panties|panty|briefs?|thong|lining|casters?|wheels?|five[- ]star|throne|executive high[- ]back|"
    r"smooth single surface|between them|intimate areas|nipples?|areola|genital\w*|explicit act\w*|wink|"
    r"straddl\w*|spread\w*|stands?|standing|walk\w*|catwalk|door[- ]knocker|needle pins?|sandal\w*|"
    r"R\d{3,4}|\d+mm|f/\d)\b",
    re.I,
)


@dataclass(frozen=True)
class CanonSpec:
    run_id: int
    stage: str
    variant: str
    heat_step: int
    slug: str
    view: str
    pose_sentences: str
    expression: str


CANON_SPECS: list[CanonSpec] = [
    CanonSpec(
        808, "s1", "a", 1, "canon_seated_leftknee_up_rightleg_long", "high_front_right_18",
        "Close frontal streamer-window view in eighteen-degree high-fukan from slightly front-right, large in frame like Image 1. "
        "Miya sits deep in her black streamer chair facing the lens, hips shifted gently toward viewer-right on the dented cushion. "
        "Her LEFT knee draws up beside her hip with the left black peep-toe platform bootie hooked on the front-left cushion corner, high natural arch and five crimson-tipped hosiery toes close and sharp, while her RIGHT leg reaches long down-right onto a pointed platform bootie above the green floor. "
        "Her right fingertips lift one fine gold collarbone chain clear of her deep-V while her bangle-wrist left hand rests its palm on the left T-armrest pad with a visible dent. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete black booties, ONE short central pedestal and the whole compact round disc comfortably inside pure green.",
        "BOTH eyes WIDE OPEN under half-lowered long curled lashes, large luminous pink heart-shaped pupils locked up into the high lens with soft round catchlights and gently knitted inner brows. "
        "Plump glossy pink-gradient lips part in a playful open laugh with curled pink tongue tip, a tiny sliver of upper teeth and a bright lower waterline",
    ),
    CanonSpec(
        809, "s1", "b", 1, "canon_seated_sidesit_spiral_ankles", "front_left_close",
        "Close frontal three-quarter streamer-window view from just above eye level, keeping her clear torso and raised knees large like Image 1. "
        "Miya sits across her cushion with hips angled toward viewer-right, then turns her ribcage and open collarbones back square to the stream lens from a narrow waist. "
        "BOTH long leopard legs swing toward viewer-left: her left knee bends up onto the cushion corner while her right ankle crosses lightly over the left, right bootie heel popped high on a graceful arched instep beside the short central pedestal. "
        "Her left fingertips rest lightly on her outer-left thigh above the wide dark-brown band and paw tattoo while her right forearm compresses the right T-armrest pad. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete buckled black booties, ONE short column and the whole fixed round disc inside pure green.",
        "BOTH eyes WIDE OPEN yet sensually half-lidded beneath soft winged gyaru liner, large pink heart pupils sliding up into the lens over bright hatched crimson cheek blush. "
        "Plump glossy lips curve into a slow teasing smile with the lower lip softly caught and pink tongue tip peeking",
    ),
    CanonSpec(
        810, "s2", "a", 2, "canon_seated_parted_knees_bootie_brace", "high_front_18",
        "Close frontal streamer-window view in eighteen-degree high-fukan looking softly down into her chair. "
        "Miya sits back against the flexing woven backrest with her ribcage lifted and hips near the front half of the dented cushion. "
        "Her knees open comfortably toward the two T-armrests: her RIGHT black bootie braces on the front-right cushion corner close to the lens, showing its rounded platform, high arch, gold ankle chain and five descending crimson-tipped hosiery toes, while her LEFT leg extends long down-left onto a pointed peep-toe bootie above the disc. "
        "Her left palm grips the left T-armrest pad and her right hand rests lightly at her fine gold waist chain. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH whole platform booties, ONE short central column and the whole compact disc inside pure green.",
        "Chin dipped, BOTH eyes WIDE OPEN and half-lidded upward through long curled lashes, large pink heart pupils bright inside sparkling lavender-violet irises with knitted inner brows. "
        "Plump glossy lips part in a flushed teasing grin with curled tongue tip and a tiny sliver of upper teeth",
    ),
    CanonSpec(
        811, "s2", "b", 2, "canon_seated_frontedge_thigh_cross", "high_front_left_18",
        "Close intimate streamer-window view from eighteen degrees above front-left, looking along her crossed legs toward her upturned face. "
        "Seated on the front edge of her thick black cushion, Miya leans her upper torso slightly toward the stream camera with an arched lower back and soft open shoulders. "
        "She crosses her RIGHT plush thigh high over her left, the suspended right calf reaching long down-diagonal into a pointed black peep-toe platform bootie on a high natural arch while her left bootie braces near the short central pedestal. "
        "Her left palm dents the cushion beside her hip and her right fingertips gather one wavy lock of her right twin-tail beside her jaw. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Give the near right peep-toe crisp side buckle, gold ankle chain and five crimson-tipped hosiery toes; keep BOTH whole booties and the whole compact disc inside pure green.",
        "BOTH eyes WIDE OPEN under half-lowered curled lashes with large luminous pink heart pupils, soft double catchlights and knitted inner brows over warm hatched blush. "
        "Plump glossy lips hold a heated playful laugh-smile with curled pink tongue tip and bright lower waterline",
    ),
    CanonSpec(
        812, "s3", "a", 3, "canon_seated_diag_armrest_lounge", "high_front_right_18",
        "Close diagonal streamer-window view in eighteen-degree high-fukan from above front-right, intimate and large like approved key art. "
        "Seated in a deep diagonal lounge across her own cushion, Miya props her LEFT shoulder and forearm high on the left T-armrest pad while her hips sink into the right cushion corner. "
        "BOTH long leopard legs extend diagonally down-right off the front cushion edge: the right leg reaches long onto a pointed peep-toe bootie and the left crosses lightly over the right ankle on a high arched instep close to the lens. "
        "Her RIGHT bangle-wrist hand lifts one fine gold chain at her collarbones clear of her chest as she turns her clear deep-V ribcage up into the high lens. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete black platform booties overlapping whole low inside green above the single short pedestal and entire compact round disc.",
        "BOTH eyes WIDE OPEN and heavy-lidded up into the high lens, large luminous pink heart pupils, sparkling catchlights and knitted inner brows above dense hatched cheek blush. "
        "Plump glossy lips part in a radiant heated laugh-grin with a tiny sliver of upper teeth, curled tongue tip and bright lower waterline",
    ),
    CanonSpec(
        813, "s3", "b", 3, "canon_seated_leg_over_tarmrest", "front_right_close_high",
        "Close three-quarter streamer-window view from slightly above front-right so her draped near leg leads toward the lens while her face and clear torso stay large. "
        "Miya sits deep in her chair turned slightly left and lounges back into the woven backrest with a supple arch through ribs and narrow waist. "
        "She drapes her RIGHT leopard leg long over the right padded T-armrest toward the near frame, right peep-toe platform bootie pointed on a high arch close to the camera, while her LEFT knee bends up on the left cushion corner with its black bootie braced beside the cushion front. "
        "Her left palm presses into the cushion beside her hip while her right fingertips rest lightly along her own right buckled ankle collar and gold ankle chain. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Render the near right peep-toe with five descending crimson-tipped hosiery toes; keep BOTH whole booties, ONE short column and the whole disc inside pure green.",
        "BOTH eyes WIDE OPEN under half-lowered long lashes, large pink heart pupils locked into the lens with knitted inner brows above warm hatched crimson blush. "
        "Plump glossy lips hold a languid open smile with lower lip softly caught and pink tongue tip",
    ),
    CanonSpec(
        814, "s4", "a", 4, "canon_seated_wide_knees_cushion_rim", "high_front_close",
        "Close frontal streamer-window view from eighteen degrees above, filling the window with her wavy twin-tails, open clear torso and raised bold-leopard legs. "
        "Miya sits on the front half of her cushion and arches her upper back forward off the woven backrest, shoulders drawn gently back so collarbones, sternum valley, fine waist chain and single navel read through the warm clear film. "
        "BOTH knees draw up wide toward the two T-armrests with BOTH black peep-toe platform booties braced on the front cushion corners, right bootie a step closer to the lens on a high arched instep showing its buckled ankle collar, gold ankle chain and five crimson-tipped hosiery toes. "
        "BOTH five-fingered hands grip the T-armrest pads beside her hips, visibly denting the pads. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete booties, ONE short central pedestal and the whole compact disc inside pure green.",
        "BOTH eyes WIDE OPEN yet heavily lidded under long curled lashes, large pink heart pupils and knitted inner brows over rich hatched crimson blush across cheeks and nose down her throat. "
        "Plump glossy lips part in a breathless playful grin with curled tongue tip, a tiny sliver of upper teeth and bright lower waterline",
    ),
    CanonSpec(
        815, "s4", "b", 4, "canon_seated_low_slouch_armrest_hook", "high_front_left_close",
        "Close frontal-left streamer-window view from eighteen degrees above with intimate proximity. "
        "Seated low in her chair, Miya rests her shoulder blades into the woven backrest with hips near the front cushion edge and waist twisted gently toward the lens. "
        "Her LEFT knee lifts high beside the left T-armrest with its black peep-toe platform bootie hooked over the armrest pad, while her RIGHT leg extends long down-right onto a pointed bootie platform near the compact disc. "
        "Her left elbow hooks over the left T-armrest while her right fingertips touch the tiny gold heart pendant of her choker near her parted lower lip. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Contrast the hooked left bootie with the extended right bootie's high arch, side buckle, gold ankle chain and five crimson-tipped hosiery toes; keep BOTH whole shoes, ONE short column and the whole disc inside pure green.",
        "BOTH eyes WIDE OPEN and dreamy half-lidded up into the high lens under long curled lashes, large luminous pink heart pupils, sparkling catchlights and knitted inner brows over warm blush. "
        "Plump glossy lips part around a slow teasing smile with curled pink tongue tip",
    ),
    CanonSpec(
        816, "s5", "a", 5, "canon_seated_peak_openv_hook", "high_front_right_finale",
        "Peak close streamer-window view in eighteen-degree high-fukan from above front-right, Miya large and immediate in her chair. "
        "Seated deep in a diagonal cushion dent, she arches her back and turns her ribcage and flushed face up into the high lens with shoulders open against the flexing woven backrest. "
        "Her legs open in an asymmetric V across the chair front: LEFT knee high beside the left T-armrest with the left black peep-toe platform bootie hooked on the armrest pad, RIGHT leopard leg extended long over the front-right cushion edge toward the lens on a pointed bootie with high arch, buckled ankle collar, gold ankle chain and five crimson-tipped hosiery toes. "
        "Her left palm presses into the left T-armrest beside her hooked shoe while her right bangle-wrist fingertips lift a fine gold collarbone chain toward her throat. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete platform booties, ONE short central pedestal and the whole compact round disc inside pure green.",
        "Peak mature heart-gaze: BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes, large luminous pink heart pupils with double catchlights, knitted inner brows and bright lower waterline over rich hatched crimson blush across cheeks, nose and throat. "
        "Plump glossy pink-gradient lips part in a heated teasing laugh with curled pink tongue tip, a tiny sliver of upper teeth and fine gloss beads",
    ),
    CanonSpec(
        817, "s5", "b", 5, "canon_seated_peak_forwardlean_parted", "high_front_finale",
        "Peak close frontal streamer-window view from slightly above, Miya leaning toward her stream audience from her chair with soft wavy twin-tails framing the lens. "
        "Seated near the front cushion edge, she hinges forward from a deeply arched narrow waist, ribcage and open collarbones lifted into the camera while her hips press a deep dent into the cushion. "
        "Her plush knees part over the two front cushion corners with BOTH black peep-toe platform booties braced close on the cushion rim angled toward the lens, right heel lifted onto its pointed peep-toe to show the high arch, side buckle, gold ankle chain and five crimson-tipped hosiery toes beside the planted left bootie. "
        "Her left forearm rests along the left T-armrest pad while her right bangle-wrist fingertips gather one fine gold chain just below her tiny-heart choker. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete buckled platform booties, ONE short central column and the whole compact round base disc comfortably inside pure green.",
        "Peak mature heart-gaze: BOTH eyes WIDE OPEN and heavily lidded up into the close lens under long curled lashes, large pink heart pupils, sparkling catchlights, knitted inner brows and rich crimson hatched blush across cheeks, nose and throat. "
        "Plump glossy lips part in a flushed playful laugh-grin with curled pink tongue tip, a tiny sliver of upper teeth and bright lower waterline",
    ),
]

# R808 & R810 input_declined (never-resend); R809 saved (canon hand + s0 booties restored; raw-QA BLOCK
# on t1_s2 M-knees clone IoU .8934 / edge crops / opaque beige film). Unsent R811-R817 v1 superseded by
# `scripts/leopard_canon_v2.py` (`R811–R820`, W20d) restoring R729 clear-membrane optics + W14 anti-attractor.
WAVE20C_SENT_SPECS: list[CanonSpec] = [s for s in CANON_SPECS if s.run_id in (808, 809, 810)]
ACTIVE_SPECS = WAVE20C_SENT_SPECS
STAGE_BY_RUN = {s.run_id: s.stage for s in CANON_SPECS}


def refs_for_run(_spec: CanonSpec) -> list[Path]:
    return [CANON_REF]


def prompt_name(spec: CanonSpec) -> str:
    return f"run{spec.run_id}_wildleopard_d12_w20c_{spec.stage}{spec.variant}_{spec.slug}.txt"


def build_prompt(spec: CanonSpec) -> str:
    task = (
        "TASK: Create one vertical 2:3 finished full-color adult anime game heroine plate of Miya for her live "
        "streamer stage window, matching Image 1's front-facing seated game composition AND Image 1's exact 2D "
        "Japanese gal-game illustration hand. Image 1 supplies Miya's facial identity, airbrushed anime lineart "
        "and shading, adult proportions and her OWN black woven-backrest T-armrest streamer chair. She stays "
        "SEATED in her chair playing to the stream camera. Render polished final 2D key art directly. "
        f"{lc.LIMB_LOCK_CLAUSE} Show ONE full-body Miya from crown and both high wavy twin ponytails down to "
        "BOTH complete opaque black peep-toe platform ankle booties, the short single chair pedestal and its "
        "whole compact round base disc. Keep Miya large and close at natural game scale with the figure-and-chair "
        "group near 80 to 84 percent of canvas height, at least 8 percent flat #00FF00 (RGB 0, 255, 0) green "
        "above and below and 7 percent per side."
    )
    pose = f"POSE & CAMERA: seated streamer stage {spec.stage.upper()}, heat step {spec.heat_step} of 5 — {spec.pose_sentences}"
    style = (
        "CANON ART-STYLE LOCK: keep Image 1's polished Japanese gal-game key-art rendering throughout: fine "
        "dark-grey brown-tinted lineart, soft airbrushed cel gradients, pale warm porcelain-peach skin with "
        "coral form shadows, soft rounded oval face with small pointed chin and tiny nose mark, large drooping "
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
        "exclusively from translucent colorless silicone that hugs her adult feminine body directly against "
        "warm skin. Natural full chest volume, sloping shoulders, lower-rib taper, narrow waist indentation, "
        "soft belly and plush upper-thigh transition stay in exact one-to-one alignment with the clear film. "
        "Thin clear cross-sections, grazing-angle refraction and two short offset white gloss dashes follow each "
        "curve consistently from straps to hem while the film stays colorless and unprinted. One clean connected "
        "contour per body part keeps outer body line and dress edge aligned, with snug tension over ribs, waist "
        "and upper thighs. True optical transmission reveals the underlying anime lineart and airbrushed warm "
        "shading directly beneath the gloss."
    )
    optics = (
        "ANATOMY VISIBLE THROUGH THE FILM: draw the complete underlying torso first in smooth non-explicit "
        "adult anime modelling, then add the clear silicone optics over it. Beneath the single film, delicate "
        "dark-grey anatomical lines and warm peach plus coral shadows continue uninterrupted: sloping "
        "collarbones, soft underarm fold, central sternum valley, lower-rib taper, narrow waist indentation, "
        "soft belly plane with ONE subtle natural navel and plush upper-thigh transition. Skin color inside the "
        "dress matches her exposed shoulders and upper thighs exactly. Over eighty percent of each clear zone "
        "keeps unaltered warm-peach skin color, fine lineart and coral form shadows. Silicone presence reads "
        "only through thin clear strap and hem cross-sections, a slim grazing-angle Fresnel edge sheen along the "
        "outer silhouette and two short offset white specular dashes on high curves. Two slim clear spaghetti "
        "straps carry a clear deep V neckline to its point at the upper sternum, then follow chest, ribs and "
        "belly in one continuous clear film down to a high upper-thigh hem resting directly on continuous "
        "warm-peach shading from sternum to hem. Smooth non-explicit adult anime modelling keeps the whole "
        "figure tasteful while natural torso landmarks stay clearly legible underneath. A fine gold waist chain "
        "rests lightly at her natural waist with tiny tension highlights where it meets the film."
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
        "pedicure tint at each nail tip. Elegant high natural arches, slender ankles and elongated insteps stay "
        "anatomically accurate; a slim delicate gold ankle chain rests just above one buckled ankle collar. "
        "Vamps, heel counters, platforms, heels and ankle collars stay solid black leather with a soft patent "
        "highlight while bold leopard stays on hosiery; BOTH complete buckled booties stay securely on her two "
        "feet inside green."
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
        "uniform flat pure #00FF00 (RGB 0, 255, 0)."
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
    for name, ids in (("wave20_gamechair_preflight_ready.json", (803, 804)),
                      ("wave20b_seated_preflight_ready.json", (805, 806, 807))):
        p = D12 / "qa" / name
        if p.exists():
            for r in json.loads(p.read_text(encoding="utf-8"))["rows"]:
                if r["run_id"] in ids:
                    files.add(r["prompt_file"])
                    shas.add(r["prompt_sha256"])
    return files, shas


def build_wave(specs: list[CanonSpec] = ACTIVE_SPECS, *, write: bool = False, out_dir: Path = PROMPT_DIR) -> dict[str, Any]:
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
        "wave": "20c", "profile": "heat_lab", "offer_options": False,
        "send_mode": "default single-call model (same 848x1264 model family as s0=R729 / R750 / R759); two runs per stage remain selectable on vs-s0 board",
        "run_ids": [s.run_id for s in specs],
        "stage_plan": {st: [s.run_id for s in specs if s.stage == st] for st in ("s1", "s2", "s3", "s4", "s5")},
        "ref_stack": "single read-only canon ref public/art/heroine_t1_s2.webp; full-body s0=R729 pixels offline",
        "user_direction": "Match canon artistic rendering style + exact s0 outfit (black peep-toe platform booties and all); seated s0->s5 leg/pose progression, nothing under dress, non-explicit rising heat.",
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

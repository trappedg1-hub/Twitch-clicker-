"""Wild Leopard W20b (`R805–R814`): seated streamer-window progression s1..s5 (2 prompts per stage).

User direction (2026-12-04): R803 still reads non-game ("Все равно генерация не «игровая»");
continue from s0 to s5 changing seated poses / leg placement ("посади по-другому или ноги раздвинь"),
"Под платьем - ничего", heat rising with each pose ("С каждой позой все больше хентай"), because
game logic is a streamer SITTING in her chair ("Логика же какая она стримерша сидит").

Kept within the standing non-explicit adult `heat_lab` brief: rising ecchi heat via seated pose,
leg line, back arch and half-lidded heart-pupil acting; smooth non-explicit anime modelling;
single read-only canon ref `public/art/heroine_t1_s2.webp`; s0=R729 pixels stay offline.
R803 (saved, user-rejected as non-game) and R804 (output_blocked) keep immutable W20a prompts.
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
    r"straddl\w*|spread\w*|stands?|standing|walk\w*|catwalk|R\d{3,4}|\d+mm|f/\d)\b",
    re.I,
)


@dataclass(frozen=True)
class SeatedSpec:
    run_id: int
    stage: str
    variant: str
    heat_step: int
    slug: str
    view: str
    pose_sentences: str
    expression: str


SEATED_SPECS: list[SeatedSpec] = [
    SeatedSpec(
        805, "s1", "a", 1, "seated_oneknee_up_oneleg_long", "high_front_right_18",
        "Close frontal streamer-window view in eighteen-degree high-fukan from slightly front-right, large in frame like Image 1. "
        "Miya sits deep in her black streamer chair facing the lens and shifts her hips slightly toward viewer-right on the dented cushion. "
        "She draws her LEFT knee up beside her hip with the left black peep-toe hooked on the front-left cushion corner, arch high and five crimson-tipped hosiery toes close and sharp, while her RIGHT leg reaches long down-right onto a pointed stiletto tip above the green floor. "
        "Her right fingertips lift one layered gold collarbone chain clear of her deep-V while her left palm presses a visible dent into the left T-armrest pad. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete peep-toes, ONE short central pedestal and the whole compact round disc comfortably inside pure green.",
        "BOTH eyes WIDE OPEN under half-lowered long curled lashes, HUGE luminous pink heart-shaped pupils locked up into the high lens with double heart catchlights and softly knitted inner brows. "
        "Plump high-gloss lips part in a playful laugh-smile with curled pink tongue tip, a sliver of upper teeth and a brimming lower waterline",
    ),
    SeatedSpec(
        806, "s1", "b", 1, "seated_sidesit_spiral_ankles", "front_left_close",
        "Close frontal three-quarter streamer-window view from just above eye level, keeping her torso and raised knees large like Image 1. "
        "Miya sits across her cushion with hips angled toward viewer-right, then spirals her ribcage and open collarbones back square to the stream lens from a pinched waist. "
        "BOTH long legs swing toward viewer-left: her left knee bends up onto the cushion corner while her right shin crosses lightly over the left ankle, right heel popped high on a taut arched instep beside the short central pedestal. "
        "Her left fingertips skim her outer-left upper thigh beside the small paw tattoo while her right forearm compresses the right T-armrest pad. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete buckled peep-toes, ONE short column and the whole fixed round disc inside pure green.",
        "BOTH eyes WIDE OPEN yet sensually heavy-lidded beneath winged gyaru liner, HUGE pink heart pupils sliding sideways up into the lens over dense hatched crimson blush. "
        "Plump glossy lips curve into a slow teasing smile with the plump lower lip softly caught and pink tongue tip peeking",
    ),
    SeatedSpec(
        807, "s2", "a", 2, "seated_knees_apart_cushion_brace", "high_front_18",
        "Close frontal streamer-window view in eighteen-degree high-fukan looking softly down into her chair. "
        "Miya sits back against the flexing woven backrest with her ribcage lifted and hips settled near the front half of the dented cushion. "
        "Her knees open comfortably toward the two T-armrests: her RIGHT foot braces on the front-right cushion corner close to the lens, showing its steep natural arch, gold ankle bracelet and five descending crimson-tipped hosiery toes, while her LEFT leg extends long down-left onto a pointed black peep-toe above the disc. "
        "Her left palm grips the left T-armrest pad and her right hand rests lightly at her right waist chain. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH whole stilettos, ONE short central column and the whole compact disc inside pure green.",
        "Chin dipped, BOTH eyes WIDE OPEN and half-lidded upward through extremely long lashes, HUGE pink heart pupils bright inside lavender-violet irises with knitted inner brows and champagne sparkle. "
        "Plump high-gloss lips part in a flushed teasing grin with curled tongue tip and a sliver of upper teeth",
    ),
    SeatedSpec(
        808, "s2", "b", 2, "seated_frontedge_high_legcross", "high_front_left_18",
        "Close intimate streamer-window view from eighteen degrees above front-left, looking along her crossed legs toward her upturned face. "
        "Perched seated on the front edge of her thick black cushion, Miya leans her upper torso a breath toward the stream camera with an arched lower back and open shoulders. "
        "She crosses her RIGHT thigh high over her left, the suspended right shin reaching long down-diagonal into a pointed black peep-toe on a high natural arch while her left stiletto braces near the short central pedestal. "
        "Her left palm dents the cushion right beside her hip and her right fingertips gather her right twin-tail curl beside her jaw. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Give the near right peep-toe crisp gold buckle, ankle bracelet and five crimson-tipped hosiery toes; keep BOTH whole heels and the whole compact disc inside pure green.",
        "BOTH eyes WIDE OPEN under half-lowered dramatic lashes with HUGE luminous pink heart pupils, double heart catchlights and tightly knitted inner brows over heavy crimson blush. "
        "Plump high-gloss lips hold a heated playful laugh-smile with curled pink tongue tip and shimmering lower waterline",
    ),
    SeatedSpec(
        809, "s3", "a", 3, "seated_diag_armrest_recline", "high_front_right_18",
        "Close diagonal streamer-window view in eighteen-degree high-fukan from above front-right, intimate and large like approved key art. "
        "Seated in a deep diagonal lounge across her own cushion, Miya props her LEFT shoulder and forearm high on the left T-armrest pad while her hips sink into the right cushion corner. "
        "BOTH long legs extend diagonally down-right off the front cushion edge: the right leg reaches long onto a pointed peep-toe and the left crosses lightly over the right ankle on a steep arched instep close to the lens. "
        "Her RIGHT fingertips lift one gold chain at her collarbones clear of her chest as she turns her clear deep-V ribcage up into the high lens. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete black peep-toes overlapping whole low inside green above the single short pedestal and entire compact round disc.",
        "BOTH eyes WIDE OPEN and heavy-lidded up into the high lens, HUGE luminous pink heart pupils, concentric catchlights, intense champagne sparkle and knitted inner brows above dense hatched blush. "
        "Plump high-gloss lips part in a radiant heated laugh-grin with a sliver of upper teeth, curled tongue tip and brimming lower waterline",
    ),
    SeatedSpec(
        810, "s3", "b", 3, "seated_leg_over_tarmrest", "front_right_close_high",
        "Close three-quarter streamer-window view from slightly above front-right so her draped near leg leads toward the lens while her face and clear torso stay large. "
        "Miya sits deep in her chair turned slightly left and lounges back into the woven backrest with a long supple arch through ribs and waist. "
        "She drapes her RIGHT leg long over the right padded T-armrest toward the near frame, right peep-toe pointed on a high arch close to the camera, while her LEFT knee bends up on the left cushion corner with its black stiletto braced beside the cushion front. "
        "Her left palm presses into the cushion beside her hip while her right fingertips rest lightly along her own right ankle strap and gold ankle bracelet. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Render the near right peep-toe with five descending crimson-tipped hosiery toes; keep BOTH whole stilettos, ONE short column and the whole disc inside pure green.",
        "BOTH eyes WIDE OPEN under half-lowered heavy lashes, HUGE pink heart pupils locked into the lens with knitted inner brows above intense hatched crimson blush. "
        "Plump glossy lips hold a languid open smile with lower lip softly caught and pink tongue tip at the upper lip",
    ),
    SeatedSpec(
        811, "s4", "a", 4, "seated_wide_knees_cushion_corners", "high_front_close",
        "Close frontal streamer-window view from eighteen degrees above, filling the window with her twin-tails, open clear torso and raised leopard legs. "
        "Miya sits on the front half of her cushion and arches her upper back forward off the woven backrest, shoulders drawn back so collarbones, sternum valley, waist chain and single navel read through the clear film. "
        "BOTH knees draw up wide toward the two T-armrests with BOTH black peep-toes braced on the front cushion corners, right foot a step closer to the lens on a steep arched instep showing gold ankle bracelet and five crimson-tipped hosiery toes. "
        "BOTH five-fingered hands grip the T-armrest pads beside her hips, visibly denting the pads. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete stilettos, ONE short central pedestal and the whole compact disc inside pure green.",
        "BOTH eyes WIDE OPEN yet heavily lidded under long curled lashes, HUGE pink heart pupils and knitted inner brows over deep hatched crimson blush across cheeks, nose, throat and upper chest. "
        "Plump high-gloss lips part in a breathless playful grin with curled tongue tip, a sliver of upper teeth and brimming lower waterline",
    ),
    SeatedSpec(
        812, "s4", "b", 4, "seated_slouch_asymmetric_knees", "high_front_left_close",
        "Close frontal-left streamer-window view from eighteen degrees above with intimate wide proximity. "
        "Seated low in her chair, Miya slouches with shoulder blades resting into the woven backrest, hips near the front cushion edge and waist twisted gently toward the lens. "
        "Her LEFT knee lifts high beside the left T-armrest with its peep-toe hooked over the armrest pad, while her RIGHT leg kicks long down-right onto a tall needle heel and pointed peep-toe near the compact disc. "
        "Her left elbow hooks over the left T-armrest while her right fingertips touch the gold O-ring of her choker and parted lower lip. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Contrast the hooked left shoe with the long planted right stiletto's high arch, ankle bracelet and five crimson-tipped hosiery toes; keep BOTH whole heels, ONE short column and the whole disc inside pure green.",
        "BOTH eyes WIDE OPEN and sleepy half-lidded up into the high lens under extremely long lashes, HUGE luminous pink heart pupils, champagne sparkle and knitted inner brows over dense blush. "
        "Plump glossy lips part around a slow teasing smile with curled pink tongue tip",
    ),
    SeatedSpec(
        813, "s5", "a", 5, "seated_peak_openv_armrest_hook", "high_front_right_finale",
        "Peak close streamer-window view in eighteen-degree high-fukan from above front-right, Miya large and immediate in her chair. "
        "Seated deep in a diagonal cushion dent, she arches her back and turns her ribcage and flushed face up into the high lens with shoulders open against the flexing woven backrest. "
        "Her legs open in an asymmetric V across the chair front: LEFT knee high beside the left T-armrest with the left black peep-toe hooked on the armrest pad, RIGHT leg extended long over the front-right cushion edge toward the lens on a pointed stiletto with steep arch, gold ankle bracelet and five crimson-tipped hosiery toes. "
        "Her left palm presses into the left T-armrest beside her hooked shoe while her right fingertips lift a gold collarbone chain toward her throat. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete stilettos, ONE short central pedestal and the whole compact round disc inside pure green.",
        "Peak mature heart-gaze: BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes, HUGE luminous pink heart pupils filling the iris center with double heart catchlights, tightly knitted inner brows and brimming lower waterline over intense hatched crimson blush down throat and chest. "
        "Plump high-gloss lips part in a heated teasing laugh with curled pink tongue tip, a sliver of upper teeth and fine specular beads",
    ),
    SeatedSpec(
        814, "s5", "b", 5, "seated_peak_forwardlean_parted_knees", "high_front_finale",
        "Peak close frontal streamer-window view from slightly above, Miya leaning toward her stream audience from her chair with huge twin-tails framing the lens. "
        "Seated near the front cushion edge, she hinges forward from a deeply arched waist, ribcage and open collarbones lifted into the camera while her hips press a deep dent into the cushion. "
        "Her knees part over the two front cushion corners with BOTH black peep-toes braced close on the cushion rim angled toward the lens, right heel lifted onto its pointed peep-toe to show the high arch, gold ankle bracelet and five crimson-tipped hosiery toes beside the planted left stiletto. "
        "Her left forearm rests along the left T-armrest pad while her right fingertips gather one gold chain just below her O-ring choker. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem. "
        "Keep BOTH complete buckled stilettos, ONE short central column and the whole compact round base disc comfortably inside pure green.",
        "Peak mature heart-gaze: BOTH eyes WIDE OPEN and heavily lidded up into the close lens under extremely long curled lashes, HUGE pink heart pupils, concentric catchlights, knitted inner brows and dense crimson hatched blush across cheeks, nose, throat and collarbones. "
        "Plump high-gloss lips part in a flushed playful laugh-grin with curled pink tongue tip, a sliver of upper teeth and shimmering brimming lower waterline",
    ),
]

# R805/R806 saved (offer_options user picks); R807 output_blocked (0 retries).
# R808/R809 stopped pre-send by Arena's 3-option-selections/response cap; R808+ W20b superseded by
# W20c `scripts/leopard_canon.py` (`R808–R817`) after user flagged battle-model art/outfit drift.
WAVE20B_SENT_SPECS: list[SeatedSpec] = [s for s in SEATED_SPECS if s.run_id in (805, 806, 807)]
ACTIVE_SPECS = WAVE20B_SENT_SPECS
STAGE_BY_RUN = {s.run_id: s.stage for s in SEATED_SPECS}


def refs_for_run(_spec: SeatedSpec) -> list[Path]:
    return [CANON_REF]


def prompt_name(spec: SeatedSpec) -> str:
    return f"run{spec.run_id}_wildleopard_d12_w20b_{spec.stage}{spec.variant}_{spec.slug}_seated.txt"


def build_prompt(spec: SeatedSpec) -> str:
    task = (
        "TASK: Create one vertical 2:3 finished full-color adult anime game heroine plate of Miya for her live "
        "streamer stage window, matching Image 1's front-facing seated game composition. Image 1 supplies Miya's "
        "exact face, jet-black hair finish, airbrushed anime lineart and shading, adult proportions and her OWN "
        "black woven-backrest T-armrest streamer chair. She stays SEATED in her chair playing to the stream "
        f"camera. Render polished final art directly. {lc.LIMB_LOCK_CLAUSE} Show ONE full-body Miya from crown "
        "and both huge high twin ponytails down to BOTH complete opaque black peep-toe platform heels, the short "
        "single chair pedestal and its whole compact round base disc. Keep Miya large and close at natural game "
        "scale with the figure-and-chair group near 80 to 84 percent of canvas height, at least 8 percent flat "
        "#00FF00 (RGB 0, 255, 0) green above and below and 7 percent per side."
    )
    pose = f"POSE & CAMERA: seated streamer stage {spec.stage.upper()}, heat step {spec.heat_step} of 5 — {spec.pose_sentences}"
    identity = (
        "ADULT IDENTITY & ACTING LOCK: Miya is a confident playful 25-year-old adult streamer matching Image 1. "
        "Soft rounded oval face, small pointed chin and large drooping almond eyes BOTH WIDE OPEN with HUGE "
        "luminous pink heart-shaped pupils clearly visible in pale lavender-violet irises plus concentric heart "
        "catchlights. Plump high-gloss gradient lips with tiny specular beads, dense JET-BLACK hair from roots "
        "through full lengths to every curled tip with only thin dark-violet sheen strokes over black, and long "
        "black gold-studded nails. Head-to-body ratio about one to five and a half with plush adult thighs. "
        "Dense crimson hatched blush runs from ears across nose bridge down throat, collarbones and upper chest. "
        "Warm 2700K key light, crushed violet negative fill and a thin crimson-magenta rim keep her skin richly "
        "warm bronze-peach."
    )
    material = (
        "TRANSLUCENT SILICONE — ANATOMICAL AND MATERIAL ACCURACY: the unprinted clear mini dress is made "
        "exclusively from translucent colorless silicone that hugs her adult feminine body directly against "
        "warm skin. Natural full chest volume, sloping shoulders, lower-rib taper, narrow waist indentation, "
        "curved hip sweep and plush upper-thigh transition stay in exact one-to-one alignment with the clear "
        "film. Thin clear cross-sections, grazing-angle refraction and two short offset specular dashes follow "
        "each curve consistently from straps to hem while the film stays colorless and unprinted. One clean "
        "connected contour per body part keeps outer body line and dress edge aligned, with snug tension over "
        "ribs, waist and upper thighs. True optical transmission reveals the underlying anime lineart and "
        "airbrushed warm shading directly beneath the gloss."
    )
    optics = (
        "ANATOMY VISIBLE THROUGH THE FILM: draw the complete underlying torso first in smooth non-explicit "
        "adult anime modelling, then add the clear silicone optics over it. Beneath the single film, delicate "
        "dark-grey anatomical lines and warm bronze-peach plus coral shadows continue uninterrupted: sloping "
        "collarbones, soft underarm fold, central sternum valley, lower-rib taper, narrow waist indentation, "
        "soft belly plane with ONE subtle natural navel, curved hip sweep and plush upper-thigh transition. "
        "Skin color inside the dress matches her exposed shoulders and upper thighs exactly. Over eighty "
        "percent of each clear zone keeps unaltered warm-peach skin color, fine lineart and coral form shadows. "
        "Silicone presence reads only through thin clear strap and hem cross-sections, a slim grazing-angle "
        "Fresnel edge sheen along the outer silhouette, two short offset specular dashes on high curves and "
        "subtle cool refraction right at the curved side edge. A clear deep V neckline rests its point at the "
        "upper sternum on two slim tension-fit clear straps, then follows chest, ribs and belly in one "
        "continuous unwrinkled clear film down to a high upper-thigh hem resting directly on continuous "
        "warm-peach shading from sternum to hem. Smooth non-explicit adult anime modelling keeps the whole "
        "figure tasteful while natural torso landmarks stay clearly legible underneath. A fine gold waist "
        "chain rests lightly at her natural waist with tiny tension highlights where it meets the film."
    )
    separation = (
        "MATERIAL SEPARATION LOCK: colorless transparent depth belongs exclusively to the unprinted clear "
        "mini dress. The mini fur bolero is OPAQUE leopard-print faux fur with soft plush guard hairs. Both "
        "thigh-high stockings are OPAQUE dense leopard-knit jersey. BOTH platform peep-toe heels use OPAQUE "
        "BLACK vamps, low platforms, needle heels and ankle straps with normal black patent sheen. Jewelry, "
        "choker and hairpins keep polished gold, black velvet and enamel, and hair keeps dense JET-BLACK "
        "pigment from roots to every tip. Every garment apart from the clear mini dress stays fully opaque so "
        "the colorless dress alone carries direct warm transparency."
    )
    chair = (
        "STREAMER CHAIR & FLAT GREEN KEY LOCK: keep Image 1's OWN black woven-backrest T-armrest streamer "
        "chair at natural adult scale right behind her: woven charcoal backrest top rail near shoulder-blade "
        "height behind her shoulders, padded T-armrests near upper-thigh height flanking her hips, thick "
        "rounded black seat cushion dented by her seated weight, ONE short central black cylindrical pedestal "
        "straight down onto ONE compact fixed round base disc low inside green. Her seated hips, palms, "
        "forearms or braced peep-toe visibly dent the cushion or named T-armrest pad while the woven backrest "
        "flexes gently against her shoulders. Every background pixel edge to edge behind hair, backrest weave, "
        "T-armrests, legs, heels and base disc is ONE uniform flat pure #00FF00 (RGB 0, 255, 0), and every open "
        "gap inside backrest weave, around armrests, calves, arches and the single column shows that same "
        "flat #00FF00 green."
    )
    costume_feet = (
        "OPAQUE STOCKINGS, FEET, PEDICURE & BLACK PEEP-TOES: OPAQUE leopard-knit hosiery sheathes both legs "
        "and toes up to NARROW SMOOTH PLAIN elastic top bands high on her plush upper thighs with clean "
        "straight edges. A small crisp black paw-print tattoo with four tiny toe pads and one main pad sits on "
        "her outer LEFT upper thigh just above the smooth band. Render anatomically accurate elegant feet with "
        "high natural arches, slender ankles and elongated insteps. On BOTH feet she wears sleek OPAQUE BLACK "
        "platform peep-toe stilettos with solid black vamps, low black platforms, slim needle heels, black "
        "ankle straps and tiny gold buckles, plus a delicate gold ankle bracelet above one strap. Each peep-toe "
        "window frames exactly FIVE neatly articulated hosiery toes in natural descending length, with deep "
        "crimson glossy pedicure reading at each nail tip beneath fine leopard knit. Leopard print stays on "
        "hosiery while vamps, platforms, heels and straps stay solid black; BOTH complete buckled stilettos "
        "stay securely on her two feet inside green. A MINI cropped OPAQUE leopard faux-fur bolero rests OPEN "
        "high at her lower ribs with short plush sleeve caps and BOTH petite lapels held behind her outer upper "
        "arms above the elbows, leaving her entire clear deep-V chest, shoulders, elbows, forearms and hands "
        "clear of fur. Layered gold collarbone chains, a slim black velvet choker with small gold O-ring and "
        "heart charm, bold gold door-knocker hoops and stacked gold rings complete her jewelry, eyes free of "
        "eyewear."
    )
    hair = (
        "EXTREME GYARU TWIN-TAIL HAIR & PINS: TWO high teased adult-gyaru ponytails rise left and right from a "
        "voluminous crown with dense JET-BLACK roots, dense JET-BLACK lengths and JET-BLACK curled tips "
        "matching Image 1 with only thin dark-violet sheen strokes over black, big teased roots, sculpted "
        "cascading curls and flipped ends flying left and right. Sweeping layered bangs and long face locks "
        "frame unobstructed eyes; statement leopard bow-bars crown BOTH bases, gold star pins and long gold "
        "needle pins fan across her right crown, and mini leopard heart clips stack on her left."
    )
    expression = (
        f"EXPRESSION, MAKEUP & LIGHT: {spec.expression}. Extremely long curled lashes, heavy gyaru winged liner "
        "and champagne inner-eye sparkle frame both open eyes, while fine highlight beads sit on her "
        "collarbones. Warm 2700K soft key draws a narrow Fresnel edge highlight and two short offset specular "
        "dashes near the clear straps and outer side edge over broad colorless zones of warm bronze-peach "
        "torso shading; crushed violet negative fill and a thin crimson-magenta rim separate the behind-arms "
        "opaque mini bolero, opaque hosiery, solid black peep-toes and black streamer chair."
    )
    txt = "\n\n".join((task, pose, identity, material, optics, separation, chair, costume_feet, hair, expression)) + "\n"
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
    # W20a R803/R804 were sent (saved / output_blocked) and await idempotent closeout.
    w20a = D12 / "qa/wave20_gamechair_preflight_ready.json"
    if w20a.exists():
        for r in json.loads(w20a.read_text(encoding="utf-8"))["rows"]:
            if r["run_id"] in (803, 804):
                files.add(r["prompt_file"])
                shas.add(r["prompt_sha256"])
    return files, shas


def build_wave(specs: list[SeatedSpec] = ACTIVE_SPECS, *, write: bool = False, out_dir: Path = PROMPT_DIR) -> dict[str, Any]:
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
            "offer_options": True, "bytes": len(txt.encode("utf-8")),
            "ecchi_index": hl["ecchi_index"], "heat_axes": hl["heat_axis_count"],
            "engineering_score": hl["engineering_score"], "negations": hl["negations"],
            "heat_lab_passed": hl["passed"],
            "heat_lab_blocks": [i["rule_id"] for i in hl["issues"] if i["severity"] == "block"],
            "heat_lab_warns": [i["rule_id"] for i in hl["issues"] if i["severity"] == "warn"],
            "fresh_unique_vs_ledger": fresh_unique, "passed": passed,
            "declined_similarity": sim,
        })
    return {
        "wave": "20b", "profile": "heat_lab", "offer_options": True,
        "run_ids": [s.run_id for s in specs],
        "stage_plan": {st: [s.run_id for s in specs if s.stage == st] for st in ("s1", "s2", "s3", "s4", "s5")},
        "ref_stack": "single read-only canon ref public/art/heroine_t1_s2.webp (frontal seated game window + Miya identity + her woven-backrest T-armrest chair); s0=R729 pixels offline",
        "user_direction": "Game-logic seated streamer progression s0->s5: change how she sits / places her legs, heat rising each stage (non-explicit adult anime), nothing under the dress (continuous warm-peach sternum-to-hem, anti-V).",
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

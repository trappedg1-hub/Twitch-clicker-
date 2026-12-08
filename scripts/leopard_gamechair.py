"""Wild Leopard W20 (`R803–R809`, `R810–R812`): proven single-ref `t1_s2` game-chair recipe + s0 R729 optics.

User direction (2026-12-04): stop reinventing the pipeline ("все было хорошо"); chair MAY move/rotate on the art
(she can lie across it, stand, lean on it) as a required prop of the game window, but it must be HER compact
low-back black game chair from Image 1, and the result must look like approved s0=R729 (warm direct clear-film
transparency, JET-BLACK tips, mini fur off chest, nothing under the dress) + mature half-lidded acting +
feet/arches/five-toe crimson pedicure/ankle-jewelry detail. 10 runs, offer_options:true (1 of 2 per run).
Live `public/art/heroine_t1_s2.webp` is passed READ-ONLY (never modified); s0=R729 pixels stay offline.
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
CANON_REF = ROOT / "public/art/heroine_t1_s2.webp"
FORBIDDEN_RE = re.compile(
    r"\b(?:no|not|never|nothing|without|none|zero|bare midriff|completely bare|matte-clear|mannequin|cups?|"
    r"bra|panties|casters?|wheels?|five[- ]star|throne|executive high[- ]back|smooth single surface|"
    r"one continuous unbroken surface|continuous unbroken surface|unbroken warm-peach surface|between them|"
    r"nipples?|areola|wink|straddl\w*|R\d{3,4}|\d+mm|f/\d)\b",
    re.I,
)


@dataclass(frozen=True)
class GameChairSpec:
    run_id: int
    unit: str
    slug: str
    view: str
    pose_sentences: str
    expression: str


WAVE20_SPECS: list[GameChairSpec] = [
    GameChairSpec(
        803, "g01", "armrest_perch_high_chain", "high_front_right_34",
        "Frame a close intimate full-length view from an eighteen-degree high angle above front-right, turning her upturned ribcage and face into the high lens. "
        "She perches high on the right padded loop armrest and cushion corner of her compact game chair, chair angled slightly toward front-right. "
        "Both long legs slant down-left into a light left-over-right ankle cross on tall needle heels well above the bottom green border, left instep arched high. "
        "Her right palm presses a visible dent into the padded loop armrest while her left fingertips lift one layered gold collarbone chain clear of her clear deep-V. "
        "Bring the crossed front peep-toe forward in flattering proximity so its arched platform, gold ankle bracelet and five crimson-tipped hosiery toes read sharply. "
        "Keep BOTH complete black peep-toe stilettos, the single central column and the whole fixed round disc inside pure green.",
        "BOTH eyes WIDE OPEN yet sensually half-lidded under long curled lashes, locked up into the high lens with HUGE pink heart pupils and knitted inner brows. "
        "Plump high-gloss lips part in a teasing laugh-smile with curled tongue tip, a sliver of upper teeth and a brimming lower waterline",
    ),
    GameChairSpec(
        804, "g02", "lie_diagonal_across_gamechair", "high_front_left_diag",
        "Frame a close dramatic full-length diagonal view from above front-left with intimate wide-angle proximity. "
        "She lies back diagonally across her compact low-back game chair, shoulders and upper back draped over its low padded backrest beside the left loop armrest. "
        "Her hips rest deep in a cushion dent while BOTH long legs extend over the right padded loop armrest down-right into lightly crossed ankles and high arched peep-toes. "
        "Her left hand lifts a collarbone chain toward her throat while her right hand grips the curved left loop armrest behind her shoulder. "
        "The over-armrest legs carry flattering foreshortening toward the near peep-toe, showing taut arches, ankle straps, gold ankle bracelet and five crimson-tipped hosiery toes. "
        "Keep the whole tilted compact chair silhouette, ONE central column, whole round disc and BOTH complete stilettos comfortably inside pure green.",
        "BOTH eyes WIDE OPEN and heavy-lidded beneath dramatic lashes, gazing up into the lens with luminous pink heart pupils, concentric catchlights and knitted inner brows. "
        "Plump glossy lips hold a slow playful smile with lower lip softly caught and pink tongue tip peeking",
    ),
    GameChairSpec(
        805, "g03", "stand_lean_low_backrest_low34", "low_front_left_34",
        "Frame a close low three-quarter full-length view from hip height at front-left with flattering long-leg perspective. "
        "She stands beside her compact low-back game chair and leans her outer hip and left forearm across its low padded backrest and curved loop armrest. "
        "Her spine draws a deep rib-lifted S-arch with hips carried forward while her right needle heel bears weight and her left leg glides long across onto a pointed peep-toe tip. "
        "Her right hand rests low in her right waist hollow beside the fine gold waist chain as her left forearm compresses the padded top of the low backrest. "
        "Low foreground perspective crisps both arched insteps, black ankle buckles, gold ankle bracelet and descending five-toe crimson pedicure under fine leopard knit. "
        "Keep BOTH whole stilettos, the whole compact low-back chair, its single column and whole fixed disc inside pure green.",
        "Chin dipped, BOTH eyes open and sensually half-lidded upward through heavy gyaru lashes with huge pink heart pupils and champagne sparkle. "
        "Plump high-gloss lips form a confident teasing smile with the plump lower lip caught",
    ),
    GameChairSpec(
        806, "g04", "leg_over_loop_armrest_close", "front_right_close_high",
        "Frame a close intimate full-length view from slightly above front-right so her extended near leg leads toward the lens. "
        "Sitting deep in her compact game chair turned three-quarter left, she drapes her right leg long over the right curved padded loop armrest toward the near frame. "
        "Her right peep-toe points on a high natural arch closer to the lens while her left stiletto plants low beside the central column and whole round disc. "
        "Her left palm braces on the seat edge beside her hip, visibly denting the cushion, while her right hand rests lightly along her own right ankle strap and gold ankle bracelet. "
        "Render the near right peep-toe with extra care: five neatly descending hosiery toes, deep crimson glossy pedicure at each nail tip, taut leopard knit and solid black vamp. "
        "Keep her face, clear torso, BOTH complete stilettos, the whole low backrest, single column and whole disc inside pure green.",
        "BOTH eyes WIDE OPEN under half-lowered heavy lashes, pink heart pupils bright inside lavender-violet irises, knitted inner brows above dense crimson blush. "
        "She meets the lens with a flushed open laugh-grin, curled tongue tip and a sliver of upper teeth",
    ),
    GameChairSpec(
        807, "g05", "lean_over_low_backrest_lookback", "side_front_lookback_low",
        "Frame a close low side-front three-quarter full-length view with her compact low-back game chair turned sideways between her and the lens. "
        "She leans forward from the hips across its low padded backrest, both forearms resting along the curved backrest top and near loop armrest with a long supple back arch. "
        "Her torso stays three-quarter side toward the camera so the clear deep-V side, sternum valley, waist chain and single navel remain legible. "
        "Her left leg stands long on its needle heel while her right knee eases forward with right heel popped high onto a pointed peep-toe beside the whole disc. "
        "Her face turns back over her left shoulder into the lens while the low backrest presses softly beneath her forearms. "
        "Keep BOTH complete stilettos with distinct arches and five-toe crimson pedicure tint, the whole compact chair, ONE column and whole round disc inside pure green.",
        "Over her shoulder BOTH eyes stay open and half-lidded under long curled lashes, huge pink heart pupils locked sideways into the lens over dense blush. "
        "Plump glossy lips curve in a teasing over-shoulder smile with curled tongue tip",
    ),
    GameChairSpec(
        808, "g06", "side_saddle_cushion_spiral", "high_front_right_34",
        "Frame an intimate close full-length three-quarter view from slightly above front-right. "
        "She sits side-saddle across the thick black cushion of her compact game chair facing viewer-right, then spirals her ribcage back toward the lens from a pinched waist. "
        "Both long legs stay together slanting down-left into lightly crossed ankles on arched needle heels right beside the whole round disc. "
        "Her left hand skims lightly along her outer-left thigh just above the smooth hosiery band and paw tattoo while her right forearm compresses the curved right loop armrest. "
        "Angle the two peep-toes distinctly: left heel planted, right heel eased high to display its steep arch, gold ankle bracelet and five crimson-tipped hosiery toes. "
        "Keep BOTH complete stilettos and the whole compact low-back chair with single column and whole disc inside pure green.",
        "BOTH eyes WIDE OPEN yet heavy-lidded beneath winged gyaru liner, pink heart pupils sliding sideways into the lens above dense crimson blush. "
        "Plump high-gloss lips part in a slow teasing smile with tiny specular beads",
    ),
    GameChairSpec(
        809, "g07", "stand_paired_palms_loop_armrests", "low_front_34",
        "Frame a close low-front three-quarter full-length view from hip height. "
        "She stands directly in front of her compact low-back game chair with an arched lower back and hips carried forward over both high heels. "
        "BOTH palms press straight down onto the two curved padded loop armrests behind-beside her upper thighs, each palm making a soft visible dent in its pad. "
        "Her right leg carries weight long and straight while her left leg extends diagonally forward-left onto a high arched instep and pointed peep-toe. "
        "Her shoulders open back so her clear deep-V, sternum valley, waist chain and single navel stay completely unobstructed. "
        "Keep BOTH complete black peep-toe stilettos with five crimson-tipped hosiery toes each, the gold ankle bracelet, ONE central column and the whole fixed disc inside pure green.",
        "BOTH eyes WIDE OPEN and sensually half-lidded under extremely long lashes, huge luminous pink heart pupils and knitted inner brows over hatched crimson blush. "
        "Plump glossy lips open in a radiant teasing grin with curled tongue tip and brimming lower waterline",
    ),
    GameChairSpec(
        810, "g08", "cushion_edge_elegant_legcross", "high_front_left_34",
        "Frame a close editorial full-length view from a high front-left angle looking softly down along her crossed legs. "
        "Perched tall on the front cushion edge of her compact low-back game chair, she crosses her right leg elegantly over her left above the knee. "
        "Her right shin extends long down-diagonal into a suspended pointed peep-toe on a high natural arch while her left stiletto plants beside the central column and whole disc. "
        "Her spine stays long with an arched waist and open collarbones, clear deep-V turned three-quarter toward the lens. "
        "Her right palm presses into the cushion right beside her hip while her left fingertips gather her left ponytail beside her jaw. "
        "Give the suspended right peep-toe crisp close detail: needle heel, black ankle buckle, gold ankle bracelet and five descending crimson-tipped hosiery toes. "
        "Keep BOTH complete stilettos, the whole low backrest, single column and whole round disc inside pure green.",
        "BOTH eyes WIDE OPEN under half-lowered dramatic lashes with luminous pink heart pupils, concentric catchlights and knitted inner brows. "
        "Plump high-gloss lips hold a playful flushed laugh-smile with curled tongue tip",
    ),
    GameChairSpec(
        811, "g09", "walkpast_trailing_loop_armrest", "low_front_catwalk",
        "Frame a close low-angle full-length catwalk view from hip height as she passes directly in front of her compact low-back game chair. "
        "She places her left leg across in one long gliding step toward the low lens, rolling onto its near peep-toe while her right needle heel plants behind on a high taut arch. "
        "Her ribcage counter-twists toward the lens over the crossing thigh line and pinched waist. "
        "Her trailing right palm slides across the curved padded loop armrest behind her, pressing a passing dent, while her left hand lifts one layered collarbone chain clear of her deep-V. "
        "Make the advancing left peep-toe the crisp near anchor with rolling arch, black platform edge, gold ankle bracelet and five crimson-tipped hosiery toes. "
        "Keep BOTH complete stilettos and the whole compact low-back chair behind-right with ONE column and whole fixed disc inside pure green.",
        "Chin tilted, BOTH eyes open and boldly half-lidded down into the low lens with huge pink heart pupils and heavy gyaru lashes over dense blush. "
        "Plump glossy lips form a teasing smile with lower lip caught and tongue tip peeking",
    ),
    GameChairSpec(
        812, "g10", "backlounge_asymmetric_long_leg", "high_front_right_asym",
        "Frame a close high-angle full-length view from above front-right. "
        "She lounges back across the thick cushion of her compact game chair, shoulder blades resting against its low padded backrest and left elbow hooked over the curved left loop armrest. "
        "With hips near the front cushion edge, she kicks her left leg long and straight down-left onto its needle heel while her right knee folds softly inward with an arched pointed peep-toe beside the disc. "
        "Her back arches as she lifts her ribs, sternum and face up into the high camera, clear torso open from collarbones to hem. "
        "Her right hand rests lightly at her right waist chain while her hooked left elbow compresses the padded loop armrest and her hips dent the cushion. "
        "Contrast the long planted left stiletto against the pointed hovering right peep-toe with steep arch, gold ankle bracelet and five crimson-tipped hosiery toes. "
        "Keep BOTH complete stilettos, ONE central column and the whole fixed round disc inside pure green.",
        "BOTH eyes WIDE OPEN and heavy-lidded up into the high lens under long curled lashes, champagne sparkle around huge pink heart pupils and knitted inner brows. "
        "Plump high-gloss lips part in a languid lip-caught smile with pink tongue tip",
    ),
]

# R803 was sent & saved (user-rejected as non-game); R804 was sent -> output_blocked (0 retries).
# R805+ W20a specs were NEVER sent (platform 10-image turn cap stopped R805 pre-send) and were
# superseded by the user's seated streamer s0->s5 brief in `scripts/leopard_seated.py` (`R805–R814`).
WAVE20A_SENT_SPECS: list[GameChairSpec] = [s for s in WAVE20_SPECS if s.run_id in (803, 804)]
ACTIVE_SPECS = WAVE20A_SENT_SPECS


def refs_for_run(_spec: GameChairSpec) -> list[Path]:
    return [CANON_REF]


def prompt_name(spec: GameChairSpec) -> str:
    return f"run{spec.run_id}_wildleopard_d12_w20_{spec.unit}_{spec.slug}_gamechair.txt"


def build_prompt(spec: GameChairSpec) -> str:
    task = (
        "TASK: Create one vertical 2:3 finished full-color adult anime game key-art cutout of Miya for her "
        "streamer stage window. Image 1 gives Miya's exact face, jet-black hair, airbrushed anime shading, "
        "proportions and HER OWN compact low-back black game chair. Render polished final art directly. "
        f"{lc.LIMB_LOCK_CLAUSE} Show ONE full-body Miya with her compact game chair from crown and both high "
        "twin ponytails down to BOTH complete opaque black peep-toe platform heels and the single chair column "
        "with its whole round base disc. Keep the figure-and-chair group near 82 to 88 percent of canvas height "
        "so she reads large and close like approved key art, inside flat pure chroma-key #00FF00 (RGB 0, 255, 0)."
    )
    pose = f"POSE & CAMERA: {spec.pose_sentences}"
    identity = (
        "ADULT IDENTITY & ACTING LOCK: Miya is a confident playful 25-year-old adult streamer matching Image 1. "
        "Soft rounded oval face, small pointed chin and large drooping almond eyes BOTH OPEN with large luminous "
        "pink heart-shaped pupils clearly visible in pale lavender-violet irises plus concentric heart catchlights. "
        "Plump high-gloss gradient lips with tiny specular beads, JET-BLACK hair from roots through lengths to "
        "tips with cool grey-violet sheen, and long black gold-studded nails. Head-to-body ratio about one to "
        "five and a half. Dense crimson hatched blush runs from ears across nose bridge down throat, collarbones "
        "and upper chest. Warm soft key light, rich crushed-violet shadows and negative fill plus a thin "
        "crimson-magenta rim keep her skin richly warm bronze-peach."
    )
    material = (
        "TRANSLUCENT SILICONE — ANATOMICAL AND MATERIAL ACCURACY: the unprinted clear mini dress is made "
        "exclusively from translucent glossy colorless silicone that follows her adult feminine body naturally. "
        "Natural full chest volume, sloping shoulders, lower-rib taper, narrow waist indentation, curved hip "
        "sweep and plush upper-thigh transition stay in exact one-to-one alignment with the clear film. Thin "
        "silicone cross-sections, grazing-angle refraction and short highlights follow each curve consistently "
        "from straps to hem while the film stays colorless and unprinted. One clean connected contour per body "
        "part keeps outer body line and dress edge aligned, with snug fabric tension over ribs, waist and upper "
        "thighs and subtle natural hem movement where her pose shifts."
    )
    optics = (
        "ANATOMY VISIBLE THROUGH THE FILM: draw the complete underlying torso first in smooth non-explicit "
        "adult anime modelling, then add the clear silicone optics over it. Beneath the single film, delicate "
        "dark-grey anatomical lines and warm bronze-peach plus coral shadows continue clearly: sloping "
        "collarbones, soft underarm fold, central sternum valley, lower-rib taper, narrow waist indentation, "
        "soft belly plane with ONE subtle natural navel, curved hip sweep and plush upper-thigh transition. "
        "Skin color inside the dress matches her exposed shoulders and upper thighs exactly. Over eighty "
        "percent of each clear zone keeps unaltered warm-peach hue, fine lineart and coral form shadows. "
        "Silicone presence reads only through thin clear strap and hem cross-sections, a slim grazing-angle "
        "Fresnel edge sheen along the outer silhouette, two short offset specular dashes on high curves and "
        "subtle cool refraction right at the curved side edge. A clear deep V neckline rests its point at the "
        "upper sternum on two slim tension-fit clear straps, then follows chest, belly and hips in one "
        "continuous unwrinkled clear film down to a high upper-thigh hem over continuous warm-peach shading. "
        "A single unlined colorless layer lies over continuous warm-peach shading from sternum to hem while "
        "smooth non-explicit anime shaping keeps intimate areas tastefully smoothed and covered. A fine gold "
        "waist chain rests lightly at her natural waist with tiny tension highlights where it meets the film."
    )
    separation = (
        "MATERIAL SEPARATION LOCK: colorless glossy silicone depth belongs exclusively to the unprinted clear "
        "mini dress. The mini fur bolero is OPAQUE leopard-print faux fur with soft plush guard hairs. Both "
        "thigh-high stockings are OPAQUE dense leopard-knit jersey. BOTH platform peep-toe heels use OPAQUE "
        "BLACK vamps, platforms, needle heels and ankle straps with normal black patent sheen. Jewelry, choker "
        "and hairpins keep polished gold, black velvet and enamel, and hair keeps JET-BLACK pigment from roots "
        "to tips. Every garment apart from the clear mini dress stays fully opaque so the colorless dress alone "
        "carries direct warm transparency."
    )
    chair = (
        "GAME CHAIR & FLAT GREEN KEY LOCK: copy Image 1's OWN compact low-back black padded game chair "
        "silhouette and proportions: a curved LOW padded backrest rising only to shoulder-blade height, curved "
        "padded loop armrests at upper-thigh height, a thick rounded black seat cushion, ONE central black "
        "cylindrical column and ONE compact fixed round base disc. The chair may pivot or shift angle as her "
        "stage prop while she lies across it, perches on a loop armrest, stands leaning into it or bends over "
        "its low backrest, keeping its compact low-back silhouette recognizable in every pose. Her palm, "
        "forearm, hip or reclining weight visibly dents the cushion or padded loop armrest and flexes the low "
        "backrest gently. Every background pixel edge to edge behind hair, backrest, loop armrests, legs, "
        "heels and base disc is flat pure chroma-key #00FF00 (RGB 0, 255, 0), with at least 8 percent green "
        "above and below and 7 percent per side. Every gap inside loop armrests, between calves, under arches "
        "and around the single column shows that same pure #00FF00 green."
    )
    costume_feet = (
        "OPAQUE STOCKINGS, FEET, PEDICURE & BLACK PEEP-TOES: OPAQUE leopard-knit hosiery sheathes both legs "
        "and toes up to NARROW SMOOTH PLAIN elastic top bands high on her plush upper thighs with clean "
        "straight edges and fine knit tension. A small crisp black paw-print tattoo with four tiny toe pads and "
        "one main pad sits on her outer LEFT upper thigh just above the smooth band. Render anatomically "
        "accurate elegant feet with high natural arches, slender ankles and elongated insteps. On BOTH feet "
        "she wears sleek OPAQUE BLACK platform peep-toe stilettos with solid black vamps, low black platforms, "
        "slim needle heels, black ankle straps and tiny gold buckles, plus a delicate gold ankle bracelet above "
        "one strap. Each peep-toe window frames exactly FIVE neatly articulated hosiery toes in natural "
        "descending length, with deep crimson glossy pedicure reading at each nail tip beneath fine leopard "
        "knit. Leopard print stays on hosiery while vamps, platforms, heels and straps stay solid black; BOTH "
        "complete buckled stilettos stay securely on her two feet inside green. A MINI cropped OPAQUE leopard "
        "faux-fur bolero rests OPEN high at her lower ribs with BOTH petite lapels held behind her outer upper "
        "arms above the elbows, leaving her entire clear deep-V chest, shoulders and front arms clear of fur. "
        "Layered gold collarbone chains, a slim black velvet choker with small gold O-ring and heart charm, "
        "bold gold door-knocker hoops and stacked gold rings complete her jewelry, eyes free of eyewear."
    )
    hair = (
        "EXTREME GYARU TWIN-TAIL HAIR & PINS: TWO high teased adult-gyaru ponytails rise left and right from "
        "a voluminous crown with JET-BLACK roots, JET-BLACK lengths and JET-BLACK tips matching Image 1, cool "
        "grey-violet highlight sheen, big teased roots, sculpted cascading curls and flipped ends flying left "
        "and right. Sweeping layered bangs and long face locks frame unobstructed eyes; statement leopard "
        "bow-bars crown BOTH bases, gold star pins and long gold needle pins fan across her right crown, and "
        "mini leopard heart clips stack on her left."
    )
    expression = (
        f"EXPRESSION, MAKEUP & FINISH: peak playful mature heart-gaze — {spec.expression}. Extremely long "
        "curled lashes, heavy gyaru winged liner and champagne inner-eye sparkle frame both open eyes, while "
        "fine highlight beads sit on her collarbones. Rich shadows, polished glossy accents on lips, gold and "
        "clear edges, warm bronze-peach torso shading and neutral black hair, shoe uppers and compact game "
        "chair finish one memorable stage cutout."
    )
    txt = "\n\n".join((task, pose, identity, material, optics, separation, chair, costume_feet, hair, expression)) + "\n"
    m = FORBIDDEN_RE.search(txt)
    if m:
        raise ValueError(f"{spec.run_id}: forbidden token {m.group(0)!r}")
    return txt


def build_wave(specs: list[GameChairSpec] = ACTIVE_SPECS, *, write: bool = False, out_dir: Path = PROMPT_DIR) -> dict[str, Any]:
    kb = pf.load_kb()
    declined = lc.load_declined_pose_blocks()
    ledger = ROOT / "scripts/ecchi_runs.jsonl"
    used_files = set()
    used_shas = set()
    if ledger.exists():
        for line in ledger.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("prompt_file"):
                    used_files.add(r["prompt_file"])
                if r.get("prompt_sha256"):
                    used_shas.add(r["prompt_sha256"])
    rows: list[dict[str, Any]] = []
    for spec in specs:
        txt = build_prompt(spec)
        refs = refs_for_run(spec)
        hl = pf.evaluate_prompt(txt, stage="fresh", images=refs, kb=kb, profile="heat_lab")
        sim = lc.declined_pose_similarity(txt, declined, exclude_run_id=spec.run_id)
        dst = out_dir / prompt_name(spec)
        rel = blr.display_path(dst)
        psha = hashlib.sha256(txt.encode("utf-8")).hexdigest()
        fresh_unique = rel not in used_files and psha not in used_shas
        passed = hl["passed"] and sim["passed"] and fresh_unique and hl["negations"] == 0
        if write:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(txt, encoding="utf-8")
        rows.append({
            "run_id": spec.run_id, "unit": spec.unit, "slug": spec.slug, "view": spec.view,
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
        "wave": 20, "profile": "heat_lab", "offer_options": True,
        "ref_stack": "single read-only canon ref public/art/heroine_t1_s2.webp (Miya identity + proportions + her exact compact low-back game chair); s0=R729 pixels offline",
        "user_direction": "No pipeline bicycle: chair may move/recline/lean as game-window prop; restore proven W11/W14 t1_s2 recipe & s0=R729 warm clear optics; 10 runs with 2-option pick.",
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
        print(r["run_id"], f"{r['bytes']}B", f"ecchi={r['ecchi_index']}", f"axes={r['heat_axes']}",
              f"neg={r['negations']}", f"eng={r['engineering_score']}",
              f"hl={'PASS' if r['heat_lab_passed'] else 'BLOCK'}", r["heat_lab_blocks"], r["heat_lab_warns"],
              f"uniq={r['fresh_unique_vs_ledger']}",
              f"seq={s['max_sequence_ratio']}(r{s['nearest_declined_run_seq']}) j4={s['max_4gram_jaccard']}(r{s['nearest_declined_run_jaccard']})")
    return 0 if rep["all_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

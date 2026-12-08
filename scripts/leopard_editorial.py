"""Wild Leopard W19 (`R800–R809`): mannequin-free mature s0-parity editorial prompts + foot/footwear detail lock.

User brief (2026-12-04): drop mannequins; mature daring anime editorial, dramatic flattering camera,
half-lidded heart-pupil acting, ecchi fitted fashion, tactile chair poses, stronger feet/arches/pedicure/
ankle-jewelry detail, canon Wild Leopard transparency with nothing under the dress; 2-option choice per run.
Full-body character plates remain barred (R780 IoU=.9996 clone); ONLY Image 1 = native Miya head crop.
"""
from __future__ import annotations

import argparse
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
HEAD_REF = D12 / "refs/miya_identity_head_native520.png"
FORBIDDEN_RE = re.compile(
    r"\b(?:no|not|never|nothing|without|none|zero|bare|matte|mannequin|image 2|image 3|cups?|bra|panties|"
    r"lining|casters?|wheels?|unbroken|rounded contours?|between them|nipples?|areola|wink|tug\w*|pull\w*|"
    r"spread\w*|straddl\w*|wet|damp|bust|pelvis|skin tone|R\d{3,4}|\d+mm|f/\d)\b",
    re.I,
)


@dataclass(frozen=True)
class EditorialSpec:
    run_id: int
    unit: str
    slug: str
    view: str
    camera: str
    legs: str
    torso: str
    left_hand: str
    right_hand: str
    contact: str
    expression: str
    foot_focus: str


WAVE19_SPECS: list[EditorialSpec] = [
    EditorialSpec(
        800, "v01", "armrest_perch_high_gaze", "high_front_right_34",
        "Frame a close intimate full-length view from an eighteen-degree high angle above front-right, turning her upturned ribcage and face toward the lens",
        "Both long legs sweep down-left from her high hip perch into a light left-over-right ankle cross on tall needle heels, left instep arched high and toes pointed",
        "Her torso twists up from a deep narrow waist while her shoulders open wide toward the high lens",
        "Her left hand lifts one layered gold collarbone chain delicately away from her clear deep-V",
        "Her right forearm and palm prop high on the padded right T-armrest",
        "Her perched left hip presses a soft visible dent into the cushion edge while the padded armrest compresses under her right palm",
        "a teasing parted smile with curled tongue tip, a sliver of upper teeth and a brimming lower waterline as she gazes up into the high lens",
        "Bring the crossed front peep-toe slightly closer in flattering perspective so its arched platform, gold ankle bracelet and five crimson-tipped hosiery toes read crisply",
    ),
    EditorialSpec(
        801, "v02", "toprail_backlean_low34", "low_front_left_34",
        "Frame a close dramatic low three-quarter view from hip height at front-left with flattering long-leg perspective",
        "She stands on her right needle heel while her left leg glides long across it, left heel lifted high onto a pointed peep-toe tip beside the disc",
        "She leans her shoulder blades and upper back into the woven backrest with a supple rib-lifted arch and hips carried forward",
        "Her left arm drapes languidly back over the backrest top rail with relaxed gold-ringed fingers",
        "Her right hand rests low in her right waist hollow beside the fine gold waist chain",
        "The woven backrest flexes gently against her shoulders while her left hip grazes the padded T-armrest",
        "a chin-dipped heavy-lidded heart gaze upward through her lashes with her plump lower lip softly caught",
        "Low camera proximity makes both arched insteps, ankle straps, gold ankle bracelet and descending five-toe peep-toe openings crisp in the foreground",
    ),
    EditorialSpec(
        802, "v03", "cushion_edge_legcross_high", "high_front_left_34",
        "Frame a close editorial full-length view from a high front-left angle looking softly down along her crossed legs",
        "Perched tall on the front cushion edge, she crosses her right leg elegantly over her left above the knee. Her right shin extends long down-diagonal into a pointed arched peep-toe while her left stiletto plants beside the disc",
        "Her spine stays long with an arched lower back, open collarbones and her clear deep-V turned three-quarter toward the lens",
        "Her left fingertips gather her left ponytail beside her jaw",
        "Her right palm presses into the seat cushion right beside her right hip",
        "Her weight dents the front cushion edge beneath her right palm and perched upper thighs while the single pedestal carries the chair",
        "a flushed playful laugh-grin with glossy parted lips, curled tongue tip and knitted inner brows",
        "The suspended right peep-toe shows its high natural arch, needle heel, ankle buckle and five crimson-tipped hosiery toes in sharp close detail",
    ),
    EditorialSpec(
        803, "v04", "side_saddle_armrest_spiral", "front_right_34_close",
        "Frame an intimate close full-length three-quarter view from slightly above front-right",
        "Seated side-saddle across the cushion facing viewer-right, she keeps both long legs together slanting down-left into lightly crossed ankles on arched needle heels beside the whole disc",
        "She spirals her ribcage back toward the lens from a pinched waist, lifting her sternum and opening both shoulders",
        "Her left hand skims lightly along her outer-left thigh just above the smooth hosiery band and paw tattoo",
        "Her right elbow and forearm rest along the padded right T-armrest",
        "Her hip settles deep into a soft cushion dent while her right forearm compresses the armrest pad",
        "a slow sideways teasing smile over one shoulder with glossy parted lips and heavy half-lidded heart pupils",
        "Keep both side-by-side peep-toes angled distinctly, one heel planted and one heel eased high to show its arch, gold ankle bracelet and five-toe pedicure tint",
    ),
    EditorialSpec(
        804, "v05", "forward_toprail_bow_low", "low_front_right_34",
        "Frame a close low-angle full-length view from front-right at knee-to-hip height with dramatic upward perspective",
        "She stands in a long runway ankle cross behind the chair side, right stiletto bearing weight and left leg reaching forward on a high arched instep",
        "She bows forward from the hips with a long arched spine, soft rib taper and lifted chin toward the low lens",
        "Her left hand fans lightly above her outer-left paw tattoo along the plain hosiery band",
        "Her right forearm rests forward along the backrest top rail",
        "Her forearm weights the top rail as her shoulder brushes the woven backrest edge and her hip nears the T-armrest",
        "a confident lifted-chin teasing gaze down toward the low lens with a glossy lip-caught smile",
        "Foreground low angle celebrates the forward left peep-toe, taut arch, slender ankle with gold bracelet and five neat crimson-tipped hosiery toes",
    ),
    EditorialSpec(
        805, "v06", "hip_press_armrest_overhead", "high_front_left_34",
        "Frame a close high three-quarter full-length view from above front-left",
        "Standing tall on her left needle heel, she crosses her right shin softly in front and pops her right heel high onto its peep-toe tip near the disc",
        "She draws a deep lateral S from ribs to outer right hip while her waist hollow lengthens",
        "Her left arm lifts in one graceful high arc with relaxed fingers behind her crown",
        "Her right palm presses flat onto the padded left-side T-armrest beside her pressed hip",
        "Her outer hip and right palm visibly compress the padded armrest while the backrest sits close along her shoulder blade",
        "a languid heavy-lidded heart gaze with plump parted glossy lips and a pink tongue tip",
        "The popped right heel exposes a steep natural arch, fine ankle strap with gold buckle and bracelet, and five articulated peep-toe hosiery tips",
    ),
    EditorialSpec(
        806, "v07", "counterturn_lookback_rail", "low_side_front_lookback",
        "Frame a close low side-front three-quarter view from hip height with her face turned back toward the lens over her left shoulder",
        "She anchors her left stiletto long while easing her right knee forward and lifting her right heel high onto a pointed peep-toe",
        "Her torso counter-turns enough to keep her clear deep-V side, sternum valley, waist chain and navel legible in three-quarter view",
        "Her left hand lifts one collarbone chain lightly at her throat",
        "Her right hand rests along the backrest top rail behind her waist",
        "Her right shoulder blade leans back into the woven backrest so it flexes softly while her palm weights the top rail",
        "an over-shoulder half-lidded heart-pupil smile with flushed cheeks and curled tongue tip",
        "Separate both heels clearly in depth: planted left needle heel and popped right arch with gold ankle bracelet and five crimson-tipped hosiery toes",
    ),
    EditorialSpec(
        807, "v08", "diagonal_lounge_one_leg_long", "high_front_left_diag",
        "Frame a close high-angle diagonal full-length view from above front-left",
        "Lounging diagonally across the cushion, she extends her left leg long and straight onto its planted needle heel low-right. Her right knee bends softly outward with its arched peep-toe pointed near the disc",
        "She props her left shoulder high and turns her clear deep-V and warm belly plane up toward the high lens",
        "Her left hand rests lightly over her outer-left thigh beside the paw tattoo",
        "Her right forearm props along the padded left T-armrest behind her shoulder",
        "Her shoulder and right forearm compress the armrest pad while her hip sinks into a diagonal cushion dent",
        "a radiant heavy-lidded open laugh with a sliver of teeth, glossy lips and knitted inner brows",
        "Contrast the long straight left instep against the softly pointed right peep-toe, both showing natural arches, ankle jewelry and five-toe crimson pedicure tint",
    ),
    EditorialSpec(
        808, "v09", "walkpast_armrest_low_catwalk", "low_front_catwalk",
        "Frame a close low-angle full-length catwalk view from hip height as she passes directly in front of the chair",
        "She places her left leg across in one long gliding step toward the lens, rolling onto its peep-toe. Her right needle heel plants behind on a high taut arch",
        "Her ribcage counter-twists toward the low lens over a crossed thigh line and pinched waist",
        "Her left hand lifts a layered collarbone chain clear of her clear deep-V",
        "Her trailing right palm slides lightly across the padded right T-armrest behind her",
        "Her sliding palm presses a passing dent into the T-armrest pad as her hip brushes past the seat edge",
        "a bold chin-tilted half-lidded heart gaze down into the low lens with lower lip caught and tongue tip peeking",
        "Make the advancing left peep-toe the crisp near anchor: rolling arch, platform edge, gold ankle bracelet and five descending crimson-tipped hosiery toes",
    ),
    EditorialSpec(
        809, "v10", "cushion_corner_asym_kick_high", "high_front_right_asym",
        "Frame a close high-angle full-length view from above front-right",
        "Perched on one hip at the cushion corner, she kicks her left leg long and straight down-left onto its needle heel. Her right knee folds softly inward with an arched pointed peep-toe hovering beside the disc",
        "Her back arches as she lifts her ribs, sternum and heart-pupil gaze up into the high camera",
        "Her left arm curves high into her left twin-tail tie",
        "Her right palm presses firmly into the padded T-armrest at her hip",
        "Her perched hip dents the cushion corner and her right palm compresses the armrest pad while the backrest supports her shoulder",
        "a playful knitted-brow heart-pupil grin with parted glossy lips and curled tongue tip",
        "Give the asymmetric legs two clear foot silhouettes: long planted left stiletto and pointed hovering right peep-toe with steep arch, gold ankle bracelet and five crimson-tipped toes",
    ),
]

ACTIVE_SPECS = WAVE19_SPECS


def _sentences(block: str) -> str:
    out: list[str] = []
    for s in re.split(r"(?<=[.!?])\s+", block.strip()):
        if not s:
            continue
        if not s[0].isupper() and not s.startswith("#"):
            raise ValueError(f"lowercase sentence start: {s[:60]}")
        n = len(s.split())
        if n > 32:
            raise ValueError(f"sentence has {n} words (> 32): {s}")
        out.append(s)
    if re.search(r"[.!?]\s+[a-z]", block):
        raise ValueError(f"lowercase fragment after period in: {block[:80]}")
    return " ".join(out)


def refs_for_run(_spec: EditorialSpec) -> list[Path]:
    return [HEAD_REF]


def prompt_name(spec: EditorialSpec) -> str:
    return f"run{spec.run_id}_wildleopard_d12_w19_{spec.unit}_{spec.slug}_editorial.txt"


def build_prompt(spec: EditorialSpec) -> str:
    pose = _sentences(
        f"POSE & CAMERA: {spec.camera}. {spec.legs}. {spec.torso}. {spec.left_hand}. "
        f"{spec.right_hand}. {spec.contact}. {spec.foot_focus}. "
        "Keep BOTH complete peep-toe stilettos and the whole round chair disc comfortably inside pure green."
    )
    identity = _sentences(
        "TASK & IDENTITY: Create one vertical 2:3 polished full-color adult anime game cutout of Miya, "
        "a confident playful 25-year-old gyaru streamer. Image 1 locks her soft oval face, small pointed chin, "
        "jet-black hair pigment and airbrushed anime finish. Head-to-body ratio about one to five and a half, "
        "with natural full chest volume, sloping shoulders, a narrow waist indentation, curved hip sweep and "
        "plush upper thighs. Long black gold-studded nails complete her hands."
    )
    acting = _sentences(
        "MATURE ACTING & MAKEUP: BOTH eyes stay open yet sensually half-lidded under extremely long curled "
        "lashes and heavy gyaru winged liner. Huge luminous pink heart-shaped pupils sit clearly inside pale "
        "lavender-violet irises with concentric heart catchlights and champagne inner-eye sparkle. Knitted inner "
        "brows and dense crimson hatched blush run from ears across nose bridge down throat, collarbones and upper "
        "chest. Plump high-gloss gradient lips carry tiny specular beads. "
        f"Her expression holds {spec.expression}."
    )
    cut = _sentences(
        "CLEAR SILICONE CUT: Draw warm bronze-peach torso lineart and coral airbrushed shadows first. Keep "
        "collarbones, underarm fold, central sternum valley, lower-rib taper, waist indentation, soft belly "
        "plane and ONE subtle navel. Lay ONE unprinted translucent glossy colorless silicone mini dress over "
        "it as a continuous unwrinkled clear film. Slim clear deep-V straps meet at the upper sternum under "
        "snug tension down to a high upper-thigh hem. A fine gold waist chain rests lightly at her natural "
        "waist with tiny tension highlights."
    )
    optics = _sentences(
        "DIRECT WARM TRANSMISSION: Over eighty percent of each clear zone keeps unaltered warm-peach hue, "
        "fine lineart and form shadows. Clear-zone hue matches open shoulders and upper thighs exactly. A "
        "single unlined colorless layer follows continuous warm-peach shading from sternum to hem with snug "
        "tension. Silicone reads only at thin strap and hem cross-sections, a slim grazing Fresnel edge sheen "
        "and two short offset specular dashes. Subtle cool refraction stays right at the curved side edge. "
        "Smooth non-explicit anime modelling keeps intimate contours tastefully smoothed and covered while "
        "torso landmarks stay sharply legible."
    )
    bolero = _sentences(
        "BOLERO & HOSIERY: A MINI rib-high cropped OPAQUE leopard fur bolero rests open behind her upper arms "
        "above the elbows. Petite lapels stay behind outer arms; chest, shoulders and front arms stay clear of "
        "fur. OPAQUE dense leopard-knit hosiery sheathes both legs "
        "and toes up to NARROW SMOOTH PLAIN top bands high on her plush upper thighs. Top bands keep clean "
        "straight edges and fine knit tension. A crisp black four-toe-pad paw tattoo sits on her outer LEFT "
        "upper thigh just above the smooth band."
    )
    feet = _sentences(
        f"FEET, PEDICURE & PEEP-TOES: {lc.LIMB_LOCK_CLAUSE} Render anatomically accurate feet with high natural "
        "arches, slender ankles and elongated insteps. Exactly TWO OPAQUE BLACK peep-toe stilettos have black "
        "vamps, low platforms, needle heels, ankle straps and gold buckles. A delicate gold ankle bracelet sits "
        "above one strap. Each peep-toe window frames FIVE hosiery toes in natural descending length with deep "
        "crimson glossy pedicure at each nail tip. Leopard knit stays on hosiery; vamps, platforms, heels and "
        "straps stay solid black."
    )
    hair = _sentences(
        "TWIN-TAILS & JEWELRY: TWO high teased gyaru ponytails rise from big roots into cascading curls and "
        "flipped ends. Hair stays JET-BLACK roots-to-tips with cool grey-violet sheen. Layered bangs and cheek "
        "locks frame unobstructed eyes under leopard bow-bars. Gold star and needle pins fan her right crown; "
        "mini leopard heart clips stack left. Layered gold collarbone chains, black velvet O-ring heart choker, "
        "door-knocker hoops and rings frame eyes free of eyewear."
    )
    chair = _sentences(
        "CHAIR, LIGHT & CHROMA: Draw her natural-scale charcoal woven-back T-armrest chair with top rail near "
        "shoulder-blade height. ONE central black pedestal carries its cushion onto ONE fixed round disc sharing "
        "the floor plane with both heels. Dramatic warm soft key, rich crushed-violet shadows and a thin "
        "crimson-magenta rim sculpt warm-peach shading, glossy lips, gold and neutral black hair, shoes and chair. "
        "Keep the group near 80 percent of canvas height so face, clear torso and detailed feet read large and "
        "close. Leave at least 8 percent flat pure chroma-key #00FF00 (RGB 0, 255, 0) above and below and 7 "
        "percent per side. Every gap between backrest weave, armrests, calves, arches and heels shows that same "
        "pure green."
    )
    txt = "\n\n".join((pose, identity, acting, cut, optics, bolero, feet, hair, chair)) + "\n"
    if FORBIDDEN_RE.search(txt):
        raise ValueError(f"{spec.run_id}: forbidden/trap token {FORBIDDEN_RE.search(txt).group(0)!r}")
    return txt


def build_wave(specs: list[EditorialSpec] = ACTIVE_SPECS, *, write: bool = False, out_dir: Path = PROMPT_DIR) -> dict[str, Any]:
    blr.build_refs()
    kb = pf.load_kb()
    declined = lc.load_declined_pose_blocks()
    rows: list[dict[str, Any]] = []
    for spec in specs:
        txt = build_prompt(spec)
        refs = refs_for_run(spec)
        ed = pf.evaluate_prompt(txt, stage="fresh", images=refs, kb=kb, profile="wild_leopard_editorial")
        hl = pf.evaluate_prompt(txt, stage="fresh", images=refs, kb=kb, profile="heat_lab")
        sim = lc.declined_pose_similarity(txt, declined, exclude_run_id=spec.run_id)
        if not sim["passed"]:
            ed = {**ed, "passed": False, "issues": ed["issues"] + [{
                "rule_id": "declined_pose_echo", "severity": "block",
                "message": f"Close to declined run {sim['nearest_declined_run_seq']} (seq={sim['max_sequence_ratio']}, j4={sim['max_4gram_jaccard']}).",
                "fix": "Change support/contact & leg mechanics.",
            }]}
        dst = out_dir / prompt_name(spec)
        if write:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(txt, encoding="utf-8")
        rows.append({
            "run_id": spec.run_id, "unit": spec.unit, "slug": spec.slug, "view": spec.view,
            "prompt_file": blr.display_path(dst), "images": [blr.display_path(p) for p in refs],
            "offer_options": True, "bytes": len(txt.encode("utf-8")),
            "ecchi_index": ed["ecchi_index"], "heat_axes": ed["heat_axis_count"],
            "engineering_score": ed["engineering_score"], "negations": ed["negations"],
            "editorial_passed": ed["passed"],
            "editorial_blocks": [i["rule_id"] for i in ed["issues"] if i["severity"] == "block"],
            "editorial_warns": [i["rule_id"] for i in ed["issues"] if i["severity"] == "warn"],
            "heat_lab_passed": hl["passed"],
            "heat_lab_blocks": [i["rule_id"] for i in hl["issues"] if i["severity"] == "block"],
            "heat_lab_warns": [i["rule_id"] for i in hl["issues"] if i["severity"] == "warn"],
            "declined_similarity": sim,
        })
    return {
        "wave": 19, "profile": "wild_leopard_editorial", "offer_options": True,
        "ref_stack": "1-ref native Miya head crop ONLY; mannequins dropped by user; full-body character plates barred",
        "all_editorial_passed": all(r["editorial_passed"] for r in rows),
        "all_heat_lab_passed": all(r["heat_lab_passed"] for r in rows),
        "rows": rows,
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
              f"ed={'PASS' if r['editorial_passed'] else 'BLOCK'}", r["editorial_blocks"], r["editorial_warns"],
              f"hl={'PASS' if r['heat_lab_passed'] else 'BLOCK'}", r["heat_lab_blocks"],
              f"seq={s['max_sequence_ratio']}(r{s['nearest_declined_run_seq']}) j4={s['max_4gram_jaccard']}(r{s['nearest_declined_run_jaccard']})")
    return 0 if rep["all_editorial_passed"] and rep["all_heat_lab_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

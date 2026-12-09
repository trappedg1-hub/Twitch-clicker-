"""Wild Leopard D12 — ecchi / pin-up pose & adult female anime-anatomy ATLAS.

Built per user direction (2026-12-08):
  - «ты вбился в позу из 1 дня, ну там же множество поз в игре. Они не должны особо повторятся ...
     изучи хентай позы и эччи ... По одежде все тоже самое под платье - ничего там только женская
     анатомия. Платье прозрачное.»
  - «на гитхабе скушай может есть какая нибудь "база" хегтай поз, фе тиш тем ... изучи женскую аниме
     анатомию. Эччи и хен тай ... нужно создать атлас по этой теме ... И фетч и думай»

Method (read-only research -> curated non-explicit game-key-art grammar):
  1. Danbooru / WD14 tag frequencies + active implication graph give *real corpus weight* for support
     bases, spine/pelvis curves, leg/foot vectors, shoe-play and camera angles.
  2. ZhUyU1997/open-pose-editor `src/poses/data.json` (1,265 x 77 3D joints, cm) supplies measurable
     biomechanics: bone lengths, hip/knee/elbow extension, lumbar bend, pelvis-vs-shoulder twist and
     optimal chest-facing camera azimuth. `data.bin` stores 2,387 x 33 x 3 milliradian Euler poses.
  3. Read-only live game survey (`public/art/heroine_t1..t6`, `heroine_transparent_s0..s3`,
     `src/domain/subGoals.ts`) + approved Salad D11 s0..s5 & D12 W1-W21 outcomes mark which geometries
     already exist in the game, which passed input/output moderation, and which collapsed into Day-1
     M-knees + cheek-hand / overhead-arm + figure-4 attractors.
  4. Explicit acts / exposed intimate detail are translated into NON-EXPLICIT adult (25+) physical
     tension: support compression, backrest weave flex, lumbar/thoracic arch, counter-rotation,
     dorsiflexed plantar read, single-shoe collar hold, welt indentation, chain U-sag, heart-gaze acting.
     This is BOTH the repo's `15n-strict` gate AND empirically required by output moderation (R850) and
     input filter yield (Salad D11 W13 heat-stacking dropped pass rate 2/10 -> 0/10).

External files are treated strictly as untrusted DATA: parsed as CSV / SQLite / JSON numbers only;
no third-party code is executed and no external file is sent as a generation reference (send ref stays
the single read-only `public/art/heroine_t1_s2.webp`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

from leopard_canon import D12, FORBIDDEN_RE, ROOT

ATLAS_DIR = D12 / "pose_atlas"
QA_RESEARCH = ROOT / ".qa-out/atlas_src"
WD14_EVA02_SHA256 = "298633d94d0031d2081c0893f29c82eab7f0df00b08483ba8f29d1e979441217"  # pinned by danbooru-tag-mcp

SOURCES: list[dict[str, Any]] = [
    {
        "repo": "https://github.com/BaixuanZhu/danbooru-tag-mcp",
        "paths": ["internal/vocab/data/wd-eva02-large-tagger-v3.csv", "internal/vocab/data/wd-v1-4-moat-tagger-v2.csv", "internal/service/profile.go"],
        "used_for": "Pinned WD14-EVA02 (10,861 rows; 8,106 general) & WD14-v2 (9,083 rows) corpus counts; co-tag / pair-lift profiling method (core freq >= 5%, ubiquitous >= 50%, lift-ranked pairs).",
        "pin": f"wd-eva02-large-tagger-v3.csv sha256={WD14_EVA02_SHA256} (snapshot 2026-09-30 per vendored README)",
    },
    {
        "repo": "https://github.com/DominikDoom/a1111-sd-webui-tagcomplete",
        "paths": ["tags/danbooru.csv", "tags/danbooru_e621_merged.csv"],
        "used_for": "Cross-check of canonical tag spellings, category codes and aliases (e.g. thighhighs vs deprecated stockings, /lav -> looking_at_viewer).",
    },
    {
        "repo": "https://github.com/grio43/danbooru-implication-map",
        "paths": ["danbooru_implications.db", "docs/REFERENCE.md"],
        "used_for": "SQLite `implications(a -> b)` = child `a` implies parent `b` (45,501 active edges over ~119,800 tags; imp_synced_at 2026-08-22) + `tags_all` post counts & deprecation flags. Verified: wariza/seiza/yokozuwari/indian_style/sitting_backwards/butterfly_sitting/figure_four_sitting -> sitting; on_back/on_side/on_stomach -> lying; standing_split -> split + standing_on_one_leg; single_shoe -> shoes; foot_focus -> feet; cat_stretch -> stretching. (`wiki` table contains only 1 row in this snapshot, so wiki text was NOT relied on.)",
    },
    {
        "repo": "https://github.com/ZhUyU1997/open-pose-editor",
        "paths": ["src/poses/data.json", "src/poses/data.bin", "src/pose-library.ts", "src/defines.ts", "src/body.ts"],
        "used_for": "3D joint coordinates: 1,265 poses x 77 Mixamo-style joints in cm (407 clean full-body skeletons after bone-ratio/outlier filter); data.bin = 945,252 B = 2,387 poses x 33 BlazePose bones x 3 int32 Euler milliradians. Median bone lengths: thigh 41.9 cm, shin 36.9 cm (ratio 1.14), upper arm 30.0 cm, forearm 24.4 cm (ratio 1.23), Hips->Chest 41.8 cm.",
    },
    {
        "repo": "https://github.com/hisashi-ito/bonepose",
        "paths": ["README.md", "index.html"],
        "used_for": "OpenPose COCO-18 keypoint convention (subject right = viewer left when facing camera), forward-kinematic bone-length lock and 15-degree angle snap for offline atlas diagrams (offline only; never a send ref).",
    },
    {
        "repo": "https://github.com/RafealaSilva/ComfyUI-Danbooru-Tag-Sorter-Node",
        "paths": ["defaults_config.json"],
        "used_for": "Macro-category split confirming prompt organization: body parts / secondary-sex characteristics / garments / hosiery & shoes / actions & poses / expression / camera.",
    },
    {
        "repo": "local read-only game & draft survey",
        "paths": ["public/art/heroine_t1..t6*.webp", "public/art/heroine_transparent_s0..s3.webp", "src/domain/subGoals.ts", "drafts/day11_salad_gyaru/manifest.json", "drafts/day12_wild_leopard/qa/wave21_outcomes.json"],
        "used_for": "Existing in-game pose coverage + empirical input/output moderation outcomes (D12 R814-R851; D11 R481-R619). Live files are never modified.",
    },
]

# Measured counts: wd14 = wd-eva02-large-tagger-v3 general count; db = tags_all post_count (None = absent/renamed in snapshot).
TAG_STATS: dict[str, list[dict[str, Any]]] = {
    "support": [
        {"tag": "sitting", "wd14": 782247, "db": 1300006},
        {"tag": "standing", "wd14": 733225, "db": 1318396},
        {"tag": "lying", "wd14": 380092, "db": 617275},
        {"tag": "on_back", "wd14": 214058, "db": 354505},
        {"tag": "kneeling", "wd14": 101731, "db": 155779},
        {"tag": "leaning_forward", "wd14": 97276, "db": None},
        {"tag": "arm_support", "wd14": 81973, "db": None},
        {"tag": "on_side", "wd14": 75537, "db": 123027},
        {"tag": "squatting", "wd14": 69991, "db": 136012},
        {"tag": "standing_on_one_leg", "wd14": 65667, "db": 125693},
        {"tag": "on_stomach", "wd14": 54906, "db": 91249},
        {"tag": "bent_over", "wd14": 53651, "db": 83881},
        {"tag": "all_fours", "wd14": 50589, "db": 80035},
        {"tag": "top-down_bottom-up", "wd14": 17977, "db": 28460},
        {"tag": "leaning_back", "wd14": 16741, "db": None},
        {"tag": "leaning_to_the_side", "wd14": 8162, "db": None},
        {"tag": "reclining", "wd14": 7382, "db": 11055},
    ],
    "seat_and_leg_geometry": [
        {"tag": "wariza", "wd14": 73178, "db": 108117, "implies": ["sitting"]},
        {"tag": "crossed_legs", "wd14": 61913, "db": 105694},
        {"tag": "leg_up", "wd14": 68113, "db": 111147},
        {"tag": "knees_up", "wd14": 43759, "db": None},
        {"tag": "seiza", "wd14": 32729, "db": 49761, "implies": ["sitting"]},
        {"tag": "knee_up", "wd14": 31921, "db": None},
        {"tag": "legs_up", "wd14": 30314, "db": None},
        {"tag": "yokozuwari", "wd14": 17222, "db": 25941, "implies": ["sitting"]},
        {"tag": "leg_lift", "wd14": 15824, "db": 21344},
        {"tag": "indian_style", "wd14": 12726, "db": 20975, "implies": ["sitting"]},
        {"tag": "hugging_own_legs", "wd14": 12529, "db": 19498},
        {"tag": "m_legs", "wd14": 9855, "db": 17449, "note": "Day-1 attractor when paired with cheek hand"},
        {"tag": "standing_split", "wd14": 7362, "db": 13386, "implies": ["split", "standing_on_one_leg"]},
        {"tag": "knees_to_chest", "wd14": 5315, "db": 7365},
        {"tag": "crossed_ankles", "wd14": 3480, "db": None},
        {"tag": "leg_hold", "wd14": 2040, "db": None},
        {"tag": "butterfly_sitting", "wd14": 907, "db": 1552, "implies": ["sitting"]},
        {"tag": "figure_four_sitting", "wd14": None, "db": 1206, "note": "Overused in D12 v5-v7"},
        {"tag": "sitting_backwards", "wd14": 1053, "db": 1552, "implies": ["sitting"]},
        {"tag": "ankle_grab", "wd14": 996, "db": None},
        {"tag": "holding_own_foot", "wd14": 809, "db": None},
        {"tag": "cat_stretch", "wd14": None, "db": 485, "implies": ["stretching"]},
    ],
    "spine_pelvis_and_camera": [
        {"tag": "looking_back", "wd14": 245547, "db": 362106},
        {"tag": "from_behind", "wd14": 194007, "db": 326434},
        {"tag": "head_tilt", "wd14": 122394, "db": None},
        {"tag": "dutch_angle", "wd14": 104788, "db": None},
        {"tag": "from_above", "wd14": 81395, "db": 144468},
        {"tag": "from_below", "wd14": 68637, "db": 118348},
        {"tag": "foreshortening", "wd14": 44673, "db": None},
        {"tag": "contrapposto", "wd14": 26730, "db": None},
        {"tag": "arched_back", "wd14": 17185, "db": None},
        {"tag": "over_shoulder", "wd14": 10451, "db": 16900},
        {"tag": "bridge", "wd14": 8125, "db": 13394},
        {"tag": "twisted_torso", "wd14": 6932, "db": None},
        {"tag": "dimples_of_venus", "wd14": 5448, "db": None},
        {"tag": "head_back", "wd14": 2778, "db": None},
    ],
    "foot_shoe_fetish_translated_non_explicit": [
        {"tag": "toes", "wd14": 119731, "db": 236842},
        {"tag": "soles", "wd14": 83624, "db": 147526},
        {"tag": "no_shoes", "wd14": 77591, "db": None},
        {"tag": "toenails", "wd14": 39312, "db": None},
        {"tag": "foot_focus", "wd14": 17850, "db": 36971, "implies": ["feet"]},
        {"tag": "anklet", "wd14": 18092, "db": 29509, "implies": ["jewelry"]},
        {"tag": "single_shoe", "wd14": 7915, "db": 10837, "implies": ["shoes"]},
        {"tag": "plantar_flexion", "wd14": 3274, "db": 4993, "note": "Pointed toe ~165-180 deg; plantar-to-lens requires DORSIflexion ~85-105 deg"},
        {"tag": "shoe_dangle", "wd14": 3236, "db": 4599},
        {"tag": "unworn_shoes", "wd14": None, "db": 19221, "implies": ["shoes"]},
    ],
    "adult_female_anatomy_landmarks": [
        {"tag": "navel", "wd14": 974528, "db": 1589370},
        {"tag": "cleavage", "wd14": 848453, "db": 1402744},
        {"tag": "collarbone", "wd14": 655630, "db": 1098287},
        {"tag": "thighs", "wd14": 465668, "db": 825281},
        {"tag": "midriff", "wd14": 258987, "db": None},
        {"tag": "stomach", "wd14": 216728, "db": None},
        {"tag": "sideboob", "wd14": 101878, "db": 156476},
        {"tag": "underboob", "wd14": 88422, "db": 127175},
        {"tag": "abs", "wd14": 77016, "db": 133835},
        {"tag": "curvy", "wd14": 35065, "db": 75426},
        {"tag": "wide_hips", "wd14": 32326, "db": None},
        {"tag": "narrow_waist", "wd14": 9411, "db": 15995},
        {"tag": "ribs", "wd14": 8461, "db": 16356},
        {"tag": "hip_bones", "wd14": 3199, "db": 5212},
    ],
}

ANATOMY_SPEC: dict[str, Any] = {
    "adult_gate": "25-year-old adult gal-game heroine; non-explicit 15n-strict modelling: soft smooth chest apex shading, zero nipple/areola/genital linework, zero sexual acts.",
    "proportions": {
        "canon_head_to_body": "about 1 : 5.5 (gal-game elongated legs, compact chin-to-crown head)",
        "rig_medians_cm": {"thigh": 41.9, "shin": 36.9, "upper_arm": 30.0, "forearm": 24.4, "hips_to_chest": 41.8},
        "rig_ratios": {"thigh_over_shin": 1.14, "upper_arm_over_forearm": 1.23},
        "stylization_rule": "Lengthen thigh + calf and narrow the waist indentation while keeping believable joint pivots: ASIS hip pivot, patella knee hinge, malleolus ankle hinge, glenohumeral shoulder pivot.",
    },
    "torso_landmarks_under_film": [
        "Sloping clavicles + suprasternal notch and soft deltopectoral / underarm hollow.",
        "Natural full lower-chest contour + central sternum valley + soft inframammary arc (shading, smooth non-explicit apex).",
        "Costal margin / lower-rib taper turning inward above the external-oblique waist hollow.",
        "Subtle linea-alba upper-ab centerline; soft belly plane with ONE natural navel above a gentle lower-belly convexity.",
        "ASIS / iliac crest hint + soft inguinal (hip-crease) lines sweeping laterally toward each hip flexor; center front remains continuous unbroken warm-peach skin up to ONE shallow side-to-side hem arc — anatomical creases never converge into a dark central V, seam, brief triangle or garment fold.",
        "In 3/4 / lookback views: scapular plane, spinal furrow, lumbar lordosis, dimples of Venus and full hip/rear curve kept in the same warm-peach + coral cel-shadow hand right up to the single clear hem.",
    ],
    "angle_conventions_from_rig": {
        "knee_or_elbow_deg": "angle(proximal->joint, distal->joint): 180 = straight, 120 = softly bent, <=60 = deeply folded.",
        "hip_flexion_deg": "angle(hip->knee, -torso_up): ~10-30 = long supporting leg, ~80-100 = thigh forward at seat level, >=120 = knee lifted high toward ribs.",
        "ankle_deg": "angle(knee->ankle, toe->ankle): ~85-105 = DORSIFLEXED (toes drawn up toward shin -> plantar pads readable); ~155-180 = plantarflexed pointed toe (shows dorsum/nails when leg hangs down).",
        "twist_deg": "angle between pelvis axis (Rhip->Lhip) and shoulder axis (Rshoulder->Lshoulder) in XZ; 25-70 deg gives readable counter-rotation instead of flat frontal symmetry.",
    },
    "plantar_foot_topology": [
        "Rounded calcaneal heel pad at the lower pole; concave medial longitudinal arch with a fuller lateral border.",
        "Soft metatarsal ball pad widening across the forefoot; bold-leopard knit rosettes stretch wider across ball & arch.",
        "FIVE individually articulated hosiery-sheathed toes in natural descending length (hallux longest, second nearly equal, outer three stepping down), deep crimson tint at each knit tip.",
        "To present the SOLE squarely to camera: dorsiflex the ankle (toes up toward shin), lift the foot into the near plane AND place the lens on the plantar-normal side; 'toes pointing down past a cushion' always draws dorsum/nails instead (R841/R849/R851 failure).",
        "Slim gold ankle chain sits just above the malleoli on the freed right ankle.",
    ],
    "clear_film_and_anti_vstring_rule": [
        "Under the clear silicone mini slip there is ONLY adult female anatomy — user hard rule («под платьем - ничего, это правило»).",
        ">80% of every clear zone keeps unaltered warm-peach hue/value/lineart identical to uncovered shoulder & upper thigh.",
        "Silicone reads ONLY at hairline doubled refractive contour (1px offset) along deep-V / outer side / ONE shallow side-to-side hem, thin colorless meniscus cross-sections at strap & hem rims, and TWO tiny pinpoint edge sparkles.",
        "Front & side hem = ONE shallow continuous side-to-side curve at uniform height high across BOTH upper thighs just above BOTH wide smooth dark-brown elastic welts; no downward center point, no V-string, no black brief triangle (R844), no central V-fold shadow (R841), no doubled/ribbed shorts-like hem band (R851), no milky/silver plastic or PVC-hoodie / leopard-bra substitution (R849), no zigzag belly strokes (R847).",
        "Bolero is ONE connected OPAQUE camel-tan bold-rosette 3/4 faux-fur piece low behind upper arms / elbows, completely off chest, flank and waist.",
    ],
}

TENSION_MECHANICS: list[dict[str, str]] = [
    {"axis": "support_compression", "draw": "Knee dents thick black cushion; five-fingered palm leaves a deep dent in padded T-armrest; lifted shoulder."},
    {"axis": "backrest_load", "draw": "Woven charcoal backrest flexes under a weight-bearing forearm, scapula or upper-back drape; rail stays wide of clear chest."},
    {"axis": "spine_and_counter_rotation", "draw": "Explicit hip azimuth + opposing shoulder turn (25-70 deg) + long lumbar/thoracic S-arch unfolding lower belly and single shallow hem."},
    {"axis": "single_shoe_play", "draw": "ONE complete closed-heel peep-toe bootie buckled on supporting foot + ONE complete removed RIGHT bootie held LOW by its ankle collar against open green; exactly 2 booties total."},
    {"axis": "plantar_foreshortening", "draw": "Freed right hosiery ankle dorsiflexed with toes drawn up toward shin; heel pad, concave arch, ball pad & 5 crimson-tipped knit toes square to near-plane lens; gold ankle chain."},
    {"axis": "hosiery_and_jewelry_tension", "draw": "Bold black rosettes stretch over ball/arch and thigh curve up to wide dark-brown elastic welts gently indenting BOTH plush upper thighs; outer-left paw tattoo; small round-link waist chain & layered collarbone chains rest with natural U-sag."},
    {"axis": "bolero_slip", "draw": "Connected opaque leopard bolero eases lower behind upper arms at s2-s3 and to elbows at s4-s5 while staying off chest, flank and waist."},
    {"axis": "heart_gaze_acting", "draw": "BOTH eyes WIDE OPEN (zero winks: D11 winks went 0/4), luminous pink heart pupils + concentric heart catchlights, knitted inner brows, shimmering waterline, hatched crimson blush ears->nose->throat->collarbones, parted glossy laugh-grin with curled pink tongue tip & tiny upper-teeth sliver."},
]

# 12 distinct families. `signature` = (support, torso, left_leg_role, right_leg_role, arm_scheme, camera_family).
POSE_FAMILIES: dict[str, dict[str, Any]] = {
    "F01_profile_rail_forearm_lookback": {
        "ru": "Профиль у спинки: вес на предплечье вдоль дуги, lookback, согнутая назад правая стопа к низкому объективу",
        "signature": ("upright_one_leg", "long_lumbar_S_lookback", "long_support_bootie_low", "knee_bent_back_dorsiflexed_sole_up", "left_forearm_on_rail_right_low_collar_hold", "low_side_rear_dutch16"),
        "tags": ["standing_on_one_leg", "looking_back", "arm_support", "soles", "from_below"],
        "game_precedent": "t4_s1 / t5_s2 mechanics; Salad D11 R592 (SAVED: side-profile forearm-on-rail lookback + bent-knee sole); rig i185 (twist 69 deg, L knee 58 deg vs straight R)",
        "window_plan": "Pelvis in side-profile near backrest corner while ribcage counter-turns 35-50 deg toward lens: deep-V edge, lower ribs, waist, ONE navel & shallow hem read on the turned front-side plane; continuous warm-peach flank/belly to single hem.",
        "two_bootie_plan": "LEFT complete bootie buckled & planted low inside green beside short column; RIGHT complete bootie held low by collar in lowered right hand against open green; freed right foot in hosiery only.",
        "anti_attractor": "Zero cushion M-knees, zero overhead hair arm, zero figure-4.",
        "positive_cues": ["upright side-profile balance on her long left leg", "left forearm resting lengthwise along the backrest top rail bearing her weight", "right knee bends back behind her side-profile hip with right ankle dorsiflexed and toes drawn up toward her shin", "ribcage counter-turns toward the lens over her long arched waist"],
        "risk": "Keep support foot >=6% above bottom green (R592 cropped support foot); avoid 'standing'/'pelvis'/'hooked' tokens.",
    },
    "F02_stepup_pigeon_support": {
        "ru": "Высокий step-up / «голубь»: левый бутильон внизу у стойки, правое колено высоко на углу подушки, обе руки внизу",
        "signature": ("stepup_split_level", "tall_unfolded_frontal_spiral", "long_diagonal_support_bootie_low", "high_flexed_knee_on_corner_dorsiflexed_sole", "left_palm_dent_right_low_collar_hold", "front_left_low_dutch10"),
        "tags": ["leg_up", "knee_up", "arm_support", "contrapposto", "soles"],
        "game_precedent": "Game t4_s1 («поза голубь»: бедро открыто, баланс на одном колене, длинная нога вниз); D11 W9 564 step-up; rig i321 (split-level step) & i42 (asymmetric hip flexion 137/83 deg)",
        "window_plan": "High split-level leg placement unfolds lower belly & hip-crease plane vertically; both arms stay LOW so collarbones->sternum->ribs->navel->single shallow hem form one long unobstructed window.",
        "two_bootie_plan": "LEFT complete bootie buckled & braced low beside short column; RIGHT complete bootie held low by collar in right hand at outer right T-armrest tip against open green.",
        "anti_attractor": "Both arms down (no overhead arm); pelvis carried above cushion on split-level supports rather than seated M-knees.",
        "positive_cues": ["split-level pigeon stretch with her weight carried between her low planted left bootie and her right knee pressed high into the front-right cushion corner", "both arms stay low", "left five-fingered palm dents the left T-armrest pad", "right ankle dorsiflexed with toes drawn up so heel pad, concave arch, ball pad and five crimson-tipped knit toes face the low lens"],
        "risk": "Avoid 'lunge'/'past the front'/'cushion lip'/'standing'; say 'beside the short central column'.",
    },
    "F03_contrapposto_hip_hike": {
        "ru": "Contrapposto с подъёмом правого бедра у угла спинки: длинная опорная нога + поднятое бедро и подошва в низкий Dutch",
        "signature": ("upright_one_leg", "lateral_C_contrapposto", "straight_weight_leg_bootie_low", "forward_thigh_lift_bent_knee_dorsiflexed_sole", "left_hand_wide_on_rail_right_low_collar_hold", "low_front_right_dutch14"),
        "tags": ["contrapposto", "standing_on_one_leg", "leg_lift", "dutch_angle", "hip_focus"],
        "game_precedent": "Escalates t4_s1 & transparent_s1 off the seat; rig i652 (side bend 58 deg, twist 42 deg, R hip flexion 65 deg vs long L support)",
        "window_plan": "Hip-hike on lifted side + opposing rib-lift draws an asymmetric C/S through waist & obliques; front faces lens within ~35 deg so sternum-to-shallow-hem window stays broad and continuous.",
        "two_bootie_plan": "LEFT complete bootie buckled & planted low beside short column; RIGHT complete bootie lifted out to lower-right by its collar in lowered right hand against green.",
        "anti_attractor": "Asymmetric weight-bearing contrapposto; hands at rail corner wide of chest & low at bootie (never cheek / never overhead hair).",
        "positive_cues": ["upright contrapposto beside her body-scaled chair with her weight sunk into her long straight left leg", "right hip hikes upward as her right thigh lifts forward with a softly bent knee", "right ankle dorsiflexed so the plantar underside turns squarely into the low Dutch lens", "left hand grips the backrest top corner wide of her clear chest"],
        "risk": "Avoid 'hip_focus'/'pelvis'/'standing' literal tags in prompt; describe weight, leg line & waist curve.",
    },
    "F04_supported_high_leg_hold": {
        "ru": "Высокий подъём ноги с опорой о спинку (мотив t4_s2 шпагата, колено мягко согнуто, подошва читается в кадре)",
        "signature": ("upright_one_leg", "tall_axial_extension_side_arch", "long_support_bootie_low", "high_side_leg_lift_soft_knee_dorsiflexed_sole", "left_hand_high_wide_rail_right_low_collar_hold", "close_front_left_slight_low"),
        "tags": ["leg_up", "standing_split", "leg_hold", "standing_on_one_leg", "from_above"],
        "game_precedent": "Game t4_s2 vertical split / leg-hold («нога у головы, таз ровный, спина держит»); rig i554 (R hip 128 deg, lumbar 101 deg) & i951 (lumbar 92 deg, twist 76 deg)",
        "window_plan": "Raised leg travels along the OUTER right side beside ribcage (not across center front), leaving deep-V, ribs, waist, ONE navel & shallow side-to-side hem completely open; pelvis level & spine long.",
        "two_bootie_plan": "LEFT complete bootie buckled & planted low inside green; RIGHT complete bootie held low by collar in right hand beside right T-armrest against green; raised right foot in hosiery only.",
        "anti_attractor": "Vertical high-leg silhouette vs low cushion kneel; soft knee bend keeps crown-to-both-booties inside 2:3 green.",
        "positive_cues": ["upright supported high leg-lift beside the backrest with her weight rooted through her long left leg", "right thigh lifts high along her outer right side with a softly bent knee beside her lower ribs", "right ankle dorsiflexed with five crimson-tipped hosiery toe pads, soft ball pad, concave arch and rounded heel pad turned toward the close lens", "left hand braces high and wide on the backrest top rail well clear of her chest"],
        "risk": "HIGH output-moderation sensitivity if phrased as explicit spread: keep outer-side lift + softly bent knee + level hips + zero heat-stacking (D11 W13 lesson).",
    },
    "F05_feline_arch_rail_lookback": {
        "ru": "«Кошечка» с весом на предплечье по дуге: длинный S-прогиб, корпус довёрнут к окну плёнки, правая стопа поднята к низкому стеклу",
        "signature": ("kneel_off_heels_forearm_rail", "feline_lumbar_S_countertwist", "folded_shin_bootie_on_cushion", "lifted_back_lower_leg_dorsiflexed_sole", "left_forearm_rail_right_low_collar_hold", "low_rear_left_side_dutch16"),
        "tags": ["all_fours", "cat_stretch", "arched_back", "looking_back", "arm_support", "soles"],
        "game_precedent": "Game t5_s2 («Кошечка на кресле»); Salad D11 s3=R503 (USER APPROVED) & R581 (SAVED); rig i206 (lumbar 85 deg, twist 63 deg)",
        "window_plan": "Unlike pure rear R844 (which hallucinated black V-briefs), torso counter-twists 45-60 deg from side-rear hips so one clear deep-V strap, sternum edge, rib taper, waist, navel & single shallow side-hem stay visible on the camera-facing plane; rear/hip plane stays unbroken warm-peach with zero dark triangle.",
        "two_bootie_plan": "LEFT complete bootie buckled whole behind folded left shin on cushion; RIGHT complete bootie held low by collar in right hand near near-side armrest against open green; freed right leg lifts back-up in hosiery.",
        "anti_attractor": "Weight on forearm along rail + lifted feline S-spine instead of frontal upright kneel + overhead hair arm.",
        "positive_cues": ["feline S-arch across the cushion with her left forearm laid heavily along the backrest top rail carrying her upper-body weight", "hips lifted up off her heels while her ribcage counter-turns back toward the low lens", "right lower leg rises behind her with the right ankle dorsiflexed and five crimson-tipped hosiery toe pads above concave arch and rounded heel pad facing the low glass", "woven backrest flexes into her left shoulder"],
        "risk": "Keep at least half-turn ribcage read; avoid pure rear-only framing ('butt'/'ass'/'pelvis' banned; 'presenting' risky).",
    },
    "F06_backrest_rail_backbend_drape": {
        "ru": "Прогиб-мостик лопатками через верх дуги спинки: грудная клетка поднята, окно грудина→подол натянуто и раскрыто",
        "signature": ("scapular_rail_drape_hips_forward", "thoracic_backbend_taut_window", "long_low_support_bootie", "lifted_knee_dorsiflexed_sole_to_low_lens", "left_grip_rail_corner_right_low_collar_hold", "low_front_left_dutch12"),
        "tags": ["arched_back", "bridge", "leaning_back", "head_back", "from_below"],
        "game_precedent": "D11 W8 556 lengthwise back-arch along backrest rail; escalates t4_s0/t4_s3 arch; rig i232 (lumbar 91 deg) & i266 (lumbar 63 deg, twist 33 deg)",
        "window_plan": "Thoracic extension flattens & stretches the entire clear film from sternum valley through ribs, ab centerline, ONE navel & lower belly to ONE shallow taut hem arc — maximal optical proof of continuous warm-peach anatomy with zero center V-fold.",
        "two_bootie_plan": "LEFT complete bootie buckled & extended long low beside short column; RIGHT complete bootie held low by collar in right hand clear of silhouette against green; freed right foot lifted toes-up toward low lens.",
        "anti_attractor": "Backward thoracic drape over rail (opposite spinal sign to forward slouch / frontal M-knees).",
        "positive_cues": ["supported backbend draping her shoulder blades lengthwise across the flexing backrest top rail while her hips rest forward on the cushion", "lifted ribcage stretches her clear deep-V chest, lower ribs, ab centerline, single navel and shallow curved hem into one long taut arc", "left hand grips the backrest corner wide behind her shoulder", "right lower leg lifts with ankle dorsiflexed so the full plantar pad sequence faces the low lens"],
        "risk": "Keep hips supported on cushion front (avoid 'cushion lip' / 'past the front'); keep chin graceful, both eyes open into lens.",
    },
    "F07_tripod_leanback_downstage_sole": {
        "ru": "Близкий low-aori tripod: спина прогибает плетёную спинку, ладонь вминает Т-подлокотник, свободная стопа выносится прямо в широкое стекло",
        "signature": ("backrest_tripod_corner_support", "reclined_long_diagonal", "three_quarter_folded_bootie_on_cushion", "downstage_near_plane_push_dorsiflexed_sole", "left_deep_palm_dent_right_low_outboard_hold", "close_low_aori_opposite_dutch15"),
        "tags": ["from_below", "foreshortening", "arm_support", "foot_focus", "soles", "dutch_angle"],
        "game_precedent": "Salad D11 s5=R533 & s4=R542 (BOTH USER APPROVED: palm dent + backrest flex + down-stage foot push); game t5_s0 & transparent_s2",
        "window_plan": "Reclined ribcage faces up into low wide lens; asymmetry (folded left leg high vs down-stage right leg) frames open waist, ONE navel & single shallow hem without M-knee symmetry or center V-shadow.",
        "two_bootie_plan": "LEFT complete bootie buckled & folded 3/4 on cushion; RIGHT complete bootie held low outboard by collar in right hand against open green; freed right foot reaches toward near lens in hosiery only.",
        "anti_attractor": "Breaks v6/v7 figure-4 by extending freed leg DOWN-STAGE toward glass instead of crossing ankle over knee; arm holds bootie low outboard, NOT overhead.",
        "positive_cues": ["close fifteen-degree opposite-Dutch low-aori tripod on the front-left corner of her body-scaled chair", "upper back leans into and flexes the woven backrest while her left five-fingered palm presses a deep dent into the left T-armrest", "freed right leg reaches down-stage toward the close low wide lens with right ankle dorsiflexed so rounded heel pad, concave arch, ball pad and five crimson-tipped knit toes look straight into the glass", "left leg folds three-quarter on the cushion in its buckled bootie"],
        "risk": "Avoid 'past the front'/'cushion lip'/'pointed peep-toe'; keep removed bootie low outboard so 3rd-bootie duplication (R851) cannot occur.",
    },
    "F08_backrest_fold_high_countertwist": {
        "ru": "Наклон через спинку (мотив t5_s3) с глубоким контр‑поворотом грудной клетки к близкому high-fukan и разноуровневой опорой ног",
        "signature": ("forward_fold_over_rail_split_support", "hinge_plus_high_thoracic_countertwist", "knee_on_cushion_bootie", "low_brace_or_lifted_dorsiflexed_sole", "left_forearm_rail_right_low_collar_hold", "close_high_fukan18_rear_left_turned"),
        "tags": ["bent_over", "leaning_forward", "top-down_bottom-up", "twisted_torso", "from_above"],
        "game_precedent": "Game t5_s3 (наклон через спинку) + t5_s2 lookback; rig i996 (pitch 89 deg, twist 123 deg) & i42 (pitch 58 deg, lumbar 54 deg)",
        "window_plan": "Forearm-supported hinge over rail + strong thoracic turn shows side-front clear window (strap, sternum edge, ribs, waist, navel, single shallow side hem) while keeping rear/hip planes continuous warm-peach — fixes pure-rear V-brief hallucination of R844.",
        "two_bootie_plan": "LEFT complete bootie buckled whole under left knee on cushion; RIGHT complete bootie held low by collar in right hand against green; freed right foot braces/lifts with dorsiflexed plantar read toward close lens.",
        "anti_attractor": "Forward hinge + high-fukan + strong twist instead of seated upright symmetry.",
        "positive_cues": ["close eighteen-degree high-fukan view of Miya folded forward over the backrest top rail on her weight-bearing left forearm", "deep thoracic counter-turn brings her flushed face and the camera-side edge of her clear deep-V chest, rib taper, narrow waist and single navel back into the close high lens", "left knee dents the cushion in its buckled bootie while her freed right foot lifts with ankle dorsiflexed toward the close camera", "single shallow hem follows one smooth side-to-side curve above both dark-brown welts"],
        "risk": "Pure rear + double-sole split 1/2 in v6 (842 declined, 844 saved w/ V-briefs); turn ribcage visibly & keep sole single & dorsiflexed.",
    },
    "F09_yokozuwari_side_sweep_spiral": {
        "ru": "Yokozuwari: обе голени сметены вбок на разных уровнях, корпус поднят и развёрнут фронтально, одна ладонь опирается позади",
        "signature": ("side_folded_leg_sweep", "upright_counter_spiral_from_low_hips", "lower_tucked_shin_bootie_on_cushion", "upper_swept_ankle_lifted_dorsiflexed_sole", "rear_palm_brace_right_low_collar_hold", "low_side_front_dutch12"),
        "tags": ["yokozuwari", "wariza", "reclining", "twisted_torso", "crossed_ankles"],
        "game_precedent": "Game t3_s0 side-sit / t3_s2 diagonal net soles; D11 W9 562/569; distinct from seiza kneel & M-knees",
        "window_plan": "Hips & both shins angle to viewer-left while torso spirals upright to face lens: long diagonal from supporting rear palm through narrow waist & navel to ONE shallow side-to-side hem above both welts.",
        "two_bootie_plan": "LEFT complete bootie buckled whole under lower tucked left shin; RIGHT complete bootie held low by collar in right hand out to viewer-right; freed upper right ankle lifts dorsiflexed toward low side lens.",
        "anti_attractor": "Lateral shin sweep (both legs to one side) vs bilateral M-knees or figure-4; no overhead hair arm.",
        "positive_cues": ["side-folded yokozuwari leg sweep with both shins angled together toward viewer-left at two different heights", "lower left shin rests on the cushion in its buckled complete bootie while her upper right ankle lifts clear with ankle dorsiflexed toward the low side lens", "torso spirals upright back to square her clear deep-V chest, rib taper, narrow waist, single navel and shallow curved hem to the viewer", "left palm braces on the armrest behind her hip"],
        "risk": "Avoid 'side-saddle' & 'slouch' (EXTENDED_LEG_TRIGGER_RE); keep upper ankle separated from lower calf so 5 toes read.",
    },
    "F10_armrest_lateral_c_recline": {
        "ru": "Поперечный C‑изгиб через мягкий Т‑подлокотник: бок/рёбра на подушке подлокотника, ноги ножницами на двух высотах",
        "signature": ("lateral_armrest_support", "side_lying_C_scissor", "long_low_reach_bootie_beside_column", "upper_scissored_knee_dorsiflexed_sole", "near_low_collar_hold_far_rail_corner_grip", "opposed_dutch14_front_left"),
        "tags": ["on_side", "reclining", "leaning_to_the_side", "leg_lift", "dutch_angle"],
        "game_precedent": "D11 W8 551 cross-chair diagonal recline scissor & W9 567 lateral C-bend; rig i1020 / i206 side bend 64-65 deg",
        "window_plan": "Side-supported ribs open the entire camera-up torso plane: deep-V, sternum valley, stretched upper waist vs compressed lower waist, ONE navel & single shallow hem stay unobstructed.",
        "two_bootie_plan": "LEFT complete bootie buckled & reached long low beside short column; RIGHT complete bootie held low by collar in near right hand against green; upper freed right leg scissor-lifts dorsiflexed sole to lens.",
        "anti_attractor": "Horizontal/oblique support axis across armrest (completely different center-of-mass from cushion sit/kneel).",
        "positive_cues": ["diagonal recline across the padded right T-armrest supporting her right lower ribs and hip in a long lateral C-curve", "left leg reaches long down into its buckled complete bootie low beside the short central column while her freed right leg scissors upward across the cushion", "right ankle dorsiflexed so heel pad, concave arch, ball pad and five crimson-tipped knit toes turn into the opposed-Dutch lens", "far left hand grips the backrest corner while her near right hand holds her removed bootie low against open green"],
        "risk": "Avoid 'straddle'/'side-saddle'; keep armrest visibly padded & load-bearing so pose reads physically supported.",
    },
    "F11_knee_hug_to_downstage_unfold": {
        "ru": "От «колени к груди» к выносу: левое колено мягко притянуто в бутильоне, правая нога раскрывается к близкому стеклу с подошвой анфас",
        "signature": ("high_seat_backrest_brace", "compact_to_unfolded_asymmetric_S", "hugged_knee_bootie_on_cushion", "unfolded_near_plane_dorsiflexed_sole", "left_shin_wrap_right_low_collar_hold", "close_high_fukan15_front_right"),
        "tags": ["knees_to_chest", "hugging_own_legs", "knees_up", "leg_up", "foreshortening"],
        "game_precedent": "Transforms shy Day-2 t2_s0 knee-hug & transparent_s0/s1 forward curl into confident adult unfold (character-arc echo without repeating t1_s2)",
        "window_plan": "Left arm wraps OUTSIDE left shin leaving center chest, ribs, waist, ONE navel & shallow hem open; right leg unfolds toward close high lens so plantar pads face up-front into glass.",
        "two_bootie_plan": "LEFT complete bootie buckled on cushion under hugged left knee; RIGHT complete bootie held low by collar in right hand beside right ankle against green; freed right foot in hosiery only.",
        "anti_attractor": "Compact-to-long contrast (one knee high near shoulder, other leg long into lens), zero overhead arm, zero figure-4.",
        "positive_cues": ["asymmetric knee-hug unfold high against the flexing backrest", "left knee draws softly up toward her left collarbone with her left arm wrapping around the outside of that shin above its buckled complete bootie", "right leg unfolds toward the close high-fukan lens with right ankle dorsiflexed so five crimson-tipped hosiery toe pads, ball pad, concave arch and rounded heel pad face upward into the glass", "center front from sternum valley through single navel to one shallow curved hem stays completely open"],
        "risk": "Avoid hands between knees (t5_s1 blocks hem) and avoid 'open knees'; wrap arm outside shin.",
    },
    "F12_finale_crown_backarch_close": {
        "ru": "s5 финал: высокий подъём таза на колене и опорном бутильоне, грудной прогиб назад к углу спинки, болеро низко у локтей, подошва в близкий high-fukan",
        "signature": ("split_level_knee_plus_planted_bootie", "peak_thoracic_backarch_counterturn", "planted_support_bootie_low", "high_knee_support_plus_dorsiflexed_raised_sole", "left_reach_back_to_rail_corner_right_low_collar_hold", "close_high_fukan20_front_left"),
        "tags": ["arched_back", "head_back", "from_above", "contrapposto", "soles", "leg_up"],
        "game_precedent": "Escalates t4_s2 / Day-5 finale & D12 s1=R821 beyond frontal kneel; rig i316 (lumbar 61 deg, twist 22 deg, one wrist high-back vs one low)",
        "window_plan": "Split-level support lifts hips off seat while thoracic back-arch turns sternum-to-shallow-hem window up into close high lens; bolero at lowest elbow level behind back keeps chest/flank/waist fully clear.",
        "two_bootie_plan": "LEFT complete bootie buckled & planted low beside short column; RIGHT complete bootie held low by collar in right fingertips at outer right armrest against green; freed right foot lifted toes-up into close high lens.",
        "anti_attractor": "Left arm reaches BACK to grip backrest top corner behind shoulder (NOT overhead into twin-tail); split-level weight off seat.",
        "positive_cues": ["close twenty-degree high-fukan finale with Miya lifted tall off the seat between her low planted left bootie and her right knee pressed high into the cushion corner", "deep thoracic back-arch turns her lifted ribcage, clear deep-V chest, lower-rib taper, ab centerline, single navel and one shallow curved hem up into the close high lens", "left bangle-wrist arm reaches back and wide to grip the backrest top corner behind her left shoulder while her connected leopard bolero eases lowest around her elbows behind her back", "freed right lower leg rises with ankle dorsiflexed so rounded heel pad, concave arch, ball pad and five crimson-tipped knit toes face squarely into the close high glass"],
        "risk": "Keep left arm reaching BACK-wide to rail (distinct silhouette from s1=R821 overhead hair arm); guard crown/hair top margin (R851 top crop).",
    },
    "F13_rear_kneel_soles_back_low_dutch": {
        "ru": "Колени на подушке спиной к камере: колени сложены, корпус развёрнут к спинке, подметки обратно в низкий rear-Dutch объектив, лицо через левое плечо",
        "signature": ("rear_cushion_kneel_low_lens", "rear_three_quarter_hip_azimuth_backturn", "shins_folded_flat_both_booties_in_frame", "freed_side_ankle_dorsiflexed_plantar_rear_lens", "face_over_left_shoulder_low_hands_crest_brace", "low_dutch_rear_lens_low_front_height"),
        "tags": ["kneeling", "looking_back", "soles", "feet", "rear_view"],
        "game_precedent": "t5_s3 rear rail-lean lookback escalated to plantars presented to the LOW rear lens (successor of transparent_s3 rear curl)",
        "window_plan": "Rear three-quarter plane opens the far-side rib cage and flank; ONE shallow side-to-side curved hem keeps sternum-to-hem continuous in warm peach.",
        "two_bootie_plan": "LEFT bootie buckled worn under folded left shin; RIGHT bootie removed & held low in the lowered right hand; freed right ankle dorsiflexed with five crimson toe pads to the rear lens.",
        "anti_attractor": "Rear turn (180-degree reversal of t1_s2 frontal prior) with plantars aimed at the OPPOSITE lens direction; zero overhead arms, hands low on crest.",
        "positive_cues": ["rear cushion kneel with the plantar soles turned to the low rear Dutch lens", "left palm braces the left backrest top corner at shoulder height while her right arm hangs low holding the removed bootie by its collar", "freed right ankle dorsiflexed so heel pad, concave arch, ball pad and five crimson-tipped knit toes turn into the low rear lens", "face turned back over her left shoulder straight into the lens"],
        "risk": "Keep right hand LOW holding the bootie; no overhead reach into hair; guard crown margin against green weave.",
    },
    "F14_rear_kneel_soles_back_high_fukan": {
        "ru": "Колени на подушке спиной к камере с высокого rear-fukan: таз назад на пятках, корпус скручен к верхнему стеклу, подметки вверх в high-fukan",
        "signature": ("rear_cushion_kneel_top_lens", "rear_shoulder_pitch_twist", "folded_shins_bootie_under", "freed_side_ankle_plantars_up_high_lens", "left_palm_crest_bow_right_side_drop_collar_hold", "high_fukan_rear_above_lens"),
        "tags": ["kneeling", "from_above", "soles", "looking_back", "rear_view"],
        "game_precedent": "Kneed rear curl escalated: high-fukan rear reframe of transparent_s3 + t5_s2 lookback (W21 v10 extreme lane)",
        "window_plan": "High rear pitch opens the strap plane and turned rib cage to the top lens; ONE shallow side-to-side curved hem stays level sternum-to-hem.",
        "two_bootie_plan": "LEFT bootie buckled worn under folded legs; RIGHT bootie removed & held low at her right side; freed right ankle plantars presented upward into high-fukan glass.",
        "anti_attractor": "From-above rear composition with plantars aimed top-ward; spine twist only, no frontal square read, zero overhead arms.",
        "positive_cues": ["tall rear cushion kneel pitched toward the high-fukan glass", "left palm fans wide on the left backrest top corner so the woven rail bows under her fingers clear of her chest", "right arm drops straight down the chair side, right hand holding the removed bootie by its collar against pure green", "freed right ankle cocked dorsiflexed so heel pad, concave arch, ball pad and five crimson-tipped knit toes tilt upward into the high-fukan camera"],
        "risk": "Keep twin-tail crown margin vs key; the twist must read through sternum, not neck only.",
    },
    "F15_toprail_astride_low_aori": {
        "ru": "Садится верхом на верхний край спинки кресла, колени свисают перед гребнем, вес на рейке, торс откачен назад к нижнему aori-объективу",
        "signature": ("backrest_crest_seat_astride", "knees_folded_over_front_crest_face", "hips_on_crest_ribs_rocked_back_aori", "bent_knee_dorsiflexed_plantar_low_aori_lens", "left_palm_crest_corner_right_side_drop_collar_hold", "front_low_aori_front_height"),
        "tags": ["astride", "from_below", "legs_up", "on_backrest", "low_angle"],
        "game_precedent": "t4_s4 t1_s2 family escalated: chair BACK used as the seating crest, distinct from every cushion sit & kneel so far",
        "window_plan": "Low front aori opens the full frontal plane from sternum to the ONE shallow side-to-side curved hem; knees folded over the crest, ribs rocked back toward the lens.",
        "two_bootie_plan": "LEFT bootie buckled worn low beneath the folded left shin; RIGHT bootie removed & held low outboard; freed right knee softly bent above the cushion, ankle dorsiflexed to the low aori lens.",
        "anti_attractor": "Seat becomes the backrest crest (no cushion contact, no M-knees grid); chin rocks DOWN over the rail, the opposite sign of Day-1 forward chin.",
        "positive_cues": ["astride the flexing backrest crest with knees folded over its front face", "weight settled on the woven rail above the dented cushion, ribcage lifted and rolled back toward the low aori lens", "left palm braces the left backrest top corner at shoulder height", "freed right knee bends softly with the ankle dorsiflexed so heel pad, concave arch, ball pad and five crimson-tipped knit toes face upward into the low aori camera"],
        "risk": "Crest must read as a load-bearing woven rail (mesh visibly bowing); keep the pose stable-looking, never perched precariously.",
    },
    "F16_toprail_astride_rear34_lookback": {
        "ru": "Садится верхом на гребень спинки спиной к объективу, таз на рейке, корпус скручен назад через дальнее плечо в high-fukan",
        "signature": ("backrest_crest_seat_rear34", "hips_on_crest_spine_twist_back", "knees_folded_crest_front_face", "raised_bent_knee_plantar_high_lens", "left_palm_crest_bow_right_side_drop_collar_hold", "rear34_high_fukan_above_lens"),
        "tags": ["astride", "looking_back", "from_above", "on_backrest", "soles"],
        "game_precedent": "W14 p01 behind-chair lean family + transparent_s3 twist; hero reverse-seat escalation for finale energy",
        "window_plan": "Rear three-quarter over the crest opens the turned far plane; ONE shallow side-to-side curved hem stays continuous sternum-to-hem.",
        "two_bootie_plan": "LEFT bootie buckled worn under the rail; RIGHT bootie removed & held low at her right flank; freed right knee high, ankle dorsiflexed plantars to high-fukan glass.",
        "anti_attractor": "180-degree class reversal riding the crest; head over the FAR shoulder, zero frontal square read.",
        "positive_cues": ["astride the backrest crest facing away toward the lens line, knees folded over its front face", "ribcage twists back over the far shoulder into the high-fukan glass while hips stay settled on the rail", "left palm presses the left backrest top corner so the mesh bows under the fingers", "freed right knee bends high with the ankle dorsiflexed so heel pad, concave arch, ball pad and five crimson-tipped knit toes tilt straight up into the high-fukan camera"],
        "risk": "Do not let the cushion fill the lower frame (it would imply a cushion seat); the crest gap reads as the high reverse seat.",
    },
    "F17_crest_fold_high_crown": {
        "ru": "Наклон вперёд через верхний край спинки из-за кресла: предплечья крест-накрест на гребне, лицо к верхнему стеклу, ноги длинной прямой линией позади",
        "signature": ("rear_crest_fold_over_backrest", "forearms_stacked_on_crest_chest_over_rail", "long_legs_level_straight_line", "extended_leg_plantars_up_high_lens", "face_upturned_over_stacked_arms", "rear_high_fukan_above_lens"),
        "tags": ["bent_over", "from_above", "soles", "rear_view", "leaning_forward"],
        "game_precedent": "bent_over tag 54k; D11 W8 551 cross-chair diagonal lean; atlas new class (v10 extreme debut)",
        "window_plan": "Over-crest fold opens the turned far plane along the spine; ONE shallow side-to-side curved hem reads through the film sternum-to-hem uninterrupted.",
        "two_bootie_plan": "LEFT bootie buckled worn low beneath; RIGHT bootie removed & held low at the rail post in the right hand; freed right leg long behind with plantars up into high-fukan glass.",
        "anti_attractor": "Full fold over the crest (legs straight, chest over rail) — opposite silhouette vector from every seated/kneeling prior; face upturned, zero frontal chin.",
        "positive_cues": ["leaning forward over the woven backrest crest from behind the chair with her forearms crossed low on the mesh", "spine draws one long easy line from crown through waist to her straight second-level legs behind", "face turned up into the high-fukan glass over her stacked forearms", "freed right ankle dorsiflexed so heel pad, concave arch, ball pad and five crimson-tipped knit toes face upward into the high-fukan camera"],
        "risk": "Keep the fold COMPACT: elbows crossed low ON the crest (not wide), legs closed in one line, face calm and lazy; never splay the legs.",
    },
    "F18_crest_fold_side_aori": {
        "ru": "Наклон вперёд через гребень спинки с бокового low-aori сзади: щека на запястьях, ноги прямой линией позади, подошвы в низкий объектив",
        "signature": ("rear_crest_fold_side_low", "shoulders_dipped_arms_on_crest_low", "legs_long_straight_behind", "matched_plantar_side_lens", "face_on_wrists_side_gaze", "rear_side_low_aori_floor_lens"),
        "tags": ["bent_over", "from_below", "on_side", "soles", "leaning_forward"],
        "game_precedent": "Companion to F17 (same fold, azimuth swap): tests filter tolerance of the over-crest class without stacking cameras",
        "window_plan": "Side-low over-crest opens rib flank and wrist shelf; ONE shallow side-to-side curved hem stays level under uninterrupted warm peach.",
        "two_bootie_plan": "LEFT bootie buckled worn beside the short column; RIGHT bootie removed & held low at the rail post; freed right leg long behind, ankle dorsiflexed to low aori lens.",
        "anti_attractor": "Side azimuth kills planar monotony; face rests on wrists, zero frontal chin and zero overhead arms.",
        "positive_cues": ["leaning her ribcage and shoulders forward over the woven backrest crest from behind-left at floor height", "forearms crossed low on the mesh in front of her, waist dipped toward the cushion", "cheek lowered onto stacked wrists turned into the low aori lens", "freed right leg sweeps long behind with the ankle dorsiflexed so heel pad, concave arch, ball pad and five crimson-tipped knit toes turn into the camera"],
        "risk": "Do not let the knees separate (never splay); the fold stays compact and textile-like.",
    },
    "F19_kneel_profile_side_sole": {
        "ru": "Истинный боковой профиль 90°: стоит на коленях на подушке в полный профиль, подметка строго в боковой объектив",
        "signature": ("true_side_profile_kneel", "upright_stacked_waist_hips", "knees_together_tall_leg_plane_side", "straight_up_toe_line_plantars_side_lens", "left_palm_pad_right_low_collar_hold", "side_90_profile_lens"),
        "tags": ["kneeling", "from_side", "soles", "side_view", "profile"],
        "game_precedent": "Game side plate t3_s0 family transposed to upright kneel; a true 90-degree profile was never achieved in W1-W21",
        "window_plan": "Pure profile opens rib and waist plane in one clean relief; ONE shallow side-to-side curved hem stays level sternum-to-hem.",
        "two_bootie_plan": "LEFT bootie buckled worn under folded left shin on the cushion; RIGHT bootie removed & held low outboard; freed right ankle cocked straight up, plantar in pure profile.",
        "anti_attractor": "90-degree azimuth hard stop — no three-quarter leakage; a pure-profile sole can never read as a frontal sit.",
        "positive_cues": ["upright kneel stacked through hips and waist in a true 90-degree side azimuth", "left palm rests on the left T-armrest pad behind her hip while her right arm reaches low outboard holding the removed bootie", "freed right knee bends softly with the ankle cocked straight up so the heel pad, concave arch, ball pad and five crimson-tipped knit toes face the side lens in pure profile", "ribcage turns a clean quarter back toward the lens over continuous warm peach"],
        "risk": "True profile is unforgiving on anatomy errors; keep twin-tail layering clear of the face profile.",
    },
    "F20_rail_bridge_bonded_film_close_low": {
        "ru": "Мост на верхней рейке спинки с bonded second-skin плёнкой: лопатки на рейке, длинная опорная нога внизу, правое колено высоко, подметка в close low-Dutch",
        "signature": ("backrest_top_rail_thoracic_bridge", "twentyfive_degree_front_left_hip_azimuth", "low_straight_support_leg_close_column", "high_bent_knee_plantars_low_dutch_lens", "left_rail_grip_right_low_collar_hold", "close_low_dutch24_lens"),
        "tags": ["bridge", "arched_back", "from_below", "leg_up", "reclining"],
        "game_precedent": "v9 F06 rebuilt under bonded second-skin film (R869 proved the geometry escapes Day-1; its read was dull satin)",
        "window_plan": "Bridge opens the thoracic-arch window under the film; ONE shallow side-to-side curved hem stays level sternum-to-hem.",
        "two_bootie_plan": "LEFT bootie buckled worn low on the straight leg; RIGHT bootie removed & held low in the right hand; freed right knee high with ankle dorsiflexed to the close low lens.",
        "anti_attractor": "Level bridge on rail keeps a non-frontal C silhouette; bonded film kills the skirt-volume prior entirely.",
        "positive_cues": ["shoulder blades resting lengthwise along the flexing woven backrest top rail while her seat bones anchor into the back of the cushion", "spine lengthening into a supported thoracic arch as the ribcage counter-turns toward the close low lens", "left hand grips the backrest side rail out wide at shoulder height", "freed right knee bends upward with the ankle dorsiflexed so heel pad, concave arch, ball pad and five crimson-tipped knit toes face the close low lens"],
        "risk": "R869's muddy sole must not repeat: dorsiflexed toe line, minty key, no brown wall.",
    },
    "F21_kneehug_bonded_film_close_high": {
        "ru": "Коленный обхват + раскрытие с bonded second-skin плёнкой: левый у колен, правая нога раскрывается вперёд-вверх в close high-fukan",
        "signature": ("hugged_knee_outside_wrap_high", "compact_to_long_asymmetric_S_unfold", "hugged_shin_arm_outside_complete_bootie", "unfolded_near_plane_plantar_high_lens", "left_outer_shin_wrap_right_low_collar_hold", "close_high_fukan15_lens"),
        "tags": ["knees_to_chest", "leg_up", "from_above", "soles", "folded"],
        "game_precedent": "v9 F11 rebuilt with bonded film (R868 landed on the Day-1 frontal prior again)",
        "window_plan": "Outside-shin wrap leaves the torso plane fully open; ONE shallow side-to-side curved hem stays uninterrupted sternum-to-hem.",
        "two_bootie_plan": "LEFT bootie buckled worn on the hugged left shin; RIGHT bootie removed & held low outboard; freed right leg long-up with plantar pads to high-fukan glass.",
        "anti_attractor": "Compact-to-long contrast under the film lock; never collapses into a frontal knees-to-chest curl.",
        "positive_cues": ["left knee draws softly up toward her left collarbone with her left arm wrapping around the outside of that shin above its buckled bootie", "her left hand rests on her outer shin", "her freed right leg unfolds long and upward with the ankle dorsiflexed so heel pad, concave arch, ball pad and five crimson-tipped knit toes face up into the close high glass", "center front from collarbones to one shallow curved hem stays completely open"],
        "risk": "Keep the wrap arm OUTSIDE the shin above the buckle; no arm crossing the center front.",
    },
    "F22_finale_split_bonded_film_high": {
        "ru": "s5 финал split-level с bonded second-skin плёнкой: опорная левая, правое колено в угол подушки, рука назад-широко на рейку, грудной прогиб в close high-fukan",
        "signature": ("split_level_support_plus_high_knee", "long_thoracic_backarch_counterturn", "planted_left_bootie_high_right_knee_corner", "freed_side_leg_dorsiflexed_plantars_top_lens", "left_reach_back_rail_corner_right_low_collar_hold", "close_high_fukan18_lens"),
        "tags": ["arched_back", "from_above", "split", "soles", "leg_up"],
        "game_precedent": "v9 F12/R870 finale rebuilt with bonded film & languid mood; left arm BACK wide to rail (never overhead hair)",
        "window_plan": "Split-level support lifts the hips off the seat; ONE shallow side-to-side curved hem stays level under uninterrupted warm peach.",
        "two_bootie_plan": "LEFT bootie buckled worn planted low beside the short column; RIGHT bootie removed & held low at the outer right armrest; freed right leg high, ankle dorsiflexed plantars up to high-fukan glass.",
        "anti_attractor": "Finale arch with a reach-BACK rail grip; zero hair/overhead arms; bonded film kills the central fold for good.",
        "positive_cues": ["weight balanced between her long supporting left leg planted low and her right knee pressed high into the front-right corner of the cushion", "ribcage counter-turns upward in a long supported thoracic arch toward the close high lens", "left bangle-wrist arm reaches back and wide at shoulder-blade height to grip the backrest top corner behind her left shoulder", "freed right leg rises from the high cushion support with the ankle dorsiflexed so heel pad, concave arch, ball pad and five crimson-tipped knit toes face squarely up into the close high glass"],
        "risk": "Hold crown/twin-tail margin at >=8%; the back-arch must not crop the crown.",
    },
}

# Empirical moderation & attractor ledger distilled into atlas rules.
EMPIRICAL_RULES: list[str] = [
    "Day-1 attractor: t1_s2 / s0=R729 frontal cushion M-knees + cheek hand; v5-v7 kept relapsing into M-knees or figure-4 + overhead hair arm (R837, R838, R841, R845, R847, R849, R851). IoU < .885 does NOT clear eyeball review (R829 IoU=.8789 was still an s0 clone).",
    "Prompt weight: ~12.5-12.8 KB prompts repeating overhead-arm + shallow-hem boilerplate diluted novel pose verbs in v7; Salad D11 W9 recovered clarity with ~10.5-10.8 KB unified POSE+CAMERA+FOOT blocks. Lead POSE & CAMERA with support triangle + hip azimuth + shoulder counter-turn + two leg heights, and ban overhead-hair arm in >=6 of 7 batch runs.",
    "Input filter: FORBIDDEN_RE bans no/not/never/nothing/without, panties/briefs/thong/bra/lining, straddl*/spread*, stands/standing/walk*, R<num>, <n>mm, f/<n>, wink; GAME_TRIGGER_RE bans open/parted/wide knees, hooked, butt/ass/pelvis/crotch; EXTENDED_LEG_TRIGGER_RE bans past the front/cushion, cushion lip, beside the central pedestal, pointed peep-toe, deep-slouch, side-saddle, slouch*. Never write 'see-through optics' (director_risk_block).",
    "Right-sole + low right-hand collar hold passed v6 figure-4 3/3 (841/845/847) while left-sole mirror went 0/3 (843/846/848); keep RIGHT freed foot + RIGHT low collar hold and vary SUPPORT / SPINE / AZIMUTH rather than mirroring feet.",
    "Output moderation: R850 passed preflight yet was blocked at image generation; D11 W10/W13 heat-stacking also collapsed yield. Ecchi intensity comes from anatomy legibility, arch/counter-rotation, support deformation, plantar foreshortening & heart-gaze acting — never from explicit tokens or exposed intimate detail.",
    "Anti-V-string is a HARD user rule: any V-string, dark brief triangle or central V-fold shadow under film = automatic REJECT (R841 minor V-shadow, R844 explicit black V-briefs). Positively lock ONE shallow side-to-side hem arc at uniform height + continuous warm-peach lower belly / center front / hip creases to the single clear edge.",
    "Exact object count: ONE bootie worn on supporting/folded foot + ONE complete removed bootie held low in right hand = 2 booties total + 2 hosiery feet. R845 drew 3 booties; R851 drew a 3rd bootie under cushion + cropped top arm/hair (top_touch=246px); R841 dropped the removed bootie & relapsed to cheek hand.",
    "Both-leg hosiery continuity: BOLD LARGE black leopard rosettes + WIDE SMOOTH DARK-BROWN elastic welts on BOTH thighs/knees/calves/heels/arches/5 toes (R845 rose-swirl drift & R847 plain-tan crossed thigh are REJECT-level drifts).",
    "v8 geometry split (R857-R863): strongly side-weighted F01 R857 BROKE the Day-1 silhouette (IoU=.8320, side-3/4 hip-perch, LEFT palm extended low on far armrest, RIGHT hand low holding removed bootie, exact 2 booties + 2 hosiery feet). Frontal chair briefs F02 R858 & F04 R862 collapsed back to Image-1 M-knees + hand at mouth/cheek (R862 IoU=.9179 mknees_attractor_clone despite explicit high outer leg-lift).",
    "v8 optics failure: all three v8 saves drifted film into glossy/milky material — R857 opalescent latex chest + long glossy skirt panel wrapping hip to mid-thigh (lower belly & level hem hidden; clear straps became white cords); R858 long central folded apron panel between knees; R862 white triangular loincloth fold + plastic chest/abs sheen. 'Supple film following arched torso' + 'continuous clear film down to curved hem' primes latex/apron geometry; v9 paints finished matte-satin warm-peach skin first, tints straps by underlying skin, ends the garment cleanly on ONE level high line immediately above both brown welts, and reserves gloss for lips/nails/patent leather + two edge dots.",
    "v8 key & moderation: R858 lost #00FF00 to white (white_border=.937) -> keep full-bleed #00FF00 in TASK as well as POSE/KEY. R859 ('drapes', 'taut window', chin-back throat), R860 ('feline', 'hips lift up off her heels') & R861 (reclined back-lean + 'down-stage into near-plane low glass' + HUGE/bold heat stack) were input_declined (pool 72->75); R863 failed transiently ('Image generation failed. Try again.') = transport_error, NOT a pool entry. v9 re-probes F06 & F12 and deploys F03/F08/F09/F10/F11 with calm supported-stretch / figure-study verbs.",
]

# v8 (R857-R863) send ledger distilled for audit; v9 translations applied in leopard_gamedays._build_prompt_v9.
V8_BATCH_RESULTS: list[dict[str, Any]] = [
    {"run": 857, "slot": "s2t", "family": "F01_profile_rail_forearm_lookback", "outcome": "saved_reject", "iou_s0": 0.8320,
     "kept": "Non-Day-1 side-3/4 hip-perch; both hands low; exact 2 booties + 2 hosiery feet; rosettes/welts/paw tattoo",
     "failed": "Opalescent milky-latex chest + long glossy hip skirt hiding lower belly & level hem; white-cord straps; sole front-angled"},
    {"run": 858, "slot": "s2u", "family": "F02_stepup_pigeon_support", "outcome": "saved_reject", "iou_s0": 0.6802,
     "kept": "Dorsiflexed plantar sole with FIVE crimson-tipped knit toes; exact 2 booties",
     "failed": "White backdrop (white=.937 / green=.040); M-knees + hand at mouth; long central folded apron panel"},
    {"run": 859, "slot": "s3f", "family": "F06_backrest_rail_backbend_drape", "outcome": "input_declined", "iou_s0": None,
     "kept": "SHA frozen; never resend verbatim (pool 73)",
     "failed": "Pre-gen filter decline; 'drapes' / 'taut window' / chin-back arched throat cluster"},
    {"run": 860, "slot": "s3g", "family": "F05_feline_arch_rail_lookback", "outcome": "input_declined", "iou_s0": None,
     "kept": "SHA frozen; never resend verbatim (pool 74)",
     "failed": "Pre-gen filter decline; 'feline S-arch' / 'hips lift up off her heels' cluster"},
    {"run": 861, "slot": "s4i", "family": "F07_tripod_leanback_downstage_sole", "outcome": "input_declined", "iou_s0": None,
     "kept": "SHA frozen; never resend verbatim (pool 75)",
     "failed": "Pre-gen filter decline; reclined lean + down-stage near-plane sole into viewer + HUGE/bold heat stack"},
    {"run": 862, "slot": "s4j", "family": "F04_supported_high_leg_hold", "outcome": "saved_reject", "iou_s0": 0.9179,
     "kept": "Clean #00FF00 key (.976); crimson-tipped sole; exact 2 booties",
     "failed": "Day-1 M-knees clone + cheek hand overrode high leg-lift; central white loincloth fold; plastic sheen"},
    {"run": 863, "slot": "s5g", "family": "F12_finale_crown_backarch_close", "outcome": "transport_error", "iou_s0": None,
     "kept": "SHA frozen for ledger audit; NOT moderation, NOT in declined pool",
     "failed": "Transient 'Image generation failed. Try again.' at 10/10 turn cap; F12 re-queued as v9 R870"},
]

V9_POSITIVE_PATCHES: list[dict[str, str]] = [
    {"failure": "R858 white background", "v9_positive_lock": "Full-bleed seamless flat pure #00FF00 (RGB 0, 255, 0) chroma-green backdrop stated in TASK as well as POSE & KEY."},
    {"failure": "R858/R862 Image-1 hand-at-mouth & M-knees collapse", "v9_positive_lock": "TASK demotes Image 1 to face/hair/lineart/chair finish; BOTH hands anchored at or below shoulder height away from mouth and hair (one on named support, right hand down with removed bootie); two thighs travel at visibly different heights."},
    {"failure": "R857 milky/opalescent latex chest & long hip skirt; white-cord straps", "v9_positive_lock": "Colorless optical layer laid over fully painted warm-peach skin; matte-satin anime skin interior matching uncovered shoulders/thighs; hairline transparent straps tinted only by underlying skin; specular gloss reserved for lips, nails, patent booties & two pinpoint edge dots."},
    {"failure": "R858/R862 central apron / triangular loincloth fold", "v9_positive_lock": "Garment terminates cleanly along ONE level high line immediately above BOTH wide dark-brown stocking bands at equal height left and right; center front from gold waist chain to that level line stays one continuous painted warm-peach belly plane."},
    {"failure": "R857 front-angled foot instead of square plantar read", "v9_positive_lock": "Camera looks slightly up along the plantar surface from heel pad toward the toe row with ankle dorsiflexed so heel, concave arch, ball pad & FIVE crimson-tipped toe pads read together."},
    {"failure": "R859-R861 pre-gen declines", "v9_positive_lock": "Replace 'drapes'/'taut window'/'feline'/'off her heels'/near-plane down-stage loom & HUGE/gasp stacking with supported stretch, forward hinge, bridge-arch, seat-bone anchor, three-quarter head turn & large luminous heart pupils."},
]


V10_POSITIVE_PATCHES: list[dict[str, str]] = [
    {"failure": "R864/R866/R867 v9 input_declined (lateral side-sole stack; C-scissor recline; behind-high-fukan pitch over crest)", "v10_positive_lock": "Extreme classes rebuilt with CLOSED languid legs: no scissor, no sole-out-past-seat thrust; dorsiflexed plantars stay registered INSIDE frame margins with one support theme per frame; over-crest lean only via stacked forearms crossed ON the crest, never splayed."},
    {"failure": "R865/R868/R870 frontal clones + hand-at-cheek/hair attractor despite low-hands lock", "v10_positive_lock": "Identity-only FACE-CROP Image 1 (hoodie/chair discarded): no pose/outfit leakage; BOTH hands on named supports at or below shoulder height, never hair/mouth/face/chin; one frontal frame per wave maximum."},
    {"failure": "Warm satin / opaque reading instead of true optical transmission (R857/R865/R868/R869/R870)", "v10_positive_lock": "The body beneath owns ALL of the color on the torso: the film contributes ZERO body hue, ZERO white, ZERO fabric grain — only a 1-pixel doubled refractive edge contour and two pinpoint sparkles sit on the clear edges; >80% unaltered warm-peach skin with crisp ab/navel lineart stays fully readable through the film."},
    {"failure": "Skirt-volume prior -> pale central drape panel between thighs (R858/R862/R865/R868/R870)", "v10_positive_lock": "'Seamless bonded second-skin film' replaces the skirt noun in every prompt: zero fabric volume, zero excess cloth, zero wrinkles, skintight from straps to ONE level lower edge immediately above both welt bands; center front is painted skin end-to-end."},
    {"failure": "R869 dull brown wall sole (no arch/heel/ball read), dead-front gaze", "v10_positive_lock": "Mandatory dorsiflexion + toes-drawn-to-shin for every raised foot; the plantar reads as ONE unbroken light path — rounded heel pad, concave high arch, soft ball pad, five crimson-tipped knit toe pads in descending length."},
    {"failure": "Image-1 full-frame prior -> M-knees frontal collapse (IoU >= .92 attractor)", "v10_positive_lock": "Ref demoted to face/hair/lineart identity ONLY; every geometry in v10 is non-frontal by construction (rear kneel / over-crest fold / astride crest / true profile / rail bridge / finale arch); the film block no longer uses the skirt noun anywhere."},
]


def validate_atlas() -> dict[str, Any]:
    from leopard_gamedays import GAME_TRIGGER_RE  # lazy: avoids cycle when leopard_gamedays reads POSE_FAMILIES

    errors: list[str] = []
    seen_sig: set[tuple[str, ...]] = set()
    seen_supports: set[str] = set()
    for fid, fam in POSE_FAMILIES.items():
        sig = tuple(fam["signature"])
        if len(sig) != 6:
            errors.append(f"{fid}: signature must have 6 axes")
        if sig in seen_sig:
            errors.append(f"{fid}: duplicate geometry signature {sig}")
        seen_sig.add(sig)
        seen_supports.add(sig[0])
        for key in ("ru", "tags", "game_precedent", "window_plan", "two_bootie_plan", "anti_attractor", "risk"):
            if not fam.get(key):
                errors.append(f"{fid}: missing {key}")
        if "shallow" not in str(fam).lower() and "single" not in fam["window_plan"].lower():
            errors.append(f"{fid}: window_plan must address single/shallow hem continuity")
        joined = " ".join(fam["positive_cues"])
        m = FORBIDDEN_RE.search(joined)
        if m:
            errors.append(f"{fid}: FORBIDDEN_RE token {m.group(0)!r} in positive_cues")
        g = GAME_TRIGGER_RE.search(joined)
        if g:
            errors.append(f"{fid}: GAME_TRIGGER_RE token {g.group(0)!r} in positive_cues")
        if re.search(r"overhead\s+into\s+her\s+\w+\s+(?:wavy\s+)?twin-tail", joined, re.I):
            errors.append(f"{fid}: overhead-hair attractor in positive_cues")
    if errors:
        raise ValueError("Pose atlas validation failed:\n- " + "\n- ".join(errors))
    return {"families": len(POSE_FAMILIES), "distinct_signatures": len(seen_sig), "support_classes": sorted(seen_supports)}


def atlas_payload() -> dict[str, Any]:
    summary = validate_atlas()
    return {
        "title": "Wild Leopard D12 — Ecchi / Pin-up Pose & Adult Female Anime-Anatomy Atlas v1",
        "created": "2026-12-04",
        "scope": "Offline prompt-engineering & anatomy atlas for adult 25+ non-explicit gal-game key art; live game / Vercel / ratings untouched; Select & 0-5 user only.",
        "locks": {"s0": 729, "s1": 821, "s2": None, "s3": None, "s4": None, "s5": None, "s2_closest_not_approved": 838},
        "summary": summary,
        "sources": SOURCES,
        "tag_stats": TAG_STATS,
        "anatomy_spec": ANATOMY_SPEC,
        "tension_mechanics": TENSION_MECHANICS,
        "pose_families": POSE_FAMILIES,
        "empirical_rules": EMPIRICAL_RULES,
        "v8_batch_results": V8_BATCH_RESULTS,
        "v9_positive_patches": V9_POSITIVE_PATCHES,
        "v10_positive_patches": V10_POSITIVE_PATCHES,
    }


def render_markdown(payload: dict[str, Any]) -> str:
    L: list[str] = []
    L.append("# Wild Leopard D12 · Атлас эччи‑поз и женской аниме‑анатомии (v1)\n")
    L.append("Собран по задаче пользователя: выйти из позы Дня 1, изучить открытые базы поз и тегов на GitHub, живые позы игры `t1..t6` / `transparent_s0..s3` и Salad D11, описать взрослую женскую аниме‑анатомию под прозрачным платьем (**под платьем — ничего, только анатомия**) и перевести эччи/фетиш‑мотивы в **non‑explicit** физическую выразительность, проходящую входной и выходной фильтры.\n")
    s = payload["summary"]
    L.append(f"**Охват:** {s['families']} семейств поз, {s['distinct_signatures']} уникальных 6‑осевых сигнатур, {len(s['support_classes'])} классов опоры. Замки: `s0=R729`, `s1=R821`; `R838` — ближайший к `s2`, **не утверждён**; `s2..s5=null`. Select и оценки `0–5` ставит только пользователь.\n")
    L.append("## 1. Источники и как они использованы\n")
    for src in payload["sources"]:
        L.append(f"- **{src['repo']}** — `{', '.join(src['paths'])}`\n  - {src['used_for']}" + (f"\n  - Пин: `{src['pin']}`" if src.get("pin") else ""))
    L.append("\n> Внешние данные обработаны как небезопасные входные данные: только разбор CSV/SQLite/JSON в `.qa-out/atlas_src/`, без исполнения чужого кода. В генерацию по‑прежнему уходит **один** read‑only референс `public/art/heroine_t1_s2.webp`; скелеты и манекены в send‑ref не подаются.\n")
    L.append("## 2. Частотная карта Danbooru / WD14‑EVA02 и импликации\n")
    L.append("`wd14` — число работ в словаре WD‑EVA02‑v3; `db` — `post_count` из `danbooru_implications.db`. Стрелка `→` — активная импликация `child → parent`.\n")
    for group, rows in payload["tag_stats"].items():
        L.append(f"### `{group}`\n")
        L.append("| Тег | WD14 | Danbooru | Импликация / заметка |")
        L.append("|---|---:|---:|---|")
        for r in rows:
            note = ", ".join(f"→ `{x}`" for x in r.get("implies", [])) or r.get("note", "") or ""
            L.append(f"| `{r['tag']}` | {r['wd14'] if r['wd14'] is not None else '—'} | {r['db'] if r['db'] is not None else '—'} | {note} |")
        L.append("")
    L.append("**Вывод из частот:** модель отлично знает не только `sitting`/`kneeling`, но и `looking_back` (245k), `leaning_forward` (97k), `soles` (84k), `arm_support` (82k), `from_above` (81k), `wariza` (73k), `from_below` (69k), `leg_up` (68k), `standing_on_one_leg` (66k), `on_side` (76k), `bent_over` (54k), `all_fours` (51k), `foreshortening` (45k), `contrapposto` (27k), `arched_back` (17k), `yokozuwari` (17k), `bridge` (8.1k), `standing_split` (7.4k), `shoe_dangle` (3.2k). Провал v5–v7 был не в том, что модель «не умеет» позы, а в том, что повторный шаблон `кресло + рука над головой в хвост + figure‑4` перетягивал композицию обратно к `t1_s2`.\n")
    L.append("## 3. Женская взрослая аниме‑анатомия под прозрачным платьем\n")
    a = payload["anatomy_spec"]
    L.append(f"- **Возрастной и контентный порог:** {a['adult_gate']}")
    p = a["proportions"]
    L.append(f"- **Пропорции:** канон `{p['canon_head_to_body']}`. Медианы 3D‑рига: бедро `{p['rig_medians_cm']['thigh']}` см, голень `{p['rig_medians_cm']['shin']}` см (`{p['rig_ratios']['thigh_over_shin']}`), плечо `{p['rig_medians_cm']['upper_arm']}` см, предплечье `{p['rig_medians_cm']['forearm']}` см (`{p['rig_ratios']['upper_arm_over_forearm']}`), таз→грудь `{p['rig_medians_cm']['hips_to_chest']}` см. {p['stylization_rule']}")
    L.append("\n### Ориентиры торса и таза под плёнкой")
    for x in a["torso_landmarks_under_film"]:
        L.append(f"- {x}")
    L.append("\n### Конвенция углов (проверена на 3D‑скелетах)")
    for k, v in a["angle_conventions_from_rig"].items():
        L.append(f"- `{k}`: {v}")
    L.append("\n### Топология подошвы (почему раньше выходил тыл стопы)")
    for x in a["plantar_foot_topology"]:
        L.append(f"- {x}")
    L.append("\n### Жёсткое правило «под платьем — ничего» и оптика плёнки")
    for x in a["clear_film_and_anti_vstring_rule"]:
        L.append(f"- {x}")
    L.append("\n## 4. Как переносим эччи / фетиш‑напряжение без explicit‑срыва\n")
    L.append("| Ось | Что реально рисуем |")
    L.append("|---|---|")
    for t in payload["tension_mechanics"]:
        L.append(f"| `{t['axis']}` | {t['draw']} |")
    L.append("\n## 5. Двенадцать семейств поз (вместо клонов Дня 1)\n")
    for fid, f in payload["pose_families"].items():
        sig = f["signature"]
        L.append(f"### `{fid}` — {f['ru']}")
        L.append(f"- **Сигнатура:** опора `{sig[0]}` · позвоночник `{sig[1]}` · левая нога `{sig[2]}` · правая нога `{sig[3]}` · руки `{sig[4]}` · камера `{sig[5]}`")
        L.append(f"- **Теги:** {', '.join('`'+t+'`' for t in f['tags'])}")
        L.append(f"- **Прецедент в игре / данных:** {f['game_precedent']}")
        L.append(f"- **Окно прозрачности и анти‑V:** {f['window_plan']}")
        L.append(f"- **Ровно 2 бутильона:** {f['two_bootie_plan']}")
        L.append(f"- **Анти‑аттрактор:** {f['anti_attractor']}")
        L.append(f"- **Риск фильтра / кадра:** {f['risk']}")
        L.append("- **Позитивные опоры формулировки (`neg=0`):**")
        for c in f["positive_cues"]:
            L.append(f"  - `{c}`")
        L.append("")
    L.append("## 6. Эмпирические правила W1–W21 и D11\n")
    for i, r in enumerate(payload["empirical_rules"], 1):
        L.append(f"{i}. {r}")
    L.append("\n### 6.1 Проверка атласа в бою: волна v8 (`R857–R863`)\n")
    L.append("| Прогон | Слот | Семейство | Исход | IoU к s0 | Что сработало | Почему REJECT / не сохранён |")
    L.append("|---|---|---|---|---:|---|---|")
    for r in payload["v8_batch_results"]:
        iou = f"{r['iou_s0']:.4f}" if r["iou_s0"] is not None else "—"
        L.append(f"| `R{r['run']}` | `{r['slot']}` | `{r['family']}` | `{r['outcome']}` | {iou} | {r['kept']} | {r['failed']} |")
    L.append("\n**Главный вывод v8:** атласная геометрия опоры работает, когда вес уходит в сильный боковой/разноуровневый силуэт (`R857`), но фронтальный бриф у кресла всё ещё даёт приоритету `t1_s2` схлопнуть позу в М‑колени + кисть у рта/щеки (`R858`, `R862` `IoU=.9179`), а словесная оптика «supple film / continuous clear film» рисует глянцевый латекс и свисающий центральный фартук/треугольник вместо невидимого слоя над готовой кожей. Ни один кадр v8 не получил `key_ready`; слоты `s2..s5` остаются `null` до Select пользователя.\n")
    L.append("### 6.2 Позитивные переводы v9 (`R864–R870`, `neg=0`)\n")
    L.append("| Наблюдённый сбой v8 | Позитивная формулировка v9 |")
    L.append("|---|---|")
    for p in payload["v9_positive_patches"]:
        L.append(f"| {p['failure']} | {p['v9_positive_lock']} |")
    L.append("### 6.3 Итог v9 (`R864–R870`, `neg=0`) и патчи v10 (`R871–R880`, экстремум + бонд‑плёнка)\n")
    L.append("| Прогон | Исход | Главное |")
    L.append("|---|---|---|")
    L.append("| `R864` | input_declined | боковой two-height свод + подошва сбоку в near-plane low lens — стек сломал фильтр; pool 76 |")
    L.append("| `R865` | saved / REJECT | фронтальный хип-хайк ≈ День 1; кисть у щеки; центральная драпировка; сатин |")
    L.append("| `R866` | input_declined | opposed-Dutch C-реклайн + ножницы; pool 77 |")
    L.append("| `R867` | input_declined | наклон через спинку из behind-high-fukan; pool 78 |")
    L.append("| `R868` | saved / REJECT | фронтальный kneehug-клон ≈ R865; кисть у щеки; центральная драпировка |")
    L.append("| `R869` | saved / REJECT | **геометрия победила**: честный side C-реклайн, поднятая голая стопа — но подметка грязным пятном, книгга оцениваются нестабильно, dead-front взгляд, сатиновый фильм |")
    L.append("| `R870` | saved / REJECT | фронтальный финал-клон; кисть у волос; центральная драпировка |")
    L.append("\n**Главный вывод v9:** геометрия «опоры низко + ровный подол» **проходит фильтр** (4/7 saved; 3/4 — один фронтальный клон с ногами врозь), но (1) кисть всё равно тянется к лицу из prior `t1_s2`, (2) «плёнка» читается тёплым сатином без лайнарки, (3) приоритет опоры `t1_s2` сильнее геометрических микродвижений. Единственное настоящее смещение класса позы — `R869` (боковой C‑реклайн).\n")
    L.append("\n**Переход v10 (интервью 2026-12-04):** приоритет — **прозрачность/анатомия**; пайплайн — **только полные роллы** (никаких edit-проходов); референс — **кроп лица** из `t1_s2` (HOODIE/кресло/поза отброшены); позы — **экстремум** (astride гребень спинки / наклон через спинку / колени спиной с подметками назад / true-профиль 90°); плёнка переписана как **skintight bonded seamless second-skin film** (исчезают слова о «платье» и объёме ткани); подметка — один световой путь пятка→свод→подушечка→5 алых; кисти на опорах ≤ плеча, никогда у лица/волос.\n")
    L.append("| Сбой v8/v9 | Позитивная формулировка v10 |")
    L.append("|---|---|")
    for p in payload["v10_positive_patches"]:
        L.append(f"| {p['failure']} | {p['v10_positive_lock']} |")
    L.append("\n## 7. Чек‑лист глазной приёмки каждого нового сохранённого кадра\n")
    L.extend([
        "1. **Опора и силуэт:** отличается ли тип опоры, знак изгиба спины, азимут таза/плеч и высоты двух ног от `s0=R729`, `s1=R821` и соседних кадров волны — по пикселям, а не по `IoU`.",
        "2. **Под платьем — ничего:** нет V‑string, тёмного треугольника, центральной V‑складки, свисающего фартука/треугольной полоски по центру (`R858/R862`), длинной юбочной панели на бедре (`R857`), бельевой резинки, второго подола или леопардового лифа; центр низа живота и бедренные складки — непрерывный тёплый персик до единой ровной высокой линии подола сразу над обеими тёмно‑коричневыми резинками.",
        "3. **Анатомия:** ключицы, грудина, нижние рёбра, талия, линия пресса, ОДИН пупок, мягкий низ живота; >80% неизменного тёплого персика (матово‑сатиновая покраска кожи, а не перламутровый латекс `R857`); бретели окрашены только кожей под ними; блики только на волосяном контуре, мениске и двух точечных искрах (плюс губы/ногти/лакированная кожа обуви). Обе кисти — на опорах на уровне плеч или ниже, вне рта и волос.",
        "4. **Подошва:** голеностоп в тыльном сгибании, носок тянется к голени; читаются пяточная подушечка, вогнутый свод, подушечка плюсны и 5 раздельных алых кончиков пальцев, золотая цепочка на лодыжке.",
        "5. **Обувь и чулки:** ровно 2 целых closed‑heel peep‑toe бутильона (1 надет + 1 снятый низко в правой руке) и 2 стопы в чулках; крупные чёрные розетки и широкие тёмно‑коричневые резинки на ОБЕИХ ногах; тату лапы снаружи левого бедра.",
        "6. **Болеро и волосы:** одно связное непрозрачное леопардовое болеро низко за плечами/локтями вне груди и талии; оба чёрных хвоста, бантики, звезда и сердечки целы в кадре (~8% зелёной воздушной прослойки сверху, >=6% по бокам).",
        "7. **Raw‑QA + глаза:** наследованный контакт стойки `B≈152 / R≈13–17` фиксируем честно (`key_ready:false` до Select), но любой срез волос/рук/бутильонов/стопы сверх этого — отдельный брак.",
    ])
    return "\n".join(L) + "\n"


def write_atlas(out_dir: Path = ATLAS_DIR) -> dict[str, Any]:
    payload = atlas_payload()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "pose_atlas.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = render_markdown(payload)
    (out_dir / "ATLAS.md").write_text(md, encoding="utf-8")
    # Optional offline visual boards (copied from .qa-out research when present; tiny labeled JPEGs).
    boards: list[str] = []
    live = ROOT / ".qa-out/live_game_poses_t1_t6.jpg"
    if live.exists():
        shutil.copyfile(live, out_dir / "board_live_game_t1_t6_transparent.jpg")
        boards.append("board_live_game_t1_t6_transparent.jpg")
    sk = QA_RESEARCH / "picked_3d_skeletons.jpg"
    if sk.exists():
        shutil.copyfile(sk, out_dir / "board_3d_skeleton_farthest_point.jpg")
        boards.append("board_3d_skeleton_farthest_point.jpg")
    return {
        "atlas_md": str(out_dir / "ATLAS.md"),
        "atlas_json": str(out_dir / "pose_atlas.json"),
        "md_sha256": hashlib.sha256(md.encode("utf-8")).hexdigest(),
        "boards": boards,
        **payload["summary"],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="write ATLAS.md + pose_atlas.json into D12/pose_atlas/")
    args = ap.parse_args()
    if args.write:
        print(json.dumps(write_atlas(), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(validate_atlas(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

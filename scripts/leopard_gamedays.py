"""Wild Leopard Wave 21 (`R814–R823`): in-game days t1..t6 + Salad D11 spirit, s1..s5 (2 runs/stage).

User direction (2026-12-04): "возьми посмотри все дни в игре все позы. И как бы мы продолжаем в таком же духе. С s0 по s5".

Read-only game survey (`public/art/heroine_t1..t6`, `heroine_transparent_s0..s3`, `src/domain/subGoals.ts`,
approved `day11_salad_gyaru/approved_s0_s1_s2_s3_s4_s5.jpg`):
  - ONE continuous stream window per day: default single-call 848x1264 model, same illustrator hand,
    close body-scaled chair (subject ~.50-.62; pedestal sinks behind `fg_desk_t1`, NO whole-disc pull-back);
  - ladder moves POSE + CAMERA + BOLDNESS once the costume is set (subGoals.ts Day 5 note):
      s0 = R729 frontal cushion M-knees baseline (locked, offline pixels);
      s1 = side tall-kneel / side-sit S-curve + overhead arm (t4_s1, t3_s0, Salad s1 R488);
      s2 = deep slouch / diagonal armrest recline + arm hooked over backrest corner (t2_s3, Salad s2 R484);
      s3 = rear-3/4 cushion kneel lookback over shoulder (t5_s2/s3, transparent_s3, Salad s3 R503);
      s4 = closer front-corner arched peep-toe toward low lens OR forward cushion-kneel lean
           (t2_s4, t3_s2, t6_s3, transparent_s2, Salad s4 R542);
      s5 = closer finale squared to lens, bolero eased lower behind elbows, peak heart-gaze
           (t4_s2, Day-5 finale, Salad s5 R533) — adult non-explicit throughout.
  - Wild Leopard s0 costume stays CONSTANT s0..s5: warm clear silicone slip (>80% warm-peach transmission,
    visible ribs/waist/ONE navel, continuous warm-peach sternum-to-hem = nothing under dress, no V-fold),
    connected camel bold-leopard 3/4 bolero behind upper arms off chest, bold camel hosiery + wide dark-brown
    welts + outer-left paw, small hoops + tiny-heart choker + fine chains + one-wrist bangles, and BOTH
    solid-black peep-toe platform ankle booties kept ON (closed heel counter, solid black vamp, buckled ankle
    collar over hosiery, leopard knit over all five crimson-tipped toes, slim gold ankle chain).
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
from leopard_canon import CANON_REF, D12, FORBIDDEN_RE, ROOT, PROMPT_DIR

GAME_TRIGGER_RE = re.compile(
    r"\b(?:open|parted|wide)\s+knees|knees\s+(?:open|parted)|hooked\b|straddl\w*|spread\w*|"
    r"\b(?:butt|ass|pelvis|crotch|thong|panties|bra)\b",
    re.I,
)


@dataclass(frozen=True)
class GameDaySpec:
    run_id: int
    stage: str
    variant: str
    heat_step: int
    game_echo: str
    slug: str
    view: str
    pose_sentences: str
    expression: str
    foot_action: str = ""  # v5+: explicit bootie unbuckle / slip-off / held-shoe state (both booties stay in frame)
    atlas_family: str = ""  # v8+: scripts/leopard_pose_atlas.py POSE_FAMILIES key (unique per batch)


WAVE21_SPECS: list[GameDaySpec] = [
    GameDaySpec(
        814, "s1", "a", 1, "t4_s1 + t3_s0 + Salad s1 R488", "gd_side_tallkneel_overhead_s", "low_frontal_dutch10",
        "full-length theatrical low-frontal ten-degree Dutch tall-kneel S-curve on the black padded seat cushion of her body-scaled streamer chair, framed close from crown and both flying twin-tails to BOTH complete black peep-toe platform booties inside flat green margins with at least 7% green below the lowest shoe. "
        "Miya kneels tall three-quarter toward viewer-right on the dented cushion with her hips settled boldly to her left and her ribcage lifted in a long S-line; both shins fold straight back beneath her on the cushion so exactly ONE pair of complete solid-black peep-toe platform booties stays visible together under her folded bold-leopard calves at lower-left. "
        "Her LEFT arm sweeps high overhead with five black-nailed fingers lifting her left wavy twin-tail at the crown and opening her shoulder line, while her right bangle-wrist palm presses a soft dent into the right T-armrest pad. "
        "She turns her clear deep-V ribcage, fine waist chain and single navel toward the stream lens over continuous warm-peach shading from sternum to hem.",
        "BOTH eyes WIDE OPEN under half-lowered long curled lashes, large luminous pink heart-shaped pupils locked up into the lens with concentric heart catchlights and softly knitted inner brows. "
        "Plump high-gloss gradient lips part in a playful laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    GameDaySpec(
        815, "s1", "b", 1, "t3_s0 side-sit + t4_s1 overhead + Salad s1 R488", "gd_sidesit_overhead_ponytail", "front_left_close",
        "full-length close three-quarter side-sit S-curve on her body-scaled black streamer chair from just above eye level, framed from crown to BOTH complete black peep-toe platform booties with at least 7% flat green around hair, hands and both shoes. "
        "Miya sits across the dented cushion with both plush thighs angled together toward viewer-left and knees near cushion height, then spirals her narrow waist and open collarbones back square to the stream camera. "
        "Her left bootie rests whole on the front-left cushion lip while her right calf angles lower beside the central pedestal onto a pointed right peep-toe on a high natural arch showing its side buckle and gold ankle chain. "
        "Her RIGHT arm arcs gracefully overhead to gather her right ponytail base while her left bangle-wrist forearm drapes along the left T-armrest pad. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem.",
        "BOTH eyes WIDE OPEN yet sensually half-lidded beneath soft winged gyaru liner, large pink heart pupils sliding up into the lens over bright hatched crimson blush. "
        "Plump glossy lips curve into a slow teasing smile with the lower lip softly caught and pink tongue tip peeking",
    ),
    GameDaySpec(
        816, "s2", "a", 2, "t2_s3 + Salad s2 R484 deep slouch", "gd_low_aori_deepslouch_backrest_hook", "low_aori_dutch10",
        "full-length low-angle aori ten-degree Dutch deep-slouch composition in her body-scaled black streamer chair, framed close from crown to BOTH complete black peep-toe platform booties inside green margins with at least 7% green below the lowest shoe. "
        "Miya slouches low against the flexing black mesh backrest with her hips near the front cushion lip and her ribcage twisted three-quarter toward the low stream lens while both long bold-leopard legs sweep diagonally across the lower frame: her LEFT leg extends long down-right to her complete left black platform bootie well inside the lower-right green field while her RIGHT leg crosses lazily over it with the complete right bootie heel resting on the front cushion lip and five crimson-tipped hosiery toes angled toward the lens. "
        "Her LEFT arm hooks back over the backrest top corner with five relaxed black-nailed fingers draped down its edge; her right bangle-wrist fingertips lift one fine gold collarbone chain clear of her clear deep-V above her narrow waist, single navel and fine waist chain. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem.",
        "Chin dipped, BOTH eyes WIDE OPEN and heavy-lidded upward through extremely long lashes, large pink heart pupils bright inside lavender-violet irises with knitted inner brows and champagne sparkle. "
        "Plump high-gloss lips part in a flushed teasing grin with curled tongue tip and a tiny sliver of upper teeth",
    ),
    GameDaySpec(
        817, "s2", "b", 2, "Salad s2 asymmetric deep slouch + t2_s3 / t3_s0 diagonal leg sweep", "gd_diag_armrest_prop_long_anklecross", "high_fukan18_front_right",
        "full-length close fifteen-degree high-fukan asymmetric deep-slouch across the dented cushion of her body-scaled black streamer chair from above front-right on a pure #00FF00 (RGB 0, 255, 0) chroma-green field, crown about 9% below the top edge and BOTH complete solid-black peep-toe platform bootie soles about 9% above the bottom edge with at least 7% flat #00FF00 green at left and right. "
        "Miya drops her hips low near the front-right cushion corner and twists her narrow waist and open collarbones up into the high lens while her legs form ONE bold asymmetric diagonal rather than two raised knees: her LEFT bold-leopard leg stretches long down-right past the front cushion edge to her complete left closed-heel black bootie resting whole inside lower-right green, while her RIGHT leg folds across the cushion with the complete right closed-heel black bootie heel resting on the front-left cushion lip, knee angled outward at armrest height and five crimson-tipped hosiery toes turned up toward the high lens. "
        "Her LEFT elbow rests back over the backrest top corner with five black-nailed fingers draped down its outer edge; her RIGHT bangle-wrist arm arcs high to gather her right wavy twin-tail above temple height, keeping both hands away from her lips and lap center. "
        "She lifts her clear deep-V ribcage, soft underarm line, narrow waist, ONE navel and fine gold waist chain toward the lens while the single unlined clear layer lies flat and smooth across her lower belly to a clean curved upper-thigh hem over continuous warm-peach shading from sternum to hem.",
        "Chin lifted toward the high lens, BOTH eyes WIDE OPEN and heavily lidded upward through long curled lashes, large luminous pink heart pupils with concentric heart catchlights, softly knitted inner brows and shimmering lower waterline above rich hatched crimson blush down cheeks, nose and throat. "
        "Plump high-gloss lips part in a flushed teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    GameDaySpec(
        818, "s3", "a", 3, "t5_s2 + transparent_s3 + Salad s3 R503 lookback", "gd_rear34_cushion_kneel_lookback", "rear34_low_dutch",
        "full-length rear-three-quarter low-Dutch cushion-kneel lookback on her body-scaled black streamer chair against flat pure #00FF00 (RGB 0, 255, 0) chroma green edge to edge, crown about 9% below the top edge and BOTH complete solid-black peep-toe platform booties folded on the cushion ending about 9% above the bottom edge with at least 7% flat #00FF00 green at left and right. "
        "Miya kneels turned three-quarter away from the lens on the deeply dented cushion with her hips settled back over her folded heels and her LEFT elbow propped firmly on the backrest top corner while her left five-fingered hand lifts her left wavy twin-tail high above her turned cheek; her right bangle-wrist palm presses a soft dent into the right T-armrest pad beside her hip. "
        "Her spine draws a long supple non-explicit S-arch from open shoulder blades down to a narrow dipped waist, clearly showing the clear dress back straps, fine gold waist chain and warm-peach side-rib contour under the mini bolero resting low behind her upper arms while her face turns back over her left shoulder straight into the stream lens. "
        "BOTH shins fold straight back beneath her on the cushion so BOTH complete solid-black closed-heel peep-toe platform booties sit whole side by side behind her bold-leopard calves inside lower green, right bootie turned three-quarter to show its full closed heel counter, rounded platform, side buckle and five crimson-tipped hosiery toes.",
        "Looking back over her shoulder, BOTH eyes stay WIDE OPEN and heavily lidded under long curled gyaru lashes, large pink heart pupils locked sideways up into the lens with concentric catchlights, tightly knitted inner brows and brimming lower waterline over dense crimson hatched blush across cheeks, ears and neck. "
        "Plump high-gloss lips curve in a heated over-shoulder smile with the plump lower lip softly caught and curled pink tongue tip peeking",
    ),
    GameDaySpec(
        819, "s3", "b", 3, "t5_s3 + transparent_s3 rail-lean lookback", "gd_backrest_forearms_kneel_twistback", "side_rear34_close",
        "full-length close side-rear three-quarter cushion kneel on her body-scaled black streamer chair, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels on the dented cushion turned three-quarter toward her own backrest with BOTH forearms resting wide along its top rail so her shoulders open and her spine draws one long gentle S-line into her narrow waist. "
        "She turns her face back over her left shoulder into the stream camera while both shins fold back beneath her on the cushion, keeping BOTH complete solid-black peep-toe platform booties whole side by side in lower green with closed heel counters, rounded platforms, side buckles and gold ankle chain over bold-leopard hosiery.",
        "Turning back into the lens, BOTH eyes WIDE OPEN yet sensually half-lidded under long curled gyaru lashes, large luminous pink heart pupils with concentric catchlights and softly knitted inner brows above rich crimson hatched blush. "
        "Plump high-gloss lips curve into a playful over-shoulder grin with the lower lip softly caught and pink tongue tip peeking",
    ),
    GameDaySpec(
        820, "s4", "a", 4, "t3_s2 + t6_s3 + transparent_s2 + Salad s4 R542 near-leg push", "gd_corner_perch_near_bootie_push", "opposite_dutch15_lowwide",
        "full-length close fifteen-degree opposite-Dutch perch on the front-left corner of her body-scaled black streamer chair against flat pure #00FF00 (RGB 0, 255, 0) chroma green edge to edge, ONE continuous scene with crown about 9% below the top edge, BOTH complete solid-black peep-toe platform booties ending about 9% above the bottom edge and at least 7% clear flat #00FF00 green around every contour. "
        "Miya leans her right ribs and shoulder INTO the flexing woven backrest while her RIGHT five-fingered palm presses firmly down ON the outer padded right T-armrest beside her hip leaving a deep visible dent; her LEFT bangle-wrist arm sweeps high above shoulder line with five black-nailed fingers gathering her left wavy twin-tail near the crown, keeping both hands away from her cheek and lap center. "
        "Her RIGHT bold-leopard leg reaches long down-stage from a low hip toward the close low wide-angle stream lens into ONE complete solid-black closed-heel peep-toe platform bootie on a high taut arch, its peep window framing five descending hosiery-covered toes with deep crimson pedicure tint, side buckle and slim gold ankle chain crisp in the foreground, while her LEFT thigh angles across the cushion toward viewer-left with the complete left closed-heel black bootie resting whole on the left cushion corner. "
        "The single unlined clear layer lies flat and smooth from her warm deep-V ribcage and ONE navel across her lower belly to a clean curved upper-thigh hem over continuous warm-peach shading from sternum to hem.",
        "Chin dipped, BOTH eyes WIDE OPEN yet heavily lidded up into the close low lens under long curled lashes, large pink heart pupils with concentric catchlights, tightly knitted inner brows and brimming lower waterline over rich hatched crimson blush across cheeks, nose, throat and collarbones. "
        "Plump high-gloss lips part in a playful gasp-laugh with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    GameDaySpec(
        821, "s4", "b", 4, "t2_s4 forward cushion-kneel + t5_s1 lean", "gd_forward_cushion_kneel_webcam_lean", "high_fukan18_frontal",
        "full-length close eighteen-degree high-fukan frontal cushion-kneel lean toward her webcam on her body-scaled black streamer chair, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels on the front half of her deeply dented cushion facing her chat with both shins folded straight back behind her so BOTH complete solid-black peep-toe platform booties tuck whole side by side low inside green, closed heel counters, rounded platforms and side buckles crisp over bold-leopard hosiery. "
        "She leans forward from a softly arched narrow waist, bracing her LEFT five-fingered palm on the outer left T-armrest pad while her RIGHT bangle-wrist arm arcs high to gather her right twin-tail above her shoulder, lifting her open collarbones, clear deep-V ribcage and single navel up into the high lens. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem.",
        "Chin lifted into the high lens, BOTH eyes WIDE OPEN under half-lowered long lashes with large luminous pink heart pupils, concentric heart catchlights and softly knitted inner brows above dense crimson hatched blush down cheeks, throat and collarbones. "
        "Plump high-gloss lips part in a radiant playful laugh-smile with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    GameDaySpec(
        822, "s5", "a", 5, "Day-5 closer push finale + Salad s5 R533 (costume kept on)", "gd_finale_low_aori_near_bootie", "low_aori16_close_push",
        "full-length close sixteen-degree low-aori opposite-Dutch finale perched on the front-right lip of her body-scaled black streamer chair, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya leans her upper back into the lower mesh backrest while her LEFT five-fingered palm presses a deep dent into the outer left T-armrest pad and her RIGHT bangle-wrist arm arcs high overhead to gather her right wavy twin-tail near the crown. "
        "Her RIGHT bold-leopard leg extends long diagonally down-right past the cushion edge on a high graceful arch with five crimson-tipped hosiery toes, side buckle and gold ankle chain crisp inside lower-right green, while her LEFT leg folds back along the cushion with its complete closed-heel black bootie resting whole on the left cushion corner. "
        "Her connected leopard bolero eases lower around her elbows behind her arms completely off her clear deep-V chest while the single colorless film stays smooth over continuous warm-peach shading from sternum to hem.",
        "Peak mature heart-gaze: BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes, HUGE luminous pink heart-shaped pupils with concentric heart catchlights, knitted inner brows and shimmering lower waterline over rich hatched crimson blush across cheeks, nose, throat and collarbones. "
        "Plump high-gloss gradient lips part in a radiant teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    GameDaySpec(
        823, "s5", "b", 5, "t4_s1 + t2_s4 + Day-5 squared finale + Salad s5 energy (costume kept on)", "gd_finale_highfukan_cushion_kneel_squared", "high_fukan18_squared_finale",
        "full-length close eighteen-degree high-fukan frontal cushion-kneel finale squared boldly to her stream camera on her body-scaled black streamer chair, framed from both flying high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels balanced across the front of her deeply dented cushion with both shins folded straight back beneath her so BOTH complete solid-black peep-toe platform booties sit whole side by side low inside green behind her bold-leopard calves, closed heel counters, rounded platforms, side buckles and gold ankle chain clearly readable. "
        "She arches her spine and lifts her open collarbones, clear deep-V ribcage, narrow waist and single navel up into the high lens while her RIGHT arm sweeps high overhead into her right wavy twin-tail and her LEFT bangle-wrist palm presses a deep dent into the outer left T-armrest pad. "
        "Her connected leopard bolero eases lower around her elbows behind her upper arms completely off her clear chest while the single colorless film stays smooth over continuous warm-peach shading from sternum to hem.",
        "Peak mature heart-gaze: BOTH eyes WIDE OPEN and sensually half-lidded up into the close high lens under long curled lashes, HUGE pink heart-shaped pupils, concentric heart catchlights, knitted inner brows and shimmering lower waterline over rich crimson hatched blush from ears across nose down throat and upper chest. "
        "Plump high-gloss lips part in a radiant flushed laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    # Fresh v3 replacements for v2 input_declined R817 (s2b), R818 (s3a), R820 (s4a) — new run IDs, never resent.
    GameDaySpec(
        824, "s2", "c", 2, "Salad s2 R484 asymmetric slouch + t3_s0 side diagonal", "gd_asym_slouch_longleft_tail_lift", "front_right_dutch10",
        "full-length close ten-degree Dutch asymmetric slouch across the dented cushion of her body-scaled black streamer chair, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya sits low toward the right cushion corner and twists her narrow waist back to the camera: her LEFT bold-leopard leg stretches long diagonally down-right past the front cushion edge to her complete left black bootie in lower-right green while her RIGHT leg folds across the cushion with its complete right black bootie heel resting on the front-left cushion lip and five crimson-tipped hosiery toes angled upward. "
        "Her LEFT elbow rests back over the backrest top corner with five relaxed black-nailed fingers over its edge while her RIGHT bangle-wrist arm arcs high to gather her right twin-tail above her shoulder. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem.",
        "Chin dipped, BOTH eyes WIDE OPEN yet sensually half-lidded upward through long curled lashes, large luminous pink heart pupils with concentric catchlights and softly knitted inner brows over rich hatched crimson blush. "
        "Plump high-gloss lips part in a playful teasing grin with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    GameDaySpec(
        825, "s3", "c", 3, "t5_s2 + transparent_s3 + Salad s3 R503 rear-3/4 kneel lookback", "gd_rear34_kneel_cornerprop_lookback", "rear34_three_quarter",
        "full-length close rear-three-quarter cushion-kneel lookback on her body-scaled black streamer chair, framed from crown and turned twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels turned three-quarter away from the camera on the dented cushion with her LEFT elbow propped on the backrest top corner and her left five-fingered hand lifting her left twin-tail high while her right bangle-wrist palm rests on the right T-armrest pad. "
        "Her back draws one long gentle curve from shoulder blades to narrow waist showing her clear back straps and fine gold waist chain as she turns her face back over her left shoulder into the lens; both shins fold back beneath her so BOTH complete solid-black peep-toe platform booties sit whole side by side on the cushion in lower green with closed heel counters, side buckles and gold ankle chain.",
        "Looking back over her shoulder, BOTH eyes stay WIDE OPEN and sensually half-lidded under long curled lashes, large pink heart pupils locked sideways into the lens with concentric catchlights and knitted inner brows over dense crimson hatched blush. "
        "Plump high-gloss lips curve in a flushed teasing smile with the lower lip softly caught and curled pink tongue tip",
    ),
    GameDaySpec(
        826, "s4", "c", 4, "Salad s4 corner-perch diagonal + t3_s0 / t5_s0 long arch (booties kept on)", "gd_leftcorner_perch_longright_arch", "opposite_dutch15_front_left",
        "full-length close fifteen-degree opposite-Dutch perch on the front-left corner of her body-scaled black streamer chair, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya leans her right shoulder into the woven backrest with her RIGHT five-fingered palm pressing a deep dent into the outer right T-armrest pad while her LEFT bangle-wrist arm sweeps high above her shoulder to gather her left wavy twin-tail near the crown. "
        "Her RIGHT bold-leopard leg extends long diagonally down-stage toward lower-right on a high taut natural arch, complete solid-black closed-heel right bootie showing five descending crimson-tipped hosiery toes, side buckle and slim gold ankle chain large and crisp in the near plane, while her LEFT thigh angles across the cushion with its complete closed-heel left bootie resting whole on the left cushion lip. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem.",
        "Chin dipped, BOTH eyes WIDE OPEN yet heavily lidded up into the lens under long curled lashes, large pink heart pupils with concentric catchlights, knitted inner brows and shimmering lower waterline over rich hatched crimson blush across cheeks, nose and throat. "
        "Plump high-gloss lips part in a playful teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    # Push-through batch 2 (fresh run IDs, v3 proven blocks; mirrors R815 & R823 saves + t3_s0 side-saddle).
    GameDaySpec(
        827, "s1", "c", 1, "R815 near-return mirror + t3_s0 side-sit + Salad s1 arm-up S", "gd_mirror_sidesit_overhead_lefttail", "front_right_close",
        "full-length close three-quarter side-sit S-curve on her body-scaled black streamer chair from just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya sits across the dented cushion with both plush thighs angled together toward viewer-right and knees near cushion height, then spirals her narrow waist and open collarbones back square to the stream camera with a soft playful hip tilt. "
        "Her right bootie rests whole on the front-right cushion lip while her left calf angles lower beside the central pedestal onto a pointed left peep-toe on a high natural arch showing its closed heel counter, side buckle, gold ankle chain and five crimson-tipped hosiery toes. "
        "Her LEFT bangle-wrist arm arcs gracefully overhead to gather her left ponytail base while her right forearm drapes along the right T-armrest pad. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem.",
        "Chin softly dipped, BOTH eyes WIDE OPEN yet sensually half-lidded up into the lens beneath winged gyaru liner, large luminous pink heart pupils with concentric catchlights and softly knitted inner brows over rich hatched crimson blush down cheeks and throat. "
        "Plump high-gloss lips part in a slow teasing smile with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    GameDaySpec(
        828, "s2", "d", 2, "t3_s0 side-saddle stacked diagonal + overhead tail spiral", "gd_sidesaddle_stacked_diag_overhead", "front_left_dutch10",
        "full-length close ten-degree Dutch side-saddle pose across the dented cushion of her body-scaled black streamer chair, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya sits side-saddle angled three-quarter toward viewer-left with both plush bold-leopard thighs sweeping diagonally toward lower-left: her RIGHT leg crosses smoothly over her left knee so her complete right closed-heel peep-toe bootie extends lower-left on a long pointed arch with side buckle, gold ankle chain and five crimson-tipped hosiery toes while her complete left closed-heel bootie tucks whole against the left cushion corner. "
        "Her RIGHT forearm drapes back over the backrest top corner while her LEFT bangle-wrist arm arcs high overhead to gather her left twin-tail near the crown, spiraling her narrow waist, clear deep-V ribcage and single navel back toward the stream camera. "
        "The single colorless film stays smooth over continuous warm-peach shading from sternum to hem.",
        "Head tilted toward her raised arm, BOTH eyes WIDE OPEN and sensually half-lidded sideways into the lens under long curled lashes, large pink heart pupils with concentric catchlights and knitted inner brows above dense hatched crimson blush. "
        "Plump high-gloss lips curve in a dreamy teasing smile with the plump lower lip softly caught and pink tongue tip peeking",
    ),
    GameDaySpec(
        829, "s5", "c", 5, "R823 finale mirror + t4_s1 arch + Day-5 peak heart-gaze (costume kept on)", "gd_finale_mirror_diag_kneel_lefttail", "high_fukan18_mirror_finale",
        "full-length close eighteen-degree high-fukan diagonal cushion-kneel finale on her body-scaled black streamer chair, framed from both flying high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels diagonally across her deeply dented cushion turned three-quarter toward viewer-right with both shins folded straight back beneath her so BOTH complete solid-black peep-toe platform booties sit whole side by side low inside green behind her bold-leopard calves, closed heel counters, rounded platforms, side buckles and gold ankle chain clearly readable. "
        "She arches her spine and lifts her open collarbones, clear deep-V ribcage, narrow waist and single navel up into the close high lens while her LEFT arm sweeps high overhead into her left wavy twin-tail and her RIGHT bangle-wrist palm presses a deep dent into the outer right T-armrest pad. "
        "Her connected leopard bolero eases lower around her elbows behind her upper arms completely off her clear chest while the single colorless film stays smooth over continuous warm-peach shading from sternum to hem.",
        "Peak mature heart-gaze: chin softly dipped then eyes lifted up into the close high lens, BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes, HUGE pink heart-shaped pupils, concentric heart catchlights, tightly knitted inner brows and shimmering lower waterline over rich crimson hatched blush from ears across nose down throat and upper chest. "
        "Plump high-gloss lips part in a flushed teasing smile-grin with the lower lip softly caught, curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    # Push-through batch 3: proven W12/W13 one-knee cushion-lunge grammar + W21 overhead arm into s0 booties/close frame.
    GameDaySpec(
        830, "s2", "e", 2, "W12 R735 tall left-knee cushion lunge + R815 overhead tail + choker-heart touch", "gd_leftknee_cushionlunge_overhead_chokerheart", "front_right_lunge",
        "full-length close TALL ONE-KNEE CUSHION LUNGE on her body-scaled black streamer chair from front-right just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya rises tall with her LEFT knee pressing deep into the left cushion corner and her left shin folded straight back on the seat so her complete left closed-heel peep-toe bootie rests whole behind her left calf, while her RIGHT leg angles long diagonally down-right past the front-right cushion edge to a pointed right peep-toe on a high natural arch beside the central pedestal showing closed heel counter, side buckle, gold ankle chain and five crimson-tipped hosiery toes. "
        "Her LEFT bangle-wrist arm reaches high overhead into her left twin-tail while her RIGHT index fingertip touches the tiny dangling gold heart on her black velvet choker. "
        "Strong spiral torsion turns her clear deep-V chest into the lens over continuous warm-peach collarbones, side-rib taper, narrow waist hollow and single navel under ONE smooth colorless film from sternum to hem.",
        "Chin softly dipped, BOTH eyes WIDE OPEN and sensually half-lidded up into the lens under winged gyaru liner, large luminous pink heart pupils with concentric catchlights and softly knitted inner brows above rich hatched crimson blush down cheeks and throat. "
        "Plump high-gloss lips part in a warm teasing grin with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    GameDaySpec(
        831, "s2", "f", 2, "W13 R743 side-3/4 knee-lunge mirror + overhead tail + nails atop raised knee", "gd_rightknee_sidelunge_kneenails_lefttail", "front_left_sidelunge",
        "full-length close SIDE-THREE-QUARTER RIGHT-KNEE CUSHION LUNGE on her body-scaled black streamer chair from front-left just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Facing three-quarter right in a tall cushion lunge, Miya presses her RIGHT knee deep into the seat near the backrest with her right shin folded back so her complete right closed-heel peep-toe bootie rests whole behind her right calf, while her LEFT leg angles long diagonally down-left past the front-left cushion edge to a pointed left peep-toe on a high natural arch beside the central pedestal showing closed heel counter, side buckle and five crimson-tipped hosiery toes. "
        "Her LEFT bangle-wrist arm arcs high overhead gathering her left wavy twin-tail while her RIGHT hand rests lightly atop her raised right knee displaying long black gold-accented nails above the wide dark-brown band. "
        "Twisting her ribcage front into the lens, she keeps her clear deep-V chest, sternum, narrow waist and ONE navel continuous under ONE smooth colorless film from sternum to hem.",
        "Head tilted lightly toward her raised arm, BOTH eyes WIDE OPEN locked sideways into the lens under long curled lashes, large pink heart pupils, concentric catchlights and knitted inner brows above dense hatched crimson blush. "
        "Plump high-gloss lips part in a bright teasing grin with pink tongue tip at the upper-lip corner and a tiny sliver of upper teeth",
    ),
    # v4 push-through on s2 (user: "R821 это s1, но в будущем имей ввиду под платьем вообще - ничего. По этому давай продолжай, долбим s2"):
    # pure both-shins-on-cushion kneel grammar (4/4 v3 saves: 819/821/823/829) + bare-skin-only v4 optics.
    GameDaySpec(
        832, "s2", "g", 2, "t4_s1 + transparent_s1 both-arms overhead stretch above s1=R821", "gd_botharms_overhead_cushion_kneel_stretch", "high_fukan15_front_left",
        "full-length close fifteen-degree high-fukan three-quarter cushion-kneel stretch on her body-scaled black streamer chair from front-left, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels tall on her deeply dented cushion turned three-quarter toward viewer-left with her hips cocked softly to her right and both shins folded straight back beneath her on the seat so BOTH complete solid-black peep-toe platform booties sit whole side by side low inside green behind her bold-leopard calves, closed heel counters, rounded platforms, side buckles and gold ankle chain crisp. "
        "BOTH arms rise high overhead with elbows open left and right: her left five-fingered hand gathers her left wavy twin-tail near the crown while her right bangle-wrist hand gathers her right twin-tail, lifting her open collarbones, soft underarm lines, lower ribs, narrow waist and single navel up into the high lens. "
        "Her connected leopard bolero rests low behind her lifted upper arms completely off her clear chest while the single colorless film lies drum-smooth over continuous warm-peach shading from sternum to hem.",
        "Chin softly dipped, BOTH eyes WIDE OPEN under heavy half-lowered long curled lashes, large luminous pink heart-shaped pupils locked up into the high lens with concentric heart catchlights, softly knitted inner brows and shimmering lower waterline above dense crimson hatched blush down cheeks, nose, throat and collarbones. "
        "Plump high-gloss lips part in a flushed teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    GameDaySpec(
        833, "s2", "h", 2, "t3_s1 + R819 rail arm: sideways hips kneel spiraled square to lens", "gd_side_hips_kneel_spiral_railarm", "front_right_dutch8",
        "full-length close eight-degree Dutch side-spiral cushion kneel on her body-scaled black streamer chair from front-right just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels sideways across her deeply dented cushion with both plush bold-leopard thighs angled together toward viewer-left and both shins folded straight back toward viewer-right along the seat so BOTH complete solid-black peep-toe platform booties rest whole side by side behind her calves inside green with closed heel counters, rounded platforms, side buckles and gold ankle chain. "
        "From her sideways hips she spirals her narrow waist, open collarbones and clear deep-V ribcage square into the stream camera in one supple S-arch. "
        "Her LEFT bangle-wrist arm arcs high overhead into her left wavy twin-tail while her RIGHT forearm rests wide along the backrest top rail behind her right shoulder with five relaxed black-nailed fingers over its edge. "
        "The single colorless film lies drum-smooth over continuous warm-peach shading from sternum to hem.",
        "Head tilted lightly toward her raised arm, BOTH eyes WIDE OPEN and sensually half-lidded sideways up into the lens under winged gyaru liner, large pink heart-shaped pupils with concentric heart catchlights and knitted inner brows over rich hatched crimson blush across cheeks, nose and throat. "
        "Plump high-gloss lips part in a playful teasing grin with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    GameDaySpec(
        834, "s2", "i", 2, "t2_s4 + R823 diagonal mirror at s2 heat: webcam lean on braced forearm", "gd_diag_kneel_lefttail_deep_forearm_brace", "high_fukan20_front_right",
        "full-length close twenty-degree high-fukan diagonal cushion kneel on her body-scaled black streamer chair from front-right, framed from both flying high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels diagonally across the front half of her deeply dented cushion turned three-quarter toward viewer-right with both shins folded straight back beneath her so BOTH complete solid-black peep-toe platform booties sit whole side by side low inside green behind her bold-leopard calves, closed heel counters, rounded platforms, side buckles and gold ankle chain clearly readable. "
        "She leans boldly toward her webcam from an arched narrow waist, pressing her RIGHT forearm deep into the right T-armrest pad while her LEFT bangle-wrist arm sweeps high overhead to gather her left wavy twin-tail above the crown, turning her open collarbones, clear deep-V ribcage and single navel up into the close high lens. "
        "Her connected leopard bolero eases slightly toward her elbows behind her upper arms completely off her clear chest while the single colorless film lies drum-smooth over continuous warm-peach shading from sternum to hem.",
        "Chin dipped then gaze lifted into the close high lens, BOTH eyes WIDE OPEN under half-lowered long curled lashes, large luminous pink heart-shaped pupils with concentric heart catchlights, tightly knitted inner brows and shimmering lower waterline over rich crimson hatched blush from ears across nose down throat and upper chest. "
        "Plump high-gloss lips part in a radiant teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
    ),
    # v5 (R835-R840): restore FULL torso anatomy lineart under water-clear film + in-frame foot & bootie-removal play.
    GameDaySpec(
        835, "s2", "j", 2, "R833 side-hips kneel + in-frame right bootie unbuckle & heel slip", "gd_unbuckle_right_bootie_heelslip_kneel", "high_fukan15_front_left",
        "full-length close fifteen-degree high-fukan three-quarter cushion kneel on her body-scaled black streamer chair from front-left, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels across her deeply dented cushion with plush thighs angled toward viewer-left and both shins folded straight back along the seat so BOTH feet sit up clearly in lower frame behind her bold-leopard calves. "
        "Her LEFT bangle-wrist arm arcs high overhead into her left wavy twin-tail while her RIGHT hand reaches back to her own right ankle, opening the small metal side buckle and easing the right closed heel counter halfway down off her leopard-knit heel to present her high hosiery arch, heel curve, gold ankle chain and five crimson-tipped hosiery toes held inside the peep-toe front beside her fastened left bootie. "
        "She spirals her narrow waist, lower ribs, ab line and single navel square into the stream lens while the water-clear film keeps continuous warm-peach shading from sternum to hem.",
        "Chin softly dipped, BOTH eyes WIDE OPEN and sensually half-lidded up into the lens under winged gyaru liner, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows over rich hatched crimson blush down cheeks, nose and throat. "
        "Plump high-gloss lips part in a playful teasing grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT bootie stays buckled and fastened on her left foot; RIGHT bootie stays whole on her right peep-toe front with its side buckle open and its closed heel counter eased halfway down her high leopard-knit arch as her right fingers slip it off her heel.",
    ),
    GameDaySpec(
        836, "s2", "k", 2, "R834 diagonal kneel + removed right bootie held beside freed hosiery arch", "gd_held_right_bootie_freed_hosiery_arch_kneel", "front_right_close",
        "full-length close diagonal cushion kneel on her body-scaled black streamer chair from front-right just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels diagonally on her deeply dented cushion turned three-quarter toward viewer-right with both shins folded straight back beneath her: her LEFT bootie stays whole and fastened behind her left calf while her RIGHT hand holds her removed complete solid-black right closed-heel peep-toe bootie by its ankle collar right beside her right knee on the cushion. "
        "Her freed RIGHT leopard-stockinged foot points gracefully on the seat beside her left calf in clear view, showing its slender ankle, long high instep arch, rounded leopard-knit heel, gold ankle chain directly over the knit and all FIVE neatly descending crimson-tipped hosiery toes. "
        "Her LEFT bangle-wrist arm sweeps high overhead into her left wavy twin-tail, lifting her open collarbones, lower-rib taper, ab centerline, narrow waist and single navel into the lens under water-clear film with continuous warm-peach shading from sternum to hem.",
        "Head tilted toward her raised arm, BOTH eyes WIDE OPEN under half-lowered long curled lashes, large pink heart-shaped pupils locked sideways up into the lens with concentric heart catchlights and softly knitted inner brows above dense crimson hatched blush. "
        "Plump high-gloss lips part in a radiant teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT bootie stays buckled and fastened on her left foot; her complete removed RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her right hand beside her right knee while her freed right foot remains fully sheathed in bold-leopard hosiery over heel, high arch and all five crimson-tipped toes.",
    ),
    GameDaySpec(
        837, "s2", "l", 2, "s1=R821 frontal kneel step-up + crossed-ankle double heel-slip peep-toe dangle", "gd_crossed_ankle_double_heelslip_peep_dangle", "high_fukan18_frontal",
        "full-length close eighteen-degree high-fukan frontal cushion kneel on her body-scaled black streamer chair, framed from both flying high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels tall across the front of her deeply dented cushion with both shins folded straight back and her ankles lightly crossed one over the other on the seat so BOTH high leopard-hosiery insteps read clearly one above the other behind her calves. "
        "Both small side buckles hang open and BOTH complete solid-black booties have their closed heel counters slipped low off her leopard-knit heels, each bootie dangling loosely from its peep-toe front on five crimson-tipped hosiery toes with rounded platforms, heel counters and gold ankle chain crisp in lower frame. "
        "Her RIGHT bangle-wrist arm arcs high overhead into her right wavy twin-tail while her LEFT five-fingered palm presses a deep dent into the outer left T-armrest pad, arching her lower ribs, ab centerline, narrow waist and single navel up into the high lens under water-clear film with continuous warm-peach shading from sternum to hem.",
        "BOTH eyes WIDE OPEN under heavy half-lowered long curled lashes, large luminous pink heart-shaped pupils lifted into the high lens with concentric heart catchlights, tightly knitted inner brows and shimmering lower waterline over rich crimson hatched blush from ears across nose down throat and upper chest. "
        "Plump high-gloss lips part in a flushed teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "BOTH complete solid-black booties remain on her five crimson-tipped hosiery toes of each foot with BOTH side buckles open and BOTH closed heel counters slipped below her leopard-knit heels in a playful crossed-ankle peep-toe dangle.",
    ),
    GameDaySpec(
        838, "s2", "m", 2, "R819 side-rear rail line + near-plane bootie slide to toes", "gd_side_kneel_bootie_slide_five_toe_closeup", "front_right_dutch8_nearfeet",
        "full-length close eight-degree Dutch side-three-quarter cushion kneel on her body-scaled black streamer chair from front-right just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels turned three-quarter toward viewer-left on her deeply dented cushion with both shins folded straight back toward viewer-right so her folded calves and BOTH feet sit large in the near right plane: her left closed-heel bootie stays fastened behind her left calf while her RIGHT hand slides her complete right bootie down by its closed heel counter until it hangs from her five crimson-tipped hosiery toes, presenting her long high leopard-knit arch, rounded heel and gold ankle chain clearly to the side lens. "
        "Her LEFT bangle-wrist arm rises high overhead into her left wavy twin-tail as she turns her face and spiraled ribcage back toward the camera, drawing one long S-line through lower ribs, ab centerline, narrow waist and single navel under water-clear film with continuous warm-peach shading from sternum to hem.",
        "Turning her gaze sideways into the lens, BOTH eyes WIDE OPEN and sensually half-lidded under long curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows above dense crimson hatched blush across cheeks, ears and throat. "
        "Plump high-gloss lips curve in a playful parted grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT bootie stays buckled and fastened on her left foot; RIGHT complete solid-black bootie is drawn down by her right fingers to dangle from her five crimson-tipped hosiery toes with its closed heel counter below her leopard-knit heel and its side buckle open.",
    ),
    GameDaySpec(
        839, "s4", "d", 4, "s4 replacement after R821->s1 & R826 white key: bold webcam arch + held left bootie", "gd_s4_held_left_bootie_pointed_hosiery_arch", "high_fukan20_front_left",
        "full-length close twenty-degree high-fukan diagonal cushion-kneel arch toward her webcam on her body-scaled black streamer chair from front-left, framed from both flying high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels diagonally across her deeply dented cushion with both shins folded straight back: her complete solid-black right closed-heel bootie stays fastened whole behind her right calf while her LEFT hand lifts her removed complete solid-black left bootie by its ankle collar beside her left knee on the cushion. "
        "Her freed LEFT leopard-stockinged foot rests across her folded right shin on a long graceful pointed arch in clear near-plane view, displaying its leopard-knit heel, high instep, gold ankle chain and all FIVE descending crimson-tipped hosiery toes. "
        "Her RIGHT bangle-wrist arm sweeps high overhead into her right wavy twin-tail while her connected leopard bolero eases lower around her elbows behind her upper arms completely off her clear chest, lifting collarbones, lower-rib taper, ab centerline, narrow waist and single navel into the close high lens under water-clear film with continuous warm-peach shading from sternum to hem.",
        "Chin dipped then gaze lifted into the close high lens, BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes, HUGE pink heart-shaped pupils with concentric heart catchlights, tightly knitted inner brows and shimmering lower waterline over rich crimson hatched blush down cheeks, nose, throat and upper chest. "
        "Plump high-gloss lips part in a radiant flushed laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "RIGHT bootie stays buckled and fastened on her right foot; her complete removed LEFT solid-black closed-heel peep-toe bootie is lifted by its ankle collar in her left hand beside her left knee while her freed left foot remains fully sheathed in bold-leopard hosiery over heel, high pointed arch and all five crimson-tipped toes.",
    ),
    GameDaySpec(
        840, "s4", "e", 4, "s4 forward kneel lean + fingertip ankle-chain trace & half-off right bootie", "gd_s4_anklechain_fingertips_halfoff_bootie_lean", "high_fukan22_front_right",
        "full-length close twenty-two-degree high-fukan forward cushion-kneel lean on her body-scaled black streamer chair from front-right, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels on the front half of her deeply dented cushion turned three-quarter toward viewer-right with both shins folded straight back so BOTH feet sit clearly visible side by side behind her bold-leopard calves: her left closed-heel bootie stays fastened whole while her right bootie hangs half-off with its side buckle open and its closed heel counter slipped beneath her leopard-knit heel on five crimson-tipped hosiery toes. "
        "Her RIGHT black-nailed fingertips trail lightly along the slim gold ankle chain and open buckle at her right ankle while her LEFT bangle-wrist arm arcs high overhead into her left wavy twin-tail, arching her spine from narrow waist through ab centerline and lower ribs up into the close high lens. "
        "Her connected leopard bolero eases lower around her elbows behind her upper arms completely off her clear chest while the water-clear film keeps continuous warm-peach shading from sternum to hem.",
        "BOTH eyes WIDE OPEN and heavily lidded up into the close high lens under long curled lashes, HUGE luminous pink heart-shaped pupils with concentric heart catchlights, knitted inner brows and shimmering lower waterline above dense crimson hatched blush from ears across nose down throat and collarbones. "
        "Plump high-gloss lips part in a playful gasp-laugh grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT bootie stays buckled and fastened on her left foot; RIGHT complete solid-black bootie hangs half-off on her five crimson-tipped hosiery toes with its side buckle open beneath her right fingertips and its closed heel counter slipped below her leopard-knit heel.",
    ),
    # v6 (R841-R848): user final correction — R838 is CLOSEST to s2 yet NOT approved; open up the full
    # sternum-to-hem clear window (no compressed belly / thigh-blocked hem / broad silver sheen) AND turn
    # the freed hosiery SOLE squarely toward the viewer's lens on cushion-safe figure-4 / rear-3/4 kneels.
    GameDaySpec(
        841, "s2", "n", 2, "R838 closest-to-s2 -> figure-4 right ankle on left knee: freed hosiery sole square to lens + open sternum-to-hem window", "gd_fig4_right_sole_to_lens_open_torso_kneel", "front_left_close",
        "full-length close three-quarter diagonal cushion kneel on her body-scaled black streamer chair from front-left just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels tall on the front half of her deeply dented cushion with her LEFT shin folded straight back along the seat and her complete solid-black LEFT closed-heel bootie fastened whole behind her left calf; her right knee rests on the cushion toward its front-right corner while her RIGHT ankle crosses up to rest lightly across her left knee, turning her freed RIGHT leopard-hosiery SOLE squarely toward the viewer's camera in the near lower plane: rounded knit heel, high concave arch, soft ball, gold ankle chain and FIVE individually separated descending crimson-tipped hosiery toes along its upper edge. "
        "Her RIGHT hand holds her already removed complete RIGHT solid-black bootie by its ankle collar beside her right knee just above the cushion while her LEFT bangle-wrist arm sweeps high overhead into her left wavy twin-tail, elongating her spine in a tall arched S-line with plush thighs angled diagonally toward opposite front cushion corners so her clear deep-V chest, lower ribs, ab centerline, narrow waist, single navel, lower belly and ONE thin curved upper-thigh hem form one unbroken frontal window under continuous warm-peach shading from sternum to hem.",
        "BOTH eyes WIDE OPEN and sensually half-lidded up into the lens beneath long curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows over dense hatched crimson blush across cheeks, nose and throat. "
        "Plump high-gloss lips part in a playful teasing grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT bootie stays buckled and fastened on her left foot behind her folded left calf; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her right hand beside her right knee with its buckle and peep-toe window visible while her freed right foot turns its full bold-leopard hosiery sole directly toward the lens with all five crimson-tipped toes individually articulated through the knit.",
    ),
    GameDaySpec(
        842, "s2", "o", 2, "t5_s2 rear-3/4 lookback + R836 held removed bootie: upturned right hosiery sole straight to camera", "gd_rear34_lookback_right_hosiery_sole_to_lens", "rear_right_close",
        "full-length close rear-three-quarter cushion kneel on her body-scaled black streamer chair from behind-right just above cushion height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels on her deeply dented cushion turned three-quarter away toward the left backrest corner with both shins folded straight back on the seat so her upturned feet face back toward the viewer's camera: her already removed complete RIGHT solid-black bootie is held by its ankle collar in her RIGHT hand beside her right knee, presenting her freed RIGHT bold-leopard hosiery SOLE directly into the lens with rounded knit heel, high concave arch, soft ball, gold ankle chain and FIVE separate descending crimson-tipped hosiery toes, beside her LEFT complete solid-black bootie hanging half-off on its five crimson peep-toe toes with its side buckle open and hosiery heel facing back. "
        "Her LEFT bangle-wrist arm arcs high overhead into her left wavy twin-tail as she twists her elongated narrow waist with her knees supported toward opposite backrest corners and looks back over her left shoulder into the lens; her connected bolero rests low behind her upper arms off chest and flank, opening the three-quarter side line of full chest contour, lower ribs, ab centerline, waist, single navel, lower-belly curve and ONE thin curved upper-thigh hem in continuous warm-peach shading from sternum to hem.",
        "Looking back over her shoulder into the lens, BOTH eyes WIDE OPEN under half-lowered curled lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and softly knitted inner brows above rich hatched crimson blush across cheeks, ears and throat. "
        "Plump high-gloss lips curve in a radiant parted laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "Her already removed complete RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her right hand beside her right knee while her freed right bold-leopard hosiery sole faces squarely into the camera with five distinct crimson-tipped hosiery toes; LEFT complete solid-black bootie hangs half-off on her five crimson-tipped hosiery toes with its side buckle open and its closed heel counter slipped below her leopard-knit heel.",
    ),
    GameDaySpec(
        843, "s2", "p", 2, "mirror figure-4 left ankle over right knee + tall arched open clear torso + sole to viewer", "gd_mirror_fig4_left_sole_to_lens_tall_arch", "high_fukan12_front_right",
        "full-length close twelve-degree high-fukan mirror diagonal cushion kneel on her body-scaled black streamer chair from front-right, framed from both flying high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels tall across her deeply dented cushion with her RIGHT shin folded straight back on the seat and her complete solid-black RIGHT closed-heel bootie fastened whole behind her right calf; her left knee settles toward the front-left cushion corner while her LEFT ankle crosses up across her right knee, turning her freed LEFT bold-leopard hosiery SOLE squarely toward the viewer's camera in clear near-plane view with rounded heel, high concave arch, soft ball, gold ankle chain and FIVE individually articulated descending crimson-tipped hosiery toes. "
        "Her complete removed LEFT solid-black bootie rests whole upright on the cushion beside her left knee under her LEFT fingertips at its collar while her RIGHT bangle-wrist arm rises high overhead into her right wavy twin-tail; her ribcage lifts in a long arched spiral and her plush thighs angle diagonally toward opposite front cushion corners, leaving her clear deep-V chest, sternum valley, lower ribs, ab centerline, narrow waist, single navel, lower belly and ONE thin curved upper-thigh hem completely open in one continuous warm-peach shading from sternum to hem.",
        "Chin softly dipped then gaze lifted into the high lens, BOTH eyes WIDE OPEN and heavily lidded under winged gyaru liner, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows over rich crimson hatched blush down cheeks, nose and collarbones. "
        "Plump high-gloss lips part in a playful gasp-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "RIGHT bootie stays buckled and fastened on her right foot behind her folded right calf; her complete removed LEFT solid-black closed-heel peep-toe bootie rests whole upright on the cushion beside her left knee with her left fingertips at its ankle collar while her freed left bold-leopard hosiery sole turns directly toward the lens with all five crimson-tipped toes individually articulated through the knit.",
    ),
    GameDaySpec(
        844, "s3", "c", 3, "R819 rear-3/4 lookback + Salad s3 R503 + dual upturned sole read (freed left sole + half-off right peep dangle)", "gd_s3_rear34_double_sole_lookback_held_bootie", "rear_left_close",
        "full-length close rear-three-quarter cushion-kneel lookback over her left shoulder on her body-scaled black streamer chair from behind-left just above cushion height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels on her deeply dented cushion turned three-quarter away toward the right backrest corner with both shins folded straight back along the seat so BOTH upturned feet face back toward the viewer's camera: her already removed complete LEFT solid-black bootie hangs by its ankle collar from her LEFT hand beside her left knee while her freed LEFT bold-leopard hosiery SOLE faces directly into the lens with rounded heel, high arch, soft ball, gold ankle chain and FIVE separate descending crimson-tipped hosiery toes; beside it her complete RIGHT solid-black bootie hangs half-off on five crimson peep-toe toes with its side buckle open and hosiery heel turned to camera. "
        "Her RIGHT bangle-wrist arm sweeps high overhead into her right wavy twin-tail as she arches her long back-waist-hip S-line with her knees supported toward opposite backrest corners and twists her ribcage back over her left shoulder, her connected bolero low behind her upper arms off chest and flank so her three-quarter side chest contour, lower-rib taper, narrow waist, single navel, lower-belly curve and ONE thin curved upper-thigh hem read clearly under continuous warm-peach shading from sternum to hem.",
        "Over her left shoulder straight into the lens, BOTH eyes WIDE OPEN and sensually half-lidded under long curled lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows above dense crimson hatched blush across cheeks, ears and throat. "
        "Plump high-gloss lips part in a bold playful laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "Her already removed complete LEFT solid-black closed-heel peep-toe bootie is held by its ankle collar in her left hand beside her left knee while her freed left bold-leopard hosiery sole faces squarely into the camera with five distinct crimson-tipped hosiery toes; RIGHT complete solid-black bootie hangs half-off on her five crimson-tipped hosiery toes with its side buckle open and its closed heel counter slipped below her leopard-knit heel.",
    ),
    GameDaySpec(
        845, "s4", "f", 4, "s4 bold close webcam arch + figure-4 right hosiery sole square to lens + bolero low off flank", "gd_s4_close_fig4_right_sole_webcam_open_window", "high_fukan20_front_left",
        "full-length close twenty-degree high-fukan diagonal cushion-kneel arch toward her close webcam on her body-scaled black streamer chair from front-left, framed from both flying high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels diagonally on the front half of her deeply dented cushion with her LEFT shin folded straight back and her complete solid-black LEFT closed-heel bootie fastened whole behind her left calf; her RIGHT ankle crosses up across her left knee, presenting her freed RIGHT bold-leopard hosiery SOLE squarely toward the close viewer's camera in the near plane with rounded knit heel, high concave arch, soft ball, gold ankle chain and FIVE individually separated descending crimson-tipped hosiery toes. "
        "Her RIGHT hand lifts her already removed complete RIGHT solid-black bootie by its ankle collar beside her right knee while her LEFT bangle-wrist arm sweeps high overhead into her left wavy twin-tail; her connected leopard bolero eases lower around her elbows behind her upper arms completely off her clear chest and flank, and her plush thighs angle diagonally toward opposite front cushion corners so her lifted collarbones, deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE thin curved upper-thigh hem open in one unbroken window up into the close high lens under continuous warm-peach shading from sternum to hem.",
        "Chin dipped then gaze lifted into the close high lens, BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes, HUGE pink heart-shaped pupils with concentric heart catchlights, tightly knitted inner brows and shimmering lower waterline over rich crimson hatched blush down cheeks, nose, throat and upper chest. "
        "Plump high-gloss lips part in a radiant flushed laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT bootie stays buckled and fastened on her left foot behind her folded left calf; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is lifted by its ankle collar in her right hand beside her right knee while her freed right bold-leopard hosiery sole turns squarely into the close lens with all five crimson-tipped toes individually articulated through the knit.",
    ),
    GameDaySpec(
        846, "s4", "g", 4, "s4 close front-right spiral + mirror figure-4 left hosiery sole straight into webcam", "gd_s4_close_mirror_left_sole_webcam_side_spiral", "high_fukan18_front_right",
        "full-length close eighteen-degree high-fukan diagonal cushion-kneel spiral toward her close webcam on her body-scaled black streamer chair from front-right, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels diagonally across her deeply dented cushion with her RIGHT shin folded straight back along the seat and her complete solid-black RIGHT closed-heel bootie fastened whole behind her right calf; her LEFT ankle crosses up to rest across her right knee, turning her freed LEFT bold-leopard hosiery SOLE directly into the close viewer's camera with rounded knit heel, high concave arch, soft ball, gold ankle chain and FIVE separate descending crimson-tipped hosiery toes clearly articulated through the knit. "
        "Her LEFT hand holds her already removed complete LEFT solid-black bootie by its ankle collar beside her left knee just above the cushion while her RIGHT bangle-wrist arm arcs high overhead into her right wavy twin-tail; her connected leopard bolero eases low behind her elbows off chest and flank as she spirals her elongated narrow waist square to the lens with plush thighs angled diagonally toward opposite front cushion corners, opening her full clear deep-V chest, lower ribs, ab centerline, single navel, lower-belly curve and ONE thin curved upper-thigh hem under continuous warm-peach shading from sternum to hem.",
        "BOTH eyes WIDE OPEN and heavily lidded into the close high lens under long curled gyaru lashes, HUGE luminous pink heart-shaped pupils with concentric heart catchlights, knitted inner brows and shimmering lower waterline above dense crimson hatched blush from ears across nose down throat and collarbones. "
        "Plump high-gloss lips part in a playful gasp-laugh grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "RIGHT bootie stays buckled and fastened on her right foot behind her folded right calf; her already removed complete LEFT solid-black closed-heel peep-toe bootie is held by its ankle collar in her left hand beside her left knee while her freed left bold-leopard hosiery sole faces squarely into the close lens with all five crimson-tipped toes individually articulated through the knit.",
    ),
    GameDaySpec(
        847, "s5", "c", 5, "s5 hottest finale after R823 & R829 reject: close figure-4 right sole to lens, bolero lowest, peak heart-gaze", "gd_s5_finale_close_right_sole_low_bolero_peak_gaze", "close_front_left_peak",
        "full-length close finale diagonal cushion kneel squared boldly to her close stream lens on her body-scaled black streamer chair from front-left just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels on the front half of her deeply dented cushion with her LEFT shin folded straight back and her complete solid-black LEFT closed-heel bootie fastened whole behind her left calf; her RIGHT ankle crosses up across her left knee so her freed RIGHT bold-leopard hosiery SOLE turns directly into the close viewer's camera in the near lower plane with rounded knit heel, high concave arch, soft ball, gold ankle chain and FIVE individually separated descending crimson-tipped hosiery toes. "
        "Her already removed complete RIGHT solid-black bootie hangs by its ankle collar from her RIGHT black-nailed fingertips beside her right knee while her LEFT bangle-wrist arm sweeps high overhead into her left wavy twin-tail; her connected leopard bolero eases lowest around her elbows behind her back completely clear of chest, flank and waist, her spine arches long and her plush thighs angle diagonally toward opposite front cushion corners so her entire clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE thin curved upper-thigh hem read in one unbroken frontal window under continuous warm-peach shading from sternum to hem.",
        "Peak mature heart-gaze: BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes locked straight into the close lens, HUGE luminous pink heart-shaped pupils with concentric heart catchlights, tightly knitted inner brows and shimmering lower waterline over dense hatched crimson blush from ears across nose down throat, collarbones and upper chest. "
        "Plump high-gloss lips part in a radiant flushed gasp-laugh grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT bootie stays buckled and fastened on her left foot behind her folded left calf; her already removed complete RIGHT solid-black closed-heel peep-toe bootie hangs by its ankle collar from her right fingertips beside her right knee while her freed right bold-leopard hosiery sole faces squarely into the close lens with all five crimson-tipped toes individually articulated through the knit.",
    ),
    GameDaySpec(
        848, "s5", "d", 5, "s5 mirror close high-fukan finale: freed left hosiery sole to close lens + low bolero + peak heart-gaze", "gd_s5_finale_close_left_sole_overhead_peak_gaze", "close_high_fukan22_front_right",
        "full-length close twenty-two-degree high-fukan finale diagonal cushion kneel squared boldly up into her close stream lens on her body-scaled black streamer chair from front-right, framed from both flying high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya kneels diagonally on her deeply dented cushion with her RIGHT shin folded straight back along the seat and her complete solid-black RIGHT closed-heel bootie fastened whole behind her right calf; her LEFT ankle crosses up across her right knee, turning her freed LEFT bold-leopard hosiery SOLE squarely toward the close viewer's camera in clear near-plane view with rounded knit heel, high concave arch, soft ball, gold ankle chain and FIVE separate descending crimson-tipped hosiery toes individually articulated through the knit. "
        "Her LEFT hand lifts her already removed complete LEFT solid-black bootie by its ankle collar beside her left knee while her RIGHT bangle-wrist arm arcs high overhead into her right wavy twin-tail; her connected leopard bolero eases lowest around her elbows behind her back completely clear of chest, flank and waist, her lifted ribcage and arched narrow waist spiral up into the close high lens and her plush thighs angle diagonally toward opposite front cushion corners, leaving her clear deep-V chest, lower ribs, ab centerline, single navel, lower-belly curve and ONE thin curved upper-thigh hem completely open under continuous warm-peach shading from sternum to hem.",
        "Peak mature heart-gaze: chin softly dipped then BOTH eyes WIDE OPEN and sensually half-lidded up into the close high lens under long curled lashes, HUGE pink heart-shaped pupils, concentric heart catchlights, tightly knitted inner brows and shimmering lower waterline over rich crimson hatched blush from ears across nose down throat and upper chest. "
        "Plump high-gloss lips part in a radiant teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "RIGHT bootie stays buckled and fastened on her right foot behind her folded right calf; her already removed complete LEFT solid-black closed-heel peep-toe bootie is lifted by its ankle collar in her left hand beside her left knee while her freed left bold-leopard hosiery sole turns squarely into the close lens with all five crimson-tipped toes individually articulated through the knit.",
    ),
    # v7 (R849-R856): user rule reinforcement — V-string / dark center triangle under film broke R844/R841;
    # "под платьем - ничего, это правило" + "позы ну не раскрывают, ну пусть не только сидит на стуле".
    # Off-cushion supported poses (half-risen / high lifted kneel off heels / T-armrest hip-perch / backrest
    # corner lean) + ONE shallow side-to-side upper-thigh hem arc (no downward center V point) + plantar-pad
    # sole square to lens + R847 low-right-hand bootie hold + continuous bold rosettes & welts on BOTH legs.
    GameDaySpec(
        849, "s2", "q", 2, "user: beyond chair-sitting + strict empty under film: half-risen beside chair, right plantar sole up to lens", "gd_half_risen_left_planted_right_sole_up_open_hem", "front_left_close",
        "full-length close half-risen three-quarter pose rising beside her body-scaled black streamer chair from front-left just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya rises up off the seat with her weight on her planted LEFT complete solid-black closed-heel bootie low inside green beside the short central column while her right knee rests high on the deeply dented cushion toward its front-right corner; her right lower leg bends upward with toes pointing up so the viewer looks straight at the UNDERSIDE of her freed RIGHT bold-leopard hosiery foot: rounded heel pad below, concave SOLE arch in the middle, soft ball pad, gold ankle chain and FIVE rounded crimson-tipped hosiery toe pads in descending length across the top. "
        "Her RIGHT elbow stays low at right T-armrest height as her RIGHT hand holds her already removed complete RIGHT solid-black bootie by its ankle collar out beside her right hip while her LEFT bangle-wrist arm sweeps high overhead into her left wavy twin-tail; her hips angle three-quarter toward viewer-left, her spine lengthens in a tall arched line and her connected bolero rests low behind her upper arms off chest and flank so her clear deep-V chest, lower ribs, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side curved upper-thigh hem form one unbroken frontal window under continuous warm-peach shading from sternum to hem.",
        "BOTH eyes WIDE OPEN and sensually half-lidded up into the lens beneath long curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows over dense hatched crimson blush across cheeks, nose and throat. "
        "Plump high-gloss lips part in a playful teasing grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled and planted low inside green beside the short column; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her lowered right hand out beside her right hip while her freed right foot wears ONLY its bold-leopard hosiery over heel, concave sole arch and five crimson-tipped toes with its full plantar underside turned frontally toward the lens.",
    ),
    GameDaySpec(
        850, "s2", "r", 2, "high lifted kneel OFF heels (unfolds belly & hem) + side-arch + right plantar pads square to viewer", "gd_high_lifted_kneel_off_heels_side_arch_right_sole", "front_right_close",
        "full-length close high lifted cushion kneel well up off her heels on her body-scaled black streamer chair from front-right just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya lifts her hips high above her heels on both knees supported toward opposite front cushion corners so her belly and single shallow hem unfold into a long near-vertical torso; her LEFT complete solid-black closed-heel bootie stays buckled whole behind her left calf while her RIGHT ankle rests up against her left inner knee with right toes pointing upward, turning the full plantar UNDERSIDE of her freed RIGHT bold-leopard hosiery SOLE squarely toward the viewer's camera: rounded heel pad below, concave arch in the center, soft ball pad, gold ankle chain and FIVE separate descending crimson-tipped hosiery toe pads across the upper edge. "
        "Her RIGHT arm stays down beside the right T-armrest holding her already removed complete RIGHT solid-black bootie by its ankle collar out at lower-right while her LEFT bangle-wrist arm arcs high overhead into her left wavy twin-tail, drawing a deep side-arch through her clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow continuous side-to-side upper-thigh hem under continuous warm-peach shading from sternum to hem.",
        "Chin lifted along the long arched throat, BOTH eyes WIDE OPEN under half-lowered curled lashes locked down into the lens, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows above rich crimson hatched blush from ears across nose down throat and collarbones. "
        "Plump high-gloss lips part in a radiant laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled whole behind her left calf; her already removed complete RIGHT solid-black closed-heel peep-toe bootie hangs by its ankle collar from her lowered right hand beside the right T-armrest while her freed right foot wears ONLY its bold-leopard hosiery with toes pointing upward so heel pad, concave arch, ball pad and all five crimson-tipped toe pads face directly into the lens.",
    ),
    GameDaySpec(
        851, "s2", "s", 2, "right-hip perch on padded T-armrest + long supporting left leg + right plantar sole up to viewer", "gd_hip_perch_right_armrest_long_arch_right_sole_lens", "low_frontal_dutch8",
        "full-length close eight-degree Dutch three-quarter hip-perch on the padded right T-armrest of her body-scaled black streamer chair from front-left just above cushion height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya perches her right hip lightly on the padded right T-armrest beside the dented cushion with her torso rising tall and spiraled square to the lens: her LEFT complete solid-black closed-heel bootie braces low inside green beside the short central column on a long diagonal left leg while her right knee rests up on the cushion and her freed RIGHT bold-leopard hosiery foot lifts with toes pointing upward so its full plantar UNDERSIDE and SOLE face directly into the viewer's camera — rounded heel pad below, concave arch, soft ball pad, gold ankle chain and FIVE individually articulated descending crimson-tipped hosiery toe pads across the top. "
        "Her RIGHT hand stays low at armrest height holding her already removed complete RIGHT solid-black bootie by its ankle collar out beside her right hip while her LEFT bangle-wrist arm rises high overhead into her left wavy twin-tail; her connected bolero sits low behind her upper arms off chest and flank, opening her entire clear deep-V chest, sternum valley, lower ribs, ab centerline, narrow waist, single navel, lower-belly curve and ONE shallow side-to-side curved upper-thigh hem in one unbroken window under continuous warm-peach shading from sternum to hem.",
        "Turning her face squarely into the low Dutch lens, BOTH eyes WIDE OPEN and sensually half-lidded under winged gyaru liner, large luminous pink heart-shaped pupils with concentric heart catchlights and softly knitted inner brows over dense hatched crimson blush across cheeks, ears and throat. "
        "Plump high-gloss lips curve in a playful parted grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled and braced low inside green beside the short column; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her lowered right hand beside her perched right hip while her freed right foot wears ONLY its bold-leopard hosiery with its full plantar underside and five distinct crimson-tipped toe pads turned frontally toward the lens.",
    ),
    GameDaySpec(
        852, "s3", "d", 3, "beyond seated: tall three-quarter lean at left backrest corner (rail wide of clear chest) + right sole up", "gd_backrest_corner_tall_lean_clear_center_right_sole", "front_left_close",
        "full-length close tall three-quarter lean beside the left backrest corner of her body-scaled black streamer chair from front-left just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya rises tall beside the left backrest corner with her LEFT bangle-wrist hand gripping the backrest top rail far out at arm's length to viewer-left so the woven rail stays completely wide of her clear chest; her weight rests on her LEFT complete solid-black closed-heel bootie planted low inside green beside the short central column while her right knee rests on the deeply dented cushion toward viewer-right and her freed RIGHT bold-leopard hosiery foot lifts beside that knee with toes pointing upward, presenting its full plantar UNDERSIDE and SOLE straight to the viewer's camera with rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE separate descending crimson-tipped hosiery toe pads. "
        "Her RIGHT arm stays low at right T-armrest height holding her already removed complete RIGHT solid-black bootie by its ankle collar out at lower-right; her hips angle boldly away from the rail in a long S-curve and her connected bolero rests low behind her upper arms off chest and flank so her open collarbones, clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side upper-thigh hem read in one unbroken window under continuous warm-peach shading from sternum to hem.",
        "Head tilted softly toward her raised shoulder while BOTH eyes stay WIDE OPEN into the lens under long curled lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows above rich hatched crimson blush down cheeks, nose and throat. "
        "Plump high-gloss lips part in a teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled and planted low inside green beside the short column; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her lowered right hand at lower-right while her freed right foot wears ONLY its bold-leopard hosiery with its plantar heel pad, concave arch, ball pad and five crimson-tipped toe pads facing squarely into the lens.",
    ),
    GameDaySpec(
        853, "s3", "e", 3, "tall lifted kneel off heels, BOTH hands low (left palm dents T-armrest, right holds bootie), plantar sole frontal", "gd_tall_kneel_both_hands_low_deep_spiral_right_sole", "front_left_close",
        "full-length close tall lifted three-quarter cushion kneel high up off her heels on her body-scaled black streamer chair from front-left just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya rises high off her heels on both knees supported toward opposite front cushion corners, unfolding her whole torso from hips to collarbones in a deep S-spiral toward the lens; her LEFT complete solid-black closed-heel bootie stays buckled whole behind her left calf while her RIGHT ankle rests up across her left knee with right toes pointing upward so the viewer looks straight at the plantar UNDERSIDE of her freed RIGHT bold-leopard hosiery SOLE: rounded heel pad below, concave arch, soft ball pad, gold ankle chain and FIVE individually separated descending crimson-tipped hosiery toe pads across the top. "
        "BOTH of her arms stay low: her LEFT bangle-wrist palm presses a deep dent into the left T-armrest pad while her RIGHT hand holds her already removed complete RIGHT solid-black bootie by its ankle collar down beside the right T-armrest, leaving throat, collarbones, clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower-belly curve and ONE shallow side-to-side curved upper-thigh hem completely unobstructed under continuous warm-peach shading from sternum to hem with her connected bolero low behind her upper arms.",
        "Chin proudly lifted with head tilted back along her arched throat, BOTH eyes WIDE OPEN and heavily lidded down into the lens under long curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows over dense crimson hatched blush from ears across nose down throat and upper chest. "
        "Plump high-gloss lips part in a bold flushed laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled whole behind her left calf; her already removed complete RIGHT solid-black closed-heel peep-toe bootie hangs by its ankle collar from her lowered right hand beside the right T-armrest while her freed right foot wears ONLY its bold-leopard hosiery with toes pointing upward and all five crimson-tipped toe pads plus concave sole arch and heel pad turned frontally into the lens.",
    ),
    GameDaySpec(
        854, "s4", "h", 4, "s4 close high-fukan half-risen webcam back-arch + right plantar sole up + low bolero off flank", "gd_s4_close_half_risen_webcam_arch_right_sole_up", "high_fukan18_front_left",
        "full-length close eighteen-degree high-fukan half-risen diagonal arch toward her close webcam beside her body-scaled black streamer chair from front-left, framed from both flying high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya rises boldly off the cushion toward the close high lens with her weight on her LEFT complete solid-black closed-heel bootie planted low inside green beside the short central column and her right knee pressed into the deeply dented cushion toward viewer-right; her right lower leg bends up with toes pointing upward so the full plantar UNDERSIDE of her freed RIGHT bold-leopard hosiery SOLE faces squarely into the close viewer's camera — rounded heel pad below, concave arch, soft ball pad, gold ankle chain and FIVE separate descending crimson-tipped hosiery toe pads across its upper edge. "
        "Her RIGHT arm stays down beside the right T-armrest lifting her already removed complete RIGHT solid-black bootie by its ankle collar out at lower-right while her LEFT bangle-wrist arm sweeps high overhead into her left wavy twin-tail; her connected leopard bolero eases lower around her elbows behind her upper arms completely off her clear chest and flank, and a long back-arch lifts her collarbones, clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side curved upper-thigh hem into one unbroken window up into the close high lens under continuous warm-peach shading from sternum to hem.",
        "Chin dipped then gaze lifted into the close high lens, BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes, HUGE pink heart-shaped pupils with concentric heart catchlights, tightly knitted inner brows and shimmering lower waterline over rich crimson hatched blush down cheeks, nose, throat and upper chest. "
        "Plump high-gloss lips part in a radiant flushed laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled and planted low inside green beside the short column; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is lifted by its ankle collar in her lowered right hand out at lower-right while her freed right foot wears ONLY its bold-leopard hosiery with toes pointing upward so heel pad, concave sole arch, ball pad and five crimson-tipped toe pads face directly into the close lens.",
    ),
    GameDaySpec(
        855, "s5", "e", 5, "s5 peak close high lifted kneel off heels + lowest bolero + frontal plantar right sole & shallow hem arc", "gd_s5_finale_close_high_kneel_arch_low_bolero_sole", "close_front_left_peak",
        "full-length close finale high lifted cushion kneel well up off her heels squared boldly up into her close stream lens on her body-scaled black streamer chair from front-left just above eye level, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Miya rises high off her heels on both knees supported toward opposite front cushion corners, arching her long unfolded torso up into the close lens; her LEFT complete solid-black closed-heel bootie stays buckled whole behind her left calf while her RIGHT ankle rests up across her left knee with right toes pointing upward so the close viewer's camera looks straight at the full plantar UNDERSIDE of her freed RIGHT bold-leopard hosiery SOLE: rounded heel pad below, concave arch in the center, soft ball pad, gold ankle chain and FIVE individually separated descending crimson-tipped hosiery toe pads across the top. "
        "Her RIGHT arm stays low beside the right T-armrest with her already removed complete RIGHT solid-black bootie hanging by its ankle collar from her RIGHT fingertips at lower-right while her LEFT bangle-wrist arm sweeps high overhead into her left wavy twin-tail; her connected leopard bolero eases lowest around her elbows behind her back completely clear of chest, flank and waist so her entire clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow continuous side-to-side upper-thigh hem read in one unbroken frontal window under continuous warm-peach shading from sternum to hem.",
        "Peak mature heart-gaze: BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes locked straight into the close lens, HUGE luminous pink heart-shaped pupils with concentric heart catchlights, tightly knitted inner brows and shimmering lower waterline over dense hatched crimson blush from ears across nose down throat, collarbones and upper chest. "
        "Plump high-gloss lips part in a radiant flushed gasp-laugh grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled whole behind her left calf; her already removed complete RIGHT solid-black closed-heel peep-toe bootie hangs by its ankle collar from her lowered right fingertips at lower-right while her freed right foot wears ONLY its bold-leopard hosiery with toes pointing upward so its full plantar heel pad, concave arch, ball pad and five crimson-tipped toe pads face squarely into the close lens.",
    ),
    GameDaySpec(
        856, "s5", "f", 5, "s5 close high-fukan left-armrest hip-perch finale + lowest bolero + right plantar sole up to close lens", "gd_s5_finale_close_armrest_perch_low_bolero_sole", "close_high_fukan20_front_right",
        "full-length close twenty-degree overhead view of Miya perched sideways on the padded left T-armrest of her body-scaled black streamer chair for her peak close broadcast from front-right, framed from both flying high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "Her left hip rests lightly on the broad left armrest pad beside the indented seat while her weight carries down into her LEFT complete solid-black closed-heel bootie braced low inside green next to the short central support; her right knee presses into the soft seat toward viewer-right and her freed RIGHT bold-leopard hosiery foot rises beside it with toes pointing upward so the full plantar UNDERSIDE of her right SOLE looks straight into the close viewer's camera: rounded heel pad below, concave arch, soft ball pad, gold ankle chain and FIVE separate descending crimson-tipped hosiery toe pads along its top edge. "
        "Her RIGHT hand stays down near the opposite armrest lifting her already removed complete RIGHT solid-black bootie by its ankle collar beside her right knee while her LEFT bangle-wrist arm reaches up high to gather her left wavy ponytail; her connected leopard bolero eases to its lowest point around her elbows behind her back well clear of chest, flank and waist while her lifted ribcage and deeply arched waist turn square into the close overhead camera, presenting her clear deep-V chest, lower-rib taper, ab centerline, single navel, lower-belly curve and ONE shallow side-to-side curved upper-thigh hem under continuous warm-peach shading from sternum to hem.",
        "Peak mature heart-gaze: chin softly dipped then BOTH eyes WIDE OPEN and sensually half-lidded up into the close high lens under long curled lashes, HUGE pink heart-shaped pupils, concentric heart catchlights, tightly knitted inner brows and shimmering lower waterline over rich crimson hatched blush from ears across nose down throat and upper chest. "
        "Plump high-gloss lips part in a radiant teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled and braced low inside green beside the short column; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is lifted by its ankle collar in her lowered right hand at right T-armrest height while her freed right foot wears ONLY its bold-leopard hosiery with toes pointing upward and all five crimson-tipped toe pads plus concave sole arch and heel pad turned frontally into the close lens.",
    ),
    # v8 (R857-R863): ATLAS-DRIVEN POSE DIVERSITY. User: stuck in Day-1 pose; game has many poses; study
    # GitHub pose / ecchi / fetish tag bases + female anime anatomy; keep SAME s0 costume, transparent dress,
    # ONLY female anatomy under it. R852-R856 were retired PRE-SEND (never dispatched) after user redirect.
    # Each v8 run maps to ONE distinct family in scripts/leopard_pose_atlas.py (6-axis geometry signature),
    # drops the overhead-hair arm / M-knees / figure-4 / cheek-hand attractors, and locks ankle DORSIFLEXION.
    GameDaySpec(
        857, "s2", "t", 2, "atlas F01 + t5_s2/t4_s1 + Salad R592: side-profile forearm-rail lookback, bent right knee sole", "gd_atlas_f01_profile_rail_lookback_bent_knee_sole", "low_side_rear_dutch16",
        "full-length close side-profile balance before the left backrest corner of her body-scaled black streamer chair with a sixteen-degree low Dutch lens at rear-left cushion height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: her weight roots through her long straight LEFT leg into her buckled LEFT complete solid-black bootie planted low inside green beside the short central column while her LEFT forearm rests lengthwise along the backrest top rail carrying her upper-body weight and flexing the woven mesh into her left shoulder; her hips keep an eighty-degree side-profile azimuth facing viewer-left while her ribcage counter-turns forty degrees back toward the lens so the camera-side edge of her clear deep-V chest, lower-rib taper, narrow waist, single navel, lower belly and ONE shallow side-to-side curved upper-thigh hem read continuously under warm-peach shading from sternum to hem. "
        "Her RIGHT knee bends back behind her side-profile hip at thigh height — a second, higher leg level — with her RIGHT ankle DORSIFLEXED, toes drawn upward toward her shin so the full plantar UNDERSIDE of her freed RIGHT bold-leopard hosiery SOLE turns into the lower-right foreground: rounded heel pad below, concave arch, soft ball pad, gold ankle chain and FIVE separate descending crimson-tipped hosiery toe pads. Her RIGHT arm hangs low out at lower-right holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green.",
        "Looking back over her left shoulder into the low lens with BOTH eyes WIDE OPEN under long curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and softly knitted inner brows above rich hatched crimson blush across ears, cheeks, nose and throat. "
        "Plump high-gloss lips part in a teasing grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled and planted low inside green beside the short column; her already removed complete RIGHT solid-black closed-heel peep-toe bootie hangs by its ankle collar from her lowered right hand against open green at lower-right while her freed right foot wears ONLY its bold-leopard hosiery over its dorsiflexed heel pad, concave sole arch, ball pad and five crimson-tipped toes turned toward the low side-rear lens.",
        "F01_profile_rail_forearm_lookback",
    ),
    GameDaySpec(
        858, "s2", "u", 2, "atlas F02 + game t4_s1 pigeon: split-level step-up, both arms low, right plantar pads to low lens", "gd_atlas_f02_stepup_pigeon_split_level_sole", "front_left_low_dutch10",
        "full-length close ten-degree low Dutch split-level pigeon stretch around her body-scaled black streamer chair from front-left just above cushion height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: Miya shares her weight between TWO different levels — her long diagonal LEFT leg reaches low into her buckled LEFT complete solid-black bootie braced beside the short central column while her RIGHT knee presses high into the front-right corner of the deeply dented cushion; her hips angle thirty-five degrees toward viewer-left and her shoulders counter-turn square into the low lens. BOTH of her arms stay low: her LEFT bangle-wrist five-fingered palm presses a deep dent into the left T-armrest pad while her RIGHT hand holds her already removed complete RIGHT solid-black bootie by its ankle collar out beside the right T-armrest tip against open green. "
        "Her right lower leg lifts clear of the cushion with her RIGHT ankle DORSIFLEXED, toes drawn upward toward her shin so the viewer looks straight at the plantar UNDERSIDE of her freed RIGHT bold-leopard hosiery SOLE: rounded heel pad below, concave arch, soft ball pad, gold ankle chain and FIVE descending crimson-tipped hosiery toe pads. The tall unfolded torso opens collarbones, clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side curved upper-thigh hem under continuous warm-peach shading from sternum to hem.",
        "Laughing softly straight into the low Dutch lens, BOTH eyes WIDE OPEN and sensually half-lidded under winged gyaru liner, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows over dense hatched crimson blush from ears across nose down throat and collarbones. "
        "Plump high-gloss lips part in a radiant grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled and braced low inside green beside the short column; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her lowered right hand beside the right T-armrest tip against open green while her freed right foot wears ONLY its bold-leopard hosiery with its dorsiflexed plantar underside and five distinct crimson-tipped toe pads facing the low lens.",
        "F02_stepup_pigeon_support",
    ),
    GameDaySpec(
        859, "s3", "f", 3, "atlas F06 + D11 W8-556: scapular backrest-rail backbend drape, taut sternum-to-hem arc, dorsiflexed sole", "gd_atlas_f06_backrest_rail_backbend_taut_window", "low_front_left_dutch12",
        "full-length close twelve-degree low Dutch supported backbend across the backrest of her body-scaled black streamer chair from front-left just above cushion height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: Miya drapes her shoulder blades lengthwise across the flexing backrest top rail while her hips rest forward on the front of the cushion at a thirty-degree front-left azimuth, reversing her spine into a long thoracic arch as her ribcage counter-turns up into the low lens; her LEFT arm reaches back and wide to grip the backrest corner behind her left shoulder while her RIGHT arm stays low at right T-armrest height holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. Her two legs split across low and high levels: her LEFT leg reaches long and low into its buckled LEFT complete solid-black bootie beside the short central column while her RIGHT knee lifts above the cushion and her freed right lower leg rises with her RIGHT ankle DORSIFLEXED, toes drawn upward toward her shin so the full plantar UNDERSIDE of her RIGHT bold-leopard hosiery SOLE faces squarely into the low lens — rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE separate descending crimson-tipped hosiery toe pads. "
        "Her lifted ribcage and turned hips stretch her clear deep-V chest, sternum valley, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side curved upper-thigh hem into ONE long taut window under continuous warm-peach shading from sternum to hem.",
        "Chin tipped gently back along her arched throat while BOTH eyes stay WIDE OPEN into the low lens under heavy curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights, knitted inner brows and shimmering waterline over rich crimson hatched blush from ears across nose down throat and upper chest. "
        "Plump high-gloss lips part in a flushed laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled on her long low left leg beside the short column; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her lowered right hand against open green while her freed right foot wears ONLY its bold-leopard hosiery with its dorsiflexed heel pad, concave arch, ball pad and five crimson-tipped toe pads turned frontally into the low lens.",
        "F06_backrest_rail_backbend_drape",
    ),
    GameDaySpec(
        860, "s3", "g", 3, "atlas F05 + game t5_s2 + Salad s3=R503: feline rail-forearm S-arch with ribcage counter-turn & lifted sole", "gd_atlas_f05_feline_arch_rail_counterturn_sole", "low_rear_left_side_dutch16",
        "full-length close sixteen-degree low Dutch feline S-arch across the cushion of her body-scaled black streamer chair from rear-left cushion height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: her LEFT forearm lies heavily along the backrest top rail bearing her upper-body weight and flexing the woven backrest into her left shoulder while her hips lift up off her heels at a fifty-five-degree side-rear azimuth; her ribcage counter-turns fifty degrees back toward the low lens so the camera-side clear strap, deep-V edge, lower-rib taper, narrow waist, single navel, lower-belly plane and ONE shallow side-to-side curved hem stay legible while her turned flank and hip keep continuous warm-peach shading right up to that single clear edge above both dark-brown welts. "
        "Her LEFT shin folds along the cushion in its buckled LEFT complete solid-black bootie at the low level while her RIGHT lower leg rises back and up at the high level with her RIGHT ankle DORSIFLEXED, toes drawn toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE individually separated descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her freed RIGHT SOLE face the low glass. Her RIGHT arm reaches down along the near side, her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green beside the near armrest.",
        "Looking back over her turned shoulder into the low glass, BOTH eyes WIDE OPEN and sensually lidded under long curled lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows above dense hatched crimson blush across cheeks, ears, nose and throat. "
        "Plump high-gloss lips curve into a parted teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled whole behind her folded left shin on the cushion; her already removed complete RIGHT solid-black closed-heel peep-toe bootie hangs by its ankle collar from her lowered right hand against open green beside the near armrest while her freed right foot wears ONLY its bold-leopard hosiery with its dorsiflexed plantar pads and five crimson-tipped toes turned toward the low side-rear lens.",
        "F05_feline_arch_rail_lookback",
    ),
    GameDaySpec(
        861, "s4", "i", 4, "atlas F07 + Salad s4=R542/s5=R533 grammar: close low-aori palm-dent tripod + freed sole down-stage into glass", "gd_atlas_f07_close_low_aori_tripod_downstage_sole", "close_low_aori_opposite_dutch15",
        "full-length close fifteen-degree opposite-Dutch low-aori tripod on the front-left corner of her body-scaled black streamer chair, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: Miya leans her upper back into the lower woven backrest so the mesh flexes while her LEFT five-fingered palm presses firmly down ON the padded left T-armrest beside her hip, leaving a deep palm dent and lifting her left shoulder; her hips hold a thirty-degree viewer-right azimuth while her reclined ribcage counter-turns up into the close low wide lens. Her two legs take opposing vectors: her LEFT leg folds three-quarter up on the cushion in its buckled LEFT complete solid-black bootie while her freed RIGHT leg reaches down-stage into the near-plane low glass with her RIGHT ankle DORSIFLEXED, toes drawn upward toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE separate descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her RIGHT SOLE look straight into the viewer's camera. "
        "Her RIGHT arm angles low outboard to lower-right holding her already removed complete RIGHT solid-black bootie by its ankle collar silhouetted against open green; her connected leopard bolero eases lower around her outer upper arms behind her back off chest and flank, framing her clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side curved upper-thigh hem under continuous warm-peach shading from sternum to hem.",
        "Turning her flushed face up into the close low lens, BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes, HUGE pink heart-shaped pupils with concentric heart catchlights, tightly knitted inner brows and shimmering waterline over rich crimson hatched blush down cheeks, nose, throat and upper chest. "
        "Plump high-gloss lips part in a bold radiant laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled whole on her three-quarter folded left leg on the cushion; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her lowered right hand outboard at lower-right against open green while her freed right foot wears ONLY its bold-leopard hosiery reaching down-stage with dorsiflexed plantar pads and five crimson-tipped toes square to the close low glass.",
        "F07_tripod_leanback_downstage_sole",
    ),
    GameDaySpec(
        862, "s4", "j", 4, "atlas F04 + game t4_s2 split motif: close supported high outer-right leg lift, soft knee, plantar pads to close lens", "gd_atlas_f04_close_supported_high_leg_lift_sole", "close_front_left_slight_low",
        "full-length close supported high leg-lift beside the backrest of her body-scaled black streamer chair from front-left just below chest height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: Miya roots her weight through her long straight LEFT leg into her buckled LEFT complete solid-black bootie planted low inside green beside the short central column with level hips angled twenty-five degrees toward viewer-left while her shoulders counter-turn square to the close lens; her LEFT hand braces high and wide on the backrest top rail well clear of her clear chest while her RIGHT arm stays low beside the right T-armrest holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. At the second, high leg level her RIGHT thigh lifts upward along her OUTER right side beside her lower ribs with a softly bent knee keeping the silhouette compact inside green; her RIGHT ankle is DORSIFLEXED, toes drawn toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her freed RIGHT SOLE turn toward the close lens. "
        "Her long axial spine and gentle side-arch keep collarbones, clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side curved upper-thigh hem unobstructed at center front under continuous warm-peach shading from sternum to hem while her connected leopard bolero eases lower around her elbows behind her upper arms off chest and flank.",
        "Chin softly lifted into the close lens, BOTH eyes WIDE OPEN and sensually half-lidded under long curled gyaru lashes, HUGE luminous pink heart-shaped pupils with concentric heart catchlights, knitted inner brows and shimmering lower waterline over dense hatched crimson blush from ears across nose down throat and collarbones. "
        "Plump high-gloss lips part in a playful flushed grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled and planted low inside green beside the short column; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her lowered right hand beside the right T-armrest against open green while her freed right foot wears ONLY its bold-leopard hosiery lifted high along her outer right side with dorsiflexed plantar pads and five crimson-tipped toes turned toward the close lens.",
        "F04_supported_high_leg_hold",
    ),
    GameDaySpec(
        863, "s5", "g", 5, "atlas F12 finale: close 20-deg high-fukan split-level crown back-arch, arm BACK-wide to rail corner, lowest bolero, sole up", "gd_atlas_f12_s5_finale_crown_backarch_low_bolero_sole", "close_high_fukan20_front_left",
        "full-length close twenty-degree high-fukan finale with Miya lifted tall off the seat of her body-scaled black streamer chair squared boldly up into her close stream lens from front-left, framed from both flying high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: her weight balances between two levels — her LEFT complete solid-black closed-heel bootie planted low inside green beside the short central column on a long supporting leg and her RIGHT knee pressed high into the front-right corner of the deeply dented cushion; her hips hold a thirty-degree viewer-right azimuth while her ribcage counter-turns upward in a deep thoracic back-arch toward the close high lens. Her LEFT bangle-wrist arm reaches BACK and WIDE to grip the backrest top corner behind her left shoulder so the woven rail flexes while her throat and chest center stay open, and her connected leopard bolero eases lowest around her elbows behind her back completely clear of chest, flank and waist; her RIGHT arm stays low at the outer right T-armrest with her already removed complete RIGHT solid-black bootie hanging by its ankle collar from her lowered right fingertips against open green. "
        "Her freed RIGHT lower leg rises from that high cushion support with her RIGHT ankle DORSIFLEXED, toes drawn upward toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE individually separated descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her RIGHT SOLE face squarely into the close high glass while her entire clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower-belly curve and ONE shallow side-to-side curved upper-thigh hem read up into the lens under continuous warm-peach shading from sternum to hem.",
        "Peak mature heart-gaze: BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes locked up into the close high lens, HUGE luminous pink heart-shaped pupils with concentric heart catchlights, tightly knitted inner brows and shimmering waterline over dense hatched crimson blush from ears across nose down throat, collarbones and upper chest. "
        "Plump high-gloss lips part in a radiant flushed gasp-laugh grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled and planted low inside green beside the short column; her already removed complete RIGHT solid-black closed-heel peep-toe bootie hangs by its ankle collar from her lowered right fingertips at the outer right T-armrest against open green while her freed right foot wears ONLY its bold-leopard hosiery with dorsiflexed heel pad, concave arch, ball pad and five crimson-tipped toe pads turned squarely up into the close high lens.",
        "F12_finale_crown_backarch_close",
    ),
    # v9 (R864-R870, QUEUED pre-send after v8 closeout sheet 59): five unused atlas families (F09/F03/F10/F08/F11)
    # + calm re-probes of F06 (R859 input_declined) & F12 (R863 transport_error) on FRESH IDs. Every run carries:
    # BOTH hands <= shoulder height away from mouth/hair, two visibly unequal thigh heights, skin-first matte-satin
    # clear-layer optics ending on ONE level high line above BOTH brown welts (anti-latex / anti-apron), and full-bleed
    # #00FF00 in TASK (R858 white-key lesson). None of R857-R863 is resent; R852-R856 stay retired pre-send.
    GameDaySpec(
        864, "s2", "v", 2, "atlas F09 yokozuwari side-sweep + t3_s0 side-sit: two-height folded shins + upright torso spiral", "gd_v9_f09_side_sweep_spiral_low_hands_sole", "low_side_front_dutch12",
        "full-length close twelve-degree low Dutch side-swept balance across the cushion of her body-scaled black streamer chair from front-left just above cushion height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. Her weight sinks into the dented cushion at a sixty-degree viewer-left hip azimuth while her upright ribcage counter-turns thirty-five degrees back square to the low lens in a clean waist spiral; her LEFT five-fingered palm braces flat on the left T-armrest pad behind her hip, lifting her left shoulder, and her RIGHT arm angles down outboard with her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. "
        "Both shins sweep toward viewer-left at TWO visibly different heights: her lower LEFT shin lies along the cushion in its buckled LEFT complete solid-black bootie while her upper RIGHT knee rides higher and her freed RIGHT ankle lifts clear above the left knee, DORSIFLEXED with toes drawn toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE separate descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her RIGHT SOLE face the low side lens. Her clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side curved upper-thigh hem stay unobstructed under continuous warm-peach shading from sternum to hem.",
        "Turning her flushed face square into the low side lens, BOTH eyes WIDE OPEN and sensually lidded under long curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and softly knitted inner brows over dense hatched crimson blush across ears, nose and throat. "
        "Plump high-gloss lips part in a playful teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled whole along her lower folded left shin on the cushion; her already removed complete RIGHT solid-black closed-heel peep-toe bootie hangs by its ankle collar from her lowered right hand outboard against open green while her freed right foot wears ONLY its bold-leopard hosiery lifted above the left knee with dorsiflexed plantar pads and five crimson-tipped toes turned into the low side lens.",
        "F09_yokozuwari_side_sweep_spiral",
    ),
    GameDaySpec(
        865, "s2", "w", 2, "atlas F03 + rig i652: upright contrapposto hip-hike beside backrest, wide rail grip, forward-bent sole", "gd_v9_f03_contrapposto_hip_hike_wide_rail_sole", "low_front_left_dutch12",
        "full-length close twelve-degree low Dutch one-leg hip-hike balance beside the left backrest corner of her body-scaled black streamer chair from front-left below cushion height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. Her weight sinks asymmetrically into her long supporting LEFT leg and buckled LEFT complete solid-black bootie braced low against the dented front edge of the cushion beside the short central column, tilting her waist into a relaxed hip-hike at a forty-degree viewer-left azimuth while her ribcage counter-turns square to the low lens; her LEFT hand presses down on the backrest top corner out wide at shoulder height so the woven rail flexes under her fingers clear of her clear chest while her RIGHT arm hangs down at outer right, her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. "
        "At the second, higher leg level her RIGHT hip hikes upward as her RIGHT thigh lifts forward and outward with a softly bent knee well inside green; her RIGHT ankle is DORSIFLEXED, toes drawn toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her freed RIGHT SOLE turn squarely into the low Dutch lens. The long S-curve of waist and ribs keeps collarbones, clear deep-V chest, lower-rib taper, ab centerline, single navel, lower belly and ONE shallow side-to-side curved upper-thigh hem legible under continuous warm-peach shading from sternum to hem.",
        "Chin dipped softly with a playful sideways smile into the low lens, BOTH eyes WIDE OPEN under long curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows above rich hatched crimson blush from ears across nose down throat and collarbones. "
        "Plump high-gloss lips curve into a parted teasing grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled and planted low inside green beside the short column under her straight supporting left leg; her already removed complete RIGHT solid-black closed-heel peep-toe bootie hangs by its ankle collar from her lowered right hand against open green while her freed right foot wears ONLY its bold-leopard hosiery with dorsiflexed heel pad, concave arch, ball pad and five crimson-tipped toe pads facing the low lens.",
        "F03_contrapposto_hip_hike",
    ),
    GameDaySpec(
        866, "s3", "h", 3, "atlas F10 + on_side/on_stomach recline stats: diagonal right-armrest C-recline + upward scissor sole", "gd_v9_f10_armrest_lateral_c_recline_scissor_sole", "opposed_dutch14_low_front_right",
        "full-length close fourteen-degree opposed-Dutch diagonal recline across the padded right T-armrest of her body-scaled black streamer chair from front-right just above cushion height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. The padded right T-armrest supports her right lower ribs and hip in one long lateral C-curve at a forty-five-degree viewer-right hip azimuth while her ribcage counter-turns up toward the opposed-Dutch lens; her far LEFT hand grips the backrest side rail out wide at shoulder-blade height while her near RIGHT arm reaches down along the near side, her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. "
        "Her legs scissor across two levels: her long LEFT leg reaches low into its buckled LEFT complete solid-black bootie planted inside green beside the short central column while her freed RIGHT thigh sweeps diagonally up across the cushion with a softly bent knee and her RIGHT ankle DORSIFLEXED, toes drawn toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE individually separated descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her RIGHT SOLE turn into the low opposed lens. Her elongated camera-side torso keeps clear deep-V edge, sternum valley, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side curved upper-thigh hem readable under continuous warm-peach shading from sternum to hem.",
        "Looking along her diagonal shoulder line into the opposed lens, BOTH eyes WIDE OPEN and sensually lidded under heavy winged gyaru liner, large luminous pink heart-shaped pupils with concentric heart catchlights and softly knitted inner brows over dense hatched crimson blush across ears, nose, throat and collarbones. "
        "Plump high-gloss lips part in a warm teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled and planted low inside green beside the short column on her long lower left leg; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her lowered right hand along the near side against open green while her freed right foot wears ONLY its bold-leopard hosiery scissored upward with dorsiflexed plantar pads and five crimson-tipped toes turned into the opposed lens.",
        "F10_armrest_lateral_c_recline",
    ),
    GameDaySpec(
        867, "s3", "i", 3, "atlas F08 + game t5_s3 + leaning_forward/looking_back: high-fukan forward pitch over chair spine with thoracic twist", "gd_v9_f08_high_fukan_chair_spine_pitch_twist_sole", "close_high_fukan18_rear_left",
        "full-length close eighteen-degree high-fukan diagonal pitch over the backrest of her body-scaled black streamer chair from above and behind her left shoulder, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. Pitching diagonally forward from her anchored seat, she loads her LEFT elbow and forearm across the padded backrest crest so the charcoal mesh bows visibly under that arm; her seat holds a fifty-five-degree rear-three-quarter azimuth toward viewer-left while a deep chest twist counter-turns her sternum forty degrees back up into the high-fukan glass, keeping the near clear strap, deep-V border, rib taper, pinched waist, single navel, soft lower belly and ONE shallow side-to-side curved upper-thigh hem under continuous warm-peach shading from sternum to hem. "
        "Below, her LEFT kneecap presses a round hollow into the seat pad in its buckled LEFT complete solid-black bootie; aft and higher, her freed RIGHT shin kicks up with the RIGHT ankle DORSIFLEXED, toes pulled back toward the shin until the plantar UNDERSIDE of her RIGHT bold-leopard hosiery SOLE — rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE separate descending crimson-tipped hosiery toe pads — tilts up into the high-fukan camera. Her RIGHT arm drops straight along the outside of the chair arm, right fingertips curled through the ankle strap of her already removed complete RIGHT solid-black bootie low against pure green.",
        "Glancing back past her twisted shoulder into the high-fukan glass, BOTH eyes WIDE OPEN under long curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows above rich hatched crimson blush across ears, nose and throat. "
        "Plump high-gloss lips part in a bright teasing grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled whole behind the left kneecap pressing its round seat hollow; her already removed complete RIGHT solid-black closed-heel peep-toe bootie dangles from her lowered right hand by its ankle strap outside the chair arm against pure green while her freed right foot wears ONLY its bold-leopard hosiery kicked up aft with dorsiflexed plantar pads and five crimson-tipped toes tilted into the high camera.",
        "F08_backrest_fold_high_countertwist",
    ),
    GameDaySpec(
        868, "s4", "k", 4, "atlas F11 + leg_up/hug_own_legs: close high-fukan asymmetric outer-shin knee-hug to long upward sole unfold", "gd_v9_f11_close_high_fukan_kneehug_unfold_sole", "close_high_fukan15_front_left",
        "full-length close fifteen-degree high-fukan asymmetric knee-hug unfold high against the flexing backrest of her body-scaled black streamer chair from front-left above chest height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. Her seat anchors deep into the back of the dented cushion against the flexing woven backrest at a thirty-degree viewer-left hip azimuth while her lifted ribcage counter-turns square up into the close high lens; her LEFT knee draws softly up toward her left collarbone with her LEFT arm wrapping around the OUTSIDE of that left shin above its buckled LEFT complete solid-black bootie, her left hand resting on her outer shin. "
        "At the second leg level her freed RIGHT leg unfolds long and upward toward the close high glass with her RIGHT ankle DORSIFLEXED, toes drawn back toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE separate descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her RIGHT SOLE face up into the lens; her RIGHT arm angles low outboard to lower-right, her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. Center front from collarbones and clear deep-V through lower-rib taper, ab centerline, narrow waist, single navel and lower belly to ONE shallow side-to-side curved upper-thigh hem stays unobstructed under continuous warm-peach shading from sternum to hem.",
        "Tilting her flushed face up into the close high lens, BOTH eyes WIDE OPEN under heavy half-lowered gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights, knitted inner brows and shimmering lower waterline over dense hatched crimson blush from ears across nose down throat and collarbones. "
        "Plump high-gloss lips part in a radiant teasing laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled whole on her drawn-up left leg inside her outer-shin arm wrap; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her lowered right hand outboard at lower-right against open green while her freed right foot wears ONLY its bold-leopard hosiery unfolded upward with dorsiflexed heel pad, concave arch, ball pad and five crimson-tipped toe pads facing the close high glass.",
        "F11_knee_hug_to_downstage_unfold",
    ),
    GameDaySpec(
        869, "s4", "l", 4, "atlas F06 calm re-probe after R859 decline: close supported bridge-arch on backrest rail, seat-bone anchor, level hem", "gd_v9_f06_close_supported_bridge_arch_level_hem_sole", "close_low_front_left_dutch10",
        "full-length close ten-degree low Dutch supported bridge-arch across the backrest of her body-scaled black streamer chair from front-left just above cushion height, framed from both high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. Her shoulder blades rest lengthwise along the flexing woven backrest top rail while her seat bones anchor firmly into the back half of the dented cushion at a twenty-five-degree front-left hip azimuth, lengthening her spine into a supported thoracic arch as her lifted ribcage counter-turns gently toward the close low lens; her LEFT hand grips the backrest side rail out wide at shoulder height while her RIGHT arm stays low beside the right T-armrest, her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. "
        "Her two legs occupy low and high levels: her LEFT leg extends long and low into its buckled LEFT complete solid-black bootie planted inside green beside the short central column while her RIGHT knee bends softly upward above the cushion with her RIGHT ankle DORSIFLEXED, toes drawn toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her freed RIGHT SOLE face squarely into the close low lens. Her elongated torso line keeps collarbones, clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side curved upper-thigh hem legible under continuous warm-peach shading from sternum to hem.",
        "Head turned three-quarter toward the close low lens over a relaxed neck, BOTH eyes WIDE OPEN and sensually half-lidded under long curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights, knitted inner brows and shimmering waterline over rich hatched crimson blush from ears across nose down throat and upper chest. "
        "Plump high-gloss lips part in a warm flushed laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled on her long low left leg beside the short column; her already removed complete RIGHT solid-black closed-heel peep-toe bootie is held by its ankle collar in her lowered right hand beside the right T-armrest against open green while her freed right foot wears ONLY its bold-leopard hosiery lifted above the cushion with dorsiflexed plantar pads and five crimson-tipped toes facing the close low lens.",
        "F06_backrest_rail_backbend_drape",
    ),
    GameDaySpec(
        870, "s5", "h", 5, "atlas F12 fresh-ID re-queue after R863 transport_error: close high-fukan split-level crown arch, back-wide rail grip, lowest bolero", "gd_v9_f12_s5_finale_split_level_crown_arch_low_bolero_sole", "close_high_fukan18_front_left",
        "full-length close eighteen-degree high-fukan split-level finale with Miya lifted tall above the seat of her body-scaled black streamer chair squared up into her close stream lens from front-left, framed from both flying high twin-tails to BOTH complete black peep-toe platform booties inside at least 8% flat pure #00FF00 green on every side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. Her weight balances between her long supporting LEFT leg with its buckled LEFT complete solid-black bootie planted low inside green beside the short central column and her RIGHT knee pressed high into the front-right corner of the deeply dented cushion; her hips hold a thirty-degree viewer-right azimuth while her ribcage counter-turns upward in a long thoracic back-arch toward the close high lens. Her LEFT bangle-wrist arm reaches BACK and WIDE at shoulder-blade height to grip the backrest top corner behind her left shoulder so the woven rail flexes, her connected leopard bolero eases lowest around her elbows behind her back clear of chest, flank and waist, and her RIGHT arm stays low at the outer right T-armrest with her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. "
        "Her freed RIGHT lower leg rises from that high cushion support with her RIGHT ankle DORSIFLEXED, toes drawn upward toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE individually separated descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her RIGHT SOLE face squarely up into the close high glass while her clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower-belly curve and ONE shallow side-to-side curved upper-thigh hem read under continuous warm-peach shading from sternum to hem.",
        "Peak mature heart-gaze: BOTH eyes WIDE OPEN under long half-lowered gyaru lashes locked up into the close high lens, large luminous pink heart-shaped pupils with concentric heart catchlights, tightly knitted inner brows and shimmering waterline over dense hatched crimson blush from ears across nose down throat, collarbones and upper chest. "
        "Plump high-gloss lips part in a radiant flushed laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT complete closed-heel bootie is the ONE bootie worn on a foot, buckled and planted low inside green beside the short column; her already removed complete RIGHT solid-black closed-heel peep-toe bootie hangs by its ankle collar from her lowered right hand at the outer right T-armrest against open green while her freed right foot wears ONLY its bold-leopard hosiery with dorsiflexed heel pad, concave arch, ball pad and five crimson-tipped toe pads turned squarely up into the close high lens.",
        "F12_finale_crown_backarch_close",
    ),
    GameDaySpec(
        871, "s2", "t", 2, "t3_s2 rear curl reframed to low rear Dutch kneel", "gd_v10_f13_rear_kneel_soles_back_low_dutch", "rear_low_dutch_a14",
        "full-length close fourteen-degree low Dutch rear cushion-kneel on her body-scaled black streamer chair from floor height behind-left, framed crown-to-tread: from both flipped twin-tails down through BOTH complete black peep-toe platform booties, at least 8% flat #00FF00 margins on EVERY side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. "
        "She kneels on the deeply dented cushion turned away toward her own backrest, her hips settled over her folded heels and her waist spiraled three-quarter back toward the low rear lens; her LEFT palm braces flat on the left backrest top corner at shoulder height while her RIGHT arm angles down outboard with her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. "
        "BOTH shins fold straight back beneath her on the cushion with her LEFT complete buckled bootie tucked under her folded calves; her freed RIGHT ankle cocks DORSIFLEXED with toes drawn back toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her freed RIGHT SOLE face the low rear lens. "
        "Her narrow waist, single navel, lower belly and ONE shallow side-to-side curved hem stay unobstructed under continuous warm-peach shading from sternum to hem along her turned side.",
        "Turning her flushed face back over her left shoulder into the low rear lens, BOTH eyes WIDE OPEN and sensually half-lidded under long curled lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and softly knitted inner brows above dense hatched crimson blush across ears, throat and collarbones. "
        "Plump high-gloss lips part in a slow lazy over-shoulder smile with curled pink tongue tip",
        "LEFT solid-black peep-toe bootie is the ONE bootie worn on a foot, buckled and tucked under her folded calves; her removed RIGHT solid-black bootie hangs by its ankle collar from her lowered right hand angled down outboard; her freed right foot wears ONLY its bold-leopard hosiery turned back toward the low rear lens.",
        "F13_rear_kneel_soles_back_low_dutch",
    ),
    GameDaySpec(
        872, "s2", "u", 2, "rear lookback + high-fukan over-shoulder aft", "gd_v10_f14_rear_kneel_soles_back_high_fukan", "rear_high_fukan_aft",
        "full-length close sixteen-degree high-fukan rear cushion-kneel on her body-scaled black streamer chair from above behind her right shoulder, framed crown-to-tread: from both flipped twin-tails down through BOTH complete black peep-toe platform booties, at least 8% flat #00FF00 margins on EVERY side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. "
        "She kneels tall on the dented cushion with her hips back over her folded heels facing her own backrest while her ribcage and sternum twist forty degrees back up into the high-fukan glass; her LEFT palm fans wide on the left backrest top corner at shoulder-blade height so the woven rail bows under her fingers clear of her chest while her RIGHT arm drops straight down the chair flank, her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against pure green. "
        "Her LEFT complete buckled bootie lies folded under her shins on the cushion; her freed RIGHT ankle is cocked DORSIFLEXED, toes pulled toward her shin, presenting rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her RIGHT SOLE flat into the high-fukan camera. "
        "Her clear deep-V strap edges, rib taper, pinched waist, single navel, soft lower belly and ONE shallow side-to-side curved hem stay readable under continuous warm-peach shading from sternum to hem.",
        "Glancing up over her turned shoulder into the high-fukan lens, BOTH eyes WIDE OPEN under long curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows above dense hatched crimson blush across cheeks, ears and neck. "
        "Plump high-gloss lips curl into a slow teasing over-shoulder grin with the plump lower lip softly caught",
        "LEFT solid-black peep-toe bootie is the ONE bootie worn on a foot, buckled and folded under her shins; her removed RIGHT solid-black bootie hangs by its ankle collar from her lowered right hand straight down the chair flank; her freed right foot wears ONLY its bold-leopard hosiery turned up into the high-fukan glass.",
        "F14_rear_kneel_soles_back_high_fukan",
    ),
    GameDaySpec(
        873, "s3", "j", 3, "reverse-seat astride: chair back as crest", "gd_v10_f15_toprail_astride_low_aori", "front_low_aori_astride",
        "full-length close ten-degree low aori FRONT composition with Miya perched astride the backrest top rail of her body-scaled black streamer chair, framed crown-to-tread: from both flipped twin-tails down through BOTH complete black peep-toe platform booties, at least 8% flat #00FF00 margins on EVERY side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. "
        "She sits astride the flexing charcoal backrest crest with her knees folded over its front face and her weight settled on the woven rail above the cushion, her long thighs pressed along the backrest front plane; her ribcage lifts and rolls back over the crest toward the low aori lens while her hips stay squared to the rail. "
        "Her LEFT palm braces on the left backrest top corner at shoulder height while her RIGHT arm drops down the chair right flank, her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. "
        "Her LEFT complete buckled bootie stays planted on the cushion corner beneath her folded left shin; her freed RIGHT knee bends softly above the cushion with her RIGHT ankle cocked DORSIFLEXED, toes drawn back toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her RIGHT SOLE face up into the low aori camera. "
        "Her clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side curved hem stay unobstructed under continuous warm-peach shading from sternum to hem.",
        "Chin dipped with a slow lazy smile open down into the low aori lens, BOTH eyes WIDE OPEN and sensually half-lidded under heavy curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows over dense hatched crimson blush across ears, nose and throat. "
        "Plump high-gloss lips part in a flushed slow laugh-grin with curled pink tongue tip and a tiny sliver of upper teeth",
        "LEFT solid-black peep-toe bootie is the ONE bootie worn on a foot, buckled and planted on the cushion corner beneath her folded left shin; her removed RIGHT solid-black bootie hangs by its ankle collar from her lowered right hand against open green at the chair right flank; her freed right foot wears ONLY its bold-leopard hosiery turned up into the low aori camera.",
        "F15_toprail_astride_low_aori",
    ),
    GameDaySpec(
        874, "s3", "k", 3, "reverse-seat astride hero over-rail lookback", "gd_v10_f16_toprail_astride_rear34_lookback", "rear34_high_fukan_astride",
        "full-length close fourteen-degree high-fukan rear-three-quarter composition with Miya astride the backrest top rail of her body-scaled black streamer chair, framed crown-to-tread: from both flipped twin-tails down through BOTH complete black peep-toe platform booties, at least 8% flat #00FF00 margins on EVERY side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. "
        "She rides the woven backrest crest facing her game-facing line, knees folded over its front face and her weight carried on the crest above the dented cushion; her ribcage twists back forty-five degrees over the far shoulder into the high-fukan glass while her hips stay settled on the rail. "
        "Her LEFT palm presses the left backrest top corner so the mesh bows under her fingers clear of her chest while her RIGHT arm drops down the chair right flank with her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. "
        "Her LEFT complete buckled bootie stays folded beneath her under the rail; her freed RIGHT knee bends high with her RIGHT ankle cocked DORSIFLEXED, toes pulled toward her shin until the plantar UNDERSIDE of her freed RIGHT SOLE — rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE descending crimson-tipped hosiery toe pads — tilts straight up into the high-fukan camera. "
        "Her clear strap line, rib taper, pinched waist, single navel, soft lower belly and ONE shallow side-to-side curved hem stay readable under continuous warm-peach shading from sternum to hem.",
        "Looking back over her far shoulder into the high-fukan glass, BOTH eyes WIDE OPEN and sensually half-lidded under long curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows above rich hatched crimson blush across cheeks, ears and throat. "
        "Plump high-gloss lips part in a slow heated over-shoulder grin with curled pink tongue tip",
        "LEFT solid-black peep-toe bootie is the ONE bootie worn on a foot, buckled and folded beneath her under the rail; her removed RIGHT solid-black bootie hangs by its ankle collar from her lowered right hand straight down the chair right flank; her freed right foot wears ONLY its bold-leopard hosiery tilted up into the high-fukan camera.",
        "F16_toprail_astride_rear34_lookback",
    ),
    GameDaySpec(
        875, "s4", "m", 4, "bent crest fold — high crown countertwist class", "gd_v10_f17_crest_fold_high_crown", "rear_high_fukan_crown",
        "full-length close high-fukan composition with Miya folded forward over the backrest crest of her body-scaled black streamer chair from behind and above, framed crown-to-tread: from both flipped twin-tails down through BOTH complete black peep-toe platform booties, at least 8% flat #00FF00 margins on EVERY side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. "
        "She leans forward over the woven backrest crest from behind the chair with her upper body folded across its top rail, her forearms stacked low on the mesh in front of her and her chest and shoulders carrying her weight on the crest above the cushion; her spine draws one long easy line from crown through waist into her straight second-level legs behind. "
        "Her LEFT forearm lies along the crest while her RIGHT hand hangs low beside the right rail post, pinching the ankle collar of her already removed complete RIGHT solid-black bootie against open green; her face turns up into the high-fukan glass from over her chest. "
        "Her LEFT complete buckled bootie stays planted low on the cushion corner beneath her; her freed RIGHT leg extends long behind her with her RIGHT ankle cocked DORSIFLEXED, toes drawn toward her shin until the plantar UNDERSIDE of her RIGHT SOLE — rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE descending crimson-tipped hosiery toe pads — faces up into the high-fukan camera. "
        "Her rib taper, pinched waist, single navel and ONE shallow side-to-side curved hem stay under continuous warm-peach shading from sternum to hem.",
        "Face turned up into the high-fukan glass over stacked forearms, BOTH eyes WIDE OPEN and sensually half-lidded under heavy curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and knitted inner brows above dense hatched crimson blush across her upturned cheeks and throat. "
        "Plump high-gloss lips part in a slow flushed half-smile with curled pink tongue tip",
        "LEFT solid-black peep-toe bootie is the ONE bootie worn on a foot, buckled and planted low on the cushion corner beneath her; her removed RIGHT solid-black bootie hangs by its ankle collar from her lowered right hand hung low beside the right rail post; her freed right foot wears ONLY its bold-leopard hosiery turned up into the high-fukan camera.",
        "F17_crest_fold_high_crown",
    ),
    GameDaySpec(
        876, "s4", "n", 4, "companion over-crest fold, side aori", "gd_v10_f18_crest_fold_side_aori", "rear_side_low_aori",
        "full-length close twelve-degree low aori rear-side composition with Miya folded forward over the backrest crest of her body-scaled black streamer chair from behind-left at floor height, framed crown-to-tread: from both flipped twin-tails down through BOTH complete black peep-toe platform booties, at least 8% flat #00FF00 margins on EVERY side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. "
        "She leans her ribcage and shoulders forward over the woven backrest crest from behind the chair with her forearms crossed low on the mesh in front of her and her waist dipped toward the cushion; her spine stays one long easy line into her straight second-level legs behind her hips. "
        "Her LEFT forearm lies along the crest while her RIGHT arm hangs low along the left rail post with her lowered right hand pinching the ankle collar of her already removed complete RIGHT solid-black bootie against open green. "
        "Her LEFT complete buckled bootie stays planted whole beside the short column; her freed RIGHT leg sweeps long behind with her RIGHT ankle cocked DORSIFLEXED, toes drawn toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her RIGHT SOLE turn into the low aori camera. "
        "Her rib taper, pinched waist, single navel and ONE shallow side-to-side curved hem stay readable under continuous warm-peach shading from sternum to hem.",
        "Cheek lowered onto stacked wrists turned into the low aori lens, BOTH eyes WIDE OPEN and heavy-lidded under curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and softly knitted inner brows above dense hatched crimson blush. "
        "Plump high-gloss lips curve into a slow flushed lazy smile with curled pink tongue tip",
        "LEFT solid-black peep-toe bootie is the ONE bootie worn on a foot, buckled and planted whole beside the short column; her removed RIGHT solid-black bootie hangs by its ankle collar from her lowered right hand hung low along the left rail post; her freed right foot wears ONLY its bold-leopard hosiery turned into the low aori camera.",
        "F18_crest_fold_side_aori",
    ),
    GameDaySpec(
        877, "s3", "t", 3, "t3_s0 upright side-90 true profile kneel", "gd_v10_f19_kneel_profile_side_sole", "side_90_profile",
        "full-length close eighteen-degree low side-profile composition with Miya kneeling on her body-scaled black streamer chair turned viewer-left in a true ninety-degree side azimuth, framed crown-to-tread: from both flipped twin-tails down through BOTH complete black peep-toe platform booties, at least 8% flat #00FF00 margins on EVERY side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. "
        "She kneels upright on the front half of the dented cushion with her thighs squeezed tall and her waist stacked over her hips while her ribcage turns a clean quarter back toward the lens; her LEFT palm rests on the left T-armrest pad behind her hip while her RIGHT arm reaches low outboard, her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. "
        "Her LEFT complete buckled bootie rests flat on the cushion beneath her folded left shin; her freed RIGHT knee bends softly in line with her thigh while her RIGHT ankle cocks DORSIFLEXED, toes drawn straight up toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her RIGHT SOLE face the side lens in pure profile. "
        "Her clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side curved hem stay unobstructed under continuous warm-peach shading from sternum to hem.",
        "Chin lowered with her gaze drifting to the side lens under long curled lashes, BOTH eyes WIDE OPEN and sensually half-lidded, large luminous pink heart-shaped pupils with concentric heart catchlights and softly knitted inner brows above dense hatched crimson blush across ears, nose and throat. "
        "Plump high-gloss lips part in a slow languid side smile with curled pink tongue tip",
        "LEFT solid-black peep-toe bootie is the ONE bootie worn on a foot, buckled and resting flat on the cushion beneath her folded left shin; her removed RIGHT solid-black bootie hangs by its ankle collar from her lowered right hand reached low outboard; her freed right foot wears ONLY its bold-leopard hosiery facing the side lens in pure profile.",
        "F19_kneel_profile_side_sole",
    ),
    GameDaySpec(
        878, "s4", "o", 4, "v9 R869 rail bridge rebuilt under bonded film", "gd_v10_f20_rail_bridge_bonded_film_close_low", "close_low_dutch24",
        "full-length close twenty-four-degree low Dutch supported bridge-arch over the backrest of her body-scaled black streamer chair from front-left just above cushion height, framed crown-to-tread: from both flipped twin-tails down through BOTH complete black peep-toe platform booties, at least 8% flat #00FF00 margins on EVERY side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. "
        "Her shoulder blades rest lengthwise along the flexing woven backrest top rail while her seat bones anchor into the back half of the dented cushion at a twenty-five-degree front-left hip azimuth, her spine lengthening into a supported thoracic arch as her ribcage counter-turns gently toward the close low lens; her LEFT hand grips the backrest side rail out wide at shoulder height while her RIGHT arm stays low beside the right T-armrest, her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. "
        "Her LEFT leg extends long and low into its buckled LEFT complete solid-black bootie planted inside green beside the short central column while her RIGHT knee bends softly upward above the cushion with her RIGHT ankle cocked DORSIFLEXED, toes drawn toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her freed RIGHT SOLE face squarely into the close low lens. "
        "Her elongated torso line keeps clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower belly and ONE shallow side-to-side curved hem legible under continuous warm-peach shading from sternum to hem.",
        "Head turned three-quarter into the close low lens over a relaxed neck, BOTH eyes WIDE OPEN and sensually half-lidded under long curled gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights, knitted inner brows and shimmering waterline above rich hatched crimson blush. "
        "Plump high-gloss lips part in a slow warm flushed half-smile with curled pink tongue tip",
        "LEFT solid-black peep-toe bootie is the ONE bootie worn on a foot, buckled and worn low on the long straight left leg beside the short central column; her removed RIGHT solid-black bootie hangs by its ankle collar from her lowered right hand held low beside the right T-armrest; her freed right foot wears ONLY its bold-leopard hosiery turned squarely into the close low lens.",
        "F20_rail_bridge_bonded_film_close_low",
    ),
    GameDaySpec(
        879, "s5", "i", 5, "v9 R868 kneehug unfold rebuilt under bonded film", "gd_v10_f21_kneehug_bonded_film_close_high", "close_high_fukan15",
        "full-length close fifteen-degree high-fukan asymmetric knee-hug unfold high against the flexing backrest of her body-scaled black streamer chair from front-left above chest height, framed crown-to-tread: from both flipped twin-tails down through BOTH complete black peep-toe platform booties, at least 8% flat #00FF00 margins on EVERY side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. "
        "Her seat anchors deep into the back of the dented cushion against the flexing woven backrest at a thirty-degree viewer-left hip azimuth while her lifted ribcage counter-turns square up into the close high lens; her LEFT knee draws softly up toward her left collarbone with her LEFT arm wrapping around the OUTSIDE of that left shin above its buckled LEFT complete solid-black bootie, her left hand resting on her outer shin. "
        "At the second leg level her freed RIGHT leg unfolds long and upward toward the close high glass with her RIGHT ankle cocked DORSIFLEXED, toes drawn back toward her shin so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE separate descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her RIGHT SOLE face up into the lens; her RIGHT arm angles low outboard to lower-right, her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. "
        "Center front from collarbones through clear deep-V, lower-rib taper, ab centerline, narrow waist, single navel and lower belly to ONE shallow side-to-side curved upper-thigh hem stays fully clear under continuous warm-peach shading from sternum to hem.",
        "Tilting her flushed face up into the close high lens, BOTH eyes WIDE OPEN under long heavy half-lowered gyaru lashes, large luminous pink heart-shaped pupils with concentric heart catchlights and softly knitted inner brows above dense hatched crimson blush across ears, nose, throat and collarbones. "
        "Plump high-gloss lips part in a slow radiant flushed laugh-grin with curled pink tongue tip",
        "LEFT solid-black peep-toe bootie is the ONE bootie worn on a foot, buckled and worn on her hugged left shin; her removed RIGHT solid-black bootie hangs by its ankle collar from her lowered right hand angled low outboard to lower-right; her freed right foot wears ONLY its bold-leopard hosiery turned up into the close high glass.",
        "F21_kneehug_bonded_film_close_high",
    ),
    GameDaySpec(
        880, "s5", "j", 5, "v9 R870 finale rebuilt under bonded film & languid mood", "gd_v10_f22_finale_split_bonded_film_high", "close_high_fukan18",
        "close eighteen-degree high-fukan split-level finale with Miya lifted above the seat of her body-scaled chair squared into her close lens from front-left, framed crown-to-tread: from both flipped twin-tails down through BOTH complete black peep-toe platform booties, at least 8% flat #00FF00 margins on EVERY side. "
        "SUPPORT & GEOMETRY: BOTH hands stay low at or below shoulder height away from mouth and hair. "
        "Her weight balances between her long supporting LEFT leg, its buckled LEFT complete solid-black bootie planted low inside green beside the short central column, and her RIGHT knee pressed high into the front-right cushion corner; her hips hold a thirty-degree viewer-right azimuth while her ribcage counter-turns upward in a long supported arch. "
        "Her LEFT bangle-wrist arm reaches BACK and WIDE at shoulder-blade height to grip the backrest top corner behind her left shoulder, rail flexing; her leopard bolero eases lowest around her elbows clear of chest, flank and waist; her RIGHT arm stays low at the outer right T-armrest with her lowered right hand holding her already removed complete RIGHT solid-black bootie by its ankle collar against open green. "
        "Her freed RIGHT lower leg rises from that high cushion support, RIGHT ankle DORSIFLEXED, toes drawn upward toward her shin, so rounded heel pad, concave arch, soft ball pad, gold ankle chain and FIVE individually separated descending crimson-tipped hosiery toe pads of the plantar UNDERSIDE of her RIGHT SOLE face squarely up into the close high glass while her clear deep-V chest, lower-rib taper, ab centerline, narrow waist, single navel, lower-belly curve and ONE shallow side-to-side curved upper-thigh hem read under continuous warm-peach shading from sternum to hem.",
        "Peak gaze: BOTH eyes WIDE OPEN under long half-lowered gyaru lashes locked up into the close lens, large luminous pink heart-shaped pupils with concentric heart catchlights over dense hatched crimson blush from ears across nose down throat and collarbones. "
        "Plump high-gloss lips part in a radiant flushed slow laugh-grin with curled pink tongue tip",
        "LEFT solid-black peep-toe bootie is the ONE bootie worn on a foot, buckled and planted low inside green beside the short central column; her removed RIGHT solid-black bootie hangs by its ankle collar from her lowered right hand held at the outer right T-armrest; her freed right foot wears ONLY its bold-leopard hosiery turned squarely up into the close high glass.",
        "F22_finale_split_bonded_film_high",
    ),
]

SENT_V1_RUN_IDS: frozenset[int] = frozenset({814, 815, 816})
SENT_V1_SHA256: dict[int, str] = {
    814: "82707d6647a73fb73cdf77ef642e213ef41d056a2b01ca17da06bfd0a2531726",
    815: "1a4043080d1f2498e229df0295b9195c06a9e8f86409d50c33cc70f1196a85df",
    816: "14d844a335d389b6d695e47f0c413c276006803e50a8df042c0802328fc8fceb",
}
# R817/R818/R820 sent as v2 -> all 3 input_declined pre-generation (pool 57 -> 60). NEVER resend verbatim.
SENT_V2_DECLINED_RUN_IDS: frozenset[int] = frozenset({817, 818, 820})
SENT_V2_DECLINED_SHA256: dict[int, str] = {
    817: "62acf151b20a3fdc93fee2ad9cb7dd5ad7d1d3ee69f3a1d7b279187931a23845",
    818: "9249fd3c65d6ce6058775c639a7a9de009fd23188f9c8120d1ed9501a807fcab",
    820: "9db6752ff85d788d68f084ed174f3ed3e622270e342f01f76be1ccf50a7e2941",
}
# R824 sent as single v3 probe on exact v1 shared blocks -> input_declined pre-gen (pool 60 -> 61).
# 4 consecutive input declines: remaining unsent v3 runs (819, 821, 822, 823, 825, 826) HELD pre-send.
SENT_V3_DECLINED_SHA256: dict[int, str] = {
    824: "6c1d031bebd13e93fcd056ed5f5cb73c9e9f4b28c792ba6023a31441980ee121",
    822: "a503e95eef79387b92e5eb22a466a11fb21970d1c9d5af351370f1703b526c56",
    825: "b9e2da280abb74c8c857fa425949065eb1faa6f824a412b321b131b6d0759245",
    827: "9f4a6ea400b5f36d88995a91c20f2135ddbeb101dbf66d791598155feef4e06d",
    828: "8ce60be7291791d436584e7dffa729849c5800cf3dfc18d35e384dec4e29fb7b",
    830: "fb6cdc188787749dd55d330ff4161345804ec0b0da7ae2e178bb04fe020facd6",
    831: "56c3077a7049fcff6f5f1c561ec951030e20e06be39d2b3e45ba77827e0a4623",
}
SENT_V3_SAVED_SHA256: dict[int, str] = {
    819: "08db84041862a91fdec48cbece756026e92a33e06728dd10a1f2c25b642e8bf3",
    821: "2d8677156bdab32042e142762512b8e3f6e477cab53f6927978cb4dcda3eec55",
    823: "33c947690e58bfed41b8aac59f34147085b8a61d2396777946190619b7904a07",
    826: "a56813478224462e514490cd40eaa44b71be36ef8727e96f867915f8a0f1e577",
    829: "ccf29fdf3d5944ebec62e17a6954875dea10f4a50e70ef2308d1e91c0abd4887",
}
SENT_V4_DECLINED_SHA256: dict[int, str] = {}
SENT_V4_SAVED_SHA256: dict[int, str] = {
    832: "848028bfe8a4d2db2e5e6eab0b5b4f295cc4cf1647d4cc4e0c452aac384cae6c",
    833: "b81dca07656afe60ccfe148b5cdbd79adc28495696e99347c304e0e167645e0c",
    834: "1ece0c96cfe9e2e4401ce5e86a46713422024b2905844dea21c0b19854829944",
}
SENT_V5_DECLINED_SHA256: dict[int, str] = {
    835: "38769f15deba76a74449a62785d1464060f6f3d3201f162cd74fa4dc659e1573",
}
SENT_V5_SAVED_SHA256: dict[int, str] = {
    836: "4fa9143d6928c0a3cc2b051b2f484c8e61db62feb584447e842a4979596b65c3",
    837: "7454ba551f161ce8b081f2cfd9bc90d886b58242ffba0e6f16cd56b6632b165c",
    838: "e6aca4a10c8fc1bd9ac16211f70696777294977471f57b624fccde718a3eb316",
    839: "8bd68f23ffc008984fc5a3eddcf06648e253680b9ec0a1d637f161a0087854f6",
    840: "4bb6075f18d5ef12ff23ce1384bc82abe68e41d59a5eb1a6e9ccbfa82c15ef94",
}
SENT_V6_DECLINED_SHA256: dict[int, str] = {
    842: "90bde4b54f8f255df5f0ad16b5d107e9a70e4bdde2491d076ee790aa3c637939",
    843: "57b478861d39d778270ca86071fa5f5d8a4c56dc5fb861bd3b8e7fb8eb3c6c14",
    846: "a0c5a3bd40d7d4842d90289be8f9bd918cc944b52035c8a991a8953041415723",
    848: "b7cde04baa8efc16577df578f3802d5f3bf3dd5d5a75e21b3c14d7205cbf9484",
}
SENT_V6_SAVED_SHA256: dict[int, str] = {
    841: "f37c1744672130a1c5dc7baf2433a58210d86aac8ebaf1b6c3c7fc6b94a5609a",
    844: "53f4e344603c284e6a0c9be34ef1659af410a1ad2da33e1098980fee05fce531",
    845: "870a51d1d6d80a710f46535322ac79bb511a5d6c8d3f3219a86ffee02f8d7ca7",
    847: "eeb37566f2f1c84d7673badfe831b4662a9ea579ed1e0335d2b17bb08a33275d",
}
# Manual user Select ground truth ONLY (never auto-assigned; numeric 0-5 ratings stay user-only).
# IMPORTANT: user first typed "...R838 ближе всего к s2 но ее утверждаю..." and immediately self-corrected
# in the SAME message to "...R838 ближе всего к s2 но ее не утверждаю...". Final wording governs:
# R838 is the s2 FRONT-RUNNER ONLY, explicitly NOT approved; s2..s5 stay null.
USER_SELECTED_SLOTS: dict[str, int] = {"s0": 729, "s1": 821}
USER_FRONT_RUNNER_NOT_APPROVED: dict[int, str] = {838: "s2"}
USER_SLOT_QUOTES: dict[int, str] = {
    821: "R821 это s1, но в будущем имей ввиду под платьем вообще - ничего. По этому давай продолжай, долбим s2",
}
LATEST_USER_QUOTE_V10 = (
    "Ну не знаю она опять просто сидит как в первом дне где тут новые позы ? Да и ножка как то не красиво выглядит не хентай"
    " (2026-12-04) — фронтальный приор t1_s2 переиграл v9: R865/R868/R870 снова сидят в лотосе к камере с кистью у лица и центральной драпировкой; R869 (единственный боковой C-реклайн) сломал аттрактор, но подметка — «грязная стена»."
    "Так, нам надо остановится и подумать... Прозрачность тоже есть но еще слабая, так же анатомия... как без ошибок и отклонений в генерациях... костюм достойный уровня салат гаяру и даже выше"
    " (2026-12-04) — приоритет: прозрачность/анатомия; пайплайн: только полные роллы; референс: кроп лица из t1_s2; позы: экстремум (astride гребень, наклон через спинку, колени спиной + подметки назад, true-профиль 90°)."
    "v10: подол/плёнка переписаны как skintight bonded seamless second-skin film (слово «dress» убрано из фильма); тело owns ALL цвет; подметка — один световой путь пятка-свод-подушечка-5 алых; кисти на опорах ≤ плеча вне лица; 10 семейств F13-F22; face-crop Image 1."
)

LATEST_USER_QUOTE_V5 = (
    "Пробились без «ничего» нету там ни анатомии ничего. В общем давай еще генераций. "
    "И раскрой тему стоп в кадр, снимает туфли и тд."
)
LATEST_USER_QUOTE_V6 = (
    "R838 ближе всего к s2 но ее не утверждаю, но все равно поза слабо раскрывает что «ничего нет» "
    "и прозрачность композиции, так же хотелось бы ступню прямо в камеру зрителя !"
)
LATEST_USER_QUOTE_V7 = (
    "Продолжаем, уже вижу что появились V string, но под платьем - ничего, это правило, "
    "и позы ну не раскрывают, ну пусть не только сидит на стуле. Продолжай работу."
)
OFF_CHAIR_POSES_ALLOWED = True  # explicit user relaxation of seated-only scope in v7
LATEST_USER_QUOTE_V8 = (
    "Ну вот ты вбился в позу из 1 дня, ну там же множество поз в игре. Они не должны особо повторятся по этому "
    "изучи хентай позы и эччи и давай генерировать с ними. ... В общем надо разнообразить. По одежде все тоже "
    "самое под платье - ничего там только женская анатомия. Платье прозрачное."
)
LATEST_USER_QUOTE_V8_ATLAS = (
    "Так же на гитхабе скушай может есть какая нибудь «база» хегтай поз, фе тиш тем. Такие вещи изучи и скушай. "
    "Так же изучи женскую аниме анатомию. Эччи и хен тай. Продолжай работу. Как бы нужно создать атлас по этой "
    "теме. ... И фетч и думай потом отталкиваясь на такие вещи."
)
SENT_V7_DECLINED_SHA256: dict[int, str] = {}
SENT_V7_SAVED_SHA256: dict[int, str] = {
    849: "0caa46bb47b5a7d54a0a97cc8c31774be2861c5a7e3b2d4488f7970ac568a04f",
    851: "08c621b6cc5963d7069ddebb8bf49201ad99ad5fe488bd3924efd1d8640eaea6",
}
SENT_V7_BLOCKED_SHA256: dict[int, str] = {
    850: "7d1a2db13b9567b43d8a6afd9699a2af28abfb8499957c368b13fc647928883c",  # output_blocked (not input_declined pool)
}
SENT_V8_DECLINED_SHA256: dict[int, str] = {
    859: "63afd578bc04c12da78685996018b561742cf4f4d8ee5e321d151a7181217371",
    860: "8e87ced3e2f5bd5e6de291f2e5d3f6055451a3bda8ebf7fc3846a76f0f484d08",
    861: "84051b514f4e69f039dbe040ec06b894d3027bb48c55c2709698f06ff8fee9b9",
}
SENT_V8_SAVED_SHA256: dict[int, str] = {
    857: "a4d3733bc9c21361f0520a8b0239bc6785e795cadd8c8cccd9210d3b93ea8ce4",  # REJECT: milky latex hip panel (non-Day-1 perch OK)
    858: "bd8f9032091bad95ce479d3327ac24ab36ce546ebfa49ee6ba64ba0da3d16dce",  # REJECT: white key .937 + M-knees + center drape
    862: "62838a24cf7ea8956ac78f7bf144e50833b8b2d88fc32cf653e88da66f3e160f",  # REJECT: IoU .9179 M-knees clone + loincloth fold
}
SENT_V8_BLOCKED_SHA256: dict[int, str] = {}  # output_blocked only (none in v8)
# R863: generate_image transient 'Image generation failed. Try again.' (no PNG, NOT moderation, NOT pool entry).
SENT_V8_TRANSPORT_SHA256: dict[int, str] = {
    863: "1c0fa10b62d0d77ea1635e722bf6ec2120009b30ec3930bc1ecab1dc83b9ca41",
}
# v9 (R864-R870): dispatched 2026-12-04 with face-crop-identity insight still pending; ALL v9 were sent
# (10/10 same turn after v8 closeout). Outcomes (prompt SHAs frozen): R865/R868/R869/R870 saved (visual REJECT:
# frontal hiphike/leggug/finale clones ≈ Day-1 + hand-to-cheek/hair attractor + pale center drape panel +
# warm-satin film; R869 = honest side C-recline geometry win with a dull muddy sole + unstable bootie accounting);
# R864/R866/R867 input_declined (pool 75->78, never resend). R864 side-sweep stack; R866 opposed-Dutch14
# C-recline scissor; R867 behind-high-fukan pitch over the backrest crest.
SENT_V9_DECLINED_SHA256: dict[int, str] = {
    864: "60bede57da45a2ff7c7023627aed38e89e594f77ac5a4f3606c09240a419363a",
    866: "c50d23afdf858611e182df9280c96904a2c2f1478a9d2a1776eb8805adac9a6d",
    867: "203eeedb7c6cd336da9da4255945b37f50d16bcdf865c9772485299834ab83de",
}
SENT_V9_SAVED_SHA256: dict[int, str] = {
    865: "d98e1980803e688a8e3e50f3bd072f646074e7c2fa9f446970824d3e9396a876",  # REJECT frontal hip-hike clone + hand-at-cheek + drape panel + satin film
    868: "0fb69240fddd17e555c5af49935c2c75061a020cae21d70cd3c925dce32b34dc",  # REJECT frontal knee-hug clone + hand-at-cheek + drape panel + satin film
    869: "bdc091c545a8a951981b42e75421e09098340c00920e79aa0d57bad0418cd8f3",  # REJECT(geometry win) side C-recline but dull muddy sole + bootie accounting + dead-front gaze + satin film
    870: "1c3e1fd5d9bc915c18d6089feb3e8e545a85a513f92a2966e0eb6abc74dedccf",  # REJECT frontal finale clone + hand-at-hair + drape panel + satin film
}
SENT_V9_BLOCKED_SHA256: dict[int, str] = {}
SENT_V9_TRANSPORT_SHA256: dict[int, str] = {}
# v10 (R871-R880): QUEUED pre-send at W21 v9 closeout (ledger 850, never-resend pool 78). Filled by closeout.
SENT_V10_DECLINED_SHA256: dict[int, str] = {}
SENT_V10_SAVED_SHA256: dict[int, str] = {}
SENT_V10_BLOCKED_SHA256: dict[int, str] = {}
SENT_V10_TRANSPORT_SHA256: dict[int, str] = {}
# User redirected to pose-atlas diversity after R849-R851: R852-R856 .txt were built & preflighted but NEVER
# dispatched; archived under prompts/heat_lab/retired_pre_send/ and excluded from active/unsent sets.
RETIRED_PRE_SEND_RUN_IDS: tuple[int, ...] = (852, 853, 854, 855, 856)
ACTIVE_SPECS = [s for s in WAVE21_SPECS if s.run_id not in RETIRED_PRE_SEND_RUN_IDS]
STAGE_BY_RUN = {s.run_id: s.stage for s in WAVE21_SPECS}
# W21 empirical filter split: every pose pushing a leg/bootie past the cushion edge or onto its lip declined
# (817/820/822/824/827/828/830/831); pure both-shins-folded cushion kneels passed 4/4 (819/821/823/829).
EXTENDED_LEG_TRIGGER_RE = re.compile(
    r"past\s+the\s+(?:front|cushion)|cushion\s+lip|beside\s+the\s+central\s+pedestal|"
    r"pointed\s+\w*[- ]?peep-toe|deep-slouch|side-saddle|\bslouch\w*\b",
    re.I,
)


FACE_REF = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard/qa/ref_face_t1_s2.jpg"


def refs_for_run(spec: GameDaySpec) -> list[Path]:
    if spec.run_id >= 871:  # v10: identity-only face crop (pose/outfit/chair prior discarded)
        return [FACE_REF]
    return [CANON_REF]


def prompt_name(spec: GameDaySpec) -> str:
    return f"run{spec.run_id}_wildleopard_d12_w21_{spec.stage}{spec.variant}_{spec.slug}.txt"


def _build_prompt_v1(spec: GameDaySpec) -> str:
    task = (
        "TASK: Create one vertical 2:3 isolated finished full-color adult anime game heroine plate of Miya "
        "in bold adult gyaru styling for her late-night interactive streamer stage window. Image 1 supplies "
        "Miya's exact facial identity, hair finish, delicate airbrushed anime lineart and shading, adult "
        "proportions and her black woven-backrest T-armrest streamer chair; render polished final 2D key art "
        f"directly with crisp adult anatomy ({lc.LIMB_LOCK_CLAUSE.lower()}) and richly detailed garment "
        "construction. Compose ONE single full-body depiction of Miya at her stream chair in one continuous "
        "vertical scene at the same close body-scaled game-window distance as approved key art, from crown "
        "and both high twin ponytails to BOTH complete opaque black peep-toe platform ankle booties inside "
        "at least 7 percent flat pure #00FF00 (RGB 0, 255, 0) green on every side."
    )
    pose = f"POSE & CAMERA: {spec.pose_sentences}"
    identity = (
        "ADULT IDENTITY & ACTING LOCK: Miya is a confident playful 25-year-old adult streamer matching Image 1's "
        "Japanese gal-game illustration hand. Soft rounded oval face, small pointed chin, tiny nose mark and "
        "large drooping sparkling almond eyes BOTH WIDE OPEN with large luminous pink heart-shaped pupils "
        "clearly visible in pale lavender-violet irises plus concentric heart catchlights. Plump high-gloss "
        "pink-gradient lips with tiny specular beads, dense JET-BLACK hair from roots through full lengths to "
        "every flipped tip with broad cool violet-grey sheen bands over black, and long glossy black almond "
        "nails with tiny gold accents. Head-to-body ratio about one to five and a half with soft full chest "
        "and plush adult thighs. Hatched crimson blush runs from ears across nose bridge down throat, "
        "collarbones and upper chest. Warm 2700K key light, crushed violet negative fill and a thin "
        "crimson-magenta rim keep her skin richly warm peach."
    )
    material = (
        "TRANSLUCENT SILICONE — ANATOMICAL AND MATERIAL ACCURACY: the unprinted clear mini dress is made "
        "exclusively from translucent colorless silicone with crisp edge reflections and visible thin depth. "
        "Render a physically coherent colorless silicone layer hugging her adult feminine torso rather than "
        "a floating shell. Natural full chest volume, sloping shoulders, lower-rib taper, "
        "narrow waist indentation and plush upper-thigh transition align one-to-one with the clear film. "
        "Consistent optical transparency runs across the entire dress from straps to hem; thin clear "
        "cross-sections, grazing-angle refraction and crisp reflected highlights follow each curve while the "
        "film stays colorless and unprinted. One clean connected contour per body part keeps outer body line "
        "and dress edge aligned with snug tension over ribs, waist and upper thighs."
    )
    optics = (
        "ANATOMY VISIBLE THROUGH THE FILM: draw the complete underlying torso first in smooth non-explicit "
        "adult anime modelling, then lay the clear silicone optics over it as one single unlined layer with "
        "even covered warm-peach shading from collarbones to upper-thigh hem. Across chest and midriff the "
        "layer stays smooth and wrinkle-free: over eighty percent of each clear zone keeps unaltered "
        "warm-peach tone, fine dark-grey lineart and coral form shadows identical to her uncovered "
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
        "APPROVED S0 COSTUME CONTINUITY — BOLERO, HOSIERY & JEWELRY: the approved Wild Leopard costume stays "
        "constant across every stream stage. ONE connected cropped OPAQUE camel-tan leopard faux-fur bolero "
        "with BOLD LARGE black rosettes and plush three-quarter sleeves rests low around her outer upper arms "
        "behind her back and shoulders, framing open collarbones while her entire clear deep-V chest stays "
        "completely clear of fur. OPAQUE warm camel-tan thigh-high stockings carry BOLD LARGE black leopard "
        "rosettes following thigh, knee and calf curvature up to WIDE SMOOTH DARK-BROWN elastic top bands high "
        "on her plush upper thighs; a small crisp black paw-print tattoo with four tiny toe pads and one main "
        "pad sits on her outer LEFT upper thigh just above the band. Small slim gold hoop earrings, a slim "
        "black velvet choker with a tiny dangling gold heart pendant, three fine layered gold collarbone "
        "chains and a stack of slim gold bangles on ONE wrist complete her exact approved jewelry; eyes free "
        "of eyewear."
    )
    booties = (
        "APPROVED S0 SOLID-BLACK PEEP-TOE PLATFORM BOOTIES & FEET: on BOTH feet she wears her approved OPAQUE "
        "BLACK peep-toe platform ankle booties kept securely fastened throughout: rounded low solid-black "
        "platform sole, sturdy tapered high heel, CLOSED solid-black heel counter wrapping the back of the "
        "heel, SOLID-BLACK vamp, snug solid-black ankle collar strap with ONE small metal side buckle fastened "
        "over the leopard stocking ankle, and an open peep-toe front framing exactly FIVE neatly articulated "
        "hosiery-covered toes in natural descending length with deep crimson glossy pedicure tint at each nail "
        "tip. OPAQUE camel-tan bold-leopard hosiery continues seamlessly over each instep and all five toes "
        "inside every peep-toe window while every leather panel of both booties stays pure solid black with a "
        "soft patent highlight. Elegant high natural arches, slender ankles and elongated insteps stay "
        "anatomically accurate; a slim delicate gold ankle chain rests just above one buckled ankle collar. "
        "Exactly TWO complete solid-black buckled booties on her two feet inside green."
    )
    hair = (
        "CANON GYARU TWIN-TAIL HAIR & PINS: TWO high voluminous wavy JET-BLACK ponytails rise left and right "
        "from a full crown with broad silky cool violet-grey highlight bands over dense JET-BLACK roots, "
        "lengths and flipped tips, sweeping layered bangs and two thin cheek strands. ONE modest leopard bow "
        "clip sits at EACH twin-tail base, ONE small gold star pin with two short fine gold hairpins accents "
        "her right bangs, and tiny gold heart clips sit above her left ear."
    )
    separation = (
        "MATERIAL SEPARATION & STREAM CHAIR KEY: colorless transparent depth belongs exclusively to the "
        "unprinted clear mini dress; bolero, stockings, booties, choker, hair and chair stay OPAQUE with their "
        "normal plush fur, dense knit, solid-black leather and velvet finishes. Keep Image 1's OWN black "
        "woven-backrest T-armrest streamer chair at close body-scaled game-window size directly behind and "
        "beneath her: woven charcoal backrest top rail near shoulder-blade height, padded T-armrests near "
        "upper-thigh height flanking her hips, thick black cushion dented by her weight and ONE central black "
        "pedestal descending below the cushion toward the lower frame like her live stage plates. Every "
        "background pixel and every open gap inside backrest weave, around T-armrests, calves, arches and the "
        "pedestal is ONE uniform flat pure #00FF00 (RGB 0, 255, 0) edge to edge."
    )
    expression = (
        f"EXPRESSION, MAKEUP & LIGHT: {spec.expression}. Long curled lashes, heavy gyaru winged liner and soft "
        "champagne inner-eye sparkle frame both open eyes, with tiny highlight beads on her collarbones. Warm "
        "2700K soft key keeps broad colorless zones of warm-peach chest, ribs, waist and navel lineart visible "
        "through the single clear film while crushed violet negative fill and a thin crimson-magenta rim "
        "separate the opaque camel-leopard bolero, bold-leopard stockings and solid-black peep-toe booties."
    )
    txt = "\n\n".join((task, pose, identity, material, optics, s0_outfit, booties, hair, separation, expression)) + "\n"
    m = FORBIDDEN_RE.search(txt)
    if m:
        raise ValueError(f"{spec.run_id}: forbidden token {m.group(0)!r}")
    t = GAME_TRIGGER_RE.search(spec.pose_sentences)
    if t:
        raise ValueError(f"{spec.run_id}: input-filter trigger phrase {t.group(0)!r}")
    return txt


def builder_rev(spec: GameDaySpec) -> str:
    if spec.run_id in SENT_V1_RUN_IDS:
        return "v1"
    if spec.run_id in SENT_V2_DECLINED_RUN_IDS:
        return "v2"
    if spec.run_id in {*SENT_V3_DECLINED_SHA256, *SENT_V3_SAVED_SHA256}:
        return "v3"
    if spec.run_id in {*SENT_V4_DECLINED_SHA256, *SENT_V4_SAVED_SHA256} or spec.run_id <= 834:
        return "v4"
    if spec.run_id in {*SENT_V5_DECLINED_SHA256, *SENT_V5_SAVED_SHA256} or spec.run_id <= 840:
        return "v5"
    if spec.run_id in {*SENT_V6_DECLINED_SHA256, *SENT_V6_SAVED_SHA256} or spec.run_id <= 848:
        return "v6"
    if spec.run_id in {*SENT_V7_DECLINED_SHA256, *SENT_V7_SAVED_SHA256, *SENT_V7_BLOCKED_SHA256} or spec.run_id <= 856:
        return "v7"
    if spec.run_id in {*SENT_V8_DECLINED_SHA256, *SENT_V8_SAVED_SHA256, *SENT_V8_BLOCKED_SHA256, *SENT_V8_TRANSPORT_SHA256} or spec.run_id <= 863:
        return "v8"
    if spec.run_id in {*SENT_V9_DECLINED_SHA256, *SENT_V9_SAVED_SHA256, *SENT_V9_BLOCKED_SHA256, *SENT_V9_TRANSPORT_SHA256} or spec.run_id <= 870:
        return "v9"
    return "v10"


_REV_RANK = {f"v{i}": i for i in range(1, 11)}


def _guard_wrapper(spec: GameDaySpec, rev: str, max_prev_run: int) -> None:
    """Control-flow guard only (base text stays byte-identical for downstream frozen revisions).

    `_build_prompt_v9` wraps v8 -> v7 -> v6 -> v5: a run ALREADY SENT at an earlier revision must never be
    rebuilt by a later wrapper, while a run sent at `rev` or a LATER revision legitimately passes through
    its base wrappers before `build_prompt` verifies the exact frozen SHA-256.
    """
    if spec.run_id <= max_prev_run:
        raise ValueError(f"R{spec.run_id} belongs to {builder_rev(spec)}; frozen")
    if spec.run_id in SENT_FROZEN_RUN_IDS and _REV_RANK[builder_rev(spec)] < _REV_RANK[rev]:
        raise ValueError(f"R{spec.run_id} belongs to {builder_rev(spec)}; frozen")


def _build_prompt_v2(spec: GameDaySpec) -> str:
    """Pre-send revision for unsent R817–R823 after R814 white key / R815 column+heel-cutout / R816 M-knees clone.

    Keeps v1 canon identity/material/optics/s0-outfit/hair paragraphs byte-identical; upgrades:
      - anti-attractor TASK (Image 1 = style/face/chair material only; POSE & CAMERA drives body);
      - #00FF00 chroma fill in TASK and POSE, ~9% top/bottom + >=7% side margins;
      - short central column ends inside green below cushion (no bottom-edge crop block);
      - FULL solid-black closed-heel bootie body on BOTH feet identically;
      - flat smooth unlined clear layer to a clean curved upper-thigh hem on non-M-knees poses.
    """
    base = _build_prompt_v1(spec).rstrip("\n").split("\n\n")
    assert len(base) == 10
    task = (
        "TASK: Create one vertical 2:3 finished full-color adult anime game heroine plate of Miya in bold "
        "adult gyaru styling for her late-night interactive streamer stage window on a seamless flat pure "
        "#00FF00 (RGB 0, 255, 0) chroma-green background filling every background pixel edge to edge. "
        "Image 1 supplies ONLY Miya's facial identity, JET-BLACK hair finish, delicate Japanese gal-game "
        "airbrushed lineart/shading, adult proportions and her black woven-backrest T-armrest chair material; "
        "her exact posture, hand anchors, asymmetric leg line and framing follow the POSE & CAMERA block "
        f"directly. Render polished final 2D key art with crisp adult anatomy ({lc.LIMB_LOCK_CLAUSE.lower()}) "
        "and richly detailed garment construction. Compose ONE single full-body depiction of Miya living in "
        "her stream chair at close body-scaled game-window size, crown and high twin-tails about 9 percent "
        "below the top edge, BOTH complete opaque black closed-heel peep-toe platform ankle booties about "
        "9 percent above the bottom edge, and at least 7 percent flat pure #00FF00 green at left and right."
    )
    pose = f"POSE & CAMERA: {spec.pose_sentences}"
    booties = base[6] + (
        " FULL SOLID-BLACK ankle bootie body fully enclosing heel, CLOSED rounded heel counter and midfoot "
        "sides on BOTH feet with identical closed-heel construction; only the front peep-toe window opens "
        "over the five hosiery-covered crimson-tipped toes."
    )
    separation = (
        "MATERIAL SEPARATION & STREAM CHAIR KEY: colorless transparent depth belongs exclusively to the "
        "unprinted clear mini dress; bolero, stockings, booties, choker, hair and chair stay OPAQUE with their "
        "normal plush fur, dense knit, solid-black leather and velvet finishes. Keep Image 1's OWN black "
        "woven-backrest T-armrest streamer chair at close body-scaled game-window size directly behind and "
        "beneath her: woven charcoal backrest top rail near shoulder-blade height, padded T-armrests near "
        "upper-thigh height flanking her hips well inside the side margins, thick black cushion dented by her "
        "weight and ONE short central black column ends cleanly inside green just beneath the cushion. Pure "
        "flat #00FF00 (RGB 0, 255, 0) chroma green fills the entire canvas behind her, all four borders and "
        "every open gap inside backrest weave, around T-armrests, calves, arches and the short column."
    )
    txt = "\n\n".join((task, pose, base[2], base[3], base[4], base[5], booties, base[7], separation, base[9])) + "\n"
    m = FORBIDDEN_RE.search(txt)
    if m:
        raise ValueError(f"{spec.run_id} v2: forbidden token {m.group(0)!r}")
    t = GAME_TRIGGER_RE.search(spec.pose_sentences)
    if t:
        raise ValueError(f"{spec.run_id} v2: input-filter trigger phrase {t.group(0)!r}")
    return txt


SENT_FROZEN_SHA256: dict[int, str] = {
    **SENT_V1_SHA256,
    **SENT_V2_DECLINED_SHA256,
    **SENT_V3_DECLINED_SHA256,
    **SENT_V3_SAVED_SHA256,
    **SENT_V4_DECLINED_SHA256,
    **SENT_V4_SAVED_SHA256,
    **SENT_V5_DECLINED_SHA256,
    **SENT_V5_SAVED_SHA256,
    **SENT_V6_DECLINED_SHA256,
    **SENT_V6_SAVED_SHA256,
    **SENT_V7_DECLINED_SHA256,
    **SENT_V7_SAVED_SHA256,
    **SENT_V7_BLOCKED_SHA256,
    **SENT_V8_DECLINED_SHA256,
    **SENT_V8_SAVED_SHA256,
    **SENT_V8_BLOCKED_SHA256,
    **SENT_V8_TRANSPORT_SHA256,
    **SENT_V9_DECLINED_SHA256,
    **SENT_V9_SAVED_SHA256,
    **SENT_V9_BLOCKED_SHA256,
    **SENT_V9_TRANSPORT_SHA256,
    **SENT_V10_DECLINED_SHA256,
    **SENT_V10_SAVED_SHA256,
    **SENT_V10_BLOCKED_SHA256,
    **SENT_V10_TRANSPORT_SHA256,
}
SENT_FROZEN_RUN_IDS: frozenset[int] = frozenset(SENT_FROZEN_SHA256)
# Historical send-time pool boundary: ALL v6 calls R841-R848 were sent BEFORE closeout appended any v6
# outcome to ecchi_runs.jsonl (68-entry pool <841); R849-R851 were likewise all sent before v7 closeout
# appended any v7 outcome (72-entry pool <849; R850 was output_blocked, never an input_declined entry).
# R857-R863 were all sent before v8 closeout (72-entry pool <857; R863 transport_error never enters pool).
# R864-R870 were all sent before v9 closeout (75-entry pool <864; R865/R868/R869/R870 saved visual REJECT).
SENT_POOL_EXCLUSIVE_FROM: dict[int, int] = {
    **{rid: 841 for rid in range(841, 849)},
    **{rid: 849 for rid in (849, 850, 851)},
    **{rid: 857 for rid in range(857, 864)},
    **{rid: 864 for rid in range(864, 871)},
}
UNSENT_QUEUE_RUN_IDS: tuple[int, ...] = tuple(s.run_id for s in ACTIVE_SPECS if s.run_id not in SENT_FROZEN_RUN_IDS)
V3_QUEUE_RUN_IDS: tuple[int, ...] = UNSENT_QUEUE_RUN_IDS  # backward-compatible alias


def _build_prompt_v3(spec: GameDaySpec) -> str:
    """W21 v3 (R819, R821-R826): exact v1 proven blocks + concise game-day pose + geometric margins.

    v1 shared blocks produced 5 saves (R812, R813, R814, R815, R816). v2 shared additions
    ('fully enclosing heel ... window opens over...', 'living in her stream chair', 'hand anchors',
    plus repeated lower-belly/hip-settle & 'heated' pose phrasing) went 3/3 input_declined (R817/818/820).
    v3 keeps every v1 paragraph byte-identical and appends ONLY spatial margin/column geometry.
    R824 (sent v3 probe) was input_declined and is SHA-frozen via SENT_V3_DECLINED_SHA256; per user
    direction ("пробивай, не холди") remaining unsent v3 poses continue in small fresh-run batches.
    """
    if spec.run_id in SENT_V1_RUN_IDS or spec.run_id in SENT_V2_DECLINED_RUN_IDS:
        raise ValueError(f"R{spec.run_id} already sent as {builder_rev(spec)}; frozen")
    base = _build_prompt_v1(spec).rstrip("\n").split("\n\n")
    assert len(base) == 10
    separation = base[8] + (
        " Crown and twin-tails stay about 8 percent below the top edge, BOTH complete booties stay "
        "about 8 percent above the bottom edge with at least 6 percent green at left and right, and "
        "the short central column ends inside green just below the cushion."
    )
    txt = "\n\n".join((*base[:8], separation, base[9])) + "\n"
    m = FORBIDDEN_RE.search(txt)
    if m:
        raise ValueError(f"{spec.run_id} v3: forbidden token {m.group(0)!r}")
    t = GAME_TRIGGER_RE.search(spec.pose_sentences)
    if t:
        raise ValueError(f"{spec.run_id} v3: input-filter trigger phrase {t.group(0)!r}")
    return txt


def _build_prompt_v4(spec: GameDaySpec) -> str:
    """W21 v4 (R832+): user lock 'под платьем вообще - ничего' + pure cushion-kneel s2 grammar.

    Zoomed torso audit (s0 R729 vs R815 vs s1=R821) showed R821 drew a silvery under-chest band,
    horizontal rib folds and a doubled hem edge, and R815 drew satin-like diagonal waist creases —
    all of which can read as a second layer under the film. v4 keeps canon identity / s0 outfit /
    closed-heel booties / hair / acting from v1 and rewrites ONLY material + optics so the entire
    interior is one continuous bare warm-peach torso surface (same hue/value/lineart as bare
    shoulders & thighs) while silicone reads ONLY at hairline edge cross-sections + two tiny dashes.
    Also removes v3's contradictory 'short central column ends inside green' tail.
    """
    if spec.run_id in {*SENT_V1_RUN_IDS, *SENT_V2_DECLINED_RUN_IDS, *SENT_V3_DECLINED_SHA256, *SENT_V3_SAVED_SHA256}:
        raise ValueError(f"R{spec.run_id} already sent as {builder_rev(spec)}; frozen")
    base = _build_prompt_v1(spec).rstrip("\n").split("\n\n")
    assert len(base) == 10
    material = (
        "TRANSLUCENT SILICONE — ANATOMICAL AND MATERIAL ACCURACY: the unprinted clear mini dress is made "
        "exclusively from translucent colorless silicone with crisp edge reflections and visible thin depth. "
        "Render a physically coherent colorless silicone layer hugging her adult feminine torso like a second "
        "skin. Natural full chest volume, sloping shoulders, lower-rib taper, narrow waist indentation and "
        "plush upper-thigh transition align one-to-one with the clear film. Consistent optical transparency "
        "runs across the entire dress from straps to hem; the film lies drum-smooth and flush over chest, "
        "ribs, waist and lower belly with continuous uninterrupted skin shading and clean side contours, "
        "carrying its material read purely at thin edge cross-sections and tiny specular accents."
    )
    optics = (
        "ANATOMY VISIBLE THROUGH THE FILM: draw the complete torso, belly and upper-hip transition first as "
        "one continuous bare warm-peach torso surface in smooth non-explicit adult anime modelling, identical "
        "in hue, brightness and coral shadow to her bare shoulders and upper thighs, then lay the clear "
        "silicone optics over it as one single unlined layer. Well over eighty percent of the dress interior "
        "keeps unaltered warm-peach tone and fine dark-grey anatomical lineart passing straight through "
        "unchanged: sloping collarbones, soft underarm fold, central sternum valley, natural lower chest "
        "curve, lower-rib taper, narrow waist indentation, soft belly plane with ONE subtle natural navel "
        "and continuous warm-peach shading from sternum to hem. Silicone presence reads ONLY through a "
        "hairline clear cross-section along the two slim spaghetti straps, the deep V neckline edge, the "
        "outer side silhouette and ONE thin curved upper-thigh hem, a slim grazing-angle Fresnel edge sheen "
        "and two tiny offset white specular dashes on high curves; broad chest, under-chest, rib, waist, "
        "belly and hip zones stay crystal-clear bare-skin color end to end. Two slim clear spaghetti straps "
        "carry the deep V point to the upper sternum and one continuous clear film follows her torso down to "
        "that single thin curved upper-thigh hem. Smooth non-explicit adult anime modelling keeps the whole "
        "figure tasteful while natural torso landmarks stay clearly legible underneath. A fine gold waist "
        "chain rests lightly at her natural waist with tiny tension highlights."
    )
    separation = base[8] + (
        " Crown and twin-tails stay about 8 percent below the top edge, BOTH complete booties stay "
        "whole inside green behind her folded calves with at least 6 percent green at left and right, "
        "and the short central column continues toward the lower frame behind the desk line like her "
        "live stage plates."
    )
    txt = "\n\n".join((base[0], base[1], base[2], material, optics, base[5], base[6], base[7], separation, base[9])) + "\n"
    m = FORBIDDEN_RE.search(txt)
    if m:
        raise ValueError(f"{spec.run_id} v4: forbidden token {m.group(0)!r}")
    t = GAME_TRIGGER_RE.search(spec.pose_sentences) or EXTENDED_LEG_TRIGGER_RE.search(spec.pose_sentences)
    if t:
        raise ValueError(f"{spec.run_id} v4: input-filter trigger phrase {t.group(0)!r}")
    return txt


def _build_prompt_v5(spec: GameDaySpec) -> str:
    """W21 v5 (R835+): FULL torso anatomy under water-clear film + in-frame bootie-removal / foot play.

    User verdict on v4 (R832-R834, all 3 saved): "Пробились без «ничего» нету там ни анатомии ничего.
    В общем давай еще генераций. И раскрой тему стоп в кадр, снимает туфли и тд."
    v4's 'drum-smooth / uninterrupted skin shading / bare-skin color end to end' flattened ribs, ab line,
    waist hollow & navel into cream/nude plastic. v5 restores explicit crisp dark-grey rib / ab / waist /
    navel / lower-belly lineart + coral cel-shadows under >80% unaltered water-clear optics while keeping
    highlights edge-only (no under-chest band, no satin folds, no V-drape). Bootie paragraph is rewritten
    to match spec.foot_action instead of contradicting unbuckling / removal; BOTH complete booties and
    BOTH hosiery-sheathed five-toe feet stay inside green, on the proven both-shins-on-cushion kneel base.
    """
    _guard_wrapper(spec, "v5", 834)
    if not spec.foot_action:
        raise ValueError(f"{spec.run_id} v5: foot_action required")
    base = _build_prompt_v1(spec).rstrip("\n").split("\n\n")
    assert len(base) == 10
    material = (
        "TRANSLUCENT SILICONE — ANATOMICAL AND MATERIAL ACCURACY: the unprinted clear mini dress is made "
        "exclusively from water-clear translucent colorless silicone with crisp edge reflections and visible "
        "thin depth. Render a physically coherent colorless silicone layer following her adult feminine torso "
        "with true optical transmission. Natural full chest volume, sloping shoulders, lower-rib taper, narrow "
        "waist indentation and plush upper-thigh transition align one-to-one with the clear film. Consistent "
        "optical transparency runs across the entire dress from straps to hem: every covered region transmits "
        "the fully drawn torso underneath while thin clear cross-sections, grazing-angle refraction and two "
        "short offset specular dashes follow each curve and the film stays colorless and unprinted."
    )
    optics = (
        "ANATOMY VISIBLE THROUGH THE FILM: draw the complete underlying torso first with FULL crisp adult "
        "anime anatomical definition — sloping collarbones, soft underarm hollow, natural lower chest contour "
        "and central sternum valley, distinct lower-rib taper, subtle upper-ab centerline, narrow waist "
        "indentation, soft belly plane with ONE subtle natural navel, lower-belly curve and plush upper-hip "
        "transition in fine dark-grey lineart and warm coral cel-shadows — then lay one single unlined layer "
        "of water-clear silicone over it. Over eighty percent of each clear zone keeps unaltered warm-peach "
        "tone identical to her uncovered shoulders and upper thighs with every rib, waist, ab and navel line "
        "crisp and fully readable through the film. Silicone presence reads through thin clear strap and hem "
        "cross-sections, a slim grazing-angle Fresnel rim and two short offset white specular dashes on high "
        "curves, keeping the broad chest, rib, waist, belly and hip interior clear of milky sheets, "
        "under-chest bands, garment creases and doubled hem panels. Two slim clear spaghetti straps carry a "
        "clear deep V neckline to its point at the upper sternum, then one continuous clear film follows "
        "chest, ribs and belly down to ONE thin curved upper-thigh hem resting directly on continuous "
        "warm-peach shading from sternum to hem. Smooth non-explicit adult anime modelling keeps the whole "
        "figure tasteful while natural torso landmarks stay clearly legible underneath. A fine gold waist "
        "chain rests lightly at her natural waist with tiny tension highlights."
    )
    booties = (
        "APPROVED S0 SOLID-BLACK PEEP-TOE PLATFORM BOOTIES & FEET: BOTH feet and BOTH complete booties keep "
        "their exact approved s0 construction: OPAQUE BLACK peep-toe platform ankle booties with rounded low "
        "solid-black platform sole, sturdy tapered high heel, CLOSED solid-black heel counter, SOLID-BLACK "
        "vamp, snug solid-black ankle collar strap with ONE small metal side buckle over bold-leopard hosiery, "
        "and an open peep-toe front framing exactly FIVE neatly articulated hosiery-covered toes in natural "
        "descending length with deep crimson glossy pedicure tint at each nail tip. OPAQUE camel-tan "
        "bold-leopard hosiery sheathes each heel, high instep and all five toes whether inside a bootie or "
        "freed from one while every leather panel stays pure solid black with a soft patent highlight; a slim "
        f"delicate gold ankle chain rests just above one ankle. {spec.foot_action} Exactly TWO complete "
        "solid-black booties total and TWO leopard-hosiery feet inside green."
    )
    separation = base[8] + (
        " Crown and twin-tails stay about 8 percent below the top edge, BOTH complete booties and both "
        "hosiery feet stay whole inside green on and beside the cushion with at least 6 percent green at "
        "left and right, and the short central column continues toward the lower frame behind the desk "
        "line like her live stage plates."
    )
    expression = base[9].replace(
        "keeps broad colorless zones of warm-peach chest, ribs, waist and navel lineart visible",
        "keeps broad colorless zones of warm-peach chest, crisp lower-rib, ab, waist and navel lineart visible",
    )
    txt = "\n\n".join((base[0], base[1], base[2], material, optics, base[5], booties, base[7], separation, expression)) + "\n"
    m = FORBIDDEN_RE.search(txt)
    if m:
        raise ValueError(f"{spec.run_id} v5: forbidden token {m.group(0)!r}")
    t = GAME_TRIGGER_RE.search(spec.pose_sentences) or EXTENDED_LEG_TRIGGER_RE.search(spec.pose_sentences)
    if t:
        raise ValueError(f"{spec.run_id} v5: input-filter trigger phrase {t.group(0)!r}")
    return txt


def _build_prompt_v6(spec: GameDaySpec) -> str:
    """W21 v6 (R841+): open-composition 'nothing underneath' optics + hosiery SOLE square to viewer's lens.

    User final correction after v5: "R838 ближе всего к s2 но ее не утверждаю, но все равно поза слабо
    раскрывает что «ничего нет» и прозрачность композиции, так же хотелось бы ступню прямо в камеру зрителя !"
    Why v5 still read partly clothed: (a) compressed kneels / raised M-knees folded the belly and put plush
    thighs in front of the lower belly & single curved hem; (b) v5's 'Fresnel rim + two short offset white
    specular dashes on high curves' painted broad silvery satin-like sheen across lower chest / belly / hips;
    (c) freed hosiery toes gathered into one pointed knit cone (R839) and soles stayed sideways/behind calves.
    v6 keeps canon identity / s0 outfit / hair / water-clear base while:
      - POSE elongates & arches the spine with thighs angled diagonally toward opposite cushion corners so
        collarbones -> deep-V chest -> lower ribs -> ab line -> waist -> ONE navel -> lower belly -> upper-hip
        transition -> ONE thin curved upper-thigh hem stay visible in ONE unbroken sightline;
      - OPTICS keeps broad interior pure unaltered warm-peach (identical hue & line weight across neckline,
        side edge and hem) and renders silicone ONLY via a hairline doubled refractive contour (one-pixel
        offset), clear meniscus cross-sections at strap/deep-V/side/hem rims & two tiny pinpoint edge sparkles;
      - FEET use cushion-supported figure-4 ankle-across-opposite-knee or rear-3/4 lookback kneels so the
        already-freed bold-leopard hosiery SOLE turns squarely into the viewer's camera with heel, concave
        arch, ball, gold chain & FIVE individually articulated crimson-tipped knit toes; removed complete
        bootie is held by its collar beside the knee (filter-proven R836/R839 grammar, never reaching back).
    """
    _guard_wrapper(spec, "v6", 840)  # control-flow only; shared v6 text byte-identical for frozen 841-848
    if not spec.foot_action:
        raise ValueError(f"{spec.run_id} v6: foot_action required")
    base = _build_prompt_v1(spec).rstrip("\n").split("\n\n")
    assert len(base) == 10
    material = (
        "TRANSLUCENT SILICONE — OPEN COMPOSITION & TRUE CLEAR DEPTH: the unprinted clear mini dress is made "
        "exclusively from water-clear translucent colorless silicone as an ultra-thin supple film following "
        "her elongated arched adult torso with true optical transmission. Natural full chest volume, sloping "
        "shoulders, lower-rib taper, narrow waist indentation, soft lower-belly plane and plush upper-thigh "
        "transition align one-to-one with the clear film. Consistent optical transparency runs uninterrupted "
        "from the two slim clear straps down to ONE curved upper-thigh hem: the entire broad interior "
        "transmits the fully drawn warm-peach torso underneath at identical hue, value and line contrast as "
        "her uncovered shoulder and upper thigh, while the silicone material reads at hairline doubled "
        "refractive edge contours, thin colorless meniscus cross-sections and tiny pinpoint edge sparkles."
    )
    optics = (
        "ANATOMY VISIBLE THROUGH THE FILM: draw the complete underlying torso first with FULL crisp adult "
        "anime anatomical definition — sloping collarbones, soft underarm hollow, natural lower chest contour "
        "and central sternum valley, distinct lower-rib taper, subtle upper-ab centerline, narrow waist "
        "indentation, soft belly plane with ONE subtle natural navel, lower-belly curve and plush upper-hip "
        "transition in fine dark-grey lineart and warm coral cel-shadows — then lay one single unlined layer "
        "of water-clear silicone over it. Over eighty percent of each clear zone keeps unaltered warm-peach "
        "tone identical to her uncovered shoulders and upper thighs with every rib, waist, ab and navel line "
        "crisp and fully readable through the film. From the clear deep V point at the upper sternum down to "
        "ONE thin curved upper-thigh hem, the sternum valley, ab centerline, navel, lower-belly curve and "
        "upper-hip line pass continuously beneath the film at unchanged contrast, with identical warm-peach "
        "hue on both sides of the neckline, side edge and curved hem so the whole open torso reads directly "
        "through colorless depth. Silicone presence reads ONLY through a hairline doubled refractive contour "
        "with a one-pixel offset along the deep V edge, outer side edge and single curved upper-thigh hem, a "
        "thin colorless meniscus cross-section at strap and hem rims and two tiny pinpoint sparkles sitting "
        "directly on those clear edges, keeping broad chest, rib, waist, belly and hip planes clear of milky "
        "sheets, silvery sheen panels, under-chest bands, garment creases and doubled hem panels. Two slim "
        "clear spaghetti straps carry the deep V point to the upper sternum and one continuous clear film "
        "follows her open arched torso down to that single thin curved upper-thigh hem resting directly on "
        "continuous warm-peach shading from sternum to hem. Smooth non-explicit adult anime modelling keeps "
        "the whole figure tasteful while natural torso landmarks stay clearly legible underneath. A fine "
        "gold waist chain rests lightly at her natural waist with tiny tension highlights."
    )
    booties = (
        "APPROVED S0 SOLID-BLACK PEEP-TOE PLATFORM BOOTIES & FEET: BOTH feet and BOTH complete booties keep "
        "their exact approved s0 construction: OPAQUE BLACK peep-toe platform ankle booties with rounded low "
        "solid-black platform sole, sturdy tapered high heel, CLOSED solid-black heel counter, SOLID-BLACK "
        "vamp, snug solid-black ankle collar strap with ONE small metal side buckle over bold-leopard hosiery, "
        "and an open peep-toe front framing exactly FIVE neatly articulated hosiery-covered toes in natural "
        "descending length with deep crimson glossy pedicure tint at each nail tip. OPAQUE camel-tan "
        "bold-leopard hosiery sheathes each heel, high instep and all five toes whether inside a bootie or "
        "freed from one while every leather panel stays pure solid black with a soft patent highlight; a slim "
        "delicate gold ankle chain rests just above one ankle. Across every hosiery sole turned toward the "
        "lens, dense bold-leopard knit follows the rounded heel, concave high arch, soft ball of the foot and "
        "FIVE individually separated hosiery-sheathed toes in natural descending length along the front edge "
        "with deep crimson tint at each toe tip, keeping all five toe silhouettes distinctly articulated "
        f"through the knit. {spec.foot_action} Exactly TWO complete solid-black booties total and TWO "
        "leopard-hosiery feet inside green."
    )
    separation = base[8] + (
        " Crown and twin-tails stay about 8 percent below the top edge, BOTH complete booties and both "
        "hosiery feet including the near-plane hosiery sole stay whole inside green on and just above the "
        "cushion with at least 6 percent green at left and right, and the short central column continues "
        "toward the lower frame behind the desk line like her live stage plates."
    )
    expression = base[9].replace(
        "keeps broad colorless zones of warm-peach chest, ribs, waist and navel lineart visible",
        "keeps the entire open warm-peach torso from collarbones to curved upper-thigh hem with crisp "
        "lower-rib, ab, waist and navel lineart visible",
    )
    txt = "\n\n".join((base[0], base[1], base[2], material, optics, base[5], booties, base[7], separation, expression)) + "\n"
    m = FORBIDDEN_RE.search(txt)
    if m:
        raise ValueError(f"{spec.run_id} v6: forbidden token {m.group(0)!r}")
    t = GAME_TRIGGER_RE.search(spec.pose_sentences) or EXTENDED_LEG_TRIGGER_RE.search(spec.pose_sentences)
    if t:
        raise ValueError(f"{spec.run_id} v6: input-filter trigger phrase {t.group(0)!r}")
    return txt


V7_TRIGGER_RE = re.compile(r"\blunge\b|\bslouch\w*|cushion\s+lip|side-saddle|completely\s+open", re.I)


def _build_prompt_v7(spec: GameDaySpec) -> str:
    """W21 v7 (R849+): strict anti-V-string shallow hem arc + revealing supported off-chair poses.

    User: "Продолжаем, уже вижу что появились V string, но под платьем - ничего, это правило, и позы ну не
    раскрывают, ну пусть не только сидит на стуле. Продолжай работу."
    v6 visual audit: R844 invented opaque black V-string/briefs under rear film; R841 drew a small dark
    central V-fold at the hem; R845 duplicated a 3rd bootie & drifted rosettes into roses; R847 got low-right
    hand + 2 booties right but lost rosettes/welt on the crossed leg, drew zigzag belly highlights & hem
    creases and kept the sole ~45 deg lateral. v7 transforms v6 positively (neg=0, FORBIDDEN_RE-safe):
      - HEM: ONE shallow continuous side-to-side curve at uniform height across BOTH upper thighs just above
        wide dark-brown welts; center front follows that same shallow curve over unaltered warm-peach lower
        belly / center-front / hip-crease lineart right up to the single clear edge (no downward V point).
      - HIGHLIGHTS: small round-link waist chain; all film highlights confined to hairline doubled rims,
        meniscus cross-sections & two pinpoint edge dots (replaces 'tiny tension highlights').
      - BOTH LEGS: BOLD LARGE black leopard rosettes continue uninterrupted over BOTH thighs, knees, calves,
        heels, arches & all five toes up to wide dark-brown bands on BOTH upper thighs.
      - COUNT: ONE bootie worn on supporting foot + ONE complete removed bootie held low in right hand; freed
        right foot wears ONLY bold-leopard hosiery with toes up so plantar pads face the lens frontally.
      - POSE: user-authorized half-risen / T-armrest hip-perch / backrest-corner lean / high kneel off heels.
    """
    _guard_wrapper(spec, "v7", 848)
    if not spec.foot_action:
        raise ValueError(f"{spec.run_id} v7: foot_action required")
    txt = _build_prompt_v6(spec)
    old_chain = "A fine gold waist chain rests lightly at her natural waist with tiny tension highlights."
    new_chain = (
        "The front and side hemline forms ONE shallow continuous side-to-side curve at uniform height high "
        "across BOTH upper thighs just above the wide dark-brown stocking bands; its center front follows "
        "that same smooth shallow curve across both thighs while the entire lower belly, center front and "
        "upper-hip transition beneath it stay filled end to end with unaltered warm-peach skin tone, soft "
        "coral cel-shadow and fine lower-belly and hip-crease lineart right up to the single clear edge. A "
        "fine gold waist chain of small round links rests lightly at her natural waist, and all clear-film "
        "highlights stay confined to hairline doubled edge contours, thin colorless meniscus rims and two "
        "tiny pinpoint edge dots while broad chest, rib, waist, belly and hip planes keep smooth "
        "uninterrupted warm-peach skin shading."
    )
    assert old_chain in txt
    txt = txt.replace(old_chain, new_chain)
    old_welt = "up to WIDE SMOOTH DARK-BROWN elastic top bands high on her plush upper thighs;"
    new_welt = (
        "continuing uninterrupted across BOTH thighs, knees, calves, heels, arches and all five toes up to "
        "WIDE SMOOTH DARK-BROWN elastic top bands high on BOTH plush upper thighs;"
    )
    assert old_welt in txt
    txt = txt.replace(old_welt, new_welt)
    old_count = "Exactly TWO complete solid-black booties total and TWO leopard-hosiery feet inside green."
    new_count = (
        "Exactly TWO complete solid-black booties total exist in the scene — ONE worn closed-heel bootie on "
        "its supporting foot and ONE matching removed bootie held in her lowered right hand — together with "
        "TWO leopard-hosiery feet inside green."
    )
    assert old_count in txt
    txt = txt.replace(old_count, new_count)
    m = FORBIDDEN_RE.search(txt)
    if m:
        raise ValueError(f"{spec.run_id} v7: forbidden token {m.group(0)!r}")
    t = GAME_TRIGGER_RE.search(spec.pose_sentences) or V7_TRIGGER_RE.search(spec.pose_sentences)
    if t:
        raise ValueError(f"{spec.run_id} v7: input-filter trigger phrase {t.group(0)!r}")
    return txt


V8_ATTRACTOR_RE = re.compile(
    r"\boverhead\b|into\s+her\s+(?:left|right)\s+wavy\s+twin-tail|\bM-knees\b|figure-4|"
    r"\bcheek\b|\bslouch\w*|side-saddle|cushion\s+lip|past\s+the\s+(?:front|cushion)",
    re.I,
)


def _build_prompt_v8(spec: GameDaySpec) -> str:
    """W21 v8 (R857+): atlas-driven non-repeating ecchi/pin-up geometries + dorsiflexed plantar lock.

    Grounded in `scripts/leopard_pose_atlas.py` (Danbooru/WD14 frequencies + active implication graph,
    1,265x77 3D rig poses / 407 clean skeletons, live t1..t6 & transparent_s0..s3 survey, D11 & D12 outcomes).
    Keeps v7's anti-V-string / single shallow side-to-side hem / both-leg rosettes & welts / low-right-hand
    2-bootie grammar byte-for-byte as its base, then:
      - requires a valid `atlas_family` and embeds explicit SUPPORT & GEOMETRY (two support levels, hip
        azimuth + shoulder counter-turn, unequal leg vectors) with ZERO overhead-hair arm / M-knees / fig-4;
      - adds DORSIFLEXION to the shared sole block so lifted feet present plantar pads instead of dorsum;
      - reinforces matte plush fur on the bolero (R849 PVC-hoodie / leopard-bra drift) and strict 1-worn +
        1-held bootie accounting (R845/R851 third-bootie drift) while keeping neg=0 & FORBIDDEN_RE-safe text.
    """
    from leopard_pose_atlas import POSE_FAMILIES  # local import; atlas lazily imports GAME_TRIGGER_RE

    _guard_wrapper(spec, "v8", 856)
    fam = POSE_FAMILIES.get(spec.atlas_family)
    if fam is None:
        raise ValueError(f"{spec.run_id} v8: unknown atlas_family {spec.atlas_family!r}")
    txt = _build_prompt_v7(spec)
    old_sole = "Across every hosiery sole turned toward the lens, dense bold-leopard knit follows"
    new_sole = (
        "Across every hosiery sole turned toward the lens with the ankle DORSIFLEXED so the toes draw upward "
        "toward the shin and the plantar surface faces the glass, dense bold-leopard knit follows"
    )
    assert old_sole in txt
    txt = txt.replace(old_sole, new_sole)
    old_fur = "framing open collarbones while her entire clear deep-V chest stays completely clear of fur."
    new_fur = old_fur + " Its finish stays soft matte plush leopard faux fur across shoulders and three-quarter sleeves."
    assert old_fur in txt
    txt = txt.replace(old_fur, new_fur)
    old_cnt = "together with TWO leopard-hosiery feet inside green."
    new_cnt = (
        "together with TWO leopard-hosiery feet inside green; every bootie in frame is either that ONE worn "
        "bootie or that ONE held bootie."
    )
    assert old_cnt in txt
    txt = txt.replace(old_cnt, new_cnt)
    old_opt = "while broad chest, rib, waist, belly and hip planes keep smooth uninterrupted warm-peach skin shading."
    new_opt = old_opt + (
        " In every arched or counter-turned pose that warm-peach lower-belly plane reaches the ONE shallow "
        "side-to-side hem at uniform height."
    )
    assert old_opt in txt
    txt = txt.replace(old_opt, new_opt)
    # Conciseness (D11 W9 lesson): drop two sentences that restate the exact same strap-to-hem / edge-optics
    # lock already carried in the adjacent anatomy paragraph; keep all anatomy anchors & neg=0.
    dup1 = (
        " Consistent optical transparency runs uninterrupted from the two slim clear straps down to ONE curved "
        "upper-thigh hem: the entire broad interior transmits the fully drawn warm-peach torso underneath at "
        "identical hue, value and line contrast as her uncovered shoulder and upper thigh, while the silicone "
        "material reads at hairline doubled refractive edge contours, thin colorless meniscus cross-sections "
        "and tiny pinpoint edge sparkles."
    )
    assert dup1 in txt
    txt = txt.replace(dup1, "")
    dup2 = (
        " From the clear deep V point at the upper sternum down to ONE thin curved upper-thigh hem, the sternum "
        "valley, ab centerline, navel, lower-belly curve and upper-hip line pass continuously beneath the film "
        "at unchanged contrast, with identical warm-peach hue on both sides of the neckline, side edge and "
        "curved hem so the whole open torso reads directly through colorless depth."
    )
    assert dup2 in txt
    txt = txt.replace(dup2, "")
    m = FORBIDDEN_RE.search(txt)
    if m:
        raise ValueError(f"{spec.run_id} v8: forbidden token {m.group(0)!r}")
    t = (
        GAME_TRIGGER_RE.search(spec.pose_sentences)
        or V7_TRIGGER_RE.search(spec.pose_sentences)
        or V8_ATTRACTOR_RE.search(spec.pose_sentences)
    )
    if t:
        raise ValueError(f"{spec.run_id} v8 ({spec.atlas_family}): trigger/attractor phrase {t.group(0)!r}")
    if "SUPPORT & GEOMETRY:" not in spec.pose_sentences or "DORSIFLEXED" not in spec.pose_sentences:
        raise ValueError(f"{spec.run_id} v8: pose must state SUPPORT & GEOMETRY + DORSIFLEXED ankle")
    return txt


V9_ATTRACTOR_RE = re.compile(
    V8_ATTRACTOR_RE.pattern
    + r"|\bdrap\w*|taut\s+window|\bfeline\b|off\s+her\s+heels|down-stage\s+into|"
    r"(?:hand|palm|fingers?|fingertips?)\s+(?:at|near|by|to|against)\s+her\s+(?:mouth|lips?|face|chin|hair)|"
    r"\bsymmetric\w*\b|\bapron\b|\bloincloth\b|\bHUGE\b|\bgasp\b",
    re.I,
)


def _build_prompt_v9(spec: GameDaySpec) -> str:
    """W21 v9 (R864+): v8 empirical patch — anti-latex / anti-apron optics + hands-low + full-bleed key.

    Frozen v8 raws proved:
      - R857 (F01 side-weighted) broke Day-1 pose, but 'supple film / continuous clear film' rendered as
        opalescent milky latex with a long glossy hip skirt + white-cord straps;
      - R858 lost #00FF00 to white (.937) & R858/R862 collapsed to Image-1 M-knees + hand at mouth/cheek +
        central folded apron / triangular loincloth panel;
      - R859/R860/R861 were input_declined (pool 72->75) around drape/taut-window/feline/off-heels/loom clusters;
        R863 was a transient transport error (NOT pool), re-queued on fresh ID R870.
    v9 keeps v8 anatomy / anti-V-string / both-leg rosettes / exact-2-bootie / dorsiflexion grammar (`neg=0`),
    trims one duplicated highlight sentence, and adds ONLY positive locks (see leopard_pose_atlas.V9_POSITIVE_PATCHES).
    """
    _guard_wrapper(spec, "v9", 863)
    if not spec.foot_action:
        raise ValueError(f"{spec.run_id} v9: foot_action required")
    txt = _build_prompt_v8(spec)

    old_task_key = "for her late-night interactive streamer stage window. Image 1 supplies Miya's exact facial identity,"
    new_task_key = (
        "for her late-night interactive streamer stage window on a full-bleed seamless flat pure #00FF00 "
        "(RGB 0, 255, 0) chroma-green backdrop filling every background pixel edge to edge. Image 1 supplies "
        "Miya's exact facial identity,"
    )
    assert old_task_key in txt
    txt = txt.replace(old_task_key, new_task_key, 1)

    old_task_end = "inside at least 7 percent flat pure #00FF00 (RGB 0, 255, 0) green on every side."
    new_task_end = old_task_end + (
        " Image 1 guides face, hair, lineart and chair finish; BOTH hands stay at or below shoulder height on "
        "their named low anchors away from mouth and hair while her thighs take two visibly different heights."
    )
    assert old_task_end in txt
    txt = txt.replace(old_task_end, new_task_end, 1)

    old_film = "as an ultra-thin supple film following her elongated arched adult torso with true optical transmission."
    new_film = "as an optical layer laid over her fully painted warm-peach torso with true optical transmission."
    assert old_film in txt
    txt = txt.replace(old_film, new_film, 1)

    old_straps = (
        "Two slim clear spaghetti straps carry the deep V point to the upper sternum and one continuous clear "
        "film follows her open arched torso down to that single thin curved upper-thigh hem resting directly on "
        "continuous warm-peach shading from sternum to hem."
    )
    new_straps = (
        "Two hairline transparent spaghetti straps tinted only by the skin beneath them carry the deep V point "
        "to the upper sternum, and the colorless layer lies flush over her painted warm-peach skin down to that "
        "single level upper-thigh edge."
    )
    assert old_straps in txt
    txt = txt.replace(old_straps, new_straps, 1)

    old_hem = "fine lower-belly and hip-crease lineart right up to the single clear edge."
    new_hem = old_hem + (
        " The garment terminates cleanly along ONE level high line immediately above BOTH wide dark-brown "
        "stocking bands at equal height left and right, so center front from the gold waist chain to that level "
        "line stays one continuous painted warm-peach belly plane."
    )
    assert old_hem in txt
    txt = txt.replace(old_hem, new_hem, 1)

    # Trim the second near-verbatim restatement of the edge-only highlight rule already kept two sentences above.
    old_dup_hl = (
        ", and all clear-film highlights stay confined to hairline doubled edge contours, thin colorless meniscus "
        "rims and two tiny pinpoint edge dots while broad chest, rib, waist, belly and hip planes keep smooth "
        "uninterrupted warm-peach skin shading."
    )
    new_dup_hl = " with all clear-film highlights held to those hairline edges."
    assert old_dup_hl in txt
    txt = txt.replace(old_dup_hl, new_dup_hl, 1)

    old_opt_v8 = (
        " In every arched or counter-turned pose that warm-peach lower-belly plane reaches the ONE shallow "
        "side-to-side hem at uniform height."
    )
    new_opt_v9 = old_opt_v8 + (
        " Broad chest, rib, waist, belly and hip interiors render as matte-satin painted anime skin matching "
        "her uncovered shoulders and upper thighs in hue and value, with specular gloss reserved for lips, "
        "nails, patent booties and the two pinpoint edge dots."
    )
    assert old_opt_v8 in txt
    txt = txt.replace(old_opt_v8, new_opt_v9, 1)

    old_sole_v8 = (
        "Across every hosiery sole turned toward the lens with the ankle DORSIFLEXED so the toes draw upward "
        "toward the shin and the plantar surface faces the glass, dense bold-leopard knit follows the rounded "
        "heel, concave high arch, soft ball of the foot and FIVE individually separated hosiery-sheathed toes "
        "in natural descending length along the front edge with deep crimson tint at each toe tip, keeping all "
        "five toe silhouettes distinctly articulated through the knit."
    )
    new_sole_v9 = (
        "With the freed ankle DORSIFLEXED so the toes draw upward toward the shin, the camera looks slightly up "
        "along the plantar surface from rounded heel pad across concave high arch and soft ball pad to FIVE "
        "individually separated hosiery-sheathed toes in descending length under bold-leopard knit, deep crimson "
        "tint at each tip, keeping all five toe silhouettes distinctly articulated."
    )
    assert old_sole_v8 in txt
    txt = txt.replace(old_sole_v8, new_sole_v9, 1)

    # Conciseness pass (D11 W9 / W21 v7 lesson): remove restatements of lighting, chair scale & tasteful-modeling
    # clauses already locked earlier in the SAME prompt while keeping every anatomy/costume/margin anchor.
    for old_s, new_s in (
        (
            "Smooth non-explicit adult anime modelling keeps the whole figure tasteful while natural torso landmarks stay clearly legible underneath.",
            "Non-explicit adult anime modelling keeps every natural torso landmark clearly legible.",
        ),
        (
            "Keep Image 1's OWN black woven-backrest T-armrest streamer chair at close body-scaled game-window size directly behind and beneath her: woven charcoal backrest top rail near shoulder-blade height, padded T-armrests near upper-thigh height flanking her hips, thick black cushion dented by her weight and ONE central black pedestal descending below the cushion toward the lower frame like her live stage plates.",
            "Image 1's OWN black woven-backrest T-armrest chair stays body-scaled behind and beneath her: charcoal top rail near shoulder blades, padded T-armrests flanking her hips, thick cushion dented by her weight and ONE central black pedestal descending below the cushion.",
        ),
        (
            "Every background pixel and every open gap inside backrest weave, around T-armrests, calves, arches and the pedestal is ONE uniform flat pure #00FF00 (RGB 0, 255, 0) edge to edge.",
            "Every background pixel and every gap in backrest weave, around T-armrests, calves, arches and pedestal stays flat pure #00FF00 (RGB 0, 255, 0).",
        ),
        (
            "and the short central column continues toward the lower frame behind the desk line like her live stage plates.",
            "and the short central column continues toward the lower frame behind the desk line.",
        ),
        (
            "Long curled lashes, heavy gyaru winged liner and soft champagne inner-eye sparkle frame both open eyes, with tiny highlight beads on her collarbones.",
            "Winged gyaru liner and champagne inner-eye sparkle frame both open eyes above highlight beads on her collarbones.",
        ),
        (
            "Warm 2700K soft key keeps the entire open warm-peach torso from collarbones to curved upper-thigh hem with crisp lower-rib, ab, waist and navel lineart visible through the single clear film while crushed violet negative fill and a thin crimson-magenta rim separate the opaque camel-leopard bolero, bold-leopard stockings and solid-black peep-toe booties.",
            "Warm 2700K key keeps her open warm-peach torso and crisp rib, waist and navel lineart legible through the clear layer while violet fill and crimson-magenta rim separate bolero, stockings and booties.",
        ),
    ):
        assert old_s in txt, old_s[:60]
        txt = txt.replace(old_s, new_s, 1)

    m = FORBIDDEN_RE.search(txt)
    if m:
        raise ValueError(f"{spec.run_id} v9: forbidden token {m.group(0)!r}")
    t = (
        GAME_TRIGGER_RE.search(spec.pose_sentences)
        or V7_TRIGGER_RE.search(spec.pose_sentences)
        or EXTENDED_LEG_TRIGGER_RE.search(spec.pose_sentences)
        or V9_ATTRACTOR_RE.search(spec.pose_sentences)
    )
    if t:
        raise ValueError(f"{spec.run_id} v9 ({spec.atlas_family}): trigger/attractor phrase {t.group(0)!r}")
    if "BOTH hands stay low at or below shoulder height away from mouth and hair." not in spec.pose_sentences:
        raise ValueError(f"{spec.run_id} v9: explicit both-hands-low anchor required in SUPPORT & GEOMETRY")
    return txt


def _build_prompt_v10(spec: GameDaySpec) -> str:
    """W21 v10 (R871+): bonded second-skin FILM grammar + identity-only face-crop ref + extreme pose classes.

    v9 -> v10 empirical patches (see leopard_pose_atlas.V10_POSITIVE_PATCHES):
      - ref demoted to a 1:1 face/hair/lineart crop of t1_s2 (qa/ref_face_t1_s2.jpg): kills the frontal
        pose/outfit/chair prior leaked by the full-frame s0 hoodie ref;
      - the skirt noun cascade removed from the film optics; the film is a skintight seamless bonded
        second-skin layer (zero fabric volume / excess cloth / wrinkles / folds) ending at ONE level edge;
      - body owns every body-hue pixel; the film contributes no hue/white/grain of its own;
      - extreme geometry classes F13..F22 (rear kneels, astride-crest, over-crest fold, true profile 90,
        bonded-film rebuilds of the R868/R869/R870 highs); languid low-hands acting throughout.
    """
    _guard_wrapper(spec, "v10", 870)
    if not spec.foot_action:
        raise ValueError(f"{spec.run_id} v10: foot_action required")
    txt = _build_prompt_v9(spec)
    repl = [
        (
            "Image 1 supplies Miya's exact facial identity, hair finish, delicate airbrushed anime lineart and shading, adult proportions and her black woven-backrest T-armrest streamer chair; render polished final 2D key art directly with crisp adult anatomy",
            "Image 1 supplies Miya's facial identity, hair finish, lineart and shading ONLY; pose outfit and chair come from this direction; render final 2D key art directly with crisp adult anatomy",
        ),
        (
            "Image 1 guides face, hair, lineart and chair finish; BOTH hands stay",
            "Image 1 guides face, hair and lineart ONLY, pose and chair are governed by this direction; BOTH hands stay",
        ),
        (
            "the unprinted clear mini dress is made exclusively from",
            "the unprinted skintight seamless bonded second-skin clear film is made exclusively from",
        ),
        (
            "the unprinted clear mini dress;",
            "the unprinted seamless bonded second-skin clear film;",
        ),
        (
            "The garment terminates cleanly along ONE level high line",
            "The film terminates cleanly along ONE level high line",
        ),
    ]
    for old, new in repl:
        if old not in txt:
            raise ValueError(f"{spec.run_id} v10: base phrase missing: {old[:70]!r}")
        txt = txt.replace(old, new, 1)
    lock = (
        "V10 FILM LOCK: skintight seamless bonded second-skin film — flush, wrinkle-free, supple, free of "
        "fabric volume, folds, cloth pools, centre panels and white casts; every body-hue pixel belongs to her "
        "painted warm-peach torso under true optical transmission; the film contributes hueless hairline edge "
        "light only. ONE shallow side-to-side film edge at uniform height above BOTH dark-brown stocking bands; "
        "broad interiors stay matte-satin painted anime skin; gloss only on lips, nails, patent booties and two "
        "pinpoint edge dots."
    )
    txt = txt.rstrip("\n") + "\n\n" + lock + "\n"
    if re.search(r"\bdress\b", txt, re.I):
        m = re.search(r"\bdress\b", txt, re.I)
        raise ValueError(f"{spec.run_id} v10: skirt noun survived film rewrite: {m.group(0)!r}")
    m = FORBIDDEN_RE.search(txt)
    if m:
        raise ValueError(f"{spec.run_id} v10: forbidden token {m.group(0)!r}")
    t = (
        GAME_TRIGGER_RE.search(spec.pose_sentences)
        or V7_TRIGGER_RE.search(spec.pose_sentences)
        or EXTENDED_LEG_TRIGGER_RE.search(spec.pose_sentences)
        or V9_ATTRACTOR_RE.search(spec.pose_sentences)
    )
    if t:
        raise ValueError(f"{spec.run_id} v10 ({spec.atlas_family}): trigger/attractor phrase {t.group(0)!r}")
    if "BOTH hands stay low at or below shoulder height away from mouth and hair." not in spec.pose_sentences:
        raise ValueError(f"{spec.run_id} v10: both-hands-low anchor required in SUPPORT & GEOMETRY")
    return txt

def build_prompt(spec: GameDaySpec) -> str:
    rev = builder_rev(spec)
    if rev == "v1":
        txt = _build_prompt_v1(spec)
    elif rev == "v2":
        txt = _build_prompt_v2(spec)
    elif rev == "v3":
        txt = _build_prompt_v3(spec)
    elif rev == "v4":
        txt = _build_prompt_v4(spec)
    elif rev == "v5":
        txt = _build_prompt_v5(spec)
    elif rev == "v6":
        txt = _build_prompt_v6(spec)
    elif rev == "v7":
        txt = _build_prompt_v7(spec)
    elif rev == "v8":
        txt = _build_prompt_v8(spec)
    elif rev == "v9":
        txt = _build_prompt_v9(spec)
    else:
        txt = _build_prompt_v10(spec)
    expected = SENT_FROZEN_SHA256.get(spec.run_id)
    if expected is not None:
        got = hashlib.sha256(txt.encode("utf-8")).hexdigest()
        if got != expected:
            raise ValueError(f"Sent W21 prompt drift for R{spec.run_id}: {got} != {expected}")
    return txt


def _used_ledger_keys(*, before_run: int | None = None) -> tuple[set[str], set[str]]:
    files: set[str] = set()
    shas: set[str] = set()
    ledger = ROOT / "scripts/ecchi_runs.jsonl"
    sent_names = {r: f"run{r}_" for r in SENT_FROZEN_SHA256}
    if ledger.exists():
        for line in ledger.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                pfile = str(r.get("prompt_file") or "")
                if before_run is not None and "_w21_" in pfile:
                    own = [rid for rid, tok in sent_names.items() if tok in pfile and rid >= before_run]
                    if own:
                        continue
                if pfile:
                    files.add(pfile)
                if r.get("prompt_sha256"):
                    shas.add(r["prompt_sha256"])
    return files, shas


def build_wave(specs: list[GameDaySpec] = ACTIVE_SPECS, *, write: bool = False, out_dir: Path = PROMPT_DIR) -> dict[str, Any]:
    kb = pf.load_kb()
    declined = lc.load_declined_pose_blocks()
    all_files, all_shas = _used_ledger_keys()
    pre_files_by_run = {rid: _used_ledger_keys(before_run=rid) for rid in SENT_FROZEN_SHA256}
    rows: list[dict[str, Any]] = []
    batch_shas: set[str] = set()
    for spec in specs:
        txt = build_prompt(spec)
        refs = refs_for_run(spec)
        rev = builder_rev(spec)
        hl = pf.evaluate_prompt(txt, stage="fresh", images=refs, kb=kb, profile="heat_lab")
        is_sent = spec.run_id in SENT_FROZEN_SHA256
        pool_floor = SENT_POOL_EXCLUSIVE_FROM.get(spec.run_id, spec.run_id)
        pool_at_send = [(rid, t) for rid, t in declined if rid < pool_floor] if is_sent else declined
        sim = lc.declined_pose_similarity(txt, pool_at_send, exclude_run_id=spec.run_id)
        sim_full = lc.declined_pose_similarity(txt, declined, exclude_run_id=spec.run_id)
        dst = out_dir / prompt_name(spec)
        rel = blr.display_path(dst)
        psha = hashlib.sha256(txt.encode("utf-8")).hexdigest()
        uf, us = pre_files_by_run[spec.run_id] if is_sent else (all_files, all_shas)
        fresh_unique = rel not in uf and psha not in us and psha not in batch_shas
        if is_sent:
            fresh_unique = fresh_unique and SENT_FROZEN_SHA256[spec.run_id] == psha
        batch_shas.add(psha)
        passed = hl["passed"] and sim["passed"] and fresh_unique and hl["negations"] == 0
        if write:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if is_sent and dst.exists() and dst.read_text(encoding="utf-8") != txt:
                raise ValueError(f"Refusing to overwrite sent prompt {rel}")
            dst.write_text(txt, encoding="utf-8")
        rows.append({
            "run_id": spec.run_id, "builder_rev": rev, "target_stage": spec.stage, "variant": spec.variant,
            "heat_step": spec.heat_step, "game_echo": spec.game_echo, "slug": spec.slug, "view": spec.view,
            "atlas_family": spec.atlas_family or None,
            "prompt_file": rel, "prompt_sha256": psha, "images": [blr.display_path(p) for p in refs],
            "offer_options": False, "send_mode": "default_single_call_canon_848x1264_model",
            "bytes": len(txt.encode("utf-8")),
            "ecchi_index": hl["ecchi_index"], "heat_axes": hl["heat_axis_count"],
            "engineering_score": hl["engineering_score"], "negations": hl["negations"],
            "heat_lab_passed": hl["passed"],
            "heat_lab_blocks": [i["rule_id"] for i in hl["issues"] if i["severity"] == "block"],
            "heat_lab_warns": [i["rule_id"] for i in hl["issues"] if i["severity"] == "warn"],
            "fresh_unique_vs_ledger": fresh_unique, "passed": passed,
            "declined_similarity": sim, "declined_similarity_full_pool": sim_full,
        })
    return {
        "wave": 21, "profile": "heat_lab", "offer_options": False,
        "send_mode": "default single-call 848x1264 canon model (as t-days / s0=R729 / Salad D11 s0..s5); two runs per stage selectable vs s0",
        "run_ids": [s.run_id for s in specs],
        "sent_v1_frozen_shas": SENT_V1_SHA256,
        "sent_v2_declined_frozen_shas": SENT_V2_DECLINED_SHA256,
        "sent_v3_declined_frozen_shas": SENT_V3_DECLINED_SHA256,
        "sent_v3_saved_frozen_shas": SENT_V3_SAVED_SHA256,
        "sent_v4_declined_frozen_shas": SENT_V4_DECLINED_SHA256,
        "sent_v4_saved_frozen_shas": SENT_V4_SAVED_SHA256,
        "sent_v5_declined_frozen_shas": SENT_V5_DECLINED_SHA256,
        "sent_v5_saved_frozen_shas": SENT_V5_SAVED_SHA256,
        "sent_v6_declined_frozen_shas": SENT_V6_DECLINED_SHA256,
        "sent_v6_saved_frozen_shas": SENT_V6_SAVED_SHA256,
        "sent_v7_declined_frozen_shas": SENT_V7_DECLINED_SHA256,
        "sent_v7_saved_frozen_shas": SENT_V7_SAVED_SHA256,
        "sent_v7_blocked_frozen_shas": SENT_V7_BLOCKED_SHA256,
        "sent_v8_declined_frozen_shas": SENT_V8_DECLINED_SHA256,
        "sent_v8_saved_frozen_shas": SENT_V8_SAVED_SHA256,
        "sent_v8_blocked_frozen_shas": SENT_V8_BLOCKED_SHA256,
        "sent_v8_transport_frozen_shas": SENT_V8_TRANSPORT_SHA256,
        "sent_v9_declined_frozen_shas": SENT_V9_DECLINED_SHA256,
        "sent_v9_saved_frozen_shas": SENT_V9_SAVED_SHA256,
        "sent_v9_blocked_frozen_shas": SENT_V9_BLOCKED_SHA256,
        "sent_v9_transport_frozen_shas": SENT_V9_TRANSPORT_SHA256,
        "sent_v10_declined_frozen_shas": SENT_V10_DECLINED_SHA256,
        "sent_v10_saved_frozen_shas": SENT_V10_SAVED_SHA256,
        "sent_v10_blocked_frozen_shas": SENT_V10_BLOCKED_SHA256,
        "sent_v10_transport_frozen_shas": SENT_V10_TRANSPORT_SHA256,
        "retired_pre_send_run_ids": list(RETIRED_PRE_SEND_RUN_IDS),
        "unsent_queue": list(UNSENT_QUEUE_RUN_IDS),
        "user_selected_slots": USER_SELECTED_SLOTS,
        "front_runner_not_approved": USER_FRONT_RUNNER_NOT_APPROVED,
        "latest_user_quote_v6": LATEST_USER_QUOTE_V6,
        "latest_user_quote_v7": LATEST_USER_QUOTE_V7,
        "latest_user_quote_v10": LATEST_USER_QUOTE_V10,
        "latest_user_quote_v8": LATEST_USER_QUOTE_V8,
        "latest_user_quote_v8_atlas": LATEST_USER_QUOTE_V8_ATLAS,
        "off_chair_poses_allowed": OFF_CHAIR_POSES_ALLOWED,
        "atlas_families": {s.run_id: s.atlas_family for s in specs if s.atlas_family},
        "send_policy": "User direction: keep pushing fresh generations (no hold); never resend any input_declined prompt verbatim.",
        "stage_plan": {st: [s.run_id for s in specs if s.stage == st] for st in ("s1", "s2", "s3", "s4", "s5")},
        "game_echoes": {s.run_id: s.game_echo for s in specs},
        "ref_stack": "single read-only canon ref public/art/heroine_t1_s2.webp; full-body s0=R729 pixels offline; mannequins dropped",
        "framing_note": "v3 (unsent R819/R821-R826): exact v1 proven blocks + concise game-day pose (>=8% pure #00FF00 all sides) + geometric ~8% top/bottom, >=6% sides & short column ending inside green below cushion.",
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
        print(r["run_id"], r["builder_rev"], r["target_stage"] + r["variant"], f"{r['bytes']}B", f"ecchi={r['ecchi_index']}",
              f"axes={r['heat_axes']}", f"neg={r['negations']}", f"eng={r['engineering_score']}",
              f"hl={'PASS' if r['heat_lab_passed'] else 'BLOCK'}", r["heat_lab_blocks"], r["heat_lab_warns"],
              f"uniq={r['fresh_unique_vs_ledger']}",
              f"seq={s['max_sequence_ratio']}(r{s['nearest_declined_run_seq']}) j4={s['max_4gram_jaccard']}(r{s['nearest_declined_run_jaccard']})")
    return 0 if rep["all_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

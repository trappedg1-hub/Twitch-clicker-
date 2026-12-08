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
# Manual user Select ground truth ONLY (never auto-assigned; numeric 0-5 ratings stay user-only).
USER_SELECTED_SLOTS: dict[str, int] = {"s0": 729, "s1": 821}
USER_SLOT_QUOTES: dict[int, str] = {
    821: "R821 это s1, но в будущем имей ввиду под платьем вообще - ничего. По этому давай продолжай, долбим s2",
}
LATEST_USER_QUOTE_V5 = (
    "Пробились без «ничего» нету там ни анатомии ничего. В общем давай еще генераций. "
    "И раскрой тему стоп в кадр, снимает туфли и тд."
)
ACTIVE_SPECS = WAVE21_SPECS
STAGE_BY_RUN = {s.run_id: s.stage for s in WAVE21_SPECS}
# W21 empirical filter split: every pose pushing a leg/bootie past the cushion edge or onto its lip declined
# (817/820/822/824/827/828/830/831); pure both-shins-folded cushion kneels passed 4/4 (819/821/823/829).
EXTENDED_LEG_TRIGGER_RE = re.compile(
    r"past\s+the\s+(?:front|cushion)|cushion\s+lip|beside\s+the\s+central\s+pedestal|"
    r"pointed\s+\w*[- ]?peep-toe|deep-slouch|side-saddle|\bslouch\w*\b",
    re.I,
)


def refs_for_run(_spec: GameDaySpec) -> list[Path]:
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
    return "v5"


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
}
SENT_FROZEN_RUN_IDS: frozenset[int] = frozenset(SENT_FROZEN_SHA256)
UNSENT_QUEUE_RUN_IDS: tuple[int, ...] = tuple(s.run_id for s in WAVE21_SPECS if s.run_id not in SENT_FROZEN_RUN_IDS)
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
    if spec.run_id <= 834 or spec.run_id in SENT_FROZEN_RUN_IDS and builder_rev(spec) != "v5":
        if spec.run_id <= 834:
            raise ValueError(f"R{spec.run_id} belongs to {builder_rev(spec)}; frozen")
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
    else:
        txt = _build_prompt_v5(spec)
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
        pool_at_send = [(rid, t) for rid, t in declined if rid < spec.run_id] if is_sent else declined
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
        "unsent_queue": list(UNSENT_QUEUE_RUN_IDS),
        "user_selected_slots": USER_SELECTED_SLOTS,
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

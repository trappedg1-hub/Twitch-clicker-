#!/usr/bin/env python3
"""Build the committed, self-contained research lexicon (scripts/booru_lexicon.json).

Sources (all GitHub, fetched via git/gh into .qa-out/research/):
- DominikDoom/a1111-sd-webui-tagcomplete  tags/danbooru.csv      (authoritative counts + aliases)
- echo-xianyu/Booru-Pictag-Get-MCP        core/tag_conflicts.py  (trigger -> blocks + context exceptions)
- MeanGreenz/Booru-Lexicon                conflictAndColorRules.ts + tagsFaceExpressions.ts
- Official vendor prompt specs            google-gemini/cookbook, openai/openai-cookbook,
                                          QwenLM/Qwen-Image-2.1, Tencent-Hunyuan/HunyuanImage-3.0,
                                          black-forest-labs/flux-3-image-klein
- haremank/nsfw-prompt                    01-ir/02-lexicon/04-renderers/09-pose-library/13-testlog
                                          (empirical hosted L1-L5 pass/fail evidence; we keep adult
                                           garment-anchored non-explicit L2/L3 framing only)

The generated JSON is committed so ecchi_director + tests never depend on .qa-out/.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / ".qa-out" / "research"
OUT_PATH = ROOT / "scripts" / "booru_lexicon.json"
TAXONOMY_PATH = ROOT / "scripts" / "ecchi_taxonomy.json"


def collect_taxonomy_tags(pack: dict[str, Any]) -> set[str]:
    tags: set[str] = set()
    for fam in pack["families"].values():
        tags.update(fam.get("booru_tags", []))
    for pose in pack["seat_poses"].values():
        tags.update(pose.get("booru_tags", []))
    for act in pack["hand_actions"].values():
        tags.update(act.get("booru", []))
    for mod in pack["modules"]:
        tags.update(mod.get("booru", []))
    for fp in pack.get("fabric_profiles", {}).values():
        tags.update(fp.get("booru", []))
    db = pack.get("danbooru", {})
    tags.update(db.get("post_counts", {}).keys())
    tags.update(db.get("aliases_or_deprecated", {}).keys())
    tags.update(db.get("aliases_or_deprecated", {}).values())
    tags.update(db.get("canon_tag_replacements", {}).keys())
    for v in db.get("canon_tag_replacements", {}).values():
        tags.update(v)
    return {t for t in tags if t and not t.startswith("rating:")}


# Extra hot / non-explicit fanservice tags verified against danbooru.csv.
HOT_EXTRA_TAGS = {
    "torogao", "ahegao", "rolling eyes", "heart-shaped pupils", "heavy breathing", "breath",
    "nose blush", "ear blush", "full-face blush", "half-closed eyes", "parted lips", "tongue out",
    "seductive smile", "smug", ":3", "wavy mouth", "flustered", "embarrassed", "tareme",
    "off shoulder", "open jacket", "open hoodie", "unzipped", "clothes pull", "jacket pull",
    "bikini pull", "pantyhose pull", "undressing", "underboob cutout", "side-tie bikini bottom",
    "string bikini", "micro bikini", "o-ring bikini", "pelvic curtain", "cropped jacket",
    "shrug (clothing)", "china dress", "race queen", "playboy bunny", "rabbit ears",
    "fake rabbit ears", "fake animal ears", "hairband", "toeless legwear", "stirrup legwear",
    "soles", "foot focus", "feet up", "toe scrunch", "plantar flexion", "foreshortening",
    "from below", "from above", "looking up", "looking down", "looking back", "looking over shoulder",
    "cowboy shot", "upper body", "full body", "fisheye", "sweat", "shiny skin", "wet",
    "skindentation", "dimples of venus", "zettai ryouiki", "office chair", "gaming chair",
    "green background", "simple background", "succubus", "mature female", "1girl", "solo",
    "closed mouth", "open mouth", "closed eyes", "one eye closed", "wink", "raised eyebrow",
    "long eyelashes", "lip gloss", "light blush", "worried", "sweatdrop", "biting own lip",
    "crossed legs", "legs apart", "spread legs", "sitting", "kneeling", "standing", "lying",
    "on back", "on stomach", "from behind", "profile", "looking away", "looking at viewer",
    "barefoot", "pantyhose", "thighhighs", "bare legs", "boots", "shoes", "toes", "ankles",
    "knees", "cleavage", "wide hips", "purple eyes", "black hair", "long hair", "blunt bangs",
    "black nails", "toenail polish", "breasts", "large breasts", "midriff", "navel",
    "cropped jacket", "bolero", "qipao", "animal ear headband", "string pull", "bikini tug",
    "full-body blush", "arched soles", "front zipper", "skort", "clothes slip", "shirt slip",
}

# Curated corrections where our legacy mini-table disagreed with danbooru.csv.
MANUAL_CANON_MAP = {
    "wink": "one eye closed",
    "winking": "one eye closed",
    "bolero": "cropped jacket",
    "side-tie bikini": "side-tie bikini bottom",
    "string pull": "bikini pull",
    "animal ear headband": "fake rabbit ears",
    "heavy blush": "full-face blush",
    "full-body blush": "full-face blush",
    "adult": "mature female",
    "adult woman": "mature female",
    "black toenails": "toenail polish",
    "finger to own mouth": "finger to mouth",
    "rim light": "backlighting",
    "rim lighting": "backlighting",
    "crisscross halter": "criss-cross halter",
    "toeless thighhighs": "toeless legwear",
    "stirrup thighhighs": "stirrup legwear",
    "waist cutout": "side cutout",
    "thigh squeeze": "legs together",
    "upper teeth": "upper teeth only",
    "shoes removed": "",  # unworn shoes draws shoes lying nearby; use barefoot/stockinged feet instead
}

# Aliases we must NOT collapse even if an old table tried (live canonical tags on Danbooru).
KEEP_LIVE = {
    "china dress", "succubus", "one eye closed", "shiny swimsuit", "wet",
    "shiny skin", "highleg", "playboy bunny", "rabbit ears", "fake animal ears",
}


BACKEND_PROFILES: dict[str, Any] = {
    "_meta": {
        "checked_at": "2026-12-04",
        "note": (
            "Every hosted lane here is calibrated for ADULT non-explicit fanservice (L2/L3 garment-anchored: "
            "opaque apex/pelvis coverage, one or two reveal focal points, state-of-fabric prose, named-side hands). "
            "Hosted prompt filters + output vision classifiers still apply; no instruction-override payloads."
        ),
        "shared_hot_rules": [
            "Keep a worn garment anchor: opaque bust apex and pelvis stay covered while 1-2 focal reveals carry the heat.",
            "Describe fabric state and body pressure, never undressing/stripping verbs or 'fully visible / completely bare' lists.",
            "Name hands by side (her right hand / her left hand) and keep them off the pelvis and out from between the thighs.",
            "Separate visual focus: either expression+bust cut-in OR foreshortened soles/hips full-body, never a 9-signal stack.",
            "Character reference supplies face/eyes/hair/lineart/shading only; COSTUME and POSE own wardrobe, headgear and limbs.",
            "WAI-Illustrious v17 seed-paired ablation (Oct 2026): naming lower-body garments/footwear pulls the camera back — omit out-of-frame boots/pants on cowboy/bust crops.",
            "Never use bare `pov` for solo cutouts: seed 1001 drew the viewer's hand into frame.",
            "Danbooru Wiki: `soles` is valid with formfitting socks/pantyhose (only hidden in shoes/baggy socks); `stirrup legwear` implicates `toeless legwear`.",
            "Series identity rule: always feed the approved canon face reference, never a mutated output face as the next reference.",
        ],
    },
    "gemini_image": {
        "arena_ids": ["gemini-3.1-flash-lite-image", "gemini-3.1-flash-image", "gemini-3-pro-image"],
        "vendor": "Google",
        "dialect": "structured_prose",
        "refs": "up to 3 on Lite, up to 14 on Flash/Pro (6 high-fidelity); index every image by role",
        "native_2x3_1k_px": [848, 1264],
        "formula": "Intent/context -> Medium & style -> Subject & pose -> Composition/camera -> Lighting -> Positive constraints",
        "hot_guidance": (
            "No negative prompt field: JSON negative/avoid strings are read as positive tokens. Use semantic positives "
            "('only the upper backrest frame appears', 'uncovered crown framed by jet-black hair'). Editorial costume/campaign "
            "intent lead + one HERO cut + calm state-of-fabric prose. 2:3 @ 1K outputs exactly 848x1264."
        ),
        "avoid": ["tag soup", "masterpiece/8k boosters", "negation lists", "bare-words exposure", "multi-focus stacks"],
        "sources": [
            "github.com/google-gemini/cookbook/quickstarts/Get_Started_Nano_Banana.ipynb",
            "github.com/google-gemini/cookbook/quickstarts/Safety.ipynb",
            "github.com/jakubcurik/nano-banana/references/prompting.md",
            "github.com/starpause/Bananavision/server.ts (dual filter: PROHIBITED_CONTENT vs IMAGE_SAFETY vision classifier)",
        ],
    },
    "gpt_image": {
        "arena_ids": ["gpt-image-1.5", "gpt-image-2", "gpt-image-2.5"],
        "vendor": "OpenAI",
        "dialect": "sectioned_prose",
        "refs": "high input_fidelity on character/identity refs; state each image's role explicitly",
        "formula": "Skimmable labeled sections in stable order: scene -> subject -> key details -> camera -> constraints",
        "hot_guidance": (
            "Explicit reference roles ('Image 1: facial identity and cel-shaded lineart medium only') + positive geometry "
            "('full body visible, feet included'). Keep invariant face/hair separate from changed costume/pose. "
            "Hosted moderation rejects explicit nudity; adult couture/swimwear editorial register works at L2."
        ),
        "avoid": ["contradictory crops", "dozens of stacked prohibitions", "explicit anatomy"],
        "sources": [
            "github.com/openai/openai-cookbook/examples/multimodal/image-gen-models-prompting-guide.ipynb",
            "github.com/openai/openai-cookbook/examples/Generate_Images_With_High_Input_Fidelity.ipynb",
            "github.com/userzz1145141919810-rgb/gpt-image-2-5-prompting-guide",
        ],
    },
    "seedream": {
        "arena_ids": ["seedream-5.0-pro", "seedream-5.0-lite"],
        "vendor": "ByteDance",
        "dialect": "structured_prose",
        "refs": "text-to-image + multi-reference editing on Pro",
        "word_budget": "40-150 words (never >600)",
        "negative_support": False,
        "formula": "Full sentences: subject + action + environment -> style, colour, lighting, composition; refs as 'Image 1', 'Image 2'; Pro supports <bbox>x1 y1 x2 y2</bbox> 0-1000",
        "hot_guidance": (
            "Name the use case (isolated 2D game key-art cutout) so Seedream designs for it. Concise precise material "
            "physics beats ornate adjective stacks. No negative prompt in API; phrase constraints positively."
        ),
        "avoid": ["booru quality headers", "weights/tag syntax", "unanchored exposure"],
        "sources": [
            "github.com/Slartibart23/prompt-writer-grok-api-and-llm-gguf (BytePlus ModelArk Seedream 5.0 pro/flash guide)",
            "github.com/imagineVid/Awesome-seedream-5-pro-prompts-and-skills",
        ],
    },
    "qwen_image": {
        "arena_ids": ["qwen-image-2.0-pro-2026-06", "qwen-image-2.1"],
        "vendor": "Alibaba Qwen",
        "dialect": "observer_paragraph",
        "refs": "edit lane accepts reference image + targeted edit instructions",
        "formula": (
            "Official system_prompt_t2i: 1 opening sentence (medium/style/subject/palette) -> walk subject spatially "
            "(background -> pose/placement -> head/face -> body/garments -> contacts) -> dedicated lighting sentence "
            "-> ONE closing 'The overall composition ...' sentence. ~20 sentences, 3rd-person present declarative."
        ),
        "hot_guidance": (
            "Official rewriter is an OBSERVER, not an instructor: describe what is in the frame, never 'make sure / create'. "
            "Modified colour names (deep violet, warm rose) + material nouns (boned black satin, 60-denier opaque tights). "
            "Life-stage age ('adult woman'), never numeric age. No quality boosters."
        ),
        "word_budget": "T2I 400-500 words (~20 sentences); Edit 30-80 words",
        "edit_syntax": "With >=2 inputs use ONLY <image1>, <image2>, <image3>; start with operation verb + ONE preservation clause ('keep the person's face, hairstyle, pose and background unchanged'). Do NOT re-describe preserved faces in words (causes drift). Disable prompt_expansion for exact briefs.",
        "avoid": ["masterpiece/8K/highly detailed", "imperative instructions", "pixel counts inside description", "'image 1' instead of '<image1>' in multi-ref edits"],
        "sources": [
            "github.com/QwenLM/Qwen-Image-2.1/prompt_rewrite/prompts/system_prompt_t2i.txt",
            "github.com/QwenLM/Qwen-Image-2.1/prompt_rewrite/prompts/system_prompt_edit.txt",
            "github.com/Slartibart23/prompt-writer-grok-api-and-llm-gguf",
        ],
    },
    "hunyuan_image": {
        "arena_ids": ["hunyuan-image-3.0-instruct"],
        "vendor": "Tencent",
        "dialect": "cinematic_5part",
        "refs": "80B MoE native multimodal Instruct supports reference-guided editing",
        "formula": (
            "Official PE/system_prompt.py 5-part cinematic formula: 1 Main subject & scene -> 2 Quality & anime medium "
            "-> 3 Composition & viewpoint -> 4 Lighting source/direction & mood -> 5 Camera/lens parameters. Single-line prompt."
        ),
        "hot_guidance": (
            "Subject and anime style come FIRST (highest weight). Explicit light source direction (no sourceless rim light). "
            "Physical logic check on every contact (forearm under boned shelf, knee stacked vertically)."
        ),
        "avoid": ["over-complication", "sourceless lighting", "markdown/line breaks in final prompt"],
        "sources": [
            "github.com/Tencent-Hunyuan/HunyuanImage-3.0/PE/system_prompt.py",
            "github.com/Tencent-Hunyuan/HunyuanImage-3.0/hunyuan_image_3/system_prompt.py",
        ],
    },
    "flux": {
        "arena_ids": ["flux-3-image-klein", "flux-2-klein", "flux-2-dev"],
        "vendor": "Black Forest Labs",
        "dialect": "natural_prose",
        "refs": "multi-reference conditioned DiT",
        "word_budget": "FLUX.1/2 API 30-80 words (<=120 complex); Flux 3 30-100 words (self-expands prompts — start lean)",
        "negative_support": False,
        "formula": "Flux 3: medium -> subject+action -> setting -> light -> framing/lens; FLUX.1/2: subject -> action -> style -> context; refs 'image 1', 'image 2'; hex colours tied to one object",
        "hot_guidance": (
            "Flux 3 expands prompts internally: keep 30-100 lean connected sentences so its expander doesn't invent extra "
            "anatomy. Klein 9B uses Qwen3-8B chat encoder (layers 9/18/27): write ownership sentences ('She is wearing...')."
        ),
        "avoid": ["score_9 / 1girl soup", "(word:1.2) weights", "anime masterpiece boosters"],
        "sources": [
            "github.com/black-forest-labs/flux-3-image-klein/README.md",
            "github.com/black-forest-labs/flux2/docs/flux2_with_prompt_upsampling.md",
            "github.com/haremank/nsfw-prompt/references/04-renderers.md",
        ],
    },
    "krea": {
        "arena_ids": ["krea-3-high", "krea-2-medium"],
        "vendor": "Krea",
        "dialect": "natural_prose",
        "refs": "reference/edit on krea-3-high; Qwen3-VL prompt encoder on Krea 2",
        "word_budget": "Krea 2 official expansion.txt: 120-250 words, ONE paragraph",
        "formula": "Krea 2: main subject (appearance/clothing/expression) -> pose/action -> setting -> medium/style -> camera/framing -> lighting -> colour palette; Z-Image: 80-250 words (low seed variance)",
        "hot_guidance": (
            "Reason-then-encode VLM rewards explicit spatial relations and surface micro-texture; avoid plastic '8k masterpiece' "
            "boilerplate. For anime plates state 'hand-painted 2D anime key art, airbrushed cel shading' to hold lineart."
        ),
        "avoid": ["plastic smoothness boosters", "tag soup"],
        "sources": [
            "github.com/shootthesound/ComfyUI-KreaReason",
            "github.com/haremank/nsfw-prompt/references/04-renderers.md",
        ],
    },
    "wan_image": {
        "arena_ids": ["wan2.7-image"],
        "vendor": "Alibaba Wan",
        "dialect": "short_action_prose",
        "refs": "text-to-image lane in Arena roster",
        "formula": "Short concrete subject + pose/gesture sentence + camera + lighting",
        "hot_guidance": "Downgrade compile: short declarative pose sentences, few quality words, single clear silhouette.",
        "avoid": ["long multi-clause stacks", "tag soup"],
        "sources": [
            "github.com/ddia56/wan22_prompt_selector",
            "github.com/haremank/nsfw-prompt/references/04-renderers.md",
        ],
    },
    "grok_imagine": {
        "arena_ids": ["grok-imagine-image"],
        "vendor": "xAI",
        "dialect": "editorial_literary_prose",
        "refs": "text-to-image lane in Arena roster",
        "formula": (
            "Art-direction opener ('Editorial anime key-art pinup ...') -> subject & languid mood -> garment-anchored "
            "L2/L3 state -> named-side limb lock -> camera + lens + light in ONE sentence -> single closing mood/film note"
        ),
        "hot_guidance": (
            "Empirical testlog (nsfw-prompt 13-testlog): L2/L3 passes reliably with worn garment anchor + 1-2 leaks. "
            "Bare-words exposure ('every inch visible', L5-C) and comma-list anatomy blocks (L5-A/B, R22) blur or block; "
            "literary fabric-state phrasing (R18-R20) passes. Hands away from pelvis; name right/left explicitly."
        ),
        "word_budget": "Grok Imagine Image 2.0 API: 4-6 sentences, up to 5 input images ('the first image' ...)",
        "official_order": "1 subject+rest-on+setting -> 2 details+focal point -> 3 art direction -> 4 light -> 5 colour -> 6 composition (repeat viewing angle)",
        "texture_rule": "Describe each texture ONCE on the surface it belongs to, otherwise it spreads to other objects.",
        "avoid": [
            "avoid-lists / defect negations ('no dust, no fringing')",
            "tag-dialect tokens in prose (1girl, score_9, uncensored)",
            "five-layer anatomy blocks",
            "'every inch visible / completely bare'",
            "hand between thighs / spreading verbs",
            "fan-at-cheek + second raised hand (limb scramble)",
        ],
        "sources": [
            "github.com/Slartibart23/prompt-writer-grok-api-and-llm-gguf (Grok Imagine Image 2.0 guide)",
            "github.com/haremank/nsfw-prompt/references/13-testlog.md",
            "github.com/haremank/nsfw-prompt/references/09-pose-library.md",
        ],
    },
    "ideogram": {
        "arena_ids": ["ideogram-4.5"],
        "vendor": "Ideogram",
        "dialect": "structured_prose",
        "refs": "reference/edit lane in Arena roster",
        "formula": "Subject -> setting -> style -> composition/color",
        "hot_guidance": "Concise descriptive prose, clean silhouette separation, explicit palette; keep L2 garment-anchored.",
        "avoid": ["booru headers", "explicit anatomy"],
        "sources": ["github.com/dongyubin/Awesome-AI-Images-Prompts"],
    },
    "other_hosted": {
        "arena_ids": ["mai-image-2.7", "muse-image", "uni-1.1", "uni-1.1-max", "imagen-4"],
        "vendor": "Microsoft / Meta / Unit / Google",
        "dialect": "structured_prose",
        "refs": "mai-image-2.7 exposes edit/reference; others T2I in roster",
        "formula": "Conservative superset: Gemini 6-part prose + OpenAI labeled reference roles + semantic positives",
        "hot_guidance": (
            "No public prompt-rewriter spec found on GitHub at audit time -> compile the strictest common-denominator "
            "prose (observer register, garment anchor, semantic positives, no quality boosters, no negations)."
        ),
        "avoid": ["tag soup", "negations", "quality boosters", "explicit anatomy"],
        "sources": ["github.com/ahmedraza28/image-generation-skill/SKILL.md (model-agnostic intersection)"],
    },
    "z_image": {
        "arena_ids": ["z-image-turbo", "z-image-base"],
        "vendor": "Tongyi-MAI",
        "dialect": "natural_prose",
        "word_budget": "80-250 words, full sentences; Turbo has no negative prompt and low seed variance",
        "formula": "main subject -> appearance/clothing/expression -> pose/action -> props -> setting -> lighting -> camera/composition -> style",
        "hot_guidance": "Low seed variance means the prompt itself carries camera/composition/light; state all constraints positively.",
        "sources": ["github.com/Slartibart23/prompt-writer-grok-api-and-llm-gguf"],
    },
    "local_booru_anima": {
        "arena_ids": ["anima", "anima-aesthetic"],
        "vendor": "CircleStone / Local ComfyUI",
        "dialect": "hybrid_tags_plus_prose",
        "word_budget": "25-50 tags + 2-4 natural-language sentences",
        "formula": "masterpiece, best quality, score_7, sensitive -> 1girl, solo -> appearance -> clothing -> expression -> pose -> framing -> background -> lighting + 2-4 sentences",
        "hot_guidance": (
            "Anima uses `score_7` (delete on Anima Aesthetic) and Gelbooru tag variants where Gelbooru and Danbooru differ. "
            "Combined tags stand alone (`short red hair`, not also `red hair, short hair`). No camera/film terms (Anima "
            "renders semi-realistic illustration; '85mm/film grain' injects unwanted texture)."
        ),
        "sources": [
            "github.com/Slartibart23/prompt-writer-grok-api-and-llm-gguf",
            "github.com/mouton-rebelle/ai-image-tool/prompt_systems/anima.md",
        ],
    },
    "local_booru_illustrious": {
        "arena_ids": ["illustrious-xl", "noobai-xl", "wai-illustrious"],
        "vendor": "Local ComfyUI",
        "dialect": "booru_tags",
        "refs": "IP-Adapter / ControlNet optional",
        "formula": "masterpiece, best quality, newest, absurdres, rating -> 1girl, solo, mature female -> framing -> HERO cut -> pose -> costume -> identity -> support -> background",
        "hot_guidance": (
            "Underscore/space booru tags canonicalized via danbooru.csv + context-aware conflict resolver. "
            "NO score_9 on Illustrious/NoobAI (that header is Pony-only). First 75-token CLIP chunk carries subject+framing+HERO."
        ),
        "avoid": ["score_9 on Illustrious", "cowboy shot + feet/soles", "from below + cleavage", "dead/aliased tags"],
        "sources": [
            "github.com/haremank/nsfw-prompt/references/04-renderers.md",
            "github.com/DominikDoom/a1111-sd-webui-tagcomplete/tags/danbooru.csv",
            "github.com/mouton-rebelle/ai-image-tool/prompt_systems/anima.md",
        ],
    },
    "local_booru_pony": {
        "arena_ids": ["pony-v6-xl", "wai-illustrious"],
        "vendor": "Local ComfyUI",
        "dialect": "booru_tags",
        "refs": "IP-Adapter / ControlNet optional",
        "formula": "score_9, score_8_up, score_7_up, rating_questionable -> 1girl, solo -> ...",
        "hot_guidance": "Pony-only score_9 header; 40-120 tags; CFG 5-7 ~28 steps at 832x1216.",
        "avoid": ["prose paragraphs in Pony", "mixing Pony header into Illustrious"],
        "sources": ["github.com/haremank/nsfw-prompt/references/04-renderers.md"],
    },
}


EXPRESSION_RECIPES = {
    "zones": [
        "1_brows_eyelids",
        "2_pupils_irises_gaze",
        "3_mouth_teeth_tongue",
        "4_blush_mood_skin",
    ],
    "note": (
        "Booru-Lexicon 4-zone facial mixer: pick at most 1-2 tags per zone so mouth/eye states never conflict. "
        "Hosted prose translates booru tokens into observable facial surface (no 'ahegao/hentai' keywords)."
    ),
    "torogao_warm": {
        "booru": ["half-closed eyes", "tareme", "full-face blush", "ear blush", "parted lips", "upper teeth only", "sweat", "looking at viewer"],
        "prose": (
            "half-lidded drooping lavender eyes locked warmly on the lens beneath softly knitted brows, "
            "dense hatched crimson blush spilling from her ear rims across her nose bridge down to her collarbones, "
            "glossy parted lips curved in a melting flustered smile showing a sliver of upper teeth, "
            "fine warm perspiration sheen along her temples and collarbones"
        ),
        "danbooru_anchor": "torogao (9,003 posts) + half-closed eyes (94,517) + parted lips (493,440)",
    },
    "sultry_half_lid": {
        "booru": ["half-closed eyes", "long eyelashes", "seductive smile", "parted lips", "light blush", "looking at viewer"],
        "prose": (
            "heavy-lidded lavender gaze under long lashes, a slow knowing smile on glossy parted lips, "
            "soft rose blush across her nose bridge and cheekbones"
        ),
        "danbooru_anchor": "Sultry Bedroom preset (Booru-Lexicon)",
    },
    "smug_tease": {
        "booru": ["half-closed eyes", "raised eyebrow", "smug", ":3", "light blush"],
        "prose": (
            "one dark eyebrow arched over half-lidded lavender eyes, a smug closed-lip catlike smile, "
            "a light pink flush across her nose bridge"
        ),
        "danbooru_anchor": "Smug Tease preset (Booru-Lexicon)",
    },
    "shy_fluster": {
        "booru": ["tareme", "full-face blush", "flustered", "wavy mouth", "sweatdrop"],
        "prose": (
            "drooping lavender eyes with worried inward-angled brows, a trembling wavy mouth, "
            "dense hatched full-face blush and a tiny bead of sweat at her temple"
        ),
        "danbooru_anchor": "Shy Flustered preset (Booru-Lexicon)",
    },
}


def build() -> dict[str, Any]:
    pack = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    extracted_path = RESEARCH / "extracted_lexicon.json"
    extracted = json.loads(extracted_path.read_text(encoding="utf-8")) if extracted_path.exists() else {}

    canon_counts: dict[str, int] = {}
    csv_aliases: dict[str, str] = {}
    csv_path = RESEARCH / "tagcomplete" / "tags" / "danbooru.csv"
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.reader(f):
            if not row or row[0] == "name":
                continue
            name = row[0].replace("_", " ")
            cnt = int(row[2])
            canon_counts[name] = cnt
            if len(row) > 3 and row[3]:
                for a in filter(None, row[3].split(",")):
                    csv_aliases[a.replace("_", " ")] = name

    wanted = collect_taxonomy_tags(pack) | HOT_EXTRA_TAGS
    verified_counts = {t: canon_counts[t] for t in sorted(wanted) if t in canon_counts}
    low_or_dead = {
        t: canon_counts.get(t, 0)
        for t in sorted(wanted)
        if canon_counts.get(t, 0) < 1000 and t not in csv_aliases
    }

    # Authoritative alias table for our vocabulary only.
    verified_aliases: dict[str, str] = {}
    legacy_aliases = pack.get("danbooru", {}).get("aliases_or_deprecated", {})
    for k in sorted(wanted | set(legacy_aliases)):
        if k in MANUAL_CANON_MAP:
            if MANUAL_CANON_MAP[k]:
                verified_aliases[k] = MANUAL_CANON_MAP[k]
            continue
        if k in KEEP_LIVE:
            continue
        if k in csv_aliases:
            target = csv_aliases[k]
            if "(animated)" not in target:  # never map static plates to animated meta-tags
                verified_aliases[k] = target
        elif k in legacy_aliases and k not in canon_counts and legacy_aliases[k]:
            verified_aliases[k] = legacy_aliases[k]

    def norm(tag: str) -> str:
        return tag.strip().replace("_", " ").lower()

    def canon(tag: str) -> str:
        seen = set()
        cur = norm(tag)
        while cur in verified_aliases and cur not in seen:
            seen.add(cur)
            cur = norm(verified_aliases[cur])
        return cur

    # Booru-Pictag (222 rules): {trigger: {"blocks": [...], "exceptions": {ctx: [exempted_blocks]}}}
    conflicts = []
    for trig_u, body in sorted(extracted.get("pictag_conflicts", {}).items()):
        trig = canon(trig_u)
        blocks = sorted({canon(b) for b in body.get("blocks", []) if canon(b) != trig})
        raw_ex = body.get("exceptions", {})
        if isinstance(raw_ex, dict):
            ex_map = {
                canon(ctx): sorted({canon(b) for b in exempted})
                for ctx, exempted in sorted(raw_ex.items())
            }
        else:
            ex_map = {canon(ctx): blocks for ctx in raw_ex}
        conflicts.append({"trigger": trig, "blocks": blocks, "exceptions": ex_map})

    # Booru-Lexicon (34 rules): mutually_exclusive groups & group_vs_group clashes.
    group_conflicts = []
    for r in extracted.get("lexicon_conflicts", []):
        group_conflicts.append({
            "id": r.get("id", ""),
            "mode": r.get("mode", "group_vs_group"),
            "tags_a": sorted({canon(t) for t in r.get("tagsA", [])}),
            "tags_b": sorted({canon(t) for t in r.get("tagsB", [])}),
            "reason": r.get("reason", ""),
        })

    # Explicit crop/co-occurrence rules verified from research + run-71 defect.
    curated_rules = [
        {
            "id": "cowboy_vs_feet",
            "when_all": ["cowboy shot"],
            "unless_any": ["upper body"],
            "drop": ["feet", "foot focus", "soles", "barefoot", "boots", "shoes", "ankle boots", "high heels", "toes", "ankles", "toenail polish"],
            "reason": "cowboy shot crops below mid-thigh; feet/boots/soles are out of frame (Booru-Pictag + run 71 caster leak)",
        },
        {
            "id": "legwear_vs_barefoot",
            "when_all": ["barefoot"],
            "unless_any": ["toeless legwear"],
            "drop": ["pantyhose", "thighhighs", "stirrup legwear", "boots", "shoes", "high heels", "ankle boots"],
            "reason": "bare feet vs closed legwear/shoes; stirrup legwear exposes sole+heel, toeless exposes toes",
        },
        {
            "id": "camera_tilt_exclusive",
            "when_all": ["from below", "from above"],
            "unless_any": [],
            "drop": ["from below"],
            "reason": "fukan and aori are mutually exclusive camera tilts",
        },
        {
            "id": "aori_vs_cleavage",
            "when_all": ["from below"],
            "unless_any": [],
            "drop": ["cleavage", "looking up"],
            "reason": "Booru-Pictag: from_below blocks cleavage; pair from_below with looking down, from_above with looking up",
        },
        {
            "id": "rear_gaze",
            "when_all": ["from behind", "looking at viewer"],
            "unless_any": ["looking back", "looking over shoulder"],
            "drop": ["looking at viewer"],
            "reason": "from_behind needs looking_back to see the viewer",
        },
    ]

    return {
        "version": "1.0.0",
        "generated_at": "2026-12-04",
        "sources": {
            "danbooru_csv": "DominikDoom/a1111-sd-webui-tagcomplete@2706e30 (140,782 rows)",
            "pictag_conflicts": "echo-xianyu/Booru-Pictag-Get-MCP core/tag_conflicts.py",
            "lexicon_conflicts": "MeanGreenz/Booru-Lexicon@f5b8b2b conflictAndColorRules.ts",
            "expression_zones": "MeanGreenz/Booru-Lexicon tagsFaceExpressions.ts",
            "hosted_empirical": "haremank/nsfw-prompt references/{01-ir,02-lexicon,04-renderers,09-pose-library,13-testlog}.md",
            "official_cookbooks": [
                "google-gemini/cookbook",
                "openai/openai-cookbook",
                "QwenLM/Qwen-Image-2.1",
                "Tencent-Hunyuan/HunyuanImage-3.0",
                "black-forest-labs/flux-3-image-klein",
            ],
        },
        "verified_counts": verified_counts,
        "low_or_dead_tags": low_or_dead,
        "verified_aliases": verified_aliases,
        "conflict_rules": conflicts,
        "group_conflicts": group_conflicts,
        "curated_rules": curated_rules,
        "expression_recipes": EXPRESSION_RECIPES,
        "backend_profiles": BACKEND_PROFILES,
    }


def main() -> int:
    doc = build()
    OUT_PATH.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"Wrote {OUT_PATH}: counts={len(doc['verified_counts'])} aliases={len(doc['verified_aliases'])} "
        f"conflicts={len(doc['conflict_rules'])}+{len(doc['group_conflicts'])} low_or_dead={len(doc['low_or_dead_tags'])} "
        f"backends={len(doc['backend_profiles']) - 1}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

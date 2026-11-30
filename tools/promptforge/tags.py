"""Danbooru-style tag layer for the local SDXL pipeline.

Prose sheets work on the platform generator (it is an instruction-following model).
Illustrious/NoobAI are tag-trained instead: they read a comma-separated list of
Danbooru concepts, weight them with `(tag:1.2)`, and encode them in ~75-token chunks
separated by `BREAK`. Chopping our prose into commas — the first thing I tried — gives
truncated sentences and guards leaking into the positive prompt, which is worse than
useless.

So the tags are written as tags, once, next to the prose blocks they mirror. If a prose
block changes, this file changes with it; `tests/promptforge_test.py` checks that every
pose and wardrobe state has a tag entry, so the two cannot silently diverge.

Tag names follow the Danbooru tag group pages (posture, legwear, footwear) so that a
model trained on that vocabulary recognises them.
"""

from __future__ import annotations

BASE = [
    "masterpiece", "best quality", "1girl", "solo", "miya",
    "full body", "vertical composition",
    "black office chair", "mesh backrest", "armrests", "five star base with castors",
    "flat green background", "chroma key", "simple background",
]

FACE = [
    "black hair", "long hair", "blunt bangs", "violet eyes", "half-closed eyes",
    "thick eyelashes", "blush", "diagonal blush hatching", "parted lips",
    "headphones", "over-ear headphones",
]

BODY = [
    "slim", "narrow waist", "long legs", "long neck", "soft light", "glazed highlights",
    "cel shading", "thin lineart",
]

OUTFIT_TAGS = {
    "closed": ["black kigurumi", "ribbed jersey", "zipper", "hood", "animal hood ears",
               "black pantyhose"],
    "open": ["black kigurumi", "open clothes", "unzipped", "off shoulder",
             "black lace bra", "black lace panties", "black pantyhose"],
    "wrap": ["black kigurumi", "clothes around waist", "draped clothes", "one shoulder bare",
             "black lace bra", "black pantyhose"],
    "ring": ["black kigurumi", "clothes around waist", "bunched fabric", "bare shoulders",
             "black lace bra", "black lace panties", "thighhighs", "lace trim"],
    "hung": ["black kigurumi on chair", "black lace bra", "black lace panties",
             "thighhighs", "lace trim"],
}

# Feet are a separate fetish accent in this ladder, so they are tagged explicitly rather
# than left to "barefoot".
FEET = ["foot focus", "soles", "toes", "toe seams", "high arches", "pantyhose feet"]

POSE_TAGS = {
    "stretch": ["all fours", "arched back", "looking back", "over shoulder", "no feet"],
    "open_seated": ["sitting", "legs apart", "knees up", "feet on seat", "hand behind head"],
    "legs_up": ["sitting", "legs up", "crossed ankles", "feet up", "foot focus", "sole focus"],
    "side_saddle": ["sitting", "yokozuwari", "legs together", "feet stacked", "foot focus"],
    "lean_knees": ["sitting", "leaning forward", "knees up", "hugging knees", "foot focus"],
    "kneel_tall": ["kneeling", "arms up", "arched back", "wariza", "foot focus"],
    "leg_over_armrest": ["sitting", "leg up", "one leg over armrest", "foot focus",
                         "sole focus"],
    "curl_foot": ["sitting", "knees to chest", "hugging own legs", "foot focus",
                  "sole focus", "feet together"],
}

CAMERA = {
    "plate": ["full body", "cowboy shot of the chair", "green above the head"],
    "close": ["portrait", "upper body", "face focus"],
}

STYLE = ["anime coloring", "detailed shading", "glossy skin", "rim light"]

# Guards: a diffusion model has no notion of "no", so they live here, in the negative.
NEGATIVE = [
    "lowres", "worst quality", "low quality", "jpeg artifacts", "blurry",
    "bad anatomy", "bad proportions", "extra limbs", "extra arms", "extra legs",
    "missing limbs", "missing legs", "fused fingers", "extra fingers", "six fingers",
    "melted toes", "extra toes", "six toes", "shoes", "socks", "sneakers",
    "cropped head", "cropped base", "out of frame", "watermark", "signature", "text",
    "grey background", "studio floor", "photorealistic", "3d", "monochrome", "sketch",
    "corset", "bustier", "lace-up front", "eyelets",
]


def _weight(tags: list[str], weight: float) -> str:
    return ", ".join(f"({t}:{weight})" for t in tags)


def prompt(pose: str, wardrobe: str, chunks: int | None = None) -> str:
    """Tag prompt in BREAK-separated chunks, most important first."""
    if pose not in POSE_TAGS:
        raise KeyError(f"unknown pose {pose!r}")
    if wardrobe not in OUTFIT_TAGS:
        raise KeyError(f"unknown wardrobe {wardrobe!r}")
    parts = [
        _weight(BASE[:6], 1.2) + ", " + ", ".join(BASE[6:]),
        ", ".join(FACE),
        ", ".join(BODY),
        ", ".join(OUTFIT_TAGS[wardrobe]),
        ", ".join(POSE_TAGS[pose]) + ", " + ", ".join(FEET),
        ", ".join(STYLE) + ", " + ", ".join(CAMERA["plate"]),
        "sharp lineart, clean shading",
    ]
    if chunks is not None:
        parts = parts[:chunks]
    return "\nBREAK\n".join(parts)


def negative() -> str:
    return ", ".join(NEGATIVE)

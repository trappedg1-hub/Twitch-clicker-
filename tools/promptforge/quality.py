"""Prompt quality rules for SDXL anime checkpoints.

Nothing here is about getting past a moderator. Everything here is about the two
things that actually decide whether a frame comes back *right*:

1. CLARITY — one subject, one camera, one outfit state, stated once. Vague phrasing
   ("she shows her feet", "the pose is sexy") produces both a bad render and an
   unpredictable moderation verdict, because the model has to guess.
2. STRUCTURE — SDXL encodes in ~75-token chunks, and tokens near the front of a chunk
   carry more attention. Order is: subject → face → body → outfit state → pose →
   camera/framing → style → background. `BREAK` starts a new chunk so later blocks are
   not pushed out of the budget.

Sources for the numbers: SDXL/ComfyUI weighting and BREAK behaviour (apatero.com prompt
weighting guide; asagi4/comfyui-prompt-control docs; Danbooru-tag prompting practice for
Illustrious/NoobAI).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# ~75 tokens per chunk is the CLIP budget; 1 token ≈ 4 chars for English prose.
CHUNK_TOKENS = 75
CHARS_PER_TOKEN = 4

ORDER = ("subject", "face", "body", "outfit", "pose", "camera", "style", "background")

# Ambiguous phrasings: they resolve to different pictures on different runs and hand the
# moderation model an interpretation instead of a description. Each entry is
# (pattern, why, rewrite).
AMBIGUOUS: list[tuple[str, str, str]] = [
    (r"\bshows? (her|the) (feet|foot|legs?)\b",
     "no camera or frame position is given",
     "state where they are: 'both feet raised into the lower third of the frame'"),
    (r"\b(presented|offered) to the (lens|camera)\b",
     "reads as a gesture; the model guesses the angle",
     "give the geometry: 'the soles facing the viewer, the toes at the top'"),
    (r"\bsexy\b|\bseductive\b|\bhot\b",
     "an adjective with no geometry behind it",
     "describe the cause: 'shoulders drawn back, chin lifted, lids low'"),
    (r"\b(pose|position) is (nice|good|cool)\b",
     "no joints named",
     "name the joints and the contact points"),
    (r"\bsome (fingers|toes)\b",
     "a count that is not a count",
     "'five toes on each foot', 'four fingers and one thumb'"),
    (r"\bher (hand|arm|leg) (is )?(near|around)\b",
     "which side is never stated",
     "'her near hand', 'her far arm'"),
    (r"\bthe chair\b(?! and)", "fine, but say which part holds weight",
     "'the top edge of the backrest', 'the front edge of the seat'"),
]

GUARDS = {
    "zero shoes": "footwear is invented unless excluded",
    "five castors": "the base crops or loses a leg",
    "five toes": "toes fuse without the count",
    "two arms": "third limbs appear on folded poses",
    "vibrant green": "a flat green field is required for the key pass",
}


@dataclass
class Quality:
    tokens: int = 0
    chunks: int = 0
    order_ok: bool = True
    missing_order: list[str] = field(default_factory=list)
    ambiguous: list[str] = field(default_factory=list)
    missing_guards: list[str] = field(default_factory=list)

    def render(self) -> str:
        lines = [f"~{self.tokens} tokens in {self.chunks} chunk(s) of {CHUNK_TOKENS}"]
        if self.missing_order:
            lines.append("order: missing " + ", ".join(self.missing_order))
        for a in self.ambiguous:
            lines.append("ambiguous: " + a)
        for g in self.missing_guards:
            lines.append("guard: " + g)
        return "\n".join(lines)


def estimate_tokens(text: str) -> int:
    return max(1, round(len(text) / CHARS_PER_TOKEN))


def check(text: str) -> Quality:
    q = Quality()
    q.tokens = estimate_tokens(text)
    q.chunks = max(1, -(-q.tokens // CHUNK_TOKENS))
    low = text.lower()
    for marker, name in (
        ("body:", "subject/body"), ("face:", "face"), ("outfit:", "outfit"),
        ("pose:", "pose"), ("layout:", "camera"), ("style:", "style"),
        ("background:", "background"),
    ):
        if marker not in low:
            q.missing_order.append(name)
    q.order_ok = not q.missing_order
    for pattern, why, fix in AMBIGUOUS:
        m = re.search(pattern, low)
        if m:
            q.ambiguous.append(f"'{m.group(0)}' — {why}; {fix}")
    for guard, why in GUARDS.items():
        if guard not in low:
            q.missing_guards.append(f"'{guard}' ({why})")
    return q


def to_sdxl(text: str, weights: dict[str, float] | None = None) -> tuple[str, str]:
    """Turn our prose sheet into (positive, extra_negative) for a tag-trained checkpoint.

    Prose works on some models, but Illustrious/NoobAI are Danbooru-tag trained: they want
    comma-separated concepts, the important ones first. Rules used here:

    * guard sentences ("no extra limbs", "zero shoes") move to the NEGATIVE prompt — a
      diffusion model has no notion of "no", it just reads the noun;
    * sentences that only point at the anchor ("exactly the anatomy of reference 1") are
      dropped and replaced by the character trigger, because a local run has a LoRA, not
      our reference image;
    * everything else is split into short tags and packed into ~75-token chunks with
      BREAK, most important first.

    Returns (positive, extra_negative).
    """
    body = re.sub(r"^(FORMAT|LAYOUT|BODY|FACE|OUTFIT|POSE|ANATOMY|COUNT CHECK|STYLE|"
                  r"BACKGROUND|HEAT):\s*", "", text, flags=re.MULTILINE)
    body = re.sub(r"^One polished.*?exactly\.\s*", "", body, flags=re.DOTALL)
    chunks = re.split(r"[.;]\s+|\n+", body)
    tags: list[str] = []
    neg: list[str] = []
    for part in chunks:
        part = " ".join(part.split()).strip(" .;—,")
        if not part:
            continue
        low = part.lower()
        if low.startswith(("no ", "nothing ", "not a ", "zero ", "nobody")):
            neg.append(part)
            continue
        if "reference 1" in low or "reference 2" in low:
            continue
        for piece in part.split(","):
            piece = piece.strip(" .;—")
            if piece:
                tags.append(piece[:80])
    if weights:
        tags = [f"({t}:{weights[t]})" if t in weights else t for t in tags]
    head = ["masterpiece, best quality, 1girl, solo, miya, full body"]
    lines = [", ".join(head)]
    chunk: list[str] = []
    for t in tags:
        chunk.append(t)
        if estimate_tokens(", ".join(chunk)) >= CHUNK_TOKENS:
            lines.append(", ".join(chunk))
            chunk = []
    if chunk:
        lines.append(", ".join(chunk))
    positive = "\nBREAK\n".join(lines)
    extra_neg = ", ".join(neg)
    return positive, extra_neg


NEGATIVE_SDXL = (
    "lowres, worst quality, low quality, jpeg artifacts, blurry, bad anatomy, bad "
    "proportions, extra limbs, extra arms, extra legs, missing legs, fused fingers, "
    "extra fingers, six fingers, melted toes, extra toes, six toes, shoes, socks, "
    "sneakers, cropped head, cropped base, out of frame, watermark, signature, text, "
    "grey background, studio floor, photorealistic, 3d, sketch, monochrome")

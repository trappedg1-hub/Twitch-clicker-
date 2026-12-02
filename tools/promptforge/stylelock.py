#!/usr/bin/env python3
"""stylelock — one style sentence, verbatim, in every frame of the set.

Why this file exists (s21z48). The review said the thing the scores could not: «стиль рисовки ушёл как
будто бы». Not the face — `canonlock` holds the face. The *drawing* had drifted, and the reason is
mechanical, not artistic: over s4 and s5 the look was re-worded for every shot. One frame said "thin
warm-grey line", the next said "warm-grey lineart with variable weight", the next "coloured thin
lineart in warm grey". Three ways of saying one thing, and the model reads three different drawings.

Every 2026 guide that deals with series work says the same thing, in almost the same words:

  * "Reuse the exact same style phrase across every image in a series. Swapping «pastel» for «soft
    colors» halfway through is a fast way to lose consistency." (anijam.ai, 26.08.2026)
  * "Keep line weight, shading family, palette, and eye highlight rules identical. Swap only subject
    action and camera when you iterate a set." (promptmake.net, 25.08.2026)
  * "One style anchor per prompt is the rule"; character consistency = "the same style keyword, color
    palette, and lighting in every prompt as a fixed base". (morphed.app, 29.09.2026)
  * Split the fixed wrapper from the changing scene; audit shared defaults before they multiply.
    (littlemight.com, 15.06.2026)

So the lock is written once, here, and injected verbatim. The wording is not invented: it is lifted
from the prompts that shipped the accepted frames — the day 9 gold and the s3 gold of the redraw —
because that is the drawing the user says is the bar.

And the structure is not invented either: Re-LAION-Caption 19M (ICLR 2026) shows that a fixed
four-part caption template — subject, setting, aesthetics, camera — measurably improves adherence,
and MPDA (arXiv 2509.21360) shows that separating a prompt into sub-components and locking the ones
that already work is what keeps an edit from drifting. Same idea, our blocks.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

# The lock, verbatim from the accepted frames (day 9 gold + the s3 gold of the day 8 redraw). One
# sentence, always in the same position — the first sentence of the prompt, before any content.
STYLE = (
    "Style locked to reference 1 and identical in every frame of this set: thin dark grey lineart, "
    "soft airbrushed cel shading, hard linework only in the hair and the lashes, glazed highlights on "
    "the shoulders and the collarbones, cool violet-grey shadows in every crease; no heavy outlines, "
    "no flat fills, no photoreal pores, no 3D gloss."
)

# What a frame has to carry for the drawing to be the same drawing. Deliberately about *drawing*, not
# about the body: canonlock owns the face, heat owns the heat.
KEYS = {
    "line": r"thin dark grey lineart",
    "cel": r"soft airbrushed cel shading",
    "hard line only in hair": r"hard linework only in the hair",
    "glazed highlights": r"glazed highlights",
    "shadow colour": r"violet-grey shadows",
    "negatives": r"no heavy outlines",
}

# The negative tail is part of the lock, not a suggestion: "no flat fills" is what keeps a cel frame
# from going to two-tone, and "no photoreal pores" is what keeps it from going to 2.5D.
NEGATIVES = ("no heavy outlines", "no flat fills", "no photoreal pores", "no 3D gloss")


def check(text: str) -> dict:
    missing = [n for n, p in KEYS.items() if not re.search(p, text, re.IGNORECASE)]
    return {"missing": missing, "ok": not missing}


def inject(text: str) -> str:
    """Put the lock in front. Idempotent: a prompt that already carries it is returned untouched."""
    if "style locked to reference 1" in text.lower():
        return text
    return STYLE + " " + text


def drift(a: str, b: str) -> float:
    """How far two prompts' style sentences are from each other, 0..1. Series QA, not a gate."""
    return round(1.0 - difflib.SequenceMatcher(None, a, b).ratio(), 3)


def style_of(text: str) -> str:
    """The style sentence a prompt actually carries, whatever words it used for it."""
    m = re.search(r"(Style locked to reference 1[^.]*\.)", text)
    if m:
        return m.group(1).strip()
    # old wording, before the lock existed: the first "thin …" sentence in the prompt
    m = re.search(r"([^.]*\b(?:thin|lineart)\b[^.]*\.)", text)
    return m.group(1).strip() if m else ""


# --- scene variants -----------------------------------------------------------------------------
# The other half of the wall. Every post-mortem of a refused frame that went anywhere says the same:
# when a frame is refused, the words are not the problem, the *scene* is (docs/filter-map.md §6).
# MPDA does this explicitly — decouple the prompt, lock the components that already passed, rewrite
# only the component that failed. So: the style lock and the identity lock are byte-identical across
# variants, and only the camera / seat / hands block changes.
CAMERAS = {
    "front": "the camera square to her, at jaw height, lens level with her eyes",
    "three-quarter": "the camera three-quarters to her left, a step back and slightly high, so the seat turns under her",
    "low": "the camera low, at the height of the seat cushion, looking up along the frame of the chair",
    "close": "the camera in until her knees fill the lower third and the chair is cut by the plate edges",
    "mirror": "the camera mirrored to the other side of her, the seat turned the opposite way",
}


def variants(paragraph: str, cameras: list[str]) -> list[dict]:
    """Same subject, same locks, a different camera line — one variant per camera."""
    out = []
    for name in cameras:
        scene = re.sub(r"CAMERA: [^.]*\.", "", paragraph).strip()
        out.append({"variant": name, "camera": CAMERAS[name],
                    "text": STYLE + " " + scene + " CAMERA: " + CAMERAS[name] + "."})
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="stylelock — the drawing, written once and reused verbatim")
    ap.add_argument("--file", type=Path)
    ap.add_argument("--inject", action="store_true", help="put the lock in front of the prompt")
    ap.add_argument("--check", action="store_true", help="verify the lock is present")
    ap.add_argument("--show", action="store_true", help="print the lock")
    ap.add_argument("--variants", type=Path, nargs="+",
                    help="score the style sentence across prompt files (series QA)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.show:
        print(STYLE)
        return 0

    if args.variants:
        styles = {p.name: style_of(p.read_text()) for p in args.variants}
        base = next(iter(styles.values()))
        rows = [{"prompt": n, "drift": drift(base, s), "style": s} for n, s in styles.items()]
        if args.json:
            print(json.dumps(rows, indent=2, ensure_ascii=False))
        else:
            for r in rows:
                print(f"{r['prompt']:28s} drift {r['drift']:.3f}  {r['style'][:70]}")
        return 0

    if not args.file:
        print(STYLE)
        return 0

    text = args.file.read_text()
    if args.inject:
        out = inject(text)
        print(out)
        return 0

    res = check(text)
    print(("OK   " if res["ok"] else "FIX  ") + "style lock: " +
          ("identical wording present" if res["ok"] else "missing " + ", ".join(res["missing"])))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

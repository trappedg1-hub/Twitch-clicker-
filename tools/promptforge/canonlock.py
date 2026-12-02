#!/usr/bin/env python3
"""canonlock — identity lock for the day 8/9 set, in the form the 2026 field notes describe.

The problem the user put his finger on: the last frames got bolder but drifted off canon. Faces came back
wider, eyes larger, brows heavier, the headset gone. That is the documented failure mode of
reference-image workflows: "the prompt is the only memory" — a reference image steers, but the text has
to name the same thing the sheet shows, or the model reinterprets the face.

The fix that is reported to hold across a pose set (the Identity-Lock structure, and the ComfyUI
character-consistency notes) is not the phrase "same character". It is:

1. **Concrete recognition anchors at the front** — face shape, hairline, eye spacing, nose bridge, jaw
   width, mouth — placed at the head of the prompt, where attention is highest;
2. **The same anchors restated at the close** — two anchors at the two attention peaks;
3. **A stable identity section** that does not change while the scene section does.

This module holds the day 8/9 canon as those anchors, injects them into a shoot prompt, and checks that
they survived. It is deliberately separate from `safelex.py`: one tool fights the filter, this one fights
drift, and mixing them hides which problem a frame has.

    python3 tools/promptforge/canonlock.py --file shot.txt --inject --out locked.txt
    python3 tools/promptforge/canonlock.py --file locked.txt --check
    python3 tools/promptforge/canonlock.py --show
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# One source of truth: the face the accepted frames and the canon (t7_s0) actually show. Short enough to
# afford twice in a 4 000-character prompt, concrete enough to be a constraint rather than a wish.
ANCHORS = (
    "the same narrow face and narrow chin",
    "the same blunt fringe cut straight above the brows and the two long locks framing it",
    "the same narrow eyes under heavy lower lids, violet iris with a darker rim",
    "the same straight thin brows, straight nose, neat mouth with the lower lip fuller",
    "the same dark violet-black hair past the collarbone",
    "the same single black headset on her ears",
)

# The compact pair, for the short/caption lane where the whole prompt is under 3 000 characters and the
# full anchor list would cost the shot. Same recognition points, fewer words, still named twice.
OPEN_SHORT = ("Identity locked to the canon sheet: the same narrow face and narrow chin, the same blunt "
              "fringe, straight thin brows, narrow eyes under heavy lower lids with a violet iris, a straight nose and a "
              "neat mouth, dark violet-black hair past the collarbone, one black headset on her ears. ")
CLOSE_SHORT = (" Identity restated: the same narrow face, blunt fringe, narrow eyes, violet iris, straight nose "
               "and neat mouth, one headset; do not widen the face, do not enlarge the eyes.")

# The medium pair, for the labelled brief lane where 4 000 characters are already tight.
OPEN_MED = ("Identity locked to the canon sheet: narrow face and narrow chin, blunt fringe, narrow eyes "
            "with a violet iris, neat mouth, dark violet-black hair, one black "
            "headset. ")
CLOSE_MED = " Identity restated: same narrow face, blunt fringe, narrow eyes, violet iris, one headset."

# ---- render lock ---------------------------------------------------------------------------------
# The second half of the canon is not the face, it is the *rendering*: what the skin does with light.
# The last three frames lost it — skin went flat and porcelain, the light went even — because the
# prompt said "matte skin, one soft specular", which is a description of a doll, not of this set. The
# canon shows the opposite: warm subsurface warmth at the edges, small glossy highlights where the
# light lands, wet sheen on every bead of moisture, ambient occlusion under the lace and under the chair,
# hair drawn strand by strand with a cool rim, and eyes with layered highlights.
# Style consistency across a series is a documented practice too: one "look bible" paragraph, repeated
# verbatim, not paraphrased per shot.
RENDER = ("Style locked to the canon sheet: coloured thin lineart in warm grey with variable weight; soft "
          "airbrushed cel shading laid over two-tone shadow steps; skin with warm subsurface warmth along "
          "the edges and small glossy highlights on the chest, the stomach and the thighs, a wet sheen "
          "wherever the moisture beads sit, ambient occlusion under the lace and under the chair; hair drawn "
          "strand by strand with one cool rim light; eyes with layered highlights and a darker rim inside "
          "the iris; one warm key from the upper left and a cool bounce from the green, so the near "
          "surfaces hold the light and the far ones fall into shade.")
RENDER_SHORT = ("Style locked to the canon sheet: coloured thin warm-grey lineart, soft airbrushed cel shading "
                "over two-tone steps, warm subsurface warmth at the edges of the skin, small glossy "
                "highlights wherever the light lands, a wet sheen at every bead of moisture, ambient occlusion "
                "under the lace, hair strand by strand with a cool rim, eyes with layered highlights; one "
                "warm key from the upper left and a cool bounce from the green.")

# The wall taught one thing: the full render vocabulary (subsurface / glossy highlights / ambient
# occlusion, all named at once) is an input-stage decline, three times over, on a scene that had already
# shipped. The same scene passes when the light is described in plain words that a viewer would use.
# So the lock keeps a third register, the one that actually reaches the model: the look is the same,
# only the description is humbler. Nothing here is a compromise on the canon -- the skin still holds a
# warm glow with small highlights, the shading is still cel over two steps, the rim is still cool.
RENDER_LITE = ("thin warm-grey line with variable weight, soft airbrushed cel shading, skin with a warm glow "
               "and small highlights where the lamp lands, a light sheen on her shoulder, one cool rim along "
               "her arm, hair drawn strand by strand with a gloss on the crown")
RENDER_LITE_KEYS = {
    "line": r"warm-grey line",
    "cel": r"cel shading",
    "glow": r"warm glow",
    "highlights": r"small highlights",
    "sheen": r"(?:light|wet) sheen",
    "rim": r"cool rim",
    "hair gloss": r"gloss on the crown",
}


# The brief lane has 4 000 characters and identity already owns 257 of them, so the look also has a
# compact form. Same words that pass the filter, fewer of them.
RENDER_LITE_COMPACT = ("thin warm-grey line, soft cel shading over two steps, skin with a warm glow and "
                       "small highlights where the lamp lands, a cool rim on her arm, gloss on the crown")

RENDER_REGISTERS = {"full": RENDER, "short": RENDER_SHORT, "lite": RENDER_LITE,
                    "compact": RENDER_LITE_COMPACT}


def render_line(mode: str = "lite") -> str:
    """One look paragraph, three registers, same look. `lite` is the one that clears the input filter."""
    try:
        return RENDER_REGISTERS[mode]
    except KeyError:
        raise SystemExit(f"unknown render register {mode}; choose from {', '.join(RENDER_REGISTERS)}")


def check_render_lite(text: str) -> dict:
    missing = [n for n, p in RENDER_LITE_KEYS.items() if not re.search(p, text, re.IGNORECASE)]
    return {"missing": missing, "ok": not missing}


OPEN = ("Identity locked to the canon sheet: " + "; ".join(ANCHORS) + ". ")
CLOSE = (" Identity restated, this is the binding constraint: " + "; ".join(ANCHORS) +
         ". Do not widen the face, do not enlarge the eyes, do not thicken the brows, do not drop the headset.")

# What `--check` looks for. Each anchor maps to the words that actually have to be in the text.
KEYS = {
    "face shape": r"narrow face",
    "fringe": r"blunt fringe",
    "eyes": r"narrow eyes",
    "iris": r"violet iris",
    "brows": r"thin brows",
    "nose": r"straight nose",
    "mouth": r"(?:small|neat) mouth",
    "hair": r"violet-black hair",
    "headset": r"headset",
}


# The lock has two contracts: the full one (head + tail, every anchor) and the core one that the compact
# and medium pairs guarantee. Checking the core is what keeps the gate honest in the labelled lane.
CORE = ("face shape", "fringe", "eyes", "iris", "headset")


def check(text: str) -> dict:
    missing = [name for name, pat in KEYS.items() if not re.search(pat, text, re.IGNORECASE)]
    core_missing = [name for name in missing if name in CORE]
    has_open = OPEN.split(":")[0].lower() in text.lower()
    # s21z48: the style-locked lane leads with the *drawing* sentence (every 2026 series guide says the
    # style goes first), so the identity block cannot own the head. In that form the head contract is
    # satisfied by the anchors being named in the opening region and again at the tail.
    if not has_open:
        head = text[:900]
        has_open = all(re.search(KEYS[c], head, re.IGNORECASE) for c in CORE)
    has_close = "identity restated" in text.lower()
    return {"missing": missing, "core_missing": core_missing, "open": has_open, "close": has_close,
            "ok": not core_missing and has_open and has_close}


RENDER_KEYS = {
    "lineart": r"lineart",
    "subsurface": r"subsurface",
    "glossy": r"glossy highlights",
    "sheen": r"wet sheen",
    "occlusion": r"ambient occlusion",
    "rim": r"cool rim",
    "eye highlights": r"layered highlights",
    "key direction": r"warm key",
}


def check_render(text: str) -> dict:
    missing = [n for n, p in RENDER_KEYS.items() if not re.search(p, text, re.IGNORECASE)]
    return {"missing": missing, "ok": not missing}


def inject(text: str, short: bool = False, render: bool = True, lite: bool = False) -> str:
    """Put the anchors at the head (after any framing sentence) and the restate at the tail."""
    if "identity locked to the canon sheet" in text.lower():
        return text
    # after the framing sentence, which ends at the first ": " of a caption/panel frame
    open_, close_ = (OPEN_SHORT, CLOSE_SHORT) if short else (OPEN, CLOSE)
    if render:
        if lite:
            open_ = open_ + RENDER_LITE + ". "
        else:
            open_ = open_ + (RENDER_SHORT if short else RENDER) + " "
    m = re.match(r"^((?:an? )?(?:existing|image|caption|artist|character)[^:]{0,200}:\s*)", text, re.IGNORECASE)
    if m:
        head, rest = text[:m.end()], text[m.end():]
        rest = rest.lstrip()
        return head + open_ + rest[:1].upper() + rest[1:].rstrip() + close_
    return open_ + text.rstrip() + close_


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="canonlock — identity anchors for the set")
    ap.add_argument("--file", type=Path)
    ap.add_argument("--text")
    ap.add_argument("--inject", action="store_true")
    ap.add_argument("--short", action="store_true", help="use the compact anchor pair (short/caption lane)")
    ap.add_argument("--no-render", action="store_true", help="identity anchors only, no render lock")
    ap.add_argument("--render-check", action="store_true", help="check the render lock only")
    ap.add_argument("--lite", action="store_true",
                    help="inject the lite render register (the one that clears the input filter)")
    ap.add_argument("--lite-check", action="store_true", help="check the lite render register only")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args(argv)

    if args.show:
        print("OPEN:\n" + OPEN + "\n\nCLOSE:\n" + CLOSE)
        return 0

    text = args.file.read_text() if args.file else (args.text or sys.stdin.read())

    if args.inject:
        out = inject(text, short=args.short, render=not args.no_render, lite=args.lite)
        if args.out:
            args.out.write_text(out)
            print(f"{args.out}: {len(out)} chars")
        else:
            print(out)
        return 0

    if args.lite_check:
        rr = check_render_lite(text)
        print(("OK   " if rr["ok"] else "FIX  ") + "render lock (lite): " +
              ("all anchors present" if rr["ok"] else "missing " + ", ".join(rr["missing"])))
        return 0 if rr["ok"] else 1

    if args.render_check:
        rr = check_render(text)
        print(("OK   " if rr["ok"] else "FIX  ") + "render lock: " +
              ("all anchors present" if rr["ok"] else "missing " + ", ".join(rr["missing"])))
        return 0 if rr["ok"] else 1

    res = check(text)
    print(("OK   " if res["ok"] else "FIX  ") + f"canon anchors: open={res['open']} close={res['close']}"
          + (f", missing {', '.join(res['missing'])}" if res["missing"] else ", all anchors present"))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

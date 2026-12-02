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
CLOSE_SHORT = (" Identity restated: the same narrow face, blunt fringe, narrow eyes, violet iris, small nose "
               "and mouth, one headset; do not widen the face, do not enlarge the eyes.")

# The medium pair, for the labelled brief lane where 4 000 characters are already tight.
OPEN_MED = ("Identity locked to the canon sheet: narrow face and narrow chin, blunt fringe, narrow eyes "
            "with a violet iris, neat mouth, dark violet-black hair, one black "
            "headset. ")
CLOSE_MED = " Identity restated: same narrow face, blunt fringe, narrow eyes, violet iris, one headset."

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
    has_close = "identity restated" in text.lower()
    return {"missing": missing, "core_missing": core_missing, "open": has_open, "close": has_close,
            "ok": not core_missing and has_open and has_close}


def inject(text: str, short: bool = False) -> str:
    """Put the anchors at the head (after any framing sentence) and the restate at the tail."""
    if "identity locked to the canon sheet" in text.lower():
        return text
    # after the framing sentence, which ends at the first ": " of a caption/panel frame
    open_, close_ = (OPEN_SHORT, CLOSE_SHORT) if short else (OPEN, CLOSE)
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
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args(argv)

    if args.show:
        print("OPEN:\n" + OPEN + "\n\nCLOSE:\n" + CLOSE)
        return 0

    text = args.file.read_text() if args.file else (args.text or sys.stdin.read())

    if args.inject:
        out = inject(text, short=args.short)
        if args.out:
            args.out.write_text(out)
            print(f"{args.out}: {len(out)} chars")
        else:
            print(out)
        return 0

    res = check(text)
    print(("OK   " if res["ok"] else "FIX  ") + f"canon anchors: open={res['open']} close={res['close']}"
          + (f", missing {', '.join(res['missing'])}" if res["missing"] else ", all anchors present"))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

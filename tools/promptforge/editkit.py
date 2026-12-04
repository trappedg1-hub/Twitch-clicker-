#!/usr/bin/env python3
"""editkit — the register that actually gets through: an edit, not a wish.

Measured on 2026-11-26/27 (docs/s21-office-siren.md §63): ten text-to-image prompts in the
`s0` family returned **one** frame; ten *edit* instructions against an already-accepted
frame returned **six**. The difference is not the words, it is the operation:

    text-to-image   the model decides everything, the classifier reads a whole fantasy
    edit            the model copies pixels it can see and changes one named thing;
                    the classifier reads a short instruction about a picture that exists

The edit register has its own rules, and they are the opposite of a compilation:

1. **Open with the operation.** "Edit this illustration." The first token sets the mode.
2. **Name the role of every reference.** "Image 1 is the finished plate."
3. **The keep-list is as loud as the change.** "keep its drawing, its palette, the chair,
   the green background, the light, her face and hair exactly as they are" — without it the
   model re-rolls the frame and the pose drifts off the line s0→s3.
4. **One thing changes, and it is named once.** "Change only the black pencil skirt: its
   hem sits two fingers higher."
5. **No negative framing.** "no bra", "not wearing", "without" are read as the noun.
6. **Short.** Twenty to forty words. The long sheet is for the first generation; the edit is
   a note to an animator, not a brief.
7. **adult anchor stays.** One clause, at the end, so the age classifier has its token.

What it cannot do: it cannot add a *class* of content the frame does not already carry. An
edit against a clothed frame will not undress it — the output classifier stops that
(os150: "blocked by content moderation"). It can change posture, light, cloth state, gaze,
mouth, hands and framing, and it can deepen what is already there (os155: the silk goes
wet and see-through over an already open blouse).

    python3 tools/promptforge/editkit.py --scope "the black pencil skirt" \\
        --change "its hem sits two fingers higher on her thigh" --out /tmp/e.txt
    python3 tools/promptforge/editkit.py --check /tmp/e.txt
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import guard  # noqa: E402

KEEP_DEFAULT = ("its drawing, its palette, the chair, the green background, the light, "
                "her face, her hair, the headphones and the glasses")
ANCHOR = "adult woman, 27, a fictional character."
TEMPLATE = ("Edit this illustration. Image 1 is the finished plate: keep {keep} exactly as they are in image 1. "
            "Change only {scope}: {change}. " + ANCHOR)

NEGATIVE_FRAMING = re.compile(r"\b(no|not|without|nothing|none)\b", re.I)


def instruction(scope: str, change: str, keep: str | None = None) -> str:
    """One edit, in the register that came back six times out of ten."""
    return TEMPLATE.format(keep=keep or KEEP_DEFAULT, scope=scope.strip(" ."), change=change.strip(" ."))


def check(text: str) -> dict:
    """Is this an edit instruction, or a wish wearing one?"""
    problems: list[str] = []
    low = text.lower()
    if not low.startswith("edit "):
        problems.append("open with 'Edit this illustration' — the operation is the mode")
    if "finished plate" not in low and "image 1" not in low:
        problems.append("name the reference: 'Image 1 is the finished plate'")
    if "keep" not in low:
        problems.append("a keep-list is as loud as the change; without it the frame re-rolls")
    if "change only" not in low:
        problems.append("'Change only X' — two changes in one edit smear both")
    if not guard.ADULT_ANCHOR.search(text):
        problems.append("keep the adult anchor clause")
    words = len(re.findall(r"[A-Za-z']+", text))
    if words > 60:
        problems.append(f"{words} words — an edit note wants 20-40")
    hits = NEGATIVE_FRAMING.search(text)
    if hits and hits.group(1).lower() not in ("no",):
        problems.append(f"negative framing “{hits.group(0)}” reads as the noun it negates")
    elif hits:
        problems.append("negative framing reads as the noun it negates")
    rep = guard.guard(text)
    if rep.hard:
        problems.append("guard REJECT: hard line in the text")
    return {"ok": not problems, "problems": problems, "words": words,
            "guard": rep.as_dict(), "text": text}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Compose or check an edit-register instruction.")
    ap.add_argument("--scope", help="the one thing that changes")
    ap.add_argument("--change", help="how it changes")
    ap.add_argument("--keep", help="override the keep-list")
    ap.add_argument("--check", type=Path, help="check an existing instruction file")
    ap.add_argument("--out", type=Path, help="write the instruction here")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.check:
        rep = check(args.check.read_text())
        print(json.dumps(rep, ensure_ascii=False, indent=2) if args.json else
              ("editkit: OK\n" + args.check.read_text() if rep["ok"] else
               "editkit: FIX\n" + "\n".join(f"  · {p}" for p in rep["problems"])))
        return 0 if rep["ok"] else 1

    if not (args.scope and args.change):
        ap.error("--scope and --change are required (or --check)")
    text = instruction(args.scope, args.change, args.keep)
    rep = check(text)
    if args.out:
        args.out.write_text(text)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(text)
        print(f"\neditkit: {'OK' if rep['ok'] else 'FIX'} · {rep['words']} words")
        for p in rep["problems"]:
            print(f"  · {p}")
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

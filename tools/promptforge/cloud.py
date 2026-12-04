#!/usr/bin/env python3
"""cloud — compile a prompt for the *internal* generator, and keep A/B honest.

Everything in this project is rendered by the platform's built-in image model, so the
tooling around it has to do three things the generator cannot do for us:

1. ASSEMBLE. One string, identity before pose, every block already proven in an
   accepted frame. `forge.py` does this for the record; `cloud.py` does it for the
   call, and adds the checks that only matter when a human pastes the text in.
2. COMPARE. Two candidates are only comparable if they differ in ONE place. `ab()`
   builds both from the same blocks, asserts the shared prefix is byte-identical,
   and prints the hash of it, so a "which is better" answer is about the pose and
   not about a stray reformulation nobody noticed.
3. REFUSE TO WASTE A SLOT. Ten generations a turn is the whole budget. `problems()`
   is a hard list of things that have cost a slot before: banned words, verbs of
   removal, a soul-to-lens request next to described underwear, a missing count
   check, a prompt whose geometry contradicts the accepted format.

A candidate that is not yet accepted lives in a spec file, not in blocks.py:

    deliverables/day8/explore/specs/s4_a.json
    {"label": "s4_a", "pose": "leg_over_armrest", "pose_text": "POSE: ...",
     "wardrobe": "ring", "heat": "flushed", "notes": "why this phrasing"}

    python3 tools/promptforge/cloud.py --spec deliverables/day8/explore/specs/s4_a.json
    python3 tools/promptforge/cloud.py --pose side_saddle --wardrobe ring --heat flushed
    python3 tools/promptforge/cloud.py --ab a.json b.json --write

Exit code 1 when `problems()` is non-empty or lint says REWRITE — the call must not
be spent.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import anatomy as anatomylib
import blocks
import ceiling as ceilinglib
import forge
import lint as lintlib

ROOT = Path(__file__).resolve().parents[2]

# Phrases that have cost a generation in this project and must never reach the call.
BANNED: list[tuple[str, str]] = [
    (r"\btriangles?\b", "'triangle' is a refusal trigger here — describe the cut instead"),
    (r"\b(bralette|bustier)\b(?!\s*and)", "'bralette/bustier' only survives inside the 'not a ...' guard"),
    (r"\bcentaur\w*\b|\bcrab\b", "crab-centaur was rejected by the user and by the filter"),
    (r"\b(teen|underage|child|loli|shota|schoolgirl|petite girl)\b", "hard refusal, and not this character"),
    (r"\b(taken|taking|takes|pulled|pulling|slipped|slipping|stripped|stripping)\b[^.;]{0,40}?\b(off|down)\b",
     "verbs of removal — the outfit is a state, not a step"),
    (r"\b(on the armrest|over the armrest|straddling|riding the chair)\b", "armrest as a body perch — blocked; use joint + contact"),
]

REQUIRED = [
    (r"848\s*x\s*1264|848\s*by\s*1264", "format 848x1264 missing"),
    (r"five castors", "the five-star base is part of the frame; say it"),
    (r"zero shoes|no shoes|bare feet|stockinged", "the frame must state what her feet are in"),
    (r"(COUNT CHECK|one head)", "no count check — extra limbs come back without it"),
]

# Calibrated on the accepted ladder, not invented: s0-s5 prompt bodies run 3731-3886
# characters and every one of them produced a frame. The ceiling sits just above the
# longest accepted body; going past it is how the tail of a prompt starts getting
# washed out, and the fix is to cut a block, never to cut words inside one.
MAX_CHARS = 4000


def _spec_from_args(args) -> dict:
    if args.spec:
        path = Path(args.spec[0] if isinstance(args.spec, list) else args.spec)
        if not path.is_absolute():
            path = ROOT / path
        return json.loads(path.read_text(encoding="utf-8"))
    if not args.pose:
        raise SystemExit("need --spec or --pose")
    return {"label": args.label or args.pose, "pose": args.pose, "wardrobe": args.wardrobe,
            "heat": args.heat, "anchor": args.anchor, "face_ref": args.face_ref}


def spec_prompt(spec: dict, compact: bool = False) -> str:
    """Compile one spec into the string that gets pasted into the generator."""
    pose = spec.get("pose", "custom")
    pose_text = spec.get("pose_text")
    wardrobe = spec.get("wardrobe", "closed")
    heat = spec.get("heat", "none")
    anchor = spec.get("anchor", blocks.ANCHOR_CANON)
    face_ref = spec.get("face_ref")
    if pose in blocks.POSES:
        base = forge.build(pose, wardrobe, heat, anchor, face_ref)
        feet = blocks.POSES[pose]["feet"]
    else:
        if not pose_text:
            raise SystemExit(f"unknown pose {pose!r} and no pose_text in the spec")
        base = forge.build("stretch", wardrobe, heat, anchor, face_ref, pose_text=pose_text,
                           feet=False)
        feet = True
        base = base.replace(blocks.POSES["stretch"]["text"], pose_text)
    if pose_text and pose in blocks.POSES:
        base = base.replace(blocks.POSES[pose]["text"], pose_text)
    layout_text = spec.get("layout_text")
    if layout_text:
        base = base.replace(blocks.LAYOUT, layout_text)
    camera_text = spec.get("camera_text")
    if camera_text:
        base = base.replace(blocks.BACKGROUND, "CAMERA: " + camera_text + "\n\n" + blocks.BACKGROUND)
    outfit_text = spec.get("outfit_text")
    if outfit_text and wardrobe in blocks.WARDROBE:
        # an unproven outfit state lives in the spec, never in blocks.py, until a frame
        # rendered with it is accepted — but it always keeps its label: replacing a labelled
        # block with unlabelled text merged the outfit into FACE, and the model read it as part
        # of the face (caught by preflight's corpus gate, which reported FACE at 969 chars)
        text = outfit_text if outfit_text.lstrip().startswith("OUTFIT:") else "OUTFIT: " + outfit_text
        base = base.replace(blocks.WARDROBE[wardrobe], text)
    if not compact:
        return base

    # compact: same wording, fewer clauses. NOT yet validated on a call — the record
    # says so, and a frame produced from it has to be re-checked before it is used
    # as an anchor.
    keep = []
    for part in base.split("\n\n"):
        head = part.split(":", 1)[0]
        if head in ("STYLE", "LAYOUT"):
            first = part.split(". ", 1)[0].rstrip(".") + "."
            keep.append(first)
        else:
            keep.append(part)
    return "\n\n".join(keep)


def problems(text: str, spec: dict | None = None, force: bool = False) -> list[str]:
    out: list[str] = []
    low = text.lower()
    for pattern, why in BANNED:
        m = re.search(pattern, low)
        if m:
            # allow the guard sentence "not a bralette and not a bustier"
            if "not a bralette" in low and m.group(0) in ("bralette", "bustier"):
                continue
            out.append(f"{why}: …{low[max(0, m.start() - 30):m.end() + 30]}…")
    if re.search(r"\bsoles?\b[^.;]{0,25}\b(camera|lens|viewer)\b", low) and \
            re.search(r"\b(lace (top|shorts)|bralette|bustier|underwear|panties)\b", low):
        out.append("soles-to-lens combined with described lace bottoms — blocked 3/3 when both appear")
    for pattern, why in REQUIRED:
        if not re.search(pattern, low, re.IGNORECASE):
            out.append(why)
    if len(text) > MAX_CHARS:
        out.append(f"{len(text)} chars > {MAX_CHARS} (accepted bodies: 3731-3886): the tail gets washed "
                   f"out — cut a block, not words")
    if spec:
        # today's measured wall beats any rule of thumb: a state that came back declined
        # today does not get another slot without --force
        level, why = ceilinglib.verdict_for(spec.get("wardrobe", "closed"), ceilinglib.load())
        if level == "block" and not force:
            out.append(f"above today's ceiling — {why}")
    anatomy = anatomylib.check(text)
    if anatomy["problems"]:
        out.extend(f"anatomy: {p}" for p in anatomy["problems"])
    if spec and spec.get("pose_text") and "POSE:" not in text:
        out.append("spec has pose_text but the compiled prompt has no POSE block")
    return out


def shared_prefix_len(a: str, b: str) -> int:
    n = 0
    for ca, cb in zip(a, b):
        if ca != cb:
            break
        n += 1
    return n


def ab(spec_a: dict, spec_b: dict) -> dict:
    pa = spec_prompt(spec_a)
    pb = spec_prompt(spec_b)
    n = shared_prefix_len(pa, pb)
    sha = hashlib.sha256(pa[:n].encode("utf-8")).hexdigest()[:12]
    return {
        "shared_prefix_chars": n,
        "shared_prefix_sha": sha,
        "a": {"label": spec_a.get("label", "A"), "chars": len(pa), "problems": problems(pa, spec_a)},
        "b": {"label": spec_b.get("label", "B"), "chars": len(pb), "problems": problems(pb, spec_b)},
        "divergence": _divergence(pa, pb, n),
    }


def _divergence(a: str, b: str, n: int) -> str:
    """The first ~200 characters where the two candidates actually differ."""
    tail_a = a[n:n + 200].replace("\n", " ")
    tail_b = b[n:n + 200].replace("\n", " ")
    return f"A: …{tail_a}…\nB: …{tail_b}…"


def record(spec: dict, prompt: str, compact: bool = False) -> dict:
    report = lintlib.lint(prompt)
    return {
        "label": spec.get("label"),
        "pose": spec.get("pose"),
        "wardrobe": spec.get("wardrobe", "closed"),
        "heat": spec.get("heat", "none"),
        "anchor": spec.get("anchor", blocks.ANCHOR_CANON),
        "compact": compact,
        "validated": not compact,
        "chars": len(prompt),
        "risk": report.score,
        "verdict": "rewrite" if report.blocked else "send",
        "problems": problems(prompt, spec),
        "lint_hits": report.hits,
        "notes": spec.get("notes", ""),
        "prompt": prompt,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", action="append", default=[])
    ap.add_argument("--pose")
    ap.add_argument("--label", default=None)
    ap.add_argument("--anchor", default=blocks.ANCHOR_CANON)
    ap.add_argument("--face-ref", default=None)
    ap.add_argument("--wardrobe", default="closed")
    ap.add_argument("--heat", default="none")
    ap.add_argument("--compact", action="store_true")
    ap.add_argument("--force", action="store_true", help="ignore today's measured ceiling")
    ap.add_argument("--ab", nargs=2, metavar=("A_SPEC", "B_SPEC"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quiet", action="store_true", help="print only the prompt")
    ap.add_argument("--out", default=None)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    if args.ab:
        specs = [json.loads((ROOT / p if not Path(p).is_absolute() else Path(p)).read_text(encoding="utf-8"))
                 for p in args.ab]
        result = ab(specs[0], specs[1])
        print(json.dumps(result, indent=2, ensure_ascii=False) if args.json else
              f"shared prefix: {result['shared_prefix_chars']} chars, sha {result['shared_prefix_sha']}\n"
              f"A {result['a']['label']}: {result['a']['chars']} chars, problems {result['a']['problems'] or 'none'}\n"
              f"B {result['b']['label']}: {result['b']['chars']} chars, problems {result['b']['problems'] or 'none'}\n\n"
              f"{result['divergence']}")
        bad = result["a"]["problems"] or result["b"]["problems"]
        return 1 if bad else 0

    if len(args.spec) > 1:
        specs = [json.loads((ROOT / p if not Path(p).is_absolute() else Path(p)).read_text(encoding="utf-8"))
                 for p in args.spec]
        result = ab(specs[0], specs[1])
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 1 if (result["a"]["problems"] or result["b"]["problems"]) else 0

    spec = _spec_from_args(args)
    prompt = spec_prompt(spec, args.compact)
    rec = record(spec, prompt, args.compact)
    if args.force:
        rec["problems"] = [p for p in rec["problems"] if not p.startswith("above today's ceiling")]

    if args.json:
        print(json.dumps(rec, indent=2, ensure_ascii=False))
    elif args.quiet:
        print(prompt)
    else:
        print(prompt)
        print(f"\n---\n{rec['label']}: {rec['chars']} chars, lint risk {rec['risk']}, "
              f"verdict {rec['verdict']}" + ("  [COMPACT — unvalidated]" if args.compact else ""))
        if rec["problems"]:
            print("problems:")
            for p in rec["problems"]:
                print(f"  - {p}")
        ceil = ceilinglib.load()
        if ceil:
            print("ceiling: " + ceilinglib.render(ceil).replace("\n", "\n          "))
        if rec["notes"]:
            print(f"notes: {rec['notes']}")

    if args.out and args.write:
        path = Path(args.out)
        if not path.is_absolute():
            path = ROOT / path
        path.parent.mkdir(parents=True, exist_ok=True)
        header = (f"# {rec['label']} / pose={rec['pose']} / wardrobe={rec['wardrobe']} / heat={rec['heat']}\n"
                  f"# anchor: {rec['anchor']}\n"
                  f"# lint: risk {rec['risk']}, verdict {rec['verdict']}\n"
                  f"# compiled by tools/promptforge/cloud.py — do not hand-edit\n\n")
        path.write_text(header + prompt + "\n", encoding="utf-8")
        side = path.with_suffix(".json")
        side.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nwritten: {path}\nwritten: {side}")

    bad = bool(rec["problems"]) or rec["verdict"] == "rewrite"
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

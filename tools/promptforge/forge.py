#!/usr/bin/env python3
"""forge — assemble a Miya production prompt from proven blocks, then lint it.

Why this exists: every accepted frame in this project came from a prompt that was
one of two things — the frozen s0 sheet, or a single deliberate change to it. Every
bad frame came from improvisation, from stacking two changes, or from editing a
previous output (generation loss). forge makes the good shape the default and makes
the bad shape visible before a generation is spent.

    python3 tools/promptforge/forge.py --pose legs_up --wardrobe hung --heat sweat
    python3 tools/promptforge/forge.py --list
    python3 tools/promptforge/forge.py --pose side_saddle --wardrobe hung --out deliverables/day8/prompts/t8_s3.txt --write

Exit code 1 when the lint says REWRITE.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import blocks
import lint as lintlib
import quality as qlib
import tags as tlib

ROOT = Path(__file__).resolve().parents[2]


def build(pose: str, wardrobe: str, heat: str = "none", anchor: str = blocks.ANCHOR_CANON,
          face_ref: str | None = None, pose_text: str | None = None,
          feet: bool | None = None) -> str:
    """Assemble the prompt. `pose_text`/`feet` let a candidate pose be tried without
    first editing blocks.py — used by cloud.py for A/B specs."""
    if pose not in blocks.POSES:
        raise KeyError(f"unknown pose {pose!r}; try --list")
    if wardrobe not in blocks.WARDROBE:
        raise KeyError(f"unknown wardrobe {wardrobe!r}; try --list")
    if heat not in blocks.HEAT:
        raise KeyError(f"unknown heat {heat!r}; try --list")

    p = blocks.POSES[pose]
    text = pose_text or p["text"]
    has_feet = p["feet"] if feet is None else feet
    parts = [
        blocks.HEADER + (blocks.HEADER_FACE_REF if face_ref else ""),
        blocks.FORMAT,
        blocks.LAYOUT,
        blocks.BODY,
        blocks.FACE,
        blocks.WARDROBE[wardrobe],
        text,
        blocks.ANATOMY,
        count_check({**p, "feet": has_feet}, wardrobe),
        blocks.STYLE,
        blocks.BACKGROUND,
    ]
    if blocks.HEAT[heat]:
        parts.append("HEAT: " + blocks.HEAT[heat])
    return "\n\n".join(parts)


def count_check(pose: dict, wardrobe: str) -> str:
    bits = [
        "one headset",
        "two arms",
        "two hands of four fingers and one thumb each",
        "two legs",
    ]
    if pose["feet"]:
        bits.append("two feet with five toes each")
    bits.append("five castors")
    if wardrobe == "hung":
        bits.append("two dangling sleeves and two rounded hood ears on the backrest")
    if wardrobe == "ring":
        bits.append("two rounded hood ears on the pile")
    bits.append("zero shoes")
    return "COUNT CHECK: " + ", ".join(bits) + "."


def negative() -> str:
    """Negative prompt for the local SDXL run; harmless for the platform call."""
    return (
        "lowres, worst quality, low quality, jpeg artifacts, blurry, extra limbs, extra "
        "arms, extra legs, missing legs, third leg, deformed hands, extra fingers, fused "
        "fingers, melted toes, extra toes, six toes, shoes, socks, sneakers, cropped head, "
        "cropped base, watermark, signature, text, grey background, studio floor, "
        "photorealistic, 3d render")


def listing() -> str:
    lines = ["poses:"]
    for k, v in blocks.POSES.items():
        feet = "feet" if v["feet"] else "no feet"
        tags = (", ".join(sorted(v["tags"])) or "-")
        lines.append(f"  {k:18s} {feet:8s} [{tags}]  {v['name']}")
    lines.append("wardrobe:")
    for k in blocks.WARDROBE:
        lines.append(f"  {k}")
    lines.append("heat:")
    for k in blocks.HEAT:
        lines.append(f"  {k}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pose")
    ap.add_argument("--wardrobe", default="closed")
    ap.add_argument("--heat", default="none")
    ap.add_argument("--anchor", default=blocks.ANCHOR_CANON)
    ap.add_argument("--face-ref", default=None)
    ap.add_argument("--out", default=None, help="write the prompt to this path")
    ap.add_argument("--write", action="store_true", help="actually write the file")
    ap.add_argument("--json", action="store_true", help="emit a machine-readable record")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--sdxl", action="store_true",
                    help="also emit the tag-ordered SDXL form (for the local pipeline)")
    ap.add_argument("--quality", action="store_true", help="print the quality report")
    args = ap.parse_args()

    if args.list:
        print(listing())
        return 0
    if not args.pose:
        ap.error("--pose is required (or use --list)")

    prompt = build(args.pose, args.wardrobe, args.heat, args.anchor, args.face_ref)
    report = lintlib.lint_parts(prompt, args.wardrobe, blocks.POSES[args.pose]["tags"])

    record = {
        "pose": args.pose,
        "wardrobe": args.wardrobe,
        "heat": args.heat,
        "anchor": args.anchor,
        "face_ref": args.face_ref,
        "chars": len(prompt),
        "risk": report.score,
        "verdict": "rewrite" if report.blocked else "send",
        "hits": report.hits,
        "pairs": report.pairs,
        "warnings": report.warnings,
        "negative": negative(),
    }

    quality = qlib.check(prompt)
    record["quality"] = {
        "tokens": quality.tokens, "chunks": quality.chunks,
        "order_ok": quality.order_ok, "ambiguous": quality.ambiguous,
        "missing_guards": quality.missing_guards,
    }
    if args.sdxl:
        record["sdxl"] = tlib.prompt(args.pose, args.wardrobe)
        record["sdxl_negative"] = tlib.negative()

    if args.json:
        print(json.dumps(record, indent=2, ensure_ascii=False))
    elif args.quiet:
        if args.quality:
            print(quality.render())
        if args.sdxl:
            print("\n--- SDXL tag form ---\n" + record["sdxl"])
            print("\n--- negative ---\n" + record["sdxl_negative"])
    else:
        print(prompt)
        print("\n---\n" + report.render())
        if args.quality:
            print("\n" + quality.render())
        if args.sdxl:
            print("\n--- SDXL tag form ---\n" + record["sdxl"])
            print("\n--- negative ---\n" + record["sdxl_negative"])
        if record["warnings"]:
            print("\nwarnings: " + "; ".join(record["warnings"]))

    if args.out and args.write:
        path = Path(args.out)
        if not path.is_absolute():
            path = ROOT / path
        path.parent.mkdir(parents=True, exist_ok=True)
        header = (
            f"# {args.pose} / wardrobe={args.wardrobe} / heat={args.heat}\n"
            f"# anchor: {args.anchor}\n"
            f"# lint: risk {report.score}, verdict {'rewrite' if report.blocked else 'send'}\n"
            f"# generated by tools/promptforge/forge.py — do not hand-edit; change the blocks\n\n")
        path.write_text(header + prompt + "\n", encoding="utf-8")
        print(f"\nwritten: {path}")

    return 1 if report.blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())

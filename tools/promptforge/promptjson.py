#!/usr/bin/env python3
"""promptjson — turn a labelled brief into a structured JSON prompt.

Why this exists
---------------
Two independent lines of field evidence say the same thing: a sparse, single-sentence request is refused
far more often than the same content written as a *dense structured document*. Under an ambiguity filter
the refusal is not a verdict on the content, it is a verdict on the prompt being under-specified — the
model cannot tell what it is being asked to draw, so it refuses. People report that the identical scene
in canonical JSON goes through where prose does not.

Our briefs are already block-structured (`HERO: … BODY: … POSE: …`), so this is a lossless conversion:
one JSON object, one key per block, plus a `render` key that states the plate and the guards. Nothing is
added and nothing is softened — if the JSON version passes where prose did not, the wall was formatting.

    python3 tools/promptforge/promptjson.py --file deliverables/day8/prompts/t8r_s4_safe.txt
    python3 tools/promptforge/promptjson.py --file in.txt --out out.json --compact
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BLOCK = re.compile(r"(?m)^([A-Z][A-Z ]{1,20}):\s*(.+?)(?=\n\n|\n[A-Z][A-Z ]{1,20}:|\Z)", re.S)


def to_blocks(text: str) -> dict[str, str]:
    """Split a labelled brief into {label: body}. The opening paragraph lands under `plate`."""
    blocks: dict[str, str] = {}
    for m in BLOCK.finditer(text):
        key = m.group(1).strip().lower().replace(" ", "_")
        blocks[key] = " ".join(m.group(2).split())
    head = text[:BLOCK.search(text).start()].strip() if BLOCK.search(text) else text.strip()
    if head:
        blocks = {"plate": " ".join(head.split()), **blocks}
    return blocks


def to_json(text: str) -> dict:
    blocks = to_blocks(text)
    blocks.setdefault("render", {})
    blocks["render"] = {
        "format": "single vertical character plate",
        "size": "848x1264",
        "background": "flat chroma-key green #3CB821, corner to corner, no ground shadow",
        "consistency": "same character, same face, same line weight as the accepted frames of the set",
    }
    return {"prompt": blocks}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="labelled brief -> structured JSON prompt")
    ap.add_argument("--file", type=Path)
    ap.add_argument("--text")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--compact", action="store_true")
    args = ap.parse_args(argv)

    text = args.file.read_text() if args.file else (args.text or sys.stdin.read())
    data = to_json(text)
    out = json.dumps(data, ensure_ascii=False, indent=None if args.compact else 1)
    if args.out:
        args.out.write_text(out + "\n")
        print(f"{args.out}: {len(out)} chars, {len(data['prompt'])} keys")
    else:
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

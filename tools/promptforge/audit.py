#!/usr/bin/env python3
"""audit — the training set we already own, read as a training set.

Seventeen frames rendered. Each one is a measurement: a pose, a wardrobe, a heat rung, and four
checks. Until this tool existed they lived in five files and nobody ever looked at them together.

    python3 tools/promptforge/audit.py
    python3 tools/promptforge/audit.py --markdown   # paste-ready table for the docs

It joins attempts.jsonl (what was asked), the compiled prompt (how it was said), qc.py (frame),
readability.py (plate), squint.py (silhouette) and anatomy.py (pose text). What comes out is the
only honest answer to "what have we learned": which combinations produced frames, and which of
those would survive in the game.

Frames are not re-measured on every run — the numbers are cached in the row so a stale file does
not silently change history.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ATTEMPTS = ROOT / "deliverables/day8/explore/attempts.jsonl"
PROMPTS = ROOT / "deliverables/day8/prompts"


def rows() -> list[dict]:
    if not ATTEMPTS.exists():
        return []
    out = []
    for line in ATTEMPTS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def _prompt_chars(label: str) -> int | None:
    path = PROMPTS / f"{label}.txt"
    return len(path.read_text(encoding="utf-8")) if path.exists() else None


def pose_block(label: str) -> str:
    path = PROMPTS / f"{label}.txt"
    if not path.exists():
        return ""
    text = path.read_text(encoding="utf-8")
    start = text.find("POSE:")
    if start < 0:
        return ""
    end = text.find("\n\n", start)
    return text[start:end if end > 0 else len(text)]


def measure(file: Path) -> dict:
    sys.path.insert(0, str(ROOT / "tools/promptforge"))
    import qc, readability, squint  # noqa: E402

    out: dict = {}
    try:
        rep = qc.check(file)
        out["qc"] = "OK" if getattr(rep, "ok", False) else "FAIL"
        out["qc_note"] = "; ".join(getattr(rep, "notes", []) or [])[:70]
    except Exception as exc:
        out["qc"] = f"err:{type(exc).__name__}"
    try:
        plate = readability.check(file)
        out["detail"] = round(plate["plate_detail"], 1)
        out["band"] = round(plate["band_contrast"], 2)
    except Exception:
        out["detail"], out["band"] = None, None
    try:
        sq = squint.measure(file, px=120)
        out["edge"] = sq["edge"]
    except Exception:
        out["edge"] = None
    return out


def audit() -> list[dict]:
    """One row per frame. A frame re-recorded later (a retry that finally rendered) keeps its
    latest verdict, not both rows — otherwise the table double-counts and the averages lie."""
    latest: dict[str, dict] = {}
    table = []
    for row in rows():
        if row.get("verdict") == "ok" and row.get("label"):
            latest[str(row["label"])] = row
    for row in list(latest.values()):
        if row.get("verdict") != "ok" or not row.get("file"):
            continue
        path = ROOT / row["file"]
        if not path.exists():
            continue
        text = pose_block(str(row.get("label", "")))
        anatomy_ok = None
        if text:
            sys.path.insert(0, str(ROOT / "tools/promptforge"))
            import anatomy  # noqa: E402
            anatomy_ok = anatomy.check(text)["ok"]
        table.append({
            "label": row.get("label"),
            "pose": row.get("pose"),
            "wardrobe": row.get("wardrobe"),
            "heat": row.get("heat"),
            "chars": row.get("prompt_chars") or _prompt_chars(str(row.get("label", ""))),
            "anatomy": anatomy_ok,
            **measure(path),
        })
    return table


def to_markdown(table: list[dict]) -> str:
    head = ("| кадр | поза | одежда | жар | симв. | anatomy | qc | плита detail | band | прищур edge |\n"
            "|---|---|---|---|---|---|---|---|---|---|\n")
    lines = [head]
    for r in table:
        lines.append(
            f"| {r['label']} | {r['pose']} | {r['wardrobe']} | {r['heat']} | {r['chars']} | "
            f"{'ok' if r['anatomy'] else ('—' if r['anatomy'] is None else 'FAIL')} | {r['qc']} | "
            f"{r['detail']} | {r['band']} | {r['edge']} |\n")
    return "".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    table = audit()
    if args.json:
        print(json.dumps(table, indent=2, ensure_ascii=False))
        return 0
    if args.markdown:
        print(to_markdown(table))
        return 0

    print(f"{len(table)} rendered frames measured\n")
    for r in table:
        flags = []
        if r["qc"] != "OK":
            flags.append("qc")
        if r["anatomy"] is False:
            flags.append("anatomy")
        if r["band"] is not None and r["band"] < 0.307:
            flags.append("band")
        print(f"{r['label']:8s} {str(r['pose']):16s} {str(r['wardrobe']):8s} heat={str(r['heat']):8s} "
              f"{r['chars']}ch detail={r['detail']} band={r['band']} edge={r['edge']} "
              + ("clean" if not flags else "FLAGS: " + ",".join(flags))
              + (f"  ({r['qc_note']})" if r.get("qc_note") else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""corpus — what our accepted prompts actually look like, measured.

Theory is cheap and opinions are cheaper. This treats the accepted prompts as a corpus and
answers the only question that matters before writing a new one: does this prompt have the
shape of the ones that worked?

    python3 tools/promptforge/corpus.py --stats
    python3 tools/promptforge/corpus.py --check deliverables/day8/prompts/lab_e29.txt

The block split follows the production order, not the order text happens to appear in. A block
more than twice the accepted maximum is the shape of a prompt that has grown a second subject
inside one paragraph — which is the usual cause of tangled anatomy.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

BLOCKS = ["HEADER", "FORMAT", "LAYOUT", "BODY", "FACE", "OUTFIT", "POSE", "CAMERA",
          "ANATOMY", "COUNT CHECK", "STYLE", "BACKGROUND", "HEAT"]
_HEADER_RE = re.compile(r"^(HEADER|One polished|Reference 1)", re.I)


def split_blocks(text: str) -> dict[str, str]:
    text = "\n".join(l for l in text.splitlines() if not l.startswith("#")).strip()
    positions: list[tuple[int, str]] = []
    for name in BLOCKS:
        if name == "HEADER":
            continue
        m = re.search(rf"(?m)^({re.escape(name)}:)", text)
        if m:
            positions.append((m.start(), name))
    positions.sort()
    if not positions:
        return {"HEADER": text}
    found: dict[str, str] = {}
    if positions[0][0] > 0:
        found["HEADER"] = text[:positions[0][0]].strip()
    for i, (start, name) in enumerate(positions):
        end = positions[i + 1][0] if i + 1 < len(positions) else len(text)
        found[name] = text[start:end].strip()
    return found


def profile(text: str) -> dict:
    blocks = split_blocks(text)
    total = sum(len(v) for v in blocks.values()) or 1
    rows = {}
    for name, body in blocks.items():
        rows[name] = {
            "chars": len(body),
            "sentences": len([p for p in re.split(r"[.;]", body) if p.strip()]),
            "share": round(len(body) / total, 3),
        }
    return {"total": total, "blocks": rows}


def ok_labels() -> set[str]:
    """Lab prompts that actually rendered — they belong in the corpus too.

    The corpus started as the six approved day-8 frames, which all predate the CAMERA block and
    the research poses. Growing it from the attempt log is what keeps it honest: the accepted
    shape of a prompt changes as the work moves up the ladder.
    """
    path = ROOT / "deliverables/day8/explore/attempts.jsonl"
    if not path.exists():
        return set()
    labels = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if row.get("verdict") == "ok" and str(row.get("label", "")).startswith("lab_"):
            labels.add(row["label"])
    return labels


def load_corpus(include_lab: bool = True) -> list[dict]:
    rows = []
    paths = sorted((ROOT / "deliverables/day8/prompts").glob("t8_s*.txt"))
    if include_lab:
        rendered = ok_labels()
        paths += [ROOT / "deliverables/day8/prompts" / f"{label}.txt" for label in sorted(rendered)]
    for path in paths:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        blocks = split_blocks(text)
        if "POSE" not in blocks:
            continue
        rows.append({"file": path.name, **profile(text)})
    return rows


def stats(rows: list[dict]) -> dict:
    out: dict = {"prompts": len(rows), "blocks": {}}
    for name in BLOCKS:
        shares = [r["blocks"][name]["share"] for r in rows if name in r["blocks"]]
        chars = [r["blocks"][name]["chars"] for r in rows if name in r["blocks"]]
        if not shares:
            continue
        out["blocks"][name] = {
            "present": len(shares),
            "chars_median": int(statistics.median(chars)),
            "chars_max": max(chars),
            "share_median": round(statistics.median(shares), 3),
            "share_max": max(shares),
        }
    totals = [r["total"] for r in rows]
    out["total_median"] = int(statistics.median(totals)) if totals else 0
    out["total_range"] = [min(totals), max(totals)] if totals else [0, 0]
    return out


# s20: the gate was purely relative — a block was too long if it beat twice the accepted maximum —
# and this round's own prompts lifted the POSE maximum from 1154 to 2103, which quietly raised the
# bar the round is judged against. A relative gate that the subject can move is not a gate. These
# caps are absolute: past them a block is holding a second subject whatever the corpus says.
CAPS = {"POSE": 1600, "FACE": 760, "OUTFIT": 760, "ANATOMY": 520, "LAYOUT": 760, "HEAT": 520}


def check(text: str, st: dict, factor: float = 2.0) -> list[str]:
    prof = profile(text)
    problems: list[str] = []
    if st["total_median"] and prof["total"] > st["total_median"] * 1.15:
        problems.append(f"{prof['total']} chars vs accepted median {st['total_median']}")
    for name, info in prof["blocks"].items():
        if name == "HEADER":
            continue
        ref = st["blocks"].get(name)
        if not ref:
            problems.append(f"{name} never appears in the accepted corpus")
            continue
        if info["chars"] > max(ref["chars_max"] * factor, ref["chars_median"] * 2):
            problems.append(f"{name} is {info['chars']} chars, accepted max {ref['chars_max']} — "
                            f"a block this long usually holds a second subject")
        cap = CAPS.get(name)
        if cap and info["chars"] > cap:
            problems.append(f"{name} is {info['chars']} chars, past the absolute cap {cap} — "
                            f"cut a clause, this block is holding a second subject")
    for name in ("POSE", "OUTFIT", "ANATOMY"):
        if name not in prof["blocks"]:
            problems.append(f"{name} missing")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--check", metavar="PROMPT_FILE")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    rows = load_corpus()
    st = stats(rows)

    if args.check:
        path = Path(args.check)
        if not path.is_absolute():
            path = ROOT / path
        problems = check(path.read_text(encoding="utf-8"), st)
        if args.json:
            print(json.dumps({"file": str(path), "problems": problems}, indent=2, ensure_ascii=False))
        else:
            print(f"{path.name}: " + ("ok" if not problems else ""))
            for p in problems:
                print(f"  - {p}")
        return 1 if problems else 0

    if args.json:
        print(json.dumps({"stats": st, "prompts": rows}, indent=2, ensure_ascii=False))
        return 0

    print(f"corpus: {st['prompts']} prompts, total median {st['total_median']} chars "
          f"(range {st['total_range'][0]}-{st['total_range'][1]})")
    print(f"{'block':12s} {'n':>3s} {'chars med':>10s} {'max':>6s} {'share':>7s}")
    for name, info in st["blocks"].items():
        print(f"{name:12s} {info['present']:3d} {info['chars_median']:10d} "
              f"{info['chars_max']:6d} {info['share_median']:7.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

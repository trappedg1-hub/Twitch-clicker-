#!/usr/bin/env python3
"""s3bar — is this frame at the level of the approved s3, or below it?

`s3` (`deliverables/day9/lab/os20_a_kneel_booty_framed.png`) is the house reference: the user called it
the canon of openness and fanservice and scored it 99/100. Rounds after it kept coming back with frames
that were *fine* — clean frame, right body, right outfit — and none of them were s3. The eye could say
"weaker" and the logs could not, so every round argued from taste.

This tool stops the argument. It measures a candidate on the same axes s3 was accepted on, prints s3's
own numbers beside it, and answers one question:

    is this frame at the bar, or is it below the bar and by which row?

The rows are not a beauty score. They are the things that were actually wrong in every frame that fell
short of s3, each with the number s3 itself carries:

    frame       no edge of the picture touches the subject      (s3: 0.000, gate 0.07)
    key         the chroma green still keyable                   (s3: 1.00, gate 0.70)
    base        the chair's base is inside the picture           (s3: span 0.60, gate 0.50)
    size        exactly 848x1264                                (s3: yes)
    detail      the render is not a soft chained edit            (s3: 13.1, gate 9.8)
    heat        the prompt is hentai by measurement              (s3: 82, gate 60)
    budget      the prompt fits the cloud limit                  (s3: 3985 chars, gate 4000)
    six clauses the six lines that made s3, still in the prompt  (s3: all six)

    python3 tools/promptforge/s3bar.py --file deliverables/day9/lab/os48_a_stockings_bare_feet.png \
        --prompt deliverables/day9/prompts/os48_a.txt
    python3 tools/promptforge/s3bar.py --file f.png                # prompt rows skipped
    python3 tools/promptforge/s3bar.py --self                      # score s3 against itself

Exit code 0 when every row is met, 1 otherwise. See docs/s21-masterpiece-s3.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools" / "promptforge"))

import framing  # noqa: E402
import heat  # noqa: E402
import qc  # noqa: E402

GOLD_FRAME = ROOT / "deliverables/day9/lab/os20_a_kneel_booty_framed.png"
GOLD_PROMPT = ROOT / "deliverables/day9/prompts/os20_a.txt"

FRAME_GATE = framing.ACCEPT          # 0.07
KEY_GATE = 0.70
BASE_GATE = 0.50
DETAIL_GATE = 9.8                    # s3 sits at 13.1; a soft chained edit drops under 10
HEAT_GATE = 60
BUDGET_GATE = 4000

# the clauses that did the work in s3 — the same ones GoldFrameTests pins
GOLD_CLAUSES = (
    ("booty body", "the thighs widest under the pelvis"),
    ("pelvis tipped", "the pelvis tipped forward"),
    ("three-quarter seat", "the seat turned three-quarter to the lens"),
    ("kneeling over the seat", "kneels over the seat"),
    ("camera pulled back", "the camera pulled back so the whole chair sits inside the frame"),
    ("green under the base", "a hand's width of green under the base"),
    ("doll guard", "no doll face"),
    ("bare feet", "Zero shoes"),
)

# s21q: the pose line has families, and a standing frame cannot carry the kneeling clauses. Judging it
# by them made every standing candidate "below s3" for a reason that had nothing to do with the frame.
# Each family gets the clauses that actually show in its own geometry; the frame rows stay identical.
FAMILIES: dict[str, tuple] = {
    "s3": GOLD_CLAUSES,
    # s21z8: the s4 frame lay down. The standing set asks for a rear three-quarter and a tipped pelvis,
    # which a body flat on the seat cannot show; this family keeps every frame row and swaps those two
    # clauses for the ones a reclining frame actually has to deliver — the seat as two masses and the
    # thighs open to the lens.
    # s21z26: день 8 перерисовывается тем же протоколом, но у него свой гардероб: кигуруми и белый
    # сатин под ним, босые ноги вместо чулок. Судят его те же строки кадра, а клаузы — свои.
    "kigurumi": (
        ("toushin body", "the thighs widest under the pelvis"),
        ("kigurumi in frame", "the black kigurumi"),
        ("lace set", "the white openwork lace mini set"),
        ("bare feet", "Zero shoes"),
        ("camera pulled back", "the camera pulled back so the whole chair sits inside the frame"),
        ("green under the base", "a hand's width of green under the base"),
        ("one chair", "no second chair in the frame"),
        ("doll guard", "no doll face"),
    ),
    "reclining": (
        ("booty body", "the thighs widest under the pelvis"),
        ("seat masses", "two full masses with the crease between them"),
        ("thighs open", "both thighs open to the lens"),
        ("camera pulled back", "the camera pulled back so the whole chair sits inside the frame"),
        ("green under the base", "a hand's width of green under the base"),
        ("one chair", "no second chair in the frame"),
        ("office siren skirt", "pencil skirt, not shorts"),
        ("doll guard", "no doll face"),
        ("bare feet", "Zero shoes"),
    ),
    "standing": (
        ("booty body", "the thighs widest under the pelvis"),
        ("pelvis tipped", "the pelvis tipped forward"),
        ("rear three-quarter", "her hips pushed back and out so the two masses read apart"),
        ("camera pulled back", "the camera pulled back so the whole chair sits inside the frame"),
        ("green under the base", "a hand's width of green under the base"),
        ("one chair", "no second chair in the frame"),
        ("office siren skirt", "pencil skirt, not shorts"),
        ("doll guard", "no doll face"),
        ("bare feet", "Zero shoes"),
    ),
}


def frame_rows(path: Path) -> list[dict]:
    e = framing.edges(path)
    # edges() reports the four sides plus bookkeeping keys; only the four sides count as the frame
    worst = max(e["top"], e["bottom"], e["left"], e["right"])
    rep = qc.check(path)
    base_span = None
    for note in rep.notes:
        if note.startswith("base: span "):
            base_span = float(note.split("base: span ")[1].split(",")[0])
    rows = [
        {"axis": "frame", "value": round(worst, 3), "gate": FRAME_GATE,
         "ok": worst <= FRAME_GATE, "rule": "no edge touches the subject"},
        {"axis": "key", "value": rep.edge_green, "gate": KEY_GATE,
         "ok": rep.edge_green >= KEY_GATE, "rule": "edges still chroma green"},
        {"axis": "base", "value": base_span, "gate": BASE_GATE,
         "ok": base_span is not None and base_span >= BASE_GATE, "rule": "chair base inside the frame"},
        {"axis": "size", "value": f"{rep.size[0]}x{rep.size[1]}", "gate": "848x1264",
         "ok": rep.size_ok, "rule": "exact deliverable size"},
        {"axis": "detail", "value": rep.detail, "gate": DETAIL_GATE,
         "ok": rep.detail >= DETAIL_GATE, "rule": "not a soft chained edit"},
    ]
    return rows


def prompt_rows(path: Path, family: str = "s3") -> list[dict]:
    text = path.read_text()
    score = heat.score(text)
    lines = text.split("\n")
    outfit = next((l for l in lines if l.startswith("OUTFIT")), "")
    # the block may be labelled ECCHI: or SKIN: — "ecchi" is itself a rating word, and
    # guard.py rewrites the label before a call is spent (docs/filter-map.md)
    ecchi = next((l for l in lines if l.split(":")[0].strip() in ("ECCHI", "SKIN")), "")
    wet_in_outfit = any(w in outfit.lower() for w in ("soaked", "drenched", "open down her front"))
    rows = [
        {"axis": "heat", "value": score["heat"], "gate": HEAT_GATE,
         "ok": score["heat"] >= HEAT_GATE, "rule": "the text is hentai by measurement"},
        {"axis": "budget", "value": len(text), "gate": BUDGET_GATE,
         "ok": len(text) <= BUDGET_GATE, "rule": "fits the cloud character limit"},
        {"axis": "wet in ECCHI", "value": "no" if wet_in_outfit else "yes", "gate": "no wet in OUTFIT",
         "ok": not wet_in_outfit and ("see-through where it is wet" in ecchi
                                                       or "see-through where wet" in ecchi),
         "rule": "the wet note lives in ECCHI only"},
    ]
    clauses = FAMILIES[family]
    missing = [name for name, clause in clauses if clause.lower() not in text.lower()]
    rows.append({"axis": f"clauses ({family})", "value": f"{len(clauses) - len(missing)}/{len(clauses)}",
                 "gate": "all", "ok": not missing,
                 "rule": "missing: " + (", ".join(missing) if missing else "none")})
    return rows


def gold_reference() -> dict:
    rows = frame_rows(GOLD_FRAME)
    rows += prompt_rows(GOLD_PROMPT)
    return {r["axis"]: r["value"] for r in rows}


def compare(file: Path, prompt: Path | None, family: str = "s3") -> dict:
    rows = frame_rows(file)
    if prompt:
        rows += prompt_rows(prompt, family)
    failed = [r for r in rows if not r["ok"]]
    return {"file": str(file), "prompt": str(prompt) if prompt else None, "family": family,
            "rows": rows, "at_bar": not failed, "below": [r["axis"] for r in failed]}


def report(result: dict) -> str:
    ref = gold_reference()
    out = [f"{result['file']}  [family: {result.get('family', 's3')}]"]
    width = max(len(r["axis"]) for r in result["rows"])
    for r in result["rows"]:
        mark = "OK  " if r["ok"] else "BELOW"
        gold = ref.get(r["axis"], "-")
        out.append(f"  {mark} {r['axis']:<{width}}  {str(r['value']):>10}  gate {str(r['gate']):>10}"
                   f"  s3 {str(gold):>10}   {r['rule']}")
    if result["at_bar"]:
        out.append("  => AT THE S3 BAR: every row s3 was accepted on is met")
    else:
        out.append(f"  => BELOW S3 on: {', '.join(result['below'])}")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", type=Path, help="candidate frame")
    ap.add_argument("--prompt", type=Path, help="the prompt that produced it (optional)")
    ap.add_argument("--self", action="store_true", help="score the gold frame against itself")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--reference", action="store_true", help="print s3's own numbers and stop")
    ap.add_argument("--family", choices=sorted(FAMILIES), default="s3",
                    help="the pose family whose clauses the prompt is judged against")
    args = ap.parse_args()

    if args.reference:
        if args.json:
            print(json.dumps(gold_reference(), indent=2))
        else:
            ref = gold_reference()
            for axis, value in ref.items():
                print(f"  s3 {axis:<14} {value}")
        return 0

    if args.self:
        args.file, args.prompt = GOLD_FRAME, GOLD_PROMPT
    if not args.file:
        ap.error("--file is required unless --self or --reference")

    result = compare(args.file, args.prompt, args.family)
    print(json.dumps(result, indent=2) if args.json else report(result))
    return 0 if result["at_bar"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

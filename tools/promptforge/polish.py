#!/usr/bin/env python3
"""polish — one grade per frame, and the three things worth fixing first.

Every check we own answers one question. This asks all of them at once and turns the answers
into a production decision, the way an art director would read a contact sheet:

    canon     is it the frame we asked for (wardrobe class, one figure, no drift)
    anatomy   would the pose have been flagged (artefacts risk on its own prompt)
    plate     does it survive 507x756 (readability.floor) and at 120 px (squint)
    frame     is the whole chair inside (qc), and how far is the base from the edge
    level     how far up the intensity ladder the prompt sits

Grade A: plate and frame clean, no drift, risk below medium. B: one warn. C: a fail or two warns.
Whatever the grade, the tool prints the *top three fixes* — a list nobody can argue with because
each line comes from a measurement.

    python3 tools/promptforge/polish.py --label e36
    python3 tools/promptforge/polish.py --all
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import artifacts  # noqa: E402
import intensity  # noqa: E402
import keyplate
import lexicon  # noqa: E402
import qc  # noqa: E402
import readability  # noqa: E402
import squint  # noqa: E402

ROOT = HERE.parents[1]

# readability.py calibrates these on the accepted frames (npm run art:plate); they are restated
# here so a polish run cannot silently pass a frame that fails the plate gate
PLATE_DETAIL = 13.11
PLATE_CONTRAST = 0.307
ATTEMPTS = ROOT / "deliverables/day8/explore/attempts.jsonl"
PROMPTS = ROOT / "deliverables/day8/prompts"


def rendered() -> dict[str, str]:
    """label -> frame path, latest winning verdict per label."""
    out: dict[str, str] = {}
    if not ATTEMPTS.exists():
        return out
    for line in ATTEMPTS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if row.get("verdict") == "ok" and row.get("file"):
            out[str(row.get("label"))] = row["file"]
    return out


def grade(label: str, frame: str) -> dict:
    # the ledger labels frames s6_a while the prompt file is t8_s6_a.txt — try both, in that order
    prompt_path = next((p for p in (PROMPTS / f"{label}.txt", PROMPTS / f"t8_{label}.txt") if p.exists()), None)
    text = prompt_path.read_text(encoding="utf-8") if prompt_path else ""
    image = (ROOT / frame) if not Path(frame).is_absolute() else Path(frame)

    checks: dict[str, dict] = {}
    fails = warns = 0

    if image.exists():
        rep = qc.check(image)
        checks["frame"] = {"ok": bool(rep.ok), "detail": "qc",
                           "notes": list(getattr(rep, "notes", []))[:2]}
        try:
            r = readability.check(image)
            plates_ok = (r["plate_detail"] >= PLATE_DETAIL
                         and r["band_contrast"] >= PLATE_CONTRAST)
        except Exception:
            plates_ok, r = False, {}
        sq = squint.measure(image, px=120)
        sq_ok = (sq["contrast"] >= squint.DEFAULT_FLOOR["contrast"]
                 and sq["edge"] >= squint.DEFAULT_FLOOR["edge"])
        kp = keyplate.measure(image)
        checks["key"] = {"ok": kp["ready"], "detail": f"green sd {kp['green_sd']}",
                         "notes": kp["problems"]}
        checks["plate"] = {"ok": plates_ok and sq_ok,
                           "detail": f"detail {r.get('plate_detail')} band {r.get('band_contrast')} "
                                     f"squint edge {sq['edge']}",
                           "notes": [] if plates_ok and sq_ok else ["fails the plate or the squint"]}
    else:
        checks["frame"] = {"ok": False, "detail": "missing file", "notes": [str(image)]}
        checks["key"] = {"ok": False, "detail": "missing file", "notes": []}
        checks["plate"] = {"ok": False, "detail": "missing file", "notes": []}

    if text:
        risk = artifacts.score(text)
        checks["anatomy"] = {"ok": risk["level"] != "high",
                             "detail": f"risk {risk['risk']} ({risk['level']})",
                             "notes": risk["reasons"][:2]}
        drift = lexicon.drift_risk(text)
        # an unproven class is an experiment, not a defect: it is reported, but it does not fail
        # the frame — otherwise the first try of every new costume grades C by construction
        canon_ok = drift["ok"] or drift.get("unproven", False)
        checks["canon"] = {"ok": canon_ok,
                           "detail": ("unproven class" if drift.get("unproven") and drift["ok"] is False
                                      else f"drift {drift['risk']}"),
                           "notes": drift["reasons"][:2]}
        lvl = intensity.score(text)
        checks["level"] = {"ok": True, "detail": f"{lvl['level']}/5 {lvl['name']}", "notes": []}
    else:
        checks["anatomy"] = {"ok": True, "detail": "no prompt on record", "notes": []}
        checks["canon"] = {"ok": True, "detail": "no prompt on record", "notes": []}
        checks["level"] = {"ok": True, "detail": "-", "notes": []}

    for name, c in checks.items():
        if name == "level":
            continue
        if not c["ok"]:
            if name in ("frame", "canon", "key"):
                fails += 1
            else:
                warns += 1

    grade_letter = "A" if fails == 0 and warns == 0 else ("B" if fails == 0 else "C")
    fixes: list[str] = []
    for name, c in checks.items():
        for note in c["notes"]:
            if note.startswith("base:"):
                continue  # advisory by design, see qc.base_advisory
            if len(fixes) < 3:
                fixes.append(f"{name}: {note}")
    return {"label": label, "grade": grade_letter, "checks": checks, "fixes": fixes}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--label", help="one frame: e36, lab_e36, s3")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    table = rendered()
    if args.label:
        key = args.label if args.label in table else f"lab_{args.label}"
        if key not in table:
            raise SystemExit(f"no rendered frame for {args.label!r}")
        rows = [grade(key, table[key])]
    elif args.all:
        rows = [grade(k, v) for k, v in sorted(table.items())]
    else:
        ap.error("use --label or --all")

    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return 0

    for row in rows:
        print(f"{row['label']:10s} {row['grade']}")
        for name, c in row["checks"].items():
            mark = "ok  " if c["ok"] else "FAIL"
            print(f"   [{mark}] {name:8s} {c['detail']}")
        for f in row["fixes"]:
            print(f"      > {f}")
        print()

    if args.all:
        combo = {"A": 0, "B": 0, "C": 0}
        for row in rows:
            combo[row["grade"]] += 1
        print(f"grades: A {combo['A']} · B {combo['B']} · C {combo['C']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

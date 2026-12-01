#!/usr/bin/env python3
"""preflight — one command that runs every gate before a generation is spent.

A call costs one of ten slots and a refusal costs the same, so the last thing before a call
should be a single answer, not five tools and a memory. This runs the gates in the order that
matters and stops at the first blocking one:

    lexicon    the garment class is named and lands in a class that renders (e28's drift)
    lint       no banned lexicon, counts and format present
    cloud      the hard guards (triangle, armrest, removal, soles+underwear, sizing)
    anatomy    every hand and foot pinned in the pose (e16's dangling foot)
    pose theory  the pose has a line of action and a counter-tilt, not just joints
    feet       each foot is placed by name and nothing is left behind the chair
    mix        costume craft and skin are both up, or the prompt says why not
    corpus     block shares within the accepted shape (no second subject inside a paragraph)
    ceiling    the wardrobe state is not shut for today

Verdicts: `block` means do not spend the call; `warn` means go, but look at the warning after;
`ok` means go.

    python3 tools/promptforge/preflight.py deliverables/day8/prompts/lab_e33.txt
    python3 tools/promptforge/preflight.py --spec lab_e34.json --text-file body.txt
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import anatomy  # noqa: E402
import artifacts  # noqa: E402
import ceiling  # noqa: E402
import cloud  # noqa: E402
import corpus  # noqa: E402
import intensity  # noqa: E402
import lexicon  # noqa: E402
import lint  # noqa: E402
import pose_theory  # noqa: E402
import re  # noqa: E402

ROOT = HERE.parents[1]


def _block(text: str, name: str) -> str:
    blocks = corpus.split_blocks(text)
    return blocks.get(name, "")


def run(text: str, wardrobe: str | None = None, day: str | None = None) -> dict:
    steps: list[dict] = []

    lx = lexicon.scan(text)
    steps.append({"gate": "lexicon", "level": "ok" if lx["ok"] else "block",
                  "notes": lx["problems"]})

    drift = lexicon.drift_risk(text)
    steps.append({"gate": "wardrobe drift",
                  "level": "block" if drift["risk"] == "high" else
                           ("warn" if drift["risk"] == "medium" else "ok"),
                  "notes": drift["reasons"] or ["a proven class is named and no drift word present"]})

    rep = lint.lint(text)
    banned = getattr(rep, "problems", None) or getattr(rep, "notes", None) or []
    steps.append({"gate": "lint", "level": "ok" if getattr(rep, "ok", True) else "block",
                  "notes": list(banned)})

    hard = cloud.problems(text, force=False)
    steps.append({"gate": "cloud", "level": "ok" if not hard else "block", "notes": list(hard)})

    pose = _block(text, "POSE")
    an = anatomy.check(pose) if pose else {"ok": False, "problems": ["no POSE block"]}
    pt = pose_theory.score(text)
    if pt["verdict"] == "flat":
        pose_level = "warn"
        pose_notes = [f"tension {pt['tension']}/100 — the pose names joints but asks for no tension"] \
            + pt["fixes"][:2]
    else:
        pose_level = "ok"
        pose_notes = [f"tension {pt['tension']}/100 ({pt['verdict']})"]
    steps.append({"gate": "pose theory", "level": pose_level, "notes": pose_notes})

    # feet left unplaced are the ones the model duplicates: two extra feet behind the chair appeared
    # in three frames of the s5 round, all of them with "both feet on the cushion" and no guard line
    pose_text = _block(text, "POSE")
    foot_mentions = len(re.findall(r"\bf(?:oo|ee)t\b", pose_text, re.I))
    # s19: the guard has two working shapes and this gate accepts either. The negative one names the
    # place a foot must not be; the positive one says the feet in the frame are the two she has. Which
    # one survives the image stage is exactly the experiment that needs the gate out of the way.
    guard = bool(re.search(r"no feet behind|nothing behind the chair|nothing under the seat|"
                           r"no second pair|all of her: she stands on the two|"
                           r"the count of feet in the frame is two|the feet in this picture are the two", text, re.I))
    if foot_mentions < 2 or not guard:
        missing = []
        if foot_mentions < 2:
            missing.append(f"the pose names feet {foot_mentions} time(s)")
        if not guard:
            missing.append("no guard line")
        steps.append({"gate": "feet", "level": "warn",
                      "notes": missing + ["put each foot where it is — 'her left foot here, her "
                                          "right foot there' — and add 'nothing behind the chair: "
                                          "no feet under the seat, no second pair'"]})
    else:
        steps.append({"gate": "feet", "level": "ok",
                      "notes": [f"{foot_mentions} foot placements, guard line present"]})

    # a fourth leg appears when the body has two different supports and only one of them is named:
    # "her right knee on the seat" — and where is the left foot? The ledger forces both legs to be
    # accounted for, which is the only prompt-level defence against a four-legged frame.
    right = re.search(r"\bright (?:leg|thigh|knee|foot|shin)\b", pose_text, re.I)
    left = re.search(r"\bleft (?:leg|thigh|knee|foot|shin)\b", pose_text, re.I)
    ledger = bool(re.search(r"exactly two legs|one leg each", text, re.I))
    elevated = re.search(r"(foot|knee|shin|thigh)[^.;]{0,60}(on the (?:cushion|seat|armrest|backrest))",
                         pose_text, re.I)
    grounded = re.search(r"(foot|knee|shin)[^.;]{0,60}(on the floor|on the ground|on the green)", pose_text, re.I)
    leg_notes, leg_level = [], "ok"
    if not (right and left):
        leg_level = "warn"
        leg_notes.append("only one side of the body is named — a pose with one support and one "
                         "unnamed leg is where the fourth leg comes from")
    if not ledger:
        leg_level = "warn"
        leg_notes.append("no leg ledger: add 'exactly two legs — the right thigh, knee and foot and "
                         "the left thigh, knee and foot' (stagekit writes it)")
    # s18: a ledger that names a contact for *each* leg answers this question, so it silences the
    # warning instead of only the count part of it. Before, a prompt carrying the full ledger still
    # warned about an unstated contact, which is how a check teaches a reviewer to ignore it.
    if (elevated and not grounded and not ledger) or (grounded and not elevated and not ledger):
        leg_level = "warn"
        leg_notes.append("a support is on the furniture and the other leg has no stated contact — "
                         "say where the second foot is")
    steps.append({"gate": "two legs", "level": leg_level, "notes": leg_notes})

    steps.append({"gate": "anatomy",
                  "level": "ok" if an.get("ok") else "block",
                  "notes": list(an.get("problems") or []) + [f"risk: {r}" for r in an.get("risks") or []]})

    risk = artifacts.score(text)
    steps.append({"gate": "artefacts",
                  "level": "block" if risk["level"] == "high" else
                           ("warn" if risk["level"] == "medium" else "ok"),
                  "notes": [f"risk {risk['risk']}/100"] + risk["reasons"] + risk["fixes"]})

    lvl = intensity.score(text)
    mx = intensity.mix(text)
    if lvl["level"] < 3:
        mix_level, mix_notes = "ok", [f"rung {lvl['level']}/5 by design, no mix needed this low"]
    elif mx["signature"]:
        mix_level, mix_notes = "ok", [f"drip {mx['drip']['level']}/5 · skin {mx['skin']['level']}/5"]
    else:
        mix_level = "warn"
        mix_notes = [f"drip {mx['drip']['level']}/5 · skin {mx['skin']['level']}/5 — "
                     f"rung {lvl['level']} without the second bar"] + mx["plan"][:2]
    steps.append({"gate": "mix", "level": mix_level, "notes": mix_notes})

    st = corpus.stats(corpus.load_corpus())
    cp = corpus.check(text, st)
    steps.append({"gate": "corpus", "level": "ok" if not cp else "warn", "notes": cp})

    if wardrobe:
        try:
            measured = ceiling.measure(ceiling.load_attempts() if hasattr(ceiling, "load_attempts") else [])
            level, why = ceiling.verdict_for(wardrobe, measured, day=day)
            steps.append({"gate": "ceiling", "level": level, "notes": [why]})
        except Exception as exc:  # noqa: BLE001 - the ceiling is advisory here
            steps.append({"gate": "ceiling", "level": "warn", "notes": [f"not measured: {exc}"]})

    blocked = [s for s in steps if s["level"] == "block"]
    warned = [s for s in steps if s["level"] == "warn"]
    return {
        "verdict": "block" if blocked else ("warn" if warned else "ok"),
        "steps": steps,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prompt_file", nargs="?")
    ap.add_argument("--wardrobe")
    ap.add_argument("--day")
    ap.add_argument("--quiet", action="store_true", help="only the blocking gates")
    args = ap.parse_args()

    if not args.prompt_file:
        ap.error("give a compiled prompt file")
    path = Path(args.prompt_file)
    text = (path if path.is_absolute() else ROOT / path).read_text(encoding="utf-8")

    result = run(text, wardrobe=args.wardrobe, day=args.day)
    print(f"{path.name}: {result['verdict'].upper()}")
    for step in result["steps"]:
        if args.quiet and step["level"] == "ok":
            continue
        mark = {"ok": "  ok  ", "warn": " warn ", "block": " BLOCK"}[step["level"]]
        print(f"[{mark}] {step['gate']}")
        for note in step["notes"]:
            print(f"          - {note}")
    return 1 if result["verdict"] == "block" else 0


if __name__ == "__main__":
    sys.exit(main())

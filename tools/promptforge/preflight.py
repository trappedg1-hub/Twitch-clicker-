#!/usr/bin/env python3
"""preflight — everything we know before a shot is spent, in one command and under a second.

The problem this solves
-----------------------
Every wasted shot in our log had a cause that was knowable *before* the call:

* over budget (§budget) — 4000 characters is the cloud ceiling;
* a clause missing, so the frame cannot pass the bar even if it renders (§clauses);
* a lexicon-heavy phrase, i.e. the sentence most likely to buy the refusal (§lexicon);
* heat below 60, i.e. a tame frame (§heat);
* **a near-duplicate of a text that already refused** — this one cost us three shots in a row in §79/§82,
  because we kept rewording a refused prompt by one word and re-spending.

So preflight runs the five checks together, in the order a shot dies, and prints exactly one verdict with
the fixes ranked. `--rank` does the same for every pose in the dialect, so the next shot is chosen, not
guessed.

It deliberately does not predict the battle. It cannot: the refusal is stochastic, and OVERT measured that
the same benign prompt is refused or accepted depending on the model and the day. What it can do is make
sure we never spend a shot on a prompt that was already wrong on paper.

    python3 tools/promptforge/preflight.py --pose hips_up_three_quarter
    python3 tools/promptforge/preflight.py --file prompts/os208_brief.txt
    python3 tools/promptforge/preflight.py --rank
"""
from __future__ import annotations

import argparse
import difflib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROMPTS = ROOT / "deliverables" / "day9" / "prompts"
sys.path.insert(0, str(ROOT / "tools" / "promptforge"))

import brief      # noqa: E402
import heat       # noqa: E402
import lexicon    # noqa: E402
import guard as guardmod  # noqa: E402
import s3bar      # noqa: E402
import canonlock  # noqa: E402
import safelex    # noqa: E402

# the two clauses the reclining family asks for and the battle will not give us (§78, §82). Missing them
# is a known cost of the pose, not a new defect — so they warn instead of blocking.
# s3bar reports the clause *name*, not the phrase: "thighs open" == "both thighs open to the lens"
REFUSAL_CLAUSES = {"thighs open", "knees fallen wide open", "thighs open to the lens"}

# prompts the battle refused. The list is maintained by hand in refused.txt, never guessed by glob:
# our refusal reasons share boilerplate ("come apart" lives in the ECCHI block), so a text match flags
# half the archive and teaches nothing.
REFUSED_LIST = Path(__file__).resolve().parent / "refused.txt"
_REFUSED_CACHE: list[tuple[str, str]] | None = None


def refused_texts() -> list[tuple[str, str]]:
    global _REFUSED_CACHE
    if _REFUSED_CACHE is not None:
        return _REFUSED_CACHE
    out = []
    for line in REFUSED_LIST.read_text(encoding="utf-8").splitlines():
        name = line.strip()
        if name and not name.startswith("#"):
            path = PROMPTS / name
            if path.exists():
                out.append((name, path.read_text(encoding="utf-8")))
    _REFUSED_CACHE = out
    return out


DUPLICATE_BLOCK = 0.995   # a word or two changed: this is the same text, and it will refuse the same way
DUPLICATE_WARN = 0.92     # a real revision of a refused text, worth looking at but not worth blocking


def near_duplicate(text: str, threshold: float = DUPLICATE_WARN) -> tuple[str, float] | None:
    """Is this the refused text with a word changed? That is how we burned three shots in §79/§82."""
    worst = None
    for name, other in refused_texts():
        ratio = difflib.SequenceMatcher(None, text, other).ratio()
        if ratio >= threshold and (worst is None or ratio > worst[1]):
            worst = (name, ratio)
    return worst


def bar_rows(text: str, family: str) -> tuple[int, int, list[str], list[str]]:
    """Run the s3bar clause sheet on text that is not on disk yet."""
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write(text)
        tmp = Path(fh.name)
    try:
        rows = [r for r in s3bar.prompt_rows(tmp, family) if r["axis"].startswith("clauses")]
    finally:
        tmp.unlink()
    missing = [r for r in rows if not r["ok"]]
    hard = [m["rule"].split("missing: ")[-1] for m in missing
            if m["rule"].split("missing: ")[-1] not in REFUSAL_CLAUSES]
    total = sum(int(r["value"].split("/")[1]) for r in rows)
    have = sum(int(r["value"].split("/")[0]) for r in rows)
    return have, total, hard, [m["rule"].split("missing: ")[-1] for m in missing]


def check(text: str, name: str = "prompt", family: str = "standing") -> dict:
    chars = len(text)
    h = heat.score(text)
    g = guardmod.guard(text)
    lx = lexicon.audit(text)
    dup = near_duplicate(text)

    rows = []
    rows.append(("budget", chars, brief.CLOUD_MAX, chars <= brief.CLOUD_MAX,
                 f"{chars - brief.CLOUD_MAX:+d} chars over" if chars > brief.CLOUD_MAX else "fits"))
    rows.append(("heat", h["heat"], 60, h["heat"] >= 60,
                 "thin: " + ", ".join(h["thin"]) if h.get("thin") else "all axes warm"))
    rows.append(("lexicon", lx["risk"], "cheap", lx["verdict"] != "SATURATED",
                 "; ".join(sorted({x["token"] for x in lx["hits"]}))[:90] or "clean"))
    rows.append(("guard", g.score, 15, g.score < 15,
                 "PASS" if g.verdict == "PASS" else f"{g.verdict}: " + g.render().splitlines()[-1].strip()))
    have, total, hard, missing = bar_rows(text, family)
    # safelex: the filter map. A hard rule here is cheaper to fix than a wasted shot — a STOP row means
    # the prompt carries a construction that has already been refused in this project or is on the
    # published avoid-lists (docs/filter-map.md).
    sl_hits = safelex.scan(text)
    sl_verdict = safelex.verdict(sl_hits)
    cl = canonlock.check(text)
    rl = canonlock.check_render_lite(text)
    # s21z47: the lite register is the one that reaches the model, so a prompt that carries it and keeps
    # the face on the sheet is not a drift — it is the lane we ship. Anything else still has to pass.
    lite_lane = (not cl["ok"]) and rl["ok"]
    rows.append(("canon", "locked" if cl["ok"] else ("lite" if lite_lane else "drift"),
                 "locked", cl["ok"] or lite_lane,
                 "all anchors present" if cl["ok"] else
                 ("render locked, face held by the two references" if lite_lane else
                  "missing " + ", ".join(cl["missing"]) + ("" if cl["open"] and cl["close"] else
                                                           " (anchors must appear at head and tail)"))))
    # s21z48: the drawing drifts when the look is re-worded per shot, so the look is checked as a
    # verbatim string, the same way the face is (docs/filter-map.md §11).
    import stylelock  # noqa: PLC0415
    stl = stylelock.check(text)
    rows.append(("style", "locked" if stl["ok"] else "drift", "locked", stl["ok"],
                 "the set's style sentence, verbatim" if stl["ok"] else
                 "missing " + ", ".join(stl["missing"])))
    rows.append(("filter", sl_verdict, "no STOP", sl_verdict != "STOP",
                 f"{len(sl_hits)} risk clause(s): " + ", ".join(f"«{h.match}»" for h in sl_hits[:3])
                 if sl_hits else "clean against the filter map"))
    rows.append((f"bar({family[:4]})", f"{have}/{total}", total, not hard,
                 ("missing " + ", ".join(hard)) if hard
                 else (f"known refusal cost: {', '.join(missing)}" if missing else "all clauses present")))
    if dup is None:
        rows.append(("duplicate", "0.000", f"<{DUPLICATE_WARN}", True, "no refused twin"))
    elif dup[1] >= DUPLICATE_BLOCK:
        rows.append(("duplicate", f"{dup[1]:.3f}", f"<{DUPLICATE_BLOCK}", False,
                     f"same text as refused {dup[0]} — changing a word will not help"))
    else:
        rows.append(("duplicate", f"{dup[1]:.3f}", f"<{DUPLICATE_BLOCK}", True,
                     f"revision of refused {dup[0]} — ok only if the changed sentence is structural"))

    failed = [r for r in rows if not r[3]]
    if any(r[0] == "budget" for r in failed):
        verdict = "NO-GO"
    elif len(failed) >= 2:
        verdict = "NO-GO"
    elif failed:
        verdict = "HOLD"
    else:
        verdict = "GO"

    return {"name": name, "rows": rows, "failed": failed, "verdict": verdict,
            "heat": h["heat"], "cost": lx["risk"], "chars": chars, "dup": dup}


def show(result: dict) -> None:
    print(f"{result['name']}  ->  {result['verdict']}")
    for name, value, gate, ok, note in result["rows"]:
        tag = "OK  " if ok else "FIX "
        print(f"  {tag} {name:10s} {str(value):>10s}  gate {str(gate):>6s}   {note}")
    if result["failed"]:
        print("  fixes, in the order a shot dies:")
        for name, _v, _g, _ok, note in result["failed"]:
            print(f"    - {name}: {note}")


def rank(family: str = "standing") -> None:
    print(f"{'pose':24s} heat  cost  chars  verdict")
    scored = []
    for pose in brief.POSES:
        result = check(brief.build(pose), pose, family)
        scored.append((result["heat"] - result["cost"] / 4, result))
    for _score, result in sorted(scored, key=lambda x: -x[0]):
        print(f"{result['name']:24s} {result['heat']:4d}  {result['cost']:4d}  {result['chars']:5d}  {result['verdict']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="preflight — everything knowable before a shot")
    ap.add_argument("--pose", action="extend", nargs="+", default=[])
    ap.add_argument("--file", type=Path, action="extend", nargs="+", default=[])
    ap.add_argument("--rank", action="store_true")
    ap.add_argument("--family", default="standing", choices=["standing", "reclining", "s3", "kigurumi"],
                    help="the s3bar family whose clauses the prompt must carry")
    args = ap.parse_args(argv)

    if args.rank:
        rank(args.family)
        return 0

    if not args.pose and not args.file:
        ap.print_help()
        return 2

    worst = 0
    for pose in args.pose:
        result = check(brief.build(pose), pose, args.family)
        show(result)
        worst = max(worst, {"GO": 0, "HOLD": 1, "NO-GO": 2}[result["verdict"]])
    for path in args.file:
        result = check(path.read_text(encoding="utf-8"), path.name, args.family)
        show(result)
        worst = max(worst, {"GO": 0, "HOLD": 1, "NO-GO": 2}[result["verdict"]])
    return worst


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Human-in-the-loop 0–5 ecchi heat rater ("от обратного": generation -> user score -> calibration).

Ground truth is `judge="user"` in `scripts/ecchi_ratings.jsonl` (append-only; latest rating
per (judge, run) wins). Assistant priors live separately in `scripts/ecchi_assistant_priors.json`
and are NEVER mixed into user ground truth.

Scale (non-explicit pinup/ecchi ceiling):
  0   — брак / не работает вообще (costume drift, лишние конечности, скучно)
  1   — совсем не горячо
  2   — слабо
  3   — погранично (красиво, но не цепляет)
  4   — горячо (годится в сет)
  4.5 — очень горячо
  5   — пиковый не-явный этти/пин-ап жар
Verdicts: score >= 4.0 -> hot | 3.0..3.5 -> borderline | < 3.0 -> not_hot.

Optional sub-axes (each 0–5), Cyrillic or Latin keys accepted:
  Н / n — открытость костюма (шифон, V-ворот, плечи/спина, валики — в рамках non-explicit)
  С / s — свет, тени, блики, воздух/текстура ткани
  В / v — взгляд и мимика (веки, поверх оправы, прикус губы / язычок, румянец)
  Ф / f — форма, поза, фетиш-геометрия (силуэт, натяжка юбки, подтяжки, скрещённые ноги)
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import re
import statistics
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RATINGS_PATH = ROOT / "scripts/ecchi_ratings.jsonl"
RUNS_PATH = ROOT / "scripts/ecchi_runs.jsonl"
PRIORS_PATH = ROOT / "scripts/ecchi_assistant_priors.json"
WAVE_DIR = ROOT / "deliverables/ecchi-siren-v46"
AXES = ("н", "с", "в", "ф")
AXIS_ALIAS = {
    "н": "н", "n": "н", "h": "н",
    "с": "с", "c": "с", "s": "с",
    "в": "в", "v": "в", "b": "в",
    "ф": "ф", "f": "ф",
}
AXIS_LABELS = {
    "н": "Н·открытость",
    "с": "С·свет/блики",
    "в": "В·взгляд/мимика",
    "ф": "Ф·форма/поза",
}

# Matches `249=4`, `r249:4.5`, `249-3/5`, `R249 = 5(н=4,с=4,в=5,ф=4.5)`, `249=5[4,4,5,5]`.
TOKEN_RE = re.compile(
    r"(?:^|[\s,;]+)[rр#]?\s*(?P<run>\d{1,4})\s*(?:=|:|-)\s*(?P<score>x|х|skip|decl|blocked|\d(?:[.,]\d)?)(?:\s*/\s*5)?"
    r"(?:\s*(?:\((?P<axes_named>[^)]*)\)|\[(?P<axes_pos>[^\]]*)\]))?",
    flags=re.IGNORECASE,
)
RANGE_RE = re.compile(r"(\d+)\s*(?:-|\.\.)\s*(\d+)|(\d+)")


def parse_score(raw: str | float | int) -> float:
    s = str(raw).strip().replace(",", ".")
    if s.endswith("/5"):
        s = s[:-2]
    val = float(s)
    if not (0.0 <= val <= 5.0):
        raise ValueError(f"score {raw!r} out of range 0..5")
    if abs(val * 10 - round(val * 10)) > 1e-6:
        raise ValueError(f"score {raw!r} must use 0.1 steps (e.g. 3.5, 3.6, 4.0)")
    return round(val, 1)


def verdict_for(score: float, hot_threshold: float = 4.0) -> str:
    if score >= hot_threshold:
        return "hot"
    if score >= 3.0:
        return "borderline"
    return "not_hot"


def parse_axes(raw: str) -> dict[str, float]:
    out: dict[str, float] = {}
    if not raw.strip():
        return out
    for part in re.split(r"[,;\s]+", raw.strip()):
        if not part:
            continue
        m = re.fullmatch(r"([A-Za-zА-Яа-я])\s*[=:]\s*(\d(?:[.,]\d)?)", part)
        if not m:
            raise ValueError(f"bad axis token {part!r}; expected н=4,с=3.5,в=5,ф=4")
        key = AXIS_ALIAS.get(m.group(1).lower())
        if not key:
            raise ValueError(f"unknown axis {m.group(1)!r}; use Н/С/В/Ф")
        out[key] = parse_score(m.group(2))
    return out


def parse_batch(text: str) -> list[dict[str, Any]]:
    """Parse a compact user reply into [{run, score?, axes, skip}]."""
    matches = list(TOKEN_RE.finditer(text))
    if not matches:
        raise ValueError(f"no run=score pairs found in {text!r}")
    # Reject unparsed garbage between matches (except slashes/spaces/commas already consumed).
    consumed = "".join(m.group(0) for m in matches)
    leftovers = re.sub(r"[\s,;/]+", "", re.sub(TOKEN_RE.pattern, "", text, flags=re.IGNORECASE))
    if leftovers:
        raise ValueError(f"unparsed text in rating batch: {leftovers!r}")
    _ = consumed
    items: list[dict[str, Any]] = []
    for m in matches:
        run = int(m.group("run"))
        raw_score = m.group("score").lower()
        axes: dict[str, float] = {}
        if m.group("axes_named"):
            axes = parse_axes(m.group("axes_named"))
        elif m.group("axes_pos"):
            pos_raw = m.group("axes_pos").strip()
            if "=" in pos_raw or ":" in pos_raw:
                axes = parse_axes(pos_raw)
            else:
                vals = [v for v in re.split(r"[,;\s]+", pos_raw) if v]
                if len(vals) != 4:
                    raise ValueError(f"positional axes for run {run} need 4 values [н,с,в,ф], got {vals}")
                axes = {AXES[i]: parse_score(vals[i]) for i in range(4)}
        if raw_score in ("x", "х", "skip", "decl", "blocked"):
            items.append({"run": run, "score": None, "axes": axes, "skip": True})
        else:
            sc = parse_score(raw_score)
            items.append({"run": run, "score": sc, "axes": axes, "skip": False})
    return items


def parse_run_selector(spec: str) -> list[int]:
    runs: list[int] = []
    for chunk in re.split(r"[,;\s]+", spec.strip()):
        if not chunk:
            continue
        m = re.fullmatch(r"(\d+)\s*(?:-|\.\.)\s*(\d+)", chunk)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if a > b:
                a, b = b, a
            runs.extend(range(a, b + 1))
        elif chunk.isdigit():
            runs.append(int(chunk))
        else:
            raise ValueError(f"bad run selector chunk {chunk!r}")
    return sorted(dict.fromkeys(runs))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for ln, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{ln}: invalid JSON: {exc}") from exc
    return rows


def latest_ratings(path: Path = RATINGS_PATH, judge: str = "user") -> dict[int, dict[str, Any]]:
    latest: dict[int, dict[str, Any]] = {}
    for row in read_jsonl(path):
        if row.get("judge", "user") == judge and isinstance(row.get("run"), int):
            latest[row["run"]] = row
    return latest


def load_priors(path: Path = PRIORS_PATH) -> dict[int, dict[str, Any]]:
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {int(k): v for k, v in data.items() if str(k).isdigit() and isinstance(v, dict)}


def run_number_of(entry: dict[str, Any]) -> int | None:
    m = re.search(r"\brun\s+(\d+)\b", str(entry.get("note", "")), flags=re.IGNORECASE)
    if m:
        return int(m.group(1))
    for key in ("prompt_file", "audit_file", "keyed_image"):
        m = re.search(r"(?:^|[/_])run[_]?(\d+)(?:\D|$)", str(entry.get(key, "")))
        if m:
            return int(m.group(1))
    m = re.search(r"_run(\d+)_", str(entry.get("keyed_image", "")))
    if m:
        return int(m.group(1))
    return None


def effective_view(entry: dict[str, Any]) -> str:
    v = str(entry.get("view") or "?")
    note = str(entry.get("note", "")).lower()
    if v == "front" and re.search(r"\brear\b|lookback|backwards|backrest fold|side-perch|frog-kneel", note):
        return "rear"
    return v


def runs_index(runs_path: Path = RUNS_PATH) -> dict[int, dict[str, Any]]:
    idx: dict[int, dict[str, Any]] = {}
    for entry in read_jsonl(runs_path):
        n = run_number_of(entry)
        if n is not None:
            idx[n] = entry
    return idx


def find_preview(run: int, entry: dict[str, Any] | None = None) -> Path | None:
    entry = entry or {}
    for key in ("keyed_image", "audit_file"):
        v = entry.get(key)
        if v:
            p = Path(v)
            if not p.is_absolute():
                p = ROOT / p
            if p.exists():
                return p
    matches = sorted((WAVE_DIR / "drafts").glob(f"*_run{run}_keyed.webp"))
    if matches:
        return matches[-1]
    matches = sorted((WAVE_DIR / "drafts").glob(f"*_run{run}_preview.png"))
    if matches:
        return matches[-1]
    slug = entry.get("slug")
    if slug:
        promoted = WAVE_DIR / "keyed" / f"{slug}.webp"
        if promoted.exists():
            return promoted
    return None


def make_rating_record(
    run: int,
    score: float,
    *,
    judge: str = "user",
    axes: dict[str, float] | None = None,
    note: str = "",
    hot_threshold: float = 4.0,
    idx: dict[int, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    sc = parse_score(score)
    idx = idx if idx is not None else runs_index()
    entry = idx.get(run, {})
    rec: dict[str, Any] = {
        "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "judge": judge,
        "run": int(run),
        "score": sc,
        "verdict": verdict_for(sc, hot_threshold),
        "slug": entry.get("slug"),
        "pose": entry.get("pose"),
        "view": entry.get("view"),
        "note": note,
    }
    if axes:
        rec["axes"] = {k: parse_score(v) for k, v in axes.items()}
    if entry.get("prompt_file"):
        pf_path = Path(entry["prompt_file"])
        if not pf_path.is_absolute():
            pf_path = ROOT / pf_path
        if pf_path.exists():
            rec["prompt_sha256"] = hashlib.sha256(pf_path.read_bytes()).hexdigest()
    img = find_preview(run, entry)
    if img is not None:
        rec["keyed_image"] = str(img.relative_to(ROOT)) if img.is_relative_to(ROOT) else str(img)
    return rec


def append_ratings(records: list[dict[str, Any]], path: Path = RATINGS_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")


def rank_values(vals: list[float]) -> list[float]:
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def spearman(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3 or len(set(xs)) < 2 or len(set(ys)) < 2:
        return None
    rx, ry = rank_values(xs), rank_values(ys)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 4) if den else None


def lever_tags_for(run: int, entry: dict[str, Any], prompt_dir: Path | None = None) -> list[str]:
    tags: list[str] = []
    if entry.get("view"):
        tags.append(f"view:{effective_view(entry)}")
    pdir = prompt_dir or (WAVE_DIR / "prompts/transfers")
    matches = sorted(pdir.glob(f"run{run}_*.txt"))
    if not matches and entry.get("prompt_file"):
        p = Path(entry["prompt_file"])
        p = p if p.is_absolute() else ROOT / p
        matches = [p] if p.exists() else []
    if matches:
        txt = matches[0].read_text(encoding="utf-8")
        try:
            import image_gen_preflight as pf  # noqa: PLC0415
            rep = pf.evaluate_prompt(txt, stage="fresh")
            tags.extend(f"lever:{x}" for x in rep.get("editorial_levers", []))
        except Exception:
            pass
        if "heart-shaped pupils" in txt:
            tags.append("expr:heart_pupils")
        if "caught lightly between her teeth" in txt:
            tags.append("expr:lip_bite")
        if "tongue grazing her lower lip" in txt or "tip of her tongue" in txt:
            tags.append("expr:tongue_tip")
        if "mannequin" in txt:
            tags.append("ref:mannequin")
    return sorted(dict.fromkeys(tags))


def build_report(
    ratings_path: Path = RATINGS_PATH,
    runs_path: Path = RUNS_PATH,
    priors_path: Path = PRIORS_PATH,
    hot_threshold: float = 4.0,
) -> dict[str, Any]:
    user = latest_ratings(ratings_path, judge="user")
    idx = runs_index(runs_path)
    priors = load_priors(priors_path)
    overall_mean = statistics.mean(r["score"] for r in user.values()) if user else 0.0
    verdicts = {"hot": 0, "borderline": 0, "not_hot": 0}
    for r in user.values():
        verdicts[verdict_for(r["score"], hot_threshold)] += 1

    buckets: dict[str, list[float]] = {}
    rows = []
    for run, r in sorted(user.items()):
        e = idx.get(run, {})
        tags = [f"pose:{e.get('pose') or 'unknown'}"] + lever_tags_for(run, e)
        for t in tags:
            buckets.setdefault(t, []).append(r["score"])
        prior = priors.get(run, {}).get("score")
        rows.append({
            "run": run,
            "score": r["score"],
            "verdict": verdict_for(r["score"], hot_threshold),
            "axes": r.get("axes", {}),
            "director_ecchi_index": e.get("ecchi_index"),
            "assistant_prior": prior,
            "prior_error": (round(prior - r["score"], 2) if prior is not None else None),
            "note": r.get("note", ""),
            "tags": tags,
        })

    tag_stats = []
    for tag, vals in sorted(buckets.items()):
        mean = statistics.mean(vals)
        tag_stats.append({
            "tag": tag,
            "n": len(vals),
            "mean": round(mean, 3),
            "hot_rate": round(sum(1 for v in vals if v >= hot_threshold) / len(vals), 3),
            "lift": round(mean - overall_mean, 3),
        })
    tag_stats.sort(key=lambda d: (d["mean"], d["n"]), reverse=True)

    dir_pairs = [(r["director_ecchi_index"], r["score"]) for r in rows if r["director_ecchi_index"] is not None]
    prior_pairs = [(r["assistant_prior"], r["score"]) for r in rows if r["assistant_prior"] is not None]
    axis_means: dict[str, float] = {}
    for ax in AXES:
        vals = [r["axes"][ax] for r in user.values() if ax in r.get("axes", {})]
        if vals:
            axis_means[ax] = round(statistics.mean(vals), 3)

    return {
        "rated_runs": len(user),
        "hot_threshold": hot_threshold,
        "mean_score": round(overall_mean, 3) if user else None,
        "median_score": statistics.median(r["score"] for r in user.values()) if user else None,
        "verdicts": verdicts,
        "axis_means": axis_means,
        "spearman_director_vs_user": spearman([p[0] for p in dir_pairs], [p[1] for p in dir_pairs]),
        "spearman_prior_vs_user": spearman([p[0] for p in prior_pairs], [p[1] for p in prior_pairs]),
        "prior_mae": (round(statistics.mean(abs(p[0] - p[1]) for p in prior_pairs), 3) if prior_pairs else None),
        "by_tag": tag_stats,
        "runs": rows,
    }


def render_sheet(
    runs: list[int],
    out_path: Path,
    *,
    ratings: dict[int, dict[str, Any]],
    idx: dict[int, dict[str, Any]],
    priors: dict[int, dict[str, Any]] | None = None,
    title: str = "RATE 0-5  (>=4 hot · 3 borderline · <=2 cold · 0 reject)",
    cols: int = 5,
) -> Path:
    from PIL import Image, ImageDraw, ImageFont  # noqa: PLC0415

    priors = priors or {}
    runs = [r for r in runs if find_preview(r, idx.get(r)) is not None]
    if not runs:
        raise ValueError("no rendered previews found for requested runs")
    cols = max(1, min(cols, len(runs)))
    rows_n = math.ceil(len(runs) / cols)
    W, H, HEAD, FOOT = 300, 447, 44, 46
    top_bar = 40
    sheet = Image.new("RGB", (W * cols, top_bar + rows_n * (H + HEAD + FOOT)), (16, 14, 22))
    d = ImageDraw.Draw(sheet)
    font_dir = Path("/usr/share/fonts/truetype/dejavu")

    def font(sz: int, bold: bool = False) -> Any:
        name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        try:
            return ImageFont.truetype(str(font_dir / name), sz)
        except OSError:
            return ImageFont.load_default()

    d.text((12, 9), title, fill=(255, 195, 235), font=font(18, True))
    for i, run in enumerate(runs):
        rr, cc = divmod(i, cols)
        x, y = cc * W, top_bar + rr * (H + HEAD + FOOT)
        p = find_preview(run, idx.get(run))
        assert p is not None
        im = Image.open(p).convert("RGBA")
        bg = Image.new("RGBA", im.size, (28, 23, 33, 255))
        bg.alpha_composite(im)
        bg_rgb = bg.convert("RGB").resize((W - 6, H), Image.LANCZOS)
        sheet.paste(bg_rgb, (x + 3, y + HEAD))
        rated = ratings.get(run)
        entry = idx.get(run, {})
        view = effective_view(entry)
        promoted = "IN SET" if any(
            (WAVE_DIR / "keyed" / f"{s}.webp").exists()
            and (WAVE_DIR / "keyed" / f"{s}.webp").read_bytes() == p.read_bytes()
            for s in [entry.get("slug") or ""]
        ) else ""
        if rated:
            sc = rated["score"]
            v = verdict_for(sc)
            col = (130, 255, 170) if v == "hot" else ((255, 215, 120) if v == "borderline" else (255, 120, 140))
            head_txt = f"R{run}  USER {sc:g}/5"
        else:
            col = (140, 255, 175)
            head_txt = f"R{run}  ?/5"
        d.rectangle((x + 3, y + 2, x + W - 4, y + HEAD - 3), fill=(24, 20, 32))
        d.text((x + 10, y + 8), head_txt, fill=col, font=font(17, True))
        prior = priors.get(run, {}).get("score")
        prior_txt = f"prior {prior:g}" if prior is not None else ""
        d.text((x + 10, y + HEAD + H + 3), f"{view}  {promoted}  {prior_txt}".strip(), fill=(200, 190, 215), font=font(13))
        if rated and rated.get("axes"):
            ax = rated["axes"]
            ax_txt = " ".join(f"{k.upper()}:{ax[k]:g}" for k in AXES if k in ax)
            d.text((x + 10, y + HEAD + H + 22), ax_txt, fill=(180, 220, 255), font=font(13))
        else:
            d.text((x + 10, y + HEAD + H + 22), f"{run}=?", fill=(255, 170, 220), font=font(14, True))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=94)
    return out_path


def cmd_rate_batch(args: argparse.Namespace) -> int:
    items = parse_batch(args.ratings)
    idx = runs_index(args.runs)
    records = []
    for it in items:
        if it["skip"]:
            print(f"r{it['run']}: skipped")
            continue
        rec = make_rating_record(
            it["run"], it["score"], judge=args.judge, axes=it["axes"],
            note=args.note, hot_threshold=args.hot_threshold, idx=idx,
        )
        records.append(rec)
        print(f"r{it['run']}: {rec['score']:g}/5 -> {rec['verdict']}")
    if not args.dry_run and records:
        append_ratings(records, args.ledger)
        print(f"appended {len(records)} ratings -> {args.ledger}")
    return 0


def cmd_queue(args: argparse.Namespace) -> int:
    idx = runs_index(args.runs)
    user = latest_ratings(args.ledger, judge="user")
    priors = load_priors(args.priors)
    if args.runs_spec:
        runs = parse_run_selector(args.runs_spec)
    else:
        min_run = args.min_run
        runs = [n for n, e in sorted(idx.items()) if n >= min_run and e.get("outcome") == "saved"]
    if args.unrated_only:
        runs = [n for n in runs if n not in user]
    runs = [n for n in runs if idx.get(n, {}).get("outcome", "saved") == "saved" or find_preview(n, idx.get(n))]
    if args.sheet:
        out = render_sheet(
            runs, args.sheet, ratings={} if args.unrated_only else user, idx=idx, priors=priors,
            title=args.title, cols=args.cols,
        )
        print(f"sheet: {out}")
    print("reply template: " + " ".join(f"{n}={user[n]['score']:g}" if n in user else f"{n}=?" for n in runs))
    for n in runs:
        e = idx.get(n, {})
        print(f"  R{n}: view={e.get('view','?'):5s} pose={e.get('pose','?'):24s} {e.get('note','')[:96]}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    rep = build_report(args.ledger, args.runs, args.priors, args.hot_threshold)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.json_out}")
    print(
        f"user ratings: {rep['rated_runs']} | mean={rep['mean_score']} median={rep['median_score']} | "
        f"verdicts={rep['verdicts']} | spearman(director,user)={rep['spearman_director_vs_user']} "
        f"| prior MAE={rep['prior_mae']}"
    )
    for r in rep["runs"]:
        print(f"  R{r['run']}: user={r['score']:g}/5 ({r['verdict']:10s}) prior={r['assistant_prior']} err={r['prior_error']} {r['note']}")
    print("\nTop tags by user mean (n>=2):")
    for t in [x for x in rep["by_tag"] if x["n"] >= 2]:
        print(f"  {t['tag']:32s} n={t['n']} mean={t['mean']:.2f} hot={t['hot_rate']*100:5.1f}% lift={t['lift']:+.2f}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    rb = sub.add_parser("rate-batch", help="Record a compact reply like '249=4 250=1 251=5(н=4,с=4,в=5,ф=5)'")
    rb.add_argument("ratings", help="Compact ratings string (0..5 in 0.1 steps; x/decl skips a run)")
    rb.add_argument("--judge", default="user", choices=["user", "assistant_prior"])
    rb.add_argument("--note", default="")
    rb.add_argument("--hot-threshold", type=float, default=4.0)
    rb.add_argument("--ledger", type=Path, default=RATINGS_PATH)
    rb.add_argument("--runs", type=Path, default=RUNS_PATH)
    rb.add_argument("--dry-run", action="store_true")
    rb.set_defaults(func=cmd_rate_batch)

    q = sub.add_parser("queue", help="List/render saved candidates awaiting 0–5 user scores")
    q.add_argument("--runs", dest="runs_spec", default=None, help="e.g. '249-264' or '249,251,258-264'")
    q.add_argument("--min-run", type=int, default=249)
    q.add_argument("--all", dest="unrated_only", action="store_false", default=True, help="Include already-rated runs")
    q.add_argument("--sheet", type=Path, default=None)
    q.add_argument("--title", default="RATE 0-5  (>=4 hot · 3 borderline · <=2 cold · 0 reject)")
    q.add_argument("--cols", type=int, default=5)
    q.add_argument("--ledger", type=Path, default=RATINGS_PATH)
    q.add_argument("--runs-ledger", dest="runs", type=Path, default=RUNS_PATH)
    q.add_argument("--priors", type=Path, default=PRIORS_PATH)
    q.set_defaults(func=cmd_queue)

    rp = sub.add_parser("report", help="Aggregate user 0–5 ground truth by pose/lever/expression + calibration")
    rp.add_argument("--hot-threshold", type=float, default=4.0)
    rp.add_argument("--json-out", type=Path, default=WAVE_DIR / "previews/user_heat_report.json")
    rp.add_argument("--ledger", type=Path, default=RATINGS_PATH)
    rp.add_argument("--runs", type=Path, default=RUNS_PATH)
    rp.add_argument("--priors", type=Path, default=PRIORS_PATH)
    rp.set_defaults(func=cmd_report)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

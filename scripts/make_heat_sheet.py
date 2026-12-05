#!/usr/bin/env python3
"""Contact sheet for an ecchi_director wave (accepted plates + clipped drafts + pending slots).

Usage:
    PYTHONPATH=.qa-out/pylib:scripts python3 scripts/make_heat_sheet.py \
        --deliverables deliverables/ecchi-heat-v44 \
        --ledger scripts/ecchi_runs.jsonl \
        --out deliverables/ecchi-heat-v44/sheet_v44.png

Reads `prompts/plan.json` for the 10-plate roster, `audits.json` (optional sidecar mapping
slug -> audit dict) or per-slug keyed audits when present, and latest ledger outcome per slug.
Left half of each card shows raw chroma (or layout mannequin when not yet rendered); right half
shows BFS-keyed RGBA over a dark checker so leftover green or fringe screams immediately.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

MAGENTA_CHECK_A = (56, 52, 66)
MAGENTA_CHECK_B = (36, 33, 44)


def _font(sz: int, bold: bool = False) -> ImageFont.ImageFont:
    cands = (
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf")
        if bold
        else ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf")
    )
    for cand in cands:
        if Path(cand).exists():
            return ImageFont.truetype(cand, sz)
    return ImageFont.load_default()


def _latest_runs(ledger: Path) -> tuple[int, int, dict[str, dict[str, Any]]]:
    runs = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
    saved = sum(1 for r in runs if r.get("outcome") == "saved")
    by_slug: dict[str, dict[str, Any]] = {}
    for idx, r in enumerate(runs, start=1):
        slug = r.get("plate_slug") or r.get("slug")
        if slug:
            rec = dict(r)
            m = re.match(r"run\s+(\d+)\b", str(r.get("note", "")))
            rec["_run_no"] = int(m.group(1)) if m else idx
            rec["_run_label"] = f"run {m.group(1)}" if m else f"entry #{idx}"
            by_slug[slug] = rec
    return len(runs), saved, by_slug


def _find_image(root: Path, sub: str, slug: str) -> Path | None:
    folder = root / sub
    for ext in (".png", ".webp", ".jpg"):
        p = folder / f"{slug}{ext}"
        if p.exists():
            return p
    return None


def build_sheet(deliverables: Path, ledger: Path, out: Path, audits: Path | None = None) -> Path:
    plan = json.loads((deliverables / "prompts/plan.json").read_text(encoding="utf-8"))
    total_runs, total_saved, by_slug = _latest_runs(ledger)
    audit_map: dict[str, Any] = {}
    if audits and audits.exists():
        audit_map = json.loads(audits.read_text(encoding="utf-8"))

    checker = Image.new("RGB", (10, 10))
    cd = ImageDraw.Draw(checker)
    cd.rectangle([0, 0, 4, 4], fill=MAGENTA_CHECK_A)
    cd.rectangle([5, 5, 9, 9], fill=MAGENTA_CHECK_A)
    cd.rectangle([0, 5, 4, 9], fill=MAGENTA_CHECK_B)
    cd.rectangle([5, 0, 9, 4], fill=MAGENTA_CHECK_B)

    def draw_wrapped(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, fnt: Any, fill: Any, max_w: int, line_h: int) -> int:
        cur = ""
        for w in text.split():
            t = (cur + " " + w).strip()
            if cur and draw.textlength(t, font=fnt) > max_w:
                draw.text((x, y), cur, fill=fill, font=fnt)
                y += line_h
                cur = w
            else:
                cur = t
        if cur:
            draw.text((x, y), cur, fill=fill, font=fnt)
            y += line_h
        return y

    CW, IH, TXT, GAP, COLS = 310, 330, 128, 18, 5
    plates = plan["plates"]
    rows = (len(plates) + COLS - 1) // COLS
    W = 40 + CW * COLS + GAP * (COLS - 1)
    H = 92 + rows * (IH + TXT + GAP) + 12
    sheet = Image.new("RGB", (W, H), (16, 14, 22))
    draw = ImageDraw.Draw(sheet)
    ver = plan.get("version") or plan.get("director_version", "?")
    draw.text(
        (22, 14),
        f"ECCHI DIRECTOR {ver} · HEAT DECADE {deliverables.name} · ledger {total_saved}/{total_runs} saved ({total_saved / max(1, total_runs) * 100:.1f}%)",
        fill=(245, 235, 255), font=_font(20, True),
    )
    draw.text(
        (22, 44),
        "Card left: raw #00FF00 render (or graphite layout mannequin if pending) · Card right: keyed RGBA on checker · Green = keeper, amber = clipped draft, violet = queued",
        fill=(185, 175, 205), font=_font(12),
    )

    for i, p in enumerate(plates):
        slug = p["slug"]
        col, row = i % COLS, i // COLS
        x0 = 20 + col * (CW + GAP)
        y0 = 84 + row * (IH + TXT + GAP)
        run = by_slug.get(slug)
        raw_p = _find_image(deliverables, "raw", slug)
        key_p = _find_image(deliverables, "keyed", slug)
        if not key_p and (deliverables / "drafts").exists():
            for cand in sorted((deliverables / "drafts").glob(f"{slug.split('_')[0]}_{slug.split('_')[1]}_*keyed.webp")):
                key_p = cand
            for cand in sorted((deliverables / "drafts").glob(f"{slug.split('_')[0]}_{slug.split('_')[1]}_*raw.png")):
                if not raw_p:
                    raw_p = cand

        aud = audit_map.get(slug, {}) if isinstance(audit_map, dict) else {}
        clipped = bool(run and run.get("crop_clipped")) or bool(aud.get("side_edge_clipped")) or (
            "top_margin_px" in aud and aud.get("top_margin_px", 0) < 4
        )
        if raw_p and key_p:
            if clipped:
                border = (238, 172, 75)
                tag = f"DRAFT · {run.get('_run_label', '?') if run else '?'} clipped (reshoot w/ layout)"
            else:
                border = (95, 225, 145)
                tag = f"KEEPER · {run.get('_run_label', '?') if run else '?'} saved · pinup_usable"
            left_img_path, right_img_path = raw_p, key_p
        elif run and run.get("outcome") == "saved" and run.get("image"):
            border = (238, 172, 75)
            tag = f"DRAFT · run {run['_run_no']} saved · crop_clipped"
            left_img_path = Path(run["image"])
            right_img_path = Path(run.get("keyed_image") or run["image"])
        else:
            border = (150, 120, 235)
            n_att = sum(1 for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip() and (json.loads(line).get("plate_slug") or json.loads(line).get("slug")) == slug and json.loads(line).get("outcome") == "input_declined")
            tag = f"QUEUED {ver} · {n_att} prior decline{'s' if n_att != 1 else ''}"
            lay = next((Path(r) for r in p.get("references", []) if "_layout.png" in r), None)
            left_img_path = lay
            right_img_path = None

        canvas = Image.new("RGB", (CW, IH), (24, 20, 30))
        rw = CW - 8 if right_img_path is None else int(CW * 0.585)
        if left_img_path and left_img_path.exists():
            raw = Image.open(left_img_path).convert("RGB")
            rh = min(IH - 8, int(rw * raw.height / max(1, raw.width)))
            rw2 = int(rh * raw.width / max(1, raw.height))
            canvas.paste(raw.resize((rw2, rh), Image.LANCZOS), ((rw - rw2) // 2 + 2, (IH - rh) // 2))
        if right_img_path and right_img_path.exists():
            key = Image.open(right_img_path).convert("RGBA")
            kw = CW - rw - 8
            kh = min(IH - 8, int(kw * key.height / max(1, key.width)))
            kw = int(kh * key.width / max(1, key.height))
            bg = Image.new("RGB", (kw, kh))
            for yy in range(0, kh, 10):
                for xx in range(0, kw, 10):
                    bg.paste(checker, (xx, yy))
            kt = key.resize((kw, kh), Image.LANCZOS)
            bg.paste(kt, (0, 0), kt)
            canvas.paste(bg, (rw + 5, (IH - kh) // 2))

        sheet.paste(canvas, (x0, y0))
        draw.rectangle([x0 - 1, y0 - 1, x0 + CW, y0 + IH], outline=border, width=2)
        ty = y0 + IH + 6
        title = f"#{i + 1} {slug[:28]}"
        ty = draw_wrapped(draw, x0, ty, title, _font(13, True), (255, 240, 255), CW - 2, 16)
        ty = draw_wrapped(draw, x0, ty, tag, _font(11, True), border, CW - 2, 14)
        load_val = p["moderation_load"]
        load_num = load_val[0] if isinstance(load_val, (list, tuple)) else load_val
        metrics = f"heat {p['heat_index']:.1f} | load {load_num}/{p['moderation_budget']} | save {p['expected_save_prob'] * 100:.1f}%"
        ty = draw_wrapped(draw, x0, ty + 2, metrics, _font(11), (218, 208, 232), CW - 2, 14)
        mods = ", ".join(m.replace("_", " ") for m in p.get("selected_modules", [])[:3])
        ty = draw_wrapped(draw, x0, ty + 2, mods, _font(10), (178, 170, 192), CW - 2, 13)
        if aud:
            a_line = f"top {aud.get('top_margin_px', '?')}px | green {aud.get('leftover_green_in_subject_ratio', 0):.3f} | side_clip {aud.get('side_edge_clipped', '?')}"
            draw_wrapped(draw, x0, ty + 2, a_line, _font(10), (160, 152, 176), CW - 2, 13)

    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--deliverables", type=Path, required=True)
    ap.add_argument("--ledger", type=Path, default=Path("scripts/ecchi_runs.jsonl"))
    ap.add_argument("--audits", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    out = build_sheet(args.deliverables, args.ledger, args.out, args.audits)
    print(f"saved {out}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Raw-RGB cutout QA BEFORE keying (pure numpy + PIL + mask_components; no scipy/cv2).

Why `qa_sheets.metrics()` was not enough (W9-W16 audit):
  - it inspected only an 8px border ring, so r690 passed `g=0.975` while ~35% of the
    interior was a white studio wall; r741 / r758 also leaked white interiors;
  - `subject_fraction` counted dark-green shadow spill as subject;
  - M-knees clones kept `right_margin ~0.1%` (armrest bleed) and `bottom_touch=152-154px`
    (bottom-cut column without disc) or `325-648px` (cropped feet);
  - border metrics are blind to extra hands/shoes, casters/thrones, dropped hosiery and
    pearly molded chest cups.

Honest split of responsibility (probes `.qa-out/raw_qa_calibration_probe.json`; W14-W16 report
`drafts/day12_wild_leopard/qa/w14_w16_raw_qa_calibration.json`):
  HARD BLOCKS (deterministic pixel facts):
    key_border_fail           soft-green 8px border < 0.90 (normal saves 0.921..1.000; r707=0.023, r741=0.000)
    interior_white_leak       largest interior pale component > 1.0% OR total interior pale > 4.0%
                              (normal saves <=0.10% / <=0.20%; r690=23.0%, r758=13.2%, r707=29.5%, r741=32.0%)
    bottom_edge_crop          non-green pixels in bottom 2 rows (>0); whole-frame saves = 0, cut posts/feet = 152..1696
    side_edge_crop            non-green pixels in left/right 2 columns (>0; catches x=W armrest bleed)
    mknees_attractor_clone    normalized upper-silhouette IoU >= 0.885 vs M-knees anchor when --pose-break
                              (M-knees saves 0.886..0.926; non-M-knees escapes 0.707..0.856)
  WARNINGS (tightness / anomaly triage, never fabricated certainty):
    tight_frame_margins       any side below target (default top/bot 8%, left/right 6%) without border contact
    hardware_bottom_graze     lowest large dark mass reaches y >= 0.992 without touching the border
    lower_dark_island_suspect >=4 separated low dark masses or an extreme-corner low blob (3rd shoe / caster prong)
    raw_orphan_limb           siren_post_qc front outer-lower skin island on raw green-derived alpha
    semantic_eye_check        ALWAYS listed: hand/limb count, hosiery & paw tattoo, V-fold, pearl/underbust chest,
                              heart pupils & hair tips. We tested skin-median R-B (r729 69->69 vs r779 60->60,
                              r759 57->86) and rejected it as a fake "pearl detector": macro speculars + lineart
                              loss need vision inspection, so `--strip` renders full | chest+hands | feet+disc.

Usage:
  python3 scripts/cutout_raw_qa.py plate RAW.png --s0 S0.png [--pose-break] [--view front|rear|auto] [--strip out.jpg]
  python3 scripts/cutout_raw_qa.py wave "deliverables/ecchi-siren-v46/heat_lab/run77*.png" \
      --s0 S0.png --pose-break --json-out .qa-out/wave16_raw_qa.json --strip-dir .qa-out/qc_strips
"""
from __future__ import annotations

import argparse
import glob
import json
import re
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

import siren_post_qc as spq
from mask_components import connected_components

ROOT = Path(__file__).resolve().parents[1]


def soft_green_mask(arr: np.ndarray) -> np.ndarray:
    r = arr[..., 0].astype(np.int16)
    g = arr[..., 1].astype(np.int16)
    b = arr[..., 2].astype(np.int16)
    return (g > 145) & ((g - r) > 55) & ((g - b) > 55)


def raw_upper_mask(fg: np.ndarray, upper_frac: float = 0.68, size: int = 128) -> np.ndarray:
    ys, xs = np.nonzero(fg)
    if not len(ys):
        return np.zeros((size, size), dtype=bool)
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    cut = y0 + max(1, int((y1 - y0) * upper_frac))
    crop = fg[y0:cut, x0 : x1 + 1].astype(np.uint8) * 255
    return np.array(Image.fromarray(crop).resize((size, size), Image.Resampling.BILINEAR)) > 96


def _run_id(path: Path) -> int | None:
    m = re.search(r"run(\d+)", path.name)
    return int(m.group(1)) if m else None


def audit_raw(
    image_path: Path,
    *,
    s0_path: Path | None = None,
    pose_break: bool = False,
    view: str = "auto",
    min_top_bot: float = 0.08,
    min_side: float = 0.06,
    mknees_iou: float = 0.885,
    strip_path: Path | None = None,
) -> dict[str, Any]:
    arr = np.array(Image.open(image_path).convert("RGB"))
    h, w = arr.shape[:2]
    r = arr[..., 0].astype(np.float32)
    g = arr[..., 1].astype(np.float32)
    b = arr[..., 2].astype(np.float32)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    green = soft_green_mask(arr)
    fg = ~green
    issues: list[dict[str, str]] = []

    def add(rid: str, sev: str, msg: str, fix: str) -> None:
        issues.append({"rule_id": rid, "severity": sev, "message": msg, "fix": fix})

    ring = np.zeros((h, w), dtype=bool)
    ring[:8, :] = True
    ring[-8:, :] = True
    ring[:, :8] = True
    ring[:, -8:] = True
    border_green = float(green[ring].mean())
    if border_green < 0.90:
        add("key_border_fail", "block", f"Soft-green 8px border = {border_green:.3f} (< 0.90).", "Regenerate with seamless flat #00FF00 edge-to-edge; never key a studio wall.")

    ri, gi, bi = arr[..., 0].astype(np.int16), arr[..., 1].astype(np.int16), arr[..., 2].astype(np.int16)
    dark_fg = fg & (lum < 115)
    spill = dark_fg & ((gi - ri) > 18) & ((gi - bi) > 14)
    spill_of_dark = float(spill.sum() / max(1, int(dark_fg.sum())))
    spill_total = float(spill.mean())
    # Calibrated W14-W16: normal saves 3.0-6.2% of dark px (mannequins 0%), r750/r777 11.9-13.7%, r779 33.1%.
    if spill_of_dark > 0.20 or spill_total > 0.08:
        add("chroma_spill_on_black", "block", f"Green cast covers {spill_of_dark:.1%} of dark foreground ({spill_total:.1%} of canvas); black chair/shoes turned green (r779=33.1%).", "Keep neutral charcoal-black chair & opaque-black platforms; key color lives strictly behind silhouettes.")
    elif spill_of_dark > 0.10:
        add("chroma_spill_suspect", "warn", f"Green cast on {spill_of_dark:.1%} of dark foreground (normal 3-6%).", "Check chair mesh/cushion & platform blacks on QC strip.")

    pale = fg & (r > 218) & (g > 218) & (b > 218)
    pale[:10, :] = False
    pale[-10:, :] = False
    pale[:, :10] = False
    pale[:, -10:] = False
    pcomps = connected_components(pale, connectivity=8)
    big_pale = max((c.area for c in pcomps), default=0) / float(h * w)
    pale_total = float(pale.mean())
    if big_pale > 0.010 or pale_total > 0.040:
        add(
            "interior_white_leak",
            "block",
            f"Interior pale/white region: total={pale_total:.3f}, largest_component={big_pale:.3f} (normal <=0.010 / <=0.002).",
            "Enclosed studio walls survive border-only QA; require #00FF00 behind backrest mesh, between arms/legs and under the disc.",
        )

    ys, xs = np.nonzero(fg)
    if len(ys):
        y0, y1, x0, x1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    else:
        y0 = y1 = x0 = x1 = 0
    margins = {
        "top": round(y0 / h, 4),
        "bottom": round((h - 1 - y1) / h, 4),
        "left": round(x0 / w, 4),
        "right": round((w - 1 - x1) / w, 4),
    }
    touches = {
        "bottom_touch_px": int(fg[-2:, :].sum()),
        "top_touch_px": int(fg[:2, :].sum()),
        "left_touch_px": int(fg[:, :2].sum()),
        "right_touch_px": int(fg[:, -2:].sum()),
    }
    if touches["bottom_touch_px"] > 0:
        add("bottom_edge_crop", "block", f"{touches['bottom_touch_px']} non-green px touch bottom rows (column/disc or heel cropped).", "Fit whole heels + whole round disc above >=8% green floor margin (two-pass mannequin camera).")
    if touches["top_touch_px"] > 0:
        add("top_edge_crop", "block", f"{touches['top_touch_px']} non-green px touch top rows.", "Leave twin-tail headroom above crown.")
    if touches["left_touch_px"] > 0 or touches["right_touch_px"] > 0:
        add("side_edge_crop", "block", f"Side border contact L={touches['left_touch_px']}px R={touches['right_touch_px']}px (Image-1 armrest-at-edge prior).", "Keep BOTH T-armrests, hands and heels inside >=6% side green.")
    tight = [
        f"{k}={margins[k]:.1%}"
        for k, lim in (("top", min_top_bot), ("bottom", min_top_bot), ("left", min_side), ("right", min_side))
        if margins[k] < lim and touches[f"{k}_touch_px"] == 0
    ]
    if tight:
        add("tight_frame_margins", "warn", f"Below target margins: {', '.join(tight)} (target >= {min_top_bot:.0%} top/bot, >= {min_side:.0%} sides).", "Scale group to ~68-76% height with single-column whole-disc mannequin.")

    iou_s0: float | None = None
    same_file = False
    if s0_path is not None and s0_path.exists():
        same_file = image_path.resolve() == s0_path.resolve()
        s0_arr = np.array(Image.open(s0_path).convert("RGB"))
        iou_s0 = round(spq.mask_iou(raw_upper_mask(fg), raw_upper_mask(~soft_green_mask(s0_arr))), 4)
        if not same_file and iou_s0 >= mknees_iou:
            sev = "block" if pose_break else "warn"
            add("mknees_attractor_clone", sev, f"Upper-silhouette IoU vs s0 = {iou_s0:.3f} (>= {mknees_iou}); seated M-knees attractor band is 0.886-0.926.", "Use derived identity crop + costume-only s0 role + standing whole-disc mannequin with POSE & CAMERA first.")

    # Low dark structure: whole disc / two platforms vs grazes, extra corner shoes or caster prongs.
    y_low = int(h * 0.80)
    dark_low = fg[y_low:, :] & (lum[y_low:, :] < 75)
    dcomps = [c for c in connected_components(dark_low, connectivity=8) if c.area >= 1200]
    low_blobs = [
        {
            "area_px": c.area,
            "cx": round(c.cx / w, 3),
            "y1": round((y_low + c.y + c.h) / h, 4),
            "w_over_h": round(c.w / max(1, c.h), 2),
        }
        for c in dcomps
    ]
    max_dark_y1 = max((d["y1"] for d in low_blobs if d["area_px"] >= 8000), default=0.0)
    if max_dark_y1 >= 0.992 and touches["bottom_touch_px"] == 0:
        add("hardware_bottom_graze", "warn", f"Largest low dark mass reaches y={max_dark_y1:.3f} (within 1% of bottom edge).", "Keep disc rim and stiletto tips clearly above green floor margin.")
    low_feet_zone = [d for d in low_blobs if d["y1"] >= 0.90 and d["area_px"] < 60000]
    corner_blob = [d for d in low_feet_zone if d["cx"] <= 0.12 or d["cx"] >= 0.88]
    if len(low_feet_zone) >= 4 or corner_blob:
        add(
            "lower_dark_island_suspect",
            "warn",
            f"{len(low_feet_zone)} separated low dark masses (corner={corner_blob}); check 3rd shoe / caster prongs / throne base.",
            "Inspect lower crop on the QC strip: exactly TWO shoes + ONE central column + ONE fixed round disc.",
        )

    # Reuse keyed orphan-limb logic on green-derived alpha (front view; raw auto defaults to front).
    eff_view = "front" if view == "auto" else view
    orphan: dict[str, Any] | None = None
    if eff_view == "front":
        pseudo = np.dstack([arr, (fg.astype(np.uint8) * 255)])
        try:
            _, _, skin_comps = spq.skin_components(pseudo)
            outer = [
                c for c in skin_comps
                if c["area_px"] >= 1500 and c["cy"] >= 0.80 and (c["cx"] <= 0.23 or c["cx"] >= 0.77)
            ]
            orphans = [c for c in outer if c["y1"] >= 0.93]
            seat_hands = [c for c in outer if c["y1"] < 0.93]
            orphan = {"outer_lower_skin_islands": orphans, "seat_height_outer_islands": seat_hands}
            if orphans:
                add("raw_orphan_limb", "warn", f"{len(orphans)} outer-lower skin island(s) below y=0.93: {orphans[:2]}", "Inspect full plate + lower crop for an extra hand/leg/foot (r237 / r768 / r779).")
            elif seat_hands:
                add("low_outer_hand_check", "warn", f"{len(seat_hands)} outer skin island(s) at seat/armrest height; verify braced hand vs stray limb.", "Confirm exact 2 hands on upper/lower crops.")
        except Exception as exc:  # pragma: no cover - defensive, pixel gate must never crash a wave
            orphan = {"error": str(exc)}

    add(
        "semantic_eye_check",
        "info",
        "Pixels do NOT prove: exact 2 hands/2 shoes, hosiery continuity, outer-left paw tattoo, zero V-fold, direct warm chest vs pearl/underbust arc, open heart pupils & jet-black tips.",
        "Read the QC strip (full | chest+hands | legs/shoes/disc) via read_file before presenting; user Select/0-5 remains sole approval.",
    )

    if strip_path is not None:
        render_qc_strip(image_path, arr, fg, margins, touches, iou_s0, issues, strip_path)

    blocks = [i for i in issues if i["severity"] == "block"]
    warns = [i for i in issues if i["severity"] == "warn"]
    return {
        "image": str(image_path),
        "run_id": _run_id(image_path),
        "size": [w, h],
        "passed": not blocks,
        "block_count": len(blocks),
        "warn_count": len(warns),
        "metrics": {
            "border_soft_green": round(border_green, 4),
            "dark_green_spill_frac": round(spill_of_dark, 4),
            "canvas_green_spill_frac": round(spill_total, 4),
            "interior_pale_total": round(pale_total, 4),
            "interior_pale_largest": round(big_pale, 4),
            "margins": margins,
            **touches,
            "upper_iou_vs_s0": iou_s0,
            "low_dark_blobs": low_blobs[:6],
        },
        "orphan_check": orphan,
        "issues": issues,
        "strip": str(strip_path) if strip_path else None,
    }


def render_qc_strip(
    image_path: Path,
    arr: np.ndarray,
    fg: np.ndarray,
    margins: dict[str, float],
    touches: dict[str, int],
    iou_s0: float | None,
    issues: list[dict[str, str]],
    out_path: Path,
) -> Path:
    """One-image vision-QA aid: full frame + bbox | upper chest/hands | lower shoes/disc."""
    h, w = arr.shape[:2]
    im = Image.fromarray(arr)
    overlay = im.copy()
    d = ImageDraw.Draw(overlay)
    x0 = int(round(margins["left"] * w))
    x1 = w - 1 - int(round(margins["right"] * w))
    y0 = int(round(margins["top"] * h))
    y1 = h - 1 - int(round(margins["bottom"] * h))
    col = (255, 60, 60) if any(touches[k] > 0 for k in touches) else (255, 230, 0)
    d.rectangle([x0, y0, x1, y1], outline=col, width=4)
    # Target margin guides (8% top/bot, 6% sides)
    d.rectangle([int(w * 0.06), int(h * 0.08), int(w * 0.94), int(h * 0.92)], outline=(0, 180, 255), width=2)

    bh = max(1, y1 - y0)
    upper = im.crop((max(0, x0 - 14), max(0, y0), min(w, x1 + 14), min(h, y0 + int(bh * 0.64))))
    lower = im.crop((max(0, x0 - 14), max(0, y0 + int(bh * 0.44)), min(w, x1 + 14), min(h, y1 + 14)))

    boxes = [(400, 800), (530, 800), (530, 800)]
    labels = ["1 FULL + bbox (yellow=ok / red=edge)", "2 FACE / CHEST / HANDS / BOLERO", "3 HIPS / HOSIERY / SHOES / DISC"]
    panels = []
    for src, (bw, bh_px), lab in zip((overlay, upper, lower), boxes, labels):
        slot = Image.new("RGB", (bw, bh_px + 22), (14, 16, 20))
        k = min(bw / max(1, src.width), bh_px / max(1, src.height))
        rs = src.resize((max(1, int(src.width * k)), max(1, int(src.height * k))), Image.Resampling.LANCZOS)
        slot.paste(rs, ((bw - rs.width) // 2, 22 + (bh_px - rs.height) // 2))
        ImageDraw.Draw(slot).text((8, 5), lab, fill=(210, 220, 235))
        panels.append(slot)
    head_h = 92
    total_w = sum(p.width for p in panels) + 10 * (len(panels) + 1)
    total_h = max(p.height for p in panels) + head_h + 10
    sheet = Image.new("RGB", (total_w, total_h), (18, 20, 24))
    sd = ImageDraw.Draw(sheet)
    blocks = [i["rule_id"] for i in issues if i["severity"] == "block"]
    warns = [i["rule_id"] for i in issues if i["severity"] == "warn"]
    verdict = "BLOCK: " + ",".join(blocks) if blocks else ("WARN: " + ",".join(warns) if warns else "PIXEL PASS (+ eye check)")
    sd.text((12, 8), f"{image_path.name[:110]}", fill=(240, 240, 245))
    sd.text((12, 26), verdict[:160], fill=(255, 110, 110) if blocks else (255, 220, 120) if warns else (130, 240, 150))
    sd.text(
        (12, 44),
        f"t={margins['top']:.1%} b={margins['bottom']:.1%} l={margins['left']:.1%} r={margins['right']:.1%} "
        f"bt={touches['bottom_touch_px']} L/R={touches['left_touch_px']}/{touches['right_touch_px']} IoU_s0={iou_s0}",
        fill=(190, 210, 235),
    )
    sd.text((12, 62), "EYE CHECK: 2 hands | warm chest+navel vs pearl/arc | V-fold | hosiery+paw | 2 peep-toes | 1 column+whole disc/no casters", fill=(220, 200, 160))
    x = 10
    for p in panels:
        sheet.paste(p, (x, head_h))
        x += p.width + 10
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    return out_path


def wave_report(reports: list[dict[str, Any]], *, max_cluster: int = 2, clone_iou: float = 0.92) -> dict[str, Any]:
    """Within-wave raw silhouette diversity + aggregate block/warn counts."""
    masks: dict[str, np.ndarray] = {}
    for rep in reports:
        arr = np.array(Image.open(rep["image"]).convert("RGB"))
        masks[rep["image"]] = raw_upper_mask(~soft_green_mask(arr))
    pairs: list[dict[str, Any]] = []
    keys = list(masks)
    clusters: list[list[str]] = []
    seen: set[str] = set()
    for i, a in enumerate(keys):
        for b in keys[i + 1 :]:
            v = spq.mask_iou(masks[a], masks[b])
            if v >= 0.85:
                pairs.append({"a": Path(a).name, "b": Path(b).name, "iou": round(v, 4)})
        if a in seen:
            continue
        comp = [b for b in keys if spq.mask_iou(masks[a], masks[b]) >= clone_iou]
        for c in comp:
            seen.add(c)
        if len(comp) > max_cluster:
            clusters.append([Path(c).name for c in comp])
    pairs.sort(key=lambda d: -d["iou"])
    return {
        "count": len(reports),
        "pixel_passed": sum(1 for r in reports if r["passed"]),
        "pixel_blocked": sum(1 for r in reports if not r["passed"]),
        "block_rules": sorted({i["rule_id"] for r in reports for i in r["issues"] if i["severity"] == "block"}),
        "warn_rules": sorted({i["rule_id"] for r in reports for i in r["issues"] if i["severity"] == "warn"}),
        "high_iou_pairs_ge_085": pairs[:12],
        "clone_clusters_ge_092": clusters,
        "set_diversity_passed": not clusters,
        "note": "Advisory + pixel facts only; no slot is auto-approved. User Select / 0-5 is sole ground truth.",
        "reports": reports,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plate", "wave"):
        sp = sub.add_parser(name)
        sp.add_argument("images", type=str, nargs="+" if name == "wave" else 1)
        sp.add_argument("--s0", type=Path)
        sp.add_argument("--pose-break", action="store_true")
        sp.add_argument("--view", choices=["front", "rear", "auto"], default="auto")
        sp.add_argument("--json-out", type=Path)
        sp.add_argument("--strip", type=Path, help="plate mode: output QC strip jpg")
        sp.add_argument("--strip-dir", type=Path, help="wave mode: write one QC strip per image here")
    args = ap.parse_args()
    if args.cmd == "plate":
        p = Path(args.images[0])
        rep = audit_raw(p, s0_path=args.s0, pose_break=args.pose_break, view=args.view, strip_path=args.strip)
    else:
        paths: list[Path] = []
        for pat in args.images:
            hits = sorted(glob.glob(pat))
            paths.extend(Path(x) for x in hits) if hits else paths.append(Path(pat))
        reports = [
            audit_raw(
                p,
                s0_path=args.s0,
                pose_break=args.pose_break,
                view=args.view,
                strip_path=(args.strip_dir / f"{p.stem}_qc.jpg") if args.strip_dir else None,
            )
            for p in paths
        ]
        rep = wave_report(reports)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep if args.cmd == "plate" else {k: v for k, v in rep.items() if k != "reports"}, ensure_ascii=False, indent=2))
    ok = bool(rep["passed"]) if args.cmd == "plate" else rep["pixel_blocked"] == 0
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

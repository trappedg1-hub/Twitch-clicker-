"""Idempotent Wild Leopard Wave 21 closeout (tracked; survives sandbox restarts).

Reads manual per-run outcomes from:
  deliverables/ecchi-siren-v46/drafts/day12_wild_leopard/qa/wave21_outcomes.json
and incrementally:
  1. appends each not-yet-recorded W21 run (keyed by prompt_file / prompt_sha256) to scripts/ecchi_runs.jsonl
     (`input_declined` rows automatically enter leopard_compact.load_declined_pose_blocks());
  2. runs cutout_raw_qa.audit_raw (+ QC strips) for newly saved raws against offline s0=R729;
  3. refreshes qa/wave21_raw_qa.json, heat_lab/heat_lab_sheet_57.jpg and select_wave21_vs_s0.jpg
     (with USER SELECTED badges from leopard_gamedays.USER_SELECTED_SLOTS);
  4. refreshes manifest.json -> waves.wave21 without touching approved_slots / ratings / live assets.

Running twice must yield `+0` ledger rows on the second pass. User Select / 0-5 remains manual only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

import build_leopard_refs as blr
import cutout_raw_qa as crq
import leopard_gamedays as lgd
from leopard_canon import D12, PROMPT_DIR, ROOT

OUTCOMES_PATH = D12 / "qa/wave21_outcomes.json"
RAW_QA_PATH = D12 / "qa/wave21_raw_qa.json"
PREFLIGHT_PATH = D12 / "qa/wave21_gamedays_preflight_ready.json"
STRIP_DIR = D12 / "qa/strips"
LEDGER = ROOT / "scripts/ecchi_runs.jsonl"
MANIFEST = D12 / "manifest.json"
S0_PATH = D12 / "wild_leopard_day12_s0_run729.png"
SHEET_PATH = ROOT / "deliverables/ecchi-siren-v46/heat_lab/heat_lab_sheet_57.jpg"
SELECT_PATH = D12 / "select_wave21_vs_s0.jpg"


def load_outcomes(path: Path = OUTCOMES_PATH) -> dict[int, dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {int(k): v for k, v in raw.items()}


def ledger_rows() -> list[dict[str, Any]]:
    if not LEDGER.exists():
        return []
    return [json.loads(line) for line in LEDGER.read_text(encoding="utf-8").splitlines() if line.strip()]


def frame_stats(path: Path) -> dict[str, float]:
    arr = np.array(Image.open(path).convert("RGB"))
    r = arr[..., 0].astype(np.int16)
    g = arr[..., 1].astype(np.int16)
    b = arr[..., 2].astype(np.int16)
    ring = np.zeros(arr.shape[:2], dtype=bool)
    ring[:8, :] = ring[-8:, :] = True
    ring[:, :8] = ring[:, -8:] = True
    green_dom = ((g > r + 25) & (g > b + 25) & (g > 140))[ring].mean()
    white = ((r > 240) & (g > 240) & (b > 240))[ring].mean()
    subj = 1.0 - float(crq.soft_green_mask(arr).mean())
    return {"green_border": round(float(green_dom), 3), "white_border": round(float(white), 3), "subject_fraction": round(subj, 3)}


def _raw_path_for(spec: lgd.GameDaySpec) -> Path:
    return ROOT / "deliverables/ecchi-siren-v46/heat_lab" / lgd.prompt_name(spec).replace(".txt", ".png")


def _slot_for_run(rid: int) -> str | None:
    for slot, selected in lgd.USER_SELECTED_SLOTS.items():
        if selected == rid:
            return slot
    return None


def close_wave(*, sheet_number: int = 57) -> dict[str, Any]:
    outcomes = load_outcomes()
    specs = {s.run_id: s for s in lgd.ACTIVE_SPECS}
    rows = ledger_rows()
    known_files = {str(r.get("prompt_file") or "") for r in rows if r.get("prompt_file")}
    known_shas = {str(r.get("prompt_sha256")) for r in rows if r.get("prompt_sha256")}
    added = 0
    counts = {"saved": 0, "input_declined": 0, "output_blocked": 0, "transport_error": 0}
    raw_reports: list[dict[str, Any]] = []
    saved_items: list[tuple[lgd.GameDaySpec, Path, dict[str, Any], dict[str, Any]]] = []

    for rid in sorted(outcomes):
        if rid not in specs:
            raise ValueError(f"Outcome R{rid} is not in WAVE21_SPECS")
        spec = specs[rid]
        oc = outcomes[rid]
        outcome = str(oc["outcome"])
        counts[outcome] = counts.get(outcome, 0) + 1
        if rid not in lgd.SENT_FROZEN_RUN_IDS:
            raise ValueError(f"Outcome R{rid} must be SHA-frozen in leopard_gamedays BEFORE closeout")
        pfile = blr.display_path(PROMPT_DIR / lgd.prompt_name(spec))
        psha = lgd.SENT_FROZEN_SHA256[rid]
        rev = lgd.builder_rev(spec)
        if rev != str(oc.get("builder_rev", rev)):
            raise ValueError(f"R{rid} builder_rev mismatch: {oc.get('builder_rev')} vs {rev}")

        qa: dict[str, Any] = {}
        raw_path: Path | None = None
        stats: dict[str, float] = {}
        if outcome == "saved":
            raw_path = ROOT / str(oc["raw"])
            if not raw_path.exists():
                raise FileNotFoundError(raw_path)
            view = str(oc.get("view") or "front")
            if view not in ("front", "rear"):
                view = "front"
            strip = STRIP_DIR / f"run{rid}_w21_qc.jpg"
            qa = crq.audit_raw(raw_path, s0_path=S0_PATH, pose_break=True, view=view, strip_path=strip)
            qa["run_id"] = rid
            raw_reports.append(qa)
            stats = frame_stats(raw_path)
            saved_items.append((spec, raw_path, oc, qa))

        if pfile in known_files or psha in known_shas:
            continue
        m = qa.get("metrics", {}) if qa else {}
        slot = _slot_for_run(rid)
        if outcome == "saved" and raw_path is not None:
            im = Image.open(raw_path)
            iou = m.get("upper_iou_vs_s0")
            iou_s = f", IoU_s0={iou:.4f}" if isinstance(iou, (int, float)) else ""
            sel_s = f" [USER SELECTED {slot.upper()}]" if slot else ""
            note = (
                f"run {rid} (Wild Leopard W21 {spec.stage}{spec.variant} {spec.slug}; echo: {spec.game_echo}; "
                f"default canon model single call){sel_s}: SAVED, {int(oc.get('retries', 0))} retries "
                f"({im.width}x{im.height}, {raw_path.stat().st_size}B; strict g={stats['green_border']:.3f} "
                f"w={stats['white_border']:.3f} s={stats['subject_fraction']:.3f}; "
                f"raw_qa={'PASS' if qa['passed'] else 'BLOCK'}{iou_s}); {oc.get('visual_note') or oc.get('note') or ''}"
            )
            audit_file: str | None = blr.display_path(RAW_QA_PATH)
        elif outcome == "input_declined":
            note = f"run {rid} (W21 {rev}): INPUT_DECLINED; NEVER resend verbatim; added to declined pool. {oc.get('note', '')}".strip()
            audit_file = None
        else:
            note = f"run {rid} (W21 {rev}): {outcome.upper()}; {oc.get('note', '')}".strip()
            audit_file = None
        modules = [
            "day12_wild_leopard", "wave_21", f"target_{spec.stage}", spec.slug, f"w21_{rev}",
            "game_days_t1_t6_transparent_salad_d11_survey", f"game_echo_{rid}",
            "single_ref_t1_s2_readonly", "mannequins_dropped_by_user", "fullbody_s0_pixels_offline",
            "default_canon_848x1264_model_offer_options_false", "seated_streamer_game_logic",
            "user_main_nothing_under_dress", "canon_style_s0_booties_lock",
            "r729_clear_membrane_optics_restored",
            "feet_arch_five_toes_crimson_pedicure_ankle_jewelry",
        ]
        if rev == "v4":
            modules.append("v4_bare_skin_only_under_dress_no_underchest_band_no_folds")
        if rev == "v5":
            modules.extend(["v5_full_torso_anatomy_lineart_under_waterclear_film", "foot_focus_bootie_unbuckle_slipoff_held_in_frame"])
        if rev == "v6":
            modules.extend([
                "v6_open_sternum_to_hem_window_hairline_doubled_refraction_edge_sparkles_only",
                "hosiery_sole_square_to_viewer_lens_five_distinct_knit_toes_fig4_or_rear34",
            ])
        if rev == "v7":
            modules.extend([
                "v7_strict_empty_under_film_one_shallow_side_to_side_hem_arc_anti_vstring",
                "user_allowed_beyond_chair_sitting_half_risen_armrest_perch_backrest_lean_high_kneel_off_heels",
                "plantar_pads_toes_up_square_to_lens_low_right_hand_two_booties_both_leg_rosettes",
            ])
        if rev == "v8":
            modules.extend([
                f"v8_atlas_family_{spec.atlas_family}",
                "github_danbooru_wd14_implications_and_openpose3d_pose_anatomy_atlas",
                "support_triangle_hip_azimuth_shoulder_counterturn_unequal_leg_heights",
                "dorsiflexed_ankle_plantar_pads_matte_fur_one_worn_one_held_anti_day1_attractor",
            ])
        if rev == "v9":
            modules.extend([
                f"v9_atlas_family_{spec.atlas_family}",
                "v9_empirical_patch_after_r857_latex_r858_white_key_r862_mknees_loincloth",
                "skin_first_matte_satin_clear_layer_one_level_high_hem_above_both_welts_anti_apron",
                "both_hands_at_or_below_shoulder_away_from_mouth_hair_full_bleed_00ff00_plantar_up_axis",
            ])
        if slot:
            modules.append(f"user_selected_{slot}")
        rows.append({
            "audit_file": audit_file,
            "family": "heat_lab_chair",
            "framing": "game_cutout_full",
            "level": "overdrive",
            "modules": modules,
            "note": note,
            "outcome": outcome,
            "pose": f"d12_w21_{spec.slug}",
            "prompt_file": pfile,
            "prompt_sha256": psha,
            "slug": f"day12_w21_{spec.slug}",
            "view": spec.view,
        })
        known_files.add(pfile)
        known_shas.add(psha)
        added += 1

    if added:
        LEDGER.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8")

    # Include earlier saved W21 rows when rebuilding wave QA from scratch.
    if raw_reports:
        wave_qa = crq.wave_report(raw_reports)
        wave_qa["note"] = (
            "raw_qa PASS + IoU<.85 = cutout/pose-break only; s0=R729 itself blocks bottom=152/right=13 "
            "(Image-1 chair column/T-armrest behind fg_desk_t1). IoU<.885 does NOT replace visual s0-clone "
            "audit (R829 IoU=.8789 and R837 IoU=.8832 are visual s0 M-knees+cheek-hand+V-drape clones; "
            "R838 IoU=.8453 relapsed to M-knees with bootie action dropped). User Select is ground truth."
        )
        RAW_QA_PATH.parent.mkdir(parents=True, exist_ok=True)
        RAW_QA_PATH.write_text(json.dumps(wave_qa, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    _render_heat_sheet(saved_items, counts, sheet_number=sheet_number)
    _render_select_sheet(saved_items)
    unsent = [s.run_id for s in lgd.ACTIVE_SPECS if s.run_id not in outcomes]
    _update_manifest(outcomes, counts, unsent, sheet_number=sheet_number)
    return {"added": added, "ledger_total": len(rows), "counts": counts, "unsent": unsent, "saved": len(saved_items)}


def _paste_plate(canvas: Image.Image, path: Path, xy: tuple[int, int], box: tuple[int, int]) -> None:
    im = Image.open(path).convert("RGB")
    im.thumbnail(box, Image.LANCZOS)
    canvas.paste(im, (xy[0] + (box[0] - im.width) // 2, xy[1] + (box[1] - im.height) // 2))


def _render_heat_sheet(
    saved_items: list[tuple[lgd.GameDaySpec, Path, dict[str, Any], dict[str, Any]]],
    counts: dict[str, int],
    *,
    sheet_number: int,
) -> None:
    if not saved_items:
        return
    cw, ch, cap, header = 300, 450, 66, 44
    cols = min(5, len(saved_items))
    nrows = (len(saved_items) + cols - 1) // cols
    sh = Image.new("RGB", (cw * cols + 8, header + nrows * (ch + cap) + 8), (14, 14, 18))
    d = ImageDraw.Draw(sh)
    d.text((12, 6), f"WILD LEOPARD · WAVE {21} GAME-DAYS · sheet_{sheet_number} · default canon 848x1264 · offer_options:false", fill=(245, 245, 250))
    d.text((12, 24), f"outcomes: {counts} · s0=R729 locked · USER SELECTED: {lgd.USER_SELECTED_SLOTS} · key_ready:false on raws", fill=(190, 220, 190))
    for i, (spec, raw_path, oc, qa) in enumerate(saved_items):
        cx = 4 + (i % cols) * cw
        cy = header + (i // cols) * (ch + cap)
        _paste_plate(sh, raw_path, (cx + 2, cy), (cw - 6, ch - 4))
        m = qa["metrics"]
        slot = _slot_for_run(spec.run_id)
        fr = lgd.USER_FRONT_RUNNER_NOT_APPROVED.get(spec.run_id)
        badge = f" · USER {slot.upper()}" if slot else (f" · {fr.upper()} CLOSEST (unapproved)" if fr else "")
        d.text((cx + 6, cy + ch + 2), f"R{spec.run_id} {spec.stage}{spec.variant} ({lgd.builder_rev(spec)}){badge}", fill=(255, 225, 140) if slot else (255, 255, 255))
        d.text((cx + 6, cy + ch + 18), f"soft={m['border_soft_green']:.3f} IoU={m['upper_iou_vs_s0']:.3f} B{m['bottom_touch_px']} R{m['right_touch_px']}", fill=(205, 205, 215))
        short = str(oc.get("short_note") or "")[:48]
        d.text((cx + 6, cy + ch + 34), short, fill=(235, 170, 170) if not qa["passed"] else (170, 235, 170))
        d.text((cx + 6, cy + ch + 50), "raw kept · key_ready:false until user Select", fill=(150, 150, 160))
    out = ROOT / f"deliverables/ecchi-siren-v46/heat_lab/heat_lab_sheet_{sheet_number}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    sh.save(out, quality=92)


def _render_select_sheet(saved_items: list[tuple[lgd.GameDaySpec, Path, dict[str, Any], dict[str, Any]]]) -> None:
    entries: list[tuple[str, Path, str, str, bool]] = [
        ("#0 R729 · APPROVED s0", S0_PATH, "g0.975 w0.000 s0.617", "locked offline baseline", True)
    ]
    idx = 1
    for spec, raw_path, oc, qa in saved_items:
        m = qa["metrics"]
        st = frame_stats(raw_path)
        slot = _slot_for_run(spec.run_id)
        verdict = str(oc.get("disposition") or ("user_selected" if slot else "candidate"))
        ok = verdict in ("candidate", "user_selected", "front_runner_not_approved")
        title = f"#{idx} R{spec.run_id}"
        idx += 1
        sub = f"[{spec.stage}{spec.variant} {lgd.builder_rev(spec)}]"
        if slot:
            title += f" ★ USER {slot.upper()} ★"
        elif spec.run_id in lgd.USER_FRONT_RUNNER_NOT_APPROVED:
            title += f" · {lgd.USER_FRONT_RUNNER_NOT_APPROVED[spec.run_id].upper()} CLOSEST (unapproved)"
        elif not ok:
            title += " · REJECT"
        note = str(oc.get("short_note") or spec.slug)[:46]
        entries.append((
            f"{title} {sub}",
            raw_path,
            f"g{st['green_border']:.3f} w{st['white_border']:.3f} s{st['subject_fraction']:.3f} soft{m['border_soft_green']:.3f} IoU{m['upper_iou_vs_s0']:.3f}",
            note,
            ok,
        ))
    cols = min(9, len(entries))
    nrows = (len(entries) + cols - 1) // cols
    cw, ch, cap, header = 250, 375, 56, 40
    sh = Image.new("RGB", (cw * cols + 4, header + nrows * (ch + cap) + 6), (12, 12, 16))
    d = ImageDraw.Draw(sh)
    sel = ", ".join(f"{k}=R{v}" for k, v in lgd.USER_SELECTED_SLOTS.items())
    d.text((10, 5), f"WILD LEOPARD · s0 R729 vs W21 (v1-v8 saved; v9 R864-R870 queued) · USER: {sel} · R838 s2 closest (unapproved)", fill=(255, 230, 150))
    d.text((10, 21), "v8 R857 broke Day-1 pose (latex hip panel reject); R858 white key / R862 M-knees reject · v9: matte-skin clear optics + low hands · Select user only", fill=(205, 205, 215))
    for i, (title, path, metrics_s, note, ok) in enumerate(entries):
        cx = 2 + (i % cols) * cw
        cy = header + (i // cols) * (ch + cap)
        _paste_plate(sh, path, (cx + 2, cy), (cw - 6, ch - 4))
        d.rectangle((cx + 2, cy + ch, cx + cw - 2, cy + ch + cap), fill=(12, 12, 16))
        col = (255, 225, 130) if ("★" in title or i == 0) else ((235, 245, 235) if ok else (235, 140, 140))
        d.text((cx + 6, cy + ch + 3), title[:36], fill=col)
        d.text((cx + 6, cy + ch + 21), metrics_s[:42], fill=(185, 215, 185) if ok else (180, 165, 165))
        d.text((cx + 6, cy + ch + 38), note, fill=(215, 225, 215) if ok else (230, 165, 165))
    sh.save(SELECT_PATH, quality=93)


def _update_manifest(
    outcomes: dict[int, dict[str, Any]],
    counts: dict[str, int],
    unsent: list[int],
    *,
    sheet_number: int,
) -> None:
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    waves = m.setdefault("waves", {})
    w = waves.setdefault("wave21", {})
    ledger_total = len(ledger_rows())
    w.update({
        "runs_planned": [s.run_id for s in lgd.ACTIVE_SPECS],
        "runs_sent_v1_frozen": sorted(lgd.SENT_V1_SHA256),
        "runs_sent_v2_declined_frozen": sorted(lgd.SENT_V2_DECLINED_SHA256),
        "runs_sent_v3_declined_frozen": sorted(lgd.SENT_V3_DECLINED_SHA256),
        "runs_sent_v3_saved_frozen": sorted(lgd.SENT_V3_SAVED_SHA256),
        "runs_unsent_v3": [r for r in (831,) if r in unsent],
        "runs_sent_v4_declined_frozen": sorted(lgd.SENT_V4_DECLINED_SHA256),
        "runs_sent_v4_saved_frozen": sorted(lgd.SENT_V4_SAVED_SHA256),
        "runs_sent_v5_declined_frozen": sorted(lgd.SENT_V5_DECLINED_SHA256),
        "runs_sent_v5_saved_frozen": sorted(lgd.SENT_V5_SAVED_SHA256),
        "runs_sent_v6_declined_frozen": sorted(lgd.SENT_V6_DECLINED_SHA256),
        "runs_sent_v6_saved_frozen": sorted(lgd.SENT_V6_SAVED_SHA256),
        "runs_sent_v7_declined_frozen": sorted(lgd.SENT_V7_DECLINED_SHA256),
        "runs_sent_v7_saved_frozen": sorted(lgd.SENT_V7_SAVED_SHA256),
        "runs_sent_v7_blocked_frozen": sorted(lgd.SENT_V7_BLOCKED_SHA256),
        "runs_sent_v8_declined_frozen": sorted(lgd.SENT_V8_DECLINED_SHA256),
        "runs_sent_v8_saved_frozen": sorted(lgd.SENT_V8_SAVED_SHA256),
        "runs_sent_v8_blocked_frozen": sorted(lgd.SENT_V8_BLOCKED_SHA256),
        "runs_sent_v8_transport_error_frozen": sorted(lgd.SENT_V8_TRANSPORT_SHA256),
        "runs_sent_v9_declined_frozen": sorted(lgd.SENT_V9_DECLINED_SHA256),
        "runs_sent_v9_saved_frozen": sorted(lgd.SENT_V9_SAVED_SHA256),
        "runs_sent_v9_blocked_frozen": sorted(lgd.SENT_V9_BLOCKED_SHA256),
        "runs_sent_v9_transport_error_frozen": sorted(lgd.SENT_V9_TRANSPORT_SHA256),
        "runs_retired_pre_send": list(lgd.RETIRED_PRE_SEND_RUN_IDS),
        "runs_unsent": unsent,
        "unsent_queue": unsent,
        "runs_attempted": sorted(outcomes),
        "user_selected_slots": lgd.USER_SELECTED_SLOTS,
        "front_runners_not_approved": {
            lgd.USER_FRONT_RUNNER_NOT_APPROVED[rid]: {
                "run": rid, "approved": False, "quote": lgd.LATEST_USER_QUOTE_V6,
            }
            for rid in sorted(lgd.USER_FRONT_RUNNER_NOT_APPROVED)
        },
        "latest_user_quote_v6": lgd.LATEST_USER_QUOTE_V6,
        "latest_user_quote_v7": lgd.LATEST_USER_QUOTE_V7,
        "latest_user_quote_v8": lgd.LATEST_USER_QUOTE_V8,
        "latest_user_quote_v8_atlas": lgd.LATEST_USER_QUOTE_V8_ATLAS,
        "off_chair_poses_allowed": lgd.OFF_CHAIR_POSES_ALLOWED,
        "pose_atlas": {
            "md": blr.display_path(D12 / "pose_atlas/ATLAS.md"),
            "json": blr.display_path(D12 / "pose_atlas/pose_atlas.json"),
            "boards": [
                blr.display_path(D12 / "pose_atlas/board_live_game_t1_t6_transparent.jpg"),
                blr.display_path(D12 / "pose_atlas/board_3d_skeleton_farthest_point.jpg"),
            ],
            "v8_zoom": blr.display_path(D12 / "qa/wave21_v8_zoom_857_858_862.jpg"),
            "run_families": {s.run_id: s.atlas_family for s in lgd.ACTIVE_SPECS if s.atlas_family},
            "v8_summary": {
                "saved_all_rejected": [857, 858, 862],
                "input_declined_pool_72_to_75": [859, 860, 861],
                "transport_error_not_pool": [863],
                "key_pose_break": "R857 F01 side-3/4 hip-perch broke Day-1 silhouette (IoU=.8320, both hands low, exact 2 booties); rejected for milky-latex chest + long glossy hip skirt + white-cord straps + front-angled sole",
            },
            "v9_queue": {
                "runs": [s.run_id for s in lgd.ACTIVE_SPECS if lgd.builder_rev(s) == "v9" and s.run_id in unsent],
                "locks": "skin-first matte-satin clear layer; ONE level high hem immediately above BOTH brown welts (anti-apron/loincloth/hip-skirt); BOTH hands <= shoulder height away from mouth/hair; full-bleed #00FF00 in TASK; camera slightly up along dorsiflexed plantar surface; calm supported-stretch lexicon; neg=0",
            },
        },
        "user_slot_quotes": lgd.USER_SLOT_QUOTES,
        "target_stages": {st: [s.run_id for s in lgd.ACTIVE_SPECS if s.stage == st] for st in ("s1", "s2", "s3", "s4", "s5")},
        "status": f"in_progress_{counts.get('saved', 0)}_saved_{counts.get('output_blocked', 0)}_output_blocked_{counts.get('input_declined', 0)}_input_declined_{counts.get('transport_error', 0)}_transport_error_{len(unsent)}_unsent__s1_r821_user_selected__r838_s2_closest_unapproved__v8_closed_sheet59_all_saves_rejected__v9_r864_r870_queued_anti_latex_anti_apron_low_hands",
        "outcome_counts": counts,
        "outcomes_file": blr.display_path(OUTCOMES_PATH),
        "closeout_script": "scripts/close_leopard_wave21.py",
        "raw_qa_file": blr.display_path(RAW_QA_PATH),
        "preflight_ready_file": blr.display_path(PREFLIGHT_PATH),
        "sheet": blr.display_path(ROOT / f"deliverables/ecchi-siren-v46/heat_lab/heat_lab_sheet_{sheet_number}.jpg"),
        "select_sheet": blr.display_path(SELECT_PATH),
        "ledger": {
            "before_at_wave_start": 798,
            "after": ledger_total,
            "attempted_rows": len(outcomes),
            "idempotent_second_run_delta": 0,
        },
        "ledger_total": ledger_total,
        "never_resend_pool": len(__import__("leopard_compact").load_declined_pose_blocks()),
    })
    cands = w.setdefault("candidates", {})
    for rid, oc in sorted(outcomes.items()):
        c = cands.setdefault(f"WL21-R{rid}", {"run": rid, "wave": "21"})
        slot = _slot_for_run(rid)
        disp = str(oc.get("disposition") or ("user_selected" if slot else ("candidate" if oc.get("outcome") == "saved" else oc.get("outcome"))))
        c["disposition"] = disp
        if slot:
            c["status"] = f"user_selected_{slot}"
        elif oc.get("outcome") == "saved":
            if disp in ("candidate", "front_runner_not_approved"):
                c["status"] = "front_runner_not_approved" if disp == "front_runner_not_approved" else "saved_candidate_unselected"
            else:
                c["status"] = f"saved_rejected_{disp}"
        if oc.get("short_note"):
            c["short_note"] = oc["short_note"]
    MANIFEST.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sheet-number", type=int, default=59)
    args = ap.parse_args()
    before = len(ledger_rows())
    res = close_wave(sheet_number=args.sheet_number)
    print(
        f"W21 closeout: ledger {before} -> {res['ledger_total']} (+{res['added']}) | {res['counts']} | "
        f"unsent={res['unsent']} | sheet_{args.sheet_number} | select_wave21_vs_s0.jpg"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

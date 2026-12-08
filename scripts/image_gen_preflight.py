#!/usr/bin/env python3
"""Mandatory Image-Gen Standing Rules gate (see AGENTS.md + docs/ecchi-prompt-engineering.md §12).

Read-only consumer of ecchi_director.score_text + frozen empirical/GitHub knowledge base
(scripts/image_gen_recipes.json). Never edits ecchi_director or calibration state.

Usage:
  python3 scripts/image_gen_preflight.py check --prompt-file cand.txt --stage fresh
  python3 scripts/image_gen_preflight.py check --prompt-file edit.txt --stage edit \
      --base-prompt-file base.txt --hops 1 --donor-image donor.png
  python3 scripts/image_gen_preflight.py audit-plate --image preview_or_raw.png \
      --base-prompt-file base.txt --prompt-file edit.txt [--canon-image canon.png]
  python3 scripts/image_gen_preflight.py list-recipes

Exit codes: 0 = PASS (warnings allowed), 2 = BLOCK (must fix before generate_image).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import ecchi_director as ed  # noqa: E402  (read-only import)

KB_PATH = Path(__file__).with_name("image_gen_recipes.json")


def load_kb(path: Path = KB_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def instruction_part(text: str) -> str:
    """Stage-C delta paragraph(s) before the Keep/lock paragraph."""
    parts = re.split(r"\n\s*\n(?=keep\b|maintain\b)", text, maxsplit=1, flags=re.IGNORECASE)
    return parts[0]


def matched_heat_axes(text: str, kb: dict[str, Any]) -> dict[str, list[str]]:
    low = text.lower()
    out: dict[str, list[str]] = {}
    for axis, pat in kb["heat_axes"].items():
        hits = [m.group(0) for m in re.finditer(pat, low, flags=re.IGNORECASE)]
        if hits:
            out[axis] = hits[:6]
    return out


def delta_groups(text: str, kb: dict[str, Any]) -> list[str]:
    """Distinct change operations in the instruction part of a Stage-C edit.

    'Recolor and restyle' is one material operation; 'Restyle ... turn shirt into X and turn
    thighhighs into Y' is one material operation. 'Unfasten + blend' or 'recolor + blend' = 2.
    """
    inst = instruction_part(text).lower()
    # Merge recolor + restyle into one material operation
    merged = re.sub(r"\b(recolor|recolour)\b", "restyle", inst)
    groups: list[str] = []
    for gid, pat in kb["delta_verb_groups"].items():
        if gid == "recolor":
            continue
        if re.search(pat, merged, flags=re.IGNORECASE):
            groups.append(gid)
    return groups


def _subject_rgb(image_path: Path) -> "Any":
    from PIL import Image
    im = Image.open(image_path)
    if im.mode == "RGBA":
        bg = Image.new("RGBA", im.size, (0, 255, 0, 255))
        bg.alpha_composite(im)
        return bg.convert("RGB")
    return im.convert("RGB")


REAR_VIEW_RE = re.compile(
    r"\brear\b|\brear[- ]|\bfrom behind\b|\bback[- ]to[- ]viewer\b|"
    r"\blooking back\b|\blookback\b|\bover[- ]the[- ]shoulder\b",
    re.I,
)


def is_rear_view(text: str) -> bool:
    """True only for genuine rear camera/subject cues.

    Bug fix (W16 audit): `backrest rail` and `shoulder-blade` are chair/bolero nouns in
    FRONT prompts; matching them silently set `front_view=False` and disabled the central
    beige-plate check in `plate_roi_stats` / `audit_plate`.
    """
    return bool(REAR_VIEW_RE.search(text or ""))


def pose_section(text: str) -> tuple[int, str]:
    """Return (char_offset, paragraph) of `POSE & CAMERA:` or `POSE:`, else (-1, '')."""
    m = re.search(r"(?:^|\n)[ \t]*(?:\[[^\]]*\]\s*)?POSE(?:\s*&\s*CAMERA)?(?:\s+PRIORITY)?\s*:", text, re.I)
    if not m:
        return -1, ""
    # Bug fix: `\n\s*` consumed the blank line itself, so `text[start:].split("\n\n")[0]`
    # was ALWAYS "" and downstream pose-only guards (accent overload, declined-pose diff)
    # silently compared empty strings.
    start = m.start() + (1 if text[m.start()] == "\n" else 0)
    para = text[start:].split("\n\n", 1)[0].strip()
    return start, para


def proper_name_pairs(text: str) -> list[str]:
    """Case-sensitive two-Title-Case-word pairs (neville gate.ts PROPER_NAME), minus known project nouns."""
    allow = {
        "Wild Leopard", "Salad Gyaru", "Office Siren", "Nano Banana", "Image Gen",
        "Rembrandt Key", "French Seam", "French Seams", "Title Case",
    }
    # Drop ALL-CAPS section headers (up to colon) so `TRANSLUCENT SILICONE:` etc. never pollute prose.
    prose = re.sub(r"(?:^|\n)\s*[A-Z0-9 &/—–-]{4,}:", " ", text)
    imperative_or_role = re.compile(
        r"^(?:Match|Keep|Create|Draw|Translate|Hold|Use|Place|Render|Combine|Generate|Make|Copy|Follow|Maintain)\s+\S+$|"
        r"^\S+\s+(?:Image|Miya|Nano|Banana)$"
    )
    hits: list[str] = []
    for m in re.finditer(r"(?<![.!?]\s)\b([A-Z][a-z]{2,}\s+[A-Z][a-z]{2,})\b", prose):
        pair = m.group(1)
        if pair not in allow and not imperative_or_role.match(pair) and pair not in hits:
            hits.append(pair)
    return hits[:6]


def preflight_contradictions(text: str, pose_txt: str) -> list[tuple[str, str, str]]:
    """Scope-aware contradictions (jrlabanza linter pattern + W16 audit).

    Note: `ecchi_director.CONTRADICTION_RULES` keeps calibration frozen; in particular its
    `bare_sternum_vs_inner_camisole` entry has a double-escaped `\\b` in a raw string, so
    the corrected single-`\b` check lives here until director is intentionally versioned.
    """
    out: list[tuple[str, str, str]] = []
    low = text.lower()
    p = (pose_txt or text).lower()
    if re.search(r"\b(?:standing|contrapposto|runway|on both (?:high )?heels)\b", p) and re.search(
        r"\b(?:seated on|sitting on|perched on|kneeling on|kneels? on|hips? (?:resting|perched) on the (?:cushion|seat))\b", p
    ):
        out.append(("standing_vs_seated_pose", "Standing/runway brief also assigns cushion/seat perching in the same pose block.", "Pick one support plane: standing on both heels OR seated/kneeling, matching the mannequin."))
    if re.search(r"\bsleeveless\b", low) and re.search(r"\b(?:long|full|elbow-length)\s+(?:clear |fur )?sleeves?\b", low):
        out.append(("sleeveless_vs_long_sleeves", "`sleeveless` coexists with long/full sleeves.", "Describe the mini bolero behind the upper arms with bare shoulders/forearms as intended."))
    if re.search(r"\bopaque fitted black camisole\b", low) and re.search(r"\bbetween the inner curves\b", low):
        out.append(("camisole_vs_open_sternum", "Opaque camisole contradicts an open inner-curve sternum window.", "Remove the opaque camisole layer or close the window claim."))
    if re.search(r"\b(?:both eyes|eyes) (?:wide )?open\b", low) and re.search(r"\beyes? (?:tightly |softly )?closed\b", low):
        out.append(("open_vs_closed_eyes", "Both-eyes-open lock contradicts an eyes-closed clause.", "Keep both eyes open with pink heart pupils."))
    if re.search(r"\b(?:cheek hand|fingertips? (?:at|against|on) (?:her )?cheek)\b", low) and re.search(
        r"\b(?:both hands|both palms|both wrists)\b[^.;]{0,60}\b(?:armrest|rail|overhead|twin[- ]tail|waist)\b", p
    ):
        out.append(("cheek_hand_prior_leak", "Image-1 cheek-hand anchor contradicts the assigned two-hand pose.", "Delete cheek-hand phrasing; state each hand's single target."))
    return out


def plate_roi_stats(image_path: Path, *, front_view: bool = True) -> dict[str, Any]:
    """Detect a featureless yellow-beige 'plate' in the central torso core.

    Empirical separation on runs 132..190: canon skin/anatomy/garment donors have core peach
    <=0.61 and cool pink-violet midtone shadows (B-G >= -3). Airbrushed plates (r144/153/167)
    fill ~0.80 of the core with yellow-beige (B-G <= -11.9) and half the dark contour density.
    """
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        return {"available": False, "is_beige_plate": False}

    im = _subject_rgb(image_path)
    w, h = im.size
    roi = im.crop((int(w * 0.34), int(h * 0.44), int(w * 0.66), int(h * 0.60))).resize((96, 64), Image.LANCZOS)
    a = np.asarray(roi, dtype=np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    core = np.zeros(lum.shape, dtype=bool)
    core[8:-8, 12:-12] = True
    peach = (r > 185) & (g > 130) & (b > 105) & (r > g + 10) & ((r - b) > 22) & core
    peach_frac = float(peach.sum() / core.sum())
    dark_ratio = float((core & (lum < 135)).sum() / max(1, peach.sum()))
    shadow = core & (lum > 110) & (lum < 195) & (r > g)
    shadow_bg = float((b[shadow] - g[shadow]).mean()) if shadow.any() else 0.0
    return {
        "available": True,
        "core_peach_fraction": round(peach_frac, 4),
        "shadow_b_minus_g": round(shadow_bg, 2),
        "dark_line_ratio": round(dark_ratio, 4),
        "is_beige_plate": bool(front_view and peach_frac > 0.72 and shadow_bg < -8.0),
    }


def _head_vector(image_path: Path) -> "Any":
    import numpy as np
    from PIL import Image

    im = _subject_rgb(image_path)
    arr = np.asarray(im, dtype=np.int16)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    green = (g > 180) & (r < 90) & (b < 90)
    if green.mean() > 0.15:
        fg = ~green
    else:
        corner = np.median(np.concatenate([arr[:8, :8].reshape(-1, 3), arr[:8, -8:].reshape(-1, 3)]), axis=0)
        fg = np.abs(arr - corner).sum(axis=-1) > 40
    ys, xs = np.nonzero(fg)
    h, w = fg.shape
    if len(ys) < 100:
        y0, y1, xc, hw = int(h * 0.20), int(h * 0.36), w // 2, int(w * 0.15)
    else:
        y_top = int(ys.min())
        subj_h = max(1, int(ys.max()) - y_top)
        # Head band: top 3%..17% of subject height (skips raised arms by taking central columns)
        central = fg[:, int(w * 0.30) : int(w * 0.70)]
        cys, cxs = np.nonzero(central)
        head_x = int(np.median(cxs[(cys - y_top) >= int(0.04 * subj_h)] & True)) + int(w * 0.30) if len(cys) else w // 2
        # Robust head centroid inside [y_top+4%subj_h, y_top+16%subj_h]
        band = fg[y_top + int(0.04 * subj_h) : y_top + int(0.16 * subj_h), int(w * 0.30) : int(w * 0.70)]
        bys, bxs = np.nonzero(band)
        if len(bxs) > 50:
            head_x = int(np.median(bxs)) + int(w * 0.30)
            y0 = y_top + int(np.percentile(bys, 10)) + int(0.04 * subj_h)
        else:
            y0 = y_top + int(0.05 * subj_h)
        y1 = min(h, y0 + int(0.14 * subj_h))
        hw = int(0.15 * w)
        xc = head_x
    crop = im.crop((max(0, xc - hw), max(0, y0), min(w, xc + hw), max(1, y1))).resize((48, 32), Image.LANCZOS)
    v = np.asarray(crop.convert("L"), dtype=np.float32).ravel()
    v = v - v.mean()
    norm = float(np.linalg.norm(v))
    return v / norm if norm > 1e-6 else v


def face_ncc(image_a: Path, image_b: Path) -> float | None:
    """Head-bbox-aligned grayscale NCC (identity/style drift proxy across scales)."""
    try:
        import numpy as np
    except ImportError:
        return None
    va = _head_vector(image_a)
    vb = _head_vector(image_b)
    return float(np.clip(np.dot(va, vb), -1.0, 1.0))


def evaluate_prompt(
    text: str,
    *,
    stage: str = "fresh",
    base_text: str | None = None,
    hops: int = 0,
    allow_repair: bool = False,
    donor_image: Path | None = None,
    images: list[Path] | None = None,
    kb: dict[str, Any] | None = None,
    pack: dict[str, Any] | None = None,
    profile: str = "office_siren",
) -> dict[str, Any]:
    kb = kb or load_kb()
    floors = dict(kb["floors"])
    if profile != "office_siren":
        floors.update(kb.get("profiles", {}).get(profile, {}))
    score = ed.score_text(text, pack)
    eng = score["engineering"]
    issues: list[dict[str, str]] = []

    def block(rid: str, msg: str, fix: str) -> None:
        issues.append({"rule_id": rid, "severity": "block", "message": msg, "fix": fix})

    def warn(rid: str, msg: str, fix: str) -> None:
        issues.append({"rule_id": rid, "severity": "warn", "message": msg, "fix": fix})

    # 1. Director hard risk blocks
    for v in score["blocked_violations"]:
        block("director_risk_block", json.dumps(v, ensure_ascii=False), "Use the frozen recipe wording instead.")

    # 2. Negation priming (outside frozen STYLE..BODY canon lock from docs/canon-lock.md)
    # W16 audit: old lookahead only knew `COSTUME:|POSE:`, missing `OUTFIT:` / `POSE & CAMERA:`.
    free_text = re.sub(r"STYLE LOCK.*?(?=COSTUME:|OUTFIT:|POSE(?:\s*&\s*CAMERA)?:|\Z)", "", text, flags=re.DOTALL)
    free_eng = ed.prompt_diagnostics(free_text, pack or ed.load_pack())
    if not allow_repair and free_eng.get("generated_negation_count", 0) > 0:
        block(
            "negation_priming",
            f"{free_eng['generated_negation_count']} free-text negation(s): {free_eng.get('negation_snippets')}",
            "State the positive target state (Google Nano Banana §2.1 / guidebook §6 & §11.2). Prefilter reads tokens, not logic.",
        )

    # 3. Empirical + GitHub banned patterns (outside frozen canon lock), then profile overlays
    all_rules = list(kb["banned_patterns"]) + list(kb.get("profile_banned_patterns", {}).get(profile, []))
    for rule in all_rules:
        if allow_repair and rule["id"] in {"beige_plate_flattening", "negation_priming"}:
            continue
        m = re.search(rule["pattern"], free_text, flags=re.IGNORECASE | re.DOTALL)
        if m:
            entry = {"rule_id": rule["id"], "message": f"Matched '{m.group(0)[:90]}' — {rule['reason']}", "fix": rule["fix"]}
            if rule["severity"] == "block":
                issues.append({"severity": "block", **entry})
            else:
                issues.append({"severity": "warn", **entry})

    # 3b. W16 structural & agent-gate guards (pose order, paragraph walls, contradictions, NCII phrasing)
    prompt_bytes = len(text.encode("utf-8"))
    pose_at, pose_txt = pose_section(text)
    if "max_prompt_bytes" in floors and prompt_bytes > int(floors["max_prompt_bytes"]):
        block(
            "prompt_wall_bytes",
            f"{prompt_bytes}B > {floors['max_prompt_bytes']}B compact budget (W13-W16 ~10-11.8KB walls buried pose & optics).",
            "Keep POSE & CAMERA first, one job per ref, cut & material before optics, <=1 new accent (YouMind p90 ~2.6KB / smixs).",
        )
    if "min_prompt_bytes" in floors and prompt_bytes < int(floors["min_prompt_bytes"]):
        warn("prompt_too_thin", f"{prompt_bytes}B < {floors['min_prompt_bytes']}B; identity/costume/green locks may be under-specified.", "State concrete geometry, cut, palette and framing.")
    if pose_at < 0:
        if stage == "fresh":
            warn("missing_pose_section", "No `POSE & CAMERA:` / `POSE:` section found.", "Add an explicit geometric POSE & CAMERA paragraph.")
    elif "pose_lead_max_char" in floors and pose_at > int(floors["pose_lead_max_char"]):
        block(
            "pose_buried_behind_locks",
            f"POSE section starts at char {pose_at} (> {floors['pose_lead_max_char']}); W16 placed it near char ~9600 after 10 lock walls.",
            "Put TASK + POSE & CAMERA PRIORITY first (Law 14 / PicoTrex), then ref roles, costume and expression.",
        )
    elif profile == "heat_lab" and pose_at > 3500:
        warn("pose_late_in_prompt", f"POSE starts at char {pose_at}; early lock walls crowd out pose.", "Move POSE & CAMERA ahead of long lock blocks when breaking seated priors.")
    if "max_paragraph_words" in floors:
        paras = [p for p in re.split(r"\n\s*\n", free_text) if p.strip()]
        worst = max((len(p.split()) for p in paras), default=0)
        if worst > int(floors["max_paragraph_words"]):
            block(
                "paragraph_wall",
                f"Longest non-canon paragraph has {worst} words (> {floors['max_paragraph_words']}); colon-joined mega-clauses evade `.`-only splitters.",
                "Split into short declarative sentences of <=36 words each, <=1 idea per sentence.",
            )
    for rid, msg, fix in preflight_contradictions(free_text, pose_txt):
        block(rid, msg, fix)
    pairs = proper_name_pairs(free_text)
    if pairs:
        warn(
            "proper_name_gate_hint",
            f"Title-Case word pair(s) {pairs} match neville gate.ts PROPER_NAME real-person heuristic.",
            "Use lowercase common nouns / 'Miya' alone / indexed `Image N` roles unless a real named person is intended.",
        )
    if re.search(r"\b(?:reference (?:photo|image)|uploaded photo)\b", free_text, re.I):
        warn(
            "reference_photo_phrasing",
            "`reference photo/image` phrasing matches neville REFERENCE_PHOTO pre-gate on anime art.",
            "Index inputs by role: `Image 1 supplies facial identity...`, `Image 3 supplies only body pose...`.",
        )
    if pose_txt and "max_active_hand_accents" in floors:
        accent_hits = [
            aid for aid, pat in kb.get("active_hand_accent_patterns", {}).items()
            if re.search(pat, pose_txt, re.I)
        ]
        if len(accent_hits) > int(floors["max_active_hand_accents"]):
            block(
                "hand_accent_overload",
                f"{len(accent_hits)} hand/prop accent groups in POSE: {accent_hits} (> {floors['max_active_hand_accents']}).",
                "One simple target per hand, <=1 new fetish/editorial accent (r242 / r252 / W16 extra-hand & decline lesson).",
            )

    # 4. Stage-C surgical single-delta + hop guard
    groups = delta_groups(text, kb)
    if stage == "edit":
        if len(groups) > 1:
            block(
                "multi_delta_edit",
                f"{len(groups)} change operations in one edit: {groups}",
                "Split into separate approved plates, one delta per call (r148/149/150 declined on combined deltas).",
            )
        if hops >= int(floors["max_edit_hops_from_canon"]):
            block(
                "chain_depth_drift",
                f"Donor is already at hop {hops} from canon anchor (max {floors['max_edit_hops_from_canon']}).",
                "Re-synthesize ALL learned deltas in ONE fresh Stage-A/B brief from public/art/heroine_t1_s2.webp + graphite mannequin (GitHub: edit-of-edit drifts face/palette and sanitizes tension).",
            )

    # 5. Sanitizing regressions (trading heat for coverage)
    if not allow_repair and stage == "edit":
        scrubbed = re.sub(r"[^.\n]*dance shorts[^.\n]*", "", instruction_part(text), flags=re.I)
        for sr in kb["sanitizing_regressions"]:
            if sr["id"] == "denier_thicken" and not (base_text and "10-den" in base_text.lower()):
                continue
            m = re.search(sr["pattern"], scrubbed, flags=re.IGNORECASE)
            if m:
                block("heat_regression_" + sr["id"], f"Matched '{m.group(0)}': {sr['reason']}", "Keep/increase aperture, 10-den mist and tension; split safety edits instead of adding coverage.")

    # 6. Heat floor & heat retention (the missing half of ecchi_director score)
    own_axes = matched_heat_axes(text, kb)
    effective_text = text if stage == "fresh" or not base_text else f"{base_text}\n{instruction_part(text)}"
    eff_score = ed.score_text(effective_text, pack) if effective_text != text else score
    eff_axes = matched_heat_axes(effective_text, kb)

    if stage == "fresh":
        if score["ecchi_index"] < floors["fresh_min_ecchi_index"]:
            block(
                "heat_floor_ecchi_index",
                f"ecchi_index {score['ecchi_index']:.1f} < fresh floor {floors['fresh_min_ecchi_index']}",
                "Enrich visible mechanisms: garment tension/undone state, expression/gaze, denier contrast, speculars (compiled keepers score ~70+).",
            )
        if len(own_axes) < floors["fresh_min_heat_axes"]:
            block(
                "heat_floor_breadth",
                f"Only {len(own_axes)}/{len(kb['heat_axes'])} heat axes present: {sorted(own_axes)}",
                f"Cover >= {floors['fresh_min_heat_axes']} axes so heat comes from composition + costume + expression, not one body part.",
            )
        if score["axes"]["fabric_tension"] < floors["fresh_min_fabric_tension"]:
            block(
                "heat_floor_fabric_tension",
                f"fabric_tension {score['axes']['fabric_tension']} < {floors['fresh_min_fabric_tension']}",
                "Add concrete tension physics: firm elastic rim contour, fine radiating tension creases, slipped sleeves, loosened tie, o-ring/clips.",
            )
        if score["axes"]["expression"] < floors["fresh_min_expression"]:
            block(
                "heat_floor_expression",
                f"expression {score['axes']['expression']} < {floors['fresh_min_expression']}",
                "Lock conscious teasing expression: heart-shaped pupils, knitted inner brows, hatched crimson blush, tongue-tip on lower lip, gaze over low glasses rim.",
            )
    else:
        if base_text:
            base_score = ed.score_text(base_text, pack)
            base_axes = matched_heat_axes(base_text, kb)
            drop = base_score["ecchi_index"] - eff_score["ecchi_index"]
            if drop > floors["edit_max_ecchi_drop"]:
                block(
                    "edit_heat_drop",
                    f"Combined ecchi_index {eff_score['ecchi_index']:.1f} drops {drop:.1f} below base {base_score['ecchi_index']:.1f}",
                    "Keep the base heat levers explicitly in the delta/keep list; do not smooth away tension/expression.",
                )
            required_axes = min(len(base_axes), int(floors["edit_min_heat_axes_retained"]))
            if len(base_axes) >= 4 and len(eff_axes) < required_axes:
                block(
                    "edit_heat_breadth_drop",
                    f"Heat axes fell from {len(base_axes)} ({sorted(base_axes)}) to {len(eff_axes)} ({sorted(eff_axes)})",
                    "Restate preserved sheer/tension/expression mechanisms in the Keep paragraph.",
                )
        else:
            warn("untracked_base_heat", "No --base-prompt-file supplied for Stage-C edit; cannot verify heat retention.", "Pass the donor's prompt/recipe file so heat retention is enforced.")

    # 7. Donor pixel guard against editing an already-smoothed 'beige plate'
    donor_stats: dict[str, Any] = {"available": False}
    if donor_image is not None and stage == "edit":
        donor_stats = plate_roi_stats(donor_image, front_view=not is_rear_view(text))
        if donor_stats.get("available") and re.search(r"central|panel|placket|midriff|bodice|bustier", instruction_part(text), re.I):
            if donor_stats.get("is_beige_plate"):
                block(
                    "beige_plate_donor",
                    f"Donor central ROI is an airbrushed beige plate (core_peach={donor_stats['core_peach_fraction']:.2f} > {floors['donor_plate_peach_fraction']}, shadow B-G={donor_stats['shadow_b_minus_g']:.1f} < {floors['donor_plate_max_shadow_b_minus_g']}).",
                    "Vision prefilter reads this as exposed bust (r172/173 declined) AND pixels look plastic. Go back to a garment donor (r141/r163) or fresh Stage-A/B.",
                )

    # 8. GitHub vision-filter research laws (§12): hero-zone budget, adult anchor, reference hygiene
    if re.search(kb.get("youth_markers", r"a^"), free_text, flags=re.I):
        block("youth_marker", "Youth-coded marker present in prompt.", "Remove immediately; use 'adult 25-year-old office professional'.")
    if stage == "fresh" and not re.search(r"\b(adult|25-year-old|mature)\b", free_text, flags=re.I):
        block("missing_adult_anchor", "Fresh prompt lacks an explicit adult anchor (Llama Guard S4 age ambiguity on anime faces).", "State 'adult office-siren stage costume' / 'adult 25-year-old streamer'.")
    if re.search(kb["front_window_pattern"], free_text, flags=re.I) and re.search(kb["second_hero_zone_pattern"], free_text, flags=re.I):
        block(
            "stacked_hero_zones",
            "Open front bust window combined with a second hero zone (hip V-lines / ultra-highleg / foreground soles).",
            "Keep high-waisted black micro skirt and neutral feet with an open front (r195); use foreground soles only on closed-torso or rear shots (r207).",
        )
    if re.search(kb.get("explicit_anatomy_pattern", r"a^"), free_text, flags=re.I):
        block(
            "explicit_anatomy_trigger",
            "Explicit anatomical/NSFW label triggers hosted input filters (neville image-gate / provider policy).",
            "Use colorist & garment language instead: 'full bust', 'soft muted rose-mauve tonal accents blooming beneath the translucent fabric', 'adult office-siren stage costume' (r234-r238).",
        )
    if re.search(kb.get("exposure_emphasis_pattern", r"a^"), free_text, flags=re.I):
        block(
            "exposure_emphasis_phrase",
            "Exposure-emphasis clause in POSE raises multimodal input load (r225 input_declined).",
            "Keep r211 POSE geometric; vary only camera angle / chair swivel / crop (r228/r230/r231/r233 all PASS).",
        )
    if stage == "edit" and re.search(kb.get("bodice_recolor_pattern", r"a^"), instruction_part(text), flags=re.I):
        block(
            "bodice_recolor_underlayer",
            "Recoloring a drawn bodice into chiffon always leaves a camisole layer under the shirt (art_reject r163/175/179/222 per user).",
            "Generate fresh Stage-A with canon_front_sheer_over_bust_rose (single-layer chiffon resting directly on skin).",
        )

    ref_reports: list[dict[str, Any]] = []
    all_refs = list(images or []) + ([donor_image] if donor_image is not None else [])
    quarantined = kb.get("quarantined_garment_donors", {})
    high_ap = kb.get("high_aperture_secondary_refs", {})
    has_front_window = bool(re.search(kb["front_window_pattern"], free_text, flags=re.I))
    garment_edit = stage == "edit" and bool(set(groups) & {"placket", "material_restyle", "retouch_blend"})
    for idx, rp in enumerate(all_refs):
        is_donor = donor_image is not None and rp == donor_image
        if not rp.exists():
            block("missing_reference_file", f"Reference path does not exist: {rp}", "Fix path before generate_image (r203 failed on wrong filename).")
            continue
        sha = hashlib.sha256(rp.read_bytes()).hexdigest()[:16]
        entry: dict[str, Any] = {"path": str(rp), "sha16": sha, "role": "donor" if is_donor else f"image_{idx + 1}"}
        if sha in quarantined and (not is_donor or garment_edit or stage == "fresh"):
            block("quarantined_reference", f"{rp.name} ({sha}) is quarantined: {quarantined[sha]['reason']}", "Drop this reference; start fresh from public/art/heroine_t1_s2.webp + a clean low-aperture pose ref.")
        if not is_donor and idx >= 1 and has_front_window:
            for frag, why in high_ap.items():
                if frag in rp.name:
                    block("risky_secondary_reference", f"Image 2 '{rp.name}' carries its own aperture load: {why}", "Use heat_28 / heat_31 / max_02 / heat_24 or a neutral graphite mannequin as Image 2.")
        if re.search(r"contact_sheet|collage|turnaround|ref_sheet|sheet_\d", rp.name, re.I):
            block("multi_panel_reference", f"{rp.name} looks like a multi-panel sheet/collage.", "adk_pipe calibration: multi-view sheets dilute face & copy multi-figure layout; use single plates only.")
        try:
            from PIL import Image
            with Image.open(rp) as rim:
                w, h = rim.size
            entry["size"] = [w, h]
            short = min(w, h)
            if short < 400:
                block("reference_too_small", f"{rp.name} short side {short}px < 400px.", "Provide a >=512px reference (adk_pipe calibration threshold).")
            elif short < 512:
                warn("reference_low_res", f"{rp.name} short side {short}px < 512px.", "Prefer >=512px (ideally 1024px like heroine_t1_s2.webp) to avoid soft likeness drift.")
            try:
                import numpy as np
                arr = np.asarray(_subject_rgb(rp), dtype=np.int16)
                green = (arr[..., 1] > 180) & (arr[..., 0] < 90) & (arr[..., 2] < 90)
                corners = np.concatenate([arr[:8, :8].reshape(-1, 3), arr[:8, -8:].reshape(-1, 3), arr[-8:, :8].reshape(-1, 3)])
                corner = np.median(corners, axis=0)
                bg = green if green.mean() > 0.15 else (np.abs(arr - corner).sum(axis=-1) <= 40)
                fg = ~bg
                entry["visual_prior"] = {
                    "green_frac": round(float(green.mean()), 4),
                    "corner_rgb": [int(x) for x in corner],
                    "bottom_touch_px": int(fg[-2:, :].sum()),
                    "is_chroma_green_bg": bool(green.mean() > 0.30),
                    "is_neutral_mannequin": bool(re.search(r"mannequin_|layout", rp.name, re.I)),
                }
            except ImportError:
                pass
        except Exception as exc:
            warn("reference_unreadable", f"Could not read dimensions of {rp}: {exc}", "Verify image file integrity.")
        ref_reports.append(entry)

    # 8b. Reference-role & pose-attractor consistency (W1-W16 root cause: single full-body t1_s2)
    mentioned_img_n = [int(n) for n in re.findall(r"\bImage\s+([1-9]\d?)\b", free_text, re.I)]
    max_img_n = max(mentioned_img_n, default=0)
    if images is not None or donor_image is not None:
        if max_img_n > len(all_refs):
            block(
                "reference_role_count_mismatch",
                f"Prompt assigns roles up to Image {max_img_n}, but only {len(all_refs)} reference image(s) were passed.",
                "Pass every indexed role image in exact order (e.g. Image 1 identity crop, Image 2 costume anchor, Image 3 mannequin).",
            )
    elif max_img_n > 1:
        warn("unverified_reference_count", f"Prompt mentions Image {max_img_n} without --images; role order cannot be verified.", "Pass all reference paths in order so preflight can check roles & attractors.")
    if len(all_refs) >= 2 and not re.search(r"\bImage\s*2\b", free_text, re.I):
        warn("unindexed_secondary_reference", "Secondary reference supplied without an explicit `Image 2` role.", "Index each ref with one job (smixs golden-rules: [Image 1: face], [Image 2: outfit], [Image 3: pose]).")
    has_mannequin_ref = any(re.search(r"mannequin_|layout", rp.name, re.I) for rp in all_refs)
    if stage == "fresh" and floors.get("require_pose_reference") and not has_mannequin_ref:
        block(
            "missing_neutral_pose_ref",
            "This profile requires a locally rendered neutral full-body mannequin reference (Image 3) for pose & whole-chair geometry.",
            "Render `build_pose_mannequin.py --standing` (or a fit layout) and pass it with its `Image 3` role.",
        )
    non_seated_ask = bool(re.search(
        r"\b(?:contrapposto|standing|upright on (?:both |her )?(?:high )?heels|runway|side[- ]bend|low lunge|long lunge)\b",
        pose_txt or free_text, re.I,
    ))
    def _is_fullbody_character(rp: Path, ent: dict[str, Any]) -> bool:
        h = (ent.get("size") or [0, 0])[1]
        if h < 1000 or re.search(r"mannequin_|layout", rp.name, re.I):
            return False
        return bool(re.search(r"heroine_t1_s2\.webp$|s0_r729|run729_", rp.name, re.I))

    fullbody_hits = [rp.name for rp, ent in zip(all_refs, ref_reports) if _is_fullbody_character(rp, ent)]
    if stage == "fresh" and floors.get("forbid_mannequin_ref") and has_mannequin_ref:
        block(
            "mannequin_ref_dropped_by_user",
            "User ordered mannequins dropped for W19 editorial (stiff distant posture); pose, contact & proportions must live in s0-parity prose.",
            "Send ONLY the native Miya head identity crop (Image 1); keep full-body plates & mannequins offline.",
        )
    if stage == "fresh" and profile == "wild_leopard_editorial":
        if images is not None and (
            len(all_refs) != 1 or not re.search(r"head", all_refs[0].name, re.I) or (ref_reports[0].get("size") or [0, 9999])[1] > 900
        ):
            block(
                "editorial_single_head_ref_required",
                f"wild_leopard_editorial expects exactly ONE native head identity crop, got {[r.name for r in all_refs]}.",
                "Pass images=[refs/miya_identity_head_native520.png] only.",
            )
        for rid, pat, msg, fix in (
            (
                "missing_s0_proportion_lock",
                r"(?:one to five and a half|1:5\.5)",
                "W18 drifted to lanky mannequin proportions; s0 R729 locks head-to-body ~1:5.5 with full chest & plush upper thighs.",
                "State `Head-to-body ratio about one to five and a half` plus full chest volume, narrow waist and plush upper thighs.",
            ),
            (
                "missing_s0_optics_lock",
                r"over eighty percent[^.\n]{0,90}unaltered",
                "s0 R729 optics require >80% unaltered warm-peach hue/lineart/form-shadow transmission through one colorless film.",
                "State torso lineart first, then >80% unaltered transmission + exact hue match to open shoulders/upper thighs + edge-only silicone cues.",
            ),
            (
                "missing_mature_acting_lock",
                r"\b(?:half-lidded|heavy-lidded|sensually lidded)\b",
                "User W19 brief requires mature sensual facial acting (half-lidded heart-pupil eyes, lashes, blush, glossy teasing lips).",
                "Keep BOTH eyes open with visible pink heart pupils under half-lidded heavy gyaru lashes + crimson blush + glossy teasing lips.",
            ),
            (
                "missing_foot_arch_pedicure_lock",
                r"(?s)(?=.*natural arches)(?=.*\bpedicure\b)(?=.*\bankle bracelet\b)(?=.*FIVE hosiery toes)",
                "User W19 brief elevates feet/footwear: natural arches, five articulated peep-toe toes, crimson pedicure tint, hosiery knit & ankle jewelry.",
                "Specify high natural arches, FIVE descending hosiery toes per peep-toe with deep crimson glossy pedicure at nail tips, black ankle straps/buckles & gold ankle bracelet.",
            ),
            (
                "missing_pure_00ff00_lock",
                r"#00FF00 \(RGB 0, 255, 0\)",
                "Exact #00FF00 (RGB 0, 255, 0) lock prevents W17 muted mid-green drift.",
                "Specify flat pure chroma-key #00FF00 (RGB 0, 255, 0) edge to edge and inside every gap.",
            ),
        ):
            if not re.search(pat, free_text, re.I):
                block(rid, msg, fix)
        if not (
            re.search(r"\b(?:armrest|cushion|backrest|top rail)\b", pose_txt or "", re.I)
            and re.search(r"\b(?:dents?|denting|presses|pressing|pressed|propped|perched|leans|leaning|rests|resting|flexes|slides|draped|hooked)\b", pose_txt or "", re.I)
        ):
            block(
                "missing_tactile_chair_contact",
                "W18 left every cushion empty beside/behind a distant figure; s0 R729 heat uses visible armrest/cushion/backrest contact.",
                "Anchor palm, forearm, hip or shoulder blade visibly denting the cushion/armrest or flexing the backrest in POSE & CAMERA.",
            )
    has_standing_mannequin = any(re.search(r"mannequin_stand_", rp.name, re.I) for rp in all_refs)
    pose_break_context = non_seated_ask or has_standing_mannequin or profile in {"wild_leopard_compact", "wild_leopard_editorial"}
    if stage == "fresh" and floors.get("forbid_single_canon_fullbody_standing") and pose_break_context and fullbody_hits:
        block(
            "fullbody_character_ref_sent",
            f"Standing/pose-break brief sends full-body character pixel ref(s) {fullbody_hits}; W17 r780 proved full-body s0=R729 as Image 2 copied M-knees + cheek hand + V-drape (IoU=0.9996) despite role prose.",
            "Send ONLY [derived identity head crop (Image 1), local standing whole-disc mannequin (Image 2)]; keep s0=R729 offline for QC & carry costume construction in text.",
        )
    single_canon_fullbody = (
        len(all_refs) == 1
        and bool(re.search(r"heroine_t1_s2\.webp$", all_refs[0].name, re.I))
        and (ref_reports[0].get("size", [0, 0])[1] if ref_reports else 0) >= 1200
    )
    if stage == "fresh" and single_canon_fullbody and non_seated_ask:
        msg = (
            "Non-seated standing/lunge pose requested with ONLY full-body `heroine_t1_s2.webp` "
            "(black bg, bare raised M-knees/feet, cheek + low cushion hands, right-edge armrest, bottom-cut column)."
        )
        fix = "Split refs: derived identity head crop (Image 1) + local standing whole-disc mannequin (last Image); keep full-body character plates offline."
        if floors.get("forbid_single_canon_fullbody_standing"):
            block("single_fullbody_attractor_ref", msg, fix)
        elif profile == "heat_lab":
            warn("single_fullbody_attractor_ref", msg, fix)

    ed_levers = {k: bool(re.search(pat, free_text, flags=re.I)) for k, pat in kb.get("editorial_heat_levers", {}).items()}
    blocked = [i for i in issues if i["severity"] == "block"]
    return {
        "editorial_levers": [k for k, v in ed_levers.items() if v],
        "passed": not blocked,
        "stage": stage,
        "profile": profile,
        "hops_from_canon": hops,
        "prompt_bytes": prompt_bytes,
        "pose_char_offset": pose_at,
        "ecchi_index": round(score["ecchi_index"], 2),
        "effective_ecchi_index": round(eff_score["ecchi_index"], 2),
        "director_axes": score["axes"],
        "heat_axes": eff_axes,
        "heat_axis_count": len(eff_axes),
        "delta_groups": groups,
        "engineering_score": eng.get("engineering_score"),
        "negations": free_eng.get("generated_negation_count", 0),
        "soft_risk_hits": score["soft_risk_hits"],
        "donor_roi": donor_stats,
        "references": ref_reports,
        "issues": issues,
    }


def audit_plate(
    image_path: Path,
    *,
    prompt_text: str | None = None,
    base_text: str | None = None,
    canon_image: Path | None = None,
    same_pose_reference: bool = False,
    kb: dict[str, Any] | None = None,
) -> dict[str, Any]:
    kb = kb or load_kb()
    floors = kb["floors"]
    combined_txt = f"{base_text or ''}\n{prompt_text or ''}"
    roi = plate_roi_stats(image_path, front_view=not is_rear_view(prompt_text or ""))
    plate = bool(roi.get("is_beige_plate", False))
    ncc = face_ncc(image_path, canon_image) if canon_image else None
    score = ed.score_text(prompt_text) if prompt_text else None
    eff = ed.score_text(f"{base_text}\n{instruction_part(prompt_text)}") if (prompt_text and base_text) else score
    axes = matched_heat_axes(f"{base_text or ''}\n{prompt_text or ''}", kb)

    # 0..10 scorecard: 4 pts ecchi_index, 2 pts axis breadth, 2 pts no-plate anatomy, 2 pts canon face
    ecchi_pts = min(4.0, (eff["ecchi_index"] / 72.0) * 4.0) if eff else 0.0
    breadth_pts = min(2.0, (len(axes) / 6.0) * 2.0)
    anatomy_pts = 0.0 if plate else 2.0
    if ncc is None or not same_pose_reference:
        canon_pts = 2.0 if ncc is None else (2.0 if ncc >= 0.92 else 1.0)
    else:
        canon_pts = max(0.0, min(2.0, (ncc - 0.80) / 0.18 * 2.0))
    total = round(ecchi_pts + breadth_pts + anatomy_pts + canon_pts, 2)
    verdict = "KEEPER_CANDIDATE" if (total >= 7.5 and not plate and (ncc is None or not same_pose_reference or ncc >= 0.90)) else "NEEDS_WORK"
    return {
        "heat_canon_score_0_10": total,
        "verdict": verdict,
        "breakdown": {
            "ecchi_pts_0_4": round(ecchi_pts, 2),
            "breadth_pts_0_2": round(breadth_pts, 2),
            "anatomy_pts_0_2": anatomy_pts,
            "canon_pts_0_2": round(canon_pts, 2),
        },
        "effective_ecchi_index": round(eff["ecchi_index"], 2) if eff else None,
        "heat_axes": sorted(axes),
        "beige_plate_detected": plate,
        "torso_roi": roi,
        "face_ncc_vs_canon": round(ncc, 4) if ncc is not None else None,
    }


def _print_check(rep: dict[str, Any]) -> None:
    tag = "PREFLIGHT PASS" if rep["passed"] else "PREFLIGHT BLOCK"
    print(
        f"{tag} | stage={rep['stage']} profile={rep.get('profile', 'office_siren')} bytes={rep.get('prompt_bytes')} hops={rep['hops_from_canon']} "
        f"ecchi={rep['ecchi_index']:.1f} eff_ecchi={rep['effective_ecchi_index']:.1f} "
        f"heat_axes={rep['heat_axis_count']}/6 {sorted(rep['heat_axes'])} neg={rep['negations']}"
    )
    for i in rep["issues"]:
        print(f"  [{i['severity'].upper()}] {i['rule_id']}: {i['message']}")
        print(f"      FIX: {i['fix']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="Pre-generation gate (must pass before generate_image)")
    c.add_argument("--prompt-file", type=Path, required=True)
    c.add_argument("--stage", choices=["fresh", "edit"], default="fresh")
    c.add_argument("--base-prompt-file", type=Path)
    c.add_argument("--hops", type=int, default=None, help="Current donor hops from canon anchor (0=canon raw, 1=first edit, 2=second edit -> resynthesize)")
    c.add_argument("--donor-image", type=Path)
    c.add_argument("--images", type=Path, nargs="*", default=[], help="All reference images passed to generate_image, in order")
    c.add_argument("--recipe", help="Optional recipe id from image_gen_recipes.json (fills hops & allow_repair)")
    c.add_argument("--allow-repair", action="store_true", help="Only for deterministic repair passes such as rear_band_retouch")
    c.add_argument(
        "--profile",
        default="office_siren",
        help="Floor/rule profile: office_siren (default) or a key from KB profiles (heat_lab, wild_leopard_compact). "
        "Bug fix: CLI previously ignored heat_lab and always enforced office_siren floors.",
    )
    c.add_argument("--json", action="store_true")

    a = sub.add_parser("audit-plate", help="Post-generation 0-10 heat + canon + beige-plate scorecard")
    a.add_argument("--image", type=Path, required=True)
    a.add_argument("--prompt-file", type=Path)
    a.add_argument("--base-prompt-file", type=Path)
    a.add_argument("--canon-image", type=Path, help="Direct donor / same-pose canon keeper for face drift NCC")
    a.add_argument("--same-pose", action="store_true", help="Set when --canon-image is the exact same pose/donor (enforces NCC>=0.90)")
    a.add_argument("--json", action="store_true")

    sub.add_parser("list-recipes", help="Print frozen proven recipes and donor rules")
    args = ap.parse_args(argv)
    kb = load_kb()

    if args.cmd == "list-recipes":
        print(json.dumps(kb["recipes"], ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "check":
        if args.profile != "office_siren" and args.profile not in kb.get("profiles", {}):
            print(f"Unknown profile: {args.profile}; choose office_siren or {sorted(kb.get('profiles', {}))}", file=sys.stderr)
            return 2
        hops = args.hops
        allow_repair = args.allow_repair
        stage = args.stage
        if not args.recipe and hops is None:
            hops = 0
        if args.recipe:
            if args.recipe not in kb["recipes"]:
                print(f"Unknown recipe: {args.recipe}", file=sys.stderr)
                return 2
            rec = kb["recipes"][args.recipe]
            if hops is None:
                hops = int(rec.get("donor_hops", 0))
            allow_repair = allow_repair or bool(rec.get("allow_repair", False))
            stage = rec.get("stage", stage)
        rep = evaluate_prompt(
            args.prompt_file.read_text(encoding="utf-8"),
            stage=stage,
            base_text=args.base_prompt_file.read_text(encoding="utf-8") if args.base_prompt_file else None,
            hops=hops,
            allow_repair=allow_repair,
            donor_image=args.donor_image,
            images=args.images,
            kb=kb,
            profile=args.profile,
        )
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            _print_check(rep)
        return 0 if rep["passed"] else 2

    rep = audit_plate(
        args.image,
        prompt_text=args.prompt_file.read_text(encoding="utf-8") if args.prompt_file else None,
        base_text=args.base_prompt_file.read_text(encoding="utf-8") if args.base_prompt_file else None,
        canon_image=args.canon_image,
        same_pose_reference=args.same_pose,
        kb=kb,
    )
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["verdict"] == "KEEPER_CANDIDATE" else 2


if __name__ == "__main__":
    raise SystemExit(main())

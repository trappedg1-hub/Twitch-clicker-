#!/usr/bin/env python3
"""Build role-separated Wild Leopard reference inputs locally (0 model calls; read-only sources).

Why: W1-W16 passed ONLY `public/art/heroine_t1_s2.webp` (1024x1526, black studio bg,
grey zip hoodie + headset, raised bare M-knees + bare feet, cheek hand + low cushion hand,
right-edge armrest, bottom-cut column with no disc). Prose scoping lost to that full-body
visual prior: M-knees saves hit upper-silhouette IoU 0.886-0.926 vs s0 and 154px bottom touch.

Role split (smixs visual-skills golden-rules + Google `[refs] + [relationship] + [scenario]`
+ InstantID/ControlNet separation of identity from spatial pose):
  Image 1 (sent): `miya_identity_head_native520.png` — native 520x600 crop `(300,40,820,640)` of
           `t1_s2` (no resampling; face ~40% of height; above knees y>=710; no armrests/disc).
           Role: facial oval, eyes, lash line, jet-black hair pigment, anime rendering ONLY.
  Image 2 (sent): `layouts/mannequin_stand_<pose>.png` from `build_pose_mannequin.py --standing`.
           Role: exact standing body/hand/heel geometry, camera & whole single-column chair.
  OFFLINE ONLY (never sent in standing waves): lossless `s0 = R729` copy.
           W17 probe r780 proved that even with `pose_authority=false` prose, full-body R729 as
           Image 2 copied its M-knees + cheek hand + low cushion hand + V-drape (IoU_s0=0.9996,
           bt=152, R=15). R729 itself was originally produced from t1_s2 + text, so costume detail
           lives in the text lock while full-body character pixels are barred by preflight.

NEVER writes to `public/art/`, `src/`, `{keyed,game,masters5k}/`; outputs stay in `drafts/`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CANON = ROOT / "public/art/heroine_t1_s2.webp"
D12 = ROOT / "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard"
S0 = D12 / "wild_leopard_day12_s0_run729.png"
REFS = D12 / "refs"
LAYOUTS = D12 / "layouts"

S0_SHA256 = "66d107587463820bcd20a37e75dd0308040b11204fb3673f5316e4590a2f70c0"
IDENTITY_BOX = (300, 40, 820, 640)  # native 520x600; knees begin ~y=710, right backrest edge ~x=850


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def inspect_identity_crop(arr: np.ndarray) -> dict[str, Any]:
    """Fail-closed pixel checks on the derived crop: no bare-knee band, no border-touching skin."""
    h, w = arr.shape[:2]
    r, g, b = arr[..., 0].astype(int), arr[..., 1].astype(int), arr[..., 2].astype(int)
    skin = (r > 175) & (g > 120) & (b > 100) & (r - g > 14) & (r - b > 22)
    from mask_components import connected_components

    lower_skin = float(skin[int(h * 0.85) :, :].mean())
    tip_skin = float(skin[int(h * 0.95) :, :].mean())
    lower_comps = connected_components(skin[int(h * 0.85) :, :], connectivity=8)
    max_lower_w = max((c.w for c in lower_comps), default=0)
    border_skin = int(skin[0, :].sum() + skin[-1, :].sum() + skin[:, 0].sum() + skin[:, -1].sum())
    return {
        "size": [w, h],
        "short_side_ge_512": min(w, h) >= 512,
        "lower_15pct_skin_frac": round(lower_skin, 4),
        "bottom_5pct_skin_frac": round(tip_skin, 4),
        "max_lower_skin_run_w_px": int(max_lower_w),
        "border_skin_px": border_skin,
        # Collarbone V tapers to <=46px and vanishes by y=600; bare knees are 150-250px wide blobs.
        "no_knee_or_foot_band": tip_skin < 0.005 and max_lower_w <= 70 and border_skin == 0,
    }


def build_refs(*, out_dir: Path = REFS, verify_s0: bool = True) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    canon_sha = sha256(CANON)
    s0_sha = sha256(S0)
    if verify_s0 and s0_sha != S0_SHA256:
        raise RuntimeError(f"active s0 SHA mismatch: {s0_sha} != {S0_SHA256}")

    src = Image.open(CANON).convert("RGB")
    crop = src.crop(IDENTITY_BOX)
    arr = np.array(crop)
    # Derived-copy-only cleanup: t1_s2 carries 1-2px horizontal upscaler streaks in the
    # black studio void (e.g. top-right y_rel~48-55). Replace ONLY isolated bright pixels
    # whose vertical +-3px neighbors are near-black (<8); never touches face/hair/hoodie.
    mx = arr.max(axis=2)
    up = np.zeros_like(mx)
    dn = np.zeros_like(mx)
    up[3:, :] = mx[:-3, :]
    dn[:-3, :] = mx[3:, :]
    streak = (mx > 18) & (mx < 170) & (up < 8) & (dn < 8)
    streak[:20, :] = False  # keep any crown flyaways near top edge
    cleaned = int(streak.sum())
    arr[streak] = 0
    crop = Image.fromarray(arr)
    chk = inspect_identity_crop(arr)
    chk["background_streak_px_cleaned"] = cleaned
    if not (chk["short_side_ge_512"] and chk["no_knee_or_foot_band"]):
        raise RuntimeError(f"identity crop failed pixel guard: {chk}")
    id_path = out_dir / "miya_identity_head_native520.png"
    crop.save(id_path, optimize=True)

    # Lossless byte copy of user-approved s0 so ref role paths live under one immutable folder.
    s0_copy = out_dir / "wild_leopard_s0_r729_costume_anchor.png"
    if not s0_copy.exists() or sha256(s0_copy) != s0_sha:
        s0_copy.write_bytes(S0.read_bytes())

    report = {
        "version": 4,
        "send_order": ["canon_t1_s2_readonly"],
        "r780_probe_lesson": "Full-body s0=R729 sent as Image 2 overrode Image 3 mannequin (upper_iou_vs_s0=0.9996); full-body s0 pixels stay OFFLINE.",
        "w18_w20_user_direction": (
            "Mannequins dropped by user ('Манекены отбрось в сторону'). W20/W20c active send stack = single read-only "
            "public/art/heroine_t1_s2.webp (canon gal-game art hand, Miya identity/proportions + her woven-backrest T-armrest "
            "streamer chair), default 848x1264 single-call model; s0 outfit (incl. black peep-toe platform booties) carried by text lock."
        ),
        "sources": {
            "canon_t1_s2": {"path": str(CANON.relative_to(ROOT)), "sha256": canon_sha, "modified": False},
            "s0_r729": {"path": str(S0.relative_to(ROOT)), "sha256": s0_sha, "user_approved": True, "modified": False},
        },
        "references": [
            {
                "image_index": 1,
                "role": "canon_identity_art_style_proportions_and_streamer_chair_readonly",
                "path": str(CANON.relative_to(ROOT)),
                "derived_from": None,
                "modified": False,
                "sha256": canon_sha,
                "send_as_pixel_ref": True,
                "active_waves": ["W20", "W20b", "W20c"],
                "carries": "Miya canonical face, 1:5.5 proportions, Japanese gal-game airbrushed lineart/shading, JET-BLACK hair pigment + her own woven-backrest T-armrest streamer chair",
            },
            {
                "image_index": None,
                "role": "identity_only",
                "path": display_path(id_path),
                "derived_from": "public/art/heroine_t1_s2.webp",
                "crop_box_xyxy": list(IDENTITY_BOX),
                "resampled": False,
                "sha256": sha256(id_path),
                "pixel_guard": chk,
                "send_as_pixel_ref": False,
                "active_waves": ["W18", "W19 (historical)"],
                "carries": "facial oval, jaw, eye/lash geometry, jet-black hair pigment, anime line/shading",
                "excluded_by_crop": ["bare raised M-knees", "bare feet", "low cushion hand", "right-edge armrest", "bottom-cut column"],
            },
            {
                "image_index": None,
                "role": "pose_camera_chair_geometry",
                "path_pattern": "deliverables/ecchi-siren-v46/drafts/day12_wild_leopard/layouts/mannequin_stand_<pose>.png",
                "generator": "scripts/build_pose_mannequin.py --standing",
                "carries": "standing/arched/side-bent/runway/lunge joint geometry (historical W17-W18 only)",
                "appearance_authority": False,
                "send_as_pixel_ref": False,
                "status": "dropped_by_user",
            },
            {
                "image_index": None,
                "role": "offline_ground_truth_costume_anchor",
                "path": display_path(s0_copy),
                "sha256": s0_sha,
                "send_as_pixel_ref": False,
                "blocked_by_preflight_rule": "fullbody_character_ref_sent",
                "carries": "offline visual ground truth for Wild Leopard costume/palette QC (incl. black peep-toe platform booties); text lock in leopard_canon.py carries exact s0 construction",
                "pose_authority": False,
            },
        ],
    }
    (out_dir / "refs_manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def refs_for_pose(pose: str, *, out_dir: Path = REFS, layouts_dir: Path = LAYOUTS) -> list[Path]:
    mannequin = layouts_dir / f"mannequin_{pose}.png"
    if not mannequin.exists():
        import build_pose_mannequin as bpm

        if pose not in bpm.STANDING_POSES:
            raise KeyError(f"unknown standing pose {pose!r}; choose from {list(bpm.STANDING_POSES)}")
        bpm.render_standing_pose(pose, layouts_dir)
    return [
        out_dir / "miya_identity_head_native520.png",
        mannequin,
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", type=Path, default=REFS)
    args = ap.parse_args()
    rep = build_refs(out_dir=args.out_dir)
    print(json.dumps({"identity": rep["references"][0]["pixel_guard"], "out": str(args.out_dir)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

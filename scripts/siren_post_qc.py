#!/usr/bin/env python3
"""Pixel-level post-generation QC for the 10-slot ecchi-siren set.

Two failure classes that text preflight & chroma-key audit cannot see:
  1. Silhouette cloning across slots (r234/r235/r236/r238/r230 all repeated heat_28's
     overhead arm oval: normalized upper-body alpha IoU 0.94-0.99).
  2. Disembodied extra limbs on front plates (r237 passed the hosted filter and key_plate
     but grew a third nylon leg + bare foot at bottom-right x=0.74..0.84, y=0.88..0.97).

Usage:
  python3 scripts/siren_post_qc.py plate IMG.webp --view front [--json-out out.json]
  python3 scripts/siren_post_qc.py set deliverables/ecchi-siren-v46/keyed [--max-cluster 2]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

CLONE_IOU_THRESHOLD = 0.92
MAX_DEFAULT_CLUSTER = 2


def load_rgba(path: Path) -> np.ndarray:
    return np.array(Image.open(path).convert("RGBA"))


def normalized_upper_mask(rgba: np.ndarray, upper_frac: float = 0.68, size: int = 128) -> np.ndarray:
    alpha = rgba[..., 3] > 96
    ys, xs = np.where(alpha)
    if len(ys) == 0:
        return np.zeros((size, size), dtype=bool)
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    cut = y0 + max(1, int((y1 - y0) * upper_frac))
    crop = alpha[y0:cut, x0 : x1 + 1].astype(np.uint8) * 255
    pil = Image.fromarray(crop).resize((size, size), Image.Resampling.BILINEAR)
    return np.array(pil) > 96


def mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = float(np.logical_and(a, b).sum())
    union = float(np.logical_or(a, b).sum())
    return inter / union if union else 0.0


def skin_components(rgba: np.ndarray, min_area: int = 700) -> tuple[int, int, list[dict[str, Any]]]:
    h, w = rgba.shape[:2]
    opaque = rgba[..., 3] > 96
    r = rgba[..., 0].astype(np.int16)
    g = rgba[..., 1].astype(np.int16)
    b = rgba[..., 2].astype(np.int16)
    skin = opaque & (r > 140) & (g > 85) & ((r - g) > 16) & ((r - b) > 8)
    # 8-connectivity flood fill via scipy if available, else pure numpy BFS on downsampled grid
    try:
        import cv2  # type: ignore

        n, _, st, cen = cv2.connectedComponentsWithStats(skin.astype(np.uint8), 8)
        items = [(int(st[i, 4]), st[i, :4].tolist(), cen[i].tolist()) for i in range(1, n)]
    except ImportError:
        try:
            from scipy import ndimage  # type: ignore

            lab, n = ndimage.label(skin, structure=np.ones((3, 3), dtype=int))
            items = []
            for i in range(1, n + 1):
                ys, xs = np.where(lab == i)
                items.append((int(len(ys)), [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)], [float(xs.mean()), float(ys.mean())]))
        except ImportError:
            from mask_components import connected_components

            items = [(c.area, [c.x, c.y, c.w, c.h], [c.cx, c.cy]) for c in connected_components(skin, connectivity=8)]
    out = []
    for area, (x, y, bw, bh), (cx, cy) in items:
        if area < min_area:
            continue
        out.append({
            "area_px": area,
            "cx": round(cx / w, 4),
            "cy": round(cy / h, 4),
            "x0": round(x / w, 4),
            "y0": round(y / h, 4),
            "x1": round((x + bw) / w, 4),
            "y1": round((y + bh) / h, 4),
        })
    out.sort(key=lambda d: -d["area_px"])
    return w, h, out


def lower_skin_symmetry(rgba: np.ndarray, y_start: float = 0.78) -> float:
    h, w = rgba.shape[:2]
    opaque = rgba[..., 3] > 96
    r, g, b = rgba[..., 0].astype(np.int16), rgba[..., 1].astype(np.int16), rgba[..., 2].astype(np.int16)
    skin = (opaque & (r > 140) & (g > 85) & ((r - g) > 16) & ((r - b) > 8))[int(h * y_start) :, :]
    return round(mask_iou(skin, skin[:, ::-1]), 4)


def audit_plate_pixels(path: Path, *, view: str = "auto", orphan_min_area: int = 1500) -> dict[str, Any]:
    rgba = load_rgba(path)
    w, h, comps = skin_components(rgba)
    issues: list[dict[str, str]] = []
    orphans = []
    if view == "front":
        # On a bilateral front seated plate, lower-quarter skin lives in the two central
        # thigh columns (cx ~0.30..0.70). A skin island in y>=0.80 at cx<=0.23 / cx>=0.77
        # is a disembodied foot/hand outside the thighs (r237: cx=0.79, cy=0.92, 6212px).
        for c in comps:
            if c["area_px"] >= orphan_min_area and c["cy"] >= 0.80 and (c["cx"] <= 0.23 or c["cx"] >= 0.77):
                if c["y1"] >= 0.93:
                    # Below seat-cushion hand height: stray bare foot (r237 y1=0.9715).
                    orphans.append(c)
                else:
                    # Hand braced on seat cushion edge (r245 y1=0.9098): warn, verify 2 arms.
                    issues.append({
                        "rule_id": "low_outer_hand_check",
                        "severity": "warn",
                        "message": f"Outer lower skin island at seat height (cx={c['cx']}, y1={c['y1']}) — verify it is a braced hand, not a stray limb.",
                        "fix": "Confirm exactly two arms/hands at 100% crop.",
                    })
        if orphans:
            issues.append({
                "rule_id": "front_orphan_limb",
                "severity": "block",
                "message": f"{len(orphans)} outer lower-quarter skin island(s) outside thigh columns: {orphans}",
                "fix": "Art-reject: disembodied extra limb (r237 pattern). Regenerate fresh; do not promote.",
            })
    sym = lower_skin_symmetry(rgba) if view == "front" else None
    if view == "front" and sym is not None and sym < 0.45:
        issues.append({
            "rule_id": "front_lower_asymmetry",
            "severity": "warn",
            "message": f"Lower-body skin left/right self-IoU {sym:.3f} < 0.45 — inspect for stray limb.",
            "fix": "Visually inspect bottom quarter at 100%.",
        })
    return {
        "image": str(path),
        "size": [w, h],
        "view": view,
        "passed": not any(i["severity"] == "block" for i in issues),
        "orphan_islands": orphans,
        "lower_skin_symmetry": sym,
        "issues": issues,
    }


def set_diversity(paths: list[Path], *, threshold: float = CLONE_IOU_THRESHOLD, max_cluster: int = MAX_DEFAULT_CLUSTER) -> dict[str, Any]:
    names = [p.stem for p in paths]
    masks = [normalized_upper_mask(load_rgba(p)) for p in paths]
    n = len(paths)
    matrix = [[0.0] * n for _ in range(n)]
    adj = {i: set() for i in range(n)}
    for i in range(n):
        for j in range(i, n):
            v = 1.0 if i == j else round(mask_iou(masks[i], masks[j]), 4)
            matrix[i][j] = matrix[j][i] = v
            if i != j and v >= threshold:
                adj[i].add(j)
                adj[j].add(i)
    clusters: list[list[str]] = []
    seen: set[int] = set()
    for i in range(n):
        if i in seen or not adj[i]:
            continue
        comp = []
        stack = [i]
        seen.add(i)
        while stack:
            u = stack.pop()
            comp.append(names[u])
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        if len(comp) > 1:
            clusters.append(sorted(comp))
    oversized = [c for c in clusters if len(c) > max_cluster]
    return {
        "threshold": threshold,
        "max_cluster": max_cluster,
        "count": n,
        "names": names,
        "iou_matrix": matrix,
        "clone_clusters": clusters,
        "oversized_clusters": oversized,
        "passed": not oversized,
        "distinct_silhouettes": n - sum(len(c) - 1 for c in clusters),
    }


def candidate_against_set(candidate: Path, existing: list[Path], *, threshold: float = CLONE_IOU_THRESHOLD, max_cluster: int = MAX_DEFAULT_CLUSTER) -> dict[str, Any]:
    cm = normalized_upper_mask(load_rgba(candidate))
    sims = {p.stem: round(mask_iou(cm, normalized_upper_mask(load_rgba(p))), 4) for p in existing}
    clones = sorted([k for k, v in sims.items() if v >= threshold])
    allowed = len(clones) < max_cluster
    return {
        "candidate": str(candidate),
        "max_iou": max(sims.values()) if sims else 0.0,
        "nearest": max(sims, key=sims.get) if sims else None,
        "existing_clones_at_or_above_threshold": clones,
        "passed": allowed,
        "reason": None if allowed else f"Already {len(clones)} slot(s) share upper silhouette IoU >= {threshold}: {clones} (max {max_cluster}).",
        "similarities": sims,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_plate = sub.add_parser("plate")
    p_plate.add_argument("image", type=Path)
    p_plate.add_argument("--view", choices=["front", "rear", "auto"], default="auto")
    p_plate.add_argument("--against-set", type=Path, nargs="*", default=[])
    p_plate.add_argument("--max-cluster", type=int, default=MAX_DEFAULT_CLUSTER)
    p_plate.add_argument("--json-out", type=Path)
    p_set = sub.add_parser("set")
    p_set.add_argument("dir", type=Path)
    p_set.add_argument("--max-cluster", type=int, default=MAX_DEFAULT_CLUSTER)
    p_set.add_argument("--threshold", type=float, default=CLONE_IOU_THRESHOLD)
    p_set.add_argument("--json-out", type=Path)
    args = ap.parse_args()

    if args.cmd == "plate":
        rep = audit_plate_pixels(args.image, view=args.view)
        if args.against_set:
            rep["diversity"] = candidate_against_set(args.image, args.against_set, max_cluster=args.max_cluster)
            if not rep["diversity"]["passed"]:
                rep["passed"] = False
                rep["issues"].append({"rule_id": "silhouette_clone_overflow", "severity": "block", "message": rep["diversity"]["reason"], "fix": "Use a distinct mannequin pose / gesture."})
    else:
        paths = sorted(args.dir.glob("*.webp"))
        rep = set_diversity(paths, threshold=args.threshold, max_cluster=args.max_cluster)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

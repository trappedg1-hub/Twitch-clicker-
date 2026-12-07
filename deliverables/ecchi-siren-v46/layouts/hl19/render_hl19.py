#!/usr/bin/env python3
"""HL19 dynamic wireframe-chair mannequins (848x1264 #00FF00) with full-length margin guard."""
from __future__ import annotations
import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
import build_pose_mannequin as bm

OUT = Path(__file__).resolve().parent
WIRE = (70.0, 72.0, 80.0)

SPECS = {
    "gyaru_spin_kneel": {
        "roll": -0.10, "pitch": 0.0,
        "cam": {"scale": 2220.0, "cx": 0.50, "cy": 0.47, "dist": 5.6},
        "j": {
            "pelvis": (0.04, 0.22, -0.06), "chest": (-0.06, -0.34, 0.02), "neck": (-0.10, -0.62, 0.04),
            "head": (-0.12, -0.88, 0.02), "head_rot": (0.04, -0.12, -0.14), "torso_rot": (0.05, 0.35, 0.12),
            "r_sh": (0.20, -0.40, 0.10), "r_el": (0.54, -0.64, 0.24), "r_wr": (0.32, -0.48, 0.26),
            "r_hand_dir": (-0.05, -0.04, 0.0), "r_hand_euler": (0.0, 0.0, 0.5),
            "l_sh": (-0.32, -0.38, -0.02), "l_el": (-0.56, -0.12, -0.14), "l_wr": (-0.66, 0.02, -0.22),
            "l_hand_dir": (-0.02, 0.06, -0.04), "l_hand_euler": (0.9, 0.0, 0.0),
            "l_hip": (-0.14, 0.24, -0.10), "l_kn": (-0.40, 0.55, -0.78), "l_an": (-0.48, 1.18, -0.70),
            "r_hip": (0.20, 0.24, -0.04), "r_kn": (0.24, 0.24, -0.32), "r_an": (0.30, 0.34, 0.26),
        },
    },
    "armrest_straddle_aori": {
        "roll": 0.08, "pitch": -0.16,
        "cam": {"scale": 2020.0, "cx": 0.50, "cy": 0.45, "dist": 4.9},
        "j": {
            "pelvis": (0.40, 0.00, -0.02), "chest": (0.14, -0.56, 0.10), "neck": (0.10, -0.84, 0.12),
            "head": (0.08, -1.10, 0.08), "head_rot": (0.10, -0.18, 0.10), "torso_rot": (-0.10, -0.25, -0.22),
            "l_sh": (-0.12, -0.62, 0.18), "l_el": (-0.46, -0.82, 0.36), "l_wr": (-0.66, -0.96, 0.42),
            "l_hand_dir": (-0.08, -0.02, 0.0), "l_hand_euler": (0.0, 0.0, 1.2),
            "r_sh": (0.36, -0.60, 0.04), "r_el": (0.62, -0.30, -0.10), "r_wr": (0.68, -0.02, -0.24),
            "r_hand_dir": (0.0, 0.06, -0.04), "r_hand_euler": (0.9, 0.0, 0.0),
            "l_hip": (0.28, 0.04, 0.04), "l_kn": (0.06, 0.38, -0.62), "l_an": (-0.08, 1.12, -0.70),
            "r_hip": (0.50, 0.04, -0.06), "r_kn": (0.34, 0.30, -0.86), "r_an": (0.26, 1.10, -1.18),
        },
    },
    "fukan_diagonal_arch": {
        "roll": -0.06, "pitch": 0.28,
        "cam": {"scale": 2180.0, "cx": 0.50, "cy": 0.47, "dist": 5.6},
        "j": {
            "pelvis": (0.18, 0.22, -0.10), "chest": (-0.22, -0.18, 0.18), "neck": (-0.34, -0.38, 0.28),
            "head": (-0.40, -0.64, 0.32), "head_rot": (-0.22, 0.10, 0.16), "torso_rot": (0.25, -0.15, 0.75),
            "l_sh": (-0.40, -0.24, 0.30), "l_el": (-0.68, -0.56, 0.36), "l_wr": (-0.72, -0.92, 0.40),
            "l_hand_dir": (-0.02, -0.08, 0.0), "l_hand_euler": (0.0, 0.0, 1.2),
            "r_sh": (-0.06, -0.22, 0.08), "r_el": (0.22, 0.00, -0.12), "r_wr": (0.40, 0.26, -0.30),
            "r_hand_dir": (0.04, 0.08, -0.04), "r_hand_euler": (1.1, 0.0, 0.0),
            "l_hip": (0.10, 0.26, -0.14), "l_kn": (0.18, 0.48, -0.80), "l_an": (0.10, 1.22, -0.92),
            "r_hip": (0.30, 0.24, -0.06), "r_kn": (0.68, 0.02, -0.18), "r_an": (0.72, 0.78, -0.24),
        },
    },
    "rear34_backrest_arch": {
        "roll": 0.07, "pitch": 0.12,
        "cam": {"scale": 2480.0, "cx": 0.50, "cy": 0.43, "dist": 5.4},
        "j": {
            "yaw": 2.85,
            "pelvis": (0.0, 0.04, -0.10), "chest": (0.0, -0.50, 0.06), "neck": (0.0, -0.76, 0.10),
            "head": (-0.04, -1.00, 0.08), "head_rot": (-0.06, 2.60, 0.10), "torso_rot": (0.24, 0.0, 0.0),
            "l_sh": (-0.27, -0.56, 0.02), "l_el": (-0.44, -0.72, -0.22), "l_wr": (-0.14, -0.84, -0.34),
            "l_hand_dir": (0.06, -0.04, -0.02), "l_hand_euler": (0.0, 0.0, 0.4),
            "r_sh": (0.27, -0.56, 0.02), "r_el": (0.46, -0.22, 0.22), "r_wr": (0.30, 0.10, 0.24),
            "r_hand_dir": (-0.04, 0.06, 0.04), "r_hand_euler": (1.0, 0.0, 0.0),
            "l_hip": (-0.18, 0.06, -0.08), "l_kn": (-0.24, 0.32, -0.32), "l_an": (-0.24, 0.42, 0.26),
            "r_hip": (0.18, 0.06, -0.08), "r_kn": (0.24, 0.32, -0.32), "r_an": (0.24, 0.42, 0.26),
        },
    },
    "cushion_crawl_close": {
        "roll": 0.10, "pitch": 0.18,
        "cam": {"scale": 2380.0, "cx": 0.50, "cy": 0.43, "dist": 5.0},
        "j": {
            "pelvis": (0.0, 0.06, 0.02), "chest": (0.0, -0.38, -0.42), "neck": (0.0, -0.62, -0.56),
            "head": (0.0, -0.86, -0.68), "head_rot": (0.18, 0.0, 0.0), "torso_rot": (-0.38, 0.0, 0.0),
            "l_sh": (-0.26, -0.42, -0.40), "l_el": (-0.34, -0.06, -0.52), "l_wr": (-0.22, 0.26, -0.62),
            "l_hand_dir": (0.02, 0.06, -0.06), "l_hand_euler": (1.2, 0.0, 0.0),
            "r_sh": (0.26, -0.42, -0.40), "r_el": (0.54, -0.56, -0.44), "r_wr": (0.32, -0.82, -0.62),
            "r_hand_dir": (-0.05, -0.04, 0.0), "r_hand_euler": (0.0, 0.0, -0.5),
            "l_hip": (-0.18, 0.08, 0.0), "l_kn": (-0.24, 0.28, -0.34), "l_an": (-0.24, 0.40, 0.26),
            "r_hip": (0.18, 0.08, 0.0), "r_kn": (0.24, 0.28, -0.34), "r_an": (0.24, 0.40, 0.26),
        },
    },
}

SPECS.update({
    "gyaru_lowrise_hippop": {
        "roll": -0.09, "pitch": 0.04,
        "cam": {"scale": 2100.0, "cx": 0.50, "cy": 0.46, "dist": 5.6},
        "j": {
            "pelvis": (0.10, 0.20, -0.18), "chest": (-0.10, -0.38, 0.06), "neck": (-0.14, -0.64, 0.08),
            "head": (-0.16, -0.90, 0.06), "head_rot": (-0.04, 0.10, -0.12), "torso_rot": (0.12, -0.25, 0.18),
            "l_sh": (-0.36, -0.44, 0.08), "l_el": (-0.60, -0.80, 0.18), "l_wr": (-0.26, -1.04, 0.14),
            "l_hand_dir": (0.08, -0.02, 0.0), "l_hand_euler": (0.0, 0.0, 1.3),
            "r_sh": (0.16, -0.44, 0.02), "r_el": (0.44, -0.12, -0.10), "r_wr": (0.32, 0.14, -0.24),
            "r_hand_dir": (-0.03, 0.06, -0.02), "r_hand_euler": (0.0, 0.0, 0.6),
            "l_hip": (-0.08, 0.22, -0.16), "l_kn": (-0.22, 0.68, -0.62), "l_an": (-0.28, 1.24, -0.66),
            "r_hip": (0.26, 0.22, -0.16), "r_kn": (0.54, -0.08, -0.56), "r_an": (0.64, -0.04, -0.22),
        },
    },
    "figure4_vinyl_aori": {
        "roll": 0.08, "pitch": -0.14,
        "cam": {"scale": 2050.0, "cx": 0.50, "cy": 0.45, "dist": 5.0},
        "j": {
            "pelvis": (0.02, 0.28, -0.20), "chest": (0.06, -0.32, 0.02), "neck": (0.08, -0.60, 0.06),
            "head": (0.10, -0.86, 0.04), "head_rot": (0.10, -0.12, 0.08), "torso_rot": (-0.08, -0.18, -0.06),
            "l_sh": (-0.22, -0.38, 0.08), "l_el": (-0.52, -0.56, 0.30), "l_wr": (-0.64, -0.78, 0.40),
            "l_hand_dir": (-0.06, -0.04, 0.0), "l_hand_euler": (0.0, 0.0, 1.2),
            "r_sh": (0.30, -0.38, 0.0), "r_el": (0.54, -0.12, -0.10), "r_wr": (0.64, 0.02, -0.22),
            "r_hand_dir": (0.0, 0.06, -0.04), "r_hand_euler": (0.9, 0.0, 0.0),
            "l_hip": (-0.16, 0.30, -0.18), "l_kn": (-0.20, 0.34, -0.92), "l_an": (-0.22, 1.10, -0.96),
            "r_hip": (0.20, 0.30, -0.18), "r_kn": (0.34, 0.06, -0.78), "r_an": (-0.06, 0.16, -1.02),
        },
    },
    "fukan_legover_satin": {
        "roll": -0.07, "pitch": 0.24,
        "cam": {"scale": 2120.0, "cx": 0.50, "cy": 0.46, "dist": 5.5},
        "j": {
            "pelvis": (-0.10, 0.28, -0.08), "chest": (-0.14, -0.32, 0.04), "neck": (-0.16, -0.60, 0.06),
            "head": (-0.18, -0.86, 0.04), "head_rot": (-0.16, 0.08, -0.08), "torso_rot": (0.10, 0.15, 0.06),
            "l_sh": (-0.40, -0.38, 0.06), "l_el": (-0.60, -0.72, 0.14), "l_wr": (-0.34, -0.94, 0.10),
            "l_hand_dir": (0.06, -0.04, 0.0), "l_hand_euler": (0.0, 0.0, 1.2),
            "r_sh": (0.10, -0.38, 0.02), "r_el": (0.34, -0.10, -0.08), "r_wr": (0.44, 0.18, -0.22),
            "r_hand_dir": (0.03, 0.07, -0.03), "r_hand_euler": (1.1, 0.0, 0.0),
            "l_hip": (-0.24, 0.30, -0.10), "l_kn": (-0.28, 0.34, -0.90), "l_an": (-0.30, 1.12, -0.94),
            "r_hip": (0.06, 0.30, -0.08), "r_kn": (0.62, 0.06, -0.18), "r_an": (0.70, 0.82, -0.22),
        },
    },
})


def wire_box(sc, cam, center, size, pitch, roll):
    cx, cy, cz = center
    sx, sy, sz = [s * 0.5 for s in size]
    corners = [(cx + x*sx, cy + y*sy, cz + z*sz) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    edges = [(i, j) for i in range(8) for j in range(i+1, 8) if bin(i ^ j).count("1") == 1]
    for i, j in edges:
        sc.capsule(xf(corners[i], pitch, roll), xf(corners[j], pitch, roll), 0.020, 0.020, WIRE, cam)


def xf(p, pitch, roll):
    v = bm.rot_xyz(np.asarray(p, dtype=float)[None, :], pitch, 0.0, roll)[0]
    return tuple(float(x) for x in v)


def render(name: str, spec: dict) -> dict:
    cam = dict(spec["cam"])
    pitch, roll = spec["pitch"], spec["roll"]
    j = {}
    for k, v in spec["j"].items():
        if isinstance(v, tuple) and len(v) == 3 and not k.endswith(("_rot", "_euler")):
            j[k] = xf(v, pitch, roll)
        else:
            j[k] = v

    # Margin guard: account for hair above crown (+0.28 above head center) and stiletto tip below ankle (+0.18).
    pts = []
    for k, v in j.items():
        if isinstance(v, tuple) and len(v) == 3 and not k.endswith(("_rot", "_euler")):
            pts.append(v)
            if k == "head":
                pts.append((v[0], v[1] - 0.28, v[2]))
            if k.endswith("_an"):
                pts.append((v[0], v[1] + 0.20, v[2]))
    pts = np.asarray(pts)
    for _ in range(12):
        sc = bm.Scene()
        p2, _ = sc._project(pts, cam)
        x0, y0 = p2.min(axis=0); x1, y1 = p2.max(axis=0)
        if x0 >= 72 and x1 <= bm.W - 72 and y0 >= 82 and y1 <= bm.H - 78:
            break
        cam["scale"] *= 0.94
        mid_y = (y0 + y1) * 0.5
        cam["cy"] = float(np.clip(cam.get("cy", 0.47) + (bm.H * 0.50 - mid_y) / bm.H * 0.5, 0.38, 0.56))
        mid_x = (x0 + x1) * 0.5
        cam["cx"] = float(np.clip(cam.get("cx", 0.50) + (bm.W * 0.50 - mid_x) / bm.W * 0.5, 0.44, 0.56))

    sc = bm.Scene()
    wire_box(sc, cam, (0.0, 0.42, 0.0), (1.06, 0.16, 0.85), pitch, roll)
    wire_box(sc, cam, (0.0, -0.42, 0.48), (0.88, 1.35, 0.12), pitch, roll)
    for sx in (-0.62, 0.62):
        wire_box(sc, cam, (sx, 0.04, -0.05), (0.20, 0.08, 0.48), pitch, roll)
        sc.capsule(xf((sx, 0.45, -0.05), pitch, roll), xf((sx, 0.06, -0.05), pitch, roll), 0.020, 0.020, WIRE, cam)
    sc.capsule(xf((0.0, 0.50, 0.0), pitch, roll), xf((0.0, 1.22, 0.0), pitch, roll), 0.020, 0.020, WIRE, cam)
    bm.add_body(sc, cam, j)
    out = OUT / f"mannequin_{name}_wire.png"
    sc.save(out)
    p2, _ = sc._project(pts, cam)
    return {"file": str(out.relative_to(OUT.parents[3])), "cam": cam, "bbox": [round(float(v), 1) for v in (*p2.min(axis=0), *p2.max(axis=0))]}


if __name__ == "__main__":
    (OUT / "poses_hl19.json").write_text(json.dumps(SPECS, indent=2) + "\n")
    for name, spec in SPECS.items():
        print(json.dumps({"pose": name, **render(name, spec)}))

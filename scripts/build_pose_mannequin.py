#!/usr/bin/env python3
"""Render clean neutral wooden artist's mannequin pose references on flat #00FF00.

Implements the YouMind `game-asset` technique ("Lock Face and Pose with Mannequin
Reference", id 37772): Image 2 carries ONLY body pose, hand assignment and camera
framing — zero wardrobe aperture, zero facial identity, zero real-person photo.

Pure numpy z-buffer rasterizer: Lambertian-shaded ellipsoids + tapered capsules,
blank oval head, mitten hands with thumb, charcoal chair proxy. 848x1264, <1s, 0 model calls.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

W, H = 848, 1264


def rot_xyz(p: np.ndarray, rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> np.ndarray:
    cx, sx = np.cos(rx), np.sin(rx)
    cy, sy = np.cos(ry), np.sin(ry)
    cz, sz = np.cos(rz), np.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return p @ (Rz @ Ry @ Rx).T


class Scene:
    def __init__(self, w: int = W, h: int = H) -> None:
        self.w, self.h = w, h
        self.rgb = np.zeros((h, w, 3), dtype=np.float32)
        self.rgb[..., 1] = 255.0
        self.zbuf = np.full((h, w), np.inf, dtype=np.float32)
        self.light = np.array([-0.45, -0.65, -0.75], dtype=np.float32)
        self.light /= np.linalg.norm(self.light)

    def _project(self, pts: np.ndarray, cam: dict) -> tuple[np.ndarray, np.ndarray]:
        scale = cam.get("scale", 560.0)
        cx = self.w * cam.get("cx", 0.5)
        cy = self.h * cam.get("cy", 0.50)
        depth = pts[:, 2] + cam.get("dist", 6.0)
        sx = cx + pts[:, 0] * scale / depth
        sy = cy + pts[:, 1] * scale / depth
        return np.stack([sx, sy], axis=1), depth

    def ellipsoid(self, center, radii, color, cam, rot=(0.0, 0.0, 0.0), lat=14, lon=24) -> None:
        u = np.linspace(0, np.pi, lat + 1)
        v = np.linspace(0, 2 * np.pi, lon, endpoint=False)
        verts, norms = [], []
        for i in range(lat):
            for j in range(lon):
                quad = [(i, j), (i + 1, j), (i + 1, (j + 1) % lon), (i, (j + 1) % lon)]
                pts, nrm = [], []
                for a, b in quad:
                    n = np.array([np.sin(u[a]) * np.cos(v[b]), np.cos(u[a]), np.sin(u[a]) * np.sin(v[b])])
                    lp = n * np.asarray(radii)
                    rn = rot_xyz((n / np.asarray(radii))[None, :], *rot)[0]
                    rn /= max(1e-6, np.linalg.norm(rn))
                    wp = rot_xyz(lp[None, :], *rot)[0] + np.asarray(center)
                    pts.append(wp)
                    nrm.append(rn)
                self._poly(np.array(pts), np.mean(nrm, axis=0), color, cam)

    def capsule(self, a, b, r0: float, r1: float, color, cam, sides: int = 16, rings: int = 4) -> None:
        a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
        axis = b - a
        length = max(1e-6, np.linalg.norm(axis))
        d = axis / length
        tmp = np.array([1.0, 0.0, 0.0]) if abs(d[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        u = np.cross(d, tmp)
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        ring_dirs = np.outer(np.cos(ang), u) + np.outer(np.sin(ang), v)
        for k in range(rings):
            t0, t1 = k / rings, (k + 1) / rings
            c0 = a + axis * t0
            c1 = a + axis * t1
            rad0, rad1 = r0 + (r1 - r0) * t0, r0 + (r1 - r0) * t1
            for j in range(sides):
                n0, n1 = ring_dirs[j], ring_dirs[(j + 1) % sides]
                pts = np.array([c0 + n0 * rad0, c1 + n0 * rad1, c1 + n1 * rad1, c0 + n1 * rad0])
                nrm = (n0 + n1) * 0.5
                nrm /= np.linalg.norm(nrm)
                self._poly(pts, nrm, color, cam)
        self.ellipsoid(a, (r0, r0, r0), color, cam, lat=8, lon=12)
        self.ellipsoid(b, (r1, r1, r1), color, cam, lat=8, lon=12)

    def box(self, center, size, color, cam) -> None:
        cx, cy, cz = center
        sx, sy, sz = [s * 0.5 for s in size]
        faces = [
            ([(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], (0, 0, 1)),
            ([(-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)], (0, 0, -1)),
            ([(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)], (0, 1, 0)),
            ([(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)], (0, -1, 0)),
            ([(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)], (1, 0, 0)),
            ([(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)], (-1, 0, 0)),
        ]
        for corners, nrm in faces:
            pts = np.array([(cx + x * sx, cy + y * sy, cz + z * sz) for x, y, z in corners])
            self._poly(pts, np.asarray(nrm, dtype=float), color, cam)

    def _poly(self, pts: np.ndarray, normal: np.ndarray, color, cam) -> None:
        p2, z = self._project(pts, cam)
        x0 = max(0, int(np.floor(p2[:, 0].min())))
        x1 = min(self.w - 1, int(np.ceil(p2[:, 0].max())))
        y0 = max(0, int(np.floor(p2[:, 1].min())))
        y1 = min(self.h - 1, int(np.ceil(p2[:, 1].max())))
        if x1 < x0 or y1 < y0:
            return
        # Split quad into two triangles for planar barycentric z
        tris = [(0, 1, 2), (0, 2, 3)]
        diff = max(0.0, float(-np.dot(normal, self.light)))
        shade = 0.56 + 0.44 * diff
        rim = max(0.0, float(-np.dot(normal, np.array([0.75, 0.1, 0.6])))) ** 2 * 0.12
        col = np.clip(np.asarray(color, dtype=float) * shade + np.array([225, 200, 235]) * (rim * 0.5), 0, 255)
        yy, xx = np.mgrid[y0 : y1 + 1, x0 : x1 + 1]
        for i, j, k in tris:
            a2, b2, c2 = p2[i], p2[j], p2[k]
            den = (b2[1] - c2[1]) * (a2[0] - c2[0]) + (c2[0] - b2[0]) * (a2[1] - c2[1])
            if abs(den) < 1e-6:
                continue
            w0 = ((b2[1] - c2[1]) * (xx - c2[0]) + (c2[0] - b2[0]) * (yy - c2[1])) / den
            w1 = ((c2[1] - a2[1]) * (xx - c2[0]) + (a2[0] - c2[0]) * (yy - c2[1])) / den
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not inside.any():
                continue
            invz = w0 / z[i] + w1 / z[j] + w2 / z[k]
            zz = 1.0 / np.maximum(invz, 1e-6)
            sub_z = self.zbuf[y0 : y1 + 1, x0 : x1 + 1]
            mask = inside & (zz < sub_z)
            sub_z[mask] = zz[mask]
            self.rgb[y0 : y1 + 1, x0 : x1 + 1][mask] = col

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(self.rgb.astype(np.uint8)).save(path)


WOOD = (232.0, 202.0, 166.0)
JOINT = (176.0, 152.0, 126.0)
CHAIR = (52.0, 54.0, 60.0)


def add_chair(sc: Scene, cam: dict) -> None:
    sc.box((0.0, 0.42, 0.0), (1.06, 0.16, 0.85), CHAIR, cam)          # seat cushion
    sc.box((0.0, -0.42, 0.48), (0.88, 1.35, 0.12), CHAIR, cam)       # backrest
    sc.box((-0.62, 0.04, -0.05), (0.20, 0.08, 0.48), CHAIR, cam)     # left T-armrest
    sc.box((0.62, 0.04, -0.05), (0.20, 0.08, 0.48), CHAIR, cam)      # right T-armrest
    sc.capsule((-0.62, 0.45, -0.05), (-0.62, 0.06, -0.05), 0.035, 0.035, CHAIR, cam)
    sc.capsule((0.62, 0.45, -0.05), (0.62, 0.06, -0.05), 0.035, 0.035, CHAIR, cam)


def add_full_chair(
    sc: Scene,
    cam: dict,
    *,
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw: float = 0.0,
    floor_y: float = 1.60,
) -> None:
    """Natural-scale streamer chair drawn ENTIRELY: rail, T-arms, empty cushion, ONE column, whole disc.

    Root-cause fix vs `add_chair`: the 16 seated close-ups omitted pedestal & base, so zero
    full-body references showed where the single central column ends. Here the disc rests
    on the same floor plane (`floor_y`) as both stiletto heels.
    """
    ox, oy, oz = origin

    def P(x: float, y: float, z: float) -> tuple[float, float, float]:
        v = rot_xyz(np.array([[x, y, z]], dtype=float), 0.0, yaw, 0.0)[0]
        return (float(v[0] + ox), float(v[1] + oy), float(v[2] + oz))

    sc.box(P(0.0, 0.42, 0.0), (1.06, 0.16, 0.85), CHAIR, cam)               # unoccupied seat cushion
    sc.box(P(0.0, -0.17, 0.48), (0.88, 1.16, 0.12), CHAIR, cam)             # backrest, top rail y=-0.75 (anti-throne)
    for sx in (-0.62, 0.62):
        sc.box(P(sx, 0.08, -0.05), (0.20, 0.08, 0.48), CHAIR, cam)          # T-armrest pad
        sc.capsule(P(sx, 0.44, -0.05), P(sx, 0.12, -0.05), 0.032, 0.032, CHAIR, cam)
    # Under-seat hub + ONE central cylindrical pedestal + WHOLE flat round floor disc.
    # NOTE: capsule() adds spherical end-caps of radius r, so capsule(r=0.46) would draw
    # a giant ball ("wheel"); an oblate Y-symmetric ellipsoid is a true flat disc.
    sc.box(P(0.0, 0.52, 0.04), (0.34, 0.08, 0.30), CHAIR, cam)
    disc_top = floor_y - 0.07
    sc.capsule(P(0.0, 0.54, 0.04), P(0.0, disc_top, 0.04), 0.050, 0.055, CHAIR, cam)
    sc.ellipsoid(P(0.0, floor_y - 0.035, 0.04), (0.46, 0.035, 0.46), CHAIR, cam, lat=8, lon=28)
    sc.ellipsoid(P(0.0, disc_top, 0.04), (0.11, 0.035, 0.11), CHAIR, cam, lat=6, lon=16)


def apply_yaw(j: dict) -> dict:
    """Rotate all joint vectors and Y-eulers around world Y so front poses can face away."""
    yaw = float(j.get("yaw", 0.0))
    if not yaw:
        return j
    out: dict = {}
    for k, v in j.items():
        if k == "yaw":
            out[k] = v
        elif isinstance(v, (tuple, list)) and len(v) == 3:
            if k.endswith(("_rot", "_euler")):
                out[k] = (float(v[0]), float(v[1]) + yaw, float(v[2]))
            else:
                out[k] = tuple(float(x) for x in rot_xyz(np.asarray(v, dtype=float)[None, :], 0.0, yaw, 0.0)[0])
        else:
            out[k] = v
    return out


def add_body(sc: Scene, cam: dict, j: dict) -> None:
    j = apply_yaw(j)
    # torso from pelvis -> chest -> neck -> blank oval head
    sc.ellipsoid(j["pelvis"], (0.27, 0.18, 0.20), WOOD, cam)
    mid = (np.asarray(j["pelvis"]) + np.asarray(j["chest"])) * 0.5
    lean = j.get("torso_rot", (0.0, 0.0, 0.0))
    sc.ellipsoid(mid, (0.22, 0.36, 0.17), WOOD, cam, rot=lean)
    sc.ellipsoid(j["chest"], (0.27, 0.21, 0.19), WOOD, cam, rot=lean)
    sc.capsule(j["chest"], j["neck"], 0.10, 0.09, WOOD, cam)
    sc.ellipsoid(j["head"], (0.155, 0.20, 0.165), WOOD, cam, rot=j.get("head_rot", (0.0, 0.0, 0.0)))
    for side in ("l", "r"):
        sc.capsule(j[f"{side}_sh"], j[f"{side}_el"], 0.085, 0.070, WOOD, cam)
        sc.ellipsoid(j[f"{side}_el"], (0.072, 0.072, 0.072), JOINT, cam)
        sc.capsule(j[f"{side}_el"], j[f"{side}_wr"], 0.068, 0.050, WOOD, cam)
        sc.ellipsoid(j[f"{side}_wr"], (0.052, 0.052, 0.052), JOINT, cam)
        hand_dir = np.asarray(j.get(f"{side}_hand_dir", j.get(f"{side}_hand_rot", (0.0, 0.0, 0.0))))
        palm = np.asarray(j[f"{side}_wr"]) + hand_dir * 0.5
        sc.ellipsoid(palm, (0.050, 0.095, 0.035), WOOD, cam, rot=j.get(f"{side}_hand_euler", (0.0, 0.0, 0.0)))
        thumb = palm + np.asarray(j.get(f"{side}_thumb", (0.05 if side == "l" else -0.05, -0.04, -0.02)))
        sc.capsule(palm, thumb, 0.024, 0.020, WOOD, cam)
        if j.get(f"{side}_index_to"):
            sc.capsule(palm, j[f"{side}_index_to"], 0.020, 0.016, WOOD, cam)
        sc.capsule(j[f"{side}_hip"], j[f"{side}_kn"], 0.155, 0.110, WOOD, cam)
        sc.ellipsoid(j[f"{side}_kn"], (0.112, 0.112, 0.112), JOINT, cam)
        sc.capsule(j[f"{side}_kn"], j[f"{side}_an"], 0.105, 0.062, WOOD, cam)
        sc.ellipsoid(np.asarray(j[f"{side}_an"]) + np.array([0.0, 0.02, -0.12]), (0.09, 0.07, 0.17), WOOD, cam)
        if j.get("high_heels"):
            # Arched instep + needle heel touching the same floor plane as the chair disc.
            an = np.asarray(j[f"{side}_an"], dtype=float)
            yaw = float(j.get("yaw", 0.0))
            fwd = rot_xyz(np.array([[0.0, 0.0, -1.0]]), 0.0, yaw, 0.0)[0]
            toe = an + np.array([0.0, 0.10, 0.0]) + fwd * 0.21
            heel = an + np.array([0.0, 0.16, 0.0]) - fwd * 0.03
            sc.ellipsoid(an + np.array([0.0, 0.055, 0.0]) + fwd * 0.11, (0.075, 0.065, 0.15), WOOD, cam, rot=(0.35, yaw, 0.0))
            sc.capsule(an + np.array([0.0, 0.02, 0.0]) - fwd * 0.03, heel, 0.022, 0.016, WOOD, cam, sides=10, rings=2)


POSES: dict[str, dict] = {
    # 1. Forward lean, right index finger pushing low glasses up nose bridge, left palm on armrest
    "glasses_push": {
        "cam": {"scale": 3150.0, "cx": 0.50, "cy": 0.70, "dist": 5.4},
        "j": {
            "pelvis": (0.0, 0.30, -0.05), "chest": (0.0, -0.32, -0.30), "neck": (0.0, -0.60, -0.40),
            "head": (0.0, -0.86, -0.46), "head_rot": (-0.10, 0.0, 0.0), "torso_rot": (-0.22, 0.0, 0.0),
            "l_sh": (-0.27, -0.40, -0.26), "l_el": (-0.50, -0.06, -0.18), "l_wr": (-0.62, 0.00, -0.18),
            "l_hand_dir": (-0.08, 0.02, -0.10), "l_hand_euler": (0.0, 0.0, 1.57),
            "r_sh": (0.27, -0.40, -0.26), "r_el": (0.52, -0.12, -0.38), "r_wr": (0.22, -0.74, -0.66),
            "r_hand_dir": (-0.10, -0.12, 0.02), "r_hand_euler": (0.0, 0.0, -0.55),
            "r_index_to": (0.03, -0.84, -0.68),
            "l_hip": (-0.20, 0.32, -0.05), "l_kn": (-0.16, 0.36, -0.95), "l_an": (-0.16, 1.10, -0.92),
            "r_hip": (0.20, 0.32, -0.05), "r_kn": (0.16, 0.36, -0.95), "r_an": (0.16, 1.10, -0.92),
        },
    },
    # 2. Sideways recline onto right T-armrest, left fingers hooking tie knot at throat
    "tie_hook_lean": {
        "cam": {"scale": 3100.0, "cx": 0.50, "cy": 0.70, "dist": 5.6},
        "j": {
            "pelvis": (-0.08, 0.30, 0.0), "chest": (0.28, -0.28, 0.06), "neck": (0.38, -0.56, 0.02),
            "head": (0.34, -0.83, -0.06), "head_rot": (0.0, 0.0, 0.18), "torso_rot": (0.0, 0.0, -0.35),
            "r_sh": (0.46, -0.34, 0.08), "r_el": (0.62, 0.00, -0.02), "r_wr": (0.80, -0.28, -0.28),
            "r_hand_dir": (-0.04, -0.10, -0.04), "r_hand_euler": (-0.5, 0.0, 0.4),
            "l_sh": (-0.08, -0.38, 0.02), "l_el": (-0.34, 0.02, -0.22), "l_wr": (0.22, -0.54, -0.28),
            "l_hand_dir": (0.06, -0.10, 0.0), "l_hand_euler": (0.0, 0.0, 0.5),
            "l_hip": (-0.28, 0.32, 0.0), "l_kn": (-0.42, 0.40, -0.88), "l_an": (-0.52, 1.12, -0.80),
            "r_hip": (0.12, 0.32, 0.0), "r_kn": (-0.20, 0.38, -0.92), "r_an": (-0.28, 1.10, -0.84),
        },
    },
    # 3. Perched on cushion edge leaning forward, elbows on pressed knees, fingers laced under chin
    "elbows_on_knees": {
        "cam": {"scale": 3350.0, "cx": 0.50, "cy": 0.73, "dist": 5.4},
        "j": {
            "pelvis": (0.0, 0.34, -0.18), "chest": (0.0, -0.18, -0.62), "neck": (0.0, -0.42, -0.78),
            "head": (0.0, -0.64, -0.90), "head_rot": (0.12, 0.0, 0.0), "torso_rot": (-0.52, 0.0, 0.0),
            "l_sh": (-0.26, -0.26, -0.56), "l_el": (-0.18, 0.30, -0.98), "l_wr": (-0.08, -0.46, -1.02),
            "l_hand_dir": (0.07, -0.07, 0.0), "l_hand_euler": (0.0, 0.0, -0.6),
            "r_sh": (0.26, -0.26, -0.56), "r_el": (0.18, 0.30, -0.98), "r_wr": (0.08, -0.46, -1.02),
            "r_hand_dir": (-0.07, -0.07, 0.0), "r_hand_euler": (0.0, 0.0, 0.6),
            "l_hip": (-0.19, 0.34, -0.18), "l_kn": (-0.17, 0.36, -1.00), "l_an": (-0.17, 1.12, -0.96),
            "r_hip": (0.19, 0.34, -0.18), "r_kn": (0.17, 0.36, -1.00), "r_an": (0.17, 1.12, -0.96),
        },
    },
    # 4. Three-quarter twist toward viewer's left, right hand brushing hair behind ear, left on thigh welt
    "hair_tuck_34": {
        "cam": {"scale": 3150.0, "cx": 0.50, "cy": 0.70, "dist": 5.5},
        "j": {
            "pelvis": (0.04, 0.30, 0.0), "chest": (-0.06, -0.32, -0.06), "neck": (-0.08, -0.60, -0.08),
            "head": (-0.10, -0.86, -0.12), "head_rot": (0.0, -0.18, -0.08), "torso_rot": (0.0, -0.30, 0.08),
            "r_sh": (0.26, -0.40, -0.18), "r_el": (0.42, -0.66, -0.10), "r_wr": (0.14, -0.86, -0.22),
            "r_hand_dir": (-0.06, -0.08, 0.04),
            "l_sh": (-0.30, -0.36, 0.04), "l_el": (-0.42, 0.04, -0.30), "l_wr": (-0.24, 0.36, -0.76),
            "l_hand_dir": (0.06, 0.02, -0.10), "l_hand_euler": (1.2, 0.0, 0.0),
            "l_hip": (-0.16, 0.32, 0.0), "l_kn": (-0.22, 0.36, -0.94), "l_an": (-0.24, 1.10, -0.90),
            "r_hip": (0.24, 0.32, 0.0), "r_kn": (0.18, 0.36, -0.94), "r_an": (0.18, 1.10, -0.90),
        },
    },
    # 5. Perched forward on cushion edge, left palm braced behind hip arching ribcage open,
    #    right hand resting along her outer thigh near the hiked skirt hem
    "edge_arch_back": {
        "cam": {"scale": 3150.0, "cx": 0.50, "cy": 0.70, "dist": 5.5},
        "j": {
            "pelvis": (0.04, 0.30, -0.22), "chest": (-0.04, -0.36, 0.06), "neck": (-0.04, -0.62, 0.10),
            "head": (-0.02, -0.88, 0.06), "head_rot": (-0.06, 0.08, -0.10), "torso_rot": (0.20, 0.0, 0.0),
            "l_sh": (-0.30, -0.40, 0.08), "l_el": (-0.42, -0.02, 0.22), "l_wr": (-0.40, 0.36, 0.14),
            "l_hand_dir": (0.0, 0.08, -0.06), "l_hand_euler": (0.9, 0.0, 0.0),
            "r_sh": (0.26, -0.40, 0.04), "r_el": (0.38, 0.02, -0.18), "r_wr": (0.28, 0.36, -0.58),
            "r_hand_dir": (-0.02, 0.08, -0.08), "r_hand_euler": (1.2, 0.0, 0.0),
            "l_hip": (-0.16, 0.32, -0.22), "l_kn": (-0.17, 0.36, -1.08), "l_an": (-0.18, 1.12, -1.02),
            "r_hip": (0.22, 0.32, -0.22), "r_kn": (0.18, 0.36, -1.08), "r_an": (0.18, 1.12, -1.02),
        },
    },
    # 6. Seated angled slightly, left elbow propped on left armrest with index fingertip at chin,
    #    right forearm resting across lap, head tilted playfully
    "chin_finger": {
        "cam": {"scale": 3200.0, "cx": 0.50, "cy": 0.71, "dist": 5.5},
        "j": {
            "pelvis": (0.06, 0.30, 0.0), "chest": (-0.10, -0.32, -0.06), "neck": (-0.14, -0.60, -0.08),
            "head": (-0.16, -0.86, -0.12), "head_rot": (0.0, 0.0, -0.16), "torso_rot": (0.0, 0.0, 0.14),
            "l_sh": (-0.36, -0.38, -0.04), "l_el": (-0.60, 0.00, -0.06), "l_wr": (-0.30, -0.66, -0.28),
            "l_hand_dir": (0.05, -0.08, 0.0), "l_hand_euler": (0.0, 0.0, 0.5),
            "l_index_to": (-0.15, -0.70, -0.30),
            "r_sh": (0.16, -0.40, -0.08), "r_el": (0.34, 0.02, -0.26), "r_wr": (-0.14, 0.26, -0.50),
            "r_hand_dir": (-0.10, 0.02, -0.02), "r_hand_euler": (0.0, 0.0, 1.3),
            "l_hip": (-0.12, 0.32, 0.0), "l_kn": (-0.18, 0.36, -0.96), "l_an": (-0.20, 1.10, -0.90),
            "r_hip": (0.24, 0.32, 0.0), "r_kn": (0.16, 0.36, -0.96), "r_an": (0.16, 1.10, -0.90),
        },
    },
    # 7. Editorial crossed legs: left thigh crossed over right knee, pelvis angled, chest to camera
    "crossed_legs_editorial": {
        "cam": {"scale": 3150.0, "cx": 0.50, "cy": 0.70, "dist": 5.5},
        "j": {
            "pelvis": (0.05, 0.28, -0.04), "chest": (-0.05, -0.34, -0.04), "neck": (-0.06, -0.60, -0.06),
            "head": (-0.08, -0.86, -0.10), "head_rot": (0.0, 0.10, -0.08), "torso_rot": (0.0, 0.18, 0.04),
            "r_sh": (0.22, -0.40, -0.10), "r_el": (0.58, 0.00, -0.08), "r_wr": (0.44, -0.02, -0.34),
            "r_hand_dir": (-0.06, 0.02, -0.08), "r_hand_euler": (0.6, 0.0, 0.4),
            "l_sh": (-0.32, -0.38, 0.02), "l_el": (-0.58, 0.00, -0.04), "l_wr": (-0.08, 0.14, -0.72),
            "l_hand_dir": (0.06, 0.04, -0.06), "l_hand_euler": (1.1, 0.0, 0.0),
            "r_hip": (0.22, 0.30, -0.04), "r_kn": (0.14, 0.36, -0.94), "r_an": (0.10, 1.12, -0.88),
            "l_hip": (-0.14, 0.30, -0.04), "l_kn": (0.10, 0.12, -0.96), "l_an": (0.22, 0.86, -1.04),
        },
    },
    # 8. Tall kneel on seat cushion facing camera, palms on waist, elbows out, lumbar arched
    "kneel_tall_waist": {
        "cam": {"scale": 3150.0, "cx": 0.50, "cy": 0.66, "dist": 5.5},
        "j": {
            "pelvis": (0.0, -0.06, -0.20), "chest": (0.0, -0.62, 0.02), "neck": (0.0, -0.88, 0.04),
            "head": (0.0, -1.12, -0.02), "head_rot": (-0.10, 0.0, 0.0), "torso_rot": (0.18, 0.0, 0.0),
            "l_sh": (-0.27, -0.66, 0.02), "l_el": (-0.52, -0.30, -0.04), "l_wr": (-0.22, -0.10, -0.22),
            "l_hand_dir": (0.06, 0.04, 0.0), "l_hand_euler": (0.0, 0.0, -0.8),
            "r_sh": (0.27, -0.66, 0.02), "r_el": (0.52, -0.30, -0.04), "r_wr": (0.22, -0.10, -0.22),
            "r_hand_dir": (-0.06, 0.04, 0.0), "r_hand_euler": (0.0, 0.0, 0.8),
            "l_hip": (-0.18, -0.02, -0.18), "l_kn": (-0.18, 0.36, -0.30), "l_an": (-0.18, 0.42, 0.30),
            "r_hip": (0.18, -0.02, -0.18), "r_kn": (0.18, 0.36, -0.30), "r_an": (0.18, 0.42, 0.30),
        },
    },
    # 9. Both hands gripping front tips of T-armrests, leaning forward, shoulders rolled inward
    "armrest_grip_forward": {
        "cam": {"scale": 3200.0, "cx": 0.50, "cy": 0.70, "dist": 5.4},
        "j": {
            "pelvis": (0.0, 0.30, -0.10), "chest": (0.0, -0.28, -0.38), "neck": (0.0, -0.54, -0.46),
            "head": (0.0, -0.80, -0.52), "head_rot": (-0.14, 0.0, 0.0), "torso_rot": (-0.28, 0.0, 0.0),
            "l_sh": (-0.25, -0.34, -0.34), "l_el": (-0.46, -0.02, -0.28), "l_wr": (-0.62, 0.02, -0.30),
            "l_hand_dir": (-0.02, 0.06, -0.04), "l_hand_euler": (0.9, 0.0, 0.0),
            "r_sh": (0.25, -0.34, -0.34), "r_el": (0.46, -0.02, -0.28), "r_wr": (0.62, 0.02, -0.30),
            "r_hand_dir": (0.02, 0.06, -0.04), "r_hand_euler": (0.9, 0.0, 0.0),
            "l_hip": (-0.18, 0.32, -0.10), "l_kn": (-0.17, 0.36, -0.98), "l_an": (-0.17, 1.12, -0.94),
            "r_hip": (0.18, 0.32, -0.10), "r_kn": (0.17, 0.36, -0.98), "r_an": (0.17, 1.12, -0.94),
        },
    },
    # 10. Spiral torsion: left arm stretched along top rail of backrest behind shoulders, chest open
    "backrest_arm_torsion": {
        "cam": {"scale": 3150.0, "cx": 0.50, "cy": 0.70, "dist": 5.5},
        "j": {
            "pelvis": (-0.04, 0.30, 0.0), "chest": (0.08, -0.32, 0.04), "neck": (0.10, -0.60, 0.02),
            "head": (0.08, -0.86, -0.06), "head_rot": (0.0, -0.22, 0.08), "torso_rot": (0.0, -0.35, -0.06),
            "l_sh": (-0.18, -0.38, 0.14), "l_el": (-0.48, -0.44, 0.30), "l_wr": (-0.66, -0.40, 0.40),
            "l_hand_dir": (-0.08, 0.02, 0.02), "l_hand_euler": (0.0, 0.0, 1.2),
            "r_sh": (0.32, -0.38, -0.06), "r_el": (0.52, -0.02, -0.14), "r_wr": (0.62, 0.02, -0.24),
            "r_hand_dir": (0.02, 0.05, -0.04), "r_hand_euler": (0.9, 0.0, 0.0),
            "l_hip": (-0.20, 0.32, 0.0), "l_kn": (-0.22, 0.36, -0.94), "l_an": (-0.24, 1.10, -0.90),
            "r_hip": (0.16, 0.32, 0.0), "r_kn": (0.12, 0.36, -0.94), "r_an": (0.12, 1.10, -0.90),
        },
    },
    # 11. Asymmetric single-arm drape over crown, opposite hand on waist, deep S-curve
    "single_arm_crown_s": {
        "cam": {"scale": 3150.0, "cx": 0.50, "cy": 0.71, "dist": 5.5},
        "j": {
            "pelvis": (0.10, 0.30, 0.0), "chest": (-0.10, -0.32, -0.02), "neck": (-0.14, -0.60, -0.02),
            "head": (-0.14, -0.86, -0.06), "head_rot": (0.0, 0.0, -0.12), "torso_rot": (0.0, 0.0, 0.18),
            "l_sh": (-0.38, -0.38, 0.0), "l_el": (-0.46, -0.86, 0.02), "l_wr": (0.02, -1.04, -0.04),
            "l_hand_dir": (0.10, 0.02, 0.0), "l_hand_euler": (0.0, 0.0, 1.4),
            "r_sh": (0.16, -0.40, -0.04), "r_el": (0.44, -0.08, -0.10), "r_wr": (0.24, 0.12, -0.22),
            "r_hand_dir": (-0.06, 0.04, 0.0), "r_hand_euler": (0.0, 0.0, 0.8),
            "l_hip": (-0.08, 0.32, 0.0), "l_kn": (-0.14, 0.36, -0.94), "l_an": (-0.16, 1.10, -0.90),
            "r_hip": (0.28, 0.32, 0.0), "r_kn": (0.18, 0.36, -0.94), "r_an": (0.18, 1.10, -0.90),
        },
    },
    # 12. Tripod lean-back: palms flat on seat cushion beside hips, ribcage lifted, chin up
    "tripod_lean_back": {
        "cam": {"scale": 3180.0, "cx": 0.50, "cy": 0.70, "dist": 5.5},
        "j": {
            "pelvis": (0.0, 0.30, -0.26), "chest": (0.0, -0.28, 0.04), "neck": (0.0, -0.54, 0.12),
            "head": (0.0, -0.80, 0.14), "head_rot": (-0.18, 0.0, 0.0), "torso_rot": (0.22, 0.0, 0.0),
            "l_sh": (-0.27, -0.32, 0.06), "l_el": (-0.40, 0.04, 0.12), "l_wr": (-0.36, 0.38, 0.02),
            "l_hand_dir": (0.0, 0.06, -0.10), "l_hand_euler": (1.3, 0.0, 0.0),
            "r_sh": (0.27, -0.32, 0.06), "r_el": (0.40, 0.04, 0.12), "r_wr": (0.36, 0.38, 0.02),
            "r_hand_dir": (0.0, 0.06, -0.10), "r_hand_euler": (1.3, 0.0, 0.0),
            "l_hip": (-0.18, 0.32, -0.24), "l_kn": (-0.17, 0.38, -1.04), "l_an": (-0.17, 1.12, -1.02),
            "r_hip": (0.18, 0.32, -0.24), "r_kn": (0.17, 0.38, -1.04), "r_an": (0.17, 1.12, -1.02),
        },
    },
    # 13. Side-saddle: torso reclined on viewer-left armrest, both thighs draped over viewer-right armrest
    "sidesaddle_armrest": {
        "cam": {"scale": 2950.0, "cx": 0.50, "cy": 0.73, "dist": 5.8},
        "j": {
            "pelvis": (-0.22, 0.30, -0.06), "chest": (-0.52, -0.20, 0.04), "neck": (-0.62, -0.42, 0.08),
            "head": (-0.66, -0.68, 0.02), "head_rot": (0.0, -0.10, -0.14), "torso_rot": (0.0, -0.12, 0.95),
            "l_sh": (-0.60, -0.26, 0.14), "l_el": (-0.64, 0.00, 0.04), "l_wr": (-0.46, -0.28, -0.10),
            "l_hand_dir": (0.04, -0.06, -0.04), "l_hand_euler": (0.0, 0.0, 0.6),
            "r_sh": (-0.48, -0.30, -0.08), "r_el": (-0.20, -0.02, -0.26), "r_wr": (0.08, 0.10, -0.44),
            "r_hand_dir": (0.08, 0.04, -0.04), "r_hand_euler": (1.0, 0.0, 0.0),
            "l_hip": (-0.24, 0.32, -0.04), "l_kn": (0.56, 0.06, -0.18), "l_an": (0.72, 0.80, -0.16),
            "r_hip": (-0.16, 0.30, -0.10), "r_kn": (0.56, 0.12, -0.26), "r_an": (0.70, 0.88, -0.24),
        },
    },
    # 14. Knee-up perch: seated close to cushion front edge, near heel hooked on cushion, arm over raised knee
    "knee_up_perch": {
        "cam": {"scale": 3150.0, "cx": 0.50, "cy": 0.71, "dist": 5.5},
        "j": {
            "pelvis": (0.08, 0.28, -0.18), "chest": (-0.04, -0.34, 0.04), "neck": (-0.08, -0.62, 0.06),
            "head": (-0.12, -0.88, 0.00), "head_rot": (0.04, 0.12, -0.08), "torso_rot": (0.12, 0.16, 0.04),
            "l_sh": (-0.30, -0.40, 0.06), "l_el": (-0.40, 0.00, 0.14), "l_wr": (-0.42, 0.34, -0.04),
            "l_hand_dir": (0.0, 0.06, -0.08), "l_hand_euler": (1.2, 0.0, 0.0),
            "r_sh": (0.22, -0.40, -0.02), "r_el": (0.16, -0.08, -0.64), "r_wr": (0.12, -0.04, -1.02),
            "r_hand_dir": (0.02, 0.08, -0.04), "r_hand_euler": (0.4, 0.0, 0.0),
            "l_hip": (-0.08, 0.30, -0.16), "l_kn": (-0.24, 0.34, -0.98), "l_an": (-0.24, 1.10, -0.94),
            "r_hip": (0.24, 0.30, -0.16), "r_kn": (0.14, -0.06, -0.82), "r_an": (0.12, 0.34, -0.98),
        },
    },
    # 15. Rear kneel on cushion facing backrest (yaw=pi), lumbar arched toward lens, lookback over left shoulder
    "rear_kneel_lookback": {
        "cam": {"scale": 3150.0, "cx": 0.50, "cy": 0.71, "dist": 5.5},
        "j": {
            "yaw": 3.14159265,
            "pelvis": (0.0, 0.04, -0.10), "chest": (0.0, -0.54, 0.04), "neck": (0.0, -0.80, 0.02),
            "head": (0.0, -1.04, -0.04), "head_rot": (0.0, 2.35, 0.10), "torso_rot": (0.22, 0.0, 0.0),
            "l_sh": (-0.27, -0.60, 0.02), "l_el": (-0.34, -0.30, -0.26), "l_wr": (-0.22, -0.56, -0.50),
            "l_hand_dir": (0.04, -0.06, -0.06), "l_hand_euler": (0.0, 0.0, -0.4),
            "r_sh": (0.27, -0.60, 0.02), "r_el": (0.34, -0.30, -0.26), "r_wr": (0.22, -0.56, -0.50),
            "r_hand_dir": (-0.04, -0.06, -0.06), "r_hand_euler": (0.0, 0.0, 0.4),
            "l_hip": (-0.18, 0.08, -0.08), "l_kn": (-0.20, 0.36, -0.32), "l_an": (-0.20, 0.46, 0.26),
            "r_hip": (0.18, 0.08, -0.08), "r_kn": (0.20, 0.36, -0.32), "r_an": (0.20, 0.46, 0.26),
        },
    },
    # 16. Rear frog-kneel on cushion, left arm raised gathering hair at nape, right hand on backrest rail
    "rear_frog_sweep": {
        "cam": {"scale": 3050.0, "cx": 0.50, "cy": 0.74, "dist": 5.6},
        "j": {
            "yaw": 3.14159265,
            "pelvis": (0.0, 0.18, -0.04), "chest": (0.0, -0.42, -0.06), "neck": (0.0, -0.68, -0.08),
            "head": (-0.04, -0.92, -0.12), "head_rot": (0.0, 2.10, 0.14), "torso_rot": (0.06, 0.0, 0.0),
            "l_sh": (-0.27, -0.48, -0.06), "l_el": (-0.40, -0.92, -0.02), "l_wr": (-0.06, -1.02, -0.06),
            "l_hand_dir": (0.08, 0.02, 0.0), "l_hand_euler": (0.0, 0.0, 1.3),
            "r_sh": (0.27, -0.48, -0.06), "r_el": (0.36, -0.30, -0.28), "r_wr": (0.28, -0.50, -0.48),
            "r_hand_dir": (-0.04, -0.04, -0.06), "r_hand_euler": (0.6, 0.0, 0.3),
            "l_hip": (-0.18, 0.20, -0.04), "l_kn": (-0.46, 0.34, -0.26), "l_an": (-0.20, 0.48, 0.22),
            "r_hip": (0.18, 0.20, -0.04), "r_kn": (0.46, 0.34, -0.26), "r_an": (0.20, 0.48, 0.22),
        },
    },
}


def _stand_base(**over) -> dict:
    """Long-legged standing adult mannequin on arched high heels; floor plane y=+1.60."""
    j: dict = {
        "high_heels": True,
        "pelvis": (0.0, -0.56, 0.0), "chest": (0.0, -1.20, 0.0), "neck": (0.0, -1.50, 0.0),
        "head": (0.0, -1.76, 0.0), "head_rot": (0.0, 0.0, 0.0), "torso_rot": (0.0, 0.0, 0.0),
        "l_sh": (-0.27, -1.34, 0.0), "l_el": (-0.40, -0.98, -0.04), "l_wr": (-0.34, -0.72, -0.14),
        "l_hand_dir": (0.02, 0.08, -0.02), "l_hand_euler": (0.0, 0.0, 0.2),
        "r_sh": (0.27, -1.34, 0.0), "r_el": (0.40, -0.98, -0.04), "r_wr": (0.34, -0.72, -0.14),
        "r_hand_dir": (-0.02, 0.08, -0.02), "r_hand_euler": (0.0, 0.0, -0.2),
        "l_hip": (-0.16, -0.54, 0.0), "l_kn": (-0.17, 0.46, -0.02), "l_an": (-0.17, 1.42, 0.0),
        "r_hip": (0.16, -0.54, 0.0), "r_kn": (0.17, 0.46, 0.02), "r_an": (0.17, 1.42, 0.0),
    }
    j.update(over)
    return j


# Full-body standing / arched / side-bent / spiraled / runway / lunge poses with the chair
# BESIDE or BEHIND her (user W16 override: hands are free, never forced onto two chair contacts).
# Floor y=+1.60: both stiletto heels and the chair's single-column round disc share one plane.
STANDING_POSES: dict[str, dict] = {
    "stand_contrapposto_left_bow": {
        "chair": {"origin": (-1.02, 0.0, 0.42), "yaw": -0.18},
        "brief": "standing contrapposto on right leg with left knee softly popped inward; chair behind-left",
        "hands": "left wrist lifted to left twin-tail base; right hand resting on right waist chain",
        "j": _stand_base(
            pelvis=(0.06, -0.56, 0.0), chest=(-0.04, -1.20, -0.02), head=(-0.06, -1.76, -0.04),
            torso_rot=(0.0, -0.10, 0.08), head_rot=(0.0, 0.12, -0.06),
            l_el=(-0.48, -1.52, -0.02), l_wr=(-0.32, -1.84, -0.04), l_hand_dir=(0.06, -0.06, 0.0),
            r_el=(0.42, -1.00, -0.04), r_wr=(0.30, -0.76, -0.18),
            l_hip=(-0.10, -0.54, 0.0), l_kn=(0.02, 0.46, -0.12), l_an=(-0.06, 1.42, -0.10),
            r_hip=(0.22, -0.56, 0.0), r_kn=(0.20, 0.46, 0.02), r_an=(0.20, 1.42, 0.0),
        ),
    },
    "stand_runway_cross_chair_right": {
        "chair": {"origin": (1.06, 0.0, 0.28), "yaw": 0.22},
        "brief": "standing runway step with a low ankle cross, long diagonal leg line; chair beside-right",
        "hands": "right fingertips at the O-ring choker; left hand resting at the side waist",
        "j": _stand_base(
            pelvis=(-0.04, -0.56, 0.0), chest=(0.03, -1.21, -0.03), head=(0.04, -1.77, -0.04),
            torso_rot=(0.0, 0.14, -0.05),
            r_el=(0.46, -1.14, -0.10), r_wr=(0.12, -1.48, -0.24), r_hand_dir=(-0.05, -0.04, 0.0),
            l_el=(-0.42, -1.00, -0.02), l_wr=(-0.30, -0.80, -0.18),
            l_hip=(-0.20, -0.55, 0.0), l_kn=(0.04, 0.46, -0.16), l_an=(0.12, 1.42, -0.22),
            r_hip=(0.12, -0.56, 0.0), r_kn=(0.10, 0.46, 0.02), r_an=(0.04, 1.42, 0.04),
        ),
    },
    "stand_sidebend_spiral_chair_back": {
        "chair": {"origin": (0.88, 0.0, 0.88), "yaw": 0.20},
        "brief": "standing deep side-bend toward viewer-left with right leg extended long; chair behind",
        "hands": "right arm curves overhead in one arc; left hand rests on the upper hip",
        "j": _stand_base(
            pelvis=(0.14, -0.56, 0.04), chest=(-0.20, -1.16, 0.0), neck=(-0.32, -1.44, 0.0),
            head=(-0.40, -1.70, -0.02), torso_rot=(0.0, -0.08, 0.42), head_rot=(0.0, 0.10, 0.18),
            l_sh=(-0.44, -1.26, 0.0), l_el=(-0.52, -0.92, -0.06), l_wr=(-0.26, -0.68, -0.16),
            r_sh=(0.04, -1.38, 0.0), r_el=(0.24, -1.82, -0.02), r_wr=(-0.16, -2.02, -0.04),
            r_hand_dir=(-0.08, 0.02, 0.0),
            l_hip=(-0.02, -0.54, 0.04), l_kn=(-0.06, 0.46, 0.0), l_an=(-0.08, 1.42, 0.0),
            r_hip=(0.30, -0.56, 0.04), r_kn=(0.42, 0.44, -0.04), r_an=(0.56, 1.42, -0.10),
        ),
    },
    "stand_hip_spiral_tail_frame": {
        "chair": {"origin": (-1.08, 0.0, -0.22), "yaw": -0.35},
        "brief": "standing three-quarter hip spiral with weight on left leg and right knee eased forward; chair front-left",
        "hands": "right hand gathers right twin-tail; left hand hovers beside outer-left thigh above the paw tattoo",
        "j": _stand_base(
            pelvis=(0.08, -0.55, 0.0), chest=(-0.06, -1.20, -0.06), head=(-0.08, -1.76, -0.06),
            torso_rot=(0.0, -0.28, 0.08), head_rot=(0.0, 0.30, -0.05),
            r_el=(0.50, -1.52, -0.02), r_wr=(0.40, -1.84, -0.02), r_hand_dir=(-0.04, -0.06, 0.0),
            l_el=(-0.42, -0.88, -0.08), l_wr=(-0.32, -0.32, -0.18), l_hand_dir=(0.0, 0.08, 0.0),
            l_hip=(-0.08, -0.54, 0.0), l_kn=(-0.10, 0.46, 0.0), l_an=(-0.12, 1.42, 0.0),
            r_hip=(0.24, -0.56, 0.0), r_kn=(0.22, 0.46, -0.18), r_an=(0.28, 1.42, -0.14),
        ),
    },
    "stand_long_lunge_chair_left": {
        "chair": {"origin": (-1.12, 0.0, 0.30), "yaw": -0.20},
        "brief": "standing long low runway lunge on open green, front right knee bent and back left leg extended; chair beside-left",
        "hands": "right palm skims the front right thigh; left arm sweeps back and up",
        "j": _stand_base(
            pelvis=(0.10, -0.22, -0.14), chest=(0.06, -0.92, -0.20), neck=(0.06, -1.20, -0.22),
            head=(0.06, -1.46, -0.24), torso_rot=(0.10, 0.10, 0.0),
            l_sh=(-0.21, -1.04, -0.18), r_sh=(0.33, -1.04, -0.22),
            r_el=(0.44, -0.66, -0.30), r_wr=(0.28, -0.02, -0.46), r_hand_dir=(-0.02, 0.08, 0.0),
            l_el=(-0.42, -0.98, 0.14), l_wr=(-0.40, -1.38, 0.28), l_hand_dir=(0.0, -0.08, 0.04),
            r_hip=(0.24, -0.22, -0.16), r_kn=(0.26, 0.40, -0.55), r_an=(0.26, 1.42, -0.55),
            l_hip=(-0.04, -0.22, -0.12), l_kn=(-0.16, 0.54, 0.28), l_an=(-0.24, 1.44, 0.55),
        ),
    },
    "stand_backarc_chair_behind": {
        "chair": {"origin": (-0.92, 0.0, 0.88), "yaw": -0.22},
        "brief": "standing backward thoracic arc with hips forward and both heels planted apart; chair behind",
        "hands": "both hands lift outward to the two twin-tail bases",
        "j": _stand_base(
            pelvis=(0.0, -0.54, -0.18), chest=(0.0, -1.20, 0.10), neck=(0.0, -1.48, 0.18),
            head=(0.0, -1.72, 0.24), torso_rot=(0.24, 0.0, 0.0), head_rot=(-0.18, 0.0, 0.0),
            l_sh=(-0.27, -1.32, 0.12), l_el=(-0.50, -1.50, 0.14), l_wr=(-0.42, -1.76, 0.16),
            r_sh=(0.27, -1.32, 0.12), r_el=(0.50, -1.50, 0.14), r_wr=(0.42, -1.76, 0.16),
            l_hip=(-0.17, -0.53, -0.18), l_kn=(-0.22, 0.46, -0.10), l_an=(-0.24, 1.42, -0.04),
            r_hip=(0.17, -0.53, -0.18), r_kn=(0.22, 0.46, -0.10), r_an=(0.24, 1.42, -0.04),
        ),
    },
    "stand_34_ankle_pop_chair_left": {
        "chair": {"origin": (-1.00, 0.0, 0.45), "yaw": 0.30},
        "brief": "standing three-quarter turn with left knee bent and left heel popped onto the toe tip; chair behind-left",
        "hands": "right hand rests at the collarbone chain; left arm hangs long beside the outer thigh",
        "j": _stand_base(
            yaw=0.45,
            pelvis=(0.04, -0.56, 0.0), chest=(-0.02, -1.20, 0.0), head=(-0.03, -1.76, -0.02),
            head_rot=(0.0, -0.35, -0.04),
            r_el=(0.44, -1.10, -0.10), r_wr=(0.20, -1.28, -0.24), r_hand_dir=(-0.06, -0.02, 0.0),
            l_el=(-0.36, -0.94, 0.02), l_wr=(-0.34, -0.58, -0.08),
            l_hip=(-0.12, -0.55, 0.0), l_kn=(-0.14, 0.44, -0.22), l_an=(-0.16, 1.36, -0.04),
            r_hip=(0.20, -0.56, 0.0), r_kn=(0.20, 0.46, 0.02), r_an=(0.20, 1.42, 0.02),
        ),
    },
    "stand_overhead_s_chair_right": {
        "chair": {"origin": (1.08, 0.0, 0.32), "yaw": 0.25},
        "brief": "tall standing S-curve with weight on right leg and left leg in a long outward diagonal; chair beside-right",
        "hands": "left arm rises in a single crown curve; right hand rests in the right waist hollow",
        "j": _stand_base(
            pelvis=(0.06, -0.56, 0.0), chest=(-0.05, -1.22, -0.02), head=(-0.07, -1.78, -0.02),
            torso_rot=(0.0, -0.08, 0.07), head_rot=(0.0, 0.08, -0.08),
            l_el=(-0.44, -1.80, -0.02), l_wr=(-0.14, -2.02, -0.04), l_hand_dir=(0.08, 0.02, 0.0),
            r_el=(0.42, -1.02, -0.04), r_wr=(0.30, -0.80, -0.18),
            l_hip=(-0.10, -0.55, 0.0), l_kn=(-0.24, 0.46, -0.06), l_an=(-0.38, 1.42, -0.12),
            r_hip=(0.22, -0.56, 0.0), r_kn=(0.20, 0.46, 0.02), r_an=(0.20, 1.42, 0.02),
        ),
    },
    "stand_profile_bow_chair_back": {
        "chair": {"origin": (0.88, 0.0, 0.92), "yaw": 0.55},
        "brief": "near-profile standing bow facing viewer-left with gentle thoracic extension; chair behind-right",
        "hands": "right hand cups the back of the crown; left hand rests low at the front waist chain",
        "j": _stand_base(
            yaw=1.35,
            pelvis=(0.0, -0.55, -0.06), chest=(0.0, -1.20, 0.06), neck=(0.0, -1.48, 0.10),
            head=(0.0, -1.74, 0.12), head_rot=(0.0, -0.55, 0.0), torso_rot=(0.14, 0.0, 0.0),
            r_el=(0.30, -1.62, 0.20), r_wr=(0.08, -1.86, 0.18), r_hand_dir=(-0.04, -0.04, -0.02),
            l_el=(-0.24, -0.98, -0.08), l_wr=(-0.16, -0.72, -0.20),
            l_hip=(-0.15, -0.54, -0.06), l_kn=(-0.15, 0.46, -0.14), l_an=(0.02, 1.42, -0.18),
            r_hip=(0.15, -0.54, -0.06), r_kn=(0.15, 0.46, 0.02), r_an=(0.04, 1.42, 0.04),
        ),
    },
    "stand_rear34_lookback_chair_front": {
        "chair": {"origin": (-0.98, 0.0, -0.42), "yaw": -0.40},
        "brief": "rear three-quarter standing plate on both high heels with back and waist chain visible; chair front-left",
        "hands": "right hand lifts to right ponytail; left hand rests at outer-left hip",
        "j": _stand_base(
            yaw=2.55,
            pelvis=(0.04, -0.56, 0.0), chest=(-0.02, -1.20, 0.02), head=(-0.03, -1.76, 0.02),
            head_rot=(0.04, 2.30, 0.10), torso_rot=(0.04, -0.12, 0.05),
            r_el=(0.46, -1.50, 0.10), r_wr=(0.34, -1.80, 0.12), r_hand_dir=(-0.04, -0.06, 0.0),
            l_el=(-0.40, -0.98, 0.08), l_wr=(-0.30, -0.68, 0.12),
            l_hip=(-0.13, -0.55, 0.0), l_kn=(-0.15, 0.46, 0.0), l_an=(-0.16, 1.42, 0.0),
            r_hip=(0.20, -0.56, 0.0), r_kn=(0.20, 0.46, -0.10), r_an=(0.24, 1.42, -0.10),
        ),
    },
}


def fit_full_body_camera(
    draw,
    *,
    margin_x: float = 0.07,
    margin_y: float = 0.10,
    headroom: float = 0.035,
    dist: float = 6.5,
) -> dict:
    """Exact two-pass affine camera fit: `sx' = cx' + (sx-cx)*k` leaves depth unchanged.

    Guarantees EVERY projected primitive (crown + headroom for twin-tails, BOTH stiletto
    heels, BOTH T-armrests and the WHOLE round floor disc) lands inside the margins with
    zero bottom-edge contact, regardless of pose width or lunge depth.
    """
    cam = {"scale": 700.0, "cx": 0.5, "cy": 0.5, "dist": dist}
    sc = Scene()
    draw(sc, cam)
    ys, xs = np.nonzero(np.isfinite(sc.zbuf))
    if not len(xs):
        raise ValueError("empty mannequin scene")
    x0, x1 = float(xs.min()), float(xs.max() + 1)
    y0, y1 = float(ys.min()) - headroom * H, float(ys.max() + 1)
    bw, bh = max(1.0, x1 - x0), max(1.0, y1 - y0)
    k = min((W * (1.0 - 2.0 * margin_x)) / bw, (H * (1.0 - 2.0 * margin_y)) / bh)
    old_cx, old_cy = W * cam["cx"], H * cam["cy"]
    return {
        "scale": cam["scale"] * k,
        "cx": (W * 0.5 + (old_cx - 0.5 * (x0 + x1)) * k) / W,
        "cy": (H * (0.5 + headroom * 0.5) + (old_cy - 0.5 * (y0 + y1)) * k) / H,
        "dist": dist,
    }


def render_standing_pose(name: str, out_dir: Path, *, margin_x: float = 0.07, margin_y: float = 0.12) -> Path:
    spec = STANDING_POSES[name]
    chair = spec.get("chair", {"origin": (1.05, 0.0, 0.35), "yaw": 0.0})

    def draw(sc: Scene, cam: dict) -> None:
        add_full_chair(sc, cam, **chair)
        add_body(sc, cam, spec["j"])

    cam = fit_full_body_camera(draw, margin_x=margin_x, margin_y=margin_y)
    sc = Scene()
    draw(sc, cam)
    dst = out_dir / f"mannequin_{name}.png"
    sc.save(dst)
    return dst


def render_pose(name: str, out_dir: Path) -> Path:
    if name in STANDING_POSES:
        return render_standing_pose(name, out_dir)
    spec = POSES[name]
    cam = spec["cam"]
    sc = Scene()
    add_chair(sc, cam)
    add_body(sc, cam, spec["j"])
    dst = out_dir / f"mannequin_{name}.png"
    sc.save(dst)
    return dst


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("poses", nargs="*")
    ap.add_argument("--out-dir", type=Path, default=Path("deliverables/ecchi-siren-v46/layouts"))
    ap.add_argument("--standing", action="store_true", help="Render only the 10 full-body standing + whole-disc poses")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    registry = {**POSES, **STANDING_POSES}
    if args.list:
        print(json.dumps({k: v.get("brief", "seated close-up") for k, v in registry.items()}, indent=2))
        return 0
    unknown = [p for p in args.poses if p not in registry]
    if unknown:
        ap.error(f"unknown poses {unknown}; choose from {list(registry)}")
    chosen = args.poses or (list(STANDING_POSES) if args.standing else list(POSES))
    for name in chosen:
        p = render_pose(name, args.out_dir)
        print(json.dumps({"pose": name, "file": str(p), "full_body": name in STANDING_POSES}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Сборка ассетов «Нимфы эфира»: PNG из генератора -> вырезанная альфа -> WebP.

    python3 nympha-stream/tools/build_assets.py            # всё, что есть в _src
    python3 nympha-stream/tools/build_assets.py ep01       # только один кадр

Правила:
- прозрачность не угадывается: если у PNG есть настоящая альфа — берём её,
  иначе гоняем scripts/cutout.py (модель клетки фона);
- пропорции не растягиваем: вписываем в целевой холст с сохранением аспекта;
- всё кладётся рядом с игрой, относительными путями.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / "nympha-stream"
SRC = GAME / "assets" / "_src"
CUT = Path(__file__).resolve().parent / "cut_checker.py"

LIVE = (1024, 1280)
REVEAL = (1024, 1536)
FOOT = (1280, 720)
ROOM = (1920, 1080)


def has_alpha(path: Path) -> bool:
    im = Image.open(path)
    if im.mode not in ("RGBA", "LA"):
        return False
    a = np.array(im.convert("RGBA"))[:, :, 3]
    return (a < 8).mean() > 0.05


def cut_alpha(src: Path) -> Image.Image:
    """Настоящая альфа или вырезание моделью клетки."""
    if has_alpha(src):
        return Image.open(src).convert("RGBA")
    out = SRC / (src.stem + "-cut.png")
    subprocess.run([sys.executable, str(CUT), str(src), str(out)], check=True,
                   stdout=subprocess.DEVNULL)
    return Image.open(out).convert("RGBA")


def fit(im: Image.Image, box: tuple[int, int]) -> Image.Image:
    """Вписать без искажения пропорций в холст, по нижнему краю (персонаж стоит)."""
    W, H = box
    r = min(W / im.width, H / im.height)
    w, h = int(im.width * r), int(im.height * r)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.alpha_composite(im.resize((w, h), Image.LANCZOS), ((W - w) // 2, H - h))
    return canvas


def save_webp(im: Image.Image, dst: Path, quality: int = 88) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "WEBP", quality=quality, method=6)


def build_thumbnail(ep: str) -> None:
    """Превью 1280x720 для гардероба и обложки: спрайт на фоне комнаты."""
    im = Image.open(GAME / "assets/character/live" / f"{ep}-idle.webp").convert("RGBA")
    thumb = im.crop((0, int(LIVE[1] * 0.02), LIVE[0], int(LIVE[1] * 0.72)))
    room = Image.open(GAME / "assets/backgrounds/room-01.webp").convert("RGBA")
    room = room.resize((FOOT[0], FOOT[1]), Image.LANCZOS)
    tr = min(FOOT[0] * 0.9 / thumb.width, FOOT[1] * 0.98 / thumb.height)
    thumb = thumb.resize((int(thumb.width * tr), int(thumb.height * tr)), Image.LANCZOS)
    room.alpha_composite(thumb, (FOOT[0] // 2 - thumb.width // 2, FOOT[1] - thumb.height))
    save_webp(room.convert("RGB"), GAME / "assets/thumbnails" / f"{ep}.webp", 84)


def build_live_frame(stem: str, variant: str) -> None:
    """Спрайт 1024x1280, единая точка посадки для всех вариантов."""
    src = SRC / f"{stem}.png"
    im = fit(cut_alpha(src), LIVE)
    ep = stem.split("-")[0]
    dst = GAME / "assets/character/live" / f"{ep}-{variant}.webp"
    save_webp(im, dst)
    if variant == "idle":
        build_thumbnail(ep)


def build_reveal(stem: str) -> None:
    """Полный рост 1024x1536, обувь не обрезана, единая точка опоры."""
    src = SRC / ("reveal-" + stem.replace("ep", "") + ".png")
    save_webp(fit(cut_alpha(src), REVEAL), GAME / "assets/character/reveal" / f"{stem}.webp")


def build_foot(stem: str) -> None:
    src = SRC / ("foot-" + stem.replace("ep", "") + ".png")
    save_webp(fit(cut_alpha(src), FOOT), GAME / "assets/footcam" / f"{stem}.webp")


def build_room(stem: str, index: int) -> None:
    src = SRC / f"{stem}.png"
    im = Image.open(src).convert("RGB").resize(ROOM, Image.LANCZOS)
    save_webp(im, GAME / "assets/backgrounds" / f"room-0{index}.webp", 90)


def main() -> None:
    only = sys.argv[1] if len(sys.argv) > 1 else None
    if not SRC.exists():
        print("нет папки", SRC)
        return
    for src in sorted(SRC.glob("*.png")):
        stem = src.stem
        if stem.endswith("-cut"):
            continue
        if only and stem != only:
            continue
        if stem.endswith("-cut"):
            continue
        if stem.startswith("ep"):
            # ep01.png -> ep01-idle.webp, ep01-talk.png -> ep01-talk.webp
            parts = stem.split("-")
            if len(parts) == 1:
                build_live_frame(stem, "idle")
            elif parts[1] in ("idle", "talk", "react"):
                build_live_frame(stem, parts[1])
            else:
                build_live_frame(stem, "idle")
            print("live", stem)
        elif stem.startswith("reveal-"):
            build_reveal("ep" + stem.split("-")[1])
            print("reveal", stem)
        elif stem.startswith("foot-"):
            build_foot("ep" + stem.split("-")[1])
            print("foot", stem)
        elif stem.startswith("room-"):
            idx = int(stem.split("-")[1])
            build_room(stem, idx)
            print("room", idx)


if __name__ == "__main__":
    main()

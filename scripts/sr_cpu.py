#!/usr/bin/env python3
"""Two-times super-resolution on the CPU, for sandboxes without a Vulkan driver.

The pipeline in `docs/asset-pipeline.md` upscales the 848×1264 generator output ×4 with
Real-ESRGAN before it becomes a plate. Real-ESRGAN's ncnn build needs Vulkan, and agent
sandboxes have no driver (`/usr/share/vulkan/icd.d` is empty), so the honest choice there was
"no new plates" — every plate that skipped the upscale came out at detail 0.20–0.22 against a
0.22 gate, i.e. exactly the soft frame the gate exists to reject.

This script is the same idea without a GPU: the waifu2x models shipped in the
`waifu2x-ncnn-vulkan-python` sdist run on ncnn's **CPU** path. It is not Real-ESRGAN — it is
anime-tuned and only ×2 — but it is a real network, not an interpolation, and it is enough to
move a plate from "would fail the gate" to "passes on the same metric as the shipped ones".

Getting the models (no network access to GitHub releases needed — PyPI carries them):

    pip download --no-deps -d /tmp/w2x waifu2x-ncnn-vulkan-python
    tar xzf /tmp/w2x/waifu2x-ncnn-vulkan-python-*.tar.gz -C /tmp/w2x --strip-components=1
    pip install --break-system-packages ncnn

Usage:

    python3 scripts/sr_cpu.py IN.png OUT.png --models /tmp/w2x/waifu2x_ncnn_vulkan_python/waifu2x-ncnn-vulkan/models

The net crops 14 pixels of real content on each side, so the input is padded by 14 and the
result is cropped back: without that, every plate would come back 28 px short at 2× and the
figure would drift against the rig.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

PAD = 14
MODEL_FILES = {
    'anime': ('models-upconv_7_anime_style_art_rgb', 'noise0_scale2.0x_model'),
    'photo': ('models-upconv_7_photo', 'noise0_scale2.0x_model'),
    'cunet': ('models-cunet', 'noise0_scale2.0x_model'),
}


def run_net(rgb: np.ndarray, param: Path, model: Path, threads: int) -> np.ndarray:
    import ncnn

    h, w = rgb.shape[:2]
    mat = ncnn.Mat.from_pixels(np.ascontiguousarray(rgb), ncnn.Mat.PixelType.PIXEL_RGB, w, h)
    # waifu2x was trained on [0, 1]; ncnn gives [0, 255].
    mat.substract_mean_normalize([0, 0, 0], [1 / 255.0] * 3)

    net = ncnn.Net()
    net.opt.use_vulkan_compute = False
    net.opt.num_threads = threads
    net.load_param(str(param))
    net.load_model(str(model))
    ex = net.create_extractor()
    ex.input('Input1', mat)
    _ret, out = ex.extract('Eltwise4')
    arr = np.array(out).transpose(1, 2, 0)  # c,h,w -> h,w,c
    return np.clip(arr * 255.0, 0, 255).astype(np.uint8)


def _padded_tile(src: Image.Image, box: tuple[int, int, int, int]) -> Image.Image:
    """The tile plus PAD pixels of real (or edge-replicated) surroundings on every side."""
    x0, y0, x1, y1 = box
    tile = src.crop(box)
    w, h = tile.size
    out = Image.new('RGB', (w + 2 * PAD, h + 2 * PAD))
    out.paste(tile, (PAD, PAD))
    out.paste(tile.crop((0, 0, w, 1)).resize((w, PAD)), (PAD, 0))
    out.paste(tile.crop((0, h - 1, w, h)).resize((w, PAD)), (PAD, h + PAD))
    out.paste(tile.crop((0, 0, 1, h)).resize((PAD, h)), (0, PAD))
    out.paste(tile.crop((w - 1, 0, w, h)).resize((PAD, h)), (w + PAD, PAD))
    return out


def upscale(src: Image.Image, models: Path, variant: str, threads: int, tile: int = 192) -> Image.Image:
    folder, name = MODEL_FILES[variant]
    param = models / folder / f'{name}.param'
    model = models / folder / f'{name}.bin'
    if not param.exists() or not model.exists():
        raise SystemExit(f'model not found: {param}')

    w, h = src.size
    canvas = Image.new('RGB', (2 * w, 2 * h))
    # One tile at a time: the whole 848×1264 frame through upconv_7 peaks past the sandbox's
    # memory limit and gets OOM-killed, which is why this is tiled at all.
    for ty in range(0, h, tile):
        for tx in range(0, w, tile):
            box = (tx, ty, min(tx + tile, w), min(ty + tile, h))
            tw, th = box[2] - box[0], box[3] - box[1]
            out = run_net(np.asarray(_padded_tile(src, box)), param, model, threads)
            # The net drops 14 px at 2× from each side: the central 2×w/2×h is our tile.
            x0 = (out.shape[1] - 2 * tw) // 2
            y0 = (out.shape[0] - 2 * th) // 2
            canvas.paste(Image.fromarray(out[y0:y0 + 2 * th, x0:x0 + 2 * tw]), (2 * box[0], 2 * box[1]))
    return canvas


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('source')
    ap.add_argument('out')
    ap.add_argument('--models', required=True, help='path to the waifu2x models/ directory')
    ap.add_argument('--variant', default='anime', choices=sorted(MODEL_FILES))
    ap.add_argument('--threads', type=int, default=4)
    ap.add_argument('--tile', type=int, default=192, help='input tile size, px')
    args = ap.parse_args(argv)

    src = Image.open(args.source).convert('RGB')
    out = upscale(src, Path(args.models), args.variant, args.threads, args.tile)
    out.save(args.out)
    print(f'{args.out}: {src.size[0]}x{src.size[1]} -> {out.size[0]}x{out.size[1]} ({args.variant})')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

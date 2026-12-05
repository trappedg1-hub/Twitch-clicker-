"""Unit tests for native-resolution tiled ONNX Real-ESRGAN wrapper (no weights needed)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import upscale_5k as u5k  # noqa: E402


class _TensorInfo:
    def __init__(self, name, shape, type_):
        self.name, self.shape, self.type = name, shape, type_


class _Nearest4xFakeSession:
    """Exact 4x nearest-neighbour fake: proves core/halo indexing pixel-for-pixel."""

    def __init__(self):
        self.calls = 0

    def get_inputs(self):
        return [_TensorInfo("input", ["batch_size", 3, 512, 512], "tensor(float16)")]

    def get_outputs(self):
        return [_TensorInfo("output", ["batch_size", 3, 2048, 2048], "tensor(float16)")]

    def run(self, _none, feed):
        self.calls += 1
        x = feed["input"].astype(np.float32)
        y = np.repeat(np.repeat(x, 4, axis=2), 4, axis=3)
        return [y.astype(np.float16)]


class UpscaleOnnxTilerTests(unittest.TestCase):
    def test_non_square_partial_tiles_reconstruct_exact_pixels(self):
        rng = np.random.default_rng(7)
        arr = rng.integers(0, 256, size=(500, 700, 3), dtype=np.uint8)
        src = Image.fromarray(arr, "RGB")
        sess = _Nearest4xFakeSession()
        up = u5k.upscale_onnx(src, "unused", halo=24, batch_size=3, session=sess)
        self.assertEqual(up.size, (2800, 2000))
        got = np.asarray(up)
        expected = np.repeat(np.repeat(arr, 4, axis=0), 4, axis=1)
        # float16 round-trip of 8-bit values is exact (all k/255 fit within 11-bit mantissa spacing to <0.5/255).
        self.assertLessEqual(int(np.abs(got.astype(int) - expected.astype(int)).max()), 1)
        self.assertEqual(sess.calls, 2)  # 2x2 cores of 464 -> 4 tiles -> batches of 3 + 1

    def test_detail_gate_rejects_plain_lanczos_resample(self):
        rng = np.random.default_rng(3)
        # Checkerboard-ish high frequency source: plain up-then-down keeps <= ~1.0x detail.
        arr = np.zeros((256, 256, 3), dtype=np.uint8)
        arr[::2, ::2] = 255
        src = Image.fromarray(arr, "RGB")
        big = u5k.upscale_lanczos(src, 4).resize((256, 256), Image.LANCZOS)
        keep = u5k.detail_score(big) / max(1e-9, u5k.detail_score(src))
        self.assertLess(keep, u5k.MIN_DETAIL_KEEP)


    def test_fill_transparent_ignores_bright_semitransparent_despill_fringe(self):
        arr = np.zeros((9, 9, 4), dtype=np.uint8)
        arr[2:7, 2:7, :3] = (180, 120, 100); arr[2:7, 2:7, 3] = 255
        arr[1:8, 1:8, :3] = (255, 250, 240); arr[1:8, 1:8, 3] = 24  # bright despill rim
        arr[2:7, 2:7, :3] = (180, 120, 100); arr[2:7, 2:7, 3] = 255
        filled = np.asarray(u5k._fill_transparent(Image.fromarray(arr, "RGBA")))
        # Semi-transparent rim and transparent exterior must take SOLID interior colour, not white.
        self.assertLessEqual(int(np.abs(filled[1, 4].astype(int) - np.array([180, 120, 100])).max()), 1)
        self.assertLessEqual(int(np.abs(filled[0, 4].astype(int) - np.array([180, 120, 100])).max()), 1)
        self.assertLessEqual(int(np.abs(filled[0, 0].astype(int) - np.array([180, 120, 100])).max()), 1)

    def test_game_resample_is_premultiplied_no_dark_halo(self):
        arr = np.zeros((16, 16, 4), dtype=np.uint8)
        arr[4:12, 4:12] = (200, 140, 120, 255)
        out = np.asarray(u5k._resample_rgb_with_alpha(Image.fromarray(arr, "RGBA"), (8, 8)))
        semi = out[out[..., 3] > 0]
        # Every partially covered pixel on a uniform-color cutout keeps its true RGB.
        self.assertTrue((np.abs(semi[:, :3].astype(int) - np.array([200, 140, 120])).max(axis=1) <= 2).all())


if __name__ == "__main__":
    unittest.main()

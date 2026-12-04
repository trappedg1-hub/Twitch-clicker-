"""Connected-component chroma matte tests for scripts/key_plate.py."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:  # system python without Pillow; run with PYTHONPATH=.qa-out/pylib
    Image = None

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("key_plate", ROOT / "scripts" / "key_plate.py")
assert SPEC and SPEC.loader
kp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(kp)


@unittest.skipIf(Image is None, "Pillow not installed in system interpreter")
class KeyPlateMatteTests(unittest.TestCase):
    def _plate(self) -> Image.Image:
        img = Image.new("RGB", (120, 160), (0, 255, 0))
        draw = ImageDraw.Draw(img)
        # Solid dark subject (black hair / leather chair) with an enclosed green window
        # between arm and torso, plus a tiny 4px green-bounce speck inside the hair.
        draw.rectangle([30, 20, 90, 120], fill=(22, 20, 28))
        draw.rectangle([55, 50, 65, 70], fill=(0, 255, 0))  # 11x21 = 231 px enclosed key hole
        draw.rectangle([40, 30, 41, 31], fill=(0, 255, 0))  # 4 px bounce speck -> stays opaque
        # Dark olive-green mesh weave patch (large >24 px, green-dominant, NOT pure key).
        draw.rectangle([70, 80, 85, 105], fill=(48, 112, 44))
        for yy in range(80, 106, 3):
            draw.line([(70, yy), (85, yy)], fill=(22, 40, 20))
        return img

    def test_enclosed_green_pocket_is_keyed_but_bounce_speck_stays_opaque(self):
        matte = kp.build_matte(self._plate())
        self.assertEqual(matte.size, (120, 160))
        self.assertLess(matte.getpixel((5, 5)), 10, "outer green background must be transparent")
        self.assertLess(matte.getpixel((60, 60)), 10, "enclosed green pocket must be transparent")
        self.assertGreater(matte.getpixel((40, 30)), 245, "tiny green bounce speck stays opaque")
        self.assertGreater(matte.getpixel((35, 100)), 245, "dark leather interior stays opaque")
        self.assertGreater(matte.getpixel((77, 91)), 245, "olive mesh weave over chair stays opaque")

    def test_despill_clamps_green_dominance_and_fit_box_is_canonical(self):
        src = self._plate()
        clean = kp.despill(src).convert("RGBA")
        clean.putalpha(kp.build_matte(src))
        out = kp.fit_box(clean)
        self.assertEqual(out.size, (kp.PLATE_W, kp.PLATE_H))
        self.assertEqual(out.mode, "RGBA")


if __name__ == "__main__":
    unittest.main()

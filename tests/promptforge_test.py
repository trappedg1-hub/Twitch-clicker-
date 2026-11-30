import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "tools" / "promptforge"
sys.path.insert(0, str(PKG))

import blocks  # noqa: E402
import lint as lintlib  # noqa: E402
import forge  # noqa: E402

spec = importlib.util.spec_from_file_location("comfy", PKG / "comfy.py")
comfy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comfy)


class LintTests(unittest.TestCase):
    def test_otvety_prohodyat(self):
        for pose, wardrobe in [("stretch", "closed"), ("open_seated", "open"),
                               ("legs_up", "hung"), ("side_saddle", "hung")]:
            report = lintlib.lint(forge.build(pose, wardrobe))
            self.assertFalse(report.blocked, f"{pose}/{wardrobe}: {report.render()}")

    def test_glagol_snyatiya_blokiruetsya(self):
        r = lintlib.lint("she has taken the jumpsuit off and kicks her feet up, zero shoes, five toes, five castors")
        self.assertGreaterEqual(r.score, 3)
        self.assertTrue(r.blocked)

    def test_para_stopa_plus_bele(self):
        r = lintlib.lint("soles turned to the camera, cut high over each hip, five toes, zero shoes, five castors")
        self.assertTrue(r.blocked)
        self.assertTrue(r.pairs)

    def test_guardy(self):
        r = lintlib.lint("a girl in a chair")
        joined = " ".join(r.warnings)
        self.assertIn("castors", joined)

    def test_negativnyy_prompt(self):
        neg = forge.negative()
        self.assertIn("melted toes", neg)
        self.assertIn("socks", neg)


class ForgeTests(unittest.TestCase):
    def test_blok_order(self):
        p = forge.build("legs_up", "hung")
        order = [p.find(t) for t in ("FORMAT:", "LAYOUT:", "BODY:", "FACE:", "OUTFIT:",
                                     "POSE:", "ANATOMY:", "COUNT CHECK:", "STYLE:", "BACKGROUND:")]
        self.assertTrue(all(i >= 0 for i in order), order)
        self.assertEqual(order, sorted(order))

    def test_count_check_feet_and_castors(self):
        p = forge.build("legs_up", "hung")
        self.assertIn("five toes", p)
        self.assertIn("five castors", p)
        self.assertIn("zero shoes", p)

    def test_nog_ne_trebuet_stopy(self):
        p = forge.build("stretch", "closed")
        count = p.split("COUNT CHECK:")[1].split("STYLE:")[0]
        self.assertNotIn("five toes", count)

    def test_neizvestnoe_klyuč_oshibka(self):
        with self.assertRaises(KeyError):
            forge.build("no_such_pose", "closed")
        with self.assertRaises(KeyError):
            forge.build("stretch", "no_such_wardrobe")

    def test_razmer_pod_plitu(self):
        p = forge.build("side_saddle", "hung")
        self.assertIn("848x1264", p)
        self.assertIn("2:3", p)

    def test_odna_odezhda_na_vsyu_lestnicu(self):
        # all four states must be the same garments, only the state differs
        for state in blocks.WARDROBE:
            self.assertIn("black ribbed kigurumi", blocks.WARDROBE[state])
            self.assertIn("stockings", blocks.WARDROBE[state])


class ComfyTests(unittest.TestCase):
    def test_graph(self):
        g = comfy.build("model.safetensors", "masterpiece, 1girl", seed=7, steps=28, cfg=5.0)
        self.assertEqual(g["2"]["inputs"]["text"], "masterpiece, 1girl")
        self.assertEqual(g["5"]["inputs"]["latent_image"], ["4", 0])
        self.assertEqual(g["6"]["inputs"]["samples"], ["5", 0])
        self.assertEqual(g["8"]["inputs"]["vae"], ["1", 2])
        self.assertEqual(g["9"]["inputs"]["images"], ["8", 0])

    def test_controlnet_vstavka(self):
        g = comfy.build("model.safetensors", "p", pose_image="pose.png")
        self.assertEqual(g["13"]["class_type"], "ControlNetApplyAdvanced")
        self.assertEqual(g["11"]["class_type"], "DWPreprocessor")
        self.assertEqual(g["5"]["inputs"]["model"], ["13", 1])

    def test_upscale_razmer(self):
        g = comfy.build("m.safetensors", "p", width=832, height=1216, upscale=1.5)
        self.assertEqual(g["6"]["inputs"]["width"] % 8, 0)
        self.assertEqual(g["6"]["inputs"]["height"] % 8, 0)
        self.assertGreater(g["6"]["inputs"]["width"], 832)

    def test_nekorrektnye_argumenty(self):
        for kw in [dict(ckpt="", positive="p"), dict(ckpt="m", positive=""), dict(ckpt="m", positive="p", width=830),
                   dict(ckpt="m", positive="p", steps=0), dict(ckpt="m", positive="p", cfg=0),
                   dict(ckpt="m", positive="p", seed=-1), dict(ckpt="m", positive="p", hires_denoise=0)]:
            with self.assertRaises(ValueError):
                comfy.build(**kw)


if __name__ == "__main__":
    unittest.main(verbosity=2)

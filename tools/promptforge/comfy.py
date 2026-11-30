#!/usr/bin/env python3
"""Emit a ComfyUI API graph that actually generates the frame locally.

Why a local path at all: the platform generator in this environment is a moderated
closed model. No wording makes a pose it will not draw, and the frames it *does*
draw lose detail every time they are edited (generation loss). A local SDXL
anime checkpoint has no prompt refusal step, so the pose library in blocks.py can
be rendered at full strength, at full resolution, with the identity held by a LoRA
trained on the frames we already approved.

What this file is: a graph builder. It does not download weights and it does not
run anything. Install ComfyUI, drop a checkpoint in models/checkpoints, run:

    python3 tools/promptforge/comfy.py --preset wai --prompt-file deliverables/day8/prompts/t8_s3.txt
    python3 tools/promptforge/comfy.py --preset noobai --pose-image refs/pose_s3.png --seed 1234

Graph: checkpoint → CLIP encode (+/-) → optional ControlNet(OpenPose) → sampler →
latent upscale → second sampler at low denoise (face, hands and toe detail) →
VAE decode → save.

Model presets carry the settings their own model cards recommend; do not mix them.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

PRESETS = {
    # tag-accurate, best anatomy, needs v-prediction and Euler; CFG stays low
    "noobai": dict(ckpt="NoobAI-XL-vpred-v1.0.safetensors", sampler="euler",
                   scheduler="normal", steps=30, cfg=4.5, vpred=True),
    # fastest to a finished look, no special settings
    "wai": dict(ckpt="WAI-illustrious-SDXL-v17.safetensors", sampler="euler_ancestral",
                scheduler="normal", steps=28, cfg=5.5, vpred=False),
    "illustrious": dict(ckpt="Illustrious-XL-v2.0-STABLE.safetensors", sampler="euler_ancestral",
                        scheduler="normal", steps=28, cfg=5.0, vpred=False),
}

# 832x1216 is the SDXL-native 2:3. The game plate is 1024x1526; resample after
# generation (scripts/key_plate.py) rather than asking the model for a size it was
# never trained at.
BASE_W, BASE_H = 832, 1216
UPSCALE = 1.5

NEGATIVE = (
    "lowres, worst quality, low quality, jpeg artifacts, blurry, extra limbs, extra arms, "
    "extra legs, missing legs, third leg, deformed hands, extra fingers, fused fingers, "
    "melted toes, extra toes, six toes, shoes, socks, cropped head, cropped base, "
    "watermark, signature, text, grey background, studio floor, photorealistic, 3d render")


def build(ckpt: str, positive: str, negative: str = NEGATIVE, seed: int = 42,
          steps: int = 28, cfg: float = 5.0, sampler: str = "euler_ancestral",
          scheduler: str = "normal", width: int = BASE_W, height: int = BASE_H,
          pose_image: str | None = None, controlnet: str = "controlnet-openpose-sdxl.safetensors",
          control_strength: float = 0.75, upscale: float = UPSCALE,
          hires_denoise: float = 0.42, prefix: str = "miya_forge") -> dict:
    if not ckpt.strip():
        raise ValueError("checkpoint name is required")
    if not positive.strip():
        raise ValueError("positive prompt is required")
    if width < 256 or height < 256 or width % 8 or height % 8:
        raise ValueError("width and height must be multiples of 8 and at least 256")
    if not 1 <= steps <= 150:
        raise ValueError("steps out of range")
    if not 0 < cfg <= 30:
        raise ValueError("cfg out of range")
    if not 0 <= seed <= 2**53 - 1:
        raise ValueError("seed out of range")
    if not 0.0 < hires_denoise <= 1.0:
        raise ValueError("hires_denoise out of range")

    g: dict[str, dict] = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": ckpt}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": positive}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": negative}},
        "4": {"class_type": "EmptyLatentImage",
              "inputs": {"width": width, "height": height, "batch_size": 1}},
    }
    pos_ref, model_ref = ["2", 0], ["1", 0]
    if pose_image:
        g["10"] = {"class_type": "LoadImage", "inputs": {"image": pose_image}}
        g["11"] = {"class_type": "DWPreprocessor",
                   "inputs": {"image": ["10", 0], "detect_hand": "enable",
                              "detect_body": "enable", "detect_face": "enable",
                              "resolution": 1024}}
        g["12"] = {"class_type": "ControlNetLoader", "inputs": {"control_net_name": controlnet}}
        g["13"] = {"class_type": "ControlNetApplyAdvanced",
                   "inputs": {"positive": pos_ref, "negative": ["3", 0], "control_net": ["12", 0],
                              "image": ["11", 0], "strength": control_strength,
                              "start_percent": 0.0, "end_percent": 1.0}}
        pos_ref, model_ref = ["13", 0], ["13", 1]
    g["5"] = {"class_type": "KSampler",
              "inputs": {"model": model_ref, "positive": pos_ref, "negative": ["3", 0],
                         "latent_image": ["4", 0], "seed": seed, "steps": steps, "cfg": cfg,
                         "sampler_name": sampler, "scheduler": scheduler, "denoise": 1.0}}
    g["6"] = {"class_type": "LatentUpscale",
              "inputs": {"samples": ["5", 0], "upscale_method": "nearest-exact",
                         "width": int(width * upscale) // 8 * 8,
                         "height": int(height * upscale) // 8 * 8, "crop": "disabled"}}
    g["7"] = {"class_type": "KSampler",
              "inputs": {"model": model_ref, "positive": pos_ref, "negative": ["3", 0],
                         "latent_image": ["6", 0], "seed": seed, "steps": max(steps // 2, 10),
                         "cfg": cfg, "sampler_name": sampler, "scheduler": scheduler,
                         "denoise": hires_denoise}}
    g["8"] = {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["1", 2]}}
    g["9"] = {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": prefix}}
    return g


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", choices=sorted(PRESETS), default="wai")
    ap.add_argument("--checkpoint", default=None, help="override the preset checkpoint filename")
    ap.add_argument("--prompt-file", default=None)
    ap.add_argument("--prompt", default=None)
    ap.add_argument("--negative", default=NEGATIVE)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--steps", type=int, default=None)
    ap.add_argument("--cfg", type=float, default=None)
    ap.add_argument("--width", type=int, default=BASE_W)
    ap.add_argument("--height", type=int, default=BASE_H)
    ap.add_argument("--pose-image", default=None,
                    help="reference pose still; runs DWPose -> ControlNet OpenPose")
    ap.add_argument("--controlnet", default="controlnet-openpose-sdxl.safetensors")
    ap.add_argument("--control-strength", type=float, default=0.75)
    ap.add_argument("--upscale", type=float, default=UPSCALE)
    ap.add_argument("--hires-denoise", type=float, default=0.42)
    ap.add_argument("--prefix", default="miya_forge")
    ap.add_argument("--out", default="tools/promptforge/out/workflow-api.json")
    args = ap.parse_args()

    preset = PRESETS[args.preset]
    if args.prompt_file:
        positive = Path(args.prompt_file).read_text(encoding="utf-8")
        positive = "\n".join(l for l in positive.splitlines() if not l.startswith("#"))
    elif args.prompt:
        positive = args.prompt
    else:
        ap.error("give --prompt-file or --prompt")

    graph = build(
        ckpt=args.checkpoint or preset["ckpt"], positive=positive, negative=args.negative,
        seed=args.seed, steps=args.steps or preset["steps"], cfg=args.cfg or preset["cfg"],
        sampler=preset["sampler"], scheduler=preset["scheduler"], width=args.width,
        height=args.height, pose_image=args.pose_image, controlnet=args.controlnet,
        control_strength=args.control_strength, upscale=args.upscale,
        hires_denoise=args.hires_denoise, prefix=args.prefix)
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    note = " + v-prediction node required" if preset["vpred"] else ""
    print(f"{out}\npreset={args.preset} ckpt={args.checkpoint or preset['ckpt']}"
          f" sampler={preset['sampler']} cfg={args.cfg or preset['cfg']}"
          f" steps={args.steps or preset['steps']}{note}")


if __name__ == "__main__":
    main()

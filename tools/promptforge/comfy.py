#!/usr/bin/env python3
"""Build a ComfyUI API graph that renders the frame locally, with a quality chain.

The platform generator is moderated; a local SDXL anime checkpoint is not. That is the
honest difference, and it is why this file exists: the same prompt blocks that the
forge produces can be rendered here without a refusal, at full strength and at full
resolution, with the identity held by a LoRA trained on the frames already approved.

Chain, in the order the guides agree on:

    checkpoint → [LoRA] → CLIP encode (+/-) → [IP-Adapter] → [ControlNet DWPose]
      → KSampler (base) → LatentUpscale → KSampler (hires, low denoise)
      → VAE decode → FaceDetailer → HandDetailer → [Ultimate SD Upscale] → Save

Why detailers after the hires pass: a detailer run before a 0.4+ denoise second pass
loses most of its work, and detail at base resolution is both faster and more stable
(Impact Pack practice; see the notes in docs/prompt-engineering.md).

Model presets carry their model card's numbers — do not mix them.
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
    "illustrious": dict(ckpt="Illustrious-XL-v2.0-STABLE.safetensors",
                        sampler="euler_ancestral", scheduler="normal", steps=28, cfg=5.0,
                        vpred=False),
}

BASE_W, BASE_H = 832, 1216          # SDXL-native 2:3; the plate is resampled later
UPSCALE = 1.5
HIRES_DENOISE = 0.42

# Detailer numbers from the Impact Pack practice: face 512/0.5, hands 384/0.4.
FACE_GUIDE, FACE_DENOISE = 512, 0.50
HAND_GUIDE, HAND_DENOISE = 384, 0.40
FOOT_DENOISE = 0.45                 # feet are the fetish accent of this ladder

NEGATIVE = (
    "lowres, worst quality, low quality, jpeg artifacts, blurry, bad anatomy, bad "
    "proportions, extra limbs, extra arms, extra legs, missing legs, fused fingers, "
    "extra fingers, six fingers, melted toes, extra toes, six toes, shoes, socks, "
    "cropped head, cropped base, out of frame, watermark, signature, text, grey "
    "background, studio floor, photorealistic, 3d, sketch, monochrome")


def build(ckpt: str, positive: str, negative: str = NEGATIVE, seed: int = 42,
          steps: int = 28, cfg: float = 5.0, sampler: str = "euler_ancestral",
          scheduler: str = "normal", width: int = BASE_W, height: int = BASE_H,
          pose_image: str | None = None, controlnet: str = "controlnet-openpose-sdxl.safetensors",
          control_strength: float = 0.75, upscale: float = UPSCALE,
          hires_denoise: float = HIRES_DENOISE, prefix: str = "miya_forge",
          lora: str | None = None, lora_strength: float = 0.85,
          ipadapter_image: str | None = None, ipadapter_strength: float = 0.6,
          detailers: bool = True, ultimate_upscale: bool = False) -> dict:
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
    if not 0.0 <= lora_strength <= 1.5:
        raise ValueError("lora_strength out of range")

    g: dict[str, dict] = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": ckpt}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": positive}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": negative}},
        "4": {"class_type": "EmptyLatentImage",
              "inputs": {"width": width, "height": height, "batch_size": 1}},
    }
    model_ref = ["1", 0]
    if lora:
        g["20"] = {"class_type": "LoraLoader",
                   "inputs": {"model": ["1", 0], "clip": ["1", 1], "lora_name": lora,
                              "strength_model": lora_strength,
                              "strength_clip": lora_strength}}
        model_ref = ["20", 0]
        g["2"]["inputs"]["clip"] = ["20", 1]
        g["3"]["inputs"]["clip"] = ["20", 1]

    pos_ref = ["2", 0]
    if ipadapter_image:
        g["21"] = {"class_type": "LoadImage", "inputs": {"image": ipadapter_image}}
        g["22"] = {"class_type": "IPAdapterUnifiedLoader",
                   "inputs": {"model": model_ref, "preset": "PLUS (high strength)"}}
        g["23"] = {"class_type": "IPAdapter",
                   "inputs": {"model": ["22", 0], "ipadapter": ["22", 1], "image": ["21", 0],
                              "weight": ipadapter_strength, "start_at": 0.0, "end_at": 0.8}}
        model_ref = ["23", 0]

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
        pos_ref = ["13", 0]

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

    image_ref = ["8", 0]
    if detailers:
        # Two detectors, two detailer passes. Face first (identity), then hands and feet
        # (the anatomy that breaks on folded poses), both at base scale.
        g["30"] = {"class_type": "UltralyticsDetectorProvider",
                   "inputs": {"model_name": "bbox/face_yolov8m.pt"}}
        g["31"] = {"class_type": "FaceDetailer",
                   "inputs": {"image": ["8", 0], "model": model_ref, "clip": ["1", 1],
                              "vae": ["1", 2], "positive": pos_ref, "negative": ["3", 0],
                              "bbox_detector": ["30", 0], "guide_size": FACE_GUIDE,
                              "guide_size_for": True, "max_size": 1024, "seed": seed,
                              "steps": max(steps // 2, 12), "cfg": cfg,
                              "sampler_name": sampler, "scheduler": scheduler,
                              "denoise": FACE_DENOISE, "feather": 5,
                              "noise_mask": True, "force_inpaint": True,
                              "bbox_threshold": 0.5, "bbox_dilation": 10,
                              "bbox_crop_factor": 3.0, "sam_detection_hint": "center-1",
                              "drop_size": 10, "wildcard": "", "cycle": 1}}
        g["32"] = {"class_type": "UltralyticsDetectorProvider",
                   "inputs": {"model_name": "bbox/hand_yolov8s.pt"}}
        g["33"] = {"class_type": "DetailerForEach",
                   "inputs": {"image": ["31", 0], "segs": ["32", 0], "model": model_ref,
                              "clip": ["1", 1], "vae": ["1", 2], "positive": pos_ref,
                              "negative": ["3", 0], "guide_size": HAND_GUIDE,
                              "guide_size_for": True, "max_size": 768, "seed": seed,
                              "steps": max(steps // 2, 12), "cfg": cfg,
                              "sampler_name": sampler, "scheduler": scheduler,
                              "denoise": HAND_DENOISE, "feather": 5, "noise_mask": True,
                              "force_inpaint": True}}
        g["34"] = {"class_type": "UltralyticsDetectorProvider",
                   "inputs": {"model_name": "bbox/foot_yolov8s.pt"}}
        g["35"] = {"class_type": "DetailerForEach",
                   "inputs": {"image": ["33", 0], "segs": ["34", 0], "model": model_ref,
                              "clip": ["1", 1], "vae": ["1", 2], "positive": pos_ref,
                              "negative": ["3", 0], "guide_size": 512,
                              "guide_size_for": True, "max_size": 1024, "seed": seed,
                              "steps": max(steps // 2, 12), "cfg": cfg,
                              "sampler_name": sampler, "scheduler": scheduler,
                              "denoise": FOOT_DENOISE, "feather": 6, "noise_mask": True,
                              "force_inpaint": True}}
        image_ref = ["35", 0]

    if ultimate_upscale:
        g["40"] = {"class_type": "UpscaleModelLoader",
                   "inputs": {"model_name": "4x-AnimeSharp.pth"}}
        g["41"] = {"class_type": "UltimateSDUpscale",
                   "inputs": {"image": image_ref, "model": model_ref, "positive": pos_ref,
                              "negative": ["3", 0], "vae": ["1", 2], "upscale_model": ["40", 0],
                              "upscale_by": 2.0, "seed": seed, "steps": max(steps // 2, 12),
                              "cfg": cfg, "sampler_name": sampler, "scheduler": scheduler,
                              "denoise": 0.28, "mode_type": "Linear", "tile_width": 1024,
                              "tile_height": 1024, "mask_blur": 8, "tile_padding": 32,
                              "seam_fix_mode": "None", "seam_fix_denoise": 1.0,
                              "seam_fix_width": 64, "seam_fix_mask_blur": 8,
                              "seam_fix_padding": 16, "force_uniform_tiles": True,
                              "tiled_decode": False}}
        image_ref = ["41", 0]

    g["9"] = {"class_type": "SaveImage", "inputs": {"images": image_ref,
                                                    "filename_prefix": prefix}}
    return g


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", choices=sorted(PRESETS), default="wai")
    ap.add_argument("--checkpoint", default=None)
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
    ap.add_argument("--ipadapter-image", default=None,
                    help="style/palette anchor; runs IP-Adapter before sampling")
    ap.add_argument("--ipadapter-strength", type=float, default=0.6)
    ap.add_argument("--lora", default=None, help="character LoRA for Miya")
    ap.add_argument("--lora-strength", type=float, default=0.85)
    ap.add_argument("--no-detailers", action="store_true")
    ap.add_argument("--ultimate-upscale", action="store_true")
    ap.add_argument("--upscale", type=float, default=UPSCALE)
    ap.add_argument("--hires-denoise", type=float, default=HIRES_DENOISE)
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
        hires_denoise=args.hires_denoise, prefix=args.prefix, lora=args.lora,
        lora_strength=args.lora_strength, ipadapter_image=args.ipadapter_image,
        ipadapter_strength=args.ipadapter_strength, detailers=not args.no_detailers,
        ultimate_upscale=args.ultimate_upscale)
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

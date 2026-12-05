#!/usr/bin/env python3
"""Turn a generated plate into a 5K master, then a crisp game-size plate.

Pipeline
    RGBA plate -> 4x AI upscale -> ~3.4K x 5K master (alpha reattached)
                -> Lanczos down to the 1024x1526 game box -> sharpness gate

Why a gate: "upscaled" is not the goal, "not soap" is. A soft resample looks fine in a
thumbnail and turns to mush on a retina screen, so the script measures high-frequency
detail (variance of the Laplacian on luminance) of the downscaled game plate and refuses
anything that lost too much of it. The threshold is deliberately conservative: real model
output passes, plain interpolation does not.

Backends
    api      POST /enhance to a local Real-ESRGAN service (image-enhance-api, MIT)
    binary   realesrgan-ncnn-vulkan (Apache-2.0 model, MIT binary) as a subprocess
    onnx     tiled native-resolution Real-ESRGAN ONNX on CPU (onnxruntime, no GPU/Docker)
    lanczos  pure PIL resample — a stand-in for testing the gate, NEVER for shipping

Usage
    python3 scripts/upscale_5k.py IN.png --backend api --api-url http://127.0.0.1:5000 \
        --master OUT_5k.png --game OUT_1024x1526.webp

    python3 scripts/upscale_5k.py IN.png --backend binary --binary ./realesrgan-ncnn-vulkan \
        --model realesrgan-x4plus-anime --master OUT_5k.png --game OUT_1024x1526.webp
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

PLATE_W, PLATE_H = 1024, 1526
# The game plate must carry MORE high-frequency detail than a plain resize of the source
# to the same size. That comparison is scale-correct: same pixels, same size, only the
# upscaler differs. Plain interpolation scores 1.00 by definition and is rejected here.
MIN_DETAIL_KEEP = 1.05


def _resample_rgb_with_alpha(img: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Exact float32 premultiplied Lanczos (channel-by-channel PIL 'F' mode).

    Never runs 128-step dilation on a 17MP 5K master and never lets RGB=(0,0,0) inside
    transparent pixels darken silhouette edges. Near-zero-alpha RGB is filled on the
    small output canvas only.
    """
    src = img.convert("RGBA")
    if src.size == size:
        return src
    a_f = src.getchannel("A").convert("F")
    # Normalize alpha to [0, 1] in float.
    a_arr = np.asarray(a_f, dtype=np.float32) / 255.0
    up_a = np.asarray(
        Image.fromarray(a_arr, mode="F").resize(size, Image.LANCZOS), dtype=np.float32
    )
    up_a_pos = np.clip(up_a, 0.0, 1.0)
    prem_channels: list[np.ndarray] = []
    for c in range(3):
        ch = np.asarray(src.getchannel(c), dtype=np.float32) * a_arr
        prem_channels.append(np.asarray(
            Image.fromarray(ch, mode="F").resize(size, Image.LANCZOS), dtype=np.float32
        ))
    del a_arr, ch
    safe_a = np.maximum(up_a, 1e-4)  # divide by UNCLIPPED Lanczos alpha so overshoot cancels exactly
    rgb = np.stack(prem_channels, axis=-1) / safe_a[..., None]
    rgb = np.clip(rgb, 0.0, 255.0)
    # Where coverage < 2%, division noise dominates: seed from covered neighbours on output.
    low = up_a_pos < 0.02
    if low.any() and (~low).any():
        known = up_a_pos >= 0.5
        if not known.any():
            known = ~low
        work = rgb.copy()
        work[~known] = 0.0
        for _ in range(16):
            if not (low & ~known).any() and known.all():
                break
            acc = np.zeros_like(work)
            cnt = np.zeros(known.shape, np.int16)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ks = np.zeros_like(known)
                cs = np.zeros_like(work)
                yd = slice(max(0, dy), known.shape[0] + min(0, dy))
                ys = slice(max(0, -dy), known.shape[0] - max(0, dy))
                xd = slice(max(0, dx), known.shape[1] + min(0, dx))
                xs = slice(max(0, -dx), known.shape[1] - max(0, dx))
                ks[yd, xd] = known[ys, xs]
                cs[yd, xd] = work[ys, xs]
                acc += cs * ks[:, :, None]
                cnt += ks
            grow = (~known) & (cnt > 0)
            work[grow] = acc[grow] / np.maximum(1, cnt[grow])[:, None]
            known = known | grow
        rgb[low] = work[low]
    out_arr = np.dstack([
        np.clip(np.round(rgb), 0, 255).astype(np.uint8),
        np.round(up_a_pos * 255.0).astype(np.uint8),
    ])
    return Image.fromarray(out_arr, "RGBA")


def _fill_transparent(img: Image.Image) -> Image.Image:
    """Replace all non-opaque RGB (including semi-transparent despill fringes) with the
    nearest SOLID interior colour before sending RGB to Real-ESRGAN.

    Chroma unmixing with despill headroom leaves 1 <= alpha < 240 edge pixels brighter
    than the skin/fabric inside; seeding dilation from `alpha > 0` propagated that bright
    rim outward and painted a pale 4x halo on 5K masters. Only alpha >= 240 is trustworthy.
    """
    arr = np.array(img)
    alpha = arr[:, :, 3]
    if (alpha >= 240).all():
        return img.convert("RGB")

    known = alpha >= 240
    if not known.any():
        known = alpha >= 128
    if not known.any():
        return Image.new("RGB", img.size, (0, 0, 0))
    rgb = arr[:, :, :3].astype(np.int16).copy()
    rgb[~known] = 0
    # 4-neighbour dilation with zero-padded (non-wrapping) borders; 128 px >> RRDB-6B
    # receptive field (~35 px), so every tile halo around the silhouette sees interior colour.
    for _ in range(128):
        if known.all():
            break
        acc = np.zeros_like(rgb, dtype=np.int32)
        cnt = np.zeros(known.shape, np.int16)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k_src = np.zeros_like(known)
            c_src = np.zeros_like(rgb)
            ys_dst = slice(max(0, dy), known.shape[0] + min(0, dy))
            ys_src = slice(max(0, -dy), known.shape[0] - max(0, dy))
            xs_dst = slice(max(0, dx), known.shape[1] + min(0, dx))
            xs_src = slice(max(0, -dx), known.shape[1] - max(0, dx))
            k_src[ys_dst, xs_dst] = known[ys_src, xs_src]
            c_src[ys_dst, xs_dst] = rgb[ys_src, xs_src]
            acc += c_src * k_src[:, :, None]
            cnt += k_src
        grow = (~known) & (cnt > 0)
        rgb[grow] = (acc[grow] // np.maximum(1, cnt[grow])[:, None]).astype(np.int16)
        known = known | grow
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def upscale_api(rgb: Image.Image, api_url: str, model: str, work: Path) -> Image.Image:
    src = work / "src.png"
    rgb.save(src)
    boundary = "----plate-upscale"
    body = bytearray()
    for name, value in (("model", model),):
        body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode()
    body += (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"src.png\"\r\n"
        "Content-Type: image/png\r\n\r\n"
    ).encode()
    body += src.read_bytes() + b"\r\n"
    body += f"--{boundary}--\r\n".encode()

    req = urllib.request.Request(
        api_url,
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=900) as resp:
        payload = resp.read()
    out = work / "up.png"
    out.write_bytes(payload)
    return Image.open(out).convert("RGB")


def upscale_binary(rgb: Image.Image, binary: str, model: str, work: Path, scale: int) -> Image.Image:
    src = work / "src.png"
    out = work / "up.png"
    rgb.save(src)
    cmd = [binary, "-i", str(src), "-o", str(out), "-s", str(scale), "-n", model]
    subprocess.run(cmd, check=True)
    return Image.open(out).convert("RGB")



def upscale_onnx(
    rgb: Image.Image,
    model_path: str,
    *,
    halo: int = 24,
    batch_size: int = 1,
    session: object | None = None,
) -> Image.Image:
    """v4.6.0 native-resolution tiled Real-ESRGAN ONNX (muhammad-ahmed-ghani/RealESRGAN_ONNX weights).

    Unlike that repo's demo `main.py` (which downscales the whole plate to 512x512 first and
    loses native linework), we never resize the input before inference. Every 512x512 model
    window carries a `core = 512 - 2*halo` interior plus `halo` px of reflect-padded context
    on all four sides; only the 4x-upscaled interior core is pasted. Cores tile the canvas
    without overlap, so there are zero blend seams and every edge pixel sees real context.
    """
    if session is None:
        import onnxruntime as ort

        opts = ort.SessionOptions()
        # Sandbox RAM is 3.9 GB: a single 512x512 -> 2048x2048 RRDB pass peaks ~2.3 GB.
        # Disabling ORT's CPU arena stops it from retaining multi-GB buffers across tiles.
        opts.enable_cpu_mem_arena = False
        import os
        opts.intra_op_num_threads = max(1, min(2, os.cpu_count() or 1))
        session = ort.InferenceSession(model_path, sess_options=opts, providers=["CPUExecutionProvider"])
    inp = session.get_inputs()[0]
    outp = session.get_outputs()[0]
    tile_in = int(inp.shape[2])
    if int(inp.shape[3]) != tile_in:
        raise ValueError(f"expected square ONNX input, got {inp.shape}")
    scale = int(outp.shape[2]) // tile_in
    core = tile_in - 2 * halo
    if core <= 0:
        raise ValueError("halo must be < tile_in / 2")

    arr = np.asarray(rgb.convert("RGB"), dtype=np.uint8)
    h, w = arr.shape[:2]
    padded = np.pad(arr, ((halo, halo + core), (halo, halo + core), (0, 0)), mode="reflect")
    out = np.empty((h * scale, w * scale, 3), dtype=np.uint8)

    jobs: list[tuple[int, int]] = [
        (x0, y0) for y0 in range(0, h, core) for x0 in range(0, w, core)
    ]
    dtype = np.float16 if "float16" in inp.type else np.float32
    for start in range(0, len(jobs), max(1, batch_size)):
        chunk = jobs[start:start + max(1, batch_size)]
        print(f"[onnx] tiles {start + 1}-{start + len(chunk)}/{len(jobs)}", flush=True)
        batch = np.stack([
            np.transpose(
                padded[y0:y0 + tile_in, x0:x0 + tile_in].astype(np.float32) / 255.0,
                (2, 0, 1),
            )
            for x0, y0 in chunk
        ]).astype(dtype)
        pred = session.run(None, {inp.name: batch})[0]
        for (x0, y0), tile in zip(chunk, pred):
            hwc = np.clip(np.transpose(tile.astype(np.float32), (1, 2, 0)), 0.0, 1.0)
            c0 = halo * scale
            c1 = (halo + core) * scale
            core_img = (hwc[c0:c1, c0:c1] * 255.0).round().astype(np.uint8)
            cw = min(core, w - x0) * scale
            ch = min(core, h - y0) * scale
            out[y0 * scale:y0 * scale + ch, x0 * scale:x0 * scale + cw] = core_img[:ch, :cw]
        del batch, pred
        import gc
        gc.collect()
    return Image.fromarray(out, "RGB")


def upscale_lanczos(rgb: Image.Image, scale: int) -> Image.Image:
    return rgb.resize((rgb.width * scale, rgb.height * scale), Image.LANCZOS)


def detail_score(img: Image.Image) -> float:
    """High-frequency energy of an image: variance of the Laplacian on luminance."""
    grey = np.asarray(img.convert("L"), dtype=np.float32)
    k = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=np.float32)
    h, w = grey.shape
    out = np.zeros((h - 2, w - 2), dtype=np.float32)
    for dy in range(3):
        for dx in range(3):
            weight = k[dy, dx]
            if weight:
                out += weight * grey[dy:dy + h - 2, dx:dx + w - 2]
    return float(out.var())


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--backend", choices=["api", "binary", "onnx", "lanczos"], default="api")
    ap.add_argument("--api-url", default="http://127.0.0.1:5000/enhance")
    ap.add_argument("--binary", default="realesrgan-ncnn-vulkan")
    ap.add_argument("--model", default="realesrgan-x4plus-anime")
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--onnx-model", default=".qa-out/models/RealESRGAN_ANIME_6B_512x512.onnx")
    ap.add_argument("--onnx-halo", type=int, default=24)
    ap.add_argument("--onnx-batch", type=int, default=1)
    ap.add_argument("--master", required=True)
    ap.add_argument("--game", required=True)
    ap.add_argument("--report", default=None)
    ap.add_argument(
        "--reattach-from", default=None,
        help="Reuse an existing 4x master RGB (skip inference); re-attach smoothed alpha + rebuild game sprite",
    )
    ap.add_argument(
        "--alpha-blur", type=float, default=None,
        help="Alpha Gaussian sigma in master pixels (default: 0.3 * scale = 1.2 at 4x; 0 disables)",
    )
    args = ap.parse_args(argv)

    src = Image.open(args.source).convert("RGBA")
    # Baseline: the SAME source, plainly resized to the game box. Same size as the result,
    # so the two detail scores are directly comparable.
    baseline = _resample_rgb_with_alpha(src, (PLATE_W, PLATE_H))
    baseline_detail = detail_score(baseline.convert("RGB"))

    if args.reattach_from:
        up = Image.open(args.reattach_from).convert("RGB")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            rgb = _fill_transparent(src)
            if args.backend == "api":
                up = upscale_api(rgb, args.api_url, args.model, work)
            elif args.backend == "binary":
                up = upscale_binary(rgb, args.binary, args.model, work, args.scale)
            elif args.backend == "onnx":
                up = upscale_onnx(rgb, args.onnx_model, halo=args.onnx_halo, batch_size=args.onnx_batch)
            else:
                up = upscale_lanczos(rgb, args.scale)

    # v4.6.2: 1x chroma mattes have 1px stair-steps on un-outlined skin; at 4x those become
    # 4px steps against Real-ESRGAN's smoothed RGB. A sigma of 0.3*scale (=1.2px at 4x, i.e.
    # 0.3px at 1x) anti-aliases the matte to match the AI-smoothed interior without eroding it.
    blur_sigma = (
        float(args.alpha_blur) if args.alpha_blur is not None
        else 0.3 * max(1.0, up.width / max(1, src.width))
    )
    alpha_up = src.getchannel("A").resize(up.size, Image.LANCZOS)
    if blur_sigma > 0:
        alpha_up = alpha_up.filter(ImageFilter.GaussianBlur(blur_sigma))
    master = up.convert("RGBA")
    master.putalpha(alpha_up)
    import os
    Path(args.master).parent.mkdir(parents=True, exist_ok=True)
    tmp_master = Path(str(args.master) + ".tmp")
    if str(args.master).lower().endswith(".webp"):
        master.save(tmp_master, "WEBP", quality=97, method=6, exact=True)
    else:
        master.save(tmp_master, format="PNG", compress_level=4)
    os.replace(tmp_master, args.master)

    game = _resample_rgb_with_alpha(master, (PLATE_W, PLATE_H))
    Path(args.game).parent.mkdir(parents=True, exist_ok=True)
    game.save(args.game, "WEBP", quality=94, method=6, exact=True)

    game_detail = detail_score(game.convert("RGB"))
    keep = game_detail / baseline_detail if baseline_detail else 1.0
    passed = keep >= MIN_DETAIL_KEEP

    report = {
        "source": {"file": str(args.source), "size": list(src.size)},
        "baseline": {"size": [PLATE_W, PLATE_H], "detail": round(baseline_detail, 2)},
        "master": {"file": str(args.master), "size": list(master.size)},
        "game": {"file": str(args.game), "size": list(game.size), "detail": round(game_detail, 2)},
        "detail_keep": round(keep, 3),
        "min_detail_keep": MIN_DETAIL_KEEP,
        "backend": (args.backend + "+reattach") if args.reattach_from else args.backend,
        "alpha_blur": round(blur_sigma, 3),
        "passed": passed,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(json.dumps(report, indent=2, ensure_ascii=False))

    if not passed:
        print(
            f"REJECTED: detail kept {keep:.2f} < {MIN_DETAIL_KEEP}. "
            "This plate would look soft — rerun through a real upscaler.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

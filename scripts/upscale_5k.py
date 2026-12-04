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
    ncnn     the same Real-ESRGAN ncnn weights, run in-process on the CPU (pip install ncnn)
    lanczos  pure PIL resample — a stand-in for testing the gate, NEVER for shipping

Usage
    python3 scripts/upscale_5k.py IN.png --backend api --api-url http://127.0.0.1:5000 \
        --master OUT_5k.png --game OUT_1024x1526.webp

    python3 scripts/upscale_5k.py IN.png --backend binary --binary ./realesrgan-ncnn-vulkan \
        --model realesrgan-x4plus-anime --master OUT_5k.png --game OUT_1024x1526.webp

    python3 scripts/upscale_5k.py IN.png --backend ncnn --master OUT_5k.png --game OUT_1024x1526.webp

ncnn backend notes
    The vendored weights are the ones `realesrgan-ncnn-py` ships (realesrgan-x4plus-anime: 4x, anime
    tuned). Vulkan is not available everywhere (this sandbox has no libvulkan), but the same .param/.bin
    pair runs on the CPU through the `ncnn` wheel. Full-frame inference on a 1024x1526 plate needs
    several GB, so the frame is cut into padded tiles and the overlaps are cross-faded with a linear
    ramp — same idea as the -t flag of the ncnn-vulkan binary.
"""
from __future__ import annotations

import argparse
import importlib.util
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
    rgb = img.convert("RGB").resize(size, Image.LANCZOS)
    out = rgb.convert("RGBA")
    out.putalpha(img.getchannel("A").resize(size, Image.LANCZOS))
    return out


def _fill_transparent(img: Image.Image) -> Image.Image:
    """Replace fully transparent RGB with the nearest visible colour.

    Otherwise the upscaler sees black inside the cutout and paints dark fringes along the
    silhouette. Alpha itself is never sent to the model.
    """
    arr = np.array(img)
    alpha = arr[:, :, 3]
    if (alpha > 0).all():
        return img.convert("RGB")

    filled = arr[:, :, :3].copy()
    # Nearest-visible-colour propagation by iterative dilation (cheap and deterministic).
    known = alpha > 0
    if not known.any():
        return Image.new("RGB", img.size, (0, 0, 0))
    rgb = filled.astype(np.int16)
    for _ in range(64):
        if known.all():
            break
        acc = np.zeros_like(rgb)
        cnt = np.zeros(known.shape, np.int16)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            shifted_known = np.roll(known, (dy, dx), (0, 1))
            shifted_rgb = np.roll(rgb, (dy, dx), (0, 1))
            acc += shifted_rgb * shifted_known[:, :, None]
            cnt += shifted_known
        grow = (~known) & (cnt > 0)
        rgb[grow] = (acc[grow] / cnt[grow][:, None]).astype(np.int16)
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


def _ncnn_model_paths(model_dir: str | None, name: str) -> tuple[Path, Path]:
    if model_dir:
        base = Path(model_dir)
    else:
        # Look the package up without importing it: importing needs libvulkan, which is exactly what
        # this backend avoids. Only its bundled model files are wanted.
        spec = importlib.util.find_spec("realesrgan_ncnn_py")
        locations = list(spec.submodule_search_locations or []) if spec else []
        if not locations:
            raise SystemExit(
                "ncnn backend needs the model files: pass --ncnn-dir, or pip install realesrgan-ncnn-py"
            )
        base = Path(locations[0]) / "models"
    param, binary = base / f"{name}.param", base / f"{name}.bin"
    if not param.exists() or not binary.exists():
        raise SystemExit(f"ncnn model not found: {param} / {binary}")
    return param, binary


def _ncnn_upscale_tile(net, rgb: Image.Image, in_name: str, out_name: str) -> Image.Image:
    import ncnn  # local import: the other backends must work without it

    # The model wants float input in 0..1, planar (c, h, w). `Mat.from_pixels` would hand it 0..255
    # (this binding does not normalise), which saturates the first conv and returns noise.
    arr = np.asarray(rgb, dtype=np.float32) / 255.0
    chw = np.ascontiguousarray(arr.transpose(2, 0, 1))
    ex = net.create_extractor()
    ex.input(in_name, ncnn.Mat(chw))
    ret, out = ex.extract(out_name)
    if ret != 0:
        raise SystemExit(f"ncnn extract failed ({ret})")
    plane = np.array(out)  # (c, h, w) in 0..1
    plane = np.clip(plane, 0.0, 1.0) * 255.0
    return Image.fromarray(plane.transpose(1, 2, 0).astype(np.uint8), "RGB")


def upscale_ncnn(
    rgb: Image.Image,
    model_dir: str | None,
    name: str,
    scale: int,
    tile: int = 128,
    pad: int = 24,
    threads: int = 4,
) -> Image.Image:
    """Real-ESRGAN on the CPU through ncnn, tiled so peak memory stays ~1 GB."""
    import ncnn  # local import: the other backends must work without it

    param, weights = _ncnn_model_paths(model_dir, name)
    net = ncnn.Net()
    net.opt.num_threads = threads
    if net.load_param(str(param)) != 0 or net.load_model(str(weights)) != 0:
        raise SystemExit(f"ncnn could not load {param}")

    in_name, out_name = "data", "output"
    w, h = rgb.size
    out_w, out_h = w * scale, h * scale
    acc = np.zeros((out_h, out_w, 3), np.float32)
    wsum = np.zeros((out_h, out_w, 1), np.float32)
    step = max(1, tile - 2 * pad)
    tiles = 0
    for y0 in range(0, h, step):
        for x0 in range(0, w, step):
            x1, y1 = min(x0 + tile, w), min(y0 + tile, h)
            t = rgb.crop((x0, y0, x1, y1))
            if t.width < tile or t.height < tile:
                t = t.resize((tile, tile), Image.LANCZOS)
            up = _ncnn_upscale_tile(net, t, in_name, out_name)
            # Linear ramp over the pad, flat in the middle: neighbouring tiles add up to 1 in output px.
            size = tile * scale
            edge = pad * scale
            ry = np.ones(size, np.float32)
            rx = np.ones(size, np.float32)
            if y0 > 0:
                ry[:edge] = np.linspace(1 / (edge + 1), 1, edge)
            if y0 + tile < h:
                ry[-edge:] *= np.linspace(1, 1 / (edge + 1), edge)
            if x0 > 0:
                rx[:edge] = np.linspace(1 / (edge + 1), 1, edge)
            if x0 + tile < w:
                rx[-edge:] *= np.linspace(1, 1 / (edge + 1), edge)
            ramp = np.outer(ry, rx)[..., None]
            tile_np = np.asarray(up, np.float32) * ramp
            ox, oy = x0 * scale, y0 * scale
            span_x = min(size, out_w - ox)
            span_y = min(size, out_h - oy)
            acc[oy : oy + span_y, ox : ox + span_x] += tile_np[:span_y, :span_x]
            wsum[oy : oy + span_y, ox : ox + span_x] += ramp[:span_y, :span_x]
            tiles += 1
    print(f"ncnn: {tiles} tiles of {tile}px (pad {pad}) -> {out_w}x{out_h}")
    out = acc / np.maximum(wsum, 1e-6)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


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
    ap.add_argument("--backend", choices=["api", "binary", "ncnn", "lanczos"], default="api")
    ap.add_argument("--api-url", default="http://127.0.0.1:5000/enhance")
    ap.add_argument("--binary", default="realesrgan-ncnn-vulkan")
    ap.add_argument("--model", default="realesrgan-x4plus-anime")
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--master", required=True)
    ap.add_argument("--game", required=True)
    ap.add_argument("--ncnn-dir", default=None, help="directory with <model>.param/.bin (ncnn backend)")
    ap.add_argument("--tile", type=int, default=128, help="ncnn tile size, px of the source")
    ap.add_argument("--tile-pad", type=int, default=24, help="ncnn overlap between tiles, px")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--master-quality", type=int, default=95, help="webp quality of the 5K master")
    ap.add_argument("--report", default=None)
    args = ap.parse_args(argv)

    src = Image.open(args.source).convert("RGBA")
    # Baseline: the SAME source, plainly resized to the game box. Same size as the result,
    # so the two detail scores are directly comparable.
    baseline = _resample_rgb_with_alpha(src, (PLATE_W, PLATE_H))
    baseline_detail = detail_score(baseline.convert("RGB"))

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        rgb = _fill_transparent(src)
        if args.backend == "api":
            up = upscale_api(rgb, args.api_url, args.model, work)
        elif args.backend == "binary":
            up = upscale_binary(rgb, args.binary, args.model, work, args.scale)
        elif args.backend == "ncnn":
            up = upscale_ncnn(
                rgb,
                args.ncnn_dir,
                args.model,
                args.scale,
                tile=args.tile,
                pad=args.tile_pad,
                threads=args.threads,
            )
        else:
            up = upscale_lanczos(rgb, args.scale)

    # Master keeps the AI detail; alpha is resampled separately so the silhouette never softens.
    master = up.convert("RGBA")
    master.putalpha(
        src.getchannel("A").resize(up.size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.4))
    )
    master_path = Path(args.master)
    master_path.parent.mkdir(parents=True, exist_ok=True)
    master.save(
        master_path,
        **({"quality": args.master_quality, "method": 6} if master_path.suffix.lower() == ".webp" else {}),
    )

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
        "backend": args.backend,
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

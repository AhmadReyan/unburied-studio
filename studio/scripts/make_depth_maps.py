"""Generate neural monocular depth maps for Nano Banana keyframes using Depth Anything V2 Small ONNX.

Usage:
  studio/.venv/Scripts/python.exe studio/scripts/make_depth_maps.py studio/episodes/<slug>
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

STUDIO = Path(__file__).resolve().parent.parent
MODEL = STUDIO / "models" / "depth" / "onnx" / "model.onnx"
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 3, 1, 1)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 3, 1, 1)


def infer_depth(sess: ort.InferenceSession, img_path: Path) -> np.ndarray:
    im = Image.open(img_path).convert("RGB")
    w0, h0 = im.size
    # Depth Anything V2 expects dimensions divisible by 14 (e.g. 518x518 or 392x700 for 9:16)
    in_w, in_h = 392, 700
    im_r = im.resize((in_w, in_h), Image.Resampling.BICUBIC)
    arr = np.asarray(im_r, dtype=np.float32) / 255.0
    x = arr.transpose(2, 0, 1)[None, ...]  # (1, 3, H, W)
    x = (x - IMAGENET_MEAN) / IMAGENET_STD

    inp_name = sess.get_inputs()[0].name
    out = sess.run(None, {inp_name: x})[0]
    dep = np.squeeze(out).astype(np.float32)  # (H, W), higher = closer in Depth Anything V2

    # Robust 2nd..98th percentile normalization -> [0, 1] (0 = far background, 1 = close foreground)
    lo, hi = np.percentile(dep, 2.0), np.percentile(dep, 98.0)
    dep = np.clip((dep - lo) / max(1e-6, hi - lo), 0.0, 1.0)
    # Gentle edge-softening blur prevents harsh stretched triangles during 3D parallax camera pans
    dep = gaussian_filter(dep, sigma=3.5)
    dep = np.clip((dep - dep.min()) / max(1e-6, dep.max() - dep.min()), 0.0, 1.0)

    # Upscale cleanly in float32 then quantize to 16-bit PNG
    dep_f = Image.fromarray(dep.astype(np.float32), mode="F").resize(
        (w0 // 2, h0 // 2), Image.Resampling.BICUBIC
    )
    arr_f = np.clip(np.asarray(dep_f, dtype=np.float32), 0.0, 1.0)
    return (arr_f * 65535.0).astype(np.uint16)


def depth_to_normal_rgb(dep16: np.ndarray, strength: float = 18.0) -> np.ndarray:
    """Derive tangent-space RGB normal map from 16-bit depth (`open-films` relighting trick)."""
    z = dep16.astype(np.float32) / 65535.0
    z = gaussian_filter(z, sigma=1.6)
    dz_dy, dz_dx = np.gradient(z)
    # OpenGL/Blender tangent-space normal: +X right, +Y up (invert image y-down gradient), +Z toward camera
    nx = -dz_dx * strength
    ny = dz_dy * strength
    nz = np.ones_like(z, dtype=np.float32)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx, ny, nz = nx / norm, ny / norm, nz / norm
    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=Path)
    ap.add_argument("--dir", default="keyframes", help="folder inside the episode that holds the stills (cel pipeline: frames)")
    ap.add_argument("--pattern", default="kf*.png")
    args = ap.parse_args()
    ep = args.episode.resolve()
    kf_dir = ep / args.dir
    out_dir = kf_dir / "depth"
    norm_dir = kf_dir / "normal"
    out_dir.mkdir(parents=True, exist_ok=True)
    norm_dir.mkdir(parents=True, exist_ok=True)

    sess = ort.InferenceSession(str(MODEL), providers=["CPUExecutionProvider"])
    files = sorted(p for p in kf_dir.glob(args.pattern))
    if not files:
        raise SystemExit(f"No {args.pattern} found in {kf_dir}")

    TW, TH = 270, 480
    cols = min(4, len(files))
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (TW * cols, TH * rows), (16, 16, 20))
    draw = ImageDraw.Draw(sheet)

    for idx, p in enumerate(files):
        dep16 = infer_depth(sess, p)
        out_p = out_dir / p.name
        Image.fromarray(dep16).save(out_p)
        nrm_rgb = depth_to_normal_rgb(dep16, strength=22.0)
        Image.fromarray(nrm_rgb, mode="RGB").save(norm_dir / p.name)
        vis8 = (dep16 >> 8).astype(np.uint8)
        tile = Image.fromarray(vis8, mode="L").convert("RGB").resize((TW, TH), Image.Resampling.LANCZOS)
        x, y = (idx % cols) * TW, (idx // cols) * TH
        sheet.paste(tile, (x, y))
        draw.rectangle([x + 4, y + 4, x + 170, y + 22], fill=(0, 0, 0))
        draw.text((x + 8, y + 7), p.name, fill=(255, 235, 130))
        print(f"DEPTH+NORMAL_OK {out_p.name} ({dep16.shape[1]}x{dep16.shape[0]})")

    (ep / "review").mkdir(exist_ok=True)
    sheet_p = ep / "review" / "depth_sheet.png"
    sheet.save(sheet_p)
    print(f"DEPTH_SHEET_OK {sheet_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Generate 1080x1920 cel-animation frames via fal.ai Nano Banana (`fal-ai/nano-banana-2/edit`).

Usage:
  studio/.venv/Scripts/python.exe studio/scripts/generate_cel_fal.py <episode_dir> --jobs <jobs.json> [--only s01,s03] [--model fal-ai/nano-banana-2/edit] [--workers 4]
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image, ImageOps

SCRIPTS = Path(__file__).resolve().parent
STUDIO = SCRIPTS.parent
ROOT = STUDIO.parent


def load_env() -> None:
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if "=" in s and not s.startswith("#"):
                k, v = s.split("=", 1)
                if v.strip():
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def file_to_data_uri(path: Path) -> str:
    # Resize ref slightly to 756x1344 JPEG q=90 to keep JSON payloads fast & compact
    im = Image.open(path).convert("RGB")
    im.thumbnail((768, 1365), Image.Resampling.LANCZOS)
    buf = BytesIO()
    im.save(buf, format="JPEG", quality=90)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def generate_one(ep: Path, job: dict, model: str, force: bool = False) -> tuple[str, str]:
    name = job["name"]
    out_path = ep / job["out"]
    if out_path.exists() and not force:
        return name, f"SKIP (exists): {out_path.name}"

    fal_key = os.environ["FAL_KEY"]
    headers = {
        "Authorization": f"Key {fal_key}",
        "Content-Type": "application/json",
    }

    refs = []
    for r in job.get("refs", []):
        rp = ep / r
        if not rp.exists():
            raise RuntimeError(f"{name}: missing ref image {rp}")
        refs.append(file_to_data_uri(rp))

    payload: dict = {
        "prompt": job["prompt"],
        "aspect_ratio": "9:16",
        "output_format": "png",
        "num_images": 1,
        "safety_tolerance": "4",
    }
    if refs:
        payload["image_urls"] = refs
    if "nano-banana-2" in model or "nano-banana-pro" in model:
        payload["resolution"] = "1K"

    submit_url = f"https://queue.fal.run/{model}"
    r = requests.post(submit_url, headers=headers, json=payload, timeout=120)
    if r.status_code >= 400:
        raise RuntimeError(f"{name}: submit failed ({r.status_code}): {r.text[:500]}")
    sub = r.json()
    status_url = sub.get("status_url")
    response_url = sub.get("response_url")

    if status_url and response_url:
        for _ in range(120):
            st = requests.get(status_url, headers=headers, timeout=30).json()
            state = st.get("status", "UNKNOWN")
            if state == "COMPLETED":
                break
            if state in ("FAILED", "CANCELLED"):
                raise RuntimeError(f"{name}: fal failed: {st}")
            time.sleep(2.5)
        else:
            raise RuntimeError(f"{name}: timed out")
        res = requests.get(response_url, headers=headers, timeout=60).json()
    else:
        res = sub

    imgs = res.get("images") or []
    if not imgs or not imgs[0].get("url"):
        raise RuntimeError(f"{name}: no image URL in response: {str(res)[:400]}")

    img_bytes = requests.get(imgs[0]["url"], timeout=120).content
    im = Image.open(BytesIO(img_bytes)).convert("RGB")
    src_sz = im.size
    out_im = ImageOps.fit(im, (1080, 1920), method=Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_im.save(out_path, "PNG")
    return name, f"OK {out_path.name} (src={src_sz} -> 1080x1920)"


def main() -> int:
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("episode", type=Path)
    ap.add_argument("--jobs", type=Path, required=True)
    ap.add_argument("--model", default="fal-ai/nano-banana-2/edit")
    ap.add_argument("--only", help="Comma-separated job names (e.g. s01,s03)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    ep = args.episode.resolve()
    jobs = json.loads(args.jobs.read_text(encoding="utf-8"))
    if args.only:
        wanted = {x.strip() for x in args.only.split(",") if x.strip()}
        jobs = [j for j in jobs if j["name"] in wanted]

    print(f"Running {len(jobs)} jobs on {args.model} (workers={args.workers})...", flush=True)
    failed = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = {pool.submit(generate_one, ep, j, args.model, args.force): j["name"] for j in jobs}
        for fut in as_completed(futs):
            jname = futs[fut]
            try:
                name, msg = fut.result()
                print(f"  [{name}] {msg}", flush=True)
            except Exception as exc:
                print(f"  [{jname}] FAIL: {exc}", flush=True)
                failed.append((jname, str(exc)))

    if failed:
        print(f"FAILED {len(failed)} jobs:", [f[0] for f in failed])
        return 1
    print("ALL_JOBS_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

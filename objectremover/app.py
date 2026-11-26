"""Moebius-only Bottle UI for masked furniture removal."""

import io
import logging
import os
import sys

import numpy as np
from pathlib import Path
from uuid import uuid4

from bottle import Bottle, request, response, static_file
from PIL import Image, ImageFilter, ImageOps, UnidentifiedImageError

ROOT = Path(__file__).resolve().parent
MOEBIUS = ROOT / "vendor" / "Moebius"
OUTPUTS = ROOT / "outputs"
OUTPUTS.mkdir(exist_ok=True)
MAX_BYTES = 25 * 1024 * 1024
MAX_PIXELS = 16_000_000

app = Bottle()
_pipe = None


def load_model():
    """Load Moebius's own model and VAE once, on the GPU."""
    global _pipe
    if _pipe is not None:
        return _pipe

    import torch
    from diffusers import AutoencoderKL, DDIMScheduler

    sys.path.insert(0, str(MOEBIUS))
    from removal.v1_2 import build_removal_model, load_cfg, load_removal_model
    from removal.v1_2.pipeline import RemovalSDXLPipeline_BatchMode

    config = load_cfg(str(MOEBIUS / "config/model_cfg/moebius.yaml"))
    config["vae"]["model_dir"] = str(MOEBIUS / "weight/vae")

    model = build_removal_model(config, 20)
    load_removal_model(
        model,
        str(MOEBIUS / "weight/Moebius/ft_places2/diffusion_pytorch_model.bin"),
        device="cpu",
    )
    vae = AutoencoderKL.from_pretrained(config["vae"]["model_dir"])
    scheduler = DDIMScheduler(
        beta_start=0.00085,
        beta_end=0.012,
        beta_schedule="scaled_linear",
        num_train_timesteps=1000,
        clip_sample=False,
    )
    _pipe = RemovalSDXLPipeline_BatchMode(
        removal_model=model,
        vae=vae,
        scheduler=scheduler,
        device="cuda",
        dtype=torch.float32,
    )
    logging.warning("Moebius ft_places2 loaded on CUDA")
    return _pipe


def moebius_remove(image, mask):
    mask = mask.point(lambda v: 255 if v >= 128 else 0)
    if mask.getbbox() is None:
        raise ValueError("Paint over an object before clicking Remove")
    mask = mask.filter(ImageFilter.MaxFilter(7))
    mask.save(OUTPUTS / "_moebius_mask.png")

    # Moebius's Lambda attention assumes a square token grid.
    # Letterbox without changing the photograph's aspect ratio.
    width, height = image.size
    scale = 512 / max(width, height)
    new_width = max(1, round(width * scale))
    new_height = max(1, round(height * scale))
    left = (512 - new_width) // 2
    top = (512 - new_height) // 2
    right = 512 - new_width - left
    bottom = 512 - new_height - top

    resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
    resized_mask = mask.resize((new_width, new_height), Image.Resampling.NEAREST)
    square_image = Image.fromarray(np.pad(
        np.asarray(resized),
        ((top, bottom), (left, right), (0, 0)),
        mode="edge",
    ))
    square_mask = Image.new("L", (512, 512), 0)
    square_mask.paste(resized_mask, (left, top))

    import torch
    pipe = load_model()
    with torch.inference_mode():
        raw = pipe(
            [square_image], [square_mask],
            image_size=512,
            num_steps=20,
            guidance_scale=2.5,
            noise_offset=0.0357,
            paste=False,
        )[0]

    # Undo letterboxing and restore the photograph's original dimensions.
    raw = raw.crop((left, top, left + new_width, top + new_height))
    raw = raw.resize(image.size, Image.Resampling.LANCZOS)
    raw.save(OUTPUTS / "_moebius_raw.png")
    return Image.composite(raw, image, mask)


def read_image(upload, *, mode):
    if upload is None:
        raise ValueError("Missing image or mask")
    data = upload.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Uploaded file exceeds 25 MB")
    try:
        with Image.open(io.BytesIO(data)) as source:
            if source.width * source.height > MAX_PIXELS:
                raise ValueError("Image exceeds 16 megapixels")
            return ImageOps.exif_transpose(source).convert(mode)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Unsupported or corrupt image") from exc


@app.get("/")
def index():
    return static_file("index.html", root=str(ROOT / "static"))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/outputs/<filename:re:[0-9a-f]{32}\\.png>")
def output(filename):
    return static_file(filename, root=str(OUTPUTS), mimetype="image/png")


@app.post("/remove")
def remove():
    try:
        image = read_image(request.files.get("image"), mode="RGB")
        mask = read_image(request.files.get("mask"), mode="L")
        if image.size != mask.size:
            raise ValueError("Image and mask dimensions must match")
        result = moebius_remove(image, mask)
    except ValueError as exc:
        response.status = 400
        return {"error": str(exc)}
    except Exception:
        logging.exception("Moebius removal failed")
        response.status = 500
        return {"error": "Processing failed; see the server log"}

    filename = f"{uuid4().hex}.png"
    result.save(OUTPUTS / filename)
    return {"url": f"/outputs/{filename}"}


if __name__ == "__main__":
    from bottle import run
    run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8990")))

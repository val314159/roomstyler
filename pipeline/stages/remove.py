"""Moebius object removal stage for the unified pipeline."""
import logging
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
MOEBIUS = ROOT / "vendor" / "Moebius"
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
    return Image.composite(raw, image, mask)


def process(src, dst, original, options):
    with Image.open(src) as source, Image.open(options["mask"]) as painted:
        image = source.convert("RGB")
        mask = painted.convert("L")
    if image.size != mask.size:
        raise ValueError("Image and mask dimensions must match")
    moebius_remove(image, mask).save(dst, format="PNG")

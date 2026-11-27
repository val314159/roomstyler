"""Standalone Bottle UI for one-off AI virtual staging tests."""

import io
import logging
import os
from pathlib import Path
from uuid import uuid4

from bottle import Bottle, request, response, static_file
from PIL import Image, ImageOps, UnidentifiedImageError

ROOT = Path(__file__).resolve().parent
OUTPUTS = ROOT / "outputs"
STATIC = ROOT / "static"
OUTPUTS.mkdir(exist_ok=True)
MAX_BYTES = 25 * 1024 * 1024
MAX_PIXELS = 16_000_000

app = Bottle()
_pipe = None

ROOM_TYPES = {
    "living_room": "living room",
    "bedroom": "bedroom",
    "dining_room": "dining room",
    "home_office": "home office",
}

STYLES = {
    "scandinavian": "warm contemporary Scandinavian",
    "modern": "clean contemporary modern",
    "farmhouse": "modern farmhouse",
    "minimalist": "minimalist luxury",
    "coastal": "light coastal",
}

FURNISHING = {
    "minimal": (
        "Use only essential furniture. Keep generous open floor space and a clean, uncluttered feel."
    ),
    "balanced": (
        "Create a comfortably furnished room with natural spacing, believable walking paths, and tasteful decor."
    ),
    "full": (
        "Create a fully furnished and styled room with layered decor and accessories, while avoiding clutter."
    ),
}


def load_pipe():
    global _pipe
    if _pipe is not None:
        return _pipe

    import torch
    from diffusers import Flux2KleinPipeline

    logging.warning("Loading FLUX.2 Klein virtual staging pipeline")
    _pipe = Flux2KleinPipeline.from_pretrained(
        "black-forest-labs/FLUX.2-klein-4B",
        dtype=torch.bfloat16,
    ).to("cuda")
    return _pipe


def build_prompt(room_type: str, style: str, furnishing: str, custom_notes: str) -> str:
    room = ROOM_TYPES.get(room_type, "room")
    style_text = STYLES.get(style, "contemporary")
    furnishing_text = FURNISHING.get(
        furnishing,
        "Create a comfortably furnished room with realistic spacing and tasteful decor.",
    )
    notes = custom_notes.strip()
    extra = f" Additional instructions: {notes}" if notes else ""

    return (
        f"Virtually stage this empty {room} for a premium real estate listing. "
        f"Use a {style_text} interior design style. "
        f"{furnishing_text} "
        f"Add realistic furniture, decor, and lighting accents appropriate for a {room}. "
        f"Furniture must have realistic scale, natural placement, correct perspective, and believable contact shadows. "
        f"Preserve the EXACT existing architecture, walls, windows, doors, ceiling, flooring, built-ins, and camera viewpoint. "
        f"Do not alter the structure of the room. Produce a photorealistic professional real estate photograph.{extra}"
    )


def read_image(upload, *, mode):
    if upload is None:
        raise ValueError("Missing input image")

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


def stage_image(image, *, room_type: str, style: str, furnishing: str, custom_notes: str, seed: int):
    import torch

    prompt = build_prompt(room_type, style, furnishing, custom_notes)
    pipe = load_pipe()

    scale = min(1.0, 1024 / max(image.size))
    size = tuple(max(256, round(d * scale / 16) * 16) for d in image.size)
    source = image.resize(size, Image.Resampling.LANCZOS)

    result = pipe(
        prompt=prompt,
        image=source,
        width=size[0],
        height=size[1],
        guidance_scale=1.0,
        num_inference_steps=4,
        generator=torch.Generator(device="cuda").manual_seed(seed),
    ).images[0]

    return result.resize(image.size, Image.Resampling.LANCZOS), prompt


@app.get("/")
def index():
    return static_file("index.html", root=str(STATIC))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/outputs/<filename:re:[0-9a-f]{32}_(input|output)\\.png>")
def output(filename):
    return static_file(filename, root=str(OUTPUTS), mimetype="image/png")


@app.post("/stage")
def stage():
    try:
        image = read_image(request.files.get("image"), mode="RGB")
        room_type = request.forms.get("room_type", "living_room")
        style = request.forms.get("style", "scandinavian")
        furnishing = request.forms.get("furnishing", "balanced")
        custom_notes = request.forms.get("custom_notes", "")
        seed = int(request.forms.get("seed", "42"))

        result, prompt = stage_image(
            image,
            room_type=room_type,
            style=style,
            furnishing=furnishing,
            custom_notes=custom_notes,
            seed=seed,
        )
    except ValueError as exc:
        response.status = 400
        return {"error": str(exc)}
    except Exception:
        logging.exception("Virtual staging failed")
        response.status = 500
        return {"error": "Processing failed; see the server log"}

    base = uuid4().hex
    input_name = f"{base}_input.png"
    output_name = f"{base}_output.png"
    image.save(OUTPUTS / input_name)
    result.save(OUTPUTS / output_name)

    return {
        "input_url": f"/outputs/{input_name}",
        "output_url": f"/outputs/{output_name}",
        "prompt": prompt,
    }


if __name__ == "__main__":
    from bottle import run

    run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8991")))

"""Small standalone Bottle UI for masked object removal."""

import io
import logging
import os
from pathlib import Path
from uuid import uuid4

from bottle import Bottle, request, response, static_file
from PIL import Image, ImageOps, UnidentifiedImageError

from remover import ObjectRemover

ROOT = Path(__file__).resolve().parent
OUTPUTS = ROOT / "outputs"
OUTPUTS.mkdir(exist_ok=True)
MAX_BYTES = 25 * 1024 * 1024
MAX_PIXELS = 16_000_000

app = Bottle()
remover = ObjectRemover()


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
        result = remover.remove(image, mask)
    except ValueError as exc:
        response.status = 400
        return {"error": str(exc)}
    except Exception:
        # Keep server-side implementation details out of HTTP responses.
        logging.exception("Object removal failed")
        response.status = 500
        return {"error": "Processing failed; see the server log"}

    filename = f"{uuid4().hex}.png"
    result.save(OUTPUTS / filename)
    return {"url": f"/outputs/{filename}"}


if __name__ == "__main__":
    from bottle import run

    run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8990")))

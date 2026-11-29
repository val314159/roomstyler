"""Standalone automatic reference-based image finishing UI."""

import io
import logging
import os
from pathlib import Path
from uuid import uuid4

from bottle import Bottle, request, response, static_file
from PIL import Image, ImageOps, UnidentifiedImageError

from finisher import finish

ROOT = Path(__file__).resolve().parent
OUTPUTS = ROOT / "outputs"
OUTPUTS.mkdir(exist_ok=True)
MAX_BYTES = 25 * 1024 * 1024
MAX_PIXELS = 16_000_000

app = Bottle()


def read_image(upload, label):
    if upload is None:
        raise ValueError(f"Missing {label} photo")
    data = upload.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"{label} photo exceeds 25 MB")
    try:
        with Image.open(io.BytesIO(data)) as src:
            if src.width * src.height > MAX_PIXELS:
                raise ValueError(f"{label} photo exceeds 16 megapixels")
            return ImageOps.exif_transpose(src).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError(f"Unsupported or corrupt {label} photo") from exc


@app.get("/")
def index():
    return static_file("index.html", root=str(ROOT / "static"))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/outputs/<filename:re:[0-9a-f]{32}_(original|processed|finished)\\.png>")
def output(filename):
    return static_file(filename, root=str(OUTPUTS), mimetype="image/png")


@app.post("/finish")
def finish_route():
    try:
        original = read_image(request.files.get("original"), "Original")
        processed = read_image(request.files.get("processed"), "Processed")
        if original.width * processed.height != original.height * processed.width:
            raise ValueError("Original and processed photos must have the same aspect ratio")
        result, report = finish(original, processed)
    except ValueError as exc:
        response.status = 400
        return {"error": str(exc)}
    except Exception:
        logging.exception("Automatic image finishing failed")
        response.status = 500
        return {"error": "Processing failed; see the server log"}

    key = uuid4().hex
    names = {kind: f"{key}_{kind}.png" for kind in ("original", "processed", "finished")}
    original.save(OUTPUTS / names["original"])
    processed.save(OUTPUTS / names["processed"])
    result.save(OUTPUTS / names["finished"])
    return {
        "original_url": f"/outputs/{names['original']}",
        "processed_url": f"/outputs/{names['processed']}",
        "finished_url": f"/outputs/{names['finished']}",
        "report": report.to_dict(),
    }


if __name__ == "__main__":
    from bottle import run
    run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8992")))

from io import BytesIO
from pathlib import Path
from uuid import uuid4

from bottle import Bottle, request, response, run, static_file
from PIL import Image, UnidentifiedImageError

from models.flux import FluxBackend
from styles import STYLES, edit_prompt

app = Bottle()
OUTPUTS = Path(__file__).parent / "outputs"
OUTPUTS.mkdir(exist_ok=True)
backend = None


def page(result="", error=""):
    options = "".join(f'<option value="{s}">{s.title()}</option>' for s in STYLES)
    result_html = f'<p><img src="/outputs/{result}" style="max-width:100%"></p>' if result else ""
    error_html = f'<p style="color:#c33">{error}</p>' if error else ""
    return f"""<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>RoomStyler</title><main style="max-width:780px;margin:3rem auto;font:18px system-ui;padding:0 1rem">
    <h1>RoomStyler</h1><p>Upload a room photo, pick a style, generate an edit.</p>
    <form action="/generate" method="post" enctype="multipart/form-data">
    <p><input type="file" name="image" accept="image/*" required></p>
    <p><select name="style">{options}</select> <button>Generate</button></p>
    </form>{error_html}{result_html}</main>"""


@app.get("/")
def home():
    return page()


@app.get("/favicon.ico")
def favicon():
    return ''


@app.post("/generate")
def generate():
    global backend
    upload = request.files.get("image")
    style = request.forms.get("style", "scandinavian")
    if style not in STYLES or not upload:
        response.status = 400
        return page(error="Missing image or invalid style")
    try:
        raw = upload.file.read(20 * 1024 * 1024 + 1)
        if len(raw) > 20 * 1024 * 1024:
            raise ValueError("Image exceeds 20 MB")
        image = Image.open(BytesIO(raw)).convert("RGB")
        if backend is None:
            backend = FluxBackend()
        result = backend.generate(image, edit_prompt(style))
        name = f"{uuid4().hex}.png"
        result.save(OUTPUTS / name)
        return page(result=name)
    except (UnidentifiedImageError, ValueError) as exc:
        response.status = 400
        return page(error=str(exc))


@app.get("/outputs/<filename:re:[0-9a-f]{32}\\.png>")
def output(filename):
    return static_file(filename, root=str(OUTPUTS))


if __name__ == "__main__":
    run(app, host="127.0.0.1", port=8989)

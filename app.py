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


def page(result="", error="", original="", style="scandinavian"):
    options = "".join(
        f'<option value="{s}"{" selected" if s == style else ""}>{s.title()}</option>'
        for s in STYLES
    )
    original_src = f'src="/outputs/{original}"' if original else ""
    preview_hidden = "" if original else "hidden"
    result_html = (
        f'<figure id="result"><figcaption>Generated</figcaption>'
        f'<img src="/outputs/{result}" alt="Restyled room"></figure>'
        if result else ""
    )
    error_html = f'<p style="color:#c33">{error}</p>' if error else ""
    return f"""<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>RoomStyler</title>
    <style>
    .comparison {{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%, 300px),1fr));gap:1rem}}
    figure {{margin:0}}
    figure img {{display:block;width:100%;height:auto;margin-top:.5rem}}
    </style>
    <main style="max-width:1000px;margin:3rem auto;font:18px system-ui;padding:0 1rem">
    <h1>RoomStyler</h1><p>Upload a room photo, pick a style, generate an edit.</p>
    <form action="/generate" method="post" enctype="multipart/form-data">
    <p><input id="image" type="file" name="image" aria-label="Room photo" accept="image/*" required></p>
    <p><select name="style">{options}</select> <button>Generate</button></p>
    </form>{error_html}
    <div class="comparison">
      <figure id="original" {preview_hidden}><figcaption>Original</figcaption>
        <img id="preview" {original_src} alt="Original room">
      </figure>
      {result_html}
    </div>
    </main>
    <script>
    const input = document.getElementById("image");
    const original = document.getElementById("original");
    const preview = document.getElementById("preview");
    const result = document.getElementById("result");
    let previewUrl;
    input.addEventListener("change", () => {{
      const file = input.files[0];
      if (!file) return;
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = URL.createObjectURL(file);
      preview.src = previewUrl;
      original.hidden = false;
      if (result) result.hidden = true;
    }});
    </script>"""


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
        original = f"{uuid4().hex}.png"
        result.save(OUTPUTS / name)
        image.save(OUTPUTS / original)
        return page(result=name, original=original, style=style)
    except (UnidentifiedImageError, ValueError) as exc:
        response.status = 400
        return page(error=str(exc))


@app.get("/outputs/<filename:re:[0-9a-f]{32}\\.png>")
def output(filename):
    return static_file(filename, root=str(OUTPUTS))


if __name__ == "__main__":
    run(app, host="127.0.0.1", port=8989)

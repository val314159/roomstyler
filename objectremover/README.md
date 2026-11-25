# ObjectRemover

A small, standalone **masked object removal** tool. Bottle UI + LaMa inpainting.

- Upload a JPEG, PNG, or WebP photograph.
- Paint red over an object **and its shadow** (brush/eraser/undo/clear).
- Click **Remove object** to fill the masked region.
- Compare the painted original with the result, then download the PNG.

## Install and run on Newport

```bash
./install.sh
make serve
```

Open <http://127.0.0.1:8990>.

`install.sh` creates its own Python 3.12 environment and installs CUDA 12.8 PyTorch for Blackwell. This can take time and disk space. To reuse **RoomStyler's existing venv** instead, install only the new packages there:

```bash
/path/to/roomstyler/.venv/bin/pip install -r requirements.txt
/path/to/roomstyler/.venv/bin/python app.py
```

On the first removal, the app downloads the pretrained LaMa TorchScript weights to `~/.cache/objectremover/big-lama.pt`. Set `LAMA_MODEL=/path/to/big-lama.pt` to reuse an existing download. They are **not** bundled in this project. The server listens only on localhost.

## Python integration

`remover.py` is the reusable part. Pass an RGB image and an 8-bit grayscale mask; **white = remove**, **black = preserve**.

```python
from PIL import Image
from remover import ObjectRemover

image = Image.open("room.jpg")
mask = Image.open("mask.png")
result = ObjectRemover().remove(image, mask)
result.save("result.png")
```

Instantiate `ObjectRemover` **once per worker** and reuse it; model loading is lazy.

There is also a CLI: `python cli.py input.jpg mask.png output.png`. Run `make test` to execute mask/preservation tests (they use a mock inpainting model, not actual LaMa weights).

## Notes

- LaMa is a **dedicated inpainting model**, not FLUX. It requires a mask, not an English prompt. This makes it useful as a fast, independent operation in a larger pipeline.
- Best for clutter, small/medium furniture, and unobstructed backgrounds. Removing a large sofa from a complex room may invent implausible floor/wall details.
- Original pixels **outside the slightly expanded mask** are copied exactly from the input. Inpainting cannot recover surfaces that were never photographed.
- Currently synchronous and single-user; fine for local experimentation, not an exposed production service.
- For commercial deployment, verify the LaMa checkpoint license/attribution and your input-image permissions. The LaMa model originated with Samsung Research (Apache-2.0); this project downloads the publicly hosted TorchScript conversion from `enesmsahin/simple-lama-inpainting`.

## Structure

```text
app.py                  Bottle routes, validation, saving results
remover.py              Standalone inpainting operation
static/index.html       Upload / paint mask / compare / download
outputs/                Generated images (gitignored)
```

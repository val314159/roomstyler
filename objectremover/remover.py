"""Masked object removal using the Apache-2.0 LaMa TorchScript checkpoint."""

import os
import shutil
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import torch
from PIL import Image, ImageFilter

MODEL_URL = "https://github.com/enesmsahin/simple-lama-inpainting/releases/download/v0.1.0/big-lama.pt"
DEFAULT_WEIGHTS = Path.home() / ".cache" / "objectremover" / "big-lama.pt"


def weights_path() -> Path:
    override = os.environ.get("LAMA_MODEL")
    path = Path(override).expanduser() if override else DEFAULT_WEIGHTS
    if path.exists():
        return path
    if override:
        raise FileNotFoundError(f"LAMA_MODEL file does not exist: {path}")

    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".download")
    try:
        with urlopen(MODEL_URL, timeout=120) as src, temp.open("wb") as out:
            shutil.copyfileobj(src, out)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path


class ObjectRemover:
    """Create once and reuse: model weights load on the first removal."""

    def __init__(self, device=None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self._model = None

    def remove(self, image: Image.Image, mask: Image.Image) -> Image.Image:
        image = image.convert("RGB")
        mask = mask.convert("L")
        if mask.size != image.size:
            raise ValueError("Image and mask dimensions must match")
        mask = mask.point(lambda x: 255 if x >= 128 else 0)
        if mask.getbbox() is None:
            raise ValueError("Paint over an object before clicking Remove")

        # Expand selection slightly to cover object edges. Preserved pixels
        # outside this region are restored verbatim after the model runs.
        mask = mask.filter(ImageFilter.MaxFilter(7))
        if self._model is None:
            self._model = torch.jit.load(str(weights_path()), map_location=self.device)
            self._model.eval().to(self.device)

        w, h = image.size
        pad_h = (-h) % 8
        pad_w = (-w) % 8
        rgb = np.asarray(image, dtype=np.float32) / 255.0
        selected = np.asarray(mask, dtype=np.float32) / 255.0
        rgb = np.pad(rgb, ((0, pad_h), (0, pad_w), (0, 0)), mode="edge")
        selected = np.pad(selected, ((0, pad_h), (0, pad_w)), mode="edge")

        x = torch.from_numpy(rgb).permute(2, 0, 1).unsqueeze(0).to(self.device)
        m = torch.from_numpy(selected).unsqueeze(0).unsqueeze(0).to(self.device)
        with torch.inference_mode():
            filled = self._model(x, m)
        filled = filled[0, :, :h, :w].permute(1, 2, 0).cpu().numpy()
        filled = Image.fromarray(np.uint8(np.clip(filled * 255, 0, 255)))
        return Image.composite(filled, image, mask)

import torch
from diffusers import Flux2KleinPipeline
from PIL import Image

from .base import Backend


class FluxBackend(Backend):
    def __init__(self, checkpoint="black-forest-labs/FLUX.2-klein-4B"):
        if not torch.cuda.is_available():
            raise RuntimeError("This backend requires a CUDA GPU")
        self.pipe = Flux2KleinPipeline.from_pretrained(
            checkpoint, torch_dtype=torch.bfloat16
        ).to("cuda")

    def generate(self, image, prompt, seed=42):
        image = image.convert("RGB")
        scale = min(1.0, 1024 / max(image.size))
        width = max(256, round(image.width * scale / 16) * 16)
        height = max(256, round(image.height * scale / 16) * 16)
        image = image.resize((width, height), Image.Resampling.LANCZOS)

        return self.pipe(
            image=image,
            prompt=prompt,
            width=width,
            height=height,
            num_inference_steps=4,
            guidance_scale=1.0,
            generator=torch.Generator(device="cuda").manual_seed(seed),
        ).images[0]

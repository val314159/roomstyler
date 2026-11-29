from PIL import Image
from .models import get_flux
from .styles import edit_prompt


def process(src, dst, original, options):
    import torch

    prompt = (options.get('prompt') or '').strip() or edit_prompt(
        options.get('style', 'scandinavian'))
    prompt += (
        " Preserve all existing furniture positions and room layout."
        " DO NOT ADD ANY NEW FURNITURE, objects, or decorative accessories."
        " Keep empty spaces empty."
        " Change only the style, colors, materials, and finishes of existing elements."
    )
    seed = options.get('seed')
    seed = 42 if seed in (None, '') else int(seed)
    resolution = int(options.get('resolution') or 1024)
    if resolution not in (512, 768, 1024):
        raise ValueError('Invalid resolution')

    with Image.open(src) as im:
        image = im.convert('RGB')

    scale = min(1.0, resolution / max(image.size))
    size = tuple(max(256, round(d * scale / 16) * 16) for d in image.size)
    source = image.resize(size, Image.Resampling.LANCZOS)
    result = get_flux()(
        image=source,
        prompt=prompt,
        width=size[0],
        height=size[1],
        num_inference_steps=4,
        guidance_scale=1.0,
        generator=torch.Generator(device='cuda').manual_seed(seed),
    ).images[0]
    result.resize(image.size, Image.Resampling.LANCZOS).save(dst, format='PNG')
    return {'prompt': prompt, 'unsupported_options': ['strength', 'guidance', 'negative_prompt']}

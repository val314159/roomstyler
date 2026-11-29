from PIL import Image
from .models import get_flux
from .staging_prompts import build_prompt


def process(src, dst, original, options):
    import torch

    prompt = build_prompt(
        options.get('room_type', 'living_room'),
        options.get('style', 'scandinavian'),
        options.get('furnishing', 'balanced'),
        options.get('custom_notes') or '',
    )
    seed = options.get('seed')
    seed = 42 if seed in (None, '') else int(seed)
    with Image.open(src) as im:
        image = im.convert('RGB')

    scale = min(1.0, 1024 / max(image.size))
    size = tuple(max(256, round(d * scale / 16) * 16) for d in image.size)
    source = image.resize(size, Image.Resampling.LANCZOS)
    result = get_flux()(
        prompt=prompt,
        image=source,
        width=size[0],
        height=size[1],
        guidance_scale=1.0,
        num_inference_steps=4,
        generator=torch.Generator(device='cuda').manual_seed(seed),
    ).images[0]
    result.resize(image.size, Image.Resampling.LANCZOS).save(dst, format='PNG')
    return {'prompt': prompt}

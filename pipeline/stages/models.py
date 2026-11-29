import logging

_pipe = None


def get_flux():
    global _pipe
    if _pipe is None:
        import torch
        from diffusers import Flux2KleinPipeline

        logging.warning('Loading shared FLUX.2 Klein pipeline')
        _pipe = Flux2KleinPipeline.from_pretrained(
            'black-forest-labs/FLUX.2-klein-4B',
            torch_dtype=torch.bfloat16,
        ).to('cuda')
    return _pipe

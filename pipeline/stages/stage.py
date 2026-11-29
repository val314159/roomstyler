import shutil
from .staging_prompts import build_prompt


def process(src, dst, original, options):
    prompt = build_prompt(options.get("room_type", "living_room"), options.get("style", "scandinavian"), options.get("furnishing", "balanced"), options.get("custom_notes", ""))
    shutil.copyfile(src, dst)
    return {"stub": True, "prompt": prompt}

import shutil
from .styles import edit_prompt


def process(src, dst, original, options):
    prompt = options.get("prompt", "").strip() or edit_prompt(options.get("style", "scandinavian"))
    shutil.copyfile(src, dst)
    return {"stub": True, "prompt": prompt}

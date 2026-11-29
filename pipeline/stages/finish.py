import shutil


def process(src, dst, original, options):
    shutil.copyfile(src, dst)
    return {"stub": True}  # Real processor: return report.to_dict()

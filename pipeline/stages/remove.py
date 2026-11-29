import shutil


def process(src, dst, original, options):
    shutil.copyfile(src, dst)

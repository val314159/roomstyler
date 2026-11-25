"""Usage: python cli.py INPUT_IMAGE MASK_IMAGE OUTPUT_IMAGE"""

import sys

from PIL import Image

from remover import ObjectRemover


def main():
    if len(sys.argv) != 4:
        raise SystemExit("Usage: python cli.py input.jpg mask.png output.png")
    _, input_path, mask_path, output_path = sys.argv
    with Image.open(input_path) as image, Image.open(mask_path) as mask:
        ObjectRemover().remove(image, mask).save(output_path)


if __name__ == "__main__":
    main()

import argparse
from pathlib import Path

from PIL import Image

from models.flux import FluxBackend
from styles import STYLES, edit_prompt


def main():
    parser = argparse.ArgumentParser(description="Restyle an interior photograph")
    parser.add_argument("image", type=Path)
    parser.add_argument("--style", choices=STYLES, default="scandinavian")
    parser.add_argument("--output", type=Path, default=Path("outputs/result.png"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(args.image) as source:
        result = FluxBackend().generate(source, edit_prompt(args.style), args.seed)
    result.save(args.output)
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()

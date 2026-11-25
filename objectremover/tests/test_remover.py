import unittest

import torch
from PIL import Image

from remover import ObjectRemover


class MockModel:
    def __call__(self, image, mask):
        assert image.shape[0] == 1
        assert mask.shape[1] == 1
        assert image.shape[-1] % 8 == 0
        assert image.shape[-2] % 8 == 0
        return torch.ones_like(image)


class RemoverTests(unittest.TestCase):
    def test_mask_and_exact_preservation(self):
        img = Image.new("RGB", (99, 65), (22, 75, 99))
        mask = Image.new("L", img.size)
        for x in range(20, 31):
            for y in range(20, 31):
                mask.putpixel((x, y), 255)
        engine = ObjectRemover(device="cpu")
        engine._model = MockModel()
        result = engine.remove(img, mask)
        self.assertEqual(result.size, img.size)
        self.assertEqual(result.getpixel((0, 0)), (22, 75, 99))
        self.assertEqual(result.getpixel((25, 25)), (255, 255, 255))

    def test_blank_mask_rejected(self):
        with self.assertRaisesRegex(ValueError, "Paint"):
            ObjectRemover(device="cpu").remove(
                Image.new("RGB", (50, 50)), Image.new("L", (50, 50))
            )

    def test_mismatched_dimensions_rejected(self):
        with self.assertRaisesRegex(ValueError, "dimensions"):
            ObjectRemover(device="cpu").remove(
                Image.new("RGB", (50, 50)), Image.new("L", (50, 60))
            )


if __name__ == "__main__":
    unittest.main()

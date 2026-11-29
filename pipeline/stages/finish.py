"""Conservative, reference-guided finishing for AI-edited photographs.

Only changes tone/color and optional gentle sharpening. It never changes geometry,
reconstructs detail, copies pixels from the original, or creates new objects.
"""

from dataclasses import asdict, dataclass

import cv2
import numpy as np
from PIL import Image, ImageFilter


@dataclass
class FinishReport:
    reference_coverage_pct: float
    reference_match: bool
    luminance_shift: float
    lab_a_shift: float
    lab_b_shift: float
    contrast_gain: float
    sharpened: bool

    def to_dict(self):
        return asdict(self)


def _stable_reference_pixels(reference: np.ndarray, edited: np.ndarray) -> np.ndarray:
    """Find aligned, low-detail, nearly neutral regions for color matching.

    Global changes to furniture are rejected by the color/edge constraints.
    Flat walls/ceilings provide most of the samples. No semantic segmentation.
    """
    ref_lab = cv2.cvtColor(reference, cv2.COLOR_RGB2LAB).astype(np.float32)
    out_lab = cv2.cvtColor(edited, cv2.COLOR_RGB2LAB).astype(np.float32)
    ref_gray = cv2.cvtColor(reference, cv2.COLOR_RGB2GRAY).astype(np.float32)
    out_gray = cv2.cvtColor(edited, cv2.COLOR_RGB2GRAY).astype(np.float32)

    def edge_strength(gray):
        smooth = cv2.GaussianBlur(gray, (5, 5), 0)
        gx = cv2.Sobel(smooth, cv2.CV_32F, 1, 0, ksize=3) / 8
        gy = cv2.Sobel(smooth, cv2.CV_32F, 0, 1, ksize=3) / 8
        return np.maximum(np.abs(gx), np.abs(gy))

    # Stay away from sharp furniture/wall boundaries. Slight model shifts cause
    # a disproportionate number of false pixel matches around those edges.
    flat = (edge_strength(ref_gray) < 9) & (edge_strength(out_gray) < 9)
    neutral = (np.abs(ref_lab[:, :, 1] - 128) < 19) & (np.abs(ref_lab[:, :, 2] - 128) < 21)
    bright = (ref_lab[:, :, 0] > 65) & (ref_lab[:, :, 0] < 245)
    not_clipped = (out_lab[:, :, 0] > 35) & (out_lab[:, :, 0] < 250)

    # A fairly loose threshold tolerates mild color/exposure drift while
    # excluding most newly generated furniture and altered surfaces.
    plausible = (
        (np.abs(ref_lab[:, :, 0] - out_lab[:, :, 0]) < 40)
        & (np.abs(ref_lab[:, :, 1] - out_lab[:, :, 1]) < 23)
        & (np.abs(ref_lab[:, :, 2] - out_lab[:, :, 2]) < 27)
    )
    return flat & neutral & bright & not_clipped & plausible


def finish(original: Image.Image, processed: Image.Image) -> tuple[Image.Image, FinishReport]:
    """Return corrected processed image plus diagnostic data.

    The original is a color anchor, not a pixel donor. The processed image is
    never geometrically altered and keeps its exact dimensions.
    """
    original = original.convert("RGB")
    processed = processed.convert("RGB")

    # Analyze reduced-resolution copies, but apply corrections at full size.
    width, height = processed.size
    analysis_size = (max(1, round(width * min(1, 768 / max(width, height)))),
                     max(1, round(height * min(1, 768 / max(width, height)))))
    ref_small = np.asarray(original.resize(analysis_size, Image.Resampling.BILINEAR))
    out_small = np.asarray(processed.resize(analysis_size, Image.Resampling.BILINEAR))

    mask = _stable_reference_pixels(ref_small, out_small)
    coverage = float(mask.mean() * 100)
    ref_lab = cv2.cvtColor(ref_small, cv2.COLOR_RGB2LAB).astype(np.float32)
    out_lab = cv2.cvtColor(out_small, cv2.COLOR_RGB2LAB).astype(np.float32)

    # Require enough matching pixels before trusting the source image.
    # At 768px max dimension, 2% generally provides thousands of pixels.
    matched = coverage >= 2 and np.count_nonzero(mask) >= 1500
    shift = np.zeros(3, dtype=np.float32)
    if matched:
        delta = ref_lab[mask] - out_lab[mask]
        shift = np.median(delta, axis=0)
        # Match neutral surfaces more closely than before. Cap large shifts
        # to protect against a poor or partly altered reference image.
        shift[0] = np.clip(shift[0] * 0.45, -9, 9)  # exposure
        shift[1] = np.clip(shift[1] * 1.0, -18, 18)  # green/magenta
        shift[2] = np.clip(shift[2] * 1.1, -22, 22)  # blue/yellow

    out_full = np.asarray(processed)
    lab = cv2.cvtColor(out_full, cv2.COLOR_RGB2LAB).astype(np.float32)
    lab[:, :, 0] += shift[0]

    # Strongly correct bright, near-neutral surfaces (walls/ceilings), but
    # protect dark shadows and colorful furniture from a blue/purple cast.
    lightness = lab[:, :, 0]
    chroma = np.hypot(lab[:, :, 1] - 128, lab[:, :, 2] - 128)
    shadow_weight = 0.35 + 0.65 * np.clip((lightness - 25) / 100, 0, 1)
    color_weight = 1 - 0.35 * np.clip((chroma - 15) / 40, 0, 1)
    weight = shadow_weight * color_weight
    lab[:, :, 1:3] += weight[:, :, None] * shift[None, None, 1:3]

    # Very mild automated tone lift only when the image is unusually flat.
    lo, hi = np.percentile(lab[:, :, 0], [5, 95])
    contrast_range = max(hi - lo, 1.0)
    gain = float(np.clip(135.0 / contrast_range, 1.0, 1.045))
    if gain > 1:
        pivot = np.median(lab[:, :, 0])
        lab[:, :, 0] = pivot + (lab[:, :, 0] - pivot) * gain

    # Gentle shadows, only when underexposure is statistically evident.
    if np.percentile(lab[:, :, 0], 10) < 36:
        light = lab[:, :, 0]
        lab[:, :, 0] = light + 3.0 * (1.0 - np.clip(light / 80.0, 0, 1)) ** 2

    corrected_rgb = cv2.cvtColor(
        np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB
    )
    finished = Image.fromarray(corrected_rgb, "RGB")

    # Do not oversharpen visibly upsampled photos; this is only a small finish.
    finished = finished.filter(ImageFilter.UnsharpMask(radius=0.85, percent=45, threshold=4))

    return finished, FinishReport(
        reference_coverage_pct=round(coverage, 2),
        reference_match=bool(matched),
        luminance_shift=round(float(shift[0]), 2),
        lab_a_shift=round(float(shift[1]), 2),
        lab_b_shift=round(float(shift[2]), 2),
        contrast_gain=round(gain, 3),
        sharpened=True,
    )


def process(src, dst, original, options):
    with Image.open(original) as reference, Image.open(src) as image:
        result, report = finish(reference, image)
        result.save(dst, format="PNG")
    return report.to_dict()

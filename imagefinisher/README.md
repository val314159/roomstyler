# ImageFinisher

A **standalone, CPU-only** automatic finishing stage for AI-edited real-estate photographs. The source photograph is used as a *reference* for color and exposure, never as a source of pixels to paste over generated furniture.

## Install and run

```bash
cd imagefinisher
bash install.sh
.venv/bin/python app.py
```

Open **http://127.0.0.1:8992/**. No GPU is required. This does not affect RoomStyler, VirtualStager, or Moebius environments.

## Test

Upload:
1. **Original photograph**, before any edits.
2. **Latest processed photograph**, after removal/staging/restyling.

Click **Auto Finish**. Inspect original, processed, and finished outputs, and download a PNG. The output matches the processed image's dimensions. Photos must share an aspect ratio and viewpoint; the app does not register or straighten photographs.

## What the processor does

- Locates approximately unchanged neutral, low-texture regions in an aligned reference pair (often walls and ceilings).
- Estimates a conservative Lab color adjustment to counter AI-introduced color casts, with caps on luminance/chroma shifts.
- Makes very slight contrast and shadow adjustments only when image statistics warrant it.
- Applies gentle unsharp masking.
- Skips reference-based corrections if it cannot confidently find enough matching pixels. It does **not** blend the original into the generated photograph or make geometric changes.

## Integrate later

```python
from finisher import finish
result, report = finish(original_pil, latest_processed_pil)
```

`finisher.py` has no Bottle dependency, so it can be imported into the unified pipeline.

### Limits

- It cannot recover clipped window detail, recreate missing pixels, fix model hallucinations, or perform true super-resolution.
- A reference image that is poorly aligned, strongly altered, or differently cropped may yield incorrect color matches. Corrections are deliberately conservative and skipped when there are too few matches.
- RGB PNG is exported, and source metadata is not preserved.

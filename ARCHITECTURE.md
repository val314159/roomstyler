# RoomStyler Architecture

## Overview

RoomStyler is a single-process, single-image editing workbench. It combines two pretrained GPU models with a CPU-only finishing stage. The browser handles image comparison and editing controls; the server owns the pipeline state, image files, and inference lifecycle.

```mermaid
flowchart TD
    UI[Browser: editor, mask painting, comparison, history]
    HTTP[Bottle HTTP endpoints]
    WS[Persistent WebSocket]
    P[Fixed pipeline and server state]
    M[Moebius removal]
    R[Restyling adapter]
    S[Staging adapter]
    F[ImageFinisher]
    FLUX[One shared FLUX.2 Klein 4B pipeline]
    FS[(Current image files)]
    UI -->|Upload / Run / Skip| HTTP
    HTTP --> P
    P --> WS
    WS -->|State snapshots| UI
    P --> M
    P --> R
    P --> S
    P --> F
    R --> FLUX
    S --> FLUX
    P --> FS
    FS -->|Images via HTTP| UI
```

## Processing order

The order is deliberately fixed: original upload, object removal, restyling, virtual staging, then finishing. There is no generic workflow engine or configurable dependency graph. Removing objects first simplifies the scene; restyling establishes an aesthetic before staging adds furniture. Final correction compensates for color and tonal drift accumulated during editing.

### 1. Object removal

Moebius uses the Places2 indoor-scene weights and PixelHacker VAE. The user paints a white-on-black removal mask. The adapter thresholds and dilates the mask, proportionally scales the source to fit a 512 × 512 square, and pads the image to satisfy the model's square attention-grid assumption. It runs 20 denoising steps with guidance 2.5, removes the padding, and resizes the output. The reconstruction is composited over the source using the dilated mask, preserving pixels outside the affected region.

### 2. Room restyling

FLUX.2 Klein 4B performs image-conditioned generation. Preset styles produce prompts, with an optional custom override. The adapter defaults to a 1024-pixel maximum long edge, dimensions rounded to multiples of 16 and a minimum dimension of 256, seed 42, four inference steps, and guidance 1.0. It restores the source dimensions. Strength, adjustable guidance, and negative-prompt controls are not implemented by the current adapter.

### 3. Virtual staging

The same FLUX pipeline receives a different prompt constructed from room type, style, furnishing density, and optional notes. Instructions encourage realistic furniture placement, scale, perspective, contact shadows, and preservation of architecture. The inference settings are the same default 1024-pixel limit, four steps, and guidance 1.0. Neither model guarantees that all architectural details remain unchanged.

### 4. ImageFinisher

ImageFinisher takes both the untouched original and the latest processed image. It works without a neural network:

1. Downsample both images for statistical analysis.
2. Select approximately aligned, low-detail, nearly neutral pixels based on luminance, chroma, and edge constraints.
3. Estimate median color differences in OpenCV's encoded LAB space. Require enough reference coverage before applying reference-derived shifts.
4. Apply bounded luminance and chroma corrections at full resolution, reducing chroma corrections in dark and highly colored regions.
5. Apply mild contrast/shadow adjustments and sharpening.

It returns diagnostic metadata describing reference coverage, match status, LAB offsets, contrast gain, and sharpening. This is a heuristic photometric correction, not semantic segmentation, image reconstruction, or guaranteed physical color calibration.

## Model residency and GPU memory

`stages/models.py` lazily initializes one FLUX pipeline. Both restyling and staging use that instance. Moebius is also loaded lazily and remains resident. All stages execute sequentially; no parallel GPU inference is attempted.

During integration on the 32 GB RTX 5090, a CUDA out-of-memory error exposed an ignored `dtype` argument. Passing `torch_dtype=torch.bfloat16` to the installed Diffusers version resolved the observed combined-workload failure. The successful run establishes feasibility for the tested workload, not a measured VRAM guarantee for every input.

ImageFinisher uses system memory and CPU processing, with no additional GPU model. Model swapping and quantization are not required in the tested configuration.

## State and transport

- `app.py` exposes HTTP routes for uploads, run/skip requests, state retrieval, and image delivery. Images use ordinary HTTP rather than WebSocket payloads.
- A persistent `/ws` connection delivers authoritative state snapshots. A red/green indicator shows connection status, and the browser reconnects automatically.
- `pipeline.py` owns the immutable original, current stage outputs, committed settings, status, errors, and state revision. A busy guard allows only one processing operation at a time.
- The user controls stage progression. Skipping passes the latest available image forward without creating a duplicate output. Browsing history does not alter state.
- A new result is validated before it replaces an earlier result. Successful reruns or skips invalidate downstream outputs; processing failures retain previously successful results.
- The current image files live in `pipeline/outputs/`. State is held in memory. A browser refresh can recover state from the running process; a server restart is not durable project recovery.

Processing currently runs in a gevent greenlet. Native model calls can block the cooperative event loop, so continuous responsiveness during inference is not guaranteed. Native worker isolation would be a possible production improvement, but is not required for the demonstration.

## Processor interface

```python
def process(src, dst, original, options):
    # Read src, write a valid image to dst.
    # Optionally return JSON-serializable diagnostics.
    ...
```

The original is provided separately from the current stage input. Processing modules do not own HTTP routes or browser state. The stage contract permits future changes to inference without rebuilding the editor.

```text
pipeline/
  app.py
  pipeline.py
  stages/
    remove.py
    restyle.py
    stage.py
    finish.py
    models.py
    styles.py
    staging_prompts.py
  static/
    index.html
    app.js
    style.css
  outputs/
```

## Validation and scope

The four integrated stages have been exercised on Newport, an Ubuntu workstation with an RTX 5090. A complete remote deployment, GPU utilization measurements, and reproducibility on a fresh Vast instance must be validated separately. No benchmark throughput, latency, or quality scores are claimed here.

The prototype intentionally omits authentication, user isolation, persistent projects, batch scheduling, and distributed services. Do not expose the unauthenticated application directly to the public internet. Future work can address batch jobs, stronger architectural preservation, higher-resolution reconstruction, robust color matching, and inference isolation without changing the fixed editing workflow.

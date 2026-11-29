# RoomStyler

**An interactive AI photo-editing workbench for real estate.**

RoomStyler takes a room photograph through object removal, interior restyling, virtual staging, and automatic photographic finishing. Each operation is independently controlled, with a large before/after comparison and a visual history of the current edit.

The goal is to give photographers control over the individual transformations instead of asking one generative model to do everything in a single pass.

## What it does

| Stage | Function |
| --- | --- |
| Object Removal | Paint a mask over unwanted furniture or clutter and reconstruct the selected region using Moebius. |
| Room Restyling | Apply a design preset or custom prompt using FLUX.2 Klein. |
| Virtual Staging | Furnish a room using room type, design style, and furnishing-density controls. |
| ImageFinisher | Automatically correct color and tone using the original photograph as a reference. |

Every stage can be run or skipped. Inspect the intermediate results, revisit earlier steps, and rerun an operation without starting over. Successful changes to an earlier stage invalidate downstream results.

## How it works

```mermaid
flowchart LR
    A[Original photo] --> B[Object removal]
    B --> C[Restyling]
    C --> D[Virtual staging]
    D --> E[ImageFinisher]
    A -. Color reference .-> E
    E --> F[Export]
```

Moebius and FLUX run on the same GPU, with one shared FLUX pipeline for both generative editing stages. ImageFinisher runs on the CPU. Its reference-guided color correction uses the original image as a color anchor without copying the original pixels back over generated furnishings.

The integrated application has been tested on an NVIDIA GeForce RTX 5090 (32 GB). Vast.ai deployment and remote performance measurements are tracked separately from this local validation.

## Run locally

The active application is in `pipeline/`. The earlier standalone prototypes are retained separately.

Requirements: Linux, Python 3.12, a CUDA-capable NVIDIA GPU with sufficient VRAM, and disk space for model weights. The tested environment uses PyTorch 2.7.1 with CUDA 12.8 wheels and Diffusers 0.38.0.

From the repository root:

```bash
cd pipeline
bash orig_install.sh
bash moebius_install.sh
.venv/bin/python -m pip check
.venv/bin/python -c 'import torch; from diffusers import Flux2KleinPipeline; print(torch.cuda.is_available())'
./run.sh
```

Open `http://localhost:8993`. The first use of each model initializes it; FLUX weights are obtained from the Hugging Face cache or downloaded when needed. Model access and any necessary authentication must be configured in advance. An optional FLUX download/install helper can be used if present in the checkout.

This is a single-session demonstration application, not an authenticated public service. Use it locally or through a protected connection such as an SSH tunnel.

## Implementation

- Python, Bottle, gevent, WebSockets, plain HTML/CSS/JavaScript.
- Explicit four-stage pipeline with a stable file-based processor interface.
- Lazy model initialization and shared BF16 FLUX weights.
- Reference-guided color and exposure correction using OpenCV, NumPy, and Pillow.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the processing design, model integration, and limitations.

## Models and credits

RoomStyler builds on pretrained models and existing open-source libraries; it does not train new foundation models.

- [Moebius](https://github.com/hustvl/Moebius) by hustvl: masked object removal, with the Places2 checkpoint and PixelHacker VAE.
- [FLUX.2 Klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) by Black Forest Labs: image-conditioned generation and editing.
- [Diffusers](https://github.com/huggingface/diffusers), PyTorch, OpenCV, NumPy, Pillow, Bottle, and gevent.

The original work in RoomStyler is the application, model integration, editing workflow, stage-specific prompt construction, and reference-guided finishing implementation. AI coding assistants, including ChatGPT and Codex, were used during development. Third-party models and dependencies retain their respective licenses.

## Limitations

Generated edits can change architectural details despite preservation instructions. Object removal currently operates on a padded 512 × 512 image, and FLUX normally processes at up to a 1024-pixel long edge, with a minimum dimension of 256 pixels. Output resizing does not recover lost detail. ImageFinisher uses heuristic reference matching and may leave residual color casts or correct intentional colors. Some experimental restyling controls are not implemented by the current distilled model adapter. Review every image before using it in a real estate listing; disclose virtual staging or other alterations where appropriate.

This prototype does not yet support batch processing, multiple users, or durable project storage.

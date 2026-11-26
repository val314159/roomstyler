# Image Models: Object Removal and Inpainting

Last reviewed: 2026-11-26  
Scope: `objectremover` experiments and potential integration into RoomStyler.

## Status at a glance

| Model | Best reason to try it | Local status | Priority |
|---|---|---|---|
| **LaMa** (`simple-lama-inpainting`) | Fast masked object removal; inexpensive baseline | **Tested** on RTX 5090 | Baseline |
| **FLUX.2 Klein 4B Inpaint** | Text-guided reconstruction of walls, floors, and other meaningful structure | **Not yet tested for masked removal**; regular FLUX.2 image editing works in RoomStyler | **Next** |
| **Moebius** (~0.22B) | Lightweight dedicated inpainting; potentially better quality/speed tradeoff | **Not tested** | After FLUX |
| **PowerPaint** | Separate removal, insertion, and outpainting capabilities | **Not tested** | Later |
| **FLUX.1 Fill [dev]** | Dedicated diffusion inpainting / outpainting comparison | **Not tested** | Optional; license constraint |

**Do not mistake a published benchmark or a working import for a successful RoomStyler test.** No cross-model quality or speed ranking has been established yet.

## Observations so far

### LaMa: working baseline

- Standalone `objectremover` accepts an image and painted **white removal mask**.
- On Newport's RTX 5090, removing a couch and cabinet near opposite **image corners** produced plausible local fills but **gray, hazy areas** where large objects touched the frame boundary.
- Likely failure mechanism: too little surrounding evidence for hidden floor/wall texture and their intersection. This is **not proven** to be a mask-feathering issue.
- Keep this failed case as a regression fixture. Also test easier objects away from edges.

### FLUX.2 Klein 4B: working editor, inpaint experiment pending

- RoomStyler's general image-editing flow **has worked** on a furnished-room restyling test, with encouraging geometry preservation.
- A dedicated `Flux2KleinInpaintPipeline` exists in Diffusers, but **masked furniture removal has not yet been validated** on our installation/checkpoint.
- Proposed test: original room + **same mask as LaMa** + instruction to remove furniture and continue hardwood floor/wall geometry. Composite only masked pixels to retain the original outside the edit.
- Caveats: a generative model may still hallucinate architectural details; model/pipeline compatibility, memory use, and image dimensions must be checked on Newport.

## Candidate notes

### 1. LaMa

- **Type:** Masked image completion without text guidance.
- **Strengths:** Simple, lightweight baseline; good candidate for small, well-surrounded objects and batch throughput.
- **Weakness:** Large corner/edge removals can become blurry or geometrically inconsistent.
- **Implementation:** `simple-lama-inpainting` package; use the existing `ObjectRemover.remove(image, mask)` interface.
- **License:** The `enesmsahin/simple-lama-inpainting` implementation is Apache-2.0. Check the **exact installed package and model weights** before commercial deployment; similarly named `simple-lama` is a *different* GPL-3.0 project.
- **Sources:** https://github.com/enesmsahin/simple-lama-inpainting and https://github.com/saic-mdal/lama

### 2. FLUX.2 Klein 4B Inpaint

- **Type:** Text-guided diffusion inpainting using image + mask + prompt; potential reference-image conditioning.
- **Strengths:** Semantic understanding of rooms; prompts can explicitly request continuous flooring, walls, and preserved perspective.
- **Weaknesses:** Higher VRAM/compute than LaMa; can invent incorrect structure; masks do not guarantee perfect local fidelity.
- **Checkpoint:** `black-forest-labs/FLUX.2-klein-4B`.
- **Pipeline:** `diffusers.Flux2KleinInpaintPipeline` (check version and runtime compatibility).
- **License:** FLUX.2 Klein **4B** is Apache-2.0; do not generalize this to 9B variants.
- **Sources:** https://github.com/huggingface/diffusers/blob/main/src/diffusers/pipelines/flux2/pipeline_flux2_klein_inpaint.py and https://huggingface.co/black-forest-labs/FLUX.2-klein-4B

### 3. Moebius

- **Type:** Dedicated lightweight image inpainting model (~0.22B / 226M parameters).
- **Why test:** Researchers report strong inpainting quality relative to much larger diffusion baselines at a fraction of their compute. **These are author claims, not our benchmark results.**
- **Potential role:** Replace or supplement LaMa as the fast removal backend.
- **Open questions:** Edge-hugging furniture, architectural line fidelity, actual 5090 latency and VRAM, integration effort.
- **License:** Official repository states code and pretrained weights are Apache-2.0; confirm the specific downloaded checkpoint.
- **Source:** https://github.com/hustvl/Moebius

### 4. PowerPaint

- **Type:** Multi-task inpainting: object removal, text-guided insertion, outpainting, shape-guided editing.
- **Why test:** One model may cover several future RoomStyler operations.
- **Tradeoff:** More integration complexity than our current LaMa wrapper; benchmark before adopting it as the default.
- **License:** Reference repository says MIT. Verify individual model-weight licenses separately before commercial use.
- **Source:** https://github.com/open-mmlab/PowerPaint

### 5. FLUX.1 Fill [dev]

- **Type:** Dedicated diffusion inpainting and outpainting.
- **Why test:** A higher-capacity masked-generation comparison if Klein and Moebius fail the hard examples.
- **Tradeoffs:** Larger model, higher inference cost; may not suit a fast commodity-editing tier.
- **License:** **Non-commercial FLUX.1 [dev] license.** Do not deploy commercially under the ordinary downloadable terms without appropriate authorization.
- **Source:** https://huggingface.co/black-forest-labs/FLUX.1-Fill-dev

## Benchmark protocol

Use the **same original image, mask, target size, and requested removal** for each model. Save output and metadata; do not compare against a previously fogged LaMa result as if that were the source.

1. **Fixtures:** Small isolated object; medium furniture; difficult couch/cabinet touching the left/right borders.
2. **Assess:** Complete removal, wall/floor line continuity, floor texture sharpness, architectural preservation, seams, unintended changes outside mask, and photorealism.
3. **Measure:** Warm inference time, end-to-end latency, peak VRAM, resolution, retries, and subjective acceptance. Record model/checkpoint revision, pipeline/library versions, parameters, and seed where supported.
4. **Compare:** First run one output per model, then several seeds/attempts on promising candidates. Record failures instead of cherry-picking.
5. **Operational note:** Newport's 5090 has 32 GB nominal VRAM; the existing RoomStyler FLUX process was observed using ~18 GiB. **Do not start a second full FLUX copy in another process without checking memory**; stop RoomStyler for the standalone FLUX comparison.

Suggested per-result record:

```json
{
  "model": "lama",
  "checkpoint": "record-exact-revision",
  "fixture": "edge-couch",
  "mask": "edge-couch-mask.png",
  "seed": null,
  "runtime_ms": null,
  "peak_vram_mib": null,
  "accepted": false,
  "notes": "Foggy fill near image boundary; weak floor/wall geometry"
}
```

## If all models struggle with image edges

These are **reconstruction techniques**, not additional model candidates:

- **User-supplied wall/floor boundary:** A line tells the system where the two surfaces must meet; by itself it does *not* synthesize missing floor texture.
- **Perspective-aware floor synthesis:** Estimate a floor homography, construct a plausible matching texture from visible floor samples, then reproject. Requires enough usable texture and careful illumination matching.
- **Additional photos of the same room:** Can supply *real* pixels of surfaces hidden in the target shot, when another view reveals them.
- **Hybrid reconstruction:** Enforce wall/floor geometry deterministically, then use localized generative filling for appearance.
- **Furniture replacement instead of deletion:** If the user wants a new couch, direct replacement may avoid reconstructing most of the occluded floor.

For now: **LaMa baseline → FLUX.2 masked test → Moebius**, using the same hard example. Don't build floor reconstruction until a model comparison establishes that it is needed.

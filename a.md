# RoomStyler — Agent Instructions

## Project Overview

RoomStyler is a real estate image-processing application combining conventional photographic processing with AI-based image generation and editing.

The architecture should support multiple processing operations, models, and inference providers without coupling the application to any particular implementation.

## Technology

- Python 3.12
- Bottle web framework
- PyTorch and Hugging Face Diffusers
- Local GPU inference during development
- Model-specific implementations under `models/`
- Makefile for common development commands

Run the development server with:

```bash
make serve
```

Inspect the existing code before assuming how any component works.

## Architecture

Keep responsibilities separated:

- **Application:** HTTP requests, uploads, responses, and user interaction.
- **Processing:** Image-processing operations and orchestration.
- **Models:** Model-specific inference implementations.
- **Configuration:** Prompts, presets, model settings, and runtime options.

Prefer interchangeable backends over model-specific application logic.

Do not introduce additional services, frameworks, databases, or infrastructure without a demonstrated requirement.

## Coding Standards

- Write simple, readable, idiomatic Python.
- Prefer the standard library when practical.
- Keep functions short and focused.
- Avoid unnecessary abstractions and defensive boilerplate.
- Avoid premature optimization.
- Minimize dependencies.
- Follow existing conventions unless there is a compelling reason to change them.
- Keep configuration separate from implementation when useful.
- Do not add compatibility layers for hypothetical future requirements.

Choose the simplest implementation that solves the actual problem.

## Image Processing

- Preserve original input images.
- Keep intermediate and final outputs distinguishable.
- Make processing parameters reproducible when practical.
- Preserve image dimensions and metadata where appropriate.
- Treat architectural geometry as important image content.
- Avoid unintended changes to permanent property features.
- Handle model failures without silently returning invalid results.

Different processing backends may support different capabilities. Do not silently ignore unsupported options.

## Files and Repository

- `examples/` contains test inputs and reference images.
- `outputs/` contains generated artifacts and should not be committed.
- Do not commit model weights, credentials, temporary files, or downloaded datasets.
- Keep documentation consistent with the actual implementation.
- Avoid reorganizing the repository without a concrete benefit.

## Testing

- Test changes using the simplest relevant method.
- Prefer small, deterministic tests where possible.
- Avoid unnecessary GPU inference when testing unrelated code.
- Verify image-processing behavior with representative inputs.
- Report tests performed and their results.
- Explicitly identify anything that was not tested.

Never claim that code works without verifying it.

## Working With Coding Agents

Before making changes:

1. Read the relevant files.
2. Understand the existing implementation.
3. Identify the smallest change that satisfies the request.

While making changes:

- Stay within the requested scope.
- Preserve existing behavior unless a change is intentional.
- Do not refactor unrelated code.
- Do not implement speculative features.
- Do not create elaborate frameworks for simple tasks.
- Ask for clarification only when ambiguity materially affects correctness.

After making changes:

- Summarize what changed.
- Report verification results.
- Identify remaining limitations or known problems.

## Documentation

Use documentation according to its purpose:

- `README.md`: Project overview, installation, and usage.
- `AGENTS.md`: Stable architecture and development instructions.
- `PLAN.md`: Active plans and implementation tasks, when needed.
- `CHANGES.md`: Development history, when needed.

Do not put temporary priorities, task lists, or session-specific instructions in this file.

## Guiding Principle

Build incrementally, favor working implementations over elaborate designs, and avoid unnecessary complexity.

**Avoid decoherence.**

# RoomStyler

New-room-style prototype: upload a room photo, choose an interior style, get an AI edit.

## Quick start (Linux + NVIDIA CUDA)

```bash
./install.sh
.venv/bin/python app.py
```

Open http://127.0.0.1:8080 . The model weights download on **first inference** (multiple gigabytes). For slow Wi-Fi, pre-download with `hf download black-forest-labs/FLUX.2-klein-4B` or point `FluxBackend(checkpoint=...)` at your local checkpoint folder.

CLI mode:

```bash
.venv/bin/python cli.py examples/room.jpg --style scandinavian --output outputs/room-scandinavian.png
```

Save your own `examples/room.jpg` before running the CLI. The repository ships with **no photos or weights**.

## Project layout

- `install.sh`: one-shot venv and CUDA 12.8 PyTorch dependency setup for RTX 5090
- `app.py`: tiny local Bottle web UI
- `cli.py`: command-line option
- `styles.py`: stable style names and prompt mapping
- `models/base.py`: common backend contract
- `models/flux.py`: first model adapter, FLUX.2 Klein 4B
- `examples/`: place your input photos here
- `outputs/`: generated files (ignored by Git)

## Limitations

- Intended for private local experimentation; no authentication or hosted-service hardening.
- Prompt instructions are not a guarantee of geometry preservation.
- No training or GPU experiments have been performed in this scaffold.
- Swap models by implementing `Backend.generate(image, prompt, seed=42)` and changing one import/call site.
- For Vast showcase participation, complete any actual Vast GPU requirement yourself; local work does not count.

Model: https://huggingface.co/black-forest-labs/FLUX.2-klein-4B (Apache 2.0). Check the model card for use limitations.

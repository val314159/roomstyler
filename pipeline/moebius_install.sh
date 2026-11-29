#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
ROOT="$PWD"
MODEL="$ROOT/vendor/Moebius"
PY="$ROOT/.venv-moebius/bin/python"
PY="$ROOT/.venv/bin/python"

# Moebius lives in its own environment. Do not touch RoomStyler or LaMa.
if [[ ! -d "$MODEL/.git" ]]; then
    mkdir -p "$ROOT/vendor"
    git clone --depth 1 https://github.com/hustvl/Moebius.git "$MODEL"
fi

#python3.12 -m venv "$ROOT/.venv-moebius"
python3.12 -m venv "$ROOT/.venv"
"$PY" -m pip install -U pip

# Upstream requirements pin torch 2.7.1+cu130; use PyTorch's published CUDA 12.8 wheels.
"$PY" -m pip install torch==2.7.1 torchvision==0.22.1 \
    --index-url https://download.pytorch.org/whl/cu128

"$PY" -m pip install \
    bottle==0.13.4 diffusers==0.38.0 transformers==4.56.2 accelerate==1.14.0 \
    'flash-linear-attention[cuda]==0.3.2' huggingface_hub \
    Pillow numpy opencv-python-headless PyYAML omegaconf timm tqdm toml \
    orjson pandas scipy lpips elatentlpips einops

# Download only the indoor-scene checkpoint and its VAE.
MOEBIUS_MODEL_DIR="$MODEL" "$PY" - <<'PY'
import os
from pathlib import Path
from huggingface_hub import snapshot_download

root = Path(os.environ["MOEBIUS_MODEL_DIR"])
snapshot_download(
    repo_id="hustvl/Moebius",
    allow_patterns=["ft_places2/diffusion_pytorch_model.bin"],
    local_dir=root / "weight" / "Moebius",
)
snapshot_download(
    repo_id="hustvl/PixelHacker",
    allow_patterns=["vae/config.json", "vae/diffusion_pytorch_model.bin"],
    local_dir=root / "weight",
)
for path in [
    root / "weight/Moebius/ft_places2/diffusion_pytorch_model.bin",
    root / "weight/vae/config.json",
    root / "weight/vae/diffusion_pytorch_model.bin",
]:
    if not path.is_file():
        raise RuntimeError(f"Missing checkpoint file: {path}")
print("Moebius model and VAE downloaded")
PY

"$PY" -c 'import torch; print("PyTorch", torch.__version__, "CUDA", torch.version.cuda, "GPU available:", torch.cuda.is_available())'
#echo "Run: .venv-moebius/bin/python moebius_app.py"
echo "Run: .venv/bin/python moebius_app.py"

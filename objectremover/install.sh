#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
# CUDA 12.8 PyTorch wheels support RTX 5090 / Blackwell.
python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
python -m pip install -r requirements.txt

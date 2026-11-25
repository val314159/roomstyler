#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

command -v python3 >/dev/null || { echo 'Python 3 is required.' >&2; exit 1; }
command -v git >/dev/null || { echo 'Git is required (sudo apt install git).' >&2; exit 1; }

python3.12 -m venv .venv || {
  echo 'Could not create virtual environment. On Ubuntu: sudo apt install python3-venv' >&2
  exit 1
}
source .venv/bin/activate

python -m pip install --upgrade pip
# RTX 5090 / Blackwell: use PyTorch wheels built with CUDA 12.8.
python -m pip install torch --index-url https://download.pytorch.org/whl/cu128
python -m pip install -r requirements.txt

python - <<'PY'
import torch
print(f'PyTorch: {torch.__version__} | CUDA build: {torch.version.cuda}')
print(f'CUDA available: {torch.cuda.is_available()}')
if torch.cuda.is_available():
    print(f'GPU: {torch.cuda.get_device_name(0)}')
else:
    print('WARNING: CUDA unavailable. Check NVIDIA driver before running inference.')
PY

printf '\nInstalled. Start the app with:\n  .venv/bin/python app.py\n'
printf 'The model weights download on the first generation.\n'

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
#exec .venv/bin/python app.py
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
#PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True .venv/bin/python app.py
exec .venv/bin/python app.py

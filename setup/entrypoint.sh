#!/bin/bash
set -e

# Install requirements of mounted custom nodes (no-op when already satisfied)
shopt -s nullglob
for req in /opt/ComfyUI/custom_nodes/*/requirements.txt; do
    echo "[entrypoint] pip install -r $req"
    pip install --no-cache-dir -q -r "$req" || echo "[entrypoint] WARN: failed for $req"
done
shopt -u nullglob

exec python main.py \
    --listen 0.0.0.0 --port 8188 \
    --bf16-unet --bf16-vae --bf16-text-enc \
    "$@"

#!/bin/bash
# Qwen-Image-2.1 (int8, recommended by Comfy's official guide for lower memory use)
set -e
cd "$(dirname "$0")/../../volumes/models"

BASE="https://huggingface.co/Comfy-Org/Qwen-Image-2.1/resolve/main"

get() {
    echo "== Downloading $2 -> $1/"
    mkdir -p "$1"
    curl -fL -C - --retry 5 --retry-delay 5 -o "$1/$2" "$BASE/$1/$2"
}

echo "=== STARTING QWEN-IMAGE-2.1 DOWNLOAD ON RAVEN ==="
get diffusion_models qwen_image_2.1_int8_convrot.safetensors
get text_encoders    qwen3vl_8b_int8_convrot.safetensors
get vae              qwen_image_2.1_vae_bf16.safetensors

echo "=== RAVEN DOWNLOAD COMPLETE. SYNCING TO QUAKER (192.168.10.101) ==="
rsync -avP ../../volumes/models/ 192.168.10.101:Projects/comfyui-stack/volumes/models/

echo "=== ALL CLUSTER DOWNLOAD & SYNC COMPLETE ==="

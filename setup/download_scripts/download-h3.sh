#!/bin/bash
set -e
cd "$(dirname "$0")/../../volumes/models"

BASE="https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main"

get() {
    echo "== Downloading $2 -> $1/"
    mkdir -p "$1"
    curl -fL -C - --retry 5 --retry-delay 5 -o "$1/$2" "$BASE/$1/$2"
}

echo "=== STARTING MINIMAX H3 DOWNLOAD ON RAVEN ==="
get diffusion_models minimax_h3_fl2va_int8_convrot.safetensors
get diffusion_models minimax_h3_ref2va_int8_convrot.safetensors
get text_encoders qwen3vl_32b_minimax_h3_int8_convrot.safetensors
get vae minimax_h3_video_vae_fp16.safetensors
get vae minimax_h3_audio_vae_fp32.safetensors

echo "=== RAVEN DOWNLOAD COMPLETE. SYNCING TO QUAKER (192.168.10.101) ==="
rsync -avP ../../volumes/models/ 192.168.10.101:Projects/comfyui-stack/volumes/models/

echo "=== ALL CLUSTER DOWNLOAD & SYNC COMPLETE ==="

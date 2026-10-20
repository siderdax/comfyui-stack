#!/bin/bash
# FLUX.3 Image Klein (distilled, bf16) + qwen3vl-4b encoder + prompt upsampler + vae (~39GB)
# Repo is gated (FLUX Kommunity License v1.0): accept the terms on
#   https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy
# and put HF_TOKEN=hf_... in .env (or export it) before running.
# Pass --base to also fetch the undistilled Klein Base (for LoRA training / fine-tuning).
set -e
cd "$(dirname "$0")/../../volumes/models"

[ -f ../../.env ] && { set -a; . ../../.env; set +a; }
: "${HF_TOKEN:?HF_TOKEN is not set (see header of this script)}"

BASE="https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main"

get() {
    echo "== Downloading $2 -> $1/"
    mkdir -p "$1"
    curl -fL -C - --retry 5 --retry-delay 5 -H "Authorization: Bearer $HF_TOKEN" \
        -o "$1/$2" "$BASE/$1/$2"
}

echo "=== STARTING FLUX.3 KLEIN DOWNLOAD ON RAVEN ==="
get diffusion_models flux3-image-klein-bf16.safetensors
get text_encoders    qwen3vl_4b_bf16.safetensors
get text_encoders    qwen3.5_9b_flux3_prompt_upsampler_bf16.safetensors
get vae              flux2-vae.safetensors
if [ "$1" = "--base" ]; then
    get diffusion_models flux3-image-klein-base-bf16.safetensors
fi

echo "=== RAVEN DOWNLOAD COMPLETE. SYNCING TO QUAKER (192.168.10.101) ==="
rsync -avP ../../volumes/models/ 192.168.10.101:Projects/comfyui-stack/volumes/models/

echo "=== ALL CLUSTER DOWNLOAD & SYNC COMPLETE ==="

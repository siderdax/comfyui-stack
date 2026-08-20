#!/bin/bash
# FLUX.2 dev fp8mixed + mistral text encoder fp8 + vae (Comfy-Org repackaged)
set -e
cd "$(dirname "$0")/../../volumes/models"
BASE=https://huggingface.co/Comfy-Org/flux2-dev/resolve/main/split_files

get() { # get <subdir> <filename>
    echo "== $2"
    mkdir -p "$1"
    curl -fL -C - --retry 5 --retry-delay 5 -o "$1/$2" "$BASE/$1/$2"
}

get diffusion_models flux2_dev_fp8mixed.safetensors
get text_encoders    mistral_3_small_flux2_fp8.safetensors
get vae              flux2-vae.safetensors

echo "ALL DOWNLOADS COMPLETE"
ls -lh diffusion_models/flux2_dev_fp8mixed.safetensors text_encoders/mistral_3_small_flux2_fp8.safetensors vae/flux2-vae.safetensors

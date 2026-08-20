#!/bin/bash
set -e
cd "$(dirname "$0")/../../volumes/models"

BASE=https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files

get() { # get <subdir> <filename>
    echo "== Downloading $2 -> $1/"
    mkdir -p "$1"
    curl -fL -C - --retry 5 --retry-delay 5 -o "$1/$2" "$BASE/$1/$2"
}

echo "=== STARTING WAN2.2 T2V DOWNLOAD ON RAVEN ==="
get diffusion_models wan2.2_t2v_high_noise_14B_fp8_scaled.safetensors
get diffusion_models wan2.2_t2v_low_noise_14B_fp8_scaled.safetensors
get loras            wan2.2_t2v_lightx2v_4steps_lora_v1.1_high_noise.safetensors
get loras            wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors

echo "=== RAVEN DOWNLOAD COMPLETE. SYNCING TO QUAKER (192.168.10.101) ==="
rsync -avP ../../volumes/models/ 192.168.10.101:Projects/comfyui-stack/volumes/models/

echo "=== ALL DOWNLOAD & SYNC COMPLETE ==="
ls -lh diffusion_models loras

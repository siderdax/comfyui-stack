#!/bin/bash
# Wan 2.2 I2V A14B fp8 + text encoder + VAE + LightX2V 4-step LoRAs
set -e
cd "$(dirname "$0")/../../volumes/models"
BASE=https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files

get() { # get <subdir> <filename>
    echo "== $2"
    mkdir -p "$1"
    curl -fL -C - --retry 5 --retry-delay 5 -o "$1/$2" "$BASE/$1/$2"
}

get diffusion_models wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors
get diffusion_models wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors
get text_encoders    umt5_xxl_fp8_e4m3fn_scaled.safetensors
get vae              wan_2.1_vae.safetensors
get loras            wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors
get loras            wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors

echo "ALL DOWNLOADS COMPLETE"
ls -lh diffusion_models text_encoders vae loras

# ComfyUI for DGX Spark (GB10, aarch64, sm_121)
# Base: NVIDIA NGC PyTorch — CUDA 13 + torch prebuilt for Blackwell/GB10
FROM nvcr.io/nvidia/pytorch:26.05-py3

RUN apt-get update && apt-get install -y --no-install-recommends \
        ffmpeg libgl1 libglib2.0-0 git \
    && rm -rf /var/lib/apt/lists/*

ARG COMFYUI_VERSION=v0.41.0
RUN git clone --branch ${COMFYUI_VERSION} --depth 1 \
        https://github.com/comfyanonymous/ComfyUI.git /opt/ComfyUI

WORKDIR /opt/ComfyUI

# Keep the base container's sm_121 torch — strip torch lines from requirements
RUN grep -viE '^(torch|torchvision|torchaudio)([=<>~! ]|$)' requirements.txt > /tmp/requirements-notorch.txt \
    && pip install --no-cache-dir -r /tmp/requirements-notorch.txt

# transformers 5.x Breaking Change 방지를 위해 4.x 대 버전으로 고정 설치
RUN pip install --no-cache-dir "transformers>=4.48.0,<5.0.0" tokenizers huggingface_hub

# NGC 26.05 ships torch/torchvision but not torchaudio; official cu130 wheels
# fail the CUDA version check against NGC's CUDA 13.2 torch → build from source
RUN pip install --no-cache-dir --no-build-isolation --no-deps \
        git+https://github.com/pytorch/audio.git@main \
    && python -c "import torchaudio; print('torchaudio', torchaudio.__version__)"

# JIT kernel cache (persisted via volume): big speedup on reruns
ENV CUDA_CACHE_MAXSIZE=4294967296 \
    CUDA_CACHE_PATH=/opt/ComfyUI/cache/ComputeCache \
    HF_HUB_DISABLE_TELEMETRY=1

COPY setup/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8188
ENTRYPOINT ["/entrypoint.sh"]

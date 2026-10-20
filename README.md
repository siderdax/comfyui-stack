# comfyui-stack — DGX Spark ComfyUI stack

A single-node ComfyUI stack running in Docker on a DGX Spark (GB10, aarch64).

## Requirements

| Item | Detail |
|---|---|
| Hardware | DGX Spark (GB10, 121GB unified memory) |
| OS/Driver | DGX OS, NVIDIA driver 580+, CUDA 13 |
| Docker | docker-ce 29+, NVIDIA Container Toolkit (`nvidia` runtime must be registered) |
| Disk | ~25GB for the image + models (tens of GB depending on which workflow you download) |

If the `nvidia` runtime isn't listed in `docker info | grep -i runtimes`:

```bash
sudo nvidia-ctk runtime configure --runtime=docker && sudo systemctl restart docker
```

## Layout

```
comfyui-stack/
├── docker-compose.yml             # GPU reservation, volumes, build config (dockerfile: setup/Dockerfile)
├── setup/
│   ├── Dockerfile                  # NGC pytorch:26.05-py3 base + ComfyUI v0.41.0 + torchaudio built from source
│   ├── entrypoint.sh               # auto-installs custom node requirements, then launches ComfyUI
│   └── download_scripts/
│       ├── download-models.sh      # Wan 2.2 I2V A14B fp8 models (~37GB)
│       ├── download-flux3-klein.sh # FLUX.3 Klein bf16 + qwen3vl-4b encoder + prompt upsampler + vae (~39GB, needs HF_TOKEN)
│       ├── download-qwen-image-2.1.sh  # Qwen-Image-2.1 int8 + qwen3vl-8b encoder + vae (~16GB)
│       ├── download-h3.sh          # MiniMax H3 models
│       └── download-wan22-t2v.sh   # Wan 2.2 T2V models
├── tools/api2ui.py                # converts an API-format workflow to the browser UI format
└── volumes/                       # entirely .gitignore'd (bind-mount targets only)
    ├── models/                    # diffusion_models, text_encoders, vae, loras
    ├── output/ input/ user/ cache/   # user/default/workflows/ = UI workflows
    └── custom_nodes/              # mounted by default; clone custom nodes in here (empty by default)
```

Files needed for setup (container entrypoint, model download scripts, etc.) are kept
together under `setup/` going forward.

**setup/Dockerfile in a nutshell**: to keep the NGC container's sm_121 (GB10) build of
torch, torch-related lines are stripped from ComfyUI's requirements before installing
the rest. NGC 26.05 ships torch/torchvision but not torchaudio, and the official cu130
wheels fail their CUDA version check (13.0 vs 13.2) against NGC's torch, so torchaudio
is built from source instead.

## Setup

```bash
cd ~/Projects/comfyui-stack
./setup/download_scripts/download-models.sh   # run whichever download script(s) you need (download-flux3-klein.sh, etc.)
docker compose build                     # pulls the NGC base + compiles torchaudio (tens of minutes)
docker compose up -d
# check: http://localhost:8188
```

To build a different ComfyUI version, copy `.env.example` to `.env` and set
`COMFYUI_VERSION` (or pass it inline: `COMFYUI_VERSION=v0.34.0 docker compose build`).
Default is `v0.41.0` (the first release with FLUX.3 Klein support).

`volumes/custom_nodes/` is bind-mounted by default (empty to start) — clone any custom
node in there and `docker compose restart` to pick it up; `setup/entrypoint.sh`
auto-installs each node's `requirements.txt` on startup.

### FLUX.3 Klein model access

`download-flux3-klein.sh` pulls from a gated repo (FLUX Kommunity License v1.0). Accept
the terms on the HF model page, create a read token, and add `HF_TOKEN=hf_...` to `.env`.
The official bf16 workflows (T2I / I2I / multi-image, prompt upsampler built in, MIT) are
in the UI list as `Official-Flux3-Klein-*`; sample images go in `volumes/input/`.
Personal/non-commercial use is free; commercial output use needs annual revenue under
US$5M. See the license for the restrictions (no using outputs to train other models, etc.).

## Usage

### From the UI

Go to `http://localhost:8188` and pick a workflow from the list on the left.

**UI format ≠ API format.** A `*_api.json` exported from ComfyUI via "Export (API)" is
for API calls only and won't open as-is in the UI. Convert it with `tools/api2ui.py`
and load it in as a UI workflow:

```bash
./tools/api2ui.py <file>_api.json > /tmp/w.json
docker cp /tmp/w.json comfyui:/opt/ComfyUI/user/default/workflows/<name to show in UI>.json
```

`api2ui.py` reads widget order/type from the running ComfyUI's `/object_info`, and only
emits output once the conversion passes:

1. Every API-side link has been carried over
2. No `None` is left in `widgets_values`

Check 2 matters. If the API workflow **omits an optional widget** (e.g.
`CreateVideo.bit_depth`), the UI format still needs that slot filled — leave it empty
and the workflow opens fine, but it dies **only at the moment you hit Queue**:

```
Failed to validate prompt for output 17:
* CreateVideo 16:
  - Failed to convert an input value to a INT value: bit_depth, None, ...
```

Running the API format straight through another script (e.g. `POST /prompt`) doesn't
reproduce this — the optional key is simply absent, so the server falls back to its
default. It's a trap that only fires on the UI path, so it has to be caught at
conversion time.

### Operations

```bash
docker compose logs -f comfyui        # logs
docker compose restart comfyui        # restart (picks up custom_nodes changes)
docker compose down                   # stop
nvidia-smi                            # GPU utilization
```

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `could not select device driver "nvidia"` | nvidia runtime not registered → run the `nvidia-ctk` command above |
| `ModuleNotFoundError: torchaudio` | NGC 26.05 has no torchaudio → check the source-build step in `setup/Dockerfile` |
| torchaudio CUDA version mismatch | official wheel (13.0) ≠ NGC torch (13.2) → don't install the wheel, keep the source build |
| `Failed to convert an input value to a INT value` when hitting Queue in the UI | the UI workflow's `widgets_values` still has a `None` in it — reconvert with `api2ui.py` |
| `invalid TIFF header in EXIF data` | corrupted EXIF warning on the input image; decoding proceeds fine, safe to ignore |

## References

- ComfyUI: https://github.com/comfyanonymous/ComfyUI
- Wan 2.2 repackaged models: https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged
- NGC PyTorch container: https://catalog.ngc.nvidia.com/orgs/nvidia/containers/pytorch
- NVIDIA DGX Spark ComfyUI playbook: https://build.nvidia.com/spark/comfy-ui
- Community Docker setup for DGX Spark (GB10 config reference): https://github.com/mmartial/ComfyUI-Nvidia-Docker
- Official ComfyUI on DGX Spark blog post: https://blog.comfy.org/p/comfyui-on-nvidia-dgx-spark

# vllm-omni-mars

A thin adapter plugin that lets `vllm-omni` use the already-installed
`vllm-mars` platform implementation without modifying `vllm-omni` source files.

## About

vLLM-Omni mars is an adapter plugin that enables **vLLM-Omni** to run on
**mars GPUs** by leveraging the existing **vllm-mars backend**.

Unlike `vllm-mars`, which provides the low-level hardware platform
integration, this plugin focuses on bridging the **vLLM-Omni execution stack**
(multi-stage, multimodal pipelines) to the mars runtime.

## Responsibilities

| Component | Responsibility |
|----------|---------------|
| vllm-mars | Provides mars platform, kernels, and runtime |
| vllm-omni | Handles multi-stage multimodal inference |
| vllm-omni-mars | Bridges Omni to mars backend |

## Design rules

- `vllm-mars` remains the only owner of the mars/vLLM platform.
- `vllm-omni-mars` only provides an Omni platform plugin.
- No override of `vllm.platform_plugins`.
- No monkey-patching of `vllm-mars` registration.

## Source layout

`vllm_omni_mars` is a thin adapter — it adds no inference kernels of its own and
never modifies `vllm-omni` or `vllm-mars` source:

| Path | Role |
| --- | --- |
| `platform.py` | mars Omni platform detection / capability probes. |
| `plugin.py` | entry point for the `vllm_omni.platform_plugins` group; orchestrates the runtime compatibility patches (`_apply_mars_patches`). |
| `patches/` | runtime monkey-patches adapting vllm-omni to mars (cuDNN, SDPA mask clamp, TTS guards, MRV2 output stream, rank-safe transformers KV cache, MiniMax-H3 sync, …; ordered list in `plugin.py`). |
| `worker/` | mars-specific worker hooks. |
| `deploy/` | per-stage deployment YAMLs (qwen3_omni_moe, qwen3_tts, …). |
| `joy_image/` | vendored JoyAI-Image-Edit pipeline (sole supplier since upstream removed it). |

## Prerequisites

- mars GPU
- Linux
- Python >= 3.12
- `vllm` / `vllm-mars` / `vllm-omni` aligned to the same release train

## Installation

Install on top of an aligned stack (host `vllm` + `vllm-mars` + `vllm-omni`,
same release train — see Compatibility below):

```bash
# from a release wheel:
pip install vllm_omni_mars-<version>-py3-none-any.whl
# or from a checkout (editable):
pip install -e .
```

The HPCC toolchain, torch build and the hcoplib operator library come from
the vllm-mars stack — see the vllm-mars README for environment setup
(`env.sh`) and hcoplib installation.

## Compatibility

Each version branch pins the aligned release train. All lines are verified
on real mars GPU hardware with HPCC 3.10.2.6 and torch 2.13.0+mars, using
hcoplib `0.4.17+gd534fe3`:

| Branch | vllm-omni | vllm-mars | transformers |
| --- | --- | --- | --- |
| `v0.35.0-dev` | `0.35.0rc1` | `0.35.0` | `>=5.16.1,<5.26.0` |
| `v0.34.0-dev` | `0.34.0` | `0.34.0` | `>=5.16.1,<5.23.0` |
| `main` / `v0.32.0-dev` | `0.32.0` | `0.32.0` | `>=5.16.1,<5.20.0` |

See [docs/getting_started/installation.md](docs/getting_started/installation.md)
for the full setup flow and runtime patch notes.

## Model quantization

vllm-omni-mars adds no quantization kernels of its own; quantization follows the
underlying stack:

- **Omni LLM stages** (e.g. Qwen3-Omni MoE) use vLLM quantization through the
  vllm-mars backend (FP8 / INT8 / … — see the vllm-mars README, "Model quantization").
- **Diffusion image models** (Qwen-Image, MiniMax-H3-Image) are served in BF16;
  upstream does not currently qualify diffusion quantization.

## Verify

```bash
python - <<'PY'
from importlib.metadata import entry_points
print(entry_points(group="vllm_omni.platform_plugins"))
PY
```

## Model Deployment & Testing

All commands below were verified on real Mars GPU hardware (2×64 GB) with
HPCC 3.10.2.6 and torch 2.13.0+mars. Prepare the offline environment first:

```bash
export HF_HUB_OFFLINE=1
export USE_HUB_KERNELS=NO   # required: transformers 5.x hub-kernel fetch crashes offline on mars
```

The rank-safe KV-cache fix for transformers-native text encoders ships in this
plugin (patch 4.9); no manual patching is needed.

### Qwen-Image-2.1

Diffusers-format checkpoint (`QwenImage21Pipeline`): DiT ~14 GB + Qwen3-VL text
encoder ~17 GB + VAE ~1.3 GB — fits a single 64 GB card.

**Deploy — single card:**

```bash
CUDA_VISIBLE_DEVICES=0 vllm-omni serve /path/to/Qwen-Image-2.1 --omni --port 8000
```

**Deploy — dual card (CFG parallel):**

```bash
CUDA_VISIBLE_DEVICES=0,1 vllm-omni serve /path/to/Qwen-Image-2.1 --omni --port 8000 --cfg-parallel-size 2
```

**Test — text-to-image:**

```bash
curl -s http://localhost:8000/v1/images/generations -H "Content-Type: application/json" -d '{
  "model": "/path/to/Qwen-Image-2.1",
  "prompt": "a cute orange cat sitting on a windowsill, soft sunlight",
  "size": "1024x1024", "n": 1, "response_format": "b64_json"
}'
```

Result: HTTP 200, ~26 s, 1024×1024 PNG in `data[0].b64_json` (single card;
dual-card latency is comparable).

**Test — image editing / image-to-image** (`/v1/images/edits` is always IT2I;
the input image defines `<Picture 1>` in the prompt):

```bash
curl -s http://localhost:8000/v1/images/edits \
  -F image=@input.png -F prompt="put a small red wizard hat on the cat" \
  -F model="/path/to/Qwen-Image-2.1" -F n=1 -F size="1024x1024" -F response_format="b64_json"
```

Result: HTTP 200, ~28 s, edited PNG (output content differs from the input).

### MiniMax-H3-Image

`MiniMaxH3ImagePipeline` — text-to-image and reference-image editing with six
CFG-distilled steps. Footprint ≈ 127 GB (DiT 33.1B BF16 + Qwen3-VL encoder
33.4B + VAE 0.58B FP32), so a single 64 GB card requires **layer-wise CPU
offload** via the model's `--diffusion-offload-config`; keep ≥ 135 GB of CPU
RAM free (a 2 TB host used well under that).

**Deploy — single card (layer offload):**

```bash
CUDA_VISIBLE_DEVICES=0 vllm-omni serve /path/to/MiniMax-H3-Image --omni --port 8000 \
  --num-gpus 1 \
  --diffusion-offload-config '{"mode":"layer","components":["dit","text_encoder"]}'
```

Peak GPU ≈ 8 GB (measured at 1024×1024); t2i ≈ 11 s.

**Test — text-to-image** (demo prompt from the model's `examples/instruction.t2i.txt`):

```bash
curl -s http://localhost:8000/v1/images/generations -H "Content-Type: application/json" -d '{
  "model": "/path/to/MiniMax-H3-Image",
  "prompt": "A rustic, overhead shot of a farm-to-table feast, showcasing a variety of colorful, seasonal vegetables, artisanal cheeses, and freshly baked bread on a weathered wooden table.",
  "size": "1024x1024"
}'
```

Request contract: omit `num_inference_steps` (default 6) and `guidance_scale`
(default 1); `negative_prompt` is unsupported; one image per request; sizes
below 2048² are rendered on a ≥2048² canvas and resized back.

Result: HTTP 200, ~11 s, PNG in `data[0].b64_json`.

**Test — image editing** (official `examples/edit.py` sends `reference1.png` +
`examples/prompt.edit.txt`; reference images are ordered as `<Picture 1>`,
`<Picture 2>`, … in the prompt):

```bash
python3 examples/edit.py --url http://127.0.0.1:8000 --out edit.png
```

Result: HTTP 200, 4096×4096 PNG (~50 MB).

**LoRA (Songyu character):** the shipped `MiniMax-H3-Image-Songyu-LoRA` (ModelScope
layout, bare `model.safetensors`, trigger phrase `宋玉 凡人修仙传`) loads after
conversion to the vllm/PEFT format:

1. strip the `.default.` infix from the weight keys
   (`.lora_A.default.weight` → `.lora_A.weight`);
2. place them in a PEFT directory: `adapter_config.json`
   (`peft_type: LORA`, `r: 32`, `lora_alpha: 32`,
   `target_modules: [out_proj, qkv_proj, fc1, fc2]`) + `adapter_model.safetensors`;
3. serve with `--lora-path <dir>`.

Verified on real hardware: 208 modules loaded (rank 32); trigger-phrase
text-to-image generation works. (The `.default.` infix is what the
ModelScope/DiffSynth export adds; the vllm PEFT loader does not expect it.)

**Dual-card (Ulysses sequence parallel):** MiniMax-H3-Image runs on 2 cards with
Ulysses SP. The default `copy_engine` all-to-all calls the CUDA runtime API directly
(`cudaMemcpy2D/3DAsync` + CUDA symmetric memory) and fails on mars — force the NCCL
transport (which maps to HCCL) with `--ulysses-a2a-backend nccl`:

```bash
CUDA_VISIBLE_DEVICES=0,1 vllm-omni serve /path/to/MiniMax-H3-Image --omni --port 8000 \
  --num-gpus 2 --usp 2 --text-encoder-tp-size 2 --ulysses-a2a-backend nccl \
  --diffusion-offload-config '{"mode":"layer","components":["dit","text_encoder"],"layer_options":{"dit":{"weight_transfer":"allgather"},"text_encoder":{"weight_transfer":"rank-local"}}}'
```

Both cards load (~10 GB each); t2i + edit verified. On this 2-card hardware,
single-card layer offload is faster for single-image latency (~11 s vs ~37 s) —
USP's benefit is scaling/concurrency or when one card cannot hold the model.
For Qwen-Image-2.1, dual-card = `--cfg-parallel-size 2`.

## Optional environment controls

| Variable | Default | Effect |
| --- | --- | --- |
| `VLLM_OMNI_MARS_FORCE` | unset | Force-enable this plugin if mars detection is flaky. |
| `VLLM_OMNI_MARS_DISABLE` | unset | Disable this plugin. |
| `VLLM_OMNI_MARS_DISABLE_PATCHES` | unset | Skip the runtime monkey-patches. |
| `VLLM_OMNI_MARS_DISABLE_CUDNN` | unset | Disable cuDNN (the cudnn compatibility patch). |
| `VLLM_OMNI_MARS_DISABLE_SDPA_MASK_CLAMP` | unset | Disable the SDPA mask-clamp patch. |
| `VLLM_OMNI_MARS_SDPA_MASK_CLAMP_ALL` | unset | Clamp the SDPA mask for all sequence lengths. |
| `VLLM_OMNI_MARS_SDPA_MASK_MIN` | unset | Minimum mask value used by the clamp. |
| `VLLM_OMNI_MARS_DISABLE_TTS_BASE_TASK_GUARD` | unset | Disable the Qwen3-TTS Base-task variant guard. |
| `VLLM_OMNI_MARS_DISABLE_TTS_SPEAKER_CACHE_GUARD` | unset | Disable the Qwen3-TTS speaker-cache guard. |
| `VLLM_OMNI_MARS_ENABLE_CODE2WAV_CUDAGRAPH` | unset | Keep the Qwen3-TTS Code2Wav inner CUDA graph (default: neutralized as no-op). |
| `VLLM_OMNI_MARS_ENABLE_TRITON_SNAKEBETA` | unset | Keep the Triton SnakeBeta kernel (default: forced eager). |
| `VLLM_OMNI_MARS_DEBUG_THINKER_CAPTURE` | unset | Debug: log the thinker layer-0 capture statistics. |
| `VLLM_OMNI_MARS_DEBUG_TALKER_PAYLOAD` | unset | Debug: log the talker conditioning payload. |
| `VLLM_OMNI_MARS_JOYAI_MIRROR_DIR` | unset | Directory for mirroring JoyAI-Image-Edit checkpoints. |

## Release

- **Branches**: `main` tracks the 0.32 line; `vX.Y.Z-dev` branches carry newer
  release trains (e.g. `v0.34.0-dev`, `v0.35.0-dev`).
- **Tags & releases**: GitHub Releases tagged `vX.Y.Z`; the release title carries
  the mars build identity as `vX.Y.Z+g<sha7>`.
- **Wheel naming**: plugin `vllm_omni_mars-<version>+g<sha7>.hpcc<SDK>.torch<torch>-py3-none-any.whl`;
  framework `vllm_omni-<version>+hpcc<SDK>.torch<torch>-py3-none-any.whl` — the local
  segment encodes the source commit and build environment (HPCC SDK + torch).
- **Assets & notes**: each release attaches the plugin + framework wheels and states
  the dependency versions (vllm-omni, vllm_mars, hcoplib, transformers range).

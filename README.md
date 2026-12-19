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

## Prerequisites

- mars GPU (C-series)
- Linux
- Python >= 3.12
- `vllm` / `vllm-mars` / `vllm-omni` aligned to the same release train

## Installation

Install vllm-omni-mars as a Python package:

```bash
pip install -e .
```

## Compatibility

The current documentation and adaptation target the `0.35.0` stack:

- `vllm-omni-mars 0.35.0`
- `vllm-omni 0.35.0rc1`
- `vllm-mars 0.35.0` (with the matching `vllm 0.35.0` build, HPCC 3.10.2.6,
  and mars PyTorch 2.13)

See [docs/getting_started/installation.md](docs/getting_started/installation.md)
for the full setup flow and runtime patch notes.

## Verify

```bash
python - <<'PY'
from importlib.metadata import entry_points
print(entry_points(group="vllm_omni.platform_plugins"))
PY
```

## Optional environment controls

- `VLLM_OMNI_MARS_FORCE=1`: force-enable this plugin if mars detection is flaky.
- `VLLM_OMNI_MARS_DISABLE=1`: disable this plugin.
- `VLLM_OMNI_MARS_DISABLE_PATCHES=1`: skip the runtime monkey-patches.
- `VLLM_OMNI_MARS_ENABLE_CODE2WAV_CUDAGRAPH=1`: keep the Qwen3-TTS Code2Wav
  inner CUDA graph (default: neutralized as no-op).
- `VLLM_OMNI_MARS_ENABLE_TRITON_SNAKEBETA=1`: keep the Triton SnakeBeta kernel
  (default: forced eager).

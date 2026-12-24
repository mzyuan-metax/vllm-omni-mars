# vllm-omni-mars

[中文版](README_CN.md)

## 1. Overview

vllm-omni-mars is a thin adapter plugin that runs **vllm-omni** (multi-stage multimodal
inference) on the **Mars HTHPCC** platform without modifying any vllm-omni source file: it
registers a Mars platform plugin through the `vllm_omni.platform_plugins` entry point, reuses
the installed vllm-mars platform / kernels / runtime, and mounts a runtime patch set for the
Mars stack. It covers video / image / audio generation pipelines (MiniMax-H3 video+audio,
MiniMax-Music3 music, Wan2.2, Qwen3-Omni, Qwen3-TTS, JoyImage).

> Upstream source: [vllm-project/vllm-omni](https://github.com/vllm-project/vllm-omni) (Apache-2.0).

### Version

| Branch | Upstream version | Status | Highlights |
|---|---|---|---|
| `main` (this branch, 0.35 line) | 0.35.0 | active | MiniMax-H3 video matrix + MiniMax-Music3 music verified on real Mars GPUs |
| `v0.34.0-dev` | 0.34.0 | maintained | 0.34 line |
| `v0.32.0` tag | 0.32.0 | historical baseline | 0.32 line |
| `v0.30.0-dev` | 0.30.0 | historical | 0.30 line |

> Version lines and release identifiers (incl. SDK version) live in [AGENTS.md](AGENTS.md) and
> tags; this section records upstream versions only.

## 2. Features

**Supported**:
- Mars platform plugin registration (`vllm_omni.platform_plugins`), zero-intrusion on vllm-omni source
- Runtime patch set (12/12 upstream patches preserved as-is): MiniMax-H3 sync / rank-local keyframes,
  Qwen3-TTS guards, cuDNN / SDPA mask, MRV2 output stream, transformers KV cache, etc.
- Generation pipelines: MiniMax-H3 (t2va / fl2va / ref2va video + native stereo audio),
  MiniMax-Music3 (lyrics+caption music, wav/mp3, SSE streaming), Wan2.2, Qwen3-Omni,
  Qwen3-TTS, JoyImage image editing
- OpenAI-compatible serving: `/v1/videos/sync`, `/v1/audio/speech`, `/v1/images/generations`,
  `/v1/chat/completions`, etc.
- Single-GPU and dual-GPU (TP2) layer-wise offload deployment
- Environment switches (`VLLM_OMNI_MARS_*`, 14 variables)

**Unsupported / known limits**:
- Non-Mars platforms (use the upstream platform plugin for those)
- FP8 / FP4 / NVFP4 quantization and SAGE / skip-softmax quantized attention (hardware-gated)
- FastH3 / Turbo LoRA acceleration weights (optional weights not obtained)
- SD1.x native pipeline and original-Wan-layout checkpoints (registry / layout limits)

## 3. Capabilities

- Text-to-video with synchronized audio; first-frame / first+last-frame image-to-video;
  reference-image and reference-image+audio (lip-sync) generation
- Lyrics+caption music generation with streaming (SSE) and concurrent requests
- Image generation / editing (JoyImage), speech synthesis (Qwen3-TTS), multimodal chat (Qwen3-Omni)

**Test coverage** (only categories the project touches):

| Coverage category | Coverage | List |
|---|---|---|
| Service API interfaces | 15/26 (57.7%; real-machine cases 22/22 + 4/4 + 11/11 pass) | [service-api-coverage.md](mars/reports/service-api-coverage.md) |

> MiniMax-H3 matrix (5 input modalities × 5/10/15s × multi-resolution × single/dual GPU) and
> MiniMax-Music3 suite (7 positive + 4 negative-validation cases) all pass on real Mars GPUs;
> per-item four-state lists in [mars/docs/SERVICE-API-ITEMS.md](mars/docs/SERVICE-API-ITEMS.md),
> model reports in [mars/models/](mars/models/README.md), performance ledger in
> [mars/PERF.md](mars/PERF.md).

## 4. Prompt

Copy this prompt to an AI agent (full version and constraints in [mars/PROMPT.md](mars/PROMPT.md)):

```text
Install and verify vllm-omni-mars on a Mars HTHPCC real-machine environment, step by step,
reporting each step and stopping on failure:
1. Detect environment: <GPU driver / SDK presence check>;
2. Fetch source: <git clone / wheel>;
3. Build: <pure-Python plugin, pip install, no compile>;
4. Install: <pip install the vllm-omni-mars wheel with era-matched vllm-mars / vllm-omni>;
5. Run demo and verify: <vllm-omni serve MiniMax-H3 + /v1/videos/sync generation>.
```

## 5. Build

```bash
pip install -e .            # or: pip install vllm_omni_mars-*.whl
```

Detailed build / install steps (incl. offline wheelhouse) in [mars/QUICK_START.md](mars/QUICK_START.md).

## 6. Verification

```bash
python -c "from importlib.metadata import entry_points; print(entry_points(group='vllm_omni.platform_plugins'))"
BENCH_MODE=single bash mars/tests/minimax_h3_video/run_matrix.sh
python mars/tests/minimax_music/music_cases.py
```

Detailed verification conditions and per-item data in [AGENTS.md](AGENTS.md) and [mars/PERF.md](mars/PERF.md).

## 7. Run (Demo)

```bash
vllm-omni serve <MODEL_ROOT> --omni --port 8000 --task-type fl2va --num-gpus 1 \
  --diffusion-offload-config '{"mode":"layer","components":["dit","text_encoder"]}' \
  --enforce-eager --trust-remote-code
curl -X POST http://127.0.0.1:8000/v1/videos/sync \
  -F 'prompt=...' -F width=832 -F height=480 -F aspect_ratio=16:9 -F fps=24 \
  -F 'extra_params={"task":"t2va","duration":5.0,"audio_flow_shift":3.0}' -o out.mp4
```

Demo case folders (entry + data + recorded result + README) in [mars/samples/](mars/samples/README.md);
detailed run instructions in [mars/QUICK_START.md](mars/QUICK_START.md).

## 8. Requirements

**Hardware**: Mars GPU (single 64 GiB card carries FL2VA layer offload; dual-GPU TP2 for heavy loads).

**Software floor**: HTHPCC SDK ≥ 3.10 (exact build version in [AGENTS.md](AGENTS.md)); Linux, Python ≥ 3.12.

**Key dependencies** (exact versions in [mars/requirements.txt](mars/requirements.txt); install via
`mars/scripts/install_deps.sh`):

| Dependency | Version | Notes |
|---|---|---|
| [vllm-mars](https://github.com/mzyuan-metax/vllm-mars) | 0.35.0 | era-matched host platform |
| [hcoplib](https://github.com/mzyuan-metax/hcoplib) | 0.4.17 | operator backend |
| vllm-omni (upstream) | 0.35.0rc1 | multimodal framework |
| transformers | 5.16.1–5.25.x | text encoder |
| torch | 2.13 (mars build) | runtime |

## 9. Release status

Released per tag with prebuilt wheel attachments; see the [Releases](../../releases) page.
License and citation: upstream vllm-omni is Apache-2.0 (see source SPDX headers and upstream repo).

## Disclaimer / 免责声明

本仓库代码基于上游开源项目适配修改，仅供研究测试使用。运行产生的任何系统异常、GPU 硬件损坏、数据丢失等风险，均由使用者自行承担，仓库维护者不承担相关责任。使用即表示同意本声明。联系邮箱：labelnet@foxmail.com。

The code in this repository is adapted from upstream open-source projects for research and testing only. Users shall bear all risks including system exceptions, GPU hardware damage, data loss, etc. The maintainers are not liable for any damages. By using this code, you agree to this disclaimer. Contact: labelnet@foxmail.com.

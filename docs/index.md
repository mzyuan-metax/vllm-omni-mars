# vLLM-Omni mars

![vLLM x mars](assets/logos/vllm-mars-logo.webp){ .hero-banner }

`vllm-omni-mars` is the mars adapter plugin for
[`vllm-omni`](https://github.com/vllm-project/vllm-omni). It reuses the
existing [`vllm-mars`](https://github.com/mars-HPCC/vLLM-mars) hardware
backend and adds the glue required for Omni's multi-stage multimodal runtime.

In practice, the responsibilities are split as follows:

| Component | Responsibility |
| --- | --- |
| `vllm-mars` | mars hardware platform, kernels, runtime integration |
| `vllm-omni` | Multi-stage multimodal inference pipeline |
| `vllm-omni-mars` | Omni platform plugin that bridges the two |

## Why this project exists

`vllm-omni` ships with GPU-oriented execution paths, but mars enablement should
stay owned by the mars backend instead of being maintained as an in-tree fork.
This repository keeps that boundary clear:

- It does not reimplement a new hardware backend.
- It detects whether a usable mars runtime is present.
- It registers an out-of-tree Omni platform plugin only when activation is
  appropriate.
- It applies a focused runtime patch only where upstream CUDA-only assumptions
  block mars execution in `vllm-omni 0.26.0`.
- It mirrors Omni's stage device selection to the mars runtime environment.

## Recommended workflow

If you are deploying on mars hardware, the recommended order is:

1. Prepare a working `vllm-mars` environment.
2. Install `vllm-omni`.
3. Install `vllm-omni-mars`.
4. Start the usual `vllm-omni` workflow and let this plugin activate
   automatically.

See:

- [Installation](getting_started/installation.md)
- [Quickstart](getting_started/quickstart.md)
- [User Guide](user_guide/overview.md)
- [Architecture](developer_guide/architecture.md)

## Design goals

- Reuse the existing mars platform implementation from `vllm-mars`.
- Keep compatibility fixes small, explicit, and runtime-scoped instead of
  carrying a source fork of `vllm-omni`.
- Keep operational behavior predictable for users already familiar with
  `vllm-mars`.
- Make debugging explicit with environment-controlled enable and disable
  switches.

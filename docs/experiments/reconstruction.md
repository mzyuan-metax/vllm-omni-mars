# Reconstruction Notes

This page records a practical validation path for reproducing a working
`vllm-omni-mars` environment from scratch.

## Goal

Validate that:

- `vllm-mars` provides a healthy mars backend
- `vllm-omni` can discover an external platform plugin
- the `0.26.0` runtime patch layer is active when needed
- `vllm-omni-mars` activates and routes stage device visibility correctly

## Recommended reconstruction flow

1. Start from a clean Linux environment with HPCC installed.
2. Verify raw device visibility through the mars runtime.
3. Install and validate `vllm-mars`.
4. Install `vllm-omni`.
5. Install `vllm-omni-mars` in editable mode.
6. Verify plugin activation with a one-line Python probe.
7. Run a small `Qwen3-Omni` or `Qwen-Image-Edit-2511` workload.
8. Move to larger multimodal pipelines only after the model-specific path is
   stable.

## Minimal checks

### Check backend runtime

```bash
python -c "from vllm_mars.utils import import_pyhtsml; m=import_pyhtsml(); m.nvmlInit(); print(m.nvmlDeviceGetCount()); m.nvmlShutdown()"
```

### Check plugin activation

```bash
python -c "from vllm_omni_mars.plugin import mars_omni_platform_plugin; print(mars_omni_platform_plugin())"
```

### Check forced activation path

```bash
export VLLM_OMNI_MARS_FORCE=1
python -c "from vllm_omni_mars.plugin import mars_omni_platform_plugin; print(mars_omni_platform_plugin())"
```

### Compare with patches disabled

```bash
export VLLM_OMNI_MARS_DISABLE_PATCHES=1
python -c "from vllm_omni_mars.plugin import mars_omni_platform_plugin; print(mars_omni_platform_plugin())"
```

## Common failure points

- `vllm-mars` is installed but its runtime libraries are not visible in
  `LD_LIBRARY_PATH`.
- The Python environment contains mismatched `vllm-omni` and
  `vllm-omni-mars` versions.
- `Qwen3-Omni` or `Qwen-Image-Edit-2511` reaches a rotary code path that still
  assumes CUDA-only flash-attn imports.
- Device visibility is filtered unexpectedly by container runtime settings.
- Debugging uses force-enable and then forgets to return to the default
  auto-detection path.

## Expected steady state

In a stable environment:

- mars devices are visible through `pyhtsml`.
- The plugin resolves to `marsOmniPlatform` without force mode.
- The runtime patch layer is available for the affected Omni rotary path.
- Omni workers use the standard GPU worker path.
- Stage device control remains aligned with `HPCC_VISIBLE_DEVICES`.

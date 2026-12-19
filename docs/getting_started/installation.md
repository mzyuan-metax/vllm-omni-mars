# Installation

This page follows the same high-level approach as `vLLM-mars`: prepare a valid
mars runtime first, then install the Omni-side adapter on top.

## Requirements

- OS: Linux
- Python: 3.12
- Hardware: mars C-series GPU
- SDK: HPCC runtime correctly installed
- System tools: `ffmpeg` / `ffprobe` on `PATH` (required by diffusion-model
  video-reference preprocessing, e.g. MiniMax-H3 Ref2VA)
- Base software:
  - `vllm-mars`
  - `vllm-omni`

## Compatibility notes

`vllm-omni-mars` is a thin Python plugin. It does not ship extra kernels by
itself and therefore depends on a healthy `vllm-mars` installation. In the
`0.32.0` release line it ships runtime patches for:

- the Omni rotary embedding import path that otherwise assumes CUDA-only
  flash-attn bindings (`vllm.vllm_flash_attn.layers.rotary` shim)
- the Qwen3-Omni CodePredictor attention dtype (SDPA output cast to
  `o_proj.weight.dtype`)
- the Qwen3-TTS Code2Wav inner CUDA graph and Triton SnakeBeta (neutralized;
  opt-in via `VLLM_OMNI_MARS_ENABLE_*`)
- deploy YAML resolution (plugin `deploy/` directory takes precedence over
  builtin `vllm_omni/deploy/`)

Python-side runtime dependencies are listed in `requirements/common.txt`,
including `cache-dit==1.5.0`, the version required by vLLM-Omni 0.32.0.

### System dependencies (ffmpeg / ffprobe)

Some diffusion pipelines (MiniMax-H3 Ref2VA video references, MP4 output)
shell out to `ffmpeg` and `ffprobe`. mars images usually bundle them under
`/opt/hpcc-<ver>/ffmpeg/bin`, but `ffprobe` is not on `PATH` and the bundled
`ffmpeg` misses the XCB libraries:

```bash
apt-get install -y libxcb-shm0 libxcb-shape0 libxcb-xfixes0
ln -sf /opt/hpcc-3.8.2/ffmpeg/bin/ffmpeg /usr/local/bin/ffmpeg
ln -sf /opt/hpcc-3.8.2/ffmpeg/bin/ffprobe /usr/local/bin/ffprobe
```

If no bundled ffmpeg exists, install it with `apt-get install -y ffmpeg`.
The MiniMax-H3 test suite ships a helper that performs both steps:
`tests/minimax_h3/install_system_deps.sh`.

For this repository revision:

- `vllm`, `vllm-omni`, `vllm-mars`, and `vllm-omni-mars`: `0.32.0`
- mars validation environment: HPCC `3.9.0.29`, PyTorch `2.10.0+mars3.9.0.8`
- Development snapshot for the base plugin:
  [vLLM-mars `0962c873`](https://github.com/mars-HPCC/vLLM-mars/tree/0962c8735ffe4795800030680311410848512b82)

Keep these packages aligned with the release train of your mars environment or Docker image.

## Prepare the mars environment

If you already have a working `vllm-mars` container or host environment, you
can reuse it directly.

When building from source, the common HPCC environment variables typically look
like this (this repository also ships them as `env.sh` — `source env.sh [/path/to/hpcc]`):

```bash
export HPCC_PATH="/opt/hpcc"
export CUCC_PATH="${HPCC_PATH}/tools/cu-bridge"
export CUDA_PATH="${HOME}/cu-bridge/CUDA_DIR"
export CUCC_CMAKE_ENTRY=2

export PATH="${HPCC_PATH}/htgpu_llvm/bin:${HPCC_PATH}/bin:${CUCC_PATH}/tools:${CUCC_PATH}/bin:${PATH}"
export LD_LIBRARY_PATH="${HPCC_PATH}/lib:${HPCC_PATH}/ompi/lib:${HPCC_PATH}/htgpu_llvm/lib:${LD_LIBRARY_PATH}"
```

For the detailed backend-side build flow, refer to the
[`vLLM-mars` installation document](https://vllm-mars.readthedocs.io/en/latest/getting_started/installation/hpcc.html).

## Install `vllm-mars`

`vllm-omni-mars` assumes the mars backend is already available. Install
`vllm-mars` first using your preferred method:

- mars released Docker image for the matching HPCC version
- Editable source install for development
- Prebuilt wheel inside an existing mars software environment

## Install `vllm-omni`

Install `vllm-omni` in the same Python environment that already contains
`vllm-mars` and its matching vLLM 0.32.0 build. Build Omni from the
`v0.32.0` source tag. The CPU dependency profile selects portable Python
dependencies for the build. The mars plugin selects the GPU runtime.

```bash
python -m pip install 'setuptools>=77.0.3,<81' 'setuptools-scm>=8' wheel
git clone --branch v0.32.0 https://github.com/vllm-project/vllm-omni.git
cd vllm-omni
VLLM_OMNI_TARGET_DEVICE=cpu python -m pip install --no-build-isolation -e .
```

Install order matters: `vllm-mars` before `vllm-omni` (vllm-omni's setup
probes torch; vllm-mars patches vllm internals).

If your team already maintains a known-good `vllm-omni` checkout, use that
exact revision. Otherwise, keep it aligned with the version required by this
package.

## Install `vllm-omni-mars`

Source the mars environment so the setup script can read the installed
mars PyTorch and HPCC SDK versions. Clone this repository and install it
into the same environment:

```bash
git clone https://github.com/mars-HPCC/vllm-omni-mars.git
cd vllm-omni-mars
git checkout the/your/choice/branch
pip install -e .
python -m pip check
```

Because this package is only an adapter layer, editable mode is the recommended
choice during bring-up and debugging.


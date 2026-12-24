# stable-diffusion-v1-5 部署排查报告

## 1. 运行环境

- Mars GPU ×1（单卡 64 GiB），HTHPCC SDK 3.10.2.6。
- 栈：vllm_omni 0.35.0rc1 + vllm_omni_mars 0.35.0 + vllm_mars 0.35.0（omni035-venv）。
- 模型：`stable-diffusion-v1-5`（`StableDiffusionPipeline`，标准 diffusers 布局：
  unet/vae/text_encoder/tokenizer/scheduler），4.0 GiB。

## 2. 注册表判定

vllm-omni 扩散注册表 SD 家族仅含 `StableDiffusion3Pipeline` 与 `StableDiffusionXLPipeline`，
**不含 SD1.x（`StableDiffusionPipeline`）** → 无原生管线；唯一兜底是
`--diffusion-load-format diffusers`（DiffusersAdapterPipeline 黑盒适配器）。

## 3. 测试条件与案例

| # | 案例 | 配置 | 结果 |
|---|---|---|---|
| S1 | diffusers 适配器 + `--enforce-eager` | `--diffusion-load-format diffusers --enforce-eager` | ❌ `NotImplementedError: Eager execution is not supported with the diffusers backend` |
| S2 | diffusers 适配器（去 eager） | `--diffusion-load-format diffusers` | ❌ `OSError: no file named model.safetensors, or pytorch_model.bin, found in directory <MODEL_ROOT>/stable-diffusion-v1-5`（适配器权重加载把根目录当单文件检查点） |

## 4. 结论

- **当前 Mars 栈不可部署**：无原生 SD1.x 管线；diffusers 适配器路径在 eager 支持性与权重
  加载布局两处均失败（栈/适配器缺口，非权重缺失——SD1.5 目录为完整标准 diffusers 布局）。
- 替代路径：DiffSynth-Studio-mars（SD1.5 管线已冒烟验证）或上游 diffusers 直接运行。
- 注册表补齐 SD1.x 或适配器修复权重加载后可复测。

# Wan2.1-T2V-1.3B 部署排查报告

## 1. 运行环境

- Mars GPU ×1（单卡 64 GiB），HTHPCC SDK 3.10.2.6。
- 栈：vllm_omni 0.35.0rc1 + vllm_omni_mars 0.35.0 + vllm_mars 0.35.0（omni035-venv）。
- 模型：`Wan2.1-T2V-1.3B`（`WanModel`，**原始 Wan 仓库布局**：`config.json` +
  `diffusion_pytorch_model.safetensors` + `Wan2.1_VAE.pth` + `google/umt5-xxl`；
  **无 `model_index.json`**，非 diffusers 布局），17 GiB。

## 2. 测试条件与案例

| # | 案例 | 配置 | 结果 |
|---|---|---|---|
| W1 | 直接服务（原生注册表路径） | `vllm-omni serve <MODEL_ROOT>/Wan2.1-T2V-1.3B --omni --enforce-eager` | ❌ 双错：① `Error parsing config ...: The checkpoint ...`（config 解析失败）；② `ValueError: Model ... did not resolve to a registered Omni pipeline or a supported diffusion model` |

## 3. 结论

- **当前不可部署**：注册表 Wan 家族映射的是 diffusers 管线类（`WanPipeline`→`Wan22Pipeline` 等），
  要求 diffusers 布局（`model_index.json`）；本目录为原始 Wan 仓库布局（`_class_name=WanModel`、
  无 `model_index.json`），vllm-omni 无法解析为已注册管线。
- 路径：需先转换为 diffusers 布局（或换用 Wan2.2 diffusers 权重）方可部署；
  替代运行路径为 DiffSynth-Studio-mars（Wan2.1 管线已冒烟验证）。
- 非 Mars 栈缺陷：属权重布局与注册表契约不匹配。

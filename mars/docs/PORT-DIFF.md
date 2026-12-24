# PORT-DIFF —— 相对上游差异

> vllm-omni-mars 为薄适配插件：**不修改 vllm-omni 源码**；差异全部在插件包内。

## 插件结构（`src/vllm_omni_mars/`）

| 模块 | 差异内容 |
|---|---|
| `platform.py` | Mars 平台探测（`is_cuda()` 返回 True 以复用 vllm-mars 平台面） |
| `plugin.py` | `vllm_omni.platform_plugins` 入口 + 补丁挂载顺序（12/12 上游 patch 原样保留 + mars 补丁） |
| `patches/` | `h3_sync_patch`（H3 同步/关键帧 rank-local）、`qwen3_tts_runtime_patch`、`code_predictor_patch`、`import_utils_patch`、`cudnn_patch`、`sdpa_min_mask_patch`、`mars_mrv2_output_stream_patch`、`mars_transformers_cache_patch`、`deploy_resolution_patch`、`joy_image_patch`、`qwen3_omni_thinker_capture_patch`、`wan_sync_patch` |
| `worker/` | GPU 生成/AR worker 适配 |
| `deploy/` | 上游 deploy YAML 叠加 mars 块（GPU 布局 / TP / devices 重映射 / hpcc 段） |

## 红线更名

- 环境变量前缀统一 `VLLM_OMNI_MARS_*`（上游厂商前缀全量更名，43 处/13 文件）。

## 元数据改动

- `setup.py` fixed_version_scheme、`pyproject.toml` 版本号、`requirements/common.txt`
  transformers 区间（按版本官方实测）、README/installation 版本说明。

## 单测差异

- deploy resolution 测试从旧 factory 包装契约改为 `_DEPLOY_DIR` 模块属性替换契约
  （旧测试在源树上同样失败，非转换引入）；现 6 passed, 2 skipped（GPU 用例）。

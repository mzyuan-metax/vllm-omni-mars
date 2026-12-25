# AGENTS.md — vllm-omni-mars

## 1. 仓库概述

vllm-omni 多模态插件 → Mars HTHPCC 的薄适配层：注册 `vllm_omni.platform_plugins` 入口点 +
运行时补丁集，不修改 vllm-omni 源码。纯 Python wheel。

- **目标栈**：Mars HTHPCC（htcore 架构）；SDK 3.10.2.6。
- **mars 版本标识**：`vllm0.35.0-hpcc3.10.2.6`（0.35 线）；0.34 线 `vllm0.34.0-hpcc3.10.2.6`；
  0.32 线 `vllm0.32.0-hpcc3.10.2.6`；0.30 线 `vllm0.30.0-hpcc3.10.2.6`。
- **分支布局**：`main`（0.35 最新线，同 `v0.35.0-dev`）+ `v0.30.0-dev` / `v0.34.0-dev`；
  0.32 基线由 `v0.32.0` tag 保留；孤儿单提交发布。
- **host 时代匹配（硬约束）**：omni 插件必须配套时代一致的 vllm-mars + vllm host（独立 venv）；
  跨时代搭配会在 vllm-core API 漂移处失败（非转换缺陷）。

## 2. 迁移规则与工具

见本地技能 `mars-hpcc-vllm-omni` / `mars-hpcc-vllm` / `mars-hpcc-offline-build` /
`mars-hpcc-github`。12/12 上游 patch 原样保留约定；环境变量红线统一为 `VLLM_OMNI_MARS_*` 前缀。

## 3. 目录结构

| 目录 | 说明 |
|---|---|
| `src/vllm_omni_mars/` | 插件：platform/plugin/patches/worker/deploy YAML |
| `tests/` | 上游风格测试套件（minimax_h3 / qwen3_* / joy_image 等） |
| `mars/models/` | 模型部署覆盖索引（README.md）+ 逐模型报告（minimax-h3/ 等） |
| `mars/reports/` | 五类覆盖清单（service-api-coverage.md 等） |
| `mars/docs/` | 逐项四态清单 + PORT-HISTORY / KNOWN-ISSUES / PORT-DIFF / UPSTREAM-TRACK |
| `mars/benchmarks/` | 性能基准原始数据（raw/ 真机逐 case 响应头与用例日志） |
| `mars/samples/` | Demo 案例（一案例一文件夹：入口+数据+结果+README） |
| `mars/tests/minimax_h3_video/` | 视频生成矩阵复现脚本与用例 |
| `mars/tests/minimax_music/` | 音乐生成用例复现脚本 |
| `mars/QUICK_START.md` / `ENV.md` / `PERF.md` / `README.md` | 详细步骤 / 环境快照 / 性能台账 / 目录说明 |
| `mars/scripts/` | install_deps.sh 等 |
| `mars/PROMPT.md` | 完整提示词 |

## 4. 构建指南

纯 Python 插件：`pip install -e .` 或 wheel（`setup.py` + `pyproject.toml`，版本后缀内嵌分支 sha）。
host 侧 vllm-mars 构建见 `mars-hpcc-vllm`（cu-bridge + `USE_PRECOMPILED_KERNEL=0`）。

## 5. 已知问题与规避

- **ffprobe 缺 libxcb**：真机 `/opt/hpcc/ffmpeg/bin/ffprobe` 依赖 libxcb-shm/shape/xfixes（镜像裁掉），
  服务端音频参考路径调用 ffprobe 会 500（exit 127）→ 启动脚本 `LD_LIBRARY_PATH` 追加 xcb-libs 目录。
- **audio_reference 传参**：base64 data-URL 过长不能作 `curl -F` argv（Argument list too long）→
  写临时 JSON + `curl -F 'audio_reference=<file'`。
- **USP 双卡 a2a**：MiniMax-H3 `--usp 2` 默认 copy_engine 直调 CUDA 运行时 API 崩溃 →
  `--ulysses-a2a-backend nccl`（映射 HCCL）。
- **LoRA（MiniMaxH3ImagePipeline）**：0.35.0rc1 不支持 diffusers 命名 LoRA 直载；去 `.default.` 中缀
  转 PEFT 目录后可用 `--lora-path`。
- **MiniMax-Music3 单卡 YAML 不可用（64 GiB 卡）**：默认 `minimax_music3.yaml` 按 140 GB 卡标定，
  stage-1 `gpu_memory_utilization: 0.2` ≈12.8 GiB 容不下 ≈19.6 GiB acoustic 权重 → stage-1 初始化
  静默卡死、stage_init_timeout 失败；64 GiB 卡必须 `--deploy-config minimax_music3_2gpu.yaml`
  （0.85/0.6）或上调 stage-1 gmu。
- **MiniMax-Music3 流式为 SSE**：`/v1/audio/speech` `stream=true` 返回 `speech.audio.delta`
  base64 分块（25 fps / 8s 窗口）+ `speech.audio.done`，非裸字节流；客户端需解析 SSE 拼接。

## 6. 验证状态

- 探针 12/12 全绿（probe_rc=0）、CLI rc=0（补丁全挂载、`VLLM_OMNI_MARS_*` 生效）。
- 生成循环 e2e 通过（OMNI030_E2E_OK）。
- MiniMax-H3 视频生成矩阵（真机，单卡/双卡/Ref2VA）：**22/22 + 4/4 通过**，
  详见 `mars/models/minimax-h3/TEST_REPORT.md`；覆盖清单 `mars/reports/service-api-coverage.md`。
- 测试覆盖明细：服务 API 接口 **15/26（支持率 57.7%，四态口径）**；真机用例 22/22 + 4/4 + 11/11。
  逐项四态清单 `mars/docs/SERVICE-API-ITEMS.md`；基准原始数据 `mars/benchmarks/raw/`；
  性能台账 `mars/PERF.md`。
- MiniMax-Music3 音乐生成（真机双卡，`/v1/audio/speech`）：**11/11 例通过**（中/英文歌词、
  8s/20s、wav/mp3、流式 SSE、并发 ×2、4 负向校验），详见
  `mars/models/minimax-music/TEST_REPORT.md`；复现脚本 `mars/tests/minimax_music/music_cases.py`。
- 真机模型库部署盘点（25 目录）：6 模型可部署且已验证（MiniMax-H3 / H3-Image / 双 LoRA /
  Qwen-Image-2.1 / MiniMax-Music3）；Qwen3-TTS 注册表支持但 Mars 栈 MRv2 MTP 缺口部署失败；
  SD1.5 / Wan2.1 原始布局不可部署；16 个 LLM/多模态 LLM/GGUF 非 omni 范畴。
  见 `mars/models/README.md`。

### 6A. 功能测试闭环与 runner 记录（2026-12-25，§5A；AGENTS 承载不写入 README）

| 日期 | 场景 | 结论 | 说明与处理 |
|---|---|---|---|
| 2026-12-25 | 一键 runner 入库（`mars/tests/run_all.sh`）+ 真机终验 | **ALL PASS** | 契约探针：vllm 0.30.0 + vllm_omni 0.30.0 导入 + `vllm_omni.platform_plugins` entry-point 注册（`mars -> vllm_omni_mars.plugin:mars_omni_platform_plugin`）+ 插件目标模块可导入 + hcoplib 0.4.17 兼容核验 + `vllm-omni --help` CLI rc=0；e2e 步门控 SKIP（既有证据：探针 12/12 + OMNI030_E2E_OK + H3 矩阵 22/22+4/4 + Music3 11/11，§6） |
| 2026-12-25 | 探针 bring-up 两坑修复入档 | documented | (1) 0.30 线无 `vllm_omni.models`/`vllm_omni.patches` 模块（模型/补丁面在插件包与 entry-point 承载）——探针改 entry-point + 目标模块核验；(2) 推送卫生 PYTHONDONTWRITEBYTECODE=1 已入 runner env |

### 审计记录

| 日期 | 场景 | 对象 | 结论 | 命中/误报定性 | 处理 |
|---|---|---|---|---|---|
| 2026-12-23 | 推送前全树 | vllm-omni-mars（d97bdd9 前树） | PASS | 0 命中 | 推送 |
| 2026-12-24 | 推送前全树 | vllm-omni-mars（cb9269e，music3 报告） | PASS | 0 命中 | 推送 |
| 2026-12-24 | 推送前全树 | vllm-omni-mars（本次规范整改提交） | PASS | 0 命中 | 推送 |

> 审计日志仅记于本文件与 `mars-hpcc-agents/skills/CHANGELOG.md` ledger；README 不承载审计过程。

## 7. 已知限制 / 边界

- FP8/FP4/NVFP4、SAGE/skip-softmax 量化注意力：本平台无对应硬件（硬件门控）。
- ref2va 参考视频/混合参考、ControlNet、FastH3/Turbo LoRA：未验证/权重未获取。
- 21:9/4:3/3:4 画幅未单独出 case（共用画布解析路径）。

## 8. 相关技能

`mars-hpcc-vllm-omni`、`mars-hpcc-vllm`、`mars-hpcc-hcoplib`、`mars-hpcc-offline-build`、`mars-hpcc-github`。

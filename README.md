# vllm-omni-mars

## 1. 概述

vllm-omni-mars 是一个薄适配插件，让 **vllm-omni**（多阶段多模态推理框架）无需修改任何上游源码即可运行在
**Mars HTHPCC** 平台：它通过 `vllm_omni.platform_plugins` 入口点注册 Mars 平台插件，复用已安装的
vllm-mars 平台/内核/运行时，并挂载一组运行时补丁以适配 Mars 栈。覆盖视频/图像/音频生成等多模态管线
（MiniMax-H3、Wan2.2、Qwen3-Omni、Qwen3-TTS、JoyImage 等）。

> 上游源：[vllm-project/vllm-omni](https://github.com/vllm-project/vllm-omni)（Apache-2.0）。

### 版本

| 分支 | 版本 | 特性要点 |
|---|---|---|
| `main` | 0.35.0 | 当前最新线（同 `v0.35.0-dev`）：MiniMax-H3 视频生成矩阵真机验证 |
| `v0.34.0-dev` | 0.34.0 | 0.34 线，缓存补丁 backport |
| `v0.30.0-dev` | 0.30.0 | 老线 |

> 0.32 基线由 `v0.32.0` tag 保留；版本线与发布标识（含 SDK 版本）见 [AGENTS.md](AGENTS.md) 与 tags，本节只记上游版本。

## 2. 特性

**支持**：
- Mars 平台插件注册（`vllm_omni.platform_plugins`），对 vllm-omni 源码零侵入
- 运行时补丁集（12/12 原样保留）：MiniMax-H3 同步/关键帧 rank-local、Qwen3-TTS 守卫、
  cuDNN/SDPA mask、MRV2 输出流、transformers KV cache 等
- 多模态生成管线：MiniMax-H3（t2va/fl2va/ref2va 视频+原生立体声音频）、Wan2.2、
  Qwen3-Omni、Qwen3-TTS、JoyImage 图像编辑
- OpenAI 兼容服务：`/v1/videos/sync`、`/v1/images/generations`、`/v1/chat/completions` 等
- 单卡 / 双卡（TP2）层式 offload 部署
- 环境变量开关（`VLLM_OMNI_MARS_*` 共 14 项）

**不支持 / 已知限制**：
- 非 Mars 平台（请使用上游对应平台插件）
- FP8/FP4/NVFP4 量化（本平台无对应硬件，硬件门控）
- SAGE / skip-softmax 量化注意力（Blackwell-only，硬件门控）
- FastH3 / Turbo LoRA 加速权重（可选权重未获取）
- NPU 专属路径（Ascend 等，与本插件无关）

## 3. 功能

- 文生视频 + 同步音频（MiniMax-H3 t2va）
- 图生视频（首帧 / 首+尾帧插帧）
- 参考图 / 参考图+音频（口型同步）生成
- 图像生成/编辑（JoyImage）、语音合成（Qwen3-TTS）、多模态对话（Qwen3-Omni）

**测试覆盖**（项目有什么测什么；仅涉及服务 API 接口一类）：

| 覆盖类别 | 覆盖率 | 清单 |
|---|---|---|
| 服务 API 接口 | 10/18（支持率 56%；真机用例 22/22 通过） | [service-api-coverage.md](mars/reports/service-api-coverage.md) |

> MiniMax-H3 视频生成矩阵（5 输入模态 × 5/10/15s × 多分辨率 × 单卡/双卡）22/22 真机通过；
> 不支持项与原因见清单。详细矩阵与性能数据见
> [mars/models/minimax-h3/TEST_REPORT.md](mars/models/minimax-h3/TEST_REPORT.md)。
> 真机模型库在 vllm-omni 上的部署覆盖（24 个模型目录盘点：可部署/注册表支持但部署失败/
> 不可部署/非 omni 范畴）见 [mars/models/README.md](mars/models/README.md)。

## 4. 提示词

复制以下提示词给 AI agent（完整版与约束见 [mars/PROMPT.md](mars/PROMPT.md)）：

```text
在 Mars HTHPCC 真机环境安装并验证 vllm-omni-mars，按序执行、每步报告结果、失败即止：
1. 检测运行环境：<GPU 驱动 / SDK 在位检查>；
2. 下载源码：<git clone / wheel 获取>；
3. 编译：<纯 Python 插件，pip install 无需编译>；
4. 安装：<pip install vllm-omni-mars wheel（配套时代一致 vllm-mars/vllm-omni）>；
5. 运行 Demo 并验证：<vllm-omni serve MiniMax-H3 + /v1/videos/sync 生成>。
```

## 5. 编译

前置条件：需配套时代一致的 vllm-mars + vllm-omni host（独立 venv）；本插件为纯 Python，无需编译。

```bash
pip install -e .          # 或 pip install vllm_omni_mars-*.whl
```

完整构建环境、依赖与实机注意事项见 [AGENTS.md](AGENTS.md)。

## 6. 验证

```bash
python -c "from importlib.metadata import entry_points; print(entry_points(group='vllm_omni.platform_plugins'))"
bash mars/tests/minimax_h3_video/run_matrix.sh   # 服务就绪后跑视频生成矩阵
```

测试条件：Mars GPU / 环境 / 数据条件；逐项测试数据见 [AGENTS.md](AGENTS.md) 与
[mars/models/minimax-h3/TEST_REPORT.md](mars/models/minimax-h3/TEST_REPORT.md)，覆盖率清单在 mars/reports/。

## 7. 运行（Demo）

```bash
vllm-omni serve <MODEL_ROOT> --omni --port 8000 --task-type fl2va --num-gpus 1 \
  --diffusion-offload-config '{"mode":"layer","components":["dit","text_encoder"]}' \
  --enforce-eager --trust-remote-code
curl -X POST http://127.0.0.1:8000/v1/videos/sync \
  -F 'prompt=...' -F width=832 -F height=480 -F aspect_ratio=16:9 -F fps=24 \
  -F 'extra_params={"task":"t2va","duration":5.0,"audio_flow_shift":3.0}' -o out.mp4
```

- Demo 案例：MiniMax-H3 文生视频 / 首帧 / 首+尾帧 / 参考图（`mars/tests/minimax_h3_video/cases_*.json` + `run_matrix.sh`）
- 模型：MiniMax-H3（已验证）；Wan2.2 / Qwen3-Omni / Qwen3-TTS / JoyImage（插件覆盖）
- 性能概要：单卡 5s/832×480 ≈ 49s；双卡重负载（15s、960×960）≈ 1.5× 加速，详见 TEST_REPORT.md

## 8. Requirements

**硬件**：Mars GPU（单卡 64 GiB 可承载 FL2VA 层式 offload；双卡 TP2 用于重负载/显存不足）。

**软件门槛**：HTHPCC SDK ≥ 3.10（确切构建版本见 [AGENTS.md](AGENTS.md)）；Linux、Python ≥ 3.12。

**关键依赖**（完整精确版本见依赖文件，安装见 `mars/scripts/install_deps.sh`）：

| 依赖 | 版本 | 说明 |
|---|---|---|
| [vllm-mars](https://github.com/mzyuan-metax/vllm-mars) | 0.35.0 | 时代一致 host 平台 |
| [hcoplib](https://github.com/mzyuan-metax/hcoplib) | 0.4.17 | 算子底座 |
| vllm-omni（上游） | 0.35.0rc1 | 多模态框架 |
| transformers | 5.16.1–5.25.x | 文本编码器 |
| torch | 2.13（mars 构建） | 运行时 |

> mars 生态依赖只记上游版本、不带 SDK 标识；精确 SDK 版本由依赖文件与安装包名承载。

依赖文件：[mars/requirements.txt](mars/requirements.txt)。

## 9. Release 情况

各版本以 tag 发布，预编译 wheel 见附件；见 [Releases](../../releases) 页。
许可与引用：上游 vllm-omni 为 Apache-2.0 许可（见源码 SPDX 头与上游仓库）。

## Disclaimer / 免责声明

本仓库代码基于上游开源项目适配修改，仅供研究测试使用。运行产生的任何系统异常、GPU 硬件损坏、数据丢失等风险，均由使用者自行承担，仓库维护者不承担相关责任。使用即表示同意本声明。联系邮箱：labelnet@foxmail.com。

The code in this repository is adapted from upstream open-source projects for research and testing only. Users shall bear all risks including system exceptions, GPU hardware damage, data loss, etc. The maintainers are not liable for any damages. By using this code, you agree to this disclaimer. Contact: labelnet@foxmail.com.

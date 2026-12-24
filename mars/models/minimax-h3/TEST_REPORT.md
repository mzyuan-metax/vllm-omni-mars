# MiniMax-H3 视频生成模型 Mars 移植测试报告

> 测试对象：MiniMax-H3 通用全模态生成模型（视频 + 原生立体声音频），经 vllm-omni + vllm-omni-mars
> 插件在 Mars GPU 上服务化。本报告为**服务 API 接口**类覆盖测试，按模型支持的输入模态、时长、
> 分辨率/画幅、步数与 GPU 数量组织多 case、多条件、多环境矩阵。

## 1. 运行环境

| 项 | 值 |
|---|---|
| 硬件 | Mars GPU ×2（单卡 64 GiB HBM），Mars HTHPCC 平台 |
| 软件栈 | HTHPCC SDK 3.10.2.6、torch 2.13.0+mars、vllm 0.35.0、vllm_mars 0.35.0 |
| 插件栈 | vllm_omni 0.35.0rc1、vllm_omni_mars 0.35.0（含 `h3_sync_patch` 等 Mars 适配） |
| 算子底座 | hcoplib 0.4.17 |
| 模型 | MiniMax-H3（FL2VA / Ref2VA 两分区，BF16），`<MODEL_ROOT>` |
| 服务 | `vllm-omni serve`，OpenAI 兼容 `POST /v1/videos/sync`（同步返回 MP4） |
| 输出校验 | `ffprobe` 解析 + `ffmpeg` 全量解码（视频轨 H.264 + 音频轨 AAC 立体声） |

### 启动命令

单卡（FL2VA，层式 offload）：

```bash
source <omni035-venv 环境>
export CUDA_VISIBLE_DEVICES=0 VLLM_WORKER_MULTIPROC_METHOD=spawn
export VLLM_OMNI_VIDEO_SYNC_TIMEOUT=7200
vllm-omni serve <MODEL_ROOT> --omni --port 8000 \
  --task-type fl2va --num-gpus 1 \
  --diffusion-offload-config '{"mode":"layer","components":["dit","text_encoder"]}' \
  --enforce-eager --trust-remote-code --init-timeout 3600
```

双卡（FL2VA，TP2 + 层式 offload）：

```bash
export CUDA_VISIBLE_DEVICES=0,1
vllm-omni serve <MODEL_ROOT> --omni --port 8000 \
  --task-type fl2va --num-gpus 2 --tensor-parallel-size 2 --usp 1 --ring 1 \
  --text-encoder-tp-size 2 \
  --diffusion-offload-config '{"mode":"layer","components":["dit","text_encoder"]}' \
  --enforce-eager --trust-remote-code --init-timeout 3600
```

## 2. 模型支持能力（测试条件设定依据）

- **任务**：`t2va`（文生视频+音频）、`fl2va`（首帧 / 首+尾帧图生视频+音频）、`ref2va`（参考图/音/视频生视频）。
- **时长**：4–15 s（`duration`），输出帧数对齐 `17k+5` 网格（5s→124、10s→243、15s→362 帧）。
- **画幅**：21:9 / 16:9 / 4:3 / 1:1 / 3:4 / 9:16；`t2va` 必须显式 `aspect_ratio`，`fl2va` 由输入图决定。
- **短边**：固定 768（`short_edge`），面积上限 768×1344。
- **步数**：`num_inference_steps`（CFG 蒸馏模型，低步数即可出片）。
- **GPU**：单卡或 TP2 双卡 + 层式 offload（33B BF16 DiT 单卡 64 GiB 需 offload）。

## 3. 测试条件（编号）

### 环境 E1 — 单卡（1×Mars GPU，层式 offload）

| # | case | 任务 | 时长 | 分辨率 | 画幅 | 步数 |
|---|---|---|---|---|---|---|
| C01 | 文生视频基线 | t2va | 5s | 832×480 | 16:9 | 6 |
| C02 | 文生视频短边768 | t2va | 5s | 1344×768 | 16:9 | 6 |
| C03 | 文生视频竖屏 | t2va | 5s | 768×1344 | 9:16 | 6 |
| C04 | 文生视频方形 | t2va | 5s | 960×960 | 1:1 | 6 |
| C05 | 文生视频10s | t2va | 10s | 832×480 | 16:9 | 6 |
| C06 | 文生视频15s | t2va | 15s | 832×480 | 16:9 | 6 |
| C07 | 首帧图生视频 | fl2va | 5s | 832×480 | 随图 | 6 |
| C08 | 首帧图生视频10s | fl2va | 10s | 832×480 | 随图 | 6 |
| C10 | 首+尾帧生成 | fl2va | 5s | 832×480 | 随图 | 6 |
| C11 | 首+尾帧10s | fl2va | 10s | 832×480 | 随图 | 6 |
| C12 | 首+尾帧15s | fl2va | 15s | 832×480 | 随图 | 6 |
| C13 | 文生视频20步 | t2va | 5s | 832×480 | 16:9 | 20 |

### 环境 E2 — 双卡（2×Mars GPU，TP2 + 层式 offload）

| # | case | 任务 | 时长 | 分辨率 | 步数 |
|---|---|---|---|---|---|
| C01d | 文生视频基线 | t2va | 5s | 832×480 | 6 |
| C04d | 文生视频方形 | t2va | 5s | 960×960 | 6 |
| C06d | 文生视频15s | t2va | 15s | 832×480 | 6 |
| C07d | 首帧图生视频 | fl2va | 5s | 832×480 | 6 |
| C10d | 首+尾帧生成 | fl2va | 5s | 832×480 | 6 |
| C12d | 首+尾帧15s | fl2va | 15s | 832×480 | 6 |

### 环境 E3 — 单卡 Ref2VA 分区（参考图/图+音生视频，`--task-type ref2va`）

| # | case | 任务 | 时长 | 分辨率 | 输入 | 步数 |
|---|---|---|---|---|---|---|
| C20 | 参考图生视频 | ref2va | 5s | 832×480 | 1 图 | 6 |
| C21 | 参考图生视频 | ref2va | 10s | 832×480 | 1 图 | 6 |
| C22 | 参考图生视频 | ref2va | 15s | 832×480 | 1 图 | 6 |
| C23 | 参考图+音频（口型同步） | ref2va | 5s | 832×480 | 1 图 + 3s 参考音频 | 6 |

## 4. 性能数据

耗时为服务端 `x-inference-time-s`（端到端，含 VAE 解码与 MP4 封装）；显存为 `x-peak-memory-mb`（每卡峰值）。
全部 case 输出均通过 H.264 视频 + AAC 立体声音频全量解码校验（verify=PASS）。

### E1 单卡

| case | 任务 | 时长 | 分辨率 | 步数 | 耗时(s) | 峰值显存(MiB) | 帧数 | 校验 |
|---|---|---|---|---|---|---|---|---|
| C01 | t2va | 5s | 832×480 | 6 | 49.4 | 18128 | 124 | PASS |
| C02 | t2va | 5s | 1344×768 | 6 | 177.5 | 22718 | 124 | PASS |
| C03 | t2va | 5s | 768×1344 | 6 | 177.3 | 22898 | 124 | PASS |
| C04 | t2va | 5s | 960×960 | 6 | 150.5 | 22072 | 124 | PASS |
| C05 | t2va | 10s | 832×480 | 6 | 121.4 | 20888 | 243 | PASS |
| C06 | t2va | 15s | 832×480 | 6 | 219.6 | 23818 | 362 | PASS |
| C07 | fl2va 首帧 | 5s | 832×480 | 6 | 53.1 | 18554 | 124 | PASS |
| C08 | fl2va 首帧 | 10s | 832×480 | 6 | 126.6 | 21644 | 243 | PASS |
| C10 | fl2va 首+尾 | 5s | 832×480 | 6 | 56.2 | 18688 | 124 | PASS |
| C11 | fl2va 首+尾 | 10s | 832×480 | 6 | 130.8 | 21786 | 243 | PASS |
| C12 | fl2va 首+尾 | 15s | 832×480 | 6 | 232.0 | 24650 | 362 | PASS |
| C13 | t2va 20步 | 5s | 832×480 | 20 | 141.9 | 18128 | 124 | PASS |

### E2 双卡 与 E1 对比（加速比 = 单卡耗时 / 双卡耗时）

| case | 单卡(s) | 双卡(s) | 加速 | 单卡显存 | 双卡显存/卡 |
|---|---|---|---|---|---|
| C01/C01d | 49.4 | 55.0 | 0.90× | 18128 | 15278 |
| C04/C04d | 150.5 | 101.5 | 1.48× | 22072 | 18452 |
| C06/C06d | 219.6 | 142.7 | 1.54× | 23818 | 19776 |
| C07/C07d | 53.1 | 43.6 | 1.22× | 18554 | 15844 |
| C10/C10d | 56.2 | 45.3 | 1.24× | 18688 | 15938 |
| C12/C12d | 232.0 | 149.5 | 1.55× | 24650 | 20734 |

### E3 单卡 Ref2VA（参考图 / 图+音）

| case | 任务 | 时长 | 输入 | 耗时(s) | 峰值显存(MiB) | 帧数 | 校验 |
|---|---|---|---|---|---|---|---|
| C20 | ref2va 图 | 5s | 1 图 | 57.6 | 18446 | 124 | PASS |
| C21 | ref2va 图 | 10s | 1 图 | 126.7 | 21536 | 243 | PASS |
| C22 | ref2va 图 | 15s | 1 图 | 226.5 | 24400 | 362 | PASS |
| C23 | ref2va 图+音 | 5s | 1 图 + 参考音频 | 58.6 | 18578 | 124 | PASS |

Ref2VA 与 FL2VA 同为单 DiT 层式 offload，耗时/显存随时长与 FL2VA 接近；参考音频不增加明显开销
（C23 58.6s vs C20 57.6s），口型同步路径正常。

### 规模效应（E1，固定 832×480/6 步）

| 维度 | 取值 → 耗时 |
|---|---|
| 时长 | 5s→49.4s，10s→121.4s，15s→219.6s（≈ 随帧数 124/243/362 近线性偏超线性） |
| 步数 | 6→49.4s，20→141.9s（≈ 2.9×，近线性） |
| 分辨率 | 832×480→49.4s，960×960→150.5s，1344×768→177.5s（≈ 随像素数） |
| 任务开销 | t2va 49.4s；+首帧图 53.1s（+关键帧 VAE 编码）；+首尾帧 56.2s（+第二关键帧编码） |

## 5. 结论

- **功能**：文生视频、首帧图生视频、首+尾帧生成视频三类能力在单卡与双卡下全部通过；Ref2VA
  分区（参考图、参考图+音频口型同步）在单卡下全部通过。输出均为 H.264 24FPS 视频 +
  32kHz 立体声音频，帧数严格对齐 17k+5 网格，全量解码无错误。
- **单卡**即可承载 FL2VA 分区（层式 offload，峰值 ≤24.7 GiB），是低时延首选。
- **双卡 TP2** 在重负载（15s、960×960）下加速 ~1.5×、图生视频 ~1.2×，且每卡显存更低；
  但在最轻负载（832×480/5s）下因 TP 通信 + offload 开销反而略慢（0.90×）。
- 步数/时长/分辨率均呈近线性规模效应，符合扩散模型预期。

## 6. 已知限制

- **Ref2VA 音频参考的 ffprobe 依赖**：`audio_reference` 路径在服务端调用 `ffprobe` 探测参考音频。
  真机 `/opt/hpcc/ffmpeg/bin/ffprobe` 依赖 `libxcb-shm/shape/xfixes`（镜像裁掉），服务端需把
  xcb-libs 目录加入 `LD_LIBRARY_PATH`，否则返回 500（`ffprobe ... exit 127`）。已在启动脚本处理。
- **音频参考传参**：base64 data-URL 过长不能直接作 `curl -F` argv（`Argument list too long`），
  复现脚本已改为写临时 JSON 文件 + `curl -F 'audio_reference=<file'`。
- 21:9 / 4:3 / 3:4 画幅未单独出 case（与 16:9/9:16/1:1 共用同一画布解析路径）。

## 7. 复现

复现脚本与用例见 `mars/tests/minimax_h3_video/`（`run_matrix.sh` / `cases_*.json`）；先按 §1 启动服务，再
`BENCH_MODE=<single|dual> BENCH_CASES="$(cat cases_x.json)" bash mars/tests/minimax_h3_video/run_matrix.sh`。

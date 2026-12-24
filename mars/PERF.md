# PERF —— 性能基准与优化台账

> 口径（§6A.15）：生成类负载（视频/音乐扩散管线）**无 SDK 自带算子库同口径可对照项**，
> 故按规范记录**对照口径 + 真实测得绝对值**（模型 / 输入规模 / 并发 / 卡数 / 精度 / SDK 版本 /
> 命令），不造假、不因缺基线卡流程。原始数据见 `benchmarks/raw/`（真机逐 case 响应头与用例日志）。

## 1. MiniMax-H3 视频生成（vllm_omni 0.35.0rc1 + vllm_omni_mars 0.35.0，SDK 3.10.2.6）

条件：832×480（除注明）、24 FPS、`flow_shift=12`、BF16、层式 offload；耗时为服务端
`x-inference-time-s`；显存为 `x-peak-memory-mb`（每卡峰值）。

### E1 单卡（1×Mars GPU）

| case | 任务 | 时长 | 分辨率 | 步数 | 耗时(s) | 峰值显存(MiB) | 帧数 |
|---|---|---|---|---|---|---|---|
| C01 | t2va | 5s | 832×480 | 6 | 49.4 | 18128 | 124 |
| C02 | t2va | 5s | 1344×768 | 6 | 177.5 | 22718 | 124 |
| C03 | t2va | 5s | 768×1344 | 6 | 177.3 | 22898 | 124 |
| C04 | t2va | 5s | 960×960 | 6 | 150.5 | 22072 | 124 |
| C05 | t2va | 10s | 832×480 | 6 | 121.4 | 20888 | 243 |
| C06 | t2va | 15s | 832×480 | 6 | 219.6 | 23818 | 362 |
| C07 | fl2va 首帧 | 5s | 832×480 | 6 | 53.1 | 18554 | 124 |
| C08 | fl2va 首帧 | 10s | 832×480 | 6 | 126.6 | 21644 | 243 |
| C10 | fl2va 首+尾 | 5s | 832×480 | 6 | 56.2 | 18688 | 124 |
| C11 | fl2va 首+尾 | 10s | 832×480 | 6 | 130.8 | 21786 | 243 |
| C12 | fl2va 首+尾 | 15s | 832×480 | 6 | 232.0 | 24650 | 362 |
| C13 | t2va 20步 | 5s | 832×480 | 20 | 141.9 | 18128 | 124 |

### E2 双卡 TP2（2×Mars GPU）对比 E1

| case | 单卡(s) | 双卡(s) | 加速 | 单卡显存 | 双卡显存/卡 |
|---|---|---|---|---|---|
| C01 | 49.4 | 55.0 | 0.90× | 18128 | 15278 |
| C04 | 150.5 | 101.5 | 1.48× | 22072 | 18452 |
| C06 | 219.6 | 142.7 | 1.54× | 23818 | 19776 |
| C07 | 53.1 | 43.6 | 1.22× | 18554 | 15844 |
| C10 | 56.2 | 45.3 | 1.24× | 18688 | 15938 |
| C12 | 232.0 | 149.5 | 1.55× | 24650 | 20734 |

规模效应（E1）：时长 5→15s = 49→220s；步数 6→20 = 49→142s；分辨率随像素数近线性。

### E3 单卡 Ref2VA

| case | 输入 | 时长 | 耗时(s) | 峰值显存(MiB) |
|---|---|---|---|---|
| C20 | 1 图 | 5s | 57.6 | 18446 |
| C21 | 1 图 | 10s | 126.7 | 21536 |
| C22 | 1 图 | 15s | 226.5 | 24400 |
| C23 | 1 图 + 参考音频 | 5s | 58.6 | 18578 |

## 2. MiniMax-Music3 音乐生成（双卡：stage0→GPU0、stage1→GPU1）

条件：`max_new_tokens` 帧预算（25 帧/秒）、BF16、`minimax_music3_2gpu.yaml`。

| case | 输入 | 时长 | 墙钟(s) | 输出 |
|---|---|---|---|---|
| M1/M2 | 中/英文歌词+caption | 8s | 12.99 / 10.87 | wav 32kHz 立体声 |
| M3 | 中文 | 20s | 27.26 | wav |
| M4 | 英文（流式 SSE） | 8s | 10.95（TTFA 10.93） | 重建 wav 有效 |
| M5 | 并发 ×2 | 8s | 10.88 / 16.30 | 双有效 |
| M10 | mp3 | 8s | 11.10 | mp3 32kHz 立体声 |

显存峰值：stage-0 54.7 GiB（gmu 0.85）/ stage-1 13.9 GiB（gmu 0.6）。

## 3. 平台特性优化台账

| 优化项 | 依托平台特性 | 优化前 | 优化后 | 收益 | 回退条件 | 技能/提交 |
|---|---|---|---|---|---|---|
| MiniMax-H3 双卡 USP a2a | HCCL（torch.distributed nccl 映射） | copy_engine 直调 CUDA 运行时 API 崩溃 | `--ulysses-a2a-backend nccl` | 双卡 USP 可用 | 单卡层式 offload 即回退 | `mars-hpcc-vllm-omni` / AGENTS §5 |
| TTS/Music3 多 stage eager | 编译器口径（MTP graph capture 缺口规避） | compile 模式 MRv2 MTP capture 失败 / eager 缺 frame | per-stage `enforce_eager`（TTS 请求仍 500=栈缺口；Music3 双卡全通） | Music3 可服务 | 上游修复 MTP 后回 compile | AGENTS §5 / `docs/KNOWN-ISSUES.md` |
| Music3 stage 显存标定 | 部署 YAML gmu 重标定 | 单卡默认 YAML stage-1 静默卡死 | `minimax_music3_2gpu.yaml`（0.85/0.6） | 服务可起、生成通过 | 140 GB 级卡可用默认 YAML | `docs/KNOWN-ISSUES.md` |
| 双卡 TP2 重负载加速 | TP2 + 层式 offload（HBM 分片） | 单卡 15s/960² 慢 | 双卡 1.48–1.55× | 重负载墙钟下降 | 轻负载 0.90× 回退单卡 | `mars/models/minimax-h3/TEST_REPORT.md` |

**基线不是上限**：以上为当前口径实测；后续可评估方向 = 去 offload 常驻（需更大显存）、
步数蒸馏（FastH3/Turbo LoRA，权重未获取）、量化注意力（本平台硬件门控）。判断依据与
回退条件已列于上表与报告。

## 4. 原始数据索引

- `benchmarks/raw/h3_headers/`：H3 矩阵逐 case 服务端响应头（`x-inference-time-s` /
  `x-peak-memory-mb` / `x-stage-durations`）。
- `benchmarks/raw/matrix_rerun.log` / `matrix_dual.log`：H3 单卡重跑与双卡用例 JSON 行。
- `benchmarks/raw/music_cases.log` / `music_cases2.log`：Music3 用例 JSON 行（含 ffprobe 校验）。
- 复跑方式：`mars/tests/minimax_h3_video/run_matrix.sh`、`mars/tests/minimax_music/music_cases.py`。

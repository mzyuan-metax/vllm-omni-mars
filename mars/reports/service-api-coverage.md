# 服务 API 接口覆盖清单（vllm-omni-mars / MiniMax-H3 视频生成）

覆盖率 = 支持 / (支持 + 不支持) = **10/18 ≈ 56%**；支持项真机用例 **22/22 全部通过**
（文生/首帧/首+尾帧/参考图/图+音 × 5/10/15s × 多分辨率 × 单卡/双卡）。
详细矩阵与性能数据见 [../models/minimax-h3/TEST_REPORT.md](../models/minimax-h3/TEST_REPORT.md)，
复现见 [../tests/minimax_h3_video/run_matrix.sh](../tests/minimax_h3_video/run_matrix.sh)。

## 支持（10，均真机验证）

| # | 项 | 说明 | 验证方式 |
|---|---|---|---|
| 1 | `POST /v1/videos/sync` task=t2va | 文生视频 + 同步音频 | 真机 5/10/15s 通过 |
| 2 | `POST /v1/videos/sync` task=fl2va 首帧 | 图生视频 | 真机 5/10s 通过 |
| 3 | `POST /v1/videos/sync` task=fl2va 首+尾帧 | 前后帧插帧（`frame_indices=[0,-1]`） | 真机 5/10/15s 通过 |
| 4 | `POST /v1/videos/sync` task=ref2va 参考图 | 参考图生视频 | 真机 5/10/15s 通过 |
| 5 | `POST /v1/videos/sync` task=ref2va 图+音 | 口型同步（`audio_reference`） | 真机 5s 通过 |
| 6 | 时长 4–15s（`duration`） | 输出帧对齐 17k+5 网格 | 实测 5/10/15s |
| 7 | 画幅 16:9 / 9:16 / 1:1（`aspect_ratio`） | 画布解析 | 实测 |
| 8 | `num_inference_steps` | 去噪步数 | 实测 6/20 |
| 9 | `GET /v1/models`、`GET /health` | 服务就绪探测 | 实测 |
| 10 | 单卡 / 双卡 TP2 部署 | `--num-gpus` / `--tensor-parallel-size` | 实测 |

## 不支持 / 未覆盖（8，含原因）

| # | 项 | 原因 |
|---|---|---|
| 1 | ref2va 参考视频 / 混合参考 | 未验证（无参考视频素材，转码路径未测） |
| 2 | 仅音频参考 | 模型约束（音频必须与图/视频配对） |
| 3 | FastH3 / Turbo LoRA 加速 | 可选加速权重未获取 |
| 4 | ControlNet | 未验证 |
| 5 | 21:9 / 4:3 / 3:4 画幅 | 未单独出 case（与 16:9/9:16/1:1 共用同一画布解析路径） |
| 6 | 异步 `POST /v1/videos` 作业接口 | 未测（同步端点覆盖同一管线） |
| 7 | NVFP4 / FP8 量化 | 硬件门控（本平台无对应硬件） |
| 8 | SAGE / skip-softmax 量化注意力 | 硬件门控（Blackwell-only） |

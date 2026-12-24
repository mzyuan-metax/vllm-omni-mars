# MiniMax-Music3 部署与功能测试报告

## 1. 运行环境

- Mars GPU ×2（stage-0 AR talker → device 0，stage-1 acoustic decoder → device 1），HTHPCC SDK 3.10.2.6。
- 栈：vllm_omni 0.35.0rc1 + vllm_omni_mars 0.35.0 + vllm_mars 0.35.0（独立 venv，时代匹配）。
- 模型：MiniMax-Music3（`MiniMaxMusic3ForConditionalGeneration`，`minimax_music3` 管线：
  stage-0 AR talker（language_model ≈16G）→ stage-1 acoustic decoder + flowmatching VAE（≈20G））。
- 服务契约：`POST /v1/audio/speech`（OpenAI speech + 扩展）：`instructions`（风格描述）与
  `input`（歌词）必填；不支持 `task_type` / `language`；固定采样（部分 extra_params 拒绝）；
  `max_new_tokens` = 音频帧预算（25 帧/秒，200 帧 = 8s，上限 9000 帧）。

## 2. 启动命令

```bash
source <omni035-venv 环境>
export CUDA_VISIBLE_DEVICES=0,1
vllm-omni serve <MODEL_ROOT>/MiniMax-Music3 --omni --port 8000 \
  --trust-remote-code --init-timeout 3600 --stage-init-timeout 1800 \
  --deploy-config minimax_music3_2gpu.yaml
```

**关键**：默认单卡 YAML（`minimax_music3.yaml`）按 140 GB 卡标定，stage-1
`gpu_memory_utilization: 0.2` 在 64 GiB 卡上仅 ≈12.8 GiB，容不下 ≈19.6 GiB 的 acoustic 权重 →
stage-1 初始化静默卡死、300s stage_init_timeout 失败。64 GiB 卡必须用双卡 YAML
（`minimax_music3_2gpu.yaml`，0.85/0.6）或自行上调 stage-1 gmu。

## 3. 测试条件与案例（11 例）

判据：正向 = 200 + ffprobe 音频轨（编码/采样率/声道/时长）+ 全量解码 rc=0 + volumedetect 非静音；
负向 = 400 且错误信息为适配器契约文案。

| # | 案例 | 请求要点 | 结果 |
|---|---|---|---|
| M1 | 中文歌词+中文 caption | 200 帧（8s）、wav | ✅ 200，12.99s，7.999s 立体声 32kHz，mean -17.6 dB，解码 OK |
| M2 | 英文歌词+英文 caption | 200 帧、wav | ✅ 200，10.87s，7.999s，-19.1 dB |
| M3 | 时长扩展 | 500 帧（20s）、wav | ✅ 200，27.26s，20.016s（时长随帧预算精确扩展），-17.1 dB |
| M4 | 流式 `stream=true` | 200 帧 | ✅ 200，TTFA 10.93s；SSE `speech.audio.delta` base64 分块 → 重建 wav 7.999s，-21.6 dB；`speech.audio.done` 带 duration/usage |
| M5 | 并发 ×2 | 同 M1 | ✅ 双 200（10.88s / 16.3s），均有效 |
| M6 | `task_type=Base` | — | ✅ 400「does not support 'task_type'」 |
| M7 | 空歌词 | `input=""` | ✅ 400「requires non-empty 'input' carrying the lyrics」 |
| M8 | 缺 `instructions` | — | ✅ 400「requires 'instructions' describing the music」 |
| M9 | `language=zh` | — | ✅ 400「has no language tag; the language follows the lyrics」 |
| M10 | `response_format=mp3` | 200 帧 | ✅ 200，mp3 32kHz 立体声 8.064s，-22.4 dB |

**11/11 符合预期**（7 正向生成 + 4 负向校验）。

## 4. 性能与资源

| 指标 | 值 |
|---|---|
| 8s 歌曲墙钟 | 10.9–13.0s（单请求） |
| 20s 歌曲墙钟 | 27.3s |
| 并发 2 | 10.9s / 16.3s（第二请求排队） |
| 流式首块（TTFA） | ≈10.9s（8s 歌 = 单个 200 帧窗口，块在窗口末到达；长歌按 8s 窗口逐块交付） |
| 显存峰值 | stage-0 54.7 GiB（gmu 0.85）/ stage-1 13.9 GiB（gmu 0.6） |

## 5. 结论

- **Mars 双卡布局可部署**，`/v1/audio/speech` 契约（正向生成 + 负向校验）与适配器完全一致；
  中/英文歌词、8s/20s 时长、wav/mp3 格式、流式、并发均验证通过。
- 单卡默认 YAML 在 64 GiB 卡不可用（stage-1 gmu 容不下权重）→ 必须 `--deploy-config
  minimax_music3_2gpu.yaml`（或上调 stage-1 gmu）。
- 流式为 SSE（`speech.audio.delta` base64 分块，25 fps / 8s 窗口），**非裸字节流**；
  客户端需解析 SSE 并拼接 base64。

## 6. 已知限制

- 不支持 `task_type` / `language` 参数（适配器显式拒绝）；固定采样，部分 extra_params 被拒。
- `input`（歌词）必填非空 → 纯器乐（无歌词）生成在本 API 契约下未覆盖。
- 复现脚本：`mars/tests/minimax_h3_video/` 同目录约定外的本模型用例见真机
  `~/h3-video-test/music_cases.py`（已随本报告归档约定收录于仓库 `mars/tests/minimax_music/`）。

# MiniMax-H3 视频生成功能与双卡性能测试

## 1. 结论

在 Mars GPU 上，基于 vllm-omni-mars 插件与 FL2VA 分区服务，三项视频生成能力均通过真机端到端验证：

- 文生视频（T2VA）：通过
- 图生视频（FL2VA 首帧）：通过
- 前后帧生成视频（FL2VA 首帧 + 尾帧，`frame_indices=[0,-1]`）：通过

双卡（TP2 + 层式 offload）相对单卡（层式 offload）在 6 步去噪、832×480、4 秒、24 FPS 的配置下：
去噪阶段平均加速约 1.15×，端到端加速约 1.06–1.14×；两卡显存占用约 17.4 GiB/卡，
低于单卡约 14.5 GiB 的 1.2×，通信开销抵消了部分 TP 收益。当前规模下推荐单卡层式 offload；
双卡适用于单卡显存不足或更大分辨率/更长时长场景。

## 2. 测试栈与环境

| 项 | 值 |
|---|---|
| 硬件 | 2 × Mars GPU（64 GiB HBM2e / 卡），HPCC SDK 3.10.2.6 |
| 运行时 | torch 2.13.0+mars3.10.2.6、vllm 0.35.0+empty、vllm_mars 0.35.0+g17de166 |
| 插件栈 | vllm_omni 0.35.0rc1、vllm_omni_mars 0.35.0+g987d06c、hcoplib 0.4.17+gd534fe3 |
| 模型 | MiniMax-H3（FL2VA 分区，BF16，135 GiB），`--task-type fl2va` |
| 服务 | `vllm-omni serve /mnt/data1/models/MiniMax-H3 --omni --port 8000` |
| 接口 | `POST /v1/videos/sync`（multipart/form-data，返回 MP4 字节） |

### 启动配置

单卡：

```bash
source <env-for-omni035-venv>
export CUDA_VISIBLE_DEVICES=0
export VLLM_WORKER_MULTIPROC_METHOD=spawn
export VLLM_OMNI_VIDEO_SYNC_TIMEOUT=7200
vllm-omni serve <MODEL_ROOT> --omni --port 8000 \
  --task-type fl2va --num-gpus 1 \
  --diffusion-offload-config '{"mode":"layer","components":["dit","text_encoder"]}' \
  --enforce-eager --trust-remote-code --init-timeout 3600
```

双卡：

```bash
export CUDA_VISIBLE_DEVICES=0,1
vllm-omni serve <MODEL_ROOT> --omni --port 8000 \
  --task-type fl2va --num-gpus 2 \
  --tensor-parallel-size 2 --usp 1 --ring 1 --text-encoder-tp-size 2 \
  --diffusion-offload-config '{"mode":"layer","components":["dit","text_encoder"]}' \
  --enforce-eager --trust-remote-code --init-timeout 3600
```

初始化耗时：单卡 91.24s，双卡 82.43s。

## 3. 统一请求参数

| 参数 | 值 |
|---|---|
| `width` / `height` / `aspect_ratio` | 832×480 / 16:9 |
| `fps` / `num_inference_steps` | 24 / 6 |
| `flow_shift` / `audio_flow_shift` | 12 / 3 |
| `duration` | 4.0（模型要求 4–15s） |
| `seed` | 1101（T2VA）、2101（首帧）、2102（首+尾帧） |
| `extra_params.task` | `t2va` / `fl2va` |

参数约束：`t2va` 必须显式传 `aspect_ratio`；`duration` 不在 [4,15] 时返回 400。

## 4. 功能与性能结果

端到端耗时取服务端响应头 `x-inference-time-s`（与客户端 `curl` 实测一致），去噪耗时取服务端进度条 6/6 步总时间。

| 用例 | 输入 | 单卡端到端 | 双卡端到端 | 端到端加速 | 单卡去噪 | 双卡去噪 | 去噪加速 |
|---|---|---:|---:|---:|---:|---:|---:|
| T2VA | prompt | 51.305s | 50.711s | 1.01× | 34s（6.34s/步） | 31s（5.25s/步） | 1.10× |
| FL2VA 首帧 | `input_reference=@first.png` | 44.738s | 39.171s | 1.14× | 35s（5.90s/步） | 29s（4.99s/步） | 1.21× |
| FL2VA 首+尾帧 | `input_references=@first.png` + `@last.png`，`frame_indices=[0,-1]` | 47.397s | 41.233s | 1.15× | 38s（6.33s/步） | 31s（5.28s/步） | 1.23× |

| 指标 | 单卡 | 双卡 |
|---|---:|---:|
| 稳定显存（每卡） | ~14.5 GiB | ~17.4 GiB |
| 输出 MP4 | 1,232,779 / 967,157 / 527,001 B | 1,335,542 / 977,452 / 542,329 B |

输出校验（单卡、双卡全部一致）：

- 视频轨：H.264，832×480，24 FPS，107 帧，4.458s
- 音频轨：AAC，32 kHz，立体声，4.450s
- `ffmpeg -map 0:v:0 -map 0:a:0 -f null -` 全量解码 rc=0
- `volumedetect` 音频非静音：T2VA 约 -35 dB、首帧约 -41 dB、首+尾帧约 -22 dB
- 抽帧目视：T2VA 为三只猫在卧室演奏画面；首帧用例以蓝色参考帧为起点；首+尾帧用例首帧蓝色、尾帧橙色，确认双关键帧约束生效

## 5. 异常与边界

- 单次请求参数校验阶段的两条 400（duration=1.0、t2va 缺 aspect_ratio）属预期输入校验，非运行错误。
- 正式六次请求（单卡 3 + 双卡 3）均 200 OK；服务日志无 OOM、ATU trap、集合通信超时或业务异常。
- 启动阶段 `torchcodec` 导入告警与 Qwen3-TTS docstring 告警来自同栈其他组件探测，不影响 H3 视频生成。
- `ffmpeg/ffprobe` 在部分环境需 `libxcb-shm.so.0 / libxcb-shape.so.0 / libxcb-xfixes.so.0`，参见 `tests/minimax_h3/install_system_deps.sh`。
- 测试完毕按 PID 精确终止服务进程，`ht-smi` Process 段确认测试进程清零。

## 6. 复现

脚本位于 `mars/tests/minimax_h3_video/`：

```bash
# 启动单卡或双卡服务（按上文命令），然后：
bash mars/tests/minimax_h3_video/run_bench.sh /tmp/h3_bench_single
# 切换双卡服务后：
bash mars/tests/minimax_h3_video/run_bench.sh /tmp/h3_bench_2gpu
```

`run_bench.sh` 顺序执行 T2VA、首帧、首+尾帧三项请求，记录服务端 `x-inference-time-s`，
并用 `ffprobe` 校验视频/音频轨；复现脚本内参数与本报告第 3 节完全一致。

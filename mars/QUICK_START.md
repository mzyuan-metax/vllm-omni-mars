# QUICK_START —— 编译 / 验证 / 运行详细步骤

> 根目录 README 的「编译 / 验证 / 运行」三节只保留可复制代码块；本文件收录完整步骤、
> 多卡参数与排错。环境口径见 `ENV.md`，踩坑与规避见根 `AGENTS.md` §5 与 `docs/KNOWN-ISSUES.md`。

## 1. 编译（插件 wheel）

插件为纯 Python，无需设备端编译；但 **host 侧 vllm-mars 需时代匹配构建**（cu-bridge 链，
见 `mars-hpcc-vllm` 技能）。插件打包：

```bash
cd vllm-omni-mars
python -m build --wheel        # 或 python setup.py bdist_wheel
# 产物：dist/vllm_omni_mars-<版本>+g<sha>.hpcc<SDK>.torch<ver>-py3-none-any.whl
```

离线真机安装（wheelhouse 感知）：

```bash
bash mars/scripts/install_deps.sh            # 联网
WHEELHOUSE=/path/to/wheels bash mars/scripts/install_deps.sh   # 离线
pip install --no-index --find-links "$WHEELHOUSE" mars/requirements.txt
pip install --no-index --find-links "$WHEELHOUSE" dist/vllm_omni_mars-*.whl
```

## 2. 验证

### 2.1 探针（插件注册 + 补丁挂载）

```bash
python -c "from importlib.metadata import entry_points; \
print(entry_points(group='vllm_omni.platform_plugins'))"
# 期望包含 mars；服务启动日志应出现 "mars: patched ..." 行
```

### 2.2 MiniMax-H3 视频生成矩阵

```bash
# 单卡（层式 offload）
CUDA_VISIBLE_DEVICES=0 vllm-omni serve <MODEL_ROOT>/MiniMax-H3 --omni --port 8000 \
  --task-type fl2va --num-gpus 1 \
  --diffusion-offload-config '{"mode":"layer","components":["dit","text_encoder"]}' \
  --enforce-eager --trust-remote-code --init-timeout 3600
# 双卡（TP2 + 层式 offload）
CUDA_VISIBLE_DEVICES=0,1 vllm-omni serve <MODEL_ROOT>/MiniMax-H3 --omni --port 8000 \
  --task-type fl2va --num-gpus 2 --tensor-parallel-size 2 --usp 1 --ring 1 \
  --text-encoder-tp-size 2 \
  --diffusion-offload-config '{"mode":"layer","components":["dit","text_encoder"]}' \
  --enforce-eager --trust-remote-code --init-timeout 3600
# Ref2VA 分区
CUDA_VISIBLE_DEVICES=0 vllm-omni serve <MODEL_ROOT>/MiniMax-H3 --omni --port 8000 \
  --task-type ref2va --num-gpus 1 \
  --diffusion-offload-config '{"mode":"layer","components":["dit","text_encoder"]}' \
  --enforce-eager --trust-remote-code --init-timeout 3600
```

跑矩阵（服务就绪后）：

```bash
BENCH_MODE=single BENCH_CASES="$(cat mars/tests/minimax_h3_video/cases_single.json)" \
  bash mars/tests/minimax_h3_video/run_matrix.sh
BENCH_MODE=dual   BENCH_CASES="$(cat mars/tests/minimax_h3_video/cases_dual.json)" \
  bash mars/tests/minimax_h3_video/run_matrix.sh
BENCH_MODE=ref2va BENCH_CASES="$(cat mars/tests/minimax_h3_video/cases_ref2va.json)" \
  bash mars/tests/minimax_h3_video/run_matrix.sh
```

### 2.3 MiniMax-Music3 音乐生成

```bash
CUDA_VISIBLE_DEVICES=0,1 vllm-omni serve <MODEL_ROOT>/MiniMax-Music3 --omni --port 8000 \
  --trust-remote-code --init-timeout 3600 --stage-init-timeout 1800 \
  --deploy-config minimax_music3_2gpu.yaml
python mars/tests/minimax_music/music_cases.py     # 11 例（正向+负向）
```

## 3. 运行（Demo）

```bash
# 文生视频（MiniMax-H3）
curl -X POST http://127.0.0.1:8000/v1/videos/sync \
  -F 'prompt=At night, three cats march into a bedroom playing tiny brass instruments.' \
  -F width=832 -F height=480 -F aspect_ratio=16:9 -F fps=24 \
  -F 'extra_params={"task":"t2va","duration":5.0,"audio_flow_shift":3.0}' -o out.mp4
# 首帧图生视频
curl -X POST http://127.0.0.1:8000/v1/videos/sync \
  -F 'prompt=A glowing orange sun rises over a calm blue sea.' \
  -F 'extra_params={"task":"fl2va","duration":5.0,"audio_flow_shift":3.0}' \
  -F "input_reference=@first.png;type=image/png" -o out.mp4
# 音乐生成（MiniMax-Music3）
curl -X POST http://127.0.0.1:8000/v1/audio/speech \
  -H 'Content-Type: application/json' \
  -d '{"model":"<MODEL_ROOT>/MiniMax-Music3","input":"歌词...","instructions":"温柔的中文流行歌曲，女声","response_format":"wav","max_new_tokens":200}' -o out.wav
```

Demo 案例文件夹见 `mars/samples/`（一案例一文件夹：入口 + 数据 + 结果 + README）。

## 4. 排错要点

- `ffprobe` 缺 `libxcb-shm/shape/xfixes` → `LD_LIBRARY_PATH` 追加 xcb-libs 目录（见 ENV.md）。
- Music3 单卡默认 YAML 在 64 GiB 卡不可用（stage-1 gmu 容不下权重）→ 必须
  `--deploy-config minimax_music3_2gpu.yaml`。
- Music3 流式为 SSE（`speech.audio.delta` base64 分块），客户端需解析拼接。
- MiniMax-H3 双卡 `--usp 2` 默认 copy_engine a2a 崩溃 → `--ulysses-a2a-backend nccl`。
- GPU 队列创建超时（`htkwCreateQueueBlock ... timeout`）多为同卡争用 → 等空闲或换卡。

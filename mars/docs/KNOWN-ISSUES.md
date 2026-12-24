# KNOWN-ISSUES —— 已知问题与规避

| 现象 | 根因 | 规避 | 影响版本 | 上游缺陷 | 状态 |
|---|---|---|---|---|---|
| Music3 单卡启动 stage-1 静默卡死、stage_init_timeout | 默认 `minimax_music3.yaml` gmu 按 140 GB 卡标定（stage-1 0.2 ≈12.8 GiB < ≈19.6 GiB 权重） | `--deploy-config minimax_music3_2gpu.yaml`（0.85/0.6）或上调 stage-1 gmu | 0.35.0rc1 | 否（标定问题） | 已规避 |
| Music3 流式客户端收不到裸 wav | 流式为 SSE（`speech.audio.delta` base64 分块，25fps/8s 窗口） | 客户端解析 SSE 拼接 base64 | 0.35.0rc1 | 否（契约） | 已记录 |
| Qwen3-TTS 启动 stage-0 退出 / 请求 500 | compile 模式 MRv2 MTP graph capture 失败；eager 模式缺 Talker-MTP frame（栈缺口） | per-stage `enforce_eager` 可起服务但请求仍 500；待 Mars 侧补 eager frame 或上游修复 | 0.35.0rc1 | 待查 | 待深挖 |
| `ffprobe` exit 127（音频参考路径 500） | 镜像裁掉 libxcb-shm/shape/xfixes | `LD_LIBRARY_PATH` 追加 xcb-libs 目录 | 全版本 | 否（镜像） | 已规避 |
| `audio_reference` curl `Argument list too long` | base64 data-URL 超 argv 上限 | 写临时 JSON + `curl -F 'audio_reference=<file'` | 全版本 | 否 | 已规避 |
| MiniMax-H3 `--usp 2` 双卡崩溃 | copy_engine a2a 直调 CUDA 运行时 API | `--ulysses-a2a-backend nccl` | 0.32/0.34/0.35 | 待查 | 已规避 |
| MiniMaxH3ImagePipeline LoRA 直载拒绝 diffusers 命名 | 0.35.0rc1 不支持 `.default.` 中缀命名 | 去中缀转 PEFT 目录后 `--lora-path` | 0.35.0rc1 | 否（上游限制） | 已规避 |
| `htkwCreateQueueBlock ioctl timeout` | 同卡争用/外部负载时队列创建超时 | 等 GPU 空闲或换卡；勿抢卡 | 全版本 | 否（环境） | 已记录 |
| SD1.5 diffusers 适配器加载失败 | 适配器把根目录当单文件检查点 / eager 不支持 | 当前栈不可部署；替代 DiffSynth-Studio-mars | 0.35.0rc1 | 待查 | 待深挖 |
| Wan2.1 原始布局未解析到管线 | 无 `model_index.json`（`_class_name=WanModel`），注册表要求 diffusers 布局 | 转 diffusers 布局或替代栈 | 0.35.0rc1 | 否（布局） | 已记录 |

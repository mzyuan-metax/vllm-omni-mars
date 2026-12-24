# mars/PROMPT.md —— vllm-omni-mars 安装与验证完整提示词

> 供 AI agent 或人工按序执行；每步报告结果、失败即止。约束与踩坑见仓库 AGENTS.md。

在 Mars HTHPCC 真机环境安装并验证 vllm-omni-mars，按序执行：

1. **检测运行环境**
   - `ht-smi` 确认 Mars GPU 在位且空闲（Process 段无遗留进程）；
   - 确认 HTHPCC SDK 在位（`/opt/hpcc`）、`nvcc/cucc` 编译链可用（若需编译 host）。

2. **获取源码 / wheel**
   - `git clone https://github.com/mzyuan-metax/vllm-omni-mars.git`（选对应版本分支），或取 Release wheel。

3. **准备配套 host（独立 venv，时代一致是硬约束）**
   - 安装与插件版本线一致的 `vllm-mars` + `vllm` + `vllm-omni`（omni 必须配时代一致 host）；
   - 安装算子底座 `hcoplib`。

4. **安装插件**
   - `pip install -e .` 或 `pip install vllm_omni_mars-*.whl`（纯 Python，无需编译）；
   - 离线环境用 `mars/scripts/install_deps.sh`（`--no-index --find-links <wheelhouse>`）。

5. **验证插件注册**
   - `python -c "from importlib.metadata import entry_points; print(entry_points(group='vllm_omni.platform_plugins'))"`
     应包含 `mars`；
   - 导入探针（平台插件 + 补丁挂载日志出现 `mars: patched ...`）。

6. **运行 Demo 并验证**
   - 启动服务：`vllm-omni serve <MODEL_ROOT> --omni --task-type fl2va --num-gpus 1
     --diffusion-offload-config '{"mode":"layer","components":["dit","text_encoder"]}' --enforce-eager`；
   - 等 `Application startup complete`，`GET /health` 通过；
   - 跑视频生成矩阵：`bash mars/tests/minimax_h3_video/run_matrix.sh`（或单条 curl `/v1/videos/sync`）；
   - 校验输出 MP4 同时含 H.264 视频轨与 AAC 立体声音频轨（ffprobe + 全量解码）。

## 约束

- 不在同一卡上抢跑：GPU 有外部负载时排队等待；
- 测试结束按 PID 精确释放 GPU（禁止 `pkill -f` 模式匹配）；
- 推送前跑 `mars-hpcc-github` 的 audit 门禁（禁串/CI/运维信息/GPU 型号/SDK 版本）。

# Qwen3-TTS-12Hz-1.7B-VoiceDesign 部署排查报告

## 1. 运行环境

- Mars GPU ×1（单卡 64 GiB），HTHPCC SDK 3.10.2.6。
- 栈：vllm_omni 0.35.0rc1 + vllm_omni_mars 0.35.0 + vllm_mars 0.35.0（omni035-venv）。
- 模型：`Qwen3-TTS-12Hz-1.7B-VoiceDesign`（`Qwen3TTSForConditionalGeneration`，注册表命中
  `qwen3_tts_talker`），4.3 GiB。

## 2. 启动命令

```bash
vllm-omni serve <MODEL_ROOT>/Qwen3-TTS-12Hz-1.7B-VoiceDesign --omni --port 8000 \
  --trust-remote-code --init-timeout 1800 \
  --stage-overrides '{"0":{"enforce_eager":true},"1":{"enforce_eager":true}}'
```

（不带 `--stage-overrides` 而用全局 `--enforce-eager` 会报 stage 旗标跨 stage 作用域错误：
`Pipeline 'qwen3_tts' has stage-specific flags targeting multiple stages`。）

## 3. 测试条件与案例

| # | 案例 | 配置 | 结果 |
|---|---|---|---|
| T1 | 启动（compile 模式） | 默认 | ❌ stage-0 退出：`MRv2 mtp graph capture failed: Constraints - You marked L['residual'].size()[0] as dynamic ...` |
| T2 | 启动（全局 `--enforce-eager`） | — | ❌ stage 旗标作用域错误（见上） |
| T3 | 启动（per-stage eager，T1 旗标修正） | `--stage-overrides` | ✅ 服务就绪（`Application startup complete`） |
| T4 | `/v1/audio/speech` VoiceDesign 请求 | `openai_speech_client.py --task-type VoiceDesign --instructions ...` | ❌ 500：stage-0 `RuntimeError: Eager Talker-MTP frame missing for request ...`，replica 被驱逐 |

## 4. 结论

- 注册表支持该模型，但 **Mars 0.35 栈上不可部署**：Talker 的 MTP（multi-token prediction）路径
  在 compile 模式下图捕获失败（MRv2 动态形状约束），在 eager 模式下缺少 Talker-MTP frame；
  二者互为死路，且无 MTP 禁用开关（`mtp_sample_steps = num_code_groups - 1` 为模型内禀）。
- 归属：栈缺口（Mars 侧 MRv2/MTP 适配），非模型权重或配置问题；上游修复或 Mars 侧补
  eager Talker-MTP frame 后可复测。
- 客户端用例脚本：`tests/qwen3_tts/openai_speech_client.py`（VoiceDesign/CustomVoice/Base 三任务）。

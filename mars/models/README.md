# 真机模型部署覆盖索引（vllm-omni / Mars GPU）

> 盘点真机模型库（25 个目录）在 vllm-omni（Mars 适配栈）上的可部署性。判定依据：
> vllm-omni 扩散/omni 注册表（`vllm_omni/diffusion/registry.py`、`model_executor/models/registry.py`）
> + 真机启动/生成实证。栈：vllm_omni 0.35.0rc1 + vllm_omni_mars 0.35.0（HTHPCC SDK 3.10.2.6，见 AGENTS.md）。

## 覆盖矩阵

| 模型目录 | 族 / 类 | 大小 | vllm-omni 注册表 | Mars 真机 | 结论 / 案例 |
|---|---|---|---|---|---|
| MiniMax-H3 | MiniMaxH3ModularPipeline（视频+音频） | 269G | ✓ | ✅ 本次验证 22/22 | [minimax-h3/](minimax-h3/TEST_REPORT.md) |
| MiniMax-H3-Image | MiniMaxH3ImagePipeline | 191G | ✓ | ✅ 既往验证（t2i/编辑，单+双卡） | — |
| MiniMax-H3-Image-Songyu-LoRA | LoRA 权重（H3-Image） | 891M | ✓（LoRA） | ✅ 既往验证（`--lora-path`） | — |
| MiniMax-H3-Image-Songyu-LoRA-PEFT | PEFT LoRA（H3-Image） | 296M | ✓（LoRA） | ✅ 既往验证（`--lora-path`） | — |
| Qwen-Image-2.1 | QwenImage21Pipeline | 31G | ✓ | ✅ 既往验证（单+双卡 t2i） | — |
| MiniMax-Music3 | MiniMaxMusic3ForConditionalGeneration（minimax_music3：AR talker → acoustic decoder） | ~54G | ✓ | ✅ 本次验证 11/11 例（双卡） | [minimax-music/](minimax-music/TEST_REPORT.md) |
| Qwen3-TTS-12Hz-1.7B-VoiceDesign | Qwen3TTSForConditionalGeneration | 4.3G | ✓ | ❌ 部署失败（MRv2 MTP） | [qwen3-tts/](qwen3-tts/TEST_REPORT.md) |
| stable-diffusion-v1-5 | StableDiffusionPipeline | 4.0G | ✗（仅 SD3/SDXL） | ❌ 适配器路径失败 | [stable-diffusion-v1-5/](stable-diffusion-v1-5/TEST_REPORT.md) |
| Wan2.1-T2V-1.3B | WanModel（原始 Wan 布局） | 17G | ✗（布局不匹配） | ❌ 未解析到管线 | [wan2.1-t2v/](wan2.1-t2v/TEST_REPORT.md) |

### 非 vllm-omni 范畴（LLM / 多模态 LLM / GGUF → 其他 Mars 栈）

| 模型目录 | 类 | 归属栈 |
|---|---|---|
| DeepSeek-V4-Flash-0731-W8A8 | DeepseekV4ForCausalLM | vllm-mars / sglang-mars |
| Meta-Llama-3-70B | LlamaForCausalLM | vllm-mars / sglang-mars |
| Qwen3-0.6B / Qwen3-8B / Qwen3-32B / Qwen3-32B.w8a8 | Qwen3ForCausalLM | vllm-mars / sglang-mars |
| Qwen3-235B-A22B-AWQ / Qwen3-235B-A22B-W8A8 / Qwen3-30B-A3B-AWQ | Qwen3MoeForCausalLM | vllm-mars / sglang-mars |
| Qwen3.5-0.8B / Qwen3.5-4B / Qwen3.8-27B | Qwen3_5ForConditionalGeneration | vllm-mars（多模态 LLM） |
| Qwen3.5-122B-A10B | Qwen3_5MoeForConditionalGeneration | vllm-mars（多模态 LLM） |
| Qwen4-35B-A3B | Qwen4MoeForConditionalGeneration | vllm-mars（多模态 LLM） |
| Qwen3.5-2B-GGUF / Qwen4-35B-A3B-GGUF | GGUF | llama.cpp-mars / ollama-mars |

## 汇总

- **可部署且已验证**：6 个模型目录（MiniMax-H3、MiniMax-H3-Image、两个 LoRA、Qwen-Image-2.1、
  MiniMax-Music3）。
- **注册表支持但 Mars 真机部署失败**：1 个（Qwen3-TTS，MRv2 MTP 缺口）。
- **不可部署（注册表/布局/适配器限制）**：2 个（SD1.5、Wan2.1 原始布局）。
- **非 omni 范畴**：16 个（LLM / 多模态 LLM / GGUF，走 vllm-mars / sglang-mars / llama.cpp-mars / ollama-mars）。

复现脚本与用例见 [../tests/](../tests/)；服务 API 覆盖清单见 [../reports/service-api-coverage.md](../reports/service-api-coverage.md)。

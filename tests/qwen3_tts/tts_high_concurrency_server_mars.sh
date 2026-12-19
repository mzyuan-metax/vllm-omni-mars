#!/bin/bash

# Qwen3-TTS high-concurrency server profile tuned for mars (HPCC).
# Same launch shape as tts_server.sh, but with the mars-adapted
# qwen3_tts_high_concurrency_mars.yaml (stage1 max_num_seqs=12,
# decode_batch_max_size=12; inner Code2Wav CUDA graph is a no-op on mars).

vllm serve /mxstorage/pde_ai/models/llm/Qwen/Qwen3-TTS-12Hz-1.7B-Base/ \
    --omni \
    --trust-remote-code \
    --deploy-config src/vllm_omni_mars/deploy/qwen3_tts_high_concurrency_mars.yaml

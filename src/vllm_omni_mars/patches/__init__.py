# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from vllm_omni_mars.patches.code_predictor_patch import apply_code_predictor_patch
from vllm_omni_mars.patches.cudnn_patch import apply_cudnn_patch
from vllm_omni_mars.patches.deploy_resolution_patch import apply_deploy_resolution_patch
from vllm_omni_mars.patches.import_utils_patch import apply_import_utils_patch
from vllm_omni_mars.patches.h3_sync_patch import apply_h3_sync_patch
from vllm_omni_mars.patches.joy_image_patch import apply_joy_image_patch
from vllm_omni_mars.patches.mars_mrv2_output_stream_patch import apply_mars_mrv2_output_stream_patch
from vllm_omni_mars.patches.mars_transformers_cache_patch import apply_mars_transformers_cache_patch
from vllm_omni_mars.patches.qwen3_omni_thinker_capture_patch import apply_qwen3_omni_thinker_capture_patch 
from vllm_omni_mars.patches.sdpa_min_mask_patch import apply_sdpa_min_mask_patch
from vllm_omni_mars.patches.qwen3_tts_runtime_patch import (
    apply_mars_qwen3_tts_runtime_patches,
)
from vllm_omni_mars.patches.stream_patch import (
    use_current_stream_for_runner_init,
)
from vllm_omni_mars.patches.wan_sync_patch import apply_wan_sync_patch

__all__ = [
    "apply_code_predictor_patch",
    "apply_cudnn_patch",
    "apply_deploy_resolution_patch",
    "apply_import_utils_patch",
    "apply_h3_sync_patch",
    "apply_joy_image_patch",
    "apply_mars_mrv2_output_stream_patch",
    "apply_mars_transformers_cache_patch",
    "apply_qwen3_omni_thinker_capture_patch" ,
    "apply_sdpa_min_mask_patch",
    "apply_mars_qwen3_tts_runtime_patches",
    "apply_wan_sync_patch",
    "use_current_stream_for_runner_init",
]
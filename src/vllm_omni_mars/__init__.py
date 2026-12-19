"""vllm-omni-mars adapter plugin.

This package intentionally does **not** register any `vllm.platform_plugins`
entry point. The mars platform continues to be owned by `vllm-mars`.
It only registers a `vllm_omni.platform_plugins` entry point so that
`vllm-omni` can resolve a mars-aware Omni platform.
"""

from .plugin import mars_omni_platform_plugin
from .platform import marsOmniPlatform

__all__ = ["mars_omni_platform_plugin", "marsOmniPlatform"]


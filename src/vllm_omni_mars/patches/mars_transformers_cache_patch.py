# SPDX-License-Identifier: Apache-2.0
"""mars: rank-safe KV-cache lazy init for transformers ``DynamicLayer``.

Root cause
----------
mars torch's ``torch.cat`` rejects a dim-1 empty tensor (``torch.tensor([])``)
concatenated with a higher-rank tensor along a negative dim, while upstream
torch accepts it. transformers 5.x ``DynamicLayer`` — the default KV-cache
layer for generative models — initializes ``self.keys``/``self.values`` with
``torch.tensor([])`` (dim 1), so every transformers-native model load that
uses the cache (e.g. the Qwen-Image text encoder, Qwen3VL) crashes on mars
with::

    IndexError: Dimension out of range (expected to be in range of [-1, 0], but got 2)

Fix
---
Rebuild ``self.keys``/``self.values`` as rank-matching empty tensors (sequence
dimension = 0) after the original lazy init, so the subsequent
``torch.cat([self.keys, key_states], dim=-2)`` sees matching ranks. Verified
on mars: ``torch.cat([empty[B,H,0,D], key[B,H,S,D]], dim=-2)`` returns
``[B,H,S,D]``.

The patch is idempotent and a no-op when ``transformers.cache_utils`` does
not expose ``DynamicLayer`` (older layouts) or is absent.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

_PATCH_MARKER = "_mars_rank_safe_cache_init"


def _rank_safe_empty(ref) -> "object":
    """Empty tensor with the same rank/dtype/device as ``ref``, seq dim (−2) = 0."""
    import torch

    shape = list(ref.shape)
    shape[-2] = 0
    return torch.empty(shape, dtype=ref.dtype, device=ref.device)


def apply_mars_transformers_cache_patch() -> None:
    """Patch ``DynamicLayer.lazy_initialization`` for mars (idempotent)."""
    try:
        from transformers.cache_utils import DynamicLayer
    except Exception:  # pragma: no cover - transformers absent / moved
        return

    original = DynamicLayer.lazy_initialization
    if getattr(original, _PATCH_MARKER, False):
        return

    def lazy_initialization(self, key_states, value_states):
        original(self, key_states, value_states)
        # mars: rebuild rank-matching empties so torch.cat keeps matching ranks.
        self.keys = _rank_safe_empty(key_states)
        self.values = _rank_safe_empty(value_states)

    lazy_initialization._mars_rank_safe_cache_init = True  # type: ignore[attr-defined]
    lazy_initialization.__wrapped__ = original  # type: ignore[attr-defined]
    DynamicLayer.lazy_initialization = lazy_initialization  # type: ignore[method-assign]
    logger.info(
        "mars: patched transformers DynamicLayer.lazy_initialization "
        "(rank-safe KV-cache init for mars torch.cat)"
    )
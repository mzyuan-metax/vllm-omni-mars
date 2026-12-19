# SPDX-License-Identifier: Apache-2.0
# 2026 - Modified by mars Integrated Circuits (Shanghai) Co., Ltd. All Rights Reserved.
"""Restore the MRV2 output copy stream removed by the vllm-mars sync-output patch.

vllm-mars >= 0.35 ships ``vllm_mars/patch/enhancement/MRV2/model_runner.py``,
installed by default (its async-output-disable environment flag defaults to
True): for non-pooling models it sets ``GPUModelRunner.output_copy_stream``
to None and replaces the core ``AsyncOutput`` with a synchronous variant, so
the generative output path never creates an extra D2H copy stream.

vllm-omni's own runners (``OmniARModelRunner`` / ``OmniGenerationModelRunner``)
construct ``OmniAsyncOutput`` / ``OmniGenerationAsyncOutput``, whose
constructors unconditionally run ``copy_stream.wait_stream(main_stream)``.
With the stream nulled, engine warmup dies with
``AttributeError: 'NoneType' object has no attribute 'wait_stream'``.

This patch re-creates the stream after runner construction, matching the
async-copy behaviour verified on the 0.32 line. Equivalently, disabling the
vllm-mars async-output patch via its environment flag (set to ``0``) keeps
the stream intact; both routes are equivalent for omni.
"""

from __future__ import annotations

import functools
import logging

logger = logging.getLogger(__name__)

_PATCHED = False


def _restore_output_copy_stream(runner_cls) -> None:
    original_init = runner_cls.__init__
    if getattr(original_init, "_mars_output_stream_patched", False):
        return

    from vllm.v1.worker.gpu.async_utils import new_d2h_stream

    @functools.wraps(original_init)
    def __init__(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        if getattr(self, "output_copy_stream", None) is None:
            # Nulled by the vllm-mars synchronous-output patch for
            # non-pooling models; omni's async output objects need a real
            # D2H stream (the 0.32 line verified this path on mars).
            self.output_copy_stream = new_d2h_stream(self.device)

    __init__._mars_output_stream_patched = True
    runner_cls.__init__ = __init__


def apply_mars_mrv2_output_stream_patch() -> None:
    global _PATCHED

    if _PATCHED:
        return

    try:
        from vllm_omni.worker_v2.omni_ar_model_runner import OmniARModelRunner
        from vllm_omni.worker_v2.omni_generation_model_runner import (
            OmniGenerationModelRunner,
        )
    except ImportError:
        logger.debug(
            "mars: omni AR/generation runners not importable; "
            "skipping MRV2 output-stream patch."
        )
        return

    _restore_output_copy_stream(OmniARModelRunner)
    _restore_output_copy_stream(OmniGenerationModelRunner)
    _PATCHED = True
    logger.info(
        "mars: patched MRV2 output copy stream restore "
        "(vllm-mars sync-output compatibility)."
    )
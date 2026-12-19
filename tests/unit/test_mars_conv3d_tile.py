# SPDX-License-Identifier: Apache-2.0
"""Pytest wrapper for the MCDNN Conv3d tile bug repro (legacy GPU generation).

The bug is specific to one legacy GPU generation and does not reproduce on
current mars hardware; the wrapper therefore always skips. The standalone
repro script is kept for reference: tests/unit/reproduce_mars_conv3d_tile.py.
"""

from __future__ import annotations

import pytest

from reproduce_mars_conv3d_tile import tile_vs_full_diff


def _is_legacy_affected_gpu() -> bool:
    # The MCDNN Conv3d tile bug is specific to a legacy GPU generation that
    # current mars hardware does not match; the repro is kept for reference.
    return False


requires_legacy_repro = pytest.mark.skipif(
    not _is_legacy_affected_gpu(),
    reason="MCDNN Conv3d tile bug is specific to a legacy GPU generation; "
    "repro skipped on current mars hardware",
)


@requires_legacy_repro
def test_cudnn_on_reproduces_conv3d_tile_bug():
    """cudnn ON must show a large tile-vs-full mismatch on the affected generation."""
    mean, _ = tile_vs_full_diff(True)
    assert mean != mean or mean > 1e-3, (
        "Expected the MCDNN Conv3d tile mismatch on the affected generation "
        "(mean diff > 1e-3), got %.8f. If the driver was fixed this test should "
        "be removed." % mean
    )


@requires_legacy_repro
def test_cudnn_off_conv3d_tile_is_consistent():
    """Native torch conv (cudnn off) must be exactly consistent."""
    mean, _ = tile_vs_full_diff(False)
    assert mean < 1e-5, "Native conv should be exact, got mean diff %.8f" % mean
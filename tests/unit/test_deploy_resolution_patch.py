# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the Omni 0.30 deploy config resolution contract.

The patch swaps the ``_DEPLOY_DIR`` module attribute of the already-imported
``vllm_omni.config.stage_config`` / ``vllm_omni.config.config_factory``
modules for a ``_marsDeployDirectory`` wrapper that prefers the plugin's
bundled ``deploy/*.yaml`` and falls back to the upstream directory.

(This mechanism replaced the pre-0.30-era StageConfigFactory method
wrapping; the tests track the current implementation. The stale factory
wrapping tests predate the current mechanism and were never updated --
rewritten here for the 0.30 line.)
"""

import importlib.util
from pathlib import Path
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch


STAGE_CONFIG_MODULE = "vllm_omni.config.stage_config"
FACTORY_MODULE = "vllm_omni.config.config_factory"
DEPLOY_PATCH = (
    Path(__file__).resolve().parents[2]
    / "src/vllm_omni_mars/patches/deploy_resolution_patch.py"
)


class DeployResolutionPatchTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("mars_deploy_patch_under_test", DEPLOY_PATCH)
        self.deploy_patch = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.deploy_patch)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.plugin_dir = Path(temporary.name)
        self.deploy_patch._DEPLOY_DIR = self.plugin_dir
        (self.plugin_dir / "qwen3_omni.yaml").touch()

        self.upstream_dir = Path("/fake/upstream/deploy")
        self.modules = {}
        for name in (STAGE_CONFIG_MODULE, FACTORY_MODULE):
            module = ModuleType(name)
            module._DEPLOY_DIR = self.upstream_dir
            self.modules[name] = module

    def _apply(self):
        with patch.dict(sys.modules, self.modules):
            self.deploy_patch.apply_deploy_resolution_patch()

    def test_installs_wrapper_prefering_plugin_yamls(self):
        self._apply()
        wrapper_cls = self.deploy_patch._marsDeployDirectory
        for name, module in self.modules.items():
            deployed = vars(module)["_DEPLOY_DIR"]
            self.assertIsInstance(deployed, wrapper_cls, name)
            # plugin-bundled yaml wins
            self.assertEqual(deployed / "qwen3_omni.yaml", self.plugin_dir / "qwen3_omni.yaml")
            # unknown names fall back to the upstream directory
            self.assertEqual(deployed / "other.yaml", self.upstream_dir / "other.yaml")
            # path-like protocols keep reporting the upstream directory
            self.assertEqual(str(deployed), str(self.upstream_dir))
            self.assertEqual(deployed.__fspath__(), str(self.upstream_dir))

    def test_defers_without_modules_then_installs_once(self):
        names = (STAGE_CONFIG_MODULE, FACTORY_MODULE)
        with patch.dict(sys.modules):
            for name in names:
                sys.modules.pop(name, None)
            # factory modules not imported yet: apply() must not crash and
            # must not trigger an import of its own
            with patch("builtins.__import__", side_effect=AssertionError("Unexpected import")):
                self.deploy_patch.apply_deploy_resolution_patch()
            # later, once the modules exist, ensure_patch_installed() wraps
            # them exactly once (second call is a no-op)
            with patch.dict(sys.modules, self.modules):
                self.deploy_patch.ensure_patch_installed()
                first = vars(self.modules[FACTORY_MODULE])["_DEPLOY_DIR"]
                self.assertIsInstance(first, self.deploy_patch._marsDeployDirectory)
                self.deploy_patch.ensure_patch_installed()
                self.assertIs(first, vars(self.modules[FACTORY_MODULE])["_DEPLOY_DIR"])

    def test_no_plugin_yamls_defers(self):
        empty = tempfile.TemporaryDirectory()
        self.addCleanup(empty.cleanup)
        self.deploy_patch._DEPLOY_DIR = Path(empty.name)
        self._apply()
        for name, module in self.modules.items():
            self.assertIs(vars(module)["_DEPLOY_DIR"], self.upstream_dir, name)


if __name__ == "__main__":
    unittest.main()
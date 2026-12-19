# vllm-omni-mars

## 概述

vllm-omni（多阶段多模态推理栈）的 **Mars HTHPCC（hpcc）移植版**（本版本线）：以薄适配插件
形态桥接 vllm-omni 执行栈到既有的 vllm-mars 平台实现——不修改 vllm-omni 源文件，使多阶段
多模态推理管线运行于 Mars GPU。

> 上游源：本仓为 vllm-omni（多阶段多模态推理）× vllm-mars（Mars 平台插件）的桥接适配插件，
> 不修改二者源码；许可证按 [pyproject.toml](pyproject.toml) 的 SPDX 标识（Apache-2.0）。
> **Mars 版本**：`vllm-omni0.30.0-hpcc3.10.2.6`——
> 本仓发布版本标识；其余版本线信息见 tags 与 [AGENTS.md](AGENTS.md)。

## 特性

**支持**：
- 薄适配插件：将 vllm-omni 多阶段多模态推理栈桥接到 vllm-mars 后端；
- 职责分工：vllm-mars 提供 Mars 平台/内核/运行时，vllm-omni 负责多阶段多模态推理，
  本插件只做桥接；
- 设计约束：不覆盖 `vllm.platform_plugins`、不 monkey-patch vllm-mars 注册；
- 插件经 `vllm_omni.platform_plugins` entry point 自动启用；提供 `VLLM_OMNI_MARS_*`
  运行期开关（强制启用/禁用/跳过运行期补丁等，全表见主分支 AGENTS.md）。

**不支持 / 已知限制**：
- 本分支未随文记录真卡验证数据；主分支记录各版本线均已在真实 Mars GPU 上验证，
  逐项数据见主分支 [AGENTS.md](AGENTS.md)。

**分支与版本特性**：

| 分支 | 版本 | 特性要点 |
|---|---|---|
| `main` | 0.32.0 | 当前版本线：桥接对齐栈，各版本线已真卡验证（见 AGENTS.md） |
| `v0.30.0-dev` | v0.30.0 | 薄适配插件线；对齐本版本线 vllm-omni / vllm-mars 栈 |

## 编译

前置条件：就位同一 release train 对齐的 vllm / vllm-mars / vllm-omni 栈（HPCC 环境配置见
vllm-mars）；Python 版本要求见主分支 AGENTS.md。

```bash
# 从源码安装：
pip install -e .
# 或安装 release 预编译 wheel：
pip install vllm_omni_mars-<version>-py3-none-any.whl
```

完整构建环境、依赖与实机注意事项见主分支 [AGENTS.md](AGENTS.md)。

## 验证

```bash
python - <<'PY'
from importlib.metadata import entry_points
print(entry_points(group="vllm_omni.platform_plugins"))
PY
```

测试条件：插件 entry point 注册自检（本分支随文验证方式）；真卡多阶段多模态管线验证数据
见主分支 [AGENTS.md](AGENTS.md)。

## 运行

- 安装对齐栈后，插件经 `vllm_omni.platform_plugins` entry point 自动启用，无需额外部署；
- Mars 检测不稳时可 `VLLM_OMNI_MARS_FORCE=1` 强制启用；`VLLM_OMNI_MARS_DISABLE=1` 禁用；
  其余运行期开关（跳过补丁等）见主分支 AGENTS.md；
- 完整安装流程与运行期补丁说明见 `docs/getting_started/installation.md`。

## Release 情况

各版本以 tag 发布，预编译 wheel 见附件；见 [Releases](../../releases) 页。
许可与引用：Apache-2.0（SPDX 标识见 [pyproject.toml](pyproject.toml)）；若对您的研究有
帮助，请引用上游 vllm-omni 与 vllm 的原始工作。

## Disclaimer / 免责声明

本仓库代码基于上游开源项目适配修改，仅供研究测试使用。运行产生的任何系统异常、GPU 硬件损坏、数据丢失等风险，均由使用者自行承担，仓库维护者不承担相关责任。使用即表示同意本声明。联系邮箱：labelnet@foxmail.com。

The code in this repository is adapted from upstream open-source projects for research and testing only. Users shall bear all risks including system exceptions, GPU hardware damage, data loss, etc. The maintainers are not liable for any damages. By using this code, you agree to this disclaimer. Contact: labelnet@foxmail.com.
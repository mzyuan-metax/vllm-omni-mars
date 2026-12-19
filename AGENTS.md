# AGENTS.md — vllm-omni-mars（`v0.30.0-dev` 版本线存档）

> 本文件为该旧版本线的**最小存档**，仅记录本分支的版本线事实；不含厂商源码细节与运维凭据。

## 1. 仓库概述

- **项目**：vllm-omni（多阶段多模态推理栈）的薄适配插件，桥接 vllm-omni 到 vllm-mars
- **Mars 版本**：`vllm-omni0.30.0-hpcc3.10.2.6`。
  平台实现（不修改二者源码）。
- **目标栈**：Mars HTHPCC（hpcc）；GPU 泛称 Mars GPU。
- **分支**：`v0.30.0-dev`（本版本线，存档）；`main`（当前版本线，跟踪最新对齐栈）。

## 2. 说明

- 本分支为旧版本线存档，未随分支记录完整构建/验证资料；完整安装流程、运行期开关、验证
  状态与已知限制见主分支 AGENTS.md（仓库 main 分支根目录）。
- 迁移与发布规范见本地技能 `mars-hpcc-convert` / `mars-hpcc-vllm` / `mars-hpcc-offline-build` /
  `mars-hpcc-github`（技能不随仓推送，仅名字）。
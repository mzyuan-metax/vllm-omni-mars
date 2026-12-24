# mars/ 目录说明

本目录集中存放 vllm-omni-mars 移植新增的全部项目文件（上游源码树保持原始结构，不重组）。

| 子目录 / 文件 | 职责 |
|---|---|
| `README.md` | 本文件：目录用途与维护技能说明 |
| `QUICK_START.md` | 快速上手：详细编译 / 验证 / 运行步骤（根 README 只留可复制代码块） |
| `ENV.md` | 离线真机环境快照（SDK / 驱动 / toolchain / 环境变量 / wheelhouse 口径） |
| `PERF.md` | 性能基准与优化台账（对照口径、实测绝对值、平台特性优化前后） |
| `benchmarks/` | 性能基准脚本原始结果数据（`raw/` 存真机逐 case 响应头与用例日志） |
| `PROMPT.md` | 完整提示词（根 README「提示词」节入口） |
| `docs/` | 项目文档：逐项清单（四态）、`PORT-HISTORY.md`、`KNOWN-ISSUES.md`、`PORT-DIFF.md`、`UPSTREAM-TRACK.md` |
| `reports/` | 五类覆盖总结清单（覆盖率摘要；逐项明细在 `docs/`） |
| `models/` | 按模型的测试脚本与测试报告（`models/<模型名>/TEST_REPORT.md` + 覆盖索引 `README.md`） |
| `tests/` | 可复现测试代码（`minimax_h3_video/`、`minimax_music/`） |
| `samples/` | Demo 案例：一案例一文件夹（入口 + 数据 + 结果 + 案例 README） |
| `scripts/` | 依赖安装（离线感知）/ 打包 / 构建脚本 |
| `requirements.txt` | Python 依赖单一事实源（精确版本，含 SDK 标识） |

## 维护技能

- `mars-hpcc-github`：仓库 / README / AGENTS / 发布 / 测试报告 / 目录结构总规范。
- `mars-hpcc-offline-build`：离线真卡编译与验证 runbook。
- `mars-hpcc-vllm-omni`：本仓库项目专属约定（patch 保留、host 时代匹配、推送卫生）。
- `mars-hpcc-audit`：推送前红线审计与门禁判定。

## 与根目录文档的分工

- 根 `README.md` / `README_CN.md`：面向用户的门面（十节、能力与入口命令、覆盖率结论）。
- 根 `AGENTS.md`：约束、踩坑、验证数据、已知限制（重要事项标准载体）。
- `mars/`：移植过程产物与明细（本目录）。

# benchmarks/ —— 性能基准原始数据

| 路径 | 内容 |
|---|---|
| `raw/h3_headers/` | MiniMax-H3 矩阵逐 case 服务端响应头（`x-inference-time-s` / `x-peak-memory-mb` / `x-stage-durations`） |
| `raw/matrix_rerun.log` | H3 单卡重跑用例 JSON 行（C01–C03、C13） |
| `raw/matrix_dual.log` | H3 双卡用例 JSON 行（6 case） |
| `raw/music_cases.log` / `music_cases2.log` | MiniMax-Music3 用例 JSON 行（含 ffprobe 校验与 SSE done 事件） |

结论与口径见 `mars/PERF.md`；复跑脚本见 `mars/tests/`。

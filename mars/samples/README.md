# samples/ —— Demo 案例总述

一案例一文件夹：可运行入口（脚本）+ 输入数据 + 运行结果（真机真实输出）+ 案例 README。

| 案例 | 说明 | 运行方式 |
|---|---|---|
| `minimax-h3-video/` | MiniMax-H3 文生视频 + 首帧图生视频（`/v1/videos/sync`） | `bash run.sh`（需服务就绪） |
| `minimax-music/` | MiniMax-Music3 歌词+caption 音乐生成（`/v1/audio/speech`） | `bash run.sh`（需服务就绪） |

服务启动见 `mars/QUICK_START.md`；结果判读见各案例 README 与 `mars/PERF.md`。

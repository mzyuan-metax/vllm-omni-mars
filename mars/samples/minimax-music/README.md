# 案例：MiniMax-Music3 歌词+caption 音乐生成

## 运行

```bash
# 服务就绪后（双卡 2gpu YAML 启动，见 mars/QUICK_START.md §3）
bash run.sh          # 产物 out/song.wav + out/song.headers
```

## 预期输出

- `song.wav`：PCM 32kHz 立体声，≈8s（`max_new_tokens=200` 帧预算，25 帧/秒）。
- 判读：`ffprobe` 时长/声道 + `ffmpeg -f null` 全解码 rc=0 + volumedetect 非静音。
- 流式变体：请求体加 `"stream": true` → SSE `speech.audio.delta` base64 分块 +
  `speech.audio.done`（客户端需解析拼接，见 `mars/docs/KNOWN-ISSUES.md`）。

## 真机结果记录

见 `result.txt`（2026-12-24 真机一次运行摘录）。

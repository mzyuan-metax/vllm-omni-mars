# 案例：MiniMax-H3 文生视频 / 首帧图生视频

## 运行

```bash
# 服务就绪后（启动见 mars/QUICK_START.md §3）
bash run.sh          # 产物在 out/：t2va.mp4 / fl2va_first.mp4 + 响应头
```

## 预期输出

- 两个 MP4：H.264 832×480 @24FPS（124 帧 ≈ 8s 容器时长）+ AAC 32kHz 立体声。
- 响应头含 `x-inference-time-s`（单卡 832×480/5s ≈ 49–53s；双卡 ≈ 39–45s）。
- 判读：`ffprobe` 双轨存在 + `ffmpeg -f null` 全解码 rc=0 + volumedetect 非静音。

## 真机结果记录

见 `result.txt`（2026-12-24 真机一次运行摘录）。

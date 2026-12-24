#!/usr/bin/env python3
"""MiniMax-Music3 comprehensive /v1/audio/speech case runner (v2: SSE streaming parse)."""
import base64
import json
import os
import subprocess
import time
from pathlib import Path

import httpx

OUT = Path(os.environ.get("MUSIC_OUT", "/home/test/h3-video-test/music"))
OUT.mkdir(parents=True, exist_ok=True)
API = os.environ.get("API_URL", "http://127.0.0.1:8000/v1/audio/speech")
MODEL = os.environ.get("MUSIC_MODEL", "/mnt/data1/models/MiniMax-Music3")
ONLY = set(filter(None, os.environ.get("MUSIC_ONLY", "").split(",")))
FF = "/opt/hpcc/ffmpeg/bin"
ENV_FF = dict(os.environ, LD_LIBRARY_PATH="/home/test/mars-hpcc-docker/vllm-mars/xcb-libs:/opt/hpcc/ffmpeg/lib:/opt/hpcc/ffmpeg/thirdparty/lib")

ZH = ("夜色渐深 城市灯光次第亮起\n我把心事写成歌 唱给风听\n"
      "[chorus]\n啦 啦啦 啦 夜色温柔\n啦 啦啦 啦 伴我前行")
EN = ("Neon lights are fading over the harbour\nI write my heart into a song for the wind\n"
      "[chorus]\nla la la the night is kind\nla la la it leaves behind")
CAP_ZH = "一首温柔的中文流行歌曲，女声，钢琴与弦乐，节奏舒缓，夜晚氛围"
CAP_EN = "A gentle English pop song, female vocal, piano and strings, slow tempo, night mood"


def verify(path, exp_dur):
    rec = {}
    try:
        r = subprocess.run([f"{FF}/ffprobe", "-v", "error", "-show_entries",
                            "stream=codec_name,sample_rate,channels:format=format_name,duration",
                            "-of", "json", str(path)],
                           capture_output=True, text=True, env=ENV_FF)
        d = json.loads(r.stdout)
        st = d["streams"][0]
        fmt = d["format"]
        dec = subprocess.run([f"{FF}/ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"],
                             capture_output=True, env=ENV_FF)
        vol = subprocess.run([f"{FF}/ffmpeg", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
                             capture_output=True, text=True, env=ENV_FF)
        mv = [l.split("mean_volume:")[1].split(" dB")[0].strip()
              for l in vol.stderr.splitlines() if "mean_volume:" in l]
        rec = {"codec": st.get("codec_name"), "rate": st.get("sample_rate"),
               "ch": st.get("channels"), "dur": float(fmt.get("duration", 0)),
               "fmt": fmt.get("format_name"), "decode_rc": dec.returncode,
               "mean_db": mv[0] if mv else "?"}
        rec["dur_ok"] = exp_dur is None or abs(rec["dur"] - exp_dur) <= max(2.0, exp_dur * 0.25)
    except Exception as e:
        rec = {"probe_error": str(e)[:160]}
    return rec


def do_request(cid, body, fname, stream=False, exp_dur=None):
    t0 = time.time()
    ttfa = None
    with httpx.Client(timeout=900.0) as c:
        with c.stream("POST", API, json=body) as r:
            st = r.status_code
            if st != 200:
                eb = r.read()
                print(json.dumps({"id": cid, "status": st, "wall_s": round(time.time() - t0, 2),
                                  "err": eb[:220].decode(errors="ignore")}, ensure_ascii=False), flush=True)
                return {"id": cid, "status": st}
            if not stream:
                with open(OUT / fname, "wb") as f:
                    for ch in r.iter_bytes():
                        f.write(ch)
            else:
                audio = b""
                done = {}
                for line in r.iter_lines():
                    if isinstance(line, bytes):
                        line = line.decode(errors="ignore")
                    if not line.startswith("data: "):
                        continue
                    try:
                        ev = json.loads(line[6:])
                    except Exception:
                        continue
                    if ev.get("type") == "speech.audio.delta":
                        if ttfa is None:
                            ttfa = round(time.time() - t0, 2)
                        audio += base64.b64decode(ev.get("audio", ""))
                    elif ev.get("type") == "speech.audio.done":
                        done = {"duration": ev.get("duration"), "usage": ev.get("usage")}
                (OUT / fname).write_bytes(audio)
                done["reconstructed"] = True
    wall = round(time.time() - t0, 2)
    rec = {"id": cid, "status": st, "wall_s": wall, "bytes": (OUT / fname).stat().st_size}
    if stream:
        rec["ttfa_s"] = ttfa
        rec["done"] = done
    if (OUT / fname).stat().st_size > 1000:
        rec["verify"] = verify(OUT / fname, exp_dur)
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    return rec


CASES = [
    ("M4_en_stream", {"model": MODEL, "input": EN, "instructions": CAP_EN,
                      "response_format": "wav", "max_new_tokens": 200, "stream": True},
     "m4_en_stream.wav", True, 8.0),
    ("M6_tasktype", {"model": MODEL, "input": ZH, "instructions": CAP_ZH, "task_type": "Base"},
     None, False, None),
    ("M7_empty_lyr", {"model": MODEL, "input": "", "instructions": CAP_ZH}, None, False, None),
    ("M8_no_instr", {"model": MODEL, "input": ZH}, None, False, None),
    ("M9_language", {"model": MODEL, "input": ZH, "instructions": CAP_ZH, "language": "zh"},
     None, False, None),
    ("M10_mp3", {"model": MODEL, "input": ZH, "instructions": CAP_ZH,
                 "response_format": "mp3", "max_new_tokens": 200}, "m10.mp3", False, 8.0),
]

rows = []
for cid, body, fname, stream, exp in CASES:
    if ONLY and cid not in ONLY:
        continue
    rows.append(do_request(cid, body, fname, stream=stream, exp_dur=exp))

if (not ONLY) or "M5" in ONLY:
    import concurrent.futures as cf

    def par(i):
        return do_request(f"M5_par{i}", {"model": MODEL, "input": ZH, "instructions": CAP_ZH,
                                         "response_format": "wav", "max_new_tokens": 200},
                          f"m5_{i}.wav", False, 8.0)

    with cf.ThreadPoolExecutor(max_workers=2) as ex:
        rows += list(ex.map(par, (0, 1)))

print("ALLDONE", len(rows), flush=True)

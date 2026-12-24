#!/usr/bin/env python3
"""MiniMax-H3 multi-case matrix benchmark."""
import csv
import json
import os
import subprocess
import time
from pathlib import Path

OUT = Path(os.environ.get("BENCH_OUT", "/tmp/h3_matrix"))
API = os.environ.get("API_URL", "http://127.0.0.1:8000/v1/videos/sync")
MODE = os.environ.get("BENCH_MODE", "single")
CASES = json.loads(os.environ.get("BENCH_CASES", "[]"))
# ffmpeg/ffprobe + the libxcb runtime they need; override for other hosts.
FFMPEG = os.environ.get("H3_FFMPEG_BIN", "/opt/hpcc/ffmpeg/bin")
FF_LIB = os.environ.get(
    "H3_FFMPEG_LD",
    "/opt/hpcc/ffmpeg/lib:/opt/hpcc/ffmpeg/thirdparty/lib",
)
ENV_FF = dict(os.environ, LD_LIBRARY_PATH=FF_LIB)
OUT.mkdir(parents=True, exist_ok=True)

def make_ref(name, w, h, color):
    p = OUT / name
    if not p.exists():
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (w, h), color)
        ImageDraw.Draw(im).ellipse((w//3, h//4, 2*w//3, 3*h//4), fill=(255, 230, 180))
        im.save(p)
    return p


def make_audio(name, seconds=3.0, rate=32000):
    """Deterministic two-tone melody wav for ref2va audio-reference cases."""
    p = OUT / name
    if not p.exists():
        import base64
        import math
        import wave
        import numpy as np
        t = np.linspace(0, seconds, int(rate * seconds), endpoint=False)
        freq = 440 * (1 + 0.3 * np.sin(2 * math.pi * 0.5 * t))
        amp = 0.35 * np.minimum(1, np.minimum(t / 0.1, (seconds - t) / 0.2))
        sig = amp * (np.sin(2 * math.pi * freq * t) + 0.4 * np.sin(2 * math.pi * 660 * t))
        pcm = (np.clip(sig, -1, 1) * 32767).astype(np.int16)
        with wave.open(str(p), "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(rate)
            wf.writeframes(pcm.tobytes())
    return p


def audio_data_url(path):
    import base64
    b64 = base64.b64encode(Path(path).read_bytes()).decode()
    return "data:audio/wav;base64," + b64

def run_case(c):
    cid = c["id"]
    w, h = c["width"], c["height"]
    steps = c.get("steps", 6)
    seed = c.get("seed", 1101)
    first = make_ref(f"ref_first_{w}x{h}.png", w, h, (51, 102, 153))
    last = make_ref(f"ref_last_{w}x{h}.png", w, h, (204, 102, 51))
    hdr = OUT / f"{cid}.headers"
    cmd = ["curl", "--fail-with-body", "-sS", "-X", "POST", "-D", str(hdr), API,
           "-F", f"width={w}", "-F", f"height={h}",
           "-F", "fps=24", "-F", f"num_inference_steps={steps}",
           "-F", "flow_shift=12", "-F", f"seed={seed}",
           "-F", f"prompt={c["prompt"]}"]
    if c["task"] == "t2va":
        cmd += ["-F", f"aspect_ratio={c["aspect_ratio"]}"]
    extra = {"task": c["task"], "duration": c["duration"], "audio_flow_shift": 3.0}
    if c["task"] == "fl2va" and c.get("frame_indices"):
        extra["frame_indices"] = c["frame_indices"]
    cmd += ["-F", "extra_params=" + json.dumps(extra)]
    if c["task"] == "fl2va":
        if c.get("frame_indices"):
            cmd += ["-F", f"input_references=@{first};type=image/png",
                    "-F", f"input_references=@{last};type=image/png"]
        else:
            cmd += ["-F", f"input_reference=@{first};type=image/png"]
    elif c["task"] == "ref2va":
        cmd += ["-F", f"input_reference=@{first};type=image/png"]
        if c.get("audio"):
            apath = c["audio"]
            apath = apath if os.path.isabs(apath) else str(make_audio(c["audio"]))
            # The base64 data URL is too long for a curl -F argv; pass it via a file.
            aref = OUT / f"{cid}_audio_ref.json"
            aref.write_text(json.dumps({"audio_url": audio_data_url(apath)}))
            cmd += ["-F", f"audio_reference=<{aref}"]
    mp4 = OUT / f"{cid}.mp4"
    t0 = time.time()
    with open(mp4, "wb") as fo:
        p = subprocess.run(cmd, stdout=fo, stderr=subprocess.PIPE, text=True)
    wall = time.time() - t0
    inf = ""
    for line in hdr.read_text(errors="ignore").splitlines():
        if line.lower().startswith("x-inference-time-s:"):
            inf = line.split(":", 1)[1].strip()
    ver, vinfo = "FAIL", ""
    if p.returncode == 0 and mp4.stat().st_size > 1000:
        r = subprocess.run([f"{FFMPEG}/ffprobe", "-v", "error", "-show_entries",
                            "stream=codec_name,codec_type,width,height,r_frame_rate,nb_frames,sample_rate,channels",
                            "-of", "json", str(mp4)], capture_output=True, text=True, env=ENV_FF)
        try:
            streams = json.loads(r.stdout)["streams"]
            v = next((s for s in streams if s["codec_type"] == "video"), {})
            a = next((s for s in streams if s["codec_type"] == "audio"), {})
            if v.get("codec_name") == "h264" and a.get("codec_name") == "aac":
                dec = subprocess.run([f"{FFMPEG}/ffmpeg", "-v", "error", "-i", str(mp4), "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"], capture_output=True, env=ENV_FF)
                if dec.returncode != 0: ver = "DECODE_FAIL"
                ver = "PASS"
                vinfo = f"{v.get("width")}x{v.get("height")}@{v.get("r_frame_rate")} f={v.get("nb_frames")} a={a.get("sample_rate")}/{a.get("channels")}"
        except Exception as e:
            vinfo = f"probe_err:{e}"
    else:
        vinfo = (mp4.read_text(errors="ignore")[:200] if p.returncode == 0 else p.stderr[-300:]).replace("\n", " ")
    row = {"mode": MODE, "id": cid, "task": c["task"], "duration": c["duration"],
           "res": f"{w}x{h}", "aspect": c.get("aspect_ratio", "from_image"),
           "steps": steps, "seed": seed, "inference_s": inf, "wall_s": f"{wall:.2f}",
           "size": mp4.stat().st_size, "verify": ver, "streams": vinfo}
    print(json.dumps(row, ensure_ascii=False), flush=True)
    return row

rows = []
for c in CASES:
    try:
        rows.append(run_case(c))
    except Exception as e:
        print(json.dumps({"mode": MODE, "id": c["id"], "verify": "ERROR", "streams": str(e)[:300]}), flush=True)
with open(OUT / f"results_{MODE}.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["mode","id","task","duration","res","aspect","steps","seed","inference_s","wall_s","size","verify","streams"])
    w.writeheader(); w.writerows(rows)
print(f"ALLDONE {MODE} {len(rows)} cases", flush=True)

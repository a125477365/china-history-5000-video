"""Generate 5 missing multi-state ruler-quote voiceovers (Edge-TTS zh-CN-YunjianNeural).
Supplements the 39 existing Edge-TTS files; does NOT regenerate seg004/seg011/seg021.
Quotes copied verbatim from backups/20261205-6s-voiceover/ruler_quotes.json
(cross-checked against voiceover_manifest.json).
Temperament -> params (same as gen_quotes_36_yunjian.py / gen_edge_3seg.py):
  baqi:    rate -12%, pitch -10Hz, volume +0%
  default: rate +0%,  pitch +0Hz,  volume +0%
  (wenrou not used for these 5)
Assignment: yan=baqi (卧薪尝胆、雪耻之志), qi=default (孟子问对、自陈其疾),
han=default (术治冷静陈述), wei=default (向孟子自辩), xichu=baqi (悲壮型、霸王).
Duration rule: target <= 6.0s per single quote (task allows 6s for single lines);
rate ladder baqi: -12% -> +0% -> +6% -> +12%; default: +0% -> +6% -> +12%.
Measure with ffmpeg (no ffprobe on Mac). 3 net-retries per attempt.
Run on Mac: /Users/tanjian/china-history-5000/.venv/bin/python gen_edge_5seg_multi.py
Output: /Users/tanjian/china-history-5000/audio_quotes/seg004_yan.mp3 etc.
"""
import asyncio, json, os, re, subprocess

OUTDIR = "/Users/tanjian/china-history-5000/audio_quotes"
VOICE = "zh-CN-YunjianNeural"
FFMPEG = "/Users/tanjian/bin/ffmpeg"
TARGET_S = 6.0

# (filename, text, temperament, ruler, state)
JOBS = [
    ("seg004_yan",  "然得贤士与共国，以雪先王之耻", "baqi",    "燕昭王姬职", "燕国"),
    ("seg004_qi",   "寡人有疾，寡人好勇",           "default", "齐宣王田辟彊", "齐国"),
    ("seg011_han",  "吾闻明主之爱一嚬一笑",         "default", "韩昭侯", "韩国"),
    ("seg011_wei",  "寡人之于国也，尽心焉耳矣",     "default", "魏惠王魏莹", "魏国"),
    ("seg021_xichu", "天之亡我，我何渡为",          "baqi",    "项羽", "西楚"),
]

RATES = {"baqi": ["-12%", "+0%", "+6%", "+12%"], "default": ["+0%", "+6%", "+12%"]}
PITCH = {"baqi": "-10Hz", "default": "+0Hz"}
VOLUME = "+0%"

def measure(path):
    r = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    if not m:
        raise RuntimeError(f"ffmpeg duration parse failed for {path}: {r.stderr[-500:]}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))

def volumecheck(path):
    r = subprocess.run([FFMPEG, "-i", path, "-vn", "-af", "volumedetect",
                        "-f", "null", "-"], capture_output=True, text=True)
    mean = re.search(r"mean_volume:\s*([-\d.]+) dB", r.stderr)
    mx = re.search(r"max_volume:\s*([-\d.]+) dB", r.stderr)
    return (float(mean.group(1)) if mean else None,
            float(mx.group(1)) if mx else None)

async def gen_one(name, text, temp):
    import edge_tts
    path = os.path.join(OUTDIR, name + ".mp3")
    last = None
    for rate in RATES[temp]:
        ok = False
        for attempt in range(1, 4):
            try:
                c = edge_tts.Communicate(text, VOICE, rate=rate,
                                         pitch=PITCH[temp], volume=VOLUME)
                await c.save(path)
                if os.path.getsize(path) == 0:
                    raise RuntimeError("zero-byte output")
                ok = True
                break
            except Exception as e:
                last = e
                print(f"  net-retry {name} rate={rate} attempt={attempt}: {e}", flush=True)
                if os.path.exists(path):
                    os.remove(path)
                await asyncio.sleep(3)
        if not ok:
            raise RuntimeError(f"Edge-TTS failed 3x for {name} rate={rate}: {last}")
        dur = measure(path)
        mean_v, max_v = volumecheck(path)
        print(f"{name}: rate={rate} dur={dur:.2f}s size={os.path.getsize(path)} "
              f"mean_vol={mean_v}dB max_vol={max_v}dB", flush=True)
        if dur <= TARGET_S:
            return {"file": name + ".mp3", "temperament": temp, "rate": rate,
                    "pitch": PITCH[temp], "volume": VOLUME,
                    "duration_s": round(dur, 2), "size_bytes": os.path.getsize(path),
                    "mean_volume_db": mean_v, "max_volume_db": max_v}
        print(f"  {name}: {dur:.2f}s > {TARGET_S}s, retry faster", flush=True)
    print(f"WARN {name} still > {TARGET_S}s after ladder", flush=True)
    return {"file": name + ".mp3", "temperament": temp, "rate": RATES[temp][-1],
            "pitch": PITCH[temp], "volume": VOLUME,
            "duration_s": round(dur, 2), "size_bytes": os.path.getsize(path),
            "mean_volume_db": mean_v, "max_volume_db": max_v, "over_target": True}

async def main():
    results, fails = [], []
    for name, text, temp, ruler, state in JOBS:
        try:
            r = await gen_one(name, text, temp)
            r["ruler"] = ruler
            r["state"] = state
            r["quote"] = text
            results.append(r)
        except Exception as e:
            print(f"GAVE_UP {name}: {e}", flush=True)
            fails.append(name)
        await asyncio.sleep(1)
    with open(os.path.join(OUTDIR, "_results_5seg_multi.json"), "w") as f:
        json.dump({"results": results, "fails": fails}, f, ensure_ascii=False, indent=2)
    print("DONE fails=", fails)

asyncio.run(main())

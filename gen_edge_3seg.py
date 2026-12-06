"""Generate the 3 held Edge-TTS voiceovers (segments 4, 11, 21).
Voice: zh-CN-YunjianNeural. Baqi: rate -12%, pitch -10Hz. Default: +0%/+0Hz.
Retry ladder for baqi if >5.5s: -12% -> +0% -> +6%.
Run on Mac: /Users/tanjian/china-history-5000/cosyvoice-venv/bin/python gen_edge_3seg.py
(venv has edge-tts 7.4.2; system python3 may not.)
Output: /Users/tanjian/china-history-5000/audio_quotes/seg004_xizhou.mp3 etc.
"""
import asyncio, os
import edge_tts

OUTDIR = "/Users/tanjian/china-history-5000/audio_quotes"
VOICE = "zh-CN-YunjianNeural"

# (filename, text, temperament)
JOBS = [
    ("seg004_xizhou", "予有乱臣十人，同心同德", "baqi"),      # seg 4, 西周武王, 10字, 23-29s
    ("seg011_zhaoguo", "夫有高世之功者，负遗俗之累", "baqi"),  # seg 11, 赵武灵王, 12字, 65-71s
    ("seg021_han", "大风起兮云飞扬，威加海内兮归故乡", "baqi"),  # seg 21, 汉刘邦, 16字, 125-131s
]

RATES = {"baqi": ["-12%", "+0%", "+6%"], "default": ["+0%"]}
PITCH = {"baqi": "-10Hz", "default": "+0Hz"}
VOLUME = "+0%"

async def gen_one(name, text, temp):
    for rate in RATES[temp]:
        path = os.path.join(OUTDIR, name + ".mp3")
        c = edge_tts.Communicate(text, VOICE, rate=rate, pitch=PITCH[temp], volume=VOLUME)
        await c.save(path)
        # measure duration with ffmpeg (no ffprobe on Mac)
        import subprocess, re
        r = subprocess.run(
            ["/Users/tanjian/bin/ffmpeg", "-i", path],
            capture_output=True, text=True)
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
        h, mi, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
        dur = h * 3600 + mi * 60 + s
        print(f"{name}: rate={rate} dur={dur:.2f}s", flush=True)
        if dur <= 5.5:
            return name, rate, dur
        print(f"{name}: {dur:.2f}s > 5.5s, retry faster", flush=True)
    return name, RATES[temp][-1], dur

async def main():
    for name, text, temp in JOBS:
        await gen_one(name, text, temp)
    print("DONE")

asyncio.run(main())

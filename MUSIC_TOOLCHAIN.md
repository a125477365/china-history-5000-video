# 音乐工具链（Music Toolchain）— Phase 2 建造者用

> 建立日期：2026-11-29。Phase 1 修复：把核验时装在临时位置（`/tmp/musicvenv`，
> 重启后已丢失；fluidsynth 与音色库也随系统还原丢失）的工具链，重建到持久位置并
> 重新实证。依据：`VERIFICATION_D_music_packaging.md` §1.2/§1.3/§1.5、
> `VERIFICATION_FULL_VIDEO.md` §6。**本文件只记录工具链，不生成全片 241 秒音乐
> （那是 Phase 2 的活）。**

## 1. 持久 venv

- **路径：** `~/workspace/vibe-knowledge/china-history-5000/.venv-music`
  （绝对路径 `/home/hatch/workspace/vibe-knowledge/china-history-5000/.venv-music`）
- **Python：** 3.12.3
- **已装版本（2026-11-29 实测）：**

| 包 | 版本 |
|---|---|
| mido | 1.3.3 |
| pretty_midi | 0.2.11.post0 |
| numpy | 2.5.5 |
| scipy | 1.18.1 |
| pip | 26.3 |

- **激活：**

```bash
source ~/workspace/vibe-knowledge/china-history-5000/.venv-music/bin/activate
```

或直接调用解释器（不用激活）：

```bash
~/workspace/vibe-knowledge/china-history-5000/.venv-music/bin/python <script.py>
```

- **重装/补装（如需）：**

```bash
~/workspace/vibe-knowledge/china-history-5000/.venv-music/bin/pip install mido pretty_midi numpy scipy
```

## 2. fluidsynth 与音色库（系统级，2026-11-29 重新安装并验证）

- **fluidsynth：** 2.3.4，`/usr/bin/fluidsynth`
  （核验时的 apt 安装已丢失，本次用 `apt-get install -y fluidsynth
  fluid-soundfont-gm` 重装；如将来再次缺失，用同一条命令重装。）
- **音色库：** `/usr/share/sounds/sf2/FluidR3_GM.sf2`，148,398,306 字节（≈148 MB），可读。
- **ffmpeg：** `/usr/bin/ffmpeg`（系统自带，含 loudnorm / volumedetect）。

## 3. 渲染命令（已实证）

### 3.1 MIDI → WAV（fluidsynth）

```bash
fluidsynth -ni -g 0.8 -o synth.sample-rate=44100 \
  -F <输出.wav> \
  /usr/share/sounds/sf2/FluidR3_GM.sf2 <输入.mid>
```

Phase 2 正式渲染用 48 kHz：把 `synth.sample-rate=44100` 改为 `48000`。

### 3.2 响度归一（ffmpeg loudnorm，两遍，目标 -16 LUFS、峰值 ≤ -1 dBTP）

第一遍（只量测，不输出文件；记下 `input_i` / `input_tp` / `input_lra` /
`input_thresh` / `target_offset` 五个数）：

```bash
ffmpeg -i <输入.wav> -af "loudnorm=I=-16:TP=-1:LRA=11:print_format=json" -f null -
```

第二遍（用第一遍量到的数；下面是 10 秒样片实测的数值，正式文件须用自己的量测值）：

```bash
ffmpeg -y -i <输入.wav> -af "loudnorm=I=-16:TP=-1:LRA=11:measured_I=-21.25:measured_TP=-5.05:measured_LRA=2.40:measured_thresh=-31.50:offset=-0.25:linear=true" -ar 48000 <输出_归一.wav>
```

单遍也可（动态归一，精度略低；样片实测输出 -15.75 LUFS / TP -1.00）：

```bash
ffmpeg -y -i <输入.wav> -af "loudnorm=I=-16:TP=-1:LRA=11" -ar 48000 <输出.wav>
```

### 3.3 导出 AAC（供与视频合成；保留 WAV 母版）

```bash
ffmpeg -y -i <music_master_48k.wav> -c:a aac -b:a 192k music_final.m4a
```

### 3.4 检查命令

```bash
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1 <文件.wav>
ffmpeg -i <文件.wav> -af volumedetect -f null -   # 看 mean_volume / max_volume
```

## 4. 本次实证结果（10 秒样片，2026-11-29）

- 样片 MIDI：`/tmp/test_10s_persistent.mid`（308 字节；生成脚本
  `/tmp/gen_test_10s.py`）。内容与核验报告一致：五声音阶（C D E G A），
  Koto（GM 107）主奏 + Flute（GM 73）长音 + 战鼓 Low Floor Tom（鼓组 note 41）
  脉冲，96 BPM，10 秒。
- 渲染输出：`/tmp/test_10s_persistent.wav`（2,392,876 字节，44.1 kHz 16-bit
  立体声），**渲染耗时 0.62 秒**（远快于实时；全片 241 秒预计 < 1 分钟）。
- 输出时长 13.56 秒（比 MIDI 的 10 秒长，是 FluidSynth 尾音/混响拖尾；正式
  渲染时按需裁剪或留作淡出——与核验报告 §1.3 的说明一致）。
- 电平：mean_volume -25.3 dB，max_volume -5.2 dB（未归一化；与核验时
  -25.5 / -7.8 dB 同量级，合理）。
- 两遍 loudnorm 实测：归一后文件复测 **-15.98 LUFS integrated、TP -1.00 dBTP**，
  达到目标（-16 LUFS、峰值 ≤ -1 dBTP）。上面 §3.2 的两遍命令就是用这条样片
  验证过的。

## 5. Phase 2 注意事项

- 作曲法、配器表、24 时期情绪地图、混音标准（片头 5 秒淡入、片尾 6 秒淡出、
  战争段比和平段高约 3 dB、段落边界 1 秒交叉淡化）见
  `VERIFICATION_D_music_packaging.md` §1.4–§1.6；总时长按 247 秒排期
  （241 + 片尾 6 秒）。
- **不用任何现成商业曲目**（不用《Victory》，不用 stock 音乐）；全部音乐为本次
  原创编曲。GM 音色是近似（无真二胡；南宋等悲怆段用 Cello 42 代替并注明）。
- 名言 v1 不配（见 `VERIFICATION_D_music_packaging.md` §4.1）。
- 输出文件：`music_master_48k.wav`（母版）+ `music_final.m4a`（AAC 192k，
  合成用）；分段 MIDI 存 `music_segments/` 备查。

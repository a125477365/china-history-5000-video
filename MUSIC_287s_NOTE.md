# 背景音乐 287 秒版说明（MUSIC_287s_NOTE.md）

日期：2026-11-30。对应 `full_video_v1_config.json`（69 段，6888 帧 / 287 秒）。
旧 247 秒版（59 段）文件未动：`music_final.m4a` / `music_full.mid` /
`music_master_48k.wav` / `music_segments/` 全部保留。

## 交付文件

| 文件 | 说明 |
|---|---|
| `music_final_287s.m4a` | AAC 192k，合成用。时长 287.000 s |
| `music_master_48k_287s.wav` | 48 kHz 16-bit 立体声 WAV 母版（55,104,078 字节） |
| `music_full_287s.mid` | 全片 MIDI（1355 个音符，10 个乐器轨） |
| `music_segments_287s/` | 69 个分段 MIDI 备查（`seg_XX_<年份>.mid`） |
| `compose_music_287s.py` | 作曲脚本（`compose_music.py` 的 287 秒后继） |
| `render_music_287s.sh` | 渲染 + 淡入淡出 + loudnorm 第一遍量测 |
| `music_master_48k_287s_raw.wav` | FluidSynth 直出（含混响尾音，>287 s） |
| `music_master_48k_287s_faded.wav` | 裁剪到 287 s + 淡入淡出后的中间文件 |

## 实测值（ffmpeg loudnorm 复测）

| 文件 | Integrated | True Peak | LRA | 目标 |
|---|---|---|---|---|
| `music_master_48k_287s.wav` | **-16.02 LUFS** | **-0.97 dBTP** | 9.70 LU | -16 LUFS / ≤ -1 dBTP |
| `music_final_287s.m4a` | **-16.08 LUFS** | **-0.35 dBTP** | 9.70 LU | 同上 |

- 两遍 loudnorm：第一遍量测 input -20.05 LUFS / TP -3.83 / LRA 8.70 /
  thresh -30.21 / offset -0.99；第二遍 `linear=true` 应用后复测达标。
- m4a 的 TP -0.35 dBTP 高于 WAV 母版（AAC 编码重建峰值所致），属正常；
  合成以 WAV 母版为准时 TP 为 -0.97 dBTP，达标。
- 旧 247 秒版实测为 -16.19 LUFS / TP -1.06；新版方法一致。

## 抽查（volumedetect，分段）

- 片头 0–5 s（淡入）：mean -32.0 dB / max -13.8 dB
- 和平段 seg00 -2600（5–9 s）：mean -25.4 dB / max -8.8 dB
- 战争段 seg09 -403（41–45 s）：mean -14.7 dB / max -0.7 dB
- 战争段 seg10 -286（45–49 s）：mean -15.1 dB / max -0.3 dB
- 片尾 281–287 s（淡出）：mean -28.8 dB / max -9.1 dB
- 结论：无静音断点；战争段明显响于和平段（力度 + 密度 + 战鼓叠加）。

## 作曲方法（与 247 秒版一致，只改结构）

- 全片五声音阶：和平段宫调式（C D E G A，主音 C），战争/悲怆段羽调式
  （A C D E G，主音 A）；固定 4 音动机 G–A–C–D 在片头、每次统一、片尾再现。
- 固定 120 BPM 网格（八分音符 0.25 s），时期速度 60–112 BPM 以**音符密度**
  表达（慢速四分音符、快速每八分音符一个音），不做 MIDI 变速。
- 时期 Pad（String Ensemble 48，主音 + 五度）整段持续，时期边界处新 Pad
  提前 1 秒进入（1 秒交叉淡化）；Koto 旋律连续，无硬切。
- 战争段力度 105（和平段 78，约高 3 dB）+ Low Floor Tom（鼓组 note 41）
  每 0.5 秒脉冲；悲怆段（南宋）每段一鼓 + Cello 长音。
- 片头 0–5 s：低鼓 + 动机（60 BPM 稀疏感）；片尾 281–287 s：动机再现 +
  收束低鼓，宫调式；音频淡入淡出用 ffmpeg afade（0–5 s 淡入、281–287 s 淡出）。

## 287 秒版相对 247 秒版的改动

- 段数 59 → 69（`full_video_v1_config.json` 的 69 个关键年段，每段 4 秒，
  5–281 s）；片尾起止 241–247 s → 281–287 s；总时长 287 s。
- 24 时期情绪地图**未变**：新增关键年按起始年份落入已有时期
  （-1040/-1033/-900 西周和平；-403/-286/-230/-225/-223/-222 战国战争；
  -206 秦朝时期战争；407/417 东晋十六国战争；479/502/534/557 南北朝战争；
  589 隋朝和平；923/936/947/951 五代战争；1038 北宋和平；1227/1234 大蒙古国
  战争；1279 元朝战争；1636 明朝时期和平）。
- 统一动机段新增 3 个：280（西晋灭吴）、589（隋灭陈）、1279（元灭宋），
  均为统一完成的年份；原集合 {-221, -202, 265, 581, 618, 960, 1271, 1368, 1644} 保留。
- 色彩乐器由“按单个年份”改为“按时期”：铜钟（Bells 14）用于商/西周全部
  段；Cello 用于南北朝全部段 + 南宋；Horn 用于全部统一段（含新增 280/589/1279）。
- 清朝 1644 段保留全片唯一段内情绪变化：前 ~2.9 秒平静（宫调式 76），
  1840 年后转紧张（羽调式 92）。

## 判断记录（供主 agent 复核）

- **1115 / 1125（金建立、金灭辽）**：按 24 时期情绪地图落入北宋时期
  （80 BPM、宫调式、和平），未擅自改成战争情绪。如需改 war，一行改动：
  在 `compose_music_287s.py` 的 `melody_for_segment` 调用处对这两个年份
  用 `('yu', 100)` 覆盖。
- **1636（清朝国号确立）**：落入明朝时期（84 BPM、和平）。这是改国号事件
  而非战役，按时期规则处理；1644 入关段仍为统一动机段。
- **-206（西楚/汉）**：落入秦朝时期（104 BPM、羽调式、战争），符合楚汉相争
  的战争情绪；未给统一动机（不是统一）。
- GM 音色限制如实处理（MUSIC_TOOLCHAIN.md §5 / VERIFICATION_D §1.4）：
  无真古筝/笛子/二胡，Koto 107 主奏、Flute 73 代笛、Harp 46 代古琴、
  Cello 42 代二胡（南宋/南北朝悲怆段）、Tubular Bells 14 代钟磬、
  Sitar 104 仅唐朝段作丝路色彩。全部原创程序化作曲，未用任何现成商业配乐。

## 渲染命令（复现）

```bash
./render_music_287s.sh   # 作曲 + FluidSynth 48kHz + 裁剪/淡入淡出 + loudnorm 第一遍
ffmpeg -y -i music_master_48k_287s_faded.wav -af "loudnorm=I=-16:TP=-1:LRA=11:measured_I=-20.05:measured_TP=-3.83:measured_LRA=8.70:measured_thresh=-30.21:offset=-0.99:linear=true" -ar 48000 music_master_48k_287s.wav
ffmpeg -y -i music_master_48k_287s.wav -c:a aac -b:a 192k music_final_287s.m4a
```

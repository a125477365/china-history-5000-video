# Audio sample (2026-11-29, for the user to listen to)

- `liubei_sample.mp3` (31 s) — the sample: Liu Bei's quote + guqin-like music.
- Quote: 刘备 "勿以恶小而为之，勿以善小而不为。" — real, from his deathbed
  testament, 《三国志·蜀书·先主传》 (223 CE). Voice: TTS sample voice
  (avocado_v2:TruthTeller, calm/wise male) — a DIRECTION sample only.
  The final full-video quote voice will be a CosyVoice character voice
  (Windows server, currently off).
- Music: locally synthesised Karplus-Strong plucked strings, pentatonic
  (gong mode on A) + low A2 drone, calm/sparse. A DIRECTION sample for the
  self-generated background music (not a commercial track).
- Mix: music ducked under the voice (sidechain-style envelope in numpy),
  voice at 3.0 s, peak -1 dB.
- Scripts: `gen_music.py` (music), `mix_sample.py` (mix).
- User decision 2026-11-29 19:43: trial stays silent; music + quotes are
  full-video only.

## v2 (2026-11-29 20:11) — CosyVoice Chinese model, male voice
- User rejected v1: the TTS voice (TruthTeller, English model) sounded like a foreigner speaking Chinese.
- v2 uses CosyVoice3-0.5B (Chinese voice model) on the Windows server (user powered it on 20:00).
- Reference: CosyVoice asset cross_lingual_prompt.wav — male voice (median F0 148 Hz, confirmed by pitch analysis; the zero_shot_prompt.wav is female, 273 Hz). No preset SFT speakers exist in this model (no spk2info.pt), so cross-lingual cloning from the male asset was used.
- Generation: inference_cross_lingual, speed 0.9 (measured, elderly pace), text + '<|endofprompt|>' (required by CosyVoice3). Output liubei_quote_cosyvoice.wav: 5.10 s, 24 kHz, float32, peak -0.1 dB, median F0 132 Hz (male).
- Mix (mix_sample_v2.py): same guqin music bed x0.35, ducked to x0.35 during voice, voice at 3.0 s at natural level (no boost — CosyVoice is already loud), peak normalised to -1 dB. Result liubei_sample_v2.mp3: 31.0 s, voice region -22.3 dB, music-only region -38.0 dB.
- Note: the male reference is an English speaker's voiceprint; CosyVoice's Chinese training drives the pronunciation, so it should sound like a native Chinese speaker with a male voice — but the user must judge by ear.

## v3 (2026-11-29 20:23) — CosyVoice + native Chinese male reference
- User rejected v2: still sounded like a foreigner. Root cause: the v2 male reference was an English speaker (CosyVoice cross-lingual asset), so the accent carried over.
- v3 reference: native Chinese male speaker from Mozilla Common Voice (CC0), via HuggingFace jeshica/TTS-Multilingual-Test-Set (a voice-cloning test set). File speaker/chinese/chinese_male/common_voice_zh-CN_41581691.mp3 (14.0 s), transcript from speaker/prompt_text.txt ("语音识别是实现人机交互的一种重要途径..."). Verified male by pitch (median F0 111 Hz, deeper than v2's 148 Hz English ref).
- Generation: CosyVoice3 zero-shot on the Windows server, speed 0.9, text + '<|endofprompt|>'. Output liubei_quote_cosyvoice_v3.wav: 4.84 s, 24 kHz, peak -3.0 dB, median F0 120 Hz (male). Reference kept at D:\muse2\chinese_male_ref_16k.wav and locally as chinese_male_ref_16k.wav.
- Mix (mix_sample_v3.py): same guqin bed x0.35, ducked during voice, voice x1.2 at 3.0 s, peak normalised to -1 dB. Result liubei_sample_v3.mp3: 31.0 s.

## v4a / v4b (2026-11-29 20:33) — "baqi" (commanding) variants
- User said v3 sounds Chinese but lacks 霸气 (dominance/majesty).
- Same native Chinese male reference as v3, but via CosyVoice3 inference_instruct2 with style instructions + slower speed:
  - v4a: instruct "用威严霸气的语气说话，声音低沉有力", speed 0.85 → 10.20 s, peak -1.1 dB, F0 119 Hz.
  - v4b: instruct "像一位帝王一样威严地说，语气坚定，字字有力", speed 0.9 → 14.52 s, peak -3.3 dB, F0 118 Hz.
- Both are much slower/more deliberate than v3 (4.84 s). Mixed as liubei_sample_v4a.mp3 / liubei_sample_v4b.mp3 (31.0 s each, voice at 3.0 s, same guqin bed).
- Note: the VM restarted during this run and wiped /root/.ssh/ again; key/config/known_hosts restored from /home/hatch/.ssh/ before retrying (recurring issue, see MEMORY.md).

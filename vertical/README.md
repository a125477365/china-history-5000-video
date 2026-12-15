# 竖屏版（1080×1920）

把横屏中国五千年改成手机竖屏版的代码，2026-12-10 完成并发布抖音《一张地图看懂中国五千年（竖屏版）》08:42。

- `vertical_engine.py`：竖屏引擎，导入根目录 `timeline_engine` 复用疆域/标签/时间轴/君王数据，注入竖屏版式。版式：地图 y0–980（按高亮国家 bbox 动态切镜放大，封顶约 1.46 倍）、时间轴色带高 330px、君王列表下方；时期标题避刘海（中心 y170）、年份小字在地图中下、君王字幕其下；无片头，第一帧直接地图；无播放头三角形。
- `render_chunk_v3.py`：v3 全片分片渲染（5 路并行 NVENC，12528 帧/522 秒），拼接后加原音轨剪前 5 秒。
- `render_chunk.py` / `trial_render.py` / `trial_v3.py`：早期分片与试帧脚本。

依赖大文件（不在 GitHub）：`dataset/state_polygons.json`、`dataset/territory_overlays.json`、原音轨。渲染环境：Windows + Python 3.12 + ffmpeg NVENC，须 `PYTHONUTF8=1`。
发布规则见根目录 RULES.md 第 13 节（必须写章节）。

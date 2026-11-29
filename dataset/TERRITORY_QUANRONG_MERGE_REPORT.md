# 犬戎多边形合并报告

Merged `dataset/territory_quanrong_fixes.json` into `dataset/state_polygons.json` (NEW entry only; no existing entry modified).

Backup: `state_polygons_pre_quanrong_merge.json`.

- 犬戎 (-771..-771): base geometry 1.03 deg², 单一 Polygon, 中心 (108.274, 34.851)，由 10 个县拼成：泾阳县、淳化县、旬邑县、长武县、彬州市、永寿县、礼泉县、乾县、麟游县、三原县（adcode 610423/610430/610429/610428/610482/610426/610425/610424/610329/610422，今陕西泾渭一带，泾河、渭河北岸）。无 changes（仅 -771 一年）。
- 与 -771 年同时存在的西周王畿多边形、秦国（-900..-476）基底多边形重叠 0.00 deg²；完全落在犬方（-1250..-1046，陕西+甘肃两省）范围内，与“犬戎即犬方/畎夷之后”一致。
- state_polygons.json total: 441 → 442。merged_states.json 中独立国家总数相应为 421（420 + 犬戎），视频范围内 404（43 重要 + 361 地图-only）。

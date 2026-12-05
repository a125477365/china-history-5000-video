# 大修批几何最终核查 (2026-12-01)

- polygons total 446 -> 472; TM rows 443 -> 469
- 面积抽查: 53 项, 失败 0
- 点测试: 34/34 通过
- 新条目面积: 失败 0; 辽改名+911/913: PASS
- Engine 查表 (当前 merged): 缺失年份 [('魏国（战国）', ['魏国', -403, -225], -230), ('北魏', ['北魏', 386, 534], 451), ('唐朝', ['唐朝', 618, 907], 623)]; 缺失 polygon 源 [('其他甲骨文所见方国（未定位）', ['其他甲骨文所见方国（未定位）', -1250, -1046]), ('辽', ['辽', 907, 1125])]
- Engine 查表 (patch 后 merged): 缺失年份 []; 缺失 polygon 源 [('其他甲骨文所见方国（未定位）', ['其他甲骨文所见方国（未定位）', -1250, -1046])]; 未认领变化 0
- 真实 _full_video_data (patch 后 merged): 完成无报错, stats={'noop_changes_skipped': 4, 'regions': 765, 'states_drawn': 408, 'draw_order_edges': 1639, 'draw_order_edges_by_kind': {'CLIP': 713, 'CARVE': 176, 'TRIAL_V22': 48, 'SPECIAL': 2}, 'regions_in_draw_order': 765, 'lanes': 8, 'max_concurrent_important': 9}
- 真实 Engine 警告中涉本批国家: 7 条 (见 verify 输出; 晋系/中华民国 7 条为 1912 年截断既有警告, 与本批无关)

结论: 当前 merged 下 Engine 在魏国（战国）-230 处 KeyError (同型缺失另有 北魏 451、唐朝 623); 另辽 source_key 仍指旧 (辽,907,1125), Engine 会报 no polygon entry、辽全程不画 (警告, 不崩溃)。 协调员应用 merged_states_patch_bigfix.json (含辽 source_key 改名) 后四处全部消除, 真实 Engine 初始化完成无报错, 辽恢复绘制。

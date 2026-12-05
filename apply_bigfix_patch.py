"""Apply merged_states_patch_bigfix.json (36 items) + add the 22 missing
merged/all_states rows (21 Sui warlords + Japan 1895-1945) from
new_entries_geometry_spec.json. Reproducible; asserts current values
before every change. Run once.
"""
import json, hashlib, shutil, sys

PROJ = '/home/hatch/workspace/vibe-knowledge/china-history-5000'
REGION_MAP = [
    (['湖北省', '湖南省', '江西省', '安徽省', '江苏省', '浙江省', '福建省', '广东省', '广西壮族自治区', '台湾省'], '东南'),
    (['河南省', '山东省', '山西省', '河北省'], '中原'),
    (['陕西省', '甘肃省', '宁夏回族自治区', '青海省', '新疆维吾尔自治区'], '西北'),
    (['四川省', '重庆市', '贵州省', '云南省'], '西南'),
    (['内蒙古自治区', '辽宁省', '吉林省', '黑龙江省'], '北'),
]

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def region_for(provs):
    for group, reg in REGION_MAP:
        if any(p in group for p in provs):
            return reg
    return '中原'

def main():
    mp = f'{PROJ}/merged_states.json'
    ap = f'{PROJ}/dataset/all_states.json'
    shutil.copy(mp, mp + '.bak_before_patchapply')
    shutil.copy(ap, ap + '.bak_before_patchapply')
    print('backup sha merged:', sha(mp + '.bak_before_patchapply'))
    print('backup sha all_states:', sha(ap + '.bak_before_patchapply'))

    merged = json.load(open(mp))
    allst = json.load(open(ap))
    patch = json.load(open(f'{PROJ}/merged_states_patch_bigfix.json'))
    spec = json.load(open(f'{PROJ}/new_entries_geometry_spec.json'))
    tm = json.load(open(f'{PROJ}/dataset/territory_map.json'))
    spec_by_key = {e['merged_key']: e for e in spec['entries']}
    tm_by_key = {(r['name'], r['start']): r for r in tm['states']}

    states = merged['states']
    def find_row(name, start=None):
        cands = [s for s in states if s['name'] == name]
        if start is not None:
            cands = [s for s in cands if s['start'] == start]
        assert len(cands) == 1, f'{name} start={start}: found {len(cands)}'
        return cands[0]

    def use_for(row, source_key=None):
        uses = row['polygons']['use']
        if source_key is not None:
            uses = [u for u in uses if u['source_key'] == source_key]
            assert len(uses) == 1, f'use {source_key}: found {len(uses)}'
            return uses[0]
        assert len(uses) == 1, f"{row['name']}: {len(uses)} use entries"
        return uses[0]

    # ---- items 0-9: changes_used sync ----
    # 0 唐朝: remove 623, add 622
    u = use_for(find_row('唐朝'))
    assert 623 in u['changes_used'] and 622 not in u['changes_used']
    u['changes_used'] = sorted([y for y in u['changes_used'] if y != 623] + [622])
    # 1 秦国 (second use, source_key [-770,-221]): add -230
    row = find_row('秦国')
    u = use_for(row, ['秦国', -770, -221])
    assert -230 not in u['changes_used']
    u['changes_used'] = sorted(u['changes_used'] + [-230])
    # 2 魏国(战国) -403..-225: remove -230
    row = find_row('魏国', -403)
    u = use_for(row)
    assert -230 in u['changes_used'], u['changes_used']
    u['changes_used'] = sorted([y for y in u['changes_used'] if y != -230])
    # 3 北魏: remove 451, add 469/498/505
    u = use_for(find_row('北魏'))
    assert 451 in u['changes_used']
    u['changes_used'] = sorted([y for y in u['changes_used'] if y != 451] + [469, 498, 505])
    # 4 梁: add 505
    u = use_for(find_row('梁'))
    assert 505 not in u['changes_used']
    u['changes_used'] = sorted(u['changes_used'] + [505])
    # 5 后秦: add 400
    u = use_for(find_row('后秦'))
    assert 400 not in u['changes_used']
    u['changes_used'] = sorted(u['changes_used'] + [400])
    # 6 明郑（东宁）: add 1662
    u = use_for(find_row('明郑（东宁）'))
    assert 1662 not in u['changes_used']
    u['changes_used'] = sorted(u['changes_used'] + [1662])
    # 7 后梁: add 910
    u = use_for(find_row('后梁'))
    assert 910 not in u['changes_used']
    u['changes_used'] = sorted(u['changes_used'] + [910])
    # 8 晋: add 910
    u = use_for(find_row('晋'))
    assert 910 not in u['changes_used']
    u['changes_used'] = sorted(u['changes_used'] + [910])
    # 9 辽: source_key 907 -> 916
    row = find_row('辽')
    u = use_for(row)
    assert u['source_key'] == ['辽', 907, 1125], u['source_key']
    assert u['applies_to'] == [916, 1125]
    u['source_key'] = ['辽', 916, 1125]
    print('items 0-9 applied')

    # ---- items 10-31: 22 new merged + all_states rows ----
    new_keys = [it['state'] for it in patch[10:32]]
    assert len(new_keys) == 22, len(new_keys)
    for key in new_keys:
        en = spec_by_key[key]
        sk = next(it['source_key'] for it in patch[10:32] if it['state'] == key)
        start, end = en['start'], en['end']
        tm_row = tm_by_key.get((sk[0], sk[1]))
        assert tm_row is not None, f'TM row missing for {sk}'
        provs = en['territory_provinces']
        region = region_for(provs)
        merged_row = {
            'merged_key': key,
            'name': key,
            'start': start, 'end': end,
            'intervals': [[start, end]],
            'kind': 'map-only',
            'in_video_range': True,
            'founder': en['founder'],
            'capital': en['capital'],
            'territory': en['territory'],
            'territory_provinces': provs,
            'region': region,
            'sources': [{'name': key, 'start': start, 'end': end,
                         'period_file': '新增条目（2026-12-01大修批）'}],
            'notes': [en['notes'] + ' 来源：' + en['source'] + '。',
                      '只地图标注，不进时间轴、不介绍、无君主表（2026-12-01大修批新增地图-only条目）。'],
            'ruling': '新增地图-only条目（2026-12-01大修批）。',
            'territory_map': {
                'coverage': 'full',
                'coverage_note': '新增映射行，覆盖全部年份。',
                'source_rows': [{
                    'name': tm_row['name'], 'start': start,
                    'source_entry_end': end, 'kind': tm_row['kind'],
                    'units': tm_row['units'], 'note': tm_row['note'],
                }],
            },
            'polygons': {
                'combine': 'single entry: base as-is (no changes).',
                'use': [{
                    'source_key': sk, 'applies_to': [start, end],
                    'role': 'base as-is', 'changes_used': [],
                    'changes_ignored': [],
                }],
                'notes': [],
            },
        }
        states.append(merged_row)
        allst['states'].append({
            'name': key, 'start': start, 'end': end,
            'founder': en['founder'], 'capital': en['capital'],
            'territory': en['territory'],
            'territory_provinces': provs, 'region': region,
            'notes': '新增条目（2026-12-01大修批）。' + en['notes'] + ' 来源：' + en['source'] + '。只地图标注，不进时间轴、不介绍、无君主表。',
        })
    print('22 new rows added')

    # ---- items 32-35: verify the 4 already-in-merged rows ----
    for it in patch[32:36]:
        row = find_row(it['state'])
        u = use_for(row, it['source_key'])
        assert u['changes_used'] == [], (it['state'], u['changes_used'])
    print('items 32-35 verified (already in merged, changes_used [])')

    # ---- counts ----
    merged['counts'] = {'total': 449, 'in_video_range_-2600_1912': 432,
                        'important_in_range': 56, 'map_only_in_range': 376,
                        'out_of_range_after_1912': 17}
    merged['counts_reconciliation'] = merged.get('counts_reconciliation', '') + \
        '2026-12-01大修批（几何 patch）：+ 隋末群雄 21 国 + 日本（1895–1945）1 国 = 449行；视频范围内 432行 = 56重要 + 376地图-only；范围外 17行不变。'
    allst['total'] = 470

    json.dump(merged, open(mp, 'w'), ensure_ascii=False, indent=1)
    open(mp, 'a').write('\n')
    json.dump(allst, open(ap, 'w'), ensure_ascii=False, indent=1)
    open(ap, 'a').write('\n')
    print('merged rows:', len(merged['states']), 'all_states rows:', len(allst['states']), 'total field:', allst['total'])
    print('new merged sha:', sha(mp))
    print('new all_states sha:', sha(ap))

if __name__ == '__main__':
    main()

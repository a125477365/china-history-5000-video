"""Fix D2 — 刘宋贵州缺口续补 (coordinator smoke verification, 2026-12-01).

Fix D (28 县, 遵义/铜仁) 渲染复核发现洞只填了一半: 贵州中南部/西部
仍有裸地 (黔南/黔西南/安顺/六盘水/毕节/黔东南/铜仁东缘/贵阳)。
全省框 (103.5-109.6E, 24.5-29.3N) 148 县, Fix D 后仍缺 60 县, 且
60 县在 423 年均不属他国 (点测试)。按《宋书·州郡志》宁州
(牂牁/平夷/朱提/兴古郡)、黔中郡/武陵郡、益州江阳郡, 贵州全境
420-479 年属刘宋 (谭其骧刘宋图亦然); 洞在刘宋疆域内部, 并入只
填洞、不改他国边界。并入 base + 423/443/451/469 四版 (与 Fix D
的 28 县并集, 幂等)。
"""
import json, hashlib, shutil
from shapely.geometry import shape, Point, mapping
from shapely.ops import unary_union

PROJ = '/home/hatch/workspace/vibe-knowledge/china-history-5000'
P = f'{PROJ}/dataset/state_polygons.json'
CC = f'{PROJ}/china_counties_all.json'

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

COUNTIES = ['七星关区', '万山区', '三穗县', '三都水族自治县', '丹寨县',
            '乌当区', '云岩区', '从江县', '修文县', '六枝特区',
            '关岭布依族苗族自治县', '兴义市', '兴仁市', '册亨县',
            '凯里市', '剑河县', '南明区', '台江县', '大方县', '天柱县',
            '威宁彝族回族苗族自治县', '安龙县', '平坝区', '平塘县',
            '惠水县', '普安县', '普定县', '晴隆县', '望谟县',
            '松桃苗族自治县', '榕江县', '水城区', '清镇市', '独山县',
            '白云区', '盘州市', '碧江区', '福泉市',
            '紫云苗族布依族自治县', '纳雍县', '织金县', '罗甸县',
            '花溪区', '荔波县', '西秀区', '观山湖区', '贞丰县',
            '贵定县', '赤水市', '赫章县', '都匀市', '钟山区', '锦屏县',
            '镇宁布依族苗族自治县', '长顺县', '雷山县', '麻江县',
            '黄平县', '黎平县', '龙里县']

def main():
    assert len(COUNTIES) == 60, len(COUNTIES)
    shutil.copy(P, P + '.bak_before_liu_song_hole_fix2')
    print('backup sha:', sha(P + '.bak_before_liu_song_hole_fix2'))
    poly = json.load(open(P))
    pol = {(e['name'], e['start'], e['end']): e for e in poly['states']}
    cc = json.load(open(CC))
    cn = {f['properties']['name']: shape(f['geometry'])
          for f in cc['features'] if f.get('properties', {}).get('name')}
    missing = [n for n in COUNTIES if n not in cn]
    assert not missing, f'counties missing: {missing}'
    add = unary_union([cn[n] for n in COUNTIES])
    print(f'60 县并集面积: {add.area:.2f}')
    e = pol[('刘宋', 420, 479)]
    old_base = shape(e['geometry'])
    new_base = old_base.union(add)
    e['geometry'] = mapping(new_base)
    print(f'刘宋 base: {old_base.area:.2f} -> {new_base.area:.2f} (+{new_base.area - old_base.area:.2f})')
    for y in (423, 443, 451, 469):
        c = next(c for c in e['changes'] if c['year'] == y)
        old = shape(c['geometry'])
        new = old.union(add)
        c['geometry'] = mapping(new)
        print(f'刘宋 {y}: {old.area:.2f} -> {new.area:.2f} (+{new.area - old.area:.2f})')
    nb = shape(e['geometry'])
    for pt, nm in [((105.8, 26.5), '黔南(都匀)'), ((104.9, 25.1), '黔西南(兴义)'),
                    ((106.7, 26.6), '贵阳'), ((109.2, 27.7), '铜仁东(碧江)'),
                    ((105.9, 28.5), '赤水'), ((107.2, 27.7), '遵义/铜仁洞')]:
        assert nb.contains(Point(*pt)), f'{nm} not filled!'
    json.dump(poly, open(P, 'w'), ensure_ascii=False)
    open(P, 'a').write('\n')
    print('new state_polygons sha:', sha(P))

if __name__ == '__main__':
    main()

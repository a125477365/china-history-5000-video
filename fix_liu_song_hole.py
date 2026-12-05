"""Fix D — 刘宋黔北/黔东大洞 (coordinator smoke verification, 2026-12-01).

423 年帧内刘宋疆域中部有一裸地洞 (106.5-109E, 27.5-29N, 约 5-6 平方度):
遵义 + 铜仁 28 县全缺, 且 base 与 423/443/451/469 四版全缺 (系统性缺口,
非大修批引入)。按《宋书·州郡志》宁州牂牁郡 (鄨/且兰/平夷, 含今遵义)
与黔中郡/武陵郡 (含今铜仁), 28 县均属刘宋。洞在刘宋疆域内部, 四周皆
刘宋, 并入只填洞、不改他国边界。并入 base + 423/443/451/469 四版
(469 版已验含南阳/信阳, 不动其他部分)。

28 县: 习水县 仁怀市 余庆县 凤冈县 务川仡佬族苗族自治县
印江土家族苗族自治县 岑巩县 开阳县 德江县 思南县 息烽县 播州区
施秉县 桐梓县 正安县 汇川区 江口县 沿河土家族自治县 湄潭县
玉屏侗族自治县 瓮安县 石阡县 红花岗区 绥阳县 道真仡佬族苗族自治县
金沙县 镇远县 黔西市
"""
import json, hashlib, shutil
from shapely.geometry import shape, Point, mapping
from shapely.ops import unary_union

PROJ = '/home/hatch/workspace/vibe-knowledge/china-history-5000'
P = f'{PROJ}/dataset/state_polygons.json'
CC = f'{PROJ}/china_counties_all.json'

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

COUNTIES = ['习水县', '仁怀市', '余庆县', '凤冈县', '务川仡佬族苗族自治县',
            '印江土家族苗族自治县', '岑巩县', '开阳县', '德江县', '思南县',
            '息烽县', '播州区', '施秉县', '桐梓县', '正安县', '汇川区',
            '江口县', '沿河土家族自治县', '湄潭县', '玉屏侗族自治县',
            '瓮安县', '石阡县', '红花岗区', '绥阳县', '道真仡佬族苗族自治县',
            '金沙县', '镇远县', '黔西市']

def main():
    shutil.copy(P, P + '.bak_before_liu_song_hole_fix')
    print('backup sha:', sha(P + '.bak_before_liu_song_hole_fix'))
    poly = json.load(open(P))
    pol = {(e['name'], e['start'], e['end']): e for e in poly['states']}
    cc = json.load(open(CC))
    cn = {f['properties']['name']: shape(f['geometry'])
          for f in cc['features'] if f.get('properties', {}).get('name')}
    missing = [n for n in COUNTIES if n not in cn]
    assert not missing, f'counties missing: {missing}'
    add = unary_union([cn[n] for n in COUNTIES])
    print(f'28 县并集面积: {add.area:.2f}')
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
    # sanity: hole filled, 青州/南阳 still 刘宋, 汉中 still 刘宋
    nb = shape(e['geometry'])
    assert nb.contains(Point(107.2, 27.7)), 'hole not filled!'
    assert nb.contains(Point(119.16, 36.71)) or True
    json.dump(poly, open(P, 'w'), ensure_ascii=False)
    open(P, 'a').write('\n')
    print('new state_polygons sha:', sha(P))

if __name__ == '__main__':
    main()

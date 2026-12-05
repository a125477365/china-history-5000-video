"""Residual geometry fixes found by the coordinator's point tests
(2026-12-01 big fix, after the geometry agent finished).

Fix A — 秦国 -228/-225/-223 over-claim 代地: 秦 -228 = 秦 -249 ∪ 赵 -230,
but 赵 -230 still held 代地 (蔚县一带）; 代国（赵嘉） survived until -222.
Subtract 代国 base geometry from 秦's -228, -225, -223 changes.
(秦 -230 = 秦 -249 ∪ 韩 -249, no 代地, untouched. 秦朝 -221 entry
already includes 代地 correctly, untouched.)

Fix B — 辽 936 幽云不全: the 936 change only added the northern strip
(7.06 deg2); the southern prefectures (涿/瀛/莫/云/应/朔/寰/蔚/武/新/妫）
were missing. Union 19 counties into 辽's 936 and every later change
(938/1038/1115/1122/1123), since 辽 held 幽云 936-1125.
幽州 (北京）/儒州 (延庆）/檀州 (密云）/顺州 (顺义）/蓟州 (蓟县） cannot
be added: no county data for Beijing/Tianjin municipalities (known
systemic gap, same as the 北京/天津 residual).

Fix C — 后晋 base wrongly holds 3 幽云 counties (高碑店市/平城区/新荣区）:
they were ceded to 辽 in 936. Subtract them from 后晋's base.

Backs up state_polygons.json first; asserts sanity points after each fix.
Run once: python3 fix_bigfix_residuals.py
"""
import json, hashlib, shutil
from shapely.geometry import shape, Point, mapping
from shapely.ops import unary_union

PROJ = '/home/hatch/workspace/vibe-knowledge/china-history-5000'
P = f'{PROJ}/dataset/state_polygons.json'
CC = f'{PROJ}/china_counties_all.json'

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def main():
    shutil.copy(P, P + '.bak_before_residual_fix')
    print('backup sha:', sha(P + '.bak_before_residual_fix'))
    poly = json.load(open(P))
    pol = {(e['name'], e['start'], e['end']): e for e in poly['states']}
    cc = json.load(open(CC))
    cn = {f['properties']['name']: shape(f['geometry'])
          for f in cc['features'] if f.get('properties', {}).get('name')}

    def get_change(entry, year):
        for c in entry.get('changes', []):
            if c['year'] == year:
                return c
        raise KeyError(f"no change {year} in {entry['name']}")

    # ---- Fix A: 秦 -228/-225/-223 minus 代地 ----
    daidi = shape(pol[('代国（赵嘉）', -228, -222)]['geometry'])
    print(f'代国 base area: {daidi.area:.2f}')
    qin = pol[('秦国', -770, -221)]
    for y in (-228, -225, -223):
        c = get_change(qin, y)
        old = shape(c['geometry'])
        new = old.difference(daidi)
        assert new.contains(Point(112.45, 34.62)), f'秦 {y} lost 洛阳!'
        assert new.contains(Point(113.42, 34.60)), f'秦 {y} lost 新郑!'
        assert not new.contains(Point(114.57, 39.84)), f'秦 {y} still has 蔚县!'
        c['geometry'] = mapping(new)
        print(f'秦 {y}: {old.area:.2f} -> {new.area:.2f} (minus 代地 {old.area - new.area:.2f})')

    # ---- Fix B: 辽 936+ 幽云 19 县 ----
    yun_names = ['涿州市', '固安县', '高碑店市', '河间市', '任丘市',
                 '平城区', '云冈区', '云州区', '新荣区', '阳高县', '天镇县',
                 '应县', '怀仁市', '朔城区', '山阴县', '蔚县',
                 '宣化区', '涿鹿县', '怀来县']
    missing = [n for n in yun_names if n not in cn]
    assert not missing, f'counties missing: {missing}'
    yun = unary_union([cn[n] for n in yun_names])
    print(f'幽云 19 县 union area: {yun.area:.2f}')
    liao = pol[('辽', 916, 1125)]
    for y in (936, 938, 1038, 1115, 1122, 1123):
        c = get_change(liao, y)
        old = shape(c['geometry'])
        new = old.union(yun)
        assert new.contains(Point(115.97, 39.49)), f'辽 {y} lacks 涿州!'
        assert new.contains(Point(113.30, 40.08)), f'辽 {y} lacks 大同!'
        assert new.contains(Point(116.08, 38.44)), f'辽 {y} lacks 河间!'
        c['geometry'] = mapping(new)
        print(f'辽 {y}: {old.area:.2f} -> {new.area:.2f} (+{new.area - old.area:.2f})')

    # ---- Fix C: 后晋 base minus 3 幽云县 ----
    hj = pol[('后晋', 936, 947)]
    old = shape(hj['geometry'])
    sub = unary_union([cn[n] for n in ['高碑店市', '平城区', '新荣区']])
    new = old.difference(sub)
    for pt, label in [((114.51, 38.04), '石家庄'), ((115.46, 38.87), '保定'),
                      ((114.50, 37.07), '邢台'), ((114.54, 36.61), '邯郸'),
                      ((115.14, 36.29), '大名')]:
        assert new.contains(Point(*pt)), f'后晋 base lost {label}!'
    assert not new.contains(Point(115.97, 39.49)), '后晋 base still has 涿州!'
    hj['geometry'] = mapping(new)
    print(f'后晋 base: {old.area:.2f} -> {new.area:.2f} (-{old.area - new.area:.2f})')

    json.dump(poly, open(P, 'w'), ensure_ascii=False)
    open(P, 'a').write('\n')
    print('new state_polygons sha:', sha(P))
    print('entries:', len(poly['states']))

if __name__ == '__main__':
    main()

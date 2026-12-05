"""Fix D3 — 刘宋继承者贵州缺口 (南齐/梁/陈) (coordinator, 2026-12-01).

Fix D/D2 补刘宋贵州 (88 县) 后, 点测试发现同一缺口沿承续线下延:
南齐 479、梁 502、陈 557 四探点全缺; 隋 581 亦缺 (但 581 年贵州
属陈, 不归隋, 故不补隋 581; 隋 589 版已含贵州, 无缺失)。唐 618
 base 亦缺, 但唐 618 基底属四川/巴蜀残留问题 (待用户定夺), 不动。
南齐/梁/陈皆置宁州/黔中郡, 贵州全境属之 (谭其骧南朝图)。
做法: 对南齐 base、梁 base+505/534/535/554、陈 base+573/577/578,
逐版并入贵州框内缺失且不属他国 (当年) 的县 (幂等并集)。
"""
import json, hashlib, shutil
from shapely.geometry import shape, Point, mapping
from shapely.ops import unary_union

PROJ = '/home/hatch/workspace/vibe-knowledge/china-history-5000'
P = f'{PROJ}/dataset/state_polygons.json'
CC = f'{PROJ}/china_counties_all.json'
MERGED = f'{PROJ}/merged_states.json'

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

TARGETS = [('南齐', 479, [479]), ('梁', 502, [502, 505, 534, 535, 554]),
           ('陈', 557, [557, 573, 577, 578])]

def main():
    shutil.copy(P, P + '.bak_before_liu_song_successors_fix')
    print('backup sha:', sha(P + '.bak_before_liu_song_successors_fix'))
    poly = json.load(open(P))
    merged = json.load(open(MERGED))
    pol = {(e['name'], e['start'], e['end']): e for e in poly['states']}
    cc = json.load(open(CC))
    cn = {f['properties']['name']: shape(f['geometry'])
          for f in cc['features'] if f.get('properties', {}).get('name')}
    guizhou = {nm: g for nm, g in cn.items()
               if 103.5 <= g.centroid.x <= 109.6
               and 24.5 <= g.centroid.y <= 29.3}
    print(f'贵州框内县: {len(guizhou)}')

    def geom_at(use, y):
        e = pol.get(tuple(use['source_key']))
        if e is None:
            return None
        g = shape(e['geometry']) if e.get('geometry') else None
        ch = {c['year']: c['geometry'] for c in e.get('changes', [])}
        for cy in sorted(use.get('changes_used', [])):
            if cy <= y and cy in ch:
                g = shape(ch[cy])
        return g

    def owners_at(lon, lat, y, exclude):
        pt = Point(lon, lat)
        out = []
        for s in merged['states']:
            if s['name'] in exclude:
                continue
            if not any(a <= y < b for a, b in s['intervals']):
                continue
            for use in s.get('polygons', {}).get('use', []):
                g = geom_at(use, y)
                if g is not None and g.contains(pt):
                    out.append(s['name'])
                    break
        return out

    for name, start, versions in TARGETS:
        e = pol[(name, start, {'南齐': 502, '梁': 557, '陈': 589}[name])]
        ch = {c['year']: c['geometry'] for c in e.get('changes', [])}
        for y in versions:
            g = shape(e['geometry']) if y == start else shape(ch[y])
            add_names = []
            for nm, cg in sorted(guizhou.items()):
                c = cg.centroid
                if g.contains(c):
                    continue
                if owners_at(c.x, c.y, y, exclude={name}):
                    continue
                add_names.append(nm)
            if not add_names:
                print(f'{name} {y}: 无缺失')
                continue
            add = unary_union([guizhou[nm] for nm in add_names])
            new = g.union(add)
            if y == start:
                e['geometry'] = mapping(new)
            else:
                next(c for c in e['changes']
                     if c['year'] == y)['geometry'] = mapping(new)
            print(f'{name} {y}: +{len(add_names)} 县 '
                  f'{g.area:.2f} -> {new.area:.2f} (+{new.area - g.area:.2f})')
    json.dump(poly, open(P, 'w'), ensure_ascii=False)
    open(P, 'a').write('\n')
    print('new state_polygons sha:', sha(P))

if __name__ == '__main__':
    main()

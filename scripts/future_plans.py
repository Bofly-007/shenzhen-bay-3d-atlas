"""Build the five ZTE lots from the September 2026 plan published on October 8.

The plan is scanned, north down. Local east/north coordinates are fitted to
1, 3 and 5, never interpreted as cadastral coordinates. The 90.40 and 103.40
dimensions on the long sides of 2 and 4 are lengths, not tower heights.
"""
import csv
import json
from pathlib import Path

import numpy as np
import shapely as sp
from shapely.geometry import LineString, Polygon, box

from atlas2_audit import data, shape
from atlas2_sites import facade, material, parts, rim, slab, tree
from build_directory_atlas import OUT, ROOT, combine, read_glb, register
from replace_mapped_parts import _array
from scene import Scene
from yuehai_streets import flat, surface

WORK = ROOT / 'dist/future-plans'
REPORT = OUT / '未来全景复核'
PLAN = 'https://www.szns.gov.cn/nsqzjj/attachment/1/1754/1754036/13009084.pdf'
NOTICE = 'https://www.szns.gov.cn/nsqzjj/gkmlpt/content/13/13009/post_13009084.html'
OLD = 'https://toutiao.szhome.com/detail/384748.html'
WORKS = 'https://m.thepaper.cn/newsDetail_forward_31301679'
PREFIX = 'Buildings/Registered HQ design/'
PUBLIC = 'Landscape/ZTE public realm'
STREETS = 'Streets/ZTE plan'
EAST = 'Landscape/Super headquarters gardens/East school'
RETIRED = {'Landscape/ZTE site works', 'Landscape/Shenwan grounds/OPPO east yards',
           'Projects/Masterplan/Illustrative offices'}
CODES = ('B2769', 'H0702', 'B2768', 'H0704', 'H0101')
NAMES = dict(zip(CODES, ('1栋（办公及酒店主塔）', '2栋（北街坊）', '3栋（办公楼）',
                         '4栋（中街坊）', '5栋（深圳潮 Shenzhen Wave 总部与展厅）')))
# New buildings share a roof deck around an open lane. The earlier image of
# the plan has a clearer roof key. Coordinates below are traced roof groups
# (left, top, right, bottom) in its 697 x 809 north-up image.
ROOFS = {
    'H0702': ((341, 158, 374, 187), (380, 157, 413, 186), (419, 153, 451, 191),
              (457, 139, 479, 184), (487, 135, 524, 165), (510, 173, 536, 202),
              (505, 211, 536, 244), (489, 252, 527, 282), (446, 234, 479, 262),
              (443, 268, 480, 285), (386, 244, 415, 280), (357, 238, 378, 281),
              (326, 238, 350, 282)),
    'H0704': ((337, 383, 353, 410), (361, 369, 383, 410), (393, 367, 414, 410),
              (443, 364, 475, 388), (490, 361, 527, 387), (506, 396, 534, 427),
              (510, 446, 531, 476), (496, 481, 528, 508), (463, 462, 483, 507),
              (426, 471, 454, 502), (384, 472, 411, 503), (351, 459, 376, 507),
              (318, 486, 343, 508), (297, 445, 325, 471)),
}


def blocks():
    # Openings are the two longitudinal spaces visible inside the roof rows.
    north = Polygon([(2941, 665), (2943, 663), (3028, 663), (3031.4, 666.4),
                     (3031.4, 724), (3027.4, 728), (2986, 728), (2986, 720),
                     (2941, 720)])
    lane = LineString([(2966, 692), (2992, 692), (3000, 696), (3002, 696)]).buffer(5.4)
    middle = Polygon([(2934, 574), (2937, 571), (3034, 571), (3037.4, 574.4),
                      (3037.4, 636), (3034.4, 639), (2952, 639), (2934, 621)])
    court = box(2964, 596, 3001, 610).union(box(3008, 596, 3016, 610).buffer(1.12))
    return {'H0702': north.difference(lane), 'H0704': middle.difference(court)}


def trading_street(s, code, outline):
    g = PREFIX + code
    # The two-storey mass and mechanical screens have estimated heights.
    # Keep a setback below the eaves. The glazing follows the inner lane too.
    base = outline.buffer(-1.28, join_style='mitre')
    slab(s, g+'/Colonnade glazing', 'reveal', base, .2, 7.48)
    facade(s, g+'/Colonnade glazing', base, 2.32, 7.27, 2.55)
    slab(s, g+'/Public deck', 'stone', outline, 7.44, 8.03)
    rim(s, g+'/Public deck', outline, 8.03, 'trim', .19, .68)
    for loop in (outline.exterior, *outline.interiors):
        rail = LineString(loop)
        for i in range(round(rail.length/6)):
            p = rail.interpolate(i*6)
            s.box(g+'/Columns', 'Bay2 stone', p.x, p.y, .2, .43, .43, 7.28)
    # Fit the more legible 2023 roof image to the dimensions and chamfers
    # on the later permit. The north-west diagonal of 4 must remain open.
    left, bottom, right, top = outline.bounds
    u, v, w, h = (320, 133, 221, 157) if code == 'H0702' else (293, 356, 252, 159)
    def point(x, y):
        return left+(x-u)*(right-left)/w, top-(y-v)*(top-bottom)/h
    deck = outline.buffer(-.98, join_style='mitre')
    roofs = []
    for x, y, X, Y in ROOFS[code]:
        module = box(*point(x, Y), *point(X, y)).intersection(deck)
        assert module.area > 9
        roofs.append(module)
        upper = module.buffer(-.38, join_style='mitre')
        slab(s, g+'/Shops', 'glaze', upper, 8.03, 12.78)
        facade(s, g+'/Shops', upper, 8.12, 12.66, 1.97)
        slab(s, g+'/Eaves', 'tile', module, 12.78, 13.2)
        rim(s, g+'/Eaves', module, 13.2, 'stone', .21, .47)
        cap = module.buffer(-1.37, join_style='mitre')
        if cap.area > 12:
            slab(s, g+'/Roof screens', 'rail', cap, 13.2, 14.2)
            for yy in np.arange(cap.bounds[1]+.6, cap.bounds[3], 1.21):
                strip = box(cap.bounds[0], yy, cap.bounds[2], yy+.22)
                flat(s, g+'/Roof screens', 'trim', strip.intersection(cap), 14.25)
    setback = sp.union_all(roofs).buffer(.52).intersection(deck)
    flat(s, g+'/Paving', 'deck', setback.difference(sp.union_all(roofs)), 8.074)


def approaches(s, plans, district):
    # White Stone branch streets 4 and 5 are absent from the older road layer.
    # Widths are estimates within the two 12 m street reservations.
    region = box(2840, 451, 3071, 757)
    existing = surface(district, 'road', region.bounds)
    built = sp.union_all([p for p in plans.values() if p.intersects(region)])
    links = [box(2858, 645, 3059, 653), box(2858, 555.8, 3059, 563.8),
             box(3052, 461, 3060, 751), box(2854, 459, 2862, 647)]
    road = sp.union_all(links).difference(existing)
    assert len(list(parts(road.union(existing)))) < len(list(parts(existing)))
    assert not road.intersects(built), road.intersection(built)
    ground = box(2862, 471, 3052, 742).difference(road.union(built))
    flat(s, PUBLIC+'/Walks', 'path', ground, 2.21)
    flat(s, STREETS+'/Pavement', 'asphalt', road, 2.245)
    flat(s, STREETS+'/Kerb', 'trim', road.difference(road.buffer(-.22)), 2.28)
    for y in (649, 559.8):
        for x in range(2877, 3044, 9):
            flat(s, STREETS+'/Centre lines', 'edge', box(x, y-.09, x+4.6, y+.09), 2.294)
        for x in (2867, 3046):
            for i in range(-3, 4):
                flat(s, STREETS+'/Crossings', 'edge', box(x-2, y+i-.24, x+2, y+i+.24), 2.294)
    for x in (2858, 3056):
        for y in range(476, 740, 9):
            if x==2858 and y>630 or min(abs(y-w) for w in (649, 560)) < 11:
                continue
            flat(s, STREETS+'/Centre lines', 'edge', box(x-.09, y, x+.09, y+4), 2.294)
    # Public second-floor link from the east side of building 1 to building 2.
    # Limit it to the two lobby faces and leave the forecourt free below.
    hall = box(2923.6, 693.6, 2942.5, 698.3)
    slab(s, PUBLIC+'/Public link', 'stone', hall, 7.44, 8.03)
    for y in [693.75, 698.15]:
        s.box(PUBLIC+'/Public link', 'Bay2 glaze', 2933.05, y, 8.03, 18.9, .13, 1.07)
        s.box(PUBLIC+'/Public link', 'Bay2 edge', 2933.05, y, 9.1, 18.9, .18, .12)
    # Keep plazas clear at the north-west station entrance and south exhibition hall.
    beds = sp.union_all([box(2868, 579, 2875, 630), box(2868, 675, 2875, 708),
                         box(2955, 734, 3026, 740), box(3042, 581, 3048, 626),
                         box(3038, 674, 3047, 724), box(2888, 474, 2958, 481),
                         box(2989, 474, 3033, 481), box(2952, 655.5, 3019, 660.4)])
    beds = beds.intersection(ground).difference(built.buffer(2.25))
    flat(s, PUBLIC+'/Planters', 'lawn', beds, 2.274)
    count = 0
    for p in parts(beds):
        x, y, X, Y = p.bounds
        for t in np.arange(3.6, max(X-x,Y-y)-2.4, 8.3):
            a, b = (x+t, (y+Y)/2) if X-x>Y-y else ((x+X)/2, y+t)
            if p.contains(sp.Point(a,b).buffer(2.13)):
                tree(s, PUBLIC+'/Planters', a, b, 2.28, 2.08, count)
                count += 1
    return dict(street_m2=round(road.area, 2), trees=count,
                street_building_overlap_m2=round(road.intersection(built).area, 3),
                paths_through_buildings_m2=round(ground.intersection(built).area, 3))


def vegetation_replacements(doc, blob):
    # Regional terrain remains below the new streets. Only retire the planted
    # strip that previously ran across the east edge of the site and its lanes.
    result = {}
    for mesh in doc['meshes']:
        if mesh['name'] != EAST:
            continue
        for prim in mesh['primitives']:
            if doc['materials'][prim['material']]['name'] not in {
                    'Bay2 stem','Bay2 leaf','Bay2 dark','Bay2 crown'}:
                continue
            faces = _array(doc, blob, prim['indices']).reshape(-1, 3)
            vertices = _array(doc, blob, prim['attributes']['POSITION'])
            # atlas2_sites.tree emits 20 stem triangles and 54 crown triangles.
            # Work per complete tree to avoid slicing overhanging branches.
            stem = doc['materials'][prim['material']]['name']=='Bay2 stem'
            batch = 20 if stem else 54
            x = vertices[faces, 0].reshape(-1, batch*3)
            keep = np.repeat((x.max(1)+x.min(1))/2 > 3065, batch)
            if not keep.all():
                result[prim['indices']] = faces[keep].tobytes()
    return result


def revise_heights(doc, blob):
    targets = {'B2769': 199.9, 'H0101': 59.8}
    for k, height in targets.items():
        group = [p['attributes'] for mesh in doc['meshes']
                 if mesh['name'].startswith(PREFIX+k+'/') for p in mesh['primitives']]
        old = max(doc['accessors'][attr['POSITION']]['max'][1] for attr in group)
        assert abs(old - (215 if k == 'B2769' else 59.9)) < .23, (k, old)
        factor = height / old
        for attr in group:
            pos = _array(doc, blob, attr['POSITION'])
            pos[:,1] *= factor
            a = doc['accessors'][attr['POSITION']]
            a['min'][1], a['max'][1] = float(pos[:,1].min()), float(pos[:,1].max())
            normals = _array(doc, blob, attr['NORMAL'])
            normals[:,1] /= factor
            normals /= np.maximum(1e-8, np.linalg.norm(normals, axis=1)[:,None])


def update_index(e, new):
    rows = {r[0]:r for r in e['cityIndex']}
    for k, poly in new.items():
        name = '中兴通讯总部 '+NAMES[k]
        ring = [list(r.coords)[:-1] for r in (poly.exterior, *poly.interiors)]
        register(e, [dict(id=k, name=name, type='商业配套', group=PREFIX+k,
                          x=poly.centroid.x, y=poly.centroid.y, h=14.25, min_h=.2,
                          bbox=list(poly.bounds), loops=ring, mode='总平面图与方案估绘',
                          evidence='南山区住建局公示总图一期地块及早期屋面图',
                          height_basis='按低层商业街的两层空间及屋面设备估高，正式高度待核',
                          roof='参考2023年屋面图分组，设备和局部退让估绘',
                          exterior='按2026年总图定位，保留中部开口。层数、檐高、檐下立柱及幕墙按商业街尺度估绘。',
                          source=PLAN)])
        e['hqAtlasProjects'][k] = PREFIX+k
        e['atlasStages'][k] = 2
    for k, h, note in [
        ('B2769', 199.9, '三期指标表及总图标注47层、199.90米。按总图调整原图鉴215米轮廓，斜冠、挑出段和分格按影像估绘。'),
        ('B2768', 83.8, '总图西侧中段为3栋。首层后退、层间遮阳、玻璃及屋面格架按影像估绘。'),
        ('H0101', 59.8, '二期5栋，总图标注9层，错动层片、穹顶格网和架空层依据深圳潮方案估绘。')]:
        r = rows[k]
        r[1] = '中兴通讯总部 '+NAMES[k]
        r[5] = h
        r[11:13] = ['总图与设计方案','2026年10月南山区住建局公示总图，立面参照方案与影像']
        e['metrics'][k][3] = f'南山区住建局公示总图标注 {h:.2f} 米'
        e['metrics'][k][5] = note
    for k in CODES:
        e['evidenceGrades'][k] = '总图定位 · 高度与立面估绘' if k in new else '总图标高 · 立面估绘'
        refs = [PLAN, NOTICE, OLD, WORKS, *e['revisionSources'].get(k,'').split(' | ')]
        e['revisionSources'][k] = ' | '.join(dict.fromkeys(filter(None, refs)))


def update_tables(doc, directory):
    e = doc['extras']
    records = {r[0]:r for r in e['cityIndex']}
    for i, name in enumerate(('建筑部件清单.csv', '逐栋尺寸与依据.csv')):
        path = Path(directory) / name
        with (path if path.exists() else OUT/name).open(encoding='utf-8-sig', newline='') as fp:
            header, *rows = csv.reader(fp)
        table = {r[0]:r for r in rows}
        for k in CODES:
            r, lengths = records[k], e['metrics'][k]
            table[k] = ([*r, e['revisionSources'][k], e['hqAtlasProjects'][k]] if i == 0
                        else [*r[:2], *lengths[:3], *r[5:7], *lengths[3:]])
        with path.open('w', encoding='utf-8-sig', newline='') as fp:
            csv.writer(fp).writerows([header, *table.values()])


def apply(doc, blob):
    if 'futureZTE' in doc['extras']:
        return doc, blob
    WORK.mkdir(exist_ok=True, parents=True)
    REPORT.mkdir(exist_ok=True, parents=True)
    s = Scene()
    material(s)
    s.mat('Bay2 asphalt','989995',.04,.8)
    existing = {k:shape(v) for k,v in doc['extras']['footprints'].items()}
    new = blocks()
    stats = {}
    for code, poly in new.items():
        assert poly.is_valid
        nearest, other = min(existing.items(), key=lambda item:poly.distance(item[1]))
        assert poly.distance(other) > 2, nearest
        trading_street(s, code, poly)
        stats[code] = dict(roof_groups=len(ROOFS[code]), nearest=nearest,
                           clearance_m=round(poly.distance(other), 2), area_m2=round(poly.area, 2))
        existing[code] = poly
    stats.update(approaches(s, existing, data('osm/district-refined.json.gz')))
    tile = WORK/'zte-model.glb'
    stats['tile'] = s.save(tile)
    repl = vegetation_replacements(doc, blob)
    doc, blob = combine((doc, blob), read_glb(tile), repl, replace_paths=RETIRED)
    revise_heights(doc, blob)
    update_index(doc['extras'], new)
    for node in doc['nodes']:
        if node['name'] in new:
            node.setdefault('extras', {})['atlasStage'] = 2
    tops = {}
    for m in doc['meshes']:
        assert not any(m['name']==g or m['name'].startswith(g+'/') for g in RETIRED)
        for k in CODES:
            if m['name'].startswith(PREFIX+k+'/'):
                for prim in m['primitives']:
                    points = _array(doc, blob, prim['attributes']['POSITION'])
                    tops[k] = max(tops.get(k, 0), float(points[:,1].max()))
    heights = {r[0]:r[5] for r in doc['extras']['cityIndex']}
    assert all(abs(tops[k]-heights[k])<.02 for k in CODES), tops
    stats['geometry_tops_m'] = {k:round(tops[k],2) for k in CODES}
    stats['estimated_heights'] = list(new)
    stats['replaced_groups'] = sorted(RETIRED)
    stats['source'] = PLAN
    doc['extras']['futureZTE'] = stats
    (REPORT/'中兴总图核查.json').write_text(json.dumps(stats, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    return doc, blob


if __name__ == '__main__':
    model = apply(*read_glb(OUT/'深圳湾_全景建筑.glb'))
    update_tables(model[0], WORK)
    print(model[0]['extras']['futureZTE'])

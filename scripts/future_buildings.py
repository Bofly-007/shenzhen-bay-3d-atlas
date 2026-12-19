"""Rebuild selected generic 5 m blocks, then audit the delivered atlas.

Run against the 2.0.3 panorama. Outputs are staged separately. The audit-only
mode accepts later GLBs with extra records and their corresponding CSVs.
"""
import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import shapely as sp
from shapely.affinity import rotate

from atlas2_audit import ROOT, MODEL, data, shape, meshes, write_csv
from atlas2_sites import slab, rim, parts
from bay_blocks import rect
from build_atlas2 import verify, TABLES
from build_directory_atlas import read_glb, write_glb, combine
from build_sites import scene, trim, links
from city_detail import old_plates, zone
from metric_evidence import parts as source_parts
from one_bay import panel
from replace_mapped_parts import crop_parts
from yuehai_streets import flat

OUT = ROOT / '全景建筑版'
WORK = ROOT / 'dist/future_buildings'
REPORT = OUT / '未来全景复核'
PREFIX = 'Buildings/Imagery review/'



# Values are rounded estimates based on the observed roof displacement in each
# neighbourhood. The model does not treat them as surveyed top elevations.
SETS = [
    ('西南住宅', '相邻排屋和东侧 21 米住宅的檐口、间距与短投影相近', 'housing',
     {**dict.fromkeys([3,4,5,6,8,9,10,134,135,137,138,142,146],21),155:60}),
    ('南山书城周边', '书城与东侧裙楼可见大屋面、北侧高塔，住宅楼投影参照相邻 63 至 84 米楼', 'housing',
     {173:37,176:55,178:58,179:58,180:58,181:60,183:58,185:40,309:78}),
    ('南山连院校舍', '保留教学楼弧形内庭和西侧体育馆，屋顶对比北侧 90 米住宅估高', 'school',
     {465:21,358:13}),
    ('科技园南区', '按相邻 18 米和 51 米楼屋面相对底脚的东北偏移及可见立面分段估高', 'office',
     {500:43,501:46,503:37,511:131,515:23,518:24,519:48,526:23,532:23,644:39,647:39,650:53,663:23,667:23}),
    ('科技园北区', '成排住宅参照北侧同排 21 米楼，西侧办公楼按可见楼层与西侧 66 米住宅投影比较', 'housing',
     {456:62,559:21,560:21,565:21,567:21,569:21,571:21,575:21}),
    ('欢乐海岸东岸', '低层独立商铺按屋面投影和邻铺估高，影城采用折线形棕红色大屋面', 'mall',
     {1171:22,1173:11,1176:11,1177:13,1179:12,1182:10,1183:12,1185:11,1187:10,1188:12,1189:22,1190:11,1192:12,1193:11,1194:10}),
    ('侨城东路西侧', '对照邻近 99 米住宅，东排三塔投影最长，南侧分段板楼次之，北排多层较低', 'housing',
     {**dict.fromkeys(range(1208,1215),70),1215:55,1216:49,1217:53,1218:52,1219:43,1220:42,1221:21,
      1308:80,1309:99,1310:99,1311:61,1312:99,1314:43,1315:43,1318:43,1319:43,
      1320:31,1321:31,1322:31,1325:34,1326:34,1327:34,1328:34,1329:59}),
    ('侨城东路东侧', '南北两组库房的长向、屋顶分跨和南侧露天场地按影像估绘', 'depot',
     {1299:1,1305:18,1306:13,1307:8,1313:15,1316:24,1317:14}),
    ('华侨城深南大道北侧', '高层与周边 99 米住宅比较，院落和公建依据影像屋顶及相邻 21 米楼估高', 'office',
     {1128:26,1143:20,1144:40,1145:30,1146:37,1148:23,1153:24,1154:20,
      1232:20,1234:19,1235:22,1236:98,1243:117,1244:16,1255:21,1258:23,1259:24,
      1260:24,1265:23,1267:22,1272:18,1348:24,1352:25,1358:25,1368:20}),
    ('南山书城和东侧建筑', '书城保留弧形西墙，东侧按航片屋面球场、北端高楼分段估绘', 'books',
     {175:116,177:36}),
    ('西侧办公楼', '三栋斜向并列高楼，参照北侧99米和南侧120米塔楼屋面相对底脚的东北位移估高，中央一栋最高', 'office',
     {33:99,34:125,35:96}),
    ('西南学校及住宅', '学校多翼楼保留操场和操场两侧教室，住宅参照相邻21米、72米和88米楼估绘', 'housing',
     {22:21,25:85,160:22,162:21,163:21,164:24,166:23,171:41,172:22,298:50,360:20,363:29}),
    ('南山西侧街坊', '对照东侧93米、102米住宅投影，沿街板楼较长。保留分列楼塔的原有低层基座', 'housing',
     {71:72,72:86,73:88,74:78,75:102,81:85,86:94,189:85,190:81,191:78,196:82,197:113,199:23}),
    ('西北沿街楼群', '对照北侧54米及96米住宅的投影，南侧两楼屋面可辨，周边为低层条状楼', 'office',
     {108:91,109:21,110:33,111:83,113:19,114:20,116:22}),
    ('西部校园与邻楼', '操场相邻的教室呈南北向分布，东侧住宅排布规整，按邻近24米楼檐口与屋面偏移量估高', 'school',
     {89:74,90:74,96:21,97:23,204:22,208:19,209:21,210:21,211:21,212:21,214:21,216:21,218:21}),
    ('科技园西侧', '高楼屋顶向东北显著偏移，按同画面邻近高楼和已标18米围院办公组团投影比例估高', 'housing',
     {509:126,514:126,516:115,520:120,522:115,529:115}),
    ('白石洲北部', '操场相邻教学楼参照西侧校园比例。南侧沿弧形道路分开排布的住宅与邻近15米和135米楼对照', 'housing',
     {795:21,779:55,780:56,781:58,902:49,903:49}),
]
TARGETS = {f'B{i:04d}': (district,why,style,h) for district,why,style,items in SETS for i,h in items.items()}


def remove_original(base, plans, rows):
    doc, blob = base
    # Named entries can have additional detail meshes under their own roof node.
    # crop_parts only accepts one named shell, so examine its root primitive here.
    shells = dict(doc, meshes=[m for m in doc['meshes'] if not m['name'].endswith('/Roof edges and bays')])
    changes = crop_parts(shells, blob, TARGETS)
    trim(base, plans, rows, changes, TARGETS)
    return changes



def block(s, g, p, height, style, base=.19):
    office = style == 'office'
    housing = style == 'housing'
    deck = height - .76
    slab(s, g, 'reveal' if office else 'stone' if housing else 'tile', p, base, deck)
    rim(s, g, p, deck, 'edge', .42, .76)
    flat(s, g, 'wall', p.buffer(-.55, join_style='mitre'), deck + .08)
    # Keep all courtyards, including B0465's curved return, open down to grade.
    step = 3.14 if housing else 3.86 if style == 'school' else 4.1
    floors = max(1, round((deck - base) / step))
    pitch = (deck - base) / floors
    for piece in parts(p):
        for ring in (piece.exterior, *piece.interiors):
            for a, b in zip(ring.coords, ring.coords[1:]):
                length = math.dist(a,b)
                if length < 1:
                    continue
                bays = max(1, round(length / (3.45 if housing else 2.25 if office else 4.15)))
                for i in range(floors):
                    z = base + i * pitch
                    bottom = z + (.91 if housing else .29)
                    if housing:
                        # Recessed windows on short wings, a continuous bay on long sides.
                        if length < 2.2:
                            continue
                        for j in range(bays):
                            panel(s,g,'Bay2 glaze',a,b,bottom,z+pitch-.38,.09,(j+.12)/bays,(j+.88)/bays)
                        if length > 7:
                            panel(s,g,'Bay2 edge',a,b,z+.37,z+.68,.22,.045,.955)
                    else:
                        panel(s,g,'Bay2 glaze',a,b,bottom,z+pitch-.39,.12,.028,.972)
                        if length > 3:
                            panel(s,g,'Bay2 trim',a,b,z+.06,z+.22,.2)
                if not housing:
                    for j in range(1, bays):
                        panel(s,g,'Bay2 edge',a,b,base+.25,deck-.09,.24,j/bays-.075/length,j/bays+.075/length)
    # Roof elements are estimates constrained to a single continuous roof plate.
    for q in parts(p.buffer(-2.6, join_style='mitre')):
        if q.area < 80:
            continue
        c = q.representative_point()
        core = q.intersection(rect(c.x,c.y,10 if office else 6,5))
        slab(s,g,'trim',core,deck+.1,height-.13)
        flat(s,g,'reveal',core.buffer(-.5),height-.09)


def books(s,g,p,height):
    # Split the roof tennis courts from the rectangular tower to the north.
    block(s,g,p,32,'mall')
    tower = p.buffer(-1).intersection(rect(-2118,426,33,44,-14))
    block(s,g,tower,height,'office',31.26)
    for y in (381,405):
        court = rect(-2105+(y-381)*.24,y,25,17,-14).intersection(p.buffer(-2))
        flat(s,g,'sport',court,32.1)
        flat(s,g,'edge',court.difference(court.buffer(-.22)),32.15)


def hall(s,g,p,k,h):
    # The depot spans are parallel to the long edge of their own map polygon.
    a,b = max(zip(p.exterior.coords,p.exterior.coords[1:]), key=lambda pair:math.dist(*pair))
    angle = math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])) % 180
    if angle > 90:
        angle -= 180
    center = p.centroid
    aligned = rotate(p,-angle,center)
    x,y,X,Y = aligned.bounds
    slab(s,g,'wall',p,.19,h-1)
    for part in parts(p):
        for a,b in zip(part.exterior.coords,part.exterior.coords[1:]):
            panel(s,g,'Bay2 reveal',a,b,h*.56,h*.76,.08)
    def put(m,x0,y0,x1,y1,z,t):
        patch = rotate(sp.box(x0,y0,x1,y1),angle,center).intersection(p)
        slab(s,g,m,patch,z,t)
    if k == 'B1306':
        # Two photovoltaic fields with a visible green break to the west of centre.
        put('edge',x+1,y+1,X-1,Y-1,h-.98,h-.68)
        put('lawn',x+85,y+1,x+117,Y-1,h-.65,h-.27)
        for left,right in ((x+3,x+82),(x+120,X-3)):
            for u in np.arange(left,right-8,21):
                for v in np.arange(y+4,Y-5,19):
                    put('solar',u,v,min(u+19.3,right),min(v+13,Y-3),h-.63,h)
    elif k == 'B1317':
        for i,j in ((1,34),(47,84),(97,139),(151,191),(193,232),(248,315)):
            put('edge',x+i,y+1,x+j,Y-1,h-.99,h)
    else:
        for u in np.arange(x+3,X-8,34):
            for v in np.arange(y+3,Y-4,17):
                put('edge',u,v,min(u+30,X-2),min(v+11,Y-2),h-.98,h)


def rebuild(s,plans):
    for name,colour in dict(sport='985d63',solar='455c68',rust='805249',sand='d8c9b4').items():
        s.mat('Bay2 '+name,'#'+colour,.05,.7)
    for k,(_,_,style,h) in TARGETS.items():
        g = PREFIX + k
        p = plans[k]
        if k == 'B0175':
            books(s,g,p,h)
        elif k in ('B1313','B1317','B1306'):
            hall(s,g,p,k,h)
        elif k == 'B1299':
            slab(s,g,'wall',p,.18,h)
        elif k == 'B1307':
            yard(s,g,p,h)
        else:
            block(s,g,p,h,'school' if k in ('B0795','B0022','B0172','B1221') else style)
            if k == 'B1171':
                # Wrapped red roof on the two wings facing the southern forecourt.
                roof = p.buffer(-.9).difference(p.buffer(-22)).intersection(sp.box(4200,640,4330,775))
                flat(s,g,'rust',roof,h-.035)



def yard(s,g,p,h):
    # Local coordinates estimated against the mapped west and north boundaries.
    # Preserve the old ID and its extent as a parcel, not as a single roof.
    flat(s,g,'sand',p,.22)
    def region(coords):
        return sp.Polygon(coords).intersection(p)
    garden = region([(5348,1405),(5380,1287),(5449,1305),(5468,1352),(5504,1359),(5568,1370),(5568,1437)])
    flat(s,g,'lawn',garden,.25)
    flat(s,g,'path',region([(5372,1290),(5442,1304),(5519,1283),(5597,1285),(5597,1292),
                            (5522,1290),(5445,1312),(5372,1296)]),.28)
    for x,y,w,d,angle,top,mat in (
        (5510,1354,84,38,6,8,'solar'),(5568,1364,17,35,6,7,'edge'),
        (5517,1310,111,11,6,6,'edge'),(5467,1294,12,17,6,6,'edge'),
        (5570,1300,15,15,6,6,'edge'),(5627,1418,23,17,9,6,'edge'),
        (5664,1425,28,18,9,6,'edge'),(5773,1431,31,21,9,7,'wall')):
        q = rect(x,y,w,d,angle).intersection(p)
        slab(s,g,'wall',q,.28,top-.26)
        slab(s,g,mat,q,top-.26,top)
    flat(s,g,'tile',region([(5660,1375),(5678,1310),(5799,1306),(5799,1396),(5701,1386)]),.25)


NAMES = {'B0509':'阳光粤海花园-2F座','B1212':'碧海云天一期-7栋','B1217':'碧海云天一期-1栋',
         'B1314':'金海燕花园-1栋','B1320':'金海燕花园-6栋',
         'B1309':'碧海云天二期-12栋','B1312':'碧海云天二期-14栋'}
LABELS = {'B1308':'碧海云天二期 · 含9栋及11栋的连体轮廓',
          'B1307':'侨城东路以东 · 车辆段南侧场地',
          'B1299':'滨海大道北侧 · 狭长带状构筑物',
          'B1317':'侨城东路以东 · 车辆段北库',
          'B1306':'侨城东路以东 · 光伏屋面库房'}


def photo_url(r):
    x,y = r[3:5]
    lon = 113.946 + x / (111320 * math.cos(math.radians(22.5192)))
    lat = 22.5192 + y / 111320
    return f'https://www.arcgis.com/home/webmap/viewer.html?center={lon:.6f},{lat:.6f}&level=19&basemap=satellite'


def register(doc, source, output, plans):
    e = doc['extras']
    rows = {r[0]:r for r in e['cityIndex']}
    pois = data('houhai/city-poi-evidence.json.gz')['points']
    for k,(district,why,style,h) in TARGETS.items():
        r = rows[k]
        assert r[5] == 5 and r[6] == 0 and r[11] == '地图轮廓与类型化立面', r
        refs = [e['revisionSources'].get(k,''),photo_url(r)]
        note = '立面、开间与楼层划分为估绘，未取得竣工图。'
        if k in NAMES or k == 'B1308':
            hits = {v['name']:i for i,v in pois.items()
                    if '内部楼栋' in v['tag'] and plans[k].contains(sp.Point(v['xy']))}
            expected = [NAMES[k]] if k in NAMES else ['碧海云天二期-9栋','碧海云天二期-11栋']
            assert all(n in hits for n in expected)
            refs.extend('https://map.baidu.com/poi/'+hits[n] for n in expected)
            r[1] = NAMES.get(k,LABELS.get(k))
            note += '楼号依据原始地图内部楼栋点位。'
        elif k in LABELS:
            r[1] = LABELS[k]
            note += '方位描述非官方名称。'
        if k == 'B1307':
            why = '原单体轮廓改作场地边界，仅对可见的小型屋面估高。未确认该地块后续方案'
            note = '可见露天铺地、草地和分散小屋。投影面积为地块范围，非建筑面积。'
            r[2] = '场地与附属房'
        if k == 'B1299':
            why = '狭长边带在图上未见明确房屋立面，按低矮构筑物保留，具体用途待核'
            r[2] = '构筑物'
        r[5] = h
        r[11:13] = ['底图与影像估绘',why]
        e['revisionSources'][k] = links(*refs)
        e['revisionProjects'][k] = PREFIX+k
        e['evidenceGrades'][k] = '影像估高 · 细部待核'
        e['metrics'][k][3:] = ['底图原值 5 米，按影像与相邻建筑比例估高，未实测',
                               why+'。',note]
    for i,name in enumerate(TABLES):
        with (source/name).open(encoding='utf-8-sig',newline='') as fp:
            table = list(csv.reader(fp))
        for r in table[1:]:
            k = r[0]
            if k not in TARGETS:
                continue
            row = rows[k]
            r[1],r[5] = row[1],str(row[5])
            if i == 0:
                if k in ('B1307','B1299'):
                    r[2] = row[2]
                r[11:13] = row[11:13]
                r[13] = links(r[13],e['revisionSources'][k])
                r[14] = PREFIX+k
            else:
                r[7:10] = e['metrics'][k][3:]
        with (output/name).open('w',encoding='utf-8-sig',newline='') as fp:
            csv.writer(fp).writerows(table)


def build(source,output):
    assert source.resolve() != output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    WORK.mkdir(parents=True,exist_ok=True)
    base = read_glb(source/MODEL)
    e = base[0]['extras']
    rows = {r[0]:r for r in e['cityIndex']}
    plans = {k:sp.orient_polygons(shape(v)) for k,v in e['footprints'].items()}
    changes = remove_original(base,plans,rows)
    print('Matched old shell and roof triangles',len(TARGETS),flush=True)
    s = scene()
    rebuild(s,plans)
    tile = WORK/'review.glb'
    print('Geometry',s.save(tile),flush=True)
    doc,blob = combine(base,read_glb(tile),changes,replace_paths=set())
    register(doc,source,output,plans)
    assert doc['extras']['footprints'] == e['footprints']
    assert doc['extras']['atlasStages'] == e['atlasStages']
    verify(doc,blob,output)
    write_glb(output/MODEL,doc,blob)
    print('Staged',output/MODEL,flush=True)



def surface_index(base):
    # Use indexed triangles only, ignoring unreferenced coordinates retained in
    # old sector vertex buffers and roof trim with a different top elevation.
    caps, levels, _, _ = old_plates(base)
    tops = {}
    for path, xyz, faces in meshes(*base):
        assert np.isfinite(xyz).all() and faces.min() >= 0 and faces.max() < len(xyz)
        high = float(xyz[faces.reshape(-1),1].max())
        while path:
            tops[path] = max(tops.get(path,-np.inf),high)
            path = path.rpartition('/')[0]
    return caps,levels,tops


def roof_cover(poly, h, caps, levels):
    hits = caps.query(poly, predicate='intersects')
    hits = hits[np.abs(levels[hits]-h) < .08]
    if not len(hits):
        return 0.
    plate = sp.union_all(caps.geometries.take(hits)).buffer(0)
    return round(100 * plate.intersection(poly).area / poly.area, 1)


def shared_projection(base, geometry, report):
    """Look for physical surfaces in the footprints of unresolved legacy aliases.

    This is deliberately independent of material names, semantic links and
    sector batches. A conflicting roof cannot establish the identity of a part.
    """
    unclear = [r for r in report if r[15] in ('无可独立归属的模型路径','合批屋面未匹配','合批屋面局部')]
    tree = sp.STRtree([geometry[r[0]] for r in unclear])
    hits = defaultdict(lambda:defaultdict(list))
    for path, xyz, faces in meshes(*base):
        if not path.startswith(('Buildings/','Landmarks/','Projects/')):
            continue
        ids = tree.query(sp.box(xyz[:,0].min(),-xyz[:,2].max(),xyz[:,0].max(),-xyz[:,2].min()))
        if not len(ids):
            continue
        tri = xyz[faces]
        a,b = tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
        mask = (np.abs(a[:,0]*b[:,2]-a[:,2]*b[:,0])>.2) & (tri[:,:,1].min(axis=1)>1.25)
        if not mask.any():
            continue
        t = tri[mask]
        xy = t[:,:,[0,2]] * [1.,-1.]
        centroids = xy.mean(axis=1)
        for i in ids:
            k = unclear[i][0]
            p = geometry[k]
            inside = sp.contains_xy(p,centroids[:,0],centroids[:,1])
            if inside.any():
                surfaces = sp.polygons(xy[inside])
                areas = sp.area(sp.intersection(surfaces,p))
                z = t[inside,:,1].mean(axis=1)
                side = '/'.join(path.split('/')[:3])
                hits[k][side].append((float(areas.sum()),float(z.max())))
    detail = []
    for r in unclear:
        k = r[0]
        candidates = sorted(((sum(v[0] for v in data),max(v[1] for v in data),p)
                             for p,data in hits[k].items()), reverse=True)
        high = max((v[1] for v in candidates),default=None)
        result = '有投影，归属未证实' if candidates else '未检出有效投影'
        if candidates and high < r[5]*.5:
            result = '仅检出较低投影'
        detail.append([k,r[1],r[3],r[4],r[5],r[15],round(high,2) if high else None,
                       ' | '.join(x[2] for x in candidates[:3]),result])
    write_csv(REPORT/'共享模型复查.csv','编号 名称 东m 北m 条目顶高m 初检 投影三角形重心最高值m 投影候选模型组 复查',detail)
    return Counter(r[-1] for r in detail)


def audit(folder):
    REPORT.mkdir(exist_ok=True,parents=True)
    base = read_glb(folder/MODEL)
    e = base[0]['extras']
    rows = {r[0]:r for r in e['cityIndex']}
    assert len(rows) == len(e['cityIndex']) and rows.keys() == e['footprints'].keys() == e['metrics'].keys()
    tables = []
    for name in TABLES:
        with (folder/name).open(encoding='utf-8-sig',newline='') as fp:
            tab = list(csv.reader(fp))[1:]
        index = {r[0]:r for r in tab}
        assert index.keys() == rows.keys() and len(tab) == len(rows)
        tables.append(index)
    geometry = {k:shape(v) for k,v in e['footprints'].items()}
    source = {k:p for k,_,_,p,*_ in source_parts()}
    ev = data('houhai/metric-evidence.json.gz')['records']
    paths = e['hqAtlasProjects'] | e['revisionProjects']
    caps,levels,tops = surface_index(base)
    report,changed,flags = [],[],[]
    keys = list(rows)
    tree = sp.STRtree([geometry[k] for k in keys])
    counts,types = Counter(),Counter()
    for k,r in rows.items():
        label,a = (t[k] for t in tables)
        metric = e['metrics'][k]
        poly = geometry[k]
        assert poly.area > 0 and r[5] > r[6]
        assert label[1] == a[1] == r[1] and float(label[5]) == float(a[5]) == r[5], k
        caution = []
        path = paths.get(k) or label[14]
        grade = e['evidenceGrades'].get(k,'待核')
        h = r[5]
        top,ratio = None,None
        delta = round(max(abs(a-b) for a,b in zip(poly.bounds,r[7:11])),2)
        if delta > 1:
            caution.append('轮廓与标注边界不同')
        if max(abs(float(label[j])-r[j]) for j in (3,4,6))>.2:
            caution.append('清单位置或底高不同')
        match = None
        if k in source:
            original = source[k]
            overlap = poly.intersection(original).area
            match = round(overlap/(poly.area+original.area-overlap),4)
            if match < .9:
                caution.append('原始底脚已调整或范围不同')
        if r[11] in ('地图轮廓与类型化立面','补录地图轮廓与估高') and not k in paths:
            ratio = roof_cover(poly,h,caps,levels)
            check = '合批屋面覆盖' if ratio >= 95 else '合批屋面局部' if ratio >= 1 else '合批屋面未匹配'
            if ratio < 95:
                caution.append('需查专模替换或裁切')
        elif path in tops:
            top = round(tops[path],2)
            check = '关联模型路径命中'
            if k in TARGETS:
                assert abs(top - h) < .05,(k,top,h)
                assert roof_cover(poly,5,caps,levels) < 1,k
            elif abs(top-h)>5:
                caution.append('组顶与部件不同，需区分共用模型与构筑物')
        else:
            check = '无可独立归属的模型路径'
            caution.append('需查共享或替换模型')
        types[check] += 1
        d = ev.get(k,{})
        other = d.get('attrs',{}).get('height')
        floors = d.get('attrs',{}).get('num_floors')
        if other is not None and abs(float(other)-h)>8:
            caution.append('地图与图集高度口径差大于8米')
        if metric[3] in ('原底图一般渲染值','面积分档估高'):
            counts[metric[3]] += 1
            caution.append('原渲染值或面积分档，未实测')
        if '概念体量' in r[11] or '待核' in grade or '估' in grade:
            caution.append('细部或建设状态待核')
        overlaps = []
        for j in tree.query(poly,predicate='intersects'):
            other_id = keys[j]
            v = rows[other_id]
            if k == other_id or min(h,v[5])-max(r[6],v[6]) < .5:
                continue
            common = poly.intersection(geometry[other_id]).area
            if common > max(1, .1*poly.area):
                overlaps.append(other_id)
        if overlaps:
            caution.append('平面与高程区间均重叠，需核共用基座等')
        if k in TARGETS:
            district, reason, style, height = TARGETS[k]
            changed.append([k,r[1],district,*r[3:5],5,height,top,round(poly.area,1),
                            r[12],metric[5],e['revisionSources'][k]])
        row = [k,r[1],zone(r[3]),*r[3:7],r[11],grade,metric[3],round(poly.area,2),delta,
               match,other,floors,check,ratio,top,' '.join(sorted(overlaps)),
               '；'.join(caution) if caution else '仍需独立实景核验',label[13],path]
        report.append(row)
        if ('未匹配' in check or '局部' in check or '独立归属' in check) or (
            metric[3] in ('原底图一般渲染值','面积分档估高') and poly.area>700):
            flags.append(row)
    assert len(changed) == len(TARGETS)
    header = '编号 名称 区段 东m 北m 顶标高m 底标高m 建模方式 资料分级 高度口径 轮廓面积㎡ 标注边界最大差m 原始底脚IoU 地图属性高度m 地图楼层 GLB核对 同高合批屋面覆盖率% 关联模型组顶m 高程重合且重叠超过本条10%的部件 限制与疑点 资料来源 模型组或关联标识'
    write_csv(REPORT/'逐栋复核.csv',header,report)
    write_csv(REPORT/'优先核对部件.csv',header,sorted(flags,key=lambda r:-r[10]))
    write_csv(REPORT/'影像修订.csv','编号 名称 片区 东m 北m 旧顶高m 新估高m 导出模型组顶m 原轮廓面积㎡ 判读依据 限制 资料链接',changed)
    summary = dict(records=len(rows),shared=shared_projection(base,geometry,report),original_matches=sum(r[12] is not None for r in report),
                   source_height_count=sum(r[13] is not None for r in report),model_checks=types,
                   remaining_generic=counts,priority=len(flags),changed=len(changed),
                   changed_area_m2=round(sum(r[8] for r in changed),1),
                   changed_by_site=Counter(r[2] for r in changed))
    (REPORT/'建筑复核统计.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(summary,flush=True)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=OUT)
    p.add_argument('--output',type=Path,default=WORK)
    p.add_argument('--audit-only',action='store_true')
    args = p.parse_args()
    if not args.audit_only:
        build(args.input,args.output)
    audit(args.input if args.audit_only else args.output)

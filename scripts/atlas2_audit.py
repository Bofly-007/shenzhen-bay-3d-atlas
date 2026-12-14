"""Scan the entire delivered model. Keep evidence separate from proposed geometry."""
from collections import Counter
import csv
import gzip
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
import shapely as sp

from build_directory_atlas import read_glb
from replace_mapped_parts import _array
from revise_open_parcels import MODEL

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data'
WORK = ROOT/'dist'/'v2'
STEP = 2
EDGE = 18
GRID = (-2750, -1230, 5800, 3100)


def data(name):
    path = DATA/name
    return json.loads(gzip.decompress(path.read_bytes()) if name.endswith('.gz') else path.read_bytes())


def shape(loops):
    return sp.Polygon(loops[0], loops[1:]).buffer(0) if loops else sp.Polygon()


def meshes(doc, blob):
    def visit(i, prefix):
        node = doc['nodes'][i]
        assert not {'translation', 'matrix', 'scale', 'rotation'}.intersection(node)
        path = prefix + node['name']
        if 'mesh' in node:
            for p in doc['meshes'][node['mesh']]['primitives']:
                xyz = _array(doc, blob, p['attributes']['POSITION'])
                tri = _array(doc, blob, p['indices']).reshape(-1, 3)
                yield path, xyz, tri
        for j in node.get('children', ()):
            yield from visit(j, path+'/')
    for i in doc['scenes'][doc['scene']]['nodes']:
        yield from visit(i, '')


def write_csv(path, columns, rows):
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        out = csv.writer(f)
        out.writerow(columns.split())
        out.writerows(rows)


def reference_checks(rows, polygons, district, target):
    sites = data('houhai/ground-sites.json.gz')
    inventory = data('houhai/city-inventory.json.gz')
    sources = [('OSM', i+1, b[4]) for i, b in enumerate(district['buildings'])]
    sources.extend(('OSM-small', b['tile_feature_id'], b['loops']) for b in inventory['small_parts'])
    sources.extend(('Overture', b['id'], b['loops']) for b in sites['buildings'])
    keys = list(polygons)
    tree = sp.STRtree(list(polygons.values()))
    audit = []
    for src, sid, loops in sources:
        p = shape(loops)
        if p.area < .01:
            raise ValueError((src, sid))
        hits = [keys[i] for i in tree.query(p, predicate='intersects')]
        if any(polygons[k].covers(p) for k in hits):
            match = 1.
        else:
            match = min(1, sp.union_all([polygons[k] for k in hits]).intersection(p).area / p.area)
        audit.append([src, sid, round(p.centroid.x,1), round(p.centroid.y,1), round(p.area,1),
                      round(match*100,1), ' '.join(sorted(hits)), '低覆盖待查' if match < .25 else '部分重合' if match < .8 else '覆盖'])
    write_csv(target/'源轮廓比对.csv','来源 源标识或序号 东m 北m 源面积㎡ 平面覆盖率% 相交部件 结论',audit)
    evidence = data('houhai/metric-evidence.json.gz')['records']
    check = []
    for i,r in rows.items():
        d = evidence.get(i,{})
        other = d.get('attrs',{}).get('height')
        delta = round(float(r[5])-float(other),2) if other is not None else None
        note = '高差待核' if delta is not None and abs(delta)>8 else '同口径待确认' if delta is not None else '无对照高度'
        check.append([i, r[1], r[3], r[4], r[5], r[6], r[11], r[12], round(polygons[i].area,1),
                      other, delta, d.get('iou'), d.get('overture_id'), note,
                      '未具名高层部件' if not r[1] and r[5]-r[6]>=80 else ''])
    write_csv(target/'逐项复核.csv','编号 名称 东m 北m 顶标高m 底标高m 建模方式 分类依据 轮廓㎡ 对照高度m 差m 原匹配IoU 对照ID 高度复核 备注',check)
    return dict(sources=len(audit), coverage=dict(Counter(v[-1] for v in audit)),
                records=len(check), heights=dict(Counter(v[-2] for v in check)),
                anonymous_high=sum(bool(v[-1]) for v in check))


def scan(doc, blob, target):
    target.mkdir(exist_ok=True, parents=True)
    e = doc['extras']
    rows = {r[0]:r for r in e['cityIndex']}
    polygons = {k:shape(v) for k,v in e['footprints'].items()}
    assert len(rows)==len(e['cityIndex']) and rows.keys()==polygons.keys()==e['metrics'].keys()
    district = data('osm/district-refined.json.gz')
    assert tuple(district['meta']['bounds'])==GRID
    report = reference_checks(rows, polygons, district, target)
    left,bottom,right,top = GRID
    size = ((right-left)//STEP,(top-bottom)//STEP)
    def mask():
        return Image.new('L', size)
    def pixel(x,y):
        return (x-left)/STEP, (top-y)/STEP
    def paint(draw, vertices, faces, label=1):
        pts = [pixel(x,y) for x,y in vertices]
        for a,b,c in faces:
            draw.polygon((pts[a],pts[b],pts[c]), fill=label)
    surfaces = mask()
    draw = ImageDraw.Draw(surfaces)
    for n,kinds in enumerate([['sea','pond','shoal','water_line','foreshore','stream'],
                              ['wood','grass','wetland'],['pitch','playground','track','plaza'],
                              ['path','road','marking'],['viaduct']],1):
        for kind in kinds:
            paint(draw, *district['surfaces'][kind], n)
    # Draw each hole on its own local mask so it cannot erase a neighbouring building.
    occupied = mask()
    for k,p in polygons.items():
        if p.is_empty or rows[k][6] > 8 or '概念体量' in rows[k][11]:
            continue
        for part in sp.get_parts(p):
            x,y = map(int,pixel(part.bounds[0],part.bounds[3]))
            tile = Image.new('L',(int((part.bounds[2]-part.bounds[0])/STEP)+3,
                                  int((part.bounds[3]-part.bounds[1])/STEP)+3))
            for j,ring in enumerate([part.exterior,*part.interiors]):
                ImageDraw.Draw(tile).polygon([((a-left)/STEP-x,(top-b)/STEP-y) for a,b in ring.coords],fill=255 if j==0 else 0)
            occupied.paste(6,(x,y,x+tile.width,y+tile.height),tile)
    # Include unmapped podiums, stairs and actual paving. Ignore trees, railings and overhead bridges.
    road = np.asarray(surfaces)==4
    built = ImageDraw.Draw(occupied)
    for path,xyz,faces in meshes(doc,blob):
        if not path.startswith(('Buildings/', 'Projects/', 'Landmarks/', 'Streets/', 'Landscape/Ground sites/')):
            continue
        if any(term in path.lower() for term in ('illustrative offices','tree','foliage','canopy','bridge','lamp','furniture','railings')):
            continue
        if not len(faces) or xyz[:,1].min()>8:
            continue
        pts = xyz[faces]
        ab,ac = pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]
        keep = (np.abs(ab[:,0]*ac[:,2]-ab[:,2]*ac[:,0])>2) & (pts[:,:,1].min(axis=1)<8)
        if keep.any():
            paint(built, np.column_stack((xyz[:,0],-xyz[:,2])), faces[keep], 7)
    land = np.asarray(surfaces)
    building = np.asarray(occupied)
    empty = (land==0)&(building==0)
    # A ground overlap is a flag only. Paths through podiums and arcades are possible.
    road_points = []
    for k,p in polygons.items():
        if p.is_empty or rows[k][6]>2 or '概念体量' in rows[k][11]:
            continue
        x,y = pixel(p.bounds[0],p.bounds[3])
        X,Y = pixel(p.bounds[2],p.bounds[1])
        x,y,X,Y = max(0,int(x)),max(0,int(y)),min(size[0],int(X)+1),min(size[1],int(Y)+1)
        if X<=x or Y<=y:
            continue
        j,i = np.where(road[y:Y,x:X])
        a = int(np.count_nonzero(sp.contains_xy(p,left+(x+i+.5)*STEP,top-(y+j+.5)*STEP)))*STEP**2
        if a>=80 and a>=.12*p.area:
            road_points.append([k,rows[k][1],rows[k][3],rows[k][4],a,round(a/p.area,3)])
    write_csv(target/'道路交叠待查.csv','编号 名称 东m 北m 近似交叠㎡ 比例',road_points)
    report['road_flags']=len(road_points)
    # Pad the extent to avoid interpreting the clipped edge as a continuation.
    distance = ndi.distance_transform_edt(np.pad(empty,1))[1:-1,1:-1]*STEP
    core, count = ndi.label(distance>=EDGE, np.ones((3,3)))
    metadata = data('houhai/ground-tint.json')
    assert tuple(metadata['bounds_local_m']) == GRID
    legend = metadata['legend_srgb']
    tint = Image.open(DATA/'houhai/ground-tint.png').convert('RGB')
    rgb = np.asarray(tint.resize((855,433),Image.Resampling.BOX)).astype(float)
    groups = ['遮挡或中性','疑似硬地','疑似裸土','植被','水体']
    colors = {k:0 if 'obscured' in k else 1 if 'hard' in k else 2 if 'soil' in k else 3 if 'vegetation' in k else 4 for k in legend}
    classes = np.array(list(colors.values()))[np.argmin(np.stack([np.square(rgb-v).sum(axis=2) for v in legend.values()]),axis=0)]
    results = []
    for number,slices in enumerate(ndi.find_objects(core),1):
        active = core[slices]==number
        if active.sum()*STEP**2 < 64:
            continue
        j,i = np.where(active)
        j+=slices[0].start
        i+=slices[1].start
        major = np.argmax(distance[j,i])
        y,x = j[major],i[major]
        r = round(float(distance[y,x]),1)
        cells = np.unique((j//5)*855+i//5)
        votes = np.bincount(classes.flat[cells],minlength=5)
        kind = int(np.argmax(votes))
        ratio = votes[kind]/len(cells)
        label = groups[kind] if ratio>=.55 and len(cells)>=4 else '混合或样本不足'
        east,north = int(left+(x+.5)*STEP),int(top-(y+.5)*STEP)
        results.append(dict(e=east,n=north,r=r,area=int(len(i)*STEP**2),cover=label,
                            samples=len(cells),votes=votes.tolist(),edge=bool(min(east-left,right-east,north-bottom,top-north)<=r+STEP)))
    results.sort(key=lambda s:(-s['r'],-s['area'],s['e'],s['n']))
    for n,item in enumerate(results,1):
        item['id']=f'Q{n:03d}'
    report.update(bounds=GRID, grid_m=STEP, clearance_m=EDGE, min_core_m2=64, pixels=int(empty.size),
                  open_pixels=int(empty.sum()), candidates=len(results), types=dict(Counter(q['cover'] for q in results)),
                  date=metadata['acquired'],credit=metadata['credit'],source=metadata['stac_item'],groups=groups)
    write_csv(target/'全图空地候选.csv','编号 东m 北m 净距约m 核心面积㎡ 地表推测 参考像元 遮挡 硬地 裸土 植被 水体 近边界',
              [[q[k] for k in ('id','e','n','r','area','cover','samples')]+q['votes']+['是' if q['edge'] else '否'] for q in results])
    (target/'复核统计.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    palette = np.array([[241,239,228],[153,197,206],[172,204,163],[212,222,185],
                        [216,211,198],[178,169,155],[91,103,108],[132,139,139]],dtype=np.uint8)
    plan = Image.fromarray(palette[np.where(building,building,land)])
    overlay = ImageDraw.Draw(plan)
    for q in results:
        i,j=pixel(q['e'],q['n'])
        c = {'疑似裸土':'#c8451b','疑似硬地':'#b17810','植被':'#0b7755','水体':'#056ea1'}.get(q['cover'],'#895aac')
        overlay.ellipse((i-5,j-5,i+5,j+5),fill=c,outline='white')
        overlay.text((i+5,j-7),q['id'],fill=c,stroke_width=1,stroke_fill='white')
    plan.save(target/'全图空地定位.png')
    print(report,flush=True)
    return results


if __name__=='__main__':
    from build_directory_atlas import OUT
    scan(*read_glb(OUT/MODEL), WORK/'baseline')

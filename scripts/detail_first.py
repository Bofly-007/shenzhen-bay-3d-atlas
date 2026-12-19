"""Viseen Software Park, phases I and II. Coordinates are local east/north metres.

Courts and the interior paths follow Gemdale's photograph (north at right).
The older vector road across the northern trees remains a mapped right-of-way.
"""
import csv
import math
from pathlib import Path
import numpy as np
import shapely as sp
from shapely.geometry import LineString, Point, Polygon, box
from atlas2_audit import ROOT, MODEL, meshes, shape, data
from atlas2_sites import slab, rim, tree, parts
from bay_blocks import rect, union, oval
from build_sites import scene, links, trim
from build_directory_atlas import read_glb, combine
from build_atlas2 import TABLES
from city_detail import indexed
from one_bay import panel
from replace_mapped_parts import _array, crop_parts
from yuehai_streets import surface, flat

WORK = ROOT/'dist/detail_first'
REPORT = ROOT/'全景建筑版/精细复核'
BUILD = 'Buildings/Viseen Software Park/'
SITE = 'Landscape/Viseen gardens/'
OWNER = 'https://www.gemdalepi.com/news.aspx?type=15&id=3727'
AERIAL = 'https://www.arcgis.com/home/webmap/viewer.html?center=113.944104,22.532226&level=19&basemap=satellite'
PHASES = 'https://finance.sina.com.cn/wm/2026-06-25/doc-inieryeh0811219.shtml'
GBA = 'https://globalbuildingatlas.github.io/'
OFFICE = 'https://jindiweixinruanjiankejiyuan.chenyidz.com/'
POIS = {'B0645':'5fd84576e8ae21bfab175ab8', 'B0641':'a48c5b4228b5bd432cb17e87'}
# Height estimates and intended number of glazed facade tiers. Sources disagree
# on floors. Do not equate GBA LoD1 values with surveyed parapet heights.
BLOCKS = {
    'B0645': ('一期1号楼', 27, 6, '十字西楼，八角屋顶、斜向采光口及四翼深色板带'),
    'B0646': ('北区十字东楼', 28, 6, '十字东楼，八角屋顶、反向斜采光口及四翼深色板带'),
    'B0640': ('北区南排西楼', 30, 6, '北面采光天窗、东侧机房与南沿退台'),
    'B0641': ('一期3号楼', 33, 7, '双排屋面风机阵列、中央设备带与东西两端机房'),
    'B0637': ('南区西排北楼', 35, 7, '纵向设备带和北端折入的屋面核心筒'),
    'B0634': ('南区西排南楼', 41, 9, '纵向天台、偏北设备间及南端六个风机'),
    'B0638': ('南区折线楼', 22, 5, '沿折线立面分段开窗，球场侧檐下设步廊，西南端设备台'),
    'B0628': ('南区南排西楼', 42, 9, '南北两列设备架、中央长机房及沿街窗格'),
    'B0629': ('南区南排东楼', 42, 9, '设备架绕至东侧，中央错位机房及沿街窗格'),
}
CODES = list(BLOCKS)
IDS = CODES


def remove_old(doc, blob, plans, rows):
    changes = crop_parts(doc, blob, CODES)
    trim((doc,blob), plans, rows, changes, CODES)
    removed = {}
    for name, mat, p in indexed((doc,blob)):
        if name!='Landscape/Yuehai verges' and mat!='Playing fields':
            continue
        # This single procedural verge runs through both tennis doubles courts
        # and two buildings. Retire the local segment, preserving every other verge.
        count = {'Bay2 stem':20,'Bay2 crown':54,'Bay2 leaf':54,'Bay2 dark':54}.get(mat,1)
        indices = _array(doc,blob,p['indices']).reshape(-1,3*count)
        if p['indices'] in changes:
            raise ValueError(name)
        points = _array(doc,blob,p['attributes']['POSITION'])[indices].mean(1)
        inside = ((points[:,0]>-175)&(points[:,0]<-105)&(-points[:,2]>1291)&(-points[:,2]<1681))
        if inside.any():
            changes[p['indices']] = indices[~inside].tobytes()
            removed[mat] = int(inside.sum())
    return changes, removed


def envelope(s, g, p, roof, n, kind):
    # Recessed lobby, dark continuous windows, pale spandrels. The long-axis
    # screens and oversized piers follow the park operator's oblique view.
    base = sp.orient_polygons(p.buffer(-1.14, join_style='mitre'))
    slab(s,g+'/Lobby','vShade',base,.16,4.72)
    slab(s,g+'/Eaves','vPorcelain',p,4.71,5.13)
    wall = sp.orient_polygons(p.buffer(-.28, join_style='mitre'))
    slab(s,g+'/Glazing','vGlass',wall,5.11,roof)
    h = (roof-5.12)/(n-1)
    for a,b in zip(wall.exterior.coords,wall.exterior.coords[1:]):
        length = math.dist(a,b)
        if length<.4:
            continue
        units = max(1, round(length/(2.8 if kind=='cross' else 2.35)))
        for i in range(units):
            t = i/units
            u = min(1,t+.125/length)
            panel(s,g+'/Mullions','Bay2 vMetal',a,b,5.12,roof,.052,t,u)
            if i%4==0:
                x,y = [a[q]+(b[q]-a[q])*t for q in (0,1)]
                s.box(g+'/Lobby columns','Bay2 vPorcelain',x,y,.16,.52,.52,4.6)
                panel(s,g+'/Mullions','Bay2 vPorcelain',a,b,4.94,roof,.35,t,min(1,t+.57/length))
        for i in range(n-1):
            z=5.12+h*i
            panel(s,g+'/Spandrels','Bay2 vPorcelain',a,b,z+h-1.37,z+h,.075)
            panel(s,g+'/Ledges','Bay2 vMetal',a,b,z+h-1.42,z+h-1.23,.17)
            if length>28 and kind=='bar':
                for j in range(3):
                    panel(s,g+'/Sunshade','Bay2 vFin',a,b,z+h-2.19+.24*j,
                          z+h-2.10+.24*j,.29,.34,.52)
    slab(s,g+'/Cap','vPorcelain',p,roof,roof+.27)
    flat(s,g+'/Cap','vCap',p.buffer(-.35,join_style='mitre'),roof+.31)
    rim(s,g+'/Cap',p,roof+.27,'vPorcelain',.36,.76)


def cross_roof(s,g,k,p,h,roof):
    x,y = p.centroid.coords[0]
    # Two similar octagonal roof junctions with mirrored central hatches.
    court = sp.affinity.rotate(Point(x,y).buffer(13.3,quad_segs=2),22.5,origin=(x,y))
    slab(s,g+'/Octagonal crown','vMetal',court,roof+.30,h-1.34)
    rim(s,g+'/Octagonal crown',court,h-1.34,'vPorcelain',.38,.24)
    hatch = rect(x,y,9.5,6.7,-40 if k=='B0645' else 40)
    slab(s,g+'/Lantern','vShade',hatch,h-1.34,h-.13)
    rim(s,g+'/Lantern',hatch,h-.13,'vPorcelain',.31,.13)
    for j in range(-3,4):
        theta=math.radians(-40 if k=='B0645' else 40)
        flat(s,g+'/Lantern','vMetal',rect(x+j*math.cos(theta),y+j*math.sin(theta),
             .11,6.54,math.degrees(theta)),h-.07)
    field = p.buffer(-1.65,join_style='mitre').difference(court.buffer(.82))
    for q in parts(field):
        flat(s,g+'/Panel banks','vCell',q,roof+.52)
        a,b,X,Y = q.bounds
        for xx in np.arange(a+1.57,X,1.74):
            flat(s,g+'/Panel banks','vGrid',q.intersection(box(xx,b,xx+.08,Y)),roof+.56)
        for yy in np.arange(b+2.63,Y,3.06):
            flat(s,g+'/Panel banks','vGrid',q.intersection(box(a,yy,X,yy+.092)),roof+.58)


def plant(s,g,poly,z,h):
    slab(s,g+'/Plant room','vMetal',poly,z,h-.11)
    rim(s,g+'/Plant room',poly,h-.11,'vPorcelain',.19,.11)
    flat(s,g+'/Plant room','vCap',poly.buffer(-.25),h-.075)


def bar_roof(s,g,k,p,h,roof):
    a,b,X,Y=p.bounds
    x,y=p.centroid.coords[0]
    tall=(Y-b)>(X-a)
    core=p.buffer(-1.7,join_style='mitre')
    z=roof+.32
    if k=='B0640':
        light=rect(x-1,y+7,31,10,1).intersection(core)
        slab(s,g+'/Clerestory','vGrid',light,z,h-.7)
        for dx in range(-14,16,3):
            flat(s,g+'/Clerestory','vPorcelain',rect(x+dx,y+7,.21,9.9),h-.65)
        plant(s,g,rect(x+22,y,8,13),z,h)
        return
    if k=='B0638':
        plant(s,g,box(-217,1437.3,-205,1445.4).intersection(core),z,h)
        for dy in [0,1.5,3.]:
            flat(s,g+'/West vents','vMetal',box(-216,1439+dy,-206,1439.54+dy),h-.05)
        return
    long=(Y-b if tall else X-a)
    def local(u,v,w,d):
        return rect(x+(v if tall else u),y+(u if tall else v),d if tall else w,w if tall else d,1.05)
    rooms={'B0637':(-5,1,43,11),'B0634':(9,0,34,9),'B0629':(-8,0,37,9),
           'B0628':(7,0,41,10),'B0641':(-8,1,39,10)}
    machine = local(*rooms[k]).intersection(core)
    plant(s,g,machine,z,h)
    # Rows are grouped as observed in the overhead view. The equipment type,
    # grille details and module counts are illustrative.
    for v in [-12,12]:
        for u in [-long*.22,long*.22]:
            tray=local(u,v,long*.41,6.7).intersection(core)
            slab(s,g+'/Chiller rails','vShade',tray,z,z+.39)
            for j in range(-3,4):
                center=u+j*3.9
                q=local(center,v,3.1,5.45)
                if not tray.contains(q):continue
                slab(s,g+'/Chiller rails','vMetal',q,z+.39,z+1.75)
                for dv in (-1.26,1.26):
                    xx,yy=local(center,v+dv,.1,.1).centroid.coords[0]
                    disc=Point(xx,yy).buffer(.94,quad_segs=3)
                    flat(s,g+'/Fan rings','vShade',disc,z+1.79)
                    flat(s,g+'/Fan rings','vPorcelain',Point(xx,yy).buffer(.31,quad_segs=2),z+1.83)
    if k=='B0634':
        for dx in (-2.2,2.2):
            for dy in (-23,-18.5,-14):
                disc=Point(x+dx,y+dy).buffer(1.58,quad_segs=5)
                slab(s,g+'/Roof cylinders','vPorcelain',disc,z,z+2.23)
                flat(s,g+'/Roof cylinders','vGrid',disc.buffer(-.34),z+2.26)
    if k=='B0629':
        plant(s,g,local(29,0,6,14),z,h-.46)


def courts(s):
    # Register to the dimensioned doubles lines in the north-at-right view.
    # Full size 23.77 x 10.97 m. White lines are made slightly wider for LOD.
    g=SITE+'Tennis'
    pad=box(-159.9,1303.8,-115.5,1379.7)
    flat(s,g,'vRunoff',pad,1.87)
    for x in (-148.65,-126.65):
        for y in (1322.8,1360.7):
            field=rect(x,y,10.97,23.77)
            flat(s,g,'vTennis',field,1.91)
            flat(s,g,'vWhite',field.difference(field.buffer(-.13)),1.95)
            for dx in [-4.115,4.115]:
                flat(s,g,'vWhite',rect(x+dx,y,.104,23.77),1.96)
            for dy in [-6.4,6.4]:
                flat(s,g,'vWhite',rect(x,y+dy,8.23,.106),1.96)
            flat(s,g,'vWhite',rect(x,y,.106,12.8),1.96)
            for dx in [-6.41,6.41]:
                s.box(g,'Bay2 vFence',x+dx,y,1.93,.13,.13,1.1)
            for i in range(6):
                s.box(g,'Bay2 vWhite' if i==5 else 'Bay2 vFence',x,y,2.05+i*.17,12.83,.052,.054)
    for a,b in [*zip(pad.exterior.coords,pad.exterior.coords[1:]),((-159.9,1341.75),(-115.5,1341.75))]:
        n=round(math.dist(a,b)/4.6)
        for j in range(n):
            x,y=[a[i]+(b[i]-a[i])*j/n for i in (0,1)]
            s.box(g,'Bay2 vFence',x,y,1.86,.14,.14,3.64)
        for z in (2.25,3.8,5.5):
            s.rod(g,'Bay2 vFence',(*a,z),(*b,z),.06,4)
    for x in (-159.7,-137.7,-115.7):
        for y in (1312,1334,1349,1371):
            s.box(g,'Bay2 vFence',x,y,1.9,.16,.16,7.15)
            s.box(g,'Bay2 vPorcelain',x,y,9,.78,1.03,.25)
    g=SITE+'Basketball'
    court=box(-134.9,1404.4,-115.7,1451.3)
    flat(s,g,'vTrack',court,1.87)
    for center,length in ((1413.2,14.1),(1435.4,27.7)):
        x=-125.4
        play=rect(x,center,15,length)
        flat(s,g,'vBall',play,1.91)
        flat(s,g,'vWhite',play.difference(play.buffer(-.121)),1.98)
        if length>20:
            flat(s,g,'vWhite',rect(x,center,15,.13),1.98)
            flat(s,g,'vTrack',Point(x,center).buffer(1.81),1.99)
        for sign in ([-1,1] if length>20 else [-1]):
            base=center+sign*length/2
            paint=rect(x,base-sign*2.88,4.86,5.76)
            flat(s,g,'vTrack',paint,1.95)
            for r,d in [(1.8,5.76),(6.71,1.47)]:
                arc=Point(x,base-sign*d).buffer(r,quad_segs=15).boundary.buffer(.07)
                flat(s,g,'vWhite',arc.intersection(play),2.0)
            s.box(g,'Bay2 vFence',x,base+.14*sign,1.9,.21,.21,3.76)
            s.box(g,'Bay2 vWhite',x,base-.58*sign,4.63,1.88,.11,1.13)
            rim(s,g,Point(x,base-sign*.98).buffer(.36,quad_segs=4),4.91,'vTrack',.071,.07)
    return union(pad,court)


def garden(s,plans):
    area=box(-305,1227,-100,1683)
    nearby=union(*[p for p in plans.values() if p.intersects(area)])
    road=surface(data('osm/district-refined.json.gz'),'road',area.bounds)
    available=area.difference(union(road.buffer(.32,quad_segs=2),nearby.buffer(.25,quad_segs=2)))
    pitch=courts(s)
    assert pitch.disjoint(nearby) and pitch.disjoint(road)
    g=SITE+'Garden'
    lawn=box(-222,1295,-104,1478).intersection(available).difference(pitch)
    flat(s,g,'vLawn',lawn,1.72)
    def path(line,width):
        return LineString(line).buffer(width/2,cap_style='flat',quad_segs=4)
    arch=[(-192+21*((y-1384)/37)**2,y) for y in range(1347,1422,2)]
    archline=[(-165,1300),(-165,1322),(-167,1336),*arch,(-171,1427),(-180,1440)]
    avenue=union(path([(-162,1293),(-162,1430)],2.1),
                 path([(-221,1382),(-101,1382)],2.05),
                 path([(-205,1313),(-182,1323),(-176,1331),(-171,1347)],1.68),
                 oval(-188,1384,6.45,8.52),oval(-163,1425,9.8,13.3),
                 *[path([(-222,y),(-187, y)],1.96) for y in [1360,1368,1376,1392,1400,1408]])
    track=union(path(archline,2.35),path([(-163,1383),(-108,1383)],2.3),
                path([(-135,1383),(-135,1457)],2.1))
    paths=union(track,avenue).intersection(lawn)
    flat(s,g,'path',avenue.intersection(lawn),1.78)
    flat(s,g,'vTrack',track.intersection(lawn),1.812)
    water=box(-219,1360,-214,1408).intersection(lawn).difference(avenue)
    flat(s,g,'vWater',water,1.806)
    # Do not overpaint roads or the mapped northern pedestrian access.
    north=union(box(-298,1568,-107,1677),box(-290,1475,-114,1520)).intersection(available)
    walks=path([(-299,1621),(-219,1621),(-195,1615),(-155,1614),(-115,1615)],3.8)
    flat(s,g,'vLawn',north,1.71)
    flat(s,g,'path',walks.intersection(north),1.755)
    no_plant=union(road,nearby,pitch,paths,walks,water)
    # Tree groups trace the canopy seen along both roads, the two pavilion
    # gaps and the curved inner path. Leave clear space for the courts.
    groups=[(-297,1238,-285,1477),(-297,1475,-120,1523),(-299,1569,-277,1674),
            (-280,1651,-117,1678),(-296,1616,-199,1660),(-227,1601,-110,1664),
            (-115,1229,-102,1669),(-189,1306,-162,1352),(-185,1397,-137,1437),
            (-159,1388,-114,1403),(-212,1419,-127,1461),(-222,1314,-189,1358)]
    # Do not double-plant the row shared by two adjoining bands.
    plants=[]
    for i,(a,b,A,B) in enumerate(groups):
        for x in np.arange(a+2.2,A,7.1):
            for y in np.arange(b+2.6,B,7.46):
                pt=Point(x+1.55*math.sin(y),y+1.27*math.sin(x))
                r=3.25+1.19*math.sin(x+y)
                if no_plant.distance(pt)<r+.26 or not area.contains(pt.buffer(r)):
                    continue
                if any(pt.distance(q)<(r+t)*.82 for q,t in plants):
                    continue
                plants.append((pt,r))
                tree(s,g+'/Canopy',pt.x,pt.y,1.7 if north.contains(pt) or lawn.contains(pt) else .22,r,len(plants))
    return dict(trees=len(plants),tennis=4,basketball_full=1,basketball_half=1,
                court_building_overlap_m2=round(pitch.intersection(nearby).area,3),
                court_road_overlap_m2=round(pitch.intersection(road).area,3))


def apply(doc,blob):
    if 'detailFirst' in doc['extras']:
        return doc,blob
    e=doc['extras']
    plans={k:sp.orient_polygons(shape(p)) for k,p in e['footprints'].items()}
    rows={r[0]:r for r in e['cityIndex']}
    changes,removed=remove_old(doc,blob,plans,rows)
    s=scene()
    for key,color in dict(Porcelain='e4e8e6',Shade='3a5365',Metal='abb6bd',Glass='628096',
           Fin='7491a2',Cap='a79985',Grid='83949c',Cell='435566',Runoff='79a882',Lawn='8ba662',
           Tennis='527caa',Ball='449886',Track='c7826d',White='faf8e6',Water='598f9f',Fence='334e48').items():
        s.mat('Bay2 v'+key,color,.18 if key in ('Metal','Glass','Cell') else .035,.52)
    for k,(_,height,n,note) in BLOCKS.items():
        p,g=plans[k],BUILD+k
        kind='cross' if k in ('B0645','B0646') else 'bar'
        roof=height-2.93
        envelope(s,g,p,roof,n,kind)
        (cross_roof if kind=='cross' else bar_roof)(s,g,k,p,height,roof)
    stats=garden(s,plans)
    stats['superseded_geometry']=removed
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True,parents=True)
    tile=WORK/'viseen.glb'
    stats['tile']=s.save(tile)
    doc,blob=combine((doc,blob),read_glb(tile),changes,replace_paths=set())
    top={}
    for path,v,faces in meshes(doc,blob):
        if path.startswith(BUILD):
            k=path[len(BUILD):].split('/')[0]
            assert np.isfinite(v).all()
            top[k]=max(top.get(k,0),float(v[faces.ravel(),1].max()))
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    table=[]
    for k,(name,height,n,note) in BLOCKS.items():
        r=rows[k]
        assert abs(top[k]-height)<.01,(k,top[k])
        assert r[5]==5,(k,r[5])
        r[1]='金地威新软件科技园 · '+name
        r[5]=height
        poi='内部楼栋点落在该楼轮廓内' if k in POIS else '按园区相对方位标识，正式楼号待核'
        r[11:13]=['园区影像估绘',poi]
        e['metrics'][k][3:]=['参考航片、园区层数和全球建筑图集估高，未实测',note,
                             '依据金地商置图像及航片估绘。窗格、屋顶设备和层数按比例表达。'+poi+'。']
        refs=[e['revisionSources'].get(k,''),AERIAL,OWNER,PHASES,OFFICE,GBA]
        if k in POIS:refs.append('https://map.baidu.com/poi/'+POIS[k])
        e['revisionSources'][k]=links(*refs)
        e['revisionProjects'][k]=BUILD+k
        e['evidenceGrades'][k]='园区航片 · 分栋估绘'
        table.append([k,r[1],5,height,round(top[k],2),note,poi])
    with (REPORT/'图一逐项复核.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['编号','名称','原顶标高m','采用估高m','模型最高点m','屋顶和形体','名称依据'])
        w.writerows(table)
    stats['parts']=len(table)
    e['detailFirst']=stats
    print('Viseen Software Park',stats,flush=True)
    return doc,blob


def update_tables(doc, directory):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,t in enumerate(TABLES):
        path=Path(directory)/t
        with (path if path.exists() else ROOT/'全景建筑版'/t).open(encoding='utf-8-sig',newline='') as fp:
            table=list(csv.reader(fp))
        for line in table[1:]:
            k=line[0]
            if k not in BLOCKS:continue
            r=rows[k]
            line[1],line[5]=r[1],str(r[5])
            if i==0:
                line[11:13]=r[11:13]
                line[13]=links(line[13],e['revisionSources'][k])
                line[14]=e['revisionProjects'][k]
            else:
                line[7:10]=e['metrics'][k][3:]
        with path.open('w',encoding='utf-8-sig',newline='') as fp:
            csv.writer(fp).writerows(table)


if __name__=='__main__':
    doc,blob=apply(*read_glb(ROOT/'全景建筑版'/MODEL))
    update_tables(doc,WORK)

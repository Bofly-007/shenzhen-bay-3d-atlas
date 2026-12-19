"""The tower east of Lexin and the approaches west of Dajia. East, north, up in m."""
import csv
import json
import math
from pathlib import Path

import numpy as np
import shapely as sp
from shapely.affinity import rotate, translate

from atlas2_audit import MODEL, ROOT, meshes, shape
from atlas2_sites import facade, rim, slab, tree
from bay_blocks import rect
from build_atlas2 import TABLES, verify
from build_directory_atlas import combine, read_glb
from build_sites import links, scene
from city_detail import indexed, points
from one_bay import panel
from replace_mapped_parts import _array
from talent_park import curve
from yuehai_streets import flat

BASE=ROOT/'dist/detail_area/edition'
WORK=ROOT/'dist/repair_sites'
REPORT=ROOT/'全景建筑版/七图复核'
ID='B0476'
TOWER='Buildings/Lexin east/B0476'
MALL='Landmarks/Shenzhen Bay MixC/Phase II - West galleries'
OLD='Landscape/Bay neighbourhoods/Dajia court'
GARDEN='Landscape/Dajia western garden'
STREET='Streets/Dajia approaches'
PHOTO='https://www.arcgis.com/home/webmap/viewer.html?center=113.93975,22.51873&level=19&basemap=satellite'
COURT='https://www.arcgis.com/home/webmap/viewer.html?center=113.9370,22.52023&level=19&basemap=satellite'
HEIGHT=119.35
OWNER='http://www.szby.cn/news-2525.html'
DESIGN='https://hmo.sz.gov.cn/yx/content/post_629.html'


def separate(base,foot):
    # Only detach the old 5 m part. All other galleries share this same mesh.
    changes={}
    count={}
    for group,material,p in indexed(base):
        if group!=MALL or material not in ('MixC Pale stone','MixC Shop glass'):continue
        faces=points(base,p,3)
        pick=(faces[:,:,1].max(1)<5.20)&sp.contains_xy(foot.buffer(.16),faces[:,:,0],faces[:,:,2]).all(1)
        count[material]=int(pick.sum())
        assert not pick.all()
        ix=_array(*base,p['indices']).reshape(-1,3)
        changes[p['indices']]=ix[~pick].tobytes()
        if material=='MixC Pale stone':
            roof=faces[pick & np.isclose(faces[:,:,1],5).all(1)]
            outline=sp.union_all(sp.polygons(roof[:,:,[0,2]]))
            assert outline.symmetric_difference(foot).area<.02
    assert count=={'MixC Pale stone':46,'MixC Shop glass':32},count
    return changes,count


def local(poly):
    return translate(rotate(poly,-14,(0,0)),-642.7,-52.6)


def tower(s,foot):
    # The two long wings and recessed service spine are visible in the oblique
    # image. Keep the registered irregular footprint at the entrance level.
    for m,c in dict(eastglass='637b80',eastshadow='3f535a',eastframe='a6b6b5',eastcap='dddcd2',
                    eastwall='c2b5a1',eastdeck='a5927e',eastvent='596967').items():
        s.mat('Bay2 '+m,c,.19,.36 if m=='eastglass' else .55)
    g=TOWER+'/Lobby'
    lobby=foot.buffer(-.84,join_style='mitre')
    slab(s,g,'eastshadow',lobby,.15,6.2)
    facade(s,g,lobby,.4,6.2,2.48)
    slab(s,g,'eastcap',foot,6.2,6.7)
    slab(s,g,'eastglass',foot,6.7,12.8)
    facade(s,g,foot,6.7,12.8,2.26)
    slab(s,g,'eastcap',foot,12.8,13.14)
    plan=sp.orient_polygons(local(sp.Polygon([
        (-25,-21.2),(22.7,-17.8),(23,-5.3),(10.5,-5.65),(10.5,6.6),(23.2,6.6),
        (23.2,19.6),(-25,19.8),(-25,7.6),(-15.9,7.6),(-15.9,-8.9),(-25,-9.5)])))
    g=TOWER+'/Twin wings'
    slab(s,g,'eastglass',plan,13.14,115.1)
    bands=np.linspace(13.14,115.1,25)
    for a,b in zip(plan.exterior.coords,plan.exterior.coords[1:]):
        length=math.dist(a,b)
        for z in bands[:-1]:
            panel(s,g,'Bay2 eastshadow',a,b,z,z+.77,.042)
            panel(s,g,'Bay2 eastframe',a,b,z+.72,z+.87,.082)
        n=max(1,round(length/1.86))
        for i in range(n):
            panel(s,g,'Bay2 eastframe',a,b,13.14,115.1,.136,i/n,i/n+.127/length)
            if i%3==0:
                panel(s,g,'Bay2 eastshadow',a,b,13.14,115.1,.095,i/n+.13/length,i/n+.25/length)
    for level,depth in [(0,11.8),(5,8.2),(11,8.2),(17,6.4)]:
        garden=local(rect(10.4+depth/2,.16,depth,11.65))
        slab(s,TOWER+'/Garden terraces','eastcap',garden,bands[level]-.18,bands[level]+.22)
        rim(s,TOWER+'/Garden terraces',garden,bands[level]+.22,'hedge',.67,.74)
    slab(s,g,'eastcap',plan,115.1,115.55)
    flat(s,g,'eastdeck',plan.buffer(-.32,join_style='mitre'),115.59)
    rim(s,g,plan,115.55,'eastcap',.42,HEIGHT-115.55)
    g=TOWER+'/Service courts'
    # Partition walls across the north and south plant courts. Each court
    # follows its own edge alignment, including the tapered southern wing.
    for north in [True,False]:
        for x in [-22,-11,-1,9,19]:
            y1,y2=(7.44-.019*(x+25),19.57) if north else (-20.95+.071*(x+25),-9.45+.1*(x+25))
            cell=local(rect(x,(y1+y2)/2,.28,y2-y1)).intersection(plan)
            slab(s,g,'eastcap',cell,115.55,119.19)
        for i,x in enumerate([-17,-6,4,14]):
            y=(15.3-.022*(x+20)) if north else (-15.84+.075*(x+20))
            plant=local(rect(x,y,7.1 if i!=2 else 6.5,5.8))
            slab(s,g,'eastwall',plant,115.57,118.62)
            slab(s,g,'eastcap',plant.buffer(.12,join_style='mitre'),118.62,118.87)
            slab(s,g,'eastvent',local(rect(x,y,4.9,2.9)),118.87,118.97)
            for dx in np.arange(-2.1,2.3,.7):
                slab(s,g,'eastcap',local(rect(x+dx,y,.10,2.98)),118.97,119.11)
    slab(s,g,'eastwall',local(rect(-1.7,-.23,14,11.9)),115.55,119)
    for i in range(7):
        slab(s,g,'eastcap',local(rect(-1.5,-4.58+i*1.46,11.66,1.17)),119,119.26)
    slab(s,g,'eastshadow',local(rect(-10.98,-.48,3.84,9.3)),115.55,117.33)
    slab(s,g,'eastframe',local(rect(-10.98,-.48,3.91,9.34)),117.33,117.71)


def ground(base):
    zone=sp.box(-1100,-38,-774,185)
    surfaces=[]
    for group,material,p in indexed(base):
        if material not in ('Road surface','Atlas street planned'):continue
        f=points(base,p,3)
        mask=((f[:,:,0].max(1)>-1100)&(f[:,:,0].min(1)<-774)&
              (f[:,:,2].max(1)>-38)&(f[:,:,2].min(1)<185))
        if mask.any():surfaces.append(sp.union_all(sp.polygons(f[mask][:,:,[0,2]])).intersection(zone))
    roads=sp.union_all(surfaces)
    occupied=sp.union_all([plan for rings in base[0]['extras']['footprints'].values()
                           if (plan:=shape(rings)).intersects(zone)])
    return roads,occupied


def garden(s,base):
    roads,buildings=ground(base)
    # The previous landscape clip cut away the links to the road layer.
    # Start and finish *inside* the surveyed segments; trim only the kerbs.
    cross=curve([(-990,146.6),(-952,142.1),(-923,138.7),(-891.3,140.3),
                 (-875,136.3),(-858.4,132.6),(-838,128.44)],1.6)
    north=curve([(-887.6,157.5),(-891.3,140.3)],1.8)
    loop=curve([(-946,141.4),(-945,126),(-945.6,111),(-943.4,102.9),(-936,99.3),
                (-929.3,102.6),(-925.8,111),(-929.5,127),(-928.5,139.3)],.85)
    # Cross-street cut at the median. The western arm widens into the entrance
    # apron in the imagery, where the paving changes from grey to pale stone.
    median=sp.LineString([(-811,39.1),(-798,35.4)])
    entrance=curve([(-833,45.2),(-842,48.1),(-848,53.8),(-847.6,57.4)],1.2)
    new=sp.union_all([path.buffer(w,cap_style='flat') for path,w in
                      [(cross,3.25),(north,4.),(loop,2.54),(median,3.98),(entrance,3.67)]])
    assert new.distance(buildings)>.38
    combined=sp.union_all([new,roads])
    for path in [cross,north,loop,median,entrance]:
        assert combined.buffer(.01).covers(path)
    for path in [cross,median]:
        assert roads.contains(sp.Point(path.coords[0])) and roads.contains(sp.Point(path.coords[-1]))
    assert north.intersection(cross.buffer(3.25)).length>2.9 and north.intersection(roads).length>5
    assert len(sp.get_parts(loop.intersection(cross.buffer(3.25))))==2
    flat(s,STREET,'asphalt',new,1.064)
    kerbs=new.buffer(.35).difference(new).difference(roads.buffer(.26))
    kerbs=kerbs.difference(sp.Point(entrance.coords[-1]).buffer(5))
    slab(s,STREET,'edge',kerbs,.9,1.145)

    area=sp.Polygon([(-1068,148),(-1037,155),(-914,145),(-877,152),(-820,145),
                     (-829,35),(-847,0),(-876,2),(-1039,103)])
    free=area.difference(combined.buffer(.32)).difference(buildings.buffer(.54))
    flat(s,GARDEN,'patio',free,.43)
    # Trace the light, curving promenade along the existing public footpath.
    # It is not another asphalt carriageway through the green belt.
    walk=curve([(-1070,130.4),(-1017,122.9),(-982,103.7),(-951,87.3),
                (-919,66.4),(-899,46.2),(-890,29.3),(-886,6),(-887,2.7)],1.4)
    paths=sp.union_all([walk.buffer(3.95),curve([(-942,101),(-951,87),(-970,59)]).buffer(2.3),
        curve([(-926,110),(-910,124),(-891,140)]).buffer(2.68),
        curve([(-920,67),(-904,80),(-876,87)]).buffer(2.8),
        curve([(-899,46),(-874,51),(-848,57),(-847,64)]).buffer(2.76),
        curve([(-908,123),(-912,105),(-897,86),(-890,68),(-875,51)]).buffer(2.2)])
    paths=paths.difference(combined.buffer(.15)).difference(buildings.buffer(.35))
    flat(s,GARDEN,'path',paths,.937)
    apron=sp.Polygon([(-905,104),(-891,112),(-874,105),(-834,65),
                      (-837,48),(-863,47),(-885,57),(-907,74)])
    flat(s,GARDEN,'stone',apron.intersection(free).difference(paths),.62)
    beds=[
        [(-1012,128),(-1004,138),(-957,133),(-954,108),(-960,102)],
        [(-942,133),(-934,134),(-930.1,113),(-934,104),(-940.5,108)],
        [(-921,133),(-901,133),(-922,116)],
        [(-924,109),(-911,119),(-913,102),(-921,91),(-944,94)],
        [(-899,121),(-888,133),(-873,132),(-886,116)],
        [(-916,78),(-896,91),(-899,101),(-915,95),(-926,84)],
        [(-891,50),(-874,45),(-852,36),(-855,11),(-868,11),(-883,26)],
        [(-905,54),(-893,43),(-890,28),(-909,34),(-919,43)]]
    planted=sp.union_all([sp.Polygon(poly).buffer(-1.6).buffer(1.6) for poly in beds])
    planted=planted.intersection(free).difference(paths.buffer(.58)).difference(combined.buffer(1.02))
    slab(s,GARDEN,'trim',planted,.4,.74)
    inner=planted.buffer(-.32)
    slab(s,GARDEN,'lawn',inner,.74,.84)
    flat(s,GARDEN,'hedge',inner.buffer(-2.1),.886)
    trees=[(-1004,131),(-995,128),(-987,125),(-977,130),(-975,119),(-966,114),(-961,128),
           (-939,126),(-936,116),(-936,110),(-915,129),(-920,100),(-928,97),(-916,111),
           (-888,128),(-909,89),(-917,84),(-877,37),(-865,33),(-859,21),(-868,19),(-902,40)]
    count=0
    for i,(x,y) in enumerate(trees):
        point=sp.Point(x,y)
        if inner.contains(point) and combined.distance(point)>2.6:
            tree(s,GARDEN,x,y,.84,2.18 if i%2 else 2.5,i)
            count+=1
    assert count>=16 and planted.disjoint(combined) and planted.disjoint(buildings)
    return dict(road_area_m2=round(new.area,2),road_building_overlap_m2=round(new.intersection(buildings).area,4),
                road_bed_overlap_m2=round(combined.intersection(planted).area,4),trees=count,
                western_link_m=round(cross.intersection(roads).length,2),loop_ends_on_road=2)


def apply(doc,blob):
    if 'repairSites' in doc['extras']:return doc,blob
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    foot=shape(doc['extras']['footprints'][ID])
    assert any(m['name']==OLD for m in doc['meshes'])
    changes,old=separate((doc,blob),foot)
    s=scene()
    tower(s,foot)
    stats=garden(s,(doc,blob))
    file=WORK/'sites.glb'
    s.save(file)
    doc,blob=combine((doc,blob),read_glb(file),changes,replace_paths={OLD})
    high=0
    for path,v,f in meshes(doc,blob):
        assert path!=OLD
        if path.startswith(TOWER+'/'):
            assert np.isfinite(v).all()
            high=max(high,float(v[f.ravel(),1].max()))
    assert abs(high-HEIGHT)<.01
    stats.update(old_triangles=old,tower_top_m=high)
    e=doc['extras']
    row=next(r for r in e['cityIndex'] if r[0]==ID)
    assert row[5]==5
    row[1]='深圳建工·宝鹰总部大楼'
    row[2]='写字楼'
    row[5]=HEIGHT
    row[11:13]=['项目资料与航片复原','后海 D14 地块，宝鹰股份封顶资料']
    e['metrics'][ID][3:]=['宝鹰股份封顶资料，119.35 米，地上 26 层',
                          '深灰玻璃、浅色竖梃和顶层围护按航片估色',
                          '双层商业裙房、南北两翼和屋面分区参考设计说明和航片，空中花园层位、设备尺寸估绘。']
    e['revisionProjects'][ID]=TOWER
    e['revisionSources'][ID]=links(e['revisionSources'].get(ID,''),OWNER,DESIGN,PHOTO)
    e['evidenceGrades'][ID]='项目资料 · 航片估绘'
    e['repairSites']=stats
    (REPORT/'地块几何核查.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    (REPORT/'地块依据.md').write_text(f"""# 前三张截图的定位和处理

## 图一、图二，乐信大厦东侧深圳建工·宝鹰总部大楼 B0476

旧模型将该楼与深圳湾万象城二期商场合并，只表达了 5 米高的平顶外壳。按原地图的十六点边界分离该部件，保留同一网格内的其他商场。对照[世界影像]({PHOTO})，可以辨认南北两翼、凹入的连接段、屋顶两排分隔墙与中间的机房。

[宝鹰股份封顶资料]({OWNER})公布建筑高度 119.35 米、地上 26 层。[后海 D14 地块设计说明]({DESIGN})介绍两层商业空间及错层花园。以航片所见为基础估绘机房、立面及花园层位。

在同一张 19 级影像上，此楼屋面相对底脚向东北偏移约 260 像素。作为参照，大家总部一塔的位移约 590 像素（273 米），工行后海大厦约 385 像素（189 米）。按前者反推约 120 米，采用项目公布的高度。

## 图三，大家金融中心西侧和鹏润达广场南侧

[影像]({COURT})中可辨认北侧横路、尺度较小的回转口、斜向浅色步道和入口铺地。旧版庭院裁剪到绿地边界，导致回转口和横路相互分离。此次将回转口两端接入横路，连接现有北、东、西三段路面，补齐东南侧横路的短缺口。原来沿绿带斜穿的灰色道路改为沿底图步道延伸的浅色铺装。种植区避让道路、人行道和建筑。

横路穿过高塔遮挡区的线位参考模型中已有的道路端点内插，绿化边界、树位及入口回转半径为估绘。连通检查仅针对三维模型，不确认现实机动车通行权限。
""",encoding='utf-8')
    print('Lexin east and Dajia',stats,flush=True)
    return doc,blob


def update_tables(doc,directory):
    e=doc['extras']
    r=next(r for r in e['cityIndex'] if r[0]==ID)
    for i,name in enumerate(TABLES):
        path=Path(directory)/name
        with (path if path.exists() else BASE/name).open(encoding='utf-8-sig',newline='') as fp:
            table=list(csv.reader(fp))
        row=next(row for row in table[1:] if row[0]==ID)
        row[1],row[5]=r[1],str(r[5])
        if i:row[7:10]=e['metrics'][ID][3:]
        else:
            row[2]='office'
            row[11:13]=r[11:13]
            row[13]=links(row[13],e['revisionSources'][ID])
            row[14]=TOWER
        with path.open('w',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(table)


if __name__=='__main__':
    doc,blob=apply(*read_glb(BASE/MODEL))
    update_tables(doc,WORK)
    verify(doc,blob,WORK)

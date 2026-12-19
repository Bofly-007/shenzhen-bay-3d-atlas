"""North of Shennan Avenue. Relate individual map POIs to mapped residential
footprints and screen obsolete village polygons against the visible open areas.
"""
import csv
from collections import Counter
import json
import math
from pathlib import Path
import numpy as np
import shapely as sp
from atlas2_audit import ROOT, MODEL, meshes, shape
from build_atlas2 import TABLES, verify
from build_directory_atlas import combine, read_glb
from build_sites import links
from city_detail import indexed
from replace_mapped_parts import _array
from scene import Scene

WORK=ROOT/'dist/repair_north'
SOURCE=ROOT/'dist/detail_area/edition'
REPORT=ROOT/'全景建筑版/七图复核'
BASE='Buildings/Baishizhou North/'
M='BSZ North / '
AERIAL='https://www.arcgis.com/home/webmap/viewer.html?basemap=satellite&level=19&center='
POI='https://map.baidu.com/poi/'
# Each independent point is checked against its own polygon. The paired
# addresses at B0805 share the only mapped outline and are not split by guess.
POINTS={
    'B0792':('祥祺花园-1栋',1605.75,2867.60,'ab815dd1155b4478fb221366'),
    'B0790':('祥祺花园-2栋',1606.3,2840.08,'4eb687619c4f2fac25d2bbb5'),
    'B0788':('祥祺花园-3栋',1606.7,2808.03,'7ae52e65e53d8c9bc72ba164'),
    'B0786':('祥祺花园-4栋',1607.95,2776.71,'4f2a4ac9d69814fb6d3e1ba2'),
    'B0793':('祥祺花园-5栋',1668.87,2877.34,'a23dc52937593a9303ff2d26'),
    'B0791':('祥祺花园-6栋',1671.64,2837.93,'6195124925ebaf430b69d9ea'),
    'B0789':('祥祺花园-7栋',1663.95,2815.91,'428cf4c95aa8bb9aaeb22afd'),
    'B0787':('祥祺花园-8栋',1677.49,2785.14,'ef3df1be467f1945d12dd60b'),
    'B0794':('绿景公寓',1590.47,2910.63,'cf2b2c130afba5944e554715'),
    'B0805':('中信花园-15、16栋',1587.39,3032.05,'29f818410f9fe771a6da39eb'),
    'B0807':('中信花园-14栋',1623.39,3032.45,'dc68a3613b1634cf3913fd98'),
    'B0813':('中信花园-18栋',1578.19,3063.99,'a710cea912d7e671f90cad10'),
    'B0815':('中信花园-17栋',1608.9,3063.2,'d903c057530b14cb97ec84f3'),
    'B0797':('下白石新村-1栋',1798.97,2949.59,'58a44899765f422596f08c98'),
    'B0800':('下白石新村-2栋',1799.58,2978.4,'316a34431a8f646493114c54'),
    'B0801':('下白石新村-3栋',1797.47,2989.6,'951feb45db246616e7e965d6'),
    'B0803':('下白石新村-4栋',1804.39,3019.67,'cfac18cb430f43b43586f4ce'),
    'B0808':('下白石新村-5栋',1788.07,3040.14,'eb7d13a9eba973c2d8eced9f'),
    'B0812':('明珠花园-2栋',1718.49,3056.31,'51cf95e0707fc77043e1921f'),
    'B0814':('明珠花园-1栋',1792.94,3070.14,'901c9a3f1c9f4b5ea0acc494'),
    'B1968':('沙河观景阁',1645.95,3072.41,'87179f8cc4f9110a6849f329'),
    'B0784':('白石洲地铁站-B口',1600.45,2672.04,'c9324d8f256b5f8031f71d92'),
}
# Nearest mapped three-part row to the west, B1772/B1779/B1782, has 21 m
# bodies and staggered roofs. Number of window bands is illustrative only.
RUST={'B0785','B0786','B0787','B0788','B0789','B0790','B0791','B0792','B0793'}
PALE={'B0794','B0796','B0799','B0802','B0805','B0807','B0813','B0815'}
SLIM={'B0797','B0800','B0801','B0803','B0808'}
BRICK={'B0812','B0814'}
TOWERS=RUST|PALE|SLIM|BRICK

def trace(points):
    return sp.Polygon([(1500+x/2,3100-y/2) for x,y in points])

YARDS=[
    trace([(876,22),(1015,8),(1035,21),(1031,222),(988,273),(869,269),(850,174),(889,174)]),
    trace([(720,216),(853,213),(911,275),(720,277)]),
    trace([(708,288),(821,289),(821,324),(708,324)]),
    trace([(831,290),(1013,287),(1009,333),(973,354),(933,350),(915,382),(861,362),(832,324)]),
    trace([(1008,344),(1099,333),(1102,421),(1255,419),(1266,465),(1026,469)]),
    trace([(1044,541),(1126,490),(1221,491),(1237,542),(1149,570),(1117,557),(1086,589)]),
    trace([(1065,606),(1202,576),(1247,608),(1121,653)]),
    trace([(1176,735),(1239,693),(1218,858),(1162,860)]),
    trace([(810,752),(903,739),(897,808),(844,789)]),
    trace([(1054,925),(1152,952),(1150,1039),(1093,1039)]),
    trace([(316,187),(451,191),(424,282),(312,276)]),
    trace([(437,201),(528,193),(533,286),(457,282)]),
]
def cleared(ps):
    site=sp.union_all(YARDS)
    return {k for k,p in ps.items() if k.startswith('G') and p.intersection(site).area/p.area>.66}

def crop(doc,blob,ps):
    allowed={
        'Buildings/Map inventory/Sector 2 4':360,
        'Buildings/Supplemental mapped footprints/Regional context':883,
        'Buildings/District details/深超总与白石洲/Roof edges and bays':1288,
        'Buildings/Facade and roof survey/4 7':448,
        'Buildings/Facade and roof survey/5 7':1108,
        'Buildings/Facade and roof survey/4 8':1320,
        'Buildings/Facade and roof survey/5 8':2418,
    }
    changes={}
    counts=Counter()
    area=sp.union_all(list(ps.values())).buffer(.49,join_style='mitre')
    for path,mat,p in indexed((doc,blob)):
        if path not in allowed:continue
        idx=p['indices']
        ix=_array(doc,blob,idx).reshape(-1,3)
        xyz=_array(doc,blob,p['attributes']['POSITION'])[ix]
        inside=sp.contains_xy(area,xyz[:,:,0],-xyz[:,:,2])
        drop=inside.all(axis=1)
        assert not (inside.any(axis=1)&~drop).any(),path
        if not drop.any():continue
        assert xyz[drop,:,1].max()<8.5
        counts[path]+=int(drop.sum())
        changes[idx]=ix[~drop].tobytes()
    assert counts==allowed,counts
    return changes


def palette(s):
    for name,v in {'ivory':'e3d9c5','rim':'f2eee2','roof':'ccc7b9','amber':'c39677',
                   'beige':'d9c0a5','peach':'d1a08a','slate':'858887','glass':'577381',
                   'pane':'6d8591','iron':'92a1a0','frame':'a39180','tile':'a6614c',
                   'dark':'636564','sun':'efe4ce','gravel':'c8b99f','paving':'b9b9ac'}.items():
        s.mat(M+name,v,.16 if name in ('glass','pane') else .04,.64)


def row_house(s,k,p):
    g=BASE+k
    floors=6 if k in SLIM else 7
    h=3*floors
    wall='peach' if k in BRICK else 'beige' if k in RUST else 'ivory'
    roof='slate' if k in SLIM else 'roof'
    q=list(sp.orient_polygons(p).exterior.coords)
    s.prism(g,M+wall,q,.2,h-.23)
    s.prism(g,M+roof,q,h-.23,h)
    for a,b in zip(q,q[1:]):
        L=math.dist(a,b)
        dx,dy=(b[0]-a[0])/L,(b[1]-a[1])/L
        def point(t,z,r=.04):return a[0]+dx*t+dy*r,a[1]+dy*t-dx*r,z
        def quad(m,t,u,z,w,r):
            s.mesh(g,M+m,[point(t,z,r),point(u,z,r),point(u,w,r),point(t,w,r)],[(0,1,2,3)])
        def slab(m,t,u,z,depth,thick):
            s.box(g,M+m,*point((t+u)/2,z,depth/2-.08),u-t,depth,thick,math.degrees(math.atan2(dy,dx)))
        slab('rim',0,L,h-.24,.26,.55)
        if L<5:continue
        n=max(2,round(L/3.62))
        pitch=L/n
        front=abs(dx)>.8 and L>16
        for j in range(n):
            x=(j+.5)*pitch
            bay=front and j%4 in (1,2)
            left=x-pitch*(.40 if bay else .305)
            right=2*x-left
            if j%4==0 and front:quad('amber' if k in RUST|BRICK else 'rim',x-.46*pitch,x-.38*pitch,.25,h,.084)
            for i in range(floors):
                lo=3*i
                z=lo+(.64 if bay else .93)
                quad('glass' if bay else 'pane',left,right,z,lo+2.59,.066)
                quad('iron',x-.041,x+.041,z,lo+2.59,.095)
                if bay and i:
                    slab('rim',left-.14,right+.14,lo+.08,.77,.145)
                    quad('ivory',left-.14,right+.14,lo+.2,lo+.76,.683)
                    quad('frame',left-.14,right+.14,lo+.83,lo+.93,.696)
            if j%4==1 and front:
                slab('rim',left-.15,left+.04,.2,.71,h-.16)
        if front:slab('sun',.35,L-.35,2.74,.93,.23)
    box=p.minimum_rotated_rectangle
    pts=list(box.exterior.coords)
    a,b=max(zip(pts,pts[1:]),key=lambda ab:math.dist(*ab))
    if b[0]<a[0]:a,b=b,a
    L=math.dist(a,b)
    w=box.area/L
    c,t=(b[0]-a[0])/L,(b[1]-a[1])/L
    x,y=box.centroid.coords[0]
    yaw=math.degrees(math.atan2(t,c))
    def at(u,v,z):return x+c*u-t*v,y+t*u+c*v,z
    def bx(m,u,v,z,length,width,height):
        s.box(g,M+m,*at(u,v,z),length,width,height,yaw)
    if k in RUST|BRICK:
        for sign in (-1,1):
            end=L*.473
            d=sign*w*.316
            s.mesh(g,M+'tile',[at(-end,d,h+.14),at(end,d,h+.14),
                                at(end,0,h+1.22),at(-end,0,h+1.22)],[(0,1,2,3)])
        bx('tile',0,0,h+1.19,L*.956,.27,.13)
    n=max(1,round(L/15.7))
    for j in range(n):
        u=(j+.5)*L/n-L*.5
        v=w*(.25 if k in RUST|BRICK else .14)
        if not p.buffer(-2.2).covers(sp.Point(*at(u,v,h)[:2])):continue
        bx('ivory',u,v,h,4.37,3.48,1.83)
        bx('rim',u,v,h+1.83,4.61,3.83,.19)
        bx('slate',u+.36,v,h+2.02,1.74,1.69,.34)
        if k in PALE:
            bx('rim',u,-v,h,3.16,1.97,.52)
            bx('dark',u,-v,h+.52,2.14,1.31,.06)
    return h


def target(e):
    return {r[0]:r for r in e['cityIndex'] if 1500<r[3]<2250 and r[4]>2580}

def apply(doc,blob):
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True,parents=True)
    rows=target(doc['extras'])
    ps={k:shape(doc['extras']['footprints'][k]) for k in rows}
    vacant=cleared(ps)
    assert len(vacant)==79 and len(TOWERS)==24
    selected=TOWERS|vacant
    change=crop(doc,blob,{k:ps[k] for k in selected})
    s=Scene()
    palette(s)
    high={k:row_house(s,k,ps[k]) for k in sorted(TOWERS)}
    for k in sorted(vacant):
        p=ps[k]
        s.prism(BASE+k,M+('paving' if p.centroid.x<1930 else 'gravel'),list(p.exterior.coords),.14,.26)
        high[k]=.26
    file=WORK/'north.glb'
    info=s.save(file)
    tile=read_glb(file)
    tops={}
    for path,xyz,ix in meshes(*tile):
        pts=xyz[ix.ravel()]
        assert np.isfinite(pts).all()
        tops[path]=max(tops.get(path,0),round(float(pts[:,1].max()),3))
    assert all(BASE+k in tops for k in selected)
    assert max(tops.values())<25
    out,buf=combine((doc,blob),tile,change,replace_paths=set())
    e=out['extras']
    dest=target(e)
    site=sp.union_all(YARDS)
    notes=[]
    for k,r in dest.items():
        old=rows[k][5]
        ll=(113.946+r[3]/111320/math.cos(math.radians(22.5192)),22.5192+r[4]/111320)
        refs=[e['revisionSources'].get(k,''),AERIAL+'%.6f,%.6f'%ll]
        reason='位置或工地边界未充分确定，保留旧轮廓及原估高，待核' if k.startswith('G') else '未另行调整体量'
        overlap=round(100*ps[k].intersection(site).area/ps[k].area,2)
        dist=''
        if k in POINTS:
            name,x,y,uid=POINTS[k]
            dist=round(ps[k].distance(sp.Point(x,y)),2)
            assert dist<=1.7
            refs.append(POI+uid)
            r[1]=name
            if k=='B0805':
                assert ps[k].covers(sp.Point(1566.98,3032.19))
                refs.append(POI+'3428b7af1b1c7730336212fc')
            if k=='B0784':r[2]='地铁出入口'
            r[12]='地图地点落在轮廓内' if dist==0 else '地点邻近轮廓，结合相邻楼号估配'
            reason='补名称，保留原建筑与标高'
        if k in selected:
            e['revisionProjects'][k]=BASE+k
            r[5]=high[k]
            if k in TOWERS:
                roof='红棕屋脊和浅色梯间' if k in RUST|BRICK else '深灰色平屋面' if k in SLIM else '浅色平屋面和分散机房'
                reason='参考相邻住宅及屋顶相对位置估高，补窗列、挑板和'+roof
                basis='比照西侧底图 21 米住宅、屋面相对底脚的偏移估高，未实测。'
                facade='窗带数量、色彩、楼梯间与层高均为估绘。'
                r[11]='住宅排楼影像估绘'
                if k not in POINTS:r[12]='地图住宅分类与屋顶影像，楼号未定'
                e['evidenceGrades'][k]='地图与影像估绘'
            else:
                r[2]='更新区域场地'
                reason='图斑大部落在影像可辨工地、停车区或开放地面，暂按场地表达'
                basis='模型地面基准 0.26 米，实际地坪高程待核。'
                facade='历史图斑保留索引，影像有时间差，未确认现状拆迁及规划楼位。'
                r[11:13]=['影像可见空地暂绘','影像与原街坊图斑叠合，待核']
                e['evidenceGrades'][k]='工地或开敞场地 · 待核'
            e['metrics'][k][3:]=[basis,reason,facade]
        if k in selected or k in POINTS:e['revisionSources'][k]=links(*refs)
        notes.append([k,r[1],r[2],old,r[5],tops.get(BASE+k,''),dist,overlap,reason,links(*refs)])
    with (REPORT/'白石洲北逐项复核.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['编号','楼名','类别','原清单m','新清单m','新几何最高点m','地点到轮廓m','参考开敞区重合百分比','处理及局限','依据'])
        w.writerows(notes)
    info.update(screened=len(rows),housing=len(TOWERS),yards=len(vacant),named=len(POINTS),
                unresolved_G=sum(k.startswith('G') and k not in vacant for k in rows))
    (REPORT/'白石洲北几何核查.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    print('Baishizhou North',info,flush=True)
    return out,buf


def update_tables(doc,directory):
    e=doc['extras']
    rows=target(e)
    for i,t in enumerate(TABLES):
        path=Path(directory)/t
        with path.open(encoding='utf-8-sig',newline='') as fp:table=list(csv.reader(fp))
        for row in table[1:]:
            k=row[0]
            if k not in rows or (k not in POINTS and not e['revisionProjects'].get(k,'').startswith(BASE)):continue
            r=rows[k]
            row[1],row[5]=r[1],str(r[5])
            if i:row[7:10]=e['metrics'][k][3:]
            else:
                row[2]=r[2]
                row[11:13]=r[11:13]
                row[13]=links(row[13],e['revisionSources'][k])
                if k in e['revisionProjects']:row[14]=e['revisionProjects'][k]
        with path.open('w',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(table)


if __name__=='__main__':
    doc,blob=apply(*read_glb(SOURCE/MODEL))
    for table in TABLES:(WORK/table).write_bytes((SOURCE/table).read_bytes())
    update_tables(doc,WORK)
    verify(doc,blob,WORK)

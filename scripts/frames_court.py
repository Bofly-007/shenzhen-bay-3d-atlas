"""Canghai and the research park north of the Software Industry Base.
Build from dist/repair/edition. One mapped identifier per clickable subtree.
"""
import csv, json, math
from pathlib import Path
from collections import Counter
import numpy as np
import shapely as sp
from shapely.affinity import rotate
from atlas2_audit import ROOT, MODEL, meshes, shape
from atlas2_sites import slab, rim, parts
from build_atlas2 import verify, TABLES
from build_directory_atlas import combine, read_glb
from build_sites import scene, links
from city_detail import indexed
from replace_mapped_parts import _array
from aerospace_district import STRIPE
from bay_blocks import rect
from talent_park import curve

SOURCE=ROOT/'dist/repair/edition'
WORK=ROOT/'dist/frames/court'
REPORT=ROOT/'全景建筑版/五图重建'
CAMPUS='B1982 B1983 B2313 B1956 B1942 B1981 B1744 B1745 B1496 B2185 B1450 B2836 B1451 B1893 B1895 B0498 B1542 B0491 B0495 B1448 B1449 B1541 B1921 B1952 B1954 B2184 B2253 B2780 B2824 B2852'.split()
PARK='B2312 B0493 B0631 B0636 B0497 B0492 B0494 B0496 B2872 B2873 B2266 B1946 B2030 B2680 B2039 B1980'.split()
ANC='G1708 G0510 G1455 G0771 G0095 G0684 G2117 G2195 G0339 G1257 G0882 G0435 G1588 G2310 G2202 G0380 G0386 G0603 G0763 G2340 G0173 G0335 G1986 G1232 G1387 G0523 G1445 G0006 G0148 G0829 G0234 G0185 G0552 G1179 G1752 G1131 G0347 G2274 G2383 G2183 G1233 G1600 G2324 G0645 G0579'.split()
KEYS=CAMPUS+PARK+ANC
BASE='Buildings/Research courts/'
AERIAL='https://www.arcgis.com/home/webmap/viewer.html?basemap=satellite&level=20&center='
UNI='https://www.szu.edu.cn/xxgk/xydt.htm'
GBA='https://huggingface.co/datasets/zhu-xlab/GBA.LoD1'
POI='https://map.baidu.com/poi/'
NAMES={
 'B0498':('深圳大学南区食堂','7a6c581be43e26f1ede4a586'),
 'B1956':('深圳大学致真楼','ada1640f5979751be6e9652c'),
 'B2184':('深圳大学致工楼','e96f189bcbe16d2e83a00cc0'),
 'B2824':('深圳大学致腾楼 · 主体','39b4ffaf5d4a0f80b5f42f9b'),
 'B2780':('深圳大学致腾楼 · 基座','39b4ffaf5d4a0f80b5f42f9b'),
 'B1542':('深圳大学致信楼',''),
 'B2253':('深圳大学物理与光电大楼 · 连接段','8a9d56b6515fadc495f08c9c'),
 'B1952':('深圳大学物理与光电大楼 · 南翼','8a9d56b6515fadc495f08c9c'),
 'B1954':('深圳大学物理与光电大楼 · 北翼','8a9d56b6515fadc495f08c9c'),
 'B2852':('深圳大学物理与光电大楼 · 高架连廊','8a9d56b6515fadc495f08c9c'),
 'B2030':('航空航天大厦-一座','83e238f4f717255a49fc8da0'),
 'B2312':('深圳虚拟大学园重点实验室平台大楼','a2933feaf472a5ddf8f0cb00'),
 'B0631':('南京大学深圳产学研基地所在楼群','fb745163da06d1770c0e6b07'),
 'B0493':('兰州大学深圳研究院所在楼群','0e9f7c267618d6e75cbe8612'),
}
EVIDENCE={'B2872':'6bcc05cae24c0f33a9175a16','B2873':'6bcc05cae24c0f33a9175a16',
          'B2266':'fa66f72198568fa0b2077dba','B0494':'1fec545f97f896283fe23140',
          'B1946':'fdff0dbfb5e3465f6b49f31c','B0496':'8f71cd6d36771012c2f1cf21',
          'B0497':'ccf42e774079cc56ddee8b7e','B0492':'1b6fb594571f141b6fa3cc82'}
HEIGHTS={'B0491':18.6,'B0495':37.5,'B0498':31.7}
# Each entry records facade treatment, approximate visual divisions, roof
# layout and the specific geometry used to distinguish the mapped component.
SPEC={
'B1982':('dorm',17,'racks','宿舍折线双翼依次转向，沿长边布置浅色遮阳架和阳台。'),
'B1983':('dorm',17,'grid','宿舍北排转折、端部垂直楼梯带，分区屋顶构架。'),
'B2313':('lab',9,'light','窄翼附楼深窗洞和短边设备间。'),
'B1956':('college',16,'racks','狭长板楼水平挑檐与端部玻璃带，屋顶通长分仓。'),
'B1942':('college',13,'grid','折线教学楼内外檐连续转角，屋顶沿两翼布置遮阳架。'),
'B1981':('college',17,'racks','转角东段屋面错开，玻璃楼梯间和长向挑板。'),
'B1744':('hall',7,'light','两段转折屋顶和短边高窗，参考校园导览图中的致知楼组团。'),
'B1745':('hall',7,'plant','保留内院缺口与北侧折角，短翼顶设回缩设备。'),
'B1496':('clay',4,'tile','低层条楼的红棕色分坡屋顶和横向窗洞。'),
'B2185':('hall',6,'terrace','折角围合庭院，退台内侧布置绿化与设备平台。'),
'B1450':('lobby',3,'light','下层玻璃门厅与二层挑檐，保留上层相邻架空连廊。'),
'B2836':('bridge',6,'line','底标高保留 29 米，跨空连接段增玻璃分格和底部横梁。'),
'B1451':('lobby',3,'terrace','折线基座、退进内院和上人平台。'),
'B1893':('art',10,'grid','临路院楼北翼与转角开间，沿窗带增加外侧遮阳。'),
'B1895':('art',10,'light','临路院楼南翼的折线立面与矩形内院天窗。'),
'B0498':('clay',8,'food','食堂斜切两角，屋面分区和排气百叶围护。'),
'B1542':('art',6,'atrium','致信楼两翼折向中庭，浅色挑板和内侧玻璃采光廊。'),
'B0491':('hall',5,'line','致信楼西端折角延伸段，按屋顶相交边线保留阶差。'),
'B0495':('hall',10,'plant','致信楼中部梯间按独立轮廓抬升，附属立面与主翼对齐。'),
'B1448':('lobby',3,'line','物理与光电大楼南侧入口基座、落地窗和雨檐。'),
'B1449':('lobby',3,'terrace','物理与光电大楼中庭基座，架空连接段下保留开口。'),
'B1541':('core',6,'line','物理与光电大楼北翼端部竖向梯间。'),
'B1921':('core',12,'line','物理与光电大楼南翼端部窄墙与竖向窗。'),
'B1952':('physics',15,'racks','双排实验楼南翼，条形顶构架与竖向幕墙。'),
'B1954':('physics',15,'grid','双排实验楼北翼，条形机房及相邻玻璃连接段。'),
'B2184':('lab',5,'plant','致工楼双向伸出侧翼，沿灰色屋面分组布置设备。'),
'B2253':('bridge',8,'line','物理与光电大楼低区连接段，沿原地图独立索引。'),
'B2780':('lobby',3,'court','致腾楼基座，保留东侧内院和架高的院内花池。'),
'B2824':('college',7,'round','致腾楼弧边外翼从基座上方起建，沿圆角做连续遮阳。'),
'B2852':('bridge',2,'line','保留双翼间 53 至 59 米架空跨段，底面附格栅梁。'),
'B2312':('lab',9,'plant','研究平台长向灰屋面分组通风排架和入口雨檐。'),
'B0493':('park',10,'curve','东西楼翼以曲线屋面色带穿过转角，保留两处独立内凹。'),
'B0631':('park',9,'curve','南京大学产学研楼沿不规则庭院折返，保留曲线浅色带。'),
'B0636':('park',10,'curve','中地大楼折入庭院的端翼，保留北端回折的浅色挑檐。'),
'B0497':('lab',13,'twins','两片独立高翼以约 12 米的低楼相连，低区保留可见屋顶。'),
'B0492':('aluminium',8,'light','中山大学产学研大楼屋面回缩、长向格栅和高窗。'),
'B0494':('aluminium',15,'racks','北理工创新大厦窄向窗框、半开机械顶层和侧向百叶。'),
'B0496':('sanhang',21,'blade','三航科技大厦折入边线、深竖缝、分区金属屋顶和散热排架。'),
'B2872':('bay',32,'bay','湾区创新大厦南塔屋面密排长肋、内退玻璃、层间银色板。'),
'B2873':('bay',32,'bay','湾区创新大厦北塔独立朝向，内置设备槽和高区通风百叶。'),
'B2266':('hotel',8,'garden','中科纳能大厦折向道路，东端绿化平台和三段独立设备带。'),
'B1946':('jet',15,'curve','航空航天二号楼斜切端头，屋顶浅色曲线转折。'),
'B2030':('jet',18,'fin','航空航天一座收分端部，屋顶随长边布置深色窄肋。'),
'B2680':('groove',25,'notch','方塔对侧留出凹口，较深的金属百叶和内退设备槽。'),
'B2039':('jet',19,'stripe','北科大厦灰色屋面中部浅色带，玻璃外墙竖框与窄肋。'),
'B1980':('satellite',17,'wedge','卫星大厦收分露台、三角状浅色栅顶及通风井。'),
}
assert set(SPEC)==set(CAMPUS+PARK)
TREES=set('G1708 G1455 G0095 G2117 G2310 G2202 G0380 G0603 G2340 G1387 G1752 G1131 G1600'.split())
PAVING=set('G0510 G0771 G0684 G0339 G1257 G0386 G0763 G0173 G0335 G1986 G1232 G0523 G1445 G0234 G0552 G1179 G0347 G2274 G2383 G2183 G1233 G2324 G0645 G0579'.split())


def palette(s):
    for k,v in {'ice':'e5e8e6','shell':'f1eee6','sand':'cbb797','rust':'aa735a','panel':'baa99b',
                'shadow':'314957','lake':'536f81','sky':'7698a8','window':'537789','deepblue':'345973',
                'blinds':'95a6a9','roof':'939691','tin':'b4c1c2','brass':'977458','terracotta':'b87555',
                'olive':'71905b','garden':'90aa72','ink':'384647','tree':'507150','hedges':'658654',
                'deck':'b69977','joint':'71818b','darktile':'68757a'}.items():
        s.mat('Bay2 fc'+k,v,.2 if k in ('ice','lake','sky','deepblue') else .05,.36 if k in ('sky','lake','window','deepblue') else .67)


def paint(s,g,m,points):
    s.mesh(g,'Bay2 fc'+m,points,[tuple(range(len(points)))])


def base(s,g,m,p,z,h):
    if not p.is_empty and h>z:slab(s,g,'fc'+m,p,z,h)


def edge(s,g,m,p,z,w,h):
    if not p.is_empty:rim(s,g,p,z,'fc'+m,w,h)


def coat(s,g,m,p,z):
    for q in parts(p):
        for face in sp.get_parts(sp.constrained_delaunay_triangles(q)):
            paint(s,g,m,[(x,y,z) for x,y in list(sp.orient_polygons(face).exterior.coords)[:3]])

def elevations(s,g,p,z,h,n,kind):
    glazed=kind in ('aluminium','bay','groove','sanhang','jet','satellite','bridge','physics','lobby','core')
    warm=kind in ('dorm','clay','hotel')
    wall='lake' if glazed else 'sand' if warm else 'shell'
    if kind in ('jet','sanhang'):wall='deepblue'
    glass='sky' if kind in ('college','lab','art') else 'window' if warm else 'shadow'
    pitch=1.84 if glazed else 3.15 if warm else 3.48
    base(s,g,wall,p,z,h)
    for q in parts(p):
        for ring in [q.exterior,*q.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                L=math.dist(a,b)
                if L<1:continue
                dx,dy=(b[0]-a[0])/L,(b[1]-a[1])/L
                def pt(t,v,d):return a[0]+t*dx+d*dy,a[1]+t*dy-d*dx,v
                def strip(m,l,r,u,v,d):
                    paint(s,g,m,[pt(l,u,d),pt(r,u,d),pt(r,v,d),pt(l,v,d)])
                def ledge(m,l,r,u,v,d):
                    strip(m,l,r,u,v,d)
                    paint(s,g,m,[pt(l,v,0),pt(l,v,d),pt(r,v,d),pt(r,v,0)])
                    paint(s,g,'joint',[pt(l,u,d),pt(l,u,0),pt(r,u,0),pt(r,u,d)])
                count=max(1,round(L/pitch))
                w=L/count
                step=(h-z)/n
                for i in range(n):
                    floor=z+step*i
                    lo=floor+step*(.08 if glazed or i==0 else .21)
                    hi=floor+step*.82
                    strip('shadow' if i==0 else glass,.06,L-.06,lo,hi,.048)
                    strip('blinds' if glazed else wall,.02,L-.02,hi,hi+.087,.069)
                    if kind in ('dorm','art','bay','college','jet','lobby'):
                        v=floor+.14
                        depth=.82 if kind in ('art','dorm') else .52
                        ledge('shell' if kind!='jet' else 'tin',0,L,v,v+.16,depth)
                        if kind=='dorm' and i>0:
                            strip('panel',.03,L-.03,v+.23,v+.8,depth-.06)
                            strip('ice',0,L,v+.94,v+1.02,depth-.04)
                    elif kind in ('groove','physics','sanhang') and i%4==0:
                        ledge('tin',0,L,hi,hi+.19,.34)
                    if i==0 and L>20 and z<1:
                        ledge('ice',.33*L,.67*L,hi,hi+.24,1.68)
                        for frac in (.35,.42,.50,.58,.65):
                            strip('brass' if warm else 'ice',L*frac-.08,L*frac+.08,z,hi,.24)
                        strip('shadow',L*.42,L*.58,z+.08,hi-.11,.21)
                for j in range(count+1):
                    t=j*w
                    width=.062 if glazed else .3 if kind=='lab' else .23
                    l,r=max(t-width,0),min(t+width,L)
                    is_fin=kind in ('groove','physics','sanhang','aluminium','bay','satellite') and j%2==0
                    depth=.56 if is_fin else .15
                    strip('ice' if is_fin else 'tin' if glazed else wall,l,r,z+.03,h-.05,depth)
                    if is_fin or kind in ('dorm','art','park'):
                        d=.85 if not glazed else depth
                        paint(s,g,'ice',[pt(t,z+.03,0),pt(t,z+.03,d),pt(t,h-.05,d),pt(t,h-.05,0)])
                    if not glazed and j<count:
                        strip('joint',t+.5*w-.05,t+.5*w+.05,z+.18,h-.1,.084)
                if kind in ('bay','aluminium','sanhang','groove','physics') and L>17:
                    # Recessed lobby glazing and structural edges visible at close range.
                    ledge('ice',.21*L,.79*L,z+step*.84,z+step*.93,2.13)
                    for t in (.22,.31,.69,.78):
                        s.box(g,'Bay2 fctin',*pt(t*L,z,1.64),.36,.37,step*.84,math.degrees(math.atan2(dy,dx)))
                    for t in (.09,.9):strip('tin',t*L,t*L+.41,z,h,.33)
                    for lane in range(4):strip('blinds',.12*L,.88*L,h-step+lane*.23,h-step+.09+lane*.23,.32)
                if kind in ('sanhang','groove','hotel') and L>26:
                    strip('ink' if glazed else 'brass',L*.46,L*.54,z+step,h,.59)
                    for t in (.46,.54):strip('ice',L*t-.12,L*t+.12,z+step,h,.62)


def roof(s,k,g,p,z,h,kind):
    def trim(q,r):return q.buffer(-r,join_style='mitre',mitre_limit=1.8)
    deck=trim(p,.58)
    edge(s,g,'ice',p,z,.37,min(h-z,.67))
    coat(s,g,'darktile' if kind in ('curve','stripe','bay','blade','fin','notch') else 'roof',deck,z+.035)
    def louvre(q,a,spacing,w,level,depth,m):
        if q.is_empty:return
        origin=q.centroid.coords[0]
        x,y,X,Y=rotate(q,-a,origin).bounds
        for i in np.arange(x+.5,X,spacing):
            stripe=rotate(rect(i,(y+Y)/2,w,Y-y+2),a,origin).intersection(q)
            base(s,g,m,stripe,level,level+depth)
    def vent(q,z0,h0,a):
        if q.area<12:return
        base(s,g,'tin',q,z0,h0-.43)
        coat(s,g,'ink',trim(q,.41),h0-.42)
        louvre(trim(q,.32),a,1.22,.27,h0-.42,.42,'blinds')
    if kind=='curve':
        stripe=curve(STRIPE[k],1.15).buffer(.61).intersection(deck)
        coat(s,g,'shell',stripe,z+.11)
        edge(s,g,'panel',trim(p,.72),z+.045,1,.21)
        coords={'B0636':(-598,1446,25,9,0),'B0631':(-610,1351,12,8,0),
                'B0493':(-689,1232,11,7,36),'B1946':(-950,1224,8,6,0)}[k]
        vent(rect(*coords).intersection(deck),z+.06,h,coords[-1])
        return
    if kind=='garden':
        q=deck.intersection(rect(-906,1143,37,30,39))
        base(s,g,'olive',q,z+.04,z+.67)
        louvre(trim(q,.37),39,4.4,1.05,z+.67,.07,'deck')
        edge(s,g,'hedges',deck,z+.1,1.18,.56)
        for x,y,a in [(-1021,1123,68),(-1001,1157,-18),(-954,1153,10)]:
            vent(rect(x,y,27,10,a).intersection(deck),z+.05,h,a)
        return
    if kind=='stripe':
        coat(s,g,'ice',curve([(-1115,1068),(-1117,1077),(-1116,1088),(-1111,1098)],1).buffer(.66).intersection(deck),z+.12)
        vent(rect(-1120,1084,11,6,-23).intersection(deck),z+.05,h,-23)
        return
    if kind=='wedge':
        well=sp.Polygon([(-1164,1019),(-1121,1021),(-1121,1036),(-1158,1054)]).buffer(-3.4).buffer(3.4).intersection(deck)
        base(s,g,'darktile',well,z+.05,z+.3)
        edge(s,g,'ice',well,z+.31,.69,1.38)
        louvre(trim(well,.78),-27,1.82,.38,h-.58,.58,'ice')
        return
    if kind=='notch':
        c=p.centroid.coords[0]
        x,y=c
        cuts=sp.union_all([rotate(rect(x+i*20,y,14,13),-36,c) for i in (-1,1)])
        q=trim(p,2.1).difference(cuts)
        edge(s,g,'ice',q,z+.07,.72,h-z-.07)
        vent(rect(x,y,19,13,-36).intersection(q),z+.08,h,-36)
        for j in (-12,12):
            vent(rotate(rect(x,y+j,32,7),-36,c).intersection(q),z+.07,h-.24,-36)
        return
    for q in parts(deck):
        if q.area<10:continue
        pts=list(q.minimum_rotated_rectangle.exterior.coords)
        a,b=max(zip(pts,pts[1:]),key=lambda ab:math.dist(*ab))
        L=math.dist(a,b)
        yaw=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
        if k in ('B2872','B2873','B0496','B0494','B0492'):yaw=39
        mic=sp.maximum_inscribed_circle(q,tolerance=.19)
        x,y=mic.coords[0]
        r=mic.length
        if kind in ('bay','blade','racks','grid','round'):
            width=5.1 if kind in ('bay','blade') else 2.3 if kind=='round' else 3.55
            zone=trim(q,.93)
            space=zone.difference(trim(zone,width))
            base(s,g,'darktile',space,z+.05,z+.24)
            edge(s,g,'tin',zone,z+.24,.34,h-z-.58)
            if kind in ('bay','blade'):
                vent(rect(x,y,21,12,yaw).intersection(q),z+.1,h-.31,yaw)
                louvre(space,yaw,1.42,.36,h-.37,.37,'ice')
                louvre(trim(zone,width+.7),yaw,4.91,.21,h-.57,.28,'tin')
            else:
                louvre(space,yaw,3.64,.38,h-.44,.44,'ice')
                if kind=='grid':louvre(space,yaw+90,4.55,.33,h-.61,.33,'shell')
                vent(rect(x,y,min(15,r*1.45),min(7,r),yaw).intersection(q),z+.12,h,yaw)
        elif kind in ('terrace','court'):
            beds=trim(q,1.75)
            base(s,g,'garden',beds,z+.05,z+.3)
            edge(s,g,'hedges',beds,z+.3,.72,.36)
            louvre(trim(beds,1.04),yaw,8.4,1.4,z+.3,.07,'deck')
        elif kind=='tile':
            x,y=q.minimum_rotated_rectangle.centroid.coords[0]
            for u,v in zip(pts,pts[1:]):
                if math.dist(u,v)<L*.8:continue
                def ridge(t):
                    return t[0]+x-(u[0]+v[0])/2,t[1]+y-(u[1]+v[1])/2,h
                paint(s,g,'terracotta',[(*u,z+.32),(*v,z+.32),ridge(v),ridge(u)])
        elif kind in ('food','fin','atrium'):
            louvre(trim(q,1.6),yaw,1.69 if kind=='fin' else 5.6,.37,z+.11,.32,'tin')
            vent(rect(x,y,r*1.52,r*.79,yaw).intersection(q),z+.08,h,yaw)
            if kind=='atrium':
                top=sp.LineString([(-1372,1240),(-1350,1272),(-1333,1311),(-1301,1318)]).buffer(3).intersection(q)
                base(s,g,'sky',top,z+.46,h-.24)
                louvre(top,51,2.73,.26,h-.24,.24,'ice')
        else:
            a=rect(x,y,1.48*r,r*.78,yaw).intersection(q)
            if kind=='light':
                base(s,g,'sky',a,z+.05,h-.44)
                louvre(a,yaw,1.76,.14,h-.44,.44,'ice')
            elif kind=='line':
                edge(s,g,'tin',trim(q,.45),z+.06,.37,.62)
                base(s,g,'roof',a,z+.07,h)
            else:vent(a,z+.09,h,yaw)

def draw(s,k,p,h,z,style,count,layout):
    g=BASE+k
    levels=[(p,z,h,count,layout)]
    if k=='B0497':
        ends=sp.union_all([sp.box(-763,1332,-662,1383),sp.box(-765,1415,-660,1462)])
        levels=[(p.intersection(ends),z,h,count,'plant'),(p.difference(ends),z,12,3,'terrace')]
    for q,low,high,n,roofkind in levels:
        deck=high-min(2.9 if high>50 else 2.2,(high-low)*.18)
        elevations(s,g,q,low,deck,n,style)
        roof(s,k,g,q,deck,high,roofkind)
        if k=='B2780':
            # Carry the upper wing on a continuous load-bearing rim. Preserve
            # the courtyard aperture and avoid floating the wing above the roof.
            edge(s,g,'panel',q,high-.8,.72,.8)
        if low>20:
            base(s,g,'tin',q,low,low+.32)
            edge(s,g,'joint',q,low,.6,.81)


def ancillary(s,k,p,h):
    g=BASE+k
    if k in TREES:
        base(s,g,'garden',p,.21,.48)
        edge(s,g,'olive',p,.48,.44,.24)
        return '树冠下区域','原轮廓处主要可见树冠，按低矮绿化表达，林下设施待核。'
    if k in PAVING:
        base(s,g,'roof',p,.19,.34)
        return '院落及附属场地','影像可见院落、硬地或施工区域，独立建筑待核。'
    if k=='G0006':
        elevations(s,g,p,.25,5.56,1,'clay')
        base(s,g,'rust',p,5.56,6.24)
        edge(s,g,'shell',p,6.24,.34,.39)
        for i in range(-2,3):
            band=rotate(rect(-831.1,1169.3+i*14.8,38,1.2),37,(-831.1,1169.3)).intersection(p.buffer(-.5))
            base(s,g,'tin',band,6.24,6.78)
        base(s,g,'ice',rect(-831,1169,7,5,37),6.24,7.2)
        return '低层附属建筑','按航片红褐色长屋面分段、浅色横向带和中部设备估绘。'
    elevations(s,g,p,.24,h-.55,1,'lobby')
    edge(s,g,'tin',p,h-.55,.36,.55)
    coat(s,g,'roof',p.buffer(-.44),h-.52)
    return '低层附属建筑','按原附属轮廓估绘檐口、浅色屋面和门窗，层数待核。'


def trim(doc,blob,ps):
    allowed={
        'Buildings/Map inventory/Sector -3 1':13,
        'Buildings/Map inventory/Sector -2 1':443,
        'Buildings/Map inventory/Sector -2 2':713,
        'Buildings/Supplemental mapped footprints/Houhai core':504,
        'Buildings/District details/后海与高新区/Roof edges and bays':938,
        **{'Buildings/Facade and roof survey/'+k:v for k,v in {'-5 2':48,'-4 2':146,'-4 3':472,
             '-3 4':372,'-4 4':48,'-3 3':1124,'-3 2':426,'-2 3':424}.items()},
    }
    area=sp.union_all(list(ps.values())).buffer(.41,join_style='mitre')
    paths={'Landmarks/Shenzhen University Yuehai/致理楼'}
    counts=Counter()
    changed={}
    for path,mat,prim in indexed((doc,blob)):
        if path.startswith('Buildings/') and any(k in path for k in KEYS):
            if path.startswith('Buildings/Architectural roof studies/'):paths.add(path)
            elif path.startswith(('Buildings/Map inventory/','Buildings/SZU infill/','Buildings/Aviation and R and D/')):
                paths.add(path.rsplit('/',1)[0])
            else:raise ValueError(path)
        if path not in allowed:continue
        i=prim['indices']
        ix=_array(doc,blob,i).reshape(-1,3)
        xyz=_array(doc,blob,prim['attributes']['POSITION'])[ix]
        inside=sp.contains_xy(area,xyz[:,:,0],-xyz[:,:,2])
        drop=inside.all(axis=1)
        assert not (inside.any(axis=1)&~drop).any(),path
        if not drop.any():continue
        counts[path]+=int(drop.sum())
        changed[i]=ix[~drop].tobytes()
    assert counts==allowed,counts
    assert all(len(k.split('/'))>=3 for k in paths)
    return changed,paths


def apply(doc,blob):
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True,parents=True)
    e=doc['extras']
    ps={k:sp.orient_polygons(shape(e['footprints'][k])) for k in KEYS}
    rows={r[0]:r for r in e['cityIndex']}
    changes,paths=trim(doc,blob,ps)
    s=scene()
    palette(s)
    notes={}
    for k in CAMPUS+PARK:
        style,n,layout,desc=SPEC[k]
        z=9 if k=='B2824' else max(.23,rows[k][6])
        q=ps[k]
        if k=='B2780':
            q=q.difference(rect(-1430,1101,27,49,-11))
        if k=='B2780':
            base(s,BASE+k,'panel',ps['B2824'].intersection(q).buffer(-.04,join_style='mitre'),7.65,9.)
        draw(s,k,q,HEIGHTS.get(k,rows[k][5]),z,style,n,layout)
        notes[k]=(rows[k][2],desc)
    for k in ANC:notes[k]=ancillary(s,k,ps[k],rows[k][5])
    file=WORK/'court.glb'
    info=s.save(file)
    tile=read_glb(file)
    tops={}
    for path,xyz,ix in meshes(*tile):
        pts=xyz[ix.ravel()]
        assert np.isfinite(pts).all()
        tops[path]=max(tops.get(path,0),round(float(pts[:,1].max()),3))
    assert all(BASE+k in tops for k in KEYS)
    out,buf=combine((doc,blob),tile,changes,replace_paths=paths)
    e=out['extras']
    dest={r[0]:r for r in e['cityIndex']}
    report=[]
    for k in KEYS:
        r=dest[k]
        uid=EVIDENCE.get(k,'')
        if k in NAMES:r[1],uid=NAMES[k]
        category,note=notes[k]
        r[2]=category
        h=HEIGHTS.get(k,r[5])
        if k in ANC:h=tops[BASE+k]
        if k=='B2824':r[6]=9
        r[5]=h
        assert tops[BASE+k]<=h+.03,(k,h,tops[BASE+k])
        basis=e['metrics'][k][3]
        ll=(113.946+r[3]/111320/math.cos(math.radians(22.5192)),22.5192+r[4]/111320)
        refs=[e['revisionSources'].get(k,''),AERIAL+'%.6f,%.6f'%ll]
        if uid:refs.append(POI+uid)
        if k in CAMPUS:refs.append(UNI)
        if k in HEIGHTS:
            refs.append(GBA)
            basis=f'原地图默认 5 米，GlobalBuildingAtlas 轮廓匹配估值 {h} 米，未实测。'
        if k in ANC:basis='附属图斑按航片判读，清单采用模型最高点。'
        caution='开间、幕墙、楼层分隔、屋面设备和色彩按影像与邻楼估绘，缺少竣工图。'
        if k in ANC:caution='原图斑保留索引，影像与现状可能有时间差。'
        e['metrics'][k][3:]=[basis,note,caution]
        r[11:13]=['深大沧海与产学研建筑复核','轮廓与航片对照，细部估绘']
        e['revisionProjects'][k]=BASE+k
        e['revisionSources'][k]=links(*refs)
        e['evidenceGrades'][k]='地图与影像估绘'
        report.append([k,r[1],r[2],rows[k][5],h,r[6],tops[BASE+k],basis,note,caution,e['revisionSources'][k]])
    with (REPORT/'图三四逐项依据.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['编号','名称或楼群','类别','原高度m','采用高度m','底标高m','模型最高点m','高度依据','处理','局限','参考'])
        w.writerows(report)
    info.update(campus=len(CAMPUS),research=len(PARK),supplemental=len(ANC),tree=len(TREES),paving=len(PAVING))
    (REPORT/'图三四几何核查.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    print('Research courts',info,flush=True)
    return out,buf

def update_tables(doc,directory):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,t in enumerate(TABLES):
        path=Path(directory)/t
        with path.open(encoding='utf-8-sig',newline='') as fp:
            table=list(csv.reader(fp))
        for row in table[1:]:
            k=row[0]
            if k not in KEYS:continue
            r=rows[k]
            row[1],row[5],row[6]=r[1],str(r[5]),str(r[6])
            if i:row[7:10]=e['metrics'][k][3:]
            else:
                row[2]=r[2]
                row[11:13]=r[11:13]
                row[13]=links(row[13],e['revisionSources'][k])
                row[14]=e['revisionProjects'][k]
        with path.open('w',encoding='utf-8-sig',newline='') as fp:
            csv.writer(fp).writerows(table)

if __name__=='__main__':
    doc,blob=apply(*read_glb(SOURCE/MODEL))
    for table in TABLES:(WORK/table).write_bytes((SOURCE/table).read_bytes())
    update_tables(doc,WORK)
    verify(doc,blob,WORK)

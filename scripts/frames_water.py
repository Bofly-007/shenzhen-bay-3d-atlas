"""Fifth frame, the two blocks north of Houhai channel. Local metres."""
import csv, math
from pathlib import Path
import numpy as np
import shapely as sp
from shapely.affinity import rotate
from atlas2_audit import ROOT, MODEL, meshes,shape
from atlas2_sites import slab,rim,tree,facade,parts
from bay_blocks import rect,oval
from build_atlas2 import TABLES, verify
from build_directory_atlas import read_glb,combine
from build_sites import scene,links
from city_detail import indexed,points
from one_bay import panel
from replace_mapped_parts import _array
from yuehai_streets import flat
from houhai_blocks import strips

BASE=ROOT/'dist/repair/edition'
WORK=ROOT/'dist/frames/water'
REPORT=ROOT/'全景建筑版/五图重建'
POI='https://map.baidu.com/poi/'
CAT='https://www.skyscrapercenter.com/building/x/'
# Names, map point or project locator, and individual shape cues.
INFO={
 'B2923':('中洲控股中心 A 座 · 深圳中洲万豪酒店','e02defe81ee085ee4354d741','圆角高塔、连续亮色横带、内凹设备庭与顶部围护'),
 'B2891':('中洲控股中心 B 座','1e2301dabb147afeb54f544b','长方形圆角塔楼、南北面横窗、屋面分区平台'),
 'B2814':('中洲控股中心 · 西连廊','05354b336839601fb23c8188','两栋间抬高连体商业，保留下穿净空'),
 'B2815':('中洲控股中心 · 北连廊','05354b336839601fb23c8188','北端横向连接段与折线立面'),
 'B2818':('中洲控股中心 · 东南裙楼','05354b336839601fb23c8188','圆角商业裙楼与屋顶内院、分段种植带和玻璃门廊'),
 'B2807':('天利中央广场一期 · 商业裙楼','ac21cd72a1c7c9aa6c3e1bf6','围合后侧塔楼，东南设备平台分区'),
 'B2734':('天利中央广场一期 · A 座','633a4a58b6c2cbff87330445','深色塔楼外框、露天设备院与偏置机房'),
 'B2806':('天利名城购物中心','22e11407be87d4add5b74e52','双塔南侧商业、沿街店面、机房和检修通道'),
 'B2896':('天利中央商务广场二期 · 东塔','626e25f8f960d229b13c813e','东西两列设备带、内院隔墙与塔冠收边'),
 'B2897':('天利中央商务广场二期 B 座','3f16034eb3708de8cd04ef57','南北边缘设备群与中央退台机房'),
 'B2890':('海岸大厦西座','8a11388957967ee7220220c7','折面两翼、沿长轴的窄顶设备区及南北尖角'),
 'B1479':('海岸大厦西座 · 商业裙楼','8a11388957967ee7220220c7','西南圆形入口顶、塔脚南侧分隔机房与矮墙'),
 'B1478':('海岸大厦东座 · 商业裙楼','bd074d2823cfb7b5a7c75632','南沿错列商业雨棚、东部机组和屋面条形花池'),
 'B2853':('海岸大厦东座 · 西翼','bd074d2823cfb7b5a7c75632','西翼浅色水平窗套、低屋顶与小型设备间'),
 'B2097':('海岸大厦东座 · 主楼','bd074d2823cfb7b5a7c75632','东翼深色玻璃横带、东西向长机房和两侧分隔设备间'),
 'B2084':('深圳凯宾斯基酒店 · 塔楼','cc788fde72b5dc9388fc0643','扇形客房立面、南向弧形水平窗带与屋面椭圆构架'),
 'B0478':('凯宾斯基酒店与 OK Mall 潮流广场 · 裙楼','e1a0eac8334ede923913fd07','东侧弧形屋顶与中央绿色场地，保留塔楼凹口'),
 'B2821':('深圳保利剧院','a3e8341c6ecca1eb4bfd3f89','保留双曲金属壳、加密检修分缝、入口雨棚与侧翼挑檐'),
 'B2804':('保利文化广场','004c43c1faaa989d50e5c55f','L 形大屋面、横向和斜向玻璃采光带、南侧街铺与挑檐'),
 'B2813':('海岸城购物中心','d4c2b0f11ef8bfca4bcc4a75','西部环状分片天窗、圆形玻璃顶、阶梯屋顶和东侧设备区'),
 'B2770':('海岸城购物中心 · 东平台','5f02d1f4a52c3e41b7265531','开放庭院和东侧沿街檐口、绿化平台'),
 'B2771':('海岸城购物中心 · 西平台','cd19130c8da6d28f30621216','西侧店面围合与廊下外挑雨棚'),
 'B0374':('后海河道南侧 · 长跨低层楼','','图下沿可见的长条浅色屋面，按航片补屋脊、面板和侧厅'),
 'B2177':('保利剧院南侧 · 校园教学楼','','图下沿可见的多翼楼，增补楼梯间和遮阳构件')}
BATCH={'B1479','B1478','B2814','B2815','B2818'}
EXTRA={'B2821','B2770','B2771','B0374','B2177'}
LANDMARKS={'B2923':'Shenzhen Zhongzhou Holdings Financial Center',
           'B2891':'Shenzhen Zhongzhou Holdings Financial Center Tower B','B2890':'Shenzhen Coastal City West Tower'}
PALETTE={'wwglass':'64818c','wwaqua':'769698','wwdark':'405c6b','wwband':'a5b3b7','wwsilver':'e1e5e1',
         'wwslate':'6b7d84','wwsand':'d0bfa8','wwtile':'b6aea2','wwbronze':'aa835e','wwshadow':'394b56',
         'wwstore':'719193','wwlight':'e7decc','wwedge':'e3e0d9','wwroof':'a89f94','wwmesh':'889392'}

def group(e,k):
    if k in BATCH:return 'Buildings/Waterfront blocks/'+k
    if k in LANDMARKS:return 'Landmarks/Lakefront skyline/'+LANDMARKS[k]
    return e['revisionProjects'][k]


def detach(base,plans):
    select=sp.union_all([plans[k].buffer(1.24)for k in BATCH])
    changes={}
    roof=[]
    for g,m,p in indexed(base):
        if g not in ('Buildings/Map inventory/Sector -3 0','Buildings/Map inventory/Sector -2 0',
                     'Buildings/Facade and roof survey/-5 0','Buildings/Facade and roof survey/-4 0'):continue
        v=points(base,p,3)
        pick=sp.contains_xy(select,v[:,:,0],v[:,:,2]).all(1)
        if not pick.any():continue
        assert v[pick,:,1].max()<35
        ix=_array(*base,p['indices']).reshape(-1,3)
        changes[p['indices']]=ix[~pick].tobytes()
        if 'roof' in m.lower():roof.extend(sp.polygons(v[pick][:,:,[0,2]]))
    check=sp.union_all(roof)
    for k in BATCH:
        assert check.intersection(plans[k]).area>plans[k].area*.995,k
    return changes


def plate(s,g,material,p,z,h):
    if p.area>.05:slab(s,g,material,p,z,h)


def framed(s,g,p,lo,hi,n,glass,band,web,pitch,width,deep=.24):
    """Actual return faces beneath each horizontal projecting band."""
    slab(s,g,glass,p,lo,hi)
    for region in parts(p):
        for a,b in zip(region.exterior.coords,region.exterior.coords[1:]):
            l=math.dist(a,b)
            if l<.28:continue
            dx=(b[1]-a[1])*deep/l;dy=(a[0]-b[0])*deep/l
            for j in range(n):
                z=lo+(hi-lo)*j/n
                panel(s,g,'Bay2 '+band,a,b,z,z+width,deep)
                if l>2:
                    s.mesh(g,'Bay2 '+web,[(x+t*dx,y+t*dy,z+width)for t,(x,y)
                                         in [(0,a),(1,a),(1,b),(0,b)]],[(0,1,2,3)])
            bays=max(1,round(l/pitch))
            for j in range(bays):
                t=j/bays
                panel(s,g,'Bay2 '+web,a,b,lo,hi,deep*.82,t,min(1,t+.16/l))
    return p


def entry(s,g,p,lo,h,commercial=False):
    lobby=p.buffer(-.92,join_style='mitre')
    slab(s,g,'wwshadow',lobby,lo,h-.48)
    facade(s,g,lobby,lo+.16,h-.48,2.55)
    slab(s,g,'wwedge',p,h-.48,h)
    for q in parts(p):
        for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
            length=math.dist(a,b)
            if length<10:continue
            cnt=max(1,round(length/(6.2 if commercial else 8.4)))
            for j in range(cnt):
                t=(.5+j)/cnt
                x=a[0]+t*(b[0]-a[0]);y=a[1]+t*(b[1]-a[1])
                s.rod(g,'Bay2 wwband',(x,y,lo),(x,y,h-.4),.25,7)
            if length>25:
                axis=sp.LineString([a,b])
                p1,p2=[axis.interpolate(length*t)for t in (.33,.67)]
                hood=sp.LineString([p1,p2]).buffer(2.72,cap_style='flat')
                slab(s,g,'wwbronze',hood,h-1.71,h-1.47)
                slab(s,g,'wwsilver',hood,h-1.47,h-1.28)


def unit(s,g,inset,x,y,w,d,a,z,h,system='room'):
    q=rect(x,y,w,d,a).intersection(inset)
    if q.area<2:return
    slab(s,g,'wwmesh' if system=='vent' else 'wwtile',q,z,h-.21)
    slab(s,g,'wwslate' if system=='vent' else 'wwsilver',q,h-.21,h-.09)
    if system=='vent':
        strips(s,g,q.buffer(-.19),'wwband',h,1.1,a+90,.24)
    elif system=='fans':
        for i in np.arange(-w/2+1.76,w/2,3.6):
            co,si=math.cos(math.radians(a)),math.sin(math.radians(a))
            c=sp.Point(x+i*co,y+i*si)
            if q.contains(c.buffer(1.35)):
                slab(s,g,'wwshadow',c.buffer(1.31,quad_segs=4),h-.09,h-.03)
                flat(s,g,'wwmesh',c.buffer(.52,quad_segs=3),h)
    else:
        rim(s,g,q,h-.09,'wwedge',.19,.09)
        if min(w,d)>=7:
            flat(s,g,'wwroof',q.buffer(-.66),h-.047)
            strips(s,g,q.buffer(-.69),'wwedge',h-.013,3.51,a+90,.19)
            for reg in parts(q):
                for u,b in zip(reg.exterior.coords,reg.exterior.coords[1:]):
                    if math.dist(u,b)>5:
                        for j in range(4):
                            a0=z+(h-z)*(.24+j*.12)
                            panel(s,g,'Bay2 wwmesh',u,b,a0,a0+.065,.083,.08,.91)


# The plan and roof layout are separate for each frontage. Positions are
# corrected from the oblique image using the offset of the entire tower.
OFFICES={
 'B2923':(61,'wwglass','wwsilver','wwband',1.94,.76,8.7,[
   (-1803,149,23,18,-8,'room'),(-1804,133,27,5,-8,'fans'),(-1800,164,28,5,-8,'vent')]),
 'B2891':(41,'wwaqua','wwband','wwsilver',2.55,.6,5.6,[
   (-1728,184,22,12,-8,'room'),(-1746,188,6,15,-8,'vent'),(-1710,179,5,12,-8,'vent')]),
 'B2734':(33,'wwdark','wwmesh','wwsilver',2.18,.92,6.9,[
   (-1736,282,19,10,-7,'room'),(-1735,272,30,5,-7,'fans'),(-1732,295,32,5,-7,'vent')]),
 'B2897':(31,'wwglass','wwsilver','wwband',1.84,.74,5.4,[
   (-1625,267,20,9,-7,'room'),(-1623,280,30,6,-7,'vent'),(-1627,253,33,5,-7,'fans')]),
 'B2896':(31,'wwglass','wwsilver','wwband',1.84,.74,5.4,[
   (-1567,260,13,14,-7,'room'),(-1580,261,7,23,-7,'vent'),(-1555,257,9,24,-7,'vent')]),
 'B2890':(34,'wwaqua','wwsilver','wwband',2.27,1.02,8.2,[
   (-1461,239,46,8,-7,'room'),(-1464,251,29,4,-7,'fans'),(-1459,229,32,5,-7,'vent')]),
 'B2853':(14,'wwaqua','wwlight','wwsand',2.53,.89,3.55,[
   (-1357,243,21,10,-7,'room'),(-1359,229,21,5,-7,'fans')]),
 'B2097':(23,'wwdark','wwband','wwsilver',2.48,.85,5.44,[
   (-1311,231,51,8,-7,'room'),(-1313,217,42,5,-7,'fans'),(-1309,243,45,4,-7,'vent')]),
 'B2084':(24,'wwglass','wwlight','wwedge',3.03,1.22,5.6,[
   (-1221,212,20,7,8,'room'),(-1221,226,27,5,-9,'vent')])}


def offices(s,g,k,p,h):
    floors,glass,band,web,pitch,width,drop,roofs=OFFICES[k]
    base=7.65 if h>125 else 5.08
    entry(s,g+'/Lobby and colonnade',p,.18,base)
    top=h-drop
    framed(s,g+'/Floor plates',p,base,top,floors,glass,band,web,pitch,width)
    if k in ('B2923','B2891','B2890'):
        for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
            if math.dist(a,b)<2:continue
            service=[60,120,176,237] if k=='B2923' else [52,102]
            for elev in service:
                panel(s,g+'/Service screens','Bay2 wwshadow',a,b,elev,elev+2.06,.28)
                for delta in [.38,.89,1.43,1.88]:
                    panel(s,g+'/Service screens','Bay2 wwband',a,b,elev+delta,elev+delta+.11,.32)
    roof=g+'/Roof courts'
    slab(s,roof,'wwtile',p,top,top+.31)
    rim(s,roof,p,top+.31,web,.39,1.2)
    inset=p.buffer(-1.13,join_style='mitre')
    rim(s,roof,inset,top+.31,'wwband',.37,.16)
    strips(s,roof,inset.buffer(-.5),'wwroof',top+.36,4.66,-7,.095)
    for x,y,w,d,a,t in roofs:
        unit(s,roof,inset,x,y,w,d,a,top+.31,h if t=='room' else top+2.46,t)
    if k=='B2084':
        # Sloping oval over the convex hotel frontage.
        q=oval(-1223,217,22,12.5,-9)
        for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
            def z(c):return h-.22+(c[1]-230)*.079
            s.rod(roof,'Bay2 wwsilver',(*a,z(a)),(*b,z(b)),.23,6)
            s.rod(roof,'Bay2 wwband',(*a,top+.3),(*a,z(a)),.13,5)
        for i in np.arange(-1242,-1200,3.3):
            q0=q.intersection(sp.LineString([(i,194),(i,249)]))
            if q0.length>1:
                a,b=q0.coords
                s.rod(roof,'Bay2 wwsilver',(*a,z(a)),(*b,z(b)),.11,5)
    if k in ('B2923','B2734','B2890'):
        q=p.buffer(-.54,join_style='mitre')
        rim(s,roof,q,h-.32,'wwsilver',.48,.32)
        for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
            length=math.dist(a,b)
            n=max(1,round(length/2.75))
            for i in range(n):
                pt=tuple(np.array(a)+(np.array(b)-a)*i/n)
                s.rod(roof,'Bay2 wwband',(*pt,top+.36),(*pt,h-.22),.126,5)
            panel(s,roof,'Bay2 wwglass',a,b,top+1.4,h-1.3,-.11)
    if k=='B2923':
        for x in [-1819.4,-1786.9]:
            unit(s,roof,inset,x,149,6.52,21,-8,top+.31,h-2.75,'vent')
        # A belt of support rails around the equipment court.
        inner=p.buffer(-2.7,join_style='mitre')
        for a,b in zip(inner.exterior.coords,inner.exterior.coords[1:]):
            if math.dist(a,b)<1:continue
            for z in [h-1.5,h-4.2,h-6.2]:
                s.rod(roof,'Bay2 wwband',(*a,z),(*b,z),.135,5)
    if k in ('B2896','B2897','B2734'):
        lines={'B2896':[(0,-10,12,5),(1,11,11,4)],
               'B2897':[(-13,0,4,12),(13,0,5,10)],
               'B2734':[(-16,1,8,12),(17,-1,8,14)]}
        for dx,dy,w,d in lines[k]:
            unit(s,roof,inset,p.centroid.x+dx,p.centroid.y+dy,w,d,-7,top+.31,top+2.86,'room')
    if k=='B2890':
        # Fan-shaped west tower, narrow cap stepping back towards its central ridge.
        for dy in [-5.3,5.3]:
            q=rect(-1460,239+dy,60,.35,-7).intersection(inset)
            slab(s,roof,'wwsilver',q,top+.32,h-.61)

PODS={
 'B2807':[(-1756,241,20,19,'room'),(-1724,239,24,10,'vent'),(-1693,244,20,9,'fans')],
 'B2806':[(-1626,229,26,10,'room'),(-1591,224,20,11,'vent'),(-1567,219,24,6,'fans')],
 'B1478':[(-1382,199,16,13,'room'),(-1355,201,21,14,'room'),(-1306,189,23,8,'fans')],
 'B1479':[(-1470,209,18,13,'vent'),(-1449,206,11,12,'room'),(-1500,244,11,12,'room')],
 'B2818':[(-1738,144,20,17,'vent'),(-1721,136,8,16,'room')],
 'B2814':[], 'B2815':[], 'B0478':[(-1182,229,22,10,'vent')]}


def pods(s,g,k,p,h,lo):
    commercial=g+'/Retail arcade'
    z=max(.18,lo)
    high=h-2.7
    if lo==0:
        entry(s,commercial,p,z,5.22,True)
        z=5.22
    framed(s,g+'/Retail frontage',p,z,high,max(1,round((high-z)/4.5)),
           'wwstore','wwsand' if k in ('B1478','B2807','B0478') else 'wwedge','wwband',3.65,1.48,.48)
    top=g+'/Terrace'
    slab(s,top,'wwtile',p,high,high+.28)
    rim(s,top,p,high+.28,'wwedge',.41,1.22)
    deck=p.buffer(-1.5,join_style='mitre')
    strips(s,top,deck,'wwroof',high+.31,6.1,-7,.12)
    rim(s,top,deck,high+.28,'wwedge',.39,.19)
    for x,y,w,d,t in PODS[k]:
        unit(s,top,deck,x,y,w,d,-7,high+.28,h,t)
    if k=='B0478':
        roof=sp.Polygon([(-1189,172),(-1173,208),(-1149,222),(-1114,218),(-1120,152),(-1189,149)]).intersection(deck)
        slab(s,top,'wwlight',roof,high+.28,h-.2)
        strips(s,top,roof,'wwsilver',h-.11,3.6,63)
        lawn=rect(-1220,182,45,21,-7).intersection(deck)
        slab(s,top,'hedge',lawn,high+.28,high+.63)
        rim(s,top,lawn,high+.63,'wwlight',.51,.26)
    if k=='B1479':
        circle=oval(-1501,211,8.6,8.6)
        slab(s,top,'wwglass',circle,high+.28,h-.26)
        rim(s,top,circle,h-.26,'wwsilver',.32,.26)
    if k=='B2818':
        q=deck.difference(deck.buffer(-3.2))
        slab(s,top,'hedge',q,high+.28,high+.61)
        for xy in [(-1749,133),(-1728,155),(-1715,141)]:
            if q.distance(sp.Point(*xy))<1:tree(s,top,*xy,high+.61,.81,1)
    if k in ('B2814','B2815'):
        skylight(s,top,deck.buffer(-.61),h-1.23,-7)


def skylight(s,g,q,z,a):
    slab(s,g,'wwedge',q,z,z+.44)
    pane=q.buffer(-.69)
    slab(s,g,'wwaqua',pane,z+.44,z+1.16)
    for theta in (a,a+90):
        strips(s,g,pane,'wwsilver',z+1.23,3.61,theta,.19)


def malls(s,g,k,p,roads):
    if k=='B2804':
        low=p.difference(roads.buffer(1.88)).simplify(.1)
        for side in parts(low):entry(s,g+'/Shopfronts',side,.16,7.7,True)
        framed(s,g+'/Galleries',p,7.7,22.6,3,'wwstore','wwlight','wwband',3.9,1.88,.61)
        deck=p.buffer(-1.55,join_style='mitre')
        rim(s,g+'/Roof',p,22.6,'wwsilver',.66,1.7)
        flat(s,g+'/Roof','wwtile',deck,22.65)
        for a in (-7,76):
            strips(s,g+'/Roof',deck,'wwroof',22.73,7.4,a,.17)
        # Both roof lights are aligned to the long axes of the two wings.
        for x,y,w,d,a in [(-1365,100,112,17,-7),(-1278,116,22,65,-14)]:
            skylight(s,g+'/Roof lights',rect(x,y,w,d,a).intersection(deck),22.78,a)
        for x,y,w,d in [(-1369,50,20,8),(-1401,59,14,5),(-1195,93,15,6)]:
            unit(s,g+'/Roof',deck,x,y,w,d,-7,22.71,25,'fans')
        for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
            if math.dist(a,b)>80:
                for z in [8.1,12.9,17.8,22.4]:
                    panel(s,g+'/Eaves','Bay2 wwbronze',a,b,z-.49,z,.78)
        return
    framed(s,g+'/Lower galleries',p,6.,17.8,2,'wwstore','wwsand','wwband',3.27,1.57,.39)
    upper=p.buffer(-3.35,join_style='mitre').buffer(1.68,quad_segs=4)
    framed(s,g+'/Upper galleries',upper,17.8,25.6,2,'wwglass','wwedge','wwbronze',3.1,1.85,.52)
    rim(s,g+'/Setback',p,17.8,'wwedge',.49,.77)
    rim(s,g+'/Setback',upper,25.6,'wwedge',.48,.93)
    deck=upper.buffer(-1.06,join_style='mitre')
    flat(s,g+'/Roof','wwroof',deck,25.67)
    for a in (-7,83):
        strips(s,g+'/Roof',deck,'wwtile',25.71,5.67,a,.12)
    # Segmented arc in the west, following the visible gaps between lights.
    centre=(-1617,129)
    disc=oval(*centre,11.21,11.21)
    slab(s,g+'/Rotunda','wwedge',disc,25.67,27.83)
    slab(s,g+'/Rotunda','wwaqua',disc.buffer(-.65),27.83,29.81)
    for a in range(0,180,15):
        flat(s,g+'/Rotunda','wwsilver',rect(*centre,21,.17,a).intersection(disc),29.89)
    rim(s,g+'/Rotunda',disc,27.83,'wwsilver',.49,2.17)
    for start,end,rad in [(168,206,39),(214,246,39),(253,283,39),(291,327,39)]:
        pts=[(centre[0]+rad*math.cos(t),centre[1]+rad*math.sin(t))for t in np.radians(np.linspace(start,end,16))]
        arch=sp.LineString(pts).buffer(5.15,cap_style='flat').intersection(deck)
        slab(s,g+'/Arc roofs','wwglass',arch,25.67,27.75)
        slab(s,g+'/Arc roofs','wwlight',arch,27.75,28.41)
        rim(s,g+'/Arc roofs',arch,28.41,'wwsilver',.28,.48)
        strips(s,g+'/Arc roofs',arch,'wwedge',28.48,3.6,(start+end)/2)
    for x,y,w,d,style in [(-1622,171,34,23,'room'),(-1497,83,24,10,'vent'),(-1574,82,29,9,'fans'),
                           (-1537,76,26,8,'vent'),(-1502,62,23,8,'room')]:
        unit(s,g+'/Roof services',deck,x,y,w,d,-7,25.67,29.2 if style=='room' else 27.68,style)
    for x,y,w,d in [(-1624,85,54,5),(-1552,66,39,4),(-1491,54,22,6)]:
        q=rect(x,y,w,d,-14).intersection(deck)
        plate(s,g+'/Planters','hedge',q,25.67,26.32)


def additions(s,g,k,p,base):
    g+='/Facade study'
    if k=='B2821':
        # Trace the actual shell surface and add short staggered panel joints.
        for path,mat,prim in indexed(base):
            if path!='Landmarks/Poly Theatre/Shell' or mat!='Bay2 silver':continue
            v=_array(*base,prim['attributes']['POSITION'])
            v=v*np.array([1.,1.,-1.])
            xyz=v[:,[0,2,1]]
            heights=np.unique(xyz[:,2])
            rings=[]
            for z in heights:
                ring=xyz[xyz[:,2]==z]
                if len(ring)!=96:continue
                angle=np.arctan2(ring[:,1]-23,ring[:,0]+1253)
                rings.append(ring[np.argsort(angle)])
            assert len(rings)>=31
            for j,(lower,upper) in enumerate(zip(rings,rings[1:])):
                if j>26:break
                for i in range(1+j%2,96,4):
                    s.rod(g,'Bay2 wwmesh',lower[i],upper[i],.037,4)
        for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
            if math.dist(a,b)<6:continue
            if max(a[0],b[0])<-1240:
                for z in [1.2,3.6,5.8]:
                    panel(s,g,'Bay2 wwsilver',a,b,z,z+.14,.29)
        for i in range(5):
            q=rect(-1205,18,20+.16*i,31+.16*i,-17).intersection(p)
            rim(s,g,q,22.78+i*.31,'wwmesh',.27,.19)
        hood=rect(-1262,-13.2,29,9,-12)
        slab(s,g,'wwsilver',hood,5.41,5.71)
        strips(s,g,hood,'wwband',5.8,2.2,78,.17)
    elif k in ('B2770','B2771'):
        for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
            if math.dist(a,b)<30:continue
            panel(s,g,'Bay2 wwbronze',a,b,4.56,4.85,.66)
            panel(s,g,'Bay2 wwlight',a,b,4.86,5.44,.51)
        if k=='B2770':
            canopy=rect(-1474,160,13,7,-7)
            for x,y in list(canopy.exterior.coords)[:-1]:
                s.rod(g,'Bay2 wwband',(x,y,6.08),(x,y,9.18),.105,5)
            slab(s,g,'wwedge',canopy,9.18,9.42)
            strips(s,g,canopy,'wwtile',9.48,1.04,83)
    elif k=='B0374':
        q=rect(-1786,-5.7,92,28,-13.4).intersection(p)
        slab(s,g,'wwsilver',q,12.43,13.44)
        strips(s,g,q,'wwband',13.55,6.3,76.6,.38)
        for x,y in [(-1810,2.4),(-1769,-6.8)]:
            unit(s,g,q,x,y,22,4,-13.4,13.44,14.44,'vent')
    else:
        for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
            if math.dist(a,b)<10:continue
            for z in np.arange(3,14.8,3):
                panel(s,g,'Bay2 wwlight',a,b,z-.22,z+.12,.74)
        unit(s,g,p,-1668,-49,8,6,0,14.6,16.43,'room')


def apply(doc,blob):
    e=doc['extras']
    if 'framesWater' in e:return doc,blob
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    rows={r[0]:r for r in e['cityIndex']}
    plans={k:sp.orient_polygons(shape(e['footprints'][k])) for k in INFO}
    groups={k:group(e,k)for k in INFO}
    old={g for k,g in groups.items() if k not in EXTRA|BATCH}
    changes=detach((doc,blob),plans)
    s=scene()
    for m,c in PALETTE.items():s.mat('Bay2 '+m,c,.18 if m in ('wwglass','wwsilver','wwband') else .07,.47)
    roads=[]
    for g,m,prim in indexed((doc,blob)):
        if m not in ('Road surface','Atlas street planned'):continue
        v=points((doc,blob),prim,3)
        mask=(v[:,:,0].max(1)>-1505)&(v[:,:,0].min(1)<-1105)&(v[:,:,2].max(1)>0)&(v[:,:,2].min(1)<180)
        roads.extend(sp.polygons(v[mask][:,:,[0,2]]))
    roads=sp.union_all(roads)
    for k,g in groups.items():
        p=plans[k]
        h,lo=rows[k][5:7]
        if k in OFFICES:offices(s,g,k,p,h)
        elif k in PODS:pods(s,g,k,p,h,lo)
        elif k in EXTRA:additions(s,g,k,p,(doc,blob))
        else:malls(s,g,k,p,roads)
    path=WORK/'water.glb'
    s.save(path)
    tile=read_glb(path)
    high={}
    triangles={k:0 for k in INFO}
    for path,v,f in meshes(*tile):
        k=next(k for k,g in groups.items() if path.startswith(g+'/'))
        assert np.isfinite(v).all()
        high[k]=max(high.get(k,0),float(v[f.ravel(),1].max()))
        triangles[k]+=len(f)
    assert high.keys()==groups.keys()
    for k in OFFICES:assert abs(high[k]-rows[k][5])<.12,(k,high[k])
    doc,blob=combine((doc,blob),tile,changes,replace_paths=old)
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    report=[]
    for k,(name,poi,desc) in INFO.items():
        row=rows[k]
        photo=f'https://www.arcgis.com/home/webmap/viewer.html?center={113.946+row[3]/102832:.6f},{22.5192+row[4]/111320:.6f}&level=19&basemap=satellite'
        sources=links(e['revisionSources'].get(k,''),photo,POI+poi if poi else '')
        if k in LANDMARKS:sources=links(sources,CAT+{'B2923':'505','B2891':'23594','B2890':'8740'}[k])
        if k=='B0478':sources=links(sources,POI+'cc788fde72b5dc9388fc0643')
        row[1]=name
        row[11:13]=['地图底脚、楼盘点位与航片复核','按地块位置或楼栋方位标识，立面和屋顶细节估绘']
        e['revisionProjects'][k]=groups[k]
        e['revisionSources'][k]=sources
        e['evidenceGrades'][k]='后海商圈 · 航片估绘'
        e['metrics'][k][4:]=['配色参照航片，玻璃色与金属反射估绘',desc+'。开间、楼层划分、设备及入口尺寸为估绘。']
        report.append([k,name,row[5],e['metrics'][k][3],desc,'补充现有外形' if k in EXTRA else '重建',
                       triangles[k],round(high[k],2),sources])
    with (REPORT/'图五后海逐栋核对.csv').open('w',encoding='utf-8-sig',newline='')as fp:
        w=csv.writer(fp)
        w.writerow(['部件','楼名或方位','沿用高度m','原高度依据','外形与屋顶处理','修改方式','新网格三角面','新增网格最高点m','点位与影像'])
        w.writerows(report)
    e['framesWater']={'parts':len(INFO),'triangles':sum(triangles.values())}
    print('Waterfront',e['framesWater'],high,flush=True)
    return doc,blob


def update_tables(doc,folder):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,name in enumerate(TABLES):
        path=Path(folder)/name
        with (path if path.exists() else BASE/name).open(encoding='utf-8-sig',newline='') as fp:
            table=list(csv.reader(fp))
        for r in table[1:]:
            k=r[0]
            if k not in INFO:continue
            row=rows[k]
            r[1]=row[1]
            if i:r[7:10]=e['metrics'][k][3:]
            else:
                r[11:13]=row[11:13]
                r[13]=links(r[13],e['revisionSources'][k])
                r[14]=e['revisionProjects'][k]
        with path.open('w',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(table)


if __name__=='__main__':
    doc,blob=apply(*read_glb(BASE/MODEL))
    update_tables(doc,WORK)
    verify(doc,blob,WORK)

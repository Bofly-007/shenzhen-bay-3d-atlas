"""Houhai. Rebuild from the retained repair edition. Units are metres, east/north/up.
Photo IDs refer to the image sets in the corresponding CVU building records.
Roof positions are interpreted after accounting for oblique image displacement.
"""
import csv,math,shutil
from parcel_north import SHEDS
from pathlib import Path
import numpy as np
import shapely as sp
from shapely import affinity as af
from atlas2_audit import ROOT,MODEL,meshes,read_glb,shape,write_csv
from build_directory_atlas import combine
from build_atlas2 import verify,TABLES
from build_sites import links
from scene import Scene
from replace_mapped_parts import _array
from city_detail import indexed
from repair_blocks import sync_tables

WORK=ROOT/'dist/frames/houhai'
BASE=ROOT/'dist/repair/edition'
REPORT=ROOT/'全景建筑版/五图重建'
LAKE='Landmarks/Lakefront skyline/'
ONE='Landmarks/One Shenzhen Bay/'
# Ground floor included. For unverified floor counts use only visual divisions.
# columns: floor count, articulation, crown, photo IDs, distinctive observation
T={}
def spec(ids,n,style,roof,photos,desc):
    for k in ids.split():T[k]=(n,style,roof,photos,desc)
spec('B2063',19,'kapok','lattice','38610 3515','通高白色交叉菱格，局部切口和内退玻璃带')
spec('B2910 B2911',45,'oil','truss','48130 31995 8089 39798','双六边形端头、结构层外框和屋顶环形桁架，施工照未展示完整幕墙')
spec('B2876',31,'space','box','17964 38370 37970','南塔深浅双层幕墙，上部侧向凹口及窄顶框')
spec('B2915',50,'space','truss','2528 13988 6547','北塔高位缺口、竖向凹缝、设备带和屋顶外伸斜撑')
spec('B2674',21,'gold','offset','120456 120457 120458','中段退进与悬挑，暖色层檐、下部通廊和偏心机房')
spec('B2879',27,'facet','bank','106641','斜边玻璃体、折面窗、屋顶偏侧的成排风机')
spec('B2883',28,'round','triangle','104644 104645 104646','圆角三角塔体、竖向遮阳翼及深色顶带')
spec('B2885',29,'wedge','slope','99649 99650 99651','切角双坡顶、白色板带、深色高区玻璃及竖框')
spec('B0611',51,'homes','split','82632 82629 82631','一期折线平面，白色竖墙与深色窗格交替，分隔屋面')
spec('B0613',52,'homes','split','82626 82627 82628','一期横向长翼、浅色框墙、独立设备顶')
spec('B2888',43,'flats','split','82662','二期深色侧墙与通高细竖框，退进设备层')
spec('B2892',44,'flats','split','82663 82664','二期折角细窗、两翼深色通高墙和玻璃顶框')
spec('B2917',58,'hotel','fin','101682 101683 101684','酒店长竖肋与层间格栅，分段收口和顶部开放框')
spec('B2639',8,'ali','box','88541 88539 88542','四塔低区架空、端部交错的横向玻璃盒')
spec('B2843',10,'ali','green','88539 88538 88540','一塔银色格栅、阶梯状悬挑和屋面绿地')
spec('B2654',17,'ali','bank','88540 88538 88541','二塔转折翼、交替错层伸出及顶部透空框架')
spec('B2928',15,'ali','offset','88540 88538 88539','三塔内院退进，银灰悬挑体与西侧连接段')
spec('B2916 B2919',52,'heng','bank','95603 95604 95616 95618','窄长塔板、深凹槽、结构层横带与长边屋面机电区，施工期照片')
spec('B2925',66,'heng','split','95597 95595 95599','主塔削角、中央深竖缝与双分区塔冠，施工期照片')
spec('B2908',42,'lenovo','pad','','联想高塔的转角格栅，内凹屋面及带 H 标记圆坪')
spec('B2881',28,'lenovo','box','','联想东塔的斜向边界与围合设备庭院')
spec('B2895',30,'hisense','red','','狭长层窗、横排设备和红色屋面端带')
spec('B2898',35,'pend','light','','东塔深色围护和中央采光格顶')
spec('B2899',35,'pend','box','','西塔削角、偏心浅色机房和周边设备区')
spec('B2905',41,'icbc','well','','中央方形顶井、四周设备格带和窄边框')
spec('B2932',31,'diamond','offset','','浅顶、折角玻璃分格与成排设备')
spec('B2933',33,'steel','fork','','两侧屋顶长翼和中央狭槽、外框柱')
spec('B2936',42,'hytera','truss','','方形塔体、屋面外框与中部设备，竣工塔冠形态待核')
# Hiding an envelope inside a wider mapped podium creates duplicate faces.
# Use the actual upper/lower parts as separate ranges.
spec('B2884',0,'lenovo','box','','联想一塔东侧翼，与主楼同轴收口')
spec('B2909 B2882',0,'lenovo','continuation','','联想上部外挑翼，与低区分开建模')
spec('B2675',0,'lenovo','offset','','联想东侧低翼、退台屋面')
spec('B2880',0,'facet','continuation','','大成基金西窄翼，立面与主体延续')
spec('B2451',0,'ocean','offset','','海王星辰南北凹边、浅色屋顶和中置设备组')
spec('B2878 B2657',0,'belle','bank','','百丽地块前后分体、高低错落和密格屋顶')
spec('B2671',0,'net','truss','','东西向窄体、通长屋面框架和斜向拉结')
spec('B2096',0,'ocean','circle','','字节南侧狭长楼，白色屋面中央圆形绿盘、两端小机房')
spec('B2860',0,'gallery','green','','万象城西区条形上盖，分段屋顶花园')
spec('B2854',0,'xiaomi','light','','横向浅色方体，通高格栅及中央大面积浅色顶棚')
spec('B2540',0,'sun','bank','','金褐色圆角塔身，退台、设备长带和连续外框')
spec('B2874',0,'icbc','truss','','不等边梯形体与外挑金属顶框')
spec('P0001',0,'ocean','offset','','瑞屿地块长边幕墙及窄边竖框，屋顶分区待核')
spec('P0002',0,'sand','box','','两楼之间的小体量，按较低屋面和窗带估绘')
spec('P0003',0,'sand','well','','致湾地块条形窗带及内退基座，顶部待核')
# Common bases and building wings, keyed to their specific geometry.
LOW={}
def low(ids,style,roof,note):
    for k in ids.split():LOW[k]=(0,style,roof,'',note)
low('B0464 B0466 B0467','sand','rib','南端低层，保留各自屋面长轴和窄檐')
low('B0468 B0469 B0470','gallery','plain','深圳湾一号东侧低层与南裙楼重叠，按上盖分段')
low('B0481 B1392 B1393 B1394 B1487 B0483 B2808','sand','rib','北缘低层和街边附楼，按狭长屋面和不同开间分段')
low('B0479 B0606 B2545','sand','plain','北侧场地附属用房，低矮檐口和侧窗')
low('B0609 B0610','gallery','rib','春茧北侧两座暗色长跨顶棚，按各自净跨分带')
low('B2223 B2796 B1447 B1485','gallery','well','联想周边商业基座，屋面避让高塔与上方挑出段')
low('B2848','gallery','green','临街长边多层商业，中央内院及端部设备')
low('B1480 B1540 B2795','space','rib','北段商业及跨层连接，分层腰线和采光条')
low('B1561 B2594','xiaomi','rib','商场附属段，浅色边框与架空入口')
low('B1891 B2192','pend','light','鹏润达南北裙房，长向采光带和窄端转角')
low('B2308 B2572 B2585','steel','rib','总部区沿街附楼，通廊格栅和设备分带')
low('B2563 B2764 B2766 B2767','sand','plain','塔旁低层裙房，避让主塔、划分采光与女儿墙')
low('B2571 B2573','ali','plain','阿里中心南北共享基座，按四塔轮廓扣除上盖')
low('B2577 B2578 B2926','ali','rib','院落上方的架空连接段，保留底标高，窄向遮阳片')
low('B2574 B3104','hisense','plain','海信南侧裙房和相邻低翼的高差收口')
low('B2600 B2601 B2602 B2785 B2788 B2810 B2811','heng','rib','恒裕院落沿街和架空段，按各自基底处理屋面和幕墙')
low('B2603 B2822','icbc','well','工行塔座和北侧高台，区分两道标高')
low('B2772 B2781 B2782 B2783 B2784','gallery','light','深创投塔旁多段基座与架空连廊')
low('I0610 I0611 I0612 I0613 I0620','sand','rib','院落临街楼，按原来四角或沿街轮廓保留内院')
low('B2763 B2765','gallery','plain','深圳湾一号南北裙房，保留南庭院镂空')
ONE_KEYS=['B2436','B2930','B2927','B2653','B2746','B2931','B2937','B2929']
for i,k in enumerate(ONE_KEYS):
    spec(k,[21,32,18,18,51,35,71,29][i],'pinnacle' if i==6 else 'bay','fin' if i==6 else 'split',
         '78265 78266 78267' if i==6 else '17040 78265','深圳湾一号 T0%d，'% (i+1)+('塔身分段收束，通高边框和分离的高低顶翼' if i==6 else '退台、水平挑板、栏板和内收顶层'))
# No new footprint or tower directory entry is inferred by these descriptions.
EXTRA={'B2922':('Landmarks/Shenzhen Capital Plaza',258.75,'bank','105305 110203 105306','保留折线高翼，重做顶部横向机电带'),
       'B0471':('Landscape/Talent lakeside/Pavilions/B0471',4.81,'garden','78265','按深圳湾一号航拍中可见的临湖长块绿化重做屋面'),
       'B0477':(LAKE+'Lexin Headquarters Building',None,'well','','保留折线竖向条带和中庭，补设备内院及上部格栅')}
PAL={'deep':'304958','ink':'233848','ice':'9db9c3','ocean':'54829c','mist':'7095a7','blue':'467390','pearl':'dde2df','stone':'d6cfbe','alum':'afbabe','gun':'576973','pave':'969f9e','gold':'c99d66','bronze':'816755','silver':'c9d0d1','copper':'ac7460','screen':'687f87','leaf':'60834d','turf':'749360','cream':'e4ddca','sand':'b1a796','grate':'445358','mark':'f5f0ce'}
SKIN={'homes':('deep','cream'),'flats':('ocean','bronze'),'ocean':('mist','silver'),'oil':('blue','pearl'),'kapok':('blue','pearl'),'hotel':('deep','silver'),'xiaomi':('ice','pearl'),'facet':('ocean','ice'),'space':('mist','alum'),'diamond':('mist','silver'),'sun':('screen','gold'),'gold':('deep','gold'),'steel':('screen','pearl'),'round':('mist','alum'),'sand':('screen','stone'),'pend':('screen','cream'),'bay':('ocean','pearl'),'pinnacle':('ice','silver'),'ali':('screen','silver'),'heng':('blue','alum'),'wedge':('mist','pearl'),'gallery':('deep','stone'),'net':('screen','silver'),'belle':('mist','gun'),'hisense':('ocean','alum'),'icbc':('blue','silver'),'hytera':('ocean','silver'),'lenovo':('screen','alum')}

def parts(p):
    for a in sp.get_parts(sp.make_valid(p)):
        if a.geom_type=='Polygon' and a.area>.015:yield sp.orient_polygons(a)
def rings(p):
    for a in parts(p):yield from [a.exterior,*a.interiors]
def edges(p):
    for r in rings(p):
        for a,b in zip(r.coords,r.coords[1:]):
            if math.dist(a,b)>.02:yield a,b
def slab(s,g,m,p,lo,hi):
    for a in parts(p):
        for tri in sp.get_parts(sp.constrained_delaunay_triangles(a)):
            xy=list(sp.orient_polygons(tri).exterior.coords)[:3]
            s.mesh(g,m,[(x,y,z)for z in (lo,hi) for x,y in xy],[(2,1,0),(3,4,5)])
        for a,b in edges(a):s.mesh(g,m,[(*a,lo),(*b,lo),(*b,hi),(*a,hi)],[(0,1,2,3)])
def inset(p,d):return p.buffer(-d,join_style='mitre',mitre_limit=1.75)
def rim(s,g,m,p,lo,hi,w=.26):
    slab(s,g,m,p.difference(inset(p,w)),lo,hi)
def half(p,t):return af.scale(p,t,t,origin='centroid')
def frame(p):
    a,b=max(edges(p.minimum_rotated_rectangle),key=lambda e:math.dist(*e))
    x,y=p.minimum_rotated_rectangle.centroid.coords[0]
    angle=math.atan2(b[1]-a[1],b[0]-a[0])
    if math.cos(angle)<0:angle+=math.pi
    L=math.dist(a,b);W=p.minimum_rotated_rectangle.area/L
    co,si=math.cos(angle),math.sin(angle)
    def xy(t,u):return x+co*L*t-si*W*u,y+si*L*t+co*W*u
    def box(t,u,l,w):
        return sp.Polygon([xy(t+l*i*.5,u+w*j*.5) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]])
    return L,W,xy,box


def roofwork(s,g,p,z,h,kind):
    # Explicit open plant courts. All equipment stays on the roof polygon.
    if p.is_empty or h<=z+.01:return
    g+='/Roof and screens'
    high=h-z
    if kind=='garden':
        lawn=inset(p,3.5)
        slab(s,g,'turf',lawn,4.82,4.92)
        rim(s,g,'leaf',lawn,4.92,4.97,.56)
        return
    railing=min(1.1,high*.72)
    rim(s,g,'silver',p,z-.06,z+railing,.27)
    rim(s,g,'pearl',p,z+railing-.08,z+railing,.36)
    q=inset(p,.67)
    if q.is_empty:return
    L,W,xy,box=frame(q)
    def unit(t,u,l,w,m,lo,hi):
        r=box(t,u,l,w).intersection(q)
        if r.area>.15:slab(s,g,m,r,z+lo,z+hi)
        return r
    if kind=='continuation':
        rim(s,g,'gun',p,z+.02,h,.38)
        return
    if kind in ('plain','rib','light','well','green','lattice'):
        # Narrow bar skylights, a field of light roofing, planted edge or open well.
        if kind=='light':ratios=(.78,.67)
        elif kind=='well':ratios=(.36,.32)
        elif kind=='green':ratios=(.45,.58)
        elif kind=='plain':ratios=(.39,.19)
        else:ratios=(.74,.31)
        l,w=ratios
        t=.17 if kind in ('green','lattice') else 0
        u=-.16 if kind=='lattice' else 0
        tile=unit(t,u,l,w,'gun',.005,.125)
        if tile.area>.8:
            slab(s,g,'turf' if kind=='green' else ('ice' if kind in ('light','rib') else 'deep'),inset(tile,.18),z+.125,z+.18)
            if kind!='green':
                n=min(36,max(4,round(L*l/2.55)))
                for i in range(n+1):
                    unit(t+l*(i/n-.5),u,.118/L,w,'silver',.17,.216)
                unit(t,u,l,.14/W,'silver',.213,.225)
            else:
                for i in range(4):unit(t-.17+i*.097,u,.06,.38,'leaf',.18,min(.48,high))
        if high<=1.21:
            rim(s,g,'alum',p,z+railing,h,.16)
            return
    if kind in ('pad','circle'):
        a,b=xy(0,0)
        rad=min(sp.Point(a,b).distance(p.boundary)*.62,12.1 if kind=='pad' else 8.2)
        for r,m,e in [(1.09,'gun',.15),(1.,'turf',.21),(.93,'mark' if kind=='pad' else 'leaf',.24),(.9,'leaf',.27)]:
            slab(s,g,m,sp.Point(a,b).buffer(rad*r,quad_segs=14),z+e-.09,z+e)
        if kind=='pad':
            for t in (-.153,.153):unit(t*rad/L,0,.055*rad/L,.52*rad/W,'mark',.27,.3)
            unit(0,0,.31*rad/L,.054*rad/W,'mark',.27,.3)
        for j in [-1,1]:
            plant=unit(.419*j,-.12,.096,.34,'alum',0,high*.62)
            if plant.area>.5:
                rim(s,g,'grate',plant,z+high*.62,z+high*.9)
                rim(s,g,'silver',plant,z+high*.9,h,.16)
    elif kind=='triangle':
        core=half(p,.47)
        slab(s,g,'screen',core,z,h-.14)
        slab(s,g,'silver',inset(core,.2),h-.14,h)
        rim(s,g,'pearl',inset(p,1.5),z+.02,z+.29)
    elif kind=='slope':
        for side in [-1,1]:
            panel=box(side*.235,0,.453,.99).intersection(q)
            def slope(x,y):
                a,b=xy(-.5,0);c,d=xy(.5,0)
                return h-high*(.1*int(side<0)+.46*abs(((x-a)*(c-a)+(y-b)*(d-b))/(L*L)-.5))
            for region in parts(panel):
                for tri in sp.get_parts(sp.constrained_delaunay_triangles(region)):
                    s.mesh(g,'ice',[(x,y,slope(x,y))for x,y in list(sp.orient_polygons(tri).exterior.coords)[:3]],[(0,1,2)])
                for a,b in edges(region):s.mesh(g,'mist',[(*a,z),(*b,z),(*b,slope(*b)),(*a,slope(*a))],[(0,1,2,3)])
    elif kind in ('fork','split'):
        for i in [-1,1]:
            wing=unit(.23*i,0,.335,.60,'screen',0,high*(.83 if i<0 else .985))
            if wing.area>1:
                z0=z+high*(.83 if i<0 else .985)
                slab(s,g,'stone',wing,z0,min(h,z0+.09))
                if high>1.6:
                    rim(s,g,'alum',wing,z0-.45,z0-.32,.23)
                    unit(.23*i,0,.22,.41,'grate',z0-z,z0-z+.035)
    else:
        t=.06 if kind=='offset' else -.19 if kind in ('green','lattice') else .0
        u=-.19 if kind in ('bank','well','light') else .15
        if kind=='light':u=-.393
        if kind=='green':t=-.31
        w=.11 if kind=='light' else .245
        l=.42 if kind not in ('green','lattice') else .21
        core=unit(t,u,l,w,'screen',0,high*.71)
        if core.area>.25:
            slab(s,g,'alum',core,z+.71*high,z+.74*high)
            for j in range(1,5):
                rr=inset(core,-.05)
                rim(s,g,'grate',rr,z+.104*high*j,z+.104*high*j+.072,.09)
        if kind=='red':
            band=inset(p,2.1)
            rim(s,g,'copper',band,z+.01,z+.31,1.63)
    if kind not in ('circle','pad','green','slope','triangle','light','fork','split'):
        # Service bank kept off the skylight, away from the public walkway.
        count=min(8,max(2,round(L/7)))
        v=.304 if kind in ('bank','well','fin','lattice') else -.277
        r=min(W*.057,L*.21/count,1.45)
        for i in range(count):
            t=.57*((i+.5)/count-.5);c=sp.Point(*xy(t,v))
            if not q.contains(c.buffer(r*1.44)):continue
            unit(t,v,r*2.32/L,r*2.32/W,'alum',0,.49*high)
            for sz,m,base,stop in [(1,'gun',.49,.52),(.79,'grate',.52,.53),(.28,'alum',.53,.56)]:
                slab(s,g,m,c.buffer(sz*r,quad_segs=4),z+base*high,z+stop*high)
    if kind in ('truss','fin','lattice','red','bank','box','pad','circle','fork','well','split','offset','light','green'):
        border=inset(p,.12)
        if border.is_empty:return
        for i,(a,b) in enumerate(edges(border)):
            length=math.dist(a,b)
            stop=h if kind in ('fin','truss','lattice') else z+min(high,1.26)
            if kind=='fin' and i%2:stop=z+high*.42
            if length<.6:continue
            n=max(1,round(length/(3 if kind=='fin' else 5.7)))
            def pt(t,z):return a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,z
            for j in range(n):
                s.rod(g,'silver',pt(j/n,z+.24),pt(j/n,stop-.13),.14 if high>2 else .076,5)
                if kind in ('truss','lattice'):
                    s.rod(g,'alum',pt((j+(j%2))/n,z+.44),pt((j+1-j%2)/n,stop-.12),.095,5)
            s.rod(g,'pearl',pt(0,stop-.135),pt(1,stop-.135),.13,6)
    if kind not in ('fin','truss','lattice','slope','triangle','pad','circle'):
        # upper coping around the service enclosure, not an extra floor
        if kind not in ('split','fork'):
            base=box(0,0,.79,.78) if kind=='pad' else box(0,0,.93,.90)
            cage=q.intersection(base)
            # Open corners and protect the outside view to rooftop garden.
            if kind in ('pad','circle','light','green','bank','well','offset','red'):
                cage=cage.intersection(box(.026,.36 if kind in ('well','bank') else -.36,.71,.136))
            if cage.area>.2:
                rim(s,g,'screen',cage,z+.01,h-.16,.15)
                rim(s,g,'silver',cage,h-.16,h,.21)

def bays(s,g,p,Z,style,level,extension=False):
    gg=g+'/Curtain wall'
    glass,edge=SKIN[style]
    lo,hi=Z[0],Z[-1]
    tall=hi-lo>9
    lobby=level==0 and lo<1
    slab(s,gg,glass if not lobby else 'deep',p,lo,hi)
    for a,b in edges(p):
        l=math.dist(a,b)
        if l<.6:continue
        dx=(b[0]-a[0])/l;dy=(b[1]-a[1])/l
        def point(t,z,r):return a[0]+t*dx+r*dy,a[1]+t*dy-r*dx,z
        def panel(m,t,u,z,v,r):
            s.mesh(gg,m,[point(t,z,r),point(u,z,r),point(u,v,r),point(t,v,r)],[(0,1,2,3)])
        def fin(m,t,depth,w,base,head):
            s.mesh(gg,m,[point(t+j*w*.5,z,d) for z in (base,head) for j,d in [(-1,.02),(-1,depth),(1,depth),(1,.02)]],
                [(0,1,5,4),(1,2,6,5),(2,3,7,6),(4,5,6,7)])
        pitch={'homes':2.1,'flats':1.7,'round':1.38,'ali':1.25,'kapok':1.5,'heng':1.62,'icbc':1.42,'hotel':1.43,'ocean':1.72,'space':1.48,'gold':1.75,'xiaomi':1.25,'facet':2.18,'sun':1.25,'lenovo':1.55,'gallery':2.8}.get(style,1.85)
        n=max(1,round(l/pitch))
        if lobby:n=max(1,round(l/2.45))
        for j in range(n+1):
            t=l*j/n
            solid=j in (0,n) or j%({'hotel':3,'oil':4,'steel':4,'lenovo':5,'homes':2,'sand':3,'heng':6}.get(style,5))==0
            if style in ('round','ali','sun','space','icbc','flats') or solid:
                w=.115 if not solid else (.42 if style in ('steel','pend','homes','oil','flats') else .205)
                fin(edge if not lobby else 'alum',t,.32 if solid else .20,w,lo,hi)
            else:
                panel('gun',t-.043,t+.043,lo,hi,.095)
            if j<n and style in ('heng','hotel','flats','homes','ocean','space','lenovo') and l>13:
                if j==n//2 and style in ('heng','space','lenovo') or style in ('homes','flats') and j in (1,n-2):
                    panel('bronze' if style in ('homes','flats') else 'ink',t+.08,t+l/n-.08,lo,hi,.16)
        for i,(z,v) in enumerate(zip(Z,Z[1:])):
            height=v-z
            broad=style in ('gold','wedge','homes','bay','pend','steel','sand')
            panel('grate' if not lobby else 'ink',0,l,v-min(1.04,height*.22),v-.07,.04)
            panel(edge if broad else 'alum',0,l,v-(.39 if broad else .142),v-.018,.11)
            panel('gun' if style!='gold' else 'gold',0,l,z+.12,z+.212,.094)
            if style in ('gold','ocean','xiaomi','bay','ali','wedge','pinnacle','steel','oil'):
                d={'gold':1.12,'bay':1.21,'oil':.38,'pinnacle':.44,'wedge':.54,'xiaomi':.62}.get(style,.38)
                if style=='bay' and abs(dy)>.68:d=1.65
                s.mesh(gg,edge,[point(0,v-.31,.028),point(l,v-.31,.028),point(l,v-.31,d),point(0,v-.31,d),point(l,v-.11,d),point(0,v-.11,d)],[(0,3,2,1),(3,2,4,5)])
                if style=='bay' and d>1.5:
                    panel('ice',0,l,v-.11,v+.77,d-.12)
                    panel('pearl',0,l,v+.77,v+.85,d-.12)
                    for j in range(1,n,2):
                        panel('alum',j*l/n-.04,j*l/n+.04,v-.11,v+.77,d-.11)
            if style in ('facet','diamond') and l>7 and not lobby:
                for j in range(n):
                    t=j*l/n;u=(j+1)*l/n
                    pts=[point(t,z+.32,.039),point(u,z+.32,.039),point(u,v-.78,.039),point(t,v-.78,.039),
                         point((t+u)*.5,(z+v)*.5,.34 if style=='facet' else .165)]
                    s.mesh(gg,'mist',pts,[(0,1,4),(2,3,4)])
                    s.mesh(gg,'ocean',pts,[(1,2,4),(3,0,4)])
            if style=='sand' and not lobby and l>4:
                for j in range(n):panel('stone',l*j/n,l*(j+.25)/n,z+.12,v-.32,.14)
            if style in ('icbc','oil','heng','space','round','hytera','hotel') and (level+i+1)%({ 'oil':15,'heng':17,'space':16,'hotel':19}.get(style,14))==0:
                panel('deep',0,l,z+.05,v-.15,.106)
                for t in range(6):panel(edge,0,l,z+.18+t*.43,z+.25+t*.43,.175)
        if lobby and l>12 and hi-lo>3.12:
            w=min(12,l*.42)
            for f in (-.42,0,.42):
                t=l*.5+w*f
                fin('pearl',t,.48,.22,lo,hi)
                panel('silver',t+.27,t+.34,lo+.90,lo+1.65,.25)
            panel('silver',(l-w)/2,(l+w)/2,lo+2.92,lo+3.07,.16)
            if l>24 and not extension and hi-lo>4:
                h=lo+min(4.25,(hi-lo)*.76)
                s.mesh(g+'/Entrances','silver',[point(t,h+z,d) for z in (0,.18) for t,d in [((l-w)/2,.03),((l+w)/2,.03),((l+w)/2,1.46),((l-w)/2,1.46)]],[(0,1,2,3),(4,5,6,7),(2,3,7,6),(0,3,7,4),(1,2,6,5)])
                for j in range(6):
                    t=(l-w)/2+w*(j+.5)/6
                    s.rod(g+'/Entrances','gun',point(t,h,.05),point(t,h,1.45),.065,4)


def rail(s,g,p,building,z):
    g+='/Terrace rails'
    for a,b in edges(inset(p,.095)):
        if math.dist(a,b)<.6 or building.distance(sp.Point((a[0]+b[0])/2,(a[1]+b[1])/2))<.33:continue
        count=max(1,math.ceil(math.dist(a,b)/1.95))
        for t in range(count+1):
            x=a[0]+(b[0]-a[0])*t/count;y=a[1]+(b[1]-a[1])*t/count
            s.rod(g,'alum',(x,y,z),(x,y,z+1.02),.043,4)
        for h in (.38,.72,1.03):s.rod(g,'silver',(*a,z+h),(*b,z+h),.043,5)

def yard_buildings(s,doc,blob):
    # Reuse only historic shed outlines actually present, including the very small units.
    g='Buildings/Houhai mapped service compounds'
    records=[]
    for name,mat,prim in indexed((doc,blob)):
        if name!=g or mat!='Houhai lot wall':continue
        ix=_array(doc,blob,prim['indices']).reshape(-1,3)
        v=_array(doc,blob,prim['attributes']['POSITION'])
        for X in v[ix]:
            if np.min(X[:,1])<3:continue
            bounds=sp.MultiPoint(X[:,[0,2]]*[1,-1]).bounds
            if bounds in records:continue
            records.append(bounds)
            p=sp.box(*bounds)
            h=float(X[0,1])
            key=g+'/Roof '+str(len(records))
            bays(s,key,p,[.22,h],'sand',0,True)
            old=next(i for i,r in enumerate(SHEDS) if np.allclose(r,bounds))
            short=sp.minimum_rotated_rectangle(p)
            L,W,xy,box=frame(short)
            for j in (-1,1):
                def panel(t,u):
                    return (*xy(t,u),h+.13+(.5-abs(u))*.14*W)
                s.mesh(key,'ice' if old in (2,8,14,15,16) else 'cream',
                       [panel(-.5,0),panel(-.5,j*.5),panel(.5,j*.5),panel(.5,0)],[(0,1,2,3)])
                for t in np.linspace(-.5,.5,max(4,round(L/1.45))):
                    s.rod(key,'silver',panel(t,0),panel(t,j*.5),.041,4)
                s.rod(key,'gun',panel(-.5,j*.5),panel(.5,j*.5),.075,4)
            for t in [-.5,.5]:
                s.mesh(key,'stone',[panel(t,-.5),panel(t,0),panel(t,.5),(*xy(t,.5),h-.05),(*xy(t,-.5),h-.05)],[(0,1,2),(0,2,3,4)])
    assert len(records)==13,len(records)
    write_csv(REPORT/'图一未编号配套房.csv','西m 南m 东m 北m 屋面做法',[[*r,'沿用旧航片图斑，屋脊、墙面、排水檐与开间估绘，现状待核'] for r in records])

def draw(s,k,g,p,r,obstacles):
    n,style,crown,_,desc=(T|LOW)[k]
    h=r[5];base=max(.24,r[6])
    podium=k in LOW
    if k in ('B0468','B0469','B0470'):
        # Mapped 5 m pieces coincide with the south podium. Keep a selectable roof panel, not a second building.
        q=inset(p,.45)
        slab(s,g+'/Upper deck','pave',q,4.42,4.54)
        rim(s,g+'/Upper deck','silver',q,4.54,5,.25)
        return 0
    if k=='B2883':p=p.buffer(-3).buffer(3,quad_segs=3).simplify(.42)
    if k=='B2540':p=p.buffer(-3).buffer(3,quad_segs=3).simplify(.65)
    if k=='B2932':p=p.buffer(-1.8).buffer(1.8,quad_segs=1)
    if k=='B2933':
        L,W,xy,b=frame(p);p=p.difference(b(.43,0,.42,.27))
    roof=h-(min(1.08,(h-base)*.16) if podium else min(8.,max(1.33,(h-base)*.051)))
    if k=='B2763':roof=4.42
    if k=='B2937':roof=330
    if style=='wedge':roof=h-9.2
    if not n:n=max(1,round((roof-base)/(4.52 if not podium else 4.03)))
    if n==1:Z=[base,roof]
    else:
        lobby=base+min((roof-base)/n*(1 if r[6] else 1.52),7.7)
        Z=[base,*np.linspace(lobby,roof,n).tolist()]
    L,W,xy,box=frame(p)
    groups=[(0,1,inset(p,.57 if min(L,W)>12 and not podium else .16))] if n>1 and not r[6] else []
    first=1 if groups else 0
    if style=='gold' and not podium:
        groups.extend([(1,4,inset(p,1.4)),(4,10,p),(10,12,inset(p,3.5)),(12,20,p),(20,21,p.intersection(box(-.14,0,.66,1)))])
    elif style=='ali' and not podium:
        groups[0]=(0,1,inset(p,2.45))
        for j in range(1,n,3):
            trim=box(.46*(-1 if (j//3)%2 else 1),.06,.21,1.25)
            a=p.difference(trim)
            groups.append((j,min(j+3,n),a))
    elif style=='space' and not podium:
        notch=box(.2,0,.78,1.2)
        cut=n-6 if k=='B2915' else n-4
        groups.extend([(1,cut,p),(cut,cut+1,p.intersection(notch)),(cut+1,n,p)])
    elif style=='bay':
        groups.extend([(1,n-3,p),(n-3,n-1,inset(p,.95)),(n-1,n,inset(p,1.94))])
    elif style=='pinnacle':
        # 71 floors with a gradual taper, and a continuous glazing gradient.
        for j in range(1,n,5):
            f=j/n
            groups.append((j,min(j+5,n),half(p,.97+.03*min(1,f/.18)-.16*max(0,min(1,(f-.18)/.7)))))
    elif style in ('heng','homes','flats','hytera','hotel','oil') and n>3:
        groups.extend([(1,n-2,p),(n-2,n,inset(p,.59))])
    elif style=='kapok':
        groups.extend([(1,7,p),(7,9,p.difference(box(.46,.07,.25,.82))),(9,15,p),(15,17,p.difference(box(-.46,.07,.25,.82))),(17,19,p)])
    else:groups.append((first,n,p))
    for a,b,q in groups:
        if q.is_empty:q=p
        bays(s,g,q,Z[a:b+1],style,a,podium)
        if a:
            shelf=q.difference(last)
            if shelf.area>.7:slab(s,g+'/Soffits','alum' if style!='gold' else 'gold',shelf,Z[a]-.19,Z[a]-.01)
            exposed=last.difference(q)
            if exposed.area>1.1:
                slab(s,g+'/Terraces','pave',exposed,Z[a],Z[a]+.07)
                if style in ('ali','gold','bay','space','kapok') and exposed.area>14:
                    rail(s,g,exposed,q,Z[a]+.07)
            if style=='gold' or style=='ali' and not podium:
                rim(s,g+'/Soffits','gold' if style=='gold' else 'silver',inset(q,-.16),Z[a]-.36,Z[a]+.02,.24)
        last=q
    if style=='kapok':
        for u,v in edges(p):
            l=math.dist(u,v);dx,dy=(v[0]-u[0])/l,(v[1]-u[1])/l
            def pos(i,j):
                t=l*i/8
                return u[0]+t*dx+dy*.48,u[1]+t*dy-dx*.48,base+(h-base-.34)*j/14
            for i in range(8):
                for j in range(14):
                    f=(i+j)%2
                    if i in (0,1) and j in (5,6) or i in (6,7) and j in (11,12):continue
                    s.rod(g+'/Diamond exoskeleton','pearl',pos(i+f,j),pos(i+1-f,j+1),.245,6)
    if style in ('steel','lenovo','oil','ali','hotel','hytera','heng') and h>61:
        for a,b in edges(q):
            length=math.dist(a,b)
            if length<10:continue
            dx,dy=(b[0]-a[0])/length,(b[1]-a[1])/length
            count=max(3,round(length/5.5))
            for j in range(count+1):
                t=j*length/count
                x,y=a[0]+dx*t+dy*.29,a[1]+dy*t-dx*.29
                s.rod(g+'/Outer frame','silver' if style!='oil' else 'pearl',(x,y,Z[1]),(x,y,roof),.185 if style!='steel' else .39,6)
    q=last
    for obs in obstacles:
        q=q.difference(obs)
    # Never cap the inner courtyard or place plant underneath another building.
    if q.area>.3:
        slab(s,g+'/Roof and screens','pave',q,roof-.035,roof+.018)
        for piece in parts(q):
            if piece.area>6:roofwork(s,g,piece,roof,h,crown)
    if style=='bay':
        # Continuous shadow slots and separate top-level loggia.
        for a,b in edges(inset(last,.3)):
            count=round(math.dist(a,b)/2.65)
            if count<2:continue
            for t in np.linspace(.04,.96,count):
                x,y=(a[j]+t*(b[j]-a[j]) for j in (0,1))
                s.rod(g+'/Top floor pergola','pearl',(x,y,roof+.2),(x,y,h-.56),.078,5)
            s.rod(g+'/Top floor pergola','silver',(*a,h-.51),(*b,h-.51),.13,6)
    if style=='pinnacle':
        for a,b in edges(q):
            if math.dist(a,b)<41:continue
            for i in range(1,5):
                z=roof+1.6*i
                s.rod(g+'/Crown steel','silver',(*a,z),(*b,z),.126,5)
            s.mesh(g+'/Crown steel','silver',[(*a,h-2.1),(*b,h-2.1),(*b,h),(*a,h)],[(0,1,2,3)])
    if k in ('B2763','B2765'):
        for a,b in edges(inset(q,1.4)):
            length=math.dist(a,b)
            if length<14:continue
            count=max(1,int(length/11))
            for j in range(count):
                x,y=(a[i]+(j+.5)*(b[i]-a[i])/count for i in (0,1))
                bed=af.rotate(sp.box(x-3.6,y-.62,x+3.6,y+.62),math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])))
                if not q.contains(bed):continue
                slab(s,g+'/Deck planting','cream',bed,roof+.04,roof+.23)
                slab(s,g+'/Deck planting','leaf',inset(bed,.18),roof+.23,roof+.42)
    return n

def targets(e):
    r={a[0]:a for a in e['cityIndex']}
    named={}
    for k in T|LOW:
        if k in ('B2763','B2765'):g=ONE+'Podium '+('2' if k=='B2763' else '1')
        elif k in e['revisionProjects']:g=e['revisionProjects'][k]
        elif r[k][11]=='单体建筑':g=LAKE+r[k][1].split(' · ')[-1]
        elif k.startswith('P'):g='Buildings/Canal east of Houhai offices/'+{'P0001':'Ruiyu Tower','P0002':'Middle site tower','P0003':'Zhiwan tower site'}[k]
        else:g='Buildings/Houhai reconstruction/'+k
        named[k]=g
    return named

def cut(doc,blob,named,ps):
    # Exclude only the named old bodies and the exact mapped footprints within
    # generic city batches. There are no spatial edits to adjacent landmark meshes.
    generic={k for k,g in named.items() if g.startswith('Buildings/Houhai reconstruction/')}
    skip=set(named.values())-{named[k] for k in generic}
    patch={}
    cover=sp.union_all([ps[k].buffer(.64,join_style='mitre') for k in generic])
    sp.prepare(cover)
    for path,mat,prim in indexed((doc,blob)):
        if path.startswith('Buildings/Map inventory/') and path.split('/')[2][:5] in generic:
            skip.add('/'.join(path.split('/')[:3]));continue
        if not path.startswith(('Buildings/Map inventory/Sector ','Buildings/District details/','Buildings/Facade and roof survey/')):continue
        ix=_array(doc,blob,prim['indices']).reshape(-1,3)
        v=_array(doc,blob,prim['attributes']['POSITION'])
        if v[:,0].min()>-125 or v[:,0].max()<-1280 or -v[:,2].min()<-1210 or -v[:,2].max()>535:continue
        f=v[ix]
        drop=sp.contains_xy(cover,f[:,:,0],-f[:,:,2]).all(axis=1)
        if drop.any():patch[prim['indices']]=ix[~drop].tobytes()
    return skip,patch

def build(e,doc,blob):
    rows={a[0]:a for a in e['cityIndex']}
    ps={k:shape(v) for k,v in e['footprints'].items()}
    named=targets(e)
    s=Scene()
    for m,c in PAL.items():s.mat(m,c,.24 if m not in ('leaf','turf') else .025,.31 if m in ('deep','blue','ice','mist','ocean') else .59)
    yard_buildings(s,doc,blob)
    segments={}
    for k,g in named.items():
        p=ps[k];r=rows[k]
        obstacles=[inset(ps[j],-.16) for j in named if j!=k and (rows[j][5]>r[5] or k=='B2763' and j in ('B0468','B0469','B0470')) and p.intersection(ps[j]).area>5]
        segments[k]=draw(s,k,g,p,r,obstacles)
    for k,(g,z,kind,pics,desc) in EXTRA.items():
        h=rows[k][5]
        if k=='B0471':
            roofwork(s,g,ps[k],z,h,kind)
            continue
        if z is None:z=h-2.35
        q=inset(ps[k],2.5)
        roofwork(s,g,q,z,h,kind)
    print('Houhai',s.save(WORK/'layers.glb'),flush=True)
    return named,segments,ps

def apply(doc,blob):
    WORK.mkdir(exist_ok=True,parents=True);REPORT.mkdir(exist_ok=True,parents=True)
    e=doc['extras'];named,segments,ps=build(e,doc,blob)
    skip,patch=cut(doc,blob,named,ps)
    skip.add('Buildings/Houhai mapped service compounds')
    assert all(any(m['name']==path or m['name'].startswith(path+'/') for m in doc['meshes'])for path in skip),skip
    out,b=combine((doc,blob),read_glb(WORK/'layers.glb'),patch,replace_paths=skip)
    e=out['extras'];rs={r[0]:r for r in e['cityIndex']}
    sources={r[0]:r[13]for r in list(csv.reader((BASE/TABLES[0]).open(encoding='utf-8-sig')))[1:]}
    audit=[]
    for k,g in (named|{k:a[0] for k,a in EXTRA.items()}).items():
        r=rs[k]
        if k in EXTRA:
            n={'B0477':32,'B2922':54,'B0471':0}[k];pics,desc=EXTRA[k][-2:];action='保留主体并补屋顶'
        else:
            n,style,crown,pics,desc=(T|LOW)[k];action='分体重建'
            if k in ('B0468','B0469','B0470'):action='共用屋面分区'
        record=e['metrics'][k]
        ortho='https://www.arcgis.com/home/webmap/viewer.html?center=%.6f,%.6f&level=20&basemap=satellite'%(113.946+r[3]/(111320*math.cos(math.radians(22.5192))),22.5192+r[4]/111320)
        srclinks=links(sources[k],ortho,*['https://s3.amazonaws.com/images.skyscrapercenter.com/thumbs/'+id+'_500x650.jpg' for id in pics.split()])
        e['revisionProjects'][k]=g;e['revisionSources'][k]=srclinks
        grade='项目图像与轮廓估绘' if pics else ('楼层档案与影像估绘' if n else '底图分体估绘')
        e['evidenceGrades'][k]=grade
        if n and '层' not in record[3]:record[3]+=f'，CVU 地上 {n} 层'
        if k not in EXTRA:
            record[4]='按底图及周边影像估绘屋面，机电布置、女儿墙与标高未实测。'
            record[5]=desc+'。'+('层间标高、背面和构件间距为估绘。' if n else '层数、立面和构件均为估绘，尚待实景复核。')
        else:record[4]=desc+'，分格及设备位置估绘。'
        r[11]=action;r[12]=grade+'，'+('CVU 建筑档案及' if n else '')+'底图、Esri 影像'
        audit.append([k,r[1],action,r[5],n or '',segments.get(k,''),desc,grade,srclinks,g])
    write_csv(REPORT/'后海逐栋核对.csv','编号 原名称 做法 原标高m CVU地上层数 模型分段层数 识别及估绘特征 依据等级 资料链接 模型组',audit)
    e['fiveHouhai']={k:g for k,g in named.items()}|{k:a[0] for k,a in EXTRA.items()}
    return out,b

def update_tables(doc,folder):
    sync_tables(doc,folder,doc['extras']['fiveHouhai'])
if __name__=='__main__':
    for name in TABLES:shutil.copyfile(BASE/name,WORK/name)
    d,b=apply(*read_glb(BASE/MODEL));update_tables(d,WORK);verify(d,b,WORK)

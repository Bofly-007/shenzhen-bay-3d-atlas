"""Houhai photo study. Rooflines use the map datum. Added detail is interpretive."""
import math

import numpy as np
import shapely as sp
from shapely.affinity import rotate, scale
from shapely.geometry import LineString as Line, Point, Polygon, box

from atlas2_audit import shape
from atlas2_sites import slab, rim, parts, tree
from mixc import interpolate
from one_bay import panel
from yuehai_facades import sides, desk
from yuehai_streets import flat, line

CENTRE = 'Landmarks/Houhai shopping terraces'
LEXIN = 'Buildings/Lexin north'
FINANCE = 'Buildings/Sunshine quarter'
PLAZAS = 'Landscape/Houhai courtyards'
CHANGES = {
    'B2821': ('深圳保利剧院','Landmarks/Poly Theatre','金属曲面、低区玻璃门厅、挑檐与东侧附翼'),
    'B2804': ('保利剧院北侧 · 商业街区',CENTRE+'/East','浅色分区屋面、两道采光带、店面、道路上方架空'),
    'B2813': ('保利剧院西北侧 · 商业街区',CENTRE+'/West','弧形露台、屋面庭园、圆形采光亭及橱窗'),
    'B2770': ('西侧商业街区 · 东平台',CENTRE+'/Court east','低层基座、露台庭院及跨街连廊接点'),
    'B2771': ('西侧商业街区 · 西平台',CENTRE+'/Court west','低层基座、弧形平台及庭院'),
    'B2540': ('阳光金融大厦',FINANCE+'/Sunshine','暖色密格玻璃、圆角层带和围合式屋面机房'),
    'B2874': ('阳光金融大厦东侧 · 办公楼',FINANCE+'/East','深色玻璃、竖框和设备屋面'),
    'B0483': ('阳光金融大厦北侧 · 低层建筑',FINANCE+'/North','浅色低屋面、退界格栅与采光窗'),
    'B2808': ('阳光金融大厦东侧 · 临街楼',FINANCE+'/Front','低区入口、分层外墙和机房'),
}

def materials(s):
    for k,c in {'silver':'d7dfdf','aluminium':'b5c3c6','zinc':'92a5aa','joint':'96a6a8',
                'night':'405762','amber':'c39b70','brass':'aa8764','sand':'e9e2d6',
                'rust':'ca754d','clay':'b98a6a','aqua':'63a4a5','sky':'86b3c1',
                'fence':'6d8c9b','temporary':'6788aa','soil':'bba78e','asphalt2':'a2a4a0',
                'sage':'7b955b','lime':'c5ca77','shrub':'648952','court':'e5cfaf'}.items():
        metal = k in ('silver','aluminium','zinc','joint','amber','brass')
        s.mat('Bay2 '+k,'#'+c,.23 if metal else .04,.41 if metal else .71)


def rect(x,y,w,d,yaw=0):
    return rotate(box(x-w/2,y-d/2,x+w/2,y+d/2),yaw,origin=(x,y))


def oval(x,y,w,d,yaw=0):
    return rotate(scale(Point(x,y).buffer(1,quad_segs=9),w/2,d/2),yaw,origin=(x,y))


def pathpoly(pts,w):
    return Line(interpolate(pts)).buffer(w/2,quad_segs=5)


def strips(s,g,p,m,z,spacing,angle,w=.14):
    if p.is_empty:
        return
    x,y = p.centroid.coords[0]
    d = math.dist(p.bounds[:2],p.bounds[2:])
    for t in np.arange(-d,d,spacing):
        strip = rotate(box(x-d,y+t-w/2,x+d,y+t+w/2),angle,origin=(x,y))
        if strip.intersects(p):
            flat(s,g,m,p.intersection(strip),z)


def planting(s,g,p,z,seed,spacing=9,r=2.45):
    for j,q in enumerate(parts(p)):
        if q.area<5:
            continue
        slab(s,g,'stone',q,z,z+.29)
        inner=q.buffer(-.34,quad_segs=3)
        slab(s,g,['sage','lawn','hedge'][seed%3],inner,z+.29,z+.48)
        if inner.is_empty:
            continue
        rng=np.random.default_rng(seed+j)
        x,y,X,Y=q.bounds
        placed=[]
        for i in range(min(200,round(q.area/5)+3)):
            a,b=rng.uniform(x,X),rng.uniform(y,Y)
            radius=r*rng.uniform(.72,1.23)
            if not inner.contains(Point(a,b).buffer(min(.55*radius,1.15))):
                continue
            if any(math.dist((a,b),o)<spacing*.78 for o in placed):
                continue
            tree(s,g,a,b,z+.47,radius,i+seed)
            placed.append((a,b))
            if len(placed)>=max(1,q.area/spacing**2):
                break


def frontage(s,g,p,z,h,n,pitch,trim='porcelain',glaze='blue',arcade=False):
    """A recessed base, glazed bays, floor spandrels and projecting vertical piers."""
    for q in parts(p):
        slab(s,g,glaze,q,z,h)
        for a,b,L in sides(q):
            if L<.8:
                continue
            count=max(1,round(L/pitch))
            for i in range(count):
                t=i/count
                if i%4 in (0,3):
                    panel(s,g,'Bay2 '+('glass' if i%4 else 'suite'),a,b,z+.2,h-.25,.035,t,t+1/count)
                panel(s,g,'Bay2 frame',a,b,z+.15,h-.08,.065,t,t+min(.16/L,.92/count))
                if arcade and i%3==0:
                    desk(s,g,a,b,t,.49,z,.48,h-z,trim,.22)
                if arcade and i%4==2:
                    panel(s,g,'Bay2 night',a,b,z+.14,z+(h-z)/n*.73,.088,t,t+1/count)
            for i in range(n):
                lo=z+i*(h-z)/n
                panel(s,g,'Bay2 '+trim,a,b,lo,lo+(h-z)/n*.24,.09)
                if arcade:
                    desk(s,g,a,b,.5,L,lo+.38,.78,.19,'amber',.39)
            if arcade and L>19:
                for i in range(max(1,int(L/22))):
                    t=(i+.5)/max(1,int(L/22))
                    desk(s,g,a,b,t,min(11,L*.7),z+3.83,2.25,.29,'sand',1.08)
                    desk(s,g,a,b,t,min(11,L*.7),z+3.68,2.22,.16,'brass',1.08)
        slab(s,g,trim,q,h-.38,h)


def equipment(s,g,p,z,angle,rows=3,cols=5):
    slab(s,g,'grille',p,z,z+1.16)
    slab(s,g,'frame',p,z+1.16,z+1.32)
    q=rotate(p,-angle,origin='centroid')
    x,y,X,Y=q.bounds
    dx,dy=(X-x)/cols,(Y-y)/rows
    for i in range(cols):
        for j in range(rows):
            c=rotate(Point(x+(i+.5)*dx,y+(j+.5)*dy),angle,origin=q.centroid)
            if p.contains(c.buffer(.45*min(dx,dy))):
                s.box(g,'Bay2 zinc',c.x,c.y,z+1.32,dx*.84,dy*.80,.32,angle)
                flat(s,g,'night',c.buffer(min(dx,dy)*.32,quad_segs=3),z+1.67)


def theatre(s,p,roads):
    g=CHANGES['B2821'][1]
    # The map outline combines the auditorium and its service wing. Retain the footprint
    # in the foyer, then let horizontal sections tighten towards the auditorium crown.
    base=p.buffer(-1.45).buffer(1.38,quad_segs=4)
    frontage(s,g+'/Foyer',base,.2,7.8,1,2.45,'aluminium','night')
    wing=base.intersection(Polygon([(-1240,-21),(-1215,72),(-1151,62),(-1172,-30)]))
    frontage(s,g+'/Wing',wing,7.8,21.7,3,3.2,'aluminium','glass')
    rim(s,g+'/Wing',wing,21.7,'silver',.49,.88)
    strips(s,g+'/Wing',wing.buffer(-1),'zinc',21.76,3.6,-17)
    equipment(s,g+'/Wing',rect(-1204,17,12,27,-17),21.75,-17,5,2)
    # Sample the actual rounded plan radially so corresponding vertices remain aligned.
    centre=np.array([-1253.,23.])
    shell=base.intersection(Polygon([(-1310,-24),(-1214,-24),(-1190,73),(-1310,73)]))
    shell=shell.buffer(-22).buffer(22,quad_segs=14)
    N=96
    outline=[]
    for t in np.arange(N)*math.tau/N:
        tip=centre+157*np.array([math.cos(t),math.sin(t)])
        outline.append(Line([centre,tip]).intersection(shell.exterior).coords[0])
    xy=np.array(outline)-centre
    # A continuous meridian, with a small projecting lip above the lobby.
    def ring(t):
        r=math.cos(t)**.89
        points=xy*[r**.83,r]+centre+[.8*math.sin(t),-.5*math.sin(t)]
        return np.column_stack((points,np.full(N,8.0+27.8*math.sin(t))))
    ts=np.linspace(-.048,math.pi/2-.012,33)
    rings=np.array([ring(t) for t in ts])
    normals=np.cross(np.roll(rings,-1,axis=1)-np.roll(rings,1,axis=1),np.gradient(rings,axis=0))
    normals/=np.linalg.norm(normals,axis=2)[:,:,None]
    vs=list(rings.reshape(-1,3))+[(*(centre+[.8,-.5]),35.8)]
    ns=list(normals.reshape(-1,3))+[(0,0,1)]
    faces=[(i*N+j,i*N+(j+1)%N,(i+1)*N+(j+1)%N,(i+1)*N+j)
           for i in range(len(ts)-1) for j in range(N)]
    faces+=[((len(ts)-1)*N+j,(len(ts)-1)*N+(j+1)%N,len(vs)-1) for j in range(N)]
    s.mesh(g+'/Shell','Bay2 silver',vs,faces,normals=ns)
    for i in (1,3,5,8,11,14,17,20,23,26,29):
        band=rings[i]+normals[i]*.027
        for a,b in zip(band,np.roll(band,-1,axis=0)):
            s.rod(g+'/Shell','Bay2 joint',a,b,.064 if i>3 else .125,4)
    for j in range(0,N,4):
        band=rings[:29,j]+normals[:29,j]*.022
        for a,b in zip(band,band[1:]):
            s.rod(g+'/Shell','Bay2 aluminium',a,b,.052,4)
    canopy=base.buffer(4.8).difference(base.buffer(-.2)).intersection(box(-1305,-26,-1220,22))
    canopy=canopy.difference(roads.buffer(.9))
    slab(s,g+'/Foyer','zinc',canopy,5.85,6.18)
    rim(s,g+'/Foyer',canopy,6.18,'silver',.29,.23)
    for j in range(0,82,7):
        loc=base.exterior.interpolate(base.exterior.project(Point(-1284,0))+j-35)
        if loc.x<-1240:
            s.rod(g+'/Foyer','Bay2 edge',(loc.x,loc.y,.24),(loc.x,loc.y,6.3),.25,7)
    apron=base.buffer(14).difference(roads.buffer(.85)).difference(base)
    flat(s,PLAZAS,'path',apron,.38)
    for dist in (4.9,7.1,9.4):
        flat(s,PLAZAS,'tile',base.buffer(dist).difference(base.buffer(dist-.42)).intersection(apron),.45)
    for j,pt in enumerate([(-1282,64),(-1253,71),(-1223,66),(-1200,58),(-1186,-19),(-1233,-24)]):
        planting(s,PLAZAS,oval(*pt,19,6,-14).intersection(apron),.39,j,7,2.5)


def retail(s,plans,roads):
    west,east,left,right=[plans[k] for k in ['B2813','B2804','B2771','B2770']]
    reserve=roads.buffer(1.9,quad_segs=3)
    # Two roads run beneath the mapped sales floors. Preserve continuous passages.
    for k,p in [('B2770',right),('B2771',left),('B2804',east)]:
        g=CHANGES[k][1]
        base=p.difference(reserve).simplify(.09)
        assert base.disjoint(roads)
        h=7.7 if k=='B2804' else 6.
        frontage(s,g,base,.18,h,1,3.55,'sand','night',True)
    g=CHANGES['B2804'][1]
    frontage(s,g,east,7.7,22.6,3,4.1,'stone','glass',True)
    rim(s,g,east,22.6,'sand',.67,1.28)
    roof=east.buffer(-1.6)
    flat(s,g,'chalk',roof,22.65)
    for a in [-7,76]:
        strips(s,g,roof,'trim',22.71,6.4,a,.18)
    for centre,w,d,yaw in [((-1373,106),117,22,-7),((-1276,118),26,77,-15)]:
        q=rect(*centre,w,d,yaw).intersection(roof.buffer(-1.1))
        slab(s,g,'porcelain',q,22.68,23.76)
        pane=q.buffer(-.84)
        slab(s,g,'sky',pane,23.76,24.64)
        for a in [yaw,yaw+90]:
            strips(s,g,pane,'edge',24.73,3.35,a,.24)
        rim(s,g,q,23.76,'edge',.33,1.24)
    for x,y,w,d in [(-1366,55,22,12),(-1402,62,14,11),(-1195,93,24,8),(-1320,136,15,7)]:
        equipment(s,g,rect(x,y,w,d,-7).intersection(roof),22.76,-7)
    for x,y,w in [(-1378,144,35),(-1381,43,53),(-1224,127,74)]:
        q=rect(x,y,w,5,-7).intersection(roof)
        slab(s,g,'sage',q,22.73,23.14)
        rim(s,g,q,23.14,'trim',.25,.17)

    g=CHANGES['B2813'][1]
    # A stepped roof surrounds a lower open court. The offset reveals the terrace edges.
    frontage(s,g,west,6.,17.9,2,3.9,'sand','suite',True)
    setback=west.buffer(-3.0,quad_segs=4).buffer(1.95,quad_segs=4)
    frontage(s,g,setback,17.9,25.9,2,4,'porcelain','glass',True)
    rim(s,g,west,17.9,'edge',.44,.68)
    rim(s,g,setback,25.9,'edge',.42,.84)
    inner=setback.buffer(-1.25)
    flat(s,g,'patio',inner,25.95)
    for i,p in enumerate([oval(-1600,145,108,93,-7),oval(-1500,128,126,134,-8)]):
        arc=p.difference(p.buffer(-12)).intersection(inner)
        slab(s,g,'blue',arc,25.98,28.55)
        slab(s,g,'porcelain',arc.buffer(.45),28.55,29.17)
        rim(s,g,arc,29.17,'edge',.28,.48)
        flat(s,g,'chalk',arc.buffer(-1.35),29.21)
    rotunda=oval(-1624,128,27,29)
    slab(s,g,'frame',rotunda,25.95,27.53)
    slab(s,g,'sky',rotunda.buffer(-1),27.53,29.76)
    rim(s,g,rotunda,27.53,'edge',.72,2.47)
    for a in range(0,180,15):
        bars=rect(-1624,128,31,.21,a)
        flat(s,g,'edge',bars.intersection(rotunda),29.85)
    for x,y,w,d in [(-1619,170,25,14),(-1498,69,19,11),(-1575,83,19,7)]:
        equipment(s,g,rect(x,y,w,d,-7).intersection(inner),26,-7)
    for j,(x,y,w,d) in enumerate([(-1651,140,6,46),(-1616,83,50,6),(-1540,73,60,5),(-1504,92,39,5)]):
        planting(s,g,rect(x,y,w,d,-9).intersection(inner),25.96,j,6,1.17)

    garden=PLAZAS+'/Shopping courts'
    court=right.union(left).difference(west.buffer(.3))
    # Keep platform gardens away from the low end of the pedestrian bridge.
    court=court.buffer(-.48).difference(reserve)
    flat(s,garden,'deck',court,6.04)
    approach=pathpoly([(-1517,127),(-1510,137),(-1498,140),(-1471,137)],8.8)
    flat(s,garden,'stone',approach.intersection(court),6.09)
    court=court.difference(approach)
    for i,(x,y,w,d) in enumerate([(-1580,163,22,41),(-1507,116,26,15),(-1471,153,32,8),(-1468,116,16,12)]):
        q=oval(x,y,w,d,-10).intersection(court)
        planting(s,garden,q,6.05,i+15,6,1.97)
    for j,(x,y,r) in enumerate([(-1497,153,8.5),(-1507,149,6),(-1490,156,4.2)]):
        flat(s,garden,['rust','lime','aqua'][j],Point(x,y).buffer(r).intersection(court),6.16+.045*j)
    # Southern approaches and planted margins, clipped to streets and buildings.
    allparts=sp.union_all([left,right,east,west,plans['B2821']])
    for j,(a,b) in enumerate([((-1430,27),(-1342,16)),((-1655,72),(-1566,49)),((-1529,37),(-1486,28))]):
        strip=Line([a,b]).buffer(6,quad_segs=5).difference(reserve).difference(allparts)
        flat(s,garden,'stone',strip,.32)
        for i in range(3):
            x,y=Line([a,b]).interpolate((i+.5)/3,normalized=True).coords[0]
            q=rect(x,y,Line([a,b]).length*.26,6,-9).intersection(strip)
            planting(s,garden,q,.36,i+j,7,2.25)


def compound(s,g,p,units,occupied,angle):
    """A temporary fenced surface with removable units, not permanent inventory."""
    pad=p.difference(occupied)
    flat(s,g,'soil',pad,.51)
    flat(s,g,'tile2',pad.buffer(-2.2),.56)
    # A gap in the fence is left for site access.
    for ring in parts(pad):
        if ring.area<165:
            continue
        for a,b,L in sides(ring):
            if L<4:
                continue
            if L>45:
                panel(s,g,'Bay2 fence',a,b,.49,2.33,0,0,.4)
                panel(s,g,'Bay2 fence',a,b,.49,2.33,0,.54,1)
            else:
                panel(s,g,'Bay2 fence',a,b,.49,2.33)
    for i,(x,y,w,d,h) in enumerate(units):
        q=rect(x,y,w,d,angle).intersection(pad.buffer(-.92))
        for part in parts(q):
            if part.area<10:
                continue
            slab(s,g,'chalk',part,.52,h)
            slab(s,g,'temporary' if i%3==0 else 'sand',part.buffer(.18,join_style='mitre'),h,h+.23)
            strips(s,g,part,'frame',h+.25,3,angle,.16)
            for a,b,L in sides(part):
                if L<6:
                    continue
                n=max(1,round(L/3.1))
                for j in range(n):
                    panel(s,g,'Bay2 blue',a,b,1.72,2.96,.05,(j+.16)/n,(j+.75)/n)
    return pad


def lexin(s,roads,e,ref,tower_ref,poi):
    localsites=[(-743,87,30,21,18.4,'西北'),(-699,78,42,23,21.6,'东北'),
                (-752,51,30,21,16.8,'西南'),(-710,41,34,20,18.4,'东南')]
    records=[]
    pads=[]
    for i,(x,y,w,d,h,label) in enumerate(localsites):
        p=rect(x,y,w,d,-14)
        assert p.distance(roads)>3.
        assert all(q.disjoint(p) for q in pads)
        pads.append(p)
        k='I%04d'%(610+i)
        g=LEXIN+'/'+k
        records.append(dict(id=k,name='乐信大厦北侧街坊 · '+label+'楼',type='低层建筑',
                    x=x,y=y,h=h,min_h=0,bbox=list(p.bounds),source=ref,group=g,
                    loops=[list(p.exterior.coords)[:-1]],mode='影像估绘',
                    height_basis='按同类低层建筑比例估高，未实测',roof='参照航片屋面与退台估绘',
                    evidence='Esri World Imagery 影像时点，正式名称待核',
                    exterior='按方位暂称，开窗、层数、设备与入口为示意'))
        frontage(s,g,p,.2,4.27,1,3.4,'chalk','night')
        q=p.buffer(-.81,join_style='mitre')
        n=4 if i==1 else 3
        frontage(s,g,q,4.27,h-3,n,2.8,'frame','glaze')
        for z in np.linspace(4.27,h-3,n+1):
            slab(s,g,'porcelain',q.buffer(.92,join_style='mitre'),z-.26,z+.18)
            rim(s,g,q.buffer(.81,join_style='mitre'),z+.18,'trim',.13,.28)
        rim(s,g,q,h-2.8,'edge',.27,.71)
        top=rect(x-3,y+1,w*.42,d*.43,-14)
        slab(s,g,'wall',top,h-2.82,h-.41)
        slab(s,g,'sand',top.buffer(.22),h-.41,h)
        equipment(s,g,rect(x+w*.31,y-2,w*.18,d*.55,-14),h-2.8,-14,3,2)
        s.box(g,'Bay2 bronze',x-2,y-d*.49,3.62,10,3.52,.35,-14)

    roads=north_tower(s,e,roads,records,tower_ref,poi)
    g=PLAZAS+'/Lexin'
    mapped=sp.union_all([shape(e['footprints'][r[0]]) for r in e['cityIndex']
                         if -872<r[3]<-495 and -200<r[4]<240])
    assert mapped.disjoint(sp.union_all(pads))
    occupied=sp.union_all([roads.buffer(.85),mapped.buffer(.4),*pads,shape(records[-1]['loops'])])
    yard=rect(-630,45,73,56,-14)
    works=compound(s,g+'/Works',yard,
              [(-637,69,14,7,4.8),(-623,49,7,40,5),(-611,50,8,25,5),(-600,51,7,18,4),
               (-645,32,23,7,3.7),(-650,49,14,17,4.2),(-607,25,12,8,3.8)],occupied,-14)
    site=Polygon([(-780,30),(-760,110),(-689,95),(-583,78),(-599,-5),(-654,-8)])
    apron=site.difference(occupied).difference(works)
    flat(s,g,'path',apron,.34)
    strips(s,g,apron,'tile',.39,9,-14,.23)
    for i,(x,y,w,d) in enumerate([(-756,69,24,6),(-708,58,37,6),(-732,68,6,30),
                                 (-682,48,6,47),(-711,25,31,5),(-749,34,39,5),(-639,11,52,6),
                                 (-609,78,37,5),(-735,102,35,5)]):
        bed=rect(x,y,w,d,-14).buffer(1.16).intersection(apron)
        planting(s,g,bed,.42,i,6.7,2.32)
    # The second small open space is the approach between the existing two buildings.
    south=Polygon([(-783,22),(-632,-18),(-618,-86),(-686,-98),(-776,-57)])
    plaza=south.difference(occupied)
    flat(s,g,'patio',plaza,.34)
    paths=sp.union_all([pathpoly(pts,w) for pts,w in [
        ([(-696,-90),(-696,-47),(-688,-14),(-668,-8)],5.5),
        ([(-778,-18),(-750,-42),(-711,-63),(-674,-77),(-624,-83)],5),
        ([(-739,-5),(-688,-32),(-661,-34),(-624,-44)],3.8)]])
    flat(s,g,'path',paths.intersection(plaza),.42)
    for i,(x,y,w,d) in enumerate([(-728,-57,31,13),(-752,-49,37,9),(-712,-76,33,13),
                                  (-681,-47,12,26),(-692,-14,20,12),(-648,-24,27,7),(-766,0,12,31)]):
        bed=oval(x,y,w,d,-23).intersection(plaza).difference(paths)
        planting(s,g,bed,.44,12+i,7,2.4)
    return records


def finance(s,plans,roads,e):
    for k,h,n in [('B2540',150,33),('B2874',119,27)]:
        g=CHANGES[k][1]
        p=plans[k]
        warm=k=='B2540'
        z=h-4.6
        slab(s,g,'glass' if warm else 'suite',p,.2,z)
        for a,b,L in sides(p):
            panel(s,g,'Bay2 night',a,b,.3,7.66,.024)
            count=max(1,round(L/(2.13 if warm else 3.07)))
            for j in range(count):
                t=j/count
                if j%4 in (1,2):
                    panel(s,g,'Bay2 '+('glaze' if warm else 'blue'),a,b,7.66,z,.04,t,t+1/count)
                desk(s,g,a,b,t,.16,.4,.29,z-.4,'amber' if warm else 'frame',.14)
            for i in range(n):
                v=7.7+(z-8.3)*i/n
                panel(s,g,'Bay2 '+('brass' if warm else 'indent'),a,b,v,v+.64,.077)
                panel(s,g,'Bay2 '+('sand' if warm else 'frame'),a,b,v+.64,v+.81,.089)
            if L>17:
                desk(s,g,a,b,.5,min(L*.53,19),5.62,3.73,.5,'stone',1.85)
                for t in (.29,.71):
                    desk(s,g,a,b,t,.41,.24,.45,5.45,'frame',2.58)
        rim(s,g,p,z,'aluminium',.48,3.39)
        rim(s,g,p,z+3.39,'porcelain',.54,.53)
        inner=p.buffer(-3.8)
        flat(s,g,'tile2',inner,z+.04)
        for a,b,L in sides(inner):
            count=max(1,int(L/5))
            for j in range(count):
                desk(s,g,a,b,j/count,.24,z,5.21,4.14,'frame',1.45)
            line(s,g,[a,b],'edge',z+4.44,.16)
        x,y=p.centroid.coords[0]
        yaw=-15 if warm else -4
        equipment(s,g,rect(x,y,32 if warm else 19,13 if warm else 28,yaw),z+.09,yaw,3,6)
        for dz in (2.1,2.7,3.3):
            rim(s,g,inner,z+dz,'grille',.21,.16)

    for k,h,n,a in [('B0483',5,1,-1),('B2808',27,5,-4)]:
        g=CHANGES[k][1]
        p=plans[k]
        frontage(s,g,p,.24,h-1.84,n,3.5,'stone','blue')
        rim(s,g,p,h-1.84,'chalk',.41,1.84)
        q=p.buffer(-1.5)
        strips(s,g,q,'trim',h-1.8,3.72,a)
        x,y=p.centroid.coords[0]
        equipment(s,g,rect(x,y,21 if n==1 else 15,9,a),h-1.77,a)
        if n==1:
            for dx in (-24,24):
                pane=rect(x+dx,y,13,21,a)
                slab(s,g,'sky',pane,h-1.78,h-.56)
                strips(s,g,pane,'edge',h-.5,2.1,a)
                rim(s,g,pane,h-.56,'chalk',.42,.28)

    g=PLAZAS+'/Sunshine'
    mapped=sp.union_all([shape(e['footprints'][r[0]]) for r in e['cityIndex']
                         if -980<r[3]<-405 and 152<r[4]<675])
    occupied=mapped.buffer(.48).union(roads.buffer(.85))
    huts=[(-817+i*9.5,386-i*2.4,7.75,35 if i!=5 else 28,4.13) for i in range(6)]
    west=compound(s,g+'/West works',rect(-794,380,70,46,-14),huts,occupied,-14)
    east=compound(s,g+'/East works',Polygon([(-614,386),(-601,508),(-584,521),(-531,519),(-534,379)]),
           [(-578,506,37,8,4),(-597,399,25,8,5),(-541,462,8,70,4),(-560,478,7,41,4)],occupied,-4)
    # Keep the mapped approach ends. A shared drop-off and a pedestrian mews connect the courts.
    site=Polygon([(-859,268),(-832,421),(-637,373),(-638,287),(-688,300),(-718,251)])
    court=site.difference(occupied).difference(west)
    flat(s,g,'path',court,.36)
    tracks=sp.union_all([pathpoly(q,w) for q,w in [
        ([(-755,329),(-736,321),(-737,300),(-745,278),(-764,267),(-790,269)],6.6),
        ([(-698,311),(-705,330),(-718,349),(-744,365),(-754,401)],5.5),
        ([(-835,339),(-769,321),(-740,336),(-703,356),(-666,378)],3.1),
        ([(-724,251),(-716,286),(-698,319),(-655,342),(-632,349)],3.6)]])
    track_area=site.buffer(2).difference(roads).difference(mapped.buffer(.15)).difference(west)
    flat(s,g,'asphalt2',tracks.intersection(track_area),.46)
    flat(s,g,'edge',tracks.buffer(.49).difference(tracks).intersection(court),.49)
    landscape=court.difference(tracks.buffer(.68))
    for i,(x,y,w,d,a) in enumerate([(-766,296,31,12,77),(-741,356,35,24,-32),(-694,354,38,21,30),
                    (-728,304,29,11,76),(-670,322,40,13,-14),(-739,382,29,13,-13),(-719,329,22,10,45),
                    (-710,372,31,12,-14),(-671,359,18,9,22),(-754,331,11,7,17),
                    (-781,264,28,7,-14),(-726,270,34,11,82),(-653,357,25,11,28),(-836,347,41,5,-15)]):
        planting(s,g,oval(x,y,w,d,a).intersection(landscape),.45,i+17,8,2.92)
    north=box(-825,391,-627,533).difference(occupied)
    flat(s,g,'stone',north,.36)
    strips(s,g,north,'tile',.41,7.9,-14,.16)
    for i,(x,y,w,d,a) in enumerate([(-757,466,76,8,1),(-683,477,12,74,-6),(-713,416,53,8,-15),
                       (-793,521,42,10,0),(-707,523,76,8,0),(-814,490,8,52,-4),(-694,433,12,26,-14)]):
        planting(s,g,rect(x,y,w,d,a).buffer(1).intersection(north),.45,i+3,6.7,2.52)
    assert all(p.intersection(roads).area<.001 for p in (court,north,east,west))


def north_tower(s,e,roads,records,ref,poi):
    # Tilt displacements relative to ICBC are about 67/86 and 54/68.
    # A rounded 150 m is an estimate rather than a project specification.
    g=LEXIN+'/I0614'
    p=rect(-615,128,41,39,-14)
    p=p.difference(Point(-590.4,142).buffer(9,quad_segs=5))
    p=sp.orient_polygons(p.buffer(-1).buffer(1,quad_segs=2))
    assert p.contains(Point(poi['xy'])) and poi['name']=='中金大厦'
    old=sp.union_all([shape(e['footprints'][r[0]]) for r in e['cityIndex']
                      if -840<r[3]<-440 and -10<r[4]<280])
    assert p.disjoint(old) and p.disjoint(roads)
    records.append(dict(id='I0614',name=poi['name'],type='office',
        x=p.centroid.x,y=p.centroid.y,h=150,min_h=0,bbox=list(p.bounds),
        source=ref+' | city-poi-evidence.json.gz / 02bfb4f01f3a868895ca076a',group=g,
        loops=[list(p.exterior.coords)[:-1]],mode='影像估绘',
        height_basis='按同幅航片与工行后海大厦投影位移比估高，非实测',
        roof='按影像估绘，楼名对应关系待项目资料确认',
        evidence='底图写字楼点位与航片楼体相符',
        exterior='深色幕墙、转角、设备顶与入口按照片比例示意'))
    slab(s,g,'night',p,.18,145)
    for a,b,L in sides(p):
        if L<1:
            continue
        n=max(1,round(L/2.26))
        for i in range(n):
            t=i/n
            panel(s,g,'Bay2 '+('skin' if i%5==2 else 'blue'),a,b,7.6,144,.04,t,t+.94/n)
            desk(s,g,a,b,t,.145,.3,.29,145,'zinc',.14)
        for z in np.linspace(7.65,143,34):
            panel(s,g,'Bay2 night',a,b,z,z+.69,.063)
            panel(s,g,'Bay2 grille',a,b,z+.69,z+.91,.08)
        if L>25:
            desk(s,g,a,b,.5,15,5.21,4.46,.37,'aluminium',2.15)
    rim(s,g,p,144.96,'grille',.47,4.64)
    rim(s,g,p,149.6,'porcelain',.64,.4)
    equipment(s,g,rect(-615,128,22,12,-14),145.1,-14,3,5)
    for i in (-1,1):
        equipment(s,g,rect(-615+2.7*i,128+10.8*i,18,6,-14),145.1,-14,1,4)
    for a,b,L in sides(p.buffer(-2.9)):
        if L>=1:
            line(s,g,[a,b],'edge',149.53,.17)
            for j in range(0,int(L),5):
                desk(s,g,a,b,j/L,.29,145,5.22,4.58,'frame')

    # The transverse street passes between ICBC and the four lower blocks.
    r='Streets/Lexin frontage'
    axes=[Line([(-766,122),(-656,94),(-565,72)]),Line([(-656,94),(-634,183)])]
    carriage=sp.union_all([axis.buffer(4.26,cap_style='flat') for axis in axes])
    reserved=sp.union_all([old,p,*[shape(d['loops']) for d in records]])
    assert carriage.disjoint(reserved)
    assert all(roads.contains(Point(q)) for q in [axes[0].coords[0],axes[0].coords[-1],axes[1].coords[-1]])
    flat(s,r,'asphalt2',carriage.difference(roads),1.04)
    for axis in axes:
        marks=axis.difference(roads.buffer(1))
        for d in np.arange(6,axis.length,8):
            q=axis.interpolate(d)
            if not marks.intersects(q) and marks.distance(q)>.1:
                continue
            if q.distance(Point(-656,94))>9:
                flat(s,r,'edge',rect(q.x,q.y,3.46,.18,-14 if axis==axes[0] else 76),1.18)
    for x,y,yaw in [(-664,96,-14),(-648,92,-14),(-654,102,76),(-581,76,-14)]:
        crossing=rect(x,y,3.05,7.36,yaw)
        strips(s,r,crossing.intersection(carriage),'edge',1.2,.91,yaw,.41)
    full=roads.union(carriage)
    court=Polygon([(-666,86),(-579,65),(-550,154),(-637,183)])
    floor=court.difference(full.buffer(.65)).difference(reserved)
    flat(s,PLAZAS,'tile',floor,.4)
    for i,(x,y,w,d) in enumerate([(-596,151,55,6),(-582,120,8,38),(-639,139,6,31),(-620,104,34,6),
                                 (-587,90,24,7),(-645,110,10,11)]):
        q=rect(x,y,w,d,-14).buffer(.9).intersection(floor)
        planting(s,PLAZAS,q,.47,i+7,7,2.38)
    return full

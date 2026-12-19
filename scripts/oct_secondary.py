"""OCT middle school, senior campus: the plot between Baishi Rd and Baishi 2nd.
Map controls are in the local OpenFreeMap frame. Roof and field details were read
from two overlapping World Imagery crops. Do not project rooftop parallax to grade.
"""
from math import dist,pi,sin
import random
import shapely as sp
from shapely.geometry import box,Polygon,LineString,Point
from atlas2_sites import slab,tree,parts,rim
from one_bay import panel
from bay_blocks import rect,oval,union
from yuehai_streets import surface,flat

CODES={'B0713':'东侧院落','B0714':'西侧院落','B0715':'中庭方楼','B0716':'西北沿街楼'}
PREFIX='Buildings/Shenwan frontage/'
GARDEN='Landscape/OCT senior school/'
SOURCE='https://www.arcgis.com/home/webmap/viewer.html?center=113.96399,22.53191&level=19&basemap=satellite'
MAP='https://www.openstreetmap.org/#map=18/22.53201/113.96381'
TITLE='华侨城中学高中部'
EVIDENCE='学校名称取自 OpenFreeMap 校园点，方位为图鉴索引，单栋用途待核。'
NOTE='根据航片重绘走廊、遮阳带、屋面和树院，层数、窗格和设备为估绘。'
WEST=Polygon([(1847,1469),(1847,1496),(1854,1503),(1883,1490),(1888,1477),(1888,1469),
              (1876,1469),(1876,1464),(1862,1464),(1862,1469)])
# Twin taller bars run along the diagonal road. The image shows their
# south elevations, hence the returned base lies southwest of the roof.
N1=Polygon([(1893,1469),(1893,1487),(1938,1469),(1938,1457),(1921,1457)])
N2=Polygon([(1961,1444),(1961,1468),(2012,1449),(2012,1434),(1989,1434)])
CANOPY=box(1792.8,1438.7,1828.5,1491.3)
STAND=box(1780.6,1360,1788.8,1480)
EXTRAS=[('OC101','北侧西段',N1,49.2),('OC102','北侧东段',N2,49.2),
        ('OC103','白色球场顶棚',CANOPY,13.8),('OC104','田径场东看台',STAND,8.9)]


def school(s,k,p,h):
    g=PREFIX+k
    p=sp.orient_polygons(p)
    n=12 if k.startswith('OC') else max(4,round((h-1.4)/3.85))
    atrium=k=='B0715'
    roof=h-2.12
    step=(roof-.18)/n
    slab(s,g,'classStone',p,.18,roof)
    for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
        length=dist(a,b)
        if length<3:continue
        count=max(1,round(length/3.48))
        main=length>=22
        for j in range(n):
            lo=.18+step*j
            z=lo+step
            if main:
                panel(s,g,'Bay2 classGrey',a,b,lo+.45,z-.49,.08)
                panel(s,g,'Bay2 classShade',a,b,z-.43,z-.11,.44)
            for i in range(count):
                t=(i+.10)/count
                u=(i+.91)/count
                if not main and i%3==0:continue
                panel(s,g,'Bay2 classPane' if (i+j)%5 else 'Bay2 classSky',a,b,lo+.74,z-.56,.16,t,u)
                panel(s,g,'Bay2 classShade',a,b,lo+.64,z-.51,.195,t,t+.026/count)
                if main:
                    q=(t+u)/2
                    panel(s,g,'Bay2 classStone',a,b,lo+.72,z-.51,.21,q,q+.028/count)
                    panel(s,g,'Bay2 classStone',a,b,lo+.37,lo+.8,.33,u-.05/count,u+.085/count)
                    if k.startswith('OC') and j%3==0 and i%4==1:
                        panel(s,g,'Bay2 classClay',a,b,lo+.16,z-.18,.42,t,u)
    slab(s,g,'classShade',p.buffer(.21,join_style='mitre',mitre_limit=2),roof-.16,roof+.12)
    flat(s,g,'classRoof',p.buffer(-.25),roof+.15)
    rim(s,g,p,roof+.08,'classStone',.27,.85)
    if atrium:
        x,y=p.centroid.coords[0]
        for v in (1,-1):
            for axis in (0,1):
                def q(i,j):
                    a,b=12-5.5*i,12-5.5*i
                    return (x+a*j,y+b*v,roof+.32+1.57*i) if not axis else (x+b*v,y+a*j,roof+.32+1.57*i)
                s.mesh(g,'Bay2 classSky',[q(0,-1),q(0,1),q(1,1),q(1,-1)],[(0,1,2,3)])
        slab(s,g,'classGrey',rect(x,y,13,13),roof+.1,h-.4)
        rim(s,g,rect(x,y,13.1,13.1),h-.44,'classShade',.37,.44)
    else:
        # Service stairs and narrow screened service rows.
        inner=p.buffer(-1.14,join_style='mitre')
        x,y=inner.representative_point().coords[0]
        if k in CODES and k!='B0716':
            for band in sp.get_parts(inner):
                flat(s,g,'classClay',band,roof+.22)
        head=rect(x,y,7.2,6.3).intersection(inner)
        slab(s,g,'classStone',head,roof+.18,h-.19)
        slab(s,g,'classShade',head,h-.19,h)
        if k.startswith('OC'):
            for i in range(0,17):
                for j in range(0,5):
                    left,bottom,_,_=p.bounds
                    q=rect(left+3.8+i*2.73,bottom+3.7+j*3.33,2.52,3.09)
                    if not inner.contains(q) or q.intersects(head):continue
                    slab(s,g,'classGrey',q,roof+.17,roof+.48)
                    flat(s,g,'classSky',q.buffer(-.16),roof+.51)


def sport(s):
    g=GARDEN+'Athletics'
    track=LineString([(1735,1375.7),(1735,1461.3)])
    outline=track.buffer(43.43,quad_segs=30)
    flat(s,g,'trackBlue',outline,1.64)
    for k in range(9):
        r=43.12-k*1.14
        q=track.buffer(r,quad_segs=30).difference(track.buffer(r-.094,quad_segs=30))
        flat(s,g,'trackLine',q,1.69)
        if k<8:
            for side in (-1,1):
                y=1389+(k*1.78 if side>0 else -k*.5)
                flat(s,g,'trackLine',rect(1735+side*(r-.56),y,1.13,.14),1.71)
    turf=box(1701,1369,1769,1470).intersection(track.buffer(33.8))
    flat(s,g,'classTurf',turf,1.79)
    for j in range(6):
        flat(s,g,'classMint',rect(1735,1373+16.7*j,69,8.25).intersection(turf),1.81)
    def line(p,z=1.85):
        flat(s,g,'trackLine',p,z)
    def frame(p):
        line(p.difference(p.buffer(-.18)))
    frame(rect(1735,1419.5,63.5,96))
    frame(oval(1735,1419.5,8.7,8.7))
    line(rect(1735,1419.5,63.3,.18))
    for d in (-1,1):
        end=1419.5+d*48
        frame(rect(1735,end-d*7.21,37.1,14.52))
        frame(rect(1735,end-d*2.6,15.8,5.15))
        line(oval(1735,end-10*d,.3,.3))
        for x in [1731.5,1738.5]:
            s.rod(g,'Bay2 classShade',(x,end,1.8),(x,end,4.09),.099,5)
            s.rod(g,'Bay2 classShade',(x,end,4.08),(x,end+1.35*d,1.84),.084,5)
        s.rod(g,'Bay2 classShade',(1731.5,end,4.08),(1738.5,end,4.08),.096,6)
    for x in [1728,1741]:
        frame(rect(x,1485,10.6,15))
        line(rect(x,1485,10.5,.13))
    g=GARDEN+'Ball courts'
    apron=box(1791,1347,1829,1492)
    flat(s,g,'courtGreen',apron,1.65)
    for x in [1801.2,1818.1]:
        for j in range(4):
            y=1365+31.1*j
            court=rect(x,y,15.13,28.4)
            flat(s,g,'courtRed',court,1.73)
            frame(court)
            frame(oval(x,y,1.76,1.76))
            line(rect(x,y,15.1,.16))
            for sign in (-1,1):
                end=y+14.2*sign
                key=rect(x,end-2.82*sign,4.7,5.64)
                flat(s,g,'courtGreen',key,1.78)
                frame(key)
                arc=oval(x,end-sign*1.35,6.22,6.22)
                line(arc.difference(arc.buffer(-.14)).intersection(court))
                s.rod(g,'Bay2 classGrey',(x,end+.55*sign,1.6),(x,end+.55*sign,5.21),.083,6)
                s.box(g,'Bay2 classShade',x,end-.56*sign,4.51,1.62,.14,1.08)
    # Membrane visible on the north half. Two tent bays with splayed sides.
    g=PREFIX+'OC103'
    for i in range(7):
        y=1439.1+i*8.62
        for x in (1793.3,1810.65,1828.0):
            s.rod(g,'Bay2 classShade',(x,y,1.55),(x,y,10.43),.18,7)
        for x in (1793.3,1810.65):
            for j in range(12):
                def pt(n,t):
                    return (x+17.35*n/12, y+t,10.25+3.55*sin(pi*n/12)**.72)
                if i<6:
                    s.mesh(g,'Bay2 classShade' if i%2 else 'Bay2 classWhite',
                           [pt(j,0),pt(j+1,0),pt(j+1,8.62),pt(j,8.62)],[(0,1,2,3)])
                s.rod(g,'Bay2 classStone',(*pt(j,0)[:2],pt(j,0)[2]-.12),
                      (*pt(j+1,0)[:2],pt(j+1,0)[2]-.12),.095,5)
    g=PREFIX+'OC104'
    slab(s,g,'classStone',STAND,1.43,3.04)
    for x in range(7):
        for j in range(5):
            q=rect(1781.5+x,1372+j*24,.96,22.35)
            slab(s,g,'classSky' if j%2 else 'classPane',q,3.02,3.28+.46*x)
    for j in range(13):
        y=1361+9.8*j
        s.rod(g,'Bay2 classShade',(1788,y,1.58),(1788,y,8.59),.14,6)
        s.rod(g,'Bay2 classStone',(1788,y,6.1),(1781,y,8.54),.129,6)
    slab(s,g,'classStone',STAND,8.56,8.9)
    return union(outline,apron,STAND)


def palette(s):
    for name,color in dict(classStone='e6e2d6',classGrey='6b787b',classPane='6f929d',classSky='90a8ad',
                           classShade='f4eee1',classWhite='ffffff',classRoof='aaaba1',
                           classClay='a6856e',classTurf='829c55',classMint='8ba85f',
                           courtRed='c2775b',courtGreen='618e6a',trackBlue='536fab',
                           trackLine='eae8df',classLane='c9c4b6',classGarden='86a664').items():
        s.mat('Bay2 '+name,color,.04,.61)


def build(s,plans,rows,d):
    palette(s)
    area=(1678,1321,2021,1555)
    roads=surface(d,'road',(1677,1310,2030,1570))
    paths=surface(d,'path',area)
    site=box(*area).difference(roads.buffer(2.1))
    site=max(parts(site),key=lambda p:p.area)
    mask={k:p for k,p in plans.items() if p.intersects(site)}
    mask['B0716']=WEST
    for k,name,p,h in EXTRAS:
        assert site.covers(p),(k,p.difference(site).area)
        assert all(p.intersection(q).area<.01 for q in mask.values()),k
        mask[k]=p
    for k in CODES:
        school(s,k,mask[k],rows[k][5])
    for k,_,p,h in EXTRAS[:2]:school(s,k,p,h)
    sports=sport(s)
    # Protect occupied footprints, outside roads, all yard access and play areas.
    occupied=union(*mask.values())
    old=union(surface(d,'track',area),surface(d,'pitch',area))
    flat(s,GARDEN+'Base','classLane',old.buffer(.25).intersection(site),1.38)
    flat(s,GARDEN+'Base','classLane',site.difference(occupied),1.4)
    central=union(rect(1920,1382,37,78),rect(1919,1455,86,6),rect(1859,1339,124,4))
    lines=union(paths.buffer(1.42),rect(1789.8,1418,2.06,142),
                rect(1832.5,1421,3.6,145),rect(1901,1401,4.2,110),rect(1940,1397,4,115),
                rect(2014,1394,4.1,115),rect(1854,1340,305,4.25),
                rect(1912,1454,139,3.5),rect(1811,1500,47,4.5))
    walks=union(central,lines).intersection(site).difference(union(occupied,sports))
    flat(s,GARDEN+'Walks','path',walks,1.56)
    gardens=site.difference(union(occupied.buffer(1.24),sports.buffer(1),walks.buffer(.38))).buffer(-.62).buffer(.62)
    flat(s,GARDEN+'Ground cover','classGarden',gardens,1.54)
    for k in range(5):
        for side in (-1,1):
            p=rect(1920+side*10.6,1351+15*k,8.8,11.5).buffer(-1.6).buffer(1.6)
            gardens=union(gardens,p)
            slab(s,GARDEN+'Courtyard','classStone',p,1.48,1.97)
            flat(s,GARDEN+'Courtyard','hedge',p.buffer(-.34),2.01)
    randomizer=random.Random(714)
    centres=[]
    areas=gardens.difference(union(occupied.buffer(1.45),lines.buffer(.6),paths.buffer(.9)))
    for p in parts(areas.buffer(-1.63)):
        x,y,X,Y=p.bounds
        for i in range(round((X-x)*(Y-y)*.17)+6):
            a,b=randomizer.uniform(x,X),randomizer.uniform(y,Y)
            radius=randomizer.uniform(1.42,3.43)
            if not p.contains(Point(a,b)):continue
            if not areas.contains(Point(a,b).buffer(radius+.14,quad_segs=6)):continue
            if any((a-u)**2+(b-v)**2<(.96*(radius+r))**2 for u,v,r in centres):continue
            centres.append((a,b,radius))
            tree(s,GARDEN+'Shade trees',a,b,1.51,radius,len(centres))
    # Ground plane geometry stays within the island defined by the real roads.
    blockers=union(roads,occupied,sports,paths)
    overlaps=sum(Point(x,y).buffer(r,quad_segs=6).intersection(blockers).area for x,y,r in centres)
    assert overlaps<.01 and sports.intersection(roads).area<.01
    assert all(p.intersection(roads).area<.01 for p in [WEST,N1,N2])
    return dict(trees=len(centres),tree_overlap_m2=round(overlaps,3),lanes=8,
                sports_road_m2=round(sports.intersection(roads).area,3))

"""Two school parcels, CITIC Mangrove Bay and the western waterfront.
Map metres. Visible field edges, trees and paths follow the imagery. Dimensions
are approximations and are checked against the actual road meshes.
"""
from math import dist
import random
import shapely as sp
from shapely.geometry import box,Point,LineString
from atlas2_sites import slab,rim,tree,parts
from yuehai_streets import flat,surface
from bay_blocks import rect,oval,union
from talent_park import curve
from one_bay import panel
import oct_secondary as octs

SCHOOLS={'B0623':'深圳外国语学校国际部 · 北侧教学楼','B0621':'深圳外国语学校国际部 · 西南楼',
         'B0620':'深圳外国语学校国际部 · 东南楼','B0708':'深湾小学 · 教学楼'}
G='Landscape/Shenwan grounds/'
SCHOOL_MAP='https://www.openstreetmap.org/#map=18/22.5272/113.9608'
SCHOOL_PIC='https://www.arcgis.com/home/webmap/viewer.html?center=113.96065,22.5271&level=19&basemap=satellite'


def palette(s):
    octs.palette(s)
    for k,col in dict(redClay='b9684e',courtBlue='5777a0',lineWhite='f9f5e8',glassD='526b74',
                      courtFern='78924e',courtLeaf='84a464',roofGrey='949c9a',
                      stoneSilver='bac2bd',houseIvory='ebe6d7',roofSea='698590',
                      paver='cac2ae',granite='b5b3a9',roadGrey='a7aba8',roadside='dcd5c2',
                      siteWhite='dedfd6',siteCyan='6c8baf',siteShadow='597488',goldRail='c5af8c').items():
        s.mat('Bay2 '+k,col,.04,.61)


def field(s,g,x,y,length,r,n):
    mid=LineString([(x,y-length),(x,y+length)])
    def path(t):return mid.buffer(t,quad_segs=22)
    q=path(r)
    flat(s,g,'redClay',q,2.23)
    for j in range(n+1):
        band=r-.28-j*1.03
        flat(s,g,'lineWhite',path(band).difference(path(band-.105)),2.27)
    inner=path(r-.64-n*1.03)
    flat(s,g,'courtFern',inner,2.31)
    a,b=(14.35,28.8) if n==5 else (11.5,24.9)
    for j in range(5):
        flat(s,g,'classMint',rect(x,y-b+b*(j*2+.5)/5,a*2,b/5),2.34)
    def frame(p):flat(s,g,'lineWhite',p.difference(p.buffer(-.15)),2.38)
    frame(rect(x,y,a*2,b*2))
    frame(oval(x,y,4.7,4.7))
    flat(s,g,'lineWhite',rect(x,y,a*2,.14),2.38)
    for sign in (-1,1):
        end=y+sign*b
        frame(rect(x,end-sign*2.95,15.7,5.9))
        frame(rect(x,end-sign*1.01,7.2,2.02))
        for side in (-1,1):
            s.rod(g,'Bay2 lineWhite',(x+side*2.55,end,2.35),(x+side*2.55,end,4.4),.08,5)
        s.rod(g,'Bay2 lineWhite',(x-2.55,end,4.4),(x+2.55,end,4.4),.08,5)
    # Open fencing round the track with narrow breaks at the straight.
    rail=q.buffer(.84)
    for p in parts(rail):
        coords=list(p.exterior.coords)
        for a,b in zip(coords,coords[1:]):
            if dist(a,b)>8:
                pts=[(a[0],a[1]+(b[1]-a[1])*i/16) for i in range(17)]
            else:pts=[a,b]
            for j,(c,d) in enumerate(zip(pts,pts[1:])):
                if j==8:continue
                s.rod(g,'Bay2 roofSea',(*c,2),(*c,4.35),.071,5)
                s.rod(g,'Bay2 roofSea',(*c,4.31),(*d,4.31),.065,5)
    return q


def ball(s,g,x,y,blue):
    p=rect(x,y,28,14.4)
    flat(s,g,'courtBlue' if blue else 'redClay',p,2.16)
    def frame(q):flat(s,g,'lineWhite',q.difference(q.buffer(-.14)),2.19)
    frame(p)
    frame(oval(x,y,1.78,1.78))
    flat(s,g,'lineWhite',rect(x,y,.15,14.2),2.19)
    for side in (-1,1):
        frame(rect(x+side*11.2,y,5.53,4.65))
        frame(oval(x+side*8.42,y,1.76,1.76))
        s.rod(g,'Bay2 glassD',(x+side*14,y,2),(x+side*14,y,5.54),.099,5)
        s.box(g,'Bay2 lineWhite',x+side*13.4,y,5.25,.11,1.85,.98)
    return p


def groves(s,g,area,seed,density=7.6,z=2.11,scale=1.,limit=460):
    rng=random.Random(seed)
    # Sample within planting areas in a shuffled grid. Bound the number
    # of trees per island and keep each crown inside its garden.
    if area.is_empty:return 0
    x,y,X,Y=area.bounds
    sp.prepare(area)
    cells=[(x+i*density,y+j*density) for i in range(1,int((X-x)/density)+1)
                                     for j in range(1,int((Y-y)/density)+1)]
    rng.shuffle(cells)
    count=0
    for u,v in cells:
        a,b=u+rng.uniform(-.24,.24)*density,v+rng.uniform(-.24,.24)*density
        if not sp.contains_xy(area,a,b):continue
        r=rng.uniform(2.,4.5)*scale
        if not area.contains(Point(a,b).buffer(r+.17,quad_segs=5)):continue
        tree(s,g,a,b,z,r,count)
        count+=1
        if count>=limit:break
    return count


def island(s,g,p,roads,mask,lines,lawns,seed,z=1.99,density=6.95):
    park=clean(p.difference(roads.buffer(.65)))
    base=clean(park.difference(mask))
    flat(s,g,'paver',base,z)
    paths=clean(sp.union_all([curve(points,2).buffer(w,quad_segs=4) for points,w in lines]).intersection(base))
    flat(s,g,'path',paths,z+.048)
    planted=clean(lawns.intersection(base).difference(paths.buffer(.48)).buffer(-1.11,quad_segs=3).buffer(1.1,quad_segs=4))
    flat(s,g,'courtLeaf',planted,z+.085)
    trees=groves(s,g+' trees',planted,seed,density,z+.09)
    assert planted.intersection(roads).area<.01
    return trees


def clean(p):
    return sp.union_all([q for q in parts(sp.make_valid(p.simplify(.115))) if q.area>.18])


def schools(s,d,plans,rows):
    g=G+'Schools'
    for k in SCHOOLS:
        p=plans[k]
        h=rows[k][5]
        octs.school(s,k,p,h)
        # Screened rooftop stairheads, louvres, skylights and the inner courts.
        group=octs.PREFIX+k
        for inner in p.interiors:
            inner=sp.Polygon(inner)
            flat(s,g,'hedge',inner.buffer(-1.23),2.17)
            groves(s,g,inner.buffer(-1.9),317,5.5,2.17,.72)
            for a,b in zip(inner.exterior.coords,inner.exterior.coords[1:]):
                if dist(a,b)<1:continue
                for z in range(3,int(h-2),4):
                    panel(s,group,'Bay2 classPane',a,b,z-1.84,z,.16)
                    panel(s,group,'Bay2 classShade',a,b,z,z+.34,.21)
        x,y,X,Y=p.bounds
        zone=p.buffer(-1.82)
        for j in range(0,int(X-x),7):
            for i in range(0,int(Y-y),10):
                q=rect(x+4.8+j,y+5.5+i,5.92,6.42)
                if not zone.contains(q):continue
                slab(s,group,'roofGrey',q,h-1.83,h-1.32)
                flat(s,group,'roofSea' if k=='B0708' else 'stoneSilver',q.buffer(-.33),h-1.26)
                for step in (1.6,3.2,4.8):
                    flat(s,group,'lineWhite',rect(x+4.8+j,y+2.3+i+step,5.41,.13),h-1.21)
    bounds=(1311,755,1690,988)
    roads=surface(d,'road',bounds)
    field1=field(s,g,1382,921,22,21.75,5)
    field2=field(s,g,1635,836,22,18.65,4)
    ext=union(field1,field2)
    courts=[ball(s,g,x,y,b) for x,y,b in [(1444,857,False),(1444,841,False),(1541,856,True),(1541,840,True)]]
    # Open blue rooftop courts east of the two classroom yards.
    for y in (914,931):
        q=rect(1627,y,27.4,15.2)
        flat(s,octs.PREFIX+'B0708','courtBlue',q,22.25)
        flat(s,octs.PREFIX+'B0708','lineWhite',q.difference(q.buffer(-.17)),22.31)
        ring=oval(1627,y,1.81,1.81)
        flat(s,octs.PREFIX+'B0708','lineWhite',ring.difference(ring.buffer(-.16)),22.31)
        flat(s,octs.PREFIX+'B0708','lineWhite',rect(1627,y,.15,15.02),22.31)
    base=union(box(1336,826,1507,978),box(1512,821,1660,979),
               sp.Polygon([(1594,878),(1607,789),(1657,782),(1662,882)]))
    old=union(surface(d,'track',bounds),surface(d,'pitch',bounds))
    base=union(base,old.buffer(.46)).difference(roads.buffer(.65))
    built=sp.union_all([p for p in plans.values() if p.intersects(base)])
    assert ext.disjoint(built) and ext.distance(roads)>4
    for court in courts:assert court.disjoint(built) and court.disjoint(roads)
    flat(s,g,'paver',old.difference(roads),1.975)
    lines=[([(1354,964),(1352,913),(1351,867),(1390,869),(1465,868),(1493,872)],2.35),
           ([(1501,837),(1468,843),(1463,882),(1413,888),(1410,925),(1409,960),(1377,969)],2.1),
           ([(1522,966),(1521,901),(1560,878),(1594,880),(1611,849),(1610,815)],2.1),
           ([(1517,834),(1564,828),(1593,843),(1604,875),(1646,878),(1653,913),(1651,966)],2.05)]
    blocked=union(built,ext.buffer(1.23),*courts)
    count=island(s,g,base,roads,blocked,lines,base.difference(built.buffer(.88)),511,density=5.7)
    for x,y in [(1574,860),(1591,856)]:
        slab(s,g,'classStone',oval(x,y,6.5,6.5),2.06,2.38)
        flat(s,g,'courtFern',oval(x,y,5.94,5.94),2.41)
        tree(s,g,x,y,2.41,3.05,x)
    old_dist=sorted(round(p.distance(roads),2) for p in parts(surface(d,'track',bounds)) if p.area>300)
    return dict(old_road_distance_m=old_dist,west_road_distance_m=round(field1.distance(roads),2),
                east_road_distance_m=round(field2.distance(roads),2),trees=count+2,building_overlap_m2=ext.intersection(built).area)

HOMES=('B2133 B2450 B2167 B0642 B0717 B2132 B2485 B2166 B0639 B2165 B2131 B0635 B0633 '
       'B0630 B2484 B2164 B2483 B0627 B2163 B2482 B2161 B0626 B2480 B2479 B0624 B2478 '
       'B3006 B2993 B3005 B2990 B3004 B3003 B3010 B3002 B3009 B3001 B2989 B0706 B3000 '
       'B3008 B2999 B2991 B2998 B3007 B2992').split()
LOW=('G0016 G0073 G0338 G0458 G0508 G0604 G0996').split()
DC=('B1525 B1531 B1530 B1527 B2728 B3012').split()


def housing(s,d,plans,rows):
    roads=surface(d,'road',(1300,425,1700,1730))
    lanes=surface(d,'path',(1300,425,1700,1730))
    ponds=surface(d,'pond',(1300,425,1700,1730))
    water=union(ponds,oval(1530,650,13,21,-14))
    north=sp.Polygon([(1371,1320),(1652,1320),(1650,1577),(1430,1662),(1361,1635)])
    south=sp.Polygon([(1360,1011),(1653,1006),(1656,1305),(1352,1304)])
    shore=sp.Polygon([(1370,807),(1582,807),(1651,772),(1663,471),(1576,479),(1400,666)])
    plots=[
      (north,[[(1443,1320),(1435,1371),(1516,1421),(1507,1468),(1476,1501),(1518,1563),(1558,1611)],
              [(1368,1355),(1414,1373),(1473,1419),(1555,1431),(1614,1444),(1654,1456)],
              [(1370,1556),(1434,1557),(1507,1499),(1562,1493),(1628,1548)]]),
      (south,[[(1547,1008),(1536,1098),(1511,1157),(1541,1198),(1553,1254),(1590,1307)],
              [(1368,1116),(1424,1097),(1483,1093),(1547,1115),(1611,1084),(1655,1083)],
              [(1376,1287),(1426,1250),(1488,1247),(1523,1202),(1610,1155),(1655,1152)]]),
      (shore,[[(1378,787),(1445,775),(1528,767),(1597,782),(1656,760)],
              [(1372,773),(1391,711),(1425,653),(1470,629),(1516,611),(1564,645),(1614,695),(1666,688)],
              [(1625,477),(1639,558),(1606,610),(1550,670),(1494,686),(1432,681)],
              [(1518,606),(1546,573),(1566,514),(1588,473)]])]
    totals=[]
    for i,(area,routes) in enumerate(plots):
        g=G+['Citic north','Citic south','West coast'][i]
        occupied=union(*(p for p in plans.values() if p.intersects(area)))
        park=area.difference(roads.buffer(1))
        lines=[(a,2.14 if j==0 else 1.54) for j,a in enumerate(routes)]
        for k in HOMES:
            p=plans[k]
            if not p.intersects(park):continue
            # Short paved links to the nearest garden walk.
            near=sp.shortest_line(p,sp.union_all([LineString(a) for a in routes]))
            if near.length>3:
                x,y=near.centroid.coords[0]
                lines.append(([near.coords[0],(x+3,y-1),near.coords[-1]],1.42))
        mask=union(occupied.buffer(.14),water,lanes.buffer(.31))
        totals.append(island(s,g,area,roads,mask,lines,park.difference(occupied.buffer(1.2)),605+i,density=7.74))
        edge=clean(water.buffer(1.45).difference(water).intersection(park).difference(occupied))
        flat(s,g,'stoneSilver',edge,2.145)
        flat(s,g,'pool',clean(water.intersection(park).difference(occupied)),2.12)
        # Retain mapped footpaths under the tree canopy.
        flat(s,g,'path',clean(lanes.intersection(park).difference(union(occupied,water))),2.135)
    for k in HOMES:
        g='Buildings/Shenwan residential detail/'+k
        h=rows[k][5]
        p=sp.orient_polygons(plans[k])
        # Set the service grille inside the existing parapet, keeping the
        # original roof and circulation cores at their recorded elevations.
        area=clean(p.buffer(-1.16,join_style='mitre'))
        if not area.is_empty:
            flat(s,g,'stoneSilver' if h>20 else 'paver',area,h+.12)
            rim(s,g,area,h+.14,'houseIvory',.32,.46)
        if h<=5.1:
            for q in parts(area.buffer(-1.6)):
                flat(s,g,'roofGrey',q,h+.27)
                for j in range(2,round(q.exterior.length),6):
                    a,b=q.exterior.interpolate(j).coords[0]
                    if p.contains(Point(a,b).buffer(1.65)):
                        slab(s,g,'houseIvory',rect(a,b,2.1,1.1),h+.23,h+.61)
            continue
        for j,(a,b) in enumerate(zip(p.exterior.coords,p.exterior.coords[1:])):
            l=dist(a,b)
            if l<8:continue
            count=max(2,round(l/4.01))
            for n in range(count):
                t=(n+.045)/count
                panel(s,g,'Bay2 houseIvory',a,b,2.25,h-.12,.246,t,t+.08/count)
                if n%4==1:
                    panel(s,g,'Bay2 glassD',a,b,4.3,h-1.41,.225,t+.15/count,t+.81/count)
            if l>13:
                floors=round((h-3)/3.15)
                for floor in range(1,floors):
                    z=2.6+floor*(h-3)/floors
                    panel(s,g,'Bay2 houseIvory' if floor%3 else 'Bay2 stoneSilver',a,b,z,z+.27,.39,.012,.981)
                    if floor%2 and h>70:
                        panel(s,g,'Bay2 roofSea',a,b,z+.27,z+.82,.35,.13,.84)
        for q in parts(area.buffer(-1.46)):
            if q.area<16:continue
            x,y=q.representative_point().coords[0]
            head=rect(x,y,6.32,5.92).intersection(q)
            slab(s,g,'houseIvory',head,h+.1,h+1.36)
            flat(s,g,'roofGrey',head.buffer(-.38),h+1.41)
            for j in range(0,round(q.exterior.length),5):
                a,b=q.exterior.interpolate(j).coords[0]
                vent=rect(a,b,2.41,1.51)
                if not p.contains(vent) or vent.intersects(head):continue
                slab(s,g,'roofGrey',vent,h+.12,h+.67)
                flat(s,g,'roofSea',vent.buffer(-.15),h+.71)
    return dict(plots_trees=totals,blocks=len(HOMES))


def lots(s,d,plans,rows):
    roads=surface(d,'road',(1740,955,2300,1190))
    count=[]
    g=G+'OPPO east'
    west=box(1768,1010,2027,1165)
    east=box(2060,1011,2252,1177)
    for i,plot in enumerate((west,east)):
        occupied=union(*(p for p in plans.values() if p.intersects(plot)))
        if i==0:
            routes=[([(1777,1018),(1846,1021),(1904,1021),(1951,1020),(2019,1023)],3.24),
                    ([(1907,1010),(1906,1055),(1903,1112),(1905,1166)],3),
                    ([(1969,1011),(1971,1064),(1974,1104),(1975,1159)],2.65),
                    ([(2026,1084),(1970,1082),(1932,1084),(1906,1075)],2.71),
                    ([(1893,1163),(1896,1129),(1910,1121),(1992,1117),(2029,1112)],1.77)]
            planted=union(west.difference(box(1906,1028,2016,1165)),rect(1970,1100,9,132))
        else:
            g=G+'Innovation centre'
            routes=[([(2059,1049),(2102,1048),(2140,1049),(2196,1052),(2252,1054)],2.82),
                    ([(2113,1011),(2113,1068),(2126,1090),(2126,1174)],2.31),
                    ([(2168,1011),(2168,1064),(2162,1098),(2185,1139),(2215,1170)],2.8),
                    ([(2060,1079),(2103,1080),(2144,1085),(2191,1096),(2252,1098)],2.21),
                    ([(2061,1150),(2111,1151),(2149,1137),(2214,1115),(2252,1111)],2.36)]
            planted=plot.difference(occupied.buffer(3.4))
        count.append(island(s,g,plot,roads,occupied,routes,planted,497+i,z=1.88,density=6.1))
    # Rows of light and blue temporary roofs seen south of the mapped
    # compound. Dimensions and unit count follow visible bands only.
    g=G+'OPPO east yards'
    reserve=union(roads.buffer(1.8),*(p for p in plans.values() if p.intersects(west)))
    huts=[]
    for j in range(5):
        for i in (0,1):
            x,y=(1938 if i==0 else 1994),1033+10.16*j
            q=rect(x,y,42.5 if not i else 34,8.2)
            if not q.disjoint(reserve):continue
            slab(s,g,'siteWhite',q,1.85,5.81)
            roof=q.buffer(.23,join_style='mitre')
            slab(s,g,'siteCyan' if not i or j in (1,4) else 'stoneSilver',roof,5.8,6.12)
            for t in range(-15,16,5):
                flat(s,g,'siteWhite',rect(x+t,y,.115,8.55),6.15)
            for n in range(-15,17,4):
                s.box(g,'Bay2 siteShadow',x+n,y-4.14,4.05,2.56,.12,1.15)
            huts.append(roof)
    assert union(*huts).intersection(roads).area<.01
    for k in LOW+DC:
        h=rows[k][5]
        p=sp.orient_polygons(plans[k])
        g='Buildings/East court details/'+k
        if k in ('B2728','B3012'):
            rim(s,g,p.buffer(-1),h+.07,'stoneSilver',.37,.72)
            continue
        inner=p.buffer(-.73)
        flat(s,g,'siteWhite' if k in LOW else 'stoneSilver',inner,h+.11)
        rim(s,g,inner,h+.12,'roofGrey',.33,.47)
        for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
            m=max(1,int(dist(a,b)/4))
            if dist(a,b)<2:continue
            for n in range(m):
                panel(s,g,'Bay2 roofSea',a,b,2.63,h-.39,.16,(n+.08)/m,(n+.81)/m)
            for z in range(5,int(h),3):panel(s,g,'Bay2 siteWhite',a,b,z,z+.28,.24)
        x,y,X,Y=p.bounds
        for n in range(2,round(X-x),4):
            strip=rect(x+n,(Y+y)*.5,.15,Y-y).intersection(inner)
            flat(s,g,'roofSea',strip,h+.165)
    return dict(temporary_roof_rows=len(huts),trees=count)

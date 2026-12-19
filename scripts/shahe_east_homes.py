"""Baishizhou, along the east side of Shahe East Road. Mapped buildings,
height evidence where available. Local device, roof and site details are estimates.
"""
import math
import shapely as sp
from shapely.geometry import Point, box, Polygon
from shapely.affinity import rotate
from yuehai_streets import surface
from shenwan_courts import slab, flat, tree, rim, union, rect, oval, clean, panel, parts
from super_campus import grove, belt
from survey_hq import plant_room

PREFIX='Buildings/Shahe east survey/'
NAMES={'B0651':'白石洲 · 西南侧住宅','B0654':'白石洲 · 内院弧形住宅','B0655':'白石洲 · 西侧住宅',
       'B0656':'白石洲 · 南院东侧住宅','B0661':'白石洲 · 西侧弧形住宅',
       'B0668':'白石洲 · 东北组团住宅','B0677':'白石洲 · 中段西侧楼',
       'B0678':'白石洲 · 中段连接楼','B0687':'白石洲 · 跑道东侧教学楼','B0689':'白石洲 · 校园北翼',
       'B0730':'白石洲 · 东侧折线住宅','B0748':'白石洲 · 中段沿街住宅',
       'B0760':'白石洲 · 校园东侧连院楼','B0778':'白石洲 · 北侧街角配楼',
       'B0657':'大沙河东岸 · 练习区南楼'}
# Related blocks have similar units, colour and shadows. Do not infer
# missing CNBH heights by using the tall apartment towers across the street.
INFER={'B0654':33,'B0655':33,'B0656':34,'B0668':35,'B0678':28,'B0730':34,'B0748':29,'B0778':10.5}
SCHOOL={'B0687','B0689','B0760'}
PHOTO='https://www.arcgis.com/home/webmap/viewer.html?center=113.9607,22.5385&level=18&basemap=satellite'


def elevations(evidence):
    heights={}
    for k in NAMES:
        z=evidence.get(k,{}).get('cnbh2020')
        if z and z.get('valid_px',0)>=4:
            heights[k]=(z['median_m'],f"CNBH2020 高度中位数，{z['valid_px']} 个有效像元，估高")
        else:
            heights[k]=(INFER[k],'参考影像及相邻建筑相对尺度估高，未实测')
    return heights


def block(s,k,p,h):
    g=PREFIX+k
    school=k in SCHOOL
    south=k=='B0657'
    v=h-.76
    face='cmbGlass' if south else 'unitRoof' if school else 'sand'
    slab(s,g,'vent',p,.16,3.43)
    slab(s,g,face,p,3.42,v)
    slab(s,g,'colonnade',p,v,v+.31)
    rim(s,g,p,v+.31,'satin',.39,.45)
    deck=p.buffer(-.67,join_style='mitre')
    flat(s,g,'unitRoof' if school or south else 'basalt',deck,v+.36)
    for part in parts(deck.buffer(-1.4)):
        if part.area<28:continue
        x,y,X,Y=part.bounds
        # Repeat roof plant along long offset wings, bounded by each mapped plate.
        if X-x>53 or Y-y>50:
            for a in range(round(x)+4,round(X),10):
                for b in range(round(y)+4,round(Y),13):
                    r=rect(a,b,5.48,4.22)
                    if not part.contains(r):continue
                    slab(s,g,'satin',r,v+.36,v+.69)
                    flat(s,g,'vent',r.buffer(-.51),v+.72)
                    flat(s,g,'cloudGrey',rect(a,b,.27,4.19),v+.74)
        else:
            r=part.buffer(-1.1)
            flat(s,g,'vent',r,v+.41)
            flat(s,g,'tin',r.buffer(-.72),v+.46)
    floors=max(2,round((v-3.39)/(3.77 if school else 3.24)))
    pitch=(v-3.43)/floors
    for q in parts(p):
        for ring in [q.exterior,*q.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                L=math.dist(a,b)
                if L<1.45:continue
                n=max(1,round(L/(3.6 if school else 3.1)))
                for i in range(floors):
                    lo=3.43+pitch*i
                    panel(s,g,'Bay2 '+('satin' if school else 'colonnade'),a,b,lo,lo+.22,.21)
                    for j in range(n):
                        panel(s,g,'Bay2 '+('tinted' if (i+j)%5 else 'waterGlass'),a,b,lo+.72,lo+pitch-.4,
                              .083,(j+.085)/n,(j+.916)/n)
                        if L>4:
                            panel(s,g,'Bay2 tin',a,b,lo+.72,lo+pitch-.42,.119,(j+.45)/n,(j+.5)/n)
                    if not school and L>8:
                        panel(s,g,'Bay2 colonnade',a,b,lo+.19,lo+.65,.36,.09,.89)
                if L>4.6:
                    for j in range(n):
                        panel(s,g,'Bay2 colonnade',a,b,.72,3.49,.11,j/n,(j+.1)/n)


def track(s,g,bounds,d,blocked):
    # Follow the old lane boundary rather than imposing a standard 400 m track.
    q=surface(d,'track',bounds)
    q=max(parts(q),key=lambda p:p.area)
    a=Polygon(q.exterior)
    mid=a.centroid
    # Long axis is tilted about 7 degrees from map north.
    p=rotate(a,7.3,origin=mid)
    x,y,X,Y=p.bounds
    rx=(X-x)/2
    center=sp.LineString([(mid.x,y+rx),(mid.x,Y-rx)])
    def lane(offset):
        return rotate(center.buffer(rx-offset,quad_segs=24),-7.3,origin=mid)
    ground=lane(-1.45).difference(blocked)
    flat(s,g,'colonnade',ground,1.83)
    flat(s,g,'redClay',lane(0).intersection(ground),1.91)
    for j in range(6):
        line=lane(j*1.04)
        flat(s,g,'chalk',line.difference(line.buffer(-.115)).intersection(ground),1.96)
    field=lane(5.4).intersection(ground)
    flat(s,g,'crown',field,1.95)
    def tile(a,b,w,l,mat,z):
        p=rotate(rect(mid.x+a,mid.y+b,w,l),-7.3,origin=mid).intersection(field)
        flat(s,g,mat,p,z)
    for j in [-1,1]:
        tile(0,j*15,25,27,'courtBlue' if j<0 else 'grassland',1.98)
        for i in (-1,1):
            tile(i*11.92,j*15,.141,25,'satin',2.01)
            tile(0,j*15+i*12.5,24,.15,'satin',2.01)
        tile(0,j*15,24,.15,'satin',2.02)
    return ground


def build(s,d,plans,rows,evidence):
    heights=elevations(evidence)
    for k,(h,_) in heights.items():block(s,k,plans[k],h)
    bounds=(1350,1710,1640,2618)
    region=Polygon([(1375,1777),(1460,1742),(1540,1759),(1619,1771),(1634,1965),
                    (1630,2479),(1604,2573),(1452,2616),(1421,2510),(1382,2142)])
    roads=union(*(surface(d,k,bounds) for k in ('road','path','viaduct')))
    water=surface(d,'pond',bounds)
    occupied=sp.union_all([p for p in plans.values() if p.intersects(region)])
    g='Landscape/Shahe east gardens'
    blocked=union(roads.buffer(.46),occupied.buffer(.52),water.buffer(.28))
    stadium=track(s,g,bounds,d,blocked)
    protected=union(blocked,stadium.buffer(.79),surface(d,'pitch',bounds),surface(d,'playground',bounds))
    clear=region.difference(protected)
    paths=union(*[belt(pts,3.45) for pts in (
        [(1416,1786),(1458,1820),(1465,1886),(1452,1935),(1464,2017),(1491,2108)],
        [(1628,2015),(1555,1984),(1521,1932),(1465,1886),(1393,1913)],
        [(1514,1754),(1546,1831),(1540,1896),(1515,1955),(1471,1991),(1449,2049)],
        [(1382,2127),(1424,2128),(1479,2142),(1502,2191),(1560,2211),(1616,2211)],
        [(1511,2120),(1506,2224),(1517,2284),(1490,2321),(1448,2463)],
        [(1621,2262),(1579,2269),(1517,2284),(1456,2312),(1394,2282)],
        [(1410,2460),(1520,2470),(1599,2468)])])
    # Keep a hardscape apron at entrances and preserve the northern works area.
    yard=union(stadium.buffer(11.4),box(1420,2471,1559,2588),occupied.buffer(3.1))
    gardens=clean(clear.difference(union(paths.buffer(.6),yard)).buffer(-.86).buffer(.81)).difference(protected.buffer(.06))
    flat(s,g,'sand',clear,1.69)
    flat(s,g,'chalk',paths.intersection(clear),1.76)
    flat(s,g,'tea',gardens,1.79)
    flat(s,g,'grassland',gardens.buffer(-3.6),1.87)
    trees=grove(s,g,gardens,2046,6.17,1.9,.94)
    for k in ['B2486','B2487','B2488','B2489','B2490','B2134','B2168']:
        q=plans[k].buffer(-.72)
        h=rows[k][5]
        group='Buildings/Shahe residential crowns'
        flat(s,group,'unitRoof',q,h+.06)
        rim(s,group,q,h+.05,'colonnade',.34,.51)
        plant_room(s,group,q,h+.08,'home')
    assert gardens.intersection(protected).area<.01 and stadium.intersection(occupied).area<.01
    return dict(heights=heights,trees=trees,track_m2=round(stadium.area),garden_overlap_m2=0)

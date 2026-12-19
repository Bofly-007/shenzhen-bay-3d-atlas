"""Dasha River, south of Shennan Avenue. Retain the northern course and
mapped water, and reconstruct only the strip between river and Shahe East Rd.
"""
import math
import numpy as np
import shapely as sp
from shapely.geometry import Polygon, Point, box, LineString
from shapely.affinity import rotate
from yuehai_streets import flat, surface
from shenwan_courts import oval, rect, clean, tree, slab, rim, parts, curve, union
from super_campus import grove, belt
from shahe_greens import lobes, corridor
from river_meadows import SOUTH, GROUP
from city_detail import indexed
from replace_mapped_parts import _array

PIC='https://www.arcgis.com/home/webmap/viewer.html?center=113.9557,22.5396&level=17&basemap=satellite'
G='Landscape/East bank ponds/'
# Rotated aerial, 882 x 866 metres. Control points in local easting/northing.
RUNS=[
 [(673,1918,7),(713,2002,19),(764,2118,19),(820,2212,17),(886,2287,15)],
 [(776,1967,9),(797,1981,13),(817,1988,11)],
 [(906,2043,11),(909,2117,17),(933,2210,16),(948,2252,19),(953,2287,14)],
 [(964,1968,12),(985,2034,21),(1012,2081,15),(1022,2132,18)],
 [(1098,2048,10),(1124,2110,23),(1137,2198,17),(1193,2250,15),(1256,2339,11)],
 [(1095,2343,17),(1094,2371,19),(1109,2393,14)],
 [(982,2338,11),(1022,2389,16),(1089,2457,17),(1147,2491,17),(1228,2520,13)],
 [(968,2504,17),(1016,2552,21),(1073,2566,15),(1134,2556,15),(1191,2512,13)]]
GREENS=[(797,1972,13,16,21),(940,1934,11,16,24),(959,2280,13,14,22),
        (1005,2323,14,15,16),(1089,2243,15,11,-9),(1254,2410,11,12,28),
        (986,2514,13,16,14),(1065,2303,14,14,0),(1156,2496,12,12,18)]
# Compound lobes, mostly in clusters. Deliberately separate each tongue
# from the shoreline and discard slivers after clipping to the mapped ponds.
SAND=[(747,2066,7,6,49),(756,2081,8,6,30),(762,2096,8,5,40),(780,1969,11,5,34),
      (885,2281,9,5,48),(896,2300,7,5,55),(936,2259,7,5,51),(945,2271,7,5,5),
      (953,2280,6,4,25),(941,2192,8,4,16),(936,2175,5,6,32),(919,1947,7,5,10),
      (972,2019,6,4,14),(987,2080,7,4,65),(1040,2100,6,4,-35),(994,2294,11,8,-20),
      (1014,2293,9,6,21),(996,2310,6,5,55),(1120,2104,6,5,32),(1161,2150,8,4,59),
      (1131,2171,9,5,5),(1148,2196,6,4,53),(1049,2329,8,5,18),(1102,2327,11,5,56),
      (1107,2344,7,4,53),(1122,2357,7,5,33),(1143,2334,13,4,-13),(1152,2352,14,4,5),
      (1087,2417,5,4,63),(1117,2470,8,4,25),(1237,2513,10,4,78),(1247,2408,8,4,59),
      (1276,2382,7,4,84),(1080,2570,10,6,-15),(988,2570,8,5,61),(982,2533,8,4,64)]
PATHS=[
 [(684,1905),(747,1938),(802,2031),(849,2114),(869,2186),(919,2254),(952,2311),(979,2342)],
 [(1099,1901),(1112,1954),(1122,2023),(1095,2095),(1075,2169),(1042,2207),(1004,2248),(979,2342)],
 [(1165,1928),(1177,2003),(1191,2104),(1220,2184),(1272,2245),(1312,2273),(1312,2345)],
 [(1297,2518),(1267,2530),(1226,2549),(1166,2593),(1072,2615),(1006,2599),(966,2564),(953,2481)],
 [(979,2342),(1007,2401),(1045,2454),(1122,2503),(1169,2529),(1226,2549)],
 [(887,2036),(872,2068),(867,2132),(903,2191),(919,2254)]]


def retain_north(base,replace):
    for n,m,p in indexed(base):
        if not n.startswith(GROUP):continue
        ix=_array(*base,p['indices']).reshape(-1,3)
        y=-_array(*base,p['attributes']['POSITION'])[ix,2]
        assert not ((y.min(1)<2700)&(y.max(1)>2700)).any()
        replace[p['indices']]=ix[y.min(1)>=2700].tobytes()


def range_house(s,land):
    # Shallow crescent of practice bays facing towards the south.
    g=G+'Range'
    centre=curve([(1201,2206),(1231,2214),(1268,2213),(1298,2205)],1.3)
    hall=centre.buffer(9.81,cap_style='flat').intersection(land)
    slab(s,g,'basalt',hall,.38,1.15)
    rear=centre.offset_curve(4.7).buffer(4.6,cap_style='flat').intersection(hall)
    slab(s,g,'tinted',rear,1.15,8.49)
    for z in (4.71,8.59):
        slab(s,g,'chalk',hall,z,z+.39)
    for j in range(0,int(centre.length),4):
        a,b=centre.interpolate(j).coords[0]
        for y in [b-7.3,b+5]:
            if hall.contains(Point(a,y)):s.rod(g,'Bay2 tin',(a,y,1.08),(a,y,8.85),.18,6)
        flat(s,g,'unitRoof',rect(a,b,.41,22).intersection(hall),9.03)
    fair=Polygon([(1149,1944),(1168,2014),(1190,2128),(1206,2204),
                  (1297,2202),(1306,1950),(1247,1939),(1192,1933)]).intersection(land)
    flat(s,g,'cedar',fair,.66)
    turf=fair.buffer(-4.26)
    flat(s,g,'grassland',turf,.72)
    for i in range(10):
        a=1160+15.1*i
        flat(s,g,'tea',rect(a,2063,7.55,282,-3).intersection(turf),.753)
    for i,(x,y) in enumerate([(1220,1986),(1231,2011),(1240,2046),(1251,2093),(1260,2141)]):
        q=oval(x,y,6+i*.65,5+i*.57,-11)
        flat(s,g,'crown',q,.796)
        flat(s,g,'grassland',q.buffer(-.81),.819)
        s.rod(g,'Bay2 satin',(x,y,.82),(x,y,2.78),.066,5)
    for i in (0,1):
        rail=curve([(1153,1948),(1172,2029),(1182,2100),(1201,2197)] if not i else
                   [(1306,1950),(1304,2018),(1302,2115),(1298,2199)],2.2)
        prev=None
        for j in range(13):
            a,b=rail.interpolate(j/12,normalized=True).coords[0]
            h=18.3+6.2*math.sin(math.pi*j/12)
            s.rod(g,'Bay2 vent',(a,b,.5),(a,b,h),.18,6)
            if prev:
                for z in (.5,1):
                    s.rod(g,'Bay2 vent',(*prev[:2],prev[2]*z),(a,b,h*z),.055,4)
            prev=(a,b,h)
    return union(hall,fair)


def courts(s,land):
    g=G+'Courts'
    full=rect(1319,2434,47,173,-5).intersection(land)
    flat(s,g,'basalt',full,.74)
    for j in range(3):
        x,y=1320+1.8*j,2423+19.8*j
        field=rect(x,y,36,18.8,-5)
        flat(s,g,'redClay',field.intersection(full),.8)
        q=rect(x,y,23.77,10.97,-5)
        flat(s,g,'courtBlue',q.intersection(full),.84)
        flat(s,g,'chalk',q.boundary.buffer(.102).intersection(full),.87)
        for dx,dy,w,h in [(0,0,13,.23),(-6.4,0,.19,8.25),(6.4,0,.19,8.25),(0,4.1,23.7,.16),(0,-4.1,23.7,.16)]:
            p=rotate(rect(x+dx,y+dy,w,h),-5,origin=(x,y))
            flat(s,g,'chalk',p.intersection(full),.89)
        a,b=(x-.59,y-6.1),(x+.59,y+6.1)
        for v in [a,b]:s.rod(g,'Bay2 vent',(*v,.82),(*v,2.03),.081,5)
        s.rod(g,'Bay2 chalk',(*a,1.92),(*b,1.92),.063,5)
    for x,y,w,h in [(1317,2373,37,60),(1326,2500,37,31)]:
        q=rect(x,y,w,h,-5).intersection(full)
        flat(s,g,'crown',q,.83)
        flat(s,g,'grassland',q.buffer(-3.26),.86)
        flat(s,g,'chalk',q.buffer(-3.36).boundary.buffer(.12),.9)
        flat(s,g,'chalk',rect(x,y,w,.17,-5).intersection(q),.92)
        flat(s,g,'chalk',oval(x,y,4.13,4.13).boundary.buffer(.11).intersection(q),.93)
    return full


def crossings(s,water):
    # Three mapped path fragments are over water. Span the exact crossing
    # axes, and extend each end to a dry landing. Do not fill ponds.
    g=G+'Island crossings'
    routes=[[(918.1,1996),(926.3,2002),(942.2,2006.2)],
            [(910.9,2004.5),(916.1,2043.3)],[(991.1,2156.3),(996.4,2171.8)]]
    pads=[]
    for line in routes:
        spine=LineString(line)
        n=math.ceil(spine.length/2.0)
        def at(t,d,z=0):
            p=spine.interpolate(t,normalized=True)
            a,b=[spine.interpolate(f,normalized=True) for f in (max(0,t-.035),min(1,t+.035))]
            dx,dy=b.x-a.x,b.y-a.y
            r=d/math.hypot(dx,dy)
            return p.x-dy*r,p.y+dx*r,1.02+.65*math.sin(math.pi*t)**2+z
        for pt in (line[0],line[-1]):
            assert not water.contains(Point(pt)),pt
            pad=Point(pt).buffer(3.22).difference(water.buffer(.16))
            slab(s,g,'basalt',pad,.33,.99)
            pads.append(pad)
        for j in range(n):
            a,b=j/n,(j+1)/n
            s.mesh(g,'Bay2 timber',[at(a,-1.37),at(b,-1.37),at(b,1.37),at(a,1.37)],[(0,1,2,3)])
            for u in [-1.37,1.37]:
                s.rod(g,'Bay2 vent',at(a,u,-.123),at(b,u,-.123),.156,6)
                s.rod(g,'Bay2 brass',at(a,u,1.),at(b,u,1.),.066,5)
                s.rod(g,'Bay2 vent',at(a,u),at(a,u,1.),.064,5)
                if j%3==1:
                    x,y,h=at(a,u)
                    s.rod(g,'Bay2 basalt',(x,y,.052),(x,y,h),.14,6)
    return sp.union_all(pads)


def build(s,base,plans,d,replace):
    retain_north(base,replace)
    bounds=(535,1790,1412,2699)
    water=surface(d,'pond',bounds)
    roads=union(*(surface(d,k,bounds) for k in ('road','viaduct','track','pitch','path')))
    bldg=sp.union_all([p for p in plans.values() if p.intersects(SOUTH)])
    fixed=union(water.buffer(.46),roads.buffer(.44),bldg.buffer(.72))
    land=SOUTH.intersection(surface(d,'grass',bounds)).difference(fixed)
    land=land.difference(crossings(s,water))
    sport=union(range_house(s,land),courts(s,land))
    open_site=land.difference(sport.buffer(.24))
    trails=union(*(belt(p,3.14) for p in PATHS))
    # Keep fragments with substantial connected length only. A narrow
    # existing bridge across the water is retained, outside the paving mask.
    routes=union(*(p for p in parts(trails.intersection(open_site)) if p.area>116))
    lawn=open_site.difference(routes.buffer(.25))
    green=lobes(GREENS).intersection(lawn.buffer(-1.23))
    sand=lobes(SAND).intersection(lawn.buffer(-1.58)).difference(green.buffer(1.56))
    sand=union(*(p for p in parts(sand) if p.area>20))
    grass=union(*(corridor(r) for r in RUNS),sand.buffer(2),green.buffer(2)).intersection(lawn)
    woodland=lawn.difference(grass.buffer(1.51))
    g=G+'Grass'
    s.mat('Bay2 shortGrass','9cb87f',.02,.8)
    flat(s,g,'tea',open_site,.45)
    flat(s,g,'moss',woodland,.49)
    flat(s,g,'cedar',water.buffer(3.56).intersection(lawn),.53)
    flat(s,g,'grassland',grass,.54)
    # Mown bands alternate within each local corridor, never across the water.
    for j,r in enumerate(RUNS):
        p=corridor(r).intersection(lawn).buffer(-2.85)
        x,y,_=r[0]
        X,Y,_=r[-1]
        h=math.hypot(X-x,Y-y)
        t=math.degrees(math.atan2(Y-y,X-x))
        for i in range(0,int(h)+23,15):
            cut=rotate(rect(x+i,y,7.48,200),t,origin=(x,y))
            flat(s,g,'shortGrass',cut.intersection(p),.577+j*.004)
    flat(s,g,'moss',green,.631)
    flat(s,g,'tea',green.buffer(-1.34),.665)
    flat(s,g,'soil',sand,.683)
    flat(s,g,'sand',sand.buffer(-.66),.72)
    flat(s,g,'basalt',routes,.81)
    flat(s,g,'paver',routes.buffer(-.35),.853)
    for p in parts(green.buffer(-2)):
        if p.area<64:continue
        x,y=p.representative_point().coords[0]
        s.rod(g,'Bay2 chalk',(x,y,.58),(x,y,2.84),.068,5)
        s.mesh(g,'Bay2 redClay',[(x,y,2.87),(x+1.2,y+.28,2.67),(x,y,2.21)],[(0,1,2)])
    count=grove(s,G+'Tree belts',woodland,2947,6.42,.53,1.04)
    overlap=union(routes,sport,green,sand,woodland,grass).intersection(fixed).area
    assert overlap<.01
    return dict(mapped_crossings=3,ground_m2=round(land.area),trees=count,bunkers=len(list(parts(sand))),
                protected_overlap_m2=round(overlap,4),source=PIC)

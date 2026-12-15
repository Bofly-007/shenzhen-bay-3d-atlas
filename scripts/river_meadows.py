"""Dasha River east bank, north of the previously modeled Shahe course.
Local metre controls were traced against two registered aerial references.
Course edges and pond margins are estimates, no hole numbers are assigned.
"""
import math
import random
import numpy as np
import shapely as sp
from shapely.geometry import Point,Polygon,box
from atlas2_sites import parts,slab
from bay_blocks import union,oval,rect
from talent_park import curve
from shahe_greens import corridor,lobes
from yuehai_streets import flat,surface
from city_detail import sapling
from talent_paths import existing

SOUTH=Polygon([(618,1868),(705,2046),(838,2310),(913,2482),(934,2654),
               (1370,2654),(1330,2226),(1324,1812),(1149,1821),(1090,1864),(743,1889)])
NORTH=Polygon([(942,2767),(963,2901),(987,3100),(1428,3100),(1389,2778)])
SITE=union(SOUTH,NORTH)
GROUP='Landscape/Riverside fairways/'
BOUNDS=(545,1792,1465,3100)

LANES=[
 [(662,1909,10),(734,2040,22),(791,2182,29),(883,2338,23)],
 [(756,1986,13),(799,2062,11),(832,2157,16),(880,2270,24),(930,2311,17)],
 [(894,2053,12),(911,2113,22),(946,2209,23),(1010,2309,15)],
 [(955,2002,14),(1004,2087,24),(1014,2158,10)],
 [(1095,2039,12),(1123,2118,24),(1138,2197,24),(1214,2270,20),(1266,2328,17)],
 [(1093,2243,17),(1060,2301,20),(1114,2359,34),(1188,2378,25),(1278,2400,14)],
 [(940,2343,15),(1035,2411,22),(1119,2470,23),(1230,2498,14)],
 [(975,2481,14),(1015,2559,29),(1104,2582,26),(1204,2612,16)],
 [(1045,2796,16),(1036,2902,24),(1040,3009,15),(1112,3100,26)],
 [(1106,2852,14),(1116,2938,16),(1144,3014,13),(1175,3092,17)],
 [(1165,2953,17),(1190,3011,18),(1224,3100,24)],
 [(1180,2932,11),(1261,3007,18),(1330,3097,16)],
 [(1182,2874,12),(1260,2920,22),(1356,2976,17),(1382,3099,19)],
 [(1097,2826,12),(1199,2831,23),(1279,2858,24),(1386,2946,18)]]
GREENS=[(799,1970,13,18,28),(939,1928,14,17,17),(959,2281,13,15,22),
 (1003,2331,13,16,23),(1090,2239,16,12,-9),(1256,2410,15,12,33),
 (987,2515,13,17,14),(1063,2301,13,14,0),(1156,2496,13,13,18),
 (1110,2868,13,13,28),(1164,2955,14,12,0),(1179,2836,12,9,15),(1173,3092,11,13,1)]
BUNKERS=[(769,1960,17,5,62),(756,2072,13,6,38),(763,2098,8,4,12),
 (888,2285,10,4,61),(931,2263,9,4,63),(949,2275,6,3,-17),(946,2289,8,4,45),
 (990,2306,15,5,-68),(1018,2300,9,5,54),(975,2329,6,3,64),(998,2082,8,3,54),
 (946,2025,5,3,4),(931,1955,10,4,39),(959,1933,5,3,71),(962,2175,7,3,74),
 (1154,2108,7,4,44),(1169,2151,10,4,63),(1131,2176,11,5,26),(1145,2194,6,3,23),
 (1056,2338,13,4,58),(1095,2372,10,5,49),(1099,2330,7,4,56),(1125,2343,10,4,40),
 (1140,2359,8,4,-16),(1150,2332,18,5,55),(1247,2408,9,5,67),(1276,2382,7,3,84),
 (1102,2419,6,2,44),(1117,2470,10,4,15),(1237,2513,11,4,80),(1082,2570,13,6,-25),
 (992,2577,8,4,59),(981,2531,8,4,63),(1199,3047,6,3,30),(1030,2823,6,3,65)]
TRAILS=[
 [(718,1890),(777,1919),(837,1932),(895,1961),(910,2016),(975,2011),(1006,1983),(1095,2025),(1135,2003),(1152,1931)],
 [(1040,1926),(1087,1971),(1091,2018),(1088,2058),(1104,2128),(1081,2190),(996,2245),(979,2299),(957,2321),(910,2360),(943,2436),(1030,2477),(1101,2504),(1160,2516),(1256,2547),(1300,2495)],
 [(969,2012),(981,2037),(986,2103),(980,2141),(987,2194),(1015,2255)],
 [(1136,2003),(1161,2089),(1175,2173),(1204,2229),(1277,2247),(1315,2280),(1301,2418),(1286,2531),(1222,2582),(1160,2595),(1090,2614),(1037,2607),(976,2586),(954,2501)],
 [(848,1941),(863,1991),(870,2067),(898,2179),(926,2225),(954,2307)],
 [(1056,2801),(1121,2823),(1197,2814),(1281,2832),(1348,2891),(1384,2981),(1388,3100)],
 [(1120,2823),(1129,2862),(1168,2894),(1202,2950),(1221,3006),(1239,3100)],
 [(1037,3100),(1015,2985),(1014,2870),(1048,2801),(1070,2794),(1122,2823)]]


def build(s,base,d,plans,replace):
    for k,c in dict(Fair='a2ba72',Apron='90af6c',Collar='6c9455',Putting='79aa69',
                    Sand='f1e4c4',Lip='b3a478',Rough='86a66a',Forest='628863',Bank='719666',
                    Paving='c6b99b',Edge='958f76',Mat='72a171',Tennis='b5837f').items():
        s.mat('Bay2 river'+k,c,.01,.84)
    water=surface(d,'pond',BOUNDS)
    road=union(*(surface(d,k,BOUNDS) for k in ('road','viaduct')))
    walls=union(*(p for p in plans.values() if p.intersects(SITE)))
    avoid=union(water.buffer(.35),road.buffer(.85),walls.buffer(1.35),
                *(surface(d,k,BOUNDS) for k in ('path','track','pitch','playground')))
    meadow=SITE.intersection(surface(d,'grass',BOUNDS)).difference(avoid)
    # Keep the open practice lawn and the strip of racket courts by the east edge.
    practice=Polygon([(1153,1948),(1188,2142),(1207,2206),(1291,2200),(1305,1947),(1210,1933)]).buffer(4)
    grounds=union(practice,rect(1317,2393,43,62,-7),rect(1324,2446,44,57,-7)).intersection(meadow)
    g=GROUP+'Practice'
    flat(s,g,'riverApron',grounds,.463)
    flat(s,g,'riverMat',grounds.buffer(-3.1),.49)
    for i in range(3):
        p=rect(1322+i*1.74,2427+i*18,32,15,-6)
        flat(s,g,'riverTennis',p.intersection(grounds),.533)
        for outline in [p.buffer(-2.1),p.buffer(-3.4)]:
            flat(s,g,'ivory',outline.boundary.buffer(.082).intersection(grounds),.57)
    for i in range(1,5):
        y=1960+i*45
        target=oval(1214+i*8,y,8,6,-10).intersection(grounds)
        flat(s,g,'riverPutting',target,.56)
        flat(s,g,'ivory',target.boundary.buffer(.18),.59)
    paths=union(*(curve(a).buffer(1.7,quad_segs=4) for a in TRAILS))
    paths=paths.intersection(meadow).difference(grounds)
    paths=union(*(p for p in parts(paths) if p.area>32))
    flat(s,g,'riverEdge',paths,.75)
    flat(s,g,'riverPaving',paths.buffer(-.21,quad_segs=3),.78)
    shared=union(paths,grounds)
    ground=meadow.difference(shared)
    fair=union(*(corridor(run) for run in LANES))
    greens=lobes(GREENS).intersection(ground)
    sand=lobes(BUNKERS).intersection(ground).difference(greens.buffer(.58))
    sand=union(*(p for p in parts(sand) if p.area>10))
    fair=union(fair,greens.buffer(1),sand).intersection(ground)
    bank=water.buffer(4.2,quad_segs=3).intersection(ground)
    woods=ground.difference(fair.buffer(5,quad_segs=3))
    g=GROUP+'Turf'
    flat(s,g,'riverRough',ground,.368)
    flat(s,g,'riverForest',woods.buffer(-1.7,quad_segs=3),.394)
    flat(s,g,'riverBank',bank,.41)
    flat(s,g,'riverApron',fair,.44)
    flat(s,g,'riverFair',fair.buffer(-3.2,quad_segs=3),.467)
    flat(s,g,'riverCollar',greens,.493)
    flat(s,g,'riverPutting',greens.buffer(-1.31),.52)
    flat(s,g,'riverLip',sand,.546)
    flat(s,g,'riverSand',sand.buffer(-.7),.57)
    for q in parts(greens.buffer(-3)):
        if q.area<91:continue
        x,y=q.representative_point().coords[0]
        s.rod(g,'Bay2 ivory',(x,y,.49),(x,y,2.86),.066,5)
        s.mesh(g,'Bay2 clay',[(x,y,2.86),(x+.88,y+.3,2.7),(x,y,2.5)],[(0,1,2)])
    # Reposition only trees within this section. Preserve all exterior crowns.
    old,removed=existing(base,replace,meadow.buffer(1.1))
    rng=random.Random(4109)
    cells={}
    n=0
    for region in parts(woods):
        if region.area<53:continue
        x,y,X,Y=region.bounds
        sp.prepare(region)
        for j in range(round((X-x)*(Y-y)*.071)):
            a,b=rng.uniform(x,X),rng.uniform(y,Y)
            if not sp.contains_xy(region,a,b):continue
            r=rng.uniform(2.63,5.2)
            u,v=math.floor(a/10),math.floor(b/10)
            if any(math.hypot(a-f,b-h)<.81*(r+c) for i in range(u-1,u+2)
                   for k in range(v-1,v+2) for f,h,c in cells.get((i,k),[])):continue
            if not region.contains(Point(a,b).buffer(r+.09,quad_segs=4)):continue
            if old.query([a,b])[0]<r+1:continue
            cells.setdefault((u,v),[]).append((a,b,r))
            sapling(s,GROUP+'Shelter belts',a,b,r,rng.random()*math.tau,n,False)
            n+=1
    assert fair.intersection(union(avoid,shared)).area<.01
    return dict(grounds_m2=round(meadow.area),fairways_m2=round(fair.area),bunker_groups=len(list(parts(sand))),
                putting_m2=round(greens.area),trees=n,replaced_trees=removed,paths_m2=round(paths.area),
                paths_over_water_or_road_m2=round(paths.intersection(union(water,road)).area,3))

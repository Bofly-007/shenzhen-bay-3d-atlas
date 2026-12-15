"""Shahe golf course, local east/north metres. Fairways follow visible turf
bands and landing areas, not an inferred playing order or surveyed holes.
"""
import math, random
import numpy as np
import shapely as sp
from shapely.geometry import Point,Polygon,box
from atlas2_sites import parts
from bay_blocks import oval,union
from yuehai_streets import surface,flat
from talent_park import curve
from talent_paths import existing

SITE=Polygon([(469,562),(486,1060),(521,1630),(534,1740),(574,1800),
              (1298,1706),(1319,1688),(1290,1150),(1274,590),(1261,501),
              (1230,492),(820,522)])
GROUP='Landscape/Shahe course/'
# Each tuple gives a control point and the half-width of the open corridor.
RUNS=[
 [(566,1590,12),(653,1592,15),(744,1575,23),(824,1572,22),(894,1597,20)],
 [(560,1459,10),(569,1502,20),(594,1536,26)],
 [(607,1411,20),(660,1448,23),(736,1486,24),(813,1518,19),(946,1585,10)],
 [(603,1367,12),(704,1372,24),(794,1411,27),(891,1462,23),(954,1480,19)],
 [(531,939,13),(548,1029,26),(562,1140,28),(569,1250,34),(565,1347,22)],
 [(622,1252,13),(625,1103,18),(643,1024,28),(700,914,31),(743,783,18)],
 [(656,1212,14),(690,1263,28),(787,1319,27),(899,1391,12),(991,1454,9)],
 [(740,1148,10),(808,1185,25),(868,1250,37),(939,1353,31),(999,1435,13)],
 [(743,1152,8),(780,1084,18),(826,992,34),(838,915,30),(810,798,29),(809,695,21)],
 [(906,998,16),(916,1081,25),(956,1187,32),(1025,1326,33),(1066,1399,24)],
 [(1112,1157,12),(1150,1243,21),(1199,1313,24)],
 [(1162,849,12),(1142,931,28),(1146,1042,23),(1176,1233,10)],
 [(1061,803,19),(1057,887,27),(1069,948,25),(1049,1088,12)],
 [(1019,764,10),(985,819,21),(966,907,19),(948,950,24)],
 [(996,562,12),(1033,657,25),(1097,725,22),(1172,766,21)],
 [(919,558,29),(978,566,11)],
 [(849,569,18),(811,607,25),(765,619,22),(688,731,12)],
 [(730,592,16),(656,654,28),(567,722,25),(526,802,18)]
]
# Traced centres and axes using two matching views. Long banks of pale sand
# are drawn with several touching segments to follow the outside of the bend.
PITS=[
 (581,1545,14,5,69),(578,1527,8,4,-42),(613,1540,20,5,-67),(598,1499,15,5,30),
 (789,1555,18,5,-7),(812,1507,13,4,28),(600,1411,10,5,45),(952,1474,11,5,-6),
 (880,1414,6,3,71),(576,1347,10,3,-42),(586,1307,16,6,50),(581,1302,10,4,74),
 (602,1287,7,4,31),(608,1268,8,5,66),(559,1228,16,7,-72),(578,1066,15,5,51),
 (585,1059,8,4,-75),(579,1029,7,6,-4),(617,1066,13,4,83),(620,1055,6,4,-15),
 (620,1028,7,4,51),(704,1260,6,4,0),(801,1313,10,4,3),(818,1333,12,5,14),
 (876,1262,10,5,60),(1069,1413,5,3,8),(784,1175,14,6,-3),(789,1143,8,4,-17),
 (772,1147,4,2,0),(1016,1233,18,5,53),(1000,1207,18,5,64),
 (1198,1312,6,3,61),(1182,1292,4,3,41),(1177,1273,4,3,15),(1192,1274,4,3,15),
 (1204,1260,8,3,49),(1124,1179,6,3,54),(799,960,24,4,-63),(806,931,18,4,-77),
 (814,908,19,4,-62),(745,885,6,3,-24),(733,788,8,4,53),(756,770,5,3,-45),
 (790,709,11,5,60),(829,710,13,6,-62),(793,684,6,3,-23),
 (930,951,7,4,-72),(957,960,13,4,-62),(962,969,4,2,0),
 (1121,1077,7,4,48),(1047,895,20,5,90),(1088,890,5,3,37),(1042,838,6,3,-12),
 (1064,828,4,3,0),(1051,790,4,3,0),(1166,790,5,3,0),(1183,790,4,3,0),
 (1186,766,14,4,69),(1149,773,7,4,65),(1146,752,5,3,-32),(1101,753,7,4,42),
 (1069,742,9,4,49),(934,566,10,4,-11),(901,545,12,4,-64),
 (814,608,15,6,-12),(839,583,14,5,-53),(823,552,5,3,79),(829,551,5,3,4),
 (755,596,13,5,-58),(765,586,10,4,-27),(617,676,7,3,-24),(589,696,7,4,-35),
 (574,717,6,4,-13),(601,733,6,4,-20),(518,806,5,3,30)]
PUTTS=[(908,1597,20,11,13),(596,1536,13,19,-26),(584,1389,15,11,34),
 (726,1367,16,11,16),(961,1488,21,12,24),(556,1342,13,17,29),(750,780,13,16,-8),
 (696,1241,17,12,23),(797,1161,17,10,-4),(811,696,14,15,0),(1075,1392,20,13,25),
 (1210,1302,14,15,-11),(1057,810,12,16,17),(949,945,13,16,25),(1163,763,15,17,26),
 (916,550,12,14,0),(831,569,13,10,-22),(524,797,13,17,-21)]


def corridor(guide):
    pts=np.array(guide)
    xy=np.array(curve(pts[:,:2],6).coords)
    def length(a):return np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
    w=np.interp(length(xy),length(pts[:,:2]),pts[:,2])
    return union(*(Point(q).buffer(r,quad_segs=6) for q,r in zip(xy,w))).simplify(.48)


def lobes(places):
    objects=[]
    for i,(x,y,a,b,t) in enumerate(places):
        ring=[]
        for j in range(22):
            p=math.tau*j/22
            c=1+.125*math.sin(i+3*p)+.06*math.sin(4*p+i*.7)
            u,v=a*c*math.cos(p),b*c*math.sin(p)
            angle=math.radians(t)
            ring.append((x+u*math.cos(angle)-v*math.sin(angle),y+v*math.cos(angle)+u*math.sin(angle)))
        objects.append(Polygon(ring))
    return union(*objects)


def canopy(s,x,y,r,i,rng):
    # Low-poly, closed irregular crowns for the dense shelter belts.
    g=GROUP+'Woodland'
    h=r*rng.uniform(1.4,1.96)
    s.rod(g,'Bay2 twig',(x,y,.34),(x,y,h),.054*r,3)
    pts=[(x,y,h+r*1.05),(x,y,h-.59*r)]
    for k in range(2):
        for j in range(5):
            a=(j+.39*k)*math.tau/5+i
            a1=r*rng.uniform(.76,1) if not k else r*rng.uniform(.59,.85)
            pts.append((x+a1*math.cos(a),y+a1*math.sin(a),h+(k*.62-.12)*r))
    faces=[]
    for j in range(5):
        u=2+j
        v=2+(j+1)%5
        faces.extend([(1,v,u),(u,v,v+5,u+5),(u+5,v+5,0)])
    s.mesh(g,'Bay2 grove'+str(rng.choice([0,1,1,2,3,3,4,5])),pts,faces)


def build(s,base,d,plans,replace,routes,objects):
    for k,c in dict(Rough='8ca76b',Fair='a4be75',Edge='98b36a',Green='78ae70',
                    Collar='6e9657',Bunker='ede2bf',Rim='c4ae77',Wood='62895c',
                    Bank='7a9b60',Pin='eee8ce',Flag='bc5d42').items():
        s.mat('Bay2 golf'+k,c,.01,.87)
    bounds=SITE.buffer(10).bounds
    water=surface(d,'pond',bounds)
    road=union(surface(d,'road',bounds),surface(d,'viaduct',bounds))
    club=next(p for p in parts(box(990,1460,1200,1660).difference(water))
              if p.covers(Point(1092,1560)))
    buildings=union(*(p for p in plans.values() if SITE.intersects(p)))
    avoid=union(water,buildings.buffer(.65),routes.buffer(.32,quad_segs=2),objects,road.buffer(.5),club)
    clear=SITE.difference(avoid)
    old,removed=existing(base,replace,SITE)
    g=GROUP+'Fairways'
    fair=union(*(corridor(run) for run in RUNS))
    greens=lobes(PUTTS).intersection(clear)
    sand=lobes(PITS).intersection(clear).difference(greens.buffer(.55))
    sand=union(*(p for p in parts(sand) if p.area>10))
    fair=union(fair,greens,sand).intersection(clear)
    rough=clear.difference(fair.buffer(4,quad_segs=2))
    forest=union(surface(d,'wood',bounds),water.buffer(10,quad_segs=2),
                 SITE.boundary.buffer(16,quad_segs=2),oval(872,1025,41,75,32),
                 oval(593,900,57,73,11),oval(1104,1438,62,26,-16),
                 oval(1000,1648,111,20,0),oval(1100,660,28,60,-35),
                 oval(713,739,77,17,-42),oval(955,851,64,25,-71),
                 oval(823,1342,151,12,34),oval(1076,1017,24,64,11))
    forest=union(*(p for p in parts(forest.intersection(rough)) if p.area>30))
    flat(s,g,'golfRough',clear,.365)
    flat(s,g,'golfBank',water.buffer(3.5,quad_segs=2).intersection(rough),.389)
    flat(s,g,'golfWood',forest,.408)
    flat(s,g,'golfEdge',fair,.407)
    flat(s,g,'golfFair',fair.buffer(-3.4,quad_segs=2),.434)
    flat(s,g,'golfCollar',greens,.466)
    flat(s,g,'golfGreen',greens.buffer(-1.35,quad_segs=3),.50)
    flat(s,g,'golfRim',sand,.472)
    flat(s,g,'golfBunker',sand.buffer(-.76,quad_segs=3),.511)
    for p in parts(greens.buffer(-3)):
        if p.area<95:continue
        x,y=p.representative_point().coords[0]
        s.rod(g,'Bay2 golfPin',(x,y,.49),(x,y,2.81),.048,5)
        s.mesh(g,'Bay2 golfFlag',[(x,y,2.84),(x+.78,y+.27,2.69),(x,y,2.49)],[(0,1,2)])
    rng=random.Random(757)
    cells={}
    n=0
    for layer,density in [(forest,.11),(rough.difference(forest),.012)]:
        for p in parts(layer):
            if p.area<36:continue
            x,y,X,Y=p.bounds
            sp.prepare(p)
            ntry=round((X-x)*(Y-y)*density)
            xy=np.random.default_rng(int(x*123+y*27)).uniform([x,y],[X,Y],(ntry,2))
            for a,b in xy[sp.contains_xy(p,*xy.T)]:
                r=rng.uniform(2.73,5.56)
                u,v=int(a//11),int(b//11)
                if any(math.dist((a,b),(cx,cy))<.77*(r+cr) for j in range(u-1,u+2)
                       for k in range(v-1,v+2) for cx,cy,cr in cells.get((j,k),[])):continue
                if not p.contains(Point(a,b).buffer(r+.12,quad_segs=4)):continue
                cells.setdefault((u,v),[]).append((a,b,r))
                canopy(s,a,b,r,n,rng)
                n+=1
    assert union(fair,forest,sand,greens).intersection(avoid).area<.001
    return dict(replaced_trees=removed,trees=n,woodland_m2=round(forest.area),
                fairway_m2=round(fair.area),putting_areas=len(list(parts(greens))),
                bunker_groups=len(list(parts(sand))),sand_m2=round(sand.area),surface_conflicts_m2=0)

"""Shahe island clubhouse. The island is drawn in metres, local east / north.

The white, stepped hip roofs and two arrival courts follow courseNorth.jpg.
CNBH2020 neighbourhood median is the height guide, not a surveyed ridge.
"""
import math
import shapely as sp
from shapely.geometry import Point, box
from shapely.affinity import rotate
from atlas2_sites import parts, slab, rim
from atlas2_audit import data
from bay_blocks import Grounds, oval, rect, union
from one_bay import panel
from yuehai_streets import surface, flat

CENTRE=(1092,1560)
GROUP='Buildings/Shahe course/'
LAND='Landscape/Shahe course/Clubhouse gardens'
COLOURS={'clubPorcelain':'f5f1e4','clubShadow':'e0ded2','clubFlashing':'b8ae9a',
         'clubBrick':'a67855','clubShutter':'604f46','clubPearl':'dcd6c7',
         'clubLake':'547878','clubRoad':'b4ab9d','clubHedge':'699452'}


def local(x,y,w,h):
    return rotate(box(x-w/2,y-h/2,x+w/2,y+h/2),37,CENTRE)


def hip(s,g,x,y,w,h,z,peak,trim=True):
    """A continuous return fascia and a four-sided hip or short central ridge."""
    t=math.radians(37)
    co,si=math.cos(t),math.sin(t)
    def vertex(u,v,a):
        i=x+u-CENTRE[0];j=y+v-CENTRE[1]
        return CENTRE[0]+co*i-si*j,CENTRE[1]+si*i+co*j,a
    corners=[vertex(w*i/2,h*j/2,z) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    inset=min(w,h)*.498
    tops=[vertex((w/2-inset)*i,(h/2-inset)*j,peak) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for i,a in enumerate(corners):
        j=(i+1)%4
        s.mesh(g,'Bay2 '+('clubPorcelain' if i in (0,1) else 'clubShadow'),
               [a,corners[j],tops[j],tops[i]],[(0,1,2,3)])
        if trim:s.rod(g,'Bay2 clubPorcelain',a,tops[i],.084,5)
    s.mesh(g,'Bay2 clubPorcelain',tops,[(0,1,2,3)])
    slab(s,g,'clubFlashing',local(x,y,w,h),z-.32,z-.14)
    slab(s,g,'clubPorcelain',local(x,y,w,h),z-.14,z)


def clubhouse(s,g,p,height):
    # The entrance portico is part of the mapped outline. Set the glazed wall
    # back to expose the roofed approach to the loop drive.
    canopy=local(1116.65,1560,14.35,16.3).intersection(p)
    wings=p.difference(canopy)
    slab(s,g,'clubBrick',wings,.28,10.42)
    for q in parts(wings):
        for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
            span=math.dist(a,b)
            if span<2.3:continue
            count=max(1,round(span/3.45))
            for z in (1.52,6.05):
                panel(s,g,'Bay2 clubLake',a,b,z+.24,z+3.41,.077,.038,.962)
                panel(s,g,'Bay2 clubPearl',a,b,z+3.42,z+3.84,.32)
                panel(s,g,'Bay2 clubShutter',a,b,z+3.13,z+3.4,.24)
            for i in range(1,count):
                d=.13/span
                panel(s,g,'Bay2 clubPearl',a,b,1.46,9.88,.31,i/count-d,i/count+d)
    slab(s,g,'clubPorcelain',wings,10.42,10.84)
    slab(s,g,'clubShadow',canopy,6.06,6.39)
    for i in (1111.2,1120.7):
        for j in (1554.6,1565.4):
            pad=local(i,j,.87,.87)
            slab(s,g,'clubPearl',pad,.33,6.15)
            slab(s,g,'clubShutter',pad.buffer(.16),5.52,5.97)
    hip(s,g,1116.1,1560.1,13.89,13.77,6.51,10.62)
    # Paired long wings, each with a separate upper hip over a clerestory.
    for y in (1530.6,1588.3):
        hip(s,g,1093.38,y,22.15,25.3,10.91,14.14)
        slab(s,g,'clubLake',local(1093.55,y,12.36,20.28),11.88,14.38)
        hip(s,g,1093.55,y,13.26,21.46,14.48,16.9)
    hip(s,g,1068.61,1559.35,18.56,18.99,10.98,15.38)
    hip(s,g,1093.11,1559.24,32.45,33.56,10.94,16.06)
    for x,y in [(1077.6,1544.36),(1109.4,1544.1),(1077.9,1575.69),(1108.96,1575.93)]:
        hip(s,g,x,y,7.64,7.33,11.12,13.84)
    slab(s,g,'clubLake',local(1093.11,1559.24,17.53,18.21),12.61,15.84)
    hip(s,g,1093.11,1559.24,18.43,19.11,15.92,height,False)


def landscape(s,d,plans):
    bounds=(990,1460,1200,1660)
    land=Grounds(s,d,plans,bounds)
    island=next(p for p in parts(box(*bounds).difference(land.ground['pond'])) if p.contains(plans['B0643']))
    # Reserve the full cart path augments and both deck heads.
    guard=union(land.ground['path'].buffer(2),rect(1058,1555,10,43,-4),
                rect(1043,1521,14,8,37),rect(1107,1624,10,18,-4))
    free=island.buffer(-.42).intersection(land.free).difference(guard)
    loop=Point(1132.5,1588.45).buffer(21.5,quad_segs=28)
    circle=Point(1132.5,1588.45).buffer(10.62,quad_segs=28)
    drive=loop.difference(circle).intersection(free)
    porch=union(local(1048.5,1559.1,22,25),local(1056,1563,9,39),
                local(1068,1542.8,23,12),local(1076,1534.6,14,14))
    patio=porch.intersection(free)
    walk=union(drive,patio)
    flat(s,LAND,'clubRoad',drive,1.245)
    flat(s,LAND,'stone',patio,1.265)
    flat(s,LAND,'ivory',walk.boundary.buffer(.23).intersection(walk),1.308)
    lawn=circle.intersection(free)
    flat(s,LAND,'turf',lawn,1.2)
    rim(s,LAND,lawn,1.22,'clubHedge',1.13,.68)
    flat(s,LAND,'garden',lawn.buffer(-1.45),1.32)
    # Preserve the two open southwest lawns visible on the island.
    woods=union(island.difference(island.buffer(-11.2)),oval(1076,1611,32,11,13),
                oval(1131,1532,15,26,26),oval(1143,1565,13,12),oval(1089,1511,18,9,15))
    beds=woods.intersection(free).difference(walk.buffer(1.8))
    flat(s,LAND,'sod',beds,1.18)
    land.grove(LAND,beds,136,1.21,643,2.08,3.4)
    land.grove(LAND,lawn.buffer(-2.8),3,1.32,808,1.68,2.31)
    return walk,dict(trees=land.planted,hardscape_m2=round(walk.area,2),
                     road_overlap_m2=round(walk.intersection(land.road).area,3))


def build(s,d,plans):
    for k,c in COLOURS.items():s.mat('Bay2 '+k,c,.13 if k=='clubLake' else .02,.63)
    evidence=data('houhai/metric-evidence.json.gz')['records']['B0643']['cnbh2020']
    h=evidence['median_m']
    p,q=plans['B0643'],plans['B3083']
    clubhouse(s,GROUP+'B0643',p,h)
    g=GROUP+'B3083'
    slab(s,g,'clubShadow',q,3.68,4)
    for part in parts(q.buffer(-.45)):
        for x,y in list(part.exterior.coords)[:-1]:
            s.rod(g,'Bay2 clubPearl',(x,y,.33),(x,y,3.7),.14,7)
    entries=[('B0643','沙河高尔夫球场会所',p,h,GROUP+'B0643'),
             ('B3083','沙河高尔夫球场会所 · 西南附属廊',q,4,g)]
    for k,name,area,top,group in entries:
        assert abs(max(max(b.p[1::3]) for b in s.groups[group].values())-top)<.01,k
    hard,stats=landscape(s,d,plans)
    stats.update(cnbh2020_median_m=h,sample_count=evidence['valid_px'])
    return entries,hard,stats

"""Exterior landscape at Shenzhen Bay Sports Center, in local east/north metres.

The south forecourt geometry is interpreted from World Imagery. East of the
venue the photo appears to show a changing site. Keep the mapped water edge,
use only the clear path alignments and leave the south-east building site open.
"""
import json
from shapely.geometry import box, Polygon
from atlas2_audit import ROOT, data
from atlas2_sites import slab, tree
from bay_blocks import Grounds, oval, rect, union
from talent_park import curve
from yuehai_streets import surface, flat

LAND='Landscape/Cocoon walk/'
BOUNDS=(-440,-39,251,256)


def ribbon(points,width):
    return curve(points,3.3).buffer(width*.5,quad_segs=3,cap_style='flat')


def south(s,land,free,roof):
    # The open space fans out to a palm court in front of the western halls.
    g=LAND+'South plaza'
    apron=Polygon([(-428,155),(-340,181),(-125,146),(-70,83),(-111,11),
                   (-188,26),(-270,53),(-353,95),(-429,132)])
    forest=Polygon([(-289,53),(-266,96),(-243,91),(-204,68),(-171,51),
                    (-139,46),(-134,30),(-169,29),(-246,47)])
    isles=union(forest,oval(-359,113,31,10,-15),oval(-312,85,26,9,-36),
                oval(-119,40,11,24,-9),oval(-232,88,10,6,-25),oval(-176,66,14,6,-18),
                oval(-72,61,9,6,17),oval(-319,111,8,6,8))
    # Preserve the crossing between the concourse and the pedestrian bridge.
    promenade=union(ribbon([(-430,138),(-352,135),(-275,109),(-191,88),(-123,75)],9.6),
                     ribbon([(-352,119),(-248,63),(-181,37),(-123,27)],5.7),
                     ribbon([(-297,36),(-282,88),(-268,107),(-234,102)],6.5),
                     ribbon([(-160,28),(-150,53),(-143,94)],7.8),
                     ribbon([(-247,63),(-225,75),(-182,97)],3.85))
    turf=isles.intersection(apron).intersection(free).difference(promenade.buffer(.44))
    pad=apron.union(promenade).intersection(free).difference(turf)
    flat(s,g,'patio',pad,1.16)
    flat(s,g,'stone',promenade.intersection(pad),1.215)
    for k in range(10):
        stripe=rect(-296+19*k,82,1.08,101,-16).intersection(pad).difference(promenade)
        flat(s,g,'concrete',stripe,1.205)
    flat(s,g,'curb',turf.buffer(.55).intersection(pad),1.26)
    flat(s,g,'sod',turf,1.24)
    flat(s,g,'garden',turf.buffer(-1.75,quad_segs=2),1.29)
    land.grove(g,turf,96,1.3,612,2.2,4.1)
    # Keep the accessible centre of the stepped entries clear.
    for x,y in [(-340,119),(-227,87),(-178,74),(-128,62)]:
        ledge=rect(x,y,13,5,-17).intersection(pad)
        if ledge.area<21:continue
        for j in range(3):
            q=ledge.buffer(-j*.53,join_style='mitre')
            slab(s,g,'stone' if j!=1 else 'tile',q,1.23+.19*j,1.42+.19*j)
    g=LAND+'Southern grove and stadium crescent'
    sector=Polygon([(-80,72),(2,106),(130,90),(157,67),(159,-24),(40,-16),(-89,-2)])
    zone=sector.intersection(free).difference(apron)
    # Radius varies around the seating bowl. Derive the crescent from the roof edge.
    walk=roof.buffer(12,quad_segs=5).difference(roof.buffer(6,quad_segs=5))
    walk=walk.intersection(zone)
    band=roof.buffer(17).intersection(zone)
    flat(s,g,'stone',band,1.17)
    flat(s,g,'patio',walk,1.24)
    flat(s,g,'curb',walk.boundary.buffer(.34).intersection(band),1.285)
    base=zone.difference(band)
    track=ribbon([(-58,55),(-29,30),(5,20),(38,21),(75,29),(128,58)],5.25).intersection(base)
    flat(s,g,'asphalt',track,1.19)
    flat(s,g,'curb',track.boundary.buffer(.18).intersection(base),1.25)
    green=base.difference(track.buffer(.53))
    flat(s,g,'turf',green,1.25)
    flat(s,g,'sod',green.buffer(-2.4,quad_segs=2),1.295)
    land.grove(g,green,142,1.3,719,2.05,3.98)
    trees=0
    inner=roof.buffer(5.8).difference(roof.buffer(.65)).intersection(band)
    for x in range(-55,129,11):
        spot=inner.intersection(box(x-.4,-10,x+.4,78))
        if spot.area<2.25:continue
        a,b=spot.representative_point().coords[0]
        bed=oval(a,b,2.8,2.23).intersection(inner)
        if bed.area<9:continue
        flat(s,g,'garden',bed,1.26)
        tree(s,g,a,b,1.27,2.1+(trees%3)*.29,trees)
        trees+=1
    land.planted+=trees
    return union(pad,turf,zone),union(green,turf),union(pad,band,track)


def east(s,land,free,pond):
    g=LAND+'East promenade'
    zone=Polygon([(133,97),(186,77),(230,72),(244,178),(240,230),
                  (219,251),(135,229)]).intersection(free)
    bank=pond.buffer(6.8,quad_segs=5).intersection(zone)
    lawns=zone.difference(bank)
    # The cross paths are in the base map. Green strips stop at their edges.
    flat(s,g,'garden',lawns,1.16)
    flat(s,g,'turf',lawns.buffer(-1.32,quad_segs=2),1.2)
    flat(s,g,'stone',bank,1.225)
    flat(s,g,'tile',pond.buffer(4.8).intersection(bank),1.255)
    curb=pond.buffer(1.08).intersection(bank)
    slab(s,g,'edge',curb,.55,1.385)
    belt=lawns.intersection(union(ribbon([(214,84),(226,127),(230,191),(227,243)],13),
                                  oval(205,93,16,6,-12),oval(207,225,11,7,7)))
    flat(s,g,'sod',belt,1.24)
    land.grove(g,belt,63,1.26,818,1.65,3.25)
    # Shallow-water bands stay completely inside the existing lake. The water
    # plane remains at its original z=.60 outside these edge reflections.
    g=LAND+'East pool edge'
    wash=pond.difference(pond.buffer(-2.6,join_style='mitre'))
    flat(s,g,'clear',wash,.675)
    for dist in (1.1,2.8):
        flat(s,g,'wave',pond.buffer(-dist).boundary.buffer(.079,quad_segs=2),.72)
    return zone,lawns,bank


def build(s,base,d,plans,rows,replace,skip):
    land=Grounds(s,d,plans,BOUNDS)
    st=data('houhai/street-life.json.gz')
    paving=union(land.ground['path'],surface(st,'paving',BOUNDS),
                 surface(st,'cycle',BOUNDS),surface(d,'plaza',BOUNDS))
    roof=Polygon(json.loads((ROOT/'data/osm/sports-roof.json').read_text(encoding='utf8'))['outer'])
    west=Polygon([(-497,173),(-491,258),(-370,260),(-342,147),(-394,126)])
    field=box(-351,275,145,534)
    pond=land.ground['pond']
    avoid=union(west,field,roof)
    free=land.free.difference(union(avoid.buffer(.67),paving.buffer(.12)))
    a,g1,p1=south(s,land,free,roof)
    b,g2,p2=east(s,land,free.difference(a),pond)
    work=union(a,b)
    audits=dict(road_m2=land.road,paving_m2=paving,protected_m2=avoid,
                buildings_m2=land.exclusion,water_intrusion_m2=pond)
    checks={k:round(work.intersection(v).area,3) for k,v in audits.items()}
    assert not any(checks.values()),checks
    return dict(trees=land.planted,planted_m2=round(union(g1,g2).area,1),
                promenade_m2=round(union(p1,p2).area,1),lake_m2=round(pond.area,1),**checks)

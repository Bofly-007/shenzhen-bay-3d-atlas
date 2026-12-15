"""Cart paths and two island crossings at Shahe. Coordinates in local metres.

Preserve the mapped footway network and reuse its junctions. Cart width,
deck construction and transitions are interpreted from the local aerials.
"""
import math
import numpy as np
import shapely as sp
from shapely.geometry import LineString as Line, Point, box
from atlas2_sites import parts, slab
from replace_mapped_parts import _array
from talent_park import curve
from yuehai_streets import flat, surface

GROUP='Landscape/Shahe course/'
PALETTE={'cartSand':'c7bea4','cartBorder':'a39f8b','cartPlank':'ad9473',
         'cartRail':'796d57','cartStone':'ada691','cartJoint':'847058'}
# Endpoints lie beyond the recorded high-water edge. Both structures share
# the 1.48 m landings, with a slight rise toward their midspan.
BRIDGES=[('North crossing',(1107.6,1625.0),(1109.6,1654.6)),
         ('Southwest crossing',(1015.7,1501.3),(1042.7,1519.6))]


def mapped(s,base,replace,site):
    doc,blob=base
    mesh=next(m for m in doc['meshes'] if m['name']=='Streets/Footways')
    p=next(q for q in mesh['primitives'] if doc['materials'][q['material']]['name']=='Park footpaths')
    ai=p['indices']
    xyz=_array(doc,blob,p['attributes']['POSITION'])
    ix=_array(doc,blob,ai).reshape(-1,3)
    xy=xyz[ix][:,:,[0,2]]*[1,-1]
    faces=sp.polygons(xy)
    cut=sp.intersects(site,faces)
    assert cut.any() and np.ptp(xyz[ix[cut],1])<.001 and ai not in replace
    replace[ai]=ix[~cut].tobytes()
    patch=sp.union_all(faces[cut])
    inside=patch.intersection(site)
    outer=patch.difference(site)
    assert abs(inside.area+outer.area-patch.area)<.001
    if not outer.is_empty:
        key='Bay2 cartOriginal'
        s.materials[key]=dict(doc['materials'][p['material']],name=key)
        flat(s,GROUP+'Boundary','cartOriginal',outer,float(xyz[ix[cut][0,0],1]))
    return inside


def crossing(s,name,a,b):
    g=GROUP+name
    vector=np.subtract(b,a)
    length=np.linalg.norm(vector)
    ortho=np.array([-vector[1],vector[0]])/length
    half=2.1
    def pt(t,v,z=0):
        x,y=a+t*vector+ortho*v
        return x,y,1.48+.48*math.sin(t*math.pi)**2+z
    def beam(mat,p,q,r):
        s.rod(g,'Bay2 '+mat,p,q,r,6)
    def strip(mat,i,j,u,v,z,h):
        s.mesh(g,'Bay2 '+mat,[pt(i,u,z),pt(j,u,z),pt(j,v,h),pt(i,v,h)],[(0,1,2,3)])
    for i,j in zip(np.arange(16)/16,np.arange(1,17)/16):
        strip('cartPlank',i,j,-half,half,0,0)
        strip('cartStone',i,j,half,-half,-.32,-.32)
        for side in (-half,half):
            strip('cartStone',i,j,side,side,-.32,0)
            for height in (.52,1.02):
                beam('cartRail',pt(i,side,height),pt(j,side,height),.061)
        if i:beam('cartJoint',pt(i,-half),pt(i,half),.021)
    for t in np.linspace(0,1,17):
        for side in (-half,half):
            beam('cartRail',pt(t,side),pt(t,side,1.04),.073)
    for t in (.23,.5,.77):
        for side in (-1.42,1.42):
            p=pt(t,side,-.29)
            beam('cartStone',(*p[:2],.17),p,.26)
        beam('cartStone',pt(t,-1.92,-.39),pt(t,1.92,-.39),.18)
    return Line([a,b]).buffer(half,cap_style='flat')


def build(s,base,d,plans,rows,replace,skip,site):
    for key,col in PALETTE.items():s.mat('Bay2 '+key,col,.025,.81)
    bounds=site.buffer(3).bounds
    road=sp.union_all([surface(d,k,bounds) for k in ('road','viaduct')])
    water=surface(d,'pond',bounds)
    walls=sp.union_all([p for p in plans.values() if p.intersects(site)])
    foot=mapped(s,base,replace,site)
    decks=sp.union_all([crossing(s,*r) for r in BRIDGES])
    # The small pond at the dogleg cuts across the old two-metre-wide trace.
    # The aerial shows the cart path running around its west side, on land.
    turn=box(879,1418,905,1468)
    alignment=curve([(902.2,1416.2),(895,1426),(889.6,1433),(886,1443),
                     (886.4,1449),(892,1456),(895.8,1465),(896.3,1470)],1.25)
    footwork=foot.difference(turn).union(alignment.buffer(1.02,quad_segs=4))
    # Replace the discontinuous bridge trace with an uninterrupted approach on
    # both ends. Follow the original path to the west of the clubhouse walls.
    links=[[(1011.7,1498.1),(1015.7,1501.3),(1042.7,1519.6),(1058,1532)],
           [(1107.2,1618.4),(1107.6,1625),(1109.6,1654.6),(1108.9,1663)],
           [(1058,1532),(1055,1541),(1058.4,1551),(1061.5,1565),(1057.9,1579)]]
    additions=[curve(q,1.75).buffer(1.04,quad_segs=4) for q in links]
    for _,a,b in BRIDGES:
        additions.extend([Point(a).buffer(1.73),Point(b).buffer(1.73)])
    # A modest dilation followed by closing rounds corners and branch mouths.
    wide=sp.union_all([footwork,*additions]).buffer(3.67,quad_segs=5).buffer(-2.94,quad_segs=5)
    available=site.difference(sp.union_all([road.buffer(.1),walls.buffer(.28),water.buffer(.16)]))
    paths=wide.simplify(.065).intersection(available)
    paths=sp.union_all([p for p in parts(paths) if p.area>6])
    routes=paths.union(decks)
    inner=routes.buffer(-.21,quad_segs=3)
    flat(s,GROUP+'Cart paths','cartBorder',paths.difference(decks),1.43)
    flat(s,GROUP+'Cart paths','cartSand',inner.difference(decks),1.48)
    stats=dict(mapped_m2=round(foot.area,2),cart_m2=round(paths.difference(decks).area,2),
               bridges_m=[round(math.dist(a,b),2) for _,a,b in BRIDGES],
               road_m2=round(routes.intersection(road).area,3),
               building_m2=round(routes.intersection(walls).area,3),
               outside_m2=round(routes.difference(site).area,3),
               off_deck_water_m2=round(paths.intersection(water).area,3))
    assert stats['road_m2']==stats['building_m2']==stats['outside_m2']==stats['off_deck_water_m2']==0,stats
    return routes,stats

"""The northern arm of the park lake, around Double Curved Bridge."""
from shapely.geometry import box,Point,LineString
import shapely as sp
import random,math
from atlas2_sites import tree
from yuehai_streets import flat,surface
from bay_blocks import union,oval,Grounds
from replace_mapped_parts import _array
from talent_park import curve
from atlas2_audit import data

GROUP='Landscape/Northern inlet/'
BOUNDS=(-324,-478,260,-52)


def extend_water(s,base,d,replace):
    # The old lake mesh was split along a straight line through the bridge.
    # Replace only the inlet side. Keep the outer fragments and all shorelines.
    region=box(-185,-346,227,-83)
    lake=[]
    for mesh in base[0]['meshes']:
        if mesh['name'] not in ['Water/Lakes and canals','Water/Lakes and canals/Preserved banks']:continue
        for p in mesh['primitives']:
            material=base[0]['materials'][p['material']]
            if material['name'] not in ['Lake water','Bay2 old water']:continue
            v=_array(*base,p['attributes']['POSITION'])
            ix=_array(*base,p['indices']).reshape(-1,3)
            polys=sp.polygons(v[ix][:,:,[0,2]]*[1,-1])
            mask=sp.intersects(region,polys)
            if not mask.any():continue
            replace[p['indices']]=ix[~mask].tobytes()
            shape=sp.union_all(polys[mask])
            inside=shape.intersection(region)
            remaining=shape.difference(region)
            assert abs(shape.area-remaining.area-inside.area)<.01
            lake.append(inside)
            s.materials['Bay2 inletRemainder']=dict(material,name='Bay2 inletRemainder')
            flat(s,'Water/North inlet/Outer fragments','inletRemainder',remaining,.6)
    water=sp.union_all(lake)
    assert water.area>11000
    g='Water/North inlet/Surface'
    flat(s,g,'lake',water,.60)
    shore=surface(d,'pond',BOUNDS).boundary.buffer(2.45,quad_segs=3).intersection(water)
    flat(s,g,'reeds',shore,.646)
    flat(s,g,'shallows',shore.buffer(4.6,quad_segs=3).intersection(water),.624)
    rng=random.Random(464)
    safe=water.buffer(-7.6)
    for i in range(330):
        x,y=rng.uniform(-110,218),rng.uniform(-313,-92)
        if not sp.contains_xy(safe,x,y):continue
        w=rng.uniform(.84,2.63)
        s.mesh(g,'Bay2 wave',[(x-w,y,.67),(x,y-.107,.67),(x+w,y+.21,.67),(x,y+.073,.67)],[(0,1,2,3)])
    return round(water.area,2)


def build(s,base,d,plans,rows,replace,skip):
    area=extend_water(s,base,d,replace)
    land=Grounds(s,d,plans,BOUNDS)
    # Match planted margins and the meadow to the aerial, leaving existing
    # park paths, blue running lanes and bridge approaches unobstructed.
    protected=[]
    crowns=[]
    for mesh in base[0]['meshes']:
        if not mesh['name'].startswith('Landscape/Talent lakeside/'):continue
        for p in mesh['primitives']:
            v=_array(*base,p['attributes']['POSITION'])
            ix=_array(*base,p['indices']).reshape(-1,3)
            if mesh['name'].endswith('/Groves'):
                if base[0]['materials'][p['material']]['name']=='Bay2 twig':
                    crowns.extend((x,-z) for x,y,z in v if x>-325 and z<478 and y<2.5)
                continue
            tri=v[ix][:,:,[0,2]]*[1,-1]
            tri=tri[(tri[:,:,0].max(1)>-325)&(tri[:,:,1].max(1)>-478)]
            if len(tri):protected.append(sp.union_all(sp.polygons(tri)))
    paths=land.ground['path']
    water=land.ground['pond']
    fixed=union(*protected,box(-156,-344,-69,-289),land.road.buffer(2),
                land.ground['sea'].buffer(4),water.buffer(.65))
    zone=box(-315,-455,180,-68).intersection(land.green).difference(fixed.buffer(.65))
    rim=water.buffer(8.7,quad_segs=4).intersection(zone)
    grove=union(surface(d,'wood',BOUNDS),oval(92,-318,78,57,-24),
                oval(104,-406,51,60,-19),oval(18,-274,72,35,7),
                oval(10,-84,149,12,-4),oval(-306,-166,9,78,-6),
                oval(-265,-246,69,10,-7),oval(-76,-175,30,8,52))
    g=GROUP+'Meadows'
    lawns=union(oval(-242,-165,59,49),oval(-194,-82,62,30),
                oval(13,-207,26,30),oval(-149,-120,21,33)).intersection(zone)
    flat(s,g,'lawn',lawns,1.21)
    forest=grove.intersection(zone).difference(lawns.buffer(1.5))
    flat(s,g,'hedge',forest,1.25)
    flat(s,g,'sod',forest.buffer(-2.62),1.29)
    flat(s,g,'turf',rim,1.31)
    walkway=water.buffer(4.42).difference(water.buffer(2.08)).intersection(zone)
    flat(s,g,'gravel',walkway,1.38)
    flat(s,g,'stone',walkway.buffer(-.36),1.405)
    # A second curving path and the tree-lined, roughly oval western lawn.
    ring=oval(-241,-166,59,48,-15)
    terrace=ring.buffer(1.7).difference(ring.buffer(-1.7)).intersection(zone)
    flat(s,g,'stone',terrace,1.36)
    edge=union(terrace,walkway,paths).buffer(1.7)
    old=sp.MultiPoint(crowns).buffer(2.46,quad_segs=2) if crowns else sp.Polygon()
    planting=union(forest,rim,terrace.buffer(5.9).difference(lawns)).intersection(zone)
    safe=planting.difference(edge).difference(old).difference(water.buffer(2.3))
    land.grove(GROUP+'Canopy',safe,1260,1.35,684,2.45,4.57)
    count=0
    for j in range(70):
        p=ring.exterior.interpolate(j/70,normalized=True)
        q=Point(-241+(p.x+241)*1.068,-166+(p.y+166)*1.068)
        if not zone.contains(q) or edge.contains(q) or old.contains(q):continue
        tree(s,g,q.x,q.y,1.37,2.57+.45*math.cos(j),j)
        count+=1
    ground=union(planting,lawns,terrace,walkway)
    overlap=round(ground.intersection(union(land.road,water,paths)).area,3)
    assert overlap==0
    return dict(inlet_m2=area,trees=land.planted+count,planted_m2=round(planting.area),
                ground_conflict_m2=overlap,open_lawn_m2=round(lawns.area))

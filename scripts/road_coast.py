"""Binhai waterfront routes, park access and Talent Park outlet.

Based on the registered World Imagery 3_2, 4_2, 1_3 views and OFM paths.
Do not alter shared materials or motorway forms.
"""
import math
from copy import deepcopy
import numpy as np
import shapely as sp
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import substring
from atlas2_audit import ROOT,MODEL
from scene import Scene
from build_directory_atlas import combine,read_glb,write_glb
from city_detail import indexed
from replace_mapped_parts import _array
from talent_park import curve
from talent_circuit import ALIGNMENTS
from yuehai_streets import flat
from atlas2_sites import slab

WORK=ROOT/'dist/roads/coast'
WOOD='Landscape/Bay neighbourhoods/Coastal woods'
OUTLET='Landscape/Talent lakeside/Outlet bridge'
G='Landscape/Coastal connections/'
ROADS=('Road surface','Bay2 Portal road','Bay2 Binhai edge patch 1933','Binhai through','Binhai asphalt','Binhai slip')
ZONE=box(709,202,1715,430)
SHORE=box(-673,-998,-586,-903)
BRANCH=box(745,416,810,434)

def faces(doc,b,p,zone):
    x,y,X,Y=zone.bounds
    v=_array(doc,b,p['attributes']['POSITION'])
    ix=_array(doc,b,p['indices']).reshape(-1,3)
    t=v[ix][:,:,[0,2]]*[1,-1]
    keep=(t[:,:,0].max(1)>x)&(t[:,:,0].min(1)<X)&(t[:,:,1].max(1)>y)&(t[:,:,1].min(1)<Y)
    return v,ix,keep,sp.polygons(t[keep])

def ground(doc,b,zone,materials):
    by={}
    for n,m,p in indexed((doc,b)):
        if m not in materials:continue
        v,ix,mask,q=faces(doc,b,p,zone)
        if m=='Atlas trunks':
            xy=v[ix[mask]].mean(1)[:,[0,2]]*[1,-1]
            if len(xy):by.setdefault(m,[]).extend(sp.points(xy))
            continue
        if len(q):by.setdefault(m,[]).extend(q[sp.area(q)>1e-6])
    return {m:sp.union_all(by.get(m,[])).intersection(zone) for m in materials}

def plate(s,name,mat,poly,z):
    if poly.is_empty:return
    # Quantise only the new standalone shapes before triangulation.
    q=sp.set_precision(poly,.001)
    flat(s,G+name,mat,q,z)

def recut(doc,b,s,replace,n,m,p,cut,label):
    v,ix,sel,tri=faces(doc,b,p,cut)
    if not len(tri):return
    hit=sp.intersects(cut,tri)
    if not hit.any():return
    remove=np.flatnonzero(sel)[hit]
    heights=v[ix[remove],1]
    assert np.ptp(heights)<1e-6
    keep=np.ones(len(ix),bool)
    keep[remove]=False
    replace[p['indices']]=ix[keep].tobytes()
    q=sp.union_all(tri[hit]).difference(cut)
    if q.area>1e-5:
        name='coast '+label
        s.materials['Bay2 '+name]=dict(deepcopy(doc['materials'][p['material']]),name='Bay2 '+name)
        plate(s,'Path shoulders',name,q,float(heights.max()))


def outlet(doc,b,s,stats):
    survey=ground(doc,b,SHORE,['Bay2 lake','Lake water','Bay2 old water','Bay2 pathStone','Bay2 pathSand','Bay2 track','Bay2 curb'])
    water=sp.union_all([survey[k] for k in ('Bay2 lake','Lake water','Bay2 old water')])
    track=survey['Bay2 track']
    bank=survey['Bay2 pathStone'].union(survey['Bay2 pathSand'])
    # OFM 1196.3 and World Imagery both show a diagonal crossing. Keep the
    # continuous blue running surface. Fit a pedestrian strip on the west
    # side, following the same curved axis and grade.
    axis=curve(ALIGNMENTS[1],3.1)
    axis=axis.intersection(box(-641,-977,-602,-927))
    if axis.coords[0][1]<axis.coords[-1][1]:axis=axis.reverse()
    start=axis.project(Point(-638,-932))
    end=axis.project(Point(-605,-973.5))
    axis=substring(axis,start,end)
    west=axis.offset_curve(-4.13,quad_segs=4)
    # Trace the landings to the existing shoulder paths. The east path
    # rounds the bank to join the same northern approach.
    approach=curve([(-650.8,-931.8),(-647,-936.6),(-644,-941.0),(-641,-941.7),
                    (-636,-942.4),west.interpolate(12).coords[0]],1.)
    south=curve([west.interpolate(west.length-9).coords[0],(-613.7,-970.2),
                 (-614,-971.5),(-616.0,-972.0),(-620.2,-973.8),(-622,-975.6)],.72)
    other=curve([(-630,-925),(-632,-927.6),(-636,-929.8),(-639,-931.2)],1.)
    ramp=sp.union_all([approach.buffer(1.76),south.buffer(1.93),other.buffer(1.64)])
    foot=substring(west,12,west.length-9).buffer(1.7)
    blue=survey['Bay2 curb'].intersection(axis.buffer(3.1))
    deck=sp.union_all([axis.buffer(2.80,cap_style='flat'),foot.buffer(.34),ramp]).buffer(.13).buffer(-.13).simplify(.033)
    # Keep the blue lane above a common reinforced deck, the two outer
    # rails sit outside both lanes. Approach paving meets the existing
    # 1.49 m paths, rising gradually to 1.70 m over 5.5 m.
    g=G+'Outlet span'
    slab(s,g,'coast beam',deck,.94,1.45)
    union=sp.union_all([foot.buffer(.10),ramp]).difference(blue.buffer(-.08))
    def top(x,y):
        return 1.497+.203*min(1.,Point(x,y).distance(bank)/5.5)
    for t in sp.get_parts(sp.constrained_delaunay_triangles(sp.set_precision(union,.002))):
        pts=[(x,y,top(x,y))for x,y in list(sp.orient_polygons(t).exterior.coords)[:3]]
        s.mesh(g,'Bay2 coast stone',pts,[(0,1,2)])
    rail=deck.exterior.intersection(water.buffer(.48)).difference(bank.buffer(.16)).simplify(.06)
    for line in sp.get_parts(rail):
        if line.geom_type!='LineString' or line.length<.6:continue
        for dh,r in ((.14,.052),(.61,.044),(1.08,.068)):
            for a,b1 in zip(line.coords,line.coords[1:]):
                if math.dist(a,b1)>.01:
                    s.rod(g,'Bay2 coast rail',(*a,1.68+dh),(*b1,1.68+dh),r,6)
        for dist in np.linspace(0,line.length,math.ceil(line.length/2.25)+1):
            pt=line.interpolate(dist).coords[0]
            s.rod(g,'Bay2 coast rail',(*pt,1.41),(*pt,2.77),.064,6)
    for dist in np.arange(9.,axis.length-3,12.):
        for side in (-3.8,1.26):
            pt=axis.offset_curve(side).interpolate(dist).coords[0]
            if water.contains(Point(pt)):
                s.rod(g,'Bay2 coast beam',(*pt,.19),(*pt,1.04),.32,9)
    stats['outlet']=dict(source='World Imagery 1_3, OFM 1196.3 (3284162540)',axisM=round(axis.length,2),
                         trackUncoveredM2=round(track.intersection(water).difference(deck).area,3),
                         landingOverlapM2=round(ramp.intersection(bank).area,2),
                         note='保留沿湖蓝色跑道的跨水斜向，西侧步行带、结构、护栏与两端收口估绘。')
    assert stats['outlet']['trackUncoveredM2']<.05,stats['outlet']
    assert all(line.intersection(bank).area>.1 for line in (approach.buffer(1.76),south.buffer(1.93)))
    assert deck.intersection(track).area>30


def park(s,grounding,road,stats):
    walk=grounding['Walk paving']
    cycle=grounding['Cycle carpet']
    trunks=grounding['Atlas trunks']
    # Resolve the park entrance spur and 19 m missing surface in the
    # continuous OFM bikeway. Keep the east curb clear of motor traffic.
    # This is a single park entrance in the photograph. Keep the mapped
    # north/south walkway and the existing bike approach. No parallel arc.
    branch=curve([(735,404.9),(738.3,401.1),(741.2,399.25),
                  (745.4,398.66),(750.85,398.46)],1.05).buffer(1.64)
    assert grounding['Walk paving'].contains(Point(750.85,398.46))
    assert branch.intersects(cycle)
    gap=LineString([(1123.45,349.72),(1146.7,345.58)]).buffer(1.645,cap_style='flat')
    link=curve([(948.1,353.3),(949.5,356.4),(954.7,359.8),(964,362.7)],1.).buffer(1.64)
    extra=sp.union_all([gap,branch,link]).difference(road.buffer(.68))
    extra=extra.difference(cycle.difference(BRANCH))
    assert extra.intersection(road).area<.001
    assert extra.intersection(trunks).area<.001
    plate(s,'Cycling','coast bike',extra,1.57)
    # The adjacent mapped open loop is a small park car park. Surface and
    # stripe its rows as in the image, leaving the observed trees on islands.
    g='Park entry'
    lane=Polygon([(1303,328),(1318,332),(1487,324),(1514,317.4),
                  (1515,309.5),(1500,304.2),(1313.5,313.5)])
    park=lane.buffer(1.85)
    inside=park.difference(road.buffer(.012))
    # Clip the paved bays to the road edge and keep a planter around trees.
    protect=trunks.buffer(1.13,quad_segs=5)
    paving=inside.difference(protect)
    plate(s,g,'coast parking',paving,1.042)
    stripe=[]
    for x in np.arange(1321.,1497.,2.73):
        y=313.5-(x-1313.5)*.0501
        for lo,hi in ((2.42,7.27),(-6.,-2.46)):
            seg=LineString([(x+lo*.05,y+lo),(x+hi*.05,y+hi)]).buffer(.066,cap_style='flat')
            if seg.distance(protect)>.20:stripe.append(seg)
    south=Polygon([(1316.8,311.19),(1499.4,302.06),(1498.9,297.63),(1316.8,306.21)])
    south=south.difference(road.buffer(.018)).difference(cycle.buffer(.39)).difference(protect)
    plate(s,g,'coast parking',south,1.042)
    stripe=sp.union_all(stripe).intersection(paving.union(south))
    plate(s,g,'coast stripe',stripe,1.084)
    # Place the small raised curb only along the protected plantation
    # pockets. No raised wall across the drive aisle or roundabout.
    curb=protect.buffer(.16).difference(protect).intersection(inside.union(south))
    plate(s,g,'coast border',curb,1.098)
    stats['parking']=dict(source='World Imagery 3_2, OFM 1516.1 (5354126700)',
                          note='停车区、植树孔及车位线按航片估绘，车位数量未核实。')
    # Shore terrace sits above the ochre steps. Connect the broken west
    # branch to it at the same level, staying outside the mapped basin.
    bay=grounding['Bay water']
    path=curve([(1183,291.7),(1191.4,291),(1201.9,288.6),(1214,287.8)],1.4).buffer(2.1)
    ledge=Polygon([(1205,290.8),(1214.1,290.4),(1233,285.5),(1252.5,285),
                   (1264,285.7),(1268.1,282),(1268.2,265.7),(1250,266.1),
                   (1232,267.4),(1210.6,271.6),(1201.2,275.7)])
    ledge=ledge.difference(bay.buffer(.16)).difference(trunks.buffer(1.98)).difference(cycle.buffer(.07))
    plate(s,'Tide steps','coast stone',ledge,1.509)
    plate(s,'Tide steps','coast foot',path.difference(walk).difference(protect),1.54)
    guide=LineString([(1206.3,277.7),(1220.6,274.6),(1231.9,272.4),(1248.6,271.5),(1267.8,271.4)])
    for i in range(5):
        p=guide.offset_curve(-i*.91).buffer(.35,cap_style='flat').intersection(ledge)
        plate(s,'Tide steps','coast border',p,1.514+i*.002)
    stats['bikeway']=dict(source='World Imagery 3_2, 4_2 and OFM 1509.1, 1509.6, 1518.1',
                          note='交叉口支路向南转回园路，沿岸骑行道使用同一层原铺面。西侧平台和入口按航片估绘。')


def apply(doc,b):
    WORK.mkdir(parents=True,exist_ok=True)
    s=Scene()
    replace={}
    stats={}
    for k,c in [('beam','918e81'),('stone','d9d2bf'),('rail','899493'),('border','bdb4a4'),
                ('parking','9ea29c'),('stripe','ece7d1')]:
        s.mat('Bay2 coast '+k,c,.06,.73)
    values=ground(doc,b,ZONE,[*ROADS,'Bay water','Walk paving','Cycle carpet','Atlas trunks'])
    road=sp.union_all([values[k] for k in ROADS])
    old=values['Cycle carpet']
    walk=values['Walk paving']
    stats['beforeM2']=dict(bikeOnRoad=round(old.intersection(road).area,3),
                            walkOnRoad=round(walk.intersection(road).area,3))
    shoulder=box(1490,298,1511,312).intersection(road.buffer(.13))
    for n,m,p in indexed((doc,b)):
        if n==WOOD and m in ('Bay2 track','Bay2 curb'):
            # The blue shortcut was a duplicate paint pass bounded by a
            # rectangular work tile. The full original lane remains below.
            replace[p['indices']]=b''
        if m in ('Walk paving','Cycle carpet'):
            name='Bay2 coast '+('bike' if m=='Cycle carpet' else 'foot')
            s.materials[name]=dict(deepcopy(doc['materials'][p['material']]),name=name)
        if m in ('Urban paving cycle','Cycle carpet'):
            recut(doc,b,s,replace,n,m,p,BRANCH,m)
        if m in ('Walk paving','Park footpaths'):
            recut(doc,b,s,replace,n,m,p,shoulder,m)
    park(s,values,road,stats)
    outlet(doc,b,s,stats)
    f=WORK/'coast.glb'
    stats['mesh']=s.save(f)
    out,data=combine((doc,b),read_glb(f),replace,replace_paths={OUTLET})
    stats['afterM2']=verify(out,data)
    out['extras']['roadCoast']=stats
    print(stats,flush=True)
    return out,data


def verify(doc,b):
    vals=ground(doc,b,ZONE,[*ROADS,'Cycle carpet','Walk paving','Bay2 coast Walk paving','Bay2 coast Cycle carpet',
                             'Bay2 coast foot','Bay2 coast bike'])
    road=sp.union_all([vals[k] for k in ROADS])
    bike=sp.union_all([vals[k] for k in ('Cycle carpet','Bay2 coast bike','Bay2 coast Cycle carpet')])
    walk=sp.union_all([vals[k] for k in ('Walk paving','Bay2 coast Walk paving','Bay2 coast foot')])
    bikeOnRoad=bike.intersection(road).area
    walkOnRoad=walk.intersection(road).area
    assert bikeOnRoad<.01 and walkOnRoad<.01,(bikeOnRoad,walkOnRoad)
    return dict(bikeOnRoad=round(bikeOnRoad,4),walkOnRoad=round(walkOnRoad,4))


if __name__=='__main__':
    doc,b=read_glb(ROOT/'dist/tri/edition'/MODEL)
    out,data=apply(doc,bytearray(b))
    write_glb(WORK/MODEL,out,data)

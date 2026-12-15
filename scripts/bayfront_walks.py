"""Bayside park east of the expressway. Paths and shorelines follow the
registered map. Terrace arcs, planting and lookout use World Imagery as a
plan reference. Heights, offsets and species are illustrative.
"""
import math
import random
import numpy as np
import shapely as sp
from shapely.geometry import Polygon, LineString, Point, box
from atlas2_sites import slab, tree
from bay_blocks import Grounds, oval, union
from talent_park import curve, rod
from yuehai_streets import flat, surface
from replace_mapped_parts import _array

GROUP='Landscape/Bayfront walks/'
BOUNDS=(65,-1220,490,-100)
MEDIAN=[(83,-1050),(102,-950),(132,-800),(152,-700),(171,-600),(191,-500),
        (206,-400),(219,-300),(231,-200),(241,-100)]
EAST=Polygon([(72,-1220),*MEDIAN,(490,-100),(490,-1220)])


def mapped_routes(base):
    doc,blob=base
    layers=[]
    for m in doc['meshes']:
        if not m['name'].startswith(('Landscape/Waterfront trails/','Landscape/Sea wall coping',
                                     'Streets/Street and parcel paving')):continue
        for prim in m['primitives']:
            v=_array(doc,blob,prim['attributes']['POSITION'])
            f=_array(doc,blob,prim['indices']).reshape(-1,3)
            t=v[f][:,:,[0,2]]*[1,-1]
            use=(t[:,:,0].max(1)>65)&(t[:,:,0].min(1)<490)&(t[:,:,1].max(1)>-1220)&(t[:,:,1].min(1)<-100)
            if use.any():layers.append(sp.union_all(sp.polygons(t[use])))
    return sp.union_all(layers).intersection(EAST)


def clear_lawns(base,replace,mask):
    # Retain complete unmodified stems and crowns. The regional mesh has
    # separate batches for each leaf colour. Its crown's first index is the
    # vertex vertically over the stem centre.
    doc,blob=base
    removed=stems=regional=0
    kept=[]
    for m in doc['meshes']:
        old=m['name']=='Landscape/Schematic tree canopy'
        current=m['name']=='Landscape/Regional woodland/大沙河两岸'
        street=m['name']=='Landscape/Street canopy'
        if not(old or current or street):continue
        for prim in m['primitives']:
            ai=prim['indices']
            v=_array(doc,blob,prim['attributes']['POSITION'])
            material=doc['materials'][prim['material']]['name']
            if street and material!='Urban bark':continue
            stem=material=='Bay2 twig'
            step=25 if old else 8 if street else 6 if stem else 20
            faces=_array(doc,blob,ai).reshape(-1,step,3)
            if ai in replace:faces=np.frombuffer(replace[ai],dtype=faces.dtype).reshape(-1,step,3)
            if current and not stem:
                xy=v[faces[:,0,0]][:,[0,2]]
            else:
                xy=v[faces].astype(float).mean(axis=(1,2))[:,[0,2]]
            x,y=xy[:,0],-xy[:,1]
            clipped=sp.contains_xy(mask,x,y)
            if clipped.any():
                assert not street
                replace[ai]=faces[~clipped].tobytes()
                n=int(clipped.sum())
                if stem:stems+=n
                else:
                    removed+=n
                    if current:regional+=n
            if not stem:
                kept.extend(zip(x[~clipped],y[~clipped]))
    assert stems==regional
    return removed,sp.STRtree([Point(x,y) for x,y in kept if 65<x<490 and -1230<y<-90])


def terraces(s,fan):
    # Clip each crosswalk to the mapped spokes, keeping the existing radial paths.
    g=GROUP+'Fan lawn'
    flat(s,g,'bayMeadow',fan,1.21)
    upper=LineString([(288,-438.1),(320.1,-394.3),(359.8,-365.4)])
    lower=LineString([(288.5,-447.6),(307.6,-488.5),(325.1,-511),(345.4,-527.1)])
    ribbons=[]
    for i,t in enumerate([.127,.232,.341,.468,.591,.716,.847]):
        north=upper.interpolate(t,normalized=True)
        south=lower.interpolate(t,normalized=True)
        x=(north.x+south.x)/2+4.1+16*t
        arch=curve([(north.x-.8,north.y+1.7),(x,-443.5-2*t),(south.x-1.1,south.y-1.4)],.94)
        walk=arch.buffer(.87 if i%3 else 1.11,cap_style='flat').intersection(fan)
        assert len(sp.get_parts(walk.boundary.intersection(fan.boundary)))>=2
        ribbons.append(walk)
    arc=sp.union_all(ribbons)
    flat(s,g,'seam',arc,1.39)
    flat(s,g,'granite',arc.buffer(-.22,quad_segs=2),1.44)
    flat(s,g,'turf',fan.difference(arc.buffer(.84)).buffer(-.32),1.24)
    return arc


def lookout(s):
    # The original park footpath is 2 m across and runs at water level.
    # Follow its centre through the inlet and widen at the mapped turnout.
    g=GROUP+'Estuary footbridge'
    path=curve([(250.8,-795.4),(240,-752.3),(238.3,-726.3),(240.5,-692.1),
                (243.9,-676.1),(253.3,-645.2),(261,-627.6),(267.6,-615.9),(283.3,-595.2)],1.82)
    bay=Polygon([(238,-706),(247.2,-707.5),(248.3,-698.1),(250.5,-698.7),
                 (252.7,-684.9),(250.5,-684.9),(252.1,-673.9),(242,-672.6)])
    deck=path.buffer(3.88,cap_style='flat',quad_segs=3).union(bay)
    slab(s,g,'upright',deck,1.18,1.74)
    flat(s,g,'decking',deck,1.77)
    flat(s,g,'slat',path.buffer(1.83,cap_style='flat'),1.8)
    ends=Point(path.coords[0]).buffer(4.8).union(Point(path.coords[-1]).buffer(4.8))
    rail=deck.buffer(-.23).boundary.difference(ends)
    for edge in sp.get_parts(rail):
        for a,b in zip(edge.coords,edge.coords[1:]):
            for h in (2.32,2.91):rod(s,g,'ivory',(*a,h),(*b,h),.071)
        n=math.ceil(edge.length/2.52)
        for j in range(n+1):
            p=edge.interpolate(j/n,normalized=True)
            rod(s,g,'steel',(p.x,p.y,1.74),(p.x,p.y,2.91),.085)
    for t in np.linspace(.068,.933,12):
        p=path.interpolate(t,normalized=True)
        rod(s,g,'upright',(p.x,p.y,.04),(p.x,p.y,1.21),.52)
    inside=deck.buffer(-.26)
    for t in np.arange(3,path.length-2,2.6):
        p=path.interpolate(t)
        q=path.interpolate(t+1)
        dx,dy=q.y-p.y,p.x-q.x
        seam=LineString([(p.x-13*dx,p.y-13*dy),(p.x+13*dx,p.y+13*dy)]).buffer(.036)
        flat(s,g,'buff',seam.intersection(inside),1.832)
    return deck,path.length


def build(s,base,d,plans,rows,replace,skip):
    for k,c in [('bayMeadow','acbe79'),('bayLime','bfd58c'),('bayForest','719767'),
                ('bayOchre','c8ac87'),('bayProm','d7c6aa')]:
        s.mat('Bay2 '+k,c,.02,.78)
    land=Grounds(s,d,plans,BOUNDS)
    original=land.ground['path']
    overlays=mapped_routes(base)
    site=EAST.intersection(land.free)
    parts=sp.get_parts(box(120,-1150,410,-270).difference(original))
    lawn=next(p for p in parts if p.contains(Point(283,-1001)))
    fan=next(p for p in parts if p.contains(Point(335,-447)))
    assert 17800<lawn.area<18100 and 8500<fan.area<8800
    deck,bridge_length=lookout(s)
    assert deck.intersection(land.road).area==0
    g=GROUP+'South meadow'
    flat(s,g,'bayMeadow',lawn,1.2)
    flat(s,g,'bayLime',lawn.buffer(-1.45,quad_segs=3),1.24)
    planter=oval(279,-1024,6.5,14,12)
    slab(s,g,'pebble',planter,1.22,1.62)
    slab(s,g,'border',planter.buffer(-.54),1.62,2.14)
    slab(s,g,'garden',oval(279,-1024,3.75,10,12),2.14,2.69)
    slab(s,g,'bayOchre',oval(279,-1024,2.5,8.6,12),2.69,2.82)
    arc=terraces(s,fan)
    pads=union(Polygon([(347,-968),(388,-952),(400,-990),(354,-1001)]),
               Polygon([(160,-1049),(164,-1034),(198,-1038),(197,-1058)]),
               oval(279,-443,10.5,18,-7))
    plazas=pads.intersection(site).difference(union(lawn,fan,original,overlays))
    flat(s,g,'pebble',plazas,1.31)
    flat(s,g,'granite',plazas.buffer(-.63),1.35)
    # Resurface the complete mapped width locally. The finish is intentionally
    # below the paving/kerbs of the existing seafront trail.
    walk=original.intersection(site).difference(deck)
    flat(s,g,'gravel',walk,1.41)
    flat(s,g,'bayProm',walk.buffer(-.18,quad_segs=2),1.47)
    removed,old=clear_lawns(base,replace,union(fan,lawn,plazas))
    forest=union(surface(d,'wood',BOUNDS),surface(d,'wetland',BOUNDS),
         oval(271,-316,43,62,-19),oval(237,-516,44,74,-7),oval(355,-574,30,66,-48),
         oval(205,-892,93,29,12),oval(204,-984,22,78,-31),oval(259,-1131,102,29,-19),
         oval(308,-1169,71,50,-14),oval(145,-905,19,121,-9),oval(279,-890,52,45,-24))
    open_land=site.difference(union(deck,original,overlays,lawn,fan,plazas).buffer(.72,quad_segs=2))
    groves=forest.intersection(open_land)
    g=GROUP+'Shelter belts'
    flat(s,g,'bayForest',groves,1.11)
    flat(s,g,'sod',groves.buffer(-2.32,quad_segs=3),1.17)
    randoms=random.Random(4018)
    trees=0
    cells={}
    for geom in sp.get_parts(groves):
        if geom.area<52:continue
        safe=geom.buffer(-2.6,quad_segs=2)
        if safe.is_empty:continue
        sp.prepare(safe)
        x0,y0,x1,y1=safe.bounds
        for j in range(int(geom.area*.057)):
            x,y=randoms.uniform(x0,x1),randoms.uniform(y0,y1)
            if not sp.contains_xy(safe,x,y):continue
            r=randoms.uniform(2.21,4.3)
            if not geom.contains(Point(x,y).buffer(r+.12,quad_segs=3)):continue
            if len(old.query(Point(x,y),predicate='dwithin',distance=r+1.86)):continue
            u,v=int(x//9),int(y//9)
            if any(math.hypot(x-a,y-b)<.9*(r+c) for i in range(u-1,u+2)
                   for j in range(v-1,v+2) for a,b,c in cells.get((i,j),[])):continue
            cells.setdefault((u,v),[]).append((x,y,r))
            tree(s,g,x,y,1.18,r,trees)
            trees+=1
    ground=union(walk,lawn,fan,plazas,groves)
    overlap=round(ground.intersection(union(land.road,land.ground['sea'],land.ground['pond'])).area,3)
    assert overlap==0 and groves.intersection(original).area<.001
    return dict(lawn_m2=round(lawn.area),fan_m2=round(fan.area),arcs=7,arc_m2=round(arc.area),
                bridge_m=round(bridge_length,1),walk_m2=round(walk.area),trees=trees,
                cleared_trees=removed,groves_m2=round(groves.area),ground_conflict_m2=overlap)

"""Tie the two shore stretches to the actual, off-centre blue lanes on the bridges."""
import numpy as np
import shapely as sp
from shapely.geometry import Point, Polygon
from atlas2_sites import slab, parts
from replace_mapped_parts import _array
from talent_park import BRIDGES, LAND, LAKE, PARK_LIMIT, curve
from yuehai_streets import flat, surface

LOOP=LAND+'/Running loop'
SPURS=LAND+'/Spurs'
ABUT=LAND+'/Abutments'
NODES=(LOOP,SPURS,ABUT)
STAR=BRIDGES+'/Starlight bridge'
DOUBLE=BRIDGES+'/Double Curved Bridge'
SOUTH=BRIDGES+'/South lake boardwalk'
ABUTMENTS=[(24,-769.3),(68,-548),(-127,-301),(-94,-327),(-298,-993),(-165,-964)]

# Preserve the earlier alignment except at the six approaches. The two paths
# wind in opposite directions relative to the longitudinal axis of the bridges.
ALIGNMENTS=[
    [(68,-548),(45,-530),(19,-499),(3,-447),(-10,-423),(-42,-391),(-79,-368),(-94,-353),(-94,-327)],
    [(-127,-301),(-192,-284),(-261,-272),(-331,-266),(-394,-295),(-425,-341),(-447,-418),
     (-466,-479),(-478,-540),(-487,-598),(-520,-645),(-565,-689),(-610,-717),(-656,-752),
     (-670,-797),(-670,-855),(-656,-901),(-613,-964),(-566,-1006),(-490,-1018),(-434,-1030),
     (-350,-1040),(-302,-1033),(-247,-999),(-217,-976),(-148,-983),(-100,-985),(-68,-965),
     (-57,-902),(-34,-843),(-6,-794),(24,-769.3)]]
LINKS=[
    [(-298,-993),(-313,-1006),(-303,-1034)],
    [(-165,-964),(-177,-974),(-211,-975)],
    [(-466,-479),(-448,-490),(-419,-502)],
    [(-482,-565),(-455,-571),(-438,-564)],
    [(-436,-377),(-410,-385),(-383,-391)],
    [(-243.94,-274.8),(-243,-269),(-214,-240),(-192,-196),(-176,-137)],
    [(24,-769.3),(54,-765),(81,-771),(104,-778)],
    [(68,-548),(101,-555),(135,-564)]]


def footprint(faces):
    tri=sp.polygons(faces[:,:,[0,2]]*[1,-1])
    return sp.union_all(tri[sp.area(tri)>1e-8])


def projection(s,nodes=NODES,material=None):
    """Plan union of all the newly drawn path surfaces, in local east/north metres."""
    faces=[]
    for name in nodes:
        for mat,b in s.groups[name].items():
            if material and mat!='Bay2 '+material:continue
            a=np.asarray(b.p,dtype=np.float32).reshape(-1,3)
            faces.append(a[np.asarray(b.i).reshape(-1,3)])
    return footprint(np.concatenate(faces))


def triangles(base,name,material=None):
    doc,blob=base
    m=next(m for m in doc['meshes'] if m['name']==name)
    groups=[]
    for p in m['primitives']:
        if material and doc['materials'][p['material']]['name']!='Bay2 '+material:continue
        v=_array(doc,blob,p['attributes']['POSITION'])
        groups.append(v[_array(doc,blob,p['indices']).reshape(-1,3)])
    return np.concatenate(groups)


def ends(faces,heads,height):
    points=np.unique(faces.reshape(-1,3),axis=0)
    xy=points[np.isclose(points[:,1],height)][:,[0,2]]*[1,-1]
    result=[]
    for i,head in enumerate(heads):
        edge=xy[np.linalg.norm(xy-head,axis=1)<7]
        assert edge.shape==(2,2),edge
        centre=edge.mean(axis=0)
        vector=(edge[1]-edge[0])/2
        half=np.linalg.norm(vector)
        tangent=np.array([-vector[1],vector[0]])/half
        if tangent@(centre-heads[1-i])<0:tangent=-tangent
        result.append((centre,tangent,half))
    return result


def fillet(end,points,i):
    """A cubic transition meeting the exact bridge normal and full lane width."""
    centre,tangent,width=end
    target=points[i]
    dx=points[i+1]-points[i]
    length=np.linalg.norm(target-centre)
    a=centre+tangent*length*.42
    b=target-dx/np.linalg.norm(dx)*length*.31
    t=np.linspace(0,1,31)[:,None]
    co=(1-t)**3*centre+3*t*(1-t)**2*a+3*t*t*(1-t)*b+t**3*target
    return co,width+(1.93-width)*(3*t*t-2*t**3)


def approach(align,start,end,sign):
    points=np.array(curve(align,3.1).coords)
    left,w0=fillet(start,points,7)
    right,w1=fillet(end,points[::-1],7)
    middle=points[8:-8]
    xy=np.vstack([left,middle,right[::-1]])
    width=np.vstack([w0,np.full((len(middle),1),1.93),w1[::-1]])
    direction=np.gradient(xy,axis=0)
    direction[0]=start[1]
    direction[-1]=-end[1]
    normals=np.c_[-direction[:,1],direction[:,0]]/np.linalg.norm(direction,axis=1)[:,None]
    def band(left,right):
        p=Polygon(np.vstack([xy+normals*left,(xy+normals*right)[::-1]]))
        assert p.is_valid,sp.is_valid_reason(p)
        return p
    asphalt=band(-width,width)
    # Each bridge has a single divider, on the side facing the pedestrian deck.
    # Swing that edge line out to meet the divider and taper off the outer line.
    fade=np.linspace(1,0,len(left))[:,None]**2
    first=np.vstack([fade,np.zeros((len(middle)+len(right),1))])
    last=first[::-1]
    stripes=[]
    for side in (-1,1):
        join,stop=(first,last) if side==sign else (last,first)
        offset=width-.215+.278*join
        half=.064*(1-stop)
        stripes.append(band(side*(offset-half),side*(offset+half)))
    return asphalt,sp.union_all(stripes)


def circuit(shore,bridges):
    # Small numerical tolerance only for float32 edge coordinates. Eroding
    # the merged lane checks a continuous path at least 2 m wide, not a point touch.
    full=sp.union_all([shore,*bridges]).buffer(.0005)
    core=full.buffer(-1)
    rings=[part for part in parts(core) if part.area>3]
    assert len(rings)==1,[(q.area,q.bounds)for q in rings]
    basin=Point(-300,-615)
    assert any(Polygon(r).contains(basin) for r in rings[0].interiors)
    return len(rings)


def build(s,base,d,plans,rows,replace,skip):
    skip.update(NODES)
    bridges=[triangles(base,name+'/Running track') for name in (STAR,DOUBLE)]
    lanes=list(map(footprint,bridges))
    a,b=ends(bridges[0],ABUTMENTS[:2],1.76)
    c,d1=ends(bridges[1],ABUTMENTS[2:4],1.76)
    decks=[footprint(triangles(base,name+'/Deck')) for name in (STAR,DOUBLE,SOUTH)]
    deck=sp.union_all(decks)
    road=surface(d,'road',PARK_LIMIT).union(surface(d,'viaduct',PARK_LIMIT))
    water=footprint(triangles(base,LAKE+'/Basin','lake'))
    outlet=footprint(triangles(base,LAND+'/Outlet bridge','gravel'))
    pads=sp.union_all([Point(h).buffer(6.55 if i<2 else 4.75,quad_segs=12)
                       for i,h in enumerate(ABUTMENTS)]).difference(deck)
    avoid=sp.union_all([road.buffer(.45),deck,water.difference(outlet.union(pads))])
    pieces=[approach(ALIGNMENTS[0],b,d1,1),approach(ALIGNMENTS[1],c,a,-1)]
    blue=sp.union_all([q[0] for q in pieces]).difference(avoid)
    running=blue.buffer(.59,quad_segs=3).difference(avoid)
    lines=sp.union_all([q[1] for q in pieces]).intersection(running)
    flat(s,LOOP,'curb',running,1.70)
    flat(s,LOOP,'track',blue,1.76)
    flat(s,LOOP,'ivory',lines,1.795)
    # Keep the raised bridge landing under, not above, the continuous surface.
    slab(s,ABUT,'granite',pads,.26,1.66)
    # Flare the path at both boardwalk ends, using actual cap coordinates.
    south=ends(triangles(base,SOUTH+'/Deck'),ABUTMENTS[4:],1.72)
    links=[]
    for i,points in enumerate(LINKS):
        line=curve(points)
        if i<2:
            centre,tangent,w=south[i]
            line=curve([centre,centre+2.5*tangent,*points[1:]],1.17)
        link=line.buffer(2.03,quad_segs=6)
        if i<2:
            link=link.union(Point(centre).buffer(w+.03,quad_segs=10))
        links.append(link)
    spurs=sp.union_all(links).difference(avoid.union(running))
    spurs=sp.union_all([p for p in parts(spurs) if p.area>8])
    flat(s,SPURS,'granite',spurs,1.72)
    final=projection(s,[LOOP],'track')
    count=circuit(final,lanes)
    visible=projection(s,[SPURS])
    landing=projection(s,[ABUT])
    assert all(Point(q[0]).distance(visible)<.001 for q in south)
    assert all(p.distance(running)<.001 for p in parts(visible) if p.area>8)
    max_gap=max([Point(q[0]).distance(final) for q in (a,b,c,d1)]+
                [Point(q[0]).distance(visible) for q in south])
    assert max_gap<.001
    return dict(loop_components=count,link_count=len(links),bridge_ends=6,
                max_gap_m=round(max_gap,5),
                track_water_m2=round(final.difference(outlet.union(landing)).intersection(water).area,3),
                path_road_m2=round(running.union(spurs).intersection(road).area,3),
                spur_track_m2=round(final.intersection(visible).area,3),
                loop_area_m2=round(final.area+sum(q.area for q in lanes),2))

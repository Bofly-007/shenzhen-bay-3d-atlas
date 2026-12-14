"""Photo-guided corrections around the Culture Park and Binhai Avenue."""
import math
import numpy as np
import shapely as sp
from shapely.geometry import LineString as Line, Point, box
from atlas2_audit import data, shape, meshes
from atlas2_sites import parts, slab, tree, rim
from culture import G, height, SITE
from mixc import interpolate

ROAD='Streets/Houhai streets'
GREEN='Landscape/Yuehai verges'
PARK=G+'/Roof landscape'
WALKS=G+'/Rooftop walks'
REGION=(-2270,-750,480,3100)


def surface(d,k,bounds):
    v,f=d['surfaces'][k]
    tri=np.asarray(v)[np.asarray(f)]
    x,y,X,Y=bounds
    use=(tri[:,:,0].max(1)>x)&(tri[:,:,1].max(1)>y)&(tri[:,:,0].min(1)<X)&(tri[:,:,1].min(1)<Y)
    return sp.union_all(sp.polygons(tri[use])).intersection(box(*bounds))


def flat(s,g,mat,p,z):
    for region in parts(p):
        for t in sp.get_parts(sp.constrained_delaunay_triangles(region)):
            s.mesh(g,'Bay2 '+mat,[(x,y,z) for x,y in sp.orient_polygons(t).exterior.coords[:-1]],[(0,1,2)])


def line(s,g,pts,mat,z,r=.12):
    for a,b in zip(pts,pts[1:]):
        if math.dist(a,b)>.005:
            s.rod(g,'Bay2 '+mat,(*a,z),(*b,z),r,5)


def ribbon(s,g,mat,p,w,z):
    flat(s,g,mat,p.buffer(w/2,cap_style='flat',quad_segs=4),z)


def dashes(s,curve,distances,spacing=10):
    from shapely.ops import substring
    for d in distances:
        track=curve.offset_curve(d)
        for a in np.arange(2,track.length-4,spacing):
            ribbon(s,ROAD,'mark',substring(track,a,a+spacing*.43),.19,1.76)


def roof(s,doc,blob,roads):
    # Recut only roof and walk triangles. Preserve the sculpted halls and light courts.
    old=sp.Polygon(SITE)
    boundary=old.difference(roads.buffer(1.2,quad_segs=4))
    boundary=max(parts(boundary),key=lambda p:p.area)
    assert boundary.intersection(roads).area<.01
    sp.prepare(boundary)
    walks=[]
    for path,v,f in meshes(doc,blob):
        if path not in (PARK,WALKS) or (path==PARK and len(f)<100):continue
        triangles=v[f][:,:,[0,2]]*[1,-1]
        shapes=sp.polygons(triangles)
        keep=sp.covers(boundary,shapes)
        for i,p in enumerate(shapes):
            if p.area<.0001:continue
            pieces=[p] if keep[i] else parts(p.intersection(boundary))
            for piece in pieces:
                if path==WALKS:walks.append(piece)
                for t in ([piece] if len(piece.exterior.coords)==4 else sp.get_parts(sp.constrained_delaunay_triangles(piece))):
                    s.mesh(path,'Bay2 '+('path' if path==WALKS else 'park'),
                           [(x,y,height(x,y)+(.35 if path==WALKS else 0)) for x,y in sp.orient_polygons(t).exterior.coords[:-1]],[(0,1,2)])
    for ring in [boundary.exterior,*boundary.interiors]:
        ring=ring.segmentize(3.5)
        for a,b in zip(ring.coords,ring.coords[1:]):
            s.mesh(PARK,'Bay2 stone',[(*a,.14),(*b,.14),(*b,height(*b)),(*a,height(*a))],[(0,1,2,3)])
            if a[1]<-510:
                s.rod(PARK,'Bay2 edge',(*a,height(*a)),(*b,height(*b)),.17,5)
    return boundary,sp.union_all(walks),round(old.intersection(roads).area,2)


def avenue(s,roads):
    # West open approach, east cover. No reconstruction of the interior tunnel.
    main=Line(interpolate([(-1290,584.4),(-1240,582.3),(-1170,580.6),(-1110,579.5),(-1052,578.3),(-982,577.0),(-810,574.1)]))
    road=main.buffer(7.53,cap_style='flat')
    flat(s,ROAD,'asphalt',road,1.64)
    from shapely.ops import substring
    approach=substring(main,0,237)
    for d in (-7.1,7.1):
        shoulder=approach.offset_curve(d)
        ribbon(s,ROAD,'mark',shoulder,.24,1.73)
        line(s,ROAD,list(substring(shoulder,97,shoulder.length).coords),'stone',1.98,.31)
    dashes(s,approach,[-3.7,0,3.7],12)
    cover=substring(main,237,main.length)
    deck=cover.buffer(8.12,cap_style='flat')
    slab(s,ROAD,'edge',deck,7.38,7.97)
    flat(s,ROAD,'roofglass',deck.buffer(-.52),8.02)
    for side in (-1,1):
        wall=cover.offset_curve(side*7.81)
        slab(s,ROAD,'wall',wall.buffer(.27,cap_style='flat'),1.58,7.5)
        line(s,ROAD,list(wall.coords),'edge',8.13,.19)
    for n in np.arange(0,cover.length-1,5.3):
        x,y=cover.interpolate(n).coords[0]
        line(s,ROAD,[(x,y-7.88),(x+1.6,y),(x+.27,y+7.88)],'trim',8.14,.20)
    # A transverse footbridge visible west of A8. Both sets of steps descend along the pavements.
    route=Line([(-1378,538),(-1348,599),(-1326,651)])
    slab(s,ROAD,'stone',route.buffer(2.35,cap_style='flat'),8.37,9)
    for side in (-1,1):
        edge=route.offset_curve(side*2.1)
        line(s,ROAD,list(edge.coords),'edge',10.18,.105)
        for d in np.arange(0,edge.length,3.5):
            x,y=edge.interpolate(d).coords[0]
            s.rod(ROAD,'Bay2 rail',(x,y,9),(x,y,10.18),.075)
    for d in [1,13,42,70,95,route.length-1]:
        x,y=route.interpolate(d).coords[0]
        assert Point(x,y).distance(roads)>1.4, (d,x,y)
        s.rod(ROAD,'Bay2 stone',(x,y,.3),(x,y,8.5),.66,8)
    for x,y,direction in [(-1378,538,1),(-1326,651,-1)]:
        for i in range(40):
            s.box(ROAD,'Bay2 trim',x+direction*(i+.5)*.38,y,7.98-i*.21,.39,3.15,1)
        for offset in (-1.43,1.43):
            s.rod(ROAD,'Bay2 rail',(x,y+offset,10.09),(x+direction*15.2,y+offset,1.68),.091)
            for j in range(0,40,4):
                a=x+direction*(j+.5)*.38
                s.rod(ROAD,'Bay2 rail',(a,y+offset,8.94-j*.21),(a,y+offset,9.99-j*.21),.075)
    assert road.intersects(box(-1054,573,-1050,580))
    return road,route.buffer(4),deck


def bend(s,roads):
    # Photo shows two channels, an upper lip and a separate trail along the lake.
    centre=Line(interpolate([(-640,-675),(-614,-672.6),(-590,-663.2),(-569,-649),(-551,-629),(-539,-609),(-530,-588),(-523.5,-566.2)]))
    paved=centre.buffer(8.25,cap_style='flat').intersection(roads.buffer(.38))
    flat(s,ROAD,'asphalt',paved,1.65)
    for d in (-7.36,7.36):
        edge=centre.offset_curve(d)
        for part in sp.get_parts(edge.intersection(paved)):
            if part.geom_type=='LineString':
                line(s,ROAD,list(part.coords),'wall',2.22,.47)
                line(s,ROAD,list(part.coords),'edge',2.7,.12)
    median=centre.buffer(.83,cap_style='flat').intersection(paved)
    slab(s,ROAD,'trim',median,1.68,1.92)
    flat(s,ROAD,'hedge',median.buffer(-.15),1.96)
    dashes(s,centre,[-4,4],9)
    for x,y in [(-531.1,-564.2),(-523.5,-566.2),(-516,-568.2)]:
        s.box(ROAD,'Bay2 stone',x,y,1.23,.75,3.7,5.85,-14)
    s.box(ROAD,'Bay2 reveal',-523.4,-565.75,1.3,15.7,.42,5.7,-14)
    s.box(ROAD,'Bay2 edge',-523.5,-566.2,6.8,17.6,4.85,.72,-14)
    lip=sp.Polygon([(-532,-567),(-515,-563),(-514,-555),(-518,-551),(-530,-551),(-535,-555)])
    slab(s,ROAD,'wall',lip,1.2,6.84)
    slab(s,ROAD,'hedge',lip.buffer(-.52),6.84,7.05)
    # Carry the pale waterfront surface over the separate short trace to its path junction.
    trail=Line(interpolate([(-700,-722),(-664,-713),(-630,-707),(-601,-701),(-561,-677),(-538,-656),(-516,-629),(-502,-602),(-493.4,-577.2),(-487,-554),(-476,-547)]))
    trail_zone=roads.intersection(box(-704,-746,-482,-570))
    outside=[p for p in parts(trail_zone) if p.distance(Point(-493,-578))<1]
    trail_strip=sp.union_all(outside+[trail.buffer(2.16)]).difference(paved.buffer(1))
    flat(s,ROAD,'path',trail_strip,1.59)
    ribbon(s,ROAD,'trim',trail.offset_curve(-1.91),.22,1.64)
    return trail_strip


def streets(s,doc,blob):
    for m,c in {'asphalt':'a7aba8','mark':'f4f0d8','park':'92aa73','roofglass':'728b8c','curb':'cecfc3'}.items():
        s.mat('Bay2 '+m,'#'+c)
    osm=data('osm/district-refined.json.gz')
    area=(-2310,-800,520,3120)
    roads=surface(osm,'road',area)
    paths=surface(osm,'path',area)
    water=sp.union_all([surface(osm,k,area) for k in ('pond','sea','stream')])
    local=roads.intersection(box(-762,-740,-380,-238))
    park,walks,overlap=roof(s,doc,blob,local)
    trail=bend(s,local)
    addition,bridge,deck=avenue(s,roads)
    assert addition.intersection(roads).area>100
    buildings=[shape(v) for v in doc['extras']['footprints'].values()]
    tree_index=sp.STRtree(buildings)
    near=[buildings[i] for i in tree_index.query(sp.box(*area))]
    obstacle=sp.union_all([roads,paths,water,addition,bridge,trail,park,sp.union_all(near)])
    sp.prepare(obstacle)
    existing=data('houhai/street-life.json.gz')['trees']
    old=sp.STRtree([Point(x,y) for x,y,*_ in existing])
    new=[]
    # Work from local fixed road-edge distances. A single tree is omitted at a crossing or curb cut.
    def row(pts,space,rad,bed=True):
        route=Line(interpolate(pts))
        for i,d in enumerate(np.arange(1,route.length-1,space)):
            p=route.interpolate(d)
            x,y=p.coords[0]
            size=rad*(1+.095*math.sin(i*3.7+x))
            if obstacle.intersects(p.buffer(size+.42)) or len(old.query(p,predicate='dwithin',distance=3.85)):continue
            if any(math.dist((x,y),(u,v))<size+r+.55 for u,v,r in new):continue
            new.append((x,y,size))
            if bed:
                low=route.interpolate(max(d-space*.39,0))
                high=route.interpolate(min(d+space*.39,route.length))
                hedge=Line([low,high]).buffer(min(1.34,size*.62),quad_segs=3)
                if not obstacle.intersects(hedge):
                    slab(s,GREEN,'curb',hedge,.19,.45)
                    slab(s,GREEN,'hedge',hedge.buffer(-.18,quad_segs=2),.45,.91)
            tree(s,GREEN,x,y,.31,size,len(new))
    for pts,spacing,r in [
        ([(-692,-693),(-635,-691),(-590,-685),(-548,-657),(-514,-617),(-496,-568)],8.4,2.45),
        ([(-693,-708),(-640,-699),(-591,-696),(-548,-673),(-517,-642),(-495,-600),(-481,-552)],7.9,3.15),
        ([(-696,-659),(-653,-656),(-616,-645),(-587,-626)],8,2.05),
        ([(-1440,601.7),(-1300,599),(-1160,596),(-1020,591.4),(-828,588),(-657,584.5)],9.6,1.93),
        ([(-1440,630),(-1270,626),(-1110,622),(-928,618),(-722,615)],8.7,2.35),
        ([(-1428,576),(-1340,573.5),(-1300,573),(-1246,570)],9,1.75),
        ([(-1313,651),(-1202,649),(-1084,647),(-995,646)],8.5,2.27),
        ([(-1710,545),(-1574,543),(-1450,551)],8.5,2.2),
        ([(-716,-611),(-684,-489),(-657,-375),(-638,-300)],8,2.2),
        ([(-705,-233),(-522,-279),(-456,-297)],8,2.52),
        ([(-612,-210),(-573,-75),(-538,68)],9,2.3),
        ([(-145,1243),(-142,1470),(-144,1718)],9,2.42),
        ([(-1250,1160),(-1310,1342),(-1370,1518)],10,2.85)]:
        row(pts,spacing,r)
    # The canopy and roof displacement make this inner water feature approximate.
    courtyard=Line([(-1612,473),(-1606,471),(-1597,475),(-1589,477),(-1582,475)])
    waterbed=courtyard.buffer(5.85,quad_segs=7).difference(obstacle.buffer(1))
    for p in parts(waterbed):
        if p.area<32:continue
        assert p.intersection(roads).area<.01
        slab(s,GREEN,'path',p,.17,.67)
        slab(s,GREEN,'pool',p.buffer(-.78),.67,.83)
    row([(-1630,465),(-1608,459),(-1589,462),(-1563,467)],6.7,2.18,False)
    row([(-1630,481),(-1612,488),(-1589,491),(-1563,496)],7.5,2.48,False)
    # Preserve the path bands around the stone halls. Low shrubs follow the park boundary.
    shrubs=0
    inner=park.buffer(-4.6)
    for part in parts(inner):
        border=part.exterior
        for i,d in enumerate(np.arange(0,border.length,9.2)):
            p=border.interpolate(d)
            if p.distance(walks)<3.4 or p.distance(roads)<4 or p.y>-337 or -485<p.y<-442:continue
            if not park.contains(p.buffer(2.6)):continue
            z=height(p.x,p.y)
            slab(s,PARK,'hedge',p.buffer(1.65,quad_segs=3),z-.36,z+.69)
            if i%3==0:tree(s,PARK,p.x,p.y,z,1.85,i)
            shrubs+=1
    return {'culture_road_before_m2':overlap,'culture_road_after_m2':round(park.intersection(roads).area,3),
            'street_trees':len(new),'roof_beds':shrubs,'cover_m':round(deck.length/2-16,1),
            'piers_checked':6,'courtyard_waterbed_m2':round(waterbed.area,1),
            'new_surface_m2':round(addition.difference(roads).area,1)}

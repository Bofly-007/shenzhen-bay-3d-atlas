"""Shenzhen Bay Sports Center footbridges and service street interface.

Bridge/step centre lines follow local OpenFreeMap tiles. Widths, elevations,
pier locations and concourse tie-ins are aerial estimates, not design data.
"""
import math
import numpy as np
import shapely as sp
from shapely.geometry import LineString as Line, Point, Polygon, box
from atlas2_audit import ROOT,MODEL,shape
from build_directory_atlas import combine,read_glb
from scene import Scene
from city_detail import indexed
from replace_mapped_parts import _array

WORK=ROOT/'dist/roads/sport'
G='Streets/Sports center access/'
WEST=[(-301.6,-2.8),(-297.8,1.3),(-275.2,85.7),(-268.1,121.6)]
EAST=[(-107,-46.7),(-89.3,47.1)]
RING=[(-89.3,47.1),(-93.2,49.3),(-95.4,52.6),(-95.9,59.8),(-94.3,67),
      (-89.3,77.4),(-78.8,71.9),(-75.5,69.2),(-73.3,65.3),(-72.2,61.4),
      (-72.8,57),(-74.4,53.2),(-77.2,49.9),(-84.9,46.6),(-89.3,47.1)]
STAIRS=[((-303.7,-17.9),WEST[0],3.38),((-288.5,64.8),(-280.2,87.4),3.15),
        ((-109.7,-65.4),EAST[0],4.16),((-81.6,9.6),(-77.2,49.9),3.7),
        ((-288.8,124.6),(-270.7,121.6),4.2),((-160.9,99.7),(-142.3,95.1),5.1)]
Z=7.42


def apply(doc,b):
    WORK.mkdir(parents=True,exist_ok=True)
    s=Scene()
    for name,rgb in dict(rim='e6e2d8',soffit='aaa99e',rail='829093',concourse='d2caba',
                         lip='c2c2b8',shadow='555e64',hedge='80995f',paint='e3e1ce').items():
        s.mat('SC '+name,rgb,.09,.72)
    def flat(g,m,poly,z):
        for t in sp.get_parts(sp.constrained_delaunay_triangles(poly)):
            if t.area<.0001:continue
            s.mesh(g,'SC '+m,[(x,y,z) for x,y in list(sp.orient_polygons(t).exterior.coords)[:3]],[(0,1,2)])
    def rail(g,points,z):
        line=Line(points)
        n=math.ceil(line.length/2.8)
        def pos(p,h):return (p.x,p.y,z+h)
        for i in range(n+1):
            p=line.interpolate(i/n,normalized=True)
            s.rod(g,'SC rail',pos(p,0),pos(p,1.12),.058,5)
        for a,c in zip(points,points[1:]):
            if math.dist(a,c)<.002:continue
            for h,r in [(1.13,.072),(.58,.043)]:
                s.rod(g,'SC rim',(*a,z+h),(*c,z+h),r,6)
    def change_bounds(p,v):
        doc['accessors'][p['attributes']['POSITION']].update(min=v.min(0).tolist(),max=v.max(0).tolist())
    # The stadium has a lower-level service arc. The old triangulation drew
    # the whole -1 branch at grade and fused its mouth to the return road.
    upper=Line([(-50.7,313),(-49.1,305.3),(-44.1,301.4),(92.2,300.3),
                (117,287.6),(138.5,272.7),(154.5,254.5)])
    lower=Line([(-33.6,278.8),(10,289.3),(43.6,291.5),(65.7,290.4),(80,288.2),
                (87.2,286),(118.1,271.1),(130.2,262.2),(144.6,247.9),(154.5,254.5)])
    mask=lower.buffer(2.49).difference(upper.buffer(2.23))
    g=G+'Training pitches'
    mapping={}
    road=[]
    for n,m,p in indexed((doc,b)):
        if m not in ('Road surface','Urban station trim','Urban bus shelter roof'):continue
        v=_array(doc,b,p['attributes']['POSITION'])
        if m!='Road surface':
            # Move intact lamp assemblies clear of bridge abutments.
            for x,y,dx,dy in [(-299,-15,1.,-9.),(-106.5,-8,-6.,.8)]:
                move=(abs(v[:,0]-x)<3.55)&(abs(-v[:,2]-y)<3.45)
                if move.any():
                    v[move,0]+=dx
                    v[move,2]-=dy
                    change_bounds(p,v)
            continue
        ix=_array(doc,b,p['indices']).reshape(-1,3)
        t=v[ix][:,:,[0,2]]*[1,-1]
        use=np.where((t[:,:,0].min(1)<226)&(t[:,:,0].max(1)>-345)&(t[:,:,1].min(1)<333)&(t[:,:,1].max(1)>-90))[0]
        if not len(use):continue
        polys=sp.polygons(t[use])
        road.extend(polys)
        cut=sp.intersects(polys,mask)
        if not cut.any():continue
        keep=np.ones(len(ix),bool)
        keep[use[cut]]=False
        mapping[p['indices']]=ix[keep].tobytes()
        s.materials['SC road']=dict(doc['materials'][p['material']],name='SC road')
        flat(g,'road',sp.union_all(polys[cut]).difference(mask),1.04)
    roads=sp.union_all(road).difference(mask)
    plaza=Polygon([(-37,276),(6,286),(43,288),(80,282),(116,266),(146,238),(173,248),
                   (178,273),(110,314),(94,314),(92,303),(-41,304)])
    apron=plaza.difference(roads.buffer(.02))
    flat(g,'concourse',apron,1.025)
    flat(g,'lip',upper.buffer(2.65).intersection(apron),1.071)
    # Lower entrance canopy at the point where the two levels meet.
    port=Line([(154.5,254.5),(144.6,247.9)])
    flat(g,'road',port.buffer(2.32,cap_style='flat').difference(roads),1.04)
    for sign in (1,-1):
        ln=port.offset_curve(sign*2.42)
        s.prism(g,'SC lip',list(ln.buffer(.18,cap_style='flat').exterior.coords)[:-1],.92,4.96)
    wall=Line([(143.21,250),(145.99,245.8)])
    s.prism(g,'SC shadow',list(wall.buffer(.13,cap_style='flat').exterior.coords)[:-1],1.04,4.94)
    s.prism(g,'SC rim',list(Line([(150.4,251.78),(144.2,247.65)]).buffer(2.77,cap_style='flat').exterior.coords)[:-1],4.9,5.21)
    # Paved court north of the access lane, visible beside the training field.
    fore=Polygon([(96,301),(111,342),(161,305),(151,277),(138,276),(116,289)])
    flat(g,'lip',fore.difference(roads.buffer(.23)),1.12)
    for i in range(12):
        a=105+i*2.85
        y=325-(a-105)*.735
        stripe=Line([(a,y),(a+3.4,y+4.55)]).buffer(.075,cap_style='flat')
        flat(g,'paint',stripe.intersection(fore),1.155)

    decks=[Line(WEST).buffer(3.44,cap_style='flat').union(Line([(-280.2,87.4),WEST[2]]).buffer(1.83)).union(Point(WEST[-1]).buffer(3.51)),
           sp.union_all([Line(EAST).buffer(4.85,cap_style='flat'),Line(RING).buffer(3.95),
                         Line([(-89.3,77.4),(-107,86.3),(-142.3,95.1)]).buffer(3.95,cap_style='flat')])]
    entries=[]
    for j,(start,end,w) in enumerate(STAIRS):
        g=G+('Western steps' if j in (0,1,4) else 'Eastern steps')
        # Three flights with intermediate landings. Use the survey path as
        # centreline and meet the elevated deck with a full-width threshold.
        path=Line([start,end])
        u=np.array(end)-start
        u=u/np.linalg.norm(u)
        side=np.array([-u[1],u[0]])
        def at(dist,left=0):return tuple(np.asarray(start)+dist*u+left*side)
        entries.append(path.buffer(w*.57,cap_style='flat'))
        base=1.27 if j in (1,3,4,5) else 1.0
        count=39
        step=(Z-base)/count
        run=(path.length-2.4)/count
        for i in range(count):
            x0=i*run+1.2*(i//13)
            x1=x0+run+(1.2 if i in (12,25) else 0)
            z=base+step*(i+1)
            s.prism(g,'SC rim' if i in (12,25,38) else 'SC concourse',
                    [at(x0,w/2),at(x1,w/2),at(x1,-w/2),at(x0,-w/2)],z-.37,z)
            for a in (-w/2,w/2):
                if i%4==0:
                    s.rod(g,'SC rail',(*at(x0,a),z),(*at(x0,a),z+1.09),.052,5)
                s.rod(g,'SC rail',(*at(x0,a),z+1.09),(*at(x1,a),z+1.09+step),.067,6)
        flat(g,'concourse',Line([at(-2.6),start]).buffer(w/2,cap_style='flat').difference(roads),base)
    piers=[(-301.8,-3),(-286.6,44.5),(-278.7,72.4),(-270.8,107.6),
           (-106.6,-44.6),(-98.4,-1.4),(-93.7,23.8),(-88.8,47.5),
           (-79.4,70.7),(-111.2,87.4),(-135,93.1),(-268.1,121.6)]
    for j,deck in enumerate(decks):
        g=G+('West bridge' if j==0 else 'East bridge')
        flat(g,'concourse',deck,Z)
        flat(g,'soffit',deck,Z-.73)
        for ring in (deck.exterior,*deck.interiors):
            coords=list(ring.coords)
            for a,c in zip(coords,coords[1:]):
                s.mesh(g,'SC rim',[(*a,Z-.73),(*c,Z-.73),(*c,Z),(*a,Z)],[(0,1,2,3)])
            gaps=sp.union_all(entries)
            for seg in sp.get_parts(Line(coords).difference(gaps)):
                if seg.length>.12:rail(g,list(seg.coords),Z)
    for x,y in piers:
        assert Point(x,y).distance(roads)>.61,(x,y)
        s.rod(G+'Supports','SC lip',(x,y,.16),(x,y,Z-.71),.61,12)
    for start,end,w in STAIRS:
        assert Line([start,end]).distance(roads)>w/2,(start,Line([start,end]).distance(roads))
    # Reposition whole tree batches, keeping each trunk and crown together.
    clear=sp.union_all(decks+entries)
    moved=0
    for n,m,p in indexed((doc,b)):
        if not n.startswith('Landscape/Cocoon walk/South'):continue
        size={'Bay2 stem':20,'Bay2 dark':54,'Bay2 leaf':54,'Bay2 crown':54}.get(m)
        if not size:continue
        v=_array(doc,b,p['attributes']['POSITION'])
        ix=_array(doc,b,p['indices']).reshape(-1,size*3)
        for idx in ix:
            a=np.unique(idx)
            x,y=((v[a].max(0)+v[a].min(0))*.5)[[0,2]]
            if n.endswith('South plaza'):
                dx=-13 if -288<x<-265 and 49<-y<98 else 0
            else:
                dx=17 if -95<x<-69 and 1<-y<73 else 0
            if not dx:continue
            v[a,0]+=dx
            if size==20:moved+=1
        change_bounds(p,v)
    out=WORK/'links.glb'
    stats=s.save(out)
    info=dict(triangles=stats['triangles'],crossings=2,piers=len(piers),movedTrees=moved,
              lowClearance=round(Z-.73-1.04,2),source='OpenFreeMap 2323309560, 2556348190, 6104156382 + World Imagery',
              estimate='桥宽、支撑、踏步、出入口和服务通道遮棚按航片和净距估绘。地下内部未建模。')
    doc['extras']['roadSport']=info
    return combine((doc,b),read_glb(out),mapping,replace_paths=set())

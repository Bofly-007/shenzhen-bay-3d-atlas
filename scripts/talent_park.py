"""Talent Park. East/north coordinates in metres, interpreted from the atlas and aerial views."""
import math
import random
import numpy as np
import shapely as sp
from shapely.geometry import Point, Polygon, LineString as Line
from scipy.interpolate import CubicSpline
from atlas2_sites import slab, rim, parts
from yuehai_streets import surface, flat
from atlas2_audit import data, shape
from replace_mapped_parts import _array

LAND = 'Landscape/Talent lakeside'
BRIDGES = 'Landmarks/Talent Park bridges'
LAKE = 'Water/Talent lake'
SHADE = 'B0598 B0599 B0600 B0601 B0602 B3042 B3043 B3044 B3045 B3046 B3048 B3049'.split()
PARK_IDS = ['B0471', 'B0597', *SHADE]
PARK_LIMIT = (-676, -1078, 146, -92)
PALETTE = dict(lake='76b1ae', shallows='87b6ae', reeds='98b8a7', deepwater='70adab',
               shine='9ac5bd', wave='81b5b2', pebble='cabda0', poolrim='c7d1c1',
               granite='d7cdb7', curb='e8e1d1', track='6b90aa', slat='967b61',
               decking='ba9a75', buff='d2b58e', gravel='b2ad9d', ivory='f3f0dd',
               sail='fff8e8', seam='b7c1b8', steel='819999', upright='657a77',
               grove0='62915f', grove1='507f5f', grove2='7d9c57', grove3='548966',
               grove4='89aa6b', grove5='849b59', twig='836e55', bloom='d7979d',
               turf='99b576', border='758e53', lamp='ffe8b4', light='c3e3df',
               lattice='827367', iron='6f6258')

def palette(s):
    for k, value in PALETTE.items():
        s.mat('Bay2 '+k,value, .16 if k in ('steel','lake','deepwater') else .035,
              .32 if k in ('steel','lake','deepwater','wave','shine') else .72)

def curve(points, spacing=2.5):
    a=np.array(points)
    distances=np.r_[0, np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
    return Line(CubicSpline(distances, a, bc_type='natural')(np.linspace(0,distances[-1],max(3,math.ceil(distances[-1]/spacing)+1))))

def rod(s,g,mat,a,b,r):
    s.rod(g,'Bay2 '+mat,a,b,r,5)

def strip(s,g,mat,path,width,z):
    flat(s,g,mat,path.buffer(width/2, cap_style='flat',quad_segs=3),z)

def refresh_water(s, d, base, replacements, garden):
    # Open the original water primitive only inside the work area. Faces straddling
    # its boundary retain their exterior fragments at the same elevation.
    region=Polygon([(-640,-1030),(78,-1030),(129,-770),(176,-541),(64,-302),
                    (-88,-329),(-127,-301),(-160,-272),(-640,-272)])
    doc,blob=base
    group=next(m for m in doc['meshes'] if m['name']=='Water/Lakes and canals')
    prim=next(p for p in group['primitives'] if doc['materials'][p['material']]['name']=='Lake water')
    xyz=_array(doc,blob,prim['attributes']['POSITION'])
    ix=_array(doc,blob,prim['indices']).reshape(-1,3)
    faces=sp.polygons(xyz[ix][:,:,[0,2]]*[1,-1])
    touch=sp.intersects(region,faces)
    replacements[prim['indices']]=ix[~touch].tobytes()
    outer=sp.union_all(faces[touch]).difference(region)
    s.materials['Bay2 old water']=dict(doc['materials'][prim['material']],name='Bay2 old water')
    flat(s,'Water/Lakes and canals/Preserved banks','old water',outer,.60)
    old=sp.union_all(faces[touch]).intersection(region)
    # Preserve the sharp built terraces along the west shore. Round only the
    # planted banks. Leave canal mouths and internal islands unchanged.
    natural=sp.union_all([sp.box(-616,-1016,102,-815),sp.box(-85,-821,98,-382),
                           sp.box(-399,-441,-149,-286)])
    smooth=old.buffer(4,quad_segs=4).buffer(-8,quad_segs=4).buffer(4,quad_segs=4)
    lake=old.difference(natural).union(smooth.intersection(natural)).buffer(0)
    flat(s,LAKE+'/Basin','lake',lake,.6)
    edge=lake.boundary.difference(region.boundary.buffer(3))
    for dist,material,h in ((11,'shallows',.628),(3.4,'reeds',.652)):
        band=edge.buffer(dist,quad_segs=3).intersection(lake).simplify(.34)
        flat(s,LAKE+'/Shallows',material,band,h)
    apron=lake.buffer(-42,quad_segs=4).simplify(2)
    flat(s,LAKE+'/Basin','deepwater',apron,.616)
    # Soft highlights are sparse and contained strictly within the lake.
    rnd=random.Random(311)
    safe=lake.buffer(-6)
    sp.prepare(safe)
    for i in range(680):
        x,y=rnd.uniform(-602,114),rnd.uniform(-990,-311)
        if not sp.contains_xy(safe,x,y):continue
        length=rnd.uniform(1.2,5.6)
        width=rnd.uniform(.07,.31)
        s.mesh(LAKE+'/Glints','Bay2 '+('shine' if i%4==0 else 'wave'),
               [(x-length,y-.28,.69),(x,y-width,.69),(x+length,y+.27,.69),(x,y+width,.69)],[(0,1,2,3)])
    # Assemble a continuous low retaining wall on developed bank segments.
    hard=sp.box(-541,-786,-141,-288)
    wall=edge.intersection(hard).buffer(.69,quad_segs=3).simplify(.18)
    slab(s,LAND+'/Quay','gravel',wall,.36,1.31)
    flat(s,LAND+'/Quay','curb',wall,1.35)
    return garden.difference(region).union(lake), round(lake.symmetric_difference(old).area,1)

def bridge(s,name,controls,width,rise,material,spacing):
    g=BRIDGES+'/'+name
    axis=curve(controls,2.25)
    t=np.array(axis.coords)
    d=np.gradient(t,axis=0)
    normals=np.c_[-d[:,1],d[:,0]]/np.linalg.norm(d,axis=1)[:,None]
    u=np.linspace(0,1,len(t))
    height=1.72+rise*np.maximum(0,np.sin(np.pi*u))**1.45
    def row(i,w,z=0):
        x,y=t[i]+normals[i]*w
        return (x,y,height[i]+z)
    def ribbon(sub,m,a,b,z1,z2):
        verts=[p for i in range(len(t)) for p in (row(i,a,z1),row(i,b,z2))]
        s.mesh(g+'/'+sub,'Bay2 '+m,verts,[(i,i+2,i+3,i+1) for i in range(0,len(verts)-2,2)])
    w=width/2
    ribbon('Deck',material,-w,w,0,0)
    ribbon('Fascia','gravel',w,-w,-.51,-.51)
    for side in (-w,w):
        ribbon('Fascia','ivory',side,side,-.51,0)
        ribbon('Edge lights','lamp',side,side,.03,.23)
        for j in [0,.45,.89]:
            ribbon('Balustrade','steel' if j<.5 else 'ivory',side,side,.21+j,.30+j)
        for i in range(0,len(t),2):
            rod(s,g+'/Balustrade','upright',row(i,side),row(i,side,1.17),.073)
    if name=='Double Curved Bridge':
        ribbon('Running track','track',-w+.36,-w+3.42,.04,.04)
        ribbon('Line','ivory',-w+3.42,-w+3.54,.05,.05)
    if name=='Starlight bridge':
        ribbon('Running track','track',-w+.36,-w+3.5,.04,.04)
        ribbon('Line','ivory',-w+3.5,-w+3.63,.052,.052)
        for i in range(4,len(t)-1,6):
            x,y,h=row(i,w-.6)
            rod(s,g+'/Beacons','steel',(x,y,h),(x,y,h+2.15),.1)
            rod(s,g+'/Beacons','light',(x,y,h+2.15),(x,y,h+2.75),.14)
    for i in range(1,len(t)-1,2 if material=='decking' else 4):
        rod(s,g+'/Joints','slat' if material=='decking' else 'gravel',row(i,-w,.01),row(i,w,.01),.028)
    spans=max(2,round(axis.length/spacing))
    for i in np.round(np.arange(1,spans)*(len(t)-1)/spans).astype(int):
        for v in (-w*.53,w*.53):
            x,y,z=row(i,v,-.38)
            s.rod(g+'/Piers','Bay2 gravel',(x,y,.1),(x,y,z),min(.47,w*.14),8)
        rod(s,g+'/Piers','steel',row(i,-w*.82,-.56),row(i,w*.82,-.56),.24)
    return axis,axis.buffer(w,cap_style='flat'),[(*t[i],height[i]) for i in (0,-1)]

def trails(s,water,roads):
    # The three centre lines are tied to mapped abutments, including the curved
    # boardwalk on the south bank. Approach landings share the end elevations.
    bridges=[
        bridge(s,'Starlight bridge',[(24,-769.3),(28,-749),(43,-671),(58,-594),(68,-548)],11.35,1.47,'decking',30),
        bridge(s,'Double Curved Bridge',[(-127,-301),(-118,-308),(-103,-317),(-94,-327)],8.6,1.09,'granite',20),
        bridge(s,'South lake boardwalk',[(-298,-993),(-290,-974),(-276,-957),(-256,-944),(-235,-938),(-212,-938),(-192,-944),(-173,-956),(-165,-964)],4.55,.85,'decking',23)]
    bridge_area=sp.union_all([b[1] for b in bridges])
    g=LAND+'/Running loop'
    tracks=[
        [(68,-548),(45,-530),(19,-499),(3,-447),(-10,-423),(-42,-391),(-79,-368),(-94,-353),(-94,-327)],
        [(-127,-301),(-192,-284),(-261,-272),(-331,-266),(-394,-295),(-425,-341),(-447,-418),(-466,-479),(-478,-540),(-487,-598),(-520,-645),(-565,-689),(-610,-717),(-656,-752),(-670,-797),(-670,-855),(-656,-901),(-613,-964),(-566,-1006),(-490,-1018),(-434,-1030),(-350,-1040),(-302,-1033),(-247,-999),(-217,-976),(-148,-983),(-100,-985),(-68,-965),(-57,-902),(-34,-843),(-6,-794),(24,-769.3)]]
    routes=[curve(t,3.1) for t in tracks]
    links=[curve(t) for t in [
        [(-298,-993),(-313,-1006),(-303,-1034)],
        [(-165,-964),(-177,-974),(-211,-975)],
        [(-466,-479),(-448,-490),(-419,-502)],
        [(-482,-565),(-455,-571),(-438,-564)],
        [(-436,-377),(-410,-385),(-383,-391)],
        [(-243,-269),(-214,-240),(-192,-196),(-176,-137)],
        [(24,-769.3),(54,-765),(81,-771),(104,-778)],
        [(68,-548),(101,-555),(135,-564)]]]
    # Low footbridge carrying the run over the narrow southwest outlet.
    outlet=routes[1].intersection(sp.box(-653,-985,-598,-910))
    crossing=outlet.buffer(2.54,cap_style='flat').intersection(water.buffer(1.8))
    slab(s,LAND+'/Outlet bridge','gravel',crossing,1.06,1.61)
    for side in (-2.4,2.4):
        hand=outlet.offset_curve(side).intersection(water.buffer(1))
        for piece in sp.get_parts(hand):
            if piece.geom_type!='LineString':continue
            for a,b in zip(piece.coords,piece.coords[1:]):
                rod(s,LAND+'/Outlet bridge','steel',(*a,2.75),(*b,2.75),.083)
                rod(s,LAND+'/Outlet bridge','steel',(*a,1.6),(*a,2.75),.063)
    roads=roads.buffer(.5)
    pathguard=roads.union(bridge_area)
    # The coastal road and park lawn are the outer limits of the route.
    path=sp.union_all([line.buffer(2.52,quad_segs=5) for line in routes])
    path=path.difference(pathguard)
    flat(s,g,'curb',path,1.64)
    asphalt=sp.union_all([line.buffer(1.93) for line in routes]).intersection(path)
    flat(s,g,'track',asphalt,1.70)
    for line in routes:
        for f in (-1.68,1.68):
            stripe=line.offset_curve(f).buffer(.061,quad_segs=2).intersection(path)
            flat(s,g,'ivory',stripe,1.74)
    approaches=sp.union_all([line.buffer(2.03,quad_segs=4) for line in links]).difference(pathguard)
    flat(s,LAND+'/Spurs','granite',approaches,1.62)
    landings=[]
    for axis,deck,ends in bridges:
        for x,y,h in ends:
            pad=Point(x,y).buffer(6.55 if axis.length>180 else 4.75,quad_segs=10).difference(bridge_area)
            slab(s,LAND+'/Abutments','granite',pad,.26,h)
            landings.append([float(x),float(y),float(h)])
    return sp.union_all([path,approaches,bridge_area]),landings,dict(
        outlet_deck_m2=round(crossing.area,2), bridge_lengths_m=[round(b[0].length,2) for b in bridges],
        running_length_m=round(sum(r.length for r in routes)+bridges[0][0].length+bridges[1][0].length,1),
        path_road_overlap_m2=round(path.intersection(roads).area,3),
        track_water_overlap_m2=round(asphalt.difference(crossing).intersection(water).area,2))


def gardens(s,water,roads,plans):
    g=LAND+'/West amphitheatre'
    c=Point(-435,-532)
    def circle(r):return c.buffer(r,quad_segs=36)
    plaza=circle(61).difference(water).difference(roads)
    flat(s,g,'granite',plaza,1.565)
    flat(s,g,'turf',circle(22.6),1.59)
    for r in [23,29,34,55,58]:
        flat(s,g,'gravel',circle(r+.31).difference(circle(r-.31)).intersection(plaza),1.60)
    for i in range(6):
        radial=36.1+i*1.67
        for start,end in ((-98,-56),(-49,1),(7,48),(55,95)):
            pts=[(-435+radial*math.cos(t),-532+radial*math.sin(t)) for t in np.linspace(math.radians(start),math.radians(end),26)]
            arc=Line(pts)
            strip(s,g,'ivory',arc,1.5,1.70+i*.28)
            for a,b in zip(pts,pts[1:]):
                s.mesh(g,'Bay2 gravel',[(*a,1.55),(*b,1.55),(*b,1.7+i*.28),(*a,1.7+i*.28)],[(0,1,2,3)])
            if i in (2,5):strip(s,g,'decking',arc,.82,1.76+i*.28)
    for t in np.linspace(0,math.tau,25)[:-1]:
        x,y=math.cos(t),math.sin(t)
        strip(s,g,'gravel',Line([(-435+x*r,-532+y*r) for r in [23,34]]),.135,1.615)
    north=curve([(-397,-452),(-397,-417),(-389,-378),(-371,-349),(-344,-321),(-306,-303),(-270,-293),(-215,-301),(-151,-318),(-137,-313)],2.7)
    edge=north.buffer(16).difference(water).difference(roads)
    flat(s,LAND+'/North terraces','granite',edge,1.58)
    for r in (-12,-6,0,7,13):
        band=north.offset_curve(r).buffer(.23).intersection(edge)
        flat(s,LAND+'/North terraces','gravel',band,1.60)
    for d in np.arange(18,north.length-10,9):
        pt=north.interpolate(d)
        a=north.interpolate(d-.25);b=north.interpolate(d+.25)
        ang=math.atan2(b.y-a.y,b.x-a.x)
        stripe=Line([(pt.x+f*math.sin(ang),pt.y-f*math.cos(ang)) for f in [-15,15]])
        flat(s,LAND+'/North terraces','curb',stripe.buffer(.09).intersection(edge),1.61)
    # Stepped gardens follow the orthogonal platforms visible south of the plaza.
    stairs=[]
    for x,y,w,h in [(-443,-625,28,32),(-465,-665,22,33),(-485,-708,16,32),(-509,-743,23,30),(-540,-771,24,26)]:
        from shapely.affinity import rotate
        land=rotate(sp.box(x-w/2,y-h/2,x+w/2,y+h/2),-17,origin=(x,y)).difference(water).difference(roads)
        stairs.append(land)
        slab(s,LAND+'/West terraces','gravel',land,.36,1.58)
        flat(s,LAND+'/West terraces','decking',land.buffer(-.52),1.615)
        for n in range(-3,4):
            stripline=Line([(x+n*1.85-5,y-16),(x+n*1.85+5,y+16)])
            flat(s,LAND+'/West terraces','slat',stripline.buffer(.08).intersection(land),1.63)
        flat(s,LAND+'/West terraces','turf',land.buffer(-4),1.638)
    return sp.union_all([edge,plaza,*stairs])

def plant(s,base,changes,site,blockers):
    # The 25 triangles of an original schematic crown form a single tree.
    # Clip complete trees, including those over new paths, leaving other sectors intact.
    doc,blob=base
    canopy=next(m for m in doc['meshes'] if m['name']=='Landscape/Schematic tree canopy')
    removed=0
    for p in canopy['primitives']:
        xyz=_array(doc,blob,p['attributes']['POSITION'])
        idx=_array(doc,blob,p['indices']).reshape(-1,25,3)
        middle=xyz[idx].mean(axis=(1,2))
        discard=sp.contains_xy(site,middle[:,0],-middle[:,2])
        removed+=int(discard.sum())
        changes[p['indices']]=idx[~discard].tobytes()
    g=LAND+'/Groves'
    rnd=random.Random(682)
    existing=data('houhai/street-life.json.gz')['trees']
    tree_index=sp.STRtree([Point(x,y) for x,y,r in existing])
    allowed=site.difference(blockers)
    sp.prepare(allowed)
    band=sp.union_all([sp.box(-577,-1037,-48,-922),sp.box(-665,-968,-568,-764),
                       sp.box(-62,-985,117,-761),sp.box(-17,-493,132,-194),
                       sp.box(-492,-510,-397,-344),sp.box(-606,-751,-480,-581)])
    lawn=sp.union_all([Point(-247,-203).buffer(49),Point(-178,-132).buffer(38)])
    cells={}
    planted=[]
    for i in range(30600):
        x=rnd.uniform(-672,143);y=rnd.uniform(-1065,-95)
        if not sp.contains_xy(allowed,x,y) or sp.contains_xy(lawn,x,y):continue
        dense=sp.contains_xy(band,x,y)
        if not dense and rnd.random()>.27:continue
        r=rnd.uniform(2.1,5.35) if dense else rnd.uniform(1.85,3.72)
        u,v=int(x//12),int(y//12)
        if any(math.hypot(x-a,y-b)<(r+c)*(.89 if dense else 1.25)
               for j in range(u-1,u+2) for k in range(v-1,v+2) for a,b,c in cells.get((j,k),())):continue
        if not allowed.contains(Point(x,y).buffer(r+.33,quad_segs=4)):continue
        if len(tree_index.query(Point(x,y),predicate='dwithin',distance=r+2.85)):continue
        cells.setdefault((u,v),[]).append((x,y,r))
        planted.append((x,y,r))
        if len(planted)>=1460:break
    for i,(x,y,r) in enumerate(planted):
        h=r*rnd.uniform(1.31,1.78)
        rod(s,g,'twig',(x,y,.19),(x,y,h+.17),.058*r)
        k=5 if i%3 else 6
        tilt=rnd.uniform(-.22,.22)
        pts=[]
        for j,(rad,dz) in enumerate([(.43,-.45),(1,0),(.79,.62),(.26,1.01)]):
            for l in range(k):
                a=math.tau*(l+j*.22+i*.18)/k
                radius=r*rad*rnd.uniform(.84,1)
                pts.append((x+radius*math.cos(a)+dz*tilt*r,y+radius*math.sin(a),h+dz*r))
        faces=[(j*k+n,j*k+(n+1)%k,j*k+(n+1)%k+k,j*k+n+k) for j in range(3) for n in range(k)]
        faces.extend([tuple(reversed(range(k))),tuple(range(k*3,k*4))])
        m='bloom' if i%24==0 else 'grove'+str(rnd.randrange(6))
        s.mesh(g,'Bay2 '+m,pts,faces)
    return len(planted),removed

def facilities(s,plans):
    for k in PARK_IDS:
        g=LAND+'/Pavilions/'+k
        p=sp.orient_polygons(plans[k])
        if k in SHADE:
            # Fan roofs over the stairs, not solid five-metre buildings.
            a=p.centroid
            top=(a.x,a.y,5)
            rod(s,g,'steel',(a.x,a.y,1),top,.125)
            ring=[(x,y,3.65+.55*math.sin(i*2.7)) for i,(x,y) in enumerate(p.exterior.coords[:-1])]
            for i,q in enumerate(ring):
                r=ring[(i+1)%len(ring)]
                mid=((q[0]+r[0])/2,(q[1]+r[1])/2,min(q[2],r[2])-.32)
                s.mesh(g,'Bay2 sail',[top,q,mid,r],[(0,1,2),(0,2,3)])
                rod(s,g,'seam',top,q,.055)
        else:
            slab(s,g,'glaze',p.buffer(-.75,join_style='mitre'),.23,4.31)
            slab(s,g,'ivory',p,4.31,4.78)
            rim(s,g,p,4.78,'ivory',.26,.22)
            flat(s,g,'gravel',p.buffer(-2.3),4.81)
            for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
                for t in np.arange(0,1,1/max(1,round(math.dist(a,b)/3.4))):
                    x=a[0]*(1-t)+b[0]*t;y=a[1]*(1-t)+b[1]*t
                    rod(s,g,'ivory',(x,y,.4),(x,y,4.4),.133)

def build(s,base,replacements,plans):
    d=data('osm/district-refined.json.gz')
    bank=surface(d,'pond',PARK_LIMIT)
    streets=surface(d,'road',PARK_LIMIT).union(surface(d,'viaduct',PARK_LIMIT))
    water,delta=refresh_water(s,d,base,replacements,bank)
    park=Polygon([(-675,-1055),(-675,-739),(-575,-685),(-505,-590),(-462,-439),(-418,-302),
                  (-293,-110),(-90,-100),(134,-125),(144,-638),(51,-999),(-80,-1061)])
    track,ends,stats=trails(s,water,streets)
    plazas=gardens(s,water,streets,plans)
    facilities(s,plans)
    area=sp.box(*PARK_LIMIT)
    buildings=sp.union_all([p for p in plans.values() if area.intersects(p)])
    foot=surface(d,'path',PARK_LIMIT).union(surface(data('houhai/waterfront.json.gz'),'walk',PARK_LIMIT))
    forbidden=sp.union_all([water.buffer(1.5),buildings,streets.buffer(1.8),track,plazas,foot])
    trees,replaced=plant(s,base,replacements,park,forbidden)
    stats.update(trees=trees,prior_crowns=replaced,bank_change_m2=delta,landings=ends)
    return stats

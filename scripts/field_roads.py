"""Binhai crossings and two woodland edges. OFM ways plus the project's aerials.
Imagery cells 0_2, 1_2, 2_2 and 3_2; imagery dates unknown. All grades,
substructures, construction staging and planting edges are illustrative.
"""
from copy import deepcopy
from collections import Counter
import gzip,json
import numpy as np
import shapely as sp
from shapely.ops import substring
from atlas2_audit import shape
from city_detail import indexed
from detail_streets import active_plants
from photo_roads import SOURCE,WIDTH,deck,PREFIX,G
from road_axis import surface
from road_east import flat
from repair_axis import faces
from replace_mapped_parts import _array
from scene import Scene

GROUP='Streets/Binhai field crossings/'
ROADS='Streets/Road network'
PAINT='Streets/Road markings and furniture'
RESTORED='Streets/Shahexi interchange/Original edges'


class FieldScene(Scene):
    """Keep the crosshead, not just its column, off the retained carriageways."""
    roads=None

    def rod(self,group,mat,p0,p1,r,sides=5):
        if mat=='Binhai pier' and p0[2]==p1[2]:
            a,b=np.asarray(p0),np.asarray(p1)
            mid=(a+b)/2
            # Only shorten the ends facing a road. A circular keep-out around
            # the centre would also shorten caps parallel to the roadside.
            def end(vec):
                ray=sp.LineString([mid[:2],(mid+vec)[:2]])
                hit=ray.intersection(self.roads)
                if hit.is_empty:return mid+vec
                free=hit.distance(sp.Point(mid[:2]))-.14
                assert free>1.0,(group,mid,free)
                return mid+vec*free/ray.length
            p0,p1=end(a-mid),end(b-mid)
        super().rod(group,mat,p0,p1,r,sides)


def pavement(base,ground,bridge):
    """Additional flat carriageway patches, never the sloping tunnel mouths."""
    low=[ground];high=[bridge]
    for n,m,p in indexed(base):
        if n not in (RESTORED,'Streets/Binhai elevated ramps/Underpass',
                     'Streets/Surface survey/carriageway','Streets/Surface survey/busway',
                     'Streets/Binhai portals/Retained margins','Streets/Binhai portals/East/Surface circuit',
                     'Streets/Binhai portals/West/Surface junction','Streets/Lexin frontage'):continue
        if m not in ('Road surface','Bridge deck','Atlas street carriageway','Atlas street busway',
                     'East deck asphalt','Bay2 Portal road','Bay2 asphalt2','Bay2 Binhai edge patch 1933'):continue
        _,t,z=faces(base,p)
        assert np.allclose(z,1.23 if m=='Bridge deck' else G),(n,m,z.min(),z.max())
        (high if m=='Bridge deck' else low).extend(sp.polygons(t))
    return sp.union_all(low),sp.union_all(high)


def paint_groups(ix,v):
    # The source was cut by earlier road projects: some quads have only one
    # triangle left. Consecutive pairs no longer correspond to paint dashes.
    assert len(v)%4==0 and not np.any(np.ptp(ix//4,axis=1))
    keys,inv=np.unique(ix[:,0]//4,return_inverse=True)
    centres=v.reshape(-1,4,3)[keys].mean(1)[:,[0,2]]*[1,-1]
    return centres,inv


def approach_marks(s,net,ground):
    """Blend the four bridge lanes into the divided roads beyond the joints.
    Avoid mixing the dashes generated independently for slip and through ways.
    """
    zones=[]
    for name,(path,N,w,_,_,d) in net.items():
        for i,sign in ((0,-1),(-1,1)):
            tangent=np.array([N[i,1],-N[i,0]])*sign
            normal=N[i]
            # The loop curves away immediately at its north end; use the
            # individual mapped dashes there instead of a tangent extension.
            if name=='Loop' and i==-1:continue
            length=14 if name=='West' and i==0 else 25
            def pt(u,v):return path[i]+tangent*u+normal*v
            radius=w[i]/2+6
            zones.append(sp.Polygon([pt(-1,-radius),pt(-1,radius),pt(length,radius),pt(length,-radius)]))
            for side in [-1,1]:
                for station in range(4,length-3,12):
                    shift=side*w[i]/4
                    trace=sp.LineString([pt(station,shift),pt(station+5.2,shift)])
                    stripe=trace.buffer(.086,cap_style='flat').intersection(ground)
                    if stripe.area>.62:flat(s,GROUP+'Surface paint','Urban lane',stripe,G+.044)
    return sp.union_all(zones)


def align_paint(base,s,edits,net,footprint,keep,ground,bridge):
    paint={}
    axes=[sp.LineString(q[0]) for q in net.values()]
    tapers=approach_marks(s,net,ground)
    for area in (ground,bridge,footprint,keep):sp.prepare(area)
    for n,m,p in indexed(base):
        if n not in (PAINT,RESTORED) or m not in ('Urban lane','Urban crossing'):continue
        ix,t,_=faces(base,p)
        v=_array(*base,p['attributes']['POSITION'])
        if n==PAINT:
            centres,inv=paint_groups(ix,v)
        else:
            # This local patch was already triangulated by an earlier clipping pass.
            centres=t.mean(1);inv=np.arange(len(ix))
        points=t.mean(1)
        near=sp.contains_xy(footprint,*points.T)
        if m=='Urban lane':
            for j in np.flatnonzero(near & sp.contains_xy(keep,*points.T)):
                ctr=sp.Point(points[j]);line=min(axes,key=ctr.distance)
                at=line.project(ctr)
                along=np.subtract(line.interpolate(at+.12).coords[0],line.interpolate(max(0,at-.12)).coords[0])
                sides=np.diff(t[j][[0,1,2,0]],axis=0)
                dr=sides[np.linalg.norm(sides,axis=1).argmax()]
                if abs(along@dr)<.84*np.linalg.norm(along)*np.linalg.norm(dr):near[j]=False
            near|=sp.contains_xy(tapers,*points.T)
        replaced=np.zeros(len(centres),bool)
        np.logical_or.at(replaced,inv,near)
        delta=.044 if m=='Urban lane' else .062
        high=sp.contains_xy(bridge,*centres.T)
        low=sp.contains_xy(ground,*centres.T)&~high
        for matches,h in ((low,G),(high,1.23)):
            v[ix[matches[inv]].ravel(),1]=h+delta
        # Clip straddling paint to the road at the correct level, including the
        # three cut edges of the map. Never extend asphalt outside the survey.
        tris=sp.polygons(t)
        whole=(low[inv]&sp.covers(ground,tris)&~sp.intersects(bridge,tris)) | (high[inv]&sp.covers(bridge,tris))
        partial=~(whole|replaced[inv])
        trimmed=0
        for j in np.flatnonzero(partial):
            tri=tris[j]
            upper=tri.intersection(bridge);lower=tri.difference(bridge).intersection(ground)
            if upper.area+lower.area<1.e-6:
                trimmed+=1
                continue
            for a,h in ((lower,G),(upper,1.23)):
                if a.area>1.e-6:flat(s,GROUP+'Surface paint',m,a,h+delta)
        retain=whole&~replaced[inv]
        assert np.all(np.ptp(v[ix[retain],1],axis=1)<1.e-5)
        edits[p['indices']]=ix[retain].tobytes()
        acc=base[0]['accessors'][p['attributes']['POSITION']]
        acc['min']=v.min(0).tolist();acc['max']=v.max(0).tolist()
        key=m if n==PAINT else 'Shahexi '+m
        paint[key]=dict(screened=len(centres),replacedOnDeck=int(sum(replaced)),
                        matched=int(np.count_nonzero((low|high)&~replaced)),
                        edgeTriangles=int(sum(partial)),outsideTriangles=trimmed)
    return paint


def profile(data,ids,approaches,distances,rise,runup,runout):
    def way(i):return sp.from_wkb(data[i-1][3])
    def extend(seq):
        a,b,c=map(way,seq);start,end=distances
        return sp.LineString(list(substring(a,-start,a.length).coords)[:-1]+list(b.coords)+list(substring(c,0,end).coords)[1:])
    i,j=ids; a,b,c,e=approaches
    assert all(data[k-1][2].get('brunnel')=='bridge' for k in ids)
    # Both directions share a section. Interpolate along the two mapped
    # carriageways separately to avoid overlapping half-decks on the bend.
    first=extend((a,i,b))
    left=sp.LineString(list(substring(way(e),0,distances[0]).coords)[::-1][:-1]+list(way(j).coords)[::-1]+list(substring(way(c),-distances[1],way(c).length).coords)[::-1][1:])
    t=np.linspace(0,1,int(first.length/1.6)+2)
    xy=lambda l:sp.get_coordinates(sp.line_interpolate_point(l,t,normalized=True))
    p,q=xy(first),xy(left)
    path=(p+q)*.5
    for _ in range(4):path[1:-1]=(2*path[1:-1]+path[2:]+path[:-2])*.25
    delta=np.gradient(path,axis=0);N=np.column_stack([-delta[:,1],delta[:,0]])
    N/=np.linalg.norm(N,axis=1)[:,None]
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    total=d[-1];width=WIDTH[data[i-1][2]['class']]
    full=np.sum((q-p)*N,axis=1)+width
    assert min(full)>width+6
    width=np.minimum(full,17.6 if i==1076 else 20.)+(full-np.minimum(full,17.6 if i==1076 else 20.))*np.clip(1-np.minimum(d,total-d)/25,0,1)
    z=G+rise*np.minimum(1,np.minimum(d/runup,(total-d)/runout))
    return (path,N,width,z,4,d),[first,left]


def survey(data,ground,bridges):
    # Count only vehicle ways; a mapped bridge over a canal is not by itself
    # evidence of a missing viaduct. Leave uncertain crossings for inspection.
    checks=[]
    for i,(kind,fid,attrs,wkb) in enumerate(data,1):
        if kind!='transportation' or attrs.get('brunnel')!='bridge' or attrs.get('class') not in WIDTH or attrs['class']=='path':continue
        geom=sp.from_wkb(wkb)
        checks.append([i,fid,round(geom.length,1),round(geom.intersection(ground).length,1),round(geom.intersection(bridges).length,1)])
    return checks


def verges(base,s,old,edits):
    # Do not convert the real construction yard or the clearing to a forest.
    # North-up registration: world origin (113.946,22.5192). Stay below the
    # paths and above the cut-off mapped woodland polygons.
    land='Landscape/Binhai verge study/'
    grass=s.mat('Field / meadow','9da76b');earth=s.mat('Field / clearing','c8aa82')
    sieve=s.mat('Field / forest margin','81935d');lot=s.mat('Field / yard','bcb09c')
    darker=s.mat('Field / work bed','a7947c');edge=s.mat('Field / border','ddd2bc')
    patch=sp.Polygon([(-922,638),(-792,642),(-790,690),(-805,697),(-820,693),(-835,698),(-856,694),(-880,700),(-913,691)])
    patch=patch.difference(old.buffer(.65,quad_segs=3))
    yard=sp.Polygon([(-907,641),(-800,644),(-799,657),(-801,684),(-814,687),(-880,685),(-894,689),(-908,682)]).intersection(patch).buffer(-2).buffer(2,quad_segs=3)
    surface(s,land+'Work yard',sieve,patch,.40)
    surface(s,land+'Work yard',lot,yard,.48)
    # Four existing small buildings stay in the yard; exclude those footprints
    # from paved access strips and the darker construction foundation.
    small=sp.union_all([shape(base[0]['extras']['footprints'][k]) for k in ['G1098','G1497','G2363','G2364']])
    bed=sp.box(-873,657,-843,681).intersection(yard).difference(small.buffer(1))
    surface(s,land+'Work yard',darker,bed,.54)
    surface(s,land+'Work yard',edge,bed.difference(bed.buffer(-.85)),.58)
    access=sp.LineString([(-904,652),(-880,652),(-848,650),(-822,650),(-804,651),(-804,676)]).buffer(2.1,quad_segs=4)
    surface(s,land+'Work yard',edge,access.intersection(yard).difference(small),.61)
    # Remove the artificial 90 degree notch along the woodland on the golf side.
    blend=sp.Polygon([(1301,597),(1320,604),(1332,594),(1347,595),(1360,584),(1379,577),(1398,574),(1409,561),(1407,541),(1393,526),(1378,518),(1351,524),(1347,509),(1350,487),(1339,471),(1309,480),(1300,515)]).difference(old.buffer(1.25,quad_segs=3))
    woods=sp.Polygon([(1308,601),(1353,603),(1387,581),(1405,562),(1391,556),(1372,566),(1353,570),(1339,582),(1326,579),(1312,586)])
    opening=sp.Polygon([(1337,575),(1351,574),(1364,566),(1377,570),(1393,559),(1395,546),(1387,542),(1382,532),(1360,526),(1340,531),(1342,546),(1340,557),(1321,558),(1333,564)]).buffer(-2.2).buffer(2.2,quad_segs=4).intersection(blend)
    surface(s,land+'Golf verge',grass,blend,.395)
    surface(s,land+'Golf verge',sieve,woods.intersection(blend),.42)
    surface(s,land+'Golf verge',earth,opening,.47)
    counts=Counter()
    # Grouped tree geometry has independent stem and crown buffers. Reassign
    # the same trees to the forest edge instead of dropping one half of them.
    moves=[]
    for n,m,p in indexed(base):
        if not n.startswith('Landscape/Registered tree cover/') or not m.endswith('trunks'):continue
        xy,_=active_plants(base,p,6,18)
        moves.extend(xy[sp.contains_xy(opening,*xy.T)])
    # Deterministic spacing on both sides, no crowns transplanted onto a road.
    locations=[(1320,584),(1328,579),(1335,586),(1317,571),(1320,552),(1326,545),(1327,516),(1320,506),(1328,493),(1334,481),(1334,559),(1319,542),(1315,531),(1324,566),(1330,536),(1320,518),(1335,518),(1327,573),(1330,505),(1332,550),(1330,562)]
    locations=[a for a in locations if old.distance(sp.Point(a))>4.5 and opening.distance(sp.Point(a))>3]
    assert len(locations)>=len(moves),(len(locations),len(moves))
    for n,m,p in indexed(base):
        if not n.startswith('Landscape/Registered tree cover/') or not moves:continue
        stem=m.endswith('trunks');width=6 if stem else 14
        xy,ix=active_plants(base,p,width,18 if stem else 72)
        v=_array(*base,p['attributes']['POSITION']).reshape(-1,width,3)
        for origin,dest in zip(moves,locations):
            affected=np.flatnonzero(np.linalg.norm(xy-origin,axis=1)<.015)
            if not len(affected):continue
            k=ix[affected[0],0]//width
            v[k,:,0]+=dest[0]-origin[0];v[k,:,2]-=dest[1]-origin[1]
            counts[stem]+=len(affected)
        if counts[stem]:
            acc=base[0]['accessors'][p['attributes']['POSITION']];acc['min']=v.min((0,1)).tolist();acc['max']=v.max((0,1)).tolist()
    assert counts[True]==counts[False]==len(moves)
    return dict(yard=round(yard.area),clearing=round(opening.area),treesShifted=len(moves))


def review(doc,b,s):
    base=(doc,b);data=json.loads(gzip.decompress(SOURCE.read_bytes()))
    def way(i):return sp.from_wkb(data[i-1][3])
    def mask(i):return way(i).buffer(WIDTH[data[i-1][2]['class']]/2,quad_segs=3)
    # The south ramp of the loop starts on two long secondary ways. Extend
    # to the next unbranched section to clear the existing glazed portal.
    def joined(i,j):return sp.LineString(list(way(i).coords)[:-1]+list(way(j).coords))
    for i,j in [(926,944),(943,939)]:data.append(['transportation',0,{'class':'secondary'},sp.to_wkb(joined(i,j),hex=True)])
    plans={
        'Loop':((1076,1077),(len(data)-1,902,901,len(data)),(111.,24.),9.35,180.,172.),
        'West':((1081,1082),(990,968,1008,995),(23.,32.),6.86,111.,117.),
        'East':((1080,1089),(967,1006,988,970),(30.,27.),7.05,142.,142.)}
    transverse={'Loop':[746,822,993,1021,1024,1031],'West':[769,770,1009,1029,1033,1026,984],'East':[751,753,983,985,1025,1028]}
    for key in ('Binhai asphalt','Binhai barrier','Binhai soffit','Binhai cap','Binhai beam','Binhai pier','Binhai paint','Road surface','Bridge deck','Urban lane','Urban crossing'):
        mat=next(m for m in doc['materials'] if m['name']==key)
        s.materials[key]=deepcopy(mat);s.materials['East deck '+key]=deepcopy(mat)
    net={};roads=[];bins={};stats={};edits={}
    for name,args in plans.items():
        net[name],axes=profile(data,*args)
        roads.extend(line.buffer(WIDTH[data[args[0][0]-1][2]['class']]/2+.15,cap_style='flat',quad_segs=4) for line in axes)
        bins[name]=sp.union_all([mask(k) for k in transverse[name]])
    footprint=sp.union_all(roads);keep=sp.union_all(list(bins.values()))
    cut=footprint.difference(keep)
    # Cut the old pavement up to the actual transverse joint, not the two
    # staggered ends of the separately mapped road centrelines. Retain the
    # outboard asphalt beside the taper for roughly one deck width.
    ends=[]
    for name,(path,N,w,z,_,d) in net.items():
        lip=sp.Polygon(np.vstack([path+N*w[:,None]*.5,(path-N*w[:,None]*.5)[::-1]]))
        assert lip.is_valid
        for i,sign in ((0,-1),(-1,1)):
            across=N[i]*w[i]*.5
            out=np.array([N[i,1],-N[i,0]])*sign
            l,r=path[i]-across,path[i]+across
            apron=sp.Polygon([l,r,r+out*2,l+out*2])
            ends.append(apron)
            window=sp.Point(path[i]).buffer(w[i]*.95)
            cut=cut.difference(window.difference(lip))
            footprint=footprint.difference(window.difference(lip))
    old={};ground=[]
    for n,m,p in indexed(base):
        if n!=ROADS or m not in ('Road surface','Bridge deck'):continue
        ix,t,z=faces(base,p);tris=sp.polygons(t);old[m]=sp.union_all(tris)
        zone=cut if m=='Road surface' else footprint.buffer(.35)
        sp.prepare(zone);hit=sp.intersects(zone,tris)
        edits[p['indices']]=ix[~hit].tobytes()
        for j in np.flatnonzero(hit):
            flat(s,GROUP+'Landings',m,tris[j].difference(zone),float(z[j,0]))
        if m=='Road surface':ground.append(old[m].difference(zone))
    ground=ground[0];bridge=old['Bridge deck'].difference(footprint.buffer(.35))
    for apron in ends:
        patch=apron.difference(ground).difference(bridge)
        surface(s,GROUP+'Landings','Road surface',patch,G)
        ground=ground.union(patch)
    ground,bridge=pavement(base,ground,bridge)
    keepout=sp.box(-1950,300,-400,905)
    s.roads=sp.union_all([a.intersection(keepout) for a in (ground,bridge)]).buffer(.70)
    for name,(path,N,w,z,_,d) in net.items():
        # Allow piers only on the land between carriageways, not over the roof.
        avoid=bins[name].buffer(2.4)
        if name=='Loop':avoid=avoid.union(sp.box(-1055,564,-810,589))
        supports=deck(s,name,net,avoid)
        g=GROUP+name;s.groups[g]=s.groups.pop(PREFIX+name)
        for i in range(len(path)-1):
            if z[i]<G+.3 or z[i+1]<G+.3:continue
            s.rod(g,'Binhai barrier',(*path[i],z[i]+.24),(*path[i+1],z[i+1]+.24),.265,6)
        crossing=sp.intersects(sp.points(path),bins[name].buffer(1.65))
        clearance=float(min(z[crossing])-G-1.24)
        slope=float(max(abs(np.diff(z)/np.diff(d))))
        stats[name]=dict(ids=[data[i-1][1] for i in plans[name][0]],supports=supports,
                         length=round(d[-1],1),maxGrade=round(slope,4),minClearance=round(clearance,2))
        if name=='Loop':
            above=(path[:,1]>563)&(path[:,1]<590)
            stats[name]['portalGap']=round(float(min(z[above])-8.34-1.24),2)
            assert stats[name]['portalGap']>.2,stats
        print(name,stats[name],flush=True)
        assert supports and slope<.065 and clearance>4.6 and np.isclose(z[[0,-1]],G).all(),stats
    paint=align_paint(base,s,edits,net,footprint,keep,ground,bridge)
    surveyWays=survey(data,old['Road surface'],old['Bridge deck'])
    stats['paint']=paint;stats['vehicleWays']=surveyWays
    stats['verges']=verges(base,s,old['Road surface'],edits)
    stats['basis']='OFM、Esri World Imagery 0_2至3_2。滨海大道三处跨线按桥梁标记和航片复原；坡度、净空、支承位置及林缘、裸地和施工铺装为估绘。影像日期未核实。其余桥梁只作筛查。'
    doc['extras']['fieldRoads']=stats
    print('Vehicle bridge traces',len(surveyWays),paint,stats['verges'],flush=True)
    return edits


def validate(base):
    """Measure exported faces, not the working 2-D cut masks."""
    decks=[];supports=[];marks=[];low=[];high=[]
    for n,m,p in indexed(base):
        if not (n.startswith(GROUP) or n in (ROADS,PAINT,RESTORED)):continue
        ix,t,z=faces(base,p)
        if m in ('Road surface','Bridge deck'):
            (low if m=='Road surface' else high).extend(sp.polygons(t))
        if m=='Binhai pier':supports.extend(sp.polygons(t))
        if m=='Binhai asphalt':
            ends=np.unique(t[np.isclose(z,G)],axis=0)
            assert len(ends)==4
            for anchor in (t[0,0],t[-1,0]):
                at=ends[np.linalg.norm(ends-anchor,axis=1)<32]
                assert len(at)==2
                decks.append(sp.LineString(at))
        if m in ('Urban lane','Urban crossing'):
            assert (np.ptp(z,axis=1)<.0001).all(),(n,m)
            marks.append((m,t,z[:,0]))
    ground,bridge=pavement(base,sp.union_all(low),sp.union_all(high))
    road=sp.union_all([ground,bridge]);caps=sp.union_all(supports)
    intrusion=round(caps.intersection(road).area,5)
    assert intrusion==0,intrusion
    joints=[round(section.difference(ground.buffer(.002)).length,4) for section in decks]
    assert len(joints)==6 and max(joints)<.01,joints
    sp.prepare(ground);sp.prepare(bridge)
    checked=0
    for m,t,z in marks:
        delta=.044 if m=='Urban lane' else .062
        for h,paved in ((G,ground),(1.23,bridge)):
            hit=np.isclose(z,h+delta)
            points=t[hit].mean(1)
            outside=~sp.contains_xy(paved,*points.T)
            if outside.any():
                gap=sp.distance(paved,sp.points(points[outside]))
                assert max(gap)<.002,(m,max(gap))
            checked+=int(hit.sum())
    assert checked==sum(len(t) for _,t,_ in marks) and checked>80000
    return dict(flatPaintTriangles=checked,jointGapsM=joints,pierOverlapM2=intrusion)

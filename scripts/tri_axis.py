"""Register Super Campus to the actual DJI court in the delivered model."""
import numpy as np
import shapely as sp
from city_detail import indexed
from replace_mapped_parts import _array
from super_campus import AXIS
from hq_site_streets import surfaces
import dji_atlas as dj

ROAD=surfaces()[1]
SITE=sp.Polygon([dj.xyz(*dj.plan(x,y),0)[:2] for x,y in
                 [(252,244),(1041,244),(979,702),(212,702),(212,290)]])
END=sp.Point(2249.7146,648.0007).buffer(4.99999)
PAVED=ROAD.union(END)
CROSSING=AXIS+'/Forest and crossings/Crossing/Arts west'


def register(doc,b,s):
    # Bring the lawn, seating, pond and paths in together. Keep the east
    # interface, the two northern crossings and the other parks fixed.
    def shift(x,y):
        taper=np.clip((2336-x)/86,0,1)*np.clip((736-y)/75,0,1)
        return np.where(y<=736,25.5*taper,0)

    def face(g,m,p,z):
        for t in sp.get_parts(sp.constrained_delaunay_triangles(p)):
            if t.area>.0001:
                q=sp.orient_polygons(t).exterior.coords
                s.mesh(g,m,[(x,y,z) for x,y in list(q)[:3]],[(0,1,2)])

    # The old sidewalk at the T junction continued across the side street.
    # Recut that strip against the exact paved polygon at its original level.
    street='Streets/HQ site alignments/'
    junction=street+'Baishi junction'
    surf={m:p['material'] for n,m,p in indexed((doc,b)) if n.startswith(street)}
    for m in ['Bay2 roadGrey','Bay2 lineWhite','Bay2 roadside']:
        s.materials[m]=doc['materials'][surf[m]]
    replacements={}
    moved=0
    for n,m,p in indexed((doc,b)):
        if n.startswith(street) and m=='HQ proposed carriageway':
            p['material']=surf['Bay2 roadGrey']
            v=_array(doc,b,p['attributes']['POSITION'])
            v[:,1]=1.84
            doc['accessors'][p['attributes']['POSITION']].update(min=v.min(0).tolist(),max=v.max(0).tolist())
        if n.startswith(street) and m=='Bay2 roadside':
            v=_array(doc,b,p['attributes']['POSITION'])
            ix=_array(doc,b,p['indices']).reshape(-1,3)
            t=v[ix][:,:,[0,2]]*[1,-1]
            zone=ROAD.buffer(.04)
            cut=sp.intersects(sp.polygons(t),zone)
            replacements[p['indices']]=ix[~cut].tobytes()
            for a,idx in zip(t[cut],ix[cut]):
                face(junction,m,sp.Polygon(a).difference(zone),float(v[idx,1].max()))
        if not n.startswith(AXIS):continue
        v=_array(doc,b,p['attributes']['POSITION'])
        if (-v[:,2]).min()>740:continue
        ix=_array(doc,b,p['indices']).reshape(-1,3)
        if n==CROSSING:
            # This former zebra crossing lay below the street surface. The
            # shifted path now rounds the bend outside the carriageway.
            replacements[p['indices']]=b''
            continue
        if n==AXIS and m=='Bay2 grassland':
            south=(-v[ix,2]).max(1)<740
            orig=sp.union_all(sp.polygons(v[ix[south]][:,:,[0,2]]*[1,-1]))
            boundary=sp.Polygon([(2224,462),(2245.2,626.5),(2249.5,736),(2420,736),(2420,462)])
            grass=orig.intersection(boundary).difference(PAVED.buffer(1.41))
            replacements[p['indices']]=ix[~south].tobytes()
            s.materials[m]=doc['materials'][p['material']]
            face(AXIS+'/Registered south garden',m,grass,1.91)
            continue
        if n==AXIS+'/Canopy':
            trees=ix.reshape(-1,(20 if m=='Bay2 stem' else 54)*3)
            pts=v[trees].mean(axis=1)
            offsets=shift(pts[:,0],-pts[:,2])
            # Do not deform crowns. Each crown and trunk has its own vertices.
            dx=np.zeros(len(v))
            dx[trees]=offsets[:,None]
            if m=='Bay2 stem':moved=int((offsets>.01).sum())
        else:
            dx=shift(v[:,0],-v[:,2])
        if not np.any(dx):continue
        v[:,0]+=dx
        a=doc['accessors'][p['attributes']['POSITION']]
        a['min']=v.min(0).tolist()
        a['max']=v.max(0).tolist()

    # Mark the same carriageway at both ends. Close the traced stub with
    # a rounded kerb and link the pedestrian pavement back to the footpath.
    for i in range(20):
        x=2078+i*8.05
        y=631.823+(x-2059.835)*.00739
        face(junction,'Bay2 lineWhite',sp.box(x,y-.097,x+3.15,y+.097),1.902)
    for i in range(10):
        y=627.37+i*.97
        face(junction,'Bay2 lineWhite',sp.box(2067.4,y,2070.6,y+.47),1.902)
    cap=END.difference(ROAD)
    face(junction,'Bay2 roadGrey',cap,1.84)
    street_area=PAVED
    walk=street_area.buffer(1.44).difference(street_area).intersection(sp.box(2065.9,620,2261,657))
    face(junction,'Bay2 roadside',walk,1.938)
    # Connect the displaced branches on the east side of the bend. Keep
    # the east side of the road accessible, without paving over the parcel.
    path=sp.LineString([(2258.8,620),(2260.8,624.9),(2262.2,628.5),(2262.8,632),
                        (2262.5,636),(2260.6,642.8),(2262.4,646),(2265.5,649.3),
                        (2270.3,651.5)]).buffer(2.03)
    link=sp.LineString([(2254.98,649.3),(2257.3,648.5),(2261,646.1),(2263,646.1)]).buffer(1.64)
    g=AXIS+'/Registered south garden'
    trail=s.mat('Park / warm footpath','e0d5bd',.045,.71)
    path=path.union(link).difference(street_area.buffer(.42))
    face(g,trail,path,2.084)
    return replacements,dict(movedTrees=moved,siteArea=round(SITE.area,2))


def overlap(doc,b):
    patches=[]
    # Include the rounded termination where present, and track the entire
    # southern garden against both parcel and road, including raised objects.
    area=ROAD
    if any(n['name']=='Baishi junction' for n in doc['nodes']):
        area=PAVED
    for n,m,p in indexed((doc,b)):
        if not n.startswith(AXIS):continue
        v=_array(doc,b,p['attributes']['POSITION'])
        if (-v[:,2]).min()>740:continue
        ix=_array(doc,b,p['indices']).reshape(-1,3)
        tri=v[ix][:,:,[0,2]]*[1,-1]
        t=tri[(tri[:,:,0].min(1)<2257)&(tri[:,:,1].min(1)<655)]
        polys=sp.polygons(t)
        polys=polys[sp.area(polys)>1.e-6]
        if len(polys):
            parts=sp.intersection(polys,sp.union_all([SITE,area]))
            patches.extend(parts[~sp.is_empty(parts)])
    p=sp.union_all(patches)
    return dict(djiM2=round(p.intersection(SITE).area,4),roadM2=round(p.intersection(area).area,4))

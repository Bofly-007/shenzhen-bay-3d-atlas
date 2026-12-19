"""Reconcile the CITIC and CMB forecourts with the planned street corridor."""
from array import array
import numpy as np
import shapely as sp
from shapely.geometry import box, LineString, Point
from scipy.spatial import cKDTree
from atlas2_audit import ROOT, MODEL
from build_directory_atlas import read_glb, write_glb, combine
from city_detail import indexed
from scene import Scene
from replace_mapped_parts import _array
from repair_axis import footprint, faces
from road_axis import path, union, surface

WORK=ROOT/'dist/roads/citic'
PARK='Landscape/Shenwan west study/'
BANK='Landscape/Bank courts'
COURT=BANK+' trees'
STREET='Streets/HQ site alignments/Mapped construction corridors'
J='Streets/HQ site alignments/CITIC plan street'
G='Landscape/CITIC pedestrian links'
X=1899.86145
ZONE=box(X-4,461,X+4,736)
SIDE=box(X,628.576,1920,635.07)
ROAD=ZONE.union(SIDE)
STRIP=ZONE.buffer(1.56,cap_style='flat').intersection(box(1880,461,1910,736))
CROSS=[470.2,550.2,623.4,680.6,731.4]


def shift_trees(base,avoid):
    result={}
    for group in (COURT,PARK+'Groves'):
        tree={}
        for n,m,p in indexed(base):
            if n!=group or m not in ['Bay2 stem','Bay2 dark','Bay2 leaf','Bay2 crown']:continue
            ix=_array(*base,p['indices']).reshape(-1,(20 if m=='Bay2 stem' else 54)*3)
            v=_array(*base,p['attributes']['POSITION'])
            centres=v[ix].mean(1)[:,[0,2]]*[1,-1]
            tree[m]=p,ix,v,centres
        xy=tree['Bay2 stem'][-1]
        match=cKDTree(xy)
        moved=xy.copy()
        if group==COURT:
            area=footprint(base,lambda n,m:n==BANK and m=='Bay2 courtLeaf').intersection(
                union(box(1847,466,1893,732),box(1908,467,1916,733),box(1779,465,1790,731)))
        else:
            area=footprint(base,lambda n,m:n==group and m=='Bay2 AvenueLeaf').intersection(box(1702,478,1768,730))
        area=area.buffer(-1.36).difference(avoid.buffer(2.13)).difference(ROAD.buffer(4.55))
        sp.prepare(area)
        for i,pt in enumerate(xy):
            if pt[1]<460 or pt[1]>737:continue
            if ROAD.distance(Point(pt))>3.84 and avoid.distance(Point(pt))>1.45:continue
            for radius in np.arange(1.,75.,1.18):
                ang=np.linspace(0,np.pi*2,83,endpoint=False)
                cand=pt+radius*np.c_[np.cos(ang),np.sin(ang)]
                good=cand[sp.contains_xy(area,*cand.T)]
                if not len(good):continue
                d=cKDTree(moved).query(good)[0]
                pick=d.argmax()
                if d[pick]<4.6:continue
                moved[i]=good[pick]
                break
        delta=moved-xy
        for p,idx,v,ctr in tree.values():
            dist,lookup=match.query(ctr)
            assert dist.max()<.3
            v[idx,0]+=delta[lookup,0,None]
            v[idx,2]-=delta[lookup,1,None]
            base[0]['accessors'][p['attributes']['POSITION']].update(min=v.min(0).tolist(),max=v.max(0).tolist())
        result[group]=int(np.sum(np.linalg.norm(delta,axis=1)>.01))
    return result


def apply(doc,b):
    WORK.mkdir(exist_ok=True,parents=True)
    if not isinstance(b,bytearray):b=bytearray(b)
    base=doc,b
    s=Scene()
    replace={}
    roadmat=next(p['material'] for n,m,p in indexed(base) if n==STREET and m=='Bay2 roadGrey')
    # The lane is exactly eight metres wide at the two edges where it was
    # clipped by the old court. Re-use those endpoints, retaining both stubs.
    paths=union(path(4.65,(1888.3,550.3),(1899.8,550.2),(1911.3,547.8)),
                path(4.5,(1891,474.1),(1895.1,470.6),(1902,470.1),(1909,468.1)),
                path(4.4,(1888,623.4),(1905,623.4)),
                path(4.5,(1887,731.4),(1905,731.4)),
                path(5.1,(1889,679.2),(1899.8,680.6),(1913,682.3)))
    # Keep the existing park paths. The detached east ends now meet a
    # continuous western promenade outside the finance centre's footprint.
    park=union(path(4.2,(1771.9,459.6),(1771.9,533),(1768.3,601),(1773.9,680),(1778.8,737)),
               path(3.55,(1753.3,688.9),(1762.6,695.7),(1775.6,703.6)),
               path(3.65,(1756,657.7),(1761.5,664.4),(1769.7,667),(1779.2,667.0)),
               path(3.58,(1755,591.2),(1759.3,587.2),(1768.2,584.5),(1789.1,584.2)),
               path(4.64,(1772,479),(1783,479)),
               path(5.25,(1698.2,460),(1698.2,477.5)),
               path(5.15,(1704.6,477.6),(1701.2,471.3),(1698.1,467.1)),
               path(3.8,(1692.95,460),(1692.95,477)),
               path(4.8,(1696.2,729),(1696.1,737.8)))
    path_zone=paths.difference(ROAD)
    for n,m,p in indexed(base):
        if m in ('Urban station trim','Urban bus shelter roof'):
            ai=p['attributes']['POSITION']
            v=_array(doc,b,ai)
            hit=(abs(v[:,0]-1898.85)<.72)&(abs(v[:,2]+458)<1.6)
            if hit.any():
                v[hit,0]-=4.10
                doc['accessors'][ai].update(min=v.min(0).tolist(),max=v.max(0).tolist())
        if n==STREET or n==BANK or n==PARK+'Slow streets':
            s.materials.setdefault(m,doc['materials'][p['material']])
        if m=='Atlas street planned':
            ix,t,z=faces(base,p)
            c=t.mean(1)
            hit=(c[:,0]>1895)&(c[:,0]<1905)&(c[:,1]>626)&(c[:,1]<638)
            if hit.any():replace[p['indices']]=ix[~hit].tobytes()
        if n==BANK and m in ('Bay2 paver','Bay2 courtLeaf','Bay2 path'):
            mask=ZONE
            if m=='Bay2 courtLeaf':mask=union(STRIP,paths,park)
        elif n==STREET and m in ('Bay2 roadside','Bay2 roadGrey'):
            mask=ZONE
        else:continue
        ix,t,z=faces(base,p)
        hit=sp.intersects(sp.polygons(t),mask)
        replace[p['indices']]=ix[~hit].tobytes()
        for q,h in zip(t[hit],z[hit]):
            surface(s,G,m,sp.Polygon(q).difference(mask),float(h[0]))
    # Ramp the surface to the two original curb elevations.
    def level(y):
        return 1.04+.805*max(0,min(1,(y-461)/18,(736-y)/18))
    for a,b0 in ((461,479),(479,718),(718,736)):
        surface(s,J,'Bay2 roadGrey',box(X-4,a,X+4,b0),lambda x,y:level(y))
    paint=union(*(box(X-.102,y,X+.102,y+3.28) for y in np.arange(465,731,8)
                  if not 625<y<637 and all(abs(y+1.64-stop)>5.3 for stop in CROSS)))
    for y in CROSS:
        paint=paint.union(union(*(box(X-3.67+i,y-1.76,X-3.21+i,y+1.76) for i in range(8))))
    surface(s,J,'Bay2 lineWhite',paint,lambda x,y:level(y)+.067)
    bordering=STRIP.difference(ROAD.buffer(.002))
    surface(s,J,'Bay2 roadside',bordering,1.89)
    surface(s,G,'Bay2 path',path_zone,1.93)
    surface(s,G,'Bay2 AvenueWalk',park,2.044)
    moved=shift_trees(base,union(park,path_zone,STRIP))
    for batches in s.groups.values():
        for batch in batches.values():
            pts=np.asarray(batch.p,dtype='f').reshape(-1,3)
            ix=np.asarray(batch.i).reshape(-1,3)
            t=pts[ix].astype(float)
            good=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-8
            batch.i=array('I',ix[good].ravel())
    tile=WORK/'west.glb'
    stats=s.save(tile)
    result=combine(base,read_glb(tile),replace,replace_paths=set())
    geo=footprint(result,lambda n,m:n in (J,STREET,G) and m=='Bay2 roadGrey')
    stems=footprint(result,lambda n,m:n in (COURT,PARK+'Groves') and m=='Bay2 stem')
    walk=footprint(result,lambda n,m:n in (PARK+'Slow streets',BANK,G) and m in ('Bay2 path','Bay2 AvenueWalk'))
    route=LineString([(X,461),(X,736)]).union(LineString([(X,631.824),(1918,631.824)]))
    audit=dict(streetWidthM=8,streetLengthM=275,treeMoves=moved,stats=stats,
               roadBreakM=round(route.difference(geo.buffer(.003)).length,4),
               roadTreeOverlap=round(geo.intersection(stems).area,4),
               trailTreeOverlap=round(park.union(path_zone).intersection(stems).area,4),
               walkRoadOverlap=round(walk.intersection(ZONE).area,4),
               estimate='按地面规划路三处断面和总部总图重接支路。以建成情景为准。过街、园路、栽植和新旧路面坡度为估绘。',
               source='https://toutiao.szhome.com/detail/392228.html')
    print('CITIC',audit,flush=True)
    result[0]['extras']['roadCitic']=audit
    return result


if __name__=='__main__':
    write_glb(WORK/MODEL,*apply(*read_glb(ROOT/'dist/tri/edition'/MODEL)))

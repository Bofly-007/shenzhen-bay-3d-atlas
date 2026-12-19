"""Connect the three central park sections to adjacent pedestrian entrances.

The concept establishes circulation and diagonal links. The alignments and
grade transitions below are estimates constrained by existing GLB geometry.
"""
from array import array
import numpy as np
import shapely as sp
from shapely.geometry import box, LineString, Point, Polygon
from scipy.spatial import cKDTree
from atlas2_audit import ROOT, MODEL
from build_directory_atlas import read_glb, write_glb, combine
from city_detail import indexed
from scene import Scene
from replace_mapped_parts import _array
from repair_axis import footprint, faces, G
from tri_axis import AXIS, PAVED, SITE, overlap
from talent_park import curve

WORK=ROOT/'dist/roads/axis'
WALK=G+'Paths'
CIVIC=AXIS.rsplit('/',1)[0]
JOIN=AXIS+'/Registered south garden'
REVIEW=G+'Street connections'
CROSSINGS=[(2307,736,775,7.25),(2367,736,775,4.5),
           (2311,979,1017,7.25),(2357,979,1017,4.8)]
TARGETS=[(2208,709.5),(2248.6,700),(2260,685),(2256,649),(2279,682),
         (2245.8,850),(2241,860),(2256,860),(2251,884),(2252,800),(2252,932),
         (2394,791),(2398,795),(2398,836),(2398,926),(2394,968),
         (2252,1054),(2252,1098),(2252,1111)]


def union(*args):
    return sp.union_all(args)


def path(w,*pts):
    return curve(pts,1.25).buffer(w/2,quad_segs=5,cap_style='flat')


def surface(s,name,m,shape,z):
    for q in sp.get_parts(sp.constrained_delaunay_triangles(shape)):
        if q.area<1.e-6:continue
        xyz=[(x,y,z(x,y) if callable(z) else z)
             for x,y in sp.orient_polygons(q).exterior.coords[:-1]]
        s.mesh(name,m,xyz,[(0,1,2)])


def connections(walk,main):
    # Remove the deformed blind branch west of the lawn. Tie the replacement
    # to the existing forecourt walk, the bend and the northern sidewalk.
    cut=union(box(2241,618,2278,658),box(2251,686,2279,705),
        box(2276,684,2286,690),box(2235,846,2265,872),
        box(2244,878,2264,894),box(2387,827,2402,847),
        box(2357,771,2373,786),box(2350,948,2364,980),
        box(2244,1048,2262,1061),box(2244,1093,2262,1118))
    kept=walk.difference(cut)
    # Reshape the western fork at the corresponding visible path bifurcation.
    erase=Polygon([(2250,683),(2274,684),(2285.7,680.2),
                   (2290.1,684.2),(2273,699),(2250,706)])
    kept=kept.difference(erase).difference(box(2271,646,2296,685))
    links=[
        path(4.05,(2257.5,615),(2262.1,628),(2262.6,636),(2260.8,643.6),
             (2264,648.4),(2271.2,652.3),(2277.6,657.9),(2282.9,669.1),
             (2289.3,680.7),(2293.8,685.5),(2298.9,689.8)),
        path(3.45,(2254.8,649.3),(2258.5,647.1),(2262.4,646.1)),
        path(3.95,(2260.7,643.4),(2251,662),(2249,679),(2248.6,702),(2248.4,737.1)),
        path(3.8,(2207,709.5),(2225,709.5),(2241,708.6),(2248.6,700)),
        path(4.2,(2249,685),(2260,684.7),(2272,683.5),(2284,682.6),(2290.8,682)),
        # Continue the narrow eastern promenade to the curb instead of ending
        # between planted strips at the top of the park.
        path(4.4,(2396,685),(2395.1,709),(2394.2,737.1)),
        path(4.5,(2367,775),(2364.8,782.7),(2362.3,790.8)),
        path(4.8,(2358.6,945.8),(2357.35,957),(2357,979)),
        # Link the two entries along Tower C and taper the wide garden gateway
        # directly to the public vestibule. Keep the podium walls untouched.
        path(3.65,(2246,773),(2246.2,799),(2246,845),(2245.8,903),(2246.1,938),(2246,979.8)),
        path(3.95,(2246.2,798.6),(2254,801.3),(2262.8,803.4)),
        Polygon([(2241,854.6),(2252,855.4),(2266.8,858.3),(2266.8,865.8),
                 (2253.2,864.7),(2241,865.2)]),
        path(4,(2246,885.1),(2255,883.4),(2267.3,876.1)),
        path(4.66,(2246,934.4),(2253.4,930.5),(2262,926.1)),
        # The eastern border has three different alignments in the courtyard,
        # and two disconnected podium-coloured strips on the old park mesh.
        path(4.9,(2394,774.8),(2394,799),(2394.2,840),(2394,919),(2394,979.6)),
        Polygon([(2382.2,832.9),(2392,833.1),(2398.15,832.6),(2398.1,839.7),
                 (2390,840.1),(2381.3,839.4)]),
        # The innovation centre approaches have square ends and no projecting
        # cap. Vary the heights on the final few metres to match the neighbour.
        Polygon([(2251.95,1051.2),(2265,1052),(2265,1056.8),(2251.95,1056.8)]),
        Polygon([(2251.95,1095.8),(2264,1095.5),(2264,1100.1),(2251.95,1100.2)]),
        Polygon([(2251.95,1108.7),(2264,1109.6),(2264,1114.1),(2251.95,1113.4)])]
    allwalk=union(kept,*links).difference(PAVED.buffer(.34))
    # Avoid rounded ends protruding into the courtyard paths.
    allwalk=allwalk.difference(box(2398,780,2410,970))
    allwalk=allwalk.difference(union(*(box(x-w/2,y,x+w/2,Y) for x,y,Y,w in CROSSINGS)))
    core=main.difference(union(box(2238,849,2270,870),box(2357,723,2379,789)))
    core=union(core,links[9]).intersection(allwalk)
    return allwalk,core


def clear_relics(base,repl):
    # These legacy traces were under the old garden. They have emerged in
    # isolation at the rerouted western branch and in the two road medians.
    for n,m,p in indexed(base):
        if n==JOIN and m=='Park / warm footpath':
            repl[p['indices']]=b''
        if n!=CIVIC or m not in ('HQ walkways','HQ public terraces'):continue
        ix,t,z=faces(base,p)
        x,y=t.mean(1).T
        if m=='HQ walkways':
            touch=((x>2230)&(x<2352)&(y>672)&(y<780))|((x>2230)&(x<2260)&(y>805)&(y<978))
        else:
            touch=(x>2384)&(x<2399)&(y>767)&(y<978)
        if touch.any():repl[p['indices']]=ix[~touch].tobytes()


def resurface(s,walk,core,crossings,piazza):
    # Keep unmodified path elevations, blending to the three adjacent gardens.
    def at(x,y):
        if y>=1048 and y<=1116 and x<2260:
            return 1.928+.127*np.clip((x-2251.95)/8.05,0,1)
        if 853<y<866 and x<2251:
            return 1.96+.095*np.clip((x-2241)/10,0,1)
        if 702<y<715 and x<2215:
            return 1.78+.275*np.clip((x-2207)/8,0,1)
        return 2.055
    core=core.intersection(walk)
    surface(s,WALK,'Bay2 sand',walk,at)
    surface(s,WALK,'Bay2 chalk',core,lambda x,y:at(x,y)+.029)
    edge=walk.buffer(.23,quad_segs=3).difference(crossings).difference(piazza)
    edge=edge.difference(PAVED.buffer(.14))
    surface(s,WALK,'Bay2 basalt',edge.difference(walk),lambda x,y:at(x,y)-.037)
    for q in sp.get_parts(edge):
        if not isinstance(q,Polygon):continue
        for ring in (q.exterior,*q.interiors):
            for a,b in zip(ring.coords,ring.coords[1:]):
                if np.hypot(a[0]-b[0],a[1]-b[1])<.001:continue
                s.mesh(WALK,'Bay2 edge wall',[(*a,.16),(*b,.16),(*b,at(*b)-.037),
                                              (*a,at(*a)-.037)],[(0,1,2,3)])


def street(base,s,replace):
    # Surface markings terminate before the zebra crossings. Paving to each
    # side of the approach avoids palette changes at the lot boundary.
    gap=union(*(box(x-w/2-.24,y,x+w/2+.24,Y) for x,y,Y,w in CROSSINGS))
    mats={m:p['material'] for n,m,p in indexed(base) if m in ('Road surface','Urban lane')}
    doc,b=base
    for n,m,p in indexed(base):
        if n.startswith(G+'Crossing/') and n.split('/')[-1].startswith(('Arts ','Station ')):
            if m=='Bay2 crossing pavement':
                p['material']=mats['Road surface']
            elif m=='Bay2 bridge approach':
                p['material']=next(z['material'] for k,name,z in indexed(base)
                                   if k==WALK and name=='Bay2 sand')
        if m!='Urban lane':continue
        ix,t,z=faces(base,p)
        x,y=t.mean(1).T
        near=np.where((x>2295)&(x<2379)&(y>736)&(y<1017))[0]
        if not len(near):continue
        hit=near[sp.intersects(sp.polygons(t[near]),gap)]
        if len(hit):
            keep=np.ones(len(ix),bool)
            keep[hit]=False
            replace[p['indices']]=ix[keep].tobytes()
    return gap

def move_trees(base,walk):
    """Move whole trees within their own planting strips, keeping stem and crown together."""
    sets={}
    for n,m,p in indexed(base):
        if n!=AXIS+'/Canopy':continue
        ix=_array(*base,p['indices']).reshape(-1,(20 if m=='Bay2 stem' else 54)*3)
        v=_array(*base,p['attributes']['POSITION'])
        centres=v[ix].mean(1)[:,[0,2]]*[1,-1]
        sets[m]=p,ix,v,centres
    xy=sets['Bay2 stem'][-1]
    stem=cKDTree(xy)
    moved=xy.copy()
    areas=union(footprint(base,lambda n,m:n in (AXIS,JOIN) and m=='Bay2 grassland'))
    occupied=footprint(base,lambda n,m:n in (AXIS+'/Arts lawn',AXIS+'/Crystal hill') or
                       n==AXIS and m in ('Bay2 cove','Bay2 sand','Bay2 meadow'))
    excluded=union(occupied.buffer(2.8),PAVED.buffer(4.1),SITE.buffer(4.1),walk.buffer(2.98))
    available=areas.buffer(-2.25).difference(excluded)
    sp.prepare(available)
    affected=union(box(2247,635,2290,738),box(2247,786,2269,942),box(2383,779,2399,970),
                   box(2350,775,2372,799),box(2388,655,2400,736))
    for i,pt in enumerate(xy):
        if not affected.covers(Point(pt)) or walk.distance(Point(pt))>2.95:continue
        found=False
        for radius in np.arange(.6,19,.5):
            angles=np.linspace(0,np.pi*2,42,endpoint=False)
            proposed=pt+radius*np.c_[np.cos(angles),np.sin(angles)]
            options=proposed[sp.contains_xy(available,*proposed.T)]
            for other in options:
                if np.min(np.linalg.norm(np.delete(moved,i,axis=0)-other,axis=1))<4.55:continue
                moved[i]=other
                found=True
                break
            if found:break
    delta=moved-xy
    for p,idx,v,ctr in sets.values():
        dist,lookup=stem.query(ctr)
        assert dist.max()<.3,dist.max()
        v[idx,0]+=delta[lookup,0,None]
        v[idx,2]-=delta[lookup,1,None]
        base[0]['accessors'][p['attributes']['POSITION']].update(min=v.min(0).tolist(),max=v.max(0).tolist())
    return int((np.linalg.norm(delta,axis=1)>.001).sum())


def apply(doc,b):
    WORK.mkdir(exist_ok=True,parents=True)
    if not isinstance(b,bytearray):b=bytearray(b)
    base=doc,b
    s=Scene()
    replace={}
    for n,m,p in indexed(base):
        if n==WALK:
            s.materials[m]=doc['materials'][p['material']]
    walk=footprint(base,lambda n,m:n==WALK and m=='Bay2 sand')
    main=footprint(base,lambda n,m:n==WALK and m=='Bay2 chalk')
    piazza=footprint(base,lambda n,m:n==AXIS and m=='Bay2 sand')
    clear_relics(base,replace)
    walk,main=connections(walk,main)
    street(base,s,replace)
    crossings=footprint(base,lambda n,m:n.startswith(G+'Crossing/') and m not in ('Bay2 basalt','Bay2 porcelain'))
    trees=move_trees(base,walk)
    resurface(s,walk,main,crossings,piazza)
    for batches in s.groups.values():
        for batch in batches.values():
            pts=np.asarray(batch.p,dtype='f').reshape(-1,3)
            ix=np.asarray(batch.i).reshape(-1,3)
            t=pts[ix].astype(float)
            good=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-8
            batch.i=array('I',ix[good].ravel())
    tile=WORK/'axis.glb'
    stats=s.save(tile)
    result=combine(base,read_glb(tile),replace,replace_paths={WALK})
    plan=footprint(result,lambda n,m:n==WALK and m=='Bay2 sand')
    network=plan.union(crossings)
    components=[q for q in sp.get_parts(network.buffer(.002)) if q.area>.5]
    conflicts=footprint(result,lambda n,m:n==AXIS+'/Canopy' and m=='Bay2 stem')
    audit=dict(treesMoved=trees,stats=stats,overlap=overlap(*result),
               components=len(components),
               trunkArea=round(conflicts.intersection(plan).area,5),
               largestEntryGap=round(max(Point(x).distance(network) for x in TARGETS),4),
               references=['https://toutiao.szhome.com/detail/392228.html',
                           'https://www.archiposition.com/items/e6784baa59'],
               estimate='总图可见斜向与横向联系。修正了西侧断头并接入两侧步道。具体路径、树位、过街宽度和标高为估绘。')
    print('Axis audit',audit,flush=True)
    print([(round(q.area,2),q.bounds) for q in components],flush=True)
    result[0]['extras']['roadAxis']=audit
    return result


if __name__=='__main__':
    write_glb(WORK/MODEL,*apply(*read_glb(ROOT/'dist/tri/edition'/MODEL)))

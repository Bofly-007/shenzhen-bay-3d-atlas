"""Local path hierarchy and planting for Talent Park, west of the expressway.
Map faces retain their original extents beyond the site boundary. The infill
of the woodland, lawn borders and path widths are aerial-based estimates.
"""
import math
import random
import numpy as np
import shapely as sp
from shapely.geometry import Point, Polygon, box
from scipy.spatial import cKDTree
from atlas2_sites import parts,tree
from bay_blocks import Grounds,oval,union
from bayfront_walks import MEDIAN
from replace_mapped_parts import _array
import talent_circuit as tc
from talent_park import curve
from yuehai_streets import flat,surface

GROUP='Landscape/Talent Park paths/'
REGION=Polygon([(-697,-1202),(54,-1202),*MEDIAN,(244,-62),(-265,-62),
                (-296,-104),(-326,-202),(-428,-286),(-460,-384),(-490,-505),
                (-500,-583),(-535,-636),(-614,-690),(-697,-722)])
BOUNDS=REGION.buffer(10).bounds
INLET='Landscape/Northern inlet/'
TRAIL='Landscape/Waterfront trails/Walking paths'
FOOT='Streets/Footways'


def recut(s,base,replace,layer,material,label):
    """Partition only the two local path layers, restoring boundary fragments at source elevation."""
    doc,blob=base
    m=next(m for m in doc['meshes'] if m['name']==layer)
    p=next(p for p in m['primitives'] if doc['materials'][p['material']]['name']==material)
    v=_array(doc,blob,p['attributes']['POSITION'])
    ix=_array(doc,blob,p['indices']).reshape(-1,3)
    faces=sp.polygons(v[ix][:,:,[0,2]]*[1,-1])
    if 'TEXCOORD_0' in p['attributes']:
        # Keep the ground-level texture and UVs. The raised cycle finish
        # overlays it only inside the park, leaving all other sectors intact.
        return sp.union_all(faces[sp.intersects(REGION,faces)]).intersection(REGION)
    cut=sp.intersects(REGION,faces)
    assert cut.any() and p['indices'] not in replace
    replace[p['indices']]=ix[~cut].tobytes()
    patch=sp.union_all(faces[cut])
    inner,outer=patch.intersection(REGION),patch.difference(REGION)
    assert abs(outer.area+inner.area-patch.area)<.001 and np.ptp(v[:,1])==0
    name='original '+label
    s.materials['Bay2 '+name]=dict(doc['materials'][p['material']],name='Bay2 '+name)
    flat(s,GROUP+'Boundary',name,outer,float(v[0,1]))
    return inner


def retained(base,replace):
    def area(name,mat=None):
        return tc.footprint(tc.triangles(base,name,mat))
    decks=union(*(area(name+'/Deck') for name in (tc.STAR,tc.DOUBLE,tc.SOUTH)))
    plazas=union(*(area(tc.LAND+'/'+name) for name in
                   ('West amphitheatre','West terraces','North terraces','Outlet bridge')))
    # The earlier riverbank offset also traced the detached sandbars south
    # of the Double Curved Bridge. Keep only its paths on the inlet banks.
    doc,blob=base
    meadows=next(m for m in doc['meshes'] if m['name']==INLET+'Meadows')
    for p in meadows['primitives']:
        if doc['materials'][p['material']]['name'] not in ('Bay2 stone','Bay2 gravel'):continue
        v=_array(doc,blob,p['attributes']['POSITION'])
        ix=_array(doc,blob,p['indices']).reshape(-1,3)
        north=v[ix][:,:,2]<335
        assert (north.all(axis=1)==north.any(axis=1)).all()
        replace[p['indices']]=ix[north.all(axis=1)].tobytes()
    inlet=union(*(area(INLET+'Meadows',m) for m in ('stone','gravel'))).intersection(box(-400,-335,220,0))
    water=union(area(tc.LAKE+'/Basin','lake'),area('Water/North inlet/Surface','lake'))
    return decks,plazas,inlet,water


def rounded(geom,extra):
    # Round the inside of junctions, keep both sides of narrow strips parallel.
    return geom.buffer(2.8+extra,quad_segs=4).buffer(-2.8,quad_segs=4).simplify(.085)


def paving(s,base,replace,available,protected):
    foot=recut(s,base,replace,FOOT,'Park footpaths','local')
    promenade=recut(s,base,replace,TRAIL,'Walk paving','walk')
    # Gently curve the mapped outer path from the north lawn to the bridge,
    # the eastern wooded approach and the access to the south shore services.
    # The north lawn crosswalks stay at their original locations.
    leads=[ [(-314,-242),(-290,-241),(-252,-242),(-218,-249),(-182,-262),(-146,-279),(-127,-301)],
            [(-127,-301),(-139,-268),(-149,-222),(-139,-182),(-115,-160)],
            [(67,-549),(87,-519),(99,-469),(107,-403),(119,-367),(117,-332),(97,-309)],
            [(25,-778),(36,-776),(56,-775),(73,-778)],
            [(-5,-960),(16,-951),(35,-928),(55,-893),(58,-865),(59,-839),(63,-810),(61,-795),(69,-785)],
            [(-339,-1038),(-325,-1054),(-308,-1067),(-271,-1081),(-244,-1095),(-180,-1093)],
            [(-527,-1007),(-544,-1030),(-574,-1061),(-617,-1099)] ]
    # Reuse mapped junctions. Drop the sinuous shortcut through the eastern
    # woodland where it would leave a second parallel lane along the new route.
    links=[curve(points).buffer(2.31,quad_segs=4) for points in leads]
    main=rounded(union(promenade,*links[:2]),.64)
    old_bend=Polygon([(57,-799),(72,-799),(73,-845),(64,-920),(35,-960),(3,-969),
                      (-5,-965),(-5,-957),(36,-897),(42,-846)])
    local=rounded(foot.difference(old_bend),.72)
    network=rounded(union(main,local,*links[2:]),0)
    network=network.intersection(available).difference(protected)
    network=union(*(p for p in parts(network) if p.area>24 or (p.area>6 and p.distance(protected)<.02)))
    # A continuous narrow edging with no transverse stripe across junctions.
    inner=network.buffer(-.24,quad_segs=2)
    primary=inner.intersection(main.buffer(.62,quad_segs=3))
    flat(s,GROUP+'Paths','pathTrim',network,1.43)
    flat(s,GROUP+'Paths','pathSand',inner.difference(primary),1.48)
    flat(s,GROUP+'Paths','pathStone',primary,1.49)
    return network,foot.union(promenade)


def existing(base,replace,mask):
    """Match each old crown to its own stem before clearing new path widths."""
    doc,blob=base
    kept=[]
    cleared=0
    for m in doc['meshes']:
        name=m['name']
        lake=name==tc.LAND+'/Groves'
        inlet=name in (INLET+'Canopy',INLET+'Meadows')
        regional=name.startswith('Landscape/Regional woodland/')
        street=name=='Landscape/Street canopy'
        old=name=='Landscape/Schematic tree canopy'
        if not (lake or inlet or regional or street or old):continue
        layers={}
        for p in m['primitives']:
            mat=doc['materials'][p['material']]['name']
            if inlet and mat not in ('Bay2 stem','Bay2 leaf','Bay2 dark','Bay2 crown'):continue
            key=p['indices']
            ix=_array(doc,blob,key).reshape(-1,3)
            assert key not in replace
            v=_array(doc,blob,p['attributes']['POSITION'])
            layers[mat]=(key,v,ix)
        trunk='Urban bark' if street else 'Bay2 twig' if lake or regional else 'Bay2 stem'
        if old:materials=list(layers)
        else:materials=[trunk]
        for mat in materials:
            key,v,ix=layers[mat]
            step=25 if old else 16 if lake else 20 if inlet else 8 if street else 6
            stems=ix.reshape(-1,step,3)
            xy=v[stems].astype(float).mean(axis=(1,2))[:,[0,2]]*[1,-1]
            remove=sp.contains_xy(mask,*xy.T)
            kept.extend(xy[~remove])
            if not remove.any():continue
            replace[key]=stems[~remove].tobytes()
            cleared+=int(remove.sum())
            if old:continue
            index=cKDTree(xy)
            found=[]
            for label,(key,v,ix) in layers.items():
                if label==trunk:continue
                if lake:
                    # Mixed five- and six-sided crown rings. Each original tree
                    # started a new block of vertices with independent normals.
                    chunks=[]
                    offset=0
                    while offset<len(ix):
                        n=44 if len(np.unique(ix[offset:offset+36]))==72 else 36
                        chunks.append(ix[offset:offset+n])
                        offset+=n
                    centres=np.array([v[f].mean(axis=(0,1)) for f in chunks])
                else:
                    chunks=ix.reshape(-1,54 if inlet else 35 if street else 20,3)
                    centres=v[chunks].mean(axis=(1,2)) if inlet or street else v[chunks[:,0,0]]
                dist,ids=index.query(centres[:,[0,2]]*[1,-1])
                assert max(dist)<1.7,(name,max(dist))
                found.extend(ids)
                if remove[ids].any():
                    replace[key]=b''.join(chunk.tobytes() for chunk,i in zip(chunks,ids) if not remove[i])
            assert sorted(found)==list(range(len(xy))),name
    return cKDTree(kept),cleared


def bikeway(s,base,replace,available):
    # Recover both overlapping cycle materials at their full extent. The old
    # upper layer used to terminate abruptly half-way up the wooded slope.
    route=recut(s,base,replace,'Streets/Street and parcel paving','Urban paving cycle','cycle')
    top=recut(s,base,replace,'Landscape/Waterfront trails/Cycling paths','Cycle carpet','red')
    old=route.union(top)
    patch=box(-12,-1202,194,-312)
    rest=route.difference(patch)
    flat(s,GROUP+'Boundary','original red',top.difference(patch),1.57)
    link=curve([(97,-801),(98.8,-792),(100,-782),(103,-775),(106,-771)],1.2)
    lane=rounded(old.intersection(patch).union(link.buffer(1.68)),.15)
    lane=lane.intersection(available)
    flat(s,GROUP+'Cycle','pathBrick',lane,1.56)
    flat(s,GROUP+'Cycle','pathRose',lane.buffer(-.18,quad_segs=3),1.59)
    return lane.union(rest)


def belt(points,width):
    return curve(points,5).buffer(width,quad_segs=5).simplify(.6)


def planting(s,base,d,replace,clear,routes):
    # Preserve the open centre of the lawns and the recreation grounds.
    lawn=union(oval(-242,-165,54,45,-15),oval(-194,-82,55,29),oval(9,-207,25,28),
               oval(-147,-1109,69,29,-7),oval(-327,-1081,29,16,-8))
    protected=union(*(surface(d,k,BOUNDS) for k in ('playground','pitch','plaza')),
                    box(-586,-1201,-357,-1143),box(-315,-1201,-269,-1142))
    canopy,cleared=existing(base,replace,union(routes.buffer(.38,quad_segs=2),
                                              oval(-242,-165,47,39,-15)))
    ground=clear.difference(union(routes.buffer(.66,quad_segs=2),protected))
    forest=union(surface(d,'wood',BOUNDS),
        belt([(-688,-755),(-696,-829),(-678,-907),(-651,-972),(-588,-1003)],16),
        belt([(-675,-1063),(-614,-1070),(-547,-1089),(-441,-1108),(-355,-1111)],23),
        belt([(-664,-1153),(-615,-1161),(-564,-1136),(-441,-1130),(-320,-1120)],14),
        belt([(-617,-986),(-539,-1002),(-470,-1009),(-344,-1032)],19),
        belt([(-318,-1060),(-257,-1041),(-184,-1021),(-110,-1030),(-36,-1005)],27),
        belt([(-183,-1179),(-98,-1188),(-16,-1160),(16,-1072),(48,-950),(83,-824)],23),
        belt([(-63,-981),(-26,-868),(3,-823),(69,-797)],17),
        belt([(-670,-771),(-589,-716),(-534,-679),(-492,-622),(-472,-564)],18),
        belt([(-454,-455),(-423,-330),(-380,-286),(-305,-257),(-177,-270)],12),
        belt([(-308,-228),(-305,-162),(-288,-97),(-229,-70),(-86,-71)],12),
        belt([(155,-534),(169,-413),(192,-306),(211,-210)],21),
        belt([(-577,-1044),(-461,-1062),(-386,-1081),(-316,-1104)],14),
        belt([(-421,-1140),(-323,-1134),(-268,-1164),(-170,-1194)],14),
        belt([(-693,-792),(-682,-862),(-691,-966),(-672,-1126)],13),
        belt([(-682,-763),(-618,-743),(-606,-820),(-612,-882)],10),
        oval(-656,-1030,39,82,6),oval(-598,-1096,42,29,18),
        oval(-212,-1145,34,23,10),oval(-108,-1060,44,14,-8),
        oval(-79,-347,19,27,-13),oval(110,-413,60,92,-7))
    g=GROUP+'Groundcover'
    woods=forest.intersection(ground).difference(lawn.buffer(2))
    woods=union(*(p for p in parts(woods) if p.area>20))
    meadows=lawn.intersection(ground)
    flat(s,g,'pathGrass',meadows,1.325)
    flat(s,g,'pathGreen',woods,1.145)
    flat(s,g,'pathShade',woods.buffer(-2.75,quad_segs=3),1.18)
    # Low groundcover follows the path edges, with gaps where vistas open.
    verge=ground.intersection(routes.buffer(4.5,quad_segs=2)).intersection(forest)
    flat(s,g,'pathEdge',verge,1.34)
    rng=random.Random(98322)
    cells={}
    crowns=[]
    for region in parts(woods):
        if region.area<50:continue
        safe=region.buffer(-2.28,quad_segs=2)
        if safe.is_empty:continue
        sp.prepare(safe)
        x0,y0,x1,y1=safe.bounds
        for j in range(int(region.area*.122)):
            x,y=rng.uniform(x0,x1),rng.uniform(y0,y1)
            if not sp.contains_xy(safe,x,y):continue
            r=rng.uniform(2.55,5.42)
            if canopy.query([x,y])[0]<r*.68+1.6:continue
            u,v=math.floor(x/10),math.floor(y/10)
            if any(math.hypot(x-a,y-b)<.76*(r+c) for i in range(u-1,u+2)
                   for k in range(v-1,v+2) for a,b,c in cells.get((i,k),[])):continue
            crown=Point(x,y).buffer(r+.16,quad_segs=4)
            if not region.contains(crown):continue
            cells.setdefault((u,v),[]).append((x,y,r))
            tree(s,GROUP+'Canopy',x,y,1.21,r,len(crowns))
            crowns.append(crown)
    # Shrubs form intermittent low drifts rather than another row of tall trees.
    shrubs=0
    for region in parts(verge):
        if region.area<64:continue
        centre=region.buffer(-1.18,quad_segs=2)
        if centre.is_empty:continue
        path=region.exterior
        for i in range(0,int(path.length),8):
            if rng.random()<.61:continue
            p=path.interpolate(i)
            q=sp.shortest_line(p,centre)
            if q.is_empty or q.length>2.8:continue
            x,y=q.coords[-1]
            r=rng.uniform(.66,1.1)
            if canopy.query([x,y])[0]<1.8:continue
            verts=[(x,y,1.33+r*1.32)]
            for dz,rad in [(.93,.77),(.07,1)]:
                for j in range(6):
                    a=j*math.pi/3+i
                    verts.append((x+rad*r*math.cos(a),y+rad*r*math.sin(a),1.31+r*dz))
            faces=[(0,j+1,(j+1)%6+1) for j in range(6)]
            faces+=[(j+1,j+7,(j+1)%6+7,(j+1)%6+1) for j in range(6)]
            s.mesh(GROUP+'Shrubs','Bay2 '+('grove2','grove3','grove4','grove5')[shrubs%4],verts,faces)
            shrubs+=1
    assert not sp.intersects(routes,sp.union_all(crowns))
    return dict(trees=len(crowns),shrubs=shrubs,cleared_trees=cleared,
                planted_belts_m2=round(woods.area),open_lawns_m2=round(meadows.area),
                new_crowns_on_paths=0)


def build(s,base,d,plans,rows,replace,skip):
    for k,c in dict(Trim='b6a68c',Sand='e0d0ae',Stone='d9d3c2',Green='87a768',
                    Shade='709867',Grass='b6cb80',Edge='97b464',Brick='a47b63',Rose='c6997a').items():
        s.mat('Bay2 path'+k,c,.01,.8)
    land=Grounds(s,d,plans,BOUNDS)
    decks,plazas,inlet,water=retained(base,replace)
    running=tc.projection(s)
    clear=land.free.intersection(REGION).difference(water)
    cycle=bikeway(s,base,replace,clear.difference(union(running,decks,plazas,inlet)))
    avoid=union(running,decks,plazas,inlet,cycle)
    paths,old=paving(s,base,replace,clear,avoid)
    hard=union(paths,avoid)
    plant=planting(s,base,d,replace,clear,hard.intersection(REGION))
    conflicts=union(land.road,land.ground['pond'],water,running,decks)
    assert paths.intersection(conflicts).area<.001
    return dict(paths_m2=round(paths.area),old_water_m2=round(old.intersection(water.union(land.ground['pond'])).area,1),
                old_running_overlay_m2=round(old.intersection(running).area,1),
                path_road_water_track_m2=round(paths.intersection(conflicts).area,3),**plant)

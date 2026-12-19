"""Binhai sunken highway, east deck link and west path junctions.
Esri World Imagery tiles 4_2 and 5_2. Coordinates are local east / north metres.
"""
from copy import deepcopy
import numpy as np
import shapely as sp
from shapely.ops import substring
from scene import Scene
from atlas2_audit import ROOT
from binhai_gap import GROUP
from talent_park import curve
from city_detail import indexed
from replace_mapped_parts import _array
from build_directory_atlas import combine,read_glb

WORK=ROOT/'dist/roads/east'
PORT=GROUP+'East/Surface circuit'
LAND='Landscape/Binhai deck gardens/'
PARK=LAND+'Path junctions'


def flat(s,g,key,shape,z):
    for tri in sp.get_parts(sp.constrained_delaunay_triangles(shape)):
        v=np.array(sp.orient_polygons(tri).exterior.coords[:3],dtype=np.float32)
        a,b=v[1]-v[0],v[2]-v[0]
        if abs(a[0]*b[1]-b[0]*a[1])<1.e-7:continue
        s.mesh(g,'East deck '+key,[(x,y,z) for x,y in v],[(0,1,2)])


def canopy(s):
    # The photo shows the same 6 by 4 open roof over the two middle ramps
    # as on the west side, above the central divider and the outer walls.
    g=GROUP+'East/Lattice sun screen'
    def point(i,j,z=5.92):
        return (2914.8+i*9.84,388.86+8.557*j+.039*i,z)
    def bar(a,b,r=.093):
        s.rod(g,'East deck rib',a,b,r,6)
    for i in range(7):
        bar(point(i,0),point(i,4),.16)
        for y in (389.14,405.94,422.72):
            x=2914.8+i*9.84
            base=1.26 if i else 2.89
            bar((x,y+.039*i,base),(x,y+.039*i,5.92),.174)
            bar((x,y+.039*i,4.36),(x,y+.039*i+(1.5 if y<405 else -1.5),5.92),.106)
    for j in range(5):bar(point(0,j),point(6,j))
    for i in range(6):
        for j in range(4):
            a,b,c,d=[point(i+u,j+v,6.01) for u,v in [(0,0),(1,0),(1,1),(0,1)]]
            peak=point(i+.5,j+.5,6.64)
            bar(a,c,.067)
            bar(b,d,.067)
            for k,(l,r) in enumerate([(a,b),(b,c),(c,d),(d,a)]):
                if (i+j+k)%2:continue
                s.mesh(g,'East deck sail',[l,r,peak],[(0,1,2)])
                bar(l,peak,.047);bar(r,peak,.047)
    # Roofed section at the end of the narrow southwestern spur.
    g=PORT+'/Roof'
    for y in (370.53,378.09):
        s.box(g,'East deck rib',2755.5,y,1.04,30.3,.33,4.18)
    s.box(g,'East deck shadow',2740.68,374.31,1.04,.5,7.26,4.12)
    s.box(g,'East deck rib',2755.5,374.31,5.21,30.3,7.89,.38)


def walks(s):
    # Reconnect both ends of the swept grey paving to the pedestrian loop,
    # and model the small light-coloured slab and low shelter at its south end.
    west=curve([(1954,425),(1974,416.4),(1996,401.5),(2013,382.1),(2026.4,357.8)],1.24)
    north=curve([(1914,425),(1953,425),(1990,425),(2042,426),(2066,426)],1.7)
    side=curve([(2066,426),(2064,416),(2055,399),(2048,380),(2043,362),
                (2039,358.3),(2026,357.8)],1.25)
    north_p=north.buffer(2.41)
    path=west.buffer(3.04,cap_style='flat')
    landing=sp.box(2023.5,355.15,2040.6,360.42).buffer(.44).union(
        sp.box(2028.85,357.4,2037.42,370.03).buffer(.64))
    plaza=sp.union_all([north_p,side.buffer(2.22),landing,
                        sp.box(1949.3,421.44,1961,426.61).buffer(1)])
    path=path.difference(plaza)
    area=path.union(plaza)
    flat(s,PARK,'walkedge',area.buffer(.34),.941)
    flat(s,PARK,'paving',plaza,1.025)
    flat(s,PARK,'link',path,1.025)
    # Paving joints stop cleanly at the landing.
    for u in np.arange(5.7,west.length,4.7):
        a,b=[np.array(west.interpolate(t).coords[0]) for t in (u-.5,u+.5)]
        x,y=(a+b)/2
        dx,dy=b-a
        line=sp.LineString([(x-dy*3.1,y+dx*3.1),(x+dy*3.1,y-dx*3.1)])
        flat(s,PARK,'joint',line.buffer(.038,cap_style='flat').intersection(path),1.051)
    for off in (-2.68,2.68):
        flat(s,PARK,'paving',west.offset_curve(off).buffer(.084).intersection(path),1.057)
    s.box(PARK,'East deck shadow',2033.12,365.55,1.024,5.08,6.93,2.53)
    s.box(PARK,'East deck rib',2033.12,365.55,3.554,5.88,7.61,.34)
    # A short walkway to the sidewalk at the east end of the park,
    # intersecting the two extant cream paths at the north kerb.
    east=curve([(2826.6,440.5),(2826.45,445.2),(2826,451.99)],1)
    eastwalk=east.buffer(3.46,cap_style='flat')
    flat(s,PARK,'paving',eastwalk.intersection(sp.box(2815,430,2831.7,452.17)),1.08)
    assert path.distance(north_p)<.01 and path.distance(landing)<.01
    return area


def apply(doc,b):
    WORK.mkdir(exist_ok=True,parents=True)
    if not isinstance(b,bytearray):b=bytearray(b)
    s=Scene();mapping={}
    for k,src in [('asphalt','Road surface'),('mark','Urban lane'),('rib','Bay2 Portal rib'),
                  ('sail','Bay2 Portal sail'),('shadow','Bay2 Portal shadow'),('kerb','Bay2 Portal curb'),
                  ('walk','Bay2 Portal walk'),('walkedge','Bay2 tunnelEdge'),('paving','Bay2 tunnelWalk')]:
        mat=deepcopy(next(m for m in doc['materials'] if m['name']==src))
        mat['name']='East deck '+k
        s.materials[mat['name']]=mat
    s.mat('East deck link','c6bca9',.01,.84)
    s.mat('East deck joint','9a958a',.01,.84)
    # North intersection to the southern side of Ramp 8.  Keep the curved
    # side lane separate from the sunken highway until its surface merge.
    main=curve([(2852,457),(2852,440),(2852.4,394),(2854.1,377.7),
                (2860,370.1),(2870,366.94),(2916,366.8),(2974,366.5),
                (3025,366.8),(3045,366.4),(3064.5,364.2),(3084.4,364.7)],1.6)
    spur=curve([(2752,374.31),(2772,374.31),(2806,371.4),(2837,370.42),
                (2847,374.3),(2852,391)],1.45)
    fork=curve([(2836,370.48),(2847,369.46),(2855,367.22),(2872,366.95)],1)
    portal=sp.box(2740.4,370.5,2770.53,378.1)
    throat=sp.Polygon([(2841.95,454.4),(2842,451),(2846.42,440.2),(2847.81,433),
        (2856.19,433),(2857.58,440.2),(2862.58,451.01),(2862.58,454.41)])
    carriage=sp.union_all([main.buffer(4.19),spur.buffer(3.72),fork.buffer(3.45),portal,throat])
    crossings=sp.union_all([sp.box(x,450.9,x+3.97,463.26) for x in (2824.1,2870.65)])
    old=[];rejoin=[]
    def draw(k,p,z):flat(s,PORT,k,p,z)
    def clip(p,ix,removed):
        keep=np.ones(len(ix),dtype=bool)
        keep[removed]=False
        mapping[p['indices']]=ix[keep].tobytes()
    def bounds(v,p):
        doc['accessors'][p['attributes']['POSITION']].update(min=v.min(0).tolist(),max=v.max(0).tolist())
    for n,m,p in indexed((doc,b)):
        if n.startswith(GROUP+'East/Ramp ') and m in ('Bay2 Binhai cover','Bay2 Binhai bed'):
            p['material']=next(i for i,t in enumerate(doc['materials']) if t['name']=='Bay2 Binhai portal')
        v=None
        if n.endswith('/Coastal woods') and m in ('Bay2 stem','Bay2 crown','Bay2 dark','Bay2 leaf'):
            v=_array(doc,b,p['attributes']['POSITION'])
            ix=_array(doc,b,p['indices']).reshape(-1,(20 if m=='Bay2 stem' else 54)*3)
            pts=v[ix].mean(axis=1)
            for x,y,to in [(2899.4,370.7,356.5),(2907,373.1,356.6)]:
                group=ix[(np.abs(pts[:,0]-x)<1.2)&(np.abs(pts[:,2]+y)<1.2)]
                if len(group):
                    v[np.unique(group),2]+=y-to
                    bounds(v,p)
            continue
        if m in ('Urban station trim','Urban bus shelter roof'):
            v=_array(doc,b,p['attributes']['POSITION'])
            sel=(np.abs(v[:,0]-3032.5)<1)&(np.abs(v[:,2]+370.1)<1.5)
            lamp=(np.abs(v[:,0]-3080.95)<1.2)&(np.abs(v[:,2]+359.4)<1.6)
            if sel.any() or lamp.any():
                v[sel,2]+=10.71
                v[lamp,2]+=2.1
                bounds(v,p)
            continue
        if n==LAND+'Paths':
            v=_array(doc,b,p['attributes']['POSITION'])
            ix=_array(doc,b,p['indices']).reshape(-1,3)
            clip(p,ix,v[ix,0].mean(1)<2200)
            if m=='Bay2 tunnelPath':
                # Only the path in this group uses this material instance.
                idx=len(doc['materials'])
                doc['materials'].append(dict(s.materials['East deck link'],name='Binhai garden paving'))
                p['material']=idx
            continue
        if n=='Streets/ZTE plan/Kerb' and m=='Bay2 trim':
            v=_array(doc,b,p['attributes']['POSITION'])
            ix=_array(doc,b,p['indices']).reshape(-1,3)
            clip(p,ix,(v[ix,0].mean(1)<2863)&(-v[ix,2].min(1)<462))
            continue
        if n=='Streets/ZTE plan/Pavement' and m=='Bay2 asphalt':
            p['material']=next(i for i,t in enumerate(doc['materials']) if t['name']=='Road surface')
            continue
        if m not in ('Road surface','Bay2 Portal road','Atlas street planned','Atlas street curb',
                     'Urban lane','Bay2 turf') or '/Ramp ' in n:continue
        v=_array(doc,b,p['attributes']['POSITION'])
        ix=_array(doc,b,p['indices']).reshape(-1,3)
        t=v[ix][:,:,[0,2]]*[1,-1]
        ids=np.flatnonzero((t[:,:,0].min(1)<3102)&(t[:,:,0].max(1)>2718)&
                           (t[:,:,1].min(1)<466)&(t[:,:,1].max(1)>349))
        geom=sp.polygons(t[ids])
        if m in ('Bay2 Portal road','Road surface'):
            old.extend(geom)
            hit=sp.intersects(carriage,geom)
            if hit.any():
                rejoin.extend(geom[hit]);clip(p,ix,ids[hit])
            continue
        if m=='Atlas street planned':
            is_stub=(t[ids,:,1].max(1)<455)&(t[ids,:,0].min(1)>2839)&(t[ids,:,0].max(1)<2864)
            north=(t[ids,:,1].min(1)>459)&(t[ids,:,0].min(1)>2839)&(t[ids,:,0].max(1)<2852)
            clip(p,ix,ids[is_stub|north])
            if north.any():
                # Taper the northern apron to the narrower planned lane.
                # The old cartographic tile left an exposed square shoulder.
                taper=sp.Polygon([(2833,460.5),(2842,461.2),(2843.85,462.4),
                                  (2845,464.7),(2845.46,468),(2845.5,491),
                                  (2852,491),(2852,459.1),(2833,459.1)])
                draw('asphalt',sp.union_all(geom[north]).intersection(taper),1.04)
            continue
        zone=carriage.buffer(.125).union(crossings)
        if m=='Urban lane':
            zone=zone.union(sp.box(2841,453,2863,460))
        if m=='Bay2 turf':
            if not n.endswith('Coastal woods'):continue
            zone=carriage.buffer(1.46)
        hit=ids[sp.intersects(zone,geom)]
        if not len(hit):continue
        clip(p,ix,hit)
        if m=='Urban lane':continue
        if m=='Bay2 turf':
            s.materials['East deck turf']=dict(doc['materials'][p['material']],name='East deck turf')
        for i in hit:
            z=v[ix[i],1]
            if np.ptp(z)>.00001 or z[0]<1.:continue
            piece=sp.Polygon(t[i]).difference(zone)
            if piece.area>.0001:
                draw('turf' if m=='Bay2 turf' else 'kerb',piece,float(z[0]))
    old=sp.union_all(old)
    assert old.contains(sp.Point(main.coords[0]))
    assert old.contains(sp.Point(main.coords[-1]))
    pavement=sp.union_all([carriage,*rejoin])
    draw('asphalt',pavement,1.04)
    end=carriage.buffer(.345).difference(carriage).difference(old.buffer(.02)).difference(crossings)
    draw('kerb',end,1.117)
    walk=carriage.buffer(1.48).difference(carriage.buffer(.35)).union(crossings)
    draw('walk',walk.difference(old).difference(carriage),1.029)
    for path in (main,spur):
        for u in np.arange(5,path.length-3,9.5):
            segment=substring(path,u,u+3.06)
            if segment.distance(old)<7.65 or segment.distance(portal)<1:continue
            if segment.distance(fork)<4:continue
            if path==spur and segment.distance(main)<6:continue
            draw('mark',segment.buffer(.093,cap_style='flat'),1.096)
    draw('mark',carriage.buffer(-.36).boundary.buffer(.076).difference(
        old.buffer(1.4)).difference(portal.buffer(2.2)),1.091)
    for x in (2824.1,2870.65):
        for y in np.arange(453.16,460.8,.98):draw('mark',sp.box(x,y,x+3.97,y+.44),1.097)
    walks(s)
    canopy(s)
    tile=WORK/'links.glb'
    info=s.save(tile)
    out,blob=combine((doc,b),read_glb(tile),mapping,replace_paths=set())
    out['extras']['roadEast']=dict(southernLinkM2=round(carriage.difference(old).area,2),
        photo='https://www.arcgis.com/home/webmap/viewer.html?center=113.9737,22.5229&level=19&basemap=satellite',
        mesh=info,estimate='东口地面辅路、两处顶棚及西口上盖弧形铺装按航片估绘。拍摄日期、道路宽度、标高和小型设施用途未核实。')
    return out,blob

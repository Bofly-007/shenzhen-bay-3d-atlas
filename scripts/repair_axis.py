"""Join Super Campus paths to surveyed street edges and adjoining courtyards.

The published brief defines the programme. Fine alignments, sections and
architectural dimensions are interpretive, not surveyed construction data.
"""
from array import array
import json
import math
import numpy as np
import shapely as sp
from shapely.geometry import box, Polygon, Point, LineString as Line
from scipy.spatial import cKDTree
from atlas2_audit import ROOT, MODEL, write_csv
from atlas2_sites import slab, parts
from build_directory_atlas import combine, read_glb, write_glb
from city_detail import indexed
from replace_mapped_parts import _array
from scene import Scene
from super_campus import AXIS, HARD, SITES, SOURCE, cover, palette
from talent_park import curve
from yuehai_streets import flat

BASE=ROOT/'dist/detail_area/edition'/MODEL
WORK=ROOT/'dist/repair_axis'
OUT=ROOT/'全景建筑版/七图复核'
G=AXIS+'/Forest and crossings/'
WINDOW=box(2160,410,2460,1440)
NORTH=box(2220,1014,2404,1374)
REF='https://www.arcgis.com/home/webmap/viewer.html?center=113.9722,22.5291&level=18&basemap=satellite'
CONTROLS={
 '创新中心南路':(2251.9,1054),'创新中心中路':(2251.9,1098),'创新中心北路':(2251.9,1111),
 'C 塔花园步廊':(2241,861),'京东南入口':(2398.2,795),'京东中入口':(2398.2,836),
 '京东北入口':(2398.2,926),'东侧庭院':(2399.2,634.5),'温室门廊':(2323,1062),
 '生态教室':(2316,1184),'白石路南侧公交站':(2254,1372),'白石路北侧步行道':(2410,1355),
 '东侧南步行道':(2428.3,1105),'东侧北步行道':(2425.5,1214)}
# The Baishi crossing is adjacent to the side-street junction visible on the
# reference aerial. Other crossings are inferred from existing approach paths.
CROSSINGS=[
 ('Arts west',(2233,624),(2235,643),3.8,1),
 ('Arts main',(2307,736),(2307,775),7.25,2),('Arts east',(2367,736),(2367,775),4.5,2),
 ('Station main',(2311,979),(2311,1017),7.25,2),('Station east',(2357,979),(2357,1017),4.8,2),
 ('East south',(2398,1105),(2428.65,1105),4.3,1),('East north',(2398,1222),(2426,1214),3.8,1),
 ('Baishi',(2393.5,1309),(2410,1355),6.2,2)]


def faces(base,p):
    ix=_array(*base,p['indices']).reshape(-1,3)
    v=_array(*base,p['attributes']['POSITION'])[ix]
    return ix,v[:,:,[0,2]]*[1,-1],v[:,:,1]


def footprint(base,select):
    batches=[]
    for n,m,p in indexed(base):
        if not select(n,m):continue
        _,t,_=faces(base,p)
        batches.append(t)
    tri=np.concatenate(batches)
    return sp.union_all(sp.polygons(tri))


def grounds(base,replace):
    saved={}
    for n,m,p in indexed(base):
        if n!=AXIS:continue
        ix,t,z=faces(base,p)
        north=t[:,:,1].mean(1)>1006
        if m=='Bay2 sand':
            for tag,h in [('piazza',1.976),('walk',2.034)]:
                kept=sp.polygons(t[np.isclose(z[:,0],h)])
                saved[tag]=sp.union_all(kept)
            keep=np.isclose(z[:,0],1.976)
        elif m=='Bay2 chalk':
            saved['main']=sp.union_all(sp.polygons(t[np.isclose(z[:,0],2.075)]))
            keep=np.zeros(len(ix),bool)
        elif m=='Bay2 timber':
            keep=np.zeros(len(ix),bool)
        elif m in ('Bay2 cove','Bay2 rush','Bay2 moss','Bay2 tea'):
            assert not ((t[:,:,1].min(1)<1006)&(t[:,:,1].max(1)>1006)).any()
            keep=~north
        else:continue
        replace[p['indices']]=ix[keep].tobytes()
    return saved


def adjust_canopy(base,barrier,replace):
    pairs=[]
    for n,m,p in indexed(base):
        if n!=AXIS+'/Canopy':continue
        stem=m=='Bay2 stem'
        ix=_array(*base,p['indices']).reshape(-1,(20 if stem else 54)*3)
        v=_array(*base,p['attributes']['POSITION'])[ix]
        entry=p['indices'],ix,v.mean(axis=1)[:,[0,2]]*[1,-1]
        if stem:root=entry
        else:pairs.append(entry)
    aid,ix,xy=root
    trunk=cKDTree(xy)
    touch=sp.contains_xy(barrier,*xy.T)
    replace[aid]=ix[~touch].tobytes()
    ids=[]
    for key,indices,centres in pairs:
        d,linked=trunk.query(centres)
        assert d.max()<.12
        ids.extend(linked)
        replace[key]=indices[~touch[linked]].tobytes()
    assert len(ids)==len(set(ids))==len(xy)
    return dict(previous=len(xy),retained=int((~touch).sum()),conflicts=int(touch.sum()))


def trail(pts,w):
    return curve(pts,1.8).buffer(w/2,quad_segs=5)


def garden(saved):
    # Preserve the plaza and amphitheatre. Replace the orphaned remnant at
    # the western bend with a crossing and a short curved approach.
    core=sp.union_all([box(2190,462,2400,736),box(2238,775,2394,979)])
    usable=saved['walk'].intersection(core).difference(sp.union_all([
        box(2350,955,2378,986),box(2320,830,2356,850)]))
    paths=[p for p in parts(usable) if p.area>20]
    spine=trail([(2311,1017),(2306,1050),(2294,1082),(2284,1112),(2288,1154),
                 (2301,1184),(2315,1227),(2304,1263),(2286,1309),(2287,1355)],7.25)
    paths.append(spine)
    for width,controls in [
        (3.8,[(2235,643),(2239,649),(2247,653),(2256,660)]),
        (6,[(2316,847),(2330,836),(2345,833),(2359,835)]),
        (5,[(2345,625),(2371,634),(2399.4,634.5)]),
        (4.6,[(2393,558),(2396.5,576),(2396.7,634),(2395.8,670),(2393,692)]),
        (4.5,[(2244,700),(2260,689),(2280,681)]),
        (4,[(2251,800),(2274,805),(2297,797),(2307,790)]),
        (6.3,[(2241,861),(2261,860)]),
        (4,[(2251,884),(2268,875)]),
        (4.2,[(2363,795),(2382,793),(2398.3,795)]),
        (6.5,[(2382,836),(2398.3,836)]),(5.3,[(2384,931),(2398.3,926)]),
        (5,[(2359,949),(2358,959),(2357,979)]),
        (4.8,[(2357,1017),(2350,1057),(2354,1090),(2365,1135),(2357,1178),
              (2336,1209),(2315,1227)]),
        (4.8,[(2251.9,1054),(2274,1054),(2306,1050),(2325,1055),(2350,1057)]),
        (4.4,[(2251.9,1098),(2272,1096),(2294,1082),(2311,1079),(2337,1081),(2354,1090)]),
        (4.7,[(2251.9,1111),(2284,1112),(2312,1105),(2357,1102),(2398,1105)]),
        (3.8,[(2288,1154),(2300,1170),(2316,1184),(2335,1189),(2357,1178)]),
        (4.1,[(2301,1184),(2316,1184)]),
        (3.8,[(2315,1227),(2355,1226),(2398,1222)]),
        (4.5,[(2284,1112),(2265,1154),(2261,1204),(2277,1255),(2304,1263)]),
        (3.8,[(2261,1204),(2284,1215),(2315,1227)]),
        (4,[(2304,1263),(2330,1267),(2367,1252),(2398,1222)]),
        (4,[(2398,1105),(2398,1179),(2398,1222),(2398,1281),(2393.5,1309)]),
        (4.3,[(2287,1355),(2312,1344),(2357,1325),(2393.5,1309)]),
        (4.5,[(2287,1355),(2272,1363),(2254,1372)]),
        (3.6,[(2410,1355),(2408,1365),(2405.5,1375.4)])]:
        paths.append(trail(controls,width))
    paths.extend([box(2314,1055,2334,1080),box(2309,1176,2325,1193)])
    return sp.union_all(paths),spine.union(saved['main'].intersection(core))


def education(s):
    # Two low ridge lights over the greenhouse and a south vestibule.
    g=G+'Conservatory'
    footprint=box(2316,1062,2332,1077)
    slab(s,g,'basalt',footprint.buffer(.23,join_style=2),1.9,2.16)
    for x in (2316,2324):
        for a,b in [(x,x+4),(x+4,x+8)]:
            za,zb=(6.12,8.36) if a==x else (8.36,6.12)
            s.mesh(g,'Bay2 clearSky',[(a,1062,za),(b,1062,zb),(b,1077,zb),(a,1077,za)],[(0,1,2,3)])
            for y in np.linspace(1062,1077,7):
                s.rod(g,'Bay2 porcelain',(a,y,za+.05),(b,y,zb+.05),.105,5)
            for y in (1062,1077):
                s.mesh(g,'Bay2 tinted',[(a,y,2.16),(b,y,2.16),(b,y,zb),(a,y,za)],[(0,1,2,3)])
                for u in (a,a+2,b):
                    z=za+(zb-za)*(u-a)/4
                    s.rod(g,'Bay2 satin',(u,y,2.16),(u,y,z),.12,5)
        for u,z in [(x,6.12),(x+4,8.36),(x+8,6.12)]:
            s.rod(g,'Bay2 satin',(u,1062,z),(u,1077,z),.13,6)
    for x in (2316,2332):
        s.mesh(g,'Bay2 waterGlass',[(x,1062,2.16),(x,1077,2.16),(x,1077,6.12),(x,1062,6.12)],[(0,1,2,3)])
        for y in np.linspace(1062,1077,7):
            s.rod(g,'Bay2 satin',(x,y,2.16),(x,y,6.12),.13,6)
    slab(s,g,'satin',box(2321,1060.3,2327,1062.2),4.95,5.1)
    slab(s,g,'shadowGlass',box(2322,1061.84,2326,1062.1),2.16,4.93)
    g=G+'Outdoor classroom'
    slab(s,g,'timber',box(2309,1176,2325,1193),1.88,2.115)
    for x in (2310,2324):
        for y in (1177,1185,1192):
            s.rod(g,'Bay2 timber',(x,y,2.10),(x,y,5.79),.17,6)
        s.rod(g,'Bay2 timber',(x,1176,5.75),(x,1193,5.75),.25,6)
    for y in np.arange(1176,1193,.71):
        s.rod(g,'Bay2 timber',(2309,y,5.91),(2325,y,5.91),.21,5)
    for y in (1178,1180,1189,1191):
        slab(s,g,'timber',box(2312,y,2322,y+.54),2.11,2.55)
    return footprint,box(2309,1176,2325,1193)


def cross(s,roads):
    # Intersect each strip with the actual triangles, preserving lane widths
    # and traffic islands. The paint is at the same offset as existing marks.
    footprints=[]
    for key,a,b,width,n in CROSSINGS:
        g=G+'Crossing/'+key
        axis=Line([a,b])
        stops=[axis.project(Point(x)) for piece in sp.get_parts(axis.intersection(roads))
               for x in (piece.coords[0],piece.coords[-1])]
        assert len(stops)==2*n,(key,stops)
        lo,hi=min(stops),max(stops)
        d=np.array(b,dtype=float)-a
        d/=axis.length
        side=np.array([-d[1],d[0]])
        def p(t,h):return tuple(a+d*t+side*h)
        def strip(x,y,w):
            return Polygon([p(x,-w/2),p(y,-w/2),p(y,w/2),p(x,w/2)])
        cut=strip(0,axis.length,width)
        footprints.append(cut)
        asphalt=cut.intersection(roads)
        flat(s,g,'crossing pavement',asphalt,1.077)
        for i in range(0,len(stops),2):
            start,end=sorted(stops[i:i+2])
            count=round((end-start)/.95)
            for t in np.linspace(start+.56,end-.56,count):
                flat(s,g,'porcelain',strip(t-.234,t+.234,width-.26).intersection(asphalt),1.554)
        for patch in parts(cut.difference(roads)):
            top=[]
            def height(x,y):
                at=axis.project(Point(x,y))
                if at<lo:
                    return 1.14+.935*max(0,1-at/(lo-1.1))
                elif at>hi:
                    boost=-.225 if key.startswith('East ') else .935
                    return 1.14+boost*max(0,(at-hi-1.1)/(axis.length-hi-1.1))
                return 1.14
            for tri in sp.get_parts(sp.constrained_delaunay_triangles(patch)):
                top=[(x,y,height(x,y))for x,y in sp.orient_polygons(tri).exterior.coords[:-1]]
                s.mesh(g,'Bay2 bridge approach',top,[(0,1,2)])
            for a0,b0 in zip(patch.exterior.coords,patch.exterior.coords[1:]):
                if math.dist(a0,b0)<.001:continue
                s.mesh(g,'Bay2 basalt',[(*a0,.18),(*b0,.18),(*b0,height(*b0)),(*a0,height(*a0))],[(0,1,2,3)])
    return sp.union_all(footprints)


def pavement(s,paths,main,roads,piazza,crossings):
    track=paths.difference(crossings)
    assert track.intersection(roads).area<.001
    g=G+'Paths'
    flat(s,g,'sand',track,2.055)
    flat(s,g,'chalk',track.intersection(main),2.084)
    curb=track.buffer(.36,quad_segs=3).difference(crossings.union(roads)).difference(piazza)
    flat(s,g,'basalt',curb,2.018)
    for poly in parts(curb):
        for ring in (poly.exterior,*poly.interiors):
            for a,b in zip(ring.coords,ring.coords[1:]):
                if math.dist(a,b)<.001:continue
                s.mesh(g,'Bay2 edge wall',[(*a,.16),(*b,.16),(*b,2.018),(*a,2.018)],[(0,1,2,3)])
    # Interpret the old kidney-shaped unverified pond as a vegetated
    # low point. No new permanent water body is asserted.
    basin=trail([(2303,1128),(2317,1133),(2333,1155),(2330,1163)],21).difference(paths.buffer(1.7))
    for i,(w,m) in enumerate([(4,'tea'),(0,'rush'),(-4,'moss')]):
        flat(s,G+'Understory',m,basin.buffer(w).difference(paths.buffer(.65)),1.935+.014*i)
    return track


def inspect(base):
    roads=sp.union_all([v for k,v in cover(*base,WINDOW).items() if k in HARD])
    walk=footprint(base,lambda n,m:n==G+'Paths' and m=='Bay2 sand')
    allpaths=[walk]
    rows=[]
    for key,a,b,width,n in CROSSINGS:
        crossing=footprint(base,lambda name,mat:name==G+'Crossing/'+key and
                           mat in ('Bay2 crossing pavement','Bay2 bridge approach'))
        allpaths.append(crossing)
        line=Line([a,b])
        assert crossing.buffer(.002).covers(line),key
        assert crossing.intersection(roads).area>n*13
        rows.append([key,*a,*b,round(line.length,2),n,round(crossing.intersection(roads).area,2)])
    joined=sp.union_all(allpaths)
    # Use a two millimetre tolerance for the GLB float32 conversion.
    networks=[p for p in parts(joined.buffer(.002))if p.area>.5]
    assert len(networks)==1,[(q.area,q.bounds)for q in networks]
    gaps={k:round(Point(xy).distance(joined),4)for k,xy in CONTROLS.items()}
    assert max(gaps.values())<.01,gaps
    assert walk.intersection(roads).area<.002
    water=footprint(base,lambda n,m:n==AXIS and m=='Bay2 cove')
    roofs=footprint(base,lambda n,m:n=='Buildings/Supplemental mapped footprints/Regional context' and m=='Site roofs')
    terrace=footprint(base,lambda n,m:(n==AXIS+'/Arts lawn' and m=='Bay2 timber') or
                      (n==AXIS+'/Crystal hill' and m=='Bay2 shadowGlass'))
    for q in (water,roofs,terrace):
        assert joined.intersection(q).area<.002,joined.intersection(q).bounds
    write_csv(OUT/'绿轴过街.csv','路口 起东m 起北m 终东m 终北m 全长m 车道幅数 横跨路面㎡',rows)
    return dict(connected_at_2mm=len(networks),crossings=len(rows),control_gap_m=gaps,
                walk_road_m2=round(walk.intersection(roads).area,5),
                walk_water_m2=round(joined.intersection(water).area,5),
                regional_roof_overlap_m2=round(joined.intersection(roofs).area,5),
                stage_and_glass_overlap_m2=round(joined.intersection(terrace).area,5))


def apply(doc,blob):
    base=doc,blob
    assert 'campusPathRepair' not in doc['extras']
    WORK.mkdir(parents=True,exist_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    s=Scene()
    palette(s)
    for name,color in [('bridge approach','d5ceb9'),('edge wall','b8af9c'),('crossing pavement','a7aba8')]:
        s.mat('Bay2 '+name,color,.01,.84)
    replace={}
    saved=grounds(base,replace)
    roads=sp.union_all([v for k,v in cover(*base,WINDOW).items() if k in HARD])
    paths,main=garden(saved)
    crossing=cross(s,roads)
    glass,classroom=education(s)
    track=pavement(s,paths,main,roads,saved['piazza'],crossing)
    obstacle=sp.union_all([track.buffer(.68),crossing.buffer(.68),glass.buffer(3.8),classroom.buffer(3)])
    stats=dict(programme=SOURCE,reference=REF,interpretation='Inferred routes, elevations, crossings, outdoor classroom and conservatory placement.',
               trees=adjust_canopy(base,obstacle,replace))
    for batches in s.groups.values():
        for batch in batches.values():
            pts=np.asarray(batch.p,dtype='f').reshape(-1,3)
            ix=np.asarray(batch.i).reshape(-1,3)
            t=pts[ix].astype(float)
            good=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-8
            batch.i=array('I',ix[good].ravel())
    stats['geometry']=s.save(WORK/'axis.glb')
    result=combine(base,read_glb(WORK/'axis.glb'),replace,replace_paths=set())
    assert result[0]['extras']==doc['extras']
    stats['verification']=inspect(result)
    result[0]['extras']['campusPathRepair']=stats
    (OUT/'绿轴复核.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Campus result',stats,flush=True)
    return result


if __name__=='__main__':
    write_glb(WORK/'checked.glb',*apply(*read_glb(BASE)))
    print(inspect(read_glb(WORK/'checked.glb')))

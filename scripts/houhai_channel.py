"""Commercial frontage, podiums and the tree-lined channel behind the theatre."""
import math
import numpy as np
import shapely as sp
from shapely.geometry import Point,box,LineString
from shapely.affinity import rotate
from atlas2_sites import parts,rim,slab
from atlas2_audit import data
from bay_blocks import rect,oval,union,Grounds
from one_bay import panel
from yuehai_streets import flat
from replace_mapped_parts import crop_parts
from build_houhai import source

FLOORS={'B2806':7,'B2807':7,'B2897':32,'B2853':15,'B2097':24,'B2084':25,'B0478':4}
TARGETS=list(FLOORS)
GARDEN='Landscape/Theatre waterfront'
ROOT='Buildings/Coastal retail frontage/'
HEIGHTS={'B0478':18.0}


def model(s,k,g,p,h):
    n=FLOORS[k]
    podium=n<10
    glass='blueglass' if k in ('B2097','B2897','B2806') else 'baywindow'
    style='sandstone' if k in ('B2853','B0478','B2807') else 'soft'
    z=h-(2.2 if podium else 3.9)
    slab(s,g,glass,p,.18,z)
    floor=z/n
    for q in parts(p):
        for ring in [q.exterior,*q.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                length=math.dist(a,b)
                if length<.55:continue
                pitch=3.2 if podium else 2.48
                cols=max(1,round(length/pitch))
                for j in range(cols):
                    t=j/cols
                    panel(s,g,'Bay2 '+style,a,b,.28,z,.075,t,t+min(.58 if podium else .21,length/cols)/length)
                    if not podium and j%4==0:
                        panel(s,g,'Bay2 frost',a,b,2,z,.14,t,t+min(.41,length/cols)/length)
                for i in range(1,n+1):
                    top=i*floor
                    panel(s,g,'Bay2 '+style,a,b,top-(.88 if podium else .45),top,.09)
                    if podium or i%6==0:panel(s,g,'Bay2 edge',a,b,top-.19,top,.19)
    slab(s,g,'stone',p,z,z+.39)
    roof=p.buffer(-.88,join_style='mitre')
    flat(s,g,'concrete' if podium else 'slate',roof,z+.43)
    rim(s,g,p,z+.38,style,.64,1.26 if podium else 2.58)
    rim(s,g,p,z+(1.64 if podium else 2.96),'edge',.74,.15)
    # Equipment set back from the curtain wall. The banks are schematic.
    x,y=p.centroid.coords[0]
    direction=-7 if k!='B2084' else 17
    deck=roof.buffer(-2.8,quad_segs=2)
    if podium:
        use=union(*(rect(x+dx,y+dy,25,12,direction) for dx in (-31,0,31) for dy in (-17,10)))
        cap=deck.intersection(use)
        garden=deck.difference(cap.buffer(2.4))
        green=garden.difference(garden.buffer(-2,quad_segs=2))
        flat(s,g,'hedge',green,z+.54)
    else:
        cap=deck.intersection(rect(x,y,34 if k!='B2853' else 23,18,direction))
    slab(s,g,'rail',cap,z+.43,h-.46)
    rim(s,g,cap,h-.46,'edge',.44,.46)
    flat(s,g,'slate',cap.buffer(-.54),h-.39)
    for off in np.arange(-46,47,2.5):
        band=rotate(rect(x+off,y,.57,75),direction,(x,y)).intersection(cap.buffer(-.68))
        flat(s,g,'tin',band,h-.16)
    if k=='B0478':
        # A green central courtyard between the north tower and light east roof.
        turf=oval(-1217,184,25,12,-7).intersection(roof)
        flat(s,g,'sod',turf.difference(cap.buffer(.32)),z+.62)


def river(s,d,plans):
    land=Grounds(s,d,plans,(-1870,-112,-1102,316))
    g=GARDEN+'/Banks'
    water=land.ground['pond'].intersection(box(-1862,-90,-1124,102))
    # Preserve the mapped through streets, the walkways at their ends and
    # the existing plaza bridges. Keep the southern school entrances clear.
    paths=land.ground['path']
    reserve=land.road.buffer(1.35)
    wet=water.difference(reserve).difference(paths.buffer(.48))
    for k,p in plans.items():
        if wet.intersects(p):wet=wet.difference(p.buffer(.25))
    flat(s,g,'deep',wet,1.04)
    inset=wet.buffer(-1.1,quad_segs=2)
    flat(s,g,'pool',inset,1.08)
    margin=water.buffer(1.26).difference(water).intersection(land.green)
    flat(s,g,'stone',margin,1.17)
    trail=water.buffer(5.72).difference(water.buffer(2.58)).intersection(land.green)
    flat(s,g,'path',trail,1.21)
    verge=water.buffer(16.25,quad_segs=4).difference(water.buffer(1.37)).intersection(land.green)
    verge=verge.difference(trail.buffer(.24))
    flat(s,g,'sod',verge,1.16)
    flat(s,g,'garden',verge.buffer(-1.86),1.23)
    land.grove(g,verge.buffer(-.45),612,1.24,923,2.26,4.25)
    # Short pedestrian spans only where mapped paths cross water.
    crossings=water.intersection(paths).difference(reserve)
    for p in parts(crossings):
        if p.area<4:continue
        slab(s,g,'deck',p,1.10,1.39)
        trim=p.boundary.intersection(paths.boundary).buffer(.19).intersection(p)
        slab(s,g,'stone',trim,1.39,1.61)
    g=GARDEN+'/Forecourts'
    # Sheltered planting around the west towers and the theatre forecourt.
    beds=union(rect(-1844,169,19,165,-6),rect(-1791,107,95,17,-7),rect(-1693,154,12,118,-7),
               rect(-1552,57,14,48,-8),rect(-1440,98,15,130,-14),rect(-1323,58,10,56,-14),
               rect(-1288,74,66,8,-8),rect(-1170,22,13,75,-17),rect(-1315,181,155,6,-8),
               rect(-1483,186,98,8,-7),rect(-1616,199,109,6,-7))
    plaza=union(rect(-1765,160,160,114,-7),rect(-1246,22,167,105,-7),
                rect(-1468,188,362,28,-7)).intersection(land.green).difference(water.buffer(17))
    flat(s,g,'patio',plaza,1.17)
    for x in (-1817,-1791,-1765,-1739,-1713,-1285,-1262,-1239,-1216,-1193):
        stripe=rect(x,151 if x<-1500 else 22,.82,140,-7)
        flat(s,g,'edge',stripe.intersection(plaza),1.20)
    trees=beds.intersection(land.green).difference(water.buffer(17))
    flat(s,g,'turf',trees,1.26)
    land.grove(g,trees,279,1.28,316,1.84,3.28)
    ground=union(wet,margin,trail,verge,crossings,plaza,trees)
    assert ground.intersection(land.road).area<.01
    return dict(planting=land.planted,bank_path_m2=round(trail.area),water_m2=round(wet.area),
                ground_road_m2=round(ground.intersection(land.road).area,3))


def build(s,base,d,plans,rows,replace,skip):
    doc,blob=base
    clean=dict(doc,meshes=[m for m in doc['meshes'] if not m['name'].endswith('/Roof edges and bays')])
    replace.update(crop_parts(clean,blob,TARGETS))
    stats=river(s,d,plans)
    groups,notes,refs={},{},{}
    ev=data('houhai/metric-evidence.json.gz')['records']
    all_roads=Grounds(s,d,plans,(-1880,-30,-1100,316)).road
    for k in TARGETS:
        g=groups[k]=next((m['name'] for m in clean['meshes'] if m['name'].startswith('Buildings/Map inventory/'+k+' ')),ROOT+k)
        p=plans[k]
        # The hotel and the low podium have overlapping map polygons.
        # Partition them at their actual boundary and leave the street clear.
        other=union(*[q for j,q in plans.items() if j!=k and p.intersects(q)
                      and not (j=='B0478' and k=='B2084') and not (j=='B2806' and k=='B2897')])
        site=p.difference(other).difference(all_roads.buffer(.22))
        assert site.intersection(all_roads).area<.01 and site.intersection(other).area<.01
        h=HEIGHTS.get(k,rows[k][5])
        model(s,k,g+'/Envelope and roof',site,h)
        if k=='B0478':
            note='底图原用 5 米。按航片与相邻商业裙楼比例估高约 18 米，退让道路并扣除与塔楼共用的平面范围，内部庭院估绘。'
        else:
            assert ev[k]['attrs']['num_floors']==FLOORS[k]
            note='保留底图 '+str(FLOORS[k])+' 层与原图鉴高度。玻璃分格、屋顶设备分区与内收轮廓参考航片估绘。'
        notes[k]=('后海商业街区',note)
        refs[k]=' | '.join([*[v['url'] for v in ev[k].get('osm_refs',[])],source(*rows[k][3:5])])
    stats.update(sources=refs,groups=groups,heights=HEIGHTS)
    return notes,stats

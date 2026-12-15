"""School, commercial halls and waterfront apartments south of Poly Theatre."""
from collections import Counter
import numpy as np
from shapely.affinity import rotate
from shapely.geometry import Point

from atlas2_audit import data
from atlas2_sites import slab, rim, parts
from bay_blocks import rect, oval, union, Grounds
from yuehai_streets import surface, flat
from aerospace_district import facade, rooftop
from campus_infill import walls
from replace_mapped_parts import crop_parts, _array
from build_houhai import source


HEIGHTS={'B0367':9,'B0369':7,'B0370':12,'B0374':13,'B0475':52}
FLOORS={'B2177':5,'B2020':18,'B2350':11,'B2351':11}
TARGETS=list(HEIGHTS)+list(FLOORS)+['B0371','B0372','B0373','B1391']
NAMES={'B2177':'保利剧院南侧 · 校园教学楼','B1391':'观海台 · 北侧裙房',
       'B2020':'观海台 · 北翼','B2350':'观海台 · 东院','B2351':'观海台 · 西院'}
GROUP='Buildings/Houhai school/'
PARK='Landscape/Houhai school'


def patches(doc,blob):
    # In the original batch the three residential shells used the exact mixed
    # geometry but retained housing wall and ceramic roof materials. Match
    # every oriented triangle, including material aliases, before replacing it.
    proxy=dict(doc,materials=[dict(m,name=m['name'].replace('City housing','City mixed')
                                  .replace('City Roof ceramic','City Roof mineral'))
                              for m in doc['materials']])
    repl=crop_parts(proxy,blob,[k for k in TARGETS if k!='B1391'])
    for ai,value in crop_parts(doc,blob,['B1391']).items():
        if ai in repl:
            faces=_array(doc,blob,ai).reshape(-1,3)
            stride=faces.dtype.itemsize*3
            def chunks(raw):
                return [raw[i:i+stride] for i in range(0,len(raw),stride)]
            missing=Counter(chunks(faces.tobytes()))-Counter(chunks(value))
            keep=[]
            for face in chunks(repl[ai]):
                if missing[face]:missing[face]-=1
                else:keep.append(face)
            assert not any(missing.values())
            value=b''.join(keep)
        repl[ai]=value
    return repl


def draw(s,g,k,p,h):
    x,y=p.centroid.coords[0]
    if k=='B0371':
        slab(s,g,'tin',p,h-.43,h)
        for i in range(-3,4):
            for j in (-3,3):
                a=rotate(rect(x+i*7,y+j,.42,.42),-15,(x,y))
                slab(s,g,'steel',a,.28,h-.43)
        return
    dorm=k in ('B2020','B2350','B2351')
    z=h-(2.5 if dorm or k=='B0475' else 1.45 if h>8 else .8)
    if k=='B1391':
        slab(s,g,'baywindow',p,.3,z)
        facade(s,g,p,.5,z,2,'ribbon')
        slab(s,g,'stone',p,z,h-.55)
        rim(s,g,p,h-.55,'ivory',.3,.55)
        flat(s,g,'sod',p.buffer(-1.35),h-.49)
        return
    school=k in ('B0367','B2177')
    if dorm or school:
        slab(s,g,'sandstone' if dorm else 'frost',p,.3,z)
        walls(s,g,p,.49,z,FLOORS.get(k,2),'dorm' if dorm else 'lab')
    elif k=='B0475':
        slab(s,g,'blueglass',p,.3,z)
        facade(s,g,p,.6,z,14,'fin')
    else:
        slab(s,g,'slate' if k=='B0370' else 'concrete',p,.3,z)
        facade(s,g,p,.55,z,2 if h>6 else 1,'punch')
    flat(s,g,'tile' if dorm or school else 'slate' if k=='B0370' else 'soft',p,z+.023)
    rim(s,g,p,z,'frost',.38,.62)
    inside=p.buffer(-1.22,join_style='mitre')
    if k=='B0475':
        rooftop(s,g,p.buffer(-4),z,h,-15)
        return
    local=rotate(inside,14,(x,y))
    x0,y0,x1,y1=local.bounds
    # Break the three classroom wings and apartment courts into stair bays.
    cores=[]
    for a in np.arange(x0+6,x1,21 if dorm else 29):
        for b in np.arange(y0+4,y1,14):
            cell=rect(a,b,8,5.8).intersection(local)
            if cell.area>23:cores.append(cell)
    if not cores:
        u,v=local.representative_point().coords[0]
        cores=[rect(u,v,6,4).intersection(local)]
    for j,q in enumerate(cores):
        roof=rotate(q,-14,(x,y))
        if j%4==0 and h>8 and not dorm:rooftop(s,g,roof,z,h,-14)
        else:
            slab(s,g,'trim',roof,z,h-.21)
            slab(s,g,'ivory',roof,h-.21,h)
    if k in ('B0370','B0374'):
        for b in np.arange(y0+4,y1,6):
            band=rect(x,b,x1-x0+125,.74).intersection(local).difference(union(*cores).buffer(.85))
            slab(s,g,'tin' if k=='B0370' else 'tinblue',rotate(band,-14,(x,y)),z+.04,z+.24)


def landscape(s,d,plans,land):
    bounds=(-1660,-177,-1530,-32)
    track=surface(d,'track',bounds)
    pitch=surface(d,'pitch',bounds)
    field=max(parts(pitch),key=lambda p:p.area)
    g=PARK+'/Running track'
    flat(s,g,'court',track,1.42)
    flat(s,g,'ivory',track.boundary.buffer(.09),1.45)
    for a in (1.2,2.4):
        flat(s,g,'ivory',track.buffer(-a).boundary.buffer(.063),1.48)
    flat(s,g,'sod',field,1.44)
    x,y=field.centroid.coords[0]
    lines=union(field.buffer(-1.4).boundary.buffer(.098),Point(x,y).buffer(4).boundary.buffer(.088),
                rect(x,y,34,.14,-15))
    flat(s,g,'frost',field.intersection(lines),1.47)
    g=PARK+'/Covered courts'
    c=(-1581,-81)
    def site(u,v,w,l):
        return rotate(rect(c[0]+u,c[1]+v,w,l),-15,c)
    canopy=site(0,.7,34,33)
    slab(s,g,'soft',canopy,8.4,8.85)
    for j in range(-4,5):
        slab(s,g,'frost',site(j*3.57,.7,.43,32.95),8.85,9.09)
        if j%2==0:
            for v in (-15.4,16.8):
                post=site(j*3.57,v,.38,.48)
                assert not post.intersects(track) and not post.intersects(pitch)
                slab(s,g,'steel',post,.37,8.4)
            slab(s,g,'tin',site(j*3.57,.7,.35,32.95),7.93,8.4)
    g=PARK+'/Courtyard walks'
    beds=union(rect(-1442,-179,58,38,-15),rect(-1320,-209,62,39,-15),
               oval(-1379,-174,25,48,-15),rect(-1596,-106,101,138,-15),
               rect(-1644,-95,59,95,-15),rect(-1690,-113,30,64,-15))
    paths=union(*(rect(x,y,32,26,-15).buffer(2.7).boundary.buffer(1.45)
                  for x,y in [(-1433,-181),(-1320,-210)]),
                land.ground['pond'].buffer(2.25).boundary.buffer(1.42),
                oval(-1380,-178,12,18,-15).boundary.buffer(1.38))
    safe=land.green.difference(union(track.convex_hull,pitch,canopy).buffer(1.45))
    lanes=paths.intersection(safe)
    green=beds.intersection(safe).difference(lanes.buffer(.3))
    flat(s,g,'patio',lanes,1.51)
    flat(s,g,'sod',green,1.43)
    land.grove(g,green,193,1.47,322,1.71,3.21)
    return dict(trees=land.planted,site_road_m2=round(union(green,lanes,canopy).intersection(land.road).area,3),
                track_m2=round(track.area,1),canopy_m2=round(canopy.area,1))


def build(s,base,d,plans,rows,replace,skip):
    doc,blob=base
    repl=patches(doc,blob)
    assert not set(repl).intersection(replace)
    replace.update(repl)
    land=Grounds(s,d,plans,(-1870,-275,-1225,29))
    evidence=data('houhai/metric-evidence.json.gz')['records']
    notes={};links={};groups={};drawn={}
    for k in TARGETS:
        p=plans[k]
        if k=='B1391':p=p.difference(plans['B2020'])
        if k in ('B0372','B0374'):p=p.difference(land.road.buffer(.3)).difference(plans['B3047'].buffer(.05))
        drawn[k]=p
        g=groups[k]=GROUP+k
        h=HEIGHTS.get(k,rows[k][5])
        draw(s,g,k,p,h)
        top=max(max(b.p[1::3]) for b in s.groups[g].values())
        assert abs(top-h)<.05,(k,h,top)
        if k in HEIGHTS:
            assert rows[k][5]==5
            desc=f'原底图通用 5 米，参考航片屋顶投影偏移及邻栋高度估绘为约 {h} 米，非实测。'
        elif k in FLOORS:
            assert FLOORS[k]==evidence[k]['attrs']['num_floors']
            desc=f'沿用地图记录 {FLOORS[k]} 层与模型原高，按航片估绘外墙及屋面分区。'
        else:desc='沿用原底图高度和轮廓，屋面与支架细节估绘。'
        if k in ('B2020','B1391','B2350','B2351'):desc+='观海台依据院内地图点位，分翼名称按相对位置暂称。'
        if k=='B2177':desc+='校名待核，北侧球场顶棚依航片估绘。'
        notes[k]=('保利剧院南侧街坊',desc)
        links[k]=' | '.join([*[r['url'] for r in evidence[k].get('osm_refs',[])],source(*rows[k][3:5])])
    stats=landscape(s,d,plans,land)
    stats['building_road_m2']=round(sum(p.intersection(land.road).area for p in drawn.values()),3)
    stats['building_overlap_m2']=round(sum(p.intersection(q).area for k,p in drawn.items()
        for j,q in {**plans,**drawn}.items() if j!=k and p.intersects(q)),3)
    assert stats['site_road_m2']==stats['building_road_m2']==stats['building_overlap_m2']==0
    stats.update(groups=groups,heights=HEIGHTS,sources=links,names=NAMES)
    return notes,stats

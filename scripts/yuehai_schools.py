"""Campus blocks and sports grounds beside Yuehai Subdistrict Culture and Sports Centre."""
import math
from collections import Counter
import numpy as np
import shapely as sp
from shapely.geometry import Point, LineString, Polygon, box
from atlas2_sites import slab,rim,parts
from atlas2_audit import data
from bay_blocks import Grounds,rect,union
from build_houhai import source
from yuehai_streets import flat,surface
from talent_park import rod
from one_bay import panel
from replace_mapped_parts import crop_parts,_array

GROUP='Buildings/Yuehai school blocks/'
LAND='Landscape/Yuehai school grounds/'
HEIGHTS={'B0616':15.,'B0617':25.,'B0618':22.,'B0619':19.,'B0622':29.}
TARGETS=[*HEIGHTS,'B2863']
BOUNDS=(-279,717,144,900)


def shell(s,g,p,top,n,style):
    hall=style=='B2863'
    step=top/n
    slab(s,g,'stone' if hall else 'sandstone',p,.21,top)
    rim(s,g,p,top,'frost',.4,.68)
    # Separate the main gym lighting bands from the shallower office windows.
    for q in parts(p):
        for ring in [q.exterior,*q.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                length=math.dist(a,b)
                if length<2.6:continue
                for j in range(n):
                    z=j*step
                    material='blueglass' if hall and (j<2 or j>=9) else 'baywindow'
                    panel(s,g,'Bay2 '+material,a,b,z+step*.24,z+step*.84,.06,.035,.965)
                    panel(s,g,'Bay2 '+('trim' if hall else 'frost'),a,b,z+step*.84,z+step*.99,.34,.01,.99)
                    if hall and j%3==2:panel(s,g,'Bay2 soft',a,b,z+step*.71,z+step*.86,.42,.036,.964)
                count=max(1,round(length/(2.7 if hall else 3.5)))
                for j in range(1,count):
                    width=(.24 if j%3 else .4)/length
                    panel(s,g,'Bay2 '+('frost' if hall else 'stone'),a,b,.65,top,.16,j/count-width,j/count+width)
                if length>9:
                    for side in (.016,.965):panel(s,g,'Bay2 '+('soft' if hall else 'clay'),a,b,.24,top,.21,side,side+.018)


def roofs(s,g,k,p,h):
    hall=k=='B2863'
    z=h-(4.5 if hall else 2.3)
    n=12 if hall else round(z/3.65)
    shell(s,g,p,z,n,k)
    core=p.buffer(-.65,join_style='mitre')
    flat(s,g,'gravel' if hall else 'pebble',core,z+.07)
    if hall:
        # The northern span has a single pale roof. The southern strip contains visible equipment.
        span=core.intersection(box(-40,836,6,899))
        slab(s,g,'soft',span,z+.1,h-.28)
        for j in range(17):
            q=rect(-36+j*2.35,866,.19,70).intersection(span)
            slab(s,g,'frost',q,h-.28,h)
        for y in range(840,892,9):
            q=rect(-16,y,50,.15).intersection(span)
            slab(s,g,'edge',q,h-.28,h-.11)
        for j in range(4):
            x=-32+j*8.4
            equipment=rect(x,821,7.8,14).intersection(core)
            slab(s,g,'steel',equipment,z+.08,h-2.46)
            rim(s,g,equipment,h-2.46,'frost',.25,.55)
            for t in (-1,1):
                pit=Point(x,821+t*3.3).buffer(2.78,quad_segs=4).intersection(equipment)
                slab(s,g,'slate',pit,h-2.46,h-2.05)
                flat(s,g,'haze',pit.buffer(-.8),h-2)
        return
    turf=k in ('B0616','B0617')
    for q in parts(p.buffer(-2.2,join_style='mitre')):
        if q.area<8:continue
        flat(s,g,'turf' if turf else 'tile',q,z+.12)
    boxes={
        'B0616':[(-35,763,7,27),(-18,781,21,7)],
        'B0617':[(-141,759,29,6),(-124,817,26,13),(-158,827,11,13)],
        'B0618':[(92,866,19,4),(122,829,8,34),(94,799,19,5),(89,830,19,5)],
        'B0619':[(-202,878,31,6),(-222,856,34,5),(-235,823,24,6),(-258,816,10,9)],
        'B0622':[(-153,873,14,18),(-137,872,13,18),(-126,872,7,21)]
    }
    for x,y,w,d in boxes[k]:
        q=rect(x,y,w,d).intersection(core)
        slab(s,g,'stone',q,z+.14,h-.32)
        flat(s,g,'haze',q,h-.26)
        if k=='B0622' and x==-126:continue
        vertical=d>w
        for j in range(0,int(max(w,d)),2):
            strip=rect(x,y-d/2+j+.2,w,.34) if vertical else rect(x-w/2+j+.2,y,.34,d)
            slab(s,g,'frost',strip.intersection(q),h-.32,h)
    if k=='B0622':
        for y in [866,872,878]:
            q=Point(-126,y).buffer(2.33,quad_segs=5)
            slab(s,g,'slate',q,h-.26,h-.05)


def fields(s,d,plans):
    grounds=Grounds(s,d,plans,BOUNDS)
    safe=grounds.free
    hard=union(surface(d,'track',BOUNDS),surface(d,'pitch',BOUNDS))
    tracks=[]
    for track in parts(surface(d,'track',BOUNDS)):
        g=LAND+('East' if track.centroid.x>0 else 'West')
        q=Polygon(track.exterior).intersection(safe)
        tracks.append(q)
        flat(s,g,'track' if track.centroid.x>0 else 'terracotta',q,1.64)
        inner=union(*[Polygon(r) for r in track.interiors]).intersection(q)
        flat(s,g,'sod',inner,1.76)
        for j in range(1,5):
            line=inner.buffer(j*1.18,quad_segs=4).boundary.buffer(.085)
            flat(s,g,'ivory',line.intersection(q),1.69)
    g=LAND+'Games'
    for q in parts(surface(d,'pitch',BOUNDS)):
        x,y=q.centroid.coords[0]; q=q.intersection(safe)
        basketball=x>0 and y<820
        football=x<0 or 820<y<860
        flat(s,g,'tinblue' if basketball else ('grove3' if football else 'court'),q,1.82)
        if x<0:
            for j in range(0,10,2):
                flat(s,g,'sod',rect(x,y-19.4+4.24*j,33,4.2).intersection(q),1.85)
        horizontal=football and x>0
        def local(u,v):
            return (x+v,y+u) if horizontal else (x+u,y+v)
        def paint(path):
            flat(s,g,'ivory',path.buffer(.112,quad_segs=3).intersection(q),1.907)
        w,h=(18,36) if horizontal else (26,40) if x<0 else (14,27)
        def band(u,v,a,b):
            return rect(*local(u,v),b if horizontal else a,a if horizontal else b)
        paint(band(0,0,w,h).boundary)
        paint(LineString([local(-w/2,0),local(w/2,0)]))
        paint(Point(x,y).buffer(3.4 if football else 1.7).boundary)
        for sign in (-1,1):
            paint(band(0,sign*(h/2-2.4),w*.46,4.8).boundary)
            if not basketball:continue
            a,b=local(0,sign*(h/2-.6))
            rod(s,g,'steel',(a,b,1.91),(a,b,5.14),.09)
            s.box(g,'Bay2 frost',a,b,4.9,1.84,.15,1.08)
            paint(Point(*local(0,sign*(h/2-4.8))).buffer(1.65).boundary)
    games=union(hard,*tracks)
    west=Polygon([(-275,885),(-106,886),(-104,750),(-215,747),(-275,798)])
    east=Polygon([(-50,895),(136,893),(137,778),(95,731),(40,721),(-48,739)])
    yard=union(west,east).intersection(safe).difference(games.buffer(.4))
    flat(s,LAND+'Courts','patio',yard,1.53)
    planting=union(rect(-263,801,20,28),rect(-95,811,19,159),rect(-62,811,21,155),
                   rect(44,893,143,10),rect(-182,891,151,11),rect(13,785,8,104),
                   rect(114,760,43,17,28),rect(-239,769,39,10,-21),rect(84,748,8,44))
    gardens=planting.intersection(grounds.green).difference(games.buffer(1.25))
    flat(s,LAND+'Groves','turf',gardens,1.57)
    grounds.grove(LAND+'Groves',gardens,281,1.58,834,1.8,3.7)
    return dict(trees=grounds.planted,sports_m2=round(games.area),
                courts_road_m2=round(union(yard,gardens,*tracks).intersection(grounds.road).area,3))


def build(s,base,d,plans,rows,replace,skip):
    doc,blob=base
    clean=dict(doc,meshes=[m for m in doc['meshes'] if not m['name'].endswith('/Roof edges and bays')])
    groups={};notes={};links={};drawn={}
    patches=crop_parts(clean,blob,TARGETS)
    # Some sector primitives are shared with the adjoining residential buildings.
    for ix,new in patches.items():
        if ix in replace:
            old=_array(clean,blob,ix).reshape(-1,3)
            def retained(value):return Counter(map(tuple,np.frombuffer(value,dtype=old.dtype).reshape(-1,3)))
            counts=retained(replace[ix]) & retained(new)
            keep=[]
            for face in old:
                key=tuple(face)
                if counts[key]:
                    keep.append(face);counts[key]-=1
            new=np.asarray(keep,dtype=old.dtype).tobytes()
        replace[ix]=new
    road=surface(d,'road',BOUNDS)
    evidence=data('houhai/metric-evidence.json.gz')['records']
    poi=data('houhai/city-inventory.json.gz')['buildings'][2862]
    for k in TARGETS:
        p=plans[k]
        if k=='B2863':
            p=max(parts(p.difference(road.buffer(.62))),key=lambda a:a.area)
        drawn[k]=p
        name=next((m['name'] for m in clean['meshes'] if m['name'].startswith('Buildings/Map inventory/'+k+' ')),None)
        g=groups[k]=name or GROUP+k
        if name:skip.add(name+'/Roof edges and bays')
        h=HEIGHTS.get(k,rows[k][5])
        target=g+'/Revised wings'
        roofs(s,target,k,p,h)
        top=max(max(batch.p[1::3])for batch in s.groups[target].values())
        assert abs(top-h)<.045,(k,top,h)
        if k=='B2863':
            assert evidence[k]['attrs']=={'height':80.,'num_floors':12}
            assert poi['name']==rows[k][1] and p.contains(Point(*poi['source_local']))
            detail='粤海街道文体中心地图点位落在本栋内。底图记录 12 层、80 米，未核实整栋用途和实际高度。北侧浅色大跨屋顶、南侧机房按航片估绘，东北角避让道路。'
        else:
            assert rows[k][5]==5
            detail='原底图统一 5 米。按航片屋面与地面位置差及邻楼比例估高约 '+str(round(h))+' 米，层数和细部未实测。'
            if k=='B0622':detail+='底图为工业类，未按校舍定名。'
        notes[k]=('粤海街道文体中心与两侧校园',detail)
        links[k]=' | '.join([evidence[k]['osm_refs'][0]['url'],evidence[k]['overture_url'],source(*rows[k][3:5])])
    stats=fields(s,d,plans)
    stats.update(groups=groups,names={},sources=links,heights=HEIGHTS,
                 building_road_m2=round(sum(p.intersection(road).area for p in drawn.values()),3),
                 mapped_road_m2=round(sum(plans[k].intersection(road).area for k in TARGETS),3),
                 building_overlap_m2=round(sum(p.intersection(q).area for k,p in drawn.items()
                    for j,q in plans.items() if k!=j and p.intersects(q)),3))
    assert stats['building_road_m2']==stats['building_overlap_m2']==stats['courts_road_m2']==0
    return notes,stats

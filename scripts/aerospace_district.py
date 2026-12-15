"""Nanshan aviation and research district. East / north coordinates are local metres."""
import math
import numpy as np
import shapely as sp
from shapely.geometry import Point, Polygon, box
from shapely.affinity import rotate

from atlas2_audit import data
from atlas2_sites import slab, rim, parts
from bay_blocks import rect, oval, union, Grounds
from build_houhai import source
from one_bay import panel
from replace_mapped_parts import crop_parts
from talent_park import curve
from yuehai_streets import flat, surface

# Seven footprints had only a 5 m fallback. Rounded local estimates account for off-nadir
# displacement to the northeast relative to mapped 15-, 18- and 32-storey neighbours.
# Values represent approximate tops, including the screened plant. No change to the
# two neighbouring 32-storey towers' existing map-derived height.
HEIGHTS = {'B0492':32,'B0493':36,'B0494':57,'B0496':81,'B0497':49,'B0631':34,'B0636':37}
KNOWN = {'B1946':15,'B2030':18,'B2266':8,'B2872':32,'B2873':32,'B2680':25,'B2039':19,'B1980':17}
TARGETS = list(HEIGHTS)+list(KNOWN)
NAMES = {'B0496':'三航科技大厦','B0497':'华中科技大学深圳产学研基地 · B座所在楼群',
         'B2872':'湾区创新大厦 · 南塔','B2873':'湾区创新大厦 · 北塔'}
GROUP='Buildings/Aviation and R and D/'
PARK='Landscape/Aviation and R and D'
# The aerial shows a pale curved stripe on the dark roof decks.
STRIPE = {
    'B0636':[(-636,1452),(-623,1445),(-605,1434),(-588,1432),(-586,1408),(-596,1397),(-620,1400)],
    'B0631':[(-619,1353),(-601,1352),(-586,1346),(-583,1322),(-583,1298),(-588,1274),(-610,1298)],
    'B0493':[(-706,1205),(-708,1221),(-692,1233),(-676,1221),(-649,1225),
             (-620,1228),(-616,1236),(-636,1258)],
    'B1946':[(-960,1205),(-949,1210),(-937,1226),(-921,1224),(-910,1212)]
}


def facade(s,g,p,z,h,n,style):
    step=(h-z)/n
    if step<1:return
    for q in parts(p):
        for ring in [q.exterior,*q.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                length=math.dist(a,b)
                if length<1.65:continue
                count=max(1,round(length/(2.16 if style=='fin' else 3.1)))
                if length>4:
                    for j in range(n):
                        h0=z+j*step
                        panel(s,g,'Bay2 '+('frost' if style=='fin' else 'soft'),a,b,h0+.82*step,h0+.96*step,.14)
                        if style in ('punch','hotel'):
                            panel(s,g,'Bay2 '+('baywindow' if style=='punch' else 'glaze'),a,b,
                                  h0+.21*step,h0+.82*step,.11,.037,.963)
                        if style=='ribbon':
                            panel(s,g,'Bay2 ivory',a,b,h0+.16*step,h0+.23*step,.32)
                for j in range(1,count):
                    w=(.095 if style in ('ribbon','fin') else .36)/length
                    depth=.74 if style=='fin' and j%2 else .33
                    colour='sail' if style in ('punch','fin') else 'sandstone' if style=='hotel' else 'haze'
                    panel(s,g,'Bay2 '+colour,a,b,z,h,depth,j/count-w,j/count+w)
                    if style=='fin':
                        x,y=a[0]+(b[0]-a[0])*j/count,a[1]+(b[1]-a[1])*j/count
                        u,v=(b[1]-a[1])*depth/length,(a[0]-b[0])*depth/length
                        s.mesh(g,'Bay2 soft',[(x,y,z),(x+u,y+v,z),(x+u,y+v,h),(x,y,h)],[(0,1,2,3)])
                if length>12:
                    side=.54/length
                    panel(s,g,'Bay2 '+('pergola' if style=='hotel' else 'ivory'),a,b,z,h,.24,0,side)
                    panel(s,g,'Bay2 '+('pergola' if style=='hotel' else 'ivory'),a,b,z,h,.24,1-side,1)


def envelope(s,g,p,top,n,style):
    # Keep all rails and roof units below the published or estimated top.
    cap=top-min(2.5,top*.12)
    body={'punch':'frost','hotel':'stone','ribbon':'slate','fin':'blueglass'}[style]
    slab(s,g,'baywindow',p,.23,3.36)
    slab(s,g,body,p,3.36,cap)
    facade(s,g,p,3.39,cap,max(1,n-1),style)
    rim(s,g,p,cap,'ivory',.52,1.18)
    inner=p.buffer(-.6,join_style='mitre',mitre_limit=1.3)
    flat(s,g,'slate' if style in ('ribbon','punch') else 'tile',inner,cap+.065)
    return cap


def rooftop(s,g,p,z,h,angle=0,terrace=False):
    if p.is_empty:return
    for q in parts(p):
        if q.area<17:continue
        slab(s,g,'stone',q,z,h-.74)
        slab(s,g,'soft',q,h-.74,h-.53)
        rim(s,g,q,h-.53,'frost',.31,.53)
        c=q.centroid.coords[0]
        r=rotate(q,-angle,c)
        x,y,X,Y=r.bounds
        if terrace:
            flat(s,g,'sod',q.buffer(-.52),h-.48)
            for i in np.arange(x+2.5,X-2,4.2):
                flat(s,g,'stone',rotate(rect(i,c[1],1.15,Y-y),angle,c).intersection(q),h-.43)
            continue
        for i in np.arange(x+2.7,X-1,5.6):
            block=rotate(rect(i,(y+Y)/2,3.7,(Y-y)*.74),angle,c).intersection(q.buffer(-.5))
            if block.area<3:continue
            slab(s,g,'tinblue',block,h-.53,h-.29)
            for j in np.arange(y+2.7,Y-1,3.9):
                f=rotate(Point(i,j).buffer(1.18,quad_segs=4),angle,c).intersection(block)
                if f.area<1:continue
                flat(s,g,'slate',f,h-.25)
                flat(s,g,'tin',f.buffer(-.44),h-.22)


def western_towers(s,k,g,p,h,n):
    """Three distinct roof plans north of Software Industry Base. Keep original storey data."""
    style={'B2680':'fin','B2039':'ribbon','B1980':'punch'}[k]
    z=envelope(s,g,p,h,n,style)
    recess=p.buffer(-2.1,join_style='mitre')
    x,y=p.centroid.coords[0]
    if k=='B2680':
        # The cap has deep central notches on opposing sides and a white louvred frame.
        cut=union(*(rotate(rect(x+sign*20,y,14,13),-36,(x,y)) for sign in (-1,1)))
        cover=recess.difference(cut)
        flat(s,g,'slate',cover,z+.12)
        rim(s,g,cover,z+.13,'frost',.71,2.37)
        rim(s,g,cover.buffer(-1.1),z+.12,'steel',.51,1.85)
        rooftop(s,g,rect(x,y,19,13,-36).intersection(cover),z+.13,h,-36)
        for off in (-12,12):
            q=rotate(rect(x,y+off,32,7),-36,(x,y)).intersection(cover)
            slab(s,g,'tinblue',q,z+.12,z+1.15)
            for col in range(-15,16,3):
                rib=rotate(rect(x+col,y+off,.32,8),-36,(x,y)).intersection(cover)
                slab(s,g,'soft',rib,z+1.15,z+1.38)
        for q in parts(p):
            for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
                if math.dist(a,b)<25:continue
                panel(s,g,'Bay2 slate',a,b,3.4,z,.78,.425,.575)
                for t in (.42,.575):panel(s,g,'Bay2 frost',a,b,3.4,z,.79,t,t+.008)
    elif k=='B2039':
        # Slate roof with one transverse silver stripe and a small mechanical box.
        stripe=curve([(-1115,1068),(-1117,1077),(-1116,1088),(-1111,1098)],1)
        flat(s,g,'ivory',stripe.buffer(.54).intersection(recess),z+.17)
        rooftop(s,g,rect(-1120,1084,10,6,-23).intersection(recess),z+.2,h,-23)
        for q in parts(p):
            for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
                if math.dist(a,b)>27:
                    for j in range(1,15):
                        panel(s,g,'Bay2 frost',a,b,4,z,.46,j/15-.004,j/15+.004)
    else:
        # A tapering screen of long white ribs over a darker technical deck.
        well=Polygon([(-1164,1019),(-1121,1021),(-1121,1036),(-1158,1054)])
        well=well.buffer(-4).buffer(4,quad_segs=4).intersection(recess)
        flat(s,g,'slate',well,z+.13)
        rim(s,g,well,z+.13,'soft',.8,1.64)
        for i in range(17):
            slat=rect(-1163+i*2.65,1038,.75,53).intersection(well)
            slab(s,g,'frost',slat,z+1.55,h)
        rooftop(s,g,rect(-1138,1016,14,5).intersection(recess),z+.13,h,0)


def draw(s,k,g,p,h):
    if k in ('B2680','B2039','B1980'):
        return western_towers(s,k,g,p,h,KNOWN[k])
    style='ribbon' if k in ('B2030','B1946') else 'hotel' if k=='B2266' else (
          'fin' if k in ('B2872','B2873','B0496','B0494','B0492') else 'punch')
    n=KNOWN.get(k,round(h/3.55))
    if k=='B0497':
        # The two blue-grey roof wings are linked by a much lower, narrow section.
        q=union(box(-763,1332,-662,1383),box(-765,1415,-660,1462))
        wings=p.intersection(q)
        low=p.difference(q)
        z=envelope(s,g,wings,h,n,style)
        lm=envelope(s,g,low,12,3,'punch')
        flat(s,g,'turf',low.buffer(-1.33),lm+.08)
        for a in parts(wings):
            deck=a.buffer(-1.3,join_style='mitre')
            flat(s,g,'tin',deck,z+.11)
            x,y=a.centroid.coords[0]
            angle=12 if y>1400 else -22
            for i in range(-6,7):
                for j in range(-2,3):
                    if (i+j)%3 or (i*7+j)%4==2:continue
                    cell=rotate(rect(x+4*i,y+4*j,3.93,3.93),angle,(x,y)).intersection(deck)
                    flat(s,g,'haze',cell,z+.16)
            rooftop(s,g,deck.intersection(rect(x,y,16,7,angle)),z+.17,h,angle)
        return
    z=envelope(s,g,p,h,n,style)
    inner=p.buffer(-1.94,join_style='mitre')
    if k in STRIPE:
        stripe=curve(STRIPE[k],1.15).buffer(.48).intersection(inner)
        flat(s,g,'ivory',stripe,z+.17)
        centre={'B0636':(-598,1446,26,10,0),'B0631':(-610,1351,13,10,0),
                'B0493':(-689,1232,10,8,36),'B1946':(-950,1224,8,6,0)}[k]
        rooftop(s,g,inner.intersection(rect(*centre)),z+.13,h,centre[-1])
        if k!='B1946':
            parapet=p.buffer(-.73).difference(p.buffer(-1.9))
            flat(s,g,'buff',parapet,z+.16)
            for q in parts(p):
                for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
                    if math.dist(a,b)<15:continue
                    panel(s,g,'Bay2 sandstone',a,b,z-1,z+.5,.17)
    elif k=='B2266':
        core=inner.intersection(rect(-906,1143,37,30,39))
        rooftop(s,g,core,z+.075,h,39,True)
        for x,y,a in [(-1021,1123,68),(-1001,1157,-18),(-954,1153,10)]:
            rooftop(s,g,inner.intersection(rect(x,y,28,11,a)),z+.1,h-.5,a)
        flat(s,g,'hedge',inner.difference(inner.buffer(-1.1)),z+.12)
    else:
        a=39 if k in ('B0492','B0494','B0496','B2872','B2873') else -25
        c=p.centroid.coords[0]
        if k=='B0496':
            flat(s,g,'tinblue',inner,z+.09)
            for i in range(-5,6):
                for j in range(-6,7):
                    if (i+2*j)%3:continue
                    square=rotate(rect(c[0]+4*i,c[1]+4*j,3.9,3.9),a,c).intersection(inner)
                    flat(s,g,'soft',square,z+.13)
        core=inner.intersection(rect(*c,24,13,a))
        rooftop(s,g,core,z+.18,h,a)
        if k in ('B2872','B2873','B0494'):
            # Recessed open plant deck, enclosed by three sides of aluminium screens.
            band=inner.difference(inner.buffer(-4.8,join_style='mitre'))
            flat(s,g,'slate',band,z+.13)
            for i in range(-23,24,2):
                across=rotate(rect(c[0]+i,c[1],.21,78),a,c).intersection(band)
                flat(s,g,'tin',across,z+.16)
            rim(s,g,inner,z+.14,'steel',.24,1.)


def western_courts(s,land,plans):
    # There are two pale staging areas with edge planting, not enough evidence for new towers.
    g=PARK+'/South works and hotel garden'
    yards=[rect(-1055,1037,82,52,-13),rect(-888,1064,63,63,34)]
    lawn=union(oval(-975,1104,52,21,-5),oval(-939,1116,29,18,13))
    fore=union(rect(-1016,1072,175,13,-8),rect(-981,1042,9,71,7),
               rect(-1085,1078,39,9,-24),rect(-942,1087,73,9,16))
    safe=land.green
    paving=fore.intersection(safe).difference(lawn.buffer(2))
    flat(s,g,'patio',paving,1.48)
    flat(s,g,'curb',paving.buffer(-.36).boundary.buffer(.18),1.52)
    pool=oval(-975,1107,11,7,7).intersection(safe)
    flat(s,g,'stone',pool.buffer(.83).intersection(safe),1.58)
    flat(s,g,'garden',pool,1.62)
    for i,q in enumerate(yards):
        pad=q.intersection(safe).difference(paving.buffer(.6))
        flat(s,g,'buff' if i else 'gravel',pad,1.46)
        rim(s,g,pad,1.46,'steel',.28,1.47)
        x,y=q.centroid.coords[0]
        for j in range(-2,3):
            strip=rotate(rect(x,y+j*8,46,4.4),34 if i else -13,(x,y))
            slab(s,g,'concrete',strip.intersection(pad.buffer(-2)),1.46,1.65)
    canopy=union(*(q.buffer(7).difference(q) for q in yards),
                 rect(-920,1014,74,18,10),rect(-1108,1111,83,7,-22),rect(-1026,1083,94,9,-12))
    canopy=canopy.intersection(safe).difference(union(lawn,paving,*yards))
    flat(s,g,'sod',canopy,1.47)
    land.grove(g,canopy,134,1.49,371,1.85,3.27)
    return dict(west_aprons_m2=round(paving.area,1),works_m2=round(union(*yards).intersection(safe).area,1),
                west_roads_m2=round(union(paving,canopy,pool).intersection(land.road).area,3))


def courts(s,d,plans):
    land=Grounds(s,d,plans,(-1185,985,-548,1472))
    gardens=union(
       oval(-985,1117,47,25,-6),oval(-946,1111,33,19,12),oval(-737,1263,17,36,-25),
       oval(-677,1392,29,39,19),oval(-722,1402,21,13,17),oval(-609,1416,36,12,-1),
       oval(-614,1331,17,30,0),oval(-652,1256,31,16,28),oval(-841,1226,9,76,40))
    forecourts=union(*(p.buffer(10,quad_segs=3) for p in [plans[k] for k in TARGETS]))
    apron=union(forecourts,gardens).intersection(land.green)
    flat(s,PARK,'patio',apron,1.29)
    green=gardens.intersection(land.green)
    flat(s,PARK,'turf',green,1.37)
    flat(s,PARK,'sod',green.buffer(-2.73),1.41)
    land.grove(PARK,green.difference(oval(-975,1107,12,8,7)),238,1.43,294,1.88,3.82)
    # The aerial at this date shows a cleared compound, not a finished office tower.
    work=rect(-712,1306,63,55,-31).intersection(land.green)
    flat(s,PARK,'earth',work,1.36)
    rim(s,PARK,work,1.36,'tin',.28,1.6)
    for i in range(5):
        strip=rect(-737+i*10,1300,4.55,16,-31).intersection(work.buffer(-2))
        slab(s,PARK,'concrete',strip,1.36,1.57)
    # Layout shown on the photographed low red-roofed strip south of the office block.
    g=plans['G0006'].buffer(-1.25)
    for i in range(-3,4):
        roof=rotate(rect(-831+i*11,1169,9.8,34),-53,(-831,1169)).intersection(g)
        flat(s,PARK,'clay',roof,7.42)
    west=western_courts(s,land,plans)
    return {**west,'trees':land.planted,'site_road_m2':round(union(apron,work).intersection(land.road).area,4)}


def build(s,base,d,plans,rows,replace,skip):
    doc,blob=base
    # A previous pass attached roof details under the old named map part. Only the
    # parent mesh participates in exact triangle matching, not that detail batch.
    clean=dict(doc,meshes=[m for m in doc['meshes'] if not m['name'].endswith('/Roof edges and bays')])
    patches=crop_parts(clean,blob,TARGETS)
    assert not set(replace).intersection(patches),'coordinate masks for the old map sector'
    replace.update(patches)
    groups={};notes={};links={};drawn={}
    road=surface(d,'road',(-1185,985,-548,1472))
    evidence=data('houhai/metric-evidence.json.gz')['records']
    points=data('houhai/city-poi-evidence.json.gz')['points'].values()
    for k in TARGETS:
        # Retain the registry's mapped outline but set the west corner back from
        # a tiny 0.036 m² strip overlapping the mapped street on the west boundary.
        p=drawn[k]=plans[k].difference(road.buffer(.35)) if k=='B0636' else plans[k]
        name=next((m['name'] for m in clean['meshes'] if m['name'].startswith('Buildings/Map inventory/'+k+' ')),None)
        g=groups[k]=name or GROUP+k
        h=HEIGHTS.get(k,rows[k][5])
        draw(s,k,g+'/Revised wings',p,h)
        if k in HEIGHTS:
            assert rows[k][5]==5 and 'height' not in evidence[k]['attrs']
            desc='原为底图通用 5 米，按航片屋面相对底脚的位移、邻栋层数估高约 '+str(h)+' 米，层数及细部未实测。'
        else:
            assert KNOWN[k]==evidence[k]['attrs']['num_floors']
            desc='沿用底图 '+str(KNOWN[k])+' 层及原模型换算高度，外墙和屋面分区按航片估绘。'
        if k in ('B2872','B2873'):
            desc+='双塔间为湾区创新大厦点位，南北按相对位置暂称。'
        elif k=='B0496':
            assert any(r['name']=='三航科技大厦' and p.contains(Point(*r['xy'])) for r in points)
            desc+='楼名来自建筑内地图点位。'
        elif k=='B0497':
            assert any('华中科技大学深圳产学研基地' in r['name'] and p.contains(Point(*r['xy'])) for r in points)
            desc+='南翼有 B 座点位，北翼名称待核，中间低层段按 12 米估绘。'
        elif k in ('B0493','B0631','B0636'):
            desc+='原有商业用途标签，楼名待核，保留曲线屋面和开敞院落。'
        elif k=='B2680':desc='原图数据 25 层、高 99.61 米。浅色竖肋、内凹屋顶设备区和通风百叶参照航片估绘，楼名待核。'
        elif k=='B2039':desc+='深灰屋面的横向浅色带、窄肋及机房宽度为估绘。'
        elif k=='B1980':desc+='按航片补绘三角形格栅罩及内凹设备区。'
        elif k=='B2266':desc+='东翼有酒店点位，整组建筑的用途未统一认定。'
        notes[k]=('航空航天大厦及产学研街坊',desc)
        links[k]=' | '.join([*[r['url'] for r in evidence[k].get('osm_refs',[])],source(*rows[k][3:5])])
        top=max(max(batch.p[1::3]) for batch in s.groups[g+'/Revised wings'].values())
        assert abs(top-h)<.05,(k,top,h)
    stats=courts(s,d,plans)
    stats['mapped_road_m2']=round(sum(plans[k].intersection(road).area for k in TARGETS),3)
    stats['building_road_m2']=round(sum(drawn[k].intersection(road).area for k in TARGETS),3)
    stats['building_overlap_m2']=round(sum(plans[k].intersection(p).area for k in TARGETS
         for j,p in plans.items() if j!=k and plans[k].intersects(p)),3)
    assert stats['building_road_m2']==stats['building_overlap_m2']==stats['site_road_m2']==stats['west_roads_m2']==0
    stats.update(groups=groups,heights=HEIGHTS,names=NAMES,sources=links)
    return notes,stats

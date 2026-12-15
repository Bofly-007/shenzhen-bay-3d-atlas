"""Follow-up on SZU teaching wings and residential edges, in local east/north metres."""
import math

import shapely as sp
from shapely.affinity import rotate
from shapely.geometry import Polygon, Point, box

from atlas2_sites import parts, slab, rim, tree
from bay_blocks import rect, oval, union, Grounds
from one_bay import panel
from replace_mapped_parts import crop_parts
from talent_park import rod
from yuehai_streets import flat, surface

PHYSICS = 'B1448 B1449 B1541 B1921 B1952 B1954 B2253 B2780 B2824 B2852 B2184'.split()
DORMS = 'B2050 B0342 B0413 B1984 B1985 B2314'.split()
SUPPL = 'I0315 I0316 I0317 I0331 I0332 I0339 I0340 I0341 I0342 G0067 G0114 G0480 G0991 G0403 G0633 G0241'.split()
LOW = ('B0339 B0341 B0343 B0344 B0346 B0347 B0348 B0408 B0410 B0411 B0412 B0422 B0424 '
       'B0426 B0427 B0428 B0429 B0430 B0431 B0432 B0433 B0434 B0435 B0436 B0437 B0438 '
       'B0439 B0441 B0442 B0443 B0444 B0445 B0446 B0447 B0448 B0449 B0450 B0451 B0452 '
       'B0453 B0454 B0499 B0502 B0504 B0505 B0506 B0508 B0510 B0521 B0525 B0527 B0528 '
       'B0533 B0534 B0536 B0540 B0546 B0547 B0548 B0549 B0550 B0551 B1455 B2191').split()

# Storey counts from the original atlas attributes. The two-storey link starts at 53 m.
LEVELS = dict(B1448=3,B1449=3,B1541=6,B1921=12,B1952=14,B1954=14,B2253=8,B2780=3,
              B2824=10,B2852=2,B2184=5,B2050=20,B1984=17,B1985=17,B2314=9)
BUILDING = 'Buildings/SZU infill/'
LAND = 'Landscape/SZU infill/'


def walls(s,g,p,lo,h,n,kind,existing=False):
    dz=(h-lo)/n
    dorm=kind=='dorm'
    curved=kind=='curve'
    for part in parts(p):
        for ring in [part.exterior,*part.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                length=math.dist(a,b)
                if length<2.9:continue
                bays=max(1,round(length/(3.17 if dorm else 3.8)))
                # Keep the pre-existing mapped windows on the I-series buildings.
                for level in range(n):
                    z=lo+dz*level
                    if not existing:
                        mat='baywindow' if dorm else 'glaze' if curved else 'blueglass'
                        panel(s,g,'Bay2 '+mat,a,b,z+.24*dz,z+.83*dz,.052,.035,.965)
                    if dorm and length>9:
                        panel(s,g,'Bay2 frost',a,b,z+.07*dz,z+.23*dz,.55,.017,.983)
                        dx,dy=.56*(b[1]-a[1])/length,.56*(a[0]-b[0])/length
                        v=[(x+u*dx,y+u*dy,z+.23*dz) for u,(x,y) in ((0,a),(1,a),(1,b),(0,b))]
                        s.mesh(g,'Bay2 stone',v,[(0,1,2,3)])
                    elif not existing:
                        panel(s,g,'Bay2 sandstone' if curved else 'Bay2 frost',a,b,z+.85*dz,z+.99*dz,.18)
                if length<5:continue
                for i in range(1,bays):
                    wide=(i%3==1 if dorm else i%4==0)
                    col='clay' if dorm and wide else 'sandstone' if curved else 'frost'
                    w=(.48 if wide else .14)/length
                    panel(s,g,'Bay2 '+col,a,b,lo,h,.61 if dorm else .33,i/bays-w,i/bays+w)
                if not existing and not curved and length>12:
                    for i in range(bays):
                        t=(i+.45)/bays
                        panel(s,g,'Bay2 soft',a,b,lo,h,.17,t,t+.09/bays)


def frame(s,g,p,z,colour='tile'):
    if p.is_empty:return
    flat(s,g,colour,p,z+.04)
    rim(s,g,p,z+.045,'frost',.38,.59)
    inner=p.buffer(-1,join_style='mitre')
    if not inner.is_empty:
        flat(s,g,'gravel' if colour=='concrete' else 'szuDeck',inner,z+.08)


def wells(s,g,p,z,angle=None,lite=False):
    # Align stair cores to the long wing; always clip to the actual roof, including its holes.
    for a in parts(p.buffer(-2.7,join_style='mitre')):
        if a.area<15:continue
        c=a.centroid.coords[0]
        coords=a.minimum_rotated_rectangle.exterior.coords
        (x,y),(u,v)=max(zip(coords,coords[1:]),key=lambda q:math.dist(*q))
        t=math.degrees(math.atan2(v-y,u-x)) if angle is None else angle
        q=rotate(a,-t,c)
        x,y,u,v=q.bounds
        def placed(r):return rotate(q.intersection(r),t,c)
        n=max(1,round((u-x)/(26 if lite else 18)))
        for i in range(n):
            xc=x+(u-x)*(i+.5)/n
            column=q.intersection(box(xc-3.45,y,xc+3.45,v))
            for cell in parts(column):
                if cell.area<9:continue
                cx,cy=cell.representative_point().coords[0]
                hood=placed(rect(cx,cy,6.75,4.45)).intersection(rotate(cell,t,c))
                if hood.area<8:continue
                top=z+(.83 if lite else 1.66)
                slab(s,g,'stone',hood,z+.08,top)
                slab(s,g,'soft',hood,top,top+.16)
                if not lite:
                    for j in (-1.45,1.45):
                        pad=placed(rect(cx+j,cy,2.35,2.8)).intersection(hood)
                        if pad.area>3:
                            slab(s,g,'steel',pad,top+.16,top+.32)
                            disc=rotate(Point(cx+j,cy).buffer(.77,quad_segs=3),t,c).intersection(pad)
                            flat(s,g,'slate',disc,top+.34)
        if not lite and u-x>22:
            strip=placed(rect((x+u)*.5,y+1.37,u-x,2))
            if strip.area>5:
                slab(s,g,'tinblue',strip,z+.11,z+.43)
                for i in range(int(x)+1,int(u),3):
                    rib=placed(rect(i,y+1.37,.18,2))
                    flat(s,g,'soft',rib,z+.46)


def atrium(s,g,p,z,x,y,w,d):
    q=rect(x,y,w,d).intersection(p.buffer(-1))
    if q.area<2:return
    slab(s,g,'steel',q,z+.11,z+.51)
    slab(s,g,'blueglass',q.buffer(-.19,join_style='mitre'),z+.51,z+.83)
    for off in (-.46,0,.46):
        flat(s,g,'frost',rect(x+off*w,y,.25,d).intersection(q),z+.86)
    for j in range(math.floor(d/4)+1):
        slat=rect(x,y-d/2+j*4,w,.22).intersection(q)
        flat(s,g,'ivory',slat,z+.88)


def crescent(s,g,p):
    # The aerial shows a triangular planted opening and three light pergola bands on the deck.
    garden=Polygon([(-1456,1083),(-1426,1083),(-1424,1126),(-1439,1128),(-1458,1090)]).buffer(1)
    garden=garden.intersection(p.buffer(-2))
    flat(s,g,'sod',garden,9.16)
    rim(s,g,garden,9.17,'stone',.74,.58)
    for i,(x,y) in enumerate([(-1450,1089),(-1441,1094),(-1434,1090),(-1433,1103),
                              (-1440,1108),(-1433,1116),(-1435,1122),(-1448,1098)]):
        if garden.contains(Point(x,y).buffer(2)):tree(s,g,x,y,9.16,2.2+i%3*.44,i)
    for x,y,w,d,a in [(-1422,1150,43,6,-26),(-1404,1131,6,21,0),(-1445,1084,22,5,-22)]:
        deck=rect(x,y,w,d,a).intersection(p.buffer(-1))
        rim(s,g,deck,11.9,'ivory',.23,.19)
        for part in parts(deck):
            for u,v in list(part.exterior.coords)[:-1]:rod(s,g,'steel',(u,v,9.07),(u,v,12),.105)
        for i in range(int(w/1.2)):
            slat=rotate(rect(x-w/2+i*1.2,y,.32,d),a,(x,y)).intersection(deck)
            slab(s,g,'ivory',slat,12,12.22)
    for x,y in [(-1412,1094),(-1412,1106),(-1412,1118)]:
        q=rect(x,y,12,8).intersection(p.buffer(-2)).difference(garden)
        rim(s,g,q,9.14,'hedge',.68,.62)


def wing(s,g,k,p,r):
    h,lo=r[5:7]
    z=max(.19,lo)
    style='dorm' if k in DORMS else 'curve' if k in ('B2824','B2780') else 'lab'
    hue='szuSand' if style=='curve' else 'sandstone' if style=='dorm' else 'frost'
    slab(s,g,hue,p,z,h)
    walls(s,g,p,z,h,LEVELS.get(k,1),style)
    frame(s,g,p,h,'concrete' if style=='curve' else 'tile')
    if k=='B2780':
        crescent(s,g,p)
    elif k=='B2184':
        atrium(s,g,p,h,-1264,1111,8.5,42)
        for q in [rect(-1279,1111,9,33),rect(-1255,1111,8,29),rect(-1234,1146,39,9)]:
            flat(s,g,'szuClay',q.intersection(p.buffer(-2)),h+.16)
    elif k=='B2852':
        for i in range(6):
            slab(s,g,'soft',rect(-1346,1053+i*3.35,10,.38).intersection(p),h+.13,h+.47)
    else:
        wells(s,g,p,h,lite=k in ['B0342','B0413','B1449','B1448'])


def court(s,g,yard):
    # Two side-by-side red and blue basketball courts are visible between dormitory rows.
    flat(s,g,'szuCourt',yard,1.24)
    for x in (-2009.4,-1991.9):
        q=rect(x,1273,14.9,28).intersection(yard)
        flat(s,g,'court',q,1.28)
        flat(s,g,'frost',q.boundary.buffer(.091),1.33)
        flat(s,g,'frost',rect(x,1273,14.9,.17),1.33)
        flat(s,g,'frost',Point(x,1273).buffer(1.86).boundary.buffer(.087),1.33)
        for d in (-1,1):
            v=1273+11.1*d
            key=rect(x,v,5.1,5.7)
            flat(s,g,'szuCourt',key,1.31)
            flat(s,g,'frost',key.boundary.buffer(.083),1.33)
            flat(s,g,'frost',Point(x,1273+d*8.25).buffer(1.82).boundary.buffer(.084),1.33)
            y=1273+d*14.45
            rod(s,g,'upright',(x,y,1.25),(x,y,4.33),.095)
            rod(s,g,'upright',(x,y,4.33),(x,y-d*1.31,4.47),.093)
            s.box(g,'Bay2 ivory',x,y-d*1.31,4.35,1.8,.16,1.13)


def sites(s,d,plans):
    grounds=Grounds(s,d,plans,(-2180,1008,-840,1755))
    g=LAND+'Optics'
    region=Polygon([(-1510,1040),(-1506,1100),(-1462,1196),(-1220,1195),
                    (-1198,1143),(-1191,1038),(-1211,1019),(-1474,1018)])
    parking=rect(-1348,1142,105,62)
    beds=[rect(-1346,1175,105,7),rect(-1324,1115,100,6),
          oval(-1215,1113,17,20,26),rect(-1485,1127,12,105,-28),
          rect(-1391,1052,8,53),rect(-1400,1026,157,8),rect(-1272,1047,44,8)]
    roads=[([(-1433,1188),(-1383,1181),(-1320,1181),(-1241,1180),(-1199,1169)],6.6),
           ([(-1388,1181),(-1391,1130),(-1388,1078),(-1385,1021)],5.5),
           ([(-1377,1110),(-1315,1109),(-1299,1106),(-1297,1058),(-1286,1034)],5.1)]
    deck=grounds.garden(g,region,roads,beds,126,1.22,73)
    pad=deck.intersection(parking)
    flat(s,g,'asphalt',pad,1.32)
    for y in (1121,1134,1146,1160):
        band=rect(-1345,y,74,5.4).intersection(pad)
        flat(s,g,'concrete',band,1.37)
        for j in range(26):
            x=-1381+j*2.87
            line=rect(x,y,.13,5.4)
            flat(s,g,'ivory',line.intersection(band),1.41)
            if (round(y)+j*7)%11>=6 or not band.contains(rect(x+1.4,y,2.1,4.9)):continue
            col=('haze','tinblue','soft','frost','slate')[(j+y)%5]
            s.box(g,'Bay2 '+col,x+1.42,y,1.38,1.8,4.4,.85)
            s.box(g,'Bay2 glaze',x+1.42,y,2.23,1.63,2.8,.54)
            s.box(g,'Bay2 '+col,x+1.42,y,2.77,1.59,2.55,.10)
    for x in (-1386,-1301):
        for y in (1124,1137,1150,1163):
            pt=Point(x,y)
            if deck.contains(pt.buffer(2)):tree(s,g,x,y,1.38,2.37,y)
    g=LAND+'West residences'
    yard=surface(d,'pitch',(-2020,1252,-1980,1294)).intersection(grounds.free)
    assert yard.area>1050 and yard.intersection(grounds.exclusion).area<.001
    court(s,g,yard)
    block=Polygon([(-2176,1166),(-2172,1265),(-2080,1279),(-2017,1294),(-1944,1297),
                   (-1892,1296),(-1850,1287),(-1828,1273),(-1661,1236),(-1665,1163),
                   (-1770,1165),(-1830,1143),(-1920,1156)])
    strips=union(*(plans[k].buffer(8.5) for k in ['B0342','B0335','B0336','B0338','B0340',
                    'I0315','I0316','I0317','I0339','B2050','B2051','B2052','B2053']))
    walks=[([(-2180,1158),(-2080,1159),(-2008,1161),(-1896,1161),(-1832,1168),(-1718,1218)],4.7),
           ([(-2111,1161),(-2107,1214),(-2109,1271)],3.5),
           ([(-2036,1161),(-2032,1210),(-2033,1279)],3.4)]
    grounds.garden(g,block.difference(yard.buffer(1.5)),walks,[strips.difference(yard.buffer(3.2))],253,1.13,365)
    g=LAND+'Eastern residences'
    eastern=union(*(plans[k].buffer(19) for k in ['B1984','B1985','B2314']))
    q=eastern.intersection(grounds.green).difference(surface(d,'pitch',eastern.bounds))
    flat(s,g,'turf',q,.82)
    grounds.grove(g,q,115,.89,89,2.4,3.8)
    return dict(ground_trees=grounds.planted,court_area_m2=round(yard.area,1),
                parking_road_overlap_m2=round(pad.intersection(grounds.road).area,3))


def build(s,base,d,plans,rows,replace,skip):
    doc,blob=base
    # Preserve the old batch names and original materials. The 2.0 colour pass appended a
    # source-colour suffix; normalise ONLY that name in the temporary triangle lookup.
    materials=[dict(m,name='City civic 2') if m['name']=='City civic 2 #D9C0A2' else m for m in doc['materials']]
    rebaked=crop_parts(dict(doc,materials=materials),blob,PHYSICS+DORMS)
    if set(replace).intersection(rebaked):raise ValueError('Sector already being rebuilt, coordinate triangle masks')
    replace.update(rebaked)
    s.mat('Bay2 szuSand','#D9C0A2',.03,.78)
    s.mat('Bay2 szuDeck','#C6BCA9',.02,.76)
    s.mat('Bay2 szuClay','#B0987F',.02,.78)
    s.mat('Bay2 szuCourt','#5C759D',.03,.75)
    notes,groups={},{}
    region='深大物理与光电大楼周边'
    specific={
        'B2780':'按三层基座保留外露部分，三角绿庭、花池与格栅位置依据航片估绘。与十层楼翼共用底面。',
        'B2824':'底图十层，混凝土外墙色沿用 #D9C0A2。圆角连续窗带、退台和设备分区为估绘。',
        'B2184':'底图五层，航片可见中间的条形格架。采光带、机房与配色估绘。',
        'B2253':'原有点位名，底图八层连接段。建筑群中两排主楼和顶部连廊另有编号。窗格为估绘。',
        'B2852':'保留底图 53 至 59 米的架空连接段，窗带和屋顶横向构件为估绘。',
        'B2050':'地图宿舍属性为二十层。参照相邻宿舍与航片估绘阳台、竖向分格及机房，不推定楼名。'
    }
    # The mapped podium overlaps almost the whole curved wing. Keep both original IDs while
    # drawing only the exposed terrace. The bridge 53–59 m is intentionally above another roof.
    arc=plans['B2824']
    dry=plans['B2780'].difference(arc)
    assert dry.intersection(arc).area<.001
    pair=plans['B1449'].difference(union(plans['B1954'],plans['B1541']))
    for k in PHYSICS+DORMS:
        p={'B2780':dry,'B1449':pair}.get(k,plans[k])
        zone=region if k in PHYSICS else '深大沧海东侧宿舍' if k in ('B1984','B1985','B2314') else '深大粤海南侧宿舍周边'
        name=next((m['name'] for m in doc['meshes'] if m['name'].startswith('Buildings/Map inventory/'+k+' ')),None)
        groups[k]=name or BUILDING+k
        wing(s,groups[k]+'/Mapped shell',k,p,rows[k])
        n=LEVELS.get(k)
        method='沿用地图轮廓和主体标高，'
        if n:method+=f'参考底图 {n} 层，'
        method+='窗带、屋面设备和附属构件为估绘。'
        notes[k]=(zone,specific.get(k,method))
    for k in SUPPL:
        p,h=plans[k],rows[k][5]
        group='Buildings/Tencent west/'+k if k.startswith('I') else BUILDING+'Details '+k
        if k.startswith('I'):groups[k]=group
        g=group+'/Parapets and screens'
        if k=='I0340':
            exposed=p.difference(union(plans['I0341'],plans['I0342']).buffer(.58))
            frame(s,g,exposed,h)
            bed=exposed.buffer(-3.9)
            flat(s,g,'turf',bed,h+.16)
            rim(s,g,bed,h+.16,'hedge',.7,.54)
            notes[k]=('翰熙典居北侧','沿用共用裙房与塔位，在外露平台上补绘边墙和绿化，影像时间及实际种植情况待核。')
        else:
            frame(s,g,p,h,'concrete' if k.startswith('G') else 'tile')
            if k.startswith('I'):
                walls(s,g,p,max(.26,rows[k][6]),h,max(2,round((h-rows[k][6])/3.08)),'dorm',existing=True)
                wells(s,g,p,h,lite=h<=21)
                notes[k]=('深大粤海南侧宿舍及相邻住宅','保留图集原有建筑外形、楼名与窗带。按航片估绘阳台、分隔线和屋面构件。')
            else:
                notes[k]=('深大粤海南侧街坊','场地低矮屋面边框与分区为估绘，具体用途及进度待核。')
    # Smaller existing university shells have only the general map height. Do not infer
    # a floor count from their shadows, especially along the west side of the stadium.
    for k in LOW:
        p,h=plans[k],rows[k][5]
        if k=='B0549':p=p.difference(plans['B2191'])
        if p.area<50:continue
        g=BUILDING+'Details '+k
        frame(s,g,p,h)
        if p.area>460:
            wells(s,g,p,h,lite=True)
            walls(s,g,p,.28,h,max(1,int(h/4)),'hall')
        if k in ('B0548','B0534','B0540','B0547'):
            for part in parts(p.buffer(-7)):
                rim(s,g,part,h+.13,'soft',.7,.41)
                flat(s,g,'szuClay',part.buffer(-1),h+.17)
        notes[k]=('深大校园及边缘街坊','沿用原底图标高。以既有轮廓分区处理屋面收边及附属细节，具体楼高与用途待核。')
    stats=sites(s,d,plans)
    stats.update(groups=groups,matched_building_parts=len(PHYSICS+DORMS),amended_records=len(notes),
                 podium_overlap_removed_m2=round(plans['B2780'].intersection(arc).area,2),
                 podium_overlap_remaining_m2=round(dry.intersection(arc).area,3))
    return notes,stats

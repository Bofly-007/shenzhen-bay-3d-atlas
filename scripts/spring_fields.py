"""Courts north of the Shenzhen Bay Sports Center. Local coordinates in metres."""
import math
import random
import shapely as sp
import numpy as np
from shapely.geometry import Point,Polygon,box,LineString
from atlas2_sites import parts,slab,rim,facade,tree
from yuehai_streets import flat,surface
from bay_blocks import record,rect,oval
from build_houhai import source
from replace_mapped_parts import _array

GROUND='Landscape/Spring fields/'
SITE='Buildings/Spring fields/'
OLD='Buildings/Spring field base map/'
ALT='G0291 G0333 G0622 G0625 G0626 G0639 G0640 G0665 G1428'.split()
COLOURS={'tennis':'6394bc','tennisKey':'52769c','hoops':'687eaf','hoopKey':'90b9dc',
         'pitchA':'49804e','pitchB':'588d51','net':'536c76','runoff':'a7b3ba','roofSand':'dddbce',
         'diamondClay':'b0654e','terrace':'64968e','blueRail':'375d70'}

def stroke(s,g,points,z,w=.12,m='frost'):
    for a,b in zip(points,points[1:]):
        x,y=a
        dx,dy=b[0]-x,b[1]-y
        length=math.hypot(dx,dy)
        if length<1e-4:continue
        u,v=-dy*w/(2*length),dx*w/(2*length)
        s.mesh(g,'Bay2 '+m,[(p[0]+u*i,p[1]+v*i,z) for p,i in ((a,1),(a,-1),(b,-1),(b,1))],[(0,1,2,3)])

def court(s,g,cx,cy,width,length,sport,turn=False,z=1.43):
    def pt(i,j):return (cx+j,cy-i) if turn else (cx+i,cy+j)
    def patch(m,x,y,w,h,offset):
        flat(s,g,m,rect(*pt(x,y),h if turn else w,w if turn else h),z+offset)
    def line(*pairs):stroke(s,g,[pt(*p) for p in pairs],z+.08,.135)
    def circle(x,y,r,t0=0,t1=math.tau):
        line(*[(x+r*math.cos(a),y+r*math.sin(a)) for a in np.linspace(t0,t1,33)])
    def bar(a,b,r=.071,m='edge'):s.rod(g,'Bay2 '+m,(*pt(*a[:2]),z+a[2]),(*pt(*b[:2]),z+b[2]),r,5)
    t=sport=='tennis'
    ball=sport=='basket'
    if t or ball:
        patch('tennis' if t else 'hoops',0,0,width,length,0)
        w,h=(min(5.48,width*.354),min(11.89,length*.389)) if t else (min(7.5,width*.425),min(14,length*.425))
        if t:patch('tennisKey',0,0,w*2,h*2,.03)
    else:
        w,h=width/2-1.85,length/2-2.25
        for j in range(12):
            patch('pitchA' if j%2 else 'pitchB',0,(j-5.5)*length/12,width,length/12,0)
    line((-w,-h),(w,-h),(w,h),(-w,h),(-w,-h))
    line((-w,0),(w,0))
    if t:
        for side in (-1,1):
            line((side*w*.754,-h),(side*w*.754,h))
            line((-w*.754,side*h*.54),(w*.754,side*h*.54))
        line((0,-h*.54),(0,h*.54))
        for x in (-w-.38,w+.38):bar((x,0,0),(x,0,1.09),.076,'slate')
        bar((-w-.38,0,1.07),(0,0,.91))
        bar((w+.38,0,1.07),(0,0,.91))
        for i in range(1,6):bar((-w,0,.15*i),(w,0,.15*i),.042,'net')
    elif ball:
        circle(0,0,1.79)
        for side in (-1,1):
            patch('hoopKey',0,side*(h-2.8),4.8,5.6,.03)
            circle(0,side*(h-5.6),1.8)
            circle(0,side*(h-1.58),min(6.3,w-.43),-math.pi if side>0 else 0,0 if side>0 else math.pi)
            line((-2.4,side*h),(-2.4,side*(h-5.6)),(2.4,side*(h-5.6)),(2.4,side*h))
            bar((0,side*(h+.78),0),(0,side*(h+.78),2.15),.125,'steel')
            bar((0,side*(h+.78),2.15),(0,side*(h-1.1),3.35),.11,'steel')
            s.box(g,'Bay2 ivory',*pt(0,side*(h-1.1)),z+2.94,1.76,.15,1.05)
            s.box(g,'Bay2 terracotta',*pt(0,side*(h-1.46)),z+3.02,.65,.57,.12)
    else:
        circle(0,0,min(9.15,w*.31))
        for side in (-1,1):
            for depth,a in [(h*.30,w*.69),(h*.106,w*.31)]:
                line((-a,h*side),(-a,(h-depth)*side),(a,(h-depth)*side),(a,h*side))
            a=min(3.66,w*.18)
            for x in (-a,a):
                bar((x,side*h,0),(x,side*h,2.4),.1)
                bar((x,side*(h+1.52),0),(x,side*h,2.4),.075)
            bar((-a,side*h,2.4),(a,side*h,2.4),.11)
            for j in range(9):
                u=a*(j/4-1)
                bar((u,side*(h+1.52),0),(u,side*h,2.35),.036)

def fence(s,g,area):
    for a,b in zip(area.exterior.coords,area.exterior.coords[1:]):
        n=math.ceil(math.dist(a,b)/6)
        for k in range(n):
            x,y=[v+(u-v)*k/n for v,u in zip(a,b)]
            s.rod(g,'Bay2 blueRail',(x,y,1.3),(x,y,5.25),.083,5)
        for z in (1.86,3.42,5.23):s.rod(g,'Bay2 net',(*a,z),(*b,z),.057,5)

def reference(s,base,plans,rows,replace):
    # The map includes nine low footprints on a pitch and the adjacent open
    # strip. Preserve the records for map comparison, separately from imagery.
    region=sp.union_all([plans[k] for k in ALT]).buffer(.12,quad_segs=1)
    count=0
    for m in base[0]['meshes']:
        if m['name']!='Buildings/Supplemental mapped footprints/Houhai core':continue
        for p in m['primitives']:
            a=p['indices']
            v=_array(*base,p['attributes']['POSITION'])
            ix=_array(*base,a).reshape(-1,3)
            mask=sp.contains_xy(region,v[:,0],-v[:,2])[ix].all(1)
            assert a not in replace
            count+=int(mask.sum())
            replace[a]=ix[~mask].tobytes()
    assert count==90,count
    for k in ALT:
        slab(s,OLD+k,'tile',plans[k],.22,rows[k][5])
        rim(s,OLD+k,plans[k],rows[k][5]-.23,'stone',.25,.24)

def build(s,base,d,plans,rows,replace,skip):
    for m,col in COLOURS.items():s.mat('Bay2 '+m,col,.04,.77)
    reference(s,base,plans,rows,replace)
    area=(-351,275,145,534)
    roads=surface(d,'road',area)
    paths=surface(d,'path',area)
    old=sp.union_all([p for k,p in plans.items() if k not in ALT and p.intersects(box(*area))])
    eye=oval(-29.6,388,16.8,16.8).intersection(oval(-18.5,376.4,16.6,16.6))
    hall=box(-36,369,9,449).difference(eye)
    roof=box(-231,388,-195,423)
    buildings=sp.union_all([hall,roof])
    assert buildings.disjoint(roads) and buildings.disjoint(old)
    west=box(-315.5,389,-242.5,460.5)
    centre=box(-211,425,-116,460)
    centre2=box(-195,392,-116,425)
    east=box(14.5,331,74.5,444)
    north=box(-314,465,-242,498)
    diamonds=box(-143,282,-89,319)
    field_pads=[diamonds,west,centre,centre2,east,north,box(-29,306,12,355),box(15,305,86,326),
                box(-315,355,-262,386),box(-196,355,-157,380),box(-194.95,380,-122,392),box(-224,354,-207,386)]
    pitches=sp.union_all(field_pads)
    assert pitches.intersection(buildings).area==0
    assert pitches.intersection(old).area==0 and pitches.intersection(roads).area==0
    g=GROUND+'Concourse'
    free=box(-336,292,105,506).difference(sp.union_all([roads.buffer(.12),paths,old,buildings]))
    flat(s,g,'patio',free,1.12)
    for p in [west,box(-231,386,-115,461),box(-316,353,-260,387),east,north,box(-29,305,12,355)]:
        fence(s,g if p is not north else GROUND+'North pitch',p)
    g=GROUND+'Racquets'
    for x in range(4):
        for y in (406.5,442.5):
            court(s,g,-306.25+x*18.18,y,17.6,34.45,'tennis')
    for i in range(3):court(s,g,-306+i*17.8,370.5,17.38,31,'tennis')
    court(s,g,-215.5,369.95,16.85,31.45,'tennis')
    for x in [-178,-142]:court(s,g,x,386.3,11.32,33.8,'tennis',True)
    for y in (365.4,375):
        for x in (-188,-171):court(s,g,x,y,8,16,'tennis',True)
    g=GROUND+'Practice diamonds'
    flat(s,g,'pitchA',diamonds,1.47)
    fence(s,g,diamonds)
    for cx,cy,sign in [(-141,317,1),(-91,284,-1)]:
        def xy(x,y):return (cx+x*sign,cy-y*sign)
        fan=Polygon([xy(0,0)]+[xy(28*math.cos(a),28*math.sin(a)) for a in np.linspace(0,math.pi/2,32)])
        infield=Polygon([xy(*p) for p in [(2,2),(2,17),(17,17),(17,2)]])
        flat(s,g,'diamondClay',fan.difference(infield),1.51)
        flat(s,g,'diamondClay',oval(*xy(9.5,9.5),2.8,2.8),1.52)
        stroke(s,g,list(infield.exterior.coords),1.55,.19)
        for x,y in list(infield.exterior.coords)[:-1]:flat(s,g,'frost',rect(x,y,.61,.61),1.57)
    g=GROUND+'Ball courts'
    for i in range(5):court(s,g,-202.5+19.1*i,442.8,18.7,34.45,'basket')
    for i in range(4):court(s,g,-184.8+19.4*i,409.1,19,31.5,'basket')
    g=GROUND+'Football'
    court(s,g,44.5,387.5,60,113,'football')
    court(s,g,-8.5,330.5,41,49,'football')
    for x in (32.5,68.5):court(s,g,x,315.5,21,35,'football',True)
    g=GROUND+'North pitch'
    court(s,g,-278,481.5,33,72,'football',True)
    belt=box(-237,466,-117,497).difference(sp.union_all([roads,paths,old]))
    flat(s,g,'sod',belt,1.39)
    edge_trees=0
    for i,x in enumerate(range(-233,-118,5)):
        for y in (474.8,495.1):
            if belt.contains(Point(x,y)):
                tree(s,g,x,y,1.39,2.5+.83*math.sin(i),i)
                edge_trees+=1
    g=SITE+'I0621'
    slab(s,g,'clear',hall,.14,8.85)
    facade(s,g,hall,.42,8.75,4.3)
    for z in (4.31,8.85):slab(s,g,'edge',hall,z,z+.49)
    slab(s,g,'soft',box(-36,395,9,449),9.34,12.55)
    rim(s,g,box(-36,395,9,449),12.55,'edge',.62,.45)
    rim(s,g,hall.intersection(box(-36,369,9,394)),9.34,'stone',.5,.67)
    flat(s,g,'hedge',eye.buffer(-.16),1.46)
    for i in range(6):
        tree(s,g,-24+5.6*math.sin(i),382+5.6*math.cos(i),1.46,2.4,i)
    # Vaulted pale cover, with an open perimeter between the support posts.
    g=SITE+'I0622'
    for x in (-230.4,-195.6):
        for y in (389,397,405,413,422):
            s.rod(g,'Bay2 steel',(x,y,1.18),(x,y,8.48),.23,7)
    for j in range(12):
        def pt(i,y):return -231+3*i,y,8.36+3.64*math.sin(math.pi*i/12)
        s.mesh(g,'Bay2 sail',[pt(j,388),pt(j+1,388),pt(j+1,423),pt(j,423)],[(0,1,2,3)])
        for y in (388,395,402,409,416,423):
            s.rod(g,'Bay2 steel',pt(j,y),pt(j+1,y),.088,5)
    slab(s,g,'track',roof,1.17,1.31)
    g=GROUND+'Edge planting'
    westGreen=sp.union_all([box(-332,348,-318,459),box(-324,332,-126,350),box(-257,351,-225,384),
                           box(-332,464,-317,496),box(-161,351,-120,381)])
    eastGreen=sp.union_all([box(81,328,99,458),box(-39,296,88,304),box(-103,329,-96,462)])
    green=westGreen.union(eastGreen).intersection(free).difference(pitches.buffer(1.7))
    flat(s,g,'turf',green,1.32)
    guard=sp.union_all([roads,old,buildings,pitches,paths]).buffer(2.4)
    rnd=random.Random(224)
    cells=set()
    for i in range(3850):
        x,y=rnd.uniform(-329,103),rnd.uniform(297,496)
        cell=round(x/5),round(y/5)
        if cell in cells or not sp.contains_xy(green,x,y) or sp.contains_xy(guard,x,y):continue
        cells.add(cell)
        tree(s,g,x,y,1.32,rnd.uniform(1.85,3.34),i)
    # Parking beside the service road and the eastern boundary of the pitches.
    for x,y0,y1 in [(-108,357,453),(84,363,451),(95,363,438)]:
        pad=box(x-3,y0,x+3,y1).intersection(free).difference(green)
        flat(s,g,'slate',pad,1.38)
        for y in range(y0+1,y1,3):
            flat(s,g,'edge',box(x-2.8,y,x+2.8,y+.15).intersection(pad),1.42)
    for x in [-317,-241,-111,12.1,77]:
        for y in (355,407,455):
            if sp.contains_xy(roads,x,y) or sp.contains_xy(buildings,x,y):continue
            s.rod(g,'Bay2 steel',(x,y,1),(x,y,14),.15,6)
            s.box(g,'Bay2 lamp',x,y,13.91,2.45,.64,.86)
    for k in ('B0609','B0610'):
        p=plans[k].buffer(-1.24)
        flat(s,g,'slate',p,5.22)
        for y in (288,302,316):
            flat(s,g,'steel',p.intersection(box(-331,y,-146,y+.46)),5.31)
    entries=[record('I0621','春茧北区 · 足球场西侧院落楼',hall,13,'体育建筑',
             '按影像可见的浅色屋面、弧形天井和楼位估绘，名称按方位暂称。','按近邻场地尺度估高，层数待核',SITE+'I0621'),
             record('I0622','春茧北区 · 球场拱棚',roof,12.09,'体育建筑',
             '航片参考白色拱棚，柱跨、曲率和高度按比例估绘。','拱顶及支柱标高估绘',SITE+'I0622')]
    notes={k:('春茧北侧','底图低层轮廓与航片中的场地或树带不一致，仅在底图参照中显示。用途及采集时点待核。')for k in ALT}
    for k in ('B0609','B0610'):notes[k]=('春茧北侧','按影像补深色屋面和分格，保留原主体轮廓与标高。')
    return notes,dict(groups={k:OLD+k for k in ALT},sources={k:source(*rows[k][3:5]) for k in notes},
                      entries=entries,field_audit=dict(road_m2=round(pitches.union(buildings).intersection(roads).area,3),
                      existing_m2=round(pitches.union(buildings).intersection(old).area,3),trees=len(cells)+6+edge_trees))

"""Shenzhen Wave and the adjacent CEC ring, registered to the existing local east/north base."""
import math
import shapely as sp
from shapely.geometry import Point, Polygon, LineString, box
from shapely.affinity import scale
from atlas2_sites import slab, rim, tree, parts
from bay_blocks import oval, rect, union
from yuehai_streets import flat, surface
from talent_park import rod,curve
from hq_signature_projects import rounded, BASE, ZTE, ZTE_SITE, ZTE_TOP
from build_houhai import source
from one_bay import panel

CEC='https://dutenews.com/n/article/7291564'
RING=('B2541','B3029','B2856','B2857','B2855','B2858','B1436')
WAVE=BASE+'H0101'
TOWERS=BASE+'B2769',BASE+'B2768'

def palette(s):
    for key,c in dict(waveGlass='8aadc4',waveRib='f4f1e6',waveDeep='466c88',waveShade='688fa8',
                      waveLight='e7ddc5',midnight='455968',ringGlass='819ea7',ringPearl='d9e0de',
                      ringCap='dad8cf',ringBay='54808b',waveGrid='fff7e9').items():
        s.mat('Bay2 '+key,c,.16,.34 if 'Glass' in key else .54)


def plates(s,p,skip):
    cx,cy=p.centroid.coords[0]
    skip.update(WAVE+'/'+n for n in ('Alternating office plates','Silver plate edges','Shadow joints',
                                     'Dome diagrid','Promenade dome','Entry funnel','Funnel diamond lattice'))
    # The design uses projecting decks with alternating shallow reveals. The
    # underside and the roof edge bend towards the atrium on the south facade.
    sizes=[(15.,21.5,0,-.35,141.,58.),(21.5,28.5,1.5,.3,143.,61.),
           (28.5,35.,-1.1,-.4,143.,60.),(35.,42.,0,0,147.,63.),(42.,48.4,-.2,.15,142.,59.)]
    def shift(u,z):
        return 3.96*math.exp(-((u+33)/16)**2)*max(0,1-(z-15)/7)-3.47*math.exp(-((u-23)/19)**2)*max(0,(z-41)/7.4)
    for i,(lo,hi,x,y,w,d) in enumerate(sizes):
        g=WAVE+'/Cantilevered decks'
        def xy(a,b,z,inset=0):
            u=x+(w/2-inset)*a
            return cx+u,cy+y+(d/2-inset)*b,z+shift(u,z)
        for front,side,count in ((True,-1,60),(True,1,60),(False,-1,24),(False,1,24)):
            def vertex(t,z,inset):
                return xy(2*t-1,side,z,inset) if front else xy(side,2*t-1,z,inset)
            def band(u,v,z,h,offset,material):
                s.mesh(g,'Bay2 '+material,[vertex(u,z,offset),vertex(v,z,offset),vertex(v,h,offset),
                                          vertex(u,h,offset)],[(0,1,2,3)])
            for j in range(count):
                a,b=j/count,(j+1)/count
                band(a,b,lo,lo+.73,.02,'ringPearl')
                band(a,b,lo+.73,hi-.49,1.35,'waveGlass' if (j+i)%9 not in (2,3) else 'waveShade')
                band(a,b,lo+.73,lo+1.05,1.31,'waveDeep')
                band(a,b,hi-.84,hi-.5,1.31,'waveDeep')
                band(a,a+.058/count,lo+.73,hi-.49,1.22,'soft')
                band(a,b,hi-.49,hi,0,'waveRib')
                if i>0:band(a,b,lo-.26,lo+.03,1.42,'slate')
                for z in (lo+.73,hi-.49):
                    s.mesh(g,'Bay2 trim',[vertex(a,z,0),vertex(b,z,0),vertex(b,z,1.36),vertex(a,z,1.36)],[(0,1,2,3)])
        # The upper surface and soffit share the curvature of their edges.
        for j in range(60):
            a,b=2*j/60-1,2*(j+1)/60-1
            for z in (lo+.035,hi):
                s.mesh(g,'Bay2 '+('soft' if z==hi else 'haze'),
                       [xy(a,-1,z),xy(b,-1,z),xy(b,1,z),xy(a,1,z)],[(0,1,2,3)])
        if i:
            slab(s,g,'waveDeep',rect(cx,cy,132,52),lo-.43,lo+.44)
    # Entry funnel and staggered triangulation, narrowing into the plaza to the west.
    g=WAVE+'/Woven lobby'
    def point(t,u):
        r=t**2
        return cx-34+5*r+(7+24*r)*math.cos(u),cy-7+(4+16.35*r)*math.sin(u),.4+17.35*t
    for i in range(8):
        for j in range(46):
            def pt(k,n):return point(k/8,math.tau*(n+(k%2)/2)/46)
            a,b,c,d=pt(i,j),pt(i,j+1),pt(i+1,j+1),pt(i+1,j)
            s.mesh(g,'Bay2 waveGlass',[a,b,c,d],[(0,1,2),(0,2,3)])
            rod(s,g,'waveRib',a,d,.13)
            rod(s,g,'waveRib',a,c,.118)
    # The mesh stands proud of the glass across the whole east roof. Its lower edge
    # follows the dipping fascia. The double curvature is taken from design sections.
    g=WAVE+'/Undulating glass and diagrid'
    n,m=34,24
    def roof(i,j):
        u=1+68*i/n
        v=-29.35+59*j/m
        crest=11.35*math.exp(-((u-35-.18*v)/18.7)**2-((v-1)/15.5)**2)
        return cx+u,cy+v,48.4+shift(u,48.4)+crest+3.38*math.exp(-((u-23)/19)**2)*(1-(v/30)**6)
    top=max(roof(i,j)[2] for i in range(n+1) for j in range(m+1))
    def sheet(i,j):
        x,y,z=roof(i,j)
        return x,y,z-(top-59.74)*max(0,z-48)/(top-48)
    for i in range(n):
        for j in range(m):
            q=[sheet(i,j),sheet(i+1,j),sheet(i+1,j+1),sheet(i,j+1)]
            s.mesh(g,'Bay2 '+('waveGlass' if (i+j)%5 else 'clear'),q,[(0,1,2),(2,3,0)])
            def above(v):return v[0],v[1],v[2]+.07
            a,b,c,d=map(above,q)
            rod(s,g,'waveGrid',a,c,.094)
            rod(s,g,'waveGrid',b,d,.094)
            for u,v,keep in [(a,b,j==0),(c,d,j==m-1),(a,d,i==0),(b,c,i==n-1)]:
                if not keep:continue
                rod(s,g,'ringPearl',u,v,.14)
                s.mesh(g,'Bay2 waveShade',[u,v,(*v[:2],48.4+shift(v[0]-cx,48.4)),
                                            (*u[:2],48.4+shift(u[0]-cx,48.4))],[(0,1,2,3)])
    # Round roof courts on the west, the larger pair aligned to the service cores.
    g=WAVE+'/Circular roof gardens'
    deck=rect(cx-35.2,cy,68.5,54.7)
    courts=[]
    for i,(x,y,r) in enumerate([(-54,-14,5.3),(-54,4,5.1),(-35,12,9.4),
                                (-35,-12,8.4),(-19,-2,6),(-10,14,4.8),(-8,-13,4.7)]):
        ring=Point(cx+x,cy+y).buffer(r,quad_segs=7)
        courts.append(ring)
        slab(s,g,'midnight',ring,48.12,48.84)
        rim(s,g,ring,48.84,'waveRib',.58,1.11 if i in (2,3) else .68)
        core=ring.buffer(-.69)
        if i in (2,3):
            flat(s,g,'slate',core,48.91)
            for j in range(-3,4):
                bar=rect(cx+x+2*j,cy+y,.27,22).intersection(core)
                slab(s,g,'ringPearl',bar,48.89,49.75)
                cross=rect(cx+x,cy+y+2*j,22,.27).intersection(core)
                slab(s,g,'soft',cross,49.3,49.66)
        else:
            flat(s,g,'grove1' if i%2 else 'waveShade',core,48.93)
    lawn=union(*courts).buffer(3.8).buffer(-1.3).intersection(deck).difference(union(*courts))
    flat(s,g,'turf',lawn,48.59)
    flat(s,g,'gravel',deck.difference(lawn).difference(union(*courts)),48.53)
    rim(s,g,deck,48.54,'edge',.24,.47)

def office(s,plans,skip):
    # Main office: a screened equipment deck following the original sloping crown.
    g=TOWERS[0]+'/Roof screens'
    p=plans['B2769']
    x,y=p.centroid.coords[0]
    X,Y,L,H=p.bounds
    w=(L-X)*.99
    d=H-Y
    def pt(u,v,z):
        return (x+u*w,y+v*d,215-(u+.5)*12+z)
    for i in range(17):
        u=-.4+i*.047
        s.mesh(g,'Bay2 '+('slate' if i%4 else 'tin'),[pt(u,-.41,.07),pt(u+.043,-.41,.07),
                 pt(u+.043,.41,.07),pt(u,.41,.07)],[(0,1,2,3)])
    for i in range(9):
        v=-.41+i*.1025
        rod(s,g,'soft',pt(-.4,v,.23),pt(.397,v,.23),.15)
    for v in [-.415,.415]:rod(s,g,'frost',pt(-.401,v,.24),pt(.402,v,.24),.29)
    for v in [-.26,.26]:
        s.mesh(g,'Bay2 steel',[pt(-.25,v,0),pt(.25,v,0),pt(.25,v,1.53),pt(-.25,v,1.53)],[(0,1,2,3)])
    for z in (37,76,111,129,166,199):
        upper=z>125
        ring=rounded(x if upper else x-.055*(L-X),y,w if upper else .83*(L-X),d if upper else .86*d,1.7)
        for a,b in zip(ring.exterior.coords,ring.exterior.coords[1:]):
            panel(s,g,'Bay2 waveDeep',a,b,z-.9,z+.3,.16)
            panel(s,g,'Bay2 soft',a,b,z+.3,z+.51,.17)
    g=TOWERS[1]+'/Recessed equipment floor'
    p=plans['B2768']
    x,y=p.centroid.coords[0]
    X,Y,L,H=p.bounds
    w,d=(L-X)*.78,(H-Y)*.8
    # The original roof is a single cap at the catalogue height. Move only
    # the top 1.35 metres down to make room for the visible frame, leaving all lower steps.
    skip.add(TOWERS[1]+'/Office tower and podium belts')
    for a,b,sw,sd in [(0,22,.84,.88),(22,27,1.,1.),(27,35,.94,.97),(35,82.45,.78,.80)]:
        q=rounded(x,y,(L-X)*sw,(H-Y)*sd,1)
        slab(s,g,'waveGlass' if a!=22 else 'soft',q,max(.19,a),b)
        for u,v in zip(q.exterior.coords,q.exterior.coords[1:]):
            n=max(1,round(math.dist(u,v)/1.65))
            for j in range(n):
                panel(s,g,'Bay2 ringPearl',u,v,max(.19,a),b,.1,j/n,(j+.12)/n)
            for j in range(round((b-a)/4)):
                h=a+j*4
                panel(s,g,'Bay2 waveShade',u,v,h,h+.47,.13)
    ring=rounded(x,y,w,d,1)
    rim(s,g,ring,82.45,'frost',.46,1.35)
    flat(s,g,'slate',ring.buffer(-.5),82.5)
    for i in range(-2,3):
        for j in range(-3,4):
            s.box(g,'Bay2 ringPearl',x+i*4.42,y+j*4.95,82.53,4.13,4.68,1.12)
            s.box(g,'Bay2 tinblue',x+i*4.42,y+j*4.95,83.65,3.61,4.13,.04)


def cec(s,plans,rows,groups,skip):
    # Preserve the four mapped footprints, paired gallery and ground-level voids.
    # Roof zones are cut out of their individual plots to avoid shared seams.
    for k in RING:
        g=groups[k]+'/Arc screens'
        p=plans[k]
        top=rows[k][5]
        if k=='B1436':
            for part in parts(p):
                for line in [part.exterior,*part.interiors]:
                    for a,b in zip(line.coords,line.coords[1:]):
                        if math.dist(a,b)<.15:continue
                        panel(s,g,'Bay2 ringPearl',a,b,7.26,7.91,.10)
            continue
        upper=k in ('B2541','B3029')
        if k in ('B2855','B2858'):
            if k=='B2855':skip.add(groups[k]+'/Parapet')
            floor=59.83 if k=='B2855' else 60.02
            roof_h=59.98
        else:
            skip.update(groups[k]+'/'+n for n in ['Roof','Roof coping','Roof services'])
            floor=top-.53
            roof_h=top-.13
        # The compact arcs are distinct from the neutral exposed service decks.
        mat='midnight' if upper else 'ringGlass'
        if k!='B2858':
            flat(s,g,mat,p,floor)
            rim(s,g,p,floor,'ringPearl',1.17,max(.04,top-floor))
        inner=p.buffer(-2.16,quad_segs=2)
        if k=='B2858':
            for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
                if math.dist(a,b)>.1:panel(s,g,'Bay2 ringPearl',a,b,58.7,59.88,.10)
            continue
        ring=Point(2761,565.6 if upper else 540.4)
        service=ring.buffer(53,quad_segs=31).difference(ring.buffer(34,quad_segs=31)).intersection(inner)
        flat(s,g,'steel' if upper else 'clear',service,floor+.038)
        for i in range(2):
            arc=ring.buffer(39+i*8,quad_segs=38).boundary.buffer(.28,quad_segs=2).intersection(inner)
            flat(s,g,'soft',arc,roof_h-.02)
        for i in range(60):
            a=i*math.tau/60
            axis=LineString([(ring.x+math.cos(a)*r,ring.y+math.sin(a)*r) for r in [33,54]])
            q=axis.buffer(.165,cap_style='flat').intersection(inner)
            if q.area>.1:slab(s,g,'ringPearl',q,floor+.057,roof_h)
        if upper:
            flat(s,g,'slate',inner.difference(service),floor+.068)
        # Wide pale horizontal blades follow the curve. Keep a reveal between adjacent buildings.
        for i,(a,b) in enumerate(zip(p.exterior.coords,p.exterior.coords[1:])):
            length=math.dist(a,b)
            if length<1:continue
            mid=Point((a[0]+b[0])/2,(a[1]+b[1])/2)
            if min(plans[j].distance(mid) for j in RING if k!=j)<.47:continue
            n=max(1,round(top/4.16))
            for j in range(n):
                z=j*top/n
                panel(s,g,'Bay2 ringGlass',a,b,z+.36,z+top/n-.7,.20)
                panel(s,g,'Bay2 ringPearl',a,b,z+top/n-.7,z+top/n-.12,.33)
            count=max(1,round(length/3.05))
            for j in range(count):
                panel(s,g,'Bay2 soft',a,b,.25,top-.59,.264,j/count,(j+.08)/count)

def precinct(s,d,plans,groups):
    """Work compounds inside the ZTE site, planted courts at the Luen Thai edge."""
    area=(2676,463,3238,840)
    clip=box(*area)
    roads=union(*[surface(d,m,area) for m in ('road','path','viaduct','pond')])
    obstacle=union(roads,*[p for p in plans.values() if p.intersects(clip)])
    g='Landscape/ZTE site works'
    # The service lanes and terraces are confined to the intervening plot. Do not infer two
    # additional tower locations from an article that only specifies the overall count.
    safe=clip.difference(obstacle.buffer(1.0,quad_segs=3))
    sites=union(box(2870,559,3049,742),box(2870,477,3050,559))
    yard=safe.intersection(sites)
    flat(s,g,'gravel',yard,1.81)
    lane=union(curve([(2873,564),(2960,564),(3031,578),(3031,717),(3000,730),(2869,730)]).buffer(3.6),
               LineString([(2870,645),(3042,650)]).buffer(4.1)).intersection(yard)
    flat(s,g,'asphalt',lane,1.85)
    flat(s,g,'curb',lane.boundary.buffer(.29).intersection(yard),1.91)
    for x,y,w,h in [(2978,691,73,56),(2957,606,49,47),(3006,607,31,49)]:
        pad=rect(x,y,w,h).intersection(yard).difference(lane)
        slab(s,g,'concrete',pad,1.83,2.23)
        rim(s,g,pad,2.23,'stone',.73,.8)
        for i in range(round(w/9)):
            for j in range(round(h/10)):
                u=x-w*.5+5+i*9
                v=y-h*.5+5+j*10
                block=rect(u,v,1.5,1.5)
                if pad.contains(block):
                    slab(s,g,'trim',block,2.23,3.24+((i*3+j)%4)*.32)
        for j in range(0,int(h),12):
            ramp=rect(x,y-h*.5+j,w,1.17).intersection(pad)
            slab(s,g,'stone',ramp,2.23,2.76)
    for x,y,w,h in [(3045,656,5,64),(2973,737,52,6),(3001,574,39,5.4),(3038,700,6,34)]:
        q=rect(x,y,w,h).intersection(yard)
        slab(s,g,'soft',q,1.83,5.05)
        slab(s,g,'tinblue',q,5.05,5.31)
    for i in range(3):
        court=oval(2992,483,16-i*2.2,5.3-i*.92,-6).intersection(yard)
        slab(s,g,'stone' if i%2 else 'turf',court,1.84+i*.44,2.28+i*.44)
    west=safe.intersection(rect(2762,554,167,172))
    g='Landscape/CEC approach'
    flat(s,g,'patio',west,1.83)
    guide=Point(2761,551).buffer(79,quad_segs=32).boundary.buffer(2.3)
    flat(s,g,'buff',guide.intersection(west),1.88)
    # Model the green seam at the entrance of the stepped southwest pavilion.
    g=groups['H0550']+'/Southern walkway'
    luen=safe.intersection(box(2873,779,3220,828))
    flat(s,g,'granite',luen,1.77)
    lawn=union(*[oval(x,788,11.6,4,7) for x in range(2890,3211,30)]).intersection(luen)
    flat(s,g,'garden',lawn,1.87)
    for d0 in [781,794]:
        q=rect(3049,d0,338,1.78).intersection(luen)
        flat(s,g,'path',q,1.85)
    beds=union(rect(2690,540,7,98),rect(2830,552,7,103),rect(2764,633,106,6)).intersection(west)
    flat(s,'Landscape/CEC approach','hedge',beds,1.89)
    planted=0
    for area2,group in [(beds,'Landscape/CEC approach'),(lawn,g)]:
        for patch in parts(area2.buffer(-1.6)):
            for d0 in range(0,int(patch.length/2),8):
                x,y=patch.exterior.interpolate(d0).coords[0]
                if obstacle.distance(Point(x,y))<3.3:continue
                tree(s,group,x,y,1.89,2.1+(planted%4)*.33,planted)
                planted+=1
    ground=union(yard,west,luen)
    return dict(works_m2=round(yard.area),street_trees=planted,ground_conflict_m2=round(ground.intersection(obstacle).area,3))


def build(s,base,d,plans,rows,replace,skip):
    e=base[0]['extras']
    groups={**e['revisionProjects'],**e['hqAtlasProjects']}
    palette(s)
    local_skip=set()
    plates(s,plans['H0101'],local_skip)
    office(s,plans,local_skip)
    cec(s,plans,rows,groups,local_skip)
    assert local_skip<={m['name'] for m in base[0]['meshes']}
    skip.update(local_skip)
    stats=precinct(s,d,plans,groups)
    assert stats['ground_conflict_m2']==0
    notes={
        'H0101':('中兴总部','按深圳潮方案和航片修正错动悬挑层片、菱形格网曲面、入口漏斗和西侧圆形屋面。弧度和设备类型为估绘。'),
        'B2769':('中兴总部','主塔斜面冠顶和层间带按方案补绘。东侧航片显示施工平台，其余建筑位置待核。'),
        'B2768':('中兴总部','沿原第二栋塔身细化内收设备层及框架，主楼位置与标高不变。'),
        'H0550':('联泰超总湾','西南侧阶梯裙楼南缘步道与入口绿化为示意。'),
    }
    for k in RING:
        notes[k]=('中国电子深圳湾总部','施工报道确认四塔与四段空中连接。弧形幕墙、环廊与设备分区按图估绘，保留图鉴标高，竣工状态待核。')
    stats['sources']={k:' | '.join(dict.fromkeys([*e['revisionSources'].get(k,'').split(' | '),
                          *([CEC] if k in RING else [ZTE,ZTE_SITE,ZTE_TOP] if k!='H0550' else []),
                          source(*rows[k][3:5])])).strip(' |') for k in notes}
    stats['stages']={k:1 for k in RING}
    stats['stages'].update({'ZTE site works':1,'CEC approach':1})
    return notes,stats

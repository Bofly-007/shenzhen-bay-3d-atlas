"""ZTE office envelopes and works between Baishi 4th Road and Shenzhen Wave.
The aerial records a construction phase, not the final five-building layout.
"""
import math
import shapely as sp
from shapely.geometry import Polygon, LineString, Point, box
from hq_signature_projects import rounded
from zte_precinct import TOWERS, palette
from atlas2_sites import parts, slab, rim, tree
from bay_blocks import union, rect, oval
from yuehai_streets import surface, flat
from talent_park import curve

YARD='Landscape/ZTE site works'
LEGACY={TOWERS[0]+'/'+n for n in ('Cantilever and sloping crown','Sloping roof',
        'Horizontal upper bands','Roof screens')}|{TOWERS[1]+'/Recessed equipment floor',YARD}
NOTES={
    'B2769':'按航片与既有外轮廓细化主塔挑出段、幕墙分格和斜冠。保留图鉴 215 米，数据库另列 200 米、45 层。东侧按施工影像估绘，最终楼位待核。',
    'B2768':'按既有轮廓与航片估绘第二栋的收分、落地玻璃、遮阳带和屋顶格架，保留 83.8 米。东侧分段作业面和材料位置为示意。'}


def office(s,plan,high):
    x,y=plan.centroid.coords[0]
    left,bottom,right,top=plan.bounds
    w,d=right-left,top-bottom
    prefix=TOWERS[0 if high else 1]+'/'
    # Use consistently outward normals. The original clockwise rounded
    # polygons placed narrow framing inside the opaque face on the low tower.
    def ring(dx,width,depth,r):
        p=sp.orient_polygons(rounded(x+w*dx,y,w*width,d*depth,r))
        return list(p.exterior.coords)
    if high:
        a=ring(-.055,.83,.86,1.7)
        b=ring(0,.99,1,1.7)
        tiers=[(a,a,.14,9.9,1),(a,a,9.9,112.875,23),(a,b,112.875,125.775,3),
               (b,b,125.775,203,18)]
    else:
        a=ring(0,.84,.88,1.35)
        b=ring(0,1.,1.,1.35)
        c=ring(0,.94,.97,1.35)
        f=ring(0,.78,.80,1.35)
        tiers=[(a,a,.14,7.65,1),(a,a,7.65,22,3),(b,b,22,27,1),
               (c,c,27,35,2),(f,f,35,81.45,11)]
    def face(group,mat,v):
        s.mesh(prefix+group,'Bay2 '+mat,v,[(0,1,2),(0,2,3)])
    def roof(X):
        return 215-12*((X-x)/(.99*w)+.5) if high else 83.8
    for j,(u,v,z,h,n) in enumerate(tiers):
        if j and u!=tiers[j-1][1]:
            before=Polygon(tiers[j-1][1])
            p=union(Polygon(u),before).buffer(.27,quad_segs=3)
            slab(s,prefix+'Podium lips','zPearl',p,z-.39,z+.07)
            rim(s,prefix+'Podium lips',p,z+.07,'zSteel',.22,.33)
        for k,(u0,u1,v0,v1) in enumerate(zip(u,u[1:],v,v[1:])):
            length=math.dist(u0,u1)
            def vertex(t,level,off=0):
                m=(level-z)/(h-z)
                dx=(u1[0]-u0[0])/length
                dy=(u1[1]-u0[1])/length
                X,Y=[(1-m)*(u0[i]+t*(u1[i]-u0[i]))+m*(v0[i]+t*(v1[i]-v0[i])) for i in (0,1)]
                return X+dy*off,Y-dx*off,level
            def band(m,lo,hi,r,t=0,end=1):
                face('Curtain wall',m,[vertex(t,lo,r),vertex(end,lo,r),vertex(end,hi,r),vertex(t,hi,r)])
            def edge(lo,r,r2):
                face('Soffits','zSteel',[vertex(0,lo,r),vertex(1,lo,r),vertex(1,lo,r2),vertex(0,lo,r2)])
            panes=max(1,round(length/(1.84 if high else 1.56)))
            for l in range(panes):
                a0,a1=l/panes,(l+1)/panes
                tint=('zVision','zBlue','zBlue','zVision','zVision','zVision','zCloud')[(l//2+k)%7]
                if j==0 or (not high and j==2):tint='zLobby'
                if high and j==3:tint='zDeep' if l%7<5 else 'zBlue'
                band(tint,z,h,0,a0,a1)
                strong=l%4==0
                if length>1.:
                    r=.36 if strong else .17
                    end=a0+(.20 if strong else .105)/length
                    band('zPearl' if strong else 'zSteel',z,h,r,a0,end)
                    face('Mullion returns','zSteel',[vertex(a0,z),vertex(a0,z,r),vertex(a0,h,r),vertex(a0,h)])
            for l in range(n):
                q=z+(h-z)*(l+1)/n
                band('zShadow',q-.98,q-.23,.046)
                band('zPearl',q-.23,q,.30)
                edge(q-.23,.01,.30)
                if (j==3 and high) or (l and l%6==0):
                    band('zSteel',q-.53,q-.38,.36)
                if high and j==3:
                    band('zSteel',q-.78,q-.68,.33)
            if j==len(tiers)-1:
                def cap(t,off=0):
                    X,Y,_=vertex(t,h,off)
                    return X,Y,roof(X)
                face('Crown','zShadow',[vertex(0,h),vertex(1,h),cap(1),cap(0)])
                for l in range(panes):
                    t=l/panes
                    X,Y,Z=cap(t,.07)
                    if Z-h>.12:s.rod(prefix+'Crown','Bay2 zSteel',(X,Y,h),(X,Y,Z-.08),.083,5)
                t0,t1=cap(0),cap(1)
                face('Crown','zPearl',[(*t0[:2],t0[2]-.45),(*t1[:2],t1[2]-.45),t1,t0])
    poly=Polygon(tiers[-1][0])
    g=prefix+'Roof service frame'
    def plate(p,dz,m):
        for shape in parts(p):
            for tri in sp.get_parts(sp.constrained_delaunay_triangles(shape)):
                pts=[(X,Y,roof(X)+dz) for X,Y in sp.orient_polygons(tri).exterior.coords[:3]]
                s.mesh(g,'Bay2 '+m,pts,[(0,1,2)])
    plate(poly,-1.95,'zShadow')
    plate(poly.difference(poly.buffer(-.92)),-.006,'zPearl')
    opening=poly.buffer(-.92)
    for p,q in zip(opening.exterior.coords,opening.exterior.coords[1:]):
        face('Roof service frame','zSteel',[(*p,roof(p[0])),(*q,roof(q[0])),
                                             (*q,roof(q[0])-2),(*p,roof(p[0])-2)])
    if high:
        for i in range(-10,11):
            X=x+i*2.27
            strip=rect(X,y,1.96,d-3).intersection(opening)
            plate(strip,-.29,'zPearl' if i%6 else 'zSteel')
            plate(rect(X,y,.19,d-3).intersection(opening),-.12,'zCloud')
        plate(rect(x,y,46,2).intersection(opening),-.095,'zSteel')
    else:
        for i in (-1,1):
            for j in range(-2,3):
                X,Y=x+i*4.8,y+j*6.2
                slab(s,g,'zSteel',rect(X,Y,7.4,4.8),81.75,82.55)
                for dx in (-1.7,1.7):
                    slab(s,g,'zShadow',oval(X+dx,Y,1.46,1.46),82.51,82.78)
                    rim(s,g,oval(X+dx,Y,1.45,1.45),82.77,'zPearl',.13,.16)
        for i in range(-2,3):
            X=x+i*4.9
            s.box(g,'Bay2 zPearl',X,y,83.23,.29,d*.8-1.4,.48)
        for j in range(-4,5):
            s.box(g,'Bay2 zSteel',x,y+j*4.43,83.26,w*.78-1.7,.25,.27)
    # Recessed entrances on the side adjoining the work court.
    door=prefix+'Entry'
    X=max(p[0] for p in tiers[0][0])
    Y=y-3 if high else y
    s.box(door,'Bay2 zSteel',X+1.35,Y,5.67,4.1,14,.38)
    s.box(door,'Bay2 zPearl',X+3.35,Y,5.65,.29,14,.51)
    for a in [-5.9,-2.,2.,5.9]:
        s.box(door,'Bay2 zPearl',X+2.75,Y+a,.15,.32,.32,5.55)
    for a in [-2.6,0,2.6]:
        s.box(door,'Bay2 zVision',X+.38,Y+a,1.53,.13,2.43,3.79)
    return rect(X+1.32,Y,4.3,14.2)


def works(s,d,plans,entrances):
    region=box(2870,477,3050,742)
    roads=union(*(surface(d,key,region.bounds) for key in ('road','viaduct','path','pond')))
    blocks=union(*[p for p in plans.values() if p.intersects(region)])
    yard=region.difference(union(roads,blocks).buffer(.45,quad_segs=3))
    def g(tag):return YARD+'/'+tag
    flat(s,g('Paving'),'zPave',yard,1.79)
    north=box(2870,554,3050,742).intersection(yard)
    flat(s,g('Work deck'),'zDust',north,1.83)
    court=union(*entrances)
    road=union(curve([(2870,660),(2917,662),(3004,662),(3031,662),(3049,659)],2).buffer(3.9),
               curve([(3041,742),(3041,703),(3041,581),(3037,563),(3029,558),(2870,558)],3).buffer(3.52),
               curve([(2872,644),(2919,646),(2962,647),(3011,647),(3029,650),(3039,664)],2).buffer(2.38),
               curve([(3026,659),(3033,665),(3033,678),(3031,694),(3021,704),(3010,706),(3000,721),(3000,742)],2).buffer(3.0),
               curve([(2882,720),(2925,720),(2958,724),(2960,744)],2).buffer(3.27),
               curve([(2929,647),(2929,575),(2934,565),(2942,558)],2).buffer(2.65))
    road=road.intersection(north).difference(court.buffer(.55))
    flat(s,g('Lanes'),'zKerb',road.buffer(.47).intersection(yard),1.88)
    flat(s,g('Lanes'),'zRoad',road,1.92)
    flat(s,g('Lanes'),'zStripe',road.buffer(-.31).difference(road.buffer(-.45)),1.97)
    walk=union(plans['B2768'],plans['B2769']).buffer(5.75).intersection(north).difference(road.buffer(.56))
    flat(s,g('Aprons'),'path',walk,1.94)
    flat(s,g('Aprons'),'zPearl',walk.difference(walk.buffer(-.34)),1.98)
    for p in entrances:
        flat(s,g('Aprons'),'zKerb',p.buffer(.8).intersection(walk),2.04)
    open_area=north.difference(union(road.buffer(.62),walk.buffer(.14),court))
    zones=[
      Polygon([(2936,668),(3024,668),(3028,674),(3024,694),(2997,706),(2977,710),(2952,701),(2936,691)]),
      Polygon([(2963,712),(2991,711),(3001,714),(3027,713),(3035,719),(3036,737),(2974,737),(2964,729)]),
      Polygon([(2934,606),(2962,606),(2962,638),(2981,638),(2981,644),(2934,644)]),
      Polygon([(2986,609),(3000,609),(3000,604),(3027,604),(3034,611),(3034,634),(3029,640),(2986,640)]),
      Polygon([(2934,566),(3029,566),(3033,599),(3002,598),(2996,602),(2951,602),(2935,590)])]
    pieces=[p.intersection(open_area).buffer(-.75).buffer(.75,quad_segs=4) for p in zones]
    for i,p in enumerate(pieces):
        h=[2.32,2.11,2.45,3.05,2.22][i]
        slab(s,g('Work deck'),'zDeck' if i in (0,4) else 'zCast',p,1.81,h)
        rim(s,g('Work deck'),p,h,'zKerb',.36,.26)
        inner=p.buffer(-.67)
        for v in range(570,736,8):
            line=LineString([(2920,v),(3040,v+1.5)]).buffer(.065)
            flat(s,g('Form joints'),'zJoint',inner.intersection(line),h+.043)
        for u in range(2938,3035,9):
            flat(s,g('Form joints'),'zJoint',inner.intersection(box(u,565,u+.13,738)),h+.04)
    # Low shuttering, wall cores and edge rails on the active pours.
    # Leave the two long access lanes clear rather than filling the whole plot.
    def guard(line,z):
        for seg in sp.get_parts(line):
            if seg.geom_type not in ('LinearRing','LineString') or seg.length<1:continue
            n=math.ceil(seg.length/2.6)
            for j in range(n):
                a,b=[seg.interpolate(t/n,normalized=True).coords[0] for t in (j,j+1)]
                s.rod(g('Pour edges'),'Bay2 zSteel',(*a,z),(*a,z+1.04),.071,5)
                for h in (.55,1.02):
                    s.rod(g('Pour edges'),'Bay2 zBand' if j%4 else 'Bay2 zKerb',(*a,z+h),(*b,z+h),.079,5)
    for i,z in [(0,2.32),(2,2.45),(3,3.05)]:
        guard(pieces[i].buffer(-.38).boundary,z+.03)
    for i,X,Y,w,h,z in [(0,2961,682,12,17,2.32),(0,2984,694,13,12,2.32),
                        (3,3009,626,13,14,3.05),(2,2943,618,10,16,2.45),
                        (4,2993,586,9,16,2.22)]:
        plate=rect(X,Y,w,h).intersection(pieces[i].buffer(-.68))
        slab(s,g('Steel cages'),'zJoint',plate,z+.05,z+.28)
        for j in range(-int(w/2),int(w/2)+1):
            q=rect(X+j,Y,.105,h).intersection(plate)
            flat(s,g('Steel cages'),'zSteel',q,z+.38)
        for j in range(-int(h/2),int(h/2)+1):
            q=rect(X,Y+j,w,.115).intersection(plate)
            flat(s,g('Steel cages'),'zBand',q,z+.45)
        for dX,dY in ((-1,-1),(-1,1),(1,-1),(1,1)):
            xx,yy=X+dX*(w/2-.78),Y+dY*(h/2-.78)
            if not plate.contains(Point(xx,yy).buffer(.72)):continue
            slab(s,g('Steel cages'),'zCast',rect(xx,yy,1,1),z+.19,z+1.67)
            for v in (-.32,.32):
                s.rod(g('Steel cages'),'Bay2 zTimber',(xx+v,yy,z+1.53),(xx+v,yy,z+2.86),.073,5)
    # The large raised pour in the south-east shows a cluster of wall returns.
    for X,Y,dx,dy in [(2991,622,1.15,20),(2995,633,8.9,1.12),(2997,620,1.35,10),
                       (2995,615,5,.95),(3019,631,11,.92),(3024,622,1.1,19),
                       (3017,614,8,1),(3004,609,1.12,8),(3010,609,1.2,8)]:
        p=rect(X,Y,dx,dy).intersection(pieces[3].buffer(-.7))
        slab(s,g('Wall returns'),'zCast',p,3.02,6.95)
        flat(s,g('Wall returns'),'zPearl',p,7.01)
    for X,Y,dx,dy in [(2944,679,6.7,10.3),(2996,686,7.1,9.2),(3007,678,4.7,6.4),
                       (2954,634,7,9),(2965,576,6,8),(3014,590,6.6,8)]:
        p=rect(X,Y,dx,dy).intersection(open_area.buffer(-.43))
        flat(s,g('Service openings'),'zShadow',p,2.61)
        rim(s,g('Service openings'),p,2.53,'zKerb',.62,.83)
        for j in range(-2,3):
            beam=rect(X+dx*j/6,Y,.14,dy).intersection(p)
            flat(s,g('Service openings'),'zSteel',beam,3.405)
    # Work shelters, narrow temporary roof bays and material stacks follow
    # the visible edges. Object counts and sections below are illustrative.
    for X,Y,dx,dy in [(3031,700,5.4,22),(3031,680,5.4,16),(3031,718,5.4,9),
                      (2901,567,42,5.3),(2971,737,14,4.5),(3031,643,5,6)]:
        p=rect(X,Y,dx,dy).intersection(open_area)
        slab(s,g('Site rooms'),'zCast',p,1.83,4.96)
        slab(s,g('Site rooms'),'zTeal',p,4.95,5.31)
        for j in range(int(max(dx,dy)//3)):
            a=X-dx/2+1.6+j*3 if dx>dy else X
            b=Y-dy/2+1.6+j*3 if dy>dx else Y
            strip=rect(a,b,.11 if dx>dy else dx,dy if dx>dy else .11).intersection(p)
            flat(s,g('Site rooms'),'zCloud',strip,5.35)
    stacks=0
    for X,Y,angle,n in [(2974,583,5,5),(3003,578,-9,4),(2948,580,8,3),(2972,620,-4,4),
                        (2969,690,10,4),(2981,678,-5,3),(2980,724,-11,3),(3007,695,12,3)]:
        for j in range(n):
            a=X+j*1.96
            p=rect(a,Y,1.46,8+(j%3)*1.73,angle)
            if not open_area.contains(p):continue
            h=3.21+(j%3)*.36
            slab(s,g('Material stacks'),'zTimber' if (j+stacks)%3 else 'zSteel',p,1.82,h)
            for v in (-2.1,2.1):
                q=rect(a,Y+v,4,.2,angle).intersection(p)
                flat(s,g('Material stacks'),'zBand',q,h+.04)
            stacks+=1
    # Formwork along the east edge and a covered work strip north of the
    # smaller office. The blocks stop short of the service road.
    for X,Y,w,h in [(3018,687,6,19),(2978,654,29,4.6),(2965,603,17,4.4),
                     (3000,633,4,9),(3024,588,5,17),(2946,701,12,4)]:
        p=rect(X,Y,w,h).intersection(open_area.buffer(-.16))
        slab(s,g('Formwork bays'),'zTimber',p,1.85,3.82)
        flat(s,g('Formwork bays'),'zDeck',p.buffer(-.14),3.85)
        for j in range(int(max(w,h)//1.72)):
            stripe=rect(X-w/2+1+j*1.72,Y,.19,h) if w>h else rect(X,Y-h/2+1+j*1.72,w,.19)
            flat(s,g('Formwork bays'),'zSteel',stripe.intersection(p),3.95)
    # The narrow perimeter fence stops at each site entrance.
    line=region.boundary.intersection(box(2869,554,3051,743)).buffer(.46)
    wall=line.intersection(north).difference(road.buffer(.86))
    slab(s,g('Boundary'),'zTeal',wall,1.8,3.97)
    flat(s,g('Boundary'),'zPearl',wall,4.02)
    # Keep Wave's open forecourt and both office lobbies free of planting.
    planting=union(rect(2944,739,87,4.5),rect(3015,739,31,4.5),rect(2873,608,4.6,60),
                   rect(2873,689,4.6,49),oval(2992,483,16,5.3,-6),oval(2911,483,12,4.6,6))
    planting=planting.intersection(yard).difference(union(wall.buffer(.3),road.buffer(1),court,union(*pieces)))
    rim(s,g('Perimeter planting'),planting,1.81,'zKerb',.36,.41)
    flat(s,g('Perimeter planting'),'lawn',planting.buffer(-.34),2.18)
    planted=0
    for poly in parts(planting.buffer(-1.63)):
        x,y,X,Y=poly.bounds
        long=X-x>Y-y
        for i in range(int(max(X-x,Y-y)/6.7)+1):
            p=Point(x+1+6.7*i if long else (x+X)/2,(y+Y)/2 if long else y+1+6.7*i)
            if poly.contains(p):
                tree(s,g('Perimeter planting'),p.x,p.y,2.16,1.33+.1*(i%2),i)
                planted+=1
    conflicts=yard.intersection(union(blocks,roads)).area
    blocked=road.intersection(union(*pieces,wall,planting)).area
    assert max(conflicts,blocked)<.01 and all(p.area>10 for p in pieces)
    return dict(work_areas=len(pieces),stacks=stacks,trees=planted,road_m2=round(road.area),
                encroachment_m2=round(conflicts,4),blocked_lanes_m2=round(blocked,4))


def build(s,d,plans):
    palette(s)
    for k,c in dict(zVision='84a4b4',zBlue='7597ae',zCloud='99b7c1',zDeep='5a7b94',zPearl='f2eee0',
                    zShadow='4a6576',zSteel='b8c6c6',zLobby='48677b',zPave='d9d5c7',zKerb='e7e3d6',
                    zDust='c1b196',zDeck='dbcfb8',zCast='bebfb7',zJoint='aba89e',zRoad='939b9d',
                    zStripe='eee3bf',zTimber='af8664',zBand='dac8a4',zTeal='6b9ca1').items():
        s.mat('Bay2 '+k,c,.14 if k in ['zBlue','zVision','zSteel'] else .05,.48)
    entries=[office(s,plans[k],k=='B2769') for k in ('B2769','B2768')]
    return works(s,d,plans,entries)

"""Geometry revisions for the tall-component and covered-path review."""
import math
import numpy as np
import shapely as sp
from shapely.geometry import Point, LineString as Line
from atlas2_audit import meshes
from atlas2_sites import slab, rim
from yuehai_facades import desk, plant, sides
from yuehai_streets import flat, surface
from talent_park import rod
from one_bay import panel

OFFICES = {
    'B2538':('南油 · 恒大天璟B栋北侧高楼','blue'),
    'B2537':('恒大天璟-B栋','blue'),
    'B2732':('科技园 · 北侧长方形塔楼','skin'),
    'B2734':('天利中央广场A座邻近塔楼','suite'),
    'B2737':('华润置地大厦D座邻接部件','glass'),
    'B2896':('天利中央商务广场二期B座东侧塔楼','suite'),
    'B2980':('大冲片区 · 西北折角塔楼','hotel'),
    'B2981':('大冲片区 · 南侧长条形部件','skin'),
    'B2983':('华润置地大厦B座邻接部件','glass'),
    'B2985':('华润置地大厦A座东侧相接部件','blue'),
    'B2986':('华润置地大厦A座西侧相接部件','blue'),
    'B3023':('金迪世纪大厦B栋邻近塔楼','hotel')
}
SHELTERS = ['B0368','B1293','B1295','B1297']
FUSED = ['B2903','B2904']
WATCH = {'B2753':'与达实大厦共边，底标高 29 米，保留原三角部件',
         'B2984':'北侧超出图界，现有轮廓为裁切结果，无法判断整栋外形',
         'B3027':'点位在轮廓外，影像时点与住宅资料可能不同，未推定楼栋号'}
REMAKE=[*OFFICES,*SHELTERS,*FUSED,'B2982']
BAIDU='Landmarks/Lakefront skyline/Baidu Headquarters East Tower'
ROOT='Buildings/Atlas surveyed components/'
TOWER='Landmarks/Window of the World Eiffel model'

def prove_baidu(base,plans):
    sections=[]
    for name,v,f in meshes(*base):
        if name!=BAIDU+'/Envelope':continue
        a=v[f].astype(float)
        for z in (31,89,143,177):
            low=a[:,:,1]<z
            hit=low.any(axis=1)&~low.all(axis=1)
            lines=[]
            for tri in a[hit]:
                pts=[]
                for p,q in zip(tri,tri[[1,2,0]]):
                    if (p[1]<z)!=(q[1]<z):
                        t=p+(q-p)*((z-p[1])/(q[1]-p[1]))
                        pts.append((round(t[0],4),round(-t[2],4)))
                if len(pts)==2:lines.append(Line(pts))
            sections.append((z,sp.build_area(sp.union_all(lines))))
    ratios={}
    for k in FUSED:
        ratios[k]=[round(sp.union_all([p for level,p in sections if level==z]).intersection(plans[k]).area/plans[k].area,4)
                   for z in [31,89,143,177]]
    return ratios

def office(s,k,p,top,levels,other):
    g=ROOT+k
    side=k in ('B2985','B2986','B2737','B2983','B2981')
    h=top-(.75 if side else 3.54)
    slab(s,g,OFFICES[k][1],p,.22,h)
    for j,(a,b,L) in enumerate(sides(p)):
        if L<2:continue
        # Do not add fins or windows on an internal junction.
        if other.distance(Line([a,b]).interpolate(.5,normalized=True))<.36:continue
        banks=max(2,round(L/(3.1 if k in ('B2537','B2538') else 2.31)))
        panel(s,g,'Bay2 indent',a,b,.28,5.2,.035)
        for n in range(banks):
            if n%5 in (0,4) and k in ('B2537','B2538','B2980'):
                panel(s,g,'Bay2 glass',a,b,5.2,h-.35,.043,n/banks,(n+1)/banks)
            x=(n+.5)/banks
            desk(s,g,a,b,x,.225 if n%4==0 else .113,.27,.255,h-.35,'frame',.115)
        for i in range(1,levels):
            z=5.45+(h-6.1)*(i-1)/(levels-1)
            panel(s,g,'Bay2 '+('chalk' if i%11==0 else 'grille'),a,b,z,z+(.57 if i%11==0 else .245),.103)
        if L>17 and not side:
            for t in (.03,.97):
                desk(s,g,a,b,t,.42,1,.53,h-.98,'chalk',.20)
        panel(s,g,'Bay2 frame',a,b,h-.36,h,.19)
    if side:
        rim(s,g,p,h,'frame',.32,.75)
        flat(s,g,'tile2',p.buffer(-.42),h+.13)
    else:
        plant(s,g,p,h,'tech')
        rim(s,g,p.buffer(-.57,join_style='mitre'),h+3.18,'frame',.22,.36)

def eiffel(s):
    # Axis taken from the four feet of way 264187661. Vertical scale is
    # illustrative, using approx. one third of the Paris landmark's proportions.
    g=TOWER
    def pos(x,y,z):
        return (2409.75+x*.9299-y*.3678,1985.82+x*.3678+y*.9299,z)
    def beam(a,b,r,mat='iron'):
        rod(s,g+'/Lattice',mat,pos(*a),pos(*b),r)
    stages=[(.35,17.6,3.1),(5,15.96,2.69),(10,13.8,2.28),(15,11.7,1.98),
            (19.5,10.25,1.74),(24.5,8.8,1.58),(29.1,7.38,1.38),(34,6.03,1.29),
            (38.8,4.88,1.09),(45,3.25,.92),(52,2.54,.71),(61,2.08,.63),
            (69,1.73,.53),(78,1.42,.45),(87,1.18,.39),(94,.93,.31)]
    for dx in (-1,1):
        for dy in (-1,1):
            x,y,z=pos(dx*17.6,dy*17.6,.26)
            s.box(g+'/Foundations','Bay2 gravel',x,y,z,6.8,6.8,1.67,21.58)
            def corners(level):
                z,d,w=level
                return [(dx*d+i*w,dy*d+j*w,z) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            for base,top in zip(stages,stages[1:]):
                c,d=corners(base),corners(top)
                for i in range(4):
                    beam(c[i],d[i],.13+.047*top[2])
                    beam(c[i],c[i-1],.089)
                    if base[0]<45:
                        beam(c[i],d[i-1],.082,'lattice')
                        beam(d[i],c[i-1],.082,'lattice')
    for i in range(4):
        def at(x,y,z):return [(x,y,z),(-y,x,z),(-x,-y,z),(y,-x,z)][i]
        last=None
        for t in np.linspace(0,math.pi,27):
            x=14.6*math.cos(t);z=3.3+12.55*math.sin(t)
            pt=at(x,17.6-z*.386,z)
            if last:beam(last,pt,.34)
            beam(pt,at(x*.67,10.2,18.8),.111,'lattice')
            last=pt
        for (z,d,w),(h,q,r) in zip(stages[8:],stages[9:]):
            for a,b in [(0,.5),(.5,1)]:
                l=d+w+(q+r-d-w)*a;u=d+w+(q+r-d-w)*b
                for sign in (-1,1):
                    beam(at(sign*l,l,z+(h-z)*a),at(-sign*u,u,z+(h-z)*b),.105)
                beam(at(-l,l,z+(h-z)*a),at(l,l,z+(h-z)*a),.132)
    for z,w,h in [(18.3,25,1.68),(37.5,13.3,1.72),(92.5,5.9,2.02),(95,4.1,1.32)]:
        s.box(g+'/Galleries','Bay2 iron',2409.75,1985.82,z,w,w,h,21.58)
        s.box(g+'/Galleries','Bay2 lamp',2409.75,1985.82,z+h,w+.2,w+.2,.17,21.58)
    beam((0,0,93),(0,0,102),.63)
    beam((0,0,102),(0,0,108),.24,'ivory')

def canopy(s,k,p,car,walks):
    g=ROOT+k
    slab(s,g,'gravel',p,4.49,4.83)
    rim(s,g,p,4.83,'ivory',.18,.17)
    flat(s,g,'seam',p.buffer(-.31),4.85)
    pts=[]
    inside=p.buffer(-.26,join_style='mitre')
    for a,b,L in sides(inside):
        if L<2:continue
        for i in range(math.ceil(L/6)):
            pt=Line([a,b]).interpolate(i/math.ceil(L/6),normalized=True)
            roof=pt
            if pt.distance(walks)<.20:
                normal=np.array([b[1]-a[1],a[0]-b[0]])/L
                test=[Point(np.array(roof.coords[0])+r*normal) for r in (.28,.5,.8,1.1)]
                pt=next((q for q in test if q.distance(walks)>.2),None)
                if pt is None:continue
            if pt.distance(car)<.48:continue
            if any(q.distance(pt)<1.8 for q in pts):continue
            pts.append(pt)
            if not roof.equals(pt):rod(s,g,'steel',(pt.x,pt.y,4.5),(roof.x,roof.y,4.5),.16)
            rod(s,g,'steel',(pt.x,pt.y,.15),(pt.x,pt.y,4.52),.115)
    if len(pts)<2:raise ValueError((k,len(pts)))
    return len(pts)

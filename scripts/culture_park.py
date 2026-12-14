"""Shenzhen Bay Culture Park. Reference grid is north up. Local xyz = east, north, up (m).

Rebuild only the park subtree. MAD built photographs inform profiles and openings,
a local north-up aerial tracing informs the paths. No photo textures are embedded.
"""
from pathlib import Path
from math import cos, sin, pi, tau, sqrt, hypot, exp, dist
from random import Random
import csv
import hashlib
import json

import numpy as np
import shapely as sp
from scipy.interpolate import CubicSpline

from scene import Scene, cross, unit, delta
from culture import G, SITE, height
from atlas2_audit import MODEL, data, meshes
from build_atlas2 import TABLES, verify
from build_directory_atlas import read_glb, write_glb, combine
from houhai_walks import walk_sampler
from yuehai_streets import surface, PARK, WALKS

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT/'dist'/'culture'
INPUT = WORK/'base' if (WORK/'base'/MODEL).exists() else ROOT/'全景建筑版'
OUT = WORK/'next'
REPORT = OUT/'文化广场复核'
MAD = 'https://www.i-mad.com/projects/shenzhen-bay-culture-park'
NORTH = G+'/Northern halls'
SOUTH = G+'/Southern halls'
COURT = G+'/Light courts'
POOL = G+'/Reflecting pool'
TREES = G+'/Garden trees'
MARBLE = 'Culture white granite'
GLASS = 'Culture shaded windows'
SEAM = 'Culture joints'
FRAME = 'Culture frames'
PAVING = 'Culture walks'
LIGHT = 'Culture pale stone'
LAWN = 'Culture lawns'
MATS = {MARBLE:'EEEDE3', LIGHT:'E2DBCB', LAWN:'92AA73', PAVING:'E1D8C4',
        GLASS:'7F9490', SEAM:'959B96', FRAME:'AEB7B2', 'CP slot':'445B60',
        'CP shadow':'556B6B', 'CP rooflight':'96AFB4', 'CP pool':'80B5B9',
        'CP shallows':'A1C9C6', 'CP island':'CCDECF', 'CP chalk':'F1F0E5',
        'CP deep lawn':'829E78', 'CP trunk':'887765', 'CP dark':'5F856A',
        'CP leaf':'78A074', 'CP lime':'96B076', 'CP willow':'73957C'}


def xy(u,v):
    return -746+330*u/892, -219-490*v/1223


def uv(x,y):
    return (x+746)*892/330, (-219-y)*1223/490


def up(p,d):
    return p[0],p[1],p[2]+d


def smooth(points,step=1.55,closed=False):
    p=np.array(points+[points[0]] if closed else points)
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    curve=CubicSpline(t,p,bc_type='periodic' if closed else 'natural')
    return curve(np.linspace(0,t[-1],int(t[-1]/step)+2))


def rail(s,g,m,pts,r=.07):
    for a,b in zip(pts,pts[1:]):
        if dist(a,b)>.001:
            s.rod(g,m,a,b,r,5)


def fence(s,g,pts,h=.98):
    rail(s,g,FRAME,[up(p,h) for p in pts],.073)
    rail(s,g,FRAME,[up(p,.12) for p in pts],.062)
    prev=None
    for p in pts:
        if prev is None or dist(prev,p)>1.68 or p is pts[-1]:
            s.rod(g,FRAME,p,up(p,h),.049,4)
            prev=p


def between(s,g,m,low,high):
    vs=[p for pair in zip(low,high) for p in pair]
    s.mesh(g,m,vs,[(k,k+2,k+3,k+1) for k in range(0,len(vs)-2,2)])


def normal(fn,a,t):
    d=.00002
    return unit(cross(delta(fn(a+d,t),fn(a-d,t)),delta(fn(a,t+d),fn(a,t-d))))


def offset(fn,a,t,d):
    return tuple(p+d*n for p,n in zip(fn(a,t),normal(fn,a,t)))


def loft(s,g,fn,rows,segments=80,m=MARBLE,cap=True):
    """Sweep sections counterclockwise, retaining the analytic tangent at seams."""
    verts=[]
    normals=[]
    faces=[]
    for j,t in enumerate(rows):
        for i in range(segments):
            a=tau*i/segments
            verts.append(fn(a,t))
            normals.append(normal(fn,a,t))
            if j:
                k=(j-1)*segments
                p,q=k+i,k+(i+1)%segments
                faces.append((p,q,q+segments,p+segments))
    if cap:
        pole=len(verts)
        verts.append(fn(0,1))
        normals.append((0,0,1))
        k=pole-segments
        faces.extend((k+i,k+(i+1)%segments,pole) for i in range(segments))
    s.mesh(g,m,verts,faces,normals=normals)


def aperture(s,g,fn,a,t,da,dt,glass='CP rooflight',ribs=6,twist=0):
    """Curved elliptical rooflight laid out in the surface's own coordinates."""
    def p(x,y,d=.112):
        return offset(fn,a+da*x+twist*y,t+dt*y,d)
    vs=[p(0,0)]
    faces=[]
    n=56
    for j in range(1,8):
        vs.extend(p(j/7*cos(tau*i/n),j/7*sin(tau*i/n)) for i in range(n))
        for i in range(n):
            b=1+n*(j-1)
            k,l=b+i,b+(i+1)%n
            faces.append((0,k,l) if j==1 else (k-n,k,l,l-n))
    s.mesh(g,glass,vs,faces)
    rail(s,g,'CP shadow',vs[-n:]+[vs[-n]],.13 if ribs else .09)
    for y in np.linspace(-1,1,ribs+2)[1:-1]:
        w=sqrt(1-y*y)
        rail(s,g,FRAME,[p(x,y,.176) for x in np.linspace(-w,w,16)],.066)


def ribbon_window(s,g,fn,start,end,t,half,bays):
    a0=np.linspace(start,end,81)
    def p(a,k,d=.112):
        w=min(1,(a-start)*14,(end-a)*14)
        return offset(fn,a,t+k*half*sqrt(max(.008,w*(2-w))),d)
    low,high=([p(a,k) for a in a0] for k in [-1,1])
    between(s,g,'CP slot',low,high)
    for points in (low,high):
        rail(s,g,SEAM,points,.083)
    for a in np.linspace(start,end,bays+1)[1:-1]:
        s.rod(g,'CP shadow',p(a,-1,.155),p(a,1,.155),.067,5)


def pod(s,g,u,v,rx,ry,base,h,angle=0,tilt=0,skew=0):
    """The tilted gallery is lifted clear of the courtyard at its north end."""
    def fn(a,t):
        phi=(t-.5)*pi
        r=cos(phi)*(1+.11*sin(phi))
        i,j=rx*r*cos(a),ry*r*sin(a)
        x,y=xy(u+i*cos(angle)-j*sin(angle)+skew*sin(phi),v-i*sin(angle)-j*cos(angle))
        return x,y,base+.5*h*(1+sin(phi))+tilt*r*sin(a)
    loft(s,g,fn,np.linspace(.006,.992,33),64)
    return fn


def north(s):
    g=NORTH+'/Granite and east window'
    # West crest, lower eastern shoulder. The footprint of the upper stone
    # contracts towards the west as it rises. Section azimuth follows the aerial.
    profile=CubicSpline([0,.2,.35,.52,.71,.85,.944,1],[
        (449,435,87,40,2.65),(449,435,97,46,11.4),(448,435,100,48,18.5),
        (444,434,96,46,26.5),(432,432,82,38,33.6),(419,431,58,26,39.3),
        (407,431,29,13,42.3),(405,431,0,0,42.95)])
    def main(a,t):
        u,v,r,w,z=profile(t)
        i,j=cos(a),sin(a)
        x,y=xy(u+r*i+3*j*(1-t),v-w*j*(1-.126*i)-.139*r*i)
        return x,y,z-4.5*i*sin(pi*t)**2
    loft(s,g,main,np.linspace(0,.989,44),108)
    # Keep the glazing horizontal despite the crown's slope.
    def level(a,t):
        h=2.65+44.2*t
        lo,hi=0,.55
        for _ in range(20):
            mid=(lo+hi)/2
            if main(a,mid)[2]<h:lo=mid
            else:hi=mid
        return main(a,(lo+hi)/2)
    ribbon_window(s,g,level,-.997,1.16,.247,.0285,25)
    aperture(s,g,main,-.105,.765,.431,.095,twist=-.076,ribs=8)
    aperture(s,g,main,2.40,.722,.132,.067,'CP shadow',0,.08)
    for a,b,c in [(-.45,-.74,.61),(.92,.25,.84),(2.57,3.02,.94),
                  (3.96,2.89,.86),(4.03,5.25,.59),(1.62,.29,.69)]:
        # End the panel joints on the crown course. Keep them off the strip window.
        top=.76+.148*cos(b-3.68)
        for interval in ([(0,.205),(.55,1)] if -1.03<a<1.17 else [(0,1)]):
            rail(s,g,SEAM,[offset(main,a+(b-a)*u**(.77+c*.3),.054+(top-.054)*u,.036)
                           for u in np.linspace(*interval,70)],.062)
    rail(s,g,SEAM,[offset(main,a,.76+.148*cos(a-3.68),.038)
                    for a in np.linspace(-.92,tau-.92,152)],.063)
    wing=pod(s,NORTH+'/Sloping gallery',436,514,33,66,6.7,13.6,.118,9.4,-2.5)
    for t in [.477,.57]:
        rail(s,NORTH,SEAM,[offset(wing,a,t+.058*sin(2*a),.036)
                           for a in np.linspace(0,tau,94)],.061)
    annex=pod(s,NORTH+'/North gallery',569,340,42,49,1.7,14.7,-.28,-1.7,3)
    aperture(s,NORTH,annex,.55,.777,.392,.076,GLASS,3)
    ribbon_window(s,NORTH,annex,-1.22,.89,.32,.041,13)
    rail(s,NORTH,SEAM,[offset(annex,a,.707-.102*sin(a*2),.04)
                        for a in np.linspace(0,tau,92)],.062)
    pod(s,NORTH+'/Pavilion',577,512,17,19,3.2,6.8,.16,-1.2)


def south(s):
    g=SOUTH+'/Roof promenade'
    # Use the same plan-to-height function for the slits, walk and stone skin.
    # North lip comes down to the garden, south end wraps under the belvedere.
    def ztop(u,v):
        j=(770-v)/97
        i=(u-318+28*j)/94
        return 12.5-7.1*j+9.5*max(0,1-j*j-i*i)**.72

    def skin(a,t):
        angle=t*pi/2
        r=cos(angle) if t>=0 else 1-.36*(1-cos(angle))
        i,j=r*cos(a),r*sin(a)
        u,v=318+94*i-28*j,770-97*j
        z=ztop(u,v) if t>=0 else 12.5-7.1*sin(a)+(10.7-7.1*sin(a))*sin(angle)
        return *xy(u,v),z
    loft(s,SOUTH,skin,np.r_[np.linspace(-1,-.025,18),np.linspace(0,.988,34)],104)
    ribbon_window(s,SOUTH,skin,-2.91,-.35,-.054,.024,55)
    ribbon_window(s,SOUTH,skin,-1.96,-.65,-.54,.13,29)
    rail(s,SOUTH,SEAM,[offset(skin,a,.014,.025) for a in np.linspace(0,tau,145)],.072)
    for index,(u,v,w) in enumerate([(304,758,34),(298,768,26),(295,779,15)]):
        pts=[]
        for t in np.linspace(-1,1,50):
            i=u+w*t
            j=v+4*t*t-3*t
            pts.append((*xy(i,j),ztop(i,j)+.056))
        rail(s,SOUTH+'/Three roof slots','CP slot',pts,.306-.025*index)

    # Trace the switchbacks on top, with two edges, a solid kerb and handrails.
    line=smooth([(331,659),(319,674),(305,681),(278,689),(259,695),(256,699),(257,702),
                 (261,703),(292,701),(329,705),(350,712),(365,722),(369,726),(369,729),
                 (366,731),(363,730),(352,724),(341,720),(337,721),(336,724),(339,727),(361,736),
                 (382,750),(390,765),(386,776)],1.25)
    walk=[]
    for i,(u,v) in enumerate(line):
        a,b=line[max(0,i-1)],line[min(i+1,len(line)-1)]
        dx,dy=b-a
        k=2.12/hypot(dx,dy)
        z=max(ground(*xy(u,v))+.064,ztop(u,v)+.68,ztop(u+dy*k,v-dx*k)+.22,
              ztop(u-dy*k,v+dx*k)+.22,walk[-1][0][2] if walk else 0)
        walk.append([(*xy(u-h*dy*k,v+h*dx*k),z) for h in [-1,1]])
    # Ease the entry and both turns without dropping a kerb through the stone.
    for i in range(len(walk)-2,-1,-1):
        rise=walk[i+1][0][2]-walk[i][0][2]-.20*dist(line[i],line[i+1])*.38
        if rise>0:walk[i]=[up(p,rise) for p in walk[i]]
    sides=list(zip(*walk))
    assert sp.Polygon([p[:2] for p in sides[0]+sides[1][::-1]]).is_valid
    assert max(abs(p[2]-ground(*p[:2])) for p in walk[0])<.09
    between(s,g,PAVING,*sides)
    for edge in sides:
        between(s,g,LIGHT,[(x,y,min(z-.08,max(ground(x,y)-.24,ztop(*uv(x,y))-.26))) for x,y,z in edge],edge)
        fence(s,g,edge,.83)
    # Broad upper steps rise to the viewing terrace.
    base=walk[-1][0][2]
    high=23.69
    for i in range(21):
        s.box(g,'CP chalk',*xy(386,776+i*1.32),base-4,8.6,.55,4+(high-base)*(i+1)/21)
    landing=[xy(384+34*cos(a),819-19*sin(a)) for a in np.linspace(0,tau,65)[:-1]]
    lip=[(*p,high-.15) for p in landing+[landing[0]]]
    between(s,g,MARBLE,[(*xy(384+22*cos(a),819-15*sin(a)),high-6.9)
                        for a in np.linspace(0,tau,65)],lip)
    s.prism(g,PAVING,landing,high-.15,high)
    fence(s,g,[(*p,high) for p in landing[:12]],.9)
    fence(s,g,[(*p,high) for p in landing[20:33]],.9)
    pavilion=SOUTH+'/Belvedere'
    def lookout(a,t):
        b=t*pi*.87-.97
        r=cos(b)
        u=382+31*r*cos(a)+8*sin(b)
        v=827-22*r*sin(a)+4*sin(b)
        return *xy(u,v),high+2.8+4.48*sin(b)
    # Leave an actual open ring over a recessed dark well.
    rim=(1.22+.97)/(.87*pi)
    loft(s,pavilion,lookout,np.linspace(0,rim,24),72,cap=False)
    lip=[lookout(a,rim) for a in np.linspace(0,tau,73)]
    rail(s,pavilion,LIGHT,lip,.112)
    between(s,pavilion,SEAM,lip,[up(p,-1.65) for p in lip])
    s.mesh(pavilion,'CP shadow',[up(p,-1.65) for p in lip[:-1]],[tuple(range(72))])
    rail(s,pavilion,SEAM,[offset(lookout,a,.414+.047*sin(a),.032)
                           for a in np.linspace(0,tau,100)],.07)
    aperture(s,pavilion,lookout,1.65,.19,.381,.145,'CP slot',0)
    # Smaller gallery on the south garden and a separate low lantern.
    pod(s,SOUTH+'/Garden lantern',433,886,16,14,2,6.4,.4,1.4)
    small=pod(s,SOUTH+'/Garden gallery',311,966,37,48,1.05,13.7,-.46,1.9,1.9)
    ribbon_window(s,SOUTH,small,-1.46,1.75,.415,.032,20)
    for k in range(2):
        rail(s,SOUTH,'CP slot',[offset(small,a,.81-.05*k+.04*sin(2*a),.056)
                                for a in np.linspace(-.15+k*.35,1.6-k*.26,45)],.228)


# Knot positions traced against the as-built aerial, in the registration grid.
# The park end of the existing footbridge is (516,256). Keep its landing fixed.
ROUTES=[
 (4.1,[(152,1070),(160,970),(176,894),(205,811),(221,717),(281,609),(310,531),(312,439),(342,377),(422,316),(485,255),(516,256),(568,265),(633,294),(670,348),(652,398),(588,428),(557,395),(515,366),(480,352),(388,372),(340,428)]),
 (3.4,[(301,180),(390,179),(473,190),(584,215),(642,241),(659,275),(701,296),(763,272),(795,245)]),
 (3.5,[(485,255),(449,233),(397,215),(367,243),(355,308),(380,341)]),
 (3.6,[(515,366),(524,298),(548,260),(583,236),(595,217)]),
 (2.7,[(595,217),(640,272),(691,306),(739,300),(779,287)]),
 (2.6,[(633,294),(585,271),(543,286),(526,333),(525,372)]),
 (3.2,[(670,348),(654,359),(628,385),(596,395),(561,391)]),
 (3.6,[(437,342),(476,333),(536,349),(566,403),(561,457),(518,494),(461,507),(420,504)]),
 (2.6,[(688,498),(683,416),(656,371),(608,416),(580,442),(537,489),(515,542),(528,582),(570,595),(613,571),(630,530),(651,518),(668,541),(651,602),(665,635)]),
 (4.0,[(378,461),(384,530),(400,566),(368,593),(334,586),(297,594),(278,611)]),
 (3.8,[(355,610),(416,596),(460,562),(489,506),(514,491)]),
 (6.6,[(207,625),(247,646),(287,647),(322,601),(380,602),(442,609),(498,624),(578,621),(648,630),(687,690),(664,756),(611,793),(548,807),(511,818),(466,800),(417,807)]),
 (5.2,[(287,647),(340,677),(391,697),(442,706),(460,669),(492,636),(549,627)]),
 (5.0,[(450,613),(458,641),(468,691),(493,727),(551,776),(611,793)]),
 (3.4,[(442,706),(463,758),(417,807),(407,841),(432,861),(495,865),(521,841),(511,818)]),
 (3.1,[(212,786),(222,835),(270,879),(334,905),(399,898),(469,909),(485,934)]),
 (3.4,[(176,894),(214,863),(249,893),(281,913),(335,905),(386,919),(397,952),(381,982),(335,1010),(268,1016),(213,992),(167,952)]),
 (2.8,[(420,813),(468,832),(488,842),(516,844)]),
 (3.2,[(427,858),(454,874),(458,893),(496,891),(505,870),(521,841)]),
 (4.1,[(152,1050),(224,1044),(302,1025),(380,995),(434,953),(482,929),(516,868),(544,820),(610,798),(662,764),(689,679),(675,599),(692,518),(727,449),(738,374),(757,323),(789,286)]),
 (2.9,[(177,952),(210,926),(236,942),(252,984),(303,1015)]),
 (3.2,[(623,570),(646,499),(638,455),(663,407)]),
 (2.7,[(679,549),(705,507),(742,482),(745,451),(731,429)]),
 (3.1,[(186,696),(213,673),(251,655),(309,666),(331,659),(346,605)]),
 (2.6,[(308,409),(303,349),(301,290),(320,234),(365,219),(404,178)]),
 (2.6,[(261,548),(278,497),(275,433),(293,354),(303,307)]),
 (3.8,[(238,556),(261,548),(281,589),(326,602)]),
 (3.2,[(313,439),(348,436),(378,461)]),
 (2.9,[(515,366),(544,387),(566,403),(586,421)]),
 (3.5,[(686,457),(673,411),(670,348)]),
 (2.5,[(152,1070),(149,1021),(168,959)]),
 (3.6,[(789,286),(770,264),(757,245),(754,238)]),
 (3.2,[(283,593),(255,591),(204,604)]),
 (3.3,[(697,497),(674,502),(651,478),(658,441),(685,432),(705,456),(697,497)])]


def oval(u,v,rx,ry,slant=0):
    return sp.Polygon([xy(u+rx*cos(a)+slant*sin(a),v-ry*sin(a))
                       for a in np.linspace(0,tau,73)])


def shape_of(points):
    return sp.Polygon([xy(*p) for p in smooth(points,2,True)])


def ground(x,y):
    u,v=uv(x,y)
    z=height(x,y)+.35
    for i,j,w,d,rise in [(565,528,71,56,2.2),(369,636,70,35,1.5),(525,680,48,55,1.3),
                         (353,300,56,54,1.9),(258,571,51,46,1.3),(436,882,50,34,1.4),
                         (238,917,59,70,2.2),(731,335,64,64,2.1),(674,457,44,55,2.3)]:
        z+=rise*exp(-((u-i)/w)**2-((v-j)/d)**2)
    # Blend back to the original deck datum near the north bridge.
    z=height(x,y)+.35+(z-height(x,y)-.35)*max(0,min(1,(hypot(u-516,v-256)-14)/18))
    q=hypot((u-613-.31*(711-v))/52,(v-711)/72)
    return z+(3.84-z)*max(0,min(1,(1.64-q)/.5))


def paving(s,g,mat,area,z=ground):
    """Triangulate disjoint pieces so the paths, lawns and courtyards have shared edges."""
    x,y,X,Y=area.bounds
    if area.is_empty:return
    grid=np.mgrid[int(x//6):int(X//6)+1,int(y//6):int(Y//6)+1].reshape(2,-1)*6
    tiles=sp.box(*grid,*(grid+6))
    cells=sp.intersection(tiles[sp.intersects(tiles,area)],area)
    parts=sp.get_parts(cells)
    triangles=sp.get_parts(sp.constrained_delaunay_triangles(parts[sp.area(parts)>1e-6]))
    triangles=triangles[sp.area(triangles)>1e-7]
    verts=[]
    faces=[]
    seen={}
    norms=[]
    for tri in sp.get_coordinates(sp.orient_polygons(triangles)).reshape(-1,4,2):
        face=[]
        for x,y in tri[:3]:
            if (x,y) not in seen:
                seen[x,y]=len(verts)
                verts.append((x,y,z(x,y)))
                norms.append(unit((z(x-.16,y)-z(x+.16,y),z(x,y-.16)-z(x,y+.16),.32)))
            face.append(seen[x,y])
        faces.append(face)
    s.mesh(g,mat,verts,faces,normals=norms)


def planted(s,b,clear):
    rng=Random(596)
    crowns=[]
    # Concentrate tall trees around the periphery. Leave the main lawn open.
    for u,v,w,h,n in [(388,236,71,57,19),(474,215,94,38,11),(715,323,59,69,16),
                      (720,423,37,94,16),(313,333,37,104,15),(277,495,34,100,13),
                      (544,543,51,43,8),(372,559,35,25,4),(650,588,46,70,12),
                      (229,704,36,100,12),(183,863,30,115,14),(266,968,79,49,13),
                      (215,1010,68,31,9),(414,931,59,40,10),(462,864,34,52,8),
                      (608,786,55,31,8),(508,640,41,27,5),(337,871,55,25,4),
                      (555,305,64,43,4),(500,450,64,46,5)]:
        for _ in range(n*6):
            if n==0:break
            x,y=xy(rng.uniform(u-w,u+w),rng.uniform(v-h,v+h))
            r=rng.uniform(1.13,2.46)
            p=sp.Point(x,y)
            if not b.contains(p) or p.distance(b.boundary)<r+.45 or p.distance(clear)<r+.5:continue
            if any(hypot(x-i,y-j)<r+k+.58 for i,j,k in crowns):continue
            n-=1
            crowns.append((x,y,r))
            z=ground(x,y)
            base=z+rng.uniform(1.3,2.45)
            s.rod(TREES,'CP trunk',(x,y,z-.47),(x,y,base+r),.142,5)
            material=rng.choice(['CP leaf','CP willow','CP dark','CP lime','CP leaf'])
            stretch=rng.uniform(.92,1.34)
            verts=[]
            faces=[]
            for level,(k,t) in enumerate([(.48,0),(.93,.43),(1,1.12),(.72,1.74),(.24,2.03)]):
                for i in range(7):
                    a=tau*i/7+.39*level
                    d=r*k*rng.uniform(.88,1.1)
                    verts.append((x+d*cos(a),y+d*sin(a),base+r*stretch*(t+rng.uniform(-.072,.072))))
                    if level:
                        j=(level-1)*7
                        l,m=j+i,j+(i+1)%7
                        faces.extend([(l,m,l+7),(m,m+7,l+7)])
            faces.extend([tuple(reversed(range(7))),tuple(range(28,35))])
            s.mesh(TREES,material,verts,faces)
    return len(crowns)


def garden(s):
    roads=surface(data('osm/district-refined.json.gz'),'road',(-820,-730,-380,-170))
    b=max(sp.get_parts(sp.Polygon(SITE).difference(roads.buffer(1.2,quad_segs=4))),key=lambda p:p.area)
    assert b.intersection(roads).area<.001
    lake=shape_of([(571,736),(583,683),(614,651),(642,648),(661,674),
                   (648,727),(616,769),(587,773)])
    edges=[oval(672,463,17,21,-2),oval(225,916,18,18,2),oval(697,269,35,14,2),
           oval(236,612,13,28,11),oval(548,418,13,11,4),oval(356,643,9,28,8),
           oval(382,286,15,34,16),oval(492,850,25,12,7)]
    # Curved slot between the raised northern gallery and the lower garden.
    edges.append(shape_of([(372,475),(379,468),(386,474),(381,504),(371,530),(366,512)]))
    void=sp.union_all([lake,*edges])
    assert b.contains(void)
    paths=[sp.LineString([xy(*p) for p in smooth(points,3)]).buffer(w/2,quad_segs=4)
           for w,points in ROUTES]
    paths.extend([oval(297,629,30,25),oval(457,679,15,20),
                  lake.buffer(4.3),oval(507,254,24,10,-13),oval(600,794,22,10)])
    paths.extend(p.buffer(2.55) for p in edges)
    network=sp.union_all(paths).buffer(2.35,quad_segs=4).buffer(-2.35,quad_segs=4)
    walk=network.simplify(.08).intersection(b).difference(void)
    assert sum(p.area>1 for p in sp.get_parts(walk))==1
    lawn=b.difference(sp.union_all([void,walk]))
    assert abs(b.area-lawn.area-void.area-walk.area)<.01
    planted_beds=sp.union_all([oval(*p) for p in [(383,241,61,31,20),(523,553,31,41,19),
                   (728,371,35,84,23),(694,553,23,71,15),(263,503,41,88,29),
                   (207,950,61,61,22),(443,877,37,46,-9),(473,836,33,22,15),
                   (231,739,34,64,14),(634,277,41,32,-18),(567,298,38,32,15)]])
    paving(s,PARK,LAWN,lawn.difference(planted_beds))
    paving(s,PARK,'CP deep lawn',lawn.intersection(planted_beds))
    paving(s,WALKS,PAVING,walk)
    pts=[(*p,ground(*p)) for p in b.exterior.segmentize(3).coords]
    between(s,PARK,LIGHT,[(*p[:2],.14) for p in pts],pts)
    rail(s,PARK,PAVING,pts,.142)
    for opening in edges:
        rim=[(*p,ground(*p)) for p in opening.exterior.coords]
        between(s,COURT,'CP shadow',[(*p[:2],.26) for p in rim],rim)
        between(s,COURT,LIGHT,[up(p,-.86) for p in rim],rim)
        rail(s,COURT,MARBLE,rim,.129)
        fence(s,COURT,rim)
        paving(s,COURT,GLASS,opening,lambda x,y:.28)
        for p in rim[::5]:
            s.rod(COURT,FRAME,(*p[:2],.24),up(p,-.82),.106,5)
    center=oval(613,712,15,25,7)
    shallow=lake.buffer(-1.22)
    assert shallow.contains(center)
    for mat,area in [('CP shallows',lake.difference(shallow)),
                     ('CP pool',shallow.difference(center)),('CP island',center)]:
        paving(s,POOL,mat,area,lambda x,y:3.8)
    rail(s,POOL,MARBLE,[(*p,3.88) for p in lake.exterior.coords],.245)
    rail(s,POOL,'CP shallows',[(*p,3.83) for p in center.exterior.coords],.116)
    # Avoid roofs, glazing, the existing footbridge, pool and every pedestrian path.
    buildings=[sp.MultiPoint(np.asarray(batch.p).reshape(-1,3)[:,[0,2]]*[1,-1]).convex_hull
               for key,mats in s.groups.items() if key.startswith((NORTH,SOUTH)) for batch in mats.values()]
    avoid=sp.union_all([void,walk,oval(571,228,56,39,26),*buildings])
    n=planted(s,b,avoid)
    return dict(trees=n,openings=len(edges),pond_m2=round(lake.area,1),paths_m2=round(walk.area,1),
                site_road_overlap_m2=round(b.intersection(roads).area,4))


def outside_park(doc,blob):
    """Check primitive attributes, indices and finishes, ignoring packed offsets."""
    def raw(idx):
        a=doc['accessors'][idx]
        v=doc['bufferViews'][a['bufferView']]
        pos=v.get('byteOffset',0)
        return hashlib.sha256(blob[pos:pos+v['byteLength']]).digest()
    kept=[]
    for item in doc['meshes']:
        if item['name'].startswith(G+'/'):continue
        for p in item['primitives']:
            mat=doc['materials'][p['material']]
            attrs=tuple(sorted((k,raw(v)) for k,v in p['attributes'].items()))
            kept.append((item['name'],raw(p['indices']),attrs,json.dumps(mat,sort_keys=True)))
    return sorted(kept)


def build():
    REPORT.mkdir(parents=True,exist_ok=True)
    source=read_glb(INPUT/MODEL)
    s=Scene()
    for mat,color in MATS.items():s.mat(mat,color,0,.8)
    north(s)
    south(s)
    stats=garden(s)
    tile=WORK/'park.glb'
    stats.update(s.save(tile))
    doc,blob=combine(source,read_glb(tile),{},replace_paths={G})
    e=doc['extras']
    code='B0596'
    row=next(r for r in e['cityIndex'] if r[0]==code)
    for key,group in [('north',NORTH),('south',SOUTH)]:
        stats[key+'_top_m']=round(max(float(xyz[:,1].max()) for path,xyz,_ in meshes(doc,blob)
                                      if path.startswith(group)),1)
    row[5]=stats['north_top_m']
    row[12]='MAD 建成实景、总平面与航片'
    e['metrics'][code][3:]=['模型最高点估绘，原图部件标高 5 m，仅平面数据沿用原图',
        '南馆屋顶折返步道、三道狭缝与观景亭，天井、树位及水岸按影像估绘',
        '北馆东面横窗、弧顶天窗与斜向侧馆，外壳曲率和标高按照片比例估绘']
    e['revisionProjects'][code]=G
    e['revisionSources'][code]=' | '.join(dict.fromkeys([*e['revisionSources'][code].split(' | '),MAD]))
    for i,name in enumerate(TABLES):
        with (INPUT/name).open(encoding='utf-8-sig',newline='') as f:
            table=list(csv.reader(f))
        r=next(r for r in table if r[0]==code)
        r[5]=row[5]
        if i:
            r[7:10]=e['metrics'][code][3:]
        else:
            r[12]=row[12]
            r[13]=' | '.join(dict.fromkeys([*r[13].split(' | '),MAD]))
            r[14]=G
        with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f).writerows(table)
    write_glb(OUT/MODEL,doc,blob)
    result=read_glb(OUT/MODEL)
    verify(*result,OUT)
    before=outside_park(*source)
    assert before==outside_park(*result)
    stats['unchanged_external_primitives']=len(before)
    sample,walks=walk_sampler(result)
    info=ROOT/'全景建筑版'/'后海复核'/'桥梁检查.json'
    a,b=np.asarray(json.loads(info.read_text('utf-8-sig'))['park_join']['end'])
    deviation=max(abs(sample((x,y))-z) for x,y,z in np.linspace(a,b,21))
    stats['bridge_end_max_error_m']=round(deviation,5)
    assert deviation<.025,deviation
    print(stats)
    (REPORT/'园区检查.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    build()

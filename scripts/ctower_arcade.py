"""ZHA proposal, lower west sweep. Local axes follow the two existing shafts."""
from math import pi, cos, sin, dist
import numpy as np
import shapely as sp
from scipy.interpolate import PchipInterpolator
from ctower_podium import C1_LONLAT, C2_LONLAT
from ctower_court import SHELL, GROUP, clean, deck
from atlas2_sites import tree, slab
from bay_blocks import oval,union
from yuehai_streets import flat
from ctower_quadrangle import BOUNDARY
from yuehai_streets import surface

# The six independent dark blades and the rectangular wedge beneath them are
# replaced together. Keep the existing north gallery, bridge, and both shafts.
LEGACY = {SHELL+k for k in (
    'Recessed court ribs','Rib side faces','Nested blade highlights',
    'Flared west wing','West wing facets','West wing mullions','Fold thickness',
    'Outer eave','Luminous mouth lip','Glass pavilion window profiles',
    'Pavilion end fascias','Occupied pavilion curtain walls','Pavilion sloping roof',
    'Pavilion floor fascias','Pavilion end glazing')}
TERRACES = SHELL+'West inhabited terraces'
CORNER = GROUP+'/Southwest garden wing'
WING = 'Projects/Tower C/C2/West arcade/'
NOTE = ('西塔沿用 336 米。按扎哈事务所获选方案估绘西侧连续弧檐、内凹玻璃廊、'
        '斜向收边及分层花园。檐线、层数和种植为示意，竣工细节待核。')


def build(s,d,plans):
    for name,c in dict(ctPearl='f4e6cf',ctSatin='e2dccc',ctShadow='668392',
                       ctBronzeLip='b79d7c',arcGold='c5a87b',arcLight='d9bf95',arcMetal='f7eed7',
                       arcVision='7a969c',arcGlass='62808a',arcRecess='526d78',
                       arcBack='c6b99f',arcGarden='749654').items():
        s.mat('Bay2 '+name,c,.18,.46)
    origin=np.array(s.xy(*C2_LONLAT))
    along=np.array(s.xy(*C1_LONLAT))-origin
    along/=np.linalg.norm(along)
    normal=np.array([-along[1],along[0]])

    # Anchor curves are estimated in section. Each cross-section describes
    # one sweep through the outer fold, the edge of the opening and the glass.
    # The two patches share the same line B at every elevation.
    levels=[1.8,11,16.5,27.5,38.5,55,77,93.5,104.5,115.5,123]
    frames=np.array([
      [(-47,-17),(-25,-59),(6,-54),(24,-9)],
      [(-47,-17),(-24,-58),(6,-53),(24,-9)],
      [(-47,-17),(-23,-55),(4,-51),(24,-9)],
      [(-46,-16),(-23,-49),(-2,-44),(23,-8)],
      [(-43,-15),(-22,-43),(-6,-38),(22,-8)],
      [(-38,-13),(-19,-37),(-6,-33),(22,-8)],
      [(-34,-10),(-14,-32),(-2,-29),(23,-10)],
      [(-31,-8),(-9,-28),(5,-27),(24,-11)],
      [(-29,-6),(-6,-26),(7,-26),(24,-12)],
      [(-28,-4),(-6,-25),(8,-25),(24,-13)],
      [(-26,-3),(-5,-23),(9,-23),(23,-12)]],float)
    rail=PchipInterpolator(levels,frames,axis=0)

    def xy(z,u):
        a,b,c,end=rail(z)
        if u<=0:
            t=u+1
            ctrl1=a+[-1.5,(b[1]-a[1])*.64]
            ctrl2=b-[(b[0]-a[0])*.58,0]
            return (1-t)**3*a+3*(1-t)**2*t*ctrl1+3*(1-t)*t*t*ctrl2+t**3*b
        # Curl back to the shaft. As the glass approaches its hem the
        # profile changes from a splayed court to a rounded tower corner.
        return (1-u)**3*b+3*(1-u)**2*u*(b*.62+c*.38)+3*u*u*(1-u)*c+u**3*end

    def pt(z,u,offset=0):
        p=xy(z,u)
        if offset:
            dx,dy=xy(z,min(1,u+.002))-xy(z,max(-1,u-.002))
            p=p+np.array([dy,-dx])*offset/np.hypot(dx,dy)
        return (*(origin+p[0]*along+p[1]*normal),z)

    def skin(name,m,a,b,c,d):
        s.mesh(WING+name,'Bay2 '+m,[a,b,c,d],[(0,1,2),(0,2,3)])
    def strip(name,m,z,h,a,b,r=0,t=None):
        if t is None:t=r
        skin(name,m,pt(z,a,r),pt(z,b,r),pt(h,b,t),pt(h,a,t))
    def line(name,m,a,b,r):
        s.rod(WING+name,'Bay2 '+m,a,b,r,7)

    # A continuous light return encloses the west, without an exposed cut edge.
    bands=[1.82]+[5.5*i for i in range(1,23)]+[123.]
    for i,(z,h) in enumerate(zip(bands,bands[1:])):
        z0=z
        for hi in np.linspace(z,h,4)[1:]:
            for j in range(36):
                a,b=j/36-1,(j+1)/36-1
                strip('Folded facade','arcLight' if j%5 else 'arcGold',z0,hi,a,b)
                strip('Folded facade','arcMetal',z0,hi,a,a+.006,.10,.10)
                strip('Folded facade','arcBack',z0,hi,a+.006,a+.009,.10,.10)
            for j in range(22):
                a,b=j/22,(j+1)/22
                strip('Recessed glass','arcVision' if j%8 in (1,2,3) else 'arcGlass',z0,hi,a,b)
                line('Glazing bars','arcBack',pt(z0,a,.05),pt(hi,a,.05),.063)
            for u,r in [(-1,.45),(0,.68),(.32,.55),(.66,.42)]:
                line('Portal edges','arcMetal',pt(z0,u,.21),pt(hi,u,.21),r)
            # Recessed reveal behind the flared facade, returning to the tower.
            def back(k):
                a=pt(k,-1)
                b=pt(k,1)
                return (a[0]*.3+b[0]*.7,a[1]*.3+b[1]*.7,k)
            skin('West return','arcGlass',pt(z0,-1),back(z0),back(hi),pt(hi,-1))
            skin('West return','arcGlass',back(z0),pt(z0,1),pt(hi,1),back(hi))
            z0=hi

        if h>121:continue
        for j in range(22):
            a,b=j/22,(j+1)/22
            strip('Gallery ribbons','arcRecess',h-.86,h-.37,a,b,.04)
            # Deeper garden noses at the lower three public levels.
            over=1.34+7.4*max(0,1-h/61)**1.36
            def reach(t):
                return over*(.19+.81*sin(pi*t)**.85)*(1+.22*sin(2*pi*t+.58*i))
            def lip(t,rad,dz=0):
                return (*pt(h,t,reach(t)*rad)[:2],h+dz)
            g='Gallery ribbons'
            skin(g,'arcMetal',lip(a,1,-.49),lip(b,1,-.49),lip(b,1),lip(a,1))
            skin(g,'arcBack',pt(h-.49,a),pt(h-.49,b),lip(b,1,-.49),lip(a,1,-.49))
            skin(g,'path',pt(h,a),lip(a,1),lip(b,1),pt(h,b))
            if h<=49.5 and 1<=j<21:
                skin('Garden rails','arcGarden',lip(a,.85),lip(b,.85),lip(b,.85,.45),lip(a,.85,.45))
                skin('Garden rails','hedge',lip(a,.49,.45),lip(b,.49,.45),lip(b,.85,.45),lip(a,.85,.45))
                skin('Garden rails','arcGarden',lip(a,.49),lip(b,.49),lip(b,.49,.45),lip(a,.49,.45))
                if h<=33 and j in (4+i%3,9+i%2,14+i%4):
                    p=lip(a,.70)
                    tree(s,WING+'Garden rails',p[0],p[1],h+.39,1.21+.18*(i%3),j+i)
                if h<=38.5:
                    line('Garden rails','arcMetal',lip(a,.95,.94),lip(b,.95,.94),.066)
                    line('Garden rails','arcMetal',lip(a,.95,0),lip(a,.95,.94),.052)

        # Close the floor at every height so there are no exposed fins or voids.
        outline=[pt(h,u)[:2] for u in np.linspace(-1,1,49)]
        floor=sp.Polygon(outline+[back(h)[:2]]).buffer(0)
        slab(s,WING+'Inhabited floors','arcBack',floor,h-.27,h-.04)

    # Retain the lower corner's outline away from the footprint. Its old
    # notch corresponded to the discarded sloping wedge.
    def plate(z,margin):
        p=sp.Polygon([pt(z,u)[:2] for u in np.linspace(-1,1,61)]+[back(z)[:2]]).buffer(0)
        return p.buffer(margin,quad_segs=6)
    # Recreate the original north terraces, cutting each floor back to the
    # corresponding arcade section instead of letting old noses cross the glass.
    foot=plate(5.5,1.15)
    x,y=origin
    for i in range(8):
        h=5.5*(i+1)
        outer=union(oval(x+1,y+5-i*.19,33-i*.94,29.5-i*.84,20),
                    oval(x+7-i*.8,y+18-i*.79,32.7-i*1.9,13-i*.42,15)).buffer(2.7).buffer(-2.7)
        inner=oval(x-1,y+7-i*.3,17.9+.38*i,16.2+.34*i,18)
        gate=sp.LineString([(2155,889),(2156,864),(2159,842)]).buffer(5.7)
        volume=union(plate(h,.37),plate(max(1.8,h-5.5),.37),gate,inner)
        part=clean(outer.difference(volume).intersection(BOUNDARY.buffer(-.8)),3)
        deck(s,TERRACES,part,h,.32 if i==0 else h-5.5,i<7)
    original=sp.Polygon([(2071,801),(2140,800),(2154,823),(2149,854),(2125,872),(2071,855)])
    avoid=sp.LineString([(2155,889),(2156,864),(2159,842),(2176,799)]).buffer(5.65)
    cut=sp.union_all([plate(z,1.85) for z in [5.5,11,16.5]])
    # Ease into three rounded projecting garden decks at the base.
    p=original.buffer(-6).buffer(6,quad_segs=6).intersection(BOUNDARY.buffer(-.8))
    p=clean(p.difference(sp.union_all([cut,avoid,plans['H0311'].buffer(1.4)]))
            .buffer(-1.5).buffer(1.5,quad_segs=4),16)
    assert p.area>250
    for i in range(4):
        height=4.3+i*4
        deck(s,CORNER,p,height,.30 if not i else height-4,True,i==3)
        if i==3:
            # Keep the nearest eave clear of the curved corner garden.
            grove=p.buffer(-1.35).difference(cut.buffer(1.5))
            bed=union(oval(2105,817,20,5,6),oval(2087,828,6,15,-8),
                      oval(2130,822,13,5,14)).intersection(grove)
            slab(s,CORNER,'arcGarden',bed,height,height+.38)
            flat(s,CORNER,'lawn',bed,height+.43)
            for j,(X,Y) in enumerate([(2086,823),(2087,830),(2094,816),(2101,818),
                                         (2109,816),(2115,818),(2127,822),(2134,823)]):
                if bed.contains(sp.Point(X,Y).buffer(1.65)):
                    tree(s,WING+'Garden rails',X,Y,height+.4,1.45+.1*(j%3),j)
        p=clean(p.buffer(-2.5,quad_segs=5),12)
    # Validate the projected wing against neighbouring plots and road surface.
    pts=np.concatenate([np.asarray(b.p).reshape(-1,3) for name,m in s.groups.items()
                        if name.startswith(WING) for b in m.values()])
    hull=sp.MultiPoint(pts[:,[0,2]]*[1,-1]).convex_hull
    conflicts=sum(hull.intersection(p).area for k,p in plans.items()
                  if k not in ('H0310','H0311','H0410') and p.intersects(hull))
    roads=hull.intersection(surface(d,'road',hull.bounds)).area
    assert not conflicts and not roads,(conflicts,roads)
    assert foot.intersection(avoid).area<.01
    return dict(legacy_blades_remaining=0,road_overlap_m2=roads,neighbour_overlap_m2=conflicts,
                garden_access_overlap_m2=round(foot.intersection(avoid).area,4))

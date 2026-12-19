"""Curved western return of Tower C, interpolated from the model and site views.
Coordinates in the C2->C1 frame. All old shaft and bridge vertices are preserved.
"""
import numpy as np
import shapely as sp
from scipy.interpolate import PchipInterpolator
from ctower_podium import C1_LONLAT, C2_LONLAT
from ctower_arcade import CORNER, TERRACES, WING
from ctower_quadrangle import BOUNDARY
from ctower_court import clean, deck
from atlas2_sites import slab, tree
from bay_blocks import union, oval
from yuehai_streets import surface, flat

REMOVE={WING.rstrip('/'),CORNER,TERRACES}
SOURCE='https://www.cscec.com.cn/xwzx_new/zqydt_new/202512/3924405.html'
AERIAL='https://www.arcgis.com/home/webmap/viewer.html?center=113.967,22.52737&level=19&basemap=satellite'
DETAIL='西塔连续弧檐与拱口参考展模、获选方案和封顶照片。西侧回弯、背面开间、玻璃裙房进深与梯田标高为估绘。'


def build(s,plans,d,garden=None):
    for key,col in dict(silica='829297',silver='9ca7a5',silk='b59873',rim='e2cda7',
                        core='82979c',pane='8ba6a9',stone='d5c7b1',brass='c08d5a',
                        ctPearl='eddcc0',ctSatin='dfc8ac',ctShadow='72909a',ctBronzeLip='b78e68').items():
        s.mat('Bay2 '+key,col,.18,.43)
    origin=np.array(s.xy(*C2_LONLAT))
    along=np.array(s.xy(*C1_LONLAT))-origin
    along/=np.linalg.norm(along)
    side=np.array([-along[1],along[0]])
    def xyz(p):
        x,y,z=p
        return (*(origin+x*along+y*side),z)
    def mesh(tag,m,a,b,c,d):
        s.mesh(WING+tag,'Bay2 '+m,[xyz(v) for v in (a,b,c,d)],[(0,1,2),(0,2,3)])
    def rod(tag,m,a,b,r):
        s.rod(WING+tag,'Bay2 '+m,xyz(a),xyz(b),r,7)

    # Courses run from the shoulder to the eave. The back, the end and
    # the court share one continuous perimeter without a planar end wall.
    # Starting inside the shaft, the leading edge of the left wing dips
    # from the high glass corner at the west down to a thin, rounded nose.
    controls=np.array([
      [(-5,16,132),(-18,15,132),(-26,8,134),(-27,-5,133),(-23,-17,130),(-13,-24,127),(-1,-25,120),(12,-23,111),(19,-18,107),(21,-10,106),(14,0,106)],
      [(-6,17,108),(-20,15,108),(-28,8,109),(-30,-7,109),(-28,-19,108),(-18,-26,106),(-5,-29,103),(9,-27,99),(16,-23,99),(21,-13,99),(15,0,99)],
      [(-6,17,83),(-21,15,84),(-30,7,85),(-33,-10,86),(-33,-23,86),(-24,-30,84),(-13,-34,83),(-1,-34,80),(8,-29,79),(16,-19,79),(13,0,79)],
      [(-6,16,62),(-22,14,62),(-34,5,63),(-40,-11,65),(-40,-27,65),(-33,-36,63),(-21,-41,60),(-10,-42,57),(0,-38,56),(12,-26,56),(12,0,56)],
      [(-8,14,47),(-24,13,47),(-38,2,48),(-47,-13,49),(-47,-31,47),(-39,-43,45),(-27,-49,42),(-10,-50,39),(3,-45,39),(17,-30,39),(13,0,39)],
      [(-9,13,34),(-25,11,34),(-42,0,35),(-51,-15,36),(-51,-37,34),(-39,-50,30),(-19,-58,26),(0,-59,23),(11,-53,23),(20,-32,23),(14,0,23)],
      [(-10,11,27),(-27,9,27),(-42,-1,29),(-53,-17,30),(-52,-42,28),(-36,-56,24),(-11,-64,19),(16,-64,15),(30,-58,15),(26,-33,15),(14,0,14)],
      [(-10,10,25),(-27,8,25),(-42,-2,27),(-53,-17,28),(-52,-42,25),(-35,-57,22),(-5,-66,15),(24,-68,10),(40,-63,7.6),(32,-42,9),(16,-3,9)]])
    bands=PchipInterpolator([0,.17,.37,.55,.71,.84,.94,1],controls)(np.linspace(0,1,61))
    # Interpolate in both directions. A shared smooth spline keeps adjacent
    # vertical fins tangent across the west/north corner and the mouth.
    from scipy.interpolate import CubicSpline
    panel=CubicSpline(np.arange(11),bands,axis=1,bc_type='natural')
    steps=12
    U=np.arange(10*steps+1)/steps
    grid=panel(U)
    # Match the actual 96 meridians of the fixed shaft, including its
    # rounded-rectangle corners. Ease into the freeform skin below the join.
    a=(34+U*6)*np.pi/48
    radial=np.column_stack((np.cos(a),np.sin(a)))
    radial=np.sign(radial)*np.abs(radial)**.70
    radius=np.array([28.1,25.6])
    ends=np.clip(np.minimum(U-.13,9.34-U),0,1)[:,None]
    for i in range(24):
        t=i/24
        weight=(1-t)**2*(1+2*t)*ends
        junction=radial*(radius-.34+2.35*t**1.52)
        grid[i,:,:2]=grid[i,:,:2]*(1-weight)+junction*weight
    if garden is not None:
        # The outer end in the topping-out photograph is a long, low
        # steel eave. From the shaft to that edge use a single smooth
        # cubic per meridian, then space the fins by perimeter length.
        end=np.array([[-9,11,26],[-27,10,27],[-43,1,28],[-50,-17,29],
                      [-49,-39,27],[-37,-53,23],[-13,-61,18],[12,-63,14],
                      [32,-59,9],[33,-36,10],[14,-3,13]],float)
        edge=CubicSpline(np.arange(11),end,bc_type='natural')(U)
        start=grid[0].copy()
        # Trim the overlap with the upper shaft. The inner return sweeps
        # back to meet the office floors as the great arch opens up.
        first=start.copy()
        first[:,2]-=(start[:,2]-edge[:,2])*.45
        last=edge.copy()
        last[:,:2]=start[:,:2]*.58+edge[:,:2]*.42
        last[:,2]+=8.
        scoop=np.exp(-((U-7.95)/1.55)**2)
        last[:,0]-=scoop*31
        first[:,0]-=scoop*1.65
        for i,t in enumerate(np.linspace(0,1,61)):
            grid[i]=(1-t)**3*start+3*t*(1-t)**2*first+3*t*t*(1-t)*last+t**3*edge
    tangent=np.gradient(grid,axis=1)
    normal=np.stack([tangent[:,:,1],-tangent[:,:,0],np.zeros(grid.shape[:2])],axis=2)
    normal/=np.maximum(np.linalg.norm(normal,axis=2)[:,:,None],.001)
    # The edge overhangs the path. Recess the glass below the flare and
    # connect to the same set-back line in the floor slab and the soffit.
    axis=[(2155,889),(2156,864),(2159,842),(2176,799)]
    access=sp.LineString(axis).buffer(5.58)
    lobby=grid[-1]-1.14*normal[-1]-[0,0,.56]
    for p in lobby:
        x,y,_=xyz(p)
        limit=np.interp(y,[799,842,864,889],[2176,2159,2156,2155])-7.4
        p[:2]-=np.array([along[0],side[0]])*(3.8*np.logaddexp(0,(x-limit)/3.8))
    floor_shape=sp.Polygon([xyz(p)[:2] for p in lobby]).buffer(0)
    assert floor_shape.is_valid and floor_shape.area>1300
    assert floor_shape.disjoint(access)
    for j in range(len(U)-1):
        u=U[j]
        outer=u<7.88
        hue=('silver' if j%12 in (0,1) else 'silica') if outer else 'core'
        if garden is not None:hue='silica' if outer else 'core'
        for i in range(60):
            a,b=grid[i,j:j+2]
            c,f=grid[i+1,j:j+2]
            mesh('Rolled skin',hue,a,c,f,b)
            if j%2==0 and j>0:
                r=.87 if (34+j//2)%4 else 1.1
                # Broad folded profiles pick up the existing champagne ribs.
                span=.43 if u<7.92 else .33
                if garden is not None:
                    r*=.78-.54*(i/60)**2
                    span=.27-.14*(i/60)
                p,q=a+normal[i,j]*r,c+normal[i+1,j]*r
                v,w=a+(b-a)*span,c+(f-c)*span
                l=a+(grid[i,j-1]-a)*span
                m=c+(grid[i+1,j-1]-c)*span
                mesh('Continuous fins','rim',l,p,q,m)
                mesh('Continuous fins','silk',p,v,w,q)
            if i in (9,13,17,21,25,29,33,37,41,45,49,53,57):
                mesh('Glazing joints','silver',a+.055*normal[i,j],b+.055*normal[i,j+1],
                     b+.055*normal[i,j+1]+.041*(f-b),a+.055*normal[i,j]+.041*(c-a))
        a,b=grid[-1,j:j+2]
        inner=lobby[j:j+2]
        mesh('Returned eave','stone',a,b,inner[1],inner[0])
        rod('Returned eave','rim',a,b,.84)
        # The exposed back is the continuation of this glazed colonnade.
        # No flat transverse closure is used.
        def base(k,h,proj=0):
            return (*((inner[k]+proj*normal[-1,j+k])[:2]),min(h,inner[k][2]))
        for h in np.arange(1.86,max(a[2],b[2]),5.25):
            if h>=max(p[2] for p in inner):continue
            mesh('Stepped shopfront','pane' if j%7 else 'silver',
                 base(0,h),base(1,h),base(1,h+5.25),base(0,h+5.25))
            mesh('Stepped shopfront','stone',base(0,h,.26),base(1,h,.26),
                 base(1,h+.44,.26),base(0,h+.44,.26))
        rod('Glazing beads','silver',base(0,1.84,.08),base(0,40,.08),.098)
    # Bronze reveal outlines the arch. The inner bands return into
    # occupied landings and planters rather than ending in the plaza.
    for j in ([94,98] if garden is not None else [94,98,102,106,110]):
        for i in range(60):
            a=grid[i,j]+.32*normal[i,j]
            b=grid[i+1,j]+.32*normal[i+1,j]
            rod('Inner reveal','rim' if j==94 else 'silk',a,b,.78 if j==94 else .235)
    slab(s,WING+'Lobby','stone',floor_shape,.15,1.88)
    # Lift the foreground into a low occupied terrace curving back toward
    # the inner stair. Keep the north bridge and principal entrance open.
    def frame(x,y,a,b):
        return oval(*xyz((x,y,0))[:2],a,b,18.7)
    left=BOUNDARY.buffer(-1)
    below=union(frame(-7,-59,49,13.6),frame(-33,-28,21,27),
                frame(15,-39,21,17),frame(26,-63,17,8))
    p=clean(below.intersection(left).difference(union(floor_shape.buffer(.72),access))
            .buffer(-1.28).buffer(1.28),4)
    # Low glazed plinth and offset contour lines under the tapering hem.
    for i,h in enumerate([4.25,7.42,10.52]):
        if p.is_empty:break
        deck(s,CORNER,p,h,1.84 if not i else (4.25 if i==1 else 7.42),True,i==2)
        p=clean(p.buffer(-1.53,quad_segs=6),9)
    # Recut every existing terrace to match the splayed, ribbed back.
    x,y=origin
    if garden is not None:garden(s,floor_shape,access)
    for i in range(8 if garden is None else 0):
        h=5.5*(i+1)
        ring=union(oval(x+1,y+5-i*.19,33-i*.94,29.5-i*.84,20),
                   oval(x+7-i*.8,y+18-i*.79,32.7-i*1.9,13-i*.42,15)).buffer(2.7).buffer(-2.7)
        inner=oval(x-1,y+7-i*.3,17.9+.38*i,16.2+.34*i,18)
        estate=clean(ring.difference(union(floor_shape.buffer(.65),access,inner)).intersection(left),3)
        deck(s,TERRACES,estate,h,.32 if i==0 else h-5.5,i<7)
    for j in range(6 if garden is None else 0):
        i=47-j*4
        start=grid[i,98]
        end=grid[i,112]
        x,y,z=xyz((start*.42+end*.58))
        plan=oval(x+2,y+1,7.9-j*.44,3.9-j*.19,54)
        slab(s,WING+'Recess gardens','brass',plan,z-.86,z-.19)
        slab(s,WING+'Recess gardens','rim',plan,z-.20,z)
        flat(s,WING+'Recess gardens','lawn',plan.buffer(-.38),z+.06)
        for t in [-1,1]:
            tree(s,WING+'Recess gardens',x+3+t*1.3,y+1+t*2,z,1.27+.16*(j%2),j)
    # Shallow fan-shaped steps beneath the arch; fixed court centre kept clear.
    apron=frame(28,-28,16.5,14.3).difference(access)
    for j in range(13):
        p=clean(apron.buffer(-j*.65).difference(floor_shape),.45)
        slab(s,WING+'Inner steps','ctSatin' if j%2 else 'ctPearl',p,1.85+j*.29,2.15+j*.29)
    pts=np.concatenate([np.asarray(b.p).reshape(-1,3) for name,m in s.groups.items()
                        if name.startswith(WING) or name==CORNER for b in m.values()])
    hull=sp.MultiPoint(pts[:,[0,2]]*[1,-1]).convex_hull
    roads=surface(d,'road',hull.bounds)
    collision=sum(hull.intersection(p).area for k,p in plans.items()
                  if k not in ('H0310','H0311','H0410') and p.intersects(hull))
    overlap=hull.intersection(roads).area
    assert max(overlap,collision)<.01,(overlap,collision)
    return dict(road_overlap=round(overlap,3),adjacent_buildings_m2=round(collision,3),
                west_wall_height_range=[round(float(t),2) for t in [min(lobby[:,2]),max(lobby[:,2])]],
                west_lobby_entry_route_overlap_m2=round(floor_shape.intersection(access).area,3),
                west_lobby_clearance_at_2155_885_m=round(float(sp.Point(2155,885).distance(floor_shape)),1))

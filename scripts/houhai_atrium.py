"""Photo-based upper atrium, diagonal fins and the commercial block east of Lenovo."""
import math
import numpy as np
import shapely as sp
from shapely.geometry import Polygon,Point
from atlas2_audit import shape
from houhai_blocks import rect,frontage,planting,equipment,strips
from atlas2_sites import rim,slab
from yuehai_streets import flat

TALL='Buildings/Lexin north/I0614'
SHOPS='Buildings/Houhai galleries'
NAMES={'I0614':TALL,'B2848':SHOPS+'/East','B1485':SHOPS+'/West'}


def crown(s,e,roads):
    angle=math.radians(-14)
    ux=np.array([math.cos(angle),math.sin(angle)])
    uy=np.array([-ux[1],ux[0]])
    centre=np.array([-615.,128.])
    def pt(x,y,z):
        return (*(centre+x*ux+y*uy),z)
    g=TALL
    def quad(group,m,pts):
        s.mesh(group,'CICC '+m,pts,[(0,1,2,3)])
    def beam(group,m,a,b,r):
        s.rod(group,'CICC '+m,a,b,r,6)
    # Both faces continue vertically to the roof. u is the horizontal distance
    # in an elevation looking directly at the rounded northeast corner.
    radius=3.45
    root2=math.sqrt(2)
    arc=radius/root2
    top_z=145.
    base_z=95.
    span=26.
    def outline(u):
        if abs(u)>=arc:
            return abs(u)
        return radius*root2-math.sqrt(radius**2-u**2)
    def point(u,b,z):
        return pt(20.5-(b+u)/root2,19.5-(b-u)/root2,z)
    def skin(u,z,d=0):
        return point(u,outline(u)-d,z)
    def sill(u):
        # The U-shaped toe is tangent to both straight side rails.
        a=abs(u)
        y=5.2-math.sqrt(max(0.,5.2**2-min(a,4.7)**2))
        return base_z+y+max(0.,a-4.7)*2.07

    # Keep the old dark spandrel palette. Only the clear corner needs an extra pane.
    clear='CICC clear corner'
    s.materials[clear]['alphaMode']='BLEND'
    s.materials[clear]['pbrMetallicRoughness']['baseColorFactor'][3]=.31
    s.materials[clear]['doubleSided']=False
    levels=sorted({.25,11.5,46.,53.,87.,94.,base_z,124.,132.,138.,top_z,
                   *np.linspace(11.5,top_z,30),*np.linspace(12.33,141.23,29)})
    def colour(z):
        seam=(z-11.5)%(133.5/29)<.84
        return 'navy' if z<12 or seam or 46<z<53 or 87<z<94 or 132<z<138 else 'glass'

    # The side elevations and the corner share vertices at every floor.
    def panel(a,b,lo,hi):
        quad(g+'/Outer shell',colour((lo+hi)/2),
             [pt(*a,lo),pt(*b,lo),pt(*b,hi),pt(*a,hi)])
    sw,se,nw=(-20.5,-19.5),(20.5,-19.5),(-20.5,19.5)
    for a,b in [(sw,se),(nw,sw)]:
        for lo,hi in zip(levels,levels[1:]):
            panel(a,b,lo,hi)
        edge=np.subtract(b,a)
        length=np.linalg.norm(edge)
        axis=edge/length
        normal=np.array([axis[1],-axis[0]])
        for d in np.arange(.23,length-.16,1.72):
            v=a+d*axis+.085*normal
            w=v+.16*axis
            quad(g+'/Fins','navy',[pt(*v,.25),pt(*w,.25),pt(*w,top_z),pt(*v,top_z)])

    # Split the curtain at the silver border in elevation only. Sampling each
    # spandrel crossing avoids gaps at the boundary of a transparent pane.
    knots={-39/root2,41/root2,-span,span,0.,-4.7,4.7,*np.linspace(-arc,arc,17)}
    for sign in (-1,1):
        knots.update(sign*x for x in np.arange(.28,5,.28))
        knots.update(sign*x for x in np.arange(5,span,1.))
        for z in levels:
            if base_z<z<sill(span):
                u=math.sqrt(5.2**2-(5.2-z+base_z)**2) if z<sill(4.7) else 4.7+(z-sill(4.7))/2.07
                knots.add(sign*u)
    knots=sorted({round(v,7) for v in knots})
    def face(group,mat,u,v,a,b,c,d):
        # a,b are left lower and upper heights, c,d are the right pair.
        if b-a<.00001 and d-c<.00001:return
        pts=[skin(u,a),skin(v,c),skin(v,d),skin(u,b)]
        indices=(0,1,2) if b-a<.00001 else (0,1,3) if d-c<.00001 else (0,1,2,3)
        s.mesh(g+group,'CICC '+mat,pts,[indices])

    for u,v in zip(knots,knots[1:]):
        start,end=(sill(u),sill(v)) if abs((u+v)/2)<span else (top_z,top_z)
        for lo,hi in zip(levels,levels[1:]):
            face('/Outer shell',colour((lo+hi)/2),u,v,lo,np.clip(start,lo,hi),lo,np.clip(end,lo,hi))
        face('/Corner glass','clear corner',u,v,start,top_z,end,top_z)
        if abs((u+v)/2)<span:
            beam(g+'/V frame','silver',skin(u,start,.28),skin(v,end,.28),.39)
            beam(g+'/V frame','silver',skin(u,top_z-.18,.22),skin(v,top_z-.18,.22),.25)
            for z in np.arange(96.,144.9,3.48):
                if z>=max(start,end):
                    beam(g+'/Transoms','smoke',skin(u,z,.10),skin(v,z,.10),.067)
    for sign in (-1,1):
        u=sign*span
        beam(g+'/V frame','silver',skin(u,sill(u),.28),skin(u,top_z-.18,.22),.37)
    for u in np.arange(-27.1,28.7,1.21):
        h=sill(u) if abs(u)<span else top_z
        beam(g+'/Fins','navy',skin(u,.25,.079),skin(u,h,.079),.088)
        if h<top_z:
            beam(g+'/Transoms','smoke',skin(u,h,.09),skin(u,top_z,.09),.067)

    # A separate inner wall, floor edges and paired Y supports behind the glazing.
    # No diagonal plane runs from the V toe to the roof.
    def inner(u):
        return outline(u)+5.7+6.4*math.exp(-abs(u)/6.4)
    def inside(u,z,offset=0):
        return point(u,inner(u)-offset,z)
    rails=np.linspace(-span,span,41)
    for u,v in zip(rails,rails[1:]):
        for a,b,mat in [(94.,99.,'window'),(99.,123.,'interior'),(123.,132.,'ice'),
                        (132.,138.,'navy'),(138.,145.,'window')]:
            quad(g+'/Inner wall',mat,[inside(u,a),inside(v,a),inside(v,b),inside(u,b)])
        for z in [97.,102.,107.,112.,117.,123.,132.,138.,142.]:
            beam(g+'/Gallery','brass' if z<124 else 'navy',inside(u,z,.32),inside(v,z,.32),.21)
    for u in (-span,span):
        quad(g+'/Reveals','navy',[skin(u,94),inside(u,94),inside(u,145),skin(u,145)])
    for u in (-5.,5.):
        stem=point(u,10.6,115.5)
        beam(g+'/Atrium braces','truss',point(u,10.6,97),stem,.34)
        for du in (-4.25,4.25):
            beam(g+'/Atrium braces','truss',stem,point(u+du,11.3,123.),.32)
    beam(g+'/Atrium braces','truss',point(-10,11.3,123.),point(10,11.3,123.),.28)

    # Reinstate the entire roof including the corner above the transparent wall.
    top=Polygon([pt(*sw,top_z)[:2]]+[skin(u,top_z)[:2] for u in knots]).simplify(.002)
    assert top.is_valid and top.area>1590 and top.disjoint(roads)
    slab(s,g+'/Roof','grille',top,144.95,145.22)
    rim(s,g+'/Roof',top,145.22,'frame',.37,.47)
    core=rect(-622,123,17,16,-14).intersection(top.buffer(-.8))
    slab(s,g+'/Roof','indent',core,145.21,149.62)
    rim(s,g+'/Roof',core,149.62,'zinc',.4,.38)
    for x,y,w,d in [(-604.,121.,8,16),(-618.,140.,18,6)]:
        equipment(s,g+'/Roof',rect(x,y,w,d,-14).intersection(top.buffer(-1.5)),145.24,-14,2,3)
    # Use the same outline for the building selector, dimensions and generated roof.
    e['footprints']['I0614']=[list(top.exterior.coords)[:-1]]
    e['metrics']['I0614'][:3]=[41.,39.,round(top.area,2)]
    record=next(r for r in e['cityIndex'] if r[0]=='I0614')
    record[3:5]=[round(top.centroid.x,1),round(top.centroid.y,1)]
    record[7:11]=[round(n,1) for n in top.bounds]
    # The base extends toward the road. Keep the hardstand inside the parcel.
    parcel=rect(-611,129,65,59,-14).difference(roads.buffer(3))
    tower=top
    podium=parcel.difference(tower)
    assert podium.disjoint(roads)
    frontage(s,g+'/Podium',podium,.2,10.85,2,3.15,'chalk','indent',True)
    rim(s,g+'/Podium',parcel,10.85,'frame',.43,.85)
    for i,(x,y,w,d) in enumerate([(-617,154,22,4),(-586,120,4,19),(-606,100,19,4)]):
        planting(s,g+'/Podium',rect(x,y,w,d,-14).intersection(podium.buffer(-.8)),10.91,i,6,1.38)


# B0477 runs counter-clockwise from the southwest corner. The three entrance
# measurements and the six ribbon elevations are photo estimates in metres.
LOBBY_Z=27.5
SOUTH_CUT,WEST_CUT=.78,.79
LEXIN_SIDES=('South','East','North','West')


def diagonal(s,e):
    """Wrap the two X junctions around SE and NW. Coordinates on each elevation
    are measured left to right when facing the facade from the street.
    """
    p=np.asarray(e['footprints']['B0477'][0])
    assert p.shape==(4,2) and Polygon(p).exterior.is_ccw
    base='Landmarks/Lakefront skyline/Lexin Headquarters Building/Faceted ribbons/'
    top,se,middle,nw,lower,foot=140.,112.,85.,60.,34.,8.
    # NE and SW take the through runs. At the two other corners the diagonals
    # meet before reversing, leaving a single glazed opening at each X.
    runs=(
        [(top,se),(middle,se),(lower,foot)],  # SW -> SE, Yihu 5th St
        [(se,top),(se,middle),(foot,lower)],  # SE -> NE, paired tower photo
        [(middle,nw),(lower,nw)],             # NE -> NW, paired tower photo
        [(nw,middle),(nw,lower)]              # NW -> SW, NBBJ west view
    )
    normals=[]
    for a,b in zip(p,np.roll(p,-1,axis=0)):
        v=b-a
        normals.append(np.array([v[1],-v[0]])/np.linalg.norm(v))
    def offset(j):
        a,b=normals[j-1],normals[j]
        return (a+b)/(1+np.dot(a,b))

    for side,(a,b) in enumerate(zip(p,np.roll(p,-1,axis=0))):
        end=(side+1)%4
        # Only the top arms terminate at SW and NE below the parapet.
        assert sorted(y for x,y in runs[side] if y!=top)==sorted(x for x,y in runs[end] if x!=top)
        length=math.dist(a,b)
        g=base+LEXIN_SIDES[side]
        left,right=offset(side),offset(end)
        def on(x,z,d):
            t=x/length
            return (*((1-t)*(a+left*d)+t*(b+right*d)),z)
        def panel(name,material,pts):
            s.mesh(g+'/'+name,'Lex '+material,pts,[(0,1,2,3)])
        def line(x,y,u,v):
            return sp.LineString([(x,y),(u,v)])
        def segments(path,area):
            for seg in sp.get_parts(path.intersection(area)):
                if seg.geom_type=='LineString' and seg.length>.08:
                    yield seg.coords[0],seg.coords[-1]

        # Match the cut in the glass below. Keep the NE corner intact down to
        # the pavement. On the SW corner both slat fields stop at the lobby.
        bottom=[(0,.24),(length,.24)]
        if side==0:
            bottom=[(0,LOBBY_Z),(length*SOUTH_CUT,.24),(length,.24)]
        if side==3:
            bottom=[(0,.24),(length*(1-WEST_CUT),.24),(length,LOBBY_Z)]
        field=Polygon([*bottom,(length,147.58),(0,147.58)])
        half=3.44
        channels=sp.union_all([Polygon([(0,z-half),(length,w-half),(length,w+half),(0,z+half)])
                               for z,w in runs[side]])
        assert field.covers(channels)
        # Merge the two branches before glazing and tracing the metal returns,
        # so neither a vertical end cap nor coincident panes cross a junction.
        for tri in sp.get_parts(sp.constrained_delaunay_triangles(channels)):
            pts=sp.orient_polygons(tri).exterior.coords
            s.mesh(g+'/Window','Lex joint',[on(x,z,.145) for x,z in pts[:-1]],[(0,1,2)])
        for poly in sp.get_parts(channels):
            path=sp.orient_polygons(poly).exterior.coords
            for (x,z),(u,v) in zip(path,path[1:]):
                if abs(u-x)<.001:
                    if (z+v)/2>top-1:
                        panel('Reveals','fin',[on(x,z,.145),on(u,v,.145),on(u,v,.67),on(x,z,.67)])
                    continue
                # A bevel exposes the edge in a frontal view. The sill and
                # head use opposite bevels to catch light at different angles.
                dz=.46 if u>x else -.46
                panel('Reveals','bronze',[on(x,z,.145),on(u,v,.145),on(u,v+dz,.59),on(x,z+dz,.59)])
                panel('Reveals','hood' if dz>0 else 'fin',
                      [on(x,z+dz,.59),on(u,v+dz,.59),on(u,v+1.85*dz,.69),on(x,z+1.85*dz,.69)])
        bays=round(length/1.72)
        for x in np.linspace(0,length,bays+1)[1:-1]:
            for (_,lo),(_,hi) in segments(line(x,0,x,148),channels):
                panel('Mullions','shaded',[on(x-.076,lo,.19),on(x+.076,lo,.19),
                                           on(x+.076,hi,.19),on(x-.076,hi,.19)])
        for z in np.linspace(6.28,147.58,32):
            for (x,_),(u,_) in segments(line(0,z,length,z),channels):
                panel('Transoms','shaded',[on(x,z-.11,.18),on(u,z-.11,.18),
                                           on(u,z+.11,.18),on(x,z+.11,.18)])
                panel('Transoms','fin',[on(x,z+.11,.18),on(u,z+.11,.18),
                                        on(u,z+.18,.33),on(x,z+.18,.33)])
        # All long blades have the same vertical pitch at a corner. The number
        # of steps varies with facade length. The north upper blades are short.
        pitch=2.16
        def slats(area,rise,phase=0.,gap=pitch,thin=False):
            depth=.76 if thin else .12
            width=.066 if thin else .17
            for z in np.arange(-18,88)*gap+phase:
                for (x,y),(u,v) in segments(line(0,z,length,z+rise),area):
                    panel('Fins','hood',[on(x,y-width,.88),on(u,v-width,.88),
                                         on(u,v+width,.88),on(x,y+width,.88)])
                    panel('Fins','fin',[on(x,y+width,.88),on(u,v+width,.88),
                                        on(u,v+width+.04,depth),on(x,y+width+.04,depth)])
        opaque=field.difference(channels)
        rise=(-13,-14,13,14)[side]*pitch
        if side==2:
            low=Polygon([(0,0),(length,0),(length,nw),(0,lower)])
            slats(opaque.intersection(low),rise)
            upper=opaque.difference(low)
            for row,z in enumerate(np.arange(lower,147.,4.52)):
                lane=upper.intersection(sp.box(0,z,length,z+2.96))
                if not lane.is_empty:
                    slats(lane,.94*length,(row%3)*.72,2.65)
        else:
            slats(opaque,rise)
            if side in (0,3):
                # The oblique street photo shows fine blades in front of the
                # glazing on these faces, unlike the open bands on E and N.
                slats(channels,rise,thin=True)


def commercial(s,e,roads):
    for k in ('B2848','B1485'):
        p=sp.orient_polygons(shape(e['footprints'][k]))
        assert p.distance(roads)>5
        g=NAMES[k]
        large=k=='B2848'
        roof=16.8 if large else 10.2
        frontage(s,g,p,.23,roof,3 if large else 2,3.48,'sand','glass',True)
        rim(s,g,p,roof,'porcelain',.43,.95)
        terrace=p.buffer(-1)
        flat(s,g,'patio',terrace,roof+.05)
        if large:
            # Offset bands retain the original perimeter. The exact setbacks are approximate.
            q=rect(-906,-89,52,139,-15).intersection(p.buffer(-4.4))
            court=rect(-901,-78,22,46,-15)
            q=q.difference(court)
            frontage(s,g,q,roof,32.,4,2.85,'chalk','glaze')
            rim(s,g,q,32,'sand',.43,.85)
            flat(s,g,'tile',q.buffer(-.65),32.07)
            for i,(x,y,w,d,h) in enumerate([(-919,-127,42,44,53.6),(-886,-44,37,39,43.8)]):
                wing=rect(x,y,w,d,-15).intersection(q.buffer(-2))
                frontage(s,g,wing,32,h,5 if not i else 3,2.8,'frame','suite')
                rim(s,g,wing,h,'edge',.46,2.4 if not i else 1.22)
                equipment(s,g,rect(x,y,w*.71,d*.38,-15).intersection(wing.buffer(-1)),h+.05,-15)
            for i,(x,y,w,d) in enumerate([(-926,-79,5,64),(-888,-98,5,58),(-920,-154,32,4)]):
                planting(s,g,rect(x,y,w,d,-15).intersection(terrace.difference(q)),16.9,i,6,1.72)
            inner=court.buffer(-1).intersection(terrace)
            planting(s,g,inner.buffer(-1),16.94,3,7,2.14)
            for x,y in [(-921,-92),(-880,-72)]:
                pane=rect(x,y,5,30,-15).intersection(q)
                slab(s,g,'roofglass',pane,32.11,32.72)
                strips(s,g,pane,'edge',32.82,2.63,-15,.22)
        else:
            for x,y in [(-1028,-113),(-992,-122)]:
                equipment(s,g,rect(x,y,14,11,-15).intersection(terrace),10.25,-15)
            pane=rect(-1010,-118,14,28,-15)
            slab(s,g,'sky',pane,10.27,11.15)
            strips(s,g,pane,'edge',11.23,2.75,-15,.2)
        strips(s,g,terrace,'tile',roof+.09,5,-15,.19)
        for i,edge in enumerate(zip(p.exterior.coords,p.exterior.coords[1:])):
            if math.dist(*edge)<35:continue
            line=sp.LineString(edge).offset_curve(-3.91)
            for j in range(1,int(line.length/16)):
                point=line.interpolate(16*j)
                if point.distance(roads)>2.4:
                    planting(s,'Landscape/Houhai gallery paths',point.buffer(1.95,quad_segs=4),.29,i+j,6,1.87)

"""A continuous variable-aperture roof for the Shenzhen Bay Sports Center."""
from functools import lru_cache
import math as m
import json
import shapely as sp
from shapely.affinity import scale
from shapely.geometry import Point,Polygon
from atlas2_audit import ROOT
from atlas2_sites import parts
from bay_blocks import oval
from one_bay import panel

ROOT_NODE='Landmarks/Shenzhen Bay Sports Center'
C=(-105.1,179.4)
HALLS=[(-286,206,25.8,34),(-182,192,34.1,37.6)]
SHELL='Cocoon / '
MATS=dict(aluminium='d7dddc',porcelain='e1e5e2',edge='f0f0e9',lining='829398',shadow='4b6067',
          recess='687d80',window='4c6570',mullion='a7b9bb',opal='cae2dc',ice='d8e8df',
          vents='91b0ad',joint='b4c3c2',soffit='bccaca')


def smooth(coords):
    p=coords[:-1]
    for _ in range(2):
        p=[(x*(1-u)+a*u,y*(1-u)+b*u) for (x,y),(a,b) in zip(p,p[1:]+p[:1]) for u in (.2,.8)]
    return sp.orient_polygons(Polygon(p))


def build(s):
    data=json.loads((ROOT/'data/osm/sports-roof.json').read_text())
    footprint=smooth(data['outer'])
    opening=scale(smooth(data['holes'][0]),1.043,.96,origin=(46,155))
    boundary=footprint.exterior
    throat=Point(C).buffer(9.65,quad_segs=20)
    halls=[oval(*v)for v in HALLS]
    skin=footprint.difference(sp.union_all([opening,throat,*halls]))
    assert len(skin.interiors)==4
    for name,c in MATS.items():
        s.mat(SHELL+name,c,.19 if name in ('aluminium','edge','porcelain') else .055,.52)

    @lru_cache(maxsize=None)
    def height(x,y):
        d=boundary.distance(Point(x,y))
        # Curved eaves with a low saddle at the funnel and two raised ends.
        east=1/(1+m.exp(-(x+68)/19))
        west=m.exp(-((x+232)/118)**4)
        arch=14*m.exp(-((x+105)/57)**2)*m.exp(-d/17)
        z=6.2+3.4*east+arch+(24.1+14.6*east+9.4*west)*m.sqrt(max(0,1-max(0,1-d/(54-22*east))**2))
        r=m.hypot(x-C[0],y-C[1])
        return z-27.5*m.exp(-max(0,r-9.65)/10.5)

    def face(path,mat,v):
        s.mesh(ROOT_NODE+'/'+path,SHELL+mat,v,[tuple(range(len(v)))])
    def at(p,off=0):return (*p,height(*p)+off)
    def strip(group,mat,a,b):
        for i in range(len(a)):face(group,mat,[a[i-1],a[i],b[i],b[i-1]])

    def twist(x,y):
        dx,dy=x-C[0],y-C[1]
        r=m.hypot(dx,dy)
        angle=1.25*m.exp(-(r/33)**2)
        return (C[0]+dx*m.cos(angle)-dy*m.sin(angle),C[1]+dx*m.sin(angle)+dy*m.cos(angle))

    # Each four-sided opening has a metal return and a shadowed recessed panel.
    cut=0
    coverage=0.
    spacing=4.05/m.sqrt(2)
    sp.prepare(skin)
    for i in range(-134,54):
        for j in range(9+i%2,103,2):
            x,y=i*spacing,j*spacing
            corners=[twist(x+u*spacing,y+v*spacing) for u,v in ((0,-1),(1,0),(0,1),(-1,0))]
            tile=Polygon(corners)
            mat='porcelain' if (i+j)%10==1 else 'aluminium'
            if not skin.contains(tile):
                if not skin.intersects(tile):continue
                q=skin.intersection(tile)
                coverage+=q.area
                for part in parts(q):
                    for tri in sp.get_parts(sp.constrained_delaunay_triangles(part)):
                        face('Edge panels',mat,[at(p) for p in list(sp.orient_polygons(tri).exterior.coords)[:-1]])
                continue
            coverage+=tile.area
            cx,cy=twist(x,y)
            d=boundary.distance(Point(cx,cy))
            neck=m.exp(-((cx+86-(cy-180)*.13)/53)**4)
            edge=m.exp(-(d/15.5)**2)
            rib=m.exp(-((cx+241-(cy-190)*.08)/7.5)**2)
            size=max(.79*neck,.71*edge,.48*rib)
            if cx>0:size*=.31
            if cx<-318:size*=.56
            size*=max(.03,min(1,opening.distance(Point(cx,cy))/18))
            top=[at(p)for p in corners]
            if size<.16:
                face('Silver roof panels',mat,top)
                continue
            cut+=1
            lip=[tuple(a+(b-a)*size for a,b in zip(at((cx,cy)),v)) for v in top]
            below=[(u,v,z-.88) for u,v,z in lip]
            strip('Diamond lattice',mat,top,lip)
            strip('Folded reveals','lining',lip,below)
            face('Recesses','shadow' if size>.59 else 'recess',below)
    assert abs(coverage-skin.area)<.05,(coverage,skin.area)
    for j,(ring,h) in enumerate([(footprint,1.25),(opening,2.25),(throat,1.35)]):
        xy=list(sp.segmentize(ring.exterior,2.9).coords)[:-1]
        edge=[at(p)for p in xy]
        inner=[at(p,-h) for p in xy]
        strip('Rolled silver edges','edge',inner,edge)
        if j==1:
            for dz in (.2,.77,1.44):
                strip('Aperture rim','lining',[at(p,-dz-.15)for p in xy],[at(p,-dz)for p in xy])
        if j==2:
            strip('Light well','shadow',[(x,y,1.73) for x,y in xy],inner)
            for i,(x,y) in enumerate(xy):
                s.rod(ROOT_NODE+'/Oculus ribs',SHELL+'edge',(x,y,1.75),edge[i],.104,5)
    # The glazing sits behind the overhanging edge.
    gl=footprint.buffer(-4.5,quad_segs=4)
    xy=list(sp.orient_polygons(sp.segmentize(gl,4.3)).exterior.coords)[:-1]
    for a,b in zip(xy,xy[1:]+xy[:1]):
        if m.dist(a,b)<.01:continue
        face('Concourse glass','window',[(*a,1.25),(*b,1.25),at(b,-.22),at(a,-.22)])
        panel(s,ROOT_NODE+'/Vertical fins',SHELL+'mullion',a,b,1.32,min(height(*a),height(*b))-.2,.08,0,min(1,.25/m.dist(a,b)))
        for z in [4.9,8.5]:
            panel(s,ROOT_NODE+'/Entry rails',SHELL+'joint',a,b,z,z+.21,.12)
    supports=footprint.buffer(-3.2,quad_segs=3).exterior
    for i in range(76):
        def support(offset):
            p=supports.interpolate((i+offset)/76,normalized=True)
            return p.x,p.y
        a,b,c=support(-.35),support(0),support(.35)
        if b[0]>-45:continue
        for end in (a,c):
            s.rod(ROOT_NODE+'/V supports',SHELL+'edge',(*b,1.37),at(end,-.28),.59,8)
    for j,(cx,cy,rx,ry) in enumerate(HALLS):
        g='Hall '+str(j+1)+' skylight'
        def point(x,y):return at((x,y),.28+1.12*max(0,1-((x-cx)/rx)**2-((y-cy)/ry)**2))
        hall=halls[j]
        for i in range(-15,16):
            for k in range(-18+i%2,19,2):
                x,y=cx+i*2.58,cy+k*2.58
                cell=Polygon([(x,y-2.58),(x+2.58,y),(x,y+2.58),(x-2.58,y)]).intersection(hall)
                for q in parts(cell):
                    mat='vents' if (i*13+k*34+j)%43==1 else 'ice' if (i+k)%4==0 else 'opal'
                    pts=list(q.exterior.coords)[:-1]
                    face(g,mat,[point(*p)for p in reversed(pts)])
                    for a,b in zip(pts,pts[1:]+pts[:1]):
                        if a[0]<b[0] and m.dist(a,b)>.15:s.rod(ROOT_NODE+'/'+g,SHELL+'joint',point(*a),point(*b),.069,4)
        pts=list(hall.exterior.coords)[:-1]
        strip(g,'joint',[at(p,-.47) for p in pts],[at(p,.45)for p in pts])
    top=max(max(batch.p[1::3]) for path,group in s.groups.items() if path.startswith(ROOT_NODE+'/')
            for batch in group.values())
    assert 45<top<51,top
    return opening,height,dict(roof_top_m=round(top,2),diamonds=cut,roof_plan_m2=round(coverage,2),opening_m2=round(opening.area,2),
                               skylights=HALLS,throat=C)

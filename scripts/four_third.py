"""B2677, the 3368 Binhai Avenue tower. The L-shaped B2613 stays independent."""
import math
from shapely.geometry import Polygon


CODE = 'B2677'
SOURCES = [
    'https://map.baidu.com/poi/a5531c3a8651799700ec0169',
    'https://map.baidu.com/poi/90d54bb6fe6fa6e26fa3cc64',
    'https://m.163.com/dy/article/KHUGE26U0556GRXO.html',
    'https://poi-pic.cdn.bcebos.com/hotel/images/toutu/1/pics_9b733a69b68230228f8a02348d5ad5af.jpg',
    'https://www.arcgis.com/home/webmap/viewer.html?center=113.935379,22.525329&level=20&basemap=satellite'
]


def build(s,e):
    base = e['revisionProjects'][CODE]+'/'
    footprint = Polygon(e['footprints'][CODE][0])
    assert abs(footprint.area-1499.8) < 3
    height = next(row[5] for row in e['cityIndex'] if row[0]==CODE)
    assert height == 100
    lobby, skin, crown = (base+n for n in ('Lobby','Facade','Roof'))
    for m, color, metal, rough in [
        ('reflective','526d80',.13,.38), ('recess','314657',.10,.46),
        ('head','3a5266',.11,.45), ('mullion','b9c6cf',.26,.46),
        ('silver','d6dfe1',.19,.39), ('jamb','273443',.14,.5),
        ('lower','476174',.11,.37), ('portal','c6bba8',.1,.57),
        ('stone','858588',.05,.6), ('service','aaa89d',.03,.72),
        ('duct','d0d2ca',.12,.52), ('screen','777f84',.14,.62)]:
        s.mat('B2677 '+m,color,metal,rough)

    # Every corner is interpolated on the mapped quadrilateral, including
    # the west and north sides shared with B2613. Positive inset is inward.
    def contour(inset):
        p=footprint.buffer(-inset,join_style=2)
        ring=list(p.exterior.coords[:-1])
        assert len(ring)==4
        return sorted(ring,key=lambda t:math.atan2(t[1]-p.centroid.y,t[0]-p.centroid.x))

    def band(group,material,inset,z0,z1):
        s.prism(group,'B2677 '+material,contour(inset),z0,z1)

    def courses(plan):
        for a,b in zip(plan,plan[1:]+plan[:1]):
            length=math.dist(a,b)
            vx,vy=(b[0]-a[0])/length,(b[1]-a[1])/length
            def point(t,d):
                return a[0]+vx*t+vy*d,a[1]+vy*t-vx*d
            def solid(group,mat,x1,x2,z1,z2,d0,d1):
                s.prism(group,'B2677 '+mat,
                        [point(x1,d0),point(x1,d1),point(x2,d1),point(x2,d0)],z1,z2)
            def sheet(group,mat,x1,x2,z1,z2,d):
                l,r = point(x1,d),point(x2,d)
                s.mesh(group,'B2677 '+mat,[(*l,z1),(*r,z1),(*r,z2),(*l,z2)],[(0,1,2,3)])
            yield length,solid,sheet

    # The southeast photograph shows a dark two-storey plinth with a light
    # perimeter ledge. The east-facing hotel portal is placed by interpretation.
    band(lobby,'stone',1.24,.16,1.04)
    band(lobby,'lower',1.34,1.04,9.70)
    band(lobby,'jamb',.08,9.70,10.01)
    band(lobby,'silver',.04,10.01,10.52)
    band(lobby,'jamb',.11,10.52,10.72)
    for side,(L,solid,sheet) in enumerate(courses(contour(1.34))):
        port = side==1
        n = 16 if side%2==0 else 20
        for i in range(n+1):
            x = i*L/n
            solid(lobby,'jamb',x-.062,x+.062,1.04,9.68,-.01,.18)
        for z in (4.08,5.61,8.32):
            solid(lobby,'jamb',0,L,z,z+(.28 if z==5.61 else .105),.008,.19)
        if not port:
            continue
        c=L*.5
        solid(lobby,'portal',c-5.4,c-4.46,1.04,5.55,.21,1.13)
        solid(lobby,'portal',c+4.46,c+5.4,1.04,5.55,.21,1.13)
        solid(lobby,'portal',c-4.46,c+4.46,4.12,5.55,.21,1.13)
        solid(lobby,'jamb',c-5.56,c+5.56,5.55,5.73,.01,1.21)
        solid(lobby,'recess',c-4.46,c+4.46,1.04,4.12,.19,.31)
        for i in range(-3,4):
            x=c+i*(4.46/3)
            solid(lobby,'portal',x-.045,x+.045,1.04,4.12,.29,.42)
        for i in range(3):
            solid(lobby,'stone',c-5.1,c+5.1,.58+i*.15,.73+i*.15,
                  .14+.38*(2-i),.14+.38*(3-i))

    sill, roof = 10.72, 95.75
    band(skin,'reflective',.55,sill,roof)
    # The 22 exposed bands and the alternating silver strips were counted on
    # the south elevation. Bay spacing on returns follows the visible east side.
    for j,(L,solid,sheet) in enumerate(courses(contour(.55))):
        n = 22 if j%2==0 else 28
        for i in range(n):
            u,v = L*i/n,L*(i+1)/n
            if i%2:
                sheet(skin,'recess',u,v,sill,roof,.014)
            solid(skin,'mullion',u-.081,u+.081,sill,roof,-.008,.34)
            if i%2==0:
                solid(skin,'silver',u+.081,u+.264,sill,roof,.045,.38)
        for u in (0,L):
            solid(skin,'jamb',max(u-.27,0),min(u+.27,L),sill,roof,.39,.49)
        dz=(roof-sill)/22
        for i in range(22):
            z=sill+i*dz
            sheet(skin,'head',0,L,z+dz-.41,z+dz-.08,.034)
            solid(skin,'silver',0,L,z+dz-.13,z+dz,.10,.42)
        # The roof photograph shows a closed rectangular parapet and a
        # recessed equipment yard, not an exposed array of circular fans.
        solid(crown,'screen',0,L,roof,height-.18,-.37,.014)
        solid(crown,'silver',0,L,height-.18,height,-.64,.32)
        for i in range(n+1):
            x = L*i/n
            solid(crown,'mullion',x-.081,x+.081,roof,height-.18,-.008,.34)
        for i in range(3):
            z=roof+.76+i*.99
            solid(crown,'head',0,L,z,z+.097,.034,.16)
    band(crown,'screen',.54,roof,roof+.17)

    # Offset plant-room, two long parallel western ducts, separated east
    # vent banks, and short return pipes follow the plan visible from above.
    def unit(m,x,y,w,d,low,high):
        s.box(crown,'B2677 '+m,x,y,low,w,d,high-low)
    deck=roof+.17
    unit('service',-1091.7,681.7,11.55,26.5,deck,98.18)
    unit('stone',-1091.7,681.7,11.82,26.8,98.18,98.42)
    unit('service',-1091.8,681.6,11.27,26.24,98.42,98.50)
    for y in (671.2,692.3):
        unit('screen',-1091.3,y,6.93,2.95,98.50,99.23)
        unit('duct',-1091.3,y,7.16,3.13,99.23,99.41)
    for x in (-1104.2,-1102.4):
        unit('screen',x,681.5,1.54,25.4,deck,96.66)
        unit('duct',x,681.5,1.35,25.4,96.66,97.15)
        for i in range(7):
            unit('stone',x,669.7+i*3.83,1.44,.14,97.15,97.28)
    for x in (-1083.7,-1081.36):
        for i in range(4):
            y=682.2+i*2.65
            unit('service',x,y,2,2.37,deck,97.26)
            for t in range(5):
                unit('screen',x,y-.8+t*.39,1.66,.17,97.26,97.31)
    for y in (670.18,694.15):
        unit('duct',-1099.23,y,4.99,.78,deck,96.73)
    return {'code':CODE,'sources':SOURCES,
            'description':'按东南侧实景重做浅色层间收边、交替竖梃与两层深色基座，按航片重排内院、中央机房、西侧双管带及东侧设备。',
            'estimate':'沿用原图 100 米标高。分格、背面、入口方位和机电设备数量与尺寸为估绘。现场照片及航片拍摄日期未核实。'}

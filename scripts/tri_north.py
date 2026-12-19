"""B2914, high-tech district headquarters. Keep the three annexes independent."""
from math import hypot
from shapely.geometry import Polygon

CODE = 'B2914'
SOURCES = [
    'https://www.skyscrapercenter.com/building/rongchao-headquarters-tower/18257',
    'https://images.skyscrapercenter.com/building/rongchao-headquarters-tower_terri-meyer-boake1.jpg',
    'https://images.skyscrapercenter.com/building/rongchao-headquarters-tower_terri-meyer-boake2.jpg',
    'https://gips1.baidu.com/it/u=2307424024,2383726748&fm=3074&app=3074&f=JPEG',
    'http://img.mp.itc.cn/upload/20160510/c5cbfaa6163a43d1a1f5d768fd878c6a_th.png',
    'https://www.arcgis.com/home/webmap/viewer.html?center=113.938370,22.528288&level=19&basemap=satellite',
]


def build(s,e):
    prefix = e['revisionProjects'][CODE]+'/'
    row, = [r for r in e['cityIndex'] if r[0]==CODE]
    x,y,h = row[3:6]
    assert [x,y,h]==[-784.6,1011.7,230.0]
    polygon = Polygon(e['footprints'][CODE][0])
    assert polygon.exterior.is_ccw and len(polygon.exterior.coords)==9

    def mat(name,rgb,metal=.12,rough=.43):
        return s.mat('RCHQ / '+name,rgb,metal,rough)
    pane = mat('Glass','68889f',.19,.3)
    seam = mat('Curtain bead','405b6f',.09)
    slab = mat('Spandrel','59788e',.12)
    blade = mat('Aluminium','c5d0d7',.26,.33)
    reveal = mat('Returns','8498a4',.18)
    flute = mat('Champagne vent face','c5b59e',.24)
    bronze = mat('Bronze recess','958675',.16)
    cap = mat('Crown parapet','a4b7bc')
    sky = mat('Upper plenum','90afb9')
    deck = mat('Plant well','827f7a',.06,.68)
    white = mat('Roof jacket','dadbd4')
    charcoal = mat('Stone columns','394345')
    front = mat('Portal panes','50727c',.13,.24)
    door = mat('Entrance','28404a')
    canopy = mat('Canopy','b5cccb',.14,.32)
    stone = mat('Paving','c7c9c6')
    wall = prefix+'Facade'
    grille = prefix+'Recessed service floors'
    roof = prefix+'Roof'
    lobby = prefix+'Lobby'
    top = 219.1
    first = 9.45
    floors = [first+i*(top-first)/53 for i in range(54)]

    def ring(distance):
        # Preserve original edges and corner order across successive offsets.
        return list(polygon.buffer(-distance,join_style='mitre').exterior.coords)[:-1][::-1]

    def skin(distance):
        pts = ring(distance)
        idx = min(range(8),key=lambda k:hypot(pts[k][0]+813.1,pts[k][1]-999.2))
        return pts[idx:]+pts[:idx]

    def quad(group,m,*v):
        s.mesh(group,m,v,[(0,1,2,3)])

    glass = skin(.44)
    entry = skin(.96)
    s.prism(lobby,stone,skin(.46),.12,1.01)
    s.prism(lobby,reveal,skin(.39),first-.21,first)
    s.prism(roof,deck,skin(.43),top-.11,top+.08)
    for i,a in enumerate(glass):
        b = glass[(i+1)%8]
        length = hypot(b[0]-a[0],b[1]-a[1])
        ux,uy = (b[0]-a[0])/length,(b[1]-a[1])/length
        def pt(u,z,d=0):
            return a[0]+u*ux+d*uy,a[1]+u*uy-d*ux,z

        def strip(group,m,z0,z1,d=0,l=0,r=length):
            quad(group,m,pt(l,z0,d),pt(r,z0,d),pt(r,z1,d),pt(l,z1,d))

        def box(group,m,l,r,back,out,z0,z1):
            s.prism(group,m,[pt(u,0,d)[:2] for u,d in
                    ((l,back),(l,out),(r,out),(r,back))],z0,z1)

        # 17 narrow-face modules in Boake's side elevation. Project the
        # same spacing onto the longer faces, accounting for the corner cuts.
        count = 17 if i in (3,7) else 30 if i in (1,5) else max(4,round(length/1.46))
        pitch = length/count
        for j in range(53):
            base,ceil = floors[j:j+2]
            strip(wall,slab,base,base+.73)
            strip(wall,seam,base+.73,base+.817)
            strip(wall,pane,base+.817,ceil)
            strip(wall,seam,base+2.46,base+2.523,.014)
            # The three vent bands end before the bevels, with individual
            # louvres behind the uninterrupted vertical mullions.
            if j in (13,27,41) and i%2:
                l = pitch*(2 if count==30 else 1.5)
                r = length-l
                strip(grille,bronze,base+.04,ceil-.08,.037,l,r)
                for k in range(13):
                    z = base+.08+k*(ceil-base-.19)/13
                    quad(grille,flute,pt(l,z,.12),pt(r,z,.12),
                         pt(r,z+.223,.052),pt(l,z+.223,.052))
        for k in range(count):
            center = (k+.5)*pitch
            # Small returns avoid overlapping the chamfered neighbours.
            u,v=center-.065,center+.065
            strip(wall,blade,first,h,.252,u,v)
            for pos in (u,v):
                quad(wall,reveal,pt(pos,first),pt(pos,first,.252),
                     pt(pos,h,.252),pt(pos,h))
            quad(wall,blade,pt(u,h),pt(u,h,.252),pt(v,h,.252),pt(v,h))
        # Stepped bands and recessed walkways visible through the top screen.
        for z0,z1,m in [(top,top+1.23,sky),(top+1.23,top+1.88,white),
                        (top+1.88,top+4.9,sky),(top+4.9,top+5.48,seam),
                        (top+5.48,top+8.68,sky),(top+8.68,top+9.1,slab),
                        (top+9.1,h-.24,sky),(h-.24,h,white)]:
            strip(roof,m,z0,z1)
        for z in (top+1.25,top+4.94,top+8.7):
            box(roof,cap,.12,length-.12,-.67,.017,z,z+.16)

        # Low glazing is set behind a row of dark columns. The entrance
        # canopy is on the open south forecourt. No work on B1492–1494.
        c,d = entry[i],entry[(i+1)%8]
        quad(lobby,front,(*c,1.01),(*d,1.01),(*d,first-.21),(*c,first-.21))
        for k in range(count):
            u = (k+.5)*pitch
            box(lobby,reveal,u-.046,u+.046,-.54,-.45,1.01,first-.21)
        if i!=1:
            continue
        mid = length/2
        for k in range(-2,4):
            u = mid+(k-.5)*8.0
            box(lobby,charcoal,u-.58,u+.58,-.56,.27,1,first-.17)
        for k in range(6):
            box(lobby,stone,mid-12.8,mid+12.8,-.54,4.5-.36*k,.12,.124+.1485*(k+1))
        for k in range(3):
            u = mid+(k-1)*8
            box(lobby,door,u-3.24,u+3.24,-.53,-.33,1.015,4.76)
            for j in range(-3,4):
                v = u+j*1.075
                box(lobby,blade,v-.048,v+.048,-.36,-.246,1.015,4.74)
            for z in (1.03,4.01,4.68):
                box(lobby,blade,u-3.3,u+3.3,-.34,-.22,z,z+.107)
        box(lobby,canopy,mid-12.84,mid+12.84,-.55,4.49,5.61,5.76)
        box(lobby,white,mid-12.94,mid+12.94,4.41,4.58,5.41,5.93)
        for k in range(-8,9):
            u = mid+1.597*k
            box(lobby,white,u-.073,u+.073,-.55,4.48,5.34,5.81)

    # The aerial shows a low and asymmetric service island inside the roof
    # light well. Use just the visible roof planes and radial steel members.
    def rect(m,l,r,b,t,z0,z1):
        s.box(roof,m,x+(l+r)/2,y+(t+b)/2,z0,r-l,t-b,z1-z0)

    for dist,z0,z1 in ((.53,h-.39,h-.17),(1.45,h-1.06,h-.8),(3.32,h-1.1,h-.82)):
        line = skin(dist)
        for a,b in zip(line,line[1:]+line[:1]):
            s.rod(roof,white,(*a,(z0+z1)/2),(*b,(z0+z1)/2),(z1-z0)*.61,6)
    rect(cap,-16,15,-6.4,6.4,top+.08,227.1)
    rect(deck,-15.7,14.7,-6.1,6.1,227.1,227.25)
    for l,r,b,t,z in [(-11,-8,-4.9,5.3,228.05),(-7.7,1,-.9,2.6,228.7),
                       (1.1,3.7,-4.5,3.4,228.32),(10,14,1.4,5.6,228.1)]:
        rect(cap,l,r,b,t,227.25,z)
        rect(white,l-.06,r+.06,b-.06,t+.06,z,z+.16)
    for sign in (-1,1):
        for j in (-16,-8,0,8,15):
            l,r=sorted((sign*6.12,sign*16.44))
            rect(white,j-.18,j+.18,l,r,228.35,228.9)
            rect(reveal,j-.14,j+.14,sign*6.22-.16,sign*6.22+.16,227.1,228.35)
        for j in (-6.2,0,6.2):
            l,r=sorted((sign*(15 if sign>0 else 16),sign*26.4))
            rect(white,l,r,j-.17,j+.17,228.35,228.9)
        for j in (-23,23):
            rect(reveal,j-.15,j+.15,sign*11.5-.15,sign*11.5+.15,top+.08,228.87)
            rect(white,j-.18,j+.18,min(0,sign*12.15),max(0,sign*12.15),228.36,228.91)
            rect(white,min(j,0),max(j,0),sign*11.5-.16,sign*11.5+.16,228.37,228.87)

    return {CODE:dict(
        sources=SOURCES,
        description='荣超总部中心（高新区联合总部大厦）。按实拍恢复八边切角、银色通高竖框、三组内嵌浅金百叶和深色门柱、玻璃雨棚。',
        roof='据航片和顶框近照重绘上部浅色分层围护、内退式设备庭院、横梁及不对称机房。',
        estimate='保留原 230 米、54 层和独立裙楼。照片拍摄日期未核，百叶标高、幕墙分格、入口方位与开间、台阶、遮挡部位和屋面梁格均为估绘。')}

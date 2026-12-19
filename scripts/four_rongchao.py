"""B2900. South canopy, rounded glazing and open crown of Rongchao Houhai Mansion."""
from math import cos, sin, pi, hypot

CODE = 'B2900'
SOURCES = {
    'directory': 'https://www.skyscrapercenter.com/building/rongchao-houhai-mansion/36759',
    'north': 'https://images.skyscrapercenter.com/building/Rongchao-Houhai-Mansion-1579532430522.JPG',
    'southeast': 'http://dingyue.ws.126.net/2025/1229/c8b7dd96j00t80cor01mfd000v900nfp.jpg',
    'corner': 'https://pic.rmb.bdstatic.com/bjh/250207/dump/248587e712bec17c7066870b94f818dd.jpeg',
    'entrance': 'https://wos.anjukestatic.com/NRLkJiHgNPN/videocover/cfb8cbee-9c76-11e9-8423-02000a843a12.cover.jpg',
    'roof': 'https://www.arcgis.com/home/webmap/viewer.html?center=113.936022,22.525303&level=19&basemap=satellite',
}


def build(s, e):
    prefix = e['revisionProjects'][CODE] + '/'
    ring, = e['footprints'][CODE]
    row, = [r for r in e['cityIndex'] if r[0] == CODE]
    cx, cy, top = row[3:6]
    assert (cx, cy, top) == (-1026.1, 679.4, 162.85)
    # The southern edge is slightly off the global east-west axis. The
    # northern annex has its own ID and must retain its original outline.
    sw, se = sorted(sorted(ring, key=lambda q:q[1])[:2])
    dx, dy = se[0]-sw[0], se[1]-sw[1]
    length = hypot(dx, dy)
    dx, dy = dx/length, dy/length

    def pt(x, y, z=0):
        return cx+dx*x-dy*y, cy+dy*x+dx*y, z

    def mat(name, rgb, metal=.1, rough=.45):
        return s.mat('RCH / '+name, rgb, metal, rough)

    pane = mat('Glass', '64839b', .19, .31)
    edge = mat('Curved panes', '7397af', .15, .29)
    shoulder = mat('Spandrel', '4e6b81')
    rail = mat('Black rails', '334859')
    deep = mat('Fin sides', '43596a')
    blade = mat('Fin caps', 'afbfca', .25, .32)
    upper = mat('Upper screen', '43586b')
    steel = mat('Brushed trim', 'd1d4d2', .23, .42)
    sill = mat('Crown ring', '909ea5')
    pad = mat('Threshold', 'c7c8c1', .04, .7)
    stone = mat('Granite', '7b858b', .04, .7)
    shadow = mat('Entry inset', '304659')
    eave = mat('Roof panes', '879da6')
    roof = mat('Service deck', '8d8983', .06, .69)
    g, fins = prefix+'Facade', prefix+'Paired fins'
    lobby, crown = prefix+'Lobby', prefix+'Roof'

    def quad(group, material, *points):
        s.mesh(group, material, points, [(0,1,2,3)])

    def box(group, material, x0, x1, y0, y1, z0, z1):
        s.prism(group, material, [pt(x,y)[:2] for x,y in
                [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]], z0,z1)

    # Four tangent runs and four segmented corners, continuous at every
    # floor. The low annexe behind the north elevation starts at y=21.
    half, radius = 20.50, 2.6
    flat = half-radius
    points = []
    for side in range(4):
        a = side*pi/2
        for n in range(7):
            t = a+pi*n/12
            points.append((flat*(cos(a)-sin(a)), flat*(sin(a)+cos(a)), cos(t), sin(t)))

    def corner(i, z, d=0):
        x,y,u,v = points[i%len(points)]
        return pt(x+(radius+d)*u, y+(radius+d)*v, z)

    def perimeter(group, material, low, high, d=0, rounded=None):
        for i in range(len(points)):
            m = rounded if rounded and i%7!=6 else material
            quad(group,m,corner(i,low,d),corner(i+1,low,d),
                 corner(i+1,high,d),corner(i,high,d))

    def horizontal(group, material, z, d0, d1):
        for i in range(len(points)):
            quad(group,material,corner(i,z,d0),corner(i,z,d1),
                 corner(i+1,z,d1),corner(i+1,z,d0))

    def floorplate(group, material, z0, z1, inset=0):
        s.prism(group,material,[corner(i,0,-inset)[:2] for i in range(len(points))],z0,z1)

    ground, first, last = 1.96, 10.85, 151.8
    floorplate(lobby,stone,.13,ground,.01)
    perimeter(lobby,shadow,ground,first,rounded=edge)
    # The wraparound twin rails are legible at street level. Keep them
    # apart in height and seat them on the glass with short returns.
    for level in range(33):
        z = first+(last-first)*level/33
        h = first+(last-first)*(level+1)/33
        perimeter(g,shoulder,z,z+.79)
        perimeter(g,pane,z+.79,h,rounded=edge)
        for off in (0,.70):
            perimeter(g,rail,z+off,z+off+.108,.125)
            horizontal(g,deep,z+off+.108,-.015,.125)
    for z in (5.55,6.24):
        perimeter(lobby,rail,z,z+.11,.12)
    perimeter(crown,upper,last,top-.4)
    perimeter(crown,sill,top-.4,top-.27)
    perimeter(crown,deep,last,top-.39,-.31)
    horizontal(crown,steel,top-.27,-.31,0)
    floorplate(crown,roof,last-.02,last+.03,.28)

    # Read ten paired vertical axes across the southern elevation. On
    # turning a corner the horizontal rails continue alone across the arc.
    for side in range(4):
        def face(x,z,d=0):
            u,v = ((1,0),(0,1),(-1,0),(0,-1))[side]
            return pt(x*u+(half+d)*v, x*v-(half+d)*u, z)

        def fin(x,w,depth,z,h,material):
            a,b = x-w/2,x+w/2
            quad(fins,material,face(a,z,depth),face(b,z,depth),face(b,h,depth),face(a,h,depth))
            for v in (a,b):
                quad(fins,deep,face(v,z),face(v,z,depth),face(v,h,depth),face(v,h))
            quad(fins,blade,face(a,h),face(a,h,depth),face(b,h,depth),face(b,h))

        for i in range(10):
            x = (i-4.5)*3.75
            foot = 7.93 if side==0 and abs(x)<12.2 else ground
            for k in (-1,1):
                u = x+.53*k
                fin(u,.195,.43,foot,last,blade)
                fin(u,.22,.44,last,top-.27,rail)
            fin(x,.062,.075,foot,last,deep)
            fin(x,.076,.13,last,top-.27,sill)
            if i<9:
                fin(x+1.875,.068,.08,foot,last,rail)
                fin(x+1.875,.09,.11,last,top-.27,sill)
        for j in range(1,6,2):
            k = side*7+j
            s.rod(fins,deep,corner(k,ground,.021),corner(k,top-.27,.021),.046,5)

    # South entrance photograph shows a broad silver-edged canopy, a dark
    # underside and entrance steps. Door spacing is a visual estimate.
    for i in range(12):
        box(lobby,pad,-13.2,13.2,-29.44+i*.34,-20.43,.115,.13+(i+1)*.1525)
    box(lobby,stone,-12.9,12.9,-25.63,-20.44,1.96,2.02)
    hedge = mat('Entry hedges','5b7852',.02,.79)
    leaf = mat('Red hedge','81514e',.02,.76)
    for sign in (-1,1):
        l,r = sorted([sign*13.23,sign*19.99])
        for k,m in enumerate((hedge,leaf,hedge)):
            y,z = -28.66+2.47*k, .54+.54*k
            box(lobby,stone,l,r,y,y+2.465,.13,z)
            box(lobby,m,l+.14,r-.14,y+.12,y+2.32,z,z+.52)
    for x in (-8.3,0,8.3):
        box(lobby,pane,x-2.54,x+2.54,-20.68,-20.5,2.02,5.32)
        for i in range(-2,3):
            q = x+i*1.27
            box(lobby,steel,q-.05,q+.05,-20.77,-20.67,2.02,5.32)
        for h in (2.03,5.22):
            box(lobby,steel,x-2.6,x+2.6,-20.8,-20.63,h,h+.115)
    for x in (-12.3,-4.1,4.1,12.3):
        box(lobby,blade,x-.22,x+.22,-21.24,-20.48,1.99,7.89)
    box(lobby,eave,-12.6,12.6,-26.02,-20.42,7.67,7.83)
    box(lobby,steel,-12.76,12.76,-26.17,-25.98,7.49,7.96)
    for i in range(-6,7):
        x=2.1*i
        box(lobby,sill,x-.078,x+.078,-26.1,-20.46,7.38,7.89)

    # The aerial has a west-offset rectangular equipment room with an
    # open well on all sides. The radial steel links end on a clipped ring.
    box(crown,sill,-11.52,6.1,-6.41,8.3,last,top-.46)
    box(crown,roof,-11.26,5.84,-6.18,8.06,top-.46,top-.34)
    for x in (-11.52,5.87):
        box(crown,steel,x,x+.23,-6.43,8.32,top-.46,top)
    for y in (-6.43,8.09):
        box(crown,steel,-11.29,5.87,y,y+.23,top-.46,top)
    box(crown,steel,-11.5,6.04,-10.04,-6.41,last,top-2.1)
    box(crown,stone,-10.9,5.46,-9.76,-6.62,top-2.1,top-2.02)

    def beam(a,b,z,w,h):
        u,v = b[0]-a[0], b[1]-a[1]
        scale = w/(2*hypot(u,v))
        x,y = -v*scale,u*scale
        s.prism(crown,steel,[pt(q[0]+k*x,q[1]+k*y)[:2]
                for q,k in [(a,1),(a,-1),(b,-1),(b,1)]],z-h,z)

    for side in range(4):
        def turn(x,y):
            return ((x,y),(-y,x),(-x,-y),(y,-x))[side]
        beam(turn(-14.5,17.55),turn(14.5,17.55),top-.63,.33,.52)
        beam(turn(14.5,17.55),turn(17.55,14.5),top-.63,.33,.52)
        for off in (-12,-4,4,12):
            x,y = turn(off,17.55)
            box(crown,deep,x-.15,x+.15,y-.15,y+.15,last,top-1.11)
            beam(turn(off,17.55),turn(off,20.32),top-.72,.25,.45)
            t = off/12
            anchor = ((-2.7+t*8.63,8.2),(-11.5,.98+t*7.24),
                      (-2.7-t*8.63,-6.3),(6.03,.98-t*7.24))[side]
            beam(anchor,(x,y),top-.76,.315,.56)

    return {'code':CODE,'name':row[1],'sources':SOURCES,'floors':34,'height':top,
            'description':'按街景和滨海大道东南向实拍重绘圆角玻璃、双横杆、成对竖肋与南向挑檐。按航片重做内退机房、开放顶庭及放射状联梁。',
            'estimate':'实拍原始拍摄日期不详。弧角半径、楼层分配、雨棚、门扇和花槽尺寸、屋面梁格及遮挡部分按照片估绘，北附楼 B2193 独立保留。'}

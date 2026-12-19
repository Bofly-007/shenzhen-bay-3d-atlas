"""Shenzhen Capital Plaza B2922, after the CVU elevations and detail photos.

105305/105306 and 110204 show four successive changes of diagonal across
eight bays. 105299 and 105302 show the section of the split silver blades
and the folded glazing. 110211 shows the entrance. Depths and levels are
photo estimates in metres. Keep the existing roof service group intact.
"""
from array import array
import math

from scene import Scene

CODE = 'B2922'
GROUP = 'Landmarks/Shenzhen Capital Plaza/'
PHOTOS = (105305, 105306, 110203, 110204, 105299, 105302, 105303, 110210, 110211)
SOURCES = [f'https://s3.amazonaws.com/images.skyscrapercenter.com/thumbs/{n}_500x650.jpg'
           for n in PHOTOS]
ELEVATION = 'Glazed envelope'
SPANDREL = 'Folded reflections'
RIBS = 'Tall diamond blades'
MULLIONS = 'Folded glass seams'
SILLS = 'Curtain joints'
ROOF = 'Inset crown roof'
GROUND, TOP, CROWN = .18, 259.25, 261.3
BAYS = 8


def materials(scene):
    # Match the existing two lit material groups so other buildings retain
    # the same window lighting sequence in the atlas dusk/night modes.
    for key, colour, metal, roughness in [
        ('glass', '779db9', .13, .33), ('glazing', '6d92ae', .13, .33),
        ('spandrel', '91acc0', .14, .42), ('sill', '30475c', .14, .48),
        ('joint', '465f71', .12, .54), ('reveal', '788fa0', .14, .47),
        ('white', 'f6f7f5', .06, .42), ('silver', 'dce5ec', .09, .45),
        ('deck', 'a9b1b2', .11, .66), ('door', '537384', .09, .30),
        ('canopy', 'b5cad4', .13, .47), ('entry', '9ab2c4', .11, .32),
    ]:
        scene.mat('Capital / ' + key, colour, metal, roughness)


def build_side(s, centre, a, b, entrance):
    x, y = centre
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = math.hypot(dx, dy)
    nx, ny = dy/length, -dx/length

    def face(group, mat, *corners):
        s.mesh(group, 'Capital / '+mat, corners, [tuple(range(len(corners)))])

    def point(u, z, depth=0):
        # Original tower centre and contraction, with alternating folds at
        # the half-bay. The four corners remain closed at every level.
        t = z/CROWN
        k = 1-.112*math.sin(t*math.pi)**1.55
        phase = math.cos(t*math.tau*2)
        f = abs((u % 1)-.5)*2
        setback = .305*(1+phase)
        if u < .5 or u > BAYS-.5:
            # Connect directly to the adjacent facade on the corner.
            setback *= 1-f
        else:
            setback = setback*(1-f)+.305*(1-phase)*f
        d = depth-setback
        return (x+(a[0]-x+u*dx/BAYS)*k+nx*d, y+(a[1]-y+u*dy/BAYS)*k+ny*d, z)

    def pane(group, mat, u, v, lo, hi, d=0):
        face(group, mat, point(u,lo,d), point(v,lo,d), point(v,hi,d), point(u,hi,d))

    # One tall lobby and 53 upper floor divisions. Each sill and its
    # spandrel are part of the skin, leaving no coincident duplicate sheets.
    levels = [GROUND, *(10.2+(TOP-10.2)*j/53 for j in range(54))]
    for i in range(BAYS*2):
        u, v = i/2, (i+1)/2
        for j, (lo,hi) in enumerate(zip(levels, levels[1:])):
            material = ('glass' if i%2==0 else 'glazing') if j else 'door'
            pane(ELEVATION, material, u,v,lo,hi-.89)
            pane(SPANDREL, 'spandrel', u,v,hi-.89,hi-.135)
            pane(SILLS, 'sill', u,v,hi-.135,hi)
            for start in (u, u+.25):
                pane(MULLIONS, 'joint', start,start+.013,lo,hi,.055)

    # The paired blades alternate between a bay boundary and its centre.
    # Fit the folds to each storey so the blades do not disappear in the
    # concave section. A recessed return connects both edges to the glazing.
    turns = [GROUND, 65.6, 131.1, 196.2, CROWN]
    for bay in range(BAYS):
        for side in (-1, 1):
            for j, (lo, hi) in enumerate(zip(turns, turns[1:])):
                def section(z):
                    t = (z-lo)/(hi-lo)
                    if j%2:
                        t = 1-t
                    w = .063
                    u = bay+.5+side*(.5-w-.003-t*(.5-2*w-.006))
                    return [point(u-w,z,-.025), point(u-w,z,.26), point(u,z,.445),
                            point(u+w,z,.26), point(u+w,z,-.025)]
                at_door = entrance and 2 <= bay < 6 and j==0
                knots = [lo, *([4.37] if at_door else []), *(z for z in levels if lo < z < hi), hi]
                p = section(lo)
                if j==0:
                    face(RIBS, 'reveal', *p)
                for z in knots[1:]:
                    q = section(z)
                    for k, mat in enumerate(('reveal','white','silver','reveal')):
                        if at_door and z<=4.37:
                            mat = 'reveal' if k in (1,2) else 'joint'
                        face(RIBS, mat, p[k],p[k+1],q[k+1],q[k])
                    p = q
                if j==3:
                    face(RIBS, 'white', *reversed(p))

    # The top photograph shows a fine dark undulating rim. Retain the
    # rooftop machines and floor of the previous edition underneath it.
    for j in range(BAYS*2):
        u, v = j/2, (j+1)/2
        h, k = (260.95,260.0) if j%2==0 else (260.0,260.95)
        p, q = point(u,TOP), point(v,TOP)
        face(ROOF,'joint',p,q,point(v,k),point(u,h))
        face(ROOF,'silver',point(u,h),point(v,k),point(v,k,-.16),point(u,h,-.16))
        face(ROOF,'deck',p,q,(x,y,258.35))

    # Entrance location on the open plaza elevation is inferred. The
    # zigzag eaves, panel ribs and the frames are visible in image 110211.
    if entrance:
        for bay in range(2,6):
            # Arced head and thin vertical framing around each door.
            def door(t, z):
                return point(bay+.5+.277*math.sin(t),z,.13+1.45*math.cos(t))
            for j in range(12):
                p, q = math.pi*(j/12-.5), math.pi*((j+1)/12-.5)
                for lo,hi,mat in [(GROUND,.32,'joint'), (.32,3.12,'entry'), (3.12,3.26,'silver')]:
                    start = p+.047 if j%3==0 and mat=='entry' else p
                    if start!=p:
                        face(MULLIONS,'joint',door(p,lo),door(start,lo),door(start,hi),door(p,hi))
                    face(MULLIONS,mat,door(start,lo),door(q,lo),door(q,hi),door(start,hi))
                face(MULLIONS,'reveal',door(p,3.26),door(q,3.26),point(bay+.5,3.26,.1))
            for j in (0,1):
                u, v = bay+j*.5, bay+(j+1)*.5
                h, k = (4.37,5.31) if j==0 else (5.31,4.37)
                def roof(t, z, depth, rise=0):
                    return point(t, 4.37+(z-4.37)*depth/2.32+rise, depth)
                for edge in (0,.58,1.16,1.74):
                    q = edge+.58
                    face(MULLIONS, 'canopy', roof(u,h,edge),roof(v,k,edge),
                         roof(v,k,q-.069),roof(u,h,q-.069))
                    face(MULLIONS, 'joint', roof(u,h,q-.069),roof(v,k,q-.069),
                         roof(v,k,q),roof(u,h,q))
                face(MULLIONS,'silver',roof(u,h,2.32),roof(v,k,2.32),
                     roof(v,k,2.32,.22),roof(u,h,2.32,.22))
                face(MULLIONS,'reveal',roof(u,h,0,.22),roof(v,k,0,.22),
                     roof(v,k,2.32,.22),roof(u,h,2.32,.22))
                if u==2 or v==6:
                    t = u if u==2 else v
                    face(MULLIONS,'silver',roof(t,4.37,0),roof(t,4.37,2.32),
                         roof(t,4.37,2.32,.22),roof(t,4.37,0,.22))


def apply(doc, blob):
    """Replace only the six B2922 meshes. The caller compacts the GLB."""
    if not isinstance(blob, bytearray):
        raise TypeError('Pass a mutable GLB buffer as bytearray')
    e = doc['extras']
    assert e['revisionProjects'][CODE]+'/' == GROUP
    ring, = e['footprints'][CODE]
    r, = [r for r in e['cityIndex'] if r[0]==CODE]
    assert len(ring)==4 and r[3:6]==[-584.7,247.2,262]
    scene = Scene()
    materials(scene)
    for a, b in zip(ring,ring[1:]+ring[:1]):
        build_side(scene, r[3:5], a, b, b[1]-a[1]>40)
    target = {m['name']:m for m in doc['meshes'] if m['name'].startswith(GROUP)}
    assert set(target)=={GROUP+g for g in scene.groups}|{GROUP+'Roof and screens'}
    indices = {}

    def accessor(data, kind, bounds=False):
        xyz = kind=='VEC3'
        blob.extend(bytes(-len(blob)%4))
        pos = len(blob)
        blob.extend(data.tobytes())
        doc['bufferViews'].append(dict(buffer=0,byteOffset=pos,byteLength=len(blob)-pos,
                                       target=34962 if xyz else 34963))
        acc = dict(bufferView=len(doc['bufferViews'])-1, type=kind,
                   componentType={'f':5126,'H':5123,'I':5125}[data.typecode],
                   count=len(data)//(3 if xyz else 1))
        if bounds:
            acc['min'] = [min(data[i::3]) for i in range(3)]
            acc['max'] = [max(data[i::3]) for i in range(3)]
        doc['accessors'].append(acc)
        return len(doc['accessors'])-1

    before, after = 0, 0
    for name, batches in scene.groups.items():
        mesh = target[GROUP+name]
        before += sum(doc['accessors'][p['indices']]['count']//3 for p in mesh['primitives'])
        primitives = []
        for mat, batch in batches.items():
            if mat not in indices:
                indices[mat] = len(doc['materials'])
                doc['materials'].append(scene.materials[mat])
            data = array('H',batch.i) if len(batch.p)//3<=65535 else batch.i
            primitives.append(dict(indices=accessor(data,'SCALAR'), material=indices[mat], mode=4,
                              attributes=dict(POSITION=accessor(batch.p,'VEC3',True),
                                              NORMAL=accessor(batch.n,'VEC3'))))
            after += len(batch.i)//3
        mesh['primitives'] = primitives
    blob.extend(bytes(-len(blob)%4))
    doc['buffers'][0]['byteLength'] = len(blob)
    return dict(code=CODE, name=r[1], sources=SOURCES, beforeTriangles=before, afterTriangles=after,
                description='按实拍将八跨银色折肋改为沿高度四段交替汇合，重做折面玻璃、层间带、冠部折边及入口雨棚。',
                estimate='收腰曲率沿用原型，折点标高、肋宽、玻璃分格与入口位置尺寸估绘。屋顶设备组沿用旧版。')

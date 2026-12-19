"""Replace the overlapping Lenovo curtain walls, retaining selection groups and roofs.

Reference views are the west elevation in LE and the street detail in ENTRY.
The east and north returns and mullion dimensions are interpretations. No photo
is used as a texture. Heights and the two mapped cantilevers stay unchanged.
"""
import math
import numpy as np
from shapely import orient_polygons
from atlas2_audit import ROOT, shape
from build_directory_atlas import read_glb
from one_bay import panel
from scene import Scene

LE = 'https://m.163.com/dy/article/L2TVUFFB05566GM8.html'
ENTRY = 'https://poi-pic-gz.cdn.bcebos.com/pic_9a87486aff3e53bebb608047271b9852.jpeg'
KEYS = ('B2908', 'B2909', 'B2884', 'B2881', 'B2882', 'B2675')
GLASS, JOINT, SPANDREL, FIN, WHITE, SHADE = (
    'Lenovo vision pane', 'Lenovo transom', 'Lenovo fritted pane',
    'Lenovo silver blade', 'Lenovo perimeter trim', 'Lenovo recessed pane')


def facade(s, code, path, plan, row, floors):
    plan = orient_polygons(plan)
    base, head = max(.24, row[6]), row[5]
    roof = head - min(8., max(1.33, (head-base)*.051))
    n = floors or max(1, round((roof-base)/4.52))
    lobby = base if row[6] else base+min((roof-base)*1.52/n, 7.7)
    extension = bool(row[6])
    wall, frame = path+'/Curtain wall', path+'/Outer frame'
    special = path+'/Photo details' if code in ('B2908', 'B2884', 'B2882') else frame
    # Shared floor lines are carried through the returns, including the
    # undersides of the 146 m and 100 m projections. Avoid a second dark
    # centre strip on each mapped wing.
    is_a = code in KEYS[:3]
    step = 146 if is_a else 100
    lower = 30 if is_a else 21
    upper = 11 if is_a else 6
    end = 195.85 if is_a else 132.7-(132.7-.24)*.051
    levels = [*np.linspace(lobby, step, lower+1)[1:],
              *np.linspace(step, end, upper+1)[1:]]
    if extension:
        s.prism(special, SHADE, plan.exterior.coords, base, base+.43)
    else:
        # Keep the same .57 m ground-floor recess as the existing door
        # canopies and soffits. Slim double-height mullions run to the sill.
        p = plan.buffer(-.57, join_style='mitre')
        s.prism(wall, SHADE, p.exterior.coords, base, lobby)
        for a, b in zip(p.exterior.coords, p.exterior.coords[1:]):
            length = math.dist(a, b)
            # The inset polygon is clockwise.
            if not p.exterior.is_ccw:
                a, b = b, a
            count = round(length/2.75)
            for j in range(1, count):
                panel(s, frame, FIN, a, b, base, lobby, .11,
                      j/count-.09/length, j/count+.09/length)
            panel(s, wall, JOINT, a, b, 3.13, 3.21, .065)
        s.prism(wall, SPANDREL, plan.exterior.coords, lobby-.05, lobby)

    nums = 0
    ring = list(plan.exterior.coords)
    assert plan.exterior.is_ccw and len(ring) == 5
    for a, b in zip(ring, ring[1:]):
        length = math.dist(a, b)
        dx, dy = (b[0]-a[0])/length, (b[1]-a[1])/length
        lo, hi = lobby, head
        # Remove grilles on internal partitions. The common faces are
        # determined from the direction of the recorded plan, in ENU axes.
        if code == 'B2908':
            if dy > .8: lo = step
            if dx < -.8: hi = step
        if code == 'B2881':
            if dy > .8: lo = step
            if dx > .8: hi = step
        if ((code == 'B2909' and dx > .8) or (code == 'B2882' and dx < -.8)
                or (code in ('B2884', 'B2675') and dy < -.8)):
            continue

        def strip(material, z, h):
            panel(s, wall, material, a, b, z, h, .09)

        def profile(group, material, left, right, z, h, depth, back=.055):
            xy = [(a[0]+dx*t+dy*d, a[1]+dy*t-dx*d)
                  for t, d in [(left, back), (right, back),
                               (right, depth), (left, depth)]]
            s.prism(group, material, xy, z, h)

        # One skin of non-overlapping panels. The narrow transom and
        # spandrel are cut from the glass surface, never overlaid on it.
        last = lo
        for z in levels:
            if z < last+.63 or z >= hi-.9:
                continue
            strip(GLASS, last, z-.44)
            strip(SPANDREL, z-.44, z-.075)
            strip(JOINT, z-.075, z)
            last = z
        strip(GLASS, last, hi)
        # One set of silver blades, instead of rods and posts with
        # unrelated pitches. Their returns remain visible at street level.
        count = max(1, round(length/1.43))
        for j in range(1, count):
            t = length*j/count
            profile(frame, FIN, t-.136, t+.136, lo, hi, .405)
            nums += 1
        # Wrap both ends around the actual plan corner, closing the 90 mm
        # offset of the outer glass against the inherited parapet.
        for t in (0, length):
            profile(frame, FIN, t-.155, t+.155, lo, hi, .29, -.04)
            nums += 1
        if hi == head:
            profile(special, WHITE, 0, length, head-.67, head, .50)
            panel(s, frame, JOINT, a, b, head-1.04, head-.67, .19)
        if extension:
            profile(special, WHITE, 0, length, base, base+.88, .54)
        if dy < -.8 and code in ('B2908', 'B2881'):
            # The white frame turns towards the overhang, at the north
            # end of 1A and the south end of 1B.
            t = length*(.39 if is_a else .65)
            profile(special, WHITE, t-.69, t+.69, lobby, step+.53, .56)
            u, v = (0, t-.69) if is_a else (t+.69, length)
            profile(special, WHITE, u, v, step-.54, step+.53, .56)
        if dy < -.8 and code in ('B2908', 'B2909'):
            panel(s, special, SHADE, a, b, 188, 192, .15)
    return nums


def apply(doc, blob):
    """Replace mesh contents at their existing paths, with an extensible binary buffer."""
    if not isinstance(blob, bytearray):
        raise TypeError('Pass a bytearray for in-place geometry updates')
    extras = doc['extras']
    rows = {r[0]: r for r in extras['cityIndex']}
    paths = {k: extras['revisionProjects'][k] for k in KEYS}
    scene = Scene()
    for m, c in ((GLASS, '7694a4'), (SPANDREL, '698696'), (JOINT, '536c7c'),
                 (FIN, 'c1cdd1'), (WHITE, 'edefeb'), (SHADE, '4f697a')):
        scene.mat(m, c, .10, .55)
    blades = {k: facade(scene, k, paths[k], shape(extras['footprints'][k]),
                        rows[k], {'B2908': 42, 'B2881': 28}.get(k)) for k in KEYS}
    tile = ROOT/'dist/lenovo_fix/lenovo.glb'
    scene.save(tile)
    part, data = read_glb(tile)
    meshes = {m['name']: m for m in doc['meshes']}
    assert all(m['name'] in meshes for m in part['meshes'])
    # Preserve all original nodes and mesh indices. Only primitive payloads
    # on the selected meshes change. The atlas assembler compacts unused data.
    blob.extend(bytes(-len(blob) % 4))
    start = len(blob)
    blob.extend(data)
    doc['buffers'][0]['byteLength'] = len(blob)
    for v in part['bufferViews']:
        v['byteOffset'] = v.get('byteOffset', 0)+start
    for a in part['accessors']:
        a['bufferView'] += len(doc['bufferViews'])
    triangles = {}
    for m in part['meshes']:
        triangles[m['name']] = sum(part['accessors'][p['indices']]['count']//3
                                    for p in m['primitives'])
        for p in m['primitives']:
            p['material'] += len(doc['materials'])
            p['indices'] += len(doc['accessors'])
            for key in p['attributes']:
                p['attributes'][key] += len(doc['accessors'])
        meshes[m['name']]['primitives'] = m['primitives']
    for name in ('bufferViews', 'accessors', 'materials'):
        doc[name].extend(part[name])
    return {'sources': [LE, ENTRY], 'blades': blades, 'triangles': triangles,
            'limits': '西立面与入口有照片。背面、侧翼、竖梃间距和材料颜色为估绘。'}

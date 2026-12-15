"""Ground-level massing in the Shenzhen Wave design, not construction drawings."""
import csv
import io
from math import cos, sin, tau, pi
from atlas2_audit import meshes
from atlas2_sites import slab, rim
from bay_blocks import oval, rect
from zte_precinct import WAVE

SOURCE = 'https://buro-os.com/projects/shenzhen-wave'
LEGACY = {WAVE + '/' + k for k in ('Raised cores', 'Inclined support')}
DETAIL = ('按深圳潮方案与航片估绘错动层片、穹顶格网和圆形屋面。架空层西侧为网格漏斗，'
          '东侧为金属支撑和弧形坡面。柱数、断面、背面落位与坡度为示意，竣工细节待核。')


def build(s, plan):
    cx, cy = plan.centroid.coords[0]
    for name, colour, steel in [('alloy', 'ced9df', .23), ('glint', 'f7f4e7', .11),
                                ('return', '96aebb', .18), ('shell', 'e5e1d5', .06),
                                ('paving', 'd1cec2', .02), ('inlay', 'b0bbc0', .09)]:
        s.mat('Bay2 wave_' + name, colour, steel, .32 if steel > .1 else .67)

    # The circulation cores in the office plan do not describe exposed blocks
    # underneath the slab. Reference the oblique render as well as the section.
    g = WAVE + '/Plaza floor'
    floor = rect(cx, cy, 135, 53).buffer(2.3)
    assert plan.covers(floor)
    slab(s, g, 'wave_paving', floor, .09, .404)
    for x, y, a, b in [(-34, -7, 8.24, 5.1), (-5, -15, 11.2, 7.7), (-5, -15, 9.8, 6.5)]:
        rim(s, g, oval(cx+x, cy+y, a, b), .405, 'wave_inlay', .32, .025)

    # x,y at pavement, displacement at soffit, radius. Right hand pair
    # meets the rise above the stage. The depth and spacing are estimates.
    columns = [(18, 7, -2.8, 1.35, 1.23), (21, -8, 0, 0, 1.62),
               (34, 8, 3.2, 1.6, 1.53), (39, -7.5, 1.65, -1.65, 1.93)]
    for i, (x, y, dx, dy, radius) in enumerate(columns):
        g = WAVE + '/Plaza support ' + str(i+1)
        def frame(z, width, j):
            a = tau*j/32
            u = (z-.35)/14.8
            return (cx+x+dx*u+width*cos(a), cy+y+dy*u+width*sin(a), z)
        levels = [(.35, .98), (.53, 1), (7, .973), (14.76, 1.02), (15.11, 1.066)]
        for j in range(32):
            shine = (j+i*4) % 16
            metal = 'return' if shine in (0, 1, 2) else 'glint' if shine in (4, 5, 11) else 'alloy'
            for (z0, r0), (z1, r1) in zip(levels, levels[1:]):
                q = [frame(z0, r0*radius, j), frame(z0, r0*radius, j+1),
                     frame(z1, r1*radius, j+1), frame(z1, r1*radius, j)]
                s.mesh(g, 'Bay2 wave_'+metal, q, [(0,1,2,3)])

    # Smoothly tapered stage roof. Its two long edges merge into the plaza.
    g = WAVE + '/Curved stage canopy'
    def rise(j, k):
        t = j/36
        v = k/30*2-1
        x = 28 + 32*t + 4*v*v
        y = 1 + (14.7+2.1*t)*v
        h = 5.8*((1+cos(pi*t))*.5)**2*((1+cos(pi*v))*.5)
        return (cx+x, cy+y, .37+h)
    for j in range(36):
        for k in range(30):
            q = [rise(j,k), rise(j+1,k), rise(j+1,k+1), rise(j,k+1)]
            s.mesh(g, 'Bay2 wave_shell', q, [(0,1,2),(0,2,3)])
    for k in range(30):
        a, b = rise(0,k), rise(0,k+1)
        def foot(p):
            return p[0]+3.7, p[1], .36
        s.mesh(g, 'Bay2 wave_return', [a,b,foot(b),foot(a)], [(0,1,2,3)])
        s.rod(g, 'Bay2 wave_glint', a, b, .09, 7)
    return dict(code='H0101', source=SOURCE, supports=len(columns), evidence=DETAIL)


def update(doc, original, target):
    e = doc['extras']
    assert SOURCE in e['revisionSources']['H0101']
    e['metrics']['H0101'][-1] = DETAIL
    table = list(csv.reader(io.StringIO(original.decode('utf-8-sig'))))
    row, = (r for r in table if r[0]=='H0101')
    row[-1] = DETAIL
    assert row[7:] == e['metrics']['H0101'][3:]
    with target.open('w', encoding='utf-8-sig', newline='') as handle:
        csv.writer(handle).writerows(table)


def verify(model, plan, old):
    extents = {}
    for path, xyz, faces in meshes(*model):
        if not path.startswith(WAVE+'/'):
            continue
        lo, hi = extents.get(path, (100, -100))
        extents[path] = (min(lo, float(xyz[:,1].min())), max(hi, float(xyz[:,1].max())))
        if path.startswith(WAVE+'/Plaza') or path.endswith('/Curved stage canopy'):
            left, bottom, right, top = plan.bounds
            assert left < xyz[:,0].min() and xyz[:,0].max() < right
            assert bottom < -xyz[:,2].max() and -xyz[:,2].min() < top
    assert abs(max(v[1] for v in extents.values()) - 59.9) < .05
    assert WAVE+'/Woven lobby' in extents
    if old:
        assert LEGACY <= extents.keys()
        return
    assert not LEGACY.intersection(extents)
    contacts = [v for k,v in extents.items() if k.startswith(WAVE+'/Plaza support ')]
    assert len(contacts)==4 and all(lo<.404 and 15.035<hi<15.73 for lo, hi in contacts)
    print('H0101: legacy groups absent, 4 supports from plaza to soffit, top 59.9 m')

"""China Resources Tower, KPF photos 77074, 77079, 77080, 77082 and elevation 76210.

All lower node elevations and canopy projections are estimates in metres.
The interface at 42 m is the original tower profile, including its steel sections.
"""
from math import pi, atan2, cos, sin
from scene import cross, delta, unit

PITCH = pi/28
CROSS, FORK = 19.9, 36.6
FLOOR = .99


def build_base(s, path, outer, point, width):
    def mat(name, col, metal=.11, rough=.42):
        return s.mat("CRT / "+name, col, metal, rough)

    low = mat("Portal glass", "678493")
    shadow = mat("Facet return", "506d7b")
    panel = mat("Light reveal", "7796a4")
    bar = mat("Dark pane bead", "344b54")
    steel = mat("Rolled stainless", "dce0dd", .26, .33)
    upper_steel = mat("Upper jacket", "d9dedd", .335, .33)
    transition = mat("Joint jacket", "d7dcdc", .42, .31)
    cheek = mat("Deep metal reveal", "9daeb3", .27)
    trim = mat("Entry metal", "dddcd0", .16, .4)
    stone = mat("Foot stone", "c8c8bf", .04, .78)
    curb = mat("Base reveal", "999e99", .08, .63)
    roof = mat("Entry glass", "a7c3c9", .14, .29)
    door = mat("Door glass", "324d58", .12, .28)
    glass_path = path + "Inset lobby glazing"
    piers = path + "28 base piers and forked portals"
    shoe = path + "Individual pier shoes"
    metal = path + "Pier metal shoulders"
    canopy = path + "Folded entry awning"
    truss = path + "Canopy trusses"
    doors = path + "Lobby doors and transoms"

    def pt(u, z, r):
        return point(u*PITCH, z, r)

    def face(g, m, *points):
        s.mesh(g, m, points, [tuple(range(len(points)))])

    def beam(g, m, p, q, w, h):
        # Closed rectangular beams, including the underside visible at the door.
        axis = unit(delta(q, p))
        side = unit(cross(axis, (0, 0, 1) if abs(axis[2]) < .98 else (1, 0, 0)))
        up = cross(axis, side)
        verts = [tuple(o[j]+x*w*side[j]+y*h*up[j] for j in range(3))
                 for o in (p, q) for x,y in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
        sides = [(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)]
        s.mesh(g, m, verts, sides+[(3,2,1,0),(4,5,6,7)])

    # Keep the two approximate entry directions. Each roof spans piers,
    # so ridges align with doors instead of ending halfway through a bay.
    entries = {i for i in range(28) if any(
        abs(atan2(sin((2*i+1)*PITCH-a), cos((2*i+1)*PITCH-a))) < .36
        for a in (-.39*pi, .60*pi))}
    feet = {v % 28 for i in entries for v in (i, i+1)}
    for r,z,h,m in [(35.95,.085,.64,stone), (35.64,.64,.82,curb), (35.33,.82,FLOOR,stone)]:
        s.prism(path+"Lobby thresholds", m, [pt(i/2,0,r)[:2] for i in range(112)], z,h)

    # The creases of the glass alternate: in front of the foot, behind the
    # crossing, then back to the 112-facet template of the office facade.
    def skin(u, z, offset=0):
        k = .5*(1+cos(pi*u))
        entry = int(round((u-1)/2))%28 in entries
        recess = 1.22 + (1-k)*(2.95 if entry else 1.55)
        throat = 1.18 + 1.32*k
        if z <= CROSS:
            depth = recess + (throat-recess)*(z-FLOOR)/(CROSS-FLOOR)
        elif z < FORK:
            depth = throat + (.83-throat)*(z-CROSS)/(FORK-CROSS)
        else:
            depth = .83
        return pt(u, z, outer(z)-depth+offset)

    bands = [FLOOR,4.34,7.45,10.55,13.65,16.75,18.42,CROSS,23.25,
             26.6,29.95,31.67,33.3,34.95,FORK,38.95,42]
    for j in range(112):
        a,b = j/2,(j+1)/2
        for z,h in zip(bands,bands[1:]):
            m = low if j%4 in (0,3) else shadow
            if z>=CROSS: m = "CRT / Office glass" if z>=FORK else low
            if z==18.42: m = panel
            face(glass_path,m,skin(a,z),skin(b,z),skin(b,h),skin(a,h))
            face(glass_path,bar,skin(a,z,.034),skin(b,z,.034),
                 skin(b,z+.088,.034),skin(a,z+.088,.034))
            bead = "CRT / Window joint" if z>=FORK else bar
            face(glass_path,bead,skin(a-.012,z,.042),skin(a+.012,z,.042),
                 skin(a+.012,h,.042),skin(a-.012,h,.042))
        for z in (31.86,32.25,32.64,33.03,34.13,34.52,34.91):
            face(path+"Low ventilation blades",bar,skin(a,z,.09),skin(b,z,.09),
                 skin(b,z+.19,.14),skin(a,z+.19,.14))

    # Rounded front and two deep folded returns. Upper joints use the same
    # seven vertices as landmarks.tower. Recess the vertical behind the X.
    def rib(stations, material=steel):
        last = None
        for u,z,w,dr in stations:
            r = outer(z)+dr
            section = [pt(u+q*w/r/PITCH,z,r-(1-v)*.86) for q,v in
                       [(-1,0),(-.94,.48),(-.58,.91),(0,1),(.58,.91),(.94,.48),(1,0)]]
            section += [pt(u+q*w/r/PITCH,z,r-1.39) for q in (.81,-.81)]
            if last:
                for k in range(9):
                    t = (k+1)%9
                    finish = material
                    if material==steel and z>=30:
                        finish = transition if z>=35 else upper_steel
                    face(piers,finish if k<6 else cheek,last[k],last[t],section[t],section[k])
            last = section

    for i in range(28):
        a = 2*i
        podium = [pt(a+d,0,r)[:2] for d,r in [(-.212,33.06),(.212,33.06),(.212,34.94),(-.212,34.94)]]
        s.prism(shoe,curb,podium,FLOOR,1.16)
        s.prism(shoe,stone,podium,1.16,1.36)
        for sign in (-1,1):
            # Start with one wide shoe, narrow into two distinct jacketed legs.
            rib([(a+sign*f,z,w,0) for f,z,w in
                 [(.07,1.36,.48),(.17,3.9,.555),(.38,8,.49),
                  (.62,12.6,.47),(.88,17.5,.47),(1,CROSS,.48)]])
            rib([(a+sign*f,z,w,0) for f,z,w in
                 [(1,CROSS,.48),(.69,25.1,.475),(.31,31.43,.49),
                  (.11,34.8,.47),(0,FORK,width(FORK))]])
        rib([(a+1,CROSS,.37,-.54),(a+1,26.6,.42,-.44),
             (a+1,33.3,.48,-.26),(a+1,FORK,width(FORK),0)])
        for u in (a,a+1):
            rib([(u,FORK,width(FORK),0),(u,42,width(42),0)], "CRT / Silver folded steel")
        if i in feet:
            # Closed V infill visible behind the canopy brackets in 77080.
            for side in (-1,1):
                face(metal,trim,pt(a,1.36,34.57),pt(a+side*.12,1.36,34.48),
                     pt(a+side*.39,7.85,34.64),pt(a,7.85,34.75))
                beam(metal,trim,pt(a,3.31,34.7),pt(a+side*.16,6.17,35.39),.14,.15)
            beam(metal,trim,pt(a,3.31,34.7),pt(a,6.17,35.39),.25,.21)
            beam(truss,trim,pt(a,6.17,35.39),pt(a,8,38.78),.23,.27)
            beam(truss,trim,pt(a,7.56,34.99),pt(a,8,38.78),.19,.28)

    for i in sorted(entries):
        a = 2*i+1
        # Door alignment follows the recessed glass, with no second wall in
        # front of the door or freestanding posts hidden inside the facade.
        for side in (-1,1):
            u = a+side
            root = pt(u,6.17,35.39)
            edge,tip = pt(u,8,38.78),pt(a,9.18,39.32)
            back,peak = pt(u,7.56,34.99),pt(a,8.51,34.99)
            face(path+"Entrance glass awnings",roof,back,edge,tip,peak)
            beam(canopy,trim,edge,tip,.25,.36)
            beam(canopy,trim,back,peak,.22,.28)
            beam(truss,trim,root,tip,.18,.23)
            beam(truss,trim,root,pt(a,7.18,35.39),.16,.22)
            for frac in (.33,.67):
                def between(p,q):
                    return tuple(v+frac*(w-v) for v,w in zip(p,q))
                beam(canopy,trim,between(back,peak),between(edge,tip),.088,.12)
        beam(canopy,trim,peak,tip,.2,.24)
        beam(truss,trim,pt(a,7.18,35.39),tip,.16,.22)
        # A planar vestibule fits inside the two folded cheeks. The vertical
        # edges close back to the actual per-band corners of the curtain wall.
        def vestibule(x,z,d=0):
            return pt(a+atan2(x,32.68+d)/PITCH, z, ((32.68+d)**2+x*x)**.5)
        for side in (-1,1):
            x = 1.84*side
            u = a+.5*side
            face(doors,cheek,vestibule(x,FLOOR),skin(u,FLOOR),skin(u,4.34),vestibule(x,4.34))
        face(doors,cheek,vestibule(-1.84,4.34),vestibule(1.84,4.34),
             skin(a+.5,4.34),skin(a-.5,4.34))
        face(path+"Inset entrance doors",door,vestibule(-1.84,FLOOR),vestibule(1.84,FLOOR),
             vestibule(1.84,4.34),vestibule(-1.84,4.34))
        for z in (1.13,3.56,4.34):
            beam(doors,trim,vestibule(-1.84,z,.06),vestibule(1.84,z,.06),.12,.13)
        for k in range(-2,3):
            x = .92*k
            beam(doors,trim,vestibule(x,FLOOR,.06),vestibule(x,4.34,.06),.105,.12)
        for x in (-.15,.15):
            beam(doors,trim,vestibule(x,1.95,.11),vestibule(x,2.87,.11),.054,.052)

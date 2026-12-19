"""B2676. A8 Music Building, after CVU 3531, 3261 and the Esri aerial.

In plan the end walls are offset. Coordinates below are fractions in that
quadrilateral, keeping the east edge clear of the separate podium B2179.
"""


SOURCES = [
    'https://www.skyscrapercenter.com/building/a8-music-building/29355',
    'https://images.skyscrapercenter.com/thumbs/3531_500x650.jpg',
    'https://images.skyscrapercenter.com/thumbs/3261_500x650.jpg',
    'https://www.arcgis.com/home/webmap/viewer.html?center=113.933780,22.525312&level=20&basemap=satellite',
]


def build(s, e):
    key = 'B2676'
    path = e['revisionProjects'][key]+'/'
    entry, = [r for r in e['cityIndex'] if r[0] == key]
    ring, = e['footprints'][key]
    nw, sw, se, ne = ring
    assert sw[1] < nw[1] and se[0] > sw[0] and entry[5] == 110
    pane, reveal, glint, edge, seam, steel, fins, coping, deck, tray, module = [
        s.mat('A8 / '+label, color, metal, rough)
        for label, color, metal, rough in [
            ('Office glass', '506f83', .19, .38),
            ('Deep return', '344f62', .14, .37),
            ('Oblique pane', '648799', .17, .32),
            ('Folded face', '95b2bf', .20, .32),
            ('Glazing bead', '304554', .07, .51),
            ('Jamb', '8c9ea5', .25, .44),
            ('Blade', 'dce0da', .18, .39),
            ('Roof edge', 'bbc1c1', .10, .59),
            ('Maintenance deck', '8e9490', .07, .72),
            ('Module rails', '6e7a7f', .15, .58),
            ('Roof module', '425564', .13, .51),
        ]]
    front = path+'Folded end walls'
    sides = path+'Flank curtain walls'
    lobby = path+'Recessed lobby'
    roof = path+'Roof'
    screen = path+'Rooftop screens'
    ribs = path+'Silver fins'

    def at(u,v,z):
        return tuple((1-v)*((1-u)*sw[k]+u*se[k])+v*((1-u)*nw[k]+u*ne[k])
                     for k in (0,1))+(z,)

    def prism(group, material, corners, z, h):
        s.prism(group, material, [at(u,v,0)[:2] for u,v in corners], z, h)

    def box(group, material, u,v,U,V,z,h):
        prism(group, material, [(u,v),(U,v),(U,V),(u,V)], z, h)

    def wall(group, material, a,b,c,d):
        s.mesh(group, material, (a,b,c,d), [(0,1,2,3)])

    # The silhouette in 3531 has three deep notches above the upper
    # diamonds. The alternating facets are the envelope itself. Each
    # section is shared by the rows on both sides of the fold.
    def section(z, north):
        phase = [(5.8,.24),(23,.01),(47,.98),(69,.01),(83,.54),(104,1),(110,1)]
        for (a,q),(b,r) in zip(phase,phase[1:]):
            if z <= b:
                value = q+(r-q)*(z-a)/(b-a)
                break
        else:
            raise ValueError(z)
        uv = [(.012,.006)]
        for i in range(7):
            u = .086+.138*i
            t = value if i%2 else 1-value
            w = (.096 if i%2 else .063)*t+.0015
            d = (.072 if i%2 else .051)*t+.001
            uv.extend(((u-w,.006),(u-.13*w,.006+d),(u+w,.006)))
        uv.append((.988,.006))
        return [(1-u,1-v) for u,v in uv] if north else uv

    def outline(z):
        return section(z,False)+section(z,True)

    floors = [5.8+(104-5.8)*i/24 for i in range(25)]+[107,110]
    levels = sorted(set(floors+[23,47,69,83]))
    for north in (False,True):
        def course(z):
            return [at(u,v,z) for u,v in section(z,north)]
        for a,b in zip(levels, levels[1:]):
            bands = [(a,b,False)]
            if a != 5.8 and a not in (23,47,69,83):
                bands = [(a,a+.067,True),(a+.067,b,False)]
            for lo,hi,joint in bands:
                bot, top = course(lo), course(hi)
                for k in range(len(bot)-1):
                    mat = (edge,reveal,glint)[k%3]
                    wall(front,seam if joint else mat,bot[k],bot[k+1],top[k+1],top[k])

    # A8's long walls have slender silver blades with a stepped profile
    # at each slab. The east wall rises out of the existing low block.
    for west in (False,True):
        def side(v,z,d=0):
            return at(.012-d if west else .988+d,1-v if west else v,z)
        def strip(m,z,h):
            wall(sides,m,side(.006,z),side(.994,z),side(.994,h),side(.006,h))
        for a,b in zip(floors,floors[1:]):
            strip(seam,a,a+.085)
            strip(glint,a+.085,a+.61)
            strip(pane,a+.61,b)
        count = 26
        for i in range(count+1):
            v = .009+.982*i/count
            u,U = (.001,.0125) if west else (.9875,.999)
            v = 1-v if west else v
            z = 5.8 if west else 15.05
            tint = steel if i in (12,13) else fins
            box(ribs,tint,u,v-.0025,U,v+.0025,z,110)
            for h in floors[1:]:
                if h < z+.43:
                    continue
                # Two flared returns on each blade at the slab edge.
                face = u if west else U
                for sign in (-1,1):
                    p, q = v+sign*.0025, v+sign*.004
                    wall(ribs,tint,at(face,p,h-.52),at(face,q,h-.36),
                         at(face,q,h-.06),at(face,p,h-.06))

    # Slightly recessed and darker at street level. Keep the lobby within
    # the original plan. The photographic views do not fix the door count.
    box(lobby,reveal,.031,.033,.969,.967,.13,5.7)
    prism(lobby,seam,outline(5.8),5.7,5.8)
    for north in (False,True):
        v = .967 if north else .033
        for j in range(17):
            u = .033+.934*j/16
            box(lobby,steel,u-.0018,v-.003,u+.0018,v+.003,.16,5.7)
        box(lobby,steel,.033,v-.003,.967,v+.003,3.67,3.77)
    for j in range(18):
        v = .034+.932*j/17
        box(lobby,steel,.028,v-.002,.033,v+.002,.16,5.7)

    # In the oblique aerial the visible roof fields stop at the plant
    # enclosure and a narrow access path reaches it from the west side.
    # Fold crests and troughs turn back into the parapet at the same pitch.
    rim = outline(110)
    prism(roof,deck,outline(107),106.95,107.06)
    for a,b in zip(rim,rim[1:]+rim[:1]):
        def inward(p):
            return (.5+(p[0]-.5)*.982,.5+(p[1]-.5)*.982)
        A,B = inward(a),inward(b)
        wall(roof,coping,at(*a,110),at(*b,110),at(*B,110),at(*A,110))
        wall(roof,tray,at(*A,110),at(*B,110),at(*B,107.06),at(*A,107.06))

    def bank(u,v,U,V,n,m):
        box(roof,tray,u,v,U,V,107.06,107.29)
        for i in range(n):
            for j in range(m):
                x = u+(U-u)*i/n
                y = v+(V-v)*j/m
                dx,dy = (U-u)/n,(V-v)/m
                wall(roof,module,at(x+.001,y+.001,107.295),at(x+dx-.001,y+.001,107.295),
                     at(x+dx-.001,y+dy-.001,107.38),at(x+.001,y+dy-.001,107.38))
    bank(.058,.106,.942,.328,19,5)
    bank(.058,.650,.942,.894,19,6)
    bank(.777,.348,.942,.634,4,7)
    bank(.058,.348,.188,.471,3,3)
    bank(.058,.519,.188,.634,3,3)
    for u,v,U,V in [(.219,.353,.745,.363),(.219,.620,.745,.630),
                    (.219,.363,.228,.620),(.736,.363,.745,.620)]:
        box(screen,coping,u,v,U,V,107.06,108.44)
    for u,v,U,V,h in [(.253,.393,.435,.563,109.42),(.448,.460,.691,.586,109.73),
                      (.560,.396,.690,.453,108.31)]:
        box(screen,tray,u,v,U,V,107.06,h-.12)
        box(screen,coping,u,v,U,V,h-.12,h)
    return dict(code=key, name=entry[1], sources=SOURCES,
                roof='航片可辨分区的深色模组与偏置机电区，设备尺寸和用途未核实。',
                description='南北端墙按实拍分成通高菱形折面及顶部三道凹口，长边采用银灰色密排竖肋。',
                estimate='保留 110 米标高和原址，背面、首层、折面进深和天面分区尺度估绘。照片日期未核。',
                levels=25, height=entry[5])

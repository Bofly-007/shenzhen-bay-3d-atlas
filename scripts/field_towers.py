"""Three facade studies for the roads edition. Coordinates are east, north, height in metres.

Use the project and photographic references in build_field_review.py. Panel pitches, rear
faces, sections and equipment depths are interpretations, not measured construction data.
"""
import math
from copy import deepcopy
import numpy as np
from scene import Scene
from replace_mapped_parts import _array


def tint(doc, mesh, before, label, rgb, metal=None, rough=None):
    """Isolate an actual mesh slot; never recolour a material shared with other buildings."""
    node, = [m for m in doc['meshes'] if m['name'] == mesh]
    slots = [p for p in node['primitives'] if doc['materials'][p['material']]['name'] in before]
    assert len(slots) == len(before), (mesh, before)
    material = deepcopy(doc['materials'][slots[0]['material']])
    pbr = material['pbrMetallicRoughness']
    assert 'baseColorTexture' not in pbr
    palette = Scene()
    palette.mat(label, rgb, pbr['metallicFactor'] if metal is None else metal,
                pbr['roughnessFactor'] if rough is None else rough)
    material.update(palette.materials[label])
    slot = len(doc['materials'])
    doc['materials'].append(material)
    for primitive in slots:
        primitive['material'] = slot


def silver_roofs(doc,blob):
    """Lift only the horizontal panels under the two CITIC crown lattices."""
    for key,height in [('B3018',304.14),('B2748',179.84)]:
        path=doc['extras']['hqAtlasProjects'][key]+'/Silver crown'
        node,=[m for m in doc['meshes'] if m['name']==path]
        p,=[p for p in node['primitives'] if doc['materials'][p['material']]['name']=='Bay2 bkDeep']
        idx=p['indices'];acc=doc['accessors'][idx]
        ix=_array(doc,blob,idx).reshape(-1,3)
        h=_array(doc,blob,p['attributes']['POSITION'])[ix,1]
        top=np.isclose(h,height,atol=.003).all(1)
        count=int(top.sum())
        assert count==26 and top[:count].all()
        # Split the index range without reordering or re-creating any faces.
        if count!=len(ix):
            assert acc['componentType']==5123 and not {'min','max'}.intersection(acc)
            side=deepcopy(p)
            side['indices']=len(doc['accessors'])
            doc['accessors'].append(dict(acc,byteOffset=acc.get('byteOffset',0)+count*6,
                                         count=acc['count']-count*3))
            acc['count']=count*3
            node['primitives'].insert(node['primitives'].index(p)+1,side)
        colors=Scene()
        label=colors.mat(key+' / inset roof','85959a',.11,.59)
        p['material']=len(doc['materials'])
        doc['materials'].append(colors.materials[label])


def local_finishes(doc,blob):
    silver_roofs(doc,blob)
    groups = doc['extras']['revisionProjects']
    # Do NOT change Deep return in the lobby or Oblique pane on the long sides.
    tint(doc, groups['B2676']+'/Folded end walls',
         {'A8 / Folded face', 'A8 / Deep return', 'A8 / Oblique pane'},
         'A8 / Folded wall pane', '779bad', .19, .32)
    for key, face, mat, color in [
        ('B2804','Aerial details','Bay2 phgrey','bcbab2'),
        ('B2813','Roof','Bay2 wwroof','b7ad9d'),
        ('B2813','Roof','Bay2 wwtile','c1b8a8'),
    ]:
        tint(doc, groups[key]+'/'+face, {mat}, key+' / '+mat+' deck', color)
    for key in ('B2881','B2908','B2882','B2884','B2909','B2675','B2223','B2796','B2848'):
        tint(doc, groups[key]+'/Roof and screens', {'pave'}, key+' / roof paving',
             'c1bfb6' if key in ('B2881','B2908','B2882','B2884','B2909','B2675') else 'a8aaa4')
    # The long rib arrays remain dark; only the exposed decks and perimeter change.
    for key, color in [('B1946','849097'),('B2030','929897'),('B2039','9b9e9a'),
                       ('B2680','b2b0a9'),('B2872','a6aba8'),('B2873','a6aba8'),('B2266','bdbab1')]:
        tint(doc, groups[key], {'Bay2 fcroof' if key == 'B2266' else 'Bay2 fcdarktile'},
             key+' / roof field', color)


def lenovo_pad(s,groups):
    """Inner landing ring and short radial paint visible on the 1A aerial."""
    from road_axis import surface
    import shapely as sp
    group=groups['B2908']+'/Apron markings'
    color=s.mat('Lenovo / pad paint','f3eac9',.02,.74)
    x,y=-1084.556,-6.585
    centre=sp.Point(x,y)
    ring=centre.buffer(7.82,quad_segs=32).difference(centre.buffer(7.46,quad_segs=32))
    surface(s,group,color,ring,196.148)
    for i in range(8):
        angle=math.radians(-18+i*45)
        def pt(r):return x+math.cos(angle)*r,y+math.sin(angle)*r
        mark=sp.LineString([pt(8.2 if i%2==0 else 9.63),pt(10.71)])
        surface(s,group,color,mark.buffer(.15,cap_style='flat'),196.148)


def huiyun(s, group):
    """SIC tower: the photographic cut-out faces the eastern forecourt, not south.
    The west crown has a glazed truss; it does not repeat the projecting terrace.
    """
    x, y = 1990.9, 867.0
    body = group+'/Unitised facade'
    crown = group+'/Crown'
    roof = group+'/Stepped roof'
    lobby = group+'/East entrance'
    pane = s.mat('Huiyun - ice blue glazing','638fa7',.24,.31)
    dark = s.mat('SIC / recessed pane','2f4e61',.19,.38)
    joint = s.mat('SIC / transom','405b6a',.14,.47)
    rail = s.mat('SIC / aluminium','b4c6cc',.33,.35)
    silver = s.mat('SIC / folded silver','e5e8e6',.28,.34)
    grate = s.mat('SIC / service screen','425765',.11,.64)
    deck = s.mat('SIC / pavers','c6c7c3',.08,.62)
    pool = s.mat('SIC / terrace screen','99c3c3',.21,.32)
    # u horizontal on the face, d positive outwards. Axes are shared by adjacent
    # levels and all trims so no band can disappear into the tapered envelope.
    def half(z):
        return 24.95 - min(1, z/25)*1.23 - 2.07*min(z/327,1)
    def face(g,m,*v):
        s.mesh(g,m,v,[tuple(range(len(v)))])
    def pt(side,u,z,d=0):
        a = half(z)+d
        dx,dy = [(a,u),(-u,a),(-a,-u),(u,-a)][side]
        return (x+dx,y+dy,z)
    def band(g,m,side,u,v,z,h,d):
        face(g,m,pt(side,u,z,d),pt(side,v,z,d),pt(side,v,h,d),pt(side,u,h,d))
    def bay(g,m,side,u,v,z,h,d):
        face(g,m,pt(side,u*(half(z)-1.46),z,d),pt(side,v*(half(z)-1.46),z,d),
             pt(side,v*(half(h)-1.46),h,d),pt(side,u*(half(h)-1.46),h,d))
    levels=[.2,7,14,19,25]+[25+302*i/67 for i in range(1,68)]
    for side in range(4):
        for z,h in zip(levels,levels[1:]):
            bay(body,pane if z>=14 else dark,side,-1,1,z,h,0)
            bay(body,joint,side,-1,1,h-.27,h,.045)
            if z>=14:
                bay(body,rail,side,-.84,.84,h-.16,h+.075,.16)
                bay(body,joint,side,-.73,.73,h-.57,h-.39,.072)
        for u in np.linspace(-1.,1.,27):
            for z,h in ((.2,25),(25,327)):
                bay(body,joint,side,u-.00165,u+.00165,z,h,.033)
        for z in (43,91,141,191,241,291):
            band(body,grate,side,-12.5,12.5,z,z+4.5,.225)
            for j in range(9):
                band(body,rail,side,-12.5,12.5,z+.28+j*.48,z+.35+j*.48,.29)
            for u in range(-12,13,2):
                band(body,joint,side,u-.075,u+.075,z,z+4.5,.33)
        for z,h in ((.2,25),(25,327),(327,359)):
            for sign in (-1,1):
                def corner(u,a,d=0):return pt(side,sign*(half(a)-u),a,d)

                face(body,silver,corner(1.46,z,.095),corner(2.04,z,.095),corner(2.04,h,.095),corner(1.46,h,.095))
            def chamfer(a):
                return pt(side,half(a)-1.46,a), pt((side+1)%4,1.46-half(a),a)
            a,b = chamfer(z); A,B = chamfer(h)
            face(body,dark,a,b,B,A)
            s.rod(body,rail,a,A,.15,5);s.rod(body,rail,b,B,.15,5)
        if side!=0:
            band(crown,pane,side,-20.19,20.19,327,358.62,0)
            for z in [327,331.5,336,340.5,345,349.5,354,358.4]:
                band(crown,rail,side,-20.19,20.19,z,z+.18,.055)
            for u in np.linspace(-20,20,26):
                band(crown,joint,side,u-.043,u+.043,327,358.62,.035)
        band(crown,silver,side,-20.19,20.19,358.54,359,.14)
        if side not in (0,2):continue
        # Tapered portal, 3D returns and cap. No skin in front of the pocket.
        def P(u,z,d=0):return pt(side,u,z,d)
        for sign in (-1,1):
            a,b=sign*7.15,sign*19.15
            if side==0:
                face(crown,pane,P(sign*20.19,327),P(a,327),P(b,358.6),P(sign*20.19,358.6))
                face(crown,joint,P(a,327),P(a,327,-4.8),P(b,358.6,-4.8),P(b,358.6))
                for j in range(1,7):
                    z=327+j*4.5;u=a+(b-a)*(z-327)/31.6
                    band(crown,rail,side,u,sign*20.19,z,z+.125,.06)
            face(crown,silver,P(a,327,.36),P(a+sign*1.26,327,.36),P(b+sign*.95,358.7,.36),P(b,358.7,.36))
            face(crown,rail,P(a,327,.36),P(a,327,-.22),P(b,358.7,-.22),P(b,358.7,.36))
        band(crown,silver,side,-8.4,8.4,326.65,328,.37)
    # East face, inclined soffit and open balcony overlooking the forecourt.
    def p(u,z,d): return pt(0,u,z,d)
    face(crown,dark,p(-7.15,327,-4.8),p(7.15,327,-4.8),p(19.15,358.6,-4.8),p(-19.15,358.6,-4.8))
    face(crown,rail,p(-7.15,327,-4.8),p(-7.15,327,0),p(7.15,327,0),p(7.15,327,-4.8))
    for z in np.arange(329.,340.,.56):
        u=7.12+(z-327)*12/31.6
        band(crown,grate,0,-u,u,z,z+.24,-4.67)
    for a in (-1,1):
        face(crown,rail,p(a*10.85,338,-4.72),p(a*12.6,342,3.3),p(a*12.6,342,-4.72))
        face(crown,silver,p(a*12.6,342,3.3),p(a*12.15,342,3.3),p(a*8,353.8,.12),p(a*8.65,353.8,.12))
        s.rod(crown,rail,p(a*12.52,342,3.25),p(a*12.52,342,-4.63),.13,5)
    face(crown,rail,p(-10.85,338,-4.72),p(10.85,338,-4.72),p(12.6,342,3.3),p(-12.6,342,3.3))
    s.box(crown,silver,x+20.92,y,341.96,8.08,25.2,.43)
    band(crown,pool,0,-11.98,11.98,342.39,343.96,3.21)
    for j in range(-6,7):s.rod(crown,rail,p(j*1.94,342.4,3.26),p(j*1.94,343.96,3.26),.048,5)
    band(crown,rail,0,-12.02,12.02,343.95,344.08,3.27)
    band(crown,pool,0,-8.8,8.8,342.4,347.35,-3.92)
    s.box(crown,silver,x+19.07,y,347.27,3.9,17.6,.44)
    band(crown,rail,0,-16.96,16.96,353.28,353.85,.05)
    band(crown,pane,0,-17.15,17.15,353.85,358.54,-.11)
    for i in range(-10,11):band(crown,joint,0,i*1.68-.045,i*1.68+.045,353.85,358.54,-.03)
    for a in (-1,1):face(crown,pane,p(a*17.15,353.84,-.11),p(a*19.15,358.54,-.11),p(a*17.15,358.54,-.11))
    # Roof references show a raised square apron, not a circular, radial fan.
    corners=[]
    for side in range(4):
        corners.extend([pt(side,u,355.7)[:2] for u in (-20.19,20.19)])
    s.prism(roof,deck,corners,355.45,355.72)
    for j in range(7):s.box(roof,silver if j in (0,6) else deck,x,y,355.72+j*.42,28.8-j*.93,28.8-j*.93,.42)
    s.box(roof,pane,x,y,358.66,10.2,10.2,.04)
    for side in range(4):
        for j in range(-7,8):
            a,b=pt(side,j*2.58,355.72,-2.36),pt(side,j*2.58,358.54,-.12)
            s.rod(roof,rail,a,b,.094,5)
        for a in (-1,1):s.rod(roof,silver,pt(side,a*18.6,356.1,-2.2),pt(side,a*10.5,358.6,-10.5),.31,6)
    # Recessed double-height glazed entrance, with a broad bevelled stone frame.
    band(lobby,pane,0,-12,12,.23,13.2,.21)
    for a in (-1,1):
        face(lobby,silver,pt(0,a*12,.22,.45),pt(0,a*13.35,.22,.45),pt(0,a*12.05,14.2,.45),pt(0,a*11,13.2,.45))
    band(lobby,silver,0,-12.05,12.05,13.2,14.2,.45)
    for u in range(-10,11,2): band(lobby,rail,0,u-.07,u+.07,.25,13.2,.33)
    band(lobby,rail,0,-12,12,5.45,5.74,.37)


def satellite(s,group):
    """West entry with a louvred slot; south elevation with broken ribbon windows."""
    stone=s.mat('Satellite / off-white stone','dedbd0',.03,.69)
    reveal=s.mat('Satellite / recessed slot','354752',.13,.46)
    pane=s.mat('Satellite / window pane','384c56',.22,.33)
    seal=s.mat('Satellite / shadow joint','bcbcb5',.04,.74)
    rib=s.mat('Satellite / louvre edge','a1a7a6',.29,.42)
    white=s.mat('Satellite / aluminium','eeeae2',.2,.39)
    roof=s.mat('Satellite / roof deck','bdb9ad',.05,.71)
    entry=s.mat('Satellite / canopy pane','9fbac1',.24,.29)
    wall=group+'/Curved stone skin'; wind=group+'/Ribbon windows'; atrium=group+'/West screen'; cap=group+'/Atrium skylight'; door=group+'/Canopy'
    # Fit quadratic sections inside the registered wedge. The upper east return
    # narrows; a single bulge in the west facade spans the shuttered atrium.
    def shape(z):
        q=z/90; bulge=math.sin(math.pi*q)
        a=(-1174.5+2*q,1011.25+1.25*q); b=(-1118.6-1.9*q,1012.25+3.9*q-1.9*bulge)
        c=(-1113.35-2.2*q,1039.1-3.05*q); d=(-1164.15+1.85*q,1063.25-1.62*q)
        return [(a,(-1146.,1011.87+6.7*q-3.8*bulge),b),
                (b,(-1114.3-1.4*q,1025.55),c),
                (c,(-1137.6,1049.2+1.8*bulge),d),
                (d,(-1171.82-2.38*bulge+1.68*q,1036.76),a)]
    def pt(f,t,z,offset=0):
        a,b,c=shape(z)[f];u=1-t
        dx=u*(b[0]-a[0])+t*(c[0]-b[0]);dy=u*(b[1]-a[1])+t*(c[1]-b[1]);dr=offset/math.hypot(dx,dy)
        return (u*u*a[0]+2*t*u*b[0]+t*t*c[0]+dy*dr,u*u*a[1]+2*t*u*b[1]+t*t*c[1]-dx*dr,z)
    def strip(g,m,f,a,b,z,h,d,ct=1):
        for i in range(ct):
            l=a+(b-a)*i/ct;r=a+(b-a)*(i+1)/ct
            s.mesh(g,m,[pt(f,l,z,d),pt(f,r,z,d),pt(f,r,h,d),pt(f,l,h,d)],[(0,1,2,3)])
    def course(f,z,h,slots=()):
        # Leave real openings in the stone. Segment the wall and all four
        # jambs on the same curve so there is no skin in front of the glass.
        for l,r in zip(grid,grid[1:]):
            slot=next(((a,b) for a,b in slots if a<.5*(l+r)<b),None)
            if slot is None:
                strip(wall,stone,f,l,r,z,h,0)
                continue
            strip(wind,pane,f,l,r,z,h,-.235)
            for t in (l,r):
                if t not in slot:continue
                s.mesh(wind,reveal,[pt(f,t,z),pt(f,t,h),pt(f,t,h,-.235),pt(f,t,z,-.235)],[(0,1,2,3)])
            for v,m in ((z,seal),(h,reveal)):
                s.mesh(wind,m,[pt(f,l,v),pt(f,r,v),pt(f,r,v,-.235),pt(f,l,v,-.235)],[(0,1,2,3)])
    # The design studio quotes the height of the curved facade (90 m),
    # not a surveyed roof or the finished-floor elevations.
    steps=[.18,5.8]+list(np.linspace(12.,84.6,16))+[89.2]
    def openings(f,i,j):
        if f==3:return [(.066,.29),(.71,.934)]
        count=7 if f!=1 else 4
        slots=[]
        for k in range(count):
            l=.046+.906*(k+.115*((i+k+j)%3))/count
            r=min(.958,l+.906*(.50+.11*((i+2*k+j)%3))/count)
            slots.append((l,r))
        return slots
    for f in range(4):
        # Share the same stations on each course so there are no cracks along
        # a curved sill when the next row has a different window pattern.
        grid=sorted(set(np.linspace(0.,1.,25)) |
                    {t for i in range(3) for j in range(2) for pair in openings(f,i,j) for t in pair})
        for i,(z,h) in enumerate(zip(steps,steps[1:])):
            bands=[]
            if 2<=i<len(steps)-2:
                if f==3:
                    for v in (z+1.65,z+2.14):
                        bands.append((v,v+.29,openings(f,i,0)))
                else:
                    # Irregular staggered black strips set into the stone,
                    # aligned in two courses with solid corner returns.
                    for j in range(2):
                        v=z+1.08+j*1.47
                        bands.append((v,v+.77,openings(f,i,j)))
            last=z
            for lo,hi,slots in bands:
                course(f,last,lo);course(f,lo,hi,slots)
                last=hi
            course(f,last,h)
            # Keep stone joints on solid panels rather than drawing a grid
            # across the open reveals.
            for v in (z,z+(h-z)*.19,z+(h-z)*.48,z+(h-z)*.77):
                if not any(lo-.035<=v<=hi for lo,hi,_ in bands):
                    strip(wall,seal,f,0,1,v,v+.035,.032,24)
            for j in range(1,24):
                u=j/24
                if any(l-.001<u<r+.001 for _,_,slots in bands for l,r in slots):continue
                strip(wall,seal,f,u-.0004,u+.0004,z,h,.036)
        for l,r in zip(grid,grid[1:]):strip(wall,white,f,l,r,89.2,89.83,0)
    for z,h in zip(steps[2:],steps[3:]):strip(atrium,reveal,3,.326,.674,z,h,.135,12)
    for z in np.arange(12.15,89.15,.49):strip(atrium,rib,3,.326,.674,z,z+.145,.24,12)
    for u in (.326,.674):
        for z,h in zip(steps[2:],steps[3:]):strip(atrium,white,3,u-.002,u+.002,z,h,.25)
    strip(door,reveal,3,.354,.646,.22,5.65,.17,12)
    for j in range(8):
        a=.355+j*.036;strip(door,pane,3,a,a+.033,.33,5.53,.23,2)
    for j in range(16):
        a=.33+.34*j/16;b=a+.34/16
        da=.24+3.66*math.sin(math.pi*j/16)**.46;db=.24+3.66*math.sin(math.pi*(j+1)/16)**.46
        s.mesh(door,entry,[pt(3,a,5.2,.19),pt(3,b,5.2,.19),pt(3,b,5.2,db),pt(3,a,5.2,da)],[(0,1,2,3)])
        s.rod(door,white,pt(3,a,5.2,da),pt(3,b,5.2,db),.235,7)
        if j:s.rod(door,white,pt(3,a,5.2,.19),pt(3,a,5.2,da),.056,5)
    ring=[pt(f,j/24,89.83)[:2] for f in range(4) for j in range(24)]
    s.prism(cap,roof,ring,89.08,89.21)
    for a,b in zip(ring,ring[1:]+ring[:1]):s.rod(cap,white,(*a,89.84),(*b,89.84),.16,5)
    import shapely as sp
    from road_axis import surface
    aperture=sp.Polygon([(-1164,1017.4),(-1118.7,1028.1),(-1158.8,1057.2)]).buffer(-4.4).buffer(4.4,quad_segs=6)
    assert sp.Polygon(ring).covers(aperture)
    s.prism(cap,reveal,list(aperture.exterior.coords)[:-1],89.21,89.39)
    surface(s,cap,white,aperture.difference(aperture.buffer(-.63)),89.65)
    for u in np.arange(-1164,-1118,1.45):
        line=sp.LineString([(u-2,1015),(u+3,1055)]).intersection(aperture.buffer(-.28))
        if line.length>.6:
            a,b=line.coords;s.rod(cap,white,(*a,89.65),(*b,89.65),.135,5)
    for v in (1026,1034,1042):
        a,b=sp.LineString([(-1168,v),(-1112,v)]).intersection(aperture.buffer(-.28)).coords
        s.rod(cap,rib,(*a,89.51),(*b,89.51),.11,5)

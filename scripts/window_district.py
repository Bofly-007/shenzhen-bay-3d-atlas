"""Window of the World and the adjacent neighbourhoods. East, north, up in metres.

The park axis, elliptical forecourt, pool and roof shapes are interpreted from
World Imagery. Dimensions and colours of the upper details are estimates.
"""
import math
import random
import shapely as sp
from shapely.geometry import Point, LineString, Polygon, box
from shapely.affinity import rotate, translate
from atlas2_sites import slab, rim, parts, facade
from bay_blocks import rect, oval, union
from build_houhai import source
from one_bay import panel
from replace_mapped_parts import crop_parts
from talent_park import curve, rod
from yuehai_streets import flat, surface

REGION = (1450, 1400, 3190, 2960)
PARK = 'Landscape/World park/'
BUILDINGS = 'Buildings/Window park/'
CENTER = (2409.75, 1985.82)
ANGLE = -21.6
C, S = math.cos(math.radians(ANGLE)), -math.sin(math.radians(ANGLE))
MAIN = ('B0740', 'B0732', 'B0741')


def pos(u, v, *z):
    return CENTER[0]+C*u+S*v, CENTER[1]-S*u+C*v, *z


def site(p):
    return translate(rotate(p, ANGLE, (0, 0)), *CENTER)


def theatre(s, p):
    """Preserve the map's outer ring, opening the staggered lower slopes to the stage."""
    g = BUILDINGS+'B0740'
    outer = Polygon(p.exterior)
    flat(s, g, 'patio', outer, 1.32)
    shell = outer.difference(site(oval(0, 100, 65, 50)))
    slab(s, g, 'stone', shell, .23, 7.85)
    facade(s, g, shell, 1.33, 7.79, 6.1)
    rim(s, g, shell, 7.85, 'frost', .48, .85)
    def point(theta, n, z):
        a = math.radians(theta)
        return pos((40+n)*math.cos(a), 100+(26+n)*math.sin(a), z)
    def arc(a, b, n, m, h, H, mat):
        s.mesh(g,'Bay2 '+mat, [point(a,n,h),point(b,n,h),point(b,m,H),point(a,m,H)],[(0,1,2,3)])
    # Blue-green upper tiers, radial aisles and a concourse above the open seating bowl.
    for j in range(72):
        a, b = -45+3.75*j, -45+3.75*(j+1)
        for i in range(12):
            z = 1.4+i*.72
            arc(a,b,2*i,2*i+2,z,z,'buff' if j%6==0 else ('clear' if i>6 else 'stone'))
            arc(a,b,2*i+2,2*i+2,z,z+.72,'edge' if i%4==0 else 'trim')
        arc(a,b,24,28,10.04,10.04,'ivory')
        arc(a,b,28,28,10.04,7.65,'stone')
        arc(a,b,26,29,12,12.9,'soft')
        if j%2==0:
            rod(s,g,'steel',point(a,27,10),point(a,27,12.5),.2)
        if j%3==0:
            rod(s,g,'steel',point(a,26,12.06),point(a,29,12.96),.14)
    # Lower fan around the south stage.
    for i in range(16):
        a,b = math.radians(34+7*i),math.radians(34+7*(i+1))
        def fan(radius,angle,z):
            return pos(radius*math.cos(angle),62+radius*math.sin(angle),z)
        for k in range(6):
            z = 1.5+.32*k
            d = 23+1.75*k
            s.mesh(g, 'Bay2 '+('terracotta' if 6<=i<=9 else 'tinblue'),
                   [fan(d,a,z),fan(d,b,z),fan(d+1.76,b,z),fan(d+1.76,a,z)],[(0,1,2,3)])
    basin = site(oval(0,108,14,7))
    slab(s,g,'buff',basin,1.32,1.85)
    flat(s,g,'pool',basin.buffer(-1),1.88)
    # Centre of the round stage derived from the small opening in the south ring.
    stage = Point(2431.25,2042).buffer(14.6,quad_segs=9)
    slab(s,g,'slate',stage,.28,11.4)
    rim(s,g,stage,11.4,'frost',.38,.36)
    for side in (-1,1):
        wing = site(rect(side*19.7,61,11,5))
        slab(s,g,'blueglass',wing,1.34,9.6)
        rim(s,g,wing,9.6,'edge',.42,.35)
    def dome(i,j):
        a,b = math.tau*i/36, math.pi*j/20
        r = 14.48*math.cos(b)
        return 2431.25+r*math.cos(a),2042+r*math.sin(a),11.4+14.535*math.sin(b)
    for i in range(36):
        for j in range(10):
            a,b,c,d = dome(i,j),dome(i+1,j),dome(i+1,j+1),dome(i,j+1)
            s.mesh(g,'Bay2 '+('haze' if (i+j)%4==1 else 'soft'),[a,b,c,d],[(0,1,2),(0,2,3)])
            if i%3==0:
                rod(s,g,'steel',a,d,.068)
    return 26.


def halls(s, plans):
    g = BUILDINGS+'B0732'
    p = plans['B0732']
    slab(s,g,'glaze',p,.31,8.2)
    facade(s,g,p,.65,8.17,4.91)
    slab(s,g,'frost',p,8.2,8.7)
    rim(s,g,p,8.7,'edge',.34,.58)
    deck = p.buffer(-2.55,quad_segs=2)
    # The west roof has two long dark panel fields with a white perimeter.
    for j in range(12):
        for i in range(4):
            q=rect(2232.1+i*8.65,1987+j*6.95,8.15,6.55).intersection(deck)
            if q.area<5:continue
            slab(s,g,'tinblue' if i%3==0 else 'slate',q,8.7,9.5)
    g = BUILDINGS+'B0741'
    p = plans['B0741']
    slab(s,g,'blueglass',p,.28,8.3)
    facade(s,g,p,.81,8.24,5.1)
    # Shallow barrel vault, gables and narrow standing seams.
    ring = [(2278.8,2055.5),(2352.2,2057.1),(2351.1,2108.4),(2278.3,2107.3)]
    def pt(u,v,dz=0):
        a,b,c,d = ring
        return (*[(1-v)*(a[j]*(1-u)+b[j]*u)+v*(d[j]*(1-u)+c[j]*u) for j in (0,1)],
                8.3+4.64*math.sin(math.pi*v)+dz)
    for i in range(16):
        v,w=i/16,(i+1)/16
        s.mesh(g,'Bay2 ivory',[pt(0,v),pt(1,v),pt(1,w),pt(0,w)],[(0,1,2,3)])
        for end in (0,1):
            a,b=pt(end,v),pt(end,w)
            s.mesh(g,'Bay2 stone',[a,b,(*b[:2],8.3),(*a[:2],8.3)],[(0,1,2),(0,2,3)])
        for j in range(13):
            rod(s,g,'trim',pt(j/12,v),pt(j/12,w),.06)
    return {'B0732':9.5,'B0741':13.}


def forecourt(s, free):
    g = PARK+'Tower promenade'
    axis = site(Polygon([(-47,-135),(-30,-159),(26,-159),(48,-114),(47,-91),(21,-84),
                          (21,-27),(35,-11),(37,37),(-30,33),(-44,-27)]))
    flat(s,g,'granite',axis.intersection(free),1.26)
    pool = site(LineString([(0,-75),(0,-37)]).buffer(6.65,quad_segs=10))
    assert free.contains(pool)
    slab(s,g,'buff',pool,1.28,1.82)
    flat(s,g,'pool',pool.buffer(-.87),1.86)
    rim(s,g,pool,1.82,'edge',.64,.31)
    for i in range(10):
        for d in (-1,1):
            x,y=pos(d*4.55,-76+i*4.4)
            s.box(g,'Bay2 light',x,y,1.86,.57,.57,.21,ANGLE)
            rod(s,g,'shine',(x,y,2.07),pos(d*3.87,-76+i*4.4,2.99),.085)
    # Formal parterres on the south approach and off the west side of the reflecting pool.
    beds=[]
    for u,v,w,h in [(-31,-45,20,26),(-31,-71,20,19),(0,-138,13,24),
                     (-21,-101,15,18),(21,-101,15,18),(-23,-129,16,13),(23,-129,16,13)]:
        q=site(rect(u,v,w,h)).intersection(axis).intersection(free)
        if q.area<15:continue
        beds.append(q)
        flat(s,g,'turf',q,1.31)
        rim(s,g,q,1.31,'dark',.78,.83)
        flat(s,g,'garden',q.buffer(-2),1.35)
    used=Polygon()
    for a in range(6):
        p=oval(2311+7*math.cos(a*math.pi/3),2028+7*math.sin(a*math.pi/3),6.8,5,a*60)
        flat(s,g,'terracotta' if a%2==0 else 'buff',p.difference(used).intersection(free),1.405)
        used=used.union(p)
    plaza=box(2267,1952,2372,2062).intersection(free)
    flat(s,g,'tile',plaza,1.34)
    flat(s,g,'granite',Point(2311,2028).buffer(16).intersection(free),1.36)
    return union(axis,plaza,*beds)


def canopy(s, g, x, y, r, index, rnd):
    # Reuse the vertices at ring joins so thousands of crowns stay compact.
    z = .31
    height = r*rnd.uniform(1.11, 1.55)
    angle = rnd.random()*math.pi
    trunk = [(x+.076*r*math.cos(angle+i*math.tau/3),y+.076*r*math.sin(angle+i*math.tau/3),z+h)
             for h in (0,height) for i in range(3)]
    n = [(math.cos(angle+i*math.tau/3),math.sin(angle+i*math.tau/3),0)
         for _ in range(2) for i in range(3)]
    s.mesh(g,'Bay2 twig',trunk,[(j,(j+1)%3,3+(j+1)%3,3+j) for j in range(3)],n)
    v, normals, faces = [], [], []
    size = rnd.uniform(.84,1.24)
    for k,(radius,dz) in enumerate([(.37,-.46),(.98,.03),(.77,.65)]):
        for j in range(6):
            a = angle+j*math.tau/6+.35*k
            co,si = math.cos(a),math.sin(a)
            d = radius*r*rnd.uniform(.87,1.02)
            v.append((x+d*co, y+d*si, z+height+size*r*dz))
            nz = (-.75,.01,.57)[k]
            xy = math.sqrt(1-nz*nz)
            normals.append((co*xy,si*xy,nz))
            if k<2:
                j1=k*6+j
                j2=k*6+(j+1)%6
                faces.append((j1,j2,j2+6,j1+6))
            else:
                faces.append((12+j,12+(j+1)%6,18))
    v.append((x+.065*r,y-.1*r,z+height+size*r))
    normals.append((0,0,1))
    faces.append((5,4,3,2,1,0))
    s.mesh(g,'Bay2 grove'+str(index%6),v,faces,normals)


def gardens(s, plans, d):
    # Preserve even those mapped open areas where a single image is inconclusive.
    bounds=REGION
    land={k:surface(d,k,bounds) for k in ('grass','wood','road','path','pond','pitch','track','plaza','wetland')}
    mask=box(*bounds)
    buildings=sp.union_all([Polygon(q.exterior) if k in MAIN else q for k,q in plans.items() if q.intersects(mask)])
    hard=union(buildings,land['road'],land['path'],land['pond'],land['pitch'],land['track'],land['plaza'],land['wetland'])
    free=mask.difference(hard.buffer(.51,quad_segs=2))
    axis=forecourt(s,free)
    g=PARK+'Walks'
    loop=[]
    paths=[
        [(2422,2011),(2380,1985),(2320,1950),(2272,1930),(2258,1874),(2310,1858),(2350,1840)],
        [(2379,1860),(2414,1876),(2449,1912),(2482,1965),(2496,2018)],
        [(2294,1853),(2249,1868),(2186,1881),(2110,1924),(2067,1994),(2011,2025)],
        [(1853,2141),(1875,2087),(1930,2055),(1997,2044),(2027,2068),(2074,2090),(2164,2103),(2224,2082)],
        [(2206,1856),(2229,1809),(2280,1809),(2372,1816),(2448,1840),(2508,1857),(2610,1900)],
        [(2467,1900),(2510,1922),(2526,1992),(2584,2041),(2630,2064)],
        [(2352,2107),(2310,2121),(2263,2124),(2217,2146),(2213,2207)],
    ]
    for pts in paths:
        q=curve(pts,4).buffer(1.62,quad_segs=3).intersection(free).difference(axis)
        flat(s,g,'buff',q,1.1)
        flat(s,g,'ivory',q.buffer(-.32,quad_segs=2),1.15)
        loop.append(q)
    walks=sp.union_all(loop)
    protection=union(axis,walks,hard)
    # Retain clearings visible in the aerial, including the stage approach and the plaza north of it.
    open_plots=union(oval(2035,2282,51,35),rect(2245,2210,137,87,-9),rect(2351,2183,191,68,-17),
                     rect(2457,2173,161,67,-18),rect(2195,1932,110,69,-19),rect(2310,2007,118,110),
                     rect(2291,1666,170,74),rect(2165,1640,196,115),oval(2481,1760,121,51,-22),
                     oval(2147,2046,23,25),oval(2630,1919,46,41),oval(2557,2032,31,38))
    park=Polygon([(1821,2221),(1768,2353),(1952,2371),(2226,2272),(2537,2180),
                  (2762,2104),(2672,1810),(2477,1695),(2332,1717),(2100,1762),(1980,1834),(1917,1950)])
    woodland=land['wood'].intersection(park)
    meadow=land['grass'].intersection(park).difference(woodland)
    avenues=union(land['grass'],land['wood']).difference(park).intersection(
        union(rect(2150,2317,1450,143,-20),rect(2325,1562,1160,189,-11),
              box(1460,1430,2080,1835),box(1480,1800,1734,2414),box(2706,1825,3160,2440)))
    # Courtyard between the south residential wings. Keep the pool and sports court open.
    court=Polygon([(1763,1660),(1840,1610),(2025,1546),(2043,1653),(1999,1733),
                   (1921,1763),(1863,1730),(1773,1700)])
    pool=oval(1852,1661,16,6,7).intersection(free)
    sports=rect(1982,1720,19,31,-6).intersection(free)
    line=curve([(1776,1661),(1862,1630),(1920,1650),(1987,1623),(2014,1580)],3)
    path=line.buffer(1.42).intersection(free).difference(pool.buffer(2.2))
    g=PARK+'South courtyards'
    flat(s,g,'granite',path,1.14)
    flat(s,g,'ivory',pool.buffer(1.4).intersection(free),1.05)
    flat(s,g,'deepwater',pool,1.13)
    flat(s,g,'sod',sports,1.1)
    flat(s,g,'edge',sports.buffer(-1).boundary.buffer(.11),1.13)
    protection=union(protection,pool.buffer(1.5),sports,path)
    beds=court.intersection(free).difference(protection.buffer(1)).difference(avenues)
    flat(s,g,'turf',beds,1.04)
    walks=walks.union(path)
    palette=((woodland,4.95,7.5,.93),(meadow,3.92,9.8,.78),(avenues,3.68,10.4,.65),(beds,3.34,7.3,.72))
    counts=[]
    rnd=random.Random(198582)
    sp.prepare(protection)
    for i,(zone,r,step,chance) in enumerate(palette):
        allowed=zone.difference(open_plots).difference(protection.buffer(r+.29,quad_segs=2))
        sp.prepare(allowed)
        safe=allowed.bounds
        planted=0
        for col in range(math.ceil((safe[2]-safe[0])/step)):
            for row in range(math.ceil((safe[3]-safe[1])/step)):
                x=safe[0]+(col+rnd.uniform(.08,.92))*step
                y=safe[1]+(row+rnd.uniform(.08,.92))*step
                if rnd.random()>chance or not sp.contains_xy(allowed,x,y):continue
                radius=r*rnd.uniform(.7,1)
                assert not sp.intersects_xy(protection,x,y)
                index=int(13*math.sin(x*.047)+8*math.cos(y*.027)+rnd.random()*2.5)
                canopy(s,PARK+'Woodland',x,y,radius,index,rnd)
                planted+=1
        counts.append(planted)
    return dict(canopies=sum(counts),canopy_counts=counts,added_paths_m2=round(walks.area),
                path_conflict_m2=round(walks.intersection(hard).area,4))


def house(s,g,p,r,idx,roof_clear):
    """Follow each mapped frontage. Compact roofs and lift cores stay within it."""
    h,base = r[5:7]
    floors=max(1, round((h-base)/(3.91 if r[2]=='商业办公' else 3.13)))
    dz=(h-base)/floors
    tall=h>45
    wall=('stone','earth','frost','sandstone')[idx%4]
    glass=('baywindow','glaze','blueglass','clear','slate')[idx%5]
    for part in parts(p):
        ring=part.exterior
        for a,b in zip(ring.coords,ring.coords[1:]):
            length=math.dist(a,b)
            if length<(6.6 if tall else 4.6):continue
            for j in range(floors):
                z=base+j*dz
                panel(s,g,'Bay2 '+glass,a,b,z+dz*.27,z+dz*.79,.16,.07,.93)
                if tall and length>9 or floors>5 and length>12:
                    panel(s,g,'Bay2 '+wall,a,b,z+dz*.14,z+dz*.265,.28,.03,.97)
            n=max(1,round(length/(4.8 if tall else 3.4)))
            for i in range(1,n):
                w=(.29 if (i+idx)%3==0 else .127)/length
                panel(s,g,'Bay2 '+wall,a,b,base+.45,h,.26,i/n-w,i/n+w)
            if length>8:
                panel(s,g,'Bay2 '+wall,a,b,base+.34,h,.31,.02,.059)
    if not roof_clear:return
    mat=('tile','soft','gravel','pebble','concrete','haze')[idx%6]
    flat(s,g,mat,p,h+.075)
    # Roof faces are set slightly above the retained map plates. No new storeys are inferred.
    for part in parts(p):
        if part.area<30:continue
        for a,b in zip(part.exterior.coords,part.exterior.coords[1:]):
            if math.dist(a,b)<.05:continue
            panel(s,g,'Bay2 '+wall,a,b,h-.21,h+(.66 if tall else .35),.04)
        core=part.buffer(-2.55 if tall else -1.18,join_style='mitre')
        if core.is_empty:continue
        room=max(parts(core),key=lambda q:q.area,default=None)
        if room is None or room.area<11:continue
        x,y=sp.maximum_inscribed_circle(room,tolerance=.3).coords[0]
        coords=room.minimum_rotated_rectangle.exterior.coords
        a,b=max(zip(coords,coords[1:]),key=lambda pair:math.dist(*pair))
        angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
        width,depth=(9.9,6.3) if tall else (2.6+.54*(idx%6),2.36+.72*(idx%4))
        if h<9:
            x+=((idx%3)-1)*.98
            y+=((idx//3%3)-1)*.68
        roof=rect(x,y,width,depth,angle).intersection(room)
        top=h+(2.25 if tall else .76+.16*(idx%4))
        slab(s,g,'stone',roof,h+.081,top)
        flat(s,g,'frost' if tall or idx%4 else 'tinblue',roof,top+.07)
        if not tall:continue
        rim(s,g,room,h+.081,'trim',.4,1.17)
        for sign in (-1,1):
            for j in range(-2,3):
                panelstrip=rotate(rect(x+j*2.1,y+sign*6,1.84,3.91),angle,(x,y)).intersection(room)
                if panelstrip.area>3:slab(s,g,'tinblue',panelstrip,h+.1,h+.55)


def streets(s, base, plans, rows, notes):
    # Only roof the uppermost volume of multi-part blocks, e.g. the stacked holiday plaza.
    names={m['name'].split('/')[-1][:5]:m['name'] for m in base[0]['meshes']
           if m['name'].startswith('Buildings/Map inventory/B')}
    region=box(*REGION)
    ids=[k for k,r in rows.items() if region.contains(Point(*r[3:5])) and k not in MAIN and k!='B2982']
    search=sp.STRtree([plans[k] for k in ids])
    tall=small=other=0
    for k in ids:
        r=rows[k]
        x,y,h=r[3:6]
        p=plans[k]
        village=1610<=x<=1980 and 1780<=y<=2240
        if p.area<47 or (not (village or r[1] or h>=9)):continue
        if p.area>4500 and h<10:continue
        above=[plans[ids[j]] for j in search.query(p,predicate='intersects') if ids[j]!=k and rows[ids[j]][5]>h]
        clear=not any(other_p.intersection(p).area>.03*p.area for other_p in above)
        g=names[k]+'/Roof and frontage' if k in names else BUILDINGS+('Village' if village else 'Apartments')
        house(s,g,p,r,int(k[1:]),clear)
        if village and h<=8:
            note='沿底图小体量补屋顶和门窗。航片有密集楼影，原估高和层数待核。'
            small+=1
        elif h>45:
            note='沿原有轮廓补窗带与竖框，顶部按影像估绘。沿用原主体标高。'
            tall+=1
        else:
            note='按地图轮廓补窗带，屋面与立面细分为估绘。原主体高度未另核。'
            other+=1
        zone='白石洲街坊' if village else ('沙河世纪假日广场周边' if 2100<x<2360 and 2400<y<2660 else '世界之窗周边街坊')
        notes[k]=(zone,note)
    return dict(towers=tall,low_parts=small,other_parts=other)


def build(s,base,d,plans,rows,replace,skip):
    patch=crop_parts(*base,MAIN)
    assert not (replace.keys() & patch.keys()),'Combine map sector edits in one crop_parts call'
    replace.update(patch)
    heights={'B0740':theatre(s,plans['B0740']), **halls(s,plans)}
    notes={
        'B0740':('世界之窗','航片可见椭圆环形看台和圆顶。高度、座席、舞台及棚架按比例估绘。'),
        'B0732':('世界之窗','西侧狭长圆角建筑保留底图边界，深色屋面分格及高度按图估绘。'),
        'B0741':('世界之窗','西侧浅色大跨屋面按航片估绘。拱高、跨距及立面待核。'),
    }
    stats=dict(heights=heights,groups={k:BUILDINGS+k for k in MAIN},
               names={'B0740':'世界之窗 · 环形剧场','B0732':'世界之窗 · 西侧椭圆顶馆','B0741':'世界之窗 · 西侧拱顶馆'},
               sources={k:source(*rows[k][3:5]) for k in MAIN})
    stats.update(gardens(s,plans,d))
    stats.update(streets(s,base,plans,rows,notes))
    assert stats['path_conflict_m2']==0
    return notes,stats

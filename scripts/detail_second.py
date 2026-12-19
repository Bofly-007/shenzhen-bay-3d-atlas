from atlas2_audit import data,ROOT,MODEL,shape,meshes
from build_directory_atlas import read_glb,write_glb,combine
from build_sites import trim,scene,links
from build_atlas2 import TABLES
from atlas2_sites import slab,rim,tree,parts
from bay_blocks import rect,oval
from city_detail import indexed
from one_bay import panel
from yuehai_streets import flat,surface
from replace_mapped_parts import _array,crop_parts
from pathlib import Path
from shapely.geometry import Point,LineString,Polygon,box
from collections import Counter
import csv,math
import shapely as sp
import numpy as np

CODES = 'B0658 B0659 B0660 B0664 B0666 B0673 B0675 B1514 B1576 B1758 B1765 B1766 B2100 B2270 B2278 B2279 B2315 B2416 B2569 B2570 B2582 B2628 B2651'.split()
IDS=CODES+['G0106']
WORK=ROOT/'dist/detail_second'
REPORT=ROOT/'全景建筑版/精细复核'
PREFIX='Buildings/Digital park/'
SITE='Landscape/Digital park/'
PHOTO='https://www.arcgis.com/home/webmap/viewer.html?center=113.94284,22.53877&level=19&basemap=satellite'
def eliminate(doc,blob,plans,rows):
    shell=dict(doc,meshes=[m for m in doc['meshes'] if not m['name'].endswith('/Roof edges and bays')])
    change=crop_parts(shell,blob,CODES)
    trim((doc,blob),plans,rows,change,IDS)
    site=plans['G0106'].buffer(.21)
    count=Counter()
    for path,mat,p in indexed((doc,blob)):
        if not (mat in ('Site roofs','Site walls','Site public roofs') or path.startswith('Landscape/Registered tree cover/大沙河两岸')):
            continue
        key=p['indices']
        ix=_array(doc,blob,key).reshape(-1,3)
        v=_array(doc,blob,p['attributes']['POSITION'])
        if mat.startswith('Site '):
            pt=v[ix]
            remove=sp.contains_xy(site,pt[:,:,0],-pt[:,:,2]).all(axis=1)
            count['original_court_faces']+=int(remove.sum())
        else:
            n=6 if mat=='Atlas trunks' else 24
            mid=v[ix.reshape(-1,n*3)].mean(axis=1)
            remove=(mid[:,0]>-410)&(mid[:,0]<-239)&(-mid[:,2]>2110)&(-mid[:,2]<2222)
            count['trunks' if n==6 else 'crowns']+=int(remove.sum())
            remove=remove.repeat(n)
        if remove.any():
            assert key not in change
            change[key]=ix[~remove].tobytes()
    assert count['trunks']==count['crowns'] and count['crowns']>60 and count['original_court_faces']>=8,count
    return change,dict(count)


# Height estimates inferred from roof displacement and neighbouring mapped
# buildings in World Imagery. Preserve source heights where available.
ESTIMATE={'B0658':31,'B0659':33,'B0660':38,'B0664':34,'B0666':36,'B0673':34,'B0675':16,'G0106':1.15}
POIS={'B0673':'1290159c45fa67cbfd0eb03d','B0658':'bfb23a4c5ac7ff35d8131836'}
NOTES={
'B0658':'保留底图轮廓，按屋面相对位移估高，补屋面板与设备列。',
'B0675':'切角平面、炭灰屋顶与南侧设备列。',
'B2270':'上部内退与屋顶机房，主体高度仍沿用图集。',
'B2315':'H 形金证大楼顶面分两侧设备区，中央圆形采光顶按影像估绘。',
'B1514':'L 形大屋面，东西分跨及南缘弧形构件、北侧成排设备。',
'B1576':'扇形转角、圆形端部和南侧场坪。',
'B2100':'深色玻璃幕墙、浅色转角和露天顶层设备框架。',
'B2651':'窄条玻璃体量，设备与绿化平台按影像估绘。',
'B0666':'两翼以窄体连接，按可见南、北屋面高差分层。',
'B0664':'屋顶球场、斜向侧翼和设备区。',
'B0673':'屋顶绿色球场、斜向侧翼和设备区。',
'B1766':'屋顶球场红蓝分色和护栏按影像估绘。',
'B2278':'沿折线外墙分段绘制屋面板和北侧设备列。',
'B0659':'屋面蓝色球场、相邻露台和设备间。',
'B0660':'折线楼体及圆形采光构件，采光顶位置与轮廓为估绘。',
'G0106':'航片显示球场。按球场边线和低矮围栏估绘，原编号保留，标高为围栏顶。'
}
FLOORS = dict(zip(CODES,[8,9,10,9,10,9,4,4,6,7,7,7,24,8,8,6,9,27,3,3,4,7,16]))
def palette(s):
    for m,c in {'coldGlass':'506f78','mirror':'688e97','darkBlue':'435767','copper':'ab8767',
                'stoneWhite':'e1e1d7','greyPanel':'737a7b','terrace':'bfc4ba','wire':'b8c4c3',
                'solar':'495d68','ridge':'9daba8','courtBlue':'537d97','courtClay':'b68578',
                'courtTurf':'587f56','lowGrass':'8c985f','understory':'697f50','tan':'a6997c',
                'shrubs':'628050','parkWalk':'c8c7bc','asphalt':'8f9390','deepSlate':'41484a'}.items():
        s.mat('Bay2 '+m,'#'+c,.22 if m in ('coldGlass','mirror','solar') else .05,.54)

def facade(s,g,p,z,h,n,kind):
    glass=kind in ('B2651','B2100','B0666','B1576')
    ribbon=kind in ('B1514','B2270','B1758','B0675','B0664','B0673')
    slab(s,g,'coldGlass' if glass else 'stoneWhite' if ribbon else 'stone',p,z,h)
    for part in parts(p):
        for ring in [part.exterior,*part.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                L=math.dist(a,b)
                if L<1.1:continue
                span=max(1,round(L/(1.7 if glass else 3.55)))
                step=(h-z)/n
                for j in range(n):
                    v=z+j*step
                    if glass or ribbon:
                        panel(s,g,'Bay2 '+('mirror' if glass else 'coldGlass'),a,b,
                              v+.18 if glass else v+.74,v+step-.33,.085,.009,.991)
                        panel(s,g,'Bay2 '+('darkBlue' if glass else 'edge'),a,b,v+step-.30,v+step-.05,.21)
                    elif L>1.7:
                        for i in range(span):
                            panel(s,g,'Bay2 '+('reveal' if j==0 else 'glaze'),a,b,v+.74,v+step-.39,.085,(i+.12)/span,(i+.88)/span)
                            panel(s,g,'Bay2 trim',a,b,v+.6,v+.74,.18,(i+.095)/span,(i+.905)/span)
                if glass or ribbon:
                    for i in range(1,span):
                        panel(s,g,'Bay2 '+('darkBlue' if glass else 'stoneWhite'),a,b,z+.05,h-.05,.195,
                              i/span-.065/L,i/span+.065/L)
                if L>4:
                    for u,v in ((0,.3/L),(1-.3/L,1)):
                        panel(s,g,'Bay2 trim',a,b,z,h,.28,u,v)
    rim(s,g,p,h,'ridge',.44,.59)
    flat(s,g,'deepSlate' if kind=='B0675' else 'terrace',p.buffer(-.47),h+.06)

def grille(s,g,p,x,y,w,d,z,mat='solar'):
    q=rect(x,y,w,d).intersection(p)
    if q.area<1:return
    slab(s,g,mat,q,z,z+.34)
    for dx in np.arange(1,w,2.3):
        flat(s,g,'ridge',rect(x-w/2+dx,y,.11,d).intersection(q),z+.375)
    for dy in np.arange(1,d,4.6):
        flat(s,g,'ridge',rect(x,y-d/2+dy,w,.12).intersection(q),z+.38)

def court(s,g,x,y,w,d,z,mat,full=False):
    p=rect(x,y,w,d)
    slab(s,g,'courtBlue' if mat!='courtBlue' else 'ridge',p,z,z+.1)
    inner=p.buffer(-1)
    flat(s,g,mat,inner,z+.14)
    bands=inner.difference(inner.buffer(-.15))
    across=w>d
    flat(s,g,'stoneWhite',bands,z+.19)
    flat(s,g,'stoneWhite',rect(x,y,.14 if across else w-2,d-2 if across else .14),z+.2)
    if full:
        q=Point(x,y).buffer(2.1)
        flat(s,g,'edge',q.difference(q.buffer(-.12)),z+.19)
        for sign in [-1,1]:
            c=rect(x+sign*(w/2-3.8),y,5.4,6.2)
            flat(s,g,'edge',c.difference(c.buffer(-.15)),z+.20)
    else:
        for sign in [-1,1]:
            q=rect(x+sign*w*.2 if across else x,y if across else y+sign*d*.2,
                   w*.4 if across else w-4,d-4 if across else d*.4)
            flat(s,g,'edge',q.difference(q.buffer(-.14)),z+.19)
    for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
        s.rod(g,'Bay2 ridge',(*a,z+.95),(*b,z+.95),.065,5)
        m=max(1,round(math.dist(a,b)/2.7))
        for i in range(m):
            u,v=(a[0]+(b[0]-a[0])*i/m,a[1]+(b[1]-a[1])*i/m)
            s.rod(g,'Bay2 wire',(u,v,z+.1),(u,v,z+.95),.06,5)

def vents(s,g,p,x,y,n,z,dx=5.2,dy=0):
    for i in range(n):
        a,b=x+dx*i,y+dy*i
        body=rect(a,b,4.35,4.25)
        if not p.contains(body):continue
        slab(s,g,'ridge',body,z,z+.82)
        cap=Point(a,b).buffer(1.78,quad_segs=4)
        slab(s,g,'stoneWhite',cap,z+.82,z+1.11)
        flat(s,g,'deepSlate',cap.buffer(-.28),z+1.14)
        for j in range(4):
            u=math.cos(math.pi*j/2)
            v=math.sin(math.pi*j/2)
            s.rod(g,'Bay2 trim',(a,b,z+1.17),(a+1.2*u,b+1.2*v,z+1.17),.11,5)

def dome(s,g,x,y,z,r,h):
    pts=[(x+r*math.cos(a*math.tau/24)*math.cos(u*math.pi/12),
          y+r*math.sin(a*math.tau/24)*math.cos(u*math.pi/12),z+h*math.sin(u*math.pi/12))
          for u in range(6) for a in range(24)]
    pts.append((x,y,z+h))
    faces=[(i*24+a,i*24+(a+1)%24,(i+1)*24+(a+1)%24,(i+1)*24+a) for a in range(24) for i in range(5)]
    faces.extend((120+a,120+(a+1)%24,144) for a in range(24))
    s.mesh(g,'Bay2 mirror',pts,faces)
    for j in range(0,24,3):
        for a,b in zip(pts[j:144:24],pts[j+24:144:24]+[pts[-1]]):
            s.rod(g,'Bay2 wire',a,b,.10,5)

def roof(s,k,g,p,z,h):
    deck=p.buffer(-.97,join_style='mitre')
    if k=='B1514':
        for a,b,w,d in [(-467,2355,34,44),(-467,2315,32,31),(-431,2309,33,36),(-394,2309,38,36),
                        (-345,2311,43,39),(-298,2307,42,25),(-269,2311,15,26)]:
            grille(s,g,deck,a,b,w,d,z)
        vents(s,g,deck,-320,2327,9,z)
        for x in (-460,-283):
            section=Point(x,2299).buffer(10).intersection(deck)
            slab(s,g,'ridge',section,z,z+.67)
            flat(s,g,'glaze',section.buffer(-.7),z+.71)
    elif k=='B2278':
        grille(s,g,deck,-361,2397,43,31,z)
        grille(s,g,deck,-365,2428,34,24,z)
        vents(s,g,deck,-380,2460,8,z)
    elif k=='B1576':
        for x,y in [(-206,2303),(-173,2339),(-151,2338)]:
            cap=oval(x,y,4.55,4.55).intersection(deck)
            slab(s,g,'edge',cap,z,z+.79)
            flat(s,g,'mirror',cap.buffer(-.6),z+.81)
        grille(s,g,deck,-164,2336,17,12,z)
    elif k in ('B0673','B0664','B0659','B1766'):
        x,y,w,d,m={'B0673':(-150,2067,39,19,'courtTurf'),'B0664':(-151,2027,38,19,'courtClay'),
                    'B0659':(-368,1915,31,16,'courtBlue'),'B1766':(-292,2463,36,18,'courtClay')}[k]
        assert p.covers(rect(x,y,w,d)),k
        court(s,g,x,y,w,d,z,m,True)
        if k in ('B0673','B0664'):
            x,y=(-183,2098) if k=='B0673' else (-182,1999)
            grille(s,g,deck,x,y,14,15,z)
        if k=='B0659':
            for x in (-377,-359):
                court(s,g,x,1935,14,17,z,'courtClay')
    elif k=='B2315':
        dome(s,g,-331,2082,z,9.4,h-z)
        for x in (-376,-298):
            for y in (2074,2080,2086):vents(s,g,deck,x,y,2,z)
    elif k in ('B2100','B2651'):
        x,y=p.centroid.coords[0]
        q=p.buffer(-.94,join_style='mitre')
        flat(s,g,'reveal',deck.buffer(-.05),z+.09)
        for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
            s.rod(g,'Bay2 edge',(*a,h-.11),(*b,h-.11),.11,6)
            n=max(2,round(math.dist(a,b)/4))
            for j in range(n):
                u,v=a[0]+(b[0]-a[0])*j/n,a[1]+(b[1]-a[1])*j/n
                s.rod(g,'Bay2 wire',(u,v,z),(u,v,h-.11),.11,6)
        for a in np.arange(q.bounds[0]+2,q.bounds[2]-1,5):
            s.rod(g,'Bay2 wire',(a,q.bounds[1]+.3,h-.18),(a,q.bounds[3]-.3,h-.18),.078,5)
        if k=='B2100':
            grille(s,g,deck,x-18,y,18,23,z+.11)
            for dy in (-5,5):vents(s,g,deck,x-5,y+dy,4,z+.12)
        else:
            vents(s,g,deck,x-10,y-18,8,z+.1,0,5.2)
            slab(s,g,'shrubs',rect(x+6,y+7,10,26),z+.12,z+.49)
    elif k=='B0675':
        vents(s,g,deck,-462,2138,7,z)
        grille(s,g,deck,-465,2171,41,44,z,'greyPanel')
    elif k=='B0660':
        c=p.buffer(-2).representative_point()
        dome(s,g,c.x,c.y,z,min(9,p.boundary.distance(c)-.5),h-z)
    else:
        x,y=deck.representative_point().coords[0]
        q=rect(x,y,19,9).intersection(deck)
        slab(s,g,'stoneWhite',q,z,z+.89)
        flat(s,g,'greyPanel',q.buffer(-.51),z+.93)
        vents(s,g,deck,p.bounds[0]+5,p.bounds[3]-6,7,z)
        if k in ('B2270','B1758','B0658','B1765'):
            for y0 in (y-8,y+8):
                grille(s,g,deck,x+4,y0,33,4,z)


def grounds(s,plans):
    g=SITE+'Wooded parcel'
    d=data('osm/district-refined.json.gz')
    bounds=(-510,1870,-106,2495)
    hard=surface(d,'road',bounds).buffer(.7)
    mask=sp.union_all([p for p in plans.values() if p.intersects(box(*bounds))]).buffer(.25)
    free=box(*bounds).difference(mask).difference(hard)
    # Fieldwork notes on image A8, west half of the lot was clear. Its east
    # half was in tower shadow. Keep the mapped boundary and avoid paths there.
    parcel=surface(d,'grass',(-400,2127,-235,2221)).intersection(free)
    flat(s,g,'lowGrass',parcel,.31)
    clearing=Polygon([(-381,2142),(-370,2140),(-354,2143),(-349,2150),(-359,2160),
                      (-345,2180),(-354,2183),(-375,2160)]).buffer(2.4).intersection(parcel)
    flat(s,g,'tan',clearing,.34)
    for a,b,rx,ry in [(-355,2196,17,8),(-329,2169,11,19),(-285,2170,24,21),
                      (-332,2143,25,8),(-374,2178,11,7)]:
        flat(s,g,'understory',oval(a,b,rx,ry).intersection(parcel).difference(clearing),.37)
    pads=[(-380,2191,8,7),(-380,2169,8,6),(-370,2138,10,4),(-322,2173,13,8)]
    forbidden=[]
    for x,y,w,v in pads:
        p=rect(x,y,w,v).intersection(parcel)
        forbidden.append(p)
        slab(s,g,'wall',p,.36,2.92)
        slab(s,g,'terrace',p.buffer(-.18),2.92,3.1)
        flat(s,g,'ridge',p.buffer(-1.2),3.16)
    # Tree centres estimated from visible edge clusters. No regular lattice.
    sites=[(-397,2196,6),(-394,2183,8),(-395,2170,5),(-397,2157,6),(-397,2146,7),
           (-388,2200,7),(-376,2200,6),(-362,2204,7),(-349,2202,8),(-335,2203,6),
           (-322,2206,8),(-309,2202,7),(-295,2203,5),(-283,2200,5),(-274,2203,7),
           (-260,2201,6),(-248,2196,5),(-246,2184,6),(-245,2175,4),(-244,2166,5),
           (-244,2155,7),(-248,2141,6),(-260,2143,6),(-272,2139,5),(-282,2144,5),
           (-297,2142,7),(-309,2144,9),(-322,2144,7),(-334,2138,6),(-348,2136,4),
           (-357,2138,4),(-383,2143,4),(-385,2156,4),(-374,2179,4),(-369,2175,5),
           (-345,2182,4),(-338,2189,6),(-351,2191,6),(-362,2189,5),(-339,2167,5),
           (-331,2155,7),(-315,2154,6),(-301,2156,5),(-315,2186,6),(-295,2180,5),
           (-277,2167,7),(-261,2171,6),(-286,2153,5),(-292,2191,4),(-377,2162,3)]
    count=0
    clear=free.difference(sp.union_all(forbidden))
    for i,(x,y,r) in enumerate(sites):
        q=Point(x,y)
        size=min(r,clear.boundary.distance(q)-.2)
        if size>1.7 and clear.contains(q):
            tree(s,g,x,y,.36,size,i)
            count+=1
    # Reinstate visible forecourts and west service lane without resurfacing
    # the existing traffic lanes, paths, bus stops or registered buildings.
    g=SITE+'Forecourts'
    for p in [box(-494,2134,-419,2204),box(-496,1982,-413,2093),
              box(-391,1975,-265,2111),box(-225,2270,-136,2340),
              box(-499,2272,-260,2390),box(-394,2378,-250,2480),
              box(-215,1980,-115,2112),box(-498,1886,-336,1954)]:
        flat(s,g,'parkWalk',p.intersection(free),.42)
    courtarea=box(-484,2398,-445,2427)
    flat(s,g,'parkWalk',courtarea.intersection(free),.53)
    g=SITE+'Planting'
    for ring in [LineString([(-438,2274),(-387,2274),(-334,2276),(-283,2274)]),
                 LineString([(-396,2102),(-396,2062),(-397,2010),(-397,1999)]),
                 LineString([(-376,1977),(-320,1978),(-247,1979),(-201,1977)])]:
        site=ring.buffer(4.2).intersection(free)
        flat(s,g,'shrubs',site,.58)
        rim(s,g,site,.58,'edge',.33,.3)
    return count

def add_buildings(s,plans,rows):
    for k in CODES:
        r=rows[k]
        h=ESTIMATE.get(k,r[5])
        g=PREFIX+k
        roof_h=3.2 if k in ('B2100','B2651','B2315','B0660') else 1.35
        top=h-roof_h
        p=plans[k]
        if k=='B0666':
            north=p.intersection(box(-400,2019,-276,2056))
            south=p.difference(north)
            facade(s,g,south,.2,top-7,8,k)
            facade(s,g,north,.2,top,10,k)
            roof(s,k,g,north,top+.1,h)
            grille(s,g,south.buffer(-1),-317,2005,26,14,top-6.9,'copper')
        elif k=='B2270':
            facade(s,g,p,.2,top-9,5,k)
            q=p.buffer(-4.8,join_style='mitre')
            facade(s,g,q,top-9,top,3,k)
            roof(s,k,g,q,top+.1,h)
        else:
            facade(s,g,p,max(.2,r[6]),top,FLOORS[k],k)
            roof(s,k,g,p,top+.1,h)
    court(s,PREFIX+'G0106',-465,2412.2,30,17,.20,'courtClay',True)

def annotate(doc,rows,plans):
    e=doc['extras']
    pois=data('houhai/city-poi-evidence.json.gz')['points']
    result=[]
    for k in IDS:
        r=rows[k]
        note=NOTES.get(k,'沿用地图轮廓与高度，依据航片细分屋面、机房、立面开间及层带。')
        old=r[5]
        sources=[PHOTO]
        if k in POIS:
            ref=pois[POIS[k]]
            assert plans[k].covers(Point(ref['xy'])),(k,ref)
            r[1]=ref['name']
            sources.append('https://map.baidu.com/poi/'+POIS[k])
        if k in ESTIMATE:
            r[5]=ESTIMATE[k]
            e['metrics'][k][3]='原底图5米，按可见屋面位移与邻栋比例估高，未实测'
        if k=='G0106':
            r[1]='华大科技大厦西侧 · 球场'
            r[2]='运动场地'
            e['metrics'][k][3]='场地原为面积分档估高，现标注估绘的围栏顶高'
        e['metrics'][k][4:]=[note,'基于可见屋面和邻栋比例估绘。立面格栅、设备、细部及内部层数待核。']
        e['revisionProjects'][k]=PREFIX+k
        e['revisionSources'][k]=links(e['revisionSources'].get(k,''),*sources)
        e['evidenceGrades'][k]='航片与底图 · 细部估绘'
        r[11:13]=['地块与屋面影像估绘',note]
        result.append([k,r[1],old,r[5],note,e['revisionSources'][k]])
    return result

def update_tables(doc,directory):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,t in enumerate(TABLES):
        path=Path(directory)/t
        with path.open(encoding='utf-8-sig',newline='') as f:tab=list(csv.reader(f))
        for line in tab[1:]:
            k=line[0]
            if k not in IDS:continue
            r=rows[k]
            line[1],line[5]=r[1],str(r[5])
            if i:line[7:10]=e['metrics'][k][3:]
            else:
                if k=='G0106':line[2]=r[2]
                line[11:13]=r[11:13]
                line[13]=links(line[13],e['revisionSources'][k])
                line[14]=e['revisionProjects'][k]
        with path.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(tab)

def apply(doc,blob):
    e=doc['extras']
    plans={k:sp.orient_polygons(shape(v)) for k,v in e['footprints'].items()}
    rows={r[0]:r for r in e['cityIndex']}
    s=scene()
    palette(s)
    add_buildings(s,plans,rows)
    stems=grounds(s,plans)
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True,parents=True)
    tile=WORK/'digital.glb'
    print('Digital Park',s.save(tile),flush=True)
    changes,counts=eliminate(doc,blob,plans,rows)
    doc,blob=combine((doc,blob),read_glb(tile),changes,replace_paths=set())
    rows={r[0]:r for r in doc['extras']['cityIndex']}
    result=annotate(doc,rows,plans)
    high={}
    for path,v,f in meshes(doc,blob):
        if path.startswith(PREFIX):
            k=path[len(PREFIX):]
            assert np.isfinite(v).all()
            high[k]=max(high.get(k,0),float(v[f.reshape(-1),1].max()))
    assert set(high)==set(IDS)
    for k in IDS:
        assert abs(high[k]-rows[k][5])<.5,(k,high[k],rows[k][5])
    with (REPORT/'图二逐项复核.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['编号','名称','原顶标高m','采用标高m','细节','依据','模型最高点m'])
        for r in result:w.writerow(r+[round(high[r[0]],2)])
    counts['new_trees']=stems
    counts['parts']=len(IDS)
    doc['extras']['detailSecond']=counts
    print(counts,flush=True)
    return doc,blob

if __name__=='__main__':
    doc,blob=apply(*read_glb(ROOT/'全景建筑版'/MODEL))

"""Yuehai residential blocks, registered to mapped outlines and World Imagery."""
import math
import shapely as sp
from shapely.geometry import box
from atlas2_sites import slab,rim,parts,tree
from one_bay import panel
from atlas2_audit import data
from bay_blocks import Grounds,oval
from talent_park import curve
from yuehai_streets import surface,flat
from build_houhai import source
from district_crop import crop_parts
from replace_mapped_parts import _array

TARGETS='B1395 B1396 B1397 B1398 B1399 B1412 B1743 B1951 B1953 B1955 B1960 B1961 B1962 B1963 B1964 B2021 B2022 B2023 B2024 B2025 B2026 B2027 B2028 B2029 B2040 B2041 B2042 B2043 B2067 B2070 B2085 B2087 B2125 B2126 B2127 B2128 B2195 B2196 B2197 B2198 B2199 B2200 B2310 B2311 B2375 B2376 B2377 B2378 B2389 B2411 B2412 B2414 B2447 B2448 B2449 B2461 B2463 B2464 B2467 B2474 B2475 B2476 B2477 B2481 B2774 B2775 B2866 B2867 B2869'.split()
POD={'B1398':['B1743'],'B1399':['B2195','B2196','B2197','B2198','B2199','B2200']}
NAMES={'B1399':'东海万豪广场 · 商业基座','B2195':'东海万豪广场1号楼 · 点位近邻待核'}
HEIGHTS={}
GROUP='Buildings/Yuehai residential courts/'


def draw(s,g,p,k,h,base,above,level):
    if k in POD:
        slab(s,g,'yhHomeGlass',p,.2,h-.4)
        slab(s,g,'stone',p,h-.4,h)
        for q in parts(p):
            for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
                if math.dist(a,b)>3:panel(s,g,'Bay2 edge',a,b,2.93,3.34,.12)
        deck=p.difference(above.buffer(.28))
        flat(s,g,'tile',deck.buffer(-.32),h+.025)
        return
    color='edge' if k in ('B2411','B2414','B2449') else ('stone','sandstone','tile')[int(k[1:])%3]
    cap=min(3.05,(h-base)*.12)
    body=h-cap
    slab(s,g,color,p,max(base,.22),body)
    n=max(1,level-round(base/3))
    step=(body-max(.22,base))/n
    for q in parts(p):
        for ring in [q.exterior,*q.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                length=math.dist(a,b)
                if length<3:continue
                for j in range(n):
                    z=max(base,.22)+step*j
                    panel(s,g,'Bay2 yhHomeGlass',a,b,z+.21*step,z+.82*step,.064,.05,.95)
                    if length>=7:
                        panel(s,g,'Bay2 edge',a,b,z+.1*step,z+.22*step,.36,.022,.978)
                        panel(s,g,'Bay2 yhHomeShade',a,b,z+.22*step,z+.34*step,.33,.032,.968)
                bays=max(2,round(length/3.6))
                for j in range(1,bays):
                    w=(.31 if j%3==0 else .105)/length
                    col='yhHomeClay' if j%3==0 else color
                    panel(s,g,'Bay2 '+col,a,b,max(.22,base),body,.20,j/bays-w,j/bays+w)
    rim(s,g,p,body,'edge',.36,cap*.36)
    inside=p.buffer(-.52,join_style='mitre')
    flat(s,g,'haze' if h>72 else 'trim',inside,body+.06)
    core=p.buffer(-3.45,join_style='mitre').buffer(.42,join_style='mitre')
    if core.is_empty:core=p.buffer(-1.18)
    for q in parts(core):
        if q.area<3:continue
        r=q.minimum_rotated_rectangle
        center=sp.maximum_inscribed_circle(q,tolerance=.25).coords[0]
        a,b=max(zip(r.exterior.coords,r.exterior.coords[1:]),key=lambda v:math.dist(*v))
        t=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
        mark=sp.affinity.rotate(box(center[0]-7,center[1]-3.9,center[0]+7,center[1]+3.9),t,center).intersection(q)
        slab(s,g,'stone',mark,body+.04,h-.21)
        slab(s,g,'soft',mark,h-.21,h-.08)
        for i in range(-2,3):
            x=center[0]+1.55*i
            gr=sp.affinity.rotate(box(x-.42,center[1]-2,x+.42,center[1]+2),t,center).intersection(mark)
            slab(s,g,'steel',gr,h-.08,h)


def garden(s,d,plans):
    g='Landscape/Yuehai residential courts'
    env=Grounds(s,d,plans,(-505,629,320,1192))
    avoid=sp.union_all([box(-270,717,140,900),*[surface(d,k,(-505,629,320,1192)) for k in ['pitch','track','playground']]])
    zone=sp.union_all([box(-490,650,-294,881),box(-290,647,-89,720),box(-490,924,-311,1180),
          box(-296,925,-103,1180),box(-57,926,143,1184),box(155,934,283,1183),
          box(151,745,257,893),box(-61,644,155,718)])
    site=zone.intersection(env.green).difference(avoid.buffer(1.25))
    lawns=sp.union_all([oval(x,y,w,h,a) for x,y,w,h,a in [
        (-392,757,83,61,14),(-426,810,30,43,31),(-232,688,62,24,6),
        (-395,1039,61,78,24),(-334,1112,26,44,8),(-245,1073,38,85,8),
        (-155,1112,39,39,7),(-127,972,32,44,20),(48,1120,64,33,20),
        (10,1080,52,24,8),(66,978,26,36,-11),(223,1076,46,61,7),
        (214,824,38,58,4),(60,691,58,29,0)]])
    water=sp.union_all([oval(-411,1040,12,21,-17),oval(-398,1021,10,15,17),
                        oval(36,1113,13,6,8),oval(232,1053,9,19,-37)])
    walks=sp.union_all([curve(seq,2).buffer(1.72) for seq in [
        [(-470,724),(-410,732),(-371,769),(-355,848)],
        [(-441,962),(-436,1022),(-425,1090),(-376,1121),(-318,1132)],
        [(-270,938),(-231,994),(-245,1093),(-231,1176)],
        [(-170,1071),(-176,1119),(-143,1132),(-113,1097)],
        [(-32,1133),(18,1128),(51,1101),(92,1078)],
        [(169,1046),(211,1032),(244,1085),(245,1157)]]])
    walk=walks.intersection(site)
    green=lawns.intersection(site).difference(walk.buffer(.46))
    pool=water.intersection(green.buffer(-1.6))
    flat(s,g,'turf',green,1.25)
    flat(s,g,'path',walk,1.32)
    flat(s,g,'ivory',pool.buffer(1.03),1.34)
    flat(s,g,'pool',pool,1.38)
    planted=green.difference(pool.buffer(2)).buffer(-.45)
    count=env.grove(g,planted,878,1.26,124,1.71,3.55)
    return dict(trees=count,garden_m2=round(green.area),site_road_m2=round(site.intersection(env.road).area,3))


def build(s,base,d,plans,rows,replace,skip):
    doc,blob=base
    clean=dict(doc,meshes=[m for m in doc['meshes'] if not m['name'].endswith('/Roof edges and bays')])
    patches=crop_parts(clean,blob,TARGETS)
    for ai,indices in patches.items():
        if ai in replace:
            x=_array(doc,blob,ai).reshape(-1,3)
            width=x.dtype.itemsize*3
            keep={replace[ai][i:i+width] for i in range(0,len(replace[ai]),width)}
            indices=b''.join(indices[i:i+width] for i in range(0,len(indices),width) if indices[i:i+width] in keep)
        replace[ai]=indices
    for m,c in [('yhHomeClay','ae826a'),('yhHomeShade','769998'),('yhHomeGlass','6a8c9b')]:
        s.mat('Bay2 '+m,c,.15,.46)
    road=surface(d,'road',(-526,614,351,1210))
    ev=data('houhai/metric-evidence.json.gz')['records']
    assert ev['B1399']['attrs']['class']=='retail' and ev['B1399']['attrs']['num_floors']==2
    assert all(ev[k]['attrs']['num_floors']==5 for k in POD['B1399'])
    groups={};notes={};links={};drawn={}
    children={child:k for k,lst in POD.items() for child in lst}
    for k in TARGETS:
        p=plans[k].difference(road.buffer(.49,quad_segs=3))
        for j in ('B1951','B2028','B2866'):
            if k!=j and p.intersection(plans[j]).area>0:p=p.difference(plans[j].buffer(.05))
        drawn[k]=p
        g=groups[k]=next((m['name']for m in clean['meshes'] if m['name'].startswith('Buildings/Map inventory/'+k+' ')),GROUP+k)
        h=rows[k][5]
        low=rows[children[k]][5] if k in children else 0
        upper=sp.union_all([plans[j] for j in POD.get(k,[])])
        n=ev.get(k,{}).get('attrs',{}).get('num_floors') or round(h/3.1)
        draw(s,g+'/Terraces and windows',p,k,h,low,upper,n)
        note='沿用原图主体标高，依据航片与底图分翼绘制阳台窗带、浅色檐口与屋面设备，层高和颜色估绘。'
        if k=='B1399':note='原图两层商业基座，包含六处住宅上部投影。原标注 1 号楼来自落在基座内的点位，楼号待核。'
        elif k in children:note='沿用底图标高，从原商业基座顶起绘住宅上部，立面及层带估绘。'
        if k=='B2195':note+='东海万豪广场1号楼点位在本轮廓外约 1 米，实际对应关系待核。'
        notes[k]=('粤海住宅与商业街坊',note)
        links[k]=' | '.join([*[v['url'] for v in ev.get(k,{}).get('osm_refs',[])],source(*rows[k][3:5])])
        top=max(max(b.p[1::3])for b in s.groups[g+'/Terraces and windows'].values())
        assert abs(top-h)<.055,(k,top,h)
    stats=garden(s,d,plans)
    stats['building_road_m2']=round(sum(p.intersection(road).area for p in drawn.values()),3)
    stats['overlap_excluding_base_m2']=round(sum(p.intersection(q).area for k,p in drawn.items() for j,q in drawn.items()
           if j>k and children.get(j)!=k and p.intersects(q)),3)
    assert stats['building_road_m2']==stats['site_road_m2']==stats['overlap_excluding_base_m2']==0
    stats.update(groups=groups,heights=HEIGHTS,names=NAMES,sources=links)
    return notes,stats

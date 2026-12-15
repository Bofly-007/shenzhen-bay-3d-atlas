"""Houhai Village, Nanyou B and the housing rows north of Haiyiyuan.

The old map estimates of 5 / 7.2 m are not observed heights. Compare offset
and shadow of each roof family in World Imagery to the seven-storey rows
immediately west. Keep all site names and the smaller unverified sheds.
"""
import math
from shapely.geometry import box
from shapely.affinity import rotate
from atlas2_audit import data
from atlas2_sites import slab, parts, rim
from bay_blocks import Grounds, union, rect, oval
from build_houhai import source
from district_crop import crop_parts
from ground_sites import data as ground
from luen_east_block import crop_ground
from one_bay import panel
from replace_mapped_parts import _array
from yuehai_streets import flat, surface

GROUP='Buildings/Houhai village/'
LAND='Landscape/Houhai village/'
KNOWN=['B%04d'%i for i in [*range(1653,1679),1680,1681,1682,1684,*range(1699,1707),1708,1710]]
# Heights are rounded estimates by group, including roof structures. Dense
# inner lanes have mixed roof offsets, unlike the nearly uniform zigzag rows.
CLUSTERS={
    15:'B0158 B0279 B0280 B0282 B0285 B0286 G0697 G0941',
    18:'B0283 B0284 G0464 G0757 G0995 G1091 G1116 G1138 G1259 G1261',
    21:'B0139 B0140 B0141 B0143 B0144 B0145 B0147 B0148 B0149 B0151 B0152 B0153 B0154 B0156 B0157 B0159 B0249 B0250 B0254 B0255 B0259 B0262 B0266 B0278 G0279 G0298 G0300 G0367 G0385 G0478 G0606 G0654 G0687 G0799 G0818 G0835 G0852 G0896 G0984 G1044 G1086 G1129 G1367',
    24:'B0251 B0252 B0253 B0256 B0257 B0258 B0260 B0261 B0263 B0264 B0265 B0267 B0268 B0269 B0270 B0271 B0272 B0273 B0274 B0275 B0277 G0167 G0178 G0268 G0324 G0372',
    27:'B0276 G0140 G0315',
    30:'B0281'
}
HEIGHTS={k:h for h,codes in CLUSTERS.items() for k in codes.split()}
TARGETS=KNOWN+list(HEIGHTS)
NAMES={}
BLUE='G0140 G0324 G0464 G0654 G0697 G0757 G0818 G1044 G1138 G1259'.split()
BOUNDS=(-2365,-1180,-1880,-545)


def draw(s,g,k,p,h):
    village=k.startswith('G')
    number=int(k[1:])
    paired=267<=number<=277 and not village
    n=round(h/3)
    z=h-(1.95 if village else 1.67)
    tone=('tile','stone','sandstone','wall')[number%4] if village else 'stone' if paired else 'sandstone'
    slab(s,g,tone,p,.25,z)
    # Alternate deep residential bays with narrow stair windows on the returns.
    dz=(z-.47)/n
    for q in parts(p):
        for ring in [q.exterior,*q.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                length=math.dist(a,b)
                if length<2.32:continue
                bays=max(1,round(length/(3 if village else 3.55)))
                for j in range(n):
                    f=.47+j*dz
                    panel(s,g,'Bay2 '+('glaze' if village else 'baywindow'),a,b,
                          f+dz*.26,f+dz*.81,.08,.055,.945)
                    if length>8:
                        panel(s,g,'Bay2 '+('trim' if village else 'frost'),a,b,f+.04,f+.49,
                              .22 if village else .43,.025,.975)
                for i in range(1,bays):
                    w=(.32 if i%3 else .52)/length
                    col='brick' if not village and i%4==0 else tone
                    panel(s,g,'Bay2 '+col,a,b,.47,z,.14,i/bays-w,i/bays+w)
    rim(s,g,p,z,'frost',.25,.64)
    flat(s,g,'soft' if village else 'concrete' if paired else 'wall',p.buffer(-.28),z+.04)
    # Align roof enclosures and awnings to the dominant axis, even on sawtooth blocks.
    axis=p.minimum_rotated_rectangle.exterior.coords
    a,b=max(zip(axis,axis[1:]),key=lambda pair:math.dist(*pair))
    angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
    center=p.centroid.coords[0]
    inside=rotate(p.buffer(-.83,join_style='mitre'),-angle,center)
    x0,y0,x1,y1=inside.bounds
    cells=max(1,round((x1-x0)/(15 if village else 21)))
    for j in range(cells):
        cell=inside.intersection(box(x0+(x1-x0)*j/cells,y0,x0+(x1-x0)*(j+1)/cells,y1))
        if cell.is_empty:continue
        x,y=cell.representative_point().coords[0]
        cap=rect(x,y,6.7 if village else 5.25,4.3).intersection(cell)
        block=rotate(cap,angle,center)
        slab(s,g,'tile',block,z,h-.27)
        slab(s,g,'tinblue' if k in BLUE else 'frost',block,h-.27,h)
        if village or k in ('B0149','B0153','B0266'):
            q=rect(x+3,y-4.35,6,3.55).intersection(cell).difference(cap.buffer(.36))
            slab(s,g,'tin' if k in BLUE else 'clay',rotate(q,angle,center),z+.12,z+.87)
        elif cell.area>92:
            q=rect(x-4,y,1.83,3.05).intersection(cell).difference(cap)
            slab(s,g,'tin',rotate(q,angle,center),z+.08,z+.91)


def courtyards(s,d,plans):
    land=Grounds(s,d,plans,BOUNDS)
    west=box(-2324,-925,-2103,-688)
    village=box(-2108,-929,-1925,-694)
    south=box(-2233,-1074,-1933,-937)
    north=box(-2295,-685,-1917,-585)
    tail=box(-2025,-1147,-1931,-1079)
    clear=union(*(surface(d,k,BOUNDS) for k in ('track','pitch','playground')))
    site=union(west,village,south,north,tail).intersection(land.green).difference(clear)
    beds=union(oval(-2228,-781,113,89),oval(-2160,-888,98,37),oval(-2276,-881,57,48),
               oval(-2216,-643,68,45),oval(-2061,-659,31,33),oval(-2163,-1012,79,58),
               oval(-1957,-1094,30,43),oval(-1976,-1121,42,19),oval(-2089,-981,31,38),
               rect(-2106,-808,17,242),rect(-1944,-829,12,152),rect(-2060,-719,55,11,-8),
               rect(-2134,-701,138,12,-10),rect(-1988,-1013,18,127),rect(-2023,-979,14,69))
    lanes=union(*(rect(x,-797,5.8,242) for x in (-2265,-2182,-2104,-2062,-1956)),
                *(rect(-2209,y,223,4.1) for y in (-900,-880,-853,-816,-778,-733)),
                rect(-2165,-1019,142,4),rect(-2159,-992,5,137),rect(-2014,-994,5,125))
    green=site.intersection(beds).difference(lanes.buffer(.8))
    g=LAND+'Lanes and canopy'
    flat(s,g,'patio',site.difference(green),1.206)
    flat(s,g,'sod',green,1.26)
    flat(s,g,'turf',green.buffer(-1.71,quad_segs=2),1.302)
    land.grove(g,green,531,1.316,627,1.75,3.52)
    return dict(trees=land.planted,garden_m2=round(green.area),site_road_m2=round(site.intersection(land.road).area,3))


def build(s,base,d,plans,rows,replace,skip):
    doc,blob=base
    clean=dict(doc,meshes=[m for m in doc['meshes'] if not m['name'].endswith('/Roof edges and bays')])
    patches=crop_parts(clean,blob,[k for k in TARGETS if k.startswith('B')])
    patches.update(crop_ground(doc,blob,[k for k in TARGETS if k.startswith('G')],'Regional context'))
    for ai,indices in patches.items():
        if ai in replace:
            width=_array(doc,blob,ai).dtype.itemsize*3
            keep={replace[ai][i:i+width] for i in range(0,len(replace[ai]),width)}
            indices=b''.join(indices[i:i+width] for i in range(0,len(indices),width) if indices[i:i+width] in keep)
        replace[ai]=indices
    ev=data('houhai/metric-evidence.json.gz')['records']
    road=surface(d,'road',BOUNDS)
    groups={};notes={};links={};drawn={}
    for k in TARGETS:
        x,y=rows[k][3:5]
        assert x<-1910 and y<-580
        p=drawn[k]=plans[k].difference(road.buffer(.48,quad_segs=3))
        g=groups[k]=next((m['name'] for m in clean['meshes'] if m['name'].startswith('Buildings/Map inventory/'+k+' ')),GROUP+k)
        h=HEIGHTS.get(k,rows[k][5])
        refs=[r['url'] for r in ev.get(k,{}).get('osm_refs',[])]
        if k.startswith('G'):
            old=ground()['buildings'][int(k[1:])-1]
            assert old['height_basis']=='assumed low massing'
            refs.append('https://explore.overturemaps.org/?id='+old['id'])
        if k in KNOWN:
            assert ev[k]['attrs']['num_floors']==7 and h==21
            note='沿用原图七层和 21 米模型高度，按航片补绘院落、墙面分格与屋顶楼梯间。'
        else:
            assert rows[k][5] in (5,7.2)
            note=f'原为通用估高 {rows[k][5]:g} 米。依据航片屋面偏移及邻近七层住宅尺度分组估绘为约 {h} 米，层数和立面细节均未实测。'
        notes[k]=('后海村与南油住宅街坊',note)
        links[k]=' | '.join([*refs,source(x,y)])
        draw(s,g+'/Bays and stair towers',k,p,h)
        top=max(max(b.p[1::3]) for b in s.groups[g+'/Bays and stair towers'].values())
        assert abs(top-h)<.05,(k,h,top)
    stats=courtyards(s,d,plans)
    stats['building_road_m2']=round(sum(p.intersection(road).area for p in drawn.values()),3)
    nearby=[(j,q) for j,q in plans.items() if q.intersects(box(*BOUNDS))]
    stats['building_overlap_m2']=round(sum(p.intersection(q).area for k,p in drawn.items()
        for j,q in nearby if k!=j and p.intersects(q)),3)
    assert stats['building_road_m2']==stats['building_overlap_m2']==stats['site_road_m2']==0,stats
    stats.update(groups=groups,heights=HEIGHTS,names=NAMES,sources=links)
    return notes,stats

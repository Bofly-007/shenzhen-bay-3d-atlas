"""Coastal residential terraces and the two BNU Nanshan school playing fields."""
import shapely as sp
from shapely.geometry import box,Point,LineString
from atlas2_audit import data
from atlas2_sites import slab
from yuehai_homes import draw
from bay_blocks import Grounds,oval
from talent_park import curve
from yuehai_streets import surface,flat
from build_houhai import source
from district_crop import crop_parts
from replace_mapped_parts import _array

TARGETS="""B1444 B1687 B1688 B1689 B1690 B1691 B1692 B1694 B1707 B1709 B1712 B1713
B1714 B1715 B1717 B1718 B1720 B1721 B1722 B1723 B1724 B1725 B1726 B1727
B1912 B1913 B1914 B1915 B1916 B1919 B1920 B1927 B1936 B1937 B1938 B1939
B1940 B1941 B1969 B1978 B1979 B1987 B1988 B1989 B2003 B2004 B2005 B2006
B2007 B2008 B2009 B2010 B2011 B2012 B2013 B2014 B2015 B2016 B2019 B2045
B2046 B2047 B2048 B2049 B2055 B2056 B2057 B2058 B2059 B2060 B2061 B2062
B2113 B2114 B2115 B2116 B2117 B2118 B2119 B2120 B2121 B2122 B2123 B2140
B2141 B2142 B2143 B2156 B2157 B2158 B2159 B2160 B2225 B2226 B2227 B2228
B2229 B2230 B2231 B2232 B2233 B2234 B2235 B2242 B2243 B2244 B2245 B2246
B2247 B2248 B2249 B2250 B2251 B2252 B2332 B2333 B2334 B2347 B2348 B2382
B2383 B2385 B2386 B2403 B2421 B2459 B2460 B2525""".split()
BOUNDS=(-2360,-1240,-1310,-175)

def build(s,base,d,plans,rows,replace,skip):
    doc,blob=base
    clean=dict(doc,meshes=[m for m in doc['meshes'] if not m['name'].endswith('/Roof edges and bays')])
    meshes={m['name'] for m in clean['meshes']}
    generic=[]
    groups={}
    for k in TARGETS:
        name='Buildings/Haiyue residential courts/'+k+' Apartments'
        if name in meshes:
            skip.add(name)
        else:
            generic.append(k)
        groups[k]=next((m for m in meshes if m.startswith('Buildings/Map inventory/'+k+' ')),
                       'Buildings/Coastal residential courts/'+k)
    # Keep the intersection of retained triangles in sectors shared with adjacent edits.
    for ai,ids in crop_parts(clean,blob,generic).items():
        if ai in replace:
            width=_array(doc,blob,ai).dtype.itemsize*3
            keep={replace[ai][i:i+width] for i in range(0,len(replace[ai]),width)}
            ids=b''.join(ids[i:i+width] for i in range(0,len(ids),width) if ids[i:i+width] in keep)
        replace[ai]=ids
    for m,c in [('yhHomeClay','ae826a'),('yhHomeShade','769998'),('yhHomeGlass','6a8c9b')]:
        s.mat('Bay2 '+m,c,.15,.46)
    env=Grounds(s,d,plans,BOUNDS)
    curb=env.road.buffer(.47,quad_segs=3)
    ev=data('houhai/metric-evidence.json.gz')['records']
    notes={};links={};drawn={}
    assert plans['B0364'].covers(plans['B2143']) and ev['B0364']['attrs']['class']=='retail'
    for k in TARGETS:
        p=plans[k].difference(curb)
        if k=='B1444':
            p=p.difference(plans['B1919'].union(plans['B1920']).buffer(.42))
        h=rows[k][5]
        low=rows['B0364'][5] if k=='B2143' else 0
        n=ev.get(k,{}).get('attrs',{}).get('num_floors') or round(h/3.1)
        g=groups[k]+'/Balcony fronts and cores'
        draw(s,g,p,k,h,low,None,n)
        note='沿用原图轮廓与顶标高，按航片和底图细分阳台、侧墙和设备层，立面材质及局部尺寸估绘。'
        if low:note+='上部住宅从原商业基座顶面起绘。'
        if k=='B1444':note='商铺按底图三层细分，转角退让相邻住宅，门窗与檐口估绘。'
        notes[k]=('后海沿海住宅与商业街坊',note)
        links[k]=' | '.join([*[v['url'] for v in ev.get(k,{}).get('osm_refs',[])],source(*rows[k][3:5])])
        drawn[k]=p
        top=max(max(b.p[1::3])for b in s.groups[g].values())
        assert abs(top-h)<.055,(k,top,h)
    stats=garden(s,d,env)
    stats['building_road_m2']=round(sum(p.intersection(env.road).area for p in drawn.values()),3)
    stats['overlap_m2']=round(sum(p.intersection(q).area for k,p in drawn.items()
                         for j,q in drawn.items() if k<j and p.intersects(q)),3)
    assert stats['building_road_m2']==stats['site_road_m2']==stats['overlap_m2']==0
    stats.update(groups=groups,heights={},names={},sources=links)
    return notes,stats


def garden(s,d,env):
    g='Landscape/Coastal residential courts'
    track,pitch,play=[surface(d,k,BOUNDS) for k in ['track','pitch','playground']]
    fields=track.union(pitch).union(play)
    # The western edge of the site adjoins the separate Houhai village treatment.
    beds=sp.union_all([oval(*row) for row in [
        (-1691,-1024,58,27,0),(-1698,-947,44,22,6),(-1574,-1003,27,65,-23),
        (-1526,-967,46,44,4),(-1560,-807,67,26,0),(-1662,-797,29,68,-5),
        (-1587,-749,70,15,0),(-1496,-837,23,108,2),(-1396,-891,20,193,0),
        (-1783,-821,12,109,0),(-1785,-566,52,66,13),(-1832,-592,21,73,13),
        (-1542,-573,49,26,0),(-1483,-596,16,69,0),(-1415,-546,24,73,-8),
        (-1522,-458,27,53,14),(-1462,-371,60,17,-15),(-1407,-377,30,31,0),
        (-1711,-405,13,61,0),(-1764,-322,55,18,0),(-2052,-368,36,88,0),
        (-1996,-326,22,56,0),(-2146,-294,35,37,8),(-2216,-310,16,103,-4),
        (-2228,-468,44,21,0),(-2283,-485,11,78,0),(-2113,-462,26,56,-4),
        (-2022,-222,72,15,0)]])
    lanes=sp.union_all([curve(seq,2).buffer(1.18) for seq in [
        [(-1740,-1031),(-1701,-1018),(-1652,-1033)],
        [(-1594,-1029),(-1550,-984),(-1514,-984),(-1495,-939)],
        [(-1620,-821),(-1576,-794),(-1526,-812)],
        [(-1827,-609),(-1802,-562),(-1752,-537)],
        [(-1573,-571),(-1509,-584),(-1477,-528)],
        [(-2160,-323),(-2129,-298),(-2157,-249)]]])
    site=beds.intersection(env.green).difference(fields.buffer(1.15))
    lawn=site.difference(lanes.buffer(.42))
    flat(s,g,'turf',lawn,1.26)
    flat(s,g,'path',lanes.intersection(site),1.31)
    count=env.grove(g,lawn.buffer(-1.31),890,1.27,882,1.72,3.22)
    for bounds,n in [((-1790,-1220,-1600,-1122),6),((-1690,-675,-1605,-550),4)]:
        loop=max(sp.get_parts(track.intersection(box(*bounds))),key=lambda q:q.area)
        field=max(sp.get_parts(pitch.intersection(box(*bounds))),key=lambda q:q.area)
        inside=sp.Polygon(loop.interiors[0])
        run=loop.intersection(env.free)
        turf=field.intersection(env.free)
        flat(s,g,'court',run,1.34)
        flat(s,g,'sod',turf,1.35)
        for j in range(n+1):
            ink=inside.buffer(.24+j*1.19,quad_segs=3).boundary.buffer(.072)
            flat(s,g,'frost',ink.intersection(run),1.39)
        x,y=field.centroid.coords[0]
        horizontal=n==6
        w,h=(48,31) if horizontal else (12,23)
        middle=LineString([(x,y-h),(x,y+h)] if horizontal else [(x-w,y),(x+w,y)])
        ink=[middle,box(x-w,y-h,x+w,y+h).boundary,Point(x,y).buffer(w*.18 if horizontal else 4).boundary]
        for side in [-1,1]:
            if horizontal:
                ink.append(box(x+side*w,y-19,x+side*(w-15),y+19).boundary)
            else:
                ink.append(box(x-7,y+side*h,x+7,y+side*(h-6)).boundary)
        flat(s,g,'frost',sp.union_all(ink).buffer(.11).intersection(turf),1.4)
    return dict(trees=count,garden_m2=round(lawn.area),tracks=2,
                site_road_m2=round(site.intersection(env.road).area,3))

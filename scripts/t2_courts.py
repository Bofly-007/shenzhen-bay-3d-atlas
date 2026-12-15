"""Lakeside housing courts northwest of Liantai T2. All elevations inferred from imagery."""
import math
import shapely as sp
from shapely.geometry import Polygon,LineString,box
from shapely.affinity import rotate
from atlas2_audit import data
from atlas2_sites import slab,rim,parts
from one_bay import panel
from bay_blocks import Grounds,union,rect
from yuehai_streets import flat
from build_houhai import source
from replace_mapped_parts import crop_parts,_array

HEIGHTS={'B0709':55.,'B0711':13.,'B0712':15.,
         **{'B08'+str(i):h for i,h in enumerate([58.,58.,58.,42.,42.,14.,55.,14.,14.,15.,32.,14.,15.,15.,15.],27)}}
TARGETS=list(HEIGHTS)
GROUP='Buildings/Lakeside courts/'
BOUNDS=(2409,1010,2831,1290)


def roofs(s,g,p,k,h,z):
    # Divide rows into individual roofs in their long-axis coordinates.
    angle=-20 if k in ('B0711','B0712','B0837') or k>='B0834' else 0
    origin=p.centroid.coords[0]
    local=rotate(p,-angle,origin)
    x0,y0,x1,y1=local.bounds
    low=h<20
    n=max(1,round((x1-x0)/(13 if low else 22)))
    if k=='B0832':n=2
    step=(x1-x0)/n
    for i in range(n):
        x=x0+step*i
        region=local.intersection(box(x+.55,y0-1,x+step-.55,y1+1)).buffer(-.55,join_style='mitre')
        for q in parts(region):
            if q.area<32:continue
            c=sp.maximum_inscribed_circle(q,tolerance=.22).coords[0]
            def world(a):return rotate(a,angle,origin)
            if low:
                # Fan each convex roof to a high point, using a set-back pad for irregular ends.
                tile=q.intersection(rect(*c,step-2.4,14))
                if tile.convex_hull.difference(tile).area>.01:
                    tile=rect(*c,8,9).intersection(q)
                tile=max(parts(tile),key=lambda a:a.area)
                if tile.convex_hull.difference(tile).area>.01:tile=sp.maximum_inscribed_circle(q,tolerance=.1).coords[0];tile=rect(*tile,5,5).intersection(q)
                tile=world(tile)
                slab(s,g,'sandstone',tile,z+.04,z+.69)
                apex=tile.centroid.coords[0]
                col=('T2 russet','T2 coffee','T2 tile')[i%3]
                for a,b in zip(tile.exterior.coords,tile.exterior.coords[1:]):
                    s.mesh(g,col,[(*a,z+.69),(*b,z+.69),(*apex,h)],[(0,1,2)])
            else:
                pad=world(q.intersection(rect(*c,11.5,6.5)))
                slab(s,g,'stone',pad,z+.04,h-.39)
                slab(s,g,'edge',pad,h-.39,h-.2)
                for j in range(-2,3):
                    fin=rect(c[0]+j*1.74,c[1],.82,4.2).intersection(q)
                    slab(s,g,'haze',world(fin),h-.2,h)


def draw(s,g,p,k,h):
    low=h<20
    z=h-(3.25 if low else 3.6)
    slab(s,g,'sandstone' if low else 'stone',p,.22,z)
    rim(s,g,p,z,'frost',.35,.58)
    flat(s,g,'earth' if low else 'tile',p.buffer(-.39),z+.06)
    n=round(z/(3.4 if low else 3.12))
    floor=z/n
    for q in parts(p):
        for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
            length=math.dist(a,b)
            if length<2.6:continue
            for j in range(n):
                panel(s,g,'Bay2 baywindow',a,b,(j+.25)*floor,(j+.82)*floor,.06,.04,.96)
                if length>8:panel(s,g,'Bay2 frost',a,b,(j+.08)*floor,(j+.27)*floor,.4,.017,.983)
            nbay=max(1,round(length/3.65))
            for j in range(1,nbay):
                half=(.42 if j%3==0 else .16)/length
                panel(s,g,'Bay2 '+('brick' if j%3==0 else 'stone'),a,b,.25,z,.15,j/nbay-half,j/nbay+half)
    roofs(s,g,p,k,h,z)


def build(s,base,d,plans,rows,replace,skip):
    doc,blob=base
    clean=dict(doc,meshes=[m for m in doc['meshes'] if not m['name'].endswith('/Roof edges and bays')])
    for ai,new in crop_parts(clean,blob,TARGETS).items():
        if ai in replace:
            stride=_array(doc,blob,ai).dtype.itemsize*3
            seen={replace[ai][i:i+stride]for i in range(0,len(replace[ai]),stride)}
            new=b''.join(new[i:i+stride]for i in range(0,len(new),stride)if new[i:i+stride]in seen)
        replace[ai]=new
    for m,c in [('russet','9c6448'),('coffee','805b47'),('tile','ad765e')]:s.mat('T2 '+m,c,.02,.76)
    ev=data('houhai/metric-evidence.json.gz')['records']
    groups={};notes={};links={}
    for k,h in HEIGHTS.items():
        assert rows[k][5]==5
        g=groups[k]=GROUP+k
        draw(s,g,plans[k],k,h)
        top=max(max(b.p[1::3])for b in s.groups[g].values())
        assert abs(top-h)<.04,(k,h,top)
        desc='浅色长楼、阳台分格和屋面机房' if h>=20 else '棕色分段坡顶和浅色外墙'
        if k=='B0711':desc='底图标为幼儿园，'+desc
        notes[k]=('联泰超总湾西北侧临湖街坊',desc+'。原底图为默认 5 米，按航片屋顶投影偏移与邻楼比例估高约 '+str(round(h))+' 米。层数、屋面分段和颜色均为估绘。')
        links[k]=' | '.join([*[v['url']for v in ev.get(k,{}).get('osm_refs',[])],source(*rows[k][3:5])])
    env=Grounds(s,d,plans,BOUNDS)
    zone=Polygon([(2414,1018),(2825,1018),(2825,1142),(2813,1167),(2438,1290),(2414,1285)])
    g='Landscape/Lakeside courts'
    pond=env.ground['pond']
    paths=union(*[LineString(a).buffer(1.75)for a in [
        [(2428,1025),(2428,1209),(2441,1214),(2801,1083)],
        [(2440,1250),(2505,1228),(2793,1126)],
        [(2433,1107),(2476,1107),(2501,1111),(2534,1114),(2550,1110),(2570,1120),(2623,1096),(2672,1098)],
        [(2571,1021),(2573,1080),(2560,1087)],
        [(2449,1058),(2556,1058),(2667,1056),(2710,1056),(2814,1057)]]])
    site=zone.intersection(env.green)
    walks=paths.intersection(site)
    flat(s,g,'path',walks,1.39)
    beds=site.difference(walks.buffer(.6)).difference(pond.buffer(1.25))
    flat(s,g,'garden',beds,1.30)
    flat(s,g,'turf',beds.buffer(-2,quad_segs=2),1.35)
    flat(s,g,'sandstone',pond.buffer(1.04).intersection(site),1.4)
    trees=env.grove(g,beds,604,1.36,218,1.9,4.1)
    built=union(*(plans[k] for k in TARGETS))
    overlap=round(sum(plans[k].area for k in TARGETS)-built.area,3)
    road=round(union(built,site).intersection(env.road).area,3)
    water=round(union(built,site).intersection(pond).area,3)
    assert road==overlap==water==0
    return notes,dict(groups=groups,names={},heights=HEIGHTS,sources=links,trees=trees,garden_m2=round(beds.area),
                      building_road_m2=road,building_overlap_m2=overlap,pond_overlap_m2=water)

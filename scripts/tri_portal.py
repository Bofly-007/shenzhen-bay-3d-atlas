"""Western Binhai portals. Reference: World Imagery 4_2, OpenFreeMap road ends.
Retain the existing sunken grades. Lane widths, canopy heights and screening
are photo estimates. The eastern approaches only share the pavement fix.
"""
from copy import deepcopy
import numpy as np
import shapely as sp
from shapely.ops import substring
from atlas2_audit import ROOT
from build_directory_atlas import combine,read_glb
from city_detail import indexed
from replace_mapped_parts import _array
from scene import Scene
from talent_park import curve
from yuehai_streets import flat
from binhai_gap import GROUP

WORK=ROOT/'dist/tri/portal'
G=GROUP+'West/Surface junction'


def roof(s):
    # Six longitudinal modules. Four alternating rows of light sails stop
    # at the exterior walls. Columns stand on the two outer parapets and median.
    name=GROUP+'West/Lattice sun screen'
    def pt(i,j,h=5.86):
        return (1804+i*9.75,376.44+9.635*j+.094*i,h)
    def beam(a,b,r=.109):
        s.rod(name,'Bay2 Portal rib',a,b,r,6)
    for i in range(7):
        beam(pt(i,0),pt(i,4),.156)
        for j in (0,2,4):
            beam(pt(i,j,.17 if j==2 else 1.45),pt(i,j),.192)
            beam(pt(i,j,4.2),pt(i,j+(.17 if j==0 else -.17)),.117)
    for j in range(5):
        beam(pt(0,j),pt(6,j))
    for i in range(6):
        for j in range(4):
            a,b,c,d=[pt(i+u,j+v,5.98) for u,v in [(0,0),(1,0),(1,1),(0,1)]]
            beam(a,c,.073)
            beam(b,d,.073)
            center=pt(i+.5,j+.5,6.63)
            edges=[(a,b),(b,c),(c,d),(d,a)]
            for k in range(4):
                if (i+j+k)%2:continue
                l,r=edges[k]
                s.mesh(name,'Bay2 Portal sail',[l,r,center],[(0,1,2)])
                beam(l,center,.048)
                beam(r,center,.048)


def surface(s,doc,b,mapping):
    # The two surface links curve around the west headwall and return to
    # the street above the cover. Their end points lie inside existing streets.
    highway=curve([(1560,348.4),(1590,354.7),(1635,359.1),(1678,363.3),
                   (1714,367.9),(1745,368.3),(1810,368.8),(1869,369.3),
                   (1886,372.8),(1898,383.2),(1900,401),(1900,430),
                   (1895,442),(1886,449.9)],1.85)
    turn=curve([(1900,414),(1900.2,428),(1904,441),(1919,450)],1.8)
    spur=curve([(1876,370),(1899,373.1),(1928,379.8),(1959,380.3)],1.8)
    branch=curve([(1900,398),(1905,385),(1917,381.4),(1938,380)],1.8)
    roofed=sp.box(1957.7,376.58,1983.9,384.02)
    carriage=sp.union_all([highway.buffer(4.24),turn.buffer(3.72),spur.buffer(3.72),
                           branch.buffer(3.06),roofed])
    crossings=sp.union_all([sp.box(x-.5,444.15,x+4.12,457.28) for x in (1876.5,1924)])
    rejoin=[]
    # Tight junctions at both ends must have no cross-curb or duplicate asphalt.
    old=[]
    for path,m,p in indexed((doc,b)):
        if m in ('Urban station trim','Urban bus shelter roof'):
            # Keep the existing physical lamp and move it to the back of
            # the sidewalk after the western lane division was corrected.
            ai=p['attributes']['POSITION']
            points=_array(doc,b,ai)
            move=(abs(points[:,0]-1598.4)<1.)&(abs(points[:,2]+355.)<2.)
            if move.any():
                points[move,2]-=5.46
            island=(abs(points[:,0]-1899.1)<1.)&(abs(points[:,2]+443.9)<1.9)
            if island.any():
                points[island,0]+=1.0
                points[island,2]-=2.32
            if move.any() or island.any():
                doc['accessors'][ai].update(min=points.min(0).tolist(),max=points.max(0).tolist())
        if m not in ('Road surface','Bay2 Binhai edge patch 1933','Atlas street curb','Urban lane'):continue
        v=_array(doc,b,p['attributes']['POSITION'])
        ix=_array(doc,b,p['indices']).reshape(-1,3)
        t=v[ix][:,:,[0,2]]*[1,-1]
        eligible=np.where((t[:,:,0].max(1)>1545)&(t[:,:,0].min(1)<1975)&
                          (t[:,:,1].max(1)>331)&(t[:,:,1].min(1)<467))[0]
        if not len(eligible):continue
        geom=sp.polygons(t[eligible])
        if m in ('Road surface','Bay2 Binhai edge patch 1933'):
            old.extend(geom)
            # Re-triangulate only faces touching the junction. Their outside
            # vertices remain unchanged; the new asphalt has no inset seam.
            inside=sp.intersects(carriage,geom)
            if inside.any():
                assert m=='Road surface'
                rejoin.extend(geom[inside])
                keep=np.ones(len(ix),dtype=bool)
                keep[eligible[inside]]=False
                mapping[p['indices']]=ix[keep].tobytes()
        else:
            # Only alter the two intersecting strips. Keep the old peripheral
            # segments on each side rather than dropping a complete long curb.
            zone=carriage.buffer(.12).union(crossings)
            removed=eligible[sp.intersects(zone,geom)]
            if m=='Urban lane':
                removed=removed[t[removed,:,0].mean(1)>1860]
                # Two superimposed sets of old dashes (one following the
                # previous fork) crossed one another on the same road.
                x,y=t[eligible].mean(1).T
                removed=np.union1d(removed,eligible[(x>1547)&(x<1644)&(y<355)&(y>330)])
            if not len(removed):continue
            keep=np.ones(len(ix),dtype=bool)
            keep[removed]=False
            mapping[p['indices']]=ix[keep].tobytes()
            if m=='Atlas street curb':
                for i in removed:
                    h=v[ix[i],1]
                    if np.ptp(h)<1e-6 and h[0]>1.01:
                        cut=sp.Polygon(t[i]).difference(zone)
                        if cut.area>.0001:flat(s,G,'Portal curb',cut,float(h[0]))
    old=sp.union_all(old)
    gaps=carriage.difference(old)
    def draw(mat,poly,z):
        flat(s,G,'Portal '+mat,sp.set_precision(poly,.002),z)
    pavement=sp.union_all([carriage,*rejoin])
    flat(s,G,'Portal road',pavement,1.04)
    foot=carriage.buffer(.37).difference(carriage).difference(old.buffer(.08)).difference(crossings)
    draw('curb',foot,1.115)
    draw('walk',carriage.buffer(1.55).difference(carriage.buffer(.38)).difference(old).difference(crossings),.97)
    for route in (highway,turn,spur,branch):
        for a in np.arange(5,route.length-4,10):
            seg=substring(route,a,a+3.2)
            if seg.distance(old)<7:continue
            if route!=highway and seg.distance(highway)<6.5:continue
            if route==branch and seg.distance(spur)<5:continue
            draw('mark',seg.buffer(.093,cap_style='flat'),1.092)
    for offset in (-1,1):
        lead=curve([(1549,339.3+offset*2.7),(1586,341.4+offset*2.05),
                    (1615,345.6+offset*1.9),(1643.7,348.68+offset*1.78)],2)
        for x in np.arange(1.,lead.length-2.,10.):
            draw('mark',substring(lead,x,x+3.22).buffer(.09,cap_style='flat'),1.095)
    edge=carriage.buffer(-.39).boundary.buffer(.083).difference(old.buffer(2)).difference(roofed.buffer(2.5))
    draw('mark',edge,1.094)
    # Crossing and stop bars on the north street at the two side walks.
    for x in (1876.5,1924):
        for i in range(8):
            draw('mark',sp.box(x,447.3+i*.94,x+3.62,447.74+i*.94),1.106)
    # The white roofed spur visible between the split and the park path.
    for y in (376.68,383.92):
        s.box(G,'Bay2 Portal rib',1969.55,y,1.04,28.3,.35,4.8)
    s.box(G,'Bay2 Portal shadow',1983.35,380.3,1.04,.52,7.04,4.78)
    s.box(G,'Bay2 Portal rib',1969.62,380.3,5.82,28.22,7.65,.37)
    # Extend the walk to the north street and make the western park path
    # join the crossing without turning it into a vehicular lane.
    walk=sp.LineString([(1904.47,425),(1915,425),(1925.7,441),(1925.7,447.68)])
    draw('walk',walk.buffer(1.7,quad_segs=4).union(crossings).difference(carriage).difference(old),1.036)
    assert old.contains(sp.Point(highway.coords[0]))
    assert old.contains(sp.Point(highway.coords[-1]))
    assert old.contains(sp.Point(turn.coords[-1]))
    return round(gaps.area,2)


def apply(doc,b):
    WORK.mkdir(parents=True,exist_ok=True)
    if not isinstance(b,bytearray):
        b=bytearray(b)
    s=Scene()
    for mat,color in [('rib','dddcd6'),('sail','fff9df'),('shadow','30373b'),
                      ('curb','bbbcb6'),('walk','ddd8c4')]:
        s.mat('Bay2 Portal '+mat,color,.06,.79)
    mats=doc['materials']
    road=next(i for i,m in enumerate(mats) if m['name']=='Road surface')
    line=next(i for i,m in enumerate(mats) if m['name']=='Urban lane')
    for mat,idx in [('road',road),('mark',line)]:
        name='Bay2 Portal '+mat
        s.materials[name]=dict(deepcopy(mats[idx]),name=name)
    count=0
    for path,m,p in indexed((doc,b)):
        if not path.startswith((GROUP+'West/Ramp ',GROUP+'East/Ramp ')):continue
        if m=='Bay2 Binhai asphalt':
            p['material']=road
            count+=1
        if m=='Bay2 Binhai stripe':
            p['material']=line
        if path.startswith(GROUP+'West/Ramp ') and m in ('Bay2 Binhai cover','Bay2 Binhai bed'):
            p['material']=next(i for i,t in enumerate(mats)if t['name']=='Bay2 Binhai portal')
    assert count==8
    mapping={}
    area=surface(s,doc,b,mapping)
    roof(s)
    path=WORK/'portal.glb'
    stats=s.save(path)
    out,blob=combine((doc,b),read_glb(path),mapping,replace_paths=set())
    out['extras']['portalPhotoReview']=dict(approaches=count,newWestRoadM2=area,
        mesh=stats,source='https://www.arcgis.com/home/webmap/viewer.html?center=113.9641,22.5228&level=19&basemap=satellite',
        estimate='影像日期未核实，西侧地面辅路、入口遮光棚及支路雨棚尺寸估绘。东侧仅改路面和标线材质。')
    return out,blob

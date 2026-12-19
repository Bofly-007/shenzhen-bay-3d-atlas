"""Baidu courtyard, street interface and six individually selectable annexes."""
from math import dist, sin, cos, tau
import numpy as np
import shapely as sp
from shapely import Polygon, Point, LineString, box
from atlas2_audit import ROOT, MODEL, read_glb
from replace_mapped_parts import _array

PODS = ('B1489','B1490','B1491','B1492','B1493','B1494')
G = 'Landscape/Baidu garden/'
VIEW = 'https://www.arcgis.com/home/webmap/viewer.html?center=113.9382,22.5278&level=19&basemap=satellite'
PHOTOS = ['https://images.skyscrapercenter.com/thumbs/'+i+'_500x650.jpg'
          for i in ('76631','76634','76638','82312')]
NORTH = ['https://images.skyscrapercenter.com/building/rongchao-headquarters-tower_terri-meyer-boake1.jpg',
         'https://gips1.baidu.com/it/u=2307424024,2383726748&fm=3074&app=3074&f=JPEG']


def streets():
    # Use the delivered triangles, including their bevels, instead of
    # buffering centre lines. Only retain the local 240 x 200 m crop.
    doc,blob=read_glb(ROOT/'dist/four/edition'/MODEL)
    masks={'Road surface':[], 'Park footpaths':[], 'Atlas street curb':[],
           'Atlas street walk':[], 'Atlas trunks':[]}
    limit=box(-935,873,-695,1068)
    for mesh in doc['meshes']:
        if not mesh['name'].startswith(('Streets/','Landscape/')):
            continue
        for p in mesh['primitives']:
            material=doc['materials'][p['material']]['name']
            if material not in masks:continue
            k=p['attributes']['POSITION']
            a=doc['accessors'][k]
            if a['min'][0]>-695 or a['max'][0]<-935 or -a['max'][2]>1068 or -a['min'][2]<873:
                continue
            v=_array(doc,blob,k)
            t=v[_array(doc,blob,p['indices']).reshape(-1,3)]
            q=t[(t[:,:,0].min(1)<-695)&(t[:,:,0].max(1)>-935)&
                (-t[:,:,2].min(1)>873)&(-t[:,:,2].max(1)<1068)]
            xy=q[:,:,[0,2]]*[1,-1]
            if material=='Atlas trunks':
                masks[material].extend(sp.points(xy.mean(1)))
            else:
                triangles=sp.polygons(xy)
                masks[material].extend(triangles[sp.area(triangles)>.0001])
    masks={m:sp.union_all(t).intersection(limit) for m,t in masks.items()}
    roads=sp.union_all([masks['Road surface'],masks['Atlas street curb']])
    paths=sp.union_all([masks['Park footpaths'],masks['Atlas street walk']])
    assert roads.area>5000 and paths.area>500
    return roads,paths,masks['Atlas trunks']


def build(s,e):
    roads,paths,trees=streets()
    plans={k:Polygon(e['footprints'][k][0]) for k in PODS+(
        'B2726','B2710','B2740','B2903','B2904','B2914','G0443','G2084')}
    towers=sp.union_all([p for k,p in plans.items() if k not in PODS])
    pale,rail,bead,frame,shade,wall,slate,paving,sand,lawn,bed,bark,leaves,fern,moss=[
        s.mat('Baidu court / '+label,col,.06,.58) for label,col in [
            ('Light metal','e3e1d7'),('Grey rail','b5bdbc'),('Seam','566b74'),
            ('Satin screen','cccdc7'),('Recess','394e5b'),('Annex pane','678495'),
            ('Upper slab','8e9290'),('Plaza','c7c1b3'),('Path','ddcfb3'),
            ('Meadow','9eac79'),('Low planting','7e995d'),('Trunk','736149'),
            ('Canopy','548054'),('Mid tone','6f915b'),('Light leaf','83a265')]]

    def pieces(p):
        for q in sp.get_parts(p):
            if q.geom_type=='Polygon' and q.area>.015:yield q

    def flat(g,m,p,z):
        for q in pieces(sp.set_precision(p,.008)):
            for tri in sp.get_parts(sp.constrained_delaunay_triangles(q)):
                if tri.area<.00008: continue
                pts=list(sp.orient_polygons(tri).exterior.coords[:-1])
                s.mesh(g,m,[(x,y,z)for x,y in pts],[(0,1,2)])

    def slab(g,m,p,z,h):
        for q in pieces(p):
            assert not q.interiors
            s.prism(g,m,list(q.exterior.coords[:-1]),z,h)

    def edges(p):
        for q in pieces(p):
            pts=list(sp.orient_polygons(q).exterior.coords)
            for a,b in zip(pts,pts[1:]):
                if dist(a,b)>.08:yield a,b,dist(a,b)

    def wall_strip(g,m,a,b,lo,hi,offset=0,u=0,v=1):
        L=dist(a,b)
        dx,dy=b[0]-a[0],b[1]-a[1]
        def pt(t,z):
            return a[0]+dx*t+dy*offset/L,a[1]+dy*t-dx*offset/L,z
        s.mesh(g,m,[pt(u,lo),pt(v,lo),pt(v,hi),pt(u,hi)],[(0,1,2,3)])

    def tree(g,x,y,z,r,seq):
        h=r*2.16
        s.rod(g,bark,(x,y,z-.08),(x,y,z+h*.62),min(.19,r*.071),6)
        verts=[(x,y,z+h)]
        faces=[]
        for layer,(f,t) in enumerate(((.69,.88),(1,.63),(.68,.39))):
            for i in range(7):
                a=(i+layer*.38)*tau/7+seq*.73
                d=r*f*(1+.081*sin(seq+3*i))
                verts.append((x+d*cos(a),y+d*sin(a),z+h*(t+.051*cos(seq+i*2))))
        verts.append((x,y,z+h*.29))
        for i in range(7):
            a,b=1+i,1+(i+1)%7
            faces.extend([(0,a,b),(a,a+7,b+7,b),(a+7,a+14,b+14,b+7),(22,b+14,a+14)])
        s.mesh(g,(leaves,fern,moss,fern,leaves)[seq%5],verts,faces)

    report={}
    for k in PODS:
        group=e['revisionProjects'][k]+'/'
        north=k in PODS[3:]
        p=plans[k].buffer(-.13,join_style=2).difference(towers.buffer(.18))
        # Keep shared tower outlines free. Stone and glass at street level,
        # a light perforated screen at the two Baidu upper storeys.
        body=p.buffer(-.38,join_style=2)
        g=group+'Gallery'
        slab(g,shade,body,.108,10.64)
        for a,b,L in edges(body):
            exposed=LineString([a,b]).interpolate(.5,normalized=True).distance(towers)>1.1
            if not exposed or L<1.65:continue
            n=max(1,round(L/1.78))
            wall_strip(g,wall,a,b,.86,4.36,.025)
            for j in range(n):
                wall_strip(g,rail,a,b,.85,4.36,.089,j/n,(j+.066)/n)
            wall_strip(g,pale,a,b,4.36,4.73,.21)
            if north:
                for lo in (4.73,7.69):
                    wall_strip(g,wall,a,b,lo,lo+2.48,.023)
                    wall_strip(g,bead,a,b,lo+2.48,lo+2.96,.04)
                    for j in range(n):
                        wall_strip(g,rail,a,b,lo,lo+2.96,.075,j/n,(j+.074)/n)
            else:
                wall_strip(g,frame,a,b,4.73,10.64,.081)
                for j in range(9):
                    h=5.01+j*.62
                    wall_strip(g,rail,a,b,h,h+.174,.117)
                for j in range(n):
                    wall_strip(g,pale,a,b,4.73,10.64,.14,j/n,(j+.137)/n)
        g=group+'Cover'
        slab(g,slate,p,10.64,10.98)
        for a,b,L in edges(p):
            wall_strip(g,pale,a,b,10.94,12)
            wall_strip(g,rail,a,b,10.99,12,-.19)
            dx,dy=(b[0]-a[0])/L,(b[1]-a[1])/L
            s.mesh(g,pale,[(*a,12),(*b,12),(b[0]-.19*dy,b[1]+.19*dx,12),
                            (a[0]-.19*dy,a[1]+.19*dx,12)],[(0,1,2,3)])
        deck=p.buffer(-.36,join_style=2)
        flat(g,paving if not north else slate,deck,11.008)
        if k in ('B1489','B1490'):
            planted=(Polygon([(-847,897),(-832,897),(-832,915),(-839,921),(-847,906)])
                     if k=='B1490' else Polygon([(-737,900),(-718,911),(-726,913),(-741,907)]))
            garden=planted.intersection(deck.buffer(-.58))
            flat(g,bed,garden,11.062)
            flat(g,lawn,garden.buffer(-.82),11.115)
        if k=='B1491':
            # Pale diagonal cover above the east tower approach.
            strip=LineString([(-763,923),(-747,906)]).buffer(3.98,cap_style=2).intersection(deck)
            slab(g,pale,strip,11.008,11.26)
        report[k]=dict(sources=[VIEW]+(NORTH if north else PHOTOS),
            description=('北楼附属翼，沿原有切角边线绘制竖梃和分层横窗。' if north else
                         '百度裙房下层退入玻璃，上层浅色分格围护。独立保留塔楼开口。'),
            roof=('遮挡区沿用低平轮廓及浅色压顶。' if north else
                  '沿航片可见折边和露台调整铺装及边框，绿化位置按可见屋面估绘。'),
            estimate='保留原 12 米标高。航片和楼群照片未覆盖所有立面，后侧、屋面内部和开窗分格估绘。')

    # Lawn boundaries follow visible areas between canopy clusters. The
    # actual OFM path loop and the access lane stay in place at full width.
    blocked=sp.union_all([roads.buffer(.28),paths.buffer(.065),sp.union_all(list(plans.values())).buffer(.54)])
    meadow=Polygon([(-822,950),(-817,965),(-802,974),(-787,971),(-769,965),(-763,950),
                     (-768,928),(-747,899),(-751,885),(-771,882),(-797,883),(-806,893),
                     (-806,914),(-810,926)]).difference(blocked)
    g=G+'Three tower forecourt'
    flat(g,lawn,meadow,.876)
    # Smaller patches at the visible road shoulders, avoiding the northern
    # backdrop and the central entrance of the headquarters tower.
    belts=[LineString(line).buffer(w,quad_segs=5) for line,w in [
        ([(-923,927),(-923,951),(-912,962),(-885,971),(-863,982)],3.8),
        ([(-864,973),(-843,963),(-841,946),(-837,936)],3.4),
        ([(-834,985),(-819,992),(-812,989)],2.8),
        ([(-784,982),(-773,979),(-764,981)],2.4),
        ([(-765,951),(-767,937),(-773,924),(-780,912)],3.1),
        ([(-795,891),(-776,889),(-758,892)],2.9),
        ([(-723,994),(-717,985),(-708,974)],2.5),
        ([(-821,893),(-821,909),(-826,924)],2.1),
        ([(-815,1019),(-827,1008),(-835,996)],2.4),
        ([(-739,1000),(-749,989)],2.3)]]
    belt=sp.union_all(belts).difference(blocked)
    flat(g,bed,belt,.926)
    # Existing path and curb elevations are 0.89 and 1.12. Keep the
    # secondary link inside the planted area and stop at the existing path.
    walk=LineString([(-798.3,892),(-792,893),(-787,899),(-779,903),
                     (-776,909),(-777,916),(-782.8,922.7)])
    trail=walk.buffer(1.05,quad_segs=5).difference(blocked)
    flat(g,sand,trail,.948)
    door=Polygon([(-816,991),(-808,986),(-794,984),(-781,983),
                  (-768,986),(-761,993),(-780,993),(-806,994)])
    plaza=door.difference(blocked).difference(belt.buffer(.11))
    flat(g,paving,plaza,.91)
    # Centres picked along the visible wooded margins. Leave both the
    # photographed clearing and the existing specimen trees undisturbed.
    places=[
        (-921,931,3),(-923,940,3.8),(-922,949,3.4),(-916,959,3.3),(-904,965,3.6),
        (-896,968,3.4),(-886,970,3.6),(-879,974,3.1),(-870,978,3.2),(-862,982,3.6),
        (-858,970,2.5),(-845,963,2.8),(-841,957,3.5),(-840,948,3.3),(-837,937,3),
        (-833,985,2.9),(-825,990,2.7),(-815,990,2.4),(-784,982,2.6),(-773,980,2.6),
        (-765,982,2.4),(-794,965,3.6),(-807,966,3.2),(-810,956,3.2),(-812,946,3.3),
        (-819,951,3.6),(-806,926,3.4),(-801,922,2.6),(-804,915,2.9),(-804,906,2.6),
        (-805,898,2.8),(-791,925,2.6),(-786,929,2.9),(-788,950,3.2),(-777,950,3.1),
        (-770,958,3.3),(-767,949,3.4),(-767,940,3.8),(-769,932,3.2),(-772,925,3.7),
        (-776,919,3.5),(-782,912,2.6),(-791,910,3),(-787,904,2.9),(-795,889,2.8),
        (-788,890,2.7),(-774,889,2.9),(-762,891,2.6),(-755,894,2.3),(-725,994,2.4),
        (-716,984,2.8),(-708,975,2.6),(-822,901,2),(-821,910,2.2),(-825,923,2.6),
        (-817,1017,2.4),(-826,1009,2.2),(-836,996,2.4),(-740,999,2.4),(-748,990,2.5)]
    existing=trees.buffer(2.4).union(trail.buffer(.63))
    crowns=sp.union_all(list(plans.values())).union(roads)
    count=0
    for j,(x,y,r) in enumerate(places):
        pt=Point(x,y)
        if existing.intersects(pt) or pt.distance(blocked)<.59:continue
        z=.926 if belt.contains(pt) else .876 if meadow.contains(pt) else None
        if z is None:continue
        r=min(r,pt.distance(crowns)*.91)
        if r<1.32:continue
        tree(G+'Tree clusters',x,y,z,r,j)
        count+=1
    assert count>=30
    return report

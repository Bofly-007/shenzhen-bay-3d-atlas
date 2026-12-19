"""Baidu International, Shenzhen. Paired towers and three selectable garden cuts.

35363/82313 and 23614/76632, 76635, 76641 and 76631 give the two very
different elevations. The parapet heights follow the atlas inventory.
"""
from math import dist
from shapely import Polygon, box, orient_polygons


MAIN = ('B2726', 'B2740')


def sources(west):
    serial = (82312,82313) if west else (76632,76635,76631,76641,76638,38866)
    atlas = '35363' if west else '23614'
    centre = '113.937349,22.527526' if west else '113.938877,22.527627'
    return ['https://www.skyscrapercenter.com/building/x/'+atlas,
            'https://www.arcgis.com/home/webmap/viewer.html?center='+centre+'&level=19&basemap=satellite',
            *(f'https://images.skyscrapercenter.com/thumbs/{i}_500x650.jpg' for i in serial)]


def build(s,e):
    rows = {r[0]:r for r in e['cityIndex']}
    paths = e['revisionProjects']
    report = {}
    glass, inner, floor, silver, face, shade, veil, paving, rail, crown, roof, plant, louvers = [
        s.mat('Baidu towers / '+m,c,t,r) for m,c,t,r in [
            ('Office glass','587688',.15,.35), ('Inner pane','365462',.12,.37),
            ('Spandrel','496677',.12,.38), ('Transom','b6c6c8',.14,.41),
            ('Pale framing','dde3df',.12,.42), ('Soffit','7b7f80',.05,.59),
            ('Court shade','293d4b',.08,.47), ('Timber deck','845e49',.05,.66),
            ('Laminated parapet','799a9e',.20,.31), ('Crown pane','8da6b1',.21,.37),
            ('Roof deck','aea99c',.05,.70), ('Service walls','cfcbc0',.08,.56),
            ('Slats','5d6768',.11,.54)]]

    def poly(k):
        return Polygon(e['footprints'][k][0])

    def perimeter(p):
        ring = list(orient_polygons(p).exterior.coords)
        for a,b in zip(ring,ring[1:]):
            yield a,b,dist(a,b)

    def quad(g,m,*v):
        s.mesh(g,m,v,[(0,1,2,3)])

    def slab(g,m,p,z,h):
        s.prism(g,m,list(p.exterior.coords[:-1]),z,h)

    def curtain(g,a,b,z,h,count,m,frame,step=2.0):
        L = dist(a,b)
        dx,dy = (b[0]-a[0])/L,(b[1]-a[1])/L
        def pos(u,y,r):
            return a[0]+u*dx+dy*r,a[1]+u*dy-dx*r,y
        def panel(material,lo,hi,r,x=0,X=L):
            quad(g,material,pos(x,lo,r),pos(X,lo,r),pos(X,hi,r),pos(x,hi,r))
        # The intermediate rail is slightly thinner than the shelf at each
        # floor. Glass panels and spandrels occupy disjoint vertical strips.
        for j in range(count):
            lo,hi = z+(h-z)*j/count,z+(h-z)*(j+1)/count
            panel(floor if m==glass else m,lo,lo+.49,0)
            panel(m,lo+.49,hi,0)
            panel(frame,lo,lo+.126,.065)
            panel(silver,(lo+hi)/2,(lo+hi)/2+.091,.065)
        panel(frame,h-.14,h,.066)
        cols = max(1,round(L/step))
        for j in range(cols+1):
            x = L*j/cols
            p,q = max(0,x-.066),min(L,x+.066)
            panel(frame,z,h,.15,p,q)
            for u in (p,q):
                quad(g,silver,pos(u,z,0),pos(u,z,.15),pos(u,h,.15),pos(u,h,0))

    def ground(k,p,base):
        g = paths[k]+'/Lobby'
        lobby = p.buffer(-2.2,join_style=2)
        slab(g,inner,lobby,.14,base-.44)
        slab(g,shade,p.buffer(-.23,join_style=2),base-.44,base)
        for a,b,L in perimeter(lobby):
            dx,dy = (b[0]-a[0])/L,(b[1]-a[1])/L
            def point(t,z,r):
                return a[0]+t*dx+r*dy,a[1]+t*dy-r*dx,z
            def strip(m,u,v,z,h,r):
                quad(g,m,point(u,z,r),point(v,z,r),point(v,h,r),point(u,h,r))
            for z in (1.1,4.2,base-1.5):
                strip(silver,0,L,z,z+.12,.086)
            bays=max(1,round(L/2.1))
            for i in range(bays):
                x=L*i/bays
                strip(silver,x,x+.1,.2,base-.45,.094)
            if L<15:continue
            # Paired recessed leaves. Door locations and widths are estimates.
            for side in (-1,1):
                u,v=sorted([L*.5,L*.5+side*1.49])
                strip(veil,u,v,.87,4.15,.15)
                strip(face,u,u+.07,.87,4.15,.19)
                strip(face,v-.07,v,.87,4.15,.19)
                x=L*.5+side*.19
                strip(silver,x-.035,x+.035,1.66,2.88,.2)
            count=max(2,round(L/8.4))
            for i in range(count):
                t=(i+.5)*L/count
                if abs(t-L/2)<2:continue
                pts=[point(t+x,0,y)[:2] for x,y in [(-.54,.46),(.54,.46),(.54,1.53),(-.54,1.53)]]
                if p.contains(Polygon(pts)):s.prism(g,plant,pts,.13,base-.44)

    def parapet(k,p,z,h):
        g=paths[k]+'/Roof'
        slab(g,roof,p,z-.15,z+.08)
        # The stepped garden openings penetrate the roof. The central
        # equipment area and roof fields stop within this same outline.
        for a,b,L in perimeter(p):
            curtain(g,a,b,z+.08,h,2 if h-z<10 else 3,crown,face)
            dx,dy=(b[0]-a[0])/L,(b[1]-a[1])/L
            def pt(u,r,alt):
                return a[0]+u*dx-r*dy,a[1]+u*dy+r*dx,alt
            quad(g,face,pt(0,0,h),pt(L,0,h),pt(L,.45,h),pt(0,.45,h))
            spans=max(1,round(L/6.4))
            for i in range(spans):
                v=(i+.5)*L/spans
                s.rod(g,face,pt(v,.11,h-.28),pt(v,2.57,z+.08),.134,5)

        if k=='B2726':
            # West roof: U-shaped service ring and open central yard.
            units=[(-911,903,-883,910),(-911,914,-904,936),
                   (-910,939,-898,944),(-897,942,-882,947)]
            fields=[(-901,914,-881,934)]
        else:
            units=[(-750,952,-731,959),(-729,952,-716,959),
                   (-749,919,-738,926),(-735,922,-717,931),(-739,936,-735,946)]
            fields=[(-732,935,-721,947)]
        for i,coords in enumerate(units):
            body=box(*coords).intersection(p.buffer(-3.65,join_style=2))
            assert body.area>10 and body.geom_type=='Polygon'
            head=z+3.38+i%2*1.05
            slab(g,plant,body,z+.08,head)
            inset=body.buffer(-.45,join_style=2)
            if inset.area>3:
                slab(g,shade,inset,head,head+.07)
                # Recessed screening follows the long edge of each unit.
                x,y,X,Y=inset.bounds
                for j in range(1,6):
                    if X-x>Y-y:
                        mid=y+(Y-y)*j/6
                        blade=box(x,mid-.068,X,mid+.068)
                    else:
                        mid=x+(X-x)*j/6
                        blade=box(mid-.068,y,mid+.068,Y)
                    q=blade.intersection(inset)
                    if q.geom_type=='Polygon' and q.area>.02:
                        slab(g,silver,q,head+.07,head+.15)
        for l,b,r,t in fields:
            q=box(l,b,r,t)
            assert p.contains(q)
            slab(g,roof if k=='B2726' else louvers,q,z+.08,z+.24)
            if k=='B2740':
                for i in range(1,5):
                    y=b+(t-b)*i/5
                    s.box(g,silver,(l+r)/2,y,z+.24,r-l,.15,.1)

    def court(k):
        g=paths[k]+'/Recess'
        # (left, right) here refer to the exterior and the back wall.
        # In plan one local axis is depth, the second runs south to north.
        p=e['footprints'][k][0]
        sw,se,ne,nw=[p[i] for i in {'B2710':(2,1,0,3),'B2903':(3,0,1,2),
                                   'B2904':(0,3,2,1)}[k]]
        def pt(u,v,z):
            return tuple((1-v)*((1-u)*sw[j]+u*se[j])+v*((1-u)*nw[j]+u*ne[j])
                         for j in (0,1))+(z,)
        def side(m,u,v,U,V,z,h,Z,H):
            quad(g,m,pt(u,v,z),pt(U,V,Z),pt(U,V,H),pt(u,v,h))
        def plate(l,r,a,b,lo,hi,t,material):
            # Planar landings on both ends, a true open slot to the rear.
            for z,h,m in [(lo-t,hi-t,shade),(lo,hi,material)]:
                quad(g,m,pt(l,a,z),pt(r,a,z),pt(r,b,h),pt(l,b,h))
            side(face,l,a,l,b,lo-t,lo,hi-t,hi)
            side(shade,r,a,r,b,lo-t,lo,hi-t,hi)
            if a>0:side(face,l,a,r,a,lo-t,lo,lo-t,lo)
            if b<1:side(face,r,b,l,b,hi-t,hi,hi-t,hi)
        def guard(u,a,b,lo,hi):
            side(rail,u,a,u,b,lo,lo+1.09,hi,hi+1.09)
            s.rod(g,silver,pt(u,a,lo+1.09),pt(u,b,hi+1.09),.05,4)
            count=max(1,round((b-a)*9))
            for j in range(count):
                v=a+(b-a)*j/count
                z=lo+(hi-lo)*j/count
                s.rod(g,shade,pt(u,v,z),pt(u,v,z+1.06),.036,4)
        def shift(v,V,z,h):
            # Closed glass box shifting one two-bay module into the cut.
            plate(.006,.993,v,V,z,z,.31,shade)
            plate(.006,.993,v,V,h,h,.26,face)
            for a,b in [((.006,v),(.006,V)),((.006,V if v==0 else v),(.993,V if v==0 else v))]:
                x,y=pt(*a,0)[:2],pt(*b,0)[:2]
                # Grid returns are kept inside this component's footprint.
                side(glass,*a,*b,z,h,z,h)
                for i in range(1,max(2,round((h-z)/2.0))):
                    elev=z+i*(h-z)/round((h-z)/2.0)
                    du,dv=(-.003,0) if a[0]==b[0] else (0,.002 if v==0 else -.002)
                    side(silver,a[0]+du,a[1]+dv,b[0]+du,b[1]+dv,elev,elev+.09,elev,elev+.09)
                n=max(1,round(dist(x,y)/2))
                for i in range(n+1):
                    u=a[0]+(b[0]-a[0])*i/n
                    w=a[1]+(b[1]-a[1])*i/n
                    s.rod(g,face,pt(u,w,z),pt(u,w,h),.08,4)
        if k=='B2904':
            # This side shows a perforated back and offset horizontal
            # shelves only, in contrast to the west-facing garden stairs.
            for i in range(8):
                a=13+i*(180-13)/8
                b=13+(i+1)*(180-13)/8
                v,V=((0,.26) if i%2 else (.74,1))
                shift(v,V,a,b)
                if i%2:
                    plate(.01,.995,.26,1,a,a,.65,shade)
            return

        # West tower: four sloping terraces alternating with flat shelves.
        # East tower: eight stair terraces and four full-depth landings.
        west=k=='B2710'
        n=4 if west else 8
        rise=4.13
        top=rows[k][5]-1.14
        stride=(top-rise-17.25)/(n-1)
        for i in range(n):
            z=17.25+i*stride
            if i:
                floor_z=z-stride*.42
                if west or i%2:
                    plate(.003,.998,0,1,floor_z,floor_z,1.07,paving)
                    guard(.011,0,1,floor_z,floor_z)
            l=.14 if i%2==0 else 0
            r=.86 if i%2 else 1
            a=l+.16
            b=r-.16
            if i<n-1:
                v,V=(0,.14) if l else (.86,1)
                lo=12.65 if i==0 else z-stride*.42
                hi=z+stride*.58-1.07 if (west or not i%2) else z+stride*.45
                shift(v,V,lo,hi)
            else:
                l,r=0,1
                a,b=.17,.83
            for v,V,lo,hi in [(l,a,z,z),(a,b,z,z+rise),(b,r,z+rise,z+rise)]:
                plate(.012,.33,v,V,lo,hi,1.06,paving)
                guard(.018,v,V,lo,hi)
            for v,V,alt in [(l,a,z),(b,r,z+rise)]:
                plate(.33,.999,v,V,alt,alt,1.06,paving)
            # The rear flights are visible through the void in 82313.
            for j in range(23):
                v=a+(b-a)*j/23
                V=a+(b-a)*(j+1)/23
                zt=z+(j+1)*rise/23
                plate(.33,.5,v,V,zt,zt,.28,paving)
            guard(.497,a,b,z,z+rise)

    for k in MAIN:
        west=k=='B2726'
        p=poly(k)
        h=rows[k][5]
        assert h==(150 if west else 189.3)
        skin=p.buffer(-.175,join_style=2)
        cap=h-(8.1 if west else 10.2)
        ground(k,p,7.55)
        for a,b,L in perimeter(skin):
            # Recessed rear wall remains darker than the outer squares.
            recessed=(west and a[0]<-875 and b[0]<-875 and a[0]>-880) or (
                not west and min(a[0],b[0])>-746 and max(a[0],b[0])<-716)
            curtain(paths[k]+'/Facade',a,b,7.55,cap,32 if west else 42,
                    inner if recessed else glass,silver if recessed else face,2.05)
        parapet(k,skin,cap,h)
        report[k]=dict(sources=sources(west),
            description=('西塔东向通高凹口、四组折板露台和内退首层。' if west else
                         '东塔两面分别为交错敞廊和窄侧错位开口，方格幕墙与柱下退台。'),
            roof=('U 形内退设备层和开敞天井。' if west else '按航片分隔南北机房、中央格栅及周边透光屏。'),
            estimate='未实测层高、幕墙间距、门位和设备。首层柱廊依局部照片估绘。')
    for k in ('B2710','B2903','B2904'):
        court(k)
        report[k]=dict(sources=sources(k=='B2710'),
                       description=('东向凹口退进玻璃和交错平挑板。' if k=='B2904' else
                                    '按实景重做内退空中花园、水平落台、斜向梯段和玻璃护栏。'),
                       roof='上方敞开，保留塔冠缺口。',
                       estimate='逐层平台标高、开间和退进尺寸估绘。')
    return report

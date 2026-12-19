"""Infore Center, B2877. South elevation by Infore, close-ups of the frame and head."""
from math import dist, hypot
from shapely import Polygon, orient_polygons

SOURCES = [
    'https://map.baidu.com/poi/642b048a5dcb7fe3de1e52e6',
    'https://www.inforeenviro.com/news/index635.html',
    'https://www.inforeenviro.com/vancheerfile/Images/2022/7/2022070115482960.jpg',
    'https://q6.itc.cn/images01/20240114/8ea232829bb944279fb88ea4f8d58ba8.jpeg',
    'https://q9.itc.cn/images01/20240122/1d1c13b38ae345878ef8454c9a5b8493.jpeg',
    'https://m.163.com/dy/article/KHUGE26U0556GRXO.html',
    'https://www.arcgis.com/home/webmap/viewer.html?center=113.934683,22.525297&level=20&basemap=satellite'
]


def build(s,e):
    key='B2877'
    path=e['revisionProjects'][key]+'/'
    footprint=Polygon(e['footprints'][key][0])
    rings=path+'Storey beams'
    fins=path+'Variable diagonal ribs'
    panes=path+'Recessed curtain wall'
    lobby=path+'South entrance'
    roof=path+'Screened plant court'
    glass, shade, frame, edge, seam, cap, deck, plant, stone = [
        s.mat('Infore / '+name,color,metal,rough) for name,color,metal,rough in [
            ('Vision glass','68879a',.16,.32),('Recesses','345267',.16,.33),
            ('Pale aluminium','d3d5cf',.14,.44),('Frame returns','788c95',.22,.43),
            ('Gaskets','273f4c',.08,.52),('Roof edge','bfc7c8',.11,.52),
            ('Maintenance court','737b79',.05,.71),('Plant screen','a0a5a2',.09,.58),
            ('Entrance stone','d5cabc',.06,.64)]]

    def polygon(inset):
        return list(orient_polygons(footprint.buffer(-inset,join_style='mitre')).exterior.coords)[:-1]

    def face(group,m,*points):
        s.mesh(group,m,points,[tuple(range(len(points)))])

    def wall(a,b):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=hypot(dx,dy)
        def xyz(u,z,d=0):
            return a[0]+dx*u+dy/length*d,a[1]+dy*u-dx/length*d,z
        def band(g,m,l,r,z,h,d):
            face(g,m,xyz(l,z,d),xyz(r,z,d),xyz(r,h,d),xyz(l,h,d))
        def girder(g,m,l,r,z,h,w,depth,start=.018):
            # The alternating stems stop at each horizontal beam. No two
            # diagonal strips cross through the middle of a window.
            dw=w*.5/length
            points=[xyz(t+side*dw,y,d) for d in (start,depth)
                    for t,y in ((l,z),(r,h)) for side in (-1,1)]
            s.mesh(g,m,points,[(4,5,7,6)])
            s.mesh(g,edge,points,[(0,4,6,2),(1,3,7,5),(2,6,7,3),(0,1,5,4)])
        def belt(g,z,h,d,m=frame):
            band(g,m,0,1,z,h,d)
            for t in [z,h]:
                face(g,edge,xyz(0,t),xyz(1,t),xyz(1,t,d),xyz(0,t,d))
        return xyz,band,girder,belt

    # A dark, open band separates the stepped upper wall on the east side.
    # The south photograph shows the change in inclination travelling across
    # successive rows, with the bottom right converging first into triangles.
    base,split=6.5,79.35
    outlines=[]
    for shift in (0,2.05):
        outline=polygon(.78)
        outline=[(x-shift if x>-1150 else x,y) for x,y in outline]
        outlines.append(outline)
    for level,(bottom,top,rows) in enumerate(((base,split,17),(split+2.93,130.,11))):
        line=outlines[level]
        for a,b in zip(line,line[1:]+line[:1]):
            pos,band,stem,belt=wall(a,b)
            length=dist(a,b)
            n=12 if length<40 else 14
            south=b[0]-a[0]>28
            east=b[1]-a[1]>30
            band(panes,glass,0,1,bottom,top,0)
            for side in (0,1):
                stem(fins,edge,side,side,bottom,top,.17,.27)
            for j in range(1,2*n):
                band(panes,seam,(j-.021)/2/n,(j+.021)/2/n,bottom,top,.026)
            def anchor(i,row):
                x=i/n
                # Blend near-vertical and zig-zag supports across each face.
                if level:
                    q=(.88-x)*1.22 if south else (.14+.32*x if east else .65*x+.04)
                else:
                    q=1.33-row/14.6-(1-x)*.85 if south else 1.25-row/21-(x*.52 if east else .63*(1-x))
                q=max(0,min(.93,q))
                return x+(.5 if (i+row)%2==0 else -.5)*q/n
            for j in range(rows):
                z=bottom+j*(top-bottom)/rows
                h=bottom+(j+1)*(top-bottom)/rows
                belt(rings,z,z+.52,.68)
                for i in range(n):
                    stem(fins,frame,anchor(i,j)+.5/n,(anchor(i,j+1)+.5/n),
                         z+.52,h,.54,.62)
            belt(rings,top-.33,top,.69)
    for z,h,offset in [(.17,base,2.45),(split,split+2.93,3.35)]:
        line=polygon(offset)
        for a,b in zip(line,line[1:]+line[:1]):
            pos,band,stem,belt=wall(a,b)
            south=b[0]-a[0]>28
            band(lobby,shade,0,1,z,h,0)
            for j in range(17):
                stem(lobby,edge,j/16,j/16,z,h,.118,.16)
            belt(lobby,z+(h-z)*.58,z+(h-z)*.58+.12,.19,edge)
            if z<2 and south:
                for f in (.35,.5,.65):
                    band(lobby,glass,f-.059,f+.059,.82,3.8,.21)
                    for dx in (-.059,0,.059):
                        stem(lobby,cap,f+dx,f+dx,.82,3.8,.086,.3)
                # Pale canopy fascia with a deep underside.
                plan=[pos(u,0,d)[:2] for u,d in ((.035,.04),(.965,.04),(.87,3.17),(.13,3.17))]
                s.prism(lobby,edge,plan,4.3,4.54)
                s.prism(lobby,stone,plan,4.54,5.13)
        s.prism(lobby,edge,outlines[int(z>2)],h-.21,h)
    s.prism(lobby,stone,polygon(.34),.17,.82)
    s.prism(rings,edge,outlines[0],split-.32,split)
    # The aerial shows a peripheral service walk with cross-members along
    # both sides, a central setback and two small groups of housings.
    top=outlines[1]
    s.prism(roof,deck,top,125.91,126.17)
    for a,b in zip(top,top[1:]+top[:1]):
        pos,band,stem,belt=wall(a,b)
        belt(roof,129.64,130,-.54,cap)
        band(roof,plant,0,1,126.17,129.64,-.51)
        face(roof,plant,pos(.079,128,-2.75),pos(.921,128,-2.75),
             pos(.921,128,-4.32),pos(.079,128,-4.32))
        for d in (-2.75,-4.32):
            band(roof,cap,.079,.921,126.17,128.01,d)
        for k in range(1,14):
            stem(roof,cap,k/14,k/14,126.17,129.64,.18,-.67,-.49)
            stem(roof,cap,k/14,k/14,127.65,127.91,.21,-2.77,-.55)
    def block(x,y,w,l,h):
        s.box(roof,plant,x,y,126.17,w,l,h-.19,-1.6)
        s.box(roof,cap,x,y,126.17+h-.19,w+.11,l+.11,.19,-1.6)
    block(-1167,667.9,18.6,2.04,2.16)
    block(-1167,689.9,17.5,2.38,2.28)
    block(-1158.8,678.7,1.66,19.03,1.28)
    block(-1164.5,685.2,8.74,4.27,2.26)
    block(-1170.7,673.2,6.2,4.05,1.89)
    block(-1163.8,673.2,4.03,3.15,1.58)
    for x,y,w in [(-1164.5,685.2,8.74),(-1170.7,673.2,6.2),(-1163.8,673.2,4.03)]:
        for j in range(4):
            s.box(roof,edge,x,y-2.24,126.55+j*.22,w*.87,.18,.098,-1.6)
    for j in range(6):
        s.box(roof,edge,-1174.8+j*2.19,689.61-j*.06,128.45,.09,2.12,.047,-1.6)
    return dict(code=key,name='盈峰中心 · Infore Center',sources=SOURCES,
                description='按南面与东南角实拍将逐层变化的三角外框渐变为直框，中上段留出暗带、东侧缩进，底部门厅内退。',
                roof='航片可见围合机电庭院、南北长条机房和局部短设备区，保留检修通道。',
                estimate='沿用原图 130 米标高，分格、退距、入口和机电尺寸估绘。北立面缺近照。')

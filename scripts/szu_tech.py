"""Visible roof profiles and planted courts at Tencent, Shenzhen Software Base and SZU."""
import math
import shapely as sp
from shapely.affinity import rotate,translate
from shapely.geometry import Point,LineString as Line,box
from atlas2_sites import slab,rim,parts
from yuehai_streets import flat,surface
from one_bay import panel
from bay_blocks import rect,oval,union,Grounds,LAND,rod
from campus_detail import RECORDS
from replace_mapped_parts import _array

TECH='Landmarks/Tencent Seafront Towers/'
CAMPUS='Landmarks/Shenzhen University Yuehai/'
GENERIC='Buildings/Architectural roof studies/'
BASE='B2064 B2194 B2424 B2819 B2826 B2827 B2828 B2829 B2830 B2831 B2832 B2833 B2834 B2845 B2865 B2870 B2871 B2887'.split()
AVENUE='B2676 B2677 B2678 B2679 B2877 B2900 B2907'.split()
PODIUMS='B0488 B0489 B0490 B2789'.split()
SOUTH='B0491 B0495 B0498 B1450 B1451 B1496 B1542 B1744 B1745 B1893 B1895 B1942 B1956 B1981 B1982 B1983 B2185 B2313 B2836'.split()
NORTH='B1554 B1555 B1556 B2189 B2190 B2254 B2656'.split()

def axis(p):
    ring=p.minimum_rotated_rectangle.exterior.coords
    (x,y),(X,Y)=max(zip(ring,ring[1:]),key=lambda ab:math.dist(*ab))
    return (math.degrees(math.atan2(Y-y,X-x))+90)%180-90

def bay(s,g,p,h,a,b,angle):
    # Four rows of light metal frames and dark louvres, aligned to the long façade.
    for i in range(-a,a+1,3):
        q=rect(i,0,2.57,2*b,0)
        q=translate(rotate(q,angle,(0,0)),*p.centroid.coords[0]).intersection(p)
        if q.area>2:
            slab(s,g,'tinblue',q,h,h+.22)
            rim(s,g,q,h+.22,'soft',.11,.1)

def roof_unit(s,g,p,h,style):
    if p.area<14:return
    large=style in ('lab','office','tech')
    slab(s,g,'slate' if large else 'trim',p,h,h+.37)
    frame=p.buffer(-.24,join_style='mitre')
    if frame.is_empty:return
    slab(s,g,'soft' if large else 'sandstone',frame,h+.37,h+1.55)
    rim(s,g,frame,h+1.55,'frost',.21,.32)
    inside=frame.buffer(-.6,join_style='mitre')
    flat(s,g,'tin' if large else 'tile',inside,h+1.6)
    if not large:return
    x,y=sp.maximum_inscribed_circle(p,tolerance=.25).coords[0]
    t=axis(p)
    for i in (-1,1):
        q=translate(rotate(Point(i*1.67,0),t,(0,0)),x,y)
        if not inside.contains(q.buffer(1.17)):continue
        slab(s,g,'slate',q.buffer(1.17,quad_segs=4),h+1.6,h+1.93)
        flat(s,g,'steel',q.buffer(.52,quad_segs=3),h+1.95)
        for j in range(3):
            a=j*math.pi/3
            dx,dy=math.cos(a),math.sin(a)
            rod(s,g,'soft',(q.x-dx,q.y-dy,h+2),(q.x+dx,q.y+dy,h+2),.07)

def seafront(s,base,plans,replace,skip,notes):
    doc,blob=base
    meshes={m['name']:m for m in doc['meshes']}
    for k,wing,z in [('B2918','South tower',246),('B2906','North tower',195)]:
        g=TECH+wing
        skip.add(g+'/Roof plant')
        cap=next(p for p in meshes[g]['primitives'] if doc['materials'][p['material']]['name']=='Stone silver')
        heights=_array(doc,blob,cap['attributes']['POSITION'])[:,1]
        assert heights.min()>z-.3 and heights.max()<z
        replace[cap['indices']]=b''
        p=plans[k]
        group=g+'/Screened service roof'
        # A recessed service level replaces both former coplanar caps. Retain the blade height.
        t=axis(p)
        x,y=p.centroid.coords[0]
        a=rotate(p,-t,(x,y))
        x0,y0,x1,y1=a.bounds
        def local(q):return rotate(q,t,(x,y))
        slab(s,group,'soft',p,z-4.55,z-4.22)
        rim(s,group,p,z-4.22,'frost',1.8,z-(z-4.22))
        rim(s,group,p.buffer(-1.82,join_style='mitre'),z-4.22,'tin',.4,3.55)
        clear=a.buffer(-2.7,join_style='mitre')
        flat(s,group,'concrete',local(clear),z-4.17)
        band=local(box(x0+4,y0+2,x1-4,y-3.55).intersection(clear))
        slab(s,group,'slate',band,z-4.18,z-2.62)
        bay(s,group,band,z-2.62,round((x1-x0)/2),5,t)
        for i in range(int((x1-x0-7)/11)):
            x2=x0+4+i*11.1
            q=local(box(x2,y-1.3,x2+9.7,y1-3.9).intersection(clear))
            roof_unit(s,group,q,z-4.16+(i%3)*.39,'tech')
            u=local(rect(x2+.25,y, .31,40).intersection(clear))
            slab(s,group,'frost',u,z-3.54,z-.65)
        for v in [y-3.1,y+1.1,y1-4]:
            beam=local(rect(x,v,x1-x0,.34).intersection(clear))
            slab(s,group,'frost',beam,z-1.1,z-.65)
        # Offset the light fins in front of the old blue angular glazing.
        for face in parts(p):
            for u,v in zip(face.exterior.coords,face.exterior.coords[1:]):
                length=math.dist(u,v)
                if length<15:continue
                n=round(length/4.15)
                for j in range(n):
                    panel(s,group,'Bay2 soft',u,v,1,z-.15,.59,j/n,(j+.102)/n)
        notes[k]=('腾讯滨海大厦','浅银外框、深灰百叶及内凹设备层按航片分区估绘，保留双塔顶标高。')
    for k,label in [('B2820','Culture link'),('B2875','Health link'),('B2902','Knowledge link')]:
        p=plans[k].difference(union(plans['B2906'],plans['B2918']).buffer(.25))
        z={'B2820':35,'B2875':122,'B2902':176}[k]
        g=TECH+label+'/Roof walk'
        flat(s,g,'buff',p,z+.08)
        rim(s,g,p,z+.08,'pergola',.69,.45)
        inside=p.buffer(-3,join_style='mitre')
        if not inside.is_empty:
            flat(s,g,'decking',inside,z+.13)
            for q in parts(inside):
                if q.area>42:rim(s,g,q,z+.13,'hedge',1.44,.55)
        notes[k]=('腾讯滨海大厦','连桥分层收边，花池与铺装为示意。')

def skin(s,g,p,h,style,low):
    step={'office':3.8,'lab':4.05,'dorm':3.18,'library':4.25,'hall':4.35}.get(style,4)
    n=max(2,round((h-low)/step))
    dz=(h-low)/n
    warm=style in ('dorm','hall')
    for polygon in parts(p):
        for ring in [polygon.exterior,*polygon.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                length=math.dist(a,b)
                if length<6:continue
                bays=max(1,round(length/(3.45 if warm else 4.25)))
                if style!='dorm':
                    for j in range(n):
                        z=low+j*dz
                        panel(s,g,'Bay2 '+('baywindow' if style in ('office','library') else 'glaze'),
                              a,b,z+.21*dz,z+.86*dz,.24,.025,.975)
                        panel(s,g,'Bay2 '+('stone' if warm else 'frost'),a,b,z+.85*dz,z+.98*dz,.39,.01,.99)
                else:
                    for j in range(1,n):
                        panel(s,g,'Bay2 sandstone',a,b,low+j*dz-.11,low+j*dz+.19,.59,.05,.95)
                if length>9:
                    for j in range(1,bays):
                        width=(.32 if style=='lab' or j%3==0 else .11)/length
                        panel(s,g,'Bay2 '+('clay' if warm else 'frost'),a,b,low,h-.05,.52,j/bays-width,j/bays+width)
                    panel(s,g,'Bay2 '+('clay' if warm else 'stone'),a,b,low,h,.45,.003,.025)
                    panel(s,g,'Bay2 '+('clay' if warm else 'stone'),a,b,low,h,.45,.975,.997)

def roof(s,g,p,z,style,k):
    campus=style!='office'
    material='frost' if style in ('lab','library') else ('sandstone' if campus else 'soft')
    flat(s,g,material,p,z+.09)
    rim(s,g,p,z+.1,'frost',.5 if campus else .71,1.04)
    inner=p.buffer(-1.6,join_style='mitre')
    flat(s,g,'tile' if campus else 'tin',inner,z+.145)
    if style=='library':
        # Keep the raised roof lanterns, including the different plans of the two libraries.
        q=translate(sp.affinity.scale(p,.435,.435,origin=p.centroid),0,0)
        rim(s,g,q,z+2,'frost',.94,.61)
        bay(s,g,q.buffer(-1.5),z+2.14,27,8,axis(p))
        return
    # Place equipment in the long roof wells; the original courtyards remain open.
    for j,q in enumerate(parts(p.buffer(-3.9,join_style='mitre'))):
        if q.area<24:continue
        a=axis(q)
        x,y=q.centroid.coords[0]
        local=rotate(q,-a,(x,y))
        x0,y0,x1,y1=local.bounds
        def place(r):return rotate(r.intersection(local),a,(x,y))
        if style=='lab' and k in ('B1893','B1895','B1942','B1956','B1981','B1982','B1983'):
            for m in range(1,round((x1-x0)/4.15)):
                for i in range(1,round((y1-y0)/4.35)):
                    pane=place(rect(x0+m*4.15,y0+i*4.35,2.4,2.85))
                    if pane.area>3:slab(s,g,'glaze',pane,z+.16,z+.45)
        else:
            flat(s,g,'warmRoof' if campus else 'slate',q,z+.195)
        # Narrow technical strips for the long white roofs, interrupted by stair / lift penthouses.
        width=9 if style=='office' else 6
        for i in range(max(1,round((x1-x0)/22))):
            xc=x0+min((x1-x0)/2,width*.6)+i*22
            band=place(rect(xc,(y0+y1)/2,width+1,y1-y0+1))
            for r in parts(band):
                if r.area<14:continue
                cx,cy=sp.maximum_inscribed_circle(r,tolerance=.3).coords[0]
                v=rect(cx,cy,width,7.4 if style=='office' else 5.9,a).intersection(r)
                roof_unit(s,g,v,z+.49,style)
        if style=='office':
            rim(s,g,q,z+.195,'soft',.47,1.12)
            for i in range(1,int((x1-x0)/7)):
                member=place(rect(x0+i*7,y,.34,200))
                slab(s,g,'frost',member,z+1.11,z+1.39)


def build(s,base,d,plans,rows,replace,skip):
    notes={}
    seafront(s,base,plans,replace,skip,notes)
    s.mat('Bay2 warmRoof','bea894',.03,.69)
    targets=BASE+PODIUMS+SOUTH+NORTH+AVENUE
    for k,r in rows.items():
        if r[11]=='校园单体建筑' and k not in targets:targets.append(k)
    for k in targets:
        r=rows[k]
        p=plans[k]
        rec=RECORDS.get(tuple(r[3:5]),{})
        role=rec.get('role','')
        h=r[5]
        group=GENERIC+'Detail '+k
        named=next((m['name'] for m in base[0]['meshes'] if m['name'].startswith('Buildings/Map inventory/'+k+' ')),None)
        if named:group=named+'/Roof and screens'
        if rec:
            label={'library-north':'Huidian Library','library-south':'South Library','gym':'Yuanping Gymnasium'}.get(role,rec['name'])
            group=CAMPUS+label+'/Roof and screens'
        if k in PODIUMS:
            # Low decks run underneath office wings. Restrict planting to exposed surfaces.
            exposed=p.difference(union(*(plans[j] for j in BASE)).buffer(.75))
            flat(s,group,'patio',exposed,h+.13)
            inside=exposed.buffer(-4.1,quad_segs=2)
            flat(s,group,'turf',inside,h+.19)
            rim(s,group,inside,h+.19,'stone',.55,.47)
            notes[k]=('软件产业基地','按已有低层基座边界估绘庭院和屋顶绿化。')
            continue
        if k in AVENUE:
            if r[11]=='单体建筑':
                label=r[1].split(' · ')[-1]
                group='Landmarks/Lakefront skyline/'+label+'/Recessed plant'
                # Use the actual upper plate of the stepped custom tower, not its base parcel.
                mesh=next(m for m in base[0]['meshes'] if m['name']==group.rsplit('/',1)[0]+'/Roof')
                vertices=[]
                for prim in mesh['primitives']:
                    v=_array(*base,prim['attributes']['POSITION'])
                    vertices.extend((float(x),float(-z)) for x,y,z in v if y>h-2.55)
                p=sp.MultiPoint(vertices).convex_hull.buffer(-.15)
                if k=='B2907':h=200
            else:
                skin(s,group,p,h,'office',.6)
            rim(s,group,p,h+.02,'frost',.61,1.5)
            deck=p.buffer(-1.4,join_style='mitre')
            flat(s,group,'slate' if k in ('B2679','B2676') else 'gravel',deck,h+.17)
            well=deck.buffer(-3,join_style='mitre')
            rim(s,group,well,h+.17,'steel',.45,.89)
            cx,cy=well.centroid.coords[0]
            a=axis(well)
            for i in (-1,0,1):
                unit=rotate(rect(cx+i*6.1,cy,5.4,10),a,(cx,cy)).intersection(well)
                roof_unit(s,group,unit,h+.19,'office')
            for sign in (-1,1):
                q=rotate(rect(cx,cy+sign*8.8,30,4.6),a,(cx,cy)).intersection(deck)
                if q.area>10:bay(s,group,q,h+.25,15,2.4,a)
            notes[k]=('滨海大道北侧','沿原屋顶补绘机房、百叶和金属围合。设备位置与高度未实测。')
            continue
        if k in BASE:style='office'
        elif role.startswith('library'):style='library'
        elif role=='residence':style='dorm'
        elif k in SOUTH:style='lab'
        else:style='hall'
        if role in ('gym','natatorium'):
            # Retain the existing hipped / barrel roofs, articulate only the entrance level.
            for f in parts(p):
                a,b=max(zip(f.exterior.coords,f.exterior.coords[1:]),key=lambda pair:math.dist(*pair))
                panel(s,group,'Bay2 blueglass',a,b,1,h*.52,.5,.09,.91)
                for j in range(2,19):
                    panel(s,group,'Bay2 frost',a,b,.6,h*.56,.62,j/20-.003,j/20+.003)
        else:
            skin(s,group,p,h,style,max(r[6],.48))
            roof(s,group,p,h,style,k)
        zone=('怡化金融科技大厦' if k=='B2887' else '软件产业基地') if k in BASE else ('沧海校区' if k in SOUTH else '粤海校区')
        notes[k]=(zone,{'office':'深色设备带、浅色屋面边框和分层幕墙','dorm':'阳台边带、暖色竖向构件和屋面机房',
                    'library':'天窗格架和分层窗带','lab':'浅色遮阳格栅、设备分区和窗带','hall':'屋顶与外墙分区'}[style]+'按地图及航片估绘，配色和设施位置未实测。')
    bounds=(-2060,653,-755,2530)
    grounds=Grounds(s,d,plans,bounds)
    trees=grounds.planted
    # Exclude hard sports surfaces, water and the mapped road and path network.
    avoid=union(*(surface(d,m,bounds) for m in ('pitch','track','playground','plaza','stream')))
    clear=grounds.green.difference(avoid.buffer(2))
    campus=union(oval(-1500,1980,369,362,12),oval(-1811,2050,148,283),
                 oval(-1302,1879,235,164,16),oval(-1400,2230,206,217),
                 oval(-1793,1415,259,171,2),oval(-1901,1311,133,120,-11))
    groves=union(*(surface(d,m,bounds) for m in ('grass','wood'))).intersection(campus).intersection(clear)
    g=LAND+'Yuehai campus'
    grounds.grove(g,groves,1110,.51,113,2.5,5.3)
    shade=campus.intersection(clear).difference(groves).intersection(grounds.ground['path'].buffer(9))
    grounds.grove(g,shade,430,.49,340,1.9,4)
    for x,y,r in [(-1662,1794,29),(-1721,1862,16),(-1610,1832,23)]:
        island=Point(x,y).buffer(r).intersection(groves)
        flat(s,g,'turf',island,.64)
        flat(s,g,'sod',island.buffer(-5),.68)
    # The dense canopy at the central courtyards is only partly tagged as woodland.
    courts=union(oval(-1430,1930,155,133,27),oval(-1560,1795,155,67,8),
                 oval(-1645,1957,132,139,38),oval(-1296,1813,99,71,10),
                 oval(-1734,1444,219,99,17),oval(-1901,1311,103,90,-11))
    fill=courts.intersection(clear).difference(union(groves,shade))
    grounds.grove(g,fill,740,.47,75,2.75,5.45)
    north=grounds.planted-trees
    g=LAND+'Canghai campus'
    strip=union(*(plans[k].buffer(29) for k in SOUTH)).intersection(clear)
    beds=strip.intersection(union(*(plans[k].buffer(16) for k in SOUTH))).difference(union(*(plans[k].buffer(4) for k in SOUTH)))
    flat(s,g,'turf',beds,.57)
    grounds.grove(g,beds,442,.63,67,1.81,3.91)
    grounds.grove(g,strip.difference(beds),133,.58,73,2.2,4.6)
    south=grounds.planted-north-trees
    g=LAND+'Software courts'
    ring=oval(-1490,806,72,59,6).intersection(clear)
    for i,p in enumerate([oval(-1490,806,48,33,3),oval(-1488,806,29,18,3),oval(-1486,806,21,13,3)]):
        flat(s,g,('patio','sod','garden')[i],p.intersection(ring),1.17+i*.03)
    gardens=union(ring.difference(oval(-1490,806,39,28,3)),union(*(plans[k].buffer(11) for k in BASE)).intersection(clear))
    grounds.grove(g,gardens,375,1.24,48,1.67,3.27)
    return notes,dict(yuehai_trees=north,canghai_trees=south,groups={zone:sum(item[0]==zone for item in notes.values()) for zone in sorted(set(item[0] for item in notes.values()))})

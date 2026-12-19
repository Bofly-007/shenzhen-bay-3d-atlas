"""Software Base neighbourhood. Local east/north metres and per-part evidence."""
from array import array
from collections import Counter
from pathlib import Path
import math,csv,json
import numpy as np
import shapely as sp
from shapely.geometry import Point,Polygon,LineString,box
from atlas2_audit import ROOT,MODEL,shape,write_csv
from build_atlas2 import TABLES,verify
from build_directory_atlas import read_glb,write_glb,combine
from build_sites import links
from atlas2_sites import slab,rim,parts
from one_bay import panel
from yuehai_streets import flat
from bay_blocks import rect
from scene import Scene
from city_detail import indexed
from replace_mapped_parts import _array
from szu_tech import BASE,AVENUE,PODIUMS,axis

SOURCE=ROOT/'dist/repair/edition'
WORK=ROOT/'dist/frames/park'
OUT=ROOT/'全景建筑版/五图重建'
PREFIX='Buildings/Software Base study/'
SCOPE=set(BASE+AVENUE+PODIUMS+"B0403 B0487 B0615 B1488 B1489 B1490 B1491 B1492 B1493 B1494 B2098 B2178 B2179 B2180 B2181 B2193 B2613 B2773 B2710 B2726 B2740 B2914 B2903 B2904 B2162 B2086 B2442 B2413 B2868 B2469".split())
LOW=set("G1622 G0094 G2059 G1396 G0443 G0077 G1756 G1636 G2363 G0748 G2364 G2099 G0104 G1223 G1098 G1497 G2084 G0700 G1838 G0022 G0190 G0412 G0742 G0774 G0195 G1813 G2328 G1924 G0292 G2089".split())
OLD_SKY={'B2676','B2900','B2907','B2914','B2726','B2740'}
PODS=set(PODIUMS+'B0487 B1488 B1489 B1490 B1491 B1492 B1493 B1494 B2178 B2179 B2180 B2181 B2193 B2613 B2773'.split())
RES=set('B2162 B2086 B2442 B2413 B2868 B2469'.split())
RECESSES={'B2903':'B2740','B2904':'B2740','B2710':'B2726'}
TENCENT=dict(B2906='North tower',B2918='South tower',B2786='Lobby',B2820='Culture link',
             B2875='Health link',B2902='Knowledge link')
TC='Landmarks/Tencent Seafront Towers/'
NBBJ='https://www.nbbj.com/work/tencent-seafront-towers'
CVU={'B2676':(25,29355),'B2900':(34,36759),'B2907':(44,15170),'B2914':(54,18257),'B2726':(33,35363),'B2740':(43,23614)}
# Distinct roof notes and explicit control patches. Data fields are local plan
# coordinates of a rooftop housing or roof court, unprojected from the oblique view.
SPECS={
'B2424':('北街西端方楼，内退北侧与南侧成对灰色屋面',-1448,935,24,15,0,'ivory',21),
'B2064':('二栋折尺形双翼，窄翼端头与折角竖井',-1341,939,24,9,90,'ivory',15),
'B2871':('西区东北角楼，北侧狭长设备排与中央小机房',-1275,941,21,8,0,'ivory',20),
'B2870':('东区西北角斜切轮廓，方形内退顶框',-1184,929,22,19,0,'ivory',19),
'B2845':('北街中间凹折楼，南北两列窄顶面',-1094,920,26,10,0,'ivory',12),
'B2865':('东区东北角深色矩形顶庭、内收浅色边框',-1023,924,19,17,0,'ivory',17),
'B2831':('西区西北侧方楼，偏北设备带、南面条形采光带',-1440,851,32,9,0,'west',9),
'B2828':('西区西南侧浅色屋面，中央暗色长槽',-1426,769,28,10,0,'west',9),
'B2827':('西区南侧长楼，顺长轴串联的设备区',-1334,761,36,8,0,'west',9),
'B2834':('西区北侧长楼，东侧通风排，南侧为屋顶球场',-1311,851,34,10,0,'west',9),
'B2829':('东区西南侧斜角平面，设备带偏南',-1215,758,30,9,-1,'east',9),
'B2833':('东区西北侧斜端，顶面长形机房与西侧附件',-1191,848,27,9,0,'east',9),
'B2832':('东区北侧长条形顶面，偏西退台',-1112,849,32,10,0,'east',9),
'B2830':('东区东北角方楼，北侧长机房、中央采光顶',-1028,845,29,9,0,'east',9),
'B2826':('东区南侧东西向长楼，条形机房和北侧设备排',-1115,756,29,8,0,'east',9),
'B2819':('六栋短翼，东侧深色屋顶边框',-1028,761,24,7,0,'east',7),
'B2098':('芒果网斜置方塔，内嵌玻璃顶、侧边设备区',-1589,863,19,10,-22,'slate',23),
'B2887':('怡化转角塔，弧角裙线、弯折塔身和内凹顶庭',-1521,908,15,10,24,'curved',34),
'B2679':('南排西端方塔，蓝灰屋面与中央小机房',-1490,694,17,10,0,'slate',23),
'B2678':('三诺方楼，灰褐顶面、北侧设备组与南侧内院',-1414,693,21,12,0,'smoke',23),
'B2877':('南排梯形塔，背街面浅色方格，退台式机电顶',-1165,680,22,15,0,'grid',30),
'B2677':('南排窄塔，内缩式顶庭与长条机房',-1091,683,23,13,90,'grid',24),
'B2676':('A8 顺长边密排竖肋与山墙菱形开口',-1256,682,22,12,0,'music',25),
'B2900':('荣超后海，四角收边的方形顶框及内退机房',-1027,679,20,12,0,'grid',34),
'B2907':('创投塔菱形外骨架、上部机电层与镂空塔冠',-1331,685,23,15,0,'brace',44),
'B2914':('荣超总部切角塔身、腰部金属横带、高位透光顶框',-784,1012,29,14,0,'cut',54),
'B2726':('百度西塔东面竖向开口、交错斜板及内退机电庭',-901,928,27,13,90,'baidu',33),
'B2740':('百度东塔双侧凹槽与多层交叠空中平台',-733,940,26,11,90,'baidu',43)}
DECK_NOTES={'B0488':'东区基座，两个矩形采光庭和转折通廊','B0489':'西区基座，保留内院洞口，北段双片红色球场',
 'B0490':'北街西组折线连接基座，翼楼间窄屋面','B2789':'北街东组延伸基座，东西楼间开敞平台',
 'B2773':'腾讯东侧折角低层，南北边界随地块斜切','B1488':'创投大厦北侧折角基座与露台',
 'B1490':'百度西塔东侧近公园弧形退让','B1491':'百度东塔西北角架空基座','B1489':'百度东塔南面斜边裙楼',
 'B1492':'荣超总部西南附楼','B1493':'荣超总部东附楼','B1494':'荣超总部北面三角院落',
 'B2178':'南排中塔西侧转角屋面','B2179':'A8 北侧长条屋面','B2180':'三诺西北侧折角附楼','B2181':'南排西端窄条基座',
 'B2193':'荣超后海北侧附楼','B2613':'南排窄塔西北裙楼','B0487':'匝道西侧长条低层'}
MATS={'ivory':'ebe9dc','glaze':'7596a5','blue':'537789','slate':'3c5864','ink':'243940',
      'bronze':'ac7c59','trim':'d0d5d5','dark':'59686a','west':'f3e9cf','east':'c7af9d',
      'pave':'d1c6b0','beam':'f3f2e8','light':'b2c6cb','steel':'8c9999','smoke':'596f73',
      'screen':'829597','well':'677673','roof':'b8b6ac','sand':'d5bb96','rust':'b5684a',
      'moss':'73905e','cedar':'496346','court':'b85859','playing':'878893','cap':'e3dfd6'}

def source(r):
    k=r[0]
    image='https://www.arcgis.com/home/webmap/viewer.html?center=%.6f,%.6f&level=19&basemap=satellite'%(
        113.946+r[3]/(111320*math.cos(math.radians(22.5192))),22.5192+r[4]/111320)
    if k in TENCENT:return links(NBBJ,image)
    active=RECESSES.get(k,k)
    if active in CVU:return links('https://www.skyscrapercenter.com/building/x/'+str(CVU[active][1]),image)
    return image

def detach(base,rows,plans):
    # Retire named groups explicitly. Shared terrain and streets are excluded.
    changes={}
    old={'Landmarks/Lakefront skyline/'+rows[k][1].split(' · ')[-1]for k in OLD_SKY}
    named=set()
    for m in base[0]['meshes']:
        path=m['name']
        if path.startswith('Buildings/Map inventory/'):
            key=path.split('/')[2].split(' ')[0]
            if key in SCOPE:
                old.add('/'.join(path.split('/')[:3]))
                named.add(key)
        if path.startswith('Buildings/Architectural roof studies/Detail ') and path.split('Detail ')[1][:5]in SCOPE:
            old.add('/'.join(path.split('/')[:3]))
    for prefix in sorted(old):
        assert any(m['name']==prefix or m['name'].startswith(prefix+'/')for m in base[0]['meshes']),prefix
    rem=Counter()
    # Exact IDs for split layers and complete-triangle containment for the
    # batched meshes. Neighbouring towers lie outside the selected polygons.
    bykind={}
    for cat,keys in {'generic':SCOPE-named-OLD_SKY-set(RECESSES)|{'B2710'},'low':LOW,'detail':SCOPE|LOW}.items():
        zone=sp.union_all([plans[k].buffer(.95 if cat in ('generic','detail')else .23,join_style=2)for k in keys])
        sp.prepare(zone);bykind[cat]=zone
    for n,m,p in indexed(base):
        cat=('low' if n.startswith('Buildings/Supplemental mapped footprints/')else
             'generic' if n.startswith('Buildings/Map inventory/Sector ')else
             'detail' if n.startswith(('Buildings/Facade and roof survey/','Buildings/District details/'))else None)
        if cat is None:continue
        a=base[0]['accessors'][p['attributes']['POSITION']]
        if a['max'][0]<-1675 or a['min'][0]>-495 or -a['max'][2]>1179 or -a['min'][2]<605:continue
        ix=_array(*base,p['indices']).reshape(-1,3)
        t=_array(*base,p['attributes']['POSITION'])[ix]
        mask=sp.contains_xy(bykind[cat],t[:,:,0],-t[:,:,2]).all(1)
        if not mask.any():continue
        changes[p['indices']]=ix[~mask].tobytes()
        rem[cat]+=int(mask.sum())
    return old,changes,rem

def inset(p,d):
    return p.buffer(-d,join_style='mitre',mitre_limit=2.)

def point_line(a,b,t,z,d=0):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=math.hypot(dx,dy)
    return a[0]+dx*t+d*dy/length,a[1]+dy*t-d*dx/length,z

def blade(s,g,a,b,z0,z1,d1,d2,t0=0,t1=1,mat='beam'):
    # Projecting, three-sided shade with a dark underside.
    if z1-z0<.01 or math.dist(a,b)<.01:return
    q=[point_line(a,b,t,z,d) for d in (d1,d2)for z in (z0,z1)for t in (t0,t1)]
    s.mesh(g,'Bay2 '+mat,q,[(4,5,7,6),(6,7,3,2),(0,4,6,2),(1,3,7,5)])
    s.mesh(g,'Bay2 dark',q,[(0,1,5,4)])

def ring_edges(p,minimum=.3):
    for q in parts(sp.orient_polygons(p)):
        for ring in [q.exterior,*q.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                if math.dist(a,b)>minimum:yield a,b,math.dist(a,b)

def housing(s,g,q,h,cap):
    if q.is_empty or q.area<1:return
    slab(s,g,'steel',q,h,cap-.16)
    slab(s,g,'cap',q,cap-.16,cap)
    for a,b,length in ring_edges(q,4):
        for z in np.arange(h+.22,cap-.26,.39):
            panel(s,g,'Bay2 dark',a,b,z,z+.145,.024,.04,.96)

def lobby(s,g,p,h):
    core=inset(p,.81)
    if core.is_empty:core=inset(p,.17)
    slab(s,g,'ink',core,.12,h-.12)
    for a,b,L in ring_edges(core,1):
        count=max(1,round(L/4.85))
        for j in range(count):
            t=j/count
            panel(s,g,'Bay2 glaze',a,b,.28,h-.54,.055,t+.04/count,t+.96/count)
            blade(s,g,a,b,.24,h-.13,.08,.39,t,t+.28/L,'trim')
        if L>15:
            blade(s,g,a,b,h*.73,h*.73+.23,.1,.81,.32,.68,'ivory')
            panel(s,g,'Bay2 light',a,b,.28,h*.73-.06,.09,.415,.585)
            panel(s,g,'Bay2 trim',a,b,.28,h*.73-.06,.112,.497,.503)
    slab(s,g,'trim',inset(p,.06),h-.14,h+.09)



def crossed(s,g,a,b,z0,z1,width,step,amplitude):
    # Diagonal members clipped to the polygon edge, including short chamfers.
    L=math.dist(a,b)
    for sign in (-1,1):
        for z in np.arange(z0-step*math.ceil(L/amplitude)-step,z1+step*math.ceil(L/amplitude)+step,step):
            slope=sign*step*L/amplitude
            l,r=sorted([(z0-z)/slope,(z1-z)/slope])
            l=max(0,l);r=min(1,r)
            if r-l<.002:continue
            p=point_line(a,b,l,z+l*slope,.27)
            q=point_line(a,b,r,z+r*slope,.27)
            s.rod(g,'Bay2 ivory',p,q,width,4)

def curtain(s,g,k,skin,lo,hi,n,style):
    color={'ivory':'light','west':'glaze','east':'smoke','music':'blue','slate':'slate',
           'smoke':'smoke','grid':'glaze','cut':'blue','brace':'blue','baidu':'glaze',
           'curved':'blue','res':'ivory','street':'smoke','short':'pave'}[style]
    slab(s,g,'slate' if style=='res'else color,skin,lo,hi)
    dz=(hi-lo)/n
    band=style in ('ivory','west','east','res')
    for a,b,L in ring_edges(skin,.28):
        dx,dy=b[0]-a[0],b[1]-a[1]
        narrow=abs(dy)>.65*L
        pitch={'music':1.6,'cut':2.1,'baidu':2.47,'brace':2.7,'curved':1.93,'res':3.18,
               'ivory':3.3,'east':3.7,'west':3.31,'grid':2.32}.get(style,3.1)
        count=max(1,round(L/pitch))
        for j in range(n):
            z=lo+j*dz
            if style=='short':
                if L>3:panel(s,g,'Bay2 blue',a,b,z+.33*dz,z+.8*dz,.03,.09,.91)
                continue
            if style=='res':
                panel(s,g,'Bay2 ivory',a,b,z,z+.32*dz,.13)
                if dx>.46*L and L>5:
                    blade(s,g,a,b,z,z+.18,.04,.71,.06,.94,'cap')
                    panel(s,g,'Bay2 light',a,b,z+.2,z+1.15,.69,.06,.94)
                continue
            metal='bronze' if style=='cut'and j==n//2 else 'ivory' if band else 'steel' if style in ('music','grid','baidu') else 'dark'
            h=.25*dz if band else .09*dz if style in ('cut','grid','baidu') else .17*dz
            panel(s,g,'Bay2 '+metal,a,b,z+.03,z+h,.037)
            if j==0 or j==n-1 or (style in ('west','east')and not narrow):
                blade(s,g,a,b,z+.025,z+.19,.041,.33,mat='ivory'if band else'trim')
            if style=='cut' and j in (n//2,n-2):
                panel(s,g,'Bay2 '+('sand'if j==n//2 else 'light'),a,b,z+.15,z+.89*dz,.074)
        for j in range(count):
            if L<1.2:continue
            t=j/count
            w=min(.77/count,(.42 if band else .132)/L)
            if style=='res':
                panel(s,g,'Bay2 cap',a,b,lo,hi,.18,t,min(1,t+w*1.5))
            elif style=='short':
                if j%2==0:panel(s,g,'Bay2 pave',a,b,lo,hi,.072,t,min(1,t+.4/L))
            elif style=='music' and not narrow or style in ('ivory','west')and j%3==0 or style=='grid'and j%5==0:
                blade(s,g,a,b,lo,hi,.084,.43,t,min(1,t+w),'beam')
            else:
                panel(s,g,'Bay2 '+('cap' if band or style in ('music','baidu','grid') else'screen'),a,b,
                      lo,hi,.085,t,min(1,t+w))
        if style=='brace':crossed(s,g+'/Exoskeleton',a,b,lo+1.7,hi,.36,17.2,12.4)
        if style=='music' and narrow and L>20:
            for y in [lo+dz*5,lo+dz*13,lo+dz*20]:
                q=[point_line(a,b,u,z,.19)for u,z in [(.50,y-6),(.565,y),(.50,y+6),(.435,y)]]
                s.mesh(g,'Bay2 light',q,[(0,1,2,3)])
                for i in range(4):s.rod(g,'Bay2 trim',q[i-1],q[i],.12,4)

def rooftop(s,g,k,p,z,h,spec):
    note,x,y,width,depth,yaw,style,n=spec
    roof=inset(p,.09)
    color='west' if style=='west'else 'east' if style=='east' else 'trim'if style in ('baidu','brace')else 'roof'
    slab(s,g,'cap',roof,z-.045,z+.24)
    flat(s,g,color,inset(roof,.47),z+.265)
    rim(s,g,roof,z+.24,'ivory',.32,min(h-z-.26,1.19))
    core=rect(x,y,width,depth,yaw).intersection(inset(roof,1.15))
    assert core.area>19,(k,core.area)
    outside=core.buffer(.72,join_style=2).intersection(inset(roof,.54))
    flat(s,g,'well',outside,z+.30)
    housing(s,g,core,z+.27,h)
    if style in ('brace','baidu','cut','grid','music','slate','smoke'):
        frame=inset(roof,.52)
        rim(s,g,frame,z+.27,'trim',.22,min(1.7,h-z-.29))
        for a,b,L in ring_edges(frame,5):
            bays=max(2,round(L/4.8))
            for j in range(bays):
                blade(s,g,a,b,z+.28,h-.11,.07,.27,j/bays,j/bays+.25/L,'cap')
            blade(s,g,a,b,h-.22,h,.05,.31,mat='cap')
            if style=='brace':crossed(s,g,a,b,z+.24,h-.25,.24,17.2,12.4)
            if style in ('baidu','cut'):
                for t in np.linspace(z+1.08,h-.54,5):panel(s,g,'Bay2 light',a,b,t,t+.13,.035)
    theta=math.radians(yaw)
    for direction in (-1,1):
        each=math.floor(width/3.2)
        for i in range(each):
            u=(i+.5)*width/each-width/2
            v=direction*(depth/2+2.65)
            X=x+u*math.cos(theta)-v*math.sin(theta)
            Y=y+u*math.sin(theta)+v*math.cos(theta)
            tile=rect(X,Y,2.41,2.84,yaw)
            if not inset(roof,1.2).contains(tile):continue
            if k in ('B2830','B2831')and direction<0:continue
            slab(s,g,'steel',tile,z+.28,z+1.05)
            disc=Point(X,Y).buffer(.87,quad_segs=4)
            flat(s,g,'slate',disc,z+1.07)
            flat(s,g,'screen',disc.buffer(-.42),z+1.09)
    if k in ('B2830','B2831'):
        p=rect(x,y-13,width*.89,10.4,yaw).intersection(inset(roof,1))
        slab(s,g,'glaze',p,z+.3,z+1.07)
        for dx in np.arange(-width/2,width/2,2.7):
            q=box(x+dx,y-24,x+dx+.15,y).intersection(p)
            flat(s,g,'cap',q,z+1.11)

def skywalk(s,g,k,p,h,main):
    # The recessed galleries are independent selectable footprints. The
    # transparent end walls are not filled with full-height prism geometry.
    x,y,X,Y=p.bounds
    west=k=='B2710'
    start=9.8 if west else 7.6
    count=7 if west else 11
    skin=inset(p,.12)
    seat=p.buffer(.7,join_style=2).intersection(main)
    skin=p.union(seat).buffer(.001,join_style=2)
    assert skin.intersection(inset(main,.47)).area>1
    for i,z in enumerate(np.linspace(start,h-4.7,count)):
        rise=3.05 if west else 2.55
        def level(x0,y0):
            frac=(y0-y)/(Y-y)
            return float(z+rise*(frac if i%2 else 1-frac))
        for t in sp.get_parts(sp.constrained_delaunay_triangles(skin)):
            pts=list(sp.orient_polygons(t).exterior.coords[:-1])
            s.mesh(g,'Bay2 bronze',[(u,v,level(u,v)-.4)for u,v in pts],[(2,1,0)])
            s.mesh(g,'Bay2 pave',[(u,v,level(u,v))for u,v in pts],[(0,1,2)])
        for a,b,L in ring_edges(skin,.12):
            def line(u):return [(*v,level(*v)+u)for v in (a,b)]
            s.mesh(g,'Bay2 ivory',line(-.41)+line(.08),[(0,1,3,2)])
            s.mesh(g,'Bay2 blue',line(.08)+line(1.14),[(0,1,3,2)])
            s.rod(g,'Bay2 beam',*line(1.15),.072,5)

def podium(s,g,k,p,h,plans):
    others=sp.union_all([q for key,q in plans.items() if key in SCOPE-PODS and q.intersects(p)])
    exposed=inset(p,.06).difference(others.buffer(.12))
    assert exposed.area>1,(k,exposed.area)
    floors=max(1,round((h-1)/4.6))
    curtain(s,g+'/Gallery',k,inset(exposed,.12),.16,h-.97,floors,'street')
    slab(s,g+'/Cover','pave',exposed,h-.97,h-.54)
    rim(s,g+'/Cover',exposed,h-.54,'trim',.27,.54)
    court=box(-1351,798,-1284,819) if k=='B0489'else Polygon()
    bed=inset(exposed,3.19).difference(court.buffer(.66))
    for q in parts(bed):
        if q.area<25:continue
        flat(s,g+'/Garden','moss',q,h-.48)
        rim(s,g+'/Garden',q,h-.46,'cedar',.87,.31)
    if k=='B0489':
        for dx in (0,33.3):
            centre=-1335.2+dx
            mat=rect(centre,808.5,32.9,15.2,-1).intersection(exposed)
            assert mat.area>200
            flat(s,g+'/Tennis','court',mat,h-.42)
            playing=rect(centre,808.5,23.77,10.97,-1).intersection(mat)
            flat(s,g+'/Tennis','playing',playing,h-.37)
            flat(s,g+'/Tennis','beam',playing.difference(inset(playing,.13)),h-.33)
            for delta in (0,6.4,-6.4):
                flat(s,g+'/Tennis','beam',rect(centre+delta,808.5,.115,10.9,-1).intersection(playing),h-.31)
            s.rod(g+'/Tennis','Bay2 ivory',(centre,803.1,h+.41),(centre,813.9,h+.41),.066,5)
    return floors

def sail(s,g,p,h):
    # White tensile pavilion at the east entrance. Radial ribs and an off-centre
    # high point replace the solid cap on the original map volume.
    pin=(-938,819,h)
    slab(s,g,'pave',p,.27,1.2)
    q=inset(p,1.76)
    slab(s,g,'blue',inset(p,3.12),1.2,6.27)
    for a,b,L in ring_edges(q,.08):
        def outer(t):
            x,y=t
            return (x,y,6.4+.014*(x+934)**2+.005*(y-818)**2)
        def middle(t):
            x,y,z=outer(t)
            return ((x+pin[0])/2,(y+pin[1])/2,8.45+(z-6.4)*.58)
        s.mesh(g,'Bay2 ivory',[outer(a),outer(b),middle(b),middle(a),pin],[(0,1,2,3),(3,2,4)])
        s.rod(g,'Bay2 cap',outer(a),outer(b),.15,5)
    for x,y in [(-950,813),(-944,828),(-921,810)]:
        s.rod(g,'Bay2 trim',(x,y,1.2),(x,y,7.3),.17,6)


def nodepath(k):
    if k in TENCENT:return TC+TENCENT[k]
    if k in RECESSES:return PREFIX+RECESSES[k]+'/'+k
    return PREFIX+k

def tower(s,k,p,h,plans):
    g=nodepath(k)
    if k in PODS:
        n=podium(s,g,k,p,h,plans)
        return DECK_NOTES[k],n,'基座和屋顶露台'
    if k in RECESSES:
        skywalk(s,g+'/Recess',k,p,h,plans[RECESSES[k]])
        return '百度凹槽中退后的交错平台，沿原部件边界保留通透开口',0,'空中连廊'
    if k=='B2194':
        sail(s,g+'/Canopy',p,h)
        return '白色膜顶，偏心高点与内退玻璃首层',1,'膜顶'
    if k in RES:
        n=round(h/3.05)
        lobby(s,g+'/Lobby',p,4.45)
        top=h-2.9
        curtain(s,g+'/Dwellings',k,inset(p,.73),4.46,top,n-1,'res')
        slab(s,g+'/Roof','roof',inset(p,.19),top,top+.26)
        rim(s,g+'/Roof',inset(p,.27),top+.26,'ivory',.31,.92)
        core=inset(p,4.3)
        for poly in parts(core):
            if poly.area<5:continue
            x,y=sp.maximum_inscribed_circle(poly,tolerance=.12).coords[0]
            housing(s,g+'/Roof',rect(x,y,8.43,5.77,axis(poly)).intersection(poly),top+.3,h)
        return ('北端连体长住宅，按退进屋面分翼'if k=='B2469'else '临公园阶梯住宅，内角竖井、朝南窗与阳台'),n,'住宅开间'
    if k in LOW or k in ('B0403','B0615'):
        n=max(1,round(h/3.8))
        curtain(s,g+'/Low wing',k,inset(p,.12),.13,h-.48,n,'short')
        slab(s,g+'/Roof','roof',inset(p,.06),h-.48,h-.29)
        rim(s,g+'/Roof',inset(p,.06),h-.29,'cap',.16,.29)
        if k=='B0615':
            for dx in (-3.6,3.6):
                x,y=p.centroid.coords[0]
                slab(s,g+'/Roof','ivory',rect(x+dx,y,4,8).intersection(p),h-.28,h)
        return '保留底图低层轮廓，檐口及采光窗估绘，现状和用途待核',n,'低层'
    note,x,y,w,d,yaw,style,n=SPECS[k]
    lobbyheight=min(6.9,h*.172)
    roof=h-({'B2726':8.1,'B2740':12.6,'B2907':20.5,'B2914':8.9}.get(k,4.8 if h>65 else 3.17))
    lobby(s,g+'/Lobby',p,lobbyheight)
    curtain(s,g+'/Facade',k,inset(p,.47),lobbyheight+.05,roof,n-1,style)
    rooftop(s,g+'/Roof',k,p,roof,h,SPECS[k])
    return note,n,'塔楼或研发楼翼'

def build(base):
    e=base[0]['extras']
    rows={r[0]:r for r in e['cityIndex']}
    plans={k:shape(e['footprints'][k])for k in SCOPE|LOW|set(TENCENT)}
    s=Scene()
    for mat,color in MATS.items():s.mat('Bay2 '+mat,color,.18 if mat in ('glaze','blue','smoke')else .04,.48 if mat in ('glaze','blue','smoke')else .69)
    specs={}
    for k in sorted(SCOPE|LOW):
        specs[k]=tower(s,k,plans[k],rows[k][5],plans)
    return s,specs,rows,plans


def refine_tencent(s,rows,plans,specs):
    for k,name in TENCENT.items():
        g=TC+name+'/Facade details'
        p=plans[k]
        h=rows[k][5]
        if k in ('B2906','B2918'):
            for a,b,L in ring_edges(p,18):
                # Connect the existing staggered vertical screens back to
                # their metal cladding. Retain the actual three bridge limits.
                bays=max(2,round(L/4.15))
                for j in range(bays):
                    t=j/bays
                    q0,q1=point_line(a,b,t,4.75,.57),point_line(a,b,t+.102/bays,4.75,.57)
                    s.mesh(g,'Bay2 trim',[q0,q1,(*q1[:2],h-.15),(*q0[:2],h-.15)],[(0,1,2,3)])
                for lo,hi in ((1,14),(35.3,95),(122.7,152),(176.7,h-4.3)):
                    if hi-lo<2:continue
                    for z in np.linspace(lo,hi,max(2,round((hi-lo)/4.17)+1)):
                        panel(s,g,'Bay2 steel',a,b,z,z+.091,.51,.004,.996)
            specs[k]=('沿用双塔尖角外轮廓与独立设备顶，补幕墙水平压条和竖向遮阳收边',0,'塔楼精修')
        elif k=='B2786':
            for a,b,L in ring_edges(p,12):
                for i in range(1,round(L/3.21)):
                    t=i/round(L/3.21)
                    panel(s,g,'Bay2 bronze',a,b,.29,13.5,.41,t,t+.097/L)
                blade(s,g,a,b,4.51,4.78,.09,.68,.21,.79,'bronze')
            specs[k]=('双塔之间玻璃门厅，增加入口遮檐和铜色立柱',0,'门厅精修')
        else:
            away=p.difference(sp.union_all([plans[t]for t in ('B2906','B2918')]).buffer(.47))
            for a,b,L in ring_edges(away,10):
                if p.boundary.distance(Point(a).centroid)>.1 or p.boundary.distance(Point(b))>.1:continue
                for z in (rows[k][6]+.52,h-.9):
                    blade(s,g,a,b,z,z+.25,.025,.34,.01,.99,'bronze')
                s.rod(g,'Bay2 trim',(*a,h+.96),(*b,h+.96),.063,5)
                for t in np.linspace(.025,.975,max(2,math.ceil(L/2.4))):
                    s.rod(g,'Bay2 trim',point_line(a,b,t,h+.39),point_line(a,b,t,h+.95),.061,5)
            specs[k]=('沿用连桥层位与铜色遮阳构件，补上下边框和屋顶扶手',0,'连桥精修')

def inspect(doc,blob):
    rows={r[0]:r for r in doc['extras']['cityIndex']}
    count=Counter()
    heights={}
    for n,m,p in indexed((doc,blob)):
        if n.startswith(PREFIX):
            path=n[len(PREFIX):].split('/')
            k=path[1] if path[1]in RECESSES else path[0]
        elif n.startswith(TC) and n.endswith('/Facade details'):
            k=next(key for key,l in TENCENT.items() if n==TC+l+'/Facade details')
        else:continue
        ix=_array(doc,blob,p['indices']).reshape(-1,3)
        v=_array(doc,blob,p['attributes']['POSITION'])[ix].astype(float)
        assert len(ix) and np.isfinite(v).all()
        assert (np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)>1e-8).all(),(n,m)
        count[k]+=len(ix)
        heights[k]=max(heights.get(k,0),round(float(v[:,:,1].max()),3))
    assert set(count)==SCOPE|LOW|set(TENCENT),(SCOPE|LOW|set(TENCENT))-set(count)
    for k in SCOPE|LOW:
        if k=='B0489':assert 0<heights[k]-rows[k][5]<.56  # tennis net above podium
        elif k not in RECESSES:assert abs(rows[k][5]-heights[k])<.02,(k,heights[k],rows[k][5])
    return count,heights

def update_tables(doc,folder):
    e=doc['extras']
    index={r[0]:r for r in e['cityIndex']}
    for i,t in enumerate(TABLES):
        path=Path(folder)/t
        with path.open(encoding='utf-8-sig',newline='')as fp:
            table=list(csv.reader(fp))
        for row in table[1:]:
            k=row[0]
            if k not in SCOPE|LOW|set(TENCENT):continue
            r=index[k]
            row[1],row[5]=r[1],str(r[5])
            if i:row[7:10]=e['metrics'][k][3:]
            else:
                row[11:13]=r[11:13]
                row[13]=links(row[13],e['revisionSources'][k])
                row[14]=e['revisionProjects'][k]
        with path.open('w',encoding='utf-8-sig',newline='')as fp:csv.writer(fp).writerows(table)

def apply(doc,blob):
    WORK.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    base=doc,blob
    assert 'frameSoftwareBase' not in doc['extras']
    s,specs,rows,plans=build(base)
    refine_tencent(s,rows,plans,specs)
    old,changes,rem=detach(base,rows,plans)
    for batches in s.groups.values():
        for batch in batches.values():
            pts=np.asarray(batch.p,dtype='f').reshape(-1,3)
            ix=np.asarray(batch.i).reshape(-1,3)
            t=pts[ix].astype(float)
            good=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-8
            batch.i=array('I',ix[good].ravel())
    stats=s.save(WORK/'facades.glb')
    out,data=combine(base,read_glb(WORK/'facades.glb'),changes,replace_paths=old)
    e=out['extras']
    e['sharedTowerComponents']['B2710']='B2726'
    assert e['cityIndex']==doc['extras']['cityIndex'] and e['footprints']==doc['extras']['footprints']
    count,heights=inspect(out,data)
    report=[]
    for r in e['cityIndex']:
        k=r[0]
        if k not in specs:continue
        note,n,role=specs[k]
        basis=('项目档案与屋面影像'if k in OLD_SKY or k in RECESSES else
               'NBBJ 项目与片区航片'if k in TENCENT else '底图轮廓，现状待核'if k in LOW else '底图与分区航片')
        grade='地图低层估绘' if k in LOW else '项目资料与航片估绘' if k in OLD_SKY|set(RECESSES)|set(TENCENT)else '航片与地图估绘'
        label='档案层数'if k in CVU else '立面分层估绘'if n else '沿用原标高'
        r[11:13]=[grade,basis]
        e['revisionProjects'][k]=nodepath(k)
        e['revisionSources'][k]=links(e['revisionSources'].get(k,''),source(r))
        e['evidenceGrades'][k]=grade
        if k in CVU:e['metrics'][k][3]=f"CVU 记录地上 {n} 层，沿用清单标高 {r[5]} 米"
        e['metrics'][k][4:]=[note+'。',basis+'。开间、标高分配和构件尺寸为估绘。']
        report.append([k,r[1],role,basis,*r[3:6],n or '',label,note,count[k],heights[k],source(r)])
    assert len(report)==len(specs)
    write_csv(OUT/'图二软件基地逐栋依据.csv','编号 原有名称 类别 证据 东m 北m 原标高m 地上层或分层数 层数口径 修订内容 新增三角面 新网格顶标高m 来源',report)
    summary=dict(rebuilt=len(SCOPE),low_detail=len(LOW),retained_and_refined=len(TENCENT),catalogue_floors=len(CVU),
                 geometry=stats,batched_faces_replaced=rem,original_subtrees=len(old),ids_and_footprints_unchanged=True)
    e['frameSoftwareBase']=summary
    (OUT/'图二软件基地核查.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Software Base',summary,flush=True)
    return out,data

if __name__=='__main__':
    doc,blob=apply(*read_glb(SOURCE/MODEL))
    for table in TABLES:(WORK/table).write_bytes((SOURCE/table).read_bytes())
    update_tables(doc,WORK)
    write_glb(WORK/MODEL,doc,blob)
    del doc,blob
    doc,blob=read_glb(WORK/MODEL)
    verify(doc,blob,WORK)
    print('Software Base checked',len(inspect(doc,blob)[0]))

"""Houhai shopping district. Material and form changes based on photographs."""
from frames_water import (ROOT,MODEL,INFO,meshes,slab,rim,rect,oval,parts,panel,flat,strips,
                          PALETTE,OFFICES,PODS,TABLES,read_glb,combine,verify,scene,links,group,shape)
import numpy as np
import math,csv
import shapely as sp
from pathlib import Path
from city_detail import indexed
from replace_mapped_parts import _array

BASE=ROOT/'dist/frames/edition'
WORK=ROOT/'dist/photo/water'
REPORT=ROOT/'全景建筑版/实景核对'
ZZ='https://www.skyscrapercenter.com/building/shenzhen-zhongzhou-holdings-financial-center/505 | https://www.zz-kg.cn/'
TL='https://www.fang.com/daogou/esf-sz-41428594.html | https://ps.ssl.qhimg.com/sdmt/300_216_100/t04624dbdc58476bef1.jpg'
CO='https://touch.travel.qunar.com/poi/3663880 | https://www.focus.cn/a/1072336343_122618451'
KH='https://www.kempinski.com/en/hotel-shenzhen'
PL='https://ps.ssl.qhimg.com/sdmt/326_216_100/t018fb502478d521a4f.jpg'
PH='https://ps.ssl.qhimg.com/sdmt/272_216_100/t01acd288e2bed7b03f.jpg'
PT='https://ps.ssl.qhimg.com/sdmt/362_216_100/t0436cfe20f0dc27828.jpg'
MC='https://ps.ssl.qhimg.com/sdmt/384_216_100/t016e205ff31ea479b5.jpg'
REVIEW={
'B2923':(ZZ,'竣工照','深色圆角玻璃、密竖梃、窄亮带和连续围护，屋顶按白色周边与不对称设备区分开'),
'B2891':(ZZ,'竣工照','深色横带与竖向分格，保留北塔较短的屋顶和错位围护'),
'B2818':(ZZ,'街景局部','圆角通透裙楼与绿化屋顶，按航片补深色内院、带状花池和东西实墙'),
'B2814':('','航片局部','连体平台在高塔投影下，保留下穿和底脚，简化没有图像依据的整面玻璃顶'),
'B2815':('','航片局部','保留北侧窄连接段、抬高底标高和两翼间隙，改窄型压顶'),
'B2807':('','航片局部','西南深色屋面及分区矩形采光罩；近主塔区有遮挡，省略原风机排'),
'B2734':(TL,'街景局部','正面灰蓝反射面和深横带，塔顶为褐色环形露架和狭长中庭'),
'B2806':('','航片','南侧进深较浅的白色折转顶棚、东西有独立机房区，塔前保留种植带'),
'B2896':(TL,'街景局部','东塔南北通透水平窗带、侧向深色拼缝；屋面分成四区，西边窄机房'),
'B2897':(TL,'街景局部','西塔深色横带和青色立缝，屋顶南北两侧浅色分段围护及居中狭长设备院'),
'B2890':(CO,'街景局部','竖向浅色格栅，屋面脊线陡折，补斜交两翼框架和高低错落的玻璃屏'),
'B1479':('','航片','保留西南圆形顶，南沿分列下沉式庭院与狭长机房，塔脚留空'),
'B1478':(CO,'街景局部','较暗的沿街面与花池，屋顶设备和步道顺南沿排列，保留低层基座'),
'B2853':(CO,'街景局部','低翼蓝灰横窗带，转角加高玻璃屏与细长金属构架'),
'B2097':(CO,'街景局部','高翼窄竖窗、通长暗缝、翼墙高出屋面，构件按航片阶梯排布'),
'B2084':(KH,'酒店官网','调整客房开窗和浅色实墙，窄侧窗、上部深色横窗、斜向收口和椭圆顶架'),
'B0478':(KH,'酒店官网局部','横窗石材裙楼与绿化平台，东侧沿弧线逐层收进的浅色屋面，保留场地开口'),
'B2821':(PL+' | '+PT,'湖畔照片','保留原金属壳与接缝，在湖边一面补入椭圆形深色玻璃窗及弧形窗框'),
'B2804':(PL+' | '+PH,'街景局部','保留 L 形轮廓与下穿关系，南面深色大面板、斜向竖缝、东西玻璃采光带，取消规则风机排'),
'B2813':(MC,'街景局部','保留西侧分段弧形顶、圆形天窗和错层墙体，修正东侧设备区、南面长挑檐及西北大顶棚'),
'B2770':(CO,'街景局部','保留既有波浪形骑楼廊架和商业街，去除不在航片中的独立矩形棚'),
'B2771':(MC,'街景局部','西侧弧形商业区、平台边界与连廊未见明显冲突，沿用原造型'),
'B0374':('','航片局部','保留浅色屋脊和浅灰分缝，去除缺少依据的两排设备箱，补西半屋顶颜色分区'),
'B2177':('','航片局部','保留原折返教学楼及水平遮阳带；顶部未查明单独机房，保留屋面浅色边缘')}
EXTRA={'phink':'293c51','phblue':'58718d','phblue2':'6f8ea9','phlight':'c5ced2','phbronze':'846752',
       'phwall':'e6e2da','phstone':'c5b298','phwhite':'edeae2','phsilver':'a8b1bf','phslate':'666765',
       'phglass':'45657d','phgrey':'8f908c','phcream':'dbd3bd','phroof':'a69b8d'}

def wall(s,g,mat,a,b,z,h,t=.01,u=0,v=1):
    panel(s,g,'Bay2 '+mat,a,b,z,h,t,u,v)

def edges(p):
    for part in parts(p):
        for a,b in zip(part.exterior.coords,part.exterior.coords[1:]):
            if math.dist(a,b)>.25:yield a,b,math.dist(a,b)

def rods(s,g,p,z,h,step,mat='phsilver',width=.11):
    for a,b,length in edges(p):
        n=max(1,round(length/step))
        for j in range(n):
            pt=np.array(a)+(np.array(b)-a)*j/n
            s.rod(g,'Bay2 '+mat,(*pt,z),(*pt,h),width,4)

def bed(s,g,p,z,h,mat='phlight',angle=-7,step=0):
    if p.area<.45:return
    slab(s,g,mat,p,z,h)
    if step:
        rim(s,g,p,h,'phwhite',.22,.08)
        strips(s,g,p.buffer(-.22),'phsilver',h+.047,step,angle,.16)

def deck(s,g,p,z,mat='phroof'):
    slab(s,g,mat,p,z,z+.22)
    rim(s,g,p,z+.22,'phlight',.35,.89)
    return p.buffer(-.8,join_style='mitre')

def hotel(s,g,p,lo,h):
    top=h-8.2
    slab(s,g,'phwall',p,lo,top)
    for a,b,l in edges(p):
        # Frontage between the flanking walls. On the curved return small
        # individual openings follow the room stack rather than strip glass.
        if l>30:
            wall(s,g,'phglass',a,b,lo,top,.08,.015,.985)
            for i in range(11):
                wall(s,g,'phwall',a,b,lo,top,.36,i*.094+.01,i*.094+.043)
            for level in np.linspace(lo+.4,top-3.6,20):
                wall(s,g,'phstone',a,b,level,level+.35,.15,.02,.98)
            wall(s,g,'phink',a,b,top-3.1,top,.38,.02,.98)
        else:
            n=max(1,round(l/3.28))
            for j in range(n):
                for z in np.linspace(lo+2,top-2,20):
                    wall(s,g,'phglass',a,b,z,z+1.44,.08,(j+.36)/n,(j+.64)/n)
    slab(s,g,'phgrey',p,top,top+.12)
    # A tilted, screened crown. The rim above the room stack rises to the east.
    border=oval(-1223,216.4,24.4,13.3,-9)
    def cap(x,y):return h-3.7+(x+1223)*.148
    for a,b,l in edges(border):
        za,zb=cap(*a),cap(*b)
        s.mesh(g,'Bay2 phwall',[(*a,top),(*b,top),(*b,zb),(*a,za)],[(0,1,2,3)])
        s.rod(g,'Bay2 phwhite',(*a,za),(*b,zb),.24,5)
    for i in np.arange(-1245,-1199,2.8):
        x=border.intersection(sp.LineString([(i,190),(i,251)]))
        if x.length>.8:
            a,b=x.coords
            s.rod(g,'Bay2 phwhite',(*a,cap(*a)),(*b,cap(*b)),.16,5)
    q=rect(-1223,217,27,8,-9)
    bed(s,g,q,top+.12,top+2.1,'phslate',-9,2.7)
    rim(s,g,p,top+.12,'phwall',.47,.95)

def towers(s,g,k,p,h):
    lo=7.65 if h>125 else 5.08
    if k=='B2084':
        hotel(s,g+'/Hotel bays and crown',p,lo,h)
        return
    profile={
      'B2923':('phink','phsilver','phblue',1.30,.39),
      'B2891':('phink','phblue2','phsilver',1.58,.58),
      'B2734':('phglass','phink','phsilver',1.97,.83),
      'B2897':('phblue','phink','phsilver',2.19,.74),
      'B2896':('phblue','phink','phsilver',2.19,.74),
      'B2890':('phblue2','phblue','phlight',1.63,.26),
      'B2853':('phblue','phink','phsilver',2.83,.58),
      'B2097':('phblue2','phglass','phlight',1.65,.44)}
    glass,hz,vert,pitch,width=profile[k]
    top=h-OFFICES[k][6]
    q=p.buffer(-2.3,join_style='mitre').buffer(2.3,quad_segs=4) if k in ('B2891','B2923') else p
    core=g+'/Photographic cladding'
    slab(s,core,glass,q,lo,top)
    n=OFFICES[k][0]
    for a,b,l in edges(q):
        count=max(1,round(l/pitch))
        for j in range(n):
            level=lo+j*(top-lo)/n
            wall(s,core,hz,a,b,level,level+width,.11)
        for i in range(count):
            u=i/count
            wall(s,core,vert,a,b,lo,top,.18,u,min(1,u+(.205 if k in ('B2097','B2890')else .103)/l))
        if k in ('B2734','B2896','B2897') and l>26:
            wall(s,core,'phink',a,b,lo,top,.2,.142,.223)
            wall(s,core,'wwaqua',a,b,lo,top,.27,.16,.203)
        if k=='B2097' and l>32:
            for u in (.028,.944):
                wall(s,core,'phink',a,b,lo,h-.5,.26,u,u+.024)
    roof=g+'/Surveyed crown'
    inner=deck(s,roof,q,top,'phgrey')
    z=top+.22
    def block(x,y,w,d,t,m='phlight',a=-7,step=0):
        bed(s,roof,rect(x,y,w,d,a).intersection(inner),z,t,m,a,step)
    if k in ('B2923','B2891'):
        band=q.buffer(-.09,join_style='mitre')
        rim(s,roof,band,z,'phblue',.36,h-z-.43)
        rim(s,roof,band,h-.43,'phsilver',.47,.43)
        rods(s,roof,band,z,h,2.2,'phlight',.091)
        if k=='B2923':
            rim(s,roof,inner.buffer(-1.2),z,'phwhite',2.05,1.25)
            core=sp.Polygon([(-1814,163),(-1810,162),(-1808,154),(-1792,150),(-1794,137),(-1814,139)])
            bed(s,roof,core,z,h-2.72,'phslate',-7,3.2)
            block(-1791,158,9,9,h-3.5,'phcream')
            block(-1803,135,31,3,h-4.75,'phlight')
        else:
            block(-1726,186,29,9,h-2.1,'phroof')
            block(-1741,178,12,6,h-2.83,'phwhite')
            block(-1712,177,6,10,h-1.67,'phstone')
    elif k=='B2734':
        outer=q.buffer(-.23,join_style='mitre')
        rods(s,roof,outer,z,h,2.85,'phbronze',.18)
        for dh in [0,-2.2,-4.4]:
            rim(s,roof,outer,h+dh-.35,'phbronze',.48,.35)
        ring=outer.difference(outer.buffer(-5.1,join_style='mitre'))
        for a in [-7,83]:strips(s,roof,ring,'phbronze',h-.12,2.8,a,.22)
        block(-1735,282,23,10,h-2.75,'phgrey',-12,2.3)
        block(-1735,274,26,3,h-3.41,'phwhite')
    elif k=='B2897':
        for dy,length in [(12,22),(-12,31)]:
            block(-1628,266+dy,length,6.8,h-.8,'phcream',-7,4.8)
        block(-1624,267,18,7,h,'phgrey')
        block(-1611,268,5,24,h-1.9,'phroof',-7,3.4)
        block(-1640,265,5,9,h-2.25,'phwhite')
    elif k=='B2896':
        rim(s,roof,inner,z,'phwhite',.4,2.68)
        for w,d,x,y in [(1,32,-1563,258),(37,1,-1566,261),(34,1,-1566,250)]:
            block(x,y,w,d,h-.32,'phlight')
        block(-1575,256,12,8,h,'phgrey',24)
        block(-1581,269,5,14,h-1.2,'phstone',-7,2.6)
        block(-1555,268,9,7,h-2.4,'phcream')
    else:
        # Stepping glass screens along the head of the two towers.
        if k=='B2890':
            ridge=sp.LineString([(-1491,237),(-1465,257),(-1427,244)])
            r=rect(-1462,238,64,9,-7)
            block(-1460,236,48,7,h-2.8,'phgrey',-7,4.)
        elif k=='B2853':
            ridge=sp.LineString([(-1375,242),(-1361,246),(-1344,244)])
            r=rect(-1359,235,29,10,-7)
            block(-1356,239,22,8,h-1.52,'phlight')
        else:
            ridge=sp.LineString([(-1340,232),(-1280,225)])
            r=rect(-1311,229,58,17,-7)
            block(-1313,221,38,6,h-1.7,'phgrey',-7,3.8)
            block(-1310,241,42,5,h-2.4,'phlight')
        for wallplan,level in [(r.intersection(inner),h-.69),(ridge.buffer(.47).intersection(inner),h)]:
            rim(s,roof,wallplan,z,'phglass',.31,level-z)
            rods(s,roof,wallplan,z,level,1.6,'phsilver',.12)
            rim(s,roof,wallplan,level-.13,'phlight',.4,.13)

def podium(s,g,k,p,h,plans):
    g+='/Exposed podium'
    if k=='B0478':
        p=p.difference(plans['B2084'])
        slab(s,g,'phstone',p,5.22,h-2.7)
        for a,b,l in edges(p):
            if l>6:
                for z in [6.4,10.2,13.5]:
                    wall(s,g,'phink',a,b,z,z+1.45,.12,.04,.96)
                    wall(s,g,'phwall',a,b,z-.28,z,.29)
    elif k=='B2818':
        p=p.difference(rect(-1733,142,22,21,-7))
        slab(s,g,'phglass',p,5.22,h-2.7)
        rods(s,g,p,5.22,h-2.7,1.7,'phlight',.084)
        for a,b,l in edges(p):
            for z in np.arange(6,h-3,3.81):wall(s,g,'phlight',a,b,z,z+.38,.19)
    q=deck(s,g,p,h-2.7,'phgrey' if k in ('B2807','B2806')else 'phroof')
    z=h-2.48
    def box(x,y,w,d,mat,height,angle=-7,step=0):
        bed(s,g,rect(x,y,w,d,angle).intersection(q),z,z+height,mat,angle,step)
    if k=='B2818':
        rim(s,g,q.buffer(-1.2,join_style='mitre'),z,'hedge',5.7,.42)
        box(-1716,142,4,24,'phwhite',1.43)
        box(-1732,155,24,2,'phwhite',1.7)
    if k=='B2807':
        box(-1762,245,14,12,'phblue',1.32,-7,2.1)
        box(-1747,242,12,11,'phsilver',1.1,-7,4)
        box(-1744,250,18,4,'phglass',2.1,-7,1.65)
    if k=='B2806':
        box(-1595,214,43,7,'phwhite',2,-7,5.6)
        box(-1578,221,9,20,'phwhite',1.9)
        box(-1645,223,9,17,'phlight',1.7,-7,2.)
        box(-1566,215,19,8,'phslate',1.65,-7,3.8)
        box(-1602,236,72,7,'hedge',.61)
    if k=='B1478':
        box(-1374,193,18,11,'phroof',1.35)
        box(-1352,193,17,18,'hedge',.37,-7,6)
        box(-1311,189,28,11,'phslate',1.15,-7,5.2)
        box(-1299,200,18,6,'phgrey',1.43)
        box(-1335,205,47,5,'hedge',.43)
    if k=='B1479':
        circle=oval(-1501,211,8.6,8.6)
        slab(s,g,'wwglass',circle,z,h-.26)
        rim(s,g,circle,h-.26,'wwsilver',.32,.26)
        for x,y,w,d in [(-1500,226,10,13),(-1453,207,11,12),(-1471,209,13,12)]:
            pit=rect(x,y,w,d,-7).intersection(q)
            bed(s,g,pit,z,z+.04,'phslate')
            rim(s,g,pit,z+.04,'phlight',.44,1.33)
        box(-1440,205,6,25,'phstone',2.1)
    if k=='B0478':
        box(-1220,182,45,21,'hedge',.35)
        box(-1220,170,56,6,'phwhite',1.64,-7,3.5)
        a=q.intersection(sp.Polygon([(-1183,151),(-1182,211),(-1168,219),(-1106,217),(-1114,144)]))
        for i in range(3):
            slab(s,g,'phcream' if i<2 else 'phwall',a,z+.81*i,z+.81*(i+1))
            a=a.buffer(-2.2,join_style='mitre')

def theatre(s,g,base):
    for path,mat,prim in indexed(base):
        if path!=g+'/Shell' or mat!='Bay2 silver':continue
        v=_array(*base,prim['attributes']['POSITION']).astype(float)
        v[:,2]*=-1
        xyz=v[:,[0,2,1]]
        outline=[]
        # Sample existing curved bands, fitting an oval in elevation to the
        # south and south-west face shown in the waterfront photographs.
        for z in np.linspace(9.,24.,16):
            rings=[]
            for t in np.unique(xyz[:,2]):
                points=xyz[xyz[:,2]==t]
                if len(points)!=96:continue
                angles=np.arctan2(points[:,1]-23,points[:,0]+1253)
                idx=np.argsort(angles)
                theta=-1.93+.86*math.sqrt(max(.0001,1-((z-16.5)/7.51)**2))*np.linspace(-1,1,33)
                rings.append(np.stack([np.interp(theta,angles[idx],points[idx,j],period=math.tau)for j in range(3)],axis=1))
            layers=np.array(rings)
            if len(layers)<2:raise ValueError('Theatre section missing')
            j=np.searchsorted(layers[:,0,2],z)
            u=(z-layers[j-1,0,2])/(layers[j,0,2]-layers[j-1,0,2])
            edge=layers[j]*u+layers[j-1]*(1-u)
            edge[:,:2]=(edge[:,:2]-[-1253,23])*1.008+[-1253,23]
            outline.append(edge)
        face=np.array(outline)
        tag=g+'/Waterfront window'
        for j in range(15):
            for i in range(32):
                s.mesh(tag,'Bay2 phink' if j%4==0 else 'Bay2 phglass',
                       [face[j,i],face[j,i+1],face[j+1,i+1],face[j+1,i]],[(0,1,2,3)])
            for i in range(0,33,2):
                s.rod(tag,'Bay2 phsilver',face[j,i],face[j+1,i],.07,4)
        return
    raise ValueError(g)

def wing_plant(base):
    # Old circular equipment markers and the frame above them all fall
    # within the same 20 x 31 m enclosure. Leave the deck and edges intact.
    changes={}
    enclosure=rect(-1205,18,22,33,-17)
    for path,mat,prim in indexed(base):
        if path not in ('Landmarks/Poly Theatre/Wing','Landmarks/Poly Theatre/Facade study'):continue
        v=_array(*base,prim['attributes']['POSITION'])
        f=_array(*base,prim['indices']).reshape(-1,3)
        q=v[f]
        mask=(q[:,:,1].min(1)>21.71)&sp.contains_xy(enclosure,q[:,:,0],-q[:,:,2]).all(1)
        if mask.any():changes[prim['indices']]=f[~mask].tobytes()
    assert changes
    return changes

def other(s,g,k,p,base):
    if k=='B2821':
        theatre(s,g,base)
        return
    g+='/Aerial details'
    if k=='B2804':
        deck(s,g,p,22.6,'phgrey')
        for a in [-7,76]:
            strips(s,g,p.buffer(-1.6),'phsilver',22.86,8.6,a,.11)
        for a,b,l in edges(p):
            if l<80:continue
            n=round(l/13.4)
            for i in range(n):
                wall(s,g,'phslate' if i%4 else 'phink',a,b,9.6,22.32,.69,i/n+.002,(i+1)/n-.002)
                aa=np.array(a)+(np.array(b)-a)*(i/n+.002)
                bb=aa+(np.array(b)-a)*.014
                normal=np.array([b[1]-a[1],a[0]-b[0]])/l
                s.rod(g,'Bay2 phlight',(*(aa+normal*.8),10),(*(bb+normal*.8),22.4),.117,4)
    if k=='B2813':
        deckplan=p.buffer(-3.35,join_style='mitre').buffer(1.68,quad_segs=4).buffer(-1.06)
        for x,y,w,d,z,m,t in [
              (-1620,174,33,27,29.2,'phwhite',5.9),(-1504,70,25,10,26.19,'hedge',0),
              (-1497,91,12,8,27.8,'phgrey',2.),(-1546,72,25,5,27.3,'phlight',0),
              (-1586,85,37,11,27.6,'phslate',6.)]:
            bed(s,g,rect(x,y,w,d,-7).intersection(deckplan),25.67,z,m,83,t)
        for x,y,w in [(-1612,82,78),(-1498,50,36)]:
            bed(s,g,rect(x,y,w,5,-13),16.7,17.9,'phwhite',77,3.8)
    if k=='B0374':
        q=rect(-1786,-5.7,92,28,-13.4).intersection(p)
        slab(s,g,'wwsilver',q,12.43,13.44)
        flat(s,g,'phlight',q.intersection(rect(-1810,1,34,29,-13.4)),13.48)
        strips(s,g,q,'wwband',13.55,6.3,76.6,.38)
    if k=='B2177':
        for a,b,l in edges(p):
            if l<10:continue
            for z in np.arange(3,14.8,3):wall(s,g,'wwlight',a,b,z-.22,z+.12,.74)
    if k=='B2770':
        for a,b,l in edges(p):
            if l>30:
                wall(s,g,'wwbronze',a,b,4.56,4.85,.66)
                wall(s,g,'wwlight',a,b,4.86,5.44,.51)

def apply(doc,blob):
    e=doc['extras']
    if 'photoWater' in e:return doc,blob
    assert REVIEW.keys()==INFO.keys()
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    rows={r[0]:r for r in e['cityIndex']}
    plans={k:sp.orient_polygons(shape(e['footprints'][k]))for k in INFO}
    groups={k:group(e,k)for k in INFO}
    old=set()
    s=scene()
    for m,c in {**PALETTE,**EXTRA}.items():s.mat('Bay2 '+m,c,.13,.47)
    for k,g in groups.items():
        p=plans[k]
        if k in OFFICES:
            old.update([g+'/Floor plates',g+'/Roof courts'])
            if k in ('B2923','B2891','B2890'):old.add(g+'/Service screens')
            towers(s,g,k,p,rows[k][5])
        elif k in PODS:
            old.add(g+'/Terrace')
            if k in ('B0478','B2818'):old.add(g+'/Retail frontage')
            podium(s,g,k,p,rows[k][5],plans)
        elif k!='B2771':
            for item in {'B2804':['Roof'],'B2813':['Roof services','Planters'],'B2821':[]}.get(k,['Facade study']):
                old.add(g+'/'+item)
            other(s,g,k,p,(doc,blob))
    s.save(WORK/'water.glb')
    tile=read_glb(WORK/'water.glb')
    counts=dict.fromkeys(INFO,0)
    highs={}
    for path,v,f in meshes(*tile):
        k=next(k for k,g in groups.items()if path.startswith(g+'/'))
        assert np.isfinite(v).all()
        counts[k]+=len(f)
        highs[k]=max(highs.get(k,0),float(v[f.ravel(),1].max()))
    assert set(highs)==set(INFO)-{'B2771'}
    for k in OFFICES:assert abs(highs[k]-rows[k][5])<.3,(k,highs[k])
    doc,blob=combine((doc,blob),tile,wing_plant((doc,blob)),replace_paths=old)
    e=doc['extras']
    report=[]
    for k,(photo,kind,desc)in REVIEW.items():
        row=rows[k]
        a=f'https://www.arcgis.com/home/webmap/viewer.html?center={113.946+row[3]/102832:.6f},{22.5192+row[4]/111320:.6f}&level=19&basemap=satellite'
        e['revisionSources'][k]=links(e['revisionSources'].get(k,''),photo,a)
        e['evidenceGrades'][k]='商圈 · '+kind+'参照'
        metrics=e['metrics'][k]
        note='视角有限，尺寸与背立面估绘' if photo else '未核实街景，立面和遮挡区估绘'
        metrics[4:]=['屋顶按航片估绘，设备数量未实测',desc+'。'+note+'。']
        report.append([k,row[1],kind,desc,note,photo,a,counts[k]])
    with (REPORT/'商圈逐栋影像依据.csv').open('w',encoding='utf-8-sig',newline='')as fp:
        w=csv.writer(fp)
        w.writerow(['编号','位置','对照范围','修正或沿用','未核实处','外观照片页或照片缩图','航片定位','本次网格三角面'])
        w.writerows(report)
    e['photoWater']={'parts':len(INFO),'revised':len(highs),'triangles':sum(counts.values()),'groundViews':sum(bool(v[0])for v in REVIEW.values())}
    print('water',e['photoWater'],flush=True)
    return doc,blob

def update_tables(doc,folder):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,name in enumerate(TABLES):
        path=Path(folder)/name
        with (path if path.exists() else BASE/name).open(encoding='utf-8-sig',newline='') as fp:
            table=list(csv.reader(fp))
        for r in table[1:]:
            k=r[0]
            if k not in INFO:continue
            row=rows[k]
            r[1]=row[1]
            if i:r[7:10]=e['metrics'][k][3:]
            else:
                r[11:13]=row[11:13]
                r[13]=links(r[13],e['revisionSources'][k])
                r[14]=e['revisionProjects'][k]
        with path.open('w',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(table)


if __name__=='__main__':
    doc,blob=apply(*read_glb(BASE/MODEL))
    update_tables(doc,WORK)
    verify(doc,blob,WORK)

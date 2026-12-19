"""SZU Yuehai east campus. Apply on dist/detail_area/edition or its derived scene."""
import csv
from collections import Counter
import math
import json
from pathlib import Path

import numpy as np
import shapely as sp
from atlas2_audit import ROOT, MODEL, meshes, shape
from build_atlas2 import TABLES, verify
from build_directory_atlas import combine, read_glb
from build_sites import links
from campus_detail import DATA
from city_detail import indexed
from replace_mapped_parts import _array
from scene import Scene

WORK=ROOT/'dist/repair_szu'
REPORT=ROOT/'全景建筑版/七图复核'
SOURCE=ROOT/'dist/detail_area/edition'
PREFIX='Landmarks/Shenzhen University Yuehai/'
OLDGYM=PREFIX+'Yuanping Gymnasium'
BASE=PREFIX+'East grounds/'
M='SZU East / '
SZU='https://www.szu.edu.cn/xxgk/xydt.htm'
AERIAL='https://www.arcgis.com/home/webmap/viewer.html?basemap=satellite&level=19&center='
GBA='https://huggingface.co/datasets/zhu-xlab/GBA.LoD1'
POI='https://map.baidu.com/poi/'
DINING={
    'B0534':('校友广场','df1c22f22280cf2ebca82282',13.9,976048326,'按影像分开南侧红棕平台、狭长下沉带、北翼和东边连廊。'),
    'B0525':('荔山餐厅','81830c68fe6a71e77702699f',6.1,231796623,'依据折角轮廓制作浅色前厅、屋面分区、北侧低台及设备。'),
    'B0528':('实验餐厅','b3aa435dd722131215764333',7.9,231796624,'保留两处错台，在偏深色屋面补上边缘管道和前方挑檐。'),
    'B0521':('荔天餐厅','150e71a3901932228936ee98',14.2,971088922,'保留条形外轮廓，重做中部屋顶设备和矩形采光井。'),
    'B2580':('元平体育馆','bcfc473bd1de2f4fc356ac43',13,230956722,'保留底图檐高，主屋顶退入浅色基座，四面起坡，补上三角侧撑、玻璃高窗和门厅。'),
}
FIELDS={
    'B0505':'海边足球场 · 北侧阶台','G0286':'海边足球场 · 东侧附属设施',
    'G0414':'运动广场 · 西侧平台','G1761':'运动广场 · 北侧入口','G1023':'运动广场 · 台阶',
    'G0088':'运动广场 · 椭圆庭院','G0482':'运动广场 · 东南侧回廊',
    'G1911':'运动广场 · 南侧边廊北段','G2004':'运动广场 · 南侧边廊南段',
}
EAST='G0176 G0191 G0169 G0980 G2036 G2171 G0663 G1471 G1680 G1034 G1055 G1047'.split()
KEYS=tuple(DINING)+tuple(FIELDS)+tuple(EAST)
assert len(KEYS)==26


def group(k):
    return OLDGYM if k=='B2580' else BASE+k


def mats(s):
    for k,v in {'cream':'eddcc3','white':'f3f1df','shadow':'566665','floor':'c9bfb1','warm':'b99070',
                'terrace':'ac7959','soil':'90735e','metal':'a3aea9','screen':'838b86','dusk':'3c5055',
                'stone':'cdc9bf','roof':'98958d','tan':'d2b18a','sky':'829ca2','turf':'92ac75',
                'hedge':'527b53','blue':'3c6090','red':'bf644b','glass':'486b79','yellow':'ddbe62',
                'rail':'f0f2ef','pillar':'bfbead','field':'61825f','line':'eeede5','timber':'996547'}.items():
        s.mat(M+k,v,.25 if k in ('sky','metal','glass') else .07,.45 if k in ('glass','sky') else .73)


class Frame:
    def __init__(self,s,k,x,y,angle):
        self.s=s
        self.g=group(k)
        self.x,self.y=x,y
        self.a=angle
        self.c,self.t=math.cos(math.radians(angle)),math.sin(math.radians(angle))

    def pt(self,x,y,z):
        return (self.x+self.c*x-self.t*y,self.y+self.t*x+self.c*y,z)

    def box(self,m,x,y,z,w,d,h,a=0):
        self.s.box(self.g,M+m,*self.pt(x,y,z),w,d,h,self.a+a)

    def face(self,m,*pts):
        self.s.mesh(self.g,M+m,[self.pt(*p) for p in pts],[tuple(range(len(pts)))])

    def rod(self,m,a,b,r):
        self.s.rod(self.g,M+m,self.pt(*a),self.pt(*b),r,5)

    def frame(self,m,x,y,z,w,d,h,b):
        for t in (-1,1):
            self.box(m,x,y+t*(d-b)/2,z,w,b,h)
            self.box(m,x+t*(w-b)/2,y,z,b,d-2*b,h)

    def screen(self,x,y,z,w,d):
        self.box('pillar',x,y,z,w,d,.52)
        for i in range(math.ceil(w/1.1)):
            self.box('shadow',x-w/2+.55+i*1.1,y,z+.52,.44,d*.93,.08)


def shell(s,k,p,h,levels,m='cream',roof='roof'):
    g=group(k)
    poly=list(sp.orient_polygons(p).exterior.coords)
    s.prism(g,M+m,poly,.23,h-.14)
    s.prism(g,M+roof,poly,h-.14,h)
    for a,b in zip(poly,poly[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=math.hypot(dx,dy)
        f=Frame(s,k,*a,math.degrees(math.atan2(dy,dx)))
        f.box('white',length/2,0,h-.19,length,.38,.25)
        if length<5:continue
        n=max(2,round(length/4))
        h1=(h-.35)/levels
        for j in range(levels):
            z=.34+j*h1
            for i in range(n):
                x=(i+.5)*length/n
                w=.83*length/n
                f.face('glass' if j==0 else 'sky',(x-w/2,-.04,z+h1*.2),(x+w/2,-.04,z+h1*.2),
                       (x+w/2,-.04,z+h1*.81),(x-w/2,-.04,z+h1*.81))
                f.box('metal',x,-.07,z+h1*.2,.078,.09,h1*.61)
            f.box('white',length/2,-.19,z+h1*.81,length,.53,.15)
            if j>0:f.box('warm',length/2,-.09,z+h1*.1,length,.22,.23)


def dining(s,ps):
    # The long dining hall has a distinct central lightwell and plant island.
    shell(s,'B0521',ps['B0521'],14.2,3,'cream','stone')
    f=Frame(s,'B0521',-1280.75,1939.07,10.9)
    f.box('dusk',-16,5,14.21,14.5,7,.08)
    f.frame('white',-16,5,14.27,15.3,7.8,.64,.5)
    for i in range(5):f.box('metal',-22+i*3,5,14.38,.21,6.7,.16)
    f.box('floor',5,3,14.2,23,9,1.68)
    f.box('white',5,3,15.88,23.4,9.3,.15)
    f.screen(8,3,16.03,11,5.7)
    f.screen(-14,-6,14.2,8,2.1)
    f.box('tan',0,-18.79,4.01,32,2.77,.33)
    for x in range(-15,16,5):f.box('white',x,-19.7,.23,.48,.48,3.79)
    shell(s,'B0525',ps['B0525'],6.1,1,'cream','roof')
    f=Frame(s,'B0525',-1307.6,1986.8,9.11)
    f.box('white',0,-16.9,6.1,27,13.24,.45)
    f.box('stone',-2,-1.8,6.1,18,14,.37)
    f.screen(-7,-1.4,6.47,3.7,11.8)
    f.screen(1,-1.5,6.47,5.3,11.5)
    f.box('cream',-5.5,17,6.1,14,10,.27)
    f.box('white',0,-24.2,3.51,19,3.44,.28)
    shell(s,'B0528',ps['B0528'],7.9,2,'tan','screen')
    f=Frame(s,'B0528',-1265.89,1995.86,9.06)
    for x in (-13,13):
        f.box('white',x,1,7.9,1,21,.4)
    f.screen(-7,13,7.9,10.8,3.7)
    f.box('white',0,-16.6,3.85,18,3.6,.4)
    # Campus guide locates the alumni plaza. Only the visible raised edges
    # and connecting slab are built up, preserving the central open strip.
    f=Frame(s,'B0534',-1288.65,2060.88,14.37)
    f.box('stone',0,-3,.19,73.15,50,.60)
    f.box('floor',0,3.0,.79,69,16,.08)
    for y,d,z in [(-15.1,23.1,10.62),(15.46,10.5,13.9)]:
        f.box('cream',0,y,.77,71,d,z-.77)
        f.box('terrace' if y<0 else 'tan',0,y,z,70,d-.62,.1)
        f.frame('white',0,y,z,71,d,.64,.58)
        for sign in (-1,1):
            dy=y+sign*(d/2+.04)
            f.box('glass',0,dy,2.6,68,.09,z-4.3)
            f.box('stone',0,dy,5.95,69,.41,.37)
            for i in range(-33,34,3):f.box('white',i,dy,.79,.39,.55,z-.79)
    for j in range(-10,11):
        f.box('warm',3.3*j,-15.1,10.72,.07,21.55,.02)
    f.box('cream',32.61,3.35,.79,5.78,13.8,10.72)
    f.box('white',32.61,3.35,11.51,6.11,13.8,.26)
    for i in range(10):
        f.box('white',-34+i*.64,3,.86,.64,12.3,.15*(i+1))
    for side in (-1,1):
        f.box('hedge',side*17.7,7.85,.87,23,1.8,.69)
        f.box('stone',side*17.7,6.7,.87,23,.61,.45)


def gym(s,p):
    k='B2580'
    f=Frame(s,k,-1256.11,2188.38,16.28)
    s.prism(group(k),M+'tan',list(p.exterior.coords),.24,3.76)
    f.box('cream',0,0,3.76,68.06,65.1,9.24)
    for i in range(4):
        a=16.28+90*i
        side=Frame(s,k,-1256.11,2188.38,a)
        w,d=(68,65) if i%2==0 else (65,68)
        y=-d/2
        side.box('glass',0,y-.16,5.61,w-.3,.32,7.32)
        side.box('white',0,y-.51,12.88,w+.85,.92,.36)
        side.box('sky',0,y-1.14,.34,24.6,2.4,5.63)
        side.box('white',0,y-3.8,5.85,27.3,8.23,.38)
        for x in (-12,-6,0,6,12):
            side.box('cream',x,y-6.95,3.76,.37,.37,2.1)
        for j in range(14):
            x=-w/2+j*w/14
            for t in (0,1):side.rod('white',(x+t*w/14,y-.48,5.77),(x+w/28,y-.48,12.98),.226)
        for x in range(-28,29,4):
            side.box('pillar',x,y-.24,3.76,.27,.61,2.37)
    # Two slopes and a small ridge over the square hall, the perimeter apron remains visible.
    def ring(w,d,z):return [(-w,-d,z),(w,-d,z),(w,d,z),(-w,d,z)]
    outer=ring(34.8,33.1,13.23)
    inner=ring(25.1,23.83,14.55)
    for i in range(4):
        j=(i+1)%4
        f.face('stone',outer[i],outer[j],inner[j],inner[i])
        f.face('white',inner[i],inner[j],(0,0,18.38))
        f.rod('metal',inner[i],(0,0,18.38),.12)
        f.rod('metal',inner[i],inner[j],.17)
        for l in range(1,18):
            def mix(u,v):return tuple(a+l*(b-a)/18 for a,b in zip(u,v))
            f.rod('pillar',mix(outer[i],outer[j]),mix(inner[i],inner[j]),.053)
    for j in range(8):
        f.box('cream',0,-44.75-j*.37,.24,19,.38,3.52-.42*j)

def oval(f,side,a0,a1,outer,inner,z,mat):
    def pt(t,r,h):return (r[0]*math.cos(t),r[1]*math.sin(t),h)
    for i in range(48):
        u=a0+(a1-a0)*i/48
        v=a0+(a1-a0)*(i+1)/48
        f.face(mat,pt(u,inner,z),pt(u,outer,z),pt(v,outer,z),pt(v,inner,z))
        for r in (inner,outer):
            f.face(side,pt(u,r,.42),pt(v,r,.42),pt(v,r,z),pt(u,r,z))


def sports(s):
    # The two rows of pitches are retained. New edges are aligned to the
    # archived map axes in campus-v3-parts.json rather than a common angle.
    for n,r in DATA['grounds'].items():
        if not (n.startswith('court') or n=='seaside field'):continue
        x,y,c,t,L,W=r['axis']
        f=Frame(s,'Sport fittings',x,y,math.degrees(math.atan2(t,c)))
        if L<42:
            l=min(28,L*.86)
            for sign in (-1,1):
                a=sign*l/2
                f.box('blue',a-sign*2.91,0,.953,5.66,4.72,.017)
                f.box('metal',a+sign*.91,0,.94,.28,.28,3.64)
                f.box('white',a+sign*.38,0,4.38,1.21,.14,.13)
                f.box('white',a-sign*.23,0,3.73,.093,1.76,1.07)
                f.box('red',a-sign*.29,0,3.93,.065,.66,.53)
                arc=[(a-sign*.59+.32*math.cos(i*math.pi/6),.32*math.sin(i*math.pi/6),3.99) for i in range(13)]
                for u,v in zip(arc,arc[1:]):f.rod('red',u,v,.044)
                for i in range(4):
                    u=arc[3*i]
                    f.rod('white',u,(u[0],u[1],3.68),.022)
                arc=[(a-sign*6.73*math.cos(i*math.pi/36),6.73*math.sin(i*math.pi/36),1.043) for i in range(-18,19)]
                for u,v in zip(arc,arc[1:]):f.rod('line',u,v,.071)
        else:
            length=min(L*.945,105) if n=='seaside field' else L*.91
            width=min(W*.92,68) if n=='seaside field' else W*.90
            gx=min(3.66,width*.09)
            for sign in (-1,1):
                a=sign*length/2
                for j in range(11):
                    u=(j-5)*gx/5
                    f.rod('rail',(a+1.7*sign,u,1.01),(a+1.15*sign,u,3.36),.037)
                for t0 in range(6):
                    z=1.01+.47*t0
                    xx=a+sign*(1.7-.11*t0)
                    f.rod('rail',(xx,-gx,z),(xx,gx,z),.038)
                for h in (-gx,gx):
                    f.rod('rail',(a,h,3.36),(a+1.15*sign,h,3.36),.076)
                    f.rod('rail',(a,h,1.04),(a+1.7*sign,h,1.04),.076)
                # Keep the central boundary between the two small pitches clear.
                if n=='seaside field':
                    for h in (-width/2,width/2):
                        f.box('metal',a,h,.92,.12,.12,1.68)
                        f.box('yellow',a+.24,h,2.21,.46,.08,.36)
            if n=='seaside field':
                for sign in (-1,1):
                    for i in range(21):
                        f.box('shadow',(i-10)*5.33,sign*36.38,.71,.15,.15,4.12)
                    for j in range(4):
                        f.box('screen',0,sign*36.38,1.32+j*1.13,106.77,.074,.088)
    f=Frame(s,'G0088',-1258.68,1604.56,55.1)
    f.box('stone',0,0,.21,41,24,.62)
    oval(f,'white',0,math.tau,(22.55,15.42),(18.7,9.51),1.07,'roof')
    oval(f,'pillar',.54,5.77,(19.7,10.4),(18.6,9.46),1.74,'cream')
    oval(f,'hedge',0,math.tau,(17.96,8.83),(.08,.08),.95,'turf')
    for i in range(36):
        t=i*math.tau/36
        f.box('hedge',16.89*math.cos(t),7.66*math.sin(t),.95,1.61,1.37,.68)
    for i in range(22):
        xx=i*1.34-14
        f.box('stone',xx,1.64*math.sin(xx*.28),.95,1.48,2.24,.085)
    for c in (-1,1):
        for j in range(6):
            f.box('cream',c*20.31,j*1.83-4.5,1.07,2.61,1.21,.23)
    f=Frame(s,'G0482',-1235.36,1583.98,141.5)
    for x,y,w,d in [(0,-8.8,26.2,4.1),(-10.8,0,4.6,14),(-8.3,8.48,9.2,4.61)]:
        f.box('white',x,y,3.3,w,d,.37)
        for X in (-.41,.41):
            for Y in (-.41,.41):f.box('pillar',x+X*w,y+Y*d,.43,.36,.36,2.87)
    for k,x,y in [('G1911',-1255.95,1568.37),('G2004',-1267.61,1551.96)]:
        f=Frame(s,k,x,y,54.32)
        f.box('white',0,0,3.48,15.78,4.6,.28)
        for j in range(5):
            for side in (-1,1):f.box('pillar',3.5*j-7,side*1.92,.51,.29,.29,2.97)
    f=Frame(s,'G0414',-1322.78,1638,55.1)
    f.box('stone',0,0,.19,57.6,14.8,.68)
    for j in range(8):
        f.box('floor',j*6.81-24.1,0,.87,6.72,14.72,.04)
    f=Frame(s,'G1761',-1294.88,1637.64,55.1)
    f.box('stone',0,0,.24,13.3,31.4,.74)
    for j in range(6):
        f.box('white',4,10-j*3,.98,3.72,1.98,.29)
    f=Frame(s,'G1023',-1290.91,1616.04,55.1)
    for j in range(8):f.box('cream',0,j*.96-3.73,.19,17.7,.94,.78+.13*j)
    # A dark, braced lightwell lies along each bank of basketball courts.
    for x,y,length in [(-1241.27,1671.51,57.8),(-1297.2,1554.2,37.95)]:
        f=Frame(s,'Sport fittings',x,y,54.41)
        f.box('dusk',0,0,.74,length,9.2,.18)
        f.frame('stone',0,0,.92,length,9.2,.51,.37)
        for j in range(5):
            f.box('metal',(j-2)*(length-1.2)/4,0,.92,.62,9,.34)
    f=Frame(s,'B0505',-1194.16,1779.92,50.19)
    for j in range(5):
        f.box('stone',0,3.16-1.46*j,.24,35.62,1.47,2.24-j*.34)
        f.box('cream',0,3.16-1.46*j,2.48-j*.34,35.58,1.41,.12)
    f=Frame(s,'G0286',-1099.9,1733.9,135.81)
    f.box('stone',0,0,.18,29.5,14.62,.57)
    for x in (-9.2,-.1,9):
        f.box('cream',x,0,.75,8.51,12.3,3.6)
        f.box('white',x,0,4.35,8.77,12.59,.22)
        f.box('glass',x,6.16,1.19,7.8,.14,2.54)


def east(s,ps):
    # The yellow-blue court and the pale parking apron are surface features.
    f=Frame(s,'G0191',-1052.7,1749.8,41.7)
    f.box('blue',0,0,.31,28,16,.51)
    f.box('yellow',0,0,.82,23,12.98,.02)
    f.frame('line',0,0,.84,22,11.9,.04,.14)
    f.box('line',0,0,.84,.12,11.9,.04)
    for sign in (-1,1):f.box('metal',0,sign*6,.84,.14,.14,2.29)
    f.box('white',0,0,2.64,.08,12,.19)
    f=Frame(s,'G0169',-1028.56,1793.43,50.56)
    f.box('stone',4,0,.26,25.4,16.2,6.66)
    f.box('roof',4,0,6.92,25.5,16.22,.36)
    f.box('cream',4,-7.96,1.06,24,.61,.49)
    f.box('glass',4,-8.25,1.55,24,.13,4.34)
    for j in range(11):f.box('pillar',-7.5+2.3*j,-8.35,1.53,.32,.31,4.52)
    f=Frame(s,'G0169',-1034.08,1786.74,50.56)
    oval(f,'warm',math.pi*.5,1.5*math.pi,(8.1,8.1),(.03,.03),7.28,'roof')
    oval(f,'glass',math.pi*.5,1.5*math.pi,(8.18,8.18),(8.1,8.1),5.87,'cream')
    f=Frame(s,'G0176',-1074,1771.15,44.29)
    f.box('stone',0,0,.17,28.5,19.48,.56)
    for j in range(9):f.box('white',-11.1+j*2.8,4.58,.73,.14,6.31,.04)
    for j in range(4):
        f.box('shadow',j*3.53-9,-4.8,.73,2.27,6.55,.76)
        f.box('hedge',j*3.53-9,-4.8,1.49,2.32,6.36,1.54)
    for k in ('G0663','G2171','G2036'):
        p=ps[k]
        s.prism(group(k),M+'pillar',list(p.exterior.coords),.18,2.88)
        s.prism(group(k),M+'stone',list(p.exterior.coords),2.88,3.13)
        x,y=p.centroid.coords[0]
        f=Frame(s,k,x,y,44.5)
        f.screen(0,0,3.13,3.54,2.43)
    for k in ('G0980','G1471','G1680','G1034','G1055','G1047'):
        p=ps[k]
        s.prism(group(k),M+'turf',list(p.exterior.coords),.21,.54)
        for u in (-4,0,4):
            pt=sp.Point(p.centroid.x+u*.6,p.centroid.y-u*.85)
            if not p.buffer(-.77).contains(pt):continue
            s.box(group(k),M+'hedge',pt.x,pt.y,.54,1.89,2.08,.69,42)

def crop(doc,blob,ps):
    allowed={
        'Buildings/Map inventory/Sector -2 2':58,
        'Buildings/Map inventory/Sector -2 3':10,
        'Buildings/Supplemental mapped footprints/Regional context':281,
        'Buildings/District details/后海与高新区/Roof edges and bays':542,
        'Buildings/Facade and roof survey/-3 4':424,
        'Buildings/Facade and roof survey/-4 4':645,
        'Buildings/Facade and roof survey/-4 5':362,
        'Buildings/Facade and roof survey/-3 5':72,
    }
    changes={}
    counts=Counter()
    area=sp.union_all(list(ps.values())).buffer(.75,join_style='mitre')
    for path,mat,p in indexed((doc,blob)):
        if path not in allowed:continue
        idx=p['indices']
        ix=_array(doc,blob,idx).reshape(-1,3)
        xyz=_array(doc,blob,p['attributes']['POSITION'])[ix]
        inside=sp.contains_xy(area,xyz[:,:,0],-xyz[:,:,2])
        drop=inside.all(axis=1)
        assert not (inside.any(axis=1)&~drop).any(),path
        if not drop.any():continue
        assert xyz[drop,:,1].max()<8.5
        counts[path]+=int(drop.sum())
        changes[idx]=ix[~drop].tobytes()
    assert counts==allowed,counts
    return changes


def update_tables(doc,directory):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,t in enumerate(TABLES):
        path=Path(directory)/t
        with path.open(encoding='utf-8-sig',newline='') as fp:
            table=list(csv.reader(fp))
        for row in table[1:]:
            k=row[0]
            if k not in KEYS:continue
            r=rows[k]
            row[1],row[5]=r[1],str(r[5])
            if i:row[7:10]=e['metrics'][k][3:]
            else:
                row[2]=r[2]
                row[11:13]=r[11:13]
                row[13]=links(row[13],e['revisionSources'][k])
                row[14]=e['revisionProjects'][k]
        with path.open('w',encoding='utf-8-sig',newline='') as fp:
            csv.writer(fp).writerows(table)


def apply(doc,blob):
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True,parents=True)
    ps={k:shape(doc['extras']['footprints'][k]) for k in KEYS}
    replaced={OLDGYM}|{'Buildings/SZU infill/Details '+k for k in KEYS if k.startswith('B0')}
    paths={m['name'] for m in doc['meshes']}
    assert all(any(p==k or p.startswith(k+'/') for p in paths) for k in replaced)
    changes=crop(doc,blob,ps)
    s=Scene()
    mats(s)
    dining(s,ps)
    gym(s,ps['B2580'])
    sports(s)
    east(s,ps)
    file=WORK/'szu.glb'
    info=s.save(file)
    tile=read_glb(file)
    high={}
    for path,xyz,ix in meshes(*tile):
        pts=xyz[ix.ravel()]
        assert np.isfinite(pts).all()
        high[path]=max(high.get(path,0),round(float(pts[:,1].max()),3))
    assert all(group(k) in high for k in KEYS),high
    out,buf=combine((doc,blob),tile,changes,replace_paths=replaced)
    e=out['extras']
    rows={r[0]:r for r in e['cityIndex']}
    notes=[]
    for k in KEYS:
        r=rows[k]
        old=r[5]
        ll=(113.946+r[3]/111320/math.cos(math.radians(22.5192)),22.5192+r[4]/111320)
        ref=[e['revisionSources'].get(k,''),AERIAL+'%.6f,%.6f'%ll]
        h=high[group(k)]
        if k in DINING:
            name,uid,z,osm,text=DINING[k]
            ref+=[SZU,POI+uid,'https://www.openstreetmap.org/way/'+str(osm)]
            assert ps[k].covers(sp.Point({
                'B0534':(-1284.42,2044.01),'B0525':(-1305.26,1972.45),'B0528':(-1275.77,1979.2),
                'B0521':(-1273.61,1938.78),'B2580':(-1246.46,2189.03),
            }[k]))
            if k=='B2580':
                basis='沿用地图主体 13 米，四坡屋面最高约 18.38 米。'
            else:
                ref.append(GBA)
                basis=f'按 GlobalBuildingAtlas 匹配结果取主体 {z} 米，局部设备和栏板另计，未实测。'
            r[1]=name
            r[2]='校园建筑' if k!='B0534' else '校园广场'
            r[5]=z
            evidence='深圳大学校园图与建筑轮廓内独立地点一致'
            comment='高度、外墙开间、各层标高和设备布置未取得竣工图。'
        else:
            r[5]=h
            basis='依据场地与相邻设施比例估绘，清单列模型最高点。'
            if k in FIELDS:
                r[1]=FIELDS[k]
                r[2]='校园体育设施'
                uid='6cbde6cb8f5601915fbe8661' if k in ('B0505','G0286') else 'ef773a0f0f20df4922022017'
                ref.append(POI+uid)
                text='依运动场边界与影像重绘，部件方位名称用于定位。'
                evidence='运动场地点与正射影像，部件为方位暂称'
            else:
                if k=='G0191':r[2],text='运动场地','黄蓝场面，场线及网带为估绘。'
                elif k=='G0176':r[2],text='场地设施','浅色地面、停车分隔及附属设施按影像估绘。'
                elif k=='G0169':r[2],text='低层建筑','按影像估绘弧边建筑及屋面。'
                elif k in ('G0663','G2171','G2036'):r[2],text='场地设施','依据浅色屋顶或设备外形估绘，具体用途待核。'
                else:r[2],text='绿化及路侧用地','影像树冠或路旁未见对应独立屋顶，暂按低矮绿化表达。'
                evidence='公开影像与地图位置对照，待核'
            comment='场地和附属设施边界按影像推断，原图斑只作索引，部分场地受树冠、阴影或时间差影响。'
        e['metrics'][k][3:]=[basis,text,comment]
        r[11:13]=['校园及邻近场地影像复核',evidence]
        e['revisionSources'][k]=links(*ref)
        e['revisionProjects'][k]=group(k)
        e['evidenceGrades'][k]='校方名称 · 影像估绘' if k in DINING else '影像判读 · 待核'
        notes.append([k,r[1],r[2],old,r[5],h,basis,text,e['revisionSources'][k]])
    with (REPORT/'深大逐项复核.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        writer=csv.writer(fp)
        writer.writerow(['编号','名称或方位暂称','用途','原清单高度m','修订清单高度m','模型最高点m','高度依据','处理与局限','参考'])
        writer.writerows(notes)
    info.update(record_count=len(notes),named_by_university=5,basketball_courts=5,pitches=3,highest=high)
    (REPORT/'深大几何核查.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    print('SZU',len(notes),info['triangles'],info['bytes'],flush=True)
    return out,buf


if __name__=='__main__':
    doc,blob=apply(*read_glb(SOURCE/MODEL))
    for table in TABLES:(WORK/table).write_bytes((SOURCE/table).read_bytes())
    update_tables(doc,WORK)
    verify(doc,blob,WORK)

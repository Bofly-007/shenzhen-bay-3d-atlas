"""Rebuild Excellence Houhai Financial Center from the two adjacent mapped outlines."""
from pathlib import Path
from copy import deepcopy
import csv
import hashlib
import json
import math

import numpy as np
import shapely as sp

from atlas2_audit import MODEL, ROOT, meshes, shape, data
from atlas2_sites import material, slab, rim
from city_fabric import PAL
from build_atlas2 import TABLES, verify
from build_directory_atlas import combine, read_glb, write_glb
from replace_mapped_parts import crop_parts
from scene import Scene
from yuehai_facades import material as facade_material
from houhai_blocks import materials, equipment, rect
from yuehai_streets import surface
import houhai_atrium as atrium

WORK = ROOT/'dist'/'excellence'
BASE = '77a4bdd8128b05972bb78092200f31fc207f79dab4982f7f0d947992f0207eb0'
TOWER = 'Landmarks/Lakefront skyline/Excellence Houhai Financial Center'
WING = TOWER+'/Swept lower facade'
TOP, JOIN, KNEE = 210., 116., 68.
PICS = [13492,33949,20175,60741,60742]
SOURCE = 'https://www.skyscrapercenter.com/building/excellence-houhai-financial-center/15837'
PICTURES = [f'https://images.skyscrapercenter.com/thumbs/{p}_500x650.jpg' for p in PICS]


def displacement(z):
    """Straight at the foot, tangent to the vertical tower above the transition."""
    if z >= JOIN:
        return 0.
    if z > KNEE:
        return (JOIN-z)**2/(JOIN**2-KNEE**2)
    return 1-2*z/(JOIN+KNEE)


def profile(e):
    # Read the common wall only once. The outermost four points come from B2036.
    nw,sw,se,ne = np.array(e['footprints']['B2912'][0],float)
    p,a,b,c,q,r = np.array(e['footprints']['B2036'][0],float)
    assert np.allclose([nw,se,sw],[p,q,r])
    def section(z):
        t=displacement(z)
        west=nw+(a-nw)*t
        left=sw+(b-sw)*t
        right=se+(c-se)*t
        # A narrow return under the projecting right edge meets the side glazing.
        reveal=right+(r-p)*(-.115*t)*min(1,z/7.5)
        return np.array([left,right,reveal,se,ne,nw,west])
    return section


def draw(s,e):
    material(s)
    facade_material(s)
    materials(s)
    at=profile(e)
    # In this order exterior rings are counterclockwise. Dropping coincident vertices
    # at the join keeps the return triangular without generating zero-area faces.
    def patch(group,colour,points):
        pts=[]
        for p in points:
            if not pts or math.dist(p,pts[-1])>.00001:
                pts.append(p)
        if len(pts)>1 and math.dist(pts[-1],pts[0])<.00001:
            pts.pop()
        if len(pts)>=3:
            s.mesh(group,'EHC '+colour,pts,[tuple(range(len(pts)))])

    rings={}
    def position(face,z,t,depth=0):
        if z not in rings:
            rings[z]=at(z)
        a=rings[z][face]
        b=rings[z][(face+1)%7]
        u,v=b-a
        L=math.hypot(u,v)
        delta=np.array([v,-u])*(depth/L) if L>1.e-5 else np.zeros(2)
        return (*(a+(b-a)*t+delta),z)

    def strip(group,face,lo,hi,mat,u=0,v=1,depth=0):
        patch(group,mat,[position(face,z,t,depth) for z,t in [(lo,u),(lo,v),(hi,v),(hi,u)]])

    levels=np.linspace(8.1,204.8,46)
    cuts=sorted(set([.18,4.9,7.5,JOIN,205.1]+list(np.arange(KNEE,JOIN,2.))+list(levels)))
    counts=(32,0,17,32,32,14,32)
    for j,(lo,hi) in enumerate(zip(cuts,cuts[1:])):
        for side,count in enumerate(counts):
            if side in (1,2,5) and lo>=JOIN:
                continue
            group=WING if lo<JOIN and side in (0,1,2,5,6) else TOWER+'/Shaft'
            colour=['pane','slot','cool','cool','pane','cool','pane'][side]
            if side==0 and lo<JOIN:
                colour='slope'
            if hi<=8.1:
                colour='base' if side!=1 else 'dark'
            strip(group+'/Glass',side,lo,hi,colour)
            if side==1:
                continue
            # Horizontal joints and recessed operable windows follow the same surface.
            if lo in levels and hi-lo>.18:
                strip(group+'/Transoms',side,lo,lo+.13,'slot',depth=.025)
            if side in (0,3,4,6):
                for i in range(count):
                    t=i/count
                    if (i+4*side)%8 in (3,4) and lo>8:
                        shade='pane' if colour in ('slope','cool') else 'cool'
                        strip(group+'/Bays',side,lo,hi,shade,t,(i+1)/count,.021)
                    if lo>104 and hi-lo>.73 and (i*19+j*13+side*5)%47 in (0,1,6):
                        strip(group+'/Vents',side,lo+.16,lo+.71,'dark',t+.06/count,(i+.94)/count,.049)

    # The principal blades bend without gaps or steps at intermediate levels.
    ribcuts=sorted(set([.18,7.5,8.1,35.,KNEE,JOIN,205.1,209.82]+list(np.arange(KNEE,JOIN,2.))))
    for side in [0,3,4,6]:
        count=counts[side]
        for i in range(count+1):
            t=i/count
            edge=i in (0,count)
            depth=.58 if edge else .34 if side==0 else .2
            w=(.28 if edge else .114)/45.75
            u,v=max(0,t-w/2),min(1,t+w/2)
            for lo,hi in zip(ribcuts,ribcuts[1:]):
                group=WING if lo<JOIN and side in (0,6) else TOWER+'/Shaft'
                g=group+'/Vertical blades'
                for fraction in [u,v]:
                    patch(g,'rail',[position(side,z,fraction,d) for z,d in
                                      [(lo,.012),(lo,depth),(hi,depth),(hi,.012)]])
                strip(g,side,lo,hi,'border' if edge else 'fin',u,v,depth)
        if side==0:
            line=[position(side,z,1,.24) for z in ribcuts]
            for a,b in zip(line,line[1:]):
                s.rod(WING if a[2]<JOIN else TOWER+'/Shaft','EHC border',a,b,.256,8)
    for side in (2,5):
        count=counts[side]
        for i in range(1,count):
            for lo,hi in zip(ribcuts,ribcuts[1:]):
                if lo>=JOIN:
                    break
                strip(WING+'/Returns',side,lo,hi,'fin',(i-.047)/count,(i+.047)/count,.074)
    # Ground glazing, a row of steel hoods at the entrance, and a screened rooftop plant.
    for i in range(0,32,4):
        a,b=(i+.05)/32,(i+3.95)/32
        for z,mat in [(5.28,'slot'),(5.55,'border')]:
            patch(WING+'/Entry',mat,[position(0,z,t,d) for t,d in [(a,3.4),(b,3.4),(b,0),(a,0)]])
        for t in [a,b]:
            patch(WING+'/Entry','cap',[position(0,z,t,d) for z,d in [(5.28,0),(5.28,3.4),(5.55,3.4),(5.55,0)]])
        patch(WING+'/Entry','fin',[position(0,z,t,3.4) for z,t in [(5.28,a),(5.28,b),(5.55,b),(5.55,a)]])
        s.rod(WING+'/Entry','EHC cap',position(0,.22,a,.5),position(0,5.39,a,2.47),.22,7)
    cap=TOWER+'/Roof'
    plan=sp.Polygon(at(TOP)).buffer(0)
    slab(s,cap,'tile2',plan,204.96,205.22)
    rim(s,cap,plan,205.2,'blue',.68,4.36)
    rim(s,cap,plan,209.56,'silver',.7,.44)
    x,y=plan.centroid.coords[0]
    angle=math.degrees(math.atan2(*(at(TOP)[3]-at(TOP)[0])[::-1]))
    equipment(s,cap,rect(x,y,24,14,angle),205.22,angle,3,5)
    for sign in (-1,1):
        equipment(s,cap,rect(x+3.42*sign,y+12.5*sign,27,6,angle),205.22,angle,1,6)
    for side in [0,3,4,6]:
        for j in range(1,9):
            s.rod(cap,'EHC cap',position(side,205.22,j/9,-4.5),position(side,209.2,j/9,-.61),.23,6)
    return at

LEX = 'Landmarks/Lakefront skyline/Lexin Headquarters Building'
LXREF = 'https://lbsugc.cdn.bcebos.com/images/B6ae5ea15cf6df769b.jpeg'
LXDESIGN = 'https://www.nbbj.com/work/lexin-group-headquarters'
LXREPORT = 'https://www.lexin.com/views/in/about-news-detail.html?id=328'
LENREF = 'https://poi-pic-gz.cdn.bcebos.com/pic_9a87486aff3e53bebb608047271b9852.jpeg'


def lexin(s,e):
    # The Yihu 5th St sign and ICBC tower place the glazed lobby on the SW corner.
    p=np.array(e['footprints']['B0477'][0])
    assert sp.Polygon(p).exterior.is_ccw
    g=LEX+'/Curtain'
    h=atrium.LOBBY_Z
    south,west=atrium.SOUTH_CUT,atrium.WEST_CUT
    def corner(z):
        d=max(0.,1.-z/h)
        return np.array([p[0]+(p[1]-p[0])*south*d,p[1],p[2],p[3],p[0]+(p[3]-p[0])*west*d])
    def on(a,b,t,z,depth=0):
        d=b-a
        axis=d/np.linalg.norm(d)
        return (*(a+d*t+np.array([axis[1],-axis[0]])*depth),z)
    def panel(group,mat,pts):
        s.mesh(group,'Lex '+mat,pts,[(0,1,2,3)])
    # Both side panes of the bottom corner terminate at the same inclined edges.
    for side in [0,1,2,3,4]:
        i=side
        j=(i+1)%5
        for lo,hi in [(.2,6.),(6.,16.),(16.,h),(h,147.65)]:
            if side==4 and lo>=h:continue
            a,b=corner(lo),corner(hi)
            pts=[(*a[i],lo),(*a[j],lo),(*b[j],hi),(*b[i],hi)]
            mat='lobby' if side==4 or lo<6 else 'glass' if side in (0,2) else 'sky'
            if math.dist(*pts[2:])<.001:
                s.mesh(g,'Lex '+mat,pts,[(0,1,2)])
            else:
                panel(g,mat,pts)
    for side,(a,b) in enumerate(zip(p,np.roll(p,-1,axis=0))):
        n=max(12,round(math.dist(a,b)/1.72))
        for i in range(n+1):
            t=i/n
            z=max(.21,h*(1-t/south)) if side==0 else max(.21,h*(1-(1-t)/west)) if side==3 else .21
            s.rod(g,'Lex shaded',on(a,b,t,z,.036),on(a,b,t,148,.036),.059,4)
        for z in np.linspace(6.28,147.58,32):
            cut=max(0.,1-(z-.34)/h)
            lo=south*cut if side==0 else 0.
            hi=1-west*cut if side==3 else 1.
            panel(g,'shaded',[on(a,b,lo,z-.34,.058),on(a,b,hi,z-.34,.058),
                              on(a,b,hi,z-.14,.058),on(a,b,lo,z-.14,.058)])
    # True chamfer in section, with glazing and a triangulated frame in the opening.
    foot=corner(.2)[[4,0]]
    peak=(*p[0],h)
    for side in foot:
        s.rod(LEX+'/Atrium','Lex hood',(*side,.2),peak,.55,8)
    for i in range(1,10):
        base=foot[0]+i/10*(foot[1]-foot[0])
        s.rod(LEX+'/Atrium','Lex joint',(*base,.22),peak,.08,5)
    for z in (4.,8.,12.,16.,20.,24.):
        a,b=corner(z)[[4,0]]
        s.rod(LEX+'/Atrium','Lex joint',(*a,z),(*b,z),.129,6)
    apron=sp.Polygon([p[0],*foot])
    slab(s,LEX+'/Atrium','tile',apron,.14,.56)
    slab(s,LEX+'/Roof','zinc',sp.Polygon(p),147.59,147.84)
    rim(s,LEX+'/Roof',sp.Polygon(p),147.84,'silver',.39,2.16)
    equipment(s,LEX+'/Roof',rect(-723,-17,21,16,-14),147.84,-14,4,5)
    for x,y in [(-719,-5),(-728,-29)]:
        q=rect(x,y,19,4,-14)
        slab(s,LEX+'/Roof','grille',q,147.84,149.27)
        rim(s,LEX+'/Roof',q,149.27,'aluminium',.26,.34)


def lenovo(s,e,k):
    from yuehai_facades import plant,desk,sides
    from one_bay import panel
    g=e['revisionProjects'][k]
    p=sp.orient_polygons(shape(e['footprints'][k]))
    count=42 if k=='B2908' else 28
    h=next(row[5] for row in e['cityIndex'] if row[0]==k)
    roof=h-3.6
    slab(s,g,'blue',p,.19,roof)
    for a,b,L in sides(p):
        if L<1:continue
        bays=max(1,round(L/1.86))
        for i in range(bays):
            t=i/bays
            if i%5 in (1,2,4):
                panel(s,g,'Lenovo '+('pane' if i%5!=1 else 'accent'),a,b,.25,roof-.19,.04,t,(i+1)/bays)
            desk(s,g,a,b,t,.13,.21,.29,roof-.26,'frame',.165)
            if i%3==0:
                desk(s,g,a,b,t,.33,.21,.38,roof-.27,'chalk',.23)
        for i in range(count):
            z=.3+(roof-.4)*i/count
            panel(s,g,'Lenovo band',a,b,z,z+.24,.082)
            panel(s,g,'Lenovo fin',a,b,z+.24,z+.36,.1)
        if L>16:
            desk(s,g,a,b,.5,L*.34,5.68,3.26,.31,'porcelain',1.54)
    plant(s,g,p,roof,'tech')
    rim(s,g,p,roof+.81,'frame',.42,2.79)
    for a,b,L in sides(p):
        if L>4:
            for dz in (1.14,1.91,2.68):
                panel(s,g,'Lenovo band',a,b,roof+dz,roof+dz+.24,.1)


def original_finishes(s,doc):
    """Use the original tower materials from the pinned 6822de2 GLB.
    Keep separate names for the rebuilt parts so the mesh batches stay intact.
    """
    source={m['name']:m for m in doc['materials']}
    aliases={
        # One finish across the 116 m tangent. The slope's changing normal
        # supplies its shading without a horizontal colour step at the join.
        'HH3 / ice glass':('EHC pane','EHC cool','EHC slope','Lex glass','Lex sky'),
        'HH3 / lobby':('EHC base','Lex lobby'),
        'HH3 / silver':('EHC fin','EHC border','EHC cap','Lex hood','Lex fin'),
        'HH3 / shadow':('EHC slot','EHC dark','Lex joint'),
        'HH3 / screen':('EHC rail',),
        'HH3 / sea glass':('Lex shaded',),
        'Bay2 blue':('CICC glass','CICC window','Lenovo pane','Lenovo band'),
        'Bay2 skin':('CICC ice','CICC clear corner','Lenovo accent'),
        'Bay2 night':('CICC navy',),
        'Bay2 grille':('CICC smoke',),
        'Bay2 frame':('Lenovo fin',),
        'Bay2 silver':('CICC silver',),
        'Bay2 porcelain':('CICC truss',),
        'Bay2 brass':('CICC brass','Lex bronze'),
        'Bay2 tile':('CICC interior',),
    }
    for name,labels in aliases.items():
        mat=source[name]
        assert 'baseColorTexture' not in mat['pbrMetallicRoughness']
        for label in labels:
            s.materials[label]=dict(deepcopy(mat),name=label)


def shop_finishes(s):
    # B1485 and B2848 used the City mixed 1 texture. The rebuilt walls have
    # separate panes and piers. Reuse the three source colours on those parts.
    wall,glass,trim=PAL['mixed'][1]
    colours={'sand':wall,'frame':wall,'chalk':wall,'glass':glass,'suite':glass,
             'glaze':glass,'edge':trim,'porcelain':trim}
    for name,rgb in colours.items():
        s.mat('Gallery '+name,rgb,.035,.73)
    for k in ('B1485','B2848'):
        group=atrium.NAMES[k]
        s.groups[group]={('Gallery '+name[5:] if name.startswith('Bay2 ') and name[5:] in colours else name):batch
                         for name,batch in s.groups[group].items()}


def build():
    src,out=WORK/'base',WORK/'next'
    assert hashlib.sha256((src/MODEL).read_bytes()).hexdigest()==BASE
    out.mkdir(exist_ok=True)
    base=read_glb(src/MODEL)
    e=base[0]['extras']
    s=Scene()
    original_finishes(s,base[0])
    at=draw(s,e)
    lexin(s,e)
    for k in ('B2881','B2908'):
        lenovo(s,e,k)
    roads=surface(data('osm/district-refined.json.gz'),'road',(-1130,-220,-531,400))
    atrium.crown(s,e,roads)
    atrium.diagonal(s,e)
    atrium.commercial(s,e,roads)
    shop_finishes(s)
    plans=sp.union_all([shape(e['footprints'][k]) for k in ('B2912','B2036')])
    assert sp.Polygon(at(0)).symmetric_difference(plans).area<.001
    for z in range(211):
        p=sp.Polygon(at(z)).buffer(0)
        assert p.is_valid and p.difference(plans).area<.01 and p.disjoint(roads)
    assert np.allclose(at(116),at(210))
    tile=WORK/'facades.glb'
    print(s.save(tile))
    groups={'B2912':TOWER,'B2036':WING,'B0477':LEX,**{k:e['revisionProjects'][k] for k in ('B2881','B2908')}}
    groups.update(atrium.NAMES)
    doc,blob=combine(base,read_glb(tile),crop_parts(*base,['B2036','B1485','B2848']),replace_paths=set(groups.values())-{WING})
    e=doc['extras']
    assert not any(m.get('extras',{}).get('atlasGlazing') for m in doc['materials'])
    e['facadeStudy']={'materials':0,'projects':groups,'joinHeightEstimate':JOIN}
    index={r[0]:r for r in e['cityIndex']}
    index['B2036'][1]='卓越后海金融中心 · 斜面基座'
    for code,name in [('B2848','联想后海中心东南侧 · 商业街区'),('B1485','联想后海中心南侧 · 低层楼')]:
        index[code][1]=name
        index[code][11]='地图轮廓与航片参考立面'
    index['B2036'][5]=JOIN
    index['B2036'][11:13]=['塔身延伸部件','实拍与相邻底图轮廓']
    e['metrics']['B2036'][3]='斜面收拢高度估算，与主塔为一体'
    for k,g in groups.items():
        e['revisionProjects'][k]=g
        if k in ('B2912','B2036'):
            extra=' | '.join([SOURCE,*PICTURES])
            details=['实拍参考，转折高度及曲率估绘','下段幕墙向外舒展，竖肋随曲面弯转，侧边内收。B2036 为同一主塔的外伸部分']
        elif k=='I0614':
            extra='用户提供楼体照片，未嵌入'
            details=['楼名、圆角半径和中庭进深待核','倒三角银边沿圆角玻璃绕过两面，斜撑位于幕墙内，屋顶保持完整']
        elif k in ('B2848','B1485'):
            extra='https://www.arcgis.com/home/webmap/viewer.html?center=113.937003,22.518268&level=19&basemap=satellite'
            details=['名称按方位暂称','屋面遮挡明显，退台、天井、窗带和设备位置为估绘']
        elif k=='B0477':
            extra=' | '.join([LXREF,LXDESIGN,LXREPORT,'用户提供双楼实拍，未嵌入'])
            details=['双楼实拍、逸湖五街街拍与 NBBJ 方案对照，西面遮挡段和标高估绘',
                     '东、南面折带在东南角上部交汇，北、西面在西北角中下部交汇。三角门厅位于西南角']
        else:
            extra=LENREF
            details=['实拍参考，玻璃色调随视角变化','银灰立柱、窗带与蓝灰玻璃，背立面按同类分格估绘']
        e['metrics'][k][4:]=details
        old=e['revisionSources'].get(k,'')
        e['revisionSources'][k]=' | '.join(filter(None,[old,extra]))
    for i,f in enumerate(TABLES):
        with (src/f).open(encoding='utf-8-sig',newline='') as stream:
            table=list(csv.reader(stream))
        for r in table[1:]:
            k=r[0]
            if k not in groups:continue
            r[1]=index[k][1]
            r[5]=index[k][5]
            if k=='I0614':
                if i:r[2:5]=e['metrics'][k][:3]
                else:
                    r[3:5]=index[k][3:5]
                    r[7:11]=index[k][7:11]
            if i:
                r[7:10]=e['metrics'][k][3:]
            else:
                r[11:13]=index[k][11:13]
                r[13]=' | '.join(dict.fromkeys((r[13]+' | '+e['revisionSources'][k]).split(' | ')))
                r[14]=groups[k]
        with (out/f).open('w',encoding='utf-8-sig',newline='') as stream:
            csv.writer(stream).writerows(table)
    write_glb(out/MODEL,doc,blob)
    result=read_glb(out/MODEL)
    verify(*result,out)
    finishes={m['name']:m['pbrMetallicRoughness'] for m in result[0]['materials']}
    assert finishes['EHC pane']==finishes['EHC slope']==finishes['EHC cool']
    heights={}
    for path,v,t in meshes(*result):
        for k,g in groups.items():
            if path==g or path.startswith(g+'/'):
                heights[k]=max(heights.get(k,0),float(v[t,1].max()))
        assert path!=TOWER+'/Folded glass'
    for k,g in groups.items():
        assert abs(heights[k]-index[k][5])<.4,(k,heights[k])
    print('Original palette, top checks',heights)


if __name__=='__main__':
    build()

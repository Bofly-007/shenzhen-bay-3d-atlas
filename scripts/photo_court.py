"""Revise camera-visible facades using two published photographs from SZU."""
import csv,math
from pathlib import Path
import shapely as sp
from frames_court import (ROOT,MODEL,BASE,KEYS,scene,palette,paint,base,roof,SPEC,links,
                          read_glb,combine,verify,meshes,shape,TABLES)
import numpy as np
WORK=ROOT/'dist/photo/court'
SOURCE=ROOT/'dist/frames/edition'
REPORT=ROOT/'全景建筑版/实景核对'
PAN='https://www.szu.edu.cn/images/my/240626campusview4.jpg'
CLOSE='https://www.szu.edu.cn/images/my/240626campusview6.jpg'
INDEX='https://www.szu.edu.cn/xxgk/xyfg/yhxq.htm'
EDITS={
 'B2873':'双塔左侧较低位置可见浅色实带，幕墙深色，白框隔层交错。',
 'B2872':'双塔右侧较高位置可见浅色实带，白框隔层交错，保留屋面分隔。',
 'B0496':'双塔右侧高楼采用跨多层的白色粗框，层间玻璃为深灰色。',
 'B1893':'临路折角白楼的连续窗带改为独立小方窗，保留转角。',
 'B1895':'临路白楼以小方窗为主，个别位置出现竖向组合开口。',
 'B1956':'浅色高楼外墙以方窗阵列为主，端面近乎实墙。',
 'B1942':'折线高楼的浅色主体与方窗，保留两翼夹角。',
 'B1981':'广场后方高翼可见浅色外墙深窗，保留短端实墙。',
 'B2185':'致理楼 B 近照可见外挑白色体块、深蓝玻璃、架空层、方柱和端墙局部开口。'
}


def build(s,k,p,h):
    g=BASE+k
    n=SPEC[k][1]
    dark=k in ('B2873','B2872','B0496')
    twin=k in ('B2873','B2872')
    cap=h-min(2.9 if h>50 else 2.2,(h-.23)*.18)
    roof(s,k,g,p,cap,h,SPEC[k][2])
    if k=='B2185':
        base(s,g,'shadow',p.buffer(-1.28,join_style='mitre'),.23,3.91)
        base(s,g,'shell',p,3.91,4.96)
        base(s,g,'shell',p,8.2,cap)
    else:
        base(s,g,'pcCharcoal' if dark else 'shell',p,.23,cap)
    q=list(sp.orient_polygons(p).exterior.coords)
    for a,b in zip(q,q[1:]):
        length=math.dist(a,b)
        dx=(b[0]-a[0])/length
        dy=(b[1]-a[1])/length
        def pt(t,z,r):return a[0]+t*dx+r*dy,a[1]+t*dy-r*dx,z
        def band(m,l,r,z,t,d):
            if l<r and z<t:paint(s,g,m,[pt(l,z,d),pt(r,z,d),pt(r,t,d),pt(l,t,d)])
        def frame(l,r,z,t,d):
            band('ice',l,r,z,t,d)
            paint(s,g,'joint',[pt(l,z,.02),pt(r,z,.02),pt(r,z,d),pt(l,z,d)])
            paint(s,g,'ice',[pt(l,t,.02),pt(l,t,d),pt(r,t,d),pt(r,t,.02)])
            for X in [l,r]:paint(s,g,'tin',[pt(X,z,.02),pt(X,z,d),pt(X,t,d),pt(X,t,.02)])
        if k=='B2185':
            cols=max(1,round(length/6.6))
            for j in range(cols):
                s.box(g,'Bay2 fcjoint',*pt((j+.5)*length/cols,4.92,-.75),.62,.62,3.29)
            if length>58:
                band('pcBlue',.2,length-.2,8.28,cap-.12,.07)
                for x in np.arange(.34,length-.29,1.49):band('ink',x,x+.08,8.28,cap-.09,.14)
                for z in np.linspace(8.28,cap-.2,9):band('ink',.2,length-.2,z,z+.08,.14)
            elif length>9:
                c=max(1,round(length/4.86))
                for j in range(c):
                    x=(j+.5)*length/c
                    for u in (10.41,14.53):
                        if j%3==1 and u>11:continue
                        w=.25 if j%3==2 else .94
                        band('shadow',x-w,x+w,u-1.06,u+1.06,.06)
            continue
        step=(cap-.23)/n
        if dark:
            for j in range(n):
                z=.23+j*step
                band('joint',0,length,z,z+.14,.08)
                if twin:
                    frame(0,length,z,z+.31,.36)
                    w=length/4
                    for x in np.arange(0 if j%2 else .5*w,length,w):
                        frame(max(x-.18,0),min(length,x+.18),z+.31,z+step,.37)
                    target=10 if k=='B2873' else 19
                    if target-1<=j<=target+1:
                        for m in range(4):
                            if j==target+(m-1)//2:band('shell',m*w,(m+1)*w,z,z+step,.38)
                elif j%4==0 and length>8:
                    frame(0,length,z,z+.53,.57)
                    for t in (0,.5 if j%8 else .32,.97):
                        frame(t*length,min(length,t*length+.69),z+.53,min(z+step*4,cap),.56)
            frame(0,length,cap-.36,cap,.32)
        else:
            if length<7:continue
            c=max(1,round(length/(3.18 if length>28 else 4.3)))
            if length<24 and k in ('B1956','B1981'):c=1
            w=length/c
            for j in range(c):
                u=w*(j+.5)
                for i in range(n):
                    z=.23+(i+.23)*step
                    a1=min(.64,w*.23)
                    if k in ('B1893','B1895'):a1=min(.52,w*.19)
                    if k in ('B1893','B1895') and length>38 and j in (c//3,2*c//3) and i==n//2:
                        band('pcShade',u-a1,u+a1,z,z+step*1.48,.045)
                        band('shadow',u-a1+.09,u+a1-.09,z+.12,z+step*1.48-.04,.067)
                    band('pcShade',u-a1,u+a1,z,z+step*.49,.045)
                    band('shadow',u-a1+.09,u+a1-.09,z+.12,z+step*.49-.04,.067)
                    band('tin',u-a1,u+a1,z,z+.08,.09)


def apply(doc,blob):
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    s=scene()
    palette(s)
    for name,value in [('pcBlue','223f64'),('pcCharcoal','293c44'),('pcShade','967b66')]:
        s.mat('Bay2 fc'+name,value,.19,.38)
    rows={r[0]:r for r in doc['extras']['cityIndex']}
    paths={m['name'] for m in doc['meshes']}
    for k in EDITS:
        assert BASE+k in paths
        build(s,k,shape(doc['extras']['footprints'][k]),rows[k][5])
    tile=WORK/'photo.glb'
    print(s.save(tile))
    item=read_glb(tile)
    for path,xyz,ix in meshes(*item):
        a=xyz[ix].astype(float)
        assert np.isfinite(a).all() and np.all(np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)>1e-7)
    out,b=combine((doc,blob),item,{},replace_paths={BASE+k for k in EDITS})
    e=out['extras']
    notes=[]
    for k in KEYS:
        if k not in EDITS:
            notes.append([k,rows[k][1],'保留原估绘','未取得可可靠配到该部件的新实景。','',''])
            continue
        links_=links(PAN,CLOSE) if k=='B2185' else PAN
        caveat='楼高沿用原清单。照片可见面用于校色与窗格划分，背面、分格尺寸和遮挡处仍为估绘。'
        e['metrics'][k][5]=EDITS[k]+caveat
        e['revisionSources'][k]=links(e['revisionSources'].get(k,''),links_)
        e['evidenceGrades'][k]='深大官方实景 · 立面估绘'
        notes.append([k,rows[k][1],'校方实景参照',EDITS[k],caveat,links_])
    with (REPORT/'校园逐项照片核对.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['编号','名称','状态','实景支持范围','限制','照片'])
        w.writerows(notes)
    return out,b


def update_tables(doc,folder):
    e=doc['extras']
    for i,t in enumerate(TABLES):
        path=Path(folder)/t
        with path.open(encoding='utf-8-sig',newline='') as fp:table=list(csv.reader(fp))
        for row in table[1:]:
            k=row[0]
            if k not in EDITS:continue
            if i:row[9]=e['metrics'][k][5]
            else:row[13]=links(row[13],e['revisionSources'][k])
        with path.open('w',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(table)


if __name__=='__main__':
    doc,blob=apply(*read_glb(SOURCE/MODEL))
    for t in TABLES:(WORK/t).write_bytes((SOURCE/t).read_bytes())
    update_tables(doc,WORK)
    verify(doc,blob,WORK)

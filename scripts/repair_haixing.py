"""Shenzhen University Zhaoxi Building and the four eastern Hanxi towers."""
import csv
import math
from pathlib import Path

import numpy as np
import shapely as sp

from atlas2_audit import ROOT, MODEL, meshes, shape
from atlas2_sites import slab, rim, facade
from bay_blocks import rect
from build_atlas2 import TABLES, verify
from build_directory_atlas import read_glb, combine
from build_sites import scene, links
from city_detail import indexed, points
from one_bay import panel
from replace_mapped_parts import crop_parts, _array
from yuehai_streets import flat

BASE=ROOT/'dist/detail_area/edition'
WORK=ROOT/'dist/repair_haixing'
REPORT=ROOT/'全景建筑版/七图复核'
PREFIX='Buildings/Haixing south/'
PHOTO='https://www.arcgis.com/home/webmap/viewer.html?center=113.93044,22.52999&level=19&basemap=satellite'
POI='https://map.baidu.com/poi/'
HANXI=links(POI+'3718b3de2cae760976e5b6bd',POI+'a895503615b1c1c503ff2d3d',POI+'a852d1d03f1db7d6c26c1498',
            'https://news.sohu.com/a/992757290_121649379')
FLOORS={'B0408':53,'B0410':51,'B0411':27,'B0412':53}
SCHOOL=links(POI+'cd636e9708a12dd0bb17e78e','https://www.openstreetmap.org/way/629940896',
             'https://huggingface.co/datasets/zhu-xlab/GBA.LoD1')
# Local offsets in the zoom 19 satellite mosaic. The southeast wing of B0410
# is partly obscured and its roof displacement is less certain.
SITES={
    'B0408':('翰熙典居东区南塔',175.,(282,228),'南侧长条外挑阳台、西北斜翼和屋顶两处机间'),
    'B0410':('翰熙典居东区沿路塔楼',168.,(250,200),'斜向长立面、中段凹槽和北端设备区'),
    'B0411':('翰熙典居东区东北办公塔',130.,(198,178),'扇形转角、折线白色外檐和斜置机房'),
    'B0412':('翰熙典居东区西北塔',174.,(296,238),'北侧缺口、南向阳台、中央白色机房和两侧设备带'),
    'B0413':('深圳大学朝夕楼',29.5,None,'西北切角、内退屋面与浅色楼梯间')}
TOWERS=set(SITES)-{'B0413'}
LOW=['G0403','G0633','G1307','G1369','G1878','G2073','G2131']


def separate(base,plans):
    # Keep the unrelated school buildings, shared podiums and small low roofs.
    changes=crop_parts(*base,TOWERS)
    selection=sp.union_all([plans[k].buffer(.91) for k in TOWERS])
    counts={}
    for group,material,p in indexed(base):
        if group!='Buildings/Facade and roof survey/-5 3':continue
        pos=points(base,p,3)
        pick=sp.contains_xy(selection,pos[:,:,0],pos[:,:,2]).all(1)
        if not pick.any():continue
        assert pos[pick,:,1].max()<5.07
        counts[material]=int(pick.sum())
        f=_array(*base,p['indices']).reshape(-1,3)
        changes[p['indices']]=f[~pick].tobytes()
    assert counts=={'coping':208,'shade':208,'seam':156},counts
    old={'Buildings/SZU infill/Details '+k for k in TOWERS}
    old.add('Buildings/SZU infill/B0413')
    return changes,old


def walls(s,g,k,p,h):
    campus=k=='B0413'
    z=4.4 if campus else 6.5
    core=p.buffer(-.89,join_style='mitre')
    slab(s,g+'/Entrance','reveal',core,.18,z)
    facade(s,g+'/Entrance',core,.3,z,2.8)
    slab(s,g+'/Entrance','frost',p,z,z+.36)
    z+=.36
    g+='/Facade'
    skin=sp.orient_polygons(p.buffer(-.25,join_style='mitre'))
    office=k=='B0411'
    slab(s,g,'hxstone' if campus else 'hxrail' if office else 'hxwall',skin,z,h)
    floors=FLOORS[k]-1 if not campus else round((h-z)/3.52)
    dz=(h-z)/floors
    for a,b in zip(skin.exterior.coords,skin.exterior.coords[1:]):
        length=math.dist(a,b)
        if length<1.25:continue
        outward=(b[0]-a[0])/length
        balcony=not campus and not office and length>10 and (outward>.45 or (k=='B0410' and length>30))
        if length>3.8:
            for i in range(floors):
                bottom=z+dz*i
                panel(s,g,'Bay2 hxglass',a,b,bottom+.23*dz,bottom+.87*dz,.042,.03,.97)
                if balcony:
                    panel(s,g,'Bay2 hxrail',a,b,bottom+.31,bottom+1.03,.57,.025,.975)
                    panel(s,g,'Bay2 frost',a,b,bottom+.06,bottom+.37,.63,.02,.98)
                    dx,dy=(b[1]-a[1])*.63/length,-outward*.63
                    s.mesh(g,'Bay2 hxstone',[(x+d*dx,y+d*dy,bottom+.37) for d,(x,y)
                           in [(0,a),(1,a),(1,b),(0,b)]],[(0,1,2,3)])
                elif length>8:
                    panel(s,g,'Bay2 frost',a,b,bottom+.86*dz,bottom+.93*dz,.17)
        n=max(1,round(length/(3.36 if campus else 3.06)))
        for j in range(1,n):
            width=(.38 if j%3 else .76)/length
            panel(s,g,'Bay2 hxstone' if j%3 else 'Bay2 frost',a,b,z,h,
                  .65 if balcony else .22,j/n-width/2,j/n+width/2)
        if not campus and length>15:
            for side in (0,1-.88/length):
                panel(s,g,'Bay2 frost',a,b,z,h,.69,side,side+.88/length)


def build(s,k,p,h):
    g=PREFIX+k
    z=h-(3.2 if k=='B0413' else 5.05)
    walls(s,g,k,p,z)
    g+='/Roof'
    slab(s,g,'frost',p,z,z+.27)
    flat(s,g,'concrete',p.buffer(-.24,join_style='mitre'),z+.31)
    rim(s,g,p,z+.27,'hxstone',.36,1.17)
    inset=p.buffer(-1.15,join_style='mitre')

    def gear(x,y,w,d,angle,high,vent=False):
        pad=rect(x,y,w,d,angle).intersection(inset)
        assert pad.area>4
        slab(s,g,'hxsteel' if vent else 'hxstone',pad,z+.29,high-.32)
        slab(s,g,'hxrail' if vent else 'frost',pad,high-.32,high)
        if vent:
            for a in np.arange(-w/2+.54,w/2,.98):
                off=math.radians(angle)
                q=rect(x+a*math.cos(off),y+a*math.sin(off),.16,d,angle).intersection(pad)
                flat(s,g,'hxsteel',q,high+.04)
        else:
            rim(s,g,pad,high-.08,'wall',.21,.08)

    if k=='B0408':
        gear(-1618.3,1118.9,9.7,7.4,-5,h)
        gear(-1636.8,1126.4,5,8,-38,h-1.2)
        gear(-1628.8,1113.6,23,3.7,-5,z+1.52,True)
    elif k=='B0410':
        gear(-1585.4,1173,9.36,14,25,h)
        gear(-1592.3,1156.3,9,6.2,25,h-1.45)
        gear(-1578.9,1171.2,4,16,25,z+1.88,True)
    elif k=='B0411':
        gear(-1564,1220,11.2,17,24,h)
        gear(-1555,1225.7,6.4,6.7,24,h-1.76)
        gear(-1557.5,1210.8,4.3,12.8,24,z+1.74,True)
        gear(-1576,1228.3,7.7,3.3,1,z+1.4,True)
    elif k=='B0412':
        gear(-1622.7,1217.6,8.6,10.28,1,h)
        gear(-1633.5,1217.6,4.46,25,1,z+1.91,True)
        gear(-1613.8,1217.5,4.31,25.2,1,z+1.88,True)
        gear(-1623.9,1205.8,11.5,3.9,1,z+1.37,True)
    else:
        terrace=inset.buffer(-3.6,join_style='mitre')
        slab(s,g,'hxwall',terrace,z+.3,z+.87)
        rim(s,g,terrace,z+.87,'frost',.26,.52)
        gear(-1629,1290,15.3,7.3,10,h)
        gear(-1613.5,1282.3,6.3,6,10,h-.56)


def apply(doc,blob):
    if 'repairHaixing' in doc['extras']:return doc,blob
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    e=doc['extras']
    plans={k:sp.orient_polygons(shape(e['footprints'][k])) for k in SITES}
    assert plans['B0413'].contains(sp.Point(-1636.01,1290.37))
    assert plans['B0410'].contains(sp.Point(-1584,1171))
    changes,old=separate((doc,blob),plans)
    s=scene()
    for m,c in dict(hxstone='c5c1b6',hxwall='dfd1c3',hxrail='839b9d',hxglass='586e78',hxsteel='9eaaaa').items():
        s.mat('Bay2 '+m,c,.11,.42)
    for k,(_,h,_,_) in SITES.items():build(s,k,plans[k],h)
    path=WORK/'haixing.glb'
    s.save(path)
    doc,blob=combine((doc,blob),read_glb(path),changes,replace_paths=old)
    high={}
    for group,v,f in meshes(doc,blob):
        assert group not in old and not group.startswith('Buildings/SZU infill/B0413/')
        if not group.startswith(PREFIX):continue
        k=group[len(PREFIX):].split('/')[0]
        assert np.isfinite(v).all()
        high[k]=max(high.get(k,0),float(v[f.ravel(),1].max()))
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    report=[]
    for k,(name,h,shift,note) in SITES.items():
        campus=k=='B0413'
        assert rows[k][5]==5 and abs(high[k]-h)<.01
        rows[k][1:3]=[name,'校园建筑' if campus else '写字楼' if k=='B0411' else '住宅']
        rows[k][5]=h
        rows[k][11:13]=['地图轮廓与航片核对','朝夕楼地图点位在轮廓内' if campus else '按楼盘点位和塔脚方位暂称，楼号待核']
        basis=('全球建筑图集估高 29.5 米，轮廓交并比 0.99，未实测' if campus else
               f'02 地块项目介绍 {h:g} 米、{FLOORS[k]} 层，按航片屋顶位移和建筑用途匹配，单元位置待核')
        e['metrics'][k][3:]=[basis,'立面与屋面配色参考航片，背面遮挡处估绘',note+'。开间及设备尺寸为估绘。']
        e['revisionProjects'][k]=PREFIX+k
        source=links(PHOTO,SCHOOL if campus else HANXI)
        e['revisionSources'][k]=links(e['revisionSources'].get(k,''),source)
        e['evidenceGrades'][k]='地图点位 · 航片估绘'
        report.append([k,name,5,h,high[k],basis,note,source])
    for k in LOW:
        r=rows[k]
        report.append([k,r[1],r[5],r[5],'','遮挡下缺少可识别的高层屋面','保留原有小部件及其估高，未确认实际高度或用途',PHOTO])
    with (REPORT/'海星楼南侧逐栋核对.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['编号','名称或方位暂称','原高m','当前估高m','新建网格最高点m','依据','建模范围','参考资料'])
        writer.writerows(report)
    e['repairHaixing']={'top_m':high,'unresolved_low_parts':LOW}
    print('Haixing',high,flush=True)
    return doc,blob


def update_tables(doc,directory):
    e=doc['extras']
    records={r[0]:r for r in e['cityIndex']}
    for i,name in enumerate(TABLES):
        path=Path(directory)/name
        with (path if path.exists() else BASE/name).open(encoding='utf-8-sig',newline='') as f:
            table=list(csv.reader(f))
        for r in table[1:]:
            k=r[0]
            if k not in SITES:continue
            row=records[k]
            r[1],r[5]=row[1],str(row[5])
            if i:r[7:10]=e['metrics'][k][3:]
            else:
                if k in TOWERS:r[2]='office' if k=='B0411' else 'residential'
                r[11:13]=row[11:13]
                r[13]=links(r[13],e['revisionSources'][k])
                r[14]=PREFIX+k
        with path.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(table)


if __name__=='__main__':
    doc,blob=apply(*read_glb(BASE/MODEL))
    update_tables(doc,WORK)
    verify(doc,blob,WORK)

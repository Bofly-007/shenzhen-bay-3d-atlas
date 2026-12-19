"""Photo-supported facade adjustments for the 47 northern Houhai records.
The original footprint, height, roof groups and metadata keys stay in place.
"""
import csv, math
from pathlib import Path
import numpy as np
from frames_houhai import (
    Scene, edges, inset, slab, shape, meshes, read_glb, combine, links, sync_tables,
    ROOT, MODEL, TABLES, verify,
)

SOURCE=ROOT/'dist/frames/edition'
WORK=ROOT/'dist/photo/north'
REPORT=ROOT/'全景建筑版/实景核对'
LIST=ROOT/'全景建筑版/五图重建/后海逐栋核对.csv'
PENG=links('https://shenzhen.11467.com/info/34565725.htm','https://p0.ssl.qhimgs1.com/t04b807caef7c9acb64.jpg','http://www.douyin.com/note/7344632870532697344','https://p3.ssl.qhimgs1.com/t047e5c8d1a61d412f9.jpg')
SUN=links('http://yg-bx.cn/','https://p0.ssl.qhimgs1.com/t04ffe68c4878bddde4.jpg','http://shenzhen.11467.com/info/34871785.htm','https://p0.ssl.qhimgs1.com/t04204a694469326664.jpg','https://p0.ssl.qhimgs1.com/t0423d9b383f16638c0.jpg')

EDITS={
    'B2898':'东塔深蓝灰窗墙、浅米色粗竖框、横向窗台及通高透空顶栅。',
    'B2899':'西塔按原削角分面，深色玻璃、浅米色外框和顶部竖向格栅。',
    'B1891':'鹏润达上层商业体量采用银蓝玻璃、内退通廊、错层框边及侧面遮阳格栅。',
    'B2192':'鹏润达南裙楼按临街实景设置细竖框、外挑箱体边框、底层柱廊和展板。',
    'B2540':'阳光金融主塔改为日间蓝灰反光玻璃、圆角连续窗、深色水平遮阳板与金属竖肋。',
    'B1540':'航天科技南塔旁裙房按街景改成浅灰实板、内退窄窗、层间挑檐与底层柱廊。',
    'B2885':'五矿金融中心按街景区分白色横板带翼和通透玻璃翼，增加错位分界及深色设备带。',
    'B0611':'悦府一期二塔按浅色跨层格框与棕灰端墙调整折线立面，保留退台。',
    'B0613':'悦府一期一塔增加棕灰竖墙、通高白框及双层分格，沿用长翼转折。',
    'B2892':'悦府二期一塔改为深铜色通高墙、窄白框和细分玻璃窗，区分顶部退层。',
}
KEPT={
    'B2063':'木棉花酒店已表达外立面交叉菱格与局部切口。照片不足以核定背面缺口。',
    'B2876':'南塔既有上段凹口及玻璃竖缝。照片未展示全部立面，保留原分段。',
    'B2915':'北塔已有顶部缺口和设备带。远景无法准确确认檐口进深。',
    'B2879':'现有立面有折面窗与斜向收口。现有照片未能核定屋顶设备。',
    'B2922':'已表达深创投交错竖向外框。留用既有主体，屋面布置仍为估绘。',
}
CAVEAT='高度沿用清单。楼层分隔、具体材质、构件尺寸、背面及遮挡区域均为估绘。'
PEND={'B2898','B2899'}
PODIUM={'B2192','B1891','B1540'}
HOMES={'B0611','B0613','B2892'}
PALETTE={'ink':'243442','slate':'385971','blue':'5181a1','shade':'344556','glaze':'677f99','smoke':'3d5062','silver':'b2bcc1','stone':'d6ceba','cream':'e1dfd8','white':'e6e6e0','grey':'858e92','cedar':'62534b','wine':'533d3b'}

def facade(scene,g,k,p,h,count):
    # Match the retained top deck, soffits and original setback elevations.
    if k=='B2540':p=p.buffer(-3).buffer(3,quad_segs=3).simplify(.65)
    z0=.24
    top=h-(1.08 if k in PODIUM else min(8.,(h-z0)*.051))
    if k=='B2885':top=h-9.2
    lobby=z0+min((top-z0)/count*1.52,7.7)
    Z=[z0,*np.linspace(lobby,top,count)]
    trim=.16 if k in PODIUM else .57
    groups=[(0,1,inset(p,trim))]
    if k in HOMES:groups.extend([(1,count-2,p),(count-2,count,inset(p,.59))])
    else:groups.append((1,count,p))
    for start,end,q in groups:
        lo,hi=Z[start],Z[end]
        # The shopfront glass sits behind the outer line of the columns.
        surface=inset(q,1.36) if not start and k in PODIUM else q
        mat='ink' if not start or k in HOMES else 'glaze' if k=='B2540' else 'blue' if k in PODIUM or k=='B2885' else 'slate'
        slab(scene,g,mat,surface,lo,hi)
        for a,b in edges(q):
            length=math.dist(a,b)
            if length<.42:continue
            dx=(b[0]-a[0])/length
            dy=(b[1]-a[1])/length
            def xyz(t,z,r):
                return a[0]+dx*t+dy*r,a[1]+dy*t-dx*r,z
            def band(m,x,y,u,v,d):
                if y-x<.008 or v-u<.008:return
                scene.mesh(g,m,[xyz(x,u,d),xyz(y,u,d),xyz(y,v,d),xyz(x,v,d)],[(0,1,2,3)])
            def beam(m,x,y,u,v,d,back=.012):
                if y-x<.008 or v-u<.008:return
                vs=[xyz(t,z,r) for z in (u,v) for t,r in [(x,back),(x,d),(y,d),(y,back)]]
                scene.mesh(g,m,vs,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(4,5,6,7),(0,3,2,1)])
            def posts(m,pitch,width,depth,bot=lo,tip=hi,back=.01):
                n=max(1,round(length/pitch))
                for x in np.linspace(0,length,n+1):
                    beam(m,max(0,x-width/2),min(length,x+width/2),bot,tip,depth,back)
            if not start:
                if k in PODIUM:
                    posts('cream',6.4,.72,.18,back=-1.45)
                    for u in np.linspace(lo+.39,hi-.27,5):
                        band('silver',0,length,u,u+.102,-1.23)
                else:posts('silver',2.05,.136,.25)
                continue
            if k in PEND:
                # Broad photo-visible piers, one opening per bay, slatted crown.
                pitch=4.55 if length>40 else 5.1
                posts('stone',pitch,.92,.56)
                posts('silver',length/(max(1,round(length/pitch))*3),.069,.109)
                for v in Z[2:]:
                    band('shade',0,length,v-1.09,v-.22,.045)
                    beam('stone',0,length,v-.49,v-.07,.31)
                posts('stone',.82,.188,.36,hi,h-.38)
                posts('stone',pitch,.56,.41,hi,h-.38)
                beam('cream',0,length,h-.38,h,.65,-.3)
                continue
            if k=='B2540':
                if length<10:
                    posts('silver',1.7,.061,.088)
                    for v in Z[2:]:
                        band('smoke',0,length,v-.131,v-.044,.049)
                    continue
                n=max(1,round(length/4.16))
                step=length/n
                posts('silver',step,.37,.42)
                for j in range(n):
                    x=j*step
                    for t in (x+step/3,x+2*step/3):
                        band('shade',t-.041,t+.041,lo,hi,.24)
                for v in Z[2:]:
                    band('shade',0,length,v-.89,v-.12,.031)
                    for j in range(n):
                        x=j*step
                        for u in (v-.89,v-.41):
                            beam('shade',x+.29,x+step-.29,u,u+.116,.62)
                continue
            if k in PODIUM:
                beam('stone',0,length,hi-.48,hi,.46)
                beam('stone',0,length,lo,lo+.48,.46)
                if k=='B1540':
                    band('cream',0,length,lo+.49,hi-.48,.105)
                    posts('grey',2.84,.041,.14)
                    if length>12:
                        for v in np.linspace(lo+.66,hi-2.15,4):
                            band('ink',length*.24,length*.83,v,v+.55,.18)
                            beam('stone',length*.21,length*.83,v-.21,v,.57)
                        band('slate',length*.13,length*.24,lo+.56,hi-.5,.19)
                    continue
                posts('silver',1.37,.14,.23)
                posts('stone',length,.98,.49)
                if k=='B1891':
                    for v in Z[2:-1]:band('smoke',0,length,v-.27,v-.08,.056)
                    band('ink',0,length,lo+.48,lo+2.02,.154)
                    if length>35 and dy<.55:
                        for x in np.arange(.62*length,.79*length,.81):
                            beam('stone',x,x+.28,lo+.55,hi-.5,.59)
                elif length>80 and dx>.8:
                    for f in (.083,.185,.29,.67,.83):
                        x=length*f
                        beam('stone',x-4.13,x+4.13,lo+1.1,hi-.97,.42)
                        band('smoke',x-3.86,x+3.86,lo+1.4,hi-1.26,.46)
                continue
            if k=='B2885':
                posts('silver',1.46,.108,.205)
                width=length*.39 if abs(dx)>.8 else length if dy<0 else length*.29
                beam('white',0,.79,lo,hi,.51)
                beam('silver',width-.54,width,lo,hi,.329)
                for i,v in enumerate(Z[2:],2):
                    band('slate',0,length,v-1.31,v-.09,.05)
                    beam('white',0,width,v-1.24,v-.125,.41)
                    band('silver',width,length,v-.35,v-.12,.138)
                    if i in (15,27):
                        band('ink',.8,length,v-3.43,v-.21,.215)
                        for x in np.arange(.8,length-.12,.73):band('grey',x,x+.107,v-3.43,v-.21,.25)
                continue
            if k in HOMES:
                second=k=='B2892'
                dark='wine' if second else 'cedar'
                frame='white' if not second else 'silver'
                slots=max(1,round(length/4.02))
                first=length*.19 if length>10 else length*.38
                band(dark,0,first,lo,hi,.188)
                if length>12:
                    band('smoke',first,length,lo,hi,.034)
                    beam(frame,length-.74,length,lo,hi,.42)
                for x in np.linspace(0,length,slots+1):
                    beam(frame if x>=first else dark,max(0,x-.215),min(x+.215,length),lo,hi,.39)
                posts('grey',length/(slots*3),.066,.108)
                for j in range(start+1,end+1):
                    v=Z[j]
                    band('shade',first,length,v-.56,v-.069,.096)
                    if (j-start)%2==0:
                        band(frame,first,length,v-(.17 if second else .68),v-.02,.29)
                        band(dark,0,first,v-.68,v-.02,.26)
                if length>18:
                    w=length*.128
                    if second:beam(dark,length*.51,length*.51+w,lo,hi,.44)
                    else:beam('cream',first-.45,first+.54,lo,hi,.52)

def apply(doc,blob):
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    rows={a[0]:a for a in doc['extras']['cityIndex']}
    with LIST.open(encoding='utf-8-sig',newline='') as fp:
        data={a[0]:a for a in list(csv.reader(fp))[1:] if rows[a[0]][4]>0}
    assert len(data)==47 and (EDITS.keys()|KEPT.keys())<=data.keys()
    scene=Scene()
    for name,col in PALETTE.items():
        scene.mat(name,col,.21,.29 if name in ('blue','glaze','slate','smoke') else .54)
    paths=set()
    for k in EDITS:
        g=data[k][-1]+'/Curtain wall'
        paths.add(g)
        facade(scene,g,k,shape(doc['extras']['footprints'][k]),rows[k][5],int(data[k][5]))
    assert paths<={m['name'] for m in doc['meshes']}
    tile=WORK/'photo.glb'
    print(scene.save(tile),flush=True)
    item=read_glb(tile)
    for path,xyz,ix in meshes(*item):
        a=xyz[ix].astype(float)
        assert np.isfinite(a).all() and np.all(np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)>1e-7),path
    out,b=combine((doc,blob),item,{},replace_paths=paths)
    e=out['extras']
    rows={a[0]:a for a in e['cityIndex']}
    audit=[]
    for k,v in data.items():
        if k in PEND or k in ('B1891','B2192'):refs=PENG
        elif k=='B2540':refs=SUN
        else:
            parent='B2876' if k=='B1540' else k
            refs=links(*[url for url in data[parent][-2].split(' | ') if 'images.skyscrapercenter.com/' in url])
        if k in EDITS:
            assert refs
            status='实景参照修订'
            note=EDITS[k]
            caveat=CAVEAT
            e['metrics'][k][5]=note+caveat
            e['revisionSources'][k]=links(e['revisionSources'][k],refs)
            e['evidenceGrades'][k]='项目实景参照 · 立面估绘'
            rows[k][12]='项目实景、底图与既有标高，局部估绘'
        elif k in KEPT:
            assert refs
            status='已比对保留'
            note=KEPT[k]
            caveat='保留此前估绘，照片只覆盖局部视角。'
        else:
            status='待核'
            note='缺少能可靠配到此编号的照片。'
            if k in ('B1487','B2808','B1394'):
                note='阳光金融旁的低楼有街景，但图中圆角建筑与此编号未能唯一匹配。'
            if k=='B2795':note='航天科技两塔间的连接体在照片里受到遮挡，无法可靠辨认细节。'
            refs=''
            caveat='沿用原模型，未据照片修订。'
        audit.append([k,rows[k][1],status,note,caveat,refs,v[-1]])
    with (REPORT/'北段逐项照片核对.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['编号','名称','状态','实景支持范围或缺口','限制','实景资料','模型组'])
        w.writerows(audit)
    missing=[k for k in data if k not in EDITS and k not in KEPT]
    (REPORT/'北段实景说明.md').write_text(
        '# 后海北段实景核对\n\n'
        '范围为《后海逐栋核对.csv》中北坐标大于零的 47 项。主楼与附楼按原清单分列，连廊和翼部也可能有独立编号。\n\n'
        '10 项按项目实照修订外墙，5 项有照片可比对并保留现状，32 项仍缺少可可靠对应的照片。编号、照片链接、修订内容和未核原因见《北段逐项照片核对.csv》。\n\n'
        '鹏润达广场参照能辨认楼名的街景和另一角度的商业裙房照。阳光金融采用日间照片判断玻璃色调，夜景用于观察转角和分窗。航天科技广场、五矿金融中心、悦府等按项目档案照片观察。商业网站照片不提供测量依据。\n\n'
        '只替换对应的幕墙组件，保留原高度、底面、屋顶设备和其他建筑。'+CAVEAT+'未复制企业标识和广告内容。\n\n'
        '## 待核的 32 项\n\n'+'、'.join(missing)+'。\n',encoding='utf-8')
    return out,b

def update_tables(doc,folder):
    sync_tables(doc,Path(folder),EDITS)

if __name__=='__main__':
    doc,blob=apply(*read_glb(SOURCE/MODEL))
    for t in TABLES:(WORK/t).write_bytes((SOURCE/t).read_bytes())
    update_tables(doc,WORK)
    verify(doc,blob,WORK)

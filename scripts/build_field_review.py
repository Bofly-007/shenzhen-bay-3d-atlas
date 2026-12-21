"""Make a site review from the immutable roads stage, not a previously repacked viewer."""
import csv, hashlib, json, subprocess
from pathlib import Path
import numpy as np
import shapely as sp
from atlas2_audit import ROOT, MODEL, meshes, shape
from build_atlas2 import TABLES, verify
from build_directory_atlas import read_glb,write_glb,combine
import field_roads
import field_towers

BASE=ROOT/'dist/roads/edition'
WORK=ROOT/'dist/field-review'
DEST=WORK/'edition'
GROUPS={'B1980':'Buildings/Research courts/B1980','B2761':'Projects/Huiyun Center'}
SOURCES={
    'B1980':['https://www.capol.cn/cn/view.aspx?id=551','https://www.wxdsxuanzhi.cn/','https://www.weixing-dasha.cn/index.html'],
    'B2761':['https://www.credaward.com/project/365009/',
             'https://www.szmc.net/shentiezhiye/xiangmuzhongxin/ziakaifaxiangmu/rushixiangmu/202407/104081.html'],
    'B2676':['https://www.designboom.com/architecture/unit-a8-music-group-shenzhen-04-25-2014/',
             'https://www.szszw.com.cn/xinfang/office/2056.html']}

def update(e):
    rows={r[0]:r for r in e['cityIndex']}
    for k,refs in SOURCES.items():
        e['revisionSources'][k]=' | '.join(dict.fromkeys([*e['revisionSources'][k].split(' | '),*refs]))
        e['evidenceGrades'][k]='实景及航片对照，未见部位估绘'
    rows['B1980'][5]=90.
    rows['B1980'][11:13]=['按实景及航片重建','设计方立面高度、入口实拍和航片']
    e['metrics']['B1980'][3:]=['按华阳国际项目资料中的90米双曲面墙取立面高度；非屋面标高实测值。',
        '三角状采光顶及浅色格栅，边缘圆角按航片估绘。',
        '依据设计说明及实拍复原白色双曲面石墙、中央百叶、错列内凹黑色条窗及玻璃雨棚；背面、窗距和曲率估绘，照片日期未核。']
    e['metrics']['B2761'][3:]=['沿用图鉴主塔359米标高。',
        '按项目屋顶照片复原方形退台、周边框架及内退顶层。',
        '结合东南、东北及冠部实拍，修正梯形凹口、外挑平台、银灰边框和设备带；朝向按周边地标判断，框深及背面估绘。']
    a=e['fourTowers']['B2676'];a['sources']+=SOURCES['B2676']
    a['description']+='两端折面按同一种玻璃底色处理，保留受光差异及原分缝。'
    e['metrics']['B2676'][5]=a['description']+a['estimate']
    e['metrics']['B2908'][4]='航片可见内外圈及 H 字圆坪，标线宽度、机电尺寸及标高估绘。'
    for file in TABLES:
        with (BASE/file).open(encoding='utf-8-sig',newline='') as src,(DEST/file).open('w',encoding='utf-8-sig',newline='') as dst:
            w=csv.writer(dst)
            for row in csv.reader(src):
                k=row[0]
                if k in SOURCES:
                    row[5]=rows[k][5]
                    if file==TABLES[0]:
                        row[11:13]=rows[k][11:13]
                        row[13]=' | '.join(dict.fromkeys(row[13].split(' | ')+e['revisionSources'][k].split(' | ')))
                    else:row[7:]=e['metrics'][k][3:]
                if file==TABLES[1] and k=='B2908':row[8]=e['metrics'][k][4]
                w.writerow(row)

def unchanged(doc,b):
    digest=hashlib.sha256()
    for name,v,ix in meshes(doc,b):
        if name==doc['extras']['revisionProjects']['B2908']+'/Apron markings':continue
        if name.startswith(('Buildings/','Landmarks/','Projects/')) and not any(name==g or name.startswith(g+'/') for g in GROUPS.values()):
            if name.startswith('Projects/CITIC Financial Center/') and name.endswith('/Silver crown'):
                # The roof and facade now use distinct materials on the same
                # vertex buffer. Compare the actual ordered triangles.
                digest.update(v[ix])
                continue
            digest.update(name.encode());digest.update(v);digest.update(ix)
    return digest.hexdigest()

def check(doc,b):
    e=doc['extras'];rows={r[0]:r for r in e['cityIndex']};stats={}
    for k,g in GROUPS.items():
        parts=[]
        for name,v,ix in meshes(doc,b):
            if not name.startswith(g+'/'):continue
            tri=v[ix].astype(float);parts.append(tri)
            assert np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1).min()>1.e-7,name
        v=np.concatenate(parts).reshape(-1,3);h=float(v[:,1].max());assert abs(h-rows[k][5])<.025
        hull=sp.convex_hull(sp.multipoints(v[:,(0,2)]*[1,-1]))
        neighbours={}
        for i,r in rows.items():
            if i==k or abs(r[3]-rows[k][3])>260 or abs(r[4]-rows[k][4])>260:continue
            p=shape(e['footprints'][i]);d=hull.distance(p)
            if d<12:neighbours[i]=round(d,3)
            assert hull.intersection(p).area<.01,(k,i)
        stats[k]=dict(top=round(h,3),faces=len(v)//3,neighbours=neighbours,
                      envelopeBeyondMapM2=round(hull.difference(shape(e['footprints'][k])).area,2))
    folded,=[m for m in doc['meshes'] if m['name'].endswith('B2676/Folded end walls')]
    assert sum(doc['materials'][p['material']]['name']=='A8 / Folded wall pane' for p in folded['primitives'])==3
    return stats

def build():
    DEST.mkdir(exist_ok=True,parents=True)
    assert hashlib.file_digest((BASE/MODEL).open('rb'),'sha256').hexdigest()=='13f16ede2d8d7952ddadecf4cf3413f2b22c696435eecb57f7f0c1ccaf9d57e0'
    doc,b=read_glb(BASE/MODEL);b=bytearray(b);e=doc['extras'];before=unchanged(doc,b)
    assert all(e['revisionProjects'][k]==g for k,g in GROUPS.items())
    s=field_roads.FieldScene();field_towers.local_finishes(doc,b)
    field_towers.lenovo_pad(s,e['revisionProjects'])
    field_towers.huiyun(s,GROUPS['B2761']);field_towers.satellite(s,GROUPS['B1980']);update(e)
    edits=field_roads.review(doc,b,s)
    print(s.save(WORK/'field.glb'),flush=True)
    out,data=combine((doc,b),read_glb(WORK/'field.glb'),edits,set(GROUPS.values()))
    write_glb(DEST/MODEL,out,data);del doc,b,out,data
    doc,b=read_glb(DEST/MODEL);verify(doc,b,DEST)
    assert before==unchanged(doc,b)
    result=check(doc,b);print(result,flush=True)
    result['roadCheck']=field_roads.validate((doc,b))
    print(result['roadCheck'],flush=True)
    result.update(unchanged=before,streets=doc['extras']['fieldRoads'],faces=sum(len(ix) for _,v,ix in meshes(doc,b)))
    (WORK/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    subprocess.run(['node','--max-old-space-size=6144','viewer/build-directory-atlas.cjs',str(DEST)],cwd=ROOT,check=True)

if __name__=='__main__':build()

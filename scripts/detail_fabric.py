"""Use retained wall UVs for frame detail, and screen visible roof areas against observations."""
from collections import Counter
from io import BytesIO
from pathlib import Path
import json, math
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import shapely as sp

from atlas2_audit import ROOT, MODEL, shape, write_csv
from atlas2_sites import parts
from city_detail import old_plates,indexed
from build_directory_atlas import read_glb,combine
from detail_observation import FINDINGS,GENERIC,REPORT
from replace_mapped_parts import _array
from scene import Scene

WORK=ROOT/'dist/detail_area'
GROUP='Buildings/Facade and roof survey'
COLORS={'slate':'7d8a8e','fog':'b9b7ac','chalk':'d6d5c9','blue':'6f96a7','clay':'b28571',
        'low':'687b80','light':'dadad2','seam':'909fa2','coping':'dadbd2','shade':'7a8688','trim':'b8c4c2'}

def png(data):
    dst=BytesIO()
    Image.fromarray(np.clip(data,0,255).astype('uint8')).save(dst,'PNG')
    return dst.getvalue()

def texture(doc,blob,data,sampler,name):
    blob.extend(bytes(-len(blob)%4))
    view=len(doc['bufferViews'])
    doc['bufferViews'].append(dict(buffer=0,byteLength=len(data),byteOffset=len(blob)))
    blob.extend(data)
    doc['images'].append(dict(name=name,bufferView=view,mimeType='image/png'))
    doc['textures'].append(dict(source=len(doc['images'])-1,sampler=sampler))
    return {'index':len(doc['textures'])-1}

def facade_materials(doc,blob):
    # Retain every original bay, wall colour and number of storeys. Reuse
    # the same three small maps for shared source images and colour variants.
    cache={}
    count=0
    for mat in doc['materials']:
        name=mat['name']
        if not name.startswith(('City housing','City mixed','City glass','City civic','City workshop','Site walls','Site public walls')):continue
        pbr=mat['pbrMetallicRoughness']
        if 'baseColorTexture' not in pbr: continue
        tex=doc['textures'][pbr['baseColorTexture']['index']]
        key=tex['source']
        if key not in cache:
            view=doc['bufferViews'][doc['images'][key]['bufferView']]
            start=view.get('byteOffset',0)
            img=Image.open(BytesIO(blob[start:start+view['byteLength']])).convert('RGB')
            a=np.asarray(img.resize((img.width*3,img.height*3),Image.Resampling.NEAREST),dtype='float32')
            gray=a.mean(axis=2)
            if 'glass' in name:
                pane=(gray<np.percentile(gray,85)).astype('float32')
            else:
                pane=((a[:,:,2]>a[:,:,0]+3)&(gray<168)).astype('float32')
            # A bevel at each wall/glass transition and a soft occlusion
            # gradient just inside the reveal. Outside masonry stays rough.
            depth=ndi.gaussian_filter(pane,1.85,mode='wrap')
            dy,dx=np.gradient(depth)
            normals=np.stack((dx*4.7,-dy*4.7,np.ones_like(dx)),axis=-1)
            normals/=np.linalg.norm(normals,axis=2,keepdims=True)
            ao=1-.32*(1-ndi.gaussian_filter(pane,7,mode='wrap'))*pane
            albedo=ndi.gaussian_filter(a,(.58,.58,0),mode='wrap')*ao[:,:,None]
            mr=np.stack((np.ones_like(depth),.93-depth*.57,.06+depth*.29),axis=-1)
            cache[key]=[texture(doc,blob,png(q),tex.get('sampler',0),name+' '+suffix)
                for suffix,q in [('reveal',albedo),('depth',127.5+127.5*normals),('glazing',255*mr)]]
        t,n,m=cache[key]
        pbr.update(baseColorTexture=t,metallicRoughnessTexture=m,metallicFactor=.68,roughnessFactor=.91)
        mat['normalTexture']=dict(n,scale=.7)
        count+=1
    return count

def panel(s,g,mat,a,b,z0,z1,offset,lip):
    x,y=a;dx=b[0]-x;dy=b[1]-y;l=math.hypot(dx,dy)
    if l<.36:return
    u,v=dy/l,-dx/l
    def t(k,z,w):return x+k*dx+w*u,y+k*dy+w*v,z
    s.mesh(g,mat,[t(0,z0,offset),t(1,z0,offset),t(1,z1,offset),t(0,z1,offset),
                   t(1,z1,offset-lip),t(0,z1,offset-lip)],[(0,1,2,3),(3,2,4,5)])

def cap(s,g,mat,p,z):
    for face in sp.get_parts(sp.constrained_delaunay_triangles(p)):
        s.mesh(g,mat,[(x,y,z) for x,y in list(sp.orient_polygons(face).exterior.coords)[:3]],[(0,1,2)])

def frames(s,g,p,z,h,r,near):
    # Solid edges are cut back where another building already shares the wall.
    # Keep the original proportions. Do not invent floors for default heights.
    count=0
    for ring in [p.exterior,*p.interiors]:
        for a,b in zip(ring.coords,ring.coords[1:]):
            length=math.dist(a,b)
            if length<1.75:continue
            if near is not None and sp.intersects(near,sp.LineString([a,b])):continue
            panel(s,g,'coping',a,b,h-.16,h+.063,.13,.35)
            panel(s,g,'shade',a,b,h-.30,h-.16,.105,.045)
            count+=1
            if h-z<3.3 or length<4:continue
            panel(s,g,'seam',a,b,z+.06,z+.30,.076,.076)
            if h-z<10 or length<8:continue
            # UV-calibrated reveals for uninterrupted multi-storey bays.
            kind=r[2]
            is_office=kind in ('写字楼','商业办公') and h>=20
            pitch=2.15 if is_office else 3.8 if kind=='住宅' else 4.6
            n=round(length/pitch)
            if n<3:continue
            step=max(1,math.ceil(n/15))
            for i in range(step,n,step):
                def at(d):return tuple(a[k]+(b[k]-a[k])*(i/n+d/length) for k in (0,1))
                panel(s,g,'trim',at(-.069),at(.069),z+.31,h-.30,.165,.13)
    return count

def apply(doc,blob,skip):
    observed=json.loads(FINDINGS.read_text(encoding='utf8'))
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    plans={k:sp.orient_polygons(shape(v)) for k,v in e['footprints'].items()}
    identities=list(plans); tree=sp.STRtree(list(plans.values()))
    roofs,levels,plant,named=old_plates((doc,blob))
    scene=Scene()
    for k,v in COLORS.items():scene.mat(k,v,.07,.74)
    stats=Counter()
    checks=[]
    obs_codes=[]
    for key,r in rows.items():
        p=plans[key];x,y,h,z=r[3:7];z=max(z,.17)
        obs=observed.get(key,{})
        def record(action,n=0,tone='',patches=0):
            stats[action]+=1
            checks.append([key,r[1],r[2],x,y,r[5],r[11],obs.get('cell'),obs.get('edge'),obs.get('vegetation'),
                    obs.get('shadow'),obs.get('check'),action,n,tone,patches])
        if key in skip:record('按单体与场地专项修订');continue
        if r[11] not in GENERIC or key in e['revisionProjects'] or key in e['hqAtlasProjects']:
            record('既有专项或共用模型');continue
        if p.geom_type!='Polygon' or p.area<12 or h-z<2.4 or z>.6:
            record('小型或架空部件，保留轮廓');continue
        idx=roofs.query(p,predicate='intersects')
        idx=idx[np.abs(levels[idx]-h)<.07]
        if not len(idx) or sp.union_all(roofs.geometries.take(idx)).intersection(p).area<p.area*.95:
            record('屋面归属待核');continue
        near=[plans[identities[i]] for i in tree.query(p,predicate='dwithin',distance=.4)
              if identities[i]!=key and rows[identities[i]][5]>z and rows[identities[i]][6]<h+1.2]
        exclusion=sp.union_all(near).buffer(.21,quad_segs=1) if near else None
        if exclusion is not None:sp.prepare(exclusion)
        g=(named[key]+'/Survey' if key in named else GROUP+f'/{math.floor(x/360)} {math.floor(y/360)}')
        n=frames(scene,g,p,z,h,r,exclusion)
        tone=obs.get('tone','')
        patches=0
        if tone and e['evidenceGrades'].get(key) in ('通用模型','地图轮廓 · 通用细节'):
            # A narrow setback leaves the existing equipment and parapet intact.
            occupied=plant.geometries.take(plant.query(p,predicate='intersects'))
            inner=p.buffer(-.92,join_style='mitre')
            if exclusion is not None:inner=inner.difference(exclusion)
            if len(occupied):inner=inner.difference(sp.union_all(occupied).buffer(.2,quad_segs=1))
            if not inner.is_empty and inner.area>25:
                for section in parts(inner.simplify(.05)):cap(scene,g,tone,section,h+.036)
                for sign,coords in obs.get('patches',[]):
                    patch=sp.orient_polygons(sp.Polygon(coords))
                    if not inner.contains(patch):continue
                    cap(scene,g,'light' if sign==1 else 'low',patch,h+.076)
                    patches+=1
                obs_codes.append(key)
            else:tone=''
        else:tone=''
        record('按外墙边界细化' if n else '共墙或无独立外缘',n,tone,patches)
    WORK.mkdir(exist_ok=True,parents=True)
    tile=WORK/'fabric.glb'
    stats['tile_triangles']=scene.save(tile)['triangles']
    updated,binary=combine((doc,blob),read_glb(tile),{},replace_paths=set())
    stats['relief_materials']=facade_materials(updated,binary)
    # Discard only exact zero-area triangles in the export. Preserve the
    # reference stadium's raw attribute and index buffers for comparison.
    for mesh in updated['meshes']:
        if mesh['name'].startswith('Landmarks/Shenzhen Bay Sports Center'):continue
        for p in mesh['primitives']:
            acc=updated['accessors'][p['indices']]
            f=_array(updated,binary,p['indices']).reshape(-1,3)
            xyz=_array(updated,binary,p['attributes']['POSITION'])
            pts=xyz[f].astype('float64')
            keep=np.any(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])!=0,axis=1)
            if keep.all() or not keep.any():continue
            new=f[keep]
            view=updated['bufferViews'][acc['bufferView']]
            start=view.get('byteOffset',0)+acc.get('byteOffset',0)
            assert not view.get('byteStride') and view['byteLength']==f.nbytes
            binary[start:start+new.nbytes]=new.tobytes()
            acc.update(count=int(new.size),min=[int(new.min())],max=[int(new.max())])
            view['byteLength']=new.nbytes
    stats['roof_tones']=len(obs_codes)
    stats['contours']=sum(c[-1] for c in checks)
    stats['segments']=sum(c[-3] for c in checks)
    assert len(checks)==len(rows)
    write_csv(REPORT/'全域楼体处理.csv','编号 名称 类别 东m 北m 顶m 现有依据 参考图幅 边缘对齐比例 植被信号占比 暗部占比 影像筛查 处理 外墙边段 屋面色系 局部分区',checks)
    (REPORT/'建筑处理统计.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    updated['extras']['surfaceStudy']=dict(counts=stats,roofToneIds=obs_codes)
    print(stats,flush=True)
    return updated,binary

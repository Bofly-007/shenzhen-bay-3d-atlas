"""Screen schematic trees and register urban cover to Sentinel-2 tint.

The input is the 2.0.3 atlas, including building and planning corrections.
The output keeps the project gardens and replaces only the generic canopy.
"""
from pathlib import Path
import hashlib
import io
import json
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
import shapely as sp

from atlas2_audit import GRID, MODEL, ROOT, data, shape, write_csv
from atlas2_sites import parts
from build_directory_atlas import combine, read_glb
from city_detail import indexed, layer, near, zone, BANDS
from replace_mapped_parts import _array
from yuehai_streets import surface

WORK = ROOT/'dist/future_ground'
REPORT = ROOT/'全景建筑版/未来全景复核'
LEFT, BOTTOM, RIGHT, TOP = GRID
STEP = 2
SIZE = (int((RIGHT-LEFT)/STEP), int((TOP-BOTTOM)/STEP))
LEGACY = ('Landscape/Regional woodland', 'Landscape/Green infill',
          'Landscape/Schematic tree canopy', 'Landscape/Street canopy')
GROUND = ('Landscape/Woodland','Landscape/Parkland','Landscape/Wetland')
TARGET = 'Landscape/Registered tree cover'
LAND = {'grass':'草地','wood':'林地','wetland':'湿地'}
USES = {'university':'高校','school':'学校','hospital':'医院','commercial':'商业',
        'industrial':'工业','kindergarten':'幼儿园','residential':'住宅',
        'retail':'零售','bus_station':'公交场站'}
WATER = ('pond','sea','stream','water_line','foreshore','shoal')
STREET = ('road','viaduct')
PUBLIC = ('path','pitch','track','plaza','playground')


def sample(xy):
    return (np.clip(((TOP-xy[:,1])/STEP).astype(int),0,SIZE[1]-1),
            np.clip(((xy[:,0]-LEFT)/STEP).astype(int),0,SIZE[0]-1))


def paint(im, xy, tri, code):
    pen = ImageDraw.Draw(im)
    pts = [((x-LEFT)/STEP,(TOP-y)/STEP) for x,y in xy]
    for a,b,c in tri:
        pen.polygon((pts[a],pts[b],pts[c]),fill=code)


def layers(d, kinds):
    im = Image.new('L',SIZE)
    for i,k in enumerate(kinds):
        paint(im,*d['surfaces'][k],i+1)
    return np.asarray(im)


def occupied(base):
    # Protect all specialty public spaces, including raised beds, footbridges,
    # modelled trees, project platforms and planned canopies in the final GLB.
    im = Image.new('L',SIZE)
    for name,mat,p in indexed(base):
        if name.startswith(LEGACY+GROUND+('Base/','Streets/Road network','Streets/Footways',
                'Water/Shenzhen Bay','Water/Lakes and canals','Landscape/Urban blocks')):
            continue
        if mat.startswith('Urban paving use_') or mat=='Bay2 Binhai edge patch 9':
            continue
        ai = p['attributes']['POSITION']
        acc = base[0]['accessors'][ai]
        if acc['min'][1]>22 or acc['max'][1]<.1:
            continue
        v = _array(*base,ai)
        f = _array(*base,p['indices']).reshape(-1,3)
        tri = v[f]
        ab,ac = tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
        use = (np.abs(ab[:,0]*ac[:,2]-ab[:,2]*ac[:,0])>.45)&(np.min(tri[:,:,1],1)<22)
        if use.any():
            unique,ix = np.unique(f[use].ravel(),return_inverse=True)
            paint(im,v[unique][:,[0,2]]*[1,-1],ix.reshape(-1,3),1)
    return np.asarray(im)>0


def previous(base):
    points = []
    for name,mat,p in indexed(base):
        if name==LEGACY[2]:
            count=25
        elif name==LEGACY[3] and mat=='Urban bark':
            count=8
        elif name.startswith(LEGACY[:2]) and mat=='Bay2 twig':
            count=6
        else:
            continue
        v = _array(*base,p['attributes']['POSITION'])
        ix = _array(*base,p['indices']).reshape(-1,count*3)
        points.append(v[ix].mean(1)[:,[0,2]]*[1,-1])
    return np.concatenate(points)


def vegetation():
    tint = Image.open(ROOT/'data/houhai/ground-tint.png').convert('RGB')
    assert tuple(data('houhai/ground-tint.json')['bounds_local_m'])==GRID
    r,g,b = np.asarray(tint.resize(SIZE,Image.Resampling.BILINEAR),dtype='int16').transpose(2,0,1)
    signal = np.minimum(np.clip((g-r-5)/19.,0,1),np.clip((g-b-9)/20.,0,1)).astype('f')
    return signal


def positions(base,d,veg,barriers,signal,old):
    water = sp.STRtree(layer(d,*WATER))
    roads = sp.STRtree(layer(d,*STREET))
    paths = sp.STRtree(np.concatenate([layer(d,*PUBLIC),layer(data('houhai/waterfront.json.gz'),'cycle','walk','quay'),
                                     layer(data('houhai/street-life.json.gz'),'cycle','paving')]))
    walls = sp.STRtree([shape(v) for v in base[0]['extras']['footprints'].values()])
    # Never infer trees for recent development or future project sites from
    # historical coverage alone. Keep commissioned street and garden models.
    unavailable = occupied(base) | barriers
    x,y,X,Y = 1620,340,3240,1470
    unavailable[(TOP-Y)//STEP:(TOP-y)//STEP,(x-LEFT)//STEP:(X-LEFT)//STEP]=True
    unavailable[[0,-1],:] = unavailable[:,[0,-1]] = True
    clearance = ndi.distance_transform_edt(~unavailable).astype('f')*STEP
    # Reuse existing candidate locations. The tint has a source resolution of
    # 10 m and cannot distinguish individual tree species or supply heights.
    j,i = sample(old)
    ids = np.flatnonzero((signal[j,i]>.30) & (clearance[j,i]>=4))
    order = ids[np.argsort(-signal[j[ids],i[ids]],kind='stable')]
    xy = np.round(old[order],2).astype('f')
    j,i = sample(xy)
    height = np.where(veg[j,i]==2,8.,5.)+2.*signal[j,i]
    radius=np.minimum(np.clip(.37*height+1.15,1.75,5.55),clearance[j,i]-1.55)
    selected = np.ones(len(xy),dtype=bool)
    checks={'建筑与规划轮廓':walls,'道路和高架':roads,'水域':water,'步道铺地与运动场':paths}
    for index in checks.values():
        ids=np.flatnonzero(selected)
        selected[ids[near(index,xy[ids],radius[ids]+.18)]]=False
    cells={}
    keep=[]
    for idx in np.flatnonzero(selected):
        x,y=xy[idx]; r=radius[idx]
        u,v=int(x//12),int(y//12)
        if any((x-a)**2+(y-b)**2<(.91*(r+c))**2 for m in range(u-1,u+2)
               for n in range(v-1,v+2) for a,b,c in cells.get((m,n),())):
            continue
        cells.setdefault((u,v),[]).append((x,y,r))
        keep.append(idx)
    xy,radius,height=xy[keep],radius[keep],height[keep]
    conflicts={k:int(near(index,xy,radius).sum()) for k,index in checks.items()}
    assert not any(conflicts.values()),conflicts
    print('canopies',len(xy),len(selected),'candidates',flush=True)
    return xy,radius,height,conflicts

def append_batches(s,path,mat,points,normals,faces):
    from scene import Batch
    batch = Batch()
    assert len(points)==len(normals) and len(points)
    for dest,src in [(batch.p,points),(batch.n,normals)]:
        dest.frombytes(np.ascontiguousarray(src,dtype='<f4').tobytes())
    ix = np.asarray(faces,dtype='uint32')[None,:,:]+np.arange(len(points),dtype='uint32')[:,None,None]*points.shape[1]
    batch.i.frombytes(ix.tobytes())
    s.groups[path][mat]=batch


def tree_geometry(xy,r,h):
    """Two crown rings, estimated height, radius limited by surface clearance."""
    from scene import Scene
    scene=Scene()
    palette=['719459','618e60','7a9e66','508064','457550','568356']
    for k,c in enumerate(palette):
        scene.mat('Atlas foliage '+str(k),c,0,.86)
    scene.mat('Atlas trunks','7a7160',0,.86)
    rings=6
    faces=[]
    for a in range(1,rings+1):
        b=a%rings+1
        faces.extend([(0,a,b),(a,a+rings,b+rings),(a,b+rings,b),(rings*2+1,b+rings,a+rings)])
    by_zone=np.array([zone(x) for x in xy[:,0]])
    # No random samples. Vary crown silhouette and paint for neighbouring trees
    # using the local position. These colours do not identify tree species.
    phase=np.sin(xy[:,0]*.456+xy[:,1]*.83)*math.pi
    classes=(h>9).astype(int)*3 + np.floor((phase/math.pi+1)*1.49).astype(int)
    counts={}
    for band in BANDS:
        group=by_zone==band
        counts[band]=int(group.sum())
        if not counts[band]:
            continue
        path=TARGET+'/'+band
        for k in range(len(palette)):
            pick=group&(classes==k)
            if not np.any(pick):
                continue
            p=xy[pick]
            a=phase[pick,None]+(np.arange(2*rings)+np.repeat([0,.38],rings))*math.tau/rings
            u,v=np.cos(a),-np.sin(a)
            tier=np.repeat([.78,.96],rings)
            rad=tier[None,:]*r[pick,None]*(.953+.046*np.sin(a*3+phase[pick,None]))
            points=np.zeros((len(p),2*rings+2,3),'f')
            points[:,:,0]=p[:,0,None]
            points[:,:,2]=-p[:,1,None]
            points[:,1:-1,0]+=u*rad
            points[:,1:-1,2]+=v*rad
            points[:,0,1]=h[pick]
            points[:,-1,1]=h[pick]*.3
            points[:,1:-1,1]=h[pick,None]*(np.repeat([.84,.49],rings)[None,:]+.045*np.sin(a*2+phase[pick,None]))
            normals=np.zeros_like(points)
            normals[:,0,1]=1
            normals[:,-1,1]=-1
            normals[:,1:-1,0]=.8*u
            normals[:,1:-1,2]=.8*v
            normals[:,1:-1,1]=np.repeat([.6,-.6],rings)
            append_batches(scene,path,'Atlas foliage '+str(k),points,normals,faces)
        p=xy[group]
        theta=phase[group,None]+np.arange(6)*math.tau/3
        primitive=np.zeros((len(p),6,3),'f')
        normals=np.zeros_like(primitive)
        normals[:,:,0]=np.cos(theta)
        normals[:,:,2]=-np.sin(theta)
        primitive[:,:,0]=p[:,0,None]+normals[:,:,0]*r[group,None]*.055
        primitive[:,:,2]=-p[:,1,None]+normals[:,:,2]*r[group,None]*.055
        primitive[:,:,1]=np.maximum(.04,np.repeat([0,.48],3)*h[group,None])
        append_batches(scene,path,'Atlas trunks',primitive,normals,
                       [(0,1,4),(0,4,3),(1,2,5),(1,5,4),(2,0,3),(2,3,5)])
    WORK.mkdir(exist_ok=True,parents=True)
    path=WORK/'canopies.glb'
    scene.save(path)
    return read_glb(path),counts


def texture(doc,blob,signal,barriers):
    """Shared, geographically registered materials in place of repeating pavers."""
    def bind(image, label):
        stream=io.BytesIO()
        image.resize((3420,1732),Image.Resampling.BILINEAR).save(stream,format='PNG',compress_level=5)
        raw=stream.getvalue()
        blob.extend(bytes(-len(blob)%4))
        index=len(doc['textures'])
        doc['textures'].append(dict(source=len(doc['images']),sampler=len(doc['samplers'])))
        doc['samplers'].append(dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071))
        doc['images'].append(dict(name=label,mimeType='image/png',bufferView=len(doc['bufferViews'])))
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(blob),byteLength=len(raw)))
        blob.extend(raw)
        blob.extend(bytes(-len(blob)%4))
        return dict(index=index)
    cover=ndi.gaussian_filter(signal,.7)*np.clip(signal*2.2,0,1)
    shade=np.rint(252-26*signal-52*cover).astype('uint8')
    strength=np.clip(.55*signal+.62*cover,0,1)
    strength[barriers]=0
    urban=np.stack([np.rint(255-strength*v).astype('uint8') for v in (78,33,88)],axis=2)
    grass=bind(Image.fromarray(shade),'Atlas woodland and meadow cover')
    paving=bind(Image.fromarray(urban),'Atlas parcel cover')
    used=set()
    for name,mat,p in indexed((doc,blob)):
        m=doc['materials'][p['material']]['pbrMetallicRoughness']
        if name in GROUND:
            m['baseColorTexture']=grass
            used.add(mat)
        elif mat.startswith('Urban paving use_'):
            from street_life import COL
            from scene import linear
            col=COL[mat.removeprefix('Urban paving ')].lstrip('#')
            m['baseColorFactor']=[*(linear(col[j:j+2]) for j in (0,2,4)),1.]
            m['baseColorTexture']=paving
            used.add(mat)
        else:
            continue
        pos=_array(doc,blob,p['attributes']['POSITION'])
        tex=doc['accessors'][p['attributes']['TEXCOORD_0']]
        view=doc['bufferViews'][tex['bufferView']]
        assert tex['type']=='VEC2' and tex['componentType']==5126 and 'byteStride' not in view
        uv=np.frombuffer(blob,dtype='<f4',offset=view.get('byteOffset',0)+tex.get('byteOffset',0),count=tex['count']*2).reshape(-1,2)
        uv[:,0]=(pos[:,0]-LEFT)/(RIGHT-LEFT)
        uv[:,1]=(TOP+pos[:,2])/(TOP-BOTTOM)
        assert np.isfinite(uv).all() and uv.min()>-.01 and uv.max()<1.01
    assert len(used)==len(LAND)+len(USES)
    while len(blob)%4:blob.append(0)
    doc['buffers']=[dict(byteLength=len(blob))]
    return sorted(used)

def survey(folder,d,signal,before,after):
    street=data('houhai/street-life.json.gz')
    labels={**LAND,**{'use_'+k:v for k,v in USES.items()}}
    table=[]
    counts={}
    old,new = sp.STRtree(sp.points(before)),sp.STRtree(sp.points(after))
    for k,title in labels.items():
        polygons=list(parts(surface(d if k in LAND else street,k,GRID)))
        counts[title]=len(polygons)
        for i,p in enumerate(sorted(polygons,key=lambda p:-p.area),1):
            x,y=p.representative_point().coords[0]
            l,b,r,t=p.bounds
            rows,cols=np.ogrid[max(0,int((TOP-t)/STEP)):math.ceil((TOP-b)/STEP),
                               max(0,int((l-LEFT)/STEP)):math.ceil((r-LEFT)/STEP)]
            valid=sp.contains_xy(p,LEFT+(cols+.5)*STEP,TOP-(rows+.5)*STEP)
            m,n=np.where(valid)
            m+=int((TOP-t)/STEP)
            n+=int((l-LEFT)/STEP)
            cover=round(100*np.mean(signal[m,n]>.23),1) if len(m) else ''
            annotation='按底图和树冠候选筛选'
            if len(m)<8:
                annotation='有效样本不足'
            elif k in LAND and cover<20:
                annotation='植被信号弱待核'
            table.append([k+'-'+str(i),zone(x),title,round(x,1),round(y,1),round(p.area,1),
                          len(m),cover,len(old.query(p,predicate='contains')),
                          len(new.query(p,predicate='contains')),annotation])
    write_csv(folder/'地表与树冠分区.csv','区域编号 分区 图层 东坐标m 北坐标m 平面面积㎡ 分析格数 植被信号占比% 原通用树冠 现通用树冠 说明',table)
    return counts


def check_output(doc,blob,expected,centres):
    pts=[]
    count=0
    for name,mat,p in indexed((doc,blob)):
        assert not name.startswith(LEGACY)
        if not name.startswith(TARGET):
            continue
        verts=_array(doc,blob,p['attributes']['POSITION'])
        ix=_array(doc,blob,p['indices']).ravel()
        assert np.isfinite(verts).all() and ix.max()<len(verts)
        if mat=='Atlas trunks':
            count+=len(ix)//18
        else:
            assert len(verts)%14==0 and len(ix)==len(verts)//14*72
            pts.append(verts[::14][:,[0,2]]*[1,-1])
    pts=np.concatenate(pts)
    assert len(pts)==expected==count
    assert np.allclose(sorted(map(tuple,pts)),sorted(map(tuple,centres)),atol=.001)
    return pts


def apply(doc,blob,report_dir=None):
    """Return new GLB components. Building geometry and directory IDs stay intact."""
    folder = Path(report_dir) if report_dir is not None else REPORT
    folder.mkdir(exist_ok=True,parents=True)
    signal=vegetation()
    d=data('osm/district-refined.json.gz')
    assert tuple(d['meta']['bounds'])==GRID
    veg=layers(d,LAND)
    barriers=layers(d,WATER+STREET+PUBLIC)>0
    base=(doc,blob)
    before=previous(base)
    xy,radius,heights,conflicts=positions(base,d,veg,barriers,signal,before)
    assert len(before) and len(xy)
    tile,counts=tree_geometry(xy,radius,heights)
    updated,binary=combine(base,tile,{},replace_paths=set(LEGACY))
    textures=texture(updated,binary,signal,barriers)
    after=check_output(updated,binary,len(xy),xy)
    assert updated['extras']==doc['extras']
    regions=survey(folder,d,signal,before,after)
    stats={'legacy_count':len(before),'new_count':len(after),
           'regions':regions,'zone_counts':counts,'clearance_conflicts':conflicts,
           'textures':textures,'bounds':GRID,'sample_m':STEP,'source_pixel_m':10,
           'credit':'Contains modified Copernicus Sentinel data (2026). Canopy selection and ground shading based on classified vegetation. Tree height and location are illustrative.'}
    updated['extras']['futureGround']=stats
    updated['asset']['copyright']=doc['asset'].get('copyright','')+' '+stats['credit']
    (folder/'树冠复核.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('registered',stats,flush=True)
    return updated,binary


if __name__=='__main__':
    from build_directory_atlas import write_glb
    path=WORK/'checked.glb'
    result=apply(*read_glb(ROOT/'全景建筑版'/MODEL))
    write_glb(path,*result)
    print(path,hashlib.sha256(path.read_bytes()).hexdigest())

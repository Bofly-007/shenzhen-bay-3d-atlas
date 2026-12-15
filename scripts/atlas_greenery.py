"""Landscape finish for the full atlas. The ground texture follows the exact
existing surfaces, using registered Sentinel-derived tint for local variation.
The canopy is generated separately and tested against the actual scene.
"""
from collections import Counter,defaultdict
import io,math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
import shapely as sp
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from atlas2_audit import GRID,ROOT,data,write_csv
from atlas2_sites import parts
from city_detail import indexed,layer,near,zone,BANDS,sapling
from yuehai_streets import surface
from replace_mapped_parts import _array
import shahe_greens,river_meadows

L,T=GRID[0],GRID[3]
STEP=2.5
SIZE=(3420,1732)
GROUND={'Park lawns':'grass','Woodland floor':'wood','Tidal margins':'wetland'}
IGNORE=('Base/', 'Landscape/Parkland','Landscape/Woodland','Landscape/Wetland',
        'Landscape/Urban blocks','Landscape/Schematic tree canopy','Landscape/Street canopy',
        'Landscape/Regional woodland/','Streets/Road network','Streets/Footways',
        'Water/Shenzhen Bay','Water/Lakes and canals')
TYPES=['grass','wood','wetland']
NAMES=['草地','林地','湿地']


def pixel(x,y):return (x-L)/STEP,(T-y)/STEP


def paint(im,xy,tri,c):
    pen=ImageDraw.Draw(im)
    pts=[pixel(x,y) for x,y in xy]
    for a,b,d in tri:pen.polygon([pts[a],pts[b],pts[d]],fill=c)


def surfaces(d,keys):
    im=Image.new('L',SIZE)
    for i,k in enumerate(keys):
        paint(im,*d['surfaces'][k],i+1)
    return np.asarray(im)


def canopy_mask(base):
    # Preserve the hand-modeled gardens, steps, bridges, project courtyards,
    # tree crowns, streets, podiums and walkways even if a park tag spans them.
    im=Image.new('L',SIZE)
    for name,mat,p in indexed(base):
        if name.startswith(IGNORE) or mat.startswith('Urban paving use_'):continue
        ai=p['attributes']['POSITION']
        acc=base[0]['accessors'][ai]
        if acc['min'][1]>12 or acc['max'][1]<.36:continue
        v=_array(*base,ai)
        f=_array(*base,p['indices']).reshape(-1,3)
        tri=v[f]
        ab=tri[:,1]-tri[:,0]
        ac=tri[:,2]-tri[:,0]
        good=(np.abs(ab[:,0]*ac[:,2]-ab[:,2]*ac[:,0])>.65)&(np.min(tri[:,:,1],1)<11)
        if good.any():
            unique,ix=np.unique(f[good].ravel(),return_inverse=True)
            paint(im,v[unique][:,[0,2]]*[1,-1],ix.reshape(-1,3),255)
    return np.asarray(im)>0


def old_trees(base):
    anchors=[]
    for name,mat,p in indexed(base):
        if name=='Landscape/Schematic tree canopy':n=25
        elif name=='Landscape/Street canopy' and mat=='Urban bark':n=8
        elif name.startswith('Landscape/Regional woodland/') and mat=='Bay2 twig':n=6
        else:continue
        v=_array(*base,p['attributes']['POSITION'])
        f=_array(*base,p['indices']).reshape(-1,n*3)
        anchors.extend(v[f].mean(axis=1)[:,[0,2]]*[1,-1])
    return np.array(anchors)


def colour_field(d):
    tint=Image.open(ROOT/'data/houhai/ground-tint.png').convert('RGB')
    r,g,b=np.asarray(tint.resize(SIZE,Image.Resampling.BILINEAR),dtype=np.int16).transpose(2,0,1)
    wet=surfaces(d,['pond','sea','stream','water_line','foreshore','shoal'])>0
    path=surfaces(d,['path','road','viaduct','track','playground','pitch','plaza'])>0
    veg=surfaces(d,TYPES)
    shore=ndi.distance_transform_edt(~wet).astype('f')*STEP
    edge=ndi.distance_transform_edt(~path).astype('f')*STEP
    signal=ndi.gaussian_filter(np.clip((g-r-7)/22.,0,1).astype('f'),2)
    signal*=np.clip((g-b)/22.,0,1)
    # Distinct tones at crown edges, in woodland clearings and on low banks.
    rng=np.random.default_rng(93020)
    def noise(n):
        tile=rng.random((n,round(n*SIZE[0]/SIZE[1])),dtype=np.float32)
        return np.asarray(Image.fromarray(tile).resize(SIZE,Image.Resampling.BICUBIC))-.5
    grain=noise(193)*.17+noise(54)*.24+noise(674)*.07
    shadow=signal*.47+grain+np.clip(1-shore/15,0,1)*.21
    shadow+=np.clip(1-np.abs(edge-7)/6,0,1)*.1
    shadow-=np.clip(1-edge/3,0,1)*.1
    woodland=ndi.gaussian_filter((veg==2).astype('f'),3)
    shadow+=woodland*.19
    return veg,wet,path,signal,shore,edge,shadow


def plant(s,base,d,plans,fields):
    veg,wet,path,signal,shore,edge,shadow=fields
    occupied=canopy_mask(base)
    # Avoid geometry off the mapped street layers and leave open turf alone.
    clearance=ndi.distance_transform_edt(~(occupied|wet|path)).astype('f')*STEP
    regions=sp.STRtree([shahe_greens.SITE,river_meadows.SITE,sp.box(-710,-1230,450,-50),
                         sp.box(1660,455,1779,1340),sp.box(2180,428,2460,1390)])
    walls=sp.STRtree(list(plans.values()))
    road=sp.STRtree(layer(d,'road','viaduct'))
    water=sp.STRtree(layer(d,'pond','sea','water_line','stream','foreshore','shoal'))
    w=data('houhai/waterfront.json.gz')
    paving=sp.STRtree(np.concatenate([layer(d,'path','pitch','track','plaza','playground'),layer(w,'cycle','walk','quay')]))
    # A second stratum of shrubs is placed in wetland belts and along banks.
    # No new trees on currently paved or sports surfaces.
    rng=np.random.default_rng(231151)
    score=np.where(veg==2,.24+.5*signal,np.where(veg==3,.19+.3*signal,
                   np.where(veg==1,.024+.18*signal,.006)))
    score*=np.where((veg==1)&(shore>22)&(edge>28)&(signal<.8),.23,1.)
    score+=np.where((veg>0)&((shore<16)|(edge<14)),.093,0)
    active=(veg>0)|((signal>.89)&(edge<18)&(shore>3))
    yy,xx=np.where(active&(clearance>=5)&(rng.random(veg.shape)<score))
    xy=np.stack([L+STEP*(xx+.5),T-STEP*(yy+.5)],1)+rng.uniform(-.95,.95,(len(xx),2))
    kinds=veg[yy,xx]
    low=(kinds==3)|((shore[yy,xx]<11)&(kinds!=2))|((kinds==1)&(rng.random(len(xx))<.19))
    radius=rng.uniform(2.15,4.68,len(xy))*np.where(low,.61,np.where(kinds==2,1.13,.94))
    ok=(clearance[yy,xx]>radius+3.3)&(cKDTree(old_trees(base)).query(xy)[0]>radius+1.75)
    ok&=~near(regions,xy,radius+.8)
    checks={'buildings':walls,'roads':road,'water':water,'paths_and_sports':paving}
    for index in checks.values():
        ids=np.flatnonzero(ok)
        ok[ids[near(index,xy[ids],radius[ids]+.44)]]=False
    cells=defaultdict(list)
    picks=[]
    counts=Counter()
    for i in rng.permutation(np.flatnonzero(ok)):
        x,y=xy[i];r=radius[i]
        u,v=int(x//10),int(y//10)
        if any((x-a)**2+(y-b)**2<(.82*(r+c))**2 for m in range(u-1,u+2)
               for n in range(v-1,v+2) for a,b,c in cells[m,n]):continue
        cells[u,v].append((x,y,r))
        picks.append(i)
        district=zone(x)
        counts[district]+=1
        sapling(s,'Landscape/Green infill/'+district,x,y,r,rng.random()*math.tau,len(picks),low[i])
    assert set(counts)==set(BANDS)
    conflicts={k:int(near(idx,xy[picks],radius[picks]).sum()) for k,idx in checks.items()}
    assert not any(conflicts.values()),conflicts
    return xy[picks],dict(added=len(picks),low_canopies=int(low[picks].sum()),by_zone=dict(counts),conflicts=conflicts)


def texture(fields,points,work):
    veg,wet,path,signal,shore,edge,shadow=fields
    im=Image.new('L',SIZE)
    pen=ImageDraw.Draw(im)
    for x,y in points:
        u,v=pixel(x,y)
        pen.ellipse((u-1.8,v-1.8,u+1.8,v+1.8),fill=255)
    shade=np.asarray(im.filter(ImageFilter.GaussianBlur(1.65)),dtype='f')/255.
    shadow+=shade*.32
    # Reuse this greyscale modulation for all three ground finishes. No
    # photographic reference pixels are embedded in the viewer.
    value=np.clip(249-58*shadow,171,255)
    value=np.round(value/3).astype('uint8')*3
    value[ndi.maximum_filter(veg,size=7)==0]=235
    tex=Image.fromarray(value)
    buf=io.BytesIO()
    tex.save(buf,format='PNG',optimize=True)
    (work/'ground.png').write_bytes(buf.getvalue())
    return buf.getvalue()


def attach(doc,blob,raw):
    def pack(a):
        while len(blob)%4:blob.append(0)
        view=len(doc['bufferViews'])
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(blob),byteLength=len(a)))
        blob.extend(a)
        return view
    key=len(doc['textures'])
    doc['textures'].append(dict(source=len(doc['images']),sampler=len(doc['samplers'])))
    doc['samplers'].append(dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071))
    doc['images'].append(dict(name='Mapped green cover',mimeType='image/png',bufferView=pack(raw)))
    mats={'Park lawns':(177,201,137),'Woodland floor':(130,168,116),'Tidal margins':(147,178,135)}
    bound=set()
    for name,mat,p in indexed((doc,blob)):
        if mat not in mats:continue
        assert 'TEXCOORD_0' not in p['attributes']
        v=_array(doc,blob,p['attributes']['POSITION'])
        uv=np.column_stack(((v[:,0]-L)/(SIZE[0]*STEP),(T+v[:,2])/(SIZE[1]*STEP))).astype('<f4')
        assert uv.min()>-.001 and uv.max()<1.001
        del v
        view=pack(uv.tobytes())
        doc['bufferViews'][view]['target']=34962
        p['attributes']['TEXCOORD_0']=len(doc['accessors'])
        doc['accessors'].append(dict(bufferView=view,componentType=5126,count=len(uv),type='VEC2'))
        m=doc['materials'][p['material']]['pbrMetallicRoughness']
        m['baseColorTexture']=dict(index=key)
        m['baseColorFactor']=[*((c/255.)**2.2 for c in mats[mat]),1.]
        bound.add(mat)
    assert bound==set(mats)
    while len(blob)%4:blob.append(0)
    doc['buffers']=[dict(byteLength=len(blob))]


def audit_regions(d,points,output):
    table=[]
    for k,kind in enumerate(TYPES):
        polygons=list(parts(surface(d,kind,GRID)))
        for i,p in enumerate(sorted(polygons,key=lambda p:-p.area),1):
            x,y=p.representative_point().coords[0]
            count=int(sp.contains_xy(p,*points.T).sum())
            table.append([kind+'-'+str(i),zone(x),NAMES[k],round(x,1),round(y,1),round(p.area,1),count])
    write_csv(output/'绿地分布.csv','编号 分区 底图类型 东坐标m 北坐标m 面积m² 分区内常规补植数',table)
    return dict(Counter(r[2] for r in table))

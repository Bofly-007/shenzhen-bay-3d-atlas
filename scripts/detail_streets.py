"""Ground transportation and planting overlays tied to the original OpenFreeMap cut.

Regenerate the small offline extract only with --extract and mapbox-vector-tile.
The normal build clips actual delivered triangles and needs no tile decoder.
"""
from collections import Counter,defaultdict
from pathlib import Path
import gzip
import json
import math
import time
import numpy as np
import shapely as sp
from atlas2_audit import ROOT,GRID,MODEL,shape,data,write_csv
from build_directory_atlas import read_glb,write_glb,combine
from city_detail import indexed,zone,layer
from replace_mapped_parts import _array
from scene import Scene,Batch

WORK=ROOT/'dist/detail_streets'
REPORT=ROOT/'全景建筑版/精细复核'
SOURCE=REPORT/'街道原始切片.json.gz'
PREFIX='Streets/Surface survey'
WIDTH={'motorway':16,'trunk':15,'primary':12,'secondary':10,'tertiary':8,
       'minor':6.5,'service':4.5,'busway':5,'path':2}
# Existing atlas heights are 1.04 m for roads, .84 m for paving, .89 m for
# footways. New plaza paint remains below both; curbs follow the outer edge.
MATERIALS={
    'carriageway':('路面接续','a7aba8',1.04),
    'planned':('在建道路方案','9fa6a4',1.04),
    'busway':('公交专道','a79686',1.04),
    'walk':('步道接续','e8e2cf',.89),
    'cycle':('骑行接续','9daa9a',.98),
    'square':('步行区','d5c9b3',.73),
    'square_border':('步行区边缘','c3b59d',.78),
    'grass':('临街绿带','91b072',.72),
    'wood':('临街林缘','72935c',.72),
    'garden':('园地','88ae65',.72),
    'scrub':('灌木带','6e9558',.94),
    'flowerbed':('花圃','849c56',.96),
    'garden_border':('种植边界','c8c1aa',.82),
    'curb':('路缘','d9d5c8',1.12),
}
ELEVATED={'scrub','flowerbed','curb','garden_border'}
EXCLUDE=['water','sport','built','special','trees','detailroad','detailwalk','school_sod']


def extract():
    import prepare_district as src
    src.CLIP=sp.box(*GRID)
    d=src.load()
    rows=[]
    for source in ('transportation','landcover','landuse'):
        for fid,props,g in d[source]:
            if source=='landuse' and props['class'] not in ('grass','park'):continue
            if source=='landcover' and props['class'] not in ('grass','wood','wetland'):continue
            rows.append([source,fid,props,sp.to_wkb(g,hex=True,byte_order=1)])
    REPORT.mkdir(parents=True,exist_ok=True)
    SOURCE.write_bytes(gzip.compress(json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))


def pieces(g):
    if g.is_empty:return
    if hasattr(g,'geoms'):
        for part in g.geoms:yield from pieces(part)
    else:yield g


def inputs():
    areas=defaultdict(list)
    routes=[]
    green=[]
    for num,(source,fid,p,wkb) in enumerate(json.loads(gzip.decompress(SOURCE.read_bytes())),1):
        kind=p.get('class','')
        sub=p.get('subclass','')
        way=kind.removesuffix('_construction')
        future=kind!=way
        mode='现状'
        if p.get('brunnel')=='tunnel' or (p.get('layer') or 0)<0:
            mode='地下单列'
        elif p.get('brunnel')=='bridge' or (p.get('layer') or 0)>0 or kind=='bridge':
            mode='桥梁单列'
        elif way not in WIDTH:
            mode='非地面道路'
        elif future:
            mode='在建走向'
        source_geom=sp.from_wkb(wkb)
        for m,g in enumerate(pieces(source_geom),1):
            ref=f'{num}.{m}'
            if source!='transportation':
                if g.geom_type!='Polygon':continue
                green.append((ref,fid,source,kind,sub,g))
                if kind=='wetland':continue
                if sub in ('scrub','flowerbed','garden'):key=sub
                elif kind=='wood':key='wood'
                else:key='grass'
                areas[key].append(g)
                continue
            if g.geom_type not in ('Polygon','LineString'):continue
            key=''
            if mode in ('现状','在建走向'):
                if g.geom_type=='Polygon':
                    if way=='path' and sub=='pedestrian':
                        key='square'
                        areas[key].append(g)
                elif way=='path':
                    if sub not in ('platform','corridor'):
                        key='cycle' if sub=='cycleway' else 'walk'
                        areas[key].append(g.buffer(1.12 if key=='cycle' else 1,quad_segs=2))
                else:
                    key='planned' if future else 'busway' if way=='busway' else 'carriageway'
                    # Match the existing cross sections first. The district
                    # generator intentionally dropped line fragments under 9 m.
                    if future or way=='busway' or g.length<9 or source_geom.geom_type=='GeometryCollection':
                        areas[key].append(g.buffer(WIDTH[way]/2,quad_segs=2))
            routes.append((ref,fid,kind,sub,mode,key,g))
    return areas,routes,green


def active_plants(base,p,width,indices):
    # Project revisions may trim just the index buffer of a grouped planting.
    # Never use orphan vertices as blockers or points in a new survey.
    source=_array(*base,p['attributes']['POSITION']).reshape(-1,width,3)
    ix=_array(*base,p['indices']).reshape(-1,indices)
    ids=ix[:,0]//width
    assert np.all(ix//width==ids[:,None]) and len(np.unique(ids))==len(ids)
    v=source[ids]
    xy=v[:,:3].mean(1) if width==6 else v[:,0]
    return xy[:,[0,2]]*[1,-1],ix


def road_conflicts(base,bank,routes):
    # Two clipped collections omitted from the original carriageway generator
    # left synthetic tree candidates on mapped service-road centrelines.
    # Exclude only the intersecting *generic* crowns and associated stems.
    from scipy.spatial import cKDTree
    sources=[(ref,fid,g) for ref,fid,kind,sub,mode,key,g in routes
             if fid in (1013158500,963378870) and kind=='service' and key=='carriageway']
    strips=sp.STRtree([g for ref,fid,g in sources])
    trees=sp.get_coordinates(sp.centroid(bank['trees']))
    keys,dist=strips.query_nearest(sp.points(trees),return_distance=True)
    selected={int(i):(int(j),float(d)) for i,j,d in zip(*keys,dist) if d<WIDTH['service']/2}
    if not selected:return {},[]
    ids=np.array(list(selected))
    for k in ('built','special','water','sport','detailwalk','detailroad'):
        blocked=sp.STRtree(bank[k]).query(sp.points(trees[ids]),predicate='intersects')[0]
        ids=np.setdiff1d(ids,ids[blocked])
    if not len(ids):return {},[]
    rows=[]
    for i in ids:
        src,gap=selected[i]
        ref,fid,_=sources[src]
        rows.append([ref,fid,*np.round(trees[i],2).tolist(),round(gap,3)])
    search=cKDTree(trees[ids])
    changed={}
    counts=Counter()
    for name,mat,p in indexed(base):
        if not name.startswith('Landscape/Registered tree cover/'):continue
        stem='trunks' in mat
        xy,ix=active_plants(base,p,6 if stem else 14,18 if stem else 72)
        affected=search.query(xy)[0]<.012
        if affected.any():
            changed[p['indices']]=ix[~affected].tobytes()
            counts[stem]+=int(affected.sum())
    assert counts[True]==counts[False]==len(ids),counts
    picked=set(ids)
    bank['trees']=[q for i,q in enumerate(bank['trees']) if i not in picked]
    return changed,rows


def actual(base,allow_overlay=False):
    bank=defaultdict(list)
    roadmat={'Road surface':'road','Bridge deck':'bridge','Urban paving cycle':'cycle0',
             'Park footpaths':'walk0','Urban paving paving':'paving','Urban crossing':'crossing',
             'Playing fields':'sport','Playgrounds':'sport','Clay courts':'sport'}
    for name,mat,p in indexed(base):
        if name.startswith(PREFIX):
            if allow_overlay:continue
            raise ValueError('Street overlay already present')
        ai=p['attributes']['POSITION']
        acc=base[0]['accessors'][ai]
        kind=roadmat.get(mat,'')
        if mat in ('Bay2 Binhai edge patch 1933', 'Bay2 Binhai asphalt','Bay2 Binhai mouth'):
            kind='road'
        if mat=='Bay2 Binhai edge patch 1943':kind='paving'
        if mat in ('Bay2 asphalt','Bay2 asphalt2','Bay2 clubRoad') and name.startswith(('Landscape/','Streets/')):
            kind='detailroad'
        if mat in ('Bay2 path','Walk paving','Cycle carpet','Bay2 pathSand','Bay2 pathBrick','Bay2 pathRose') and name.startswith(('Landscape/','Streets/')):
            kind='detailwalk'
        if name.startswith('Landscape/Registered tree cover/') and 'trunks' in mat:
            v,_=active_plants(base,p,6,18)
            bank['trees'].extend(sp.buffer(sp.points(v),1.35,quad_segs=2))
            continue
        if not kind:
            if acc['min'][1]>3.2 or acc['max'][1]<.27:continue
            if (not name.startswith(('Landscape/','Streets/','Projects/','Landmarks/','Buildings/')) or
                name.startswith(('Landscape/Woodland','Landscape/Parkland','Landscape/Wetland',
                'Landscape/Registered tree cover','Streets/Road network','Streets/Road markings',
                'Streets/Street and parcel paving','Buildings/Map inventory'))):continue
            if mat in ('Bay2 Binhai edge patch 9','Bay2 Binhai edge patch 1943'):continue
            kind='special'
        xyz=_array(*base,ai)
        v=xyz[_array(*base,p['indices']).reshape(-1,3)]
        if kind=='special' and name=='Landscape/Houhai school/Courtyard walks' and mat=='Bay2 sod':
            # Even the narrow margin at -1453.754, -157.378 is a confirmed
            # garden triangle. Retain it rather than routing through the sod.
            bank['school_sod'].extend(sp.polygons(v[:,:,[0,2]]*[1,-1]))
        if kind=='special':
            a,b=v[:,1]-v[:,0],v[:,2]-v[:,0]
            v=v[(abs(a[:,0]*b[:,2]-a[:,2]*b[:,0])>2)&(v[:,:,1].min(1)<3.2)]
        if len(v):
            polys=sp.polygons(v[:,:,[0,2]]*[1,-1])
            bank[kind].extend(polys[sp.area(polys)>1e-6])
    d=data('osm/district-refined.json.gz')
    bank['water'].extend(layer(d,'pond','sea','stream','foreshore','shoal','water_line'))
    w=data('houhai/waterfront.json.gz')
    bank['water'].extend(layer(w,'cycle','walk','quay'))
    e=base[0]['extras']
    bank['built']=[shape(e['footprints'][r[0]]) for r in e['cityIndex'] if r[6]<3.2]
    # Exclude all eight ramp openings and their portals. Their own hand-built
    # surfaces extend below the city plane and must not be paved over.
    from binhai_gap import PORTALS
    for a,b,r in PORTALS:bank['special'].append(sp.LineString([a,b]).buffer(r+3))
    return bank


def index(bank):
    return {k:sp.STRtree(v) for k,v in bank.items()}


def intersecting(query,idx):
    ids=idx.query(query,predicate='intersects')
    if not len(ids):return sp.Polygon()
    vals=idx.geometries[ids]
    return sp.union_all(vals)


def flat(g):
    if g.is_empty:return sp.Polygon()
    p=[a for a in pieces(g) if a.geom_type=='Polygon' and a.area>.25]
    return sp.MultiPolygon(p) if p else sp.Polygon()


def clip(areas,bank):
    """Tile-local unions avoid clipping thousands of paths against a whole city."""
    original=index(bank)
    mapped=index(areas)
    result=defaultdict(list)
    meters=Counter()
    start=time.monotonic()
    for x in range(GRID[0],GRID[2],480):
        for y in range(GRID[1],GRID[3],480):
            cell=sp.box(x,y,min(x+480,GRID[2]),min(y+480,GRID[3]))
            frame=cell.buffer(9,quad_segs=1)
            cache={}
            def get(kind):
                if kind not in cache:
                    tree=original.get(kind,mapped.get(kind))
                    cache[kind]=intersecting(frame,tree).intersection(frame) if tree is not None else sp.Polygon()
                return cache[kind]
            def add(k,g):
                g=flat(g.intersection(cell))
                if not g.is_empty:
                    result[k].append(g)
                    meters[k]+=g.area
            mask=sp.union_all([get(k) for k in EXCLUDE])
            road=get('road').union(get('bridge'))
            old_walk=sp.union_all([get('walk0'),get('cycle0')])
            for k in ('carriageway','busway','planned'):
                poly=get(k)
                if poly.is_empty:continue
                q=poly.difference(road).difference(mask)
                add(k,q)
                road=road.union(q)
            blocked=mask.union(road)
            walk=old_walk
            for k in ('cycle','walk'):
                poly=get(k)
                if poly.is_empty:continue
                q=poly.difference(walk).difference(blocked)
                add(k,q)
                walk=walk.union(q)
            # The observed polygon takes precedence over any estimated verge.
            # Keep the existing linear paths above the plaza finish.
            safe=blocked.union(walk)
            square=get('square')
            if not square.is_empty:
                q=square.difference(safe)
                add('square',q)
                add('square_border',q.intersection(square.boundary.buffer(.55,quad_segs=1)))
            paving=get('paving')
            if not paving.is_empty:
                # Only where a mapped road actually meets an existing sidewalk.
                curb=road.buffer(.34,quad_segs=1).difference(road).intersection(paving)
                curb=curb.difference(walk.buffer(.72,quad_segs=1)).difference(mask)
                curb=curb.difference(get('crossing').buffer(3,quad_segs=2)).difference(square)
                add('curb',curb)
            # Distinguish mapped shrubbery and beds from undifferentiated turf.
            # Generic park polygons are only interpreted near road or walk edges.
            near=road.buffer(9,quad_segs=2).union(walk.buffer(4.8,quad_segs=2))
            excluded=sp.union_all([safe,square,paving])
            for key in ('flowerbed','scrub','garden','wood','grass'):
                original_area=get(key)
                if original_area.is_empty:continue
                candidate=original_area if key in ('flowerbed','scrub','garden') else original_area.intersection(near)
                q=candidate.difference(excluded)
                add(key,q)
                if key in ('flowerbed','scrub','garden') and q.area>4:
                    add('garden_border',original_area.boundary.buffer(.28,quad_segs=1).intersection(q))
                excluded=excluded.union(candidate)
        print('street x',x,'seconds',round(time.monotonic()-start,1),flush=True)
    return result,meters

def pack(s,key,regions):
    """Triangulate each retained polygon including its holes, then join shared vertices."""
    label,color,z=MATERIALS[key]
    mat='Atlas street '+key
    s.mat(mat,color,0,.89)
    polys=sp.get_parts(regions)
    tris=sp.get_parts(sp.constrained_delaunay_triangles(polys))
    tris=sp.orient_polygons(tris[sp.area(tris)>.0001])
    coords=sp.get_coordinates(tris).reshape(-1,4,2)[:,:3,:].astype('<f4')
    ab=coords[:,1]-coords[:,0]
    ac=coords[:,2]-coords[:,0]
    good=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]>.0001
    coords=coords[good]
    xy,ix=np.unique(coords.reshape(-1,2),axis=0,return_inverse=True)
    # Indexed horizontal faces. The original Sentinel-derived texture and its
    # georeferencing will be reattached to green belts in the combined GLB.
    batch=Batch()
    pos=np.column_stack((xy[:,0],np.full(len(xy),z),-xy[:,1])).astype('<f4')
    batch.p.frombytes(pos.tobytes())
    batch.n.frombytes(np.tile(np.array([0,1,0],dtype='<f4'),len(pos)).tobytes())
    batch.i.frombytes(ix.ravel().astype('<u4').tobytes())
    if key in ('wood','grass','garden'):
        uv=np.column_stack(((xy[:,0]-GRID[0])/(GRID[2]-GRID[0]),
                           (GRID[3]-xy[:,1])/(GRID[3]-GRID[1])))
        batch.uv.frombytes(uv.astype('<f4').tobytes())
    if key in ELEVATED:
        rings=sp.get_rings(sp.orient_polygons(polys))
        line,refs=sp.get_coordinates(rings,return_index=True)
        direction=np.diff(line,axis=0)
        sizes=np.linalg.norm(direction,axis=1)
        keep=(np.diff(refs)==0)&(sizes>.025)
        a,b=line[:-1][keep],line[1:][keep]
        u=direction[keep]/sizes[keep,None]
        # Omit vertical seams introduced only by the processing grid.
        def seam(axis):
            return (np.abs(a[:,axis]-b[:,axis])<1e-5)&(np.abs(np.remainder(a[:,axis]-GRID[axis],480))<1e-6)
        ok=~(seam(0)|seam(1))
        a,b,u=a[ok],b[ok],u[ok]
        low=.80 if key=='curb' else .16
        ends=np.stack([a,b,b,a],axis=1).reshape(-1,2)
        faces=np.column_stack((ends[:,0],np.tile([low,low,z,z],len(a)),-ends[:,1]))
        normals=np.repeat(np.column_stack((u[:,1],np.zeros(len(u)),u[:,0])),4,axis=0)
        sides=len(pos)+np.arange(len(a),dtype='uint32')[:,None]*4+np.array([0,1,2,0,2,3])
        batch.p.frombytes(faces.astype('<f4').tobytes())
        batch.n.frombytes(normals.astype('<f4').tobytes())
        batch.i.frombytes(sides.astype('<u4').tobytes())
    s.groups[PREFIX+'/'+key][mat]=batch


def verify(doc,blob,meters):
    totals={}
    lawn=next(m for m in doc['materials'] if m['name']=='Park lawns')
    tf=lawn['pbrMetallicRoughness']['baseColorTexture']
    for path,mat,p in indexed((doc,blob)):
        if not path.startswith(PREFIX+'/'):continue
        key=path.split('/')[-1]
        if 'TEXCOORD_0' in p['attributes']:
            doc['materials'][p['material']]['pbrMetallicRoughness']['baseColorTexture']=dict(tf)
        v=_array(doc,blob,p['attributes']['POSITION'])
        f=_array(doc,blob,p['indices']).reshape(-1,3)
        assert np.isfinite(v).all() and f.max()<len(v)
        tri=v[f].astype(float)
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        assert np.all(np.linalg.norm(normal,axis=1)>1e-8)
        area=float(np.abs(normal[:,1]).sum()/2)
        assert abs(area-meters[key])<max(2,meters[key]*.001),(key,area,meters[key])
        totals[key]=round(area,1)
    assert totals.keys()==meters.keys()
    return totals


def probes(line):
    n=max(1,math.ceil(line.length/1.5))
    return sp.line_interpolate_point(line,(np.arange(n)+.5)/n,normalized=True)


def covered(points,geoms):
    idx=sp.STRtree(geoms)
    out=np.zeros(len(points),bool)
    out[idx.query(points,predicate='intersects')[0]]=True
    return out


def audit(routes,green,bank,layers,target):
    base=['road','bridge','detailroad']
    paths=['walk0','cycle0','detailwalk']
    grouping={
        '主支路与公交':(('planned','carriageway','busway'),base),
        '步道与骑行':(('walk','cycle'),paths+base),
    }
    progress={}
    pending={}
    summary={}
    for label,(keys,existing) in grouping.items():
        roads=[(ref,g)for ref,fid,kind,sub,mode,key,g in routes if key in keys]
        cells=[probes(g)for ref,g in roads]
        ends=np.cumsum([len(q)for q in cells])
        points=np.concatenate(cells)
        old=covered(points,[geom for k in existing for geom in bank[k]])
        # Apply the same at-grade crossing rule to the old and new road meshes.
        extra_keys=keys if 'walk' not in keys else keys+('carriageway','busway','planned')
        extra=covered(points,[p for k in extra_keys for p in sp.get_parts(layers[k])])
        new=old|extra
        # A missing generic surface may instead be a detailed project deck,
        # protected shoreline, a tunnel mouth or a footprint at ground level.
        # Assign one reason per uncovered probe, in deterministic priority.
        missing=np.flatnonzero(~new)
        notes=np.zeros(len(points),dtype='uint8')
        reasons={'paving':'人行铺地','built':'建筑边界','water':'水岸或滨水慢行',
                 'sport':'运动场','trees':'树干退让','detailwalk':'已建步行面','school_sod':'校园草坪待核','special':'专项模型或下沉入口'}
        names=['未归因']+list(reasons.values())
        for j,k in enumerate(reasons,1):
            match=covered(points[missing],bank[k])
            notes[missing[match]]=j
            missing=missing[~match]
        counts=np.bincount(notes[~new],minlength=len(names))
        a,b,filled=0,0,0
        for (ref,g),i,j in zip(roads,np.r_[0,ends[:-1]],ends):
            prev=float(old[i:j].mean())
            now=float(new[i:j].mean())
            a+=g.length*(1-prev)
            b+=g.length*(1-now)
            filled+=int(prev<1 and now==1)
            if now<1:
                overlap=Counter(int(n) for n in notes[i:j][~new[i:j]])
                pending[ref]='、'.join(f'{names[n]} {v}' for n,v in overlap.most_common())
            progress[ref]=(round(100*prev,2),round(100*now,2),'仍有采样缺口' if now<1 else '本次补齐' if prev<1 else '原已覆盖')
        summary[label]={'lines':len(roads),'samples':len(points),'length_m':round(sum(g.length for ref,g in roads),1),
                        'uncovered_before_m':round(a,1),'uncovered_after_m':round(b,1),'fully_repaired':filled,
                        'remaining_probes':dict(zip(names,map(int,counts)))}
    table=[]
    for ref,fid,kind,sub,mode,key,g in routes:
        c=g.representative_point()
        row=progress.get(ref,('','','按面裁切' if key=='square' else mode))
        table.append([ref,fid,kind,sub,mode,g.geom_type,zone(c.x),round(c.x,1),round(c.y,1),
                      round(g.length if g.geom_type=='LineString' else g.area,2),*row,pending.get(ref,'')])
    write_csv(target/'交通源逐段核查.csv','切片序号 源要素ID 类别 子类 分类 几何 区段 东m 北m 线长m或面面积㎡ 原覆盖% 现覆盖% 处理 余下采样点位置及数量',table)
    green_area=sp.STRtree([p for k in ('wood','garden','flowerbed','scrub','grass')for p in sp.get_parts(layers[k])])
    rows=[]
    for ref,fid,src,kind,sub,g in green:
        c=g.representative_point()
        ids=green_area.query(g,predicate='intersects')
        area=float(sp.area(sp.intersection(green_area.geometries[ids],g)).sum())
        rows.append([ref,fid,src,kind,sub,zone(c.x),round(c.x,1),round(c.y,1),round(g.area,1),round(area,1)])
    write_csv(target/'沿街绿地核查.csv','切片序号 源要素ID 源图层 类别 子类 区段 东m 北m 源面积㎡ 与细化绿地相交㎡',rows)
    return summary


def assemble(base,bank,layers,meters,routes,green,folder,changes=None,conflicts=()):
    s=Scene()
    WORK.mkdir(exist_ok=True,parents=True)
    folder.mkdir(exist_ok=True,parents=True)
    for key,regions in layers.items():pack(s,key,regions)
    geom=s.save(WORK/'surfaces.glb')
    doc,blob=combine(base,read_glb(WORK/'surfaces.glb'),changes or {},replace_paths=set())
    assert doc['extras']==base[0]['extras']
    totals=verify(doc,blob,meters)
    summary=audit(routes,green,bank,layers,folder)
    stats={'source':'OpenFreeMap 20261115_080022_pt / OpenMapTiles, © OpenStreetMap contributors, ODbL 1.0',
           'transport_parts':len(routes),'green_parts':len(green),'mapped_walk_areas':sum(k=='square'for *_,k,g in routes),
           'layer_areas_m2':{MATERIALS[k][0]:v for k,v in totals.items()},'geometry':geom,'audit':summary}
    stats['generic_tree_road_conflicts']=len(conflicts)
    write_csv(folder/'道路与通用树位修正.csv','道路切片 源要素ID 东m 北m 至服务路中心线m',conflicts)
    doc['extras']['streetDetailReview']=stats
    (folder/'街道核查统计.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(stats,flush=True)
    return doc,blob


def apply(doc,blob):
    base=(doc,blob)
    areas,routes,green=inputs()
    bank=actual(base)
    changes,conflicts=road_conflicts(base,bank,routes)
    layers,meters=clip(areas,bank)
    return assemble(base,bank,layers,meters,routes,green,REPORT,changes,conflicts)


def apply_verges(doc,blob):
    from detail_verges import apply as bind_verges
    return bind_verges(doc,blob)


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--extract']:extract()
    else:write_glb(WORK/'checked.glb',*apply(*read_glb(ROOT/'全景建筑版'/MODEL)))

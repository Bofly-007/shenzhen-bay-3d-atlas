"""Interpret roadside planting only along georeferenced OSM alignments.

The imagery review persists low-resolution, per-road categorical observations
only. The build itself reads no photos and never embeds reference pixels.
"""
from collections import Counter,defaultdict
import gzip,json,math
import numpy as np
from PIL import Image
import shapely as sp
from scipy.ndimage import uniform_filter
from atlas2_audit import ROOT,GRID,write_csv
from city_detail import indexed,near,zone
from replace_mapped_parts import _array
from build_directory_atlas import read_glb,combine
from scene import Scene
import detail_streets as streets
import future_ground as fg

SOURCE=streets.REPORT/'街道植被分段.json.gz'
WORK=streets.WORK
OUT=streets.REPORT
ROOTGROUP='Landscape/Roadside observations'
WIDTH=streets.WIDTH
EDGE={'primary':3.4,'secondary':2.9,'tertiary':2.5,'minor':1.6}
# Keep hand-finished sites and the future central axis out of observed infill.
RESERVED=[(-870,2170,-431,2640),(-290,870,460,1570),(1590,321,3240,1460)]


def linework():
    _,routes,_=streets.inputs()
    pieces=[]
    paths=[]
    for ref,fid,k,sub,mode,key,g in routes:
        if key not in ('carriageway','busway') or g.length<10:continue
        # Project 3 m chainages from road centre plus the model's sidewalk
        # width. These alignments are independent of the aerial reference.
        distance=np.arange(2,g.length-1,3)
        a,b=[sp.get_coordinates(sp.line_interpolate_point(g,distance+u))for u in (-1.2,1.2)]
        v=b-a
        lengths=np.linalg.norm(v,axis=1)
        n=np.column_stack((-v[:,1],v[:,0]))/np.maximum(lengths[:,None],.01)
        mid=sp.get_coordinates(sp.line_interpolate_point(g,distance))
        margin=WIDTH[k]/2+EDGE.get(k,.35)
        for sign in (-1,1):
            q=mid+n*sign*(margin+2.65)
            paths.append((ref,fid,k,sign,len(q)))
            pieces.append(np.column_stack((q,n*sign)))
    return np.concatenate(pieces),paths


def review():
    import detail_imagery as photos
    points,paths=linework()
    x,y,dx,dy=points.T
    band=np.zeros(len(x),dtype='uint8')
    checked=np.zeros(len(x),dtype=bool)
    used=[]
    for i,j in photos.CELLS:
        path,l,t,w,h,_=photos.ref(i,j)
        if not path.exists():continue
        try:
            with Image.open(path) as photo:
                im=photo.convert('RGB').resize((round(w),round(h)),Image.Resampling.BOX)
        except OSError:continue
        used.append(path.stem)
        r,g,b=np.asarray(im,dtype='int16').transpose(2,0,1)
        classify=(g>=24)&(g<183)&(g-r>=4)&(g-b>=7)&(r*2>g)&(2*g-r-b>15)
        score=uniform_filter(classify.astype('f'),size=3)
        # Darker textured vegetation often indicates tree groups; uniform open
        # turf has no distinct crown signal. Use only as a density category.
        green=g.astype('f')
        texture=uniform_filter(green*green,5)-uniform_filter(green,5)**2
        active=np.where((x>=l+65)&(x<l+w-65)&(y<=t-65)&(y>t-h+65))[0]
        def read(a,offset):
            return a[np.rint((t-y[active]-offset*dy[active])*a.shape[0]/h-.5).astype(int),
                     np.rint((x[active]-l+offset*dx[active])*a.shape[1]/w-.5).astype(int)]
        center=read(score,0)
        actual=(center>=.53)&(read(score,-1.05)>=.33)&(read(score,1.05)>=.33)
        dense=actual&(center>.77)&(read(texture,0)>84)&(read(green,0)<108)
        band[active]=actual.astype('uint8')+dense.astype('uint8')
        checked[active]=True
    # Newer Sentinel-derived ground classes can support vegetation beyond
    # available imagery. They never support a new tree on their own.
    pixels=fg.vegetation()
    classification=pixels[fg.sample(points[:,:2])]
    band[(classification<.11)|(~checked)]=0
    stamps=[]
    offset=0
    for ref,fid,k,side,n in paths:
        values=band[offset:offset+n]
        support=checked[offset:offset+n]
        offset+=n
        # A single 3 m cell is not enough evidence for a planted strip.
        good=values>0
        run=(np.convolve(good.astype(int),[1,1,1],mode='full')[1:-1]>=2)&good
        marks=np.where(run,values,0)
        stamps.append([ref,side,int(support.sum()),''.join(map(str,marks))])
    record={'tiles':used,'step_m':3,'roads':stamps}
    if SOURCE.exists() and len(used)<len(json.loads(gzip.decompress(SOURCE.read_bytes()))['tiles']):
        raise ValueError('Fewer imagery cells are present than in the existing survey')
    SOURCE.write_bytes(gzip.compress(json.dumps(record,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
    print('reviewed',len(used),'tiles',int(checked.sum()),'probes',Counter(band.tolist()),flush=True)


def obstacles(base):
    # Reuse road, water, ground and structure masks from the actual model.
    bank=streets.actual(base,allow_overlay=True)
    additional=defaultdict(list)
    centres=[]
    for name,mat,p in indexed(base):
        if name.startswith(streets.PREFIX+'/'):
            key=name.split('/')[-1]
            if key in ('carriageway','planned','busway','square','square_border','curb','walk','cycle'):
                group='traffic'
            elif key in ('flowerbed','scrub','garden','garden_border'):
                group='gardens'
            else:continue
            raw=_array(*base,p['attributes']['POSITION'])
            xyz=raw[_array(*base,p['indices']).reshape(-1,3)]
            tris=sp.polygons(xyz[:,:,[0,2]]*[1,-1])
            additional[group].extend(tris[sp.area(tris)>.00001])
        if name.startswith('Landscape/Registered tree cover/') and 'trunks' in mat:
            xy,_=streets.active_plants(base,p,6,18)
            centres.append(xy)
    bank.update(additional)
    bank['sites']=[sp.box(*b)for b in RESERVED]
    assert centres and bank['traffic']
    fields={'roads':['road','bridge','detailroad','traffic','paving','crossing'],
            'paths':['walk0','cycle0','detailwalk','sport'],'water':['water'],
            'buildings':['built'],'gardens':['gardens','special','school_sod','sites']}
    return {k:sp.STRtree([p for band in names for p in bank[band]])for k,names in fields.items()},np.concatenate(centres)


def design(base):
    from scipy.spatial import cKDTree
    record=json.loads(gzip.decompress(SOURCE.read_bytes()))
    xy,paths=linework()
    xy=xy[:,:2]
    assert len(paths)==len(record['roads'])
    flags=np.zeros(len(xy),dtype='uint8')
    offset=0
    for (ref,fid,k,s,n),(tag,side,count,ticks) in zip(paths,record['roads']):
        assert (ref,s,n)==(tag,side,len(ticks))
        flags[offset:offset+n]=np.frombuffer(ticks.encode(),dtype='uint8')-48
        offset+=n
    masks,old=obstacles(base)
    valid=flags>0
    valid&=(xy[:,0]>GRID[0]+4)&(xy[:,0]<GRID[2]-4)&(xy[:,1]>GRID[1]+4)&(xy[:,1]<GRID[3]-4)
    # Conservative centreline clearances prevent seams across drives, crosswalks,
    # entrances or stairs. The segment itself must also clear the same masks.
    for idx in masks.values():
        active=np.flatnonzero(valid)
        valid[active[near(idx,xy[active],1.56)]]=False
    start=0
    rows=[]
    connect=np.zeros(len(xy),bool)
    for ref,fid,k,s,n in paths:
        left=xy[start:start+n-1]
        right=xy[start+1:start+n]
        use=valid[start:start+n-1]&valid[start+1:start+n]&(np.linalg.norm(left-right,axis=1)<4.7)
        connect[start:start+n-1]=use
        start+=n
    for idx in masks.values():
        i=np.flatnonzero(connect)
        lines=sp.linestrings(np.stack((xy[i],xy[i+1]),axis=1))
        bad=idx.query(lines,predicate='dwithin',distance=1.45)[0]
        connect[i[bad]]=False
    # OSM centreline and reference confirmations only. Keep the square and
    # crossing approaches open. Reduce duplicate candidates from paired roads.
    supported=connect|np.r_[False,connect[:-1]]
    candidate=np.flatnonzero(supported&(flags==2))
    canopy=xy[candidate]
    radius=np.full(len(canopy),1.98)
    good=cKDTree(old).query(canopy)[0]>6.6
    for idx in masks.values():
        i=np.flatnonzero(good)
        good[i[near(idx,canopy[i],radius[i]+.16)]]=False
    taken=defaultdict(list)
    planted=np.zeros(len(xy),bool)
    for n in candidate[good]:
        x,y=xy[n];u=int(x//8);v=int(y//8)
        if any((x-a)**2+(y-b)**2<6.65**2 for i in range(u-1,u+2)
               for j in range(v-1,v+2)for a,b in taken.get((i,j),())):continue
        taken[u,v].append((x,y))
        planted[n]=True
    first=0
    strips=[]
    for (ref,fid,k,s,n),(_,_,count,ticks)in zip(paths,record['roads']):
        section=slice(first,first+n)
        links=connect[section]
        a=np.flatnonzero(links&~np.r_[False,links[:-1]])
        b=np.flatnonzero(links&~np.r_[links[1:],False])+1
        for i,j in zip(a,b):
            line=sp.LineString(xy[first+i:first+j+1]).simplify(.08)
            strips.append(line.buffer(1.24,quad_segs=2))
        number=int(planted[section].sum())
        mid=xy[first+n//2]
        rows.append([ref,fid,k,'左'if s>0 else '右',zone(mid[0]),round(mid[0],1),round(mid[1],1),n,
                     count,int((flags[section]>0).sum()),len(a),number])
        first+=n
    assert len(strips)>0 and planted.any()
    merged=sp.union_all(strips)
    surfaces=list(sp.get_parts(merged))
    new=xy[planted]
    # Compare full modelled widths, not just sampled points.
    conflict={k:int(near(idx,new,1.98).sum())for k,idx in masks.items()}
    intersections={k:int(len(idx.query(surfaces,predicate='intersects')[0]))for k,idx in masks.items()}
    assert not any(conflict.values()) and not any(intersections.values()),(conflict,intersections)
    stats={'tiles':record['tiles'],'street_sides':len(rows),'eligible_probes':len(xy),
           'reviewed_probes':sum(r[8] for r in rows),'vegetated_probes':sum(r[9] for r in rows),
           'patches':len(surfaces),'area_m2':round(merged.area,1),'canopies':len(new),
           'canopy_conflicts':conflict,'patch_conflicts':intersections}
    return surfaces,new,rows,stats


def apply(doc,blob,folder=OUT):
    base=(doc,blob)
    assert 'streetDetailReview' in doc['extras'] and 'roadsideReview' not in doc['extras']
    strips,new,rows,stats=design(base)
    WORK.mkdir(exist_ok=True,parents=True)
    folder.mkdir(exist_ok=True,parents=True)
    scene=Scene()
    key='verge'
    streets.MATERIALS[key]=('路旁绿带','79a05e',.86)
    try:
        streets.pack(scene,key,strips)
    finally:
        streets.MATERIALS.pop(key)
    scene.groups[ROOTGROUP+'/Ground strips']=scene.groups.pop(streets.PREFIX+'/verge')
    scene.save(WORK/'verge.glb')
    previous=fg.WORK
    try:
        fg.WORK=WORK
        # Compact crowns on mixed cover, taller ones in continuous vegetation.
        # The source supports a density class only, not an individual tree survey.
        density=fg.vegetation()[fg.sample(new)]
        plants,counts=fg.tree_geometry(new,1.44+.54*density,4.7+3.6*density)
    finally:
        fg.WORK=previous
    for node in plants[0]['nodes']:
        if node['name']=='Registered tree cover':node['name']='Roadside observations'
    for mesh in plants[0]['meshes']:
        mesh['name']=mesh['name'].replace(fg.TARGET,ROOTGROUP)
    tile=combine(plants,read_glb(WORK/'verge.glb'),{},replace_paths=set())
    out,packed=combine(base,tile,{},replace_paths=set())
    assert out['extras']==doc['extras']
    total=0
    area=0
    for name,mat,p in indexed((out,packed)):
        if not name.startswith(ROOTGROUP+'/'):continue
        v=_array(out,packed,p['attributes']['POSITION'])
        ix=_array(out,packed,p['indices']).reshape(-1,3)
        assert np.isfinite(v).all() and ix.max()<len(v)
        if mat.endswith('trunks'):total+=len(ix)//6
        if mat=='Atlas street verge':
            tri=v[ix].astype(float)
            area+=float(np.abs(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,1]).sum()/2)
    assert total==len(new) and abs(area-stats['area_m2'])<max(2,area*.002),(area,total)
    stats['by_zone']=counts
    stats['reference']='Esri World Imagery, visual vegetation screening along OpenStreetMap road alignments. Contains modified Copernicus Sentinel data (2026).'
    out['extras']['roadsideReview']=stats
    write_csv(folder/'街道植被逐侧复核.csv','道路切片 源要素ID 类别 方向 区段 东m 北m 候选点 航片覆盖 植被支持 绿带段数 新树冠',rows)
    (folder/'街道植被统计.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(stats,flush=True)
    return out,packed


if __name__=='__main__':review()

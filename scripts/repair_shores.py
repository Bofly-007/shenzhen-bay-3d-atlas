"""Reconcile exported shoreline geometry with the bundled transport layer."""
from array import array
from collections import Counter
import json
import math
import numpy as np
import shapely as sp
from shapely.geometry import Point
from scipy.spatial import cKDTree
from atlas2_audit import ROOT,write_csv,shape
from atlas2_sites import parts,slab
from build_directory_atlas import combine,read_glb,write_glb
from city_detail import indexed
from detail_streets import inputs,WIDTH
from repair_axis import faces,footprint,OUT
from replace_mapped_parts import _array
from scene import Scene
from verify_panorama_sites import PUBLIC
from yuehai_streets import flat

WORK=ROOT/'dist/repair_shores'
G='Streets/Shore crossings/'
OCT='Landscape/OCT Harbour/'
TRIM={(OCT+'Forecourts','Bay2 sand'),(OCT+'Banks','Bay2 tea'),(OCT+'Reeds','Bay2 moss'),
      ('Landscape/Bayfront walks/Shelter belts','Bay2 bayForest'),
      ('Landscape/Northern inlet/Meadows','Bay2 turf'),
      ('Landscape/Bay neighbourhoods/Coastal woods','Bay2 turf'),
      ('Landscape/Shenwan grounds/West coast','Bay2 courtLeaf')}
# The suffix identifies an individual line in the bundled vector extract, as
# a single vector feature can combine multiple non-contiguous bridge segments.
LINKS={'607.1':(2313047330,'人行桥',2.08),
       '1052.2':(3861607930,'骑行桥',2.62),
       '1056.1':(5590211452,'规划道路桥',9.9),
       '1057.1':(5590211472,'规划道路桥',9.9),
       '1959.4':(3574795360,'码头支路',2.12),
       '1959.10':(3574795360,'临水栈道',2.12),
       '1959.12':(3574795360,'人行桥',2.12)}
ROUTE={'Road surface','Park footpaths','Bridge deck','Urban paving cycle','Urban paving paving',
       'Walk paving','Cycle carpet','Bay2 cartOriginal','Bay2 cartBorder','Bay2 cartPlank',
       'Bay2 path','Bay2 pathBrick','Bay2 pathSand','Bay2 pathRose','Bay2 parkWalk',
       'Bay2 route','Bay2 decking','Bay2 deck','Bay2 track','Bay2 clubRoad','Bay2 asphalt','Bay2 asphalt2',
       'Bay2 bayProm','Bay2 shDrive','Bay2 AvenueWalk','Bay2 AvenueCycle','Bay2 chalk',
       'Bay2 Binhai asphalt','Bay2 Binhai mouth','Bay2 Binhai edge patch 1933',
       'HQ proposed carriageway','HQ walkways','Bay2 bridge approach','Bay2 crossing pavement'}
GREEN={'Park lawns','Woodland floor','Tidal margins','Atlas street verge','Bay2 shortGrass',
       'Bay2 lowGrass','Bay2 turf','Bay2 grassland','Bay2 tea','Bay2 sod','Bay2 moss','Bay2 sand',
       'Bay2 bayMeadow','Bay2 bayForest','Bay2 lawn','Bay2 courtLeaf','Bay2 AvenueGrass',
       'Bay2 golfRough','Bay2 riverRough','Bay2 golfFair','Bay2 riverFair'}


def water_surface(base):
    lake=footprint(base,lambda n,m:PUBLIC.get((n,m))=='水面' or
                   (n.startswith('Water/') and m in ('Bay2 lake','Bay2 old water','Bay2 inletRemainder'))
                   or (n=='Landscape/Shahe pond survey/Shore' and m=='Bay2 water'))
    sp.prepare(lake)
    return lake


def tree_pairs(base,water,replace):
    crowns=[]
    for n,m,p in indexed(base):
        if n!=OCT+'Shore canopy':continue
        stem=m=='Bay2 stem'
        ix=_array(*base,p['indices']).reshape(-1,(20 if stem else 54)*3)
        v=_array(*base,p['attributes']['POSITION'])[ix]
        entry=p['indices'],ix,v.mean(1)[:,[0,2]]*[1,-1]
        if stem:root=entry
        else:crowns.append(entry)
    key,ix,centres=root
    tree=cKDTree(centres)
    mask=sp.contains_xy(water.buffer(.21),*centres.T)
    replace[key]=ix[~mask].tobytes()
    paired=[]
    for aid,indices,xy in crowns:
        d,ids=tree.query(xy)
        assert d.max()<.13
        paired.extend(ids)
        replace[aid]=indices[~mask[ids]].tobytes()
    assert len(paired)==len(set(paired))==len(centres)
    return dict(pairs_checked=len(centres),wet=int(sp.contains_xy(water,*centres.T).sum()),
                including_bank_clearance=int(mask.sum()))


def shore(base,s,water,replace):
    stats={}
    margin=water.buffer(.035,quad_segs=2)
    sp.prepare(margin)
    for n,m,p in indexed(base):
        if (n,m) not in TRIM:continue
        ix,t,z=faces(base,p)
        faces2=sp.polygons(t)
        use=sp.intersects(margin,faces2)
        if not use.any():continue
        assert z.max()==z.min()
        cover=sp.union_all(faces2[use])
        stats[n]=round(cover.intersection(water).area,3)
        replace[p['indices']]=ix[~use].tobytes()
        mat='Bank '+str(len(stats))
        s.materials['Bay2 '+mat]=dict(base[0]['materials'][p['material']],name='Bay2 '+mat)
        flat(s,'Landscape/Shore corrections/'+n.split('/')[-1],mat,cover.difference(margin),float(z.max()))
    return stats


def scan(base,water,bridges):
    hits=[]
    records=[]
    checked=0
    footprints=[]
    for ref,fid,k,sub,mode,key,g in bridges:
        if g.geom_type!='LineString':continue
        footprints.append(g.buffer(WIDTH.get(k,2)/2+.65,quad_segs=3))
    tagged=sp.STRtree(footprints)
    creek=footprint(base,lambda n,m:m=='Watercourses')
    for n,m,p in indexed(base):
        if not n.startswith(('Streets/','Landscape/','Projects/Masterplan/','Landmarks/')):continue
        if not (m in GREEN|ROUTE or m.startswith('Atlas street ') or
                (m in ('Bay2 granite','Bay2 timber','Bay2 gravel') and
                 any(q in n.lower()for q in ('bridge','quay','landing','boardwalk')))):continue
        _,t,z=faces(base,p)
        flat2=sp.polygons(t)
        valid=(z.min(1)<4)&(sp.area(flat2)>1e-6)
        if not valid.any():continue
        checked+=int(valid.sum())
        overlap=sp.intersects(water,flat2)&valid
        if m in ROUTE and m!='Urban paving paving' or m in ('Atlas street walk','Atlas street cycle',
                           'Atlas street carriageway','Atlas street planned','Atlas street busway'):
            hits.extend(flat2[valid])
        if not overlap.any():continue
        shape2=sp.union_all(flat2[overlap]).intersection(water)
        for q in parts(shape2):
            if q.area<.005:continue
            ids=tagged.query(q,predicate='intersects')
            rate=q.intersection(sp.union_all(tagged.geometries[ids])).area/q.area if len(ids) else 0.
            if (n,m) in TRIM:status='岸边绿地或底铺退让'
            elif m=='Bridge deck' or 'bridge' in n.lower() or 'crossing' in n.lower():status='已建桥面图层'
            elif ('quay' in n.lower() or 'boardwalk' in n.lower() or 'landing' in n.lower()
                  or m in ('Bay2 decking','Bay2 deck')):status='码头岸台或栈道'
            elif m in GREEN:status='下层地表或湿地' if z.max()<.5 else '其他园地待核'
            elif m=='Urban paving paving':status='道路附属铺地'
            elif rate>.8:status='图源有桥线'
            elif creek.intersection(q).area>.85*q.area:status='窄渠交叉，桥涵形式待核'
            else:status='非桥岸缘待核'
            records.append([n,m,*[round(x,2)for x in q.centroid.coords[0]],round(q.area,3),
                            round(float(z.min()),3),round(float(z.max()),3),round(rate,3),status])
    write_csv(OUT/'全域水岸相交.csv','原图层 原材质 中心东m 中心北m 交叠投影㎡ 图层最低m 图层最高m 桥线覆盖比例 判读',records)
    return sp.STRtree(hits),dict(projected_triangles=checked,rows=len(records),types=dict(Counter(q[-1]for q in records)))


def repairs(base,s,water,tree,bridges):
    e=base[0]['extras']
    built=sp.STRtree([shape(e['footprints'][r[0]])for r in e['cityIndex']if r[6]<3.2])
    rows=[]
    evidence=[]
    def gap(pt):return tree.geometries[tree.nearest(pt)].distance(pt)
    for ref,fid,k,sub,mode,key,g in bridges:
        if g.geom_type!='LineString':continue
        a,b=Point(g.coords[0]),Point(g.coords[-1])
        before=[gap(x)for x in (a,g.interpolate(.5,normalized=True),b)]
        evidence.append([ref,fid,k,sub,round(g.length,2),round(g.intersection(water).length,2),
                         *(round(v,3)for v in before),LINKS[ref][1] if ref in LINKS else '原状保留'])
        if ref not in LINKS:continue
        feature,label,width=LINKS[ref]
        assert feature==fid
        motor=k!='path'
        deck=g.buffer(width/2,quad_segs=4,cap_style='flat')
        # The planned carriageways stop short of their centreline ends.
        # Follow the tangent to meet the actual constructed surface mesh.
        if motor:
            for pt,near in [(a,g.coords[1]),(b,g.coords[-2])]:
                v=np.array(pt.coords[0])-near
                tip=(np.array(pt.coords[0])+v/np.linalg.norm(v)*2.65)
                deck=deck.union(sp.LineString([tip,pt.coords[0]]).buffer(width/2,cap_style='flat'))
            deck=deck.buffer(.014,quad_segs=2).buffer(-.014,quad_segs=2)
        else:
            deck=g.buffer(width/2,quad_segs=4)
        assert not len(built.query(deck,predicate='intersects')),ref
        touching=sp.union_all(tree.geometries[tree.query(deck,predicate='intersects')])
        assert touching.area>0,(ref,before)
        if ref in ('1959.4','1959.10'):
            assert before[2]<.015 and water.contains(a),(ref,before)
        else:
            assert max(before[0],before[2])<.015,(ref,before)
        name=G+ref
        top=1.115 if motor else 1.013 if sub=='cycleway' else .971
        mat='road' if motor else 'cycle' if sub=='cycleway' else 'wood'
        slab(s,name,'beam',deck,.697,top-.035)
        flat(s,name,mat,deck,top)
        for sign in (-1,1):
            side=g.offset_curve(sign*(width/2-.115),quad_segs=3)
            rail=side.intersection(water.buffer(-.32)).difference(touching.buffer(.21))
            for path in sp.get_parts(rail):
                if path.geom_type!='LineString' or path.length<.55:continue
                for x,y in zip(path.coords,path.coords[1:]):
                    if math.dist(x,y)<.02:continue
                    for dh in (.12,.98):
                        s.rod(name,'Bay2 rail',(*x,top+dh),(*y,top+dh),.062,5)
                for t in np.linspace(0,path.length,math.ceil(path.length/2.8)+1):
                    xy=path.interpolate(t).coords[0]
                    s.rod(name,'Bay2 rail',(*xy,top-.04),(*xy,top+.98),.071,5)
        for t in np.arange(6,g.length,12.):
            xy=g.interpolate(t).coords[0]
            if water.contains(Point(xy)):
                s.rod(name,'Bay2 beam',(*xy,.11),(*xy,.71),.21,6)
        rows.append([ref,fid,label,round(g.length,2),round(deck.intersection(water).area,3),
                     round(deck.intersection(touching).area,3)])
    assert len(rows)==len(LINKS)
    write_csv(OUT/'全域水岸桥线.csv','图源分段 要素号 类别 子类 轴线长m 跨水长m 原起点距路m 原中点距路m 原终点距路m 本次处理',evidence)
    write_csv(OUT/'全域水岸接续.csv','图源分段 要素号 用途 轴线长m 跨水投影㎡ 接岸重叠㎡',rows)
    return dict(mapped_lines=len(evidence),repairs=len(rows))


def inspect(base):
    water=water_surface(base)
    bank=footprint(base,lambda n,m:(n,m) in TRIM or n.startswith('Landscape/Shore corrections/'))
    overlap=bank.intersection(water).area
    assert overlap<.01,overlap
    for n,m,p in indexed(base):
        if n==OCT+'Shore canopy' and m=='Bay2 stem':
            _,t,_=faces(base,p)
            assert not sp.intersects(water,sp.polygons(t)).any()
    _,routes,_=inputs()
    for ref,fid,k,sub,mode,key,g in routes:
        if ref not in LINKS:continue
        deck=footprint(base,lambda n,m:n==G+ref and m in ('Bay2 road','Bay2 cycle','Bay2 wood'))
        assert deck.buffer(.002).covers(g) and deck.intersection(water).area>.1,ref
    return dict(retreated_bank_water_m2=round(overlap,4),remaining_wet_oct_trunks=0,checked_links=len(LINKS))


def apply(doc,blob):
    base=doc,blob
    assert 'shorelineCorrections' not in doc['extras']
    WORK.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    s=Scene()
    for mat,col in dict(road='a4a9a7',cycle='a9b99e',wood='caa983',beam='938c80',rail='7c8f8d').items():
        s.mat('Bay2 '+mat,col,.07,.78)
    replace={}
    water=water_surface(base)
    _,routes,_=inputs()
    bridges=[r for r in routes if r[4]=='桥梁单列' and r[6].intersects(water)]
    stats=dict(source='OpenFreeMap 20261115_080022_pt, © OpenStreetMap contributors',
               water_m2=round(water.area,1),bridge_features_and_parts=len(bridges))
    tree,stats['before']=scan(base,water,bridges)
    stats['bank_retreat_m2']=shore(base,s,water,replace)
    stats['trees']=tree_pairs(base,water,replace)
    stats['connections']=repairs(base,s,water,tree,bridges)
    for batches in s.groups.values():
        for batch in batches.values():
            pts=np.asarray(batch.p,dtype='f').reshape(-1,3)
            ix=np.asarray(batch.i).reshape(-1,3)
            t=pts[ix].astype(float)
            good=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-8
            batch.i=array('I',ix[good].ravel())
    stats['geometry']=s.save(WORK/'shores.glb')
    result=combine(base,read_glb(WORK/'shores.glb'),replace,replace_paths=set())
    assert result[0]['extras']==doc['extras']
    stats['verification']=inspect(result)
    result[0]['extras']['shorelineCorrections']=stats
    (OUT/'全域水岸复核.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Shoreline checks',stats,flush=True)
    return result


if __name__=='__main__':
    # Standalone fixture only. The full rebuild passes the already combined
    # campus and course meshes via apply() and performs its own re-read.
    write_glb(WORK/'checked.glb',*apply(*read_glb(ROOT/'dist/repair_golf/checked.glb')))
    print(inspect(read_glb(WORK/'checked.glb')))

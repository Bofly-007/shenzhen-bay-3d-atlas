"""Re-register the Shahe cart route with public path bridges and the pond banks.

Local east/north metres, reference image control points. The imagery is not
embedded. Existing buildings, playing fields, tees and bridge axes stay intact.
"""
from pathlib import Path
from collections import Counter,defaultdict
import math,json
import numpy as np
import shapely as sp
from shapely.geometry import LineString as Line,Point,Polygon,box
from scipy.spatial import cKDTree
from atlas2_audit import ROOT,MODEL,data,shape,write_csv
from city_detail import indexed
from replace_mapped_parts import _array
from river_meadows import SOUTH as MID,NORTH
from shahe_greens import SITE as SOUTH
from yuehai_streets import surface,flat
from atlas2_sites import slab,parts
from build_directory_atlas import combine,read_glb,write_glb
from scene import Scene
from talent_park import curve

BASE=ROOT/'dist/detail_area/edition'/MODEL
OUT=ROOT/'全景建筑版/七图复核'
WORK=ROOT/'dist/repair_golf'
G='Landscape/Shahe pond survey/'
PONDS='Landscape/East bank ponds/'
N='Landscape/Riverside fairways/'
S='Landscape/Shahe course/'
LAKE='Water/Lakes and canals'
FOOT='Streets/Footways'
REFS=('https://www.arcgis.com/home/webmap/viewer.html?center=113.9557,22.5396&level=18&basemap=satellite',
      'https://www.arcgis.com/home/webmap/viewer.html?center=113.9581,22.5462&level=18&basemap=satellite')
# Six local OpenFreeMap bridge lines. The additional controls on dry land
# lengthen the very short spans to meet the approaches on both banks.
BRIDGES={
 'M1':[(917,1995.6),(920.16,1997.56),(926.23,2001.98),(939.47,2005.84),(944,2007.2)],
 'M2':[(910.1,2002),(910.78,2006.94),(916.30,2041.13),(916.9,2045)],
 'M3':[(991.4,2154.2),(992.42,2158.61),(995.18,2169.64),(996.4,2174.3)],
 'N1':[(1197,2896.1),(1199.29,2897.12),(1208.66,2900.98),(1211,2902)],
 'N2':[(1250.2,3004.3),(1252.8,3006.33),(1261.07,3012.95),(1263.7,3015)],
 'N3':[(1243,3070.3),(1245.62,3072.51),(1254.45,3079.68),(1257,3081.7)]}
# Aerial-aligned contact points at fairway edges, the clubhouse gate, practice
# hall, tennis courts, lake crossings and tee-to-tee transitions. Curves beneath
# tree cover represent inferred links. No segment is drawn through open water.
CENTRAL=[
 [(885.5,1909.1),(892,1914),(905,1935),(909,1960),(912,1984),(917,1995.6),(910.1,2002)],
 [(916.9,2045),(921,2060),(926,2083),(936,2107),(954,2143),(962,2168),(973,2185),(982,2209),(989,2233),(978,2264),(974,2294),(965,2321),(965,2347),(980,2364),(1007,2370),(1030,2368),(1051,2377)],
 [(944,2007.2),(956,2023),(963,2051),(977,2098),(990,2118),(988,2133),(991.4,2154.2)],
 [(996.4,2174.3),(1007,2197),(1019,2221),(1045,2218),(1045,2239),(1042,2263),(1046,2299),(1051,2327),(1059,2342),(1051,2352),(1051,2377)],
 [(1051,2377),(1088,2390),(1110,2400),(1136,2408),(1154,2409),(1179,2398),(1195,2390),(1210,2393),(1225,2407),(1245,2423),(1271,2439),(1291,2446)],
 [(1045,2218),(1066,2203),(1086,2193),(1098,2180),(1119,2150),(1132,2114),(1135,2070),(1143,2036),(1126,2001),(1099,1957),(1097,1920),(1088,1901)],
 [(1132,2114),(1161,2158),(1188,2190),(1200,2228),(1241,2238),(1273,2257),(1302,2275),(1310,2305),(1311,2346)],
 [(1291,2446),(1286,2471),(1288,2517),(1299,2548),(1271,2553),(1248,2568),(1224,2577),(1210,2599),(1195,2603),(1168,2596),(1151,2603)],
]
# The north course is cropped at y=3100. Three bridge lines were previously
# emitted as disconnected flat strips just above the water.
NORTHERN=[
 [(1039,3100),(1033,3047),(1016,2998),(1012,2937),(1020,2862),(1038,2813),(1057,2796),(1090,2807),(1124,2825),
  (1171,2816),(1226,2818),(1288,2836),(1342,2883),(1365,2922),(1385,3000),(1391,3100)],
 [(1124,2825),(1129,2855),(1153,2874),(1177,2884),(1197,2896.1)],
 [(1211,2902),(1210,2915),(1194,2936),(1197,2950),(1227,2978),(1250.2,3004.3)],
 [(1250.2,3004.3),(1242,3021),(1240,3052),(1243,3070.3)],
 [(1263.7,3015),(1283,3047),(1277,3066),(1257,3081.7),(1256,3100)]]
COLORS={'route':'bdb6a1','border':'8d907c','deck':'b8926b','beam':'726962',
        'edge':'d4c5a9','cap':'b0a189','railing':'706d5f','sod':'88a86a',
        'water':'84b7b4','bank':'9ca86c','sand':'ceb98e','joint':'846e56'}


def geometry():
    d=data('osm/district-refined.json.gz')
    water=surface(d,'pond',(455,475,1460,3100))
    # A small basin was expanded into a triangular corner across the path.
    # The registered image shows rounded vegetated margins, and a clear dry
    # through-route on the south (370 m north of bridge M1).
    old=next(p for p in parts(water) if p.contains(Point(1018,2400)))
    new=Polygon([(1006,2394),(1008,2405),(1015,2411),(1029,2410),
                 (1035,2412),(1034,2404),(1030,2396),(1022,2390),(1011,2391)])
    new=new.buffer(2.1,quad_segs=5).buffer(-1.36,quad_segs=5).intersection(old)
    return water.difference(old).union(new),old,new


def routes():
    out={}
    for kind,chains in [('M',CENTRAL),('N',NORTHERN)]:
        for j,chain in enumerate(chains,1):
            out[kind+str(j).zfill(2)]=curve(chain,1.3)
    return out


def strip(s,group,mat,a,b,c,d):
    s.mesh(group,'Bay2 '+mat,[a,b,c,d],[(0,1,2,3)])


def bridge(s,key,controls,water):
    g=G+'Bridges/'+key
    line=Line(controls)
    length=line.length
    n=math.ceil(length/.82)
    width=1.65
    hump=min(.5,.018*length)
    def at(i,d=0,dz=0):
        t=i/n
        q=line.interpolate(t,normalized=True)
        u,v=(line.interpolate(max(0,t-.018),normalized=True),line.interpolate(min(1,t+.018),normalized=True))
        scale=d/math.hypot(v.x-u.x,v.y-u.y)
        return (q.x-(v.y-u.y)*scale,q.y+(v.x-u.x)*scale,1.03+hump*math.sin(t*math.pi)**2+dz)
    tops=[]
    for i in range(n):
        a,b,c,d=at(i,-width),at(i+1,-width),at(i+1,width),at(i,width)
        strip(s,g,'deck',a,b,c,d)
        tops.append(Polygon([q[:2]for q in (a,b,c,d)]))
        strip(s,g,'beam',at(i,width,-.16),at(i+1,width,-.16),at(i+1,-width,-.16),at(i,-width,-.16))
        if i:
            s.rod(g,'Bay2 joint',at(i,-width,.005),at(i,width,.005),.016,4)
        for sign in (-1,1):
            k=sign*width
            strip(s,g,'beam',at(i,k),at(i+1,k),at(i+1,k,-.16),at(i,k,-.16))
            s.rod(g,'Bay2 edge',at(i,k,.03),at(i+1,k,.03),.075,5)
            for z in (.44,.94):s.rod(g,'Bay2 railing',at(i,k,z),at(i+1,k,z),.046,5)
            if i%2==0:s.rod(g,'Bay2 beam',at(i,k),at(i,k,.95),.065,5)
    for i in (0,n):
        for k in (-width,width):
            s.rod(g,'Bay2 beam',at(i,k),at(i,k,.95),.07,5)
    for j in range(1,math.ceil(length/8)):
        i=round(j*n/math.ceil(length/8))
        s.rod(g,'Bay2 beam',at(i,-1.55,-.25),at(i,1.55,-.25),.16,5)
        for k in (-1.15,1.15):
            a,b,z=at(i,k,-.24)
            s.rod(g,'Bay2 cap',(a,b,.04),(a,b,z),.17,6)
    footprint=sp.union_all(tops)
    assert footprint.intersection(water).area>1,key
    return footprint


def triangles(base,p):
    v=_array(*base,p['attributes']['POSITION'])
    ix=_array(*base,p['indices']).reshape(-1,3)
    return ix,v[ix][:,:,[0,2]]*[1,-1]


def replace_surfaces(s,base,old,new,replace):
    zones=sp.union_all([Line(q).buffer(3.3)for q in BRIDGES.values()])
    # The legacy footway layer stores the bridge centrelines as independent
    # flat strips at +.89 m. Keep neighbouring land triangles untouched.
    stats=Counter()
    for name,mat,p in indexed(base):
        ai=p['indices']
        if (name==PONDS+'Grass' and mat in ('Bay2 basalt','Bay2 paver')) or (
                name==N+'Practice' and mat in ('Bay2 riverEdge','Bay2 riverPaving')):
            replace[ai]=b''
        elif name==FOOT and mat=='Park footpaths':
            ix,t=triangles(base,p)
            mask=sp.contains_xy(zones,*t.mean(axis=1).T)
            faces=sp.polygons(t[mask])
            assert sp.area(sp.union_all(faces).difference(zones))<.005
            replace[ai]=ix[~mask].tobytes()
            stats['legacy_bridge_fragments']=len(sp.get_parts(sp.union_all(faces)))
            assert stats['legacy_bridge_fragments']==6
        elif name==LAKE and mat=='Lake water':
            ix,t=triangles(base,p)
            mask=sp.contains_xy(old,*t.mean(axis=1).T)
            assert sp.union_all(sp.polygons(t[mask])).symmetric_difference(old).area<.03
            replace[ai]=ix[~mask].tobytes()
    flat(s,G+'Shore','water',new,.60)
    flat(s,G+'Shore','sod',old.buffer(.65).difference(new),.61)
    return stats


def trees(base,barrier,replace):
    """Filter original pairs by actual mesh contents. Trim only stems on
    rebuilt routes, including in the source model's grouped canopies."""
    stats={}
    for group in (PONDS+'Tree belts',N+'Shelter belts'):
        crowns=[]; stems=[]
        for name,mat,p in indexed(base):
            if name!=group:continue
            trunk=mat in ('Bay2 stem','Bay2 twig')
            n=((6 if trunk else 20) if name.startswith(N) else (20 if trunk else 54))
            ix=_array(*base,p['indices']).reshape(-1,n*3)
            v=_array(*base,p['attributes']['POSITION'])[ix]
            (stems if trunk else crowns).append((p['indices'],ix,v.mean(1)[:,[0,2]]*[1,-1]))
        assert len(stems)==1
        key,ix,xy=stems[0]
        tree=cKDTree(xy)
        bad=sp.contains_xy(barrier,*xy.T)
        replace[key]=ix[~bad].tobytes()
        links=[]
        for aid,indices,centres in crowns:
            d,ids=tree.query(centres)
            assert d.max()<.12
            links.extend(ids)
            replace[aid]=indices[~bad[ids]].tobytes()
        assert len(links)==len(set(links))==len(xy)
        stats[group]={'previous':len(xy),'conflicts_resolved':int(bad.sum()),'retained':int((~bad).sum())}
    return stats


def pave(s,water,base):
    roads=surface(data('osm/district-refined.json.gz'),'road',(455,475,1460,3100))
    axes=routes()
    allground=[]
    group_stats={}
    decks={k:bridge(s,k,v,water)for k,v in BRIDGES.items()}
    for section,site in [('M',MID),('N',NORTH)]:
        pads=[]
        for k,chain in BRIDGES.items():
            if not k.startswith(section):continue
            for q in [chain[0],chain[-1]]:
                pad=Point(q).buffer(2.66,quad_segs=8)
                assert not pad.intersects(water)
                pads.append(pad)
        full=sp.union_all([g.buffer(1.69,quad_segs=4) for k,g in axes.items()if k.startswith(section)]+pads)
        full=full.intersection(box(490,1800,1450,3100))
        # The alignment is checked before trimming, to prevent clipped stubs
        # like those in the previous golf model.
        assert not full.intersects(water),full.intersection(water).bounds
        total=sp.union_all([*decks.values()]).intersection(site)
        combined=full.union(total)
        assert len(list(parts(combined)))==1,(section,[(round(p.area),p.bounds)for p in parts(combined)])
        land=full.difference(total)
        groups=G+section
        flat(s,groups,'border',land,.966)
        # Model the supporting curb as well as the upper face, including
        # approaches beneath the ends of the deck.
        for q in parts(land):
            for ring in (q.exterior,*q.interiors):
                for a,b in zip(ring.coords,ring.coords[1:]):
                    if math.dist(a,b)>.002:
                        strip(s,groups,'cap',(*a,.16),(*b,.16),(*b,.966),(*a,.966))
        flat(s,groups,'route',combined.buffer(-.19,quad_segs=3).difference(total),1.03)
        allground.append(land)
        group_stats[section]={'ground_m2':round(land.area,1),'length_m':round(sum(g.length for k,g in axes.items()if k.startswith(section)),1)}
    return sp.union_all(allground),sp.union_all(list(decks.values())),group_stats


def flat_parts(base,cls):
    faces=[]
    for name,mat,p in indexed(base):
        if cls(name,mat):
            _,t=triangles(base,p)
            faces.append(t)
    assert faces,'Missing layer'
    return sp.union_all(sp.polygons(np.concatenate(faces)))


def inspect(base):
    from shahe_paths import BRIDGES as south_bridges
    w=flat_parts(base,lambda n,m:m in ('Lake water','Bay2 water') and n in (LAKE,G+'Shore'))
    raw=flat_parts(base,lambda n,m:n==FOOT and m=='Park footpaths')
    old=flat_parts(base,lambda n,m:n==S+'Cart paths' and m=='Bay2 cartBorder')
    land=flat_parts(base,lambda n,m:n in (G+'M',G+'N') and m=='Bay2 border')
    shell=flat_parts(base,lambda n,m:n in (G+'M',G+'N') and m=='Bay2 route')
    rows=[]
    for key,route in {**BRIDGES,**{label:[a,b]for label,a,b in south_bridges}}.items():
        if key in BRIDGES:
            deck=flat_parts(base,lambda n,m:n==G+'Bridges/'+key and m=='Bay2 deck')
            pavement=shell
        else:
            deck=flat_parts(base,lambda n,m:n==S+key and m=='Bay2 cartPlank')
            pavement=old
        gaps=[Point(p).distance(pavement)for p in (route[0],route[-1])]
        wet=deck.intersection(w).area
        assert max(gaps)<.012 and wet>1,(key,gaps,wet)
        rows.append([key,*route[0],*route[-1],round(Line(route).length,2),round(wet,2),*(round(v,4)for v in gaps)])
    assert len(rows)==8
    write_csv(OUT/'球场八桥复验.csv','桥编号 起东m 起北m 终东m 终北m 轴长m 跨水投影㎡ 起点至路面m 终点至路面m',rows)
    overlay=raw.intersection(sp.union_all([SOUTH,MID,NORTH])).intersection(w).area
    dry=(land.union(old)).intersection(w).area
    assert max(dry,overlay)<.005,(dry,overlay)
    for section in ('M','N'):
        joined=flat_parts(base,lambda n,m:(n==G+section and m=='Bay2 route')or
                          (n.startswith(G+'Bridges/'+section) and m=='Bay2 deck'))
        assert len([p for p in parts(joined.buffer(.002))if p.area>1])==1,section
    return {'tested_bridges':len(rows),'legacy_footway_water_m2':round(overlay,4),'cart_path_water_m2':round(dry,4),
            'centre_and_north_deck_networks':'one connected surface per course within 2 mm'}


def apply(doc,blob):
    base=doc,blob
    assert 'shahePondRepair' not in doc['extras']
    WORK.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    scene=Scene()
    for name,color in COLORS.items():scene.mat('Bay2 '+name,color,.015,.83)
    replace={}
    water,old,new=geometry()
    stats=dict(replace_surfaces(scene,base,old,new,replace))
    land,decks,stats['paths']=pave(scene,water,base)
    stats['trees']=trees(base,land.union(decks).buffer(.76),replace)
    stats['pond_change_m2']=[round(p.area,1)for p in (old,new)]
    stats['source']=REFS
    stats['controls']='OpenFreeMap 20261115_080022_pt 5834437110 and 5641727050, © OpenStreetMap contributors. Estimated approaches, vegetation and deck dimensions.'
    for batches in scene.groups.values():
        for batch in batches.values():
            from array import array
            pts=np.asarray(batch.p,dtype='f').reshape(-1,3)
            ix=np.asarray(batch.i).reshape(-1,3)
            t=pts[ix].astype(float)
            good=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-8
            batch.i=array('I',ix[good].ravel())
    stats['geometry']=scene.save(WORK/'golf.glb')
    result=combine(base,read_glb(WORK/'golf.glb'),replace,replace_paths={PONDS+'Island crossings'})
    assert result[0]['extras']==doc['extras']
    stats['verification']=inspect(result)
    result[0]['extras']['shahePondRepair']=stats
    (OUT/'球场复核.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Golf result',stats,flush=True)
    return result


if __name__=='__main__':
    write_glb(WORK/'checked.glb',*apply(*read_glb(BASE)))
    print(inspect(read_glb(WORK/'checked.glb')))

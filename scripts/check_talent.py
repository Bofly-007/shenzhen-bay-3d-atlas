"""Post-export checks and a fresh index of historical inspection points."""
import csv
import json
import numpy as np
import shapely as sp
from atlas2_audit import meshes, shape, read_glb, write_csv, data
from build_talent import OUT, REPORT, MODEL
from talent_park import LAND,BRIDGES
from yuehai_streets import surface

def main():
    doc,blob=read_glb(OUT/MODEL)
    e=doc['extras']
    info=e['talentReview']
    rows={r[0]:r for r in e['cityIndex']}
    plans={k:shape(e['footprints'][k]) for k in rows}
    assert len(rows)==len(e['evidenceGrades'])==5590
    assert info['named']==sum(bool(r[1]) for r in rows.values())
    assert all(r[0] in e['metrics'] for r in rows.values())
    # Derive actual surfaces from indexed exported geometry. Pier and guard
    # edges are excluded when comparing the paths and the bridge deck.
    decks=[];landings=[];path=[];groups=set();triangles=0
    for name,v,f in meshes(doc,blob):
        groups.add(name)
        triangles+=len(f)
        if name.startswith(BRIDGES) and name.endswith('/Deck'):decks.extend(v[f])
        if name==LAND+'/Abutments':
            sel=v[f];landings.extend(sel[np.isclose(sel[:,:,1],1.72,atol=.0001).all(1)])
        if name==LAND+'/Running loop':
            sel=v[f];path.extend(sel[np.isclose(sel[:,:,1],1.7,atol=.0001).all(1)])
    missing=[g for g in e['revisionProjects'].values() if g.startswith(('Buildings/Atlas surveyed','Landscape/Talent lakeside','Landmarks/Window of')) and g not in groups and not any(n.startswith(g+'/')for n in groups)]
    assert not missing,missing
    def footprint(faces):
        return sp.union_all(sp.polygons(np.asarray(faces,dtype=float)[:,:,[0,2]]*[1,-1]))
    deck=footprint(decks);pad=footprint(landings);track=footprint(path)
    errors=[]
    for x,y,z in info['landings']:
        p=sp.Point(x,y)
        err=max(p.distance(deck),p.distance(pad))
        errors.append(round(err,6))
    assert max(errors)<.001,errors
    buildings=sp.union_all([p for p in plans.values() if p.intersects(sp.box(*track.bounds))])
    d=data('osm/district-refined.json.gz')
    lanes=surface(d,'road',track.bounds).union(surface(d,'viaduct',track.bounds))
    stats={'triangles':triangles,'landing_gaps_m':errors,'track_building_m2':round(track.intersection(buildings).area,4),
           'track_lane_m2':round(track.intersection(lanes).area,4),
           'remaining_unnamed':{str(h):sum(not r[1] and r[5]-r[6]>=h for r in rows.values()) for h in (80,100,150,200)}}
    assert stats['track_building_m2']==stats['track_lane_m2']==0,stats
    points=[]
    for q in e['openParcels']:
        xy=sp.Point(q['e'],q['n'])
        ids=[k for k,p in plans.items() if p.contains(xy)]
        points.append([q['id'],q['e'],q['n'],q['cover'],' '.join(ids),
                       q.get('review','尚待核实，代表点不足以判定用地')])
    assert len(points)==409
    write_csv(REPORT/'历史候选点对照.csv','编号 东m 北m 原地表信号 当前投影包含此点的部件含方案 判断',points)
    roadrows=[]
    for file in ['道路独立投影','标线待核']:
        with (OUT/'粤海复核'/(file+'.csv')).open(encoding='utf-8-sig') as f:
            for i,r in enumerate(list(csv.reader(f))[1:],1):
                if file=='标线待核':
                    x,y=map(int,r[:2]);bounds=(x,y,x+25,y+25)
                else:bounds=tuple(map(float,r[1:5]))
                box=sp.box(*bounds)
                areas=[round(surface(d,k,bounds).area,1) for k in ('road','viaduct','path')]
                ids=' '.join(k for k,p in plans.items() if box.contains(p.centroid)) if file=='标线待核' else ''
                roadrows.append([file,i,*bounds,*areas,ids,'矩形局部统计，需核实层级与连通性'])
    assert len(roadrows)==36
    write_csv(REPORT/'路网候选对照.csv','来源 顺序 西m 南m 东m 北m 车行面㎡ 高架面㎡ 步道面㎡ 标线网格内中心编号 结论',roadrows)
    (REPORT/'导出模型核验.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
    print(stats)
if __name__=='__main__':main()

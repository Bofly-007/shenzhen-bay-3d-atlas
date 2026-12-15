"""Build the two photographed neighbourhoods on top of the previous offline release."""
import csv,hashlib,io,json
from collections import Counter
from atlas2_audit import ROOT,MODEL,data,meshes,write_csv
from build_directory_atlas import combine,read_glb,write_glb,register
from build_atlas2 import TABLES,verify
from build_sites import baseline,previous,scene,trim,links,OUT
from replace_mapped_parts import _array
import houhai_channel,houhai_school,yuehai_schools,yuehai_homes

PRIOR='c168b0a'
DIGEST='ce4713d9069edd6edb59eca2a589a82d60456955746b20384a4a9b0b0bcb543c'
REPORT=OUT/'后海与粤海街坊复核'
WORK=ROOT/'dist/neighbourhoods'
LAYERS={'channel':houhai_channel,'south':houhai_school,'sports':yuehai_schools,'homes':yuehai_homes}


def merge_indices(base,patches,addition):
    # Several blocks share a single map-sector primitive. Keep a face only
    # if every intervention retains it. Validate each removal independently.
    for a,buf in addition.items():
        if a in patches:
            ix=_array(*base,a).reshape(-1,3)
            orig=Counter(map(bytes,ix))
            kept=orig.copy()
            for part in (patches[a],buf):
                import numpy as np
                mask=Counter(map(bytes,np.frombuffer(part,dtype=ix.dtype).reshape(-1,3)))
                assert not mask-orig
                cut=orig-mask
                assert not cut-kept,'same map face replaced twice'
                kept.subtract(cut)
            out=bytearray()
            for row in map(bytes,ix):
                if kept[row]:
                    out.extend(row)
                    kept[row]-=1
            buf=bytes(out)
        patches[a]=buf


def catalogue(doc,notes,stats,ref=PRIOR,report_dir=REPORT):
    e=doc['extras']
    new=[v for layer in notes for v in stats[layer].pop('entries',[])]
    extra=register(e,new)
    rows={r[0]:r for r in e['cityIndex']}
    report=[]
    paths={}
    use={'B1444':'商业','B1399':'商业','B2389':'住宅','B2414':'住宅','B2449':'住宅'}
    for area,batch in notes.items():
        layer=stats[area]
        for k,(site,note) in batch.items():
            assert k not in paths,k
            row=rows[k]
            details=e['metrics'][k]
            if k in layer.get('heights',{}) and row[5]!=layer['heights'][k]:
                details[3]='底图原值 '+str(row[5])+' 米，参照航片与邻楼比例估高，未实测'
                row[5]=layer['heights'][k]
            if k in layer.get('height_notes',{}):details[3]=layer['height_notes'][k]
            if k in layer.get('names',{}):row[1]=layer['names'][k]
            if k in use:row[2]=use[k]
            row[11:13]=[layer.get('basis','地图与航片参考建模'),note]
            details[4:6]=[layer.get('roof_note','屋面、立面分格和绿化依航片估绘'),note]
            paths[k]=layer['groups'][k]
            e['revisionProjects'][k]=paths[k]
            src=links(e['revisionSources'].get(k,''),layer['sources'][k])
            e['revisionSources'][k]=src
            e['evidenceGrades'][k]='航片与底图 · 局部估绘'
            report.append([k,row[1],site,row[5],details[3],note,src])
    for i,name in enumerate(TABLES):
        table=list(csv.reader(io.StringIO(previous(name,ref).decode('utf-8-sig'))))
        table.extend(extra[i])
        for r in table[1:]:
            k=r[0]
            if k not in paths:continue
            r[1],r[5]=rows[k][1],str(rows[k][5])
            if i:r[7:10]=e['metrics'][k][3:]
            else:
                if k in use:r[2]='apartments' if use[k]=='住宅' else 'retail'
                r[11:13]=rows[k][11:13]
                r[13]=links(r[13],e['revisionSources'][k])
                r[14]=paths[k]
        with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(table)
    write_csv(report_dir/'部件复核.csv','编号 名称 片区 主体标高m 高度依据 改动与限制 参考',report)
    stats.update(inventory=len(rows),named=sum(bool(r[1]) for r in rows.values()),added=len(new),
                 parts={k:len(v) for k,v in notes.items()},total=len(paths))
    return paths


def build(ref=PRIOR,digest=DIGEST,work=WORK,report=REPORT,layers=LAYERS,park=None):
    work.mkdir(exist_ok=True,parents=True)
    report.mkdir(exist_ok=True)
    base,plans,rows=baseline(ref,digest)
    d=data('osm/district-refined.json.gz')
    s=scene()
    groups,stats,replace,skip={},{},{},set()
    for area,module in layers.items():
        local={}
        groups[area],stats[area]=module.build(s,base,d,plans,rows,local,skip)
        merge_indices(base,replace,local)
        print(area,len(groups[area]),flush=True)
    if park:
        stats['park']=park.build(s,base,d,plans,rows,replace,skip)
    selected=set().union(*(set(v) for v in groups.values()))
    original=('4283025','07d36ac3380293e67f226e970948e8190a02a8190b35dc7bc3192706e2c8ead8') if park else None
    stats['trim']=trim(base,plans,rows,replace,selected,original)
    stats['increment']=s.save(work/'blocks.glb')
    print(stats['increment'],flush=True)
    doc,blob=combine(base,read_glb(work/'blocks.glb'),replace,replace_paths=skip)
    paths=catalogue(doc,groups,stats,ref,report)
    doc['extras']['courtsReview' if park else 'neighbourhoodReview']=stats
    index={r[0]:r for r in doc['extras']['cityIndex']}
    by_path={p:k for k,p in paths.items()}
    tops={}
    for path,v,f in meshes(doc,blob):
        while path:
            if path in by_path:
                k=by_path[path]
                tops[k]=max(tops.get(k,0),float(v[f,1].max()))
                break
            path=path.rpartition('/')[0]
    assert tops.keys()==paths.keys(),set(paths)-tops.keys()
    conflicts=[(k,round(h,2),index[k][5]) for k,h in tops.items() if abs(h-index[k][5])>.06]
    assert not conflicts,conflicts
    assert len(index)==5598+stats['added'] and len(doc['extras']['openParcels'])==409
    verify(doc,blob,OUT)
    write_glb(OUT/MODEL,doc,blob)
    verify(*read_glb(OUT/MODEL),OUT)
    (report/'检查结果.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    print('Model',stats['total'],hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())


if __name__=='__main__':build()

"""Independently verify the two exported atlas editions. Requires NumPy only."""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import base64
import csv
import json
import mmap
import struct
import zlib

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
PREVIOUS=ROOT/'dist/future/edition'
CURRENT=ROOT/'dist/detail_area/edition'
OUT=ROOT/'全景建筑版/精细复核'
MODEL='深圳湾_全景建筑'
COCOON='Landmarks/Shenzhen Bay Sports Center'
METHODS=('面积分档估高','原底图一般渲染值')
TYPES={'residential':('住宅',),'commercial':('商业办公',),'unknown':('地图建筑',),
       'education':('校园建筑',),'office':('写字楼',),'retail':('商业','商业建筑'),
       'industrial':('工业建筑',),'healthcare':('医疗建筑',),'civic':('公共建筑',),
       'transport':('交通建筑',),'apartments':('住宅',),'hotel':('酒店',),'sports':('体育建筑',)}
KIND={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}
DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}


def require(test,issue):
    if not test:raise ValueError(issue)


def report(name,columns,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(columns.split())
        w.writerows(rows)


def offline(path):
    # Keep gzip and Base64 boundaries explicit. Hash the inflated GLB stream.
    digest=sha256()
    decoder=zlib.decompressobj(wbits=31)
    n=0
    with path.open('rb')as fp,mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ)as raw:
        tag=raw.find(b'<script id="model-data"')
        require(tag>=0,path)
        start=raw.find(b'>',tag)+1
        end=raw.find(b'</script>',start)
        require(end>start>0 and raw.find(b'<script id="model-data"',end)<0,path)
        tail=b''
        for k in range(start,end,1024*1024):
            data=tail+b''.join(raw[k:min(end,k+1024*1024)].split())
            cut=len(data)//4*4
            chunk=decoder.decompress(base64.b64decode(data[:cut],validate=True))
            tail=data[cut:]
            digest.update(chunk)
            n+=len(chunk)
        rawtail=decoder.flush()
        digest.update(rawtail)
        n+=len(rawtail)
        require(decoder.eof and not decoder.unused_data and not tail,'truncated or extra model-data')
        return {'file_sha256':sha256(raw).hexdigest(),'embedded_glb_sha256':digest.hexdigest(),'embedded_bytes':n}


def read_table(path):
    with path.open(encoding='utf-8-sig',newline='')as fp:
        header,*rows=csv.reader(fp)
    table={row[0]:row for row in rows}
    require(len(table)==len(rows) and all(len(row)==len(header) for row in rows),path)
    return table


def check_directory(folder,extras):
    ids={r[0]:r for r in extras['cityIndex']}
    metrics=extras['metrics']
    parts=read_table(folder/'建筑部件清单.csv')
    dims=read_table(folder/'逐栋尺寸与依据.csv')
    require(len(ids)==len(extras['cityIndex']) and ids.keys()==metrics.keys()==extras['footprints'].keys()==parts.keys()==dims.keys(),'directory ID mismatch')
    by_method=Counter()
    fallback={}
    for k,row in ids.items():
        p,d,m=parts[k],dims[k],metrics[k]
        require(p[:2]==row[:2] and (p[2]==row[2] or row[2] in TYPES.get(p[2],())),(k,p[0:3],row[0:3]))
        require([float(x) for x in p[3:11]]==row[3:11] and p[11:13]==row[11:13],(k,'inventory fields'))
        require(d[:2]==row[:2] and [float(x)for x in d[2:7]]==[*m[:3],*row[5:7]] and d[7:]==m[3:],(k,'dimension fields'))
        by_method[d[7]]+=1
        if d[7] in METHODS:
            fallback[k]=[k,row[1],row[2],row[3],row[4],row[5],row[6],*d[2:5],d[7],row[11],p[13],p[14]]
    return {'items':len(ids),'methods':{k:by_method[k]for k in METHODS},'other_methods':len(ids)-len(fallback),
            'fallback_items':len(fallback),'named_fallback':sum(bool(r[1])for r in fallback.values())},fallback


def arrays(doc,raw,offset,key):
    acc=doc['accessors'][key]
    view=doc['bufferViews'][acc['bufferView']]
    require(view['buffer']==0 and 'sparse' not in acc,('unexpected accessor',key))
    dtype=np.dtype(KIND[acc['componentType']])
    n=acc['count']
    width=DIM[acc['type']]
    stride=view.get('byteStride',width*dtype.itemsize)
    start=acc.get('byteOffset',0)
    require(n>0 and start>=0 and stride>=width*dtype.itemsize and
            start+(n-1)*stride+width*dtype.itemsize<=view['byteLength'],('out of view',key))
    return np.ndarray((n,width),dtype=dtype,buffer=raw,offset=offset+view.get('byteOffset',0)+start,
                      strides=(stride,dtype.itemsize))


def graph(doc):
    links={}
    visited=set()
    def visit(i,path):
        node=doc['nodes'][i]
        require(i not in visited,('duplicate node',i))
        visited.add(i)
        require(not set(node).intersection(('matrix','rotation','translation','scale','skin','weights')),('nonidentity transform',i))
        full=path+node['name']
        if 'mesh' in node:
            m=node['mesh']
            require(m not in links,('repeated mesh',m))
            links[m]=full
        for j in node.get('children',[]):visit(j,full+'/')
    for i in doc['scenes'][doc['scene']]['nodes']:visit(i,'')
    require(len(visited)==len(doc['nodes']) and set(links)==set(range(len(doc['meshes']))),'unreachable node or mesh')
    return links


def collect(doc,raw,offset,edition):
    links=graph(doc)
    by_layer=defaultdict(Counter)
    cocoon={}
    details=[]
    degenerate=Counter()
    for m,mesh in enumerate(doc['meshes']):
        path=links[m]
        require(path==mesh['name'],(path,mesh['name']))
        layer=path.split('/')[0]
        total=by_layer[layer]
        total['meshes']+=1
        for j,p in enumerate(mesh['primitives']):
            require(p.get('mode',4)==4 and 'targets' not in p,(path,j,'non-triangles'))
            index=arrays(doc,raw,offset,p['indices'])
            require(index.shape[1]==1 and index.dtype.kind=='u' and len(index)%3==0,(path,j,'indices'))
            f=index.reshape(-1,3)
            digest=sha256()
            attributes={}
            for name,i in [('INDEX',p['indices']),*sorted(p['attributes'].items())]:
                a=arrays(doc,raw,offset,i)
                require(np.isfinite(a).all(),(path,j,name,'nonfinite'))
                attributes[name]=a
                digest.update(f'{name}/{a.dtype.str}/{a.shape}/'.encode())
                digest.update(np.ascontiguousarray(a))
            v=attributes['POSITION']
            require(v.shape[1]==3 and all(len(arr)==len(v)for k,arr in attributes.items()if k!='INDEX'),(path,j,'vertex count'))
            lower,upper=int(f.min()),int(f.max())
            require(0<=lower<=upper<len(v),(path,j,'out of range',upper,len(v)))
            lo,hi=v.min(0),v.max(0)
            acc=doc['accessors'][p['attributes']['POSITION']]
            bounds_ok=np.allclose(lo,acc['min'],rtol=0,atol=.0002) and np.allclose(hi,acc['max'],rtol=0,atol=.0002)
            zeros=tiny=duplicates=0
            for start in range(0,len(f),100000):
                ix=f[start:start+100000]
                xyz=v[ix].astype('float64')
                cross=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
                area2=np.einsum('ij,ij->i',cross,cross)
                bad=area2==0
                zeros+=int(bad.sum())
                tiny+=int(((area2>0)&(area2<4e-12)).sum())
                duplicates+=int(((ix[:,0]==ix[:,1])|(ix[:,1]==ix[:,2])|(ix[:,2]==ix[:,0])).sum())
                for tri in xyz[bad]:
                    sig=sha256(tri.tobytes()).hexdigest()
                    degenerate[(path,sig)]+=1
            total.update(primitives=1,vertices=len(v),triangles=len(f),zero_area=zeros,
                         tiny_nonzero=tiny,duplicate_indices=duplicates,bounds_mismatch=int(not bounds_ok))
            sha=digest.hexdigest()
            if path==COCOON or path.startswith(COCOON+'/'):
                cocoon[(path,j)]=(sha,len(v),len(f))
            details.append([edition,layer,path,m,j,doc['materials'][p['material']]['name'],len(v),len(f),lower,upper,
                            *[round(float(x),5)for x in (*lo,*hi)],'一致' if bounds_ok else '不同',zeros,tiny,duplicates,sha])
    require(len(cocoon)>0,'empty cocoon')
    return dict(by_layer),details,degenerate,cocoon


def inspect(folder,edition):
    model=folder/(MODEL+'.glb')
    html=offline(folder/(MODEL+'.html'))
    with model.open('rb')as fp,mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ)as raw:
        magic,version,size,n,tag=struct.unpack_from('<4sIII4s',raw,0)
        require((magic,version,size,tag)==(b'glTF',2,len(raw),b'JSON'),'GLB header')
        doc=json.loads(raw[20:20+n])
        length,kind=struct.unpack_from('<I4s',raw,20+n)
        start=28+n
        require(kind==b'BIN\0' and start+length==size and len(doc['buffers'])==1 and
                0<=length-doc['buffers'][0]['byteLength']<=3,'invalid BIN')
        for v in doc['bufferViews']:
            require(0<=v.get('byteOffset',0)<length and v.get('byteOffset',0)+v['byteLength']<=length,'invalid bufferView')
        modelhash=sha256(raw).hexdigest()
        require((modelhash,size)==(html['embedded_glb_sha256'],html['embedded_bytes']),'HTML and GLB differ')
        tables,fallback=check_directory(folder,doc['extras'])
        layers,details,bad,cocoon=collect(doc,raw,start,edition)
        totals=dict(sum(layers.values(),Counter()))
        for name in ('zero_area','tiny_nonzero','duplicate_indices','bounds_mismatch'):
            totals.setdefault(name,0)
        result={'glb_sha256':modelhash,'glb_bytes':size,'html':html,'html_matches':True,
                'directory':tables,'totals':totals,'layers':layers}
    print(edition,totals,tables,flush=True)
    return result,details,bad,cocoon,fallback


def write_readme(result):
    old,new=result['previous'],result['current']
    n=new['directory']
    c=result['sports_center']
    layers=[]
    for name,part in new['layers'].items():
        layers.append(f"| {name} | {part['meshes']:,} | {part['primitives']:,} | {part['triangles']:,} | {part['zero_area']:,} | {part['tiny_nonzero']:,} |")
    text=[
        '# 离线网页与几何独立复验',
        '',
        '[逐图元校验](导出图元逐项校验.csv) · [春茧对照](春茧几何逐项对照.csv) · [两类估高清单](两类估高待核部件.csv) · [完整统计](成品独立复验.json)',
        '',
        '新旧两个版本均从离线网页解出完整 GLB，按字节数和 SHA-256 分别与各自的外置模型匹配。两张 CSV 中的部件编号与模型内的目录、占地边界索引及尺寸索引一致。数值字段按数值比较，底图类别英文代码按项目中文名称比对。',
        '',
        f"本版 GLB 的 SHA-256 为 `{new['glb_sha256']}`。原版为 `{old['glb_sha256']}`。",
        '',
        '## 春茧几何',
        '',
        f"对照 `{c['path']}` 节点及其所有子网格。{c['meshes']} 个网格、{c['primitives']} 个图元、{c['triangles']:,} 个三角面，原始索引和每项顶点属性的逐图元摘要完全一致。两个版本的节点均没有变换矩阵。该对照仅针对这组几何，场外道路、绿化、灯光与材质不在同一性断言范围内。",
        '',
        '## 本版导出网格',
        '',
        '| 图层 | 网格数 | 图元数 | 三角数 | 零面积 | 非零但小于 1 平方毫米 |',
        '| --- | ---: | ---: | ---: | ---: | ---: |',
        *layers,
        '',
        f"逐一检查索引范围、属性长度、坐标有限性和导出范围。发现 {new['totals']['bounds_mismatch']} 项坐标范围不符、{new['totals']['duplicate_indices']} 个三角面存在重复索引。逐图元清单中的 X、Y、Z 分别向东、向上、向南，单位为米。",
        '',
        f"将导出的浮点坐标转为双精度后求三角形面积。本版有 {new['totals']['zero_area']} 个零面积三角面，原版有 {old['totals']['zero_area']} 个。按网格路径与有序三角形坐标匹配，新增 {result['zero_area_added']} 个、减少 {result['zero_area_removed']} 个。其余非零小面单独计数，不能据此判定模型穿插或实际工程质量。",
        '',
        '## 仍按面积或原底图估高的部件',
        '',
        f"本版 {n['items']:,} 条部件记录中，{n['methods']['面积分档估高']:,} 条为面积分档估高，{n['methods']['原底图一般渲染值']:,} 条为原底图一般渲染值。合计 {n['fallback_items']:,} 条，占 {100*n['fallback_items']/n['items']:.1f}%。清单仅筛选高度口径与这两个名称完全一致的记录。其他高度口径仍含层数换算、影像估读等。一个建筑可能有多条部件记录，这些数字不能解释为独立楼栋数量或实测比例。"
    ]
    (OUT/'成品独立复验说明.md').write_text('\n'.join(text)+'\n',encoding='utf8')


def validate(previous=PREVIOUS,current=CURRENT):
    old,base,oldzero,a,old_height=inspect(previous,'原版')
    new,rows,newzero,b,estimates=inspect(current,'本版')
    require(a==b,'The exported sports center geometry has changed')
    digest=sha256(json.dumps(sorted(a.items()),ensure_ascii=False).encode()).hexdigest()
    summary={'previous':old,'current':new,'sports_center':{'path':COCOON,'identical':True,
        'primitives':len(a),'meshes':len(set(k[0]for k in a)),
        'triangles':sum(v[2] for v in a.values()),'attributes_indices_sha256':digest},
        'zero_area_added':sum((newzero-oldzero).values()),'zero_area_removed':sum((oldzero-newzero).values()),
        'no_longer_in_two_categories':len(set(old_height)-set(estimates)),
        'new_in_two_categories':len(set(estimates)-set(old_height))}
    OUT.mkdir(parents=True,exist_ok=True)
    report('导出图元逐项校验.csv','版本 图层 网格路径 网格序号 图元序号 材质 顶点数 三角数 最小索引 最大索引 X最小 Y最小 Z最小 X最大 Y最大 Z最大 坐标范围 零面积三角 非零小于一平方毫米 重复索引三角 属性与索引SHA256',base+rows)
    report('春茧几何逐项对照.csv','网格路径 图元序号 顶点数 三角数 原版SHA256 本版SHA256',
           [[k[0],k[1],v[1],v[2],v[0],b[k][0]]for k,v in sorted(a.items())])
    report('两类估高待核部件.csv','部件编号 名称 建筑类别 东m 北m 顶标高m 底标高m 长边m 短边m 投影面积㎡ 高度口径 处理方式 数据来源 模型组',
           sorted(estimates.values(),key=lambda r:(r[10],-r[5],r[0])))
    (OUT/'成品独立复验.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    write_readme(summary)
    print('Cocoon',summary['sports_center'],'added zero area',summary['zero_area_added'],flush=True)
    return summary


if __name__=='__main__':validate()

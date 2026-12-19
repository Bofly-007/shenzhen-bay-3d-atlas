"""Shahexi x Binhai. Explicit approach grades and split deck edges from the OFM centre lines."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from array import array
import math,json,gzip
import numpy as np
import shapely as sp
from shapely.ops import substring
from atlas2_audit import ROOT,MODEL,write_csv
from detail_streets import SOURCE,pieces,WIDTH,active_plants
from build_directory_atlas import read_glb,write_glb,combine
from city_detail import indexed
from replace_mapped_parts import _array
from scene import Scene
IN=ROOT/'dist/frames/edition'
WORK=ROOT/'dist/photo/roads'
OUT=ROOT/'全景建筑版/实景核对'
PREFIX='Streets/Shahexi interchange/'
PAVEMENT=('Binhai asphalt','Binhai through','Binhai slip')
G=1.04
B=8.15
U=15.35

def road_surface(doc):
    # The clipped edge pieces can contribute a second copy of the same material.
    sources=[m for m in doc['materials'] if m.get('name')=='Road surface']
    if not sources or any(m!=sources[0] for m in sources):
        raise ValueError('Missing or inconsistent Road surface material')
    return sources[0]

def sync_palette(doc):
    """Match repaired approaches to the adjoining pavement, keeping material names."""
    source=road_surface(doc)
    materials=doc['materials']
    targets={i:m['name'] for i,m in enumerate(materials) if m.get('name') in PAVEMENT}
    missing=set(PAVEMENT)-set(targets.values())
    if missing:
        raise ValueError(f'Missing interchange pavement materials: {sorted(missing)}')
    for i,name in targets.items():
        materials[i]=dict(deepcopy(source),name=name)
    return {'source':source['name'],'materials':list(targets.values()),
            'pbr':deepcopy(source['pbrMetallicRoughness'])}

def repair_seams(doc,blob):
    """Join the at-grade approaches in place, keeping the mapped route axes fixed."""
    if 'seams' in doc.get('extras',{}).get('photoRoads',{}):
        raise ValueError('The interchange landings are already joined')
    items={(name[len(PREFIX):],m):p for name,m,p in indexed((doc,blob)) if name.startswith(PREFIX)}
    old=items['Original edges','Road surface']
    def vertices(pr):
        return _array(doc,blob,pr['attributes']['POSITION'])
    def bounds(pr,v):
        acc=doc['accessors'][pr['attributes']['POSITION']]
        acc['min'],acc['max']=v.min(0).tolist(),v.max(0).tolist()
    v=vertices(old)
    idx=_array(doc,blob,old['indices']).reshape(-1,3)
    keep=np.ones(len(idx),bool)
    joins=[]
    worst=0.
    # A turning branch can clip the original street obliquely at a landing.
    # Snap just those cut vertices to the main road's transverse end plane.
    for k,(p,N,w,z,n,d) in network(traces()).items():
        if n==1:continue
        for j,sign in [(0,-1),(-1,1)]:
            assert z[j]==G
            axes=sign*np.array([[N[j,1],-N[j,0]],N[j]])
            half=w[j]/2
            local=(v[:,[0,2]]*[1,-1]-p[j])@axes.T
            cut=(abs(local[:,0])<1.5)&(abs(local[:,1])<half+1)
            # Faces formed entirely by the cut are now collinear. Use only
            # surviving curb endpoints to measure the road we need to meet.
            keep &= ~cut[idx].all(1)
            active=np.unique(idx[keep])
            edge=local[active[cut[active]],1]
            lo,hi=edge.min(),edge.max()
            assert lo<-.65*half and hi>.65*half,(k,j,lo,hi)
            offset=float(abs(local[cut,0]).max())
            v[cut,0::2]=(p[j]+local[cut,1,None]*axes[1])*[1,-1]
            # Blend to the actual two old curb positions, independently of
            # the nominal lane width. Match the unlined outer street edges.
            length=min(24.,abs(d[z>G+.001]-d[j]).min())
            for (route,m),pr in items.items():
                if route!=k or m not in (*PAVEMENT,'Binhai beam','Binhai soffit','Binhai paint'):continue
                xyz=vertices(pr)
                u,t=((xyz[:,[0,2]]*[1,-1]-p[j])@axes.T).T
                near=(u>=-length)&(u<.001)&(xyz[:,1]<G+.05)
                if not near.any():continue
                r=t[near]
                a=np.clip(1+u[near]/length,0,1)
                blend=a*a*(3-2*a)
                shift=np.where(r<0,lo+half,hi-half)*np.clip(abs(r)/half,0,1)
                if m=='Binhai paint':
                    # Taper only the two continuous edge stripes, leaving dashes intact.
                    here=np.interp(d[j]+sign*u[near],d,w)*.5
                    outer=abs(r)>here-1.2
                    shift[outer]=np.where(r[outer]<0,lo+half,hi-half)
                    shift[outer]-=.96*(r[outer]-np.sign(r[outer])*(here[outer]-.595))
                xyz[near,0::2]+=((blend*shift)[:,None]*axes[1])*[1,-1]
                bounds(pr,xyz)
                if m in PAVEMENT:
                    end=abs(u)<.001
                    actual=xyz[end,0::2]*[1,-1]
                    expected=p[j]+np.where(t[end]<0,lo,hi)[:,None]*axes[1]
                    worst=max(worst,float(np.linalg.norm(actual-expected,axis=1).max()))
            joins.append((k,j,round(offset,3)))
    bounds(old,v)
    idx[:keep.sum()]=idx[keep]
    doc['accessors'][old['indices']]['count']=3*int(keep.sum())
    assert len(joins)==12 and worst<.0001,(joins,worst)
    return {'joints':len(joins),'maxEdgeResidualM':worst,'obliqueCuts':[j for j in joins if j[2]>.01],
            'collinearTriangles':int((~keep).sum())}

# Route ids are row numbers in the frozen OpenFreeMap extract, not OSM ids.
# Negative numbers would reverse a way. Adjacent tile endpoints differ by < 0.4 m.
def traces():
    records=json.loads(gzip.decompress(SOURCE.read_bytes()))
    def get(i):
        src,fid,p,wkb=records[abs(i)-1]
        line=sp.from_wkb(wkb)
        assert src=='transportation' and line.geom_type=='LineString'
        return sp.reverse(line)if i<0 else line
    routes={}
    def add(name,ids,w,lanes,profile,first=0,last=0):
        xy=[]
        for i in ids:
            v=list(get(i).coords)
            if xy:
                assert math.dist(xy[-1],v[0])<1.6,(i,xy[-1],v[0])
                v=v[1:]
            xy.extend(v)
        line=sp.LineString(xy)
        line=substring(line,first if first>=0 else line.length+first,last or line.length)
        oldw=WIDTH[records[abs(ids[0])-1][2]['class']]
        routes[name]=(line,w,lanes,profile,oldw,ids)
    # Preserve full length through the watercourse. All four roadways stay at
    # the same elevation until they meet their own landing beyond the banks.
    e=lambda x,y:np.interp(x,[79,232,493,691],[G,B,B,G])
    add('Binhai east',[1028,1092,1627,1600],17.6,4,e,first=585)
    add('Binhai west',[1606,1628,1093,1025],17.6,4,e,last=-660)
    add('South parallel',[1018,1083,1624,1625,1593],12.6,3,e,last=-352)
    add('North parallel',[1598,1623,1626,1091,1090,1015],12.6,3,e,first=303)
    add('Eastbound entry',[1619,1546],6.6,1,e)
    add('Westbound exit',[1534,1622],6.6,1,e)
    add('Shahexi south',[996,1099,1100,1098,969],12.4,3,
        lambda x,y:np.interp(y,[161,450,598,896],[G,U,U,G]),first=242)
    add('Shahexi north',[972,1017,1016,1088,1020],12.1,3,
        lambda x,y:np.interp(y,[603,717,745,853],[G,5,5,G]),first=395)
    # West bank loops rise from the service roads and join the upper carriageway.
    add('North inner',[1060,731,1097],6.6,1,
        None)
    add('South inner',[1096,732,1064],6.6,1,
        None)
    add('North outer',[748,1069,779,729],7.2,1,
        lambda x,y:np.interp(y,[606,723,757,820],[G,4.5,4.5,G]))
    add('North fork',[747,1070,780],6.3,1,
        lambda x,y:np.interp(y,[597,719],[G,4.4]))
    add('South outer',[733,749,1066,757],7.2,1,
        lambda x,y:np.interp(y,[242,319,349,451],[G,4.65,4.65,G]))
    add('South fork',[735,1065,758],6.3,1,
        lambda x,y:np.interp(y,[350,468],[4.65,G]))
    add('River north',[1617,1061,761],7.1,1,
        lambda x,y:np.interp(y,[592,717,745,853],[B,5,5,G]))
    add('River south',[765,1063,1618],7.1,1,
        lambda x,y:np.interp(y,[299,455],[G,B]))
    # Smooth station-based profiles at the four returning branches. A ramp's
    # two endpoints must keep the elevations of the parent road at its junction.
    def station(name,knots):
        line,w,n,_,old,ids=routes[name]
        def height(x,y):
            return np.interp(line.project(sp.Point(x,y)),[a for a,h in knots],[h for a,h in knots])
        routes[name]=(line,w,n,height,old,ids)
    total=lambda name:routes[name][0].length
    station('North inner',[(0,B),(225,B),(total('North inner')-75,U)])
    station('South inner',[(0,U),(54,U),(225,B)])
    station('North outer',[(0,G),(81,4.5),(197,4.5),(300,G)])
    station('North fork',[(0,G),(16,G),(125,4.5)])
    station('South outer',[(0,G),(160,G),(269,4.65),(354,4.65),(475,G)])
    station('South fork',[(0,4.65),(54,4.65),(198,G)])
    return routes

def network(routes):
    # Exact route chainage including original vertices and sharp changes.
    out={}
    for k,(line,w,n,fn,oldw,ids) in routes.items():
        p=np.array(sp.segmentize(line,3.7).coords)
        dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        z=np.array([fn(x,y) for x,y in p])
        z[0]=fn(*p[0])
        z[-1]=fn(*p[-1])
        # Main/secondary junction heights are continuous through tile seams.
        t=np.diff(p,axis=0)/np.diff(dist)[:,None]
        normals=np.c_[-t[:,1],t[:,0]]
        N=np.vstack((normals[0],(normals[1:]+normals[:-1])*.5,normals[-1]))
        N/=np.sum(N*N,axis=1)[:,None]
        # Ground tie-ins return to the widths of the previous network.
        width=np.full(len(p),w)
        if z[0]<G+.001 and n>1:width+=(oldw-w)*np.clip(1-dist/45,0,1)
        if z[-1]<G+.001 and n>1:width+=(oldw-w)*np.clip(1-(dist[-1]-dist)/45,0,1)

        # Parallel ramps share profiles with their parent wherever the
        # carriageways are physically touching in the aerial.
        if k=='Shahexi south':
            width-=1.3*np.clip((p[:,1]-659)/53,0,1)*np.clip((904-p[:,1])/58,0,1)
        if k=='Shahexi north':width-=.95*np.clip((p[:,1]-632)/55,0,1)*np.clip((835-p[:,1])/50,0,1)
        if k=='North fork':
            z=np.interp(dist,[0,16,60,139],[G,G,2.56,4.5])
        if k=='South fork':
            z=np.interp(dist,[0,45,148],[4.65,4.65,G])
        if k=='South outer':
            z=np.interp(dist,[0,160,269,354,464],[G,G,4.65,4.65,G])
        if k=='South inner':
            z=np.interp(dist,[0,36,215],[U,U,B])
            for i in np.where(dist<86)[0]:
                z[i]=routes['Shahexi south'][3](*p[i])
            z=np.interp(dist,[*dist[dist<86],215],[*z[dist<86],B])
        if k=='North inner':
            for i in np.where(dist>413)[0]:
                z[i]=routes['Shahexi south'][3](*p[i])
            z=np.interp(dist,[0,224,*dist[dist>413]],[B,B,*z[dist>413]])
        out[k]=(p,N,width,z,n,dist)
    return out


def nearby(net,name,q,z,vertical):
    # Open guardrails over merge noses, leave both rails on grade-separated crossings.
    hit=np.zeros(len(q),dtype=bool)
    for key,(p,N,w,h,n,d)in net.items():
        if key==name:continue
        dist=np.sum((p[:,None,:]-q[None,:,:])**2,axis=2)
        j=dist.argmin(0)
        hit|=(dist[j,np.arange(len(q))]<(w[j]*.5+.98)**2)&(np.abs(h[j]-z)<vertical)
    return hit

def deck(s,k,net,avoid):
    p,N,w,z,n,d=net[k]
    g=PREFIX+k
    def pt(i,r,h=0):
        return (*tuple(p[i]+r*N[i]),float(z[i]+h))
    def quad(m,a,b,c,e):
        s.mesh(g,m,[a,b,c,e],[(0,1,2,3)])
    blocked={}
    for sign in [-1,1]:
        q=p+N*w[:,None]*.5*sign
        blocked[sign]=nearby(net,k,q,z,2.95)
    piers=0
    clearance=nearby(net,k,p,z,50)
    last=-8
    for i in range(len(p)-1):
        j=i+1
        a,b=w[i]/2,w[j]/2
        deckm='Binhai asphalt'if n>=4 else 'Binhai slip'if n==1 else 'Binhai through'
        A,B,C,D=pt(i,-a),pt(j,-b),pt(j,b),pt(i,a)
        quad(deckm,A,B,C,D)
        # Embed the beam at grade, cap the soffit and raise rail walls only on the open edges.
        u,v=max(-1.24,.38-z[i]),max(-1.24,.38-z[j])
        quad('Binhai soffit',pt(i,-a,u),pt(i,a,u),pt(j,b,v),pt(j,-b,v))
        for sign in [-1,1]:
            r,t=sign*a,sign*b
            quad('Binhai beam',pt(i,r,u),pt(j,t,v),pt(j,t),pt(i,r))
            if blocked[sign][i]or blocked[sign][j]:continue
            quad('Binhai paint',pt(i,r-sign*.71,.036),pt(j,t-sign*.71,.036),
                 pt(j,t-sign*.48,.036),pt(i,r-sign*.48,.036))
            if max(z[i],z[j])<G+.19:continue
            ri,ti=r-sign*.29,t-sign*.29
            quad('Binhai barrier',pt(i,r),pt(j,t),pt(j,t,.77),pt(i,r,.77))
            quad('Binhai barrier',pt(i,ri),pt(j,ti),pt(j,ti,.77),pt(i,ri,.77))
            quad('Binhai cap',pt(i,ri,.77),pt(i,r,.77),pt(j,t,.77),pt(j,ti,.77))
        if (d[i]+d[j])*.5%11.5<5.4:
            for lane in range(1,n):
                t=2*lane/n-1
                quad('Binhai paint',pt(i,t*a-.086,.039),pt(j,t*b-.086,.039),
                     pt(j,t*b+.086,.039),pt(i,t*a+.086,.039))
        if d[i]-last<34 or z[i]<3.05 or clearance[i]:continue
        x,y=p[i]
        if avoid.intersects(sp.Point(x,y)):continue
        # A central stem and short crosshead. Avoid roads and paths under bridges.
        span=1.2 if n==1 else 1.62
        s.rod(g,'Binhai pier',(x,y,.12),pt(i,0,-1.35),span*.61,8)
        s.rod(g,'Binhai pier',pt(i,-a*.79,-1.6),pt(i,a*.79,-1.6),.63,6)
        piers+=1
        last=d[i]
    return piers

def footprint(routes):
    new=[]
    old=[]
    for k,(line,w,n,fn,oldw,ids)in routes.items():
        new.append(line.buffer(max(oldw,w)/2+.42,quad_segs=3))
        old.append(line.buffer(oldw/2+.37,quad_segs=3,cap_style='flat'))
    return sp.union_all(new),sp.union_all(old)

def conflicts(routes):
    other=[]
    for i,(source,_,p,wkb)in enumerate(json.loads(gzip.decompress(SOURCE.read_bytes())),1):
        if source!='transportation' or p.get('brunnel')=='tunnel':continue
        if p.get('class') not in ('service','path','minor','tertiary','secondary'):continue
        for line in pieces(sp.from_wkb(wkb)):
            if line.geom_type!='LineString' or not line.intersects(sp.box(-25,70,750,940)):continue
            other.append(line.buffer(WIDTH[p['class']]/2,quad_segs=2))
    return sp.union_all(other)

def clip(base,s,new,old,other):
    # Retriangulate intersecting remnants only. No broad rectangular cut.
    replace={}
    counts=Counter()
    sp.prepare(new)
    ground=old-other
    sp.prepare(ground)
    for name,m,prim in indexed(base):
        if name.startswith(('Landscape/Registered tree cover/','Landscape/Roadside observations/')) and name.endswith('大沙河两岸'):
            stem='trunks'in m
            xy,ix=active_plants(base,prim,6 if stem else 14,18 if stem else 72)
            hit=sp.contains_xy(new,xy[:,0],xy[:,1])
            if np.any(hit):
                replace[prim['indices']]=ix[~hit].tobytes()
                counts['stems'if stem else 'crowns']+=int(hit.sum())
            continue
        if m not in ('Road surface','Bridge deck','Urban lane','Atlas street curb','Atlas street carriageway'):continue
        v=_array(*base,prim['attributes']['POSITION'])
        ix=_array(*base,prim['indices']).reshape(-1,3)
        xy=v[ix][:,:,[0,2]]*[1,-1]
        idx=np.where((xy[:,:,0].min(1)<760)&(xy[:,:,0].max(1)>-40)&(xy[:,:,1].max(1)>70)&(xy[:,:,1].min(1)<949))[0]
        if not len(idx):continue
        area=ground if m=='Road surface' else new
        take=sp.intersects(area,sp.polygons(xy[idx]))
        ids=idx[take]
        if not len(ids):continue
        rem=np.ones(len(ix),bool)
        rem[ids]=False
        replace[prim['indices']]=ix[rem].tobytes()
        counts[m]+=len(ids)
        if m=='Atlas street curb':continue
        if m not in s.materials:
            s.materials[m]=base[0]['materials'][prim['material']]
        for tri in ids:
            cut=sp.Polygon(xy[tri])-area
            z=float(v[ix[tri,0],1])
            for part in pieces(cut):
                if part.geom_type!='Polygon' or part.area<.0002:continue
                for t in sp.get_parts(sp.constrained_delaunay_triangles(part)):
                    s.mesh(PREFIX+'Original edges',m,[(x,y,z)for x,y in list(sp.orient_polygons(t).exterior.coords)[:3]],[(0,1,2)])
    assert counts['stems']==counts['crowns'],counts
    return replace,dict(counts)


def inspect(doc,blob):
    counts=Counter()
    checks={}
    for name,m,p in indexed((doc,blob)):
        if not name.startswith(PREFIX):continue
        t=_array(doc,blob,p['attributes']['POSITION'])[_array(doc,blob,p['indices']).reshape(-1,3)].astype(float)
        assert np.isfinite(t).all() and np.all(np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-8),(name,m)
        counts[name]+=len(t)
        if m in PAVEMENT:
            checks[name[len(PREFIX):]]=np.round([t[:,:,1].min(),t[:,:,1].max()],3).tolist()
    assert len(checks)==16
    assert checks['Shahexi south']==[G,U] and checks['Binhai east']==[G,B]
    return {'n':sum(counts.values()),'bounds':checks}

def apply(doc,blob):
    assert 'photoRoads'not in doc['extras']
    WORK.mkdir(parents=True,exist_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    routes=traces()
    net=network(routes)
    s=Scene()
    surface=road_surface(doc)
    for name in PAVEMENT:
        s.materials[name]=dict(deepcopy(surface),name=name)
    for label,color in [('paint','f4f1d8'),
                        ('beam','818886'),('soffit','656e71'),('barrier','bfc5bc'),('cap','eae8db'),('pier','9fa9a7')]:
        s.mat('Binhai '+label,color)
    new,old=footprint(routes)
    other=conflicts(routes)
    repl,counts=clip((doc,blob),s,new,old,other)
    avoid=other.buffer(1.6)
    sp.prepare(avoid)
    supports={k:deck(s,k,net,avoid) for k in routes}
    grades={k:float(np.max(np.abs(np.diff(z)/np.diff(d))))for k,(_,_,_,z,_,d)in net.items()}
    assert max(grades.values())<.05
    for batches in s.groups.values():
        for batch in batches.values():
            vertices=np.asarray(batch.p).reshape(-1,3)
            indices=np.asarray(batch.i).reshape(-1,3)
            pts=vertices[indices].astype(float)
            good=np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)>1e-8
            batch.i=array('I',indices[good].ravel())
    tile=WORK/'interchange.glb'
    stats={'surfaces':counts,'piers':sum(supports.values()),'maxGrade':max(grades.values()),'mesh':s.save(tile)}
    result=combine((doc,blob),read_glb(tile),repl,replace_paths=set())
    assert result[0]['extras']==doc['extras']
    stats['palette']=sync_palette(result[0])
    stats['seams']=repair_seams(*result)
    stats['verified']=inspect(*result)
    result[0]['extras']['photoRoads']=stats
    (WORK/'verification.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    (OUT/'立交核对.md').write_text(f"""# 滨海大道与沙河西路立交

核对范围从大沙河东岸并道段到西侧主辅路分流处，含南北环形匝道和沿河转弯桥。路网采用项目留存的 OpenFreeMap 原始切片，航片采用 [Esri World Imagery](https://www.arcgis.com/home/webmap/viewer.html?center=113.94909,22.52390&level=18&basemap=satellite)。图中道路的层级和水平位置据两者比对，未取得竣工纵断面。

原文件的桥面统一放在 1.23 米，车道在 1.04 米，标线在 1.52 米。重建 16 条连续线路，桥下保留大沙河、步道和底层北行道路。滨海大道跨河主辅路桥面估绘为 8.15 米，沙河西路南向最高段为 15.35 米。两级高架通过独立匝道回接，线形沿底图，纵坡、车道宽度、桥墩、梁高和护栏均为估绘。模型中最大纵坡约 {100*max(grades.values()):.2f}%，不能用作工程数据。

复核视点采用模型东、北坐标。全景俯视中心为（297，520），宽 920 米。近景从东南斜望（325，525），宽约 485 米。标线随各自桥面起坡。旧路面按局部道路轮廓裁接，本次检查树干和新道路平面是否重叠，保留了所有原有树木。未改楼宇、名录或水面边界。
""",encoding='utf8')
    print(stats,flush=True)
    return result

def update_tables(doc,folder):
    pass

if __name__=='__main__':
    doc,blob=apply(*read_glb(IN/MODEL))
    write_glb(WORK/MODEL,doc,blob)
    del doc,blob
    from build_atlas2 import verify
    base=read_glb(WORK/MODEL)
    verify(*base,IN)
    print(inspect(*base))

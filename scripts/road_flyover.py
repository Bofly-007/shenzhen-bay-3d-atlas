"""Reinstate the two grade-separated ramps at the golf course on Binhai.
The World Imagery 3_2 photograph and both OFM brunnel=bridge ways establish
the crossing order. Gradients, widths and pier stations are estimates.
"""
from copy import deepcopy
import json,gzip
import numpy as np
import shapely as sp
from shapely.ops import substring
from atlas2_audit import ROOT
from build_directory_atlas import combine,read_glb
from replace_mapped_parts import _array
from city_detail import indexed
from scene import Scene
from photo_roads import SOURCE, WIDTH, deck, PREFIX, G
from road_east import flat

WORK=ROOT/'dist/roads/east'
GROUP='Streets/Binhai elevated ramps/'


def routes_and_geometry():
    data=json.loads(gzip.decompress(SOURCE.read_bytes()))
    def way(i):return sp.from_wkb(data[i-1][3])
    def width(i):return WIDTH[data[i-1][2]['class']]
    assert data[1619][1]==2315424972 and data[1620][1]==3938988262
    # Extend the eastern approach westward along its mapped continuation
    # to provide the necessary climbing length before the trunk carriageway.
    a=substring(way(1539),-92,way(1539).length)
    east=sp.LineString(list(a.coords)[:-1]+list(way(1620).coords))
    west=way(1621)
    routes={'Golf east':east,'Golf west':west}
    under={i:way(i).buffer(width(i)/2,quad_segs=3)
           for i in [1537,1538,1543,1544,1545,1554,1583,1595,1602,1604,1607]}
    under[1539]=substring(way(1539),0,way(1539).length-92).buffer(6,cap_style='flat')
    keep=sp.union_all(list(under.values()))
    net={}
    for k,line in routes.items():
        points=np.array(sp.segmentize(line,2.5).coords)
        dx=np.diff(points,axis=0)
        dd=np.linalg.norm(dx,axis=1)
        d=np.r_[0,np.cumsum(dd)]
        normal=np.column_stack([-dx[:,1],dx[:,0]])/dd[:,None]
        N=np.vstack([normal[0],.5*(normal[1:]+normal[:-1]),normal[-1]])
        N/=np.sum(N**2,axis=1)[:,None]
        # Plateau straddles the transverse roadways. Both ends return to
        # road level before joining the adjacent carriageways.
        rise,fall=(155.,143.) if k.endswith('east') else (160.,155.)
        z=G+7.08*np.minimum(1,np.minimum(d/rise,(d[-1]-d)/fall))
        w=9.4+2.6*np.clip(1-np.minimum(d,d[-1]-d)/24,0,1)
        net[k]=(points,N,w,z,2,d)
    return routes,net,under,keep


def apply(doc,b):
    WORK.mkdir(exist_ok=True,parents=True)
    routes,net,under,keep=routes_and_geometry()
    class BridgeScene(Scene):
        def rod(self,group,mat,p0,p1,r,sides=5):
            if mat=='Binhai pier' and p0[2]==p1[2]:
                a=np.array(p0);t=np.array(p1)
                mid=(a+t)*.5
                # Keep the stem station while shortening the transverse
                # head where an adjacent carriageway parallels the deck.
                free=sp.Point(*mid[:2]).distance(keep)-r-.19
                half=(t-a)*.5
                half*=min(1.,free/np.linalg.norm(half))
                p0,p1=mid-half,mid+half
            super().rod(group,mat,p0,p1,r,sides)
    s=BridgeScene()
    for mat in ('Binhai through','Binhai barrier','Binhai soffit','Binhai cap',
                'Binhai beam','Binhai pier','Binhai paint','Road surface','Urban lane'):
        src=next(x for x in doc['materials'] if x['name']==mat)
        s.materials[mat]=deepcopy(src)
        s.materials['East deck '+mat]=dict(deepcopy(src),name=mat)
    # Clearance is measured to the full pier cap and not just to its stem.
    keepout=keep.buffer(1.8)
    sp.prepare(keepout)
    supports={k:deck(s,k,net,keepout) for k in routes}
    for k in routes:
        s.groups[GROUP+k]=s.groups.pop(PREFIX+k)
    # Cut only the original flat ramp pavement. Inside each crossing the
    # underlying road continues at its previous height, colour and width.
    footprint=sp.union_all([line.buffer(6.18,cap_style='flat')for line in routes.values()])
    ground=footprint.difference(keep)
    mapping={}
    roads=[]
    for n,m,p in indexed((doc,b)):
        if n!='Streets/Road network' and m not in ('Urban lane','Atlas street curb'):continue
        if m not in ('Bridge deck','Road surface','Urban lane','Atlas street curb'):continue
        v=_array(doc,b,p['attributes']['POSITION'])
        ix=_array(doc,b,p['indices']).reshape(-1,3)
        xy=v[ix][:,:,[0,2]]*[1,-1]
        ids=np.flatnonzero((xy[:,:,0].min(1)<1560)&(xy[:,:,0].max(1)>1265)&
                           (xy[:,:,1].min(1)<660)&(xy[:,:,1].max(1)>329))
        if not len(ids):continue
        tris=sp.polygons(xy[ids])
        if m=='Bridge deck':
            hit=sp.intersects(footprint,tris)
        elif m=='Road surface':
            hit=sp.intersects(ground,tris)
            for p0 in tris:roads.append(p0)
            for p0 in tris[hit]:
                flat(s,GROUP+'Underpass',m,p0.difference(ground),G)
        elif m=='Urban lane':
            center=xy[ids].mean(1)
            hit=np.zeros(len(ids),bool)
            for j in np.flatnonzero(sp.intersects(footprint,tris)):
                tri=xy[ids[j]]
                normal=np.diff(np.vstack([tri,tri[0]]),axis=0)
                dp=normal[np.linalg.norm(normal,axis=1).argmax()]
                for name,line in routes.items():
                    point=sp.Point(center[j])
                    if line.distance(point)>6.25:continue
                    u=line.project(point)
                    if u<.1 or u>line.length-.1:continue
                    tangent=np.array(line.interpolate(u+.05).coords[0])-line.interpolate(u-.05).coords[0]
                    angle=abs(dp@tangent)/max(.0001,np.linalg.norm(tangent)*np.linalg.norm(dp))
                    if angle>.968 or not keep.intersects(point):hit[j]=True
        else:
            hit=sp.intersects(ground,tris)&(sp.area(tris)>.00001)
            if hit.any():
                s.materials['East deck kerb']=dict(doc['materials'][p['material']],name='Golf kerb')
                for j,p0 in zip(ids[hit],tris[hit]):
                    h=v[ix[j],1]
                    if np.ptp(h)<.0001 and h[0]>G:
                        flat(s,GROUP+'Underpass','kerb',p0.difference(ground),float(h[0]))
        if hit.any():
            mask=np.ones(len(ix),bool)
            mask[ids[hit]]=False
            mapping[p['indices']]=ix[mask].tobytes()
    # Any strips that were cut out of the surface road when the flat bridge
    # was first built must be restored at grade, beneath the actual deck.
    fill=sp.union_all([under[i] for i in (1539,1583,1595,1602,1604,1607)])
    gap=footprint.intersection(fill).difference(sp.union_all(roads))
    flat(s,GROUP+'Underpass','Road surface',gap,G)
    checks={}
    for k,(points,N,w,z,n,d) in net.items():
        limits=[]
        for i in ((1602,1607,1595) if k.endswith('east') else (1595,1604,1602,1539,1583)):
            # For the oblique merge, evaluate the centre-line crossing.
            # The last 150 m are parallel approach lanes, sharing a taper.
            sample=sp.intersects(sp.points(points),under[i].buffer(4.9))
            if i==1583:sample&=d<342
            if sample.any():limits.append(float(min(z[sample])-1.24-G))
        slope=np.max(np.abs(np.diff(z)/np.diff(d)))
        assert slope<.05 and min(limits)>4.9 and np.isclose(z[[0,-1]],G).all()
        checks[k]=dict(length=round(d[-1],2),maxSlope=round(float(slope),5),
                       clearanceM=round(min(limits),3),supports=supports[k])
    tile=WORK/'flyover.glb'
    mesh=s.save(tile)
    out,blob=combine((doc,b),read_glb(tile),mapping,replace_paths=set())
    out['extras']['roadFlyover']=dict(route=checks,mesh=mesh,wayIds=[2315424972,3938988262],
        source='https://www.arcgis.com/home/webmap/viewer.html?center=113.9597,22.5232&level=19&basemap=satellite',
        estimate='按航片及地图桥梁方向复原两支匝道和桥下通路。坡度、桥宽、净空、标线和桥墩位置为估绘。')
    return out,blob

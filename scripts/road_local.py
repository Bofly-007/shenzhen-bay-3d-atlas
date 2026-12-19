"""Use actual road boundaries for school crossings and bridge edges."""
from array import array
import numpy as np
import shapely as sp
from shapely.geometry import box,LineString,Point
from atlas2_audit import ROOT,MODEL
from build_directory_atlas import read_glb,write_glb,combine
from city_detail import indexed
from scene import Scene
from repair_axis import faces
from road_axis import surface,union,path

WORK=ROOT/'dist/roads/local'
J='Streets/School approaches'
G='Streets/Canal approaches'
BRIDGE=box(-959,-461,-862,-340)
ZONE=union(box(-1106,261,-985,351),BRIDGE,box(-737,-516,-658,-404))
# Each pair joins opposite points outside the pavement, with separate paint
# on each side of a median. Angles follow the road transverse normal.
CROSS=[
    ((-1096,289),(-1092,320)),((-1053,339),(-1007,325)),
    ((-1078,275),(-1021,259)),((-1015,272),(-1004,304)),
    ((-713,-432),(-707,-415)),((-725,-484),(-719,-467)),
    ((-699,-414),(-663,-423)),((-719,-489),(-681,-499)),
    ((-910,-411),(-892,-416)),((-898,-362),(-881,-366))]


def apply(doc,b):
    WORK.mkdir(exist_ok=True,parents=True)
    base=doc,b
    s=Scene()
    replace={}
    collect={}
    names=['Road surface','Urban crossing','Urban lane','Lake water','Watercourses','Atlas street curb']
    for n,m,p in indexed(base):
        if m not in names:continue
        s.materials[m]=doc['materials'][p['material']]
        ix,t,z=faces(base,p)
        x,y=t.mean(1).T
        if m=='Urban crossing':
            kill=sp.contains_xy(ZONE,x,y)
            if kill.any():replace[p['indices']]=ix[~kill].tobytes()
            continue
        mask=(t[:,:,0].min(1)<-640)&(t[:,:,0].max(1)>-1120)&(t[:,:,1].min(1)<360)&(t[:,:,1].max(1)>-520)
        if not mask.any():continue
        if m=='Urban lane':
            collect.setdefault('lines',[]).append((p,ix,t,mask))
        elif m!='Atlas street curb':
            collect.setdefault(m,[]).extend(sp.polygons(t[mask]))
    roads=sp.union_all(collect['Road surface'])
    water=sp.union_all(collect['Lake water']+collect['Watercourses'])
    s.mat('Local edge','dbd1b6',.01,.8)
    s.mat('Local strip','9caf78',.01,.87)
    s.mat('Local railing','d3d6d0',.2,.63)
    s.mat('Local canal','82b7b6',.01,.61)
    crossings=[]
    for start,end in CROSS:
        a=np.asarray(start,float)
        v=np.asarray(end)-a
        v=v/np.linalg.norm(v)
        side=np.array([-v[1],v[0]])
        axis=LineString([start,end])
        name=J if a[1]>0 else G
        band=axis.buffer(1.91,cap_style='flat')
        crossings.append(band)
        for q in sp.get_parts(axis.intersection(roads)):
            if q.length<2.7:continue
            lo,hi=sorted(axis.project(Point(p))for p in (q.coords[0],q.coords[-1]))
            for t0 in np.linspace(lo+.52,hi-.52,max(3,round(q.length/1.02))):
                c=a+v*t0
                paint=LineString([c-side*1.82,c+side*1.82]).buffer(.235,cap_style='flat')
                surface(s,name,'Urban crossing',paint.intersection(roads),1.55)
        approaches=band.difference(roads).intersection(roads.buffer(3.82)).difference(water)
        surface(s,name,'Local edge',approaches,1.129)
    reserve=sp.union_all(crossings).buffer(.78)
    # Current model has lane-axis dashes running into one another in the
    # middle of the intersection. Retain the surrounding approaches.
    reserve=reserve.union(box(-1076,292,-1014,311)).union(box(-1047,319,-1008,345))
    for p,ix,t,mask in collect['lines']:
        remove=np.where(mask)[0][sp.intersects(sp.polygons(t[mask]),reserve)]
        if len(remove):
            keep=np.ones(len(ix),bool)
            keep[remove]=False
            replace[p['indices']]=ix[keep].tobytes()
    median=union(sp.Polygon([(-1059,309.8),(-1048.3,308.2),(-1043.8,320.8)]),
                  sp.Polygon([(-1017.7,321.5),(-1022.8,304.3),(-1004.8,301.3)]),
                  sp.Polygon([(-1054.9,290.1),(-1069.9,292),(-1064.7,284.3),(-1062,270.3)]))
    green=median.difference(roads.buffer(.56)).difference(reserve).buffer(-.31).buffer(.31)
    surface(s,J,'Local strip',green,1.148)
    # The original watercourse and lake are different colours and heights
    # through the same bridge. Blend the mapped projection with a continuous
    # coping and keep the roads clear. Retain the existing bridge deck.
    span=LineString([(-925.3,-455),(-913.6,-408),(-909.2,-385),(-897.7,-340)])
    envelope=span.buffer(14,cap_style='flat')
    centers=[(-925.4,-455,4.8),(-919.8,-433,4.9),(-914.2,-411,5.85),
             (-911.7,-401,6.05),(-909.6,-392,5.7),(-907.8,-383,4.7),
             (-905.5,-374,3.1),(-902.8,-362,2.51),(-897.55,-341,2.51)]
    flood=sp.Polygon([(x-w,y) for x,y,w in centers]+[(x+w,y) for x,y,w in centers[::-1]])
    river=water.intersection(envelope).union(flood)
    exposed=river.difference(roads)
    surface(s,G,'Local canal',exposed,.948)
    border=river.buffer(.65).difference(river).difference(roads.buffer(.038)).intersection(envelope)
    surface(s,G,'Local edge',border,.938)
    sides=[]
    for a,b0 in [((-923.76,-376.18),(-898.13,-382.96)),
                 ((-921.24,-366.51),(-895.58,-373.4)),
                 ((-933.51,-412.02),(-907.38,-419.02)),
                 ((-936.20,-421.71),(-909.86,-428.58))]:
        axis=LineString([a,b0])
        d0,d1=axis.length*.18,axis.length*.85
        u=np.asarray(a)
        v=(np.asarray(b0)-u)/axis.length
        normal=np.array([-v[1],v[0]])
        if roads.covers(Point(u+axis.length*.52*v+normal*.4)):normal=-normal
        q0,q1=u+d0*v+normal*.59,u+d1*v+normal*.59
        slab=LineString([q0,q1]).buffer(.91,cap_style='flat').difference(roads)
        surface(s,G,'Local edge',slab,1.135)
        start,end=q0+.62*normal,q1+.62*normal
        for z in (1.65,2.19):
            s.rod(G,'Local railing',(*start,z),(*end,z),.056,6)
        for xy in np.linspace(start,end,13):
            s.rod(G,'Local railing',(*xy,1.126),(*xy,2.225),.068,6)
        sides.append(slab)
    for batches in s.groups.values():
        for batch in batches.values():
            pts=np.asarray(batch.p,dtype='f').reshape(-1,3)
            ix=np.asarray(batch.i).reshape(-1,3)
            t=pts[ix].astype(float)
            good=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-8
            batch.i=array('I',ix[good].ravel())
    tile=WORK/'links.glb'
    stats=s.save(tile)
    result=combine(base,read_glb(tile),replace,replace_paths=set())
    result[0]['extras']['roadLocal']=dict(geometry=stats,walks=len(CROSS),bridgeEdges=len(sides),
        roadGreenOverlapM2=round(roads.intersection(green).area,4),
        estimate='按校区及桥头原路幅重排过街，渠岸及桥两侧按模型水边配准。标线、栏杆与绿岛未实测。')
    print(result[0]['extras']['roadLocal'])
    return result


if __name__=='__main__':
    write_glb(WORK/MODEL,*apply(*read_glb(ROOT/'dist/tri/edition'/MODEL)))

"""Atlas-wide, footprint-limited architectural detailing and schematic planting.

This pass does not assign new heights, uses or floor counts to the map parts.
Only apply it to records whose old meshes still have their original roof plates.
"""
from collections import Counter,defaultdict
import math
import numpy as np
from PIL import Image
import shapely as sp
from shapely.geometry import box
from shapely.affinity import rotate
from scipy.spatial import cKDTree

from atlas2_audit import ROOT
from replace_mapped_parts import _array
from atlas2_sites import parts
from yuehai_streets import flat
from one_bay import panel

BANDS=['南山西部','后海与高新区','大沙河两岸','深超总与白石洲','华侨城','东部与滨海']
LIMITS=(-1690,-400,1330,3180,4570)
EXCLUDE=[(1450,1400,3190,2960),(-1510,1010,-1220,1150),(-2200,1090,-1500,1300)]
def zone(x):
    return BANDS[sum(x>=t for t in LIMITS)]

def indexed(base):
    doc,blob=base
    for m in doc['meshes']:
        for p in m['primitives']:
            yield m['name'],doc['materials'][p['material']]['name'],p

def points(base,p,n):
    xyz=_array(*base,p['attributes']['POSITION'])
    ix=_array(*base,p['indices']).reshape(-1,n)
    return xyz[ix]*np.array([1,1,-1])

def old_plates(base):
    # Only roofs whose top faces still exist qualify. The published map index
    # also includes merged parts, redundant footprints and cut-away geometry.
    faces=[]
    heights=[]
    plant=[]
    named={}
    for name,mat,p in indexed(base):
        if name.startswith('Buildings/Map inventory/B'):
            named[name.split('/')[-1][:5]]=name
        if mat.startswith('City Roof ') or mat in ('Site roofs','Site public roofs'):
            v=points(base,p,3)
            faces.extend(sp.polygons(v[:,:,[0,2]]))
            heights.extend(v[:,0,1])
        if mat=='City Plant':
            v=points(base,p,36)
            plant.extend(sp.polygons(v[:,[0,1,2,4]][:,:,[0,2]]))
    return sp.STRtree(faces),np.asarray(heights),sp.STRtree(plant),named

def compact_box(s,g,m,x,y,z,w,d,h,a):
    # Soft edge normals and shared corners for the very small service caps.
    u,v=math.cos(a),math.sin(a)
    vertices=[]
    normals=[]
    for k in (0,1):
        for l,r in ((-1,-1),(1,-1),(1,1),(-1,1)):
            vertices.append((x+(l*w*u-r*d*v)/2,y+(l*w*v+r*d*u)/2,z+k*h))
            normals.append(((l*u-r*v)*.5,(l*v+r*u)*.5,(2*k-1)*.70710678))
    s.mesh(g,'Bay2 '+m,vertices,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],normals)

def hospital(s,g,p,h,occupied):
    # Repeated bays flank the three bent ward wings and the curved west wing.
    deck=p.buffer(-3.1,quad_segs=3).difference(occupied)
    flat(s,g,'haze',deck,h+.17)
    inner=deck.buffer(-1.7,quad_segs=2)
    flat(s,g,'concrete',inner,h+.24)
    # Group the service stripes in two directions along the ward arms. The
    # northern main building has a long service strip along each exposed wing.
    north=p.centroid.y>1000
    angle=11.6 if north else 67.4
    cx,cy=p.centroid.coords[0]
    aligned=rotate(inner,-angle,(cx,cy))
    x,y,X,Y=aligned.bounds
    for u in np.arange(x+4,X,11.7 if north else 6.2):
        for v in np.arange(y+4,Y,14 if north else 6.4):
            width,depth=(8.3,7.8) if north else (4.25,3.9)
            if not aligned.contains(box(u-width/2,v-depth/2,u+width/2,v+depth/2)):continue
            a=math.radians(angle)
            ux=cx+(u-cx)*math.cos(a)-(v-cy)*math.sin(a)
            uy=cy+(u-cx)*math.sin(a)+(v-cy)*math.cos(a)
            compact_box(s,g,'steel',ux,uy,h+.26,width,depth,.74,a)
            compact_box(s,g,'soft',ux,uy,h+1,width-.47,depth-.47,.17,a)
            for sign in [-1,1]:
                compact_box(s,g,'slate',ux+sign*width*.21*math.cos(a),uy+sign*width*.21*math.sin(a),
                            h+1.17,width*.31,depth*.63,.14,a)
    for poly in parts(inner):
        for a,b in zip(poly.exterior.coords,poly.exterior.coords[1:]):
            panel(s,g,'Bay2 edge',a,b,h+.25,h+1.26)
    for region in parts(p):
        for a,b in zip(region.exterior.coords,region.exterior.coords[1:]):
            length=math.dist(a,b)
            if length<1:continue
            n=round(h/3.75)
            for k in range(n):
                panel(s,g,'Bay2 baywindow',a,b,(k+.18)*h/n,(k+.79)*h/n,.11)
                panel(s,g,'Bay2 frost',a,b,(k+.79)*h/n,(k+.95)*h/n,.26)
            for k in range(1,round(length/3.7)):
                panel(s,g,'Bay2 stone',a,b,.9,h,.34,(k-.05)/round(length/3.7),(k+.05)/round(length/3.7))

def blocks(s,base,plans,rows,ignore):
    extra=base[0]['extras']
    sites,levels,equipment,named=old_plates(base)
    keys=list(plans)
    index=sp.STRtree([plans[k] for k in keys])
    outcome={}
    skipped=Counter()
    districts=Counter()
    types=Counter()
    towers=0
    for k,r in rows.items():
        if k in ignore or extra['evidenceGrades'].get(k)!='通用模型' or k in extra['revisionProjects'] or k in extra['atlasStages']:
            skipped['protected']+=1
            continue
        if r[11] not in ('地图轮廓与类型化立面','补录地图轮廓与估高') or r[2]=='small_structure':
            skipped['other']+=1
            continue
        x,y,h,lo=r[3:7]
        if any(a<=x<=c and b<=y<=d for a,b,c,d in EXCLUDE):
            skipped['local']+=1
            continue
        p=plans[k]
        size=extra['metrics'][k][1]
        if p.area<82 or h-lo<4.8 or size<5.8 or lo>.5 or p.geom_type!='Polygon':
            skipped['small_or_elevated']+=1
            continue
        idx=sites.query(p,predicate='intersects')
        idx=idx[abs(levels[idx]-h)<.07]
        if not len(idx):
            skipped['no_cap']+=1
            continue
        plate=sp.union_all(sites.geometries.take(idx)).intersection(p).buffer(0)
        if plate.area<.93*p.area:
            skipped['uncertain_cap']+=1
            continue
        # Keep shared or overlapping buildings, filled courtyards and possible
        # entrances in the coarse data clear of the new details.
        shadows=[plans[keys[j]] for j in index.query(p,predicate='intersects')
                 if keys[j]!=k and rows[keys[j]][5]>=h-.55 and rows[keys[j]][6]<h+3.2]
        if shadows:
            plate=plate.difference(sp.union_all(shadows).buffer(.48,quad_segs=2))
        boxes=equipment.geometries.take(equipment.query(p,predicate='intersects'))
        if len(boxes):
            exclusion=sp.union_all(boxes).buffer(.22,quad_segs=1)
        else:exclusion=sp.Polygon()
        family=('low' if h<=8 else 'res' if r[2]=='住宅' else 'business' if r[2] in ('写字楼','商业办公','商业建筑') else 'public')
        tag=int(k[1:])
        district=zone(x)
        g=named.get(k,'Buildings/District details/'+district)+'/Roof edges and bays'
        a=plate.buffer(-.45,join_style='mitre').simplify(.045)
        if a.is_empty or a.area<.28*p.area:
            skipped['obstructed']+=1
            continue
        # The vertical lip follows genuine outer and inner plan contours.
        height=.38 if family=='low' else .77 if family=='res' else 1.04
        ledge=a.difference(a.buffer(-(.33 if h<=8 else .55),join_style='mitre')).difference(exclusion)
        if ledge.area<3:
            skipped['obstructed']+=1
            continue
        flat(s,g,'edge' if family!='res' else 'sandstone',ledge,h+height)
        for b in parts(ledge):
            for ring in [b.exterior,*b.interiors]:
                for u,v in zip(ring.coords,ring.coords[1:]):
                    if math.dist(u,v)>.025:panel(s,g,'Bay2 trim',u,v,h+.003,h+height)
        core=plate.buffer(-1.5,join_style='mitre').difference(exclusion)
        count=0
        for piece in sorted(parts(core),key=lambda f:-f.area)[:3]:
            if piece.area<22:continue
            a0,b0=max(zip(piece.exterior.coords,piece.exterior.coords[1:]),key=lambda pair:math.dist(*pair))
            angle=math.atan2(b0[1]-a0[1],b0[0]-a0[0])
            if family!='low':
                trim=piece.difference(piece.buffer(-.63,join_style='mitre'))
                flat(s,g,'steel' if family=='business' else 'concrete',trim,h+.093)
            # Stay away from the old machine rooms. Pick an inscribed location
            # in an uncovered roof patch, including concavities and light wells.
            if family=='low' and (h<6 or piece.area<130):continue
            axis=sp.maximum_inscribed_circle(piece,tolerance=.19)
            radius=min(axis.length,7.7 if family=='business' else 5.9)
            if radius<2:continue
            xx,yy=axis.coords[0]
            thick=min(radius*.35,1.82 if h>32 else .97)
            width=radius*1.46
            depth=radius*.99
            compact_box(s,g,'steel' if family=='business' else 'wall',xx,yy,h+.012,width,depth,thick,angle)
            compact_box(s,g,'soft',xx,yy,h+.012+thick,width*1.03,depth*1.04,.24,angle)
            if h>24:
                for off in (-.22,.22):
                    compact_box(s,g,'slate',xx+width*off*math.cos(angle),yy+width*off*math.sin(angle),
                                h+.252+thick,width*.35,depth*.65,.19,angle)
            count+=1
        if k in ('B2287','B2288','B2289','B2207','B1529'):
            hospital(s,g,p,h,exclusion)
        sides=0
        if not shadows and h>10:
            ring=sp.orient_polygons(p).exterior
            for u,v in zip(ring.coords,ring.coords[1:]):
                length=math.dist(u,v)
                if length<10:continue
                if family=='res':
                    # Frame balcony stacks without changing apartment counts.
                    if length<16:continue
                    side=.45/length
                    for f in [.11,.89]:
                        panel(s,g,'Bay2 sandstone',u,v,1.7,h-.28,.31,f-side,f+side)
                    panel(s,g,'Bay2 stone',u,v,3.55,4.18,.35,.012,.988)
                elif family=='business':
                    for f in (.043,.956):
                        panel(s,g,'Bay2 soft',u,v,1.5,h-.39,.37,f-.37/length,f+.37/length)
                    for z in [4.45,h-1.45]+([h*.5] if h>64 else []):
                        panel(s,g,'Bay2 haze',u,v,z,z+.58,.38,.007,.993)
                else:
                    panel(s,g,'Bay2 stone',u,v,3.24,3.93,.21,.007,.993)
                sides+=1
        districts[district]+=1
        types[family]+=1
        towers+=int(h>=80)
        features=['屋面收边']
        if count:features.append('设备小间')
        if sides:features.append({'res':'阳台侧框','business':'幕墙边框与层带','public':'首层檐带'}[family])
        if k in ('B2287','B2288','B2289','B2207','B1529'):
            outcome[k]=('香港大学深圳医院','按航片及各翼轮廓估绘内凹设备区、分层窗带和立面竖框，保留主体高度。')
            continue
        outcome[k]=(district,'、'.join(features)+'依原有轮廓按同类建筑估绘，未逐栋核实。')
    assert sum(skipped.values())+len(outcome)==len(rows)
    return outcome,dict(parts=len(outcome),districts=dict(districts),families=dict(types),tall=towers,skipped=dict(skipped))

def layer(data,*keys):
    arrays=[]
    for name in keys:
        v,f=data['surfaces'][name]
        arrays.append(sp.polygons(np.asarray(v)[np.asarray(f)]))
    return np.concatenate(arrays)

def near(index,xy,gap):
    points=sp.points(xy)
    result=np.zeros(len(xy),dtype=bool)
    result[index.query(points,predicate='dwithin',distance=gap)[0]]=True
    return result

def street_positions(base,roads,buildings,walk,water,rows,plans):
    # Pair street-tree stems and crowns geometrically instead of relying on
    # material ordering. Translate both rigidly. No accessors are resized.
    crowns=[]
    barks=[]
    anchors=[]
    doc,blob=base
    for mesh,mat,p in indexed(base):
        if mesh not in ('Landscape/Street canopy','Landscape/Schematic tree canopy'):continue
        bark=mat=='Urban bark'
        park=mat.startswith('Leaf')
        count=75 if park else 24 if bark else 105
        ix=_array(doc,blob,p['indices']).reshape(-1,count)
        vertices=points(base,p,count)
        for j,v in enumerate(vertices):
            centre=v.mean(axis=0)
            if park:anchors.append(centre[[0,2]])
            else:(barks if bark else crowns).append((p['attributes']['POSITION'],ix[j],centre[[0,2]],v[:,1].max()))
    old=np.array([c[2] for c in barks])
    dist,links=cKDTree([c[2] for c in crowns]).query(old)
    assert len(set(links))==len(crowns)==len(barks) and dist.max()<.08
    wallkeys=list(plans)
    wallhits=buildings.query(sp.points(old),predicate='within')
    conflict=set(np.where(near(roads,old,.01))[0])
    road_hits=len(conflict)
    for i,j in zip(*wallhits):
        r=rows[wallkeys[j]]
        if r[6]<crowns[links[i]][3] and r[5]>.8:conflict.add(i)
    positions=old.copy()
    adjusted=set()
    moved=[]
    # Search locally along the nearest verge, preserving adjacent spacing.
    offsets=np.array([(math.cos(t)*r,math.sin(t)*r) for r in np.arange(1.5,43,.85) for t in np.arange(48)*math.tau/48])
    for i in sorted(conflict):
        xy=old[i]+offsets
        mask=(~near(buildings,xy,1.85)&~near(roads,xy,1.02)&~near(walk,xy,.34)&~near(water,xy,1.2))
        xy=xy[mask]
        if not len(xy):continue
        valid=cKDTree(np.delete(positions,i,axis=0)).query(xy)[0]>4.7
        if not valid.any():continue
        target=xy[np.argmax(valid)]
        offset=target-old[i]
        for ident,inds,_,_ in [barks[i],crowns[links[i]]]:
            points3d=_array(doc,blob,ident)
            points3d[np.unique(inds)]+=np.array([offset[0],0,-offset[1]],dtype='float32')
            adjusted.add(ident)
        positions[i]=target
        moved.append([*map(float,np.round(old[i],2)),*map(float,np.round(target,2))])
    for ident in adjusted:
        points3d=_array(doc,blob,ident)
        doc['accessors'][ident].update(min=points3d.min(0).tolist(),max=points3d.max(0).tolist())
    assert len(moved)==len(conflict),(moved,conflict)
    return np.concatenate([positions,anchors]),dict(road=road_hits,wall=len(conflict)-road_hits,moved=moved)

def sapling(s,g,x,y,r,t,i,wet):
    # Two rings and shared smooth normals limit the cost of distant woodland.
    height=r*(1.35 if wet else 2.42+.21*math.sin(i))
    verts=[(x,y,height+.27)]
    normals=[(0,0,1)]
    faces=[]
    for row in (0,1):
        for j in range(5):
            angle=t+(j+.4*row)*math.tau/5
            u,v=math.cos(angle),math.sin(angle)
            radius=r*(.83 if row==0 else .95)*(.96+.04*math.sin(i+17*j))
            verts.append((x+u*radius,y+v*radius,.27+height*((.81 if row==0 else .43)+.06*math.sin(i+j))))
            normals.append((.8*u,.8*v,.6 if row==0 else -.6))
    verts.append((x,y,.27+height*.29))
    normals.append((0,0,-1))
    for j in range(5):
        a=1+j
        b=1+(j+1)%5
        faces.extend(((0,a,b),(a,a+5,b+5,b),(11,b+5,a+5)))
    if wet:variant=(1,3,2)[i%3]
    else:variant=(1,0,4,3,2,3,5,2,0)[i%9]
    s.mesh(g,'Bay2 grove'+str(variant),verts,faces,normals)
    bottom=[]
    for j in range(3):
        u,v=math.cos(t+j*math.tau/3),math.sin(t+j*math.tau/3)
        bottom.append((x+u*.058*r,y+v*.058*r,.14))
    stem=bottom+[(a,b,.35*height+.36)for a,b,_ in bottom]
    s.mesh(g,'Bay2 twig',stem,[(0,1,4,3),(1,2,5,4),(2,0,3,5)],[(0,0,1)]*6)

def plant(s,base,d,w,plans,rows):
    roads=sp.STRtree(layer(d,'road','viaduct'))
    buildings=sp.STRtree(list(plans.values()))
    walk=sp.STRtree(np.concatenate([layer(d,'path','plaza','pitch','playground','track'),layer(w,'cycle','walk','quay')]))
    water=sp.STRtree(layer(d,'sea','pond','water_line','stream','shoal','foreshore'))
    existing,stats=street_positions(base,roads,buildings,walk,water,rows,plans)
    special=sp.STRtree([box(*b)for b in EXCLUDE+[
        (-2068,1130,-775,2535),(-1540,331,-1021,545),(-1505,665,-993,970),
        (-726,-1109,172,-271),(-1345,-991,-984,-461),(-421,131,-307,258),
        (1620,163,3020,395),(2200,459,2402,1385),(1747,989,1920,1174)]])
    # Distinguish fairways and open grass from tree cover. The registered
    # Sentinel-derived colour raster is a proxy for density, not tree positions.
    tint=np.asarray(Image.open(ROOT/'data/houhai/ground-tint.png').convert('RGB'),dtype='float32')
    rng=np.random.default_rng(312116)
    src=[]
    for kind,area in [('wood',102),('grass',261),('wetland',184)]:
        tris=layer(d,kind)
        areas=sp.area(tris)
        total=areas.sum()
        tri=tris[rng.choice(len(tris),int(total/area),p=areas/total)]
        a,b,c=sp.get_coordinates(tri).reshape(-1,4,2)[:,:3].transpose(1,0,2)
        uv=rng.random((len(a),2))
        uv[uv.sum(1)>1]=1-uv[uv.sum(1)>1]
        xy=a+uv[:,0:1]*(b-a)+uv[:,1:2]*(c-a)
        src.extend((q,kind) for q in xy)
    # Higher-resolution imagery shows planted residential courtyards,
    # hospital gardens and a densely planted stretch east of the hospital.
    pockets=[(-1808,-1112,-1380,-732,106),(-413,1929,-46,2271,158),
             (4541,811,4808,961,114),(3936,2214,4242,2540,88),
             (-2477,-333,-2101,-11,157),(4970,587,5460,882,88)]
    for x0,y0,x1,y1,area in pockets:
        xy=rng.uniform((x0,y0),(x1,y1),(int((x1-x0)*(y1-y0)/area),2))
        src.extend((q,'garden') for q in xy)
    # Use strong vegetation signatures in residential and road verges missing
    # explicit park tags only outside the existing mapped lawns.
    yy,xx=np.where((tint[::2,::2,1]-tint[::2,::2,0]>21)&(tint[::2,::2,1]-tint[::2,::2,2]>24))
    xy=np.column_stack((xx*10-2745,3095-yy*10))+rng.uniform(-4,4,(len(xx),2))
    mapped=sp.STRtree(layer(d,'wood','grass','wetland'))
    src.extend((q,'verge') for q in xy[(rng.random(len(xx))<.5)&~near(mapped,xy,3.1)])
    xy=np.array([v[0] for v in src])
    kinds=np.array([v[1] for v in src])
    x,y=xy.T
    red,green,blue=tint[np.clip(((3100-y)/5).astype(int),0,865),np.clip(((x+2750)/5).astype(int),0,1709)].T
    strong=(green-red>17)&(green-blue>22)
    mixed=(green-red>8)&(green-blue>17)
    wet=kinds=='wetland'
    allowed=(kinds=='garden')|strong|((kinds=='wood')&mixed)|wet
    allowed&=~near(special,xy,2)
    # Keep broad lawns open. Encourage clusters along their edges.
    allowed&=(kinds!='grass')|(rng.random(len(xy))<.25)|near(walk,xy,13)
    radii=rng.uniform(2.2,4.65,len(xy))*np.where(wet,.72,np.where(kinds=='verge',.76,1))
    allowed&=~near(roads,xy,radii+.19)&~near(buildings,xy,radii+.34)&~near(water,xy,radii+.15)&~near(walk,xy,radii+.13)
    allowed&=cKDTree(existing).query(xy)[0]>radii+1.7
    occupied=defaultdict(list)
    selected=[]
    tally=Counter()
    zones=Counter()
    for i in np.nonzero(allowed)[0]:
        a,b=xy[i]
        cell=(math.floor(a/8.0),math.floor(b/8.0))
        r=radii[i]
        if any((u-a)**2+(v-b)**2<(.81*(r+w))**2 for dx in [-1,0,1] for dy in [-1,0,1]
               for u,v,w in occupied.get((cell[0]+dx,cell[1]+dy),[])):continue
        occupied[cell].append((a,b,r))
        selected.append(i)
        tally[str(kinds[i])]+=1
        zones[zone(a)]+=1
        sapling(s,'Landscape/Regional woodland/'+zone(a),a,b,r,rng.uniform(0,math.tau),int(i),wet[i])
    assert len(zones)==len(BANDS)
    stats.update(added=len(selected),category=dict(tally),districts=dict(zones),conflicts={})
    for key,tree in [('roads',roads),('water',water),('building',buildings),('pedestrian_and_sports',walk)]:
        hits=int(near(tree,xy[selected],radii[selected]).sum())
        assert hits==0
        stats['conflicts'][key]=hits
    return stats

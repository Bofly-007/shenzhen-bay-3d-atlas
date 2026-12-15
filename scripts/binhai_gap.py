"""Sunken portals of Binhai Avenue at the super-headquarters district.

The two adjacent OpenFreeMap tiles 14-13378-7139 and 14-13379-7139 record
tunnel features 9287316622, 12656858662, 12656858672, 12034263092. Their
endpoints meet the surface axes below (local metres, east / north). The tile
generator in prepare_district skips tunnels and buffers all ends with round
caps. Only these eight approach segments are rebuilt. Profile, tunnel reveal,
lane counts and planting are illustrative, not an engineering survey.
"""
import math
import numpy as np
import shapely as sp
from shapely.geometry import Polygon
from atlas2_sites import parts,slab,tree
from yuehai_streets import flat
from bay_blocks import union,oval
from replace_mapped_parts import _array
from yuehai_streets import surface

GROUP='Streets/Binhai portals/'
PORTALS=[
    ((1862.4,422.2),(1772,421.13),6),
    ((1862.4,408.4),(1772,407.86),7.5),
    ((1862.4,384.1),(1772,383),7.5),
    ((1715.1,355.5),(1643.7,348.68),6),
    ((3003.7,432.1),(3092,432.51),6),
    ((2920.4,415.6),(3016,415.87),7.5),
    ((2920.9,396.3),(3016,396.69),7.5),
    ((2984.4,378.6),(3036.4,379.05),6)]
PALETTE={'asphalt':'92938e','mouth':'555b5c','depth':'303b3e','shadow':'20292a',
         'stripe':'eae6d8','edge':'e5cd77','tile':'c9c7bd','wall':'abaea6',
         'seam':'7e8989','portal':'e5e3db','steel':'899493','bed':'829a58',
         'cover':'a7b875','light':'fde9b3','dark':'4b5958'}


def material(key):
    return 'Bay2 Binhai '+key


def recut(s,base,replace,area):
    """Retain all exterior fragments, including their source coordinates and UVs."""
    doc,blob=base
    count=0
    for mesh in doc['meshes']:
        if mesh['name'] not in ('Base/Ground','Base/Interpreted satellite land cover',
                'Landscape/Parkland','Streets/Road network','Streets/Street and parcel paving',
                'Streets/Road markings and furniture'):continue
        for p in mesh['primitives']:
            mat=doc['materials'][p['material']]
            if mat['name'] not in ('Land and city blocks','Sentinel 2 interpreted land cover',
                    'Park lawns','Road surface','Urban lane','Urban paving paving'):continue
            ai=p['indices']
            v=_array(doc,blob,p['attributes']['POSITION'])
            ix=_array(doc,blob,ai).reshape(-1,3)
            if ai in replace:ix=np.frombuffer(replace[ai],dtype=ix.dtype).reshape(-1,3)
            faces=v[ix]
            eligible=np.flatnonzero((faces[:,:,1].min(axis=1)>=0)&
                (faces[:,:,0].max(axis=1)>1630)&(faces[:,:,0].min(axis=1)<3100)&
                (faces[:,:,2].min(axis=1)<-330)&(faces[:,:,2].max(axis=1)>-450))
            if not len(eligible):continue
            tris=sp.polygons(faces[eligible][:,:,[0,2]]*[1,-1])
            hit=sp.intersects(area,tris)&(sp.area(tris)>1e-8)
            if not hit.any():continue
            keep=np.ones(len(ix),bool);keep[eligible[hit]]=False
            replace[ai]=ix[keep].tobytes()
            count+=int(hit.sum())
            name=material('edge patch '+str(ai))
            uv=None
            if 'TEXCOORD_0' in p['attributes']:
                src=doc['accessors'][p['attributes']['TEXCOORD_0']]
                view=doc['bufferViews'][src['bufferView']]
                assert src['type']=='VEC2' and src['componentType']==5126 and 'byteStride' not in view
                uv=np.frombuffer(blob,dtype='<f4',count=src['count']*2,
                    offset=view.get('byteOffset',0)+src.get('byteOffset',0)).reshape(-1,2)
                paint=mat['pbrMetallicRoughness']
                tex=doc['textures'][paint['baseColorTexture']['index']]
                image=doc['images'][tex['source']]
                buf=doc['bufferViews'][image['bufferView']]
                off=buf.get('byteOffset',0)
                assert image['mimeType']=='image/png'
                s.texture(name,blob[off:off+buf['byteLength']],paint['metallicFactor'],paint['roughnessFactor'])
            else:s.materials[name]=dict(mat,name=name)
            g=GROUP+'Retained margins'
            for j,t in zip(eligible[hit],tris[hit]):
                rest=t.difference(area)
                if rest.is_empty:continue
                z=float(faces[j,0,1])
                assert np.ptp(faces[j,:,1])<1e-5
                if uv is not None:
                    xy=faces[j][:,[0,2]]*[1,-1]
                    transform=np.linalg.solve(np.c_[xy,np.ones(3)],uv[ix[j]])
                for part in parts(rest):
                    for tri in sp.get_parts(sp.constrained_delaunay_triangles(part)):
                        coords=list(sp.orient_polygons(tri).exterior.coords)[:3]
                        verts=[(x,y,z) for x,y in coords]
                        patch=np.c_[coords,np.ones(3)]@transform if uv is not None else None
                        s.mesh(g,name,verts,[(0,1,2)],uv=patch)
    return count


def approach(s,idx,head,tail,w):
    g=GROUP+('West' if idx<4 else 'East')+'/Ramp '+str(idx+1)
    length=math.dist(head,tail)
    co,si=(tail[0]-head[0])/length,(tail[1]-head[1])/length
    def pt(x,y,z):
        return head[0]+co*x-si*y,head[1]+si*x+co*y,z
    def ground(x):
        # Ease the gradient at the junctions, retaining a usable straight
        # transition on the short southern auxiliary ramp beside the east fork.
        u=max(0,min(x/length,1))
        t=.09
        v=u*u/(2*t) if u<t else 1-t-(1-u)**2/(2*t) if u>1-t else u-t*.5
        return -2.58+3.62*v/(1-t)
    def polygon(lo,hi,u,v):
        return Polygon([pt(x,y,0)[:2] for x,y in ((lo,u),(hi,u),(hi,v),(lo,v))])
    def face(mat,*verts):
        s.mesh(g,material(mat),[pt(*p)for p in verts],[(0,1,2,3)])
    def stripe(mat,i,j,a,b,delta=.055):
        z1=ground(i)+delta;z2=ground(j)+delta
        face(mat,(i,a,z1),(j,a,z2),(j,b,z2),(i,b,z1))
    def beam(mat,p,q,r):
        s.rod(g,material(mat),pt(*p),pt(*q),r,6)
    # Keep the tunnel cutouts in the original carriageway envelope.
    edge=w-(.39 if idx in (0,1) else .055)
    back=-w-.12
    shape=polygon(back,length,-edge,edge)
    cap=polygon(back,7,-edge,edge)
    slab(s,g,'Binhai wall',cap,2.31,2.95)
    slab(s,g,'Binhai portal',polygon(6.36,7.2,-edge,edge),2.17,3.03)
    slab(s,g,'Binhai cover',polygon(back+.33,6.35,-edge+.38,edge-.38),2.95,3.11)
    for y in (-edge+.92,edge-.92):
        slab(s,g,'Binhai bed',polygon(back+.94,5.91,y-.27,y+.27),3.11,3.47)
    face('shadow',(back,-edge,-2.59),(back,edge,-2.59),(back,edge,2.34),(back,-edge,2.34))
    width=edge-.62
    n=4 if w>7 else 3
    intervals=[back,0.,*[float(x) for x in np.arange(3.,length,3.)],length]
    for i,j in zip(intervals,intervals[1:]):
        pavement='depth' if i<6 else 'mouth' if i<12 else 'seam' if i<18 else 'asphalt'
        stripe(pavement,i,j,-edge,edge,0)
        for u in range(1,n):
            y=-width+2*width*u/n
            if i>=0 and i%9<3:stripe('stripe',i,j,y-.073,y+.073)
        for side in (-1,1):
            y=side*(width-.19)
            stripe('edge' if side<0 else 'stripe',i,j,y-.086,y+.086)
            a=side*edge;b=side*width
            hi=2.32 if i<9 else 1.76
            face('wall',(i,a,-2.67),(j,a,-2.67),(j,a,hi),(i,a,hi))
            face('tile' if i>=6 else 'seam',(i,b,ground(i)),(j,b,ground(j)),(j,b,hi),(i,b,hi))
            face('portal',(i,a,hi),(j,a,hi),(j,b,hi),(i,b,hi))
            if i>=9:
                beam('steel',(i,b,1.96),(j,b,1.96),.064)
                beam('steel',(i,b,1.75),(i,b,1.99),.064)
            if i>0 and i%12==0:
                beam('seam',(i,b,ground(i)+.05),(i,b,hi-.07),.045)
            if i<10 and i>=0:
                beam('light',(i,b*.99,1.77),(i+1.2,b*.99,1.77),.09)
    for side in (-1,1):
        slab(s,g,'Binhai portal',polygon(6.43,7.2,*sorted((side*width,side*edge))),-2.61,2.26)
    return shape


def build(s,base,d,plans,rows,replace,skip):
    for k,c in PALETTE.items():s.mat(material(k),c,.025,.8)
    ramps=[approach(s,i,*spec) for i,spec in enumerate(PORTALS)]
    section=sp.union_all(ramps)
    roads=surface(d,'road',(1600,315,3120,460))
    # Only use the unpaved central strips already present between the roads.
    medians=sp.union_all([Polygon([(1773,392),(1860,393),(1860,400),(1773,399)]),
                         Polygon([(2921,404.1),(3015,404.5),(3015,407.9),(2921,407.6)])])
    medians=medians.difference(roads.buffer(.18)).difference(section.buffer(.15))
    slab(s,GROUP+'Median','Binhai tile',medians,.19,1.14)
    slab(s,GROUP+'Median','Binhai bed',medians.buffer(-.29,join_style='mitre'),1.14,1.52)
    assert abs(sum(p.area for p in ramps)-section.area)<.001
    assert section.bounds[3]<471 and not any(p.intersects(section) for p in plans.values())
    # At the edge of the turf deck the satellite base previously left a
    # rectangular colour break. Feather the lawn up to the portal roofs.
    ends=union(oval(1862,405,65,33,3),oval(2919,403,82,34),oval(2973,428,51,11),
               oval(2983,379,48,11),oval(1720,356,31,12,4))
    keepout=union(roads,section,medians,surface(d,'path',(1600,300,3130,470)),
                  surface(d,'pond',(1600,300,3130,470)))
    verge=ends.difference(keepout.buffer(.66))
    flat(s,GROUP+'Lawn','Binhai cover',verge,.81)
    beds=verge.intersection(section.buffer(6)).difference(section.buffer(1.3))
    flat(s,GROUP+'Lawn','Binhai bed',beds,.92)
    for i,(x,y) in enumerate([(1876,427),(1878,414),(1879,385),(1892,393),(1886,422),
            (2909,421),(2907,396),(2896,407),(2971,381),(2985,423),(2998,417),
            (2940,383),(2948,431),(1731,355),(1723,363)]):
        if verge.contains(oval(x,y,3.1,3.1)):tree(s,GROUP+'Lawn',x,y,.82,2.74,i)
    patches=recut(s,base,replace,section)
    return dict(portals=len(ramps),cut_m2=round(section.area,2),
                median_m2=round(medians.area,2),restored_source_faces=patches,
                surface_level=1.04,deck_level=-2.58,headroom_m=4.75)

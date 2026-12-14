"""Joined outdoor walks for the local Houhai revision. Coordinates in metres."""
import math

import numpy as np
import shapely as sp
from scipy.interpolate import PchipInterpolator

from atlas2_audit import meshes, shape
from mixc import GROUP, interpolate
from yuehai_streets import WALKS

PROM = GROUP + '/Elevated promenade'
RETAIL = 'Landmarks/Houhai shopping terraces/Covered walk'


def walk_sampler(base):
    """Interpolate exported walk triangles, including the clipped park edge."""
    tris = np.concatenate([v[f] for g,v,f in meshes(*base) if g == WALKS]).astype(float)
    xy = tris[:,:,[0,2]] * [1,-1]
    faces = sp.polygons(xy)
    index = sp.STRtree(faces)

    def sample(point):
        hits = index.query(sp.Point(point), predicate='intersects')
        assert len(hits), point
        i = hits[0]
        weights = np.linalg.solve(np.vstack((xy[i].T, np.ones(3))), [*point,1])
        return float(weights @ tris[i,:,1])
    return sample, sp.union_all(faces)


def build(s, base, roads):
    sample, walks = walk_sampler(base)
    plan = base[0]['extras']['footprints']
    stats = {}

    def span(name, group, points, width, levels, supports, anchors, park=False, covered=False):
        route = sp.LineString(interpolate(points))
        length = route.length
        for k,xy in zip(anchors, (points[0],points[-1])):
            if k:
                assert shape(plan[k]).contains(sp.Point(xy)), (name,k,xy)
        final = sample(points[-1]) if park else levels[-1][1]
        profile = PchipInterpolator(*zip(*levels, (length,final)))
        count = math.ceil(length / 1.45)
        vertices, faces, fascia, rail = [], [], [], []
        clearance = 1e6
        max_slope = 0
        cap = []

        def section(d):
            point = route.interpolate(d)
            a = route.interpolate(max(0,d-.8))
            b = route.interpolate(min(length,d+.8))
            normal = np.array([a.y-b.y,b.x-a.x])/a.distance(b)
            w = np.interp(d,[length-25,length-3],[width,2.85]) if park else width
            return np.array(point.coords[0]), normal*w/2, float(profile(d))

        for i,d in enumerate(np.linspace(0,length,count+1)):
            c, side, z = section(d)
            pair = [c+side,c-side]
            # The last cross section sits entirely inside the existing walk.
            top = [sample(q) if park and i == count else z for q in pair]
            v = [(*q,h) for q,h in zip(pair,top)]
            vertices += v + [(x,y,h-.68) for x,y,h in v]
            j = i*4
            if i:
                a = j-4
                faces.append((a,a+1,j+1,j))
                fascia.extend([(a+2,a,j,j+2),(a+1,a+3,j+3,j+1),(a+3,a+2,j+2,j+3)])
                quad = sp.Polygon([vertices[m][:2] for m in faces[-1]])
                assert quad.is_valid
                if quad.intersects(roads):
                    clearance = min(clearance, min(vertices[m][2] for m in faces[-1])-.68-1.04)
                max_slope = max(max_slope, abs(z-previous)/(length/count))
            previous = z
            rail.append(v)
            if covered:
                cap += [(x,y,h+4.16) for x,y,h in v]
        end = count*4
        fascia.extend([(0,2,3,1),(end,end+1,end+3,end+2)])
        s.mesh(group+'/Deck','Bay2 path',vertices,faces)
        s.mesh(group+'/Fascia','Bay2 porcelain',vertices,fascia)
        assert clearance > 4.5, (name,clearance)
        if covered:
            s.mesh(group+'/Canopy','Bay2 clear',cap,
                   [(i,i+1,i+3,i+2) for i in range(0,count*2,2)])
        for i,pair in enumerate(rail):
            if park and i>count-6:
                continue
            for n,(x,y,z) in enumerate(pair):
                if i%2 == 0:
                    s.rod(group,'Bay2 frame',(x,y,z),(x,y,z+(4.18 if covered else 1.14)),.092,6)
                if i:
                    X,Y,Z = rail[i-1][n]
                    for h,r,m in [(-.32,.13,'trim'),(.11,.15,'edge'),(.65,.05,'rail'),(1.17,.088,'frame')]:
                        s.rod(group,'Bay2 '+m,(X,Y,Z+h),(x,y,z+h),r,6)
                    if covered:
                        s.rod(group,'Bay2 edge',(X,Y,Z+4.18),(x,y,z+4.18),.20,6)
            if covered and i:
                a,b = (cap[2*i-2],cap[2*i+1]) if i%2 else (cap[2*i-1],cap[2*i])
                s.rod(group,'Bay2 edge',a,b,.13,6)
            if i%5 == 0 and i and i<count-3:
                s.rod(group,'Bay2 trim',*pair,.035,4)

        for d in supports:
            c, side, z = section(d)
            assert roads.distance(sp.Point(c))>1.2
            if park:
                assert walks.distance(sp.Point(c))>1
            # A splayed pair beneath a shared crosshead.
            s.rod(group,'Bay2 stone',(*c,.04),(*c,z-1.74),.66,10)
            for sign in (-1,1):
                s.rod(group,'Bay2 chalk',(*c,z-2.75),(*(c+side*.68*sign),z-.73),.32,8)
            s.rod(group,'Bay2 trim',(*(c+side*.83),z-.86),(*(c-side*.83),z-.86),.29,8)
        if park:
            edge = np.array(rail[-1])
            error = max(abs(sample(p[:2])-p[2]) for p in np.linspace(*edge,31))
            assert error < .025, error
            stats['park_join'] = dict(end=edge.tolist(),max_error_m=round(error,5),
                                      old_gap_m=round(walks.distance(sp.Point(-535,-320)),2))
        stats[name] = dict(length_m=round(length,2), min_model_clearance_m=round(clearance,2),
                           max_slope=round(max_slope,4), piers=len(supports), end_height_m=round(final,2))

    span('park',PROM+'/Park',
         [(-555,-228),(-544,-232),(-532,-238),(-524,-249),(-519,-261),(-518,-274),
          (-521,-289),(-527,-304),(-533,-314),(-540,-319),(-548,-321.9),(-555,-321.4)],
         5.2,[(0,8.55),(43,8.55),(69,7.96),(93,6.63),(121,3.98)],
         [15,41,68,96,114], ['B2593',None], park=True)
    span('west',PROM+'/West',[(-657,-212),(-645,-215),(-631,-218),(-617,-221),(-604,-225)],
         4.7,[(0,8.35),(38,8.35)],[9,44],['B1559','B2593'])
    span('shopping',RETAIL,[(-1500,140),(-1461,136),(-1433,133),(-1407,130)],
         6.5,[(0,6.0),(39,8.52),(75,8.52)],[26,54,81],['B2770','B2804'],covered=True)
    return stats


def clear_fixtures(doc,blob):
    """Translate one street light and one tree along the same verge. Preserve all triangles."""
    counts={'Streets/Lamps and transit':24,'Streets/Road markings and furniture':32,
            'Landscape/Yuehai verges':140}
    deck=None
    for path,v,t in meshes(doc,blob):
        if path==PROM+'/Park/Deck':
            deck=sp.union_all(sp.polygons(v[t][:,:,[0,2]]*[1,-1]))
        if path not in counts:
            continue
        tree=path.startswith('Landscape')
        if tree and v[:,1].max()<2:
            continue
        mask=(v[:,0]>-521)&(v[:,0]<-515)&(v[:,2]>277)&(v[:,2]<283)
        if mask.any():
            assert not (mask[t].any(axis=1)^mask[t].all(axis=1)).any()
            counts[path]-=int(mask.sum())
            v[mask]+=([7.4,0,1.9] if tree else [-12,0,-3.1])
    assert not any(counts.values()),counts
    for path,v,t in meshes(doc,blob):
        if path not in counts:
            continue
        high=v[(v[:,1]>4)&(v[:,2]>220)&(v[:,2]<329)&(v[:,0]>-560)&(v[:,0]<-510)]
        assert not sp.contains_xy(deck,high[:,0],-high[:,2]).any(),path

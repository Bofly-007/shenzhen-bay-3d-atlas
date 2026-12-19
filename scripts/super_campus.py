"""Super Campus landscape study. Units are map metres, elevations are illustrative."""
from math import sin, cos, pi
import random
import shapely as sp
from shapely.geometry import box, Polygon, Point, LineString
from city_detail import indexed
from replace_mapped_parts import _array
from hq_green_axis import CIVIC, cover, SOURCE
from shenwan_courts import clean, flat, tree, parts, slab, oval, rect, union, curve

AXIS=CIVIC+'/Super Campus'
SITES=(
    Polygon([(2201,462),(2396,462),(2393,736),(2249,736)]),
    Polygon([(2252,775),(2391,775),(2388,979),(2251,979)]),
    Polygon([(2251,1017),(2387,1017),(2382,1318),(2249,1370)]))
HARD=('车行道','桥面','在建道路','规划道路','水面')


def palette(s):
    for name,col in dict(moss='759754',tea='87ab67',meadow='abbe7f',rush='9faa60',
                         grassland='91b377',lime='b6c682',sand='e0d5bd',basalt='afac9f',
                         chalk='ede7d7',timber='b48d67',cove='6aa4a3',tin='bfc6c5',
                         satin='d9ded9',porcelain='eeeae0',silverReed='c0c8b0',
                         waterGlass='719399',shadowGlass='465f68',cloudGlass='94aeb1',
                         clearSky='b4c9c9',tinted='628189',brass='b39d76').items():
        s.mat('Bay2 '+name,col,.23 if 'Glass' in name else .045,.38 if 'Glass' in name else .71)


def belt(pts,w):
    return curve(pts,2.25).buffer(w/2,quad_segs=4)


def grove(s,g,area,seed,spacing,z=2.06,scale=1):
    """Irregular clusters. Sample an eroded site, keep every crown within its edge."""
    if area.is_empty:return 0
    rng=random.Random(seed)
    x,y,X,Y=area.bounds
    cells={}
    reach=5.5*scale
    patches=[(rng.uniform(x,X),rng.uniform(y,Y),rng.uniform(9,26))
             for _ in range(int((X-x)*(Y-y)/1280)+3)]
    count=0
    sp.prepare(area)
    for _ in range(int(4.4*(X-x)*(Y-y)/spacing**2)):
        a,b=rng.uniform(x,X),rng.uniform(y,Y)
        if not sp.contains_xy(area,a,b):continue
        thick=any((a-u)**2+(b-v)**2<r*r for u,v,r in patches)
        if not thick and rng.random()<.79:continue
        r=rng.uniform(2.05,5.4 if thick else 4.05)*scale
        i,j=int(a/reach),int(b/reach)
        if any((a-u)**2+(b-v)**2<((r+t)*(.81 if thick else 1.14))**2
               for m in range(i-2,i+3) for n in range(j-2,j+3) for u,v,t in cells.get((m,n),[])):continue
        if not area.contains(Point(a,b).buffer(r+.2,quad_segs=5)):continue
        cells.setdefault((i,j),[]).append((a,b,r))
        tree(s,g,a,b,z,r,rng.randrange(32))
        count+=1
    return count


def retain_coast(base):
    # The original batch combines shoreline trees and paths with axis geometry.
    # Filter only the latter. Keep all public terraces and off-site footpaths.
    out={}
    for name,mat,p in indexed(base):
        if name!=CIVIC or mat=='HQ public terraces':continue
        ix=_array(*base,p['indices']).reshape(-1,3)
        v=_array(*base,p['attributes']['POSITION'])[ix].mean(1)
        keep=(-v[:,2]<450)
        if mat=='HQ walkways':
            keep|=~sp.contains_xy(union(*SITES).buffer(.15),v[:,0],-v[:,2])
        out[p['indices']]=ix[keep].tobytes()
    return out


def crystal(s,g):
    # Diamond-shaped glazing on a low, asymmetrical lenticular skylight.
    # The ground perimeter is inset to leave a covered apron around the hall.
    def point(i,j,h=0):
        u=i/18
        t=2*pi*j/32
        r=cos(u*pi*.5)
        return (2338-7*u+r*(28*cos(t)-7*sin(t)),880+6*u+43*r*sin(t),
                4.72+8.75*sin(u*pi*.5)**1.52+r*1.36*cos(t+.4)+h)
    k=g+'/Crystal hill'
    for j in range(32):
        a,b=point(0,j),point(0,j+1)
        A,B=[(2338+.92*(x-2338),880+.92*(y-880),2.) for x,y,z in (a,b)]
        s.mesh(k,'Bay2 shadowGlass',[A,B,b,a],[(0,1,2,3)])
        s.rod(k,'Bay2 satin',A,a,.14,5)
        s.rod(k,'Bay2 chalk',a,b,.28,6)
    for i in range(18):
        for j in range(32):
            a,b,c,d=point(i,j),point(i,j+1),point(i+1,j+1),point(i+1,j)
            pair=[(0,1,2),(0,2,3)] if (i+j)%2 else [(0,1,3),(1,2,3)]
            s.mesh(k,'Bay2 '+('cloudGlass' if i<16 else 'clearSky'),
                   [a,b,c,d],pair)
            s.rod(k,'Bay2 satin',a,d,.086,4)
            if i%2==0:s.rod(k,'Bay2 satin',a,b,.111,4)
            if i<11:s.rod(k,'Bay2 satin',*((a,c) if (i+j)%2 else (b,d)),.082,4)
    for i in range(7):
        tile=oval(2338,880,36-i*.94,51-i*.95,9)
        band=tile.difference(tile.buffer(-.89)).intersection(box(2308,880,2365,944))
        slab(s,k,'chalk' if i%2==0 else 'sand',band,2.01,2.17+i*.16)


def amphitheatre(s,g,site):
    centre=oval(2285,585,47,54,-12)
    seat=box(2229,587,2345,653).difference(belt([(2281,609),(2276,648)],3.5))
    for i in range(10):
        p=centre.buffer(i*1.07)
        band=p.difference(p.buffer(-1.04)).intersection(seat).intersection(site)
        slab(s,g,'sand' if i%3 else 'moss',band,1.95,2.27+i*.30)
        flat(s,g,'timber',band.buffer(-.23),2.30+i*.30)
    slab(s,g,'timber',oval(2284,544,17,7,-6).intersection(site),1.99,2.74)
    return centre.buffer(10).intersection(seat)


def build(s,base,plans):
    bounds=box(2155,420,3290,1390)
    land=cover(*base,bounds)
    roads=sp.union_all([v for k,v in land.items() if k in HARD])
    bldg=sp.union_all([p for p in plans.values() if p.intersects(bounds)])
    mask=union(roads.buffer(.38),bldg.buffer(.88))
    site=clean(union(*SITES).difference(mask))
    main=belt([(2317,457),(2321,510),(2347,573),(2345,626),(2313,701),(2307,736),
               (2307,775),(2308,808),(2294,864),(2300,920),(2311,963),(2311,979),
               (2311,1017),(2304,1061),(2285,1118),(2290,1164),(2324,1240),(2298,1294),(2287,1353)],7.25)
    branches=union(*[belt(pts,w) for w,pts in [
        (4,[(2211,457),(2227,499),(2225,559),(2238,631),(2266,671),(2305,697),(2398,691)]),
        (4.9,[(2228,510),(2278,516),(2326,531),(2356,547),(2397,560)]),
        (4.6,[(2367,737),(2370,676),(2345,622)]),
        (6.6,[(2241,860),(2278,862),(2312,849),(2356,835),(2398,839)]),
        (4,[(2305,790),(2272,818),(2268,856),(2274,918),(2306,947)]),
        (5,[(2367,770),(2360,809),(2375,861),(2371,917),(2358,949),(2364,986)]),
        (4.7,[(2247,934),(2290,918),(2355,937),(2398,925)]),
        (4.7,[(2364,1013),(2344,1064),(2354,1133),(2365,1181),(2351,1224),(2323,1242)]),
        (4,[(2245,1105),(2285,1118),(2324,1095),(2352,1098),(2393,1114)]),
        (3.6,[(2244,1229),(2276,1215),(2316,1217),(2350,1226),(2398,1252)]),
        (3.6,[(2301,1293),(2273,1280),(2266,1252),(2276,1215),(2297,1181)])]])
    # Align entrances across both traffic corridors. Stop at the mapped carriageways.
    links=union(*(LineString([(x,y0),(x,y1)]).buffer(w/2,cap_style='flat')
                  for x,y0,y1,w in [(2307,733,778,7.3),(2311,975,1021,7.3),
                                     (2367,733,779,4),(2364,976,1022,4.8)]),
                box(2241,856.8,2263,863.2))
    links=links.difference(mask)
    g=AXIS
    plaza=union(oval(2335,879,43,66,10),oval(2304,853,36,31,-20))
    ponds=union(oval(2264,499,31,12,4),oval(2249,495,20,12,7),oval(2265,506,18,7,4),
                oval(2331,1146,14,24,-19),oval(2326,1132,16,10,-17)).intersection(site)
    promenade=union(main.intersection(site),links)
    paths=clean(union(branches.intersection(site),promenade))
    ponds=clean(ponds.difference(paths.buffer(1)))
    terraces=amphitheatre(s,g+'/Arts lawn',site.difference(paths))
    flat(s,g,'grassland',site,1.91)
    flat(s,g,'sand',plaza,1.976)
    for i in range(8):
        p=oval(2335,879,32+i*2,49+i*2.3,10)
        flat(s,g,'basalt',p.difference(p.buffer(-.27)).intersection(plaza),1.99)
    flat(s,g,'meadow',oval(2285,585,47,54,-12).intersection(site),1.958)
    flat(s,g,'rush',ponds.buffer(3.5).intersection(site),1.956)
    flat(s,g,'cove',ponds,1.994)
    flat(s,g,'chalk',paths.buffer(.53).difference(plaza).intersection(site),2.00)
    flat(s,g,'sand',paths,2.034)
    flat(s,g,'chalk',promenade,2.075)
    crystal(s,g)
    reserve=union(plaza,paths.buffer(.65),terraces,ponds.buffer(1.48),oval(2285,585,47,54,-12),
                  oval(2325,1068,15,21,-12),oval(2311,1188,18,22,16),oval(2285,688,20,19,8))
    wood=clean(site.difference(reserve))
    for i,(x,y,r,t) in enumerate([(2367,606,24,77),(2271,706,31,39),(2372,697,17,42),
                              (2273,797,24,47),(2370,958,42,25),(2266,1060,36,72),
                              (2366,1071,24,52),(2306,1133,20,31),(2352,1191,40,43),
                              (2280,1256,37,69),(2326,1290,49,25)]):
        p=oval(x,y,r,t,i*11).intersection(wood)
        flat(s,g,'tea' if i%2 else 'moss',p,1.934+i*.002)
    counts=[grove(s,g+'/Canopy',wood.intersection(q),850+i,spacing,1.94,scale)
            for i,(q,spacing,scale) in enumerate(zip(SITES,[8,8,6.3],[1,.95,1.22]))]
    for x,y,rx,ry in [(2324,1072,11,7),(2316,1185,11,8),(2285,688,12,7)]:
        deck=oval(x,y,rx,ry,20).difference(paths.buffer(.3))
        slab(s,g,'timber',deck,1.92,2.12)
        flat(s,g,'sand',deck.buffer(-1.25),2.14)
    assert paths.intersection(roads).area<.01 and site.intersection(bldg).area<.01
    assert all(paths.distance(Point(x,y))<.4 for x,y in [(2307,736),(2307,775),(2311,979),(2311,1017)])
    return dict(park_m2=round(site.area),trees_S_M_N=counts,paths_m2=round(paths.area),
                pools_m2=round(ponds.area),street_overlap_m2=0,source=SOURCE),roads

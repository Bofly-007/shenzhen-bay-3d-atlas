"""Athletics bowl at Shenzhen Bay. Axes are local metres east and north."""
import math
import shapely as sp
from shapely.geometry import LineString as Line,Point,box
from yuehai_streets import flat
from landmarks import Parts

ROOT='Landmarks/Shenzhen Bay Sports Center/'
RADIUS=36.50
STRAIGHT=84.39
LANE=1.22
PALETTE={
    'sbApron':'535e9a','sbTrack':'819edd','sbLane':'edf1fd','sbTurf':'538448',
    'sbStripe':'5f914d','sbBorder':'446f42','sbSmall':'426c4d','sbPitchLine':'eff6df',
    'sbBlue':'50787d','sbAqua':'709898','sbSeat':'9dbab0','sbRiser':'52676c',
    'sbAisle':'d2cdbf','sbTunnel':'35494e','sbPortal':'f3e7c6','sbBanner':'485f85',
}


def inner_pitch(s,x,y):
    field=ROOT+'Field and athletics/'
    axis=Line([(x,y-STRAIGHT/2),(x,y+STRAIGHT/2)])
    outer=axis.buffer(RADIUS+8*LANE,quad_segs=40)
    inner=axis.buffer(RADIUS,quad_segs=40)
    track=field+'Eight athletics lanes'
    flat(s,track,'sbApron',axis.buffer(49.65,quad_segs=40),2.31)
    flat(s,track,'sbTrack',outer.difference(inner),2.36)
    for lane in range(9):
        rad=RADIUS+lane*LANE
        q=axis.buffer(rad,quad_segs=40).exterior
        flat(s,track,'sbLane',q.buffer(.062,quad_segs=1),2.42)
    # Stagger the eight starting marks by their additional curve length.
    for i in range(8):
        run=2*math.pi*(i*LANE-(.10 if i else 0))
        angle=run/(RADIUS+i*LANE+.2)
        def pt(r):return x+r*math.cos(angle),y+STRAIGHT/2+r*math.sin(angle)
        start=Line([pt(RADIUS+i*LANE),pt(RADIUS+(i+1)*LANE)])
        flat(s,track,'sbLane',start.buffer(.102,cap_style='flat'),2.46)
        for sign in (-1,1):
            a=x+sign*(RADIUS+(i+.5)*LANE)
            for j in range(-2,3):
                s.box(track,'Bay2 sbLane',a,y+sign*(j*16+4),2.41,.39,.13,.046)
    for sign in (-1,1):
        s.box(track,'Bay2 sbLane',x+sign*(RADIUS+4*LANE),y-sign*STRAIGHT/2,2.43,8*LANE,.18,.045)
    pitch=field+'Football and training pitch'
    grass=box(x-34,y-52.5,x+34,y+52.5)
    assert inner.contains(grass)
    flat(s,pitch,'sbBorder',grass.buffer(.97).intersection(inner),2.34)
    flat(s,pitch,'sbTurf',grass,2.37)
    for i in range(0,12,2):
        flat(s,pitch,'sbStripe',box(x-34,y-52.5+i*8.75,x+34,y-52.5+(i+1)*8.75),2.393)
    def markings(lines):
        marks=sp.union_all([a.buffer(.097,cap_style='flat',quad_segs=2) for a in lines])
        flat(s,pitch,'sbPitchLine',marks,2.438)
    mid=Point(x,y)
    features=[grass.boundary,Line([(x-34,y),(x+34,y)]),mid.buffer(9.15).boundary,mid.buffer(.16)]
    for sign in (-1,1):
        Y=y+sign*52.5
        spot=Point(x,Y-sign*11)
        for w,d in [(40.32,16.5),(18.32,5.5)]:
            area=box(x-w*.5,min(Y,Y-sign*d),x+w*.5,max(Y,Y-sign*d))
            features.append(area.exterior)
            if w>20:features.append(spot.buffer(9.15,quad_segs=24).exterior.difference(area))
        features.append(spot.buffer(.145))
        for side in (-1,1):
            features.append(Point(x+side*34,Y).buffer(1).exterior.intersection(grass))
            u=x+side*3.66
            s.rod(pitch,'Bay2 sbPitchLine',(u,Y,2.42),(u,Y,4.88),.091,6)
            s.rod(pitch,'Bay2 sbPitchLine',(u,Y,4.88),(u,Y+sign*1.3,2.42),.058,5)
        s.rod(pitch,'Bay2 sbPitchLine',(x-3.66,Y,4.88),(x+3.66,Y,4.88),.086,6)
        for i in range(10):
            u=x-3.55+7.10*i/9
            s.rod(pitch,'Bay2 sbLane',(u,Y,4.8),(u,Y+sign*1.3,2.43),.023,4)
    # The smaller transverse pitch occupies the north infield in World Imagery.
    Y=y+62.35
    small=box(x-15.3,Y-7.5,x+15.3,Y+7.5)
    assert inner.contains(small)
    flat(s,pitch,'sbSmall',small,2.37)
    features.extend([small.exterior,Line([(x,Y-7.5),(x,Y+7.5)]),Point(x,Y).buffer(2.1).boundary])
    for side in (-1,1):
        features.append(Point(x+side*15.3,Y).buffer(5.1).boundary.intersection(small))
    markings(features)
    return axis,outer


def build(s,opening,roof_z):
    for key,col in PALETTE.items():
        s.mat('Bay2 '+key,col,.02,.79)
    x,y=opening.centroid.coords[0]
    axis,outer=inner_pitch(s,x,y)
    base=sp.orient_polygons(axis.buffer(49.44,quad_segs=40))
    end=opening.buffer(5.92,quad_segs=5)
    assert end.contains(base) and opening.contains(outer)
    bowl=ROOT+'Tiered stadium stands'
    mesh={k:Parts() for k in ('sbBlue','sbAqua','sbSeat','sbRiser','sbAisle','sbTunnel','sbPortal','sbBanner')}
    def quad(mat,a,b,c,d):
        mesh[mat].face([a,b,c,d])
    n=168
    rows=24
    profiles=[]
    gap=1e6
    max_z=0.
    for j in range(n):
        p=base.exterior.interpolate(j/n,normalized=True)
        a,b=p.coords[0]
        line=Line([(x,y),(x+2*(a-x),y+2*(b-y))])
        tip=end.boundary.intersection(line)
        X,Y=tip.coords[0]
        # A shallower bowl at the north and south ends, where the opening
        # runs close to the ends of the track. Check the undercroft on each ray.
        reach=math.hypot(X-a,Y-b)
        ceilings=[roof_z(a+(X-a)*i/8,b+(Y-b)*i/8) for i in range(9)]
        high=min(23.4,4.4+.59*reach,min(ceilings)-4.75)
        assert high>3.65
        gap=min(gap,min(ceilings)-high-.88)
        max_z=max(max_z,high+.88)
        profiles.append((a,b,X,Y,high))
    def at(j,k,z=None,lip=0):
        a,b,X,Y,high=profiles[j%n]
        t=k/rows
        level=3.47+(high-3.47)*(.84*t+.16*t*t)
        return (a+t*(X-a),b+t*(Y-b),(z if z is not None else level)+lip)
    def low(j,k):return at(j,k,z=at(j,k-1)[2])
    def strip(j,k,r,lip):
        return at(j,k+r,z=at(j,k)[2],lip=lip)
    for j in range(n):
        h=j+1
        sector=j//6
        aisle=j%6==0
        quad('sbBanner',at(j,0,2.29),at(h,0,2.29),at(h,0),at(j,0))
        for k in range(rows):
            portal=(j%12 in (5,6) and 9<=k<14)
            margin=j%12 in (4,7) and 9<=k<14
            walkway=aisle or k in (0,13,14,23)
            mat='sbTunnel' if portal else ('sbAisle' if walkway else 'sbRiser')
            quad(mat,at(j,k),at(h,k),low(h,k+1),low(j,k+1))
            quad(mat,low(j,k+1),low(h,k+1),at(h,k+1),at(j,k+1))
            if portal:
                if k==13:
                    quad('sbPortal',at(j,14),at(h,14),at(h,14,lip=.29),at(j,14,lip=.29))
                continue
            if walkway:continue
            col=('sbAqua','sbBlue','sbSeat','sbAqua')[(sector+int(k>14))%4]
            if k in (2,6,17,21):col='sbSeat'
            for side in (0,1):
                t0=.08+side*.49
                t1=t0+.42
                def seat(t,u,z):
                    v=strip(j,k,u,z)
                    w=strip(h,k,u,z)
                    return tuple(a+t*(b-a) for a,b in zip(v,w))
                quad(col,seat(t0,.17,.16),seat(t1,.17,.16),seat(t1,.82,.16),seat(t0,.82,.16))
                quad(col,seat(t0,.82,0),seat(t1,.82,0),seat(t1,.82,.51),seat(t0,.82,.51))
            if margin:
                edge=h if j%12==4 else j
                u=at(edge,k)
                v=at(edge,k+1)
                s.rod(bowl,'Bay2 sbPortal',u,(u[0],u[1],u[2]+.83),.073,5)
                s.rod(bowl,'Bay2 sbPortal',(u[0],u[1],u[2]+.83),(v[0],v[1],v[2]+.83),.086,5)
        quad('sbRiser',at(j,rows,.3),at(h,rows,.3),at(h,rows),at(j,rows))
        quad('sbPortal',at(j,rows),at(h,rows),at(h,rows,lip=.83),at(j,rows,lip=.83))
    for k,batch in mesh.items():batch.send(s,bowl,'Bay2 '+k)
    assert gap>=3
    return dict(track_lanes=8,lane_width_m=LANE,straight_m=STRAIGHT,kerb_radius_m=RADIUS,
                first_lane_m=round(2*STRAIGHT+math.tau*(RADIUS+.3),3),
                football_m=[105,68],training_m=[30.6,15],bowl_rows=rows,aisles=n//6,
                model_exits=n//12,outer_seating_top_m=round(max_z,2),
                min_roof_clearance_m=round(gap,2),track_beyond_opening_m2=round(outer.difference(opening).area,3))

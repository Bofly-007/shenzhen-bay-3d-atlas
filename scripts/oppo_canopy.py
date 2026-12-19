"""Continuous twin-lobed envelopes following the four registered OPPO roof marks."""
import math
import numpy as np
import shapely as sp
from scipy.interpolate import PchipInterpolator
from atlas2_sites import slab, rim, tree
from bay_blocks import oval, union
from talent_park import curve
from yuehai_streets import surface, flat
from oppo_revision import GROUP, MASSES, ORIGIN, HEIGHT, DESIGN, AERIAL

NOTE=('按获选设计和施工航片重绘连体曲面、凹入中庭、抬升入口和斜向步行通道。'
      '四个冠顶位置为影像校正估值，次峰高度、檐口与中庭尺度待核。')
TRACE=GROUP+'/Curved curtain wall'


def pair(s,index,first,second):
    # At each longitudinal station the two sides share a roof and an undercut.
    # The profiles close around both ends and sink to form one valley between peaks.
    _,x,y,a,b,_,h,dx,dy,_=MASSES[first]
    _,X,Y,A,B,_,H,DX,DY,_=MASSES[second]
    origin=np.array(ORIGIN)+[x,y]
    axis=np.array([X-x,Y-y])
    length=np.linalg.norm(axis)
    axis/=length
    cross=np.array([-axis[1],axis[0]])
    g=TRACE+('/West' if not index else '/East')
    left,right=(19.8,16.6) if not index else (18.5,17.)
    width,waist,width2=(26.25,15.8,19.2) if not index else (15.75,9.6,14.6)
    hm=(h+11)/2
    hm2=(H+11)/2
    valley=153 if not index else 113
    notch=24.5 if not index else 48
    # Shape-preserving curves through the four visible roof extrema.
    stations=np.array([-left,-left*.97,-left*.8,-left*.48,0,
                        length*.20,length*.55,length*.83,length,
                        length+right*.51,length+right*.83,length+right*.97,length+right])
    q=np.array([
        [hm+h*.149,hm-h*.158,0],[hm+h*.24,hm-h*.246,width*.255],[h-30,39,width*.61],
        [h-7,17,width*.92],[h,10.64,width],
        [h-6,12,width*.91],[valley,notch,waist],[H-4,13,width2*.9],[H,10.64,width2],
        [H-8,14,width2*.88],[H-30,35,width2*.59],
        [hm2+H*.22,hm2-H*.23,width2*.259],[hm2+H*.151,hm2-H*.154,0]])
    f=PchipInterpolator(stations,q,axis=0)
    u=np.unique(np.concatenate([np.linspace(stations[0],stations[-1],95),stations,
                                -left+left*np.array([.001,.006,.014,.065,.13]),
                                length+right-right*np.array([.001,.006,.014,.065,.13])]))
    hi,lo,w=f(u).T
    frac=np.clip(u/length,0,1)
    # Roof thrust and the curved spine of the central lobby.
    drift=np.outer(1-frac,[dx,dy])+np.outer(frac,[DX,DY])
    centre=origin+np.outer(u,axis)
    apex=h+(H-h)*frac
    # Keep a continuous vertical datum at the two end meridians. Using
    # each section's varying local height for drift twisted the end panes.
    def row(j,z,sign):
        t=np.clip((z-lo[j])/max(hi[j]-lo[j],.001),0,1)
        taper=(max(0,1-abs(2*t-1)**3.7))**.46
        tuck=1-.19*(1-t)**2
        dd=(.4 if index else 1.5)*math.sin(math.pi*frac[j])
        v=centre[j]+(z/apex[j])*drift[j]+cross*(dd+sign*w[j]*taper*tuck)
        return (*v,z)
    z_samples=(1-np.cos(np.linspace(0,math.pi,47)))*.5
    def sheet(tag,key,pts,faces=((0,1,2),(0,2,3))):
        s.mesh(g+'/'+tag,'Bay2 '+key,pts,faces)
    def rod(tag,key,p,r,w):
        if math.dist(p,r)>.002:s.rod(g+'/'+tag,'Bay2 '+key,p,r,w,5)
    for sign in [-1,1]:
        skin=np.array([[row(j,z,sign) for z in lo[j]+(hi[j]-lo[j])*z_samples] for j in range(len(u))])
        # Use smooth normals across the curved envelope while retaining a
        # separate panel grid. Share the normal on both end meridians.
        normal=np.cross(np.gradient(skin,axis=0),np.gradient(skin,axis=1))*(-sign)
        normal[0]=[*(-axis),axis.dot(drift[0])/h]
        normal[-1]=[*axis,-axis.dot(drift[-1])/H]
        normal/=np.maximum(.00001,np.linalg.norm(normal,axis=2)[:,:,None])
        for j in range(len(u)-1):
            mid=0<frac[j]<1 and .34<frac[j]<.74
            color='opIndigo' if mid else ('opSky' if j%12 in (0,1,2,3) else 'opVision')
            for i in range(len(z_samples)-1):
                nodes=[(j,i),(j+1,i),(j+1,i+1),(j,i+1)]
                z=skin[j,i,2]
                key='opCrown' if z>apex[j]-9 and not mid else color
                if z<18:key='opReturn'
                faces=((0,1,2),(0,2,3)) if sign<0 else ((0,2,1),(0,3,2))
                s.mesh(g+'/Vision glass','Bay2 '+key,[skin[t] for t in nodes],faces,
                       normals=[normal[t] for t in nodes])
                if j%2 or j==0 or w[j]<2:continue
                p0,p1=[skin[j,k] for k in [i,i+1]]
                r0,r1=[skin[j+1,k] for k in [i,i+1]]
                a0,a1=[normal[j,k] for k in [i,i+1]]
                depth=(.195 if j%10==0 else .108)*min(1,(len(z_samples)-2-i)*.33)
                color2='opWhite' if j%10==0 else 'opFin'
                sheet('Vertical fins',color2,[p0+a0*depth,p1+a1*depth,
                           p1+a1*depth+(r1-p1)*.15,p0+a0*depth+(r0-p0)*.15])
                if i>=39 and i<44 and j%5==0 and z>apex[j]-18:
                    rod('Crown ribs','opWhite',p0+a0*.18,p1+a1*.18,.104)
        # Intersect the actual glazing with each floor plane. At an end
        # the same level crosses several short panels before it reaches
        # the seam. Keep those spans so a floor line does not turn upwards.
        cells=np.stack([skin[:-1,:-1],skin[1:,:-1],skin[1:,1:],skin[:-1,1:]],axis=2).reshape(-1,4,3)
        axes=np.stack([normal[:-1,:-1],normal[1:,:-1],normal[1:,1:],normal[:-1,1:]],axis=2).reshape(-1,4,3)
        height=cells[:,:,2]
        for z in np.arange(15.3,max(h,H)-6,4.48):
            lower=height<z
            c,k=np.where(lower!=np.roll(lower,-1,axis=1))
            if not len(c):continue
            end=(k+1)%4
            f=((z-height[c,k])/(height[c,end]-height[c,k]))[:,None]
            vec=axes[c,k]*(1-f)+axes[c,end]*f
            mid=cells[c,k]*(1-f)+cells[c,end]*f+.135*vec
            thick=.32 if z<145 else .27
            for i,(q0,q1) in enumerate(mid.reshape(-1,2,3)):
                if np.linalg.norm(q0-q1)<.009:continue
                sheet('Spandrels','opWhite' if z<126 else 'opSilver',
                      [q0,q1,q1+[0,0,thick],q0+[0,0,thick]])
                j=c[i*2]//(len(z_samples)-1)
                if .34<frac[j]<.74:continue
                sheet('Shadow joints','opShade',[q0,q1,q1-[0,0,.31],q0-[0,0,.31]])
    # Terminate the trim flush at the measured height of each peak.
    for name,mats in s.groups.items():
        if name.startswith(g+'/'):
            for batch in mats.values():
                for j in range(1,len(batch.p),3):
                    if batch.p[j]>max(h,H):batch.p[j]=max(h,H)
    # Feet return into glazed lobby drums and inclined perimeter members.
    for m in (first,second):
        _,x,y,a,b,ang,*_=MASSES[m]
        X,Y=x+ORIGIN[0],y+ORIGIN[1]
        p=oval(X,Y,a*.42,b*.47,ang)
        slab(s,g+'/Lobby','opVision',p,2.22,19.2)
        for level in (6.5,11.1,14.06,17.1):
            rim(s,g+'/Lobby',p,level,'opSilver',.19,.18)
        for i in range(14):
            ax,ay=p.exterior.interpolate(i/14,normalized=True).coords[0]
            rod('Lobby','opWhite',(ax,ay,5.4),(ax+(ax-X)*.45,ay+(ay-Y)*.45,19.6),.23)
    assert np.allclose(hi[np.searchsorted(u,[0,length])],[h,H])
    return dict(peaks_m=[h,H],saddle_m=valley)


def build(s,plans,d,smoked=False):
    for k,c in dict(opSky='a7c7d9',opVision='93b6ca',opIndigo='607f9b',opFin='c6deeb',
                    opShade='7799ad',opWhite='f2f5ef',opCrown='b4d2df',opReturn='819cae',
                    opSilver='dde8ea',opPave='dedfd7',opLawn='98b37f').items():
        if smoked:
            # One curtain-wall specification through the crowns and the valley.
            c=dict(opSky='59788a',opVision='59788a',opIndigo='59788a',opCrown='59788a',
                   opReturn='536e80',opWhite='a0b3bb',opSilver='9bb1bb',
                   opFin='91a8b4',opShade='4d6b7d').get(k,c)
            s.mat('Bay2 '+k,c,.105,.51)
        else:s.mat('Bay2 '+k,c,.09,.31 if k in ('opSky','opVision','opCrown') else .53)
    heights=[pair(s,i,*bounds) for i,bounds in enumerate([(0,1),(2,3)])]
    # Arched, set-back atrium between the two banks; both sides are closed
    # at the bridge edge. The underside clears the pedestrian axis.
    g=GROUP+'/Lifted atrium'
    def at(i,k,t):
        f=i/36
        rise=math.sin(f*math.pi)
        x=1820+43*f
        y=1091-16*f+k*(13-3.4*rise)
        lo=22+30*rise
        return x,y,lo+t*(123+13*math.cos(f*math.pi)-12*rise-lo)
    for i in range(36):
        for k in (-1,1):
            for j in range(18):
                q=[at(i,k,j/18),at(i+1,k,j/18),at(i+1,k,(j+1)/18),at(i,k,(j+1)/18)]
                s.mesh(g,'Bay2 opIndigo',q,[(0,1,2),(0,2,3)])
            for t in np.linspace(0,1,20):
                s.rod(g,'Bay2 opFin',at(i,k,t),at(i+1,k,t),.128,5)
            if i%2==0:s.rod(g,'Bay2 opSilver',at(i,k,0),at(i,k,1),.113,6)
        for t in (0,1):
            s.mesh(g,'Bay2 opReturn',[at(i,-1,t),at(i,1,t),at(i+1,1,t),at(i+1,-1,t)],[(0,1,2),(0,2,3)])
    g=GROUP+'/Public promenade'
    road=surface(d,'road',(1750,990,1920,1180))
    plot=plans['I0140']
    walk=curve([(1784,1039),(1807,1058),(1833,1075),(1850,1108),(1864,1138)],2)
    cut=walk.buffer(4.8)
    posts=union(*(oval(ORIGIN[0]+x,ORIGIN[1]+y,a*.42,b*.47,t) for _,x,y,a,b,t,*_ in MASSES))
    assert posts.disjoint(cut)
    flat(s,g,'opPave',plot,1.89)
    flat(s,g,'opSilver',cut.intersection(plot),1.98)
    for k in (-1,1):
        stripe=walk.offset_curve(k*3.71).buffer(.135).intersection(plot)
        flat(s,g,'opFin',stripe,2.03)
    # Split public terraces on either side of the diagonal passage.
    bases=plot.buffer(-1.05).difference(cut).buffer(-5.8).buffer(5.8,quad_segs=8)
    overlap_at_grade=union(posts,bases).intersection(cut).area
    assert overlap_at_grade<.01
    for i,h in enumerate([5.76,10.82]):
        slab(s,g,'opIndigo',bases.buffer(-.92),1.85 if not i else 5.76,h-.65)
        slab(s,g,'opWhite',bases,h-.65,h)
        flat(s,g,'opPave',bases.buffer(-.57),h+.045)
        lawn=bases.buffer(-2.12).difference(bases.buffer(-4.93))
        flat(s,g,'opLawn',lawn,h+.083)
        rim(s,g,bases,h,'opSilver',.19,.68)
        bases=bases.buffer(-1.46)
    for band in sp.get_parts(bases.buffer(-2.2)):
        for j in range(0,int(band.length),9):
            x,y=band.exterior.interpolate(j).coords[0]
            if min(math.hypot(x-ORIGIN[0]-a,y-ORIGIN[1]-b) for _,a,b,*_ in MASSES)>17.2:
                tree(s,g,x,y,10.89,1.28,j)
    pts=np.concatenate([np.asarray(b.p).reshape(-1,3) for name,m in s.groups.items()
                        if name.startswith(GROUP+'/') for b in m.values()])
    hull=sp.MultiPoint(pts[:,[0,2]]*[1,-1]).convex_hull
    overlap=hull.intersection(road).area
    neighbours=sum(hull.intersection(p).area for k,p in plans.items() if k!='I0140' and p.intersects(hull))
    assert max(overlap,neighbours)<.01,(overlap,neighbours)
    assert abs(pts[:,1].max()-199.75)<.02,pts[:,1].max()
    return dict(pairs=heights,overhang_road_m2=round(overlap,3),
                neighbour_m2=round(neighbours,3),walk_overlap_m2=round(overlap_at_grade,4))

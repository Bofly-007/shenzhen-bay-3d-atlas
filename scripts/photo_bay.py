"""One Shenzhen Bay. Reconstruct only visible features supported by the KPF,
Vivien Liu and Parkland views, the CVU record and registered World Imagery.
The image-plane rooftop drift is not a displacement of the registered foundations.
"""
import math,shutil
import numpy as np
import shapely as sp
from shapely import affinity as af
from atlas2_audit import MODEL,ROOT,meshes,shape,write_csv,read_glb
from build_directory_atlas import combine
from build_atlas2 import verify,TABLES
from build_sites import links
from frames_houhai import ONE_KEYS,ONE,frame,inset,slab,rim,edges,parts
from repair_blocks import sync_tables
from scene import Scene
BASE=ROOT/'dist/frames/edition'
WORK=ROOT/'dist/photo/bay'
REPORT=ROOT/'全景建筑版/实景核对'
KPF='https://www.kpf.com/project/one-shenzhen-bay'
CVU='https://www.skyscrapercenter.com/building/one-shenzhen-bay-tower-7/13245'
ORTHO='https://www.arcgis.com/home/webmap/viewer.html?center=113.9378,22.50965&level=20&basemap=satellite'
PHOTO={
'roof':'2018-09-28-22-04-36_5baea5740b308.jpg','park':'2018-09-28-21-59-41_5baea44d68521.jpg',
'west':'2018-09-28-22-02-00_5baea4d89e89d.jpg','court':'2018-09-28-22-05-35_5baea5af53f5e.jpg',
'link':'2018-09-28-22-08-09_5baea64965aed.jpg','crown':'One-Shenzhen-Bay-Tower-7-1689921065123.png'}
PICS={k:'https://s3.amazonaws.com/images.skyscrapercenter.com/building/'+v for k,v in PHOTO.items()}
G=ONE.rstrip('/')
PODS=['B2765','B2763','B0468','B0469','B0470']
KEYS=ONE_KEYS+PODS
# Preserve T01...T08 node paths for existing sightline, search and height checks.
PATHS={k:ONE+'T%02d'%(i+1) for i,k in enumerate(ONE_KEYS)}
PATHS.update(dict(B2765=ONE+'Podium 1',B2763=ONE+'Podium 2',B0468=ONE+'East garden block south',B0469=ONE+'East garden block middle',B0470=ONE+'East garden block north'))
NOTES={
'B2436':('北地块西北塔，东西向长边细格幕墙和内收的长形浅色屏顶','roof park'),
'B2930':('北地块西南塔，深色转角窗、水平石带、顶层凹台与蓝色屋面小区','roof park west'),
'B2927':('北地块东北塔，临水斜边顶庭、东端退台和狭长玻璃带','roof park'),
'B2653':('北地块东南塔，保留斜向楔形平面，折角挑板与狭长屋面水色带','roof park'),
'B2746':('南地块北塔，朝湾面有大片浅石竖墙、转角阳台、侧立面竖肋和两级回缩塔顶','roof park link west'),
'B2931':('南地块西侧中塔，窄翼分段石墙、折线阳台、内缩灰顶','roof park court west'),
'B2937':('主塔弧形收分、暗色侧槽、转角包边，冠部开口、V 形收边与内凹圆坪','park west crown'),
'B2929':('南地块东南塔，保留旋转的底脚，重做半幅浅石端墙、端部阳台和靠内侧的单个机房','roof park west'),
'B2765':('北地块连体裙房、折形花园和东侧蓝色水带','roof park'),
'B2763':('南地块保留中庭透空，北端跨层斜顶玻璃厅、屋顶绿化、东西两翼之间的院落与跨街步廊','roof court link'),
'B0468':('南侧平台，靠 T08 的折角退台、斜边采光格和庭院开口','roof park'),
'B0469':('东侧多层体量，分段内凹、错列顶层住宅、绿化和院落天井','roof court link'),
'B0470':('北侧临路悬挑玻璃盒，退进平台、挑檐以及下部水平石材框','roof link')}
PALETTE={'silver':'b7c1c4','limestone':'ded6c7','frost':'f0ece3','mirror':'718b9a','grey':'4c6574','dark':'283d4c','blue':'5b7a8a','shadow':'1e313f','rail':'788f99','pale':'b6bbb8','plant':'87908e','louvre':'5d686d','soil':'74695c','oak':'99735a','lawn':'809957','hedge':'66804c','crown':'587345','lime':'94a964','pool':'58acbc','pond':'527a7a','deck':'b9b1a1','paving':'c7c5b9','bronze':'927a64'}
def quad(s,g,m,*pts):
    s.mesh(g,m,pts,[(0,1,2,3)])
def line(s,g,m,a,b,z,r=.055):
    s.rod(g,m,(*a,z),(*b,z),r,5)
def facade(s,g,p,lo,top,mat='dark',pitch=1.7,ribs=False):
    # Frames stand in front of the cladding, with open views at the returns.
    slab(s,g,mat,p,lo,top)
    for a,b in edges(p):
        L=math.dist(a,b)
        if L<.85:continue
        n=max(1,round(L/pitch))
        for i in range(n):
            t=i/n
            x=a[0]+t*(b[0]-a[0]);y=a[1]+t*(b[1]-a[1])
            if ribs:
                s.box(g,'silver',x,y,lo,.13,.29,top-lo,math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])))
            else:s.rod(g,'silver',(x,y,lo),(x,y,top),.054,4)
def handrail(s,g,a,b,z):
    d=math.dist(a,b)
    if d<.4:return
    quad(s,g,'rail',(*a,z),(*b,z),(*b,z+.91),(*a,z+.91))
    line(s,g,'silver',a,b,z+.96,.052)
    for t in np.linspace(0,1,max(2,1+round(d/2.05))):
        x,y=[(1-t)*a[j]+t*b[j] for j in range(2)]
        s.rod(g,'pale',(x,y,z),(x,y,z+.98),.037,4)
def passage(s,g,a,b,z,width,roof):
    # 78269: the walkway hugs the east edge of the canal crossing. Its V struts
    # stand on the walkway itself. No piers are placed on the carriageway.
    X,Y=b[0]-a[0],b[1]-a[1];L=math.hypot(X,Y);dx=Y/L;dy=-X/L
    def f(t,d=0):return a[0]+t*X+dx*d,a[1]+t*Y+dy*d
    for w,h0,h1,m in [(width,.0,.55,'limestone'),(width-.6,.55,.63,'deck'),(width*.72,roof,roof+.32,'silver')]:
        slab(s,g,m,sp.Polygon([f(0,-w*.5),f(1,-w*.5),f(1,w*.5),f(0,w*.5)]),z+h0,z+h1)
    n=round(L/7.5)
    for side in [-1,1]:
        handrail(s,g,f(0,side*width*.46),f(1,side*width*.46),z+.63)
        for i in range(n):
            t=(i+.5)/n
            for sign in [-1,1]:
                s.rod(g,'pale',(*f(t,side*width*.27),z+.62),(*f(t+sign*.31/n,side*width*.30),z+roof),.12,5)
    for t in np.linspace(0,1,2*n+1):line(s,g,'pale',f(t,-width*.36),f(t,width*.36),z+roof+.32,.049)

def t7(s,p):
    # Broad east/west faces narrow gently towards the crown. The north/south
    # returns have alternating double-height bands and a central negative joint.
    # The orthophoto projects the roof at ~27 x 45 m. Keep the centre fixed.
    g=PATHS['B2937']
    x,y=p.centroid.coords[0]
    def half(z):
        f=min(1.,max(0.,(z-6)/322))
        return (13.48+7.86*(1-f)**1.72,22.47+6.36*(1-f)**1.48)
    def face(side,t,z,d=0):
        A,B=half(z)
        if side%2==0:
            sx=1 if side==0 else -1
            return x+sx*(A+d),y+sx*(2*t-1)*B,z
        sy=1 if side==1 else -1
        return x-sy*(2*t-1)*A,y+sy*(B+d),z
    def strip(name,m,t,u,lo,hi,d=0):
        quad(s,g+'/'+name,m,face(side,t,lo,d),face(side,u,lo,d),face(side,u,hi,d),face(side,t,hi,d))
    slab(s,g+'/Plinth','dark',inset(p,2.9),.21,6.7)
    facade(s,g+'/Entry',inset(p,2.77),.27,6.58,'grey',2.1,True)
    zlist=np.r_[6.65,np.linspace(12.6,318.8,68),323.4,327.8,332.2]
    for side in range(4):
        wide=side%2==0
        for j,(lo,hi) in enumerate(zip(zlist,zlist[1:])):
            band=j in [15,16,35,36,52,53,68,69,70]
            if wide:
                strip('Office glass','grey' if band else 'mirror',.053,.947,lo,hi)
                strip('Corner fins','dark',0,.053,lo,hi,.008)
                strip('Corner fins','dark',.947,1,lo,hi,.008)
                for t in (0,.046,.944,.992):strip('Corner fins','silver',t,t+.008,lo,hi,.104)
                for t in np.linspace(.054,.946,26):
                    strip('Vertical joints','silver' if band else 'grey',t-.001,t+.001,lo,hi,.059)
                strip('Slab lines','dark',.053,.947,hi-.52,hi,.097)
                strip('Slab lines','silver',.055,.945,hi-.14,hi,.13)
                if band:
                    for a in range(6):
                        strip('Grilles','shadow',.055,.945,lo+.44+a*.54,lo+.59+a*.54,.117)
            else:
                for t,u,m in [(0,.19,'dark'),(.19,.458,'grey'),(.458,.542,'shadow'),(.542,.81,'grey'),(.81,1,'dark')]:
                    strip('Side returns',m,t,u,lo,hi)
                for t in [.19,.455,.541,.81]:
                    strip('Side reveals','silver',t,t+.005,lo,hi,.088)
                if j%2==0 or band:
                    for t,u in ((.026,.473),(.527,.974)):
                        strip('Side fins','silver',t,u,hi-.39,hi,.52)
                        quad(s,g+'/Side fins','pale',face(side,t,hi),face(side,u,hi),face(side,u,hi,.52),face(side,t,hi,.52))
                for t in np.linspace(.2,.8,12):strip('Side reveals','dark',t,t+.003,lo,hi,.042)
        # The photography shows a clear, recessed upper floor behind a white
        # opening with a clipped V on the narrow sides, not two rooftop boxes.
        if wide:
            strip('Crown glass','dark',.048,.952,332.2,337.8,-1.5)
            strip('Crown glass','silver',.048,.952,337.8,341,.05)
            for t in np.linspace(.05,.95,35):strip('Crown glass','silver',t,t+.002,332.2,337.8,-1.35)
            for t,u in ((0,.05),(.95,1)):strip('Crown cheeks','dark',t,u,332.2,341)
        else:
            for t,u,v,w in ((0,.17,341,341),(.17,.45,341,334.6),(.45,.55,334.6,334.6),(.55,.83,334.6,341),(.83,1,341,341)):
                quad(s,g+'/Crown cheeks','dark',face(side,t,332.2),face(side,u,332.2),face(side,u,w),face(side,t,v))
                s.rod(g+'/Crown cheeks','silver',face(side,t,v-.14),face(side,u,w-.14),.14,6)
    A,B=half(341)
    deck=sp.box(x-A,y-B,x+A,y+B)
    slab(s,g+'/Crown deck','plant',deck,331.99,332.25)
    # Light circle on the lower roof, as visible on the oblique imagery.
    centre=sp.Point(x,y-2.4)
    for r,m,z in [(10.65,'pale',332.28),(10.41,'plant',332.32),(8.1,'frost',332.36),(7.87,'plant',332.39)]:
        slab(s,g+'/Landing circle',m,centre.buffer(r,quad_segs=20),332.247,z)
    for sign in [-1,1]:
        s.box(g+'/Landing circle','frost',x+sign*1.25,y-2.4,332.39,.43,4.8,.05)
        s.box(g+'/Service ends','louvre',x,y+sign*17.8,332.26,15.1,5.2,2.1)
    s.box(g+'/Landing circle','frost',x,y-2.4,332.39,2.5,.39,.05)

def terraces(s,g,p,lo,hi,n,i):
    # KPF park elevation: at T05/06/08 the side walls and balcony returns are
    # strongly asymmetric. West-facing window bays have a different rhythm.
    q=inset(p,1.1 if i in [1,2,5,6,8] else .76)
    podium=6.6
    facade(s,g+'/Portal',inset(q,.74),lo,podium,'dark',2.35,True)
    facade(s,g+'/Curtain',q,podium,hi,'grey' if i in (2,6,8) else 'blue',1.62)
    for a,b in edges(q):
        L=math.dist(a,b)
        if L<2:continue
        dx=(b[0]-a[0])/L;dy=(b[1]-a[1])/L
        def f(t,d):return a[0]+dx*L*t+dy*d,a[1]+dy*L*t-dx*d
        def rect(u,v,lo,top,d,m):
            quad(s,g+'/Stone returns',m,(*f(u,d),lo),(*f(v,d),lo),(*f(v,d),top),(*f(u,d),top))
        east=dy>.58;west=dy<-.58
        if east and i in (3,4,5,6,8):
            u,v={3:(.36,.96),4:(.02,.61),5:(.28,.76),6:(.11,.63),8:(.38,.98)}[i]
            rect(u,v,podium,hi,.18,'limestone')
            for t in np.linspace(u,v,7):rect(t,t+.0013,podium,hi,.195,'pale')
        if i in (1,2,5,6,8) and not (east or west):
            v=.7 if dx>0 else .3
            for t in np.linspace(v-.14,v+.14,11):
                rect(t,t+.006,podium,hi,.35,'silver')
        levels=np.linspace(podium,hi,n)
        for j,(z,h) in enumerate(zip(levels,levels[1:])):
            rect(.001,.999,h-.57,h-.05,.064,'dark')
            rect(0,1,h-.104,h,.084,'silver')
            if i==1:
                rect(0,1,h-.27,h,.19,'limestone')
                continue
            if east:
                if i in (5,6,8):
                    rect(.01,.99,h-.077,h,.21,'pale')
                    ends={5:[(0,.34),(.72,1)],6:[(.56,1)],8:[(0,.45)]}[i]
                else:ends=[(0,.66)] if i in (3,4) else [(.23,1)]
            elif west:ends=[(0,1)]
            else:ends=[(0,.66) if dx<0 else (.34,1)]
            # Double-height stone bands between the finer glazing lines.
            if j%2 and not (east or west) and i in (2,5,6,8):
                rect(.01,.99,h-.25,h,.21,'limestone')
                continue
            for t,u in ends:
                d=(1.57 if east else 1.27) if i in (5,6,8) else 1.18
                c=f(t,d*.82);e=f(u,d)
                ledge=sp.Polygon([f(t,-.05),f(u,-.05),e,c])
                slab(s,g+'/Wrap balconies','limestone',ledge,h-.38,h+.03)
                if j<n-2:handrail(s,g+'/Glazed balustrades',c,e,h+.03)
                if 0<t<1:rect(t,t+.012,z,h,.25,'frost')
        if i==1 or west:
            for t in np.linspace(.03,.97,max(3,round(L/3.4))):
                rect(t,t+.005,podium,hi,.132,'silver')
    slab(s,g+'/Roof terrace','pale',q,hi,hi+.14)
    rim(s,g+'/Roof terrace','silver',q,hi+.14,hi+1.04,.26)
    return q


def roof(s,g,p,i,lo,h):
    L,W,xy,box=frame(p)
    def region(t,u,l,w):
        return inset(p,.51).intersection(box(t,u,l,w))
    g+='/Top floors'
    # Profiles follow the observed screen, parapet, terrace and pool locations.
    # Absolute heights are kept within the original CVU architectural top.
    t,u,l,w={1:(.04,0,.81,.53),2:(.10,.06,.50,.49),3:(.14,.09,.54,.44),
             4:(-.05,.15,.57,.39),5:(.005,.018,.80,.68),6:(-.02,.012,.67,.56),8:(-.073,.016,.74,.62)}[i]
    block=region(t,u,l,w)
    rise=h-lo
    facade(s,g,block,lo+.14,lo+.56*rise,'louvre' if i==1 else 'dark',1.65)
    slab(s,g,'frost',inset(block,-.72),lo+.56*rise,lo+.56*rise+.33)
    cap=inset(block,.74 if i not in (5,6) else 1.36)
    slab(s,g,'plant' if i in (1,2) else 'limestone',cap,lo+.56*rise+.31,h-.28)
    slab(s,g,'pale',inset(cap,-.16),h-.28,h)
    if i in (1,5,6,8):
        for j in range(17):
            a,b=xy(t+(j/16-.5)*l*.77,u-.34*w),xy(t+(j/16-.5)*l*.77,u+.34*w)
            if cap.buffer(.2).covers(sp.LineString([a,b])):line(s,g,'silver',a,b,h-.032,.032)
    if i in (2,3,4):
        water=region(-.036,-.32,.57,.125)
        slab(s,g,'limestone',water,lo+.14,lo+.56)
        slab(s,g,'pool' if i!=3 else 'rail',inset(water,.35),lo+.56,lo+.60)
    for a,b in edges(inset(p,.48)):
        if math.dist(a,b)<4:continue
        # A slender open perimeter above the balustrade on the taller residences.
        if i in (5,6,8):
            stop=lo+rise*.47
            for j in np.linspace(0,1,round(math.dist(a,b)/3)+1):
                x,y=(a[q]+j*(b[q]-a[q]) for q in (0,1))
                s.rod(g,'silver',(x,y,lo+.18),(x,y,stop),.088,5)
            line(s,g,'limestone',a,b,stop,.16)

def tree(s,g,x,y,z,rad):
    s.rod(g,'soil',(x,y,z),(x,y,z+rad*1.68),.112,5)
    for j,(r,h) in enumerate(((.71,.84),(1.,1.58),(.73,2.12))):
        k=sp.Point(x,y).buffer(rad*r,quad_segs=3)
        slab(s,g,['hedge','crown','hedge'][j],k,z+rad*h,z+rad*(h+.61))
def garden(s,g,p,z):
    # Deduced from Liu's vertical aerial and the oblique looking north over the
    # courtyard. The diagonal walking paths and light wells are kept clear.
    g+='/Inner garden'
    slab(s,g,'paving',p,z,z+.15)
    beds=[ [(-873,-1087),(-860,-1088),(-844,-1056),(-866,-1040)],
           [(-856,-1088),(-829,-1088),(-842,-1062)],
           [(-838,-1055),(-820,-1054),(-817,-1027),(-858,-1027)],
           [(-839,-1060),(-824,-1082),(-820,-1059)]]
    for j,v in enumerate(beds):
        q=inset(p,1.1).intersection(sp.Polygon(v))
        slab(s,g,'lawn',q,z+.15,z+.42)
        rim(s,g,'hedge',q,z+.42,z+.78,1.04)
        for x in np.arange(-871,-813,5.8):
            for y in np.arange(-1086,-1021,6.4):
                if j!=1 and q.contains(sp.Point(x,y).buffer(2.3)):tree(s,g,x,y,z+.4,2.2)
    r=af.rotate(sp.box(-859,-1055,-853,-1030),-23)
    r=r.intersection(inset(p,1))
    slab(s,g,'pond',r,z+.45,z+.68)
    rim(s,g,'limestone',r,z+.67,z+.76,.27)

def podiums(s,ps):
    north=PATHS['B2765'];south=PATHS['B2763']
    # Build exposed podium patches only. The map includes shared podiums beneath
    # several towers, which must not be filled over the central garden.
    towers=sp.union_all([ps[k] for k in ONE_KEYS])
    low=sp.union_all([ps[k] for k in PODS[2:]])
    p=ps['B2765'].difference(towers)
    for i,z in enumerate([.28,5.02,9.82]):
        facade(s,north+'/Gallery',inset(p,.45),z,z+4.41,'dark',1.84)
        slab(s,north+'/Gallery','limestone',p,z+4.41,z+4.76)
    rim(s,north+'/Roof','silver',p,14.58,15.26,.26)
    lawn=inset(p,1.45)
    for area in parts(lawn):
        if area.area>60:
            slab(s,north+'/Roof','deck',area,14.58,14.67)
            rim(s,north+'/Roof','hedge',area,14.67,15.18,1.35)
    topPool=sp.box(-797,-922,-778,-914).intersection(lawn)
    slab(s,north+'/Roof','pool',topPool,15.18,15.21)
    # Inner garden on the north property, between its four staggered wings.
    P=sp.Polygon([(-864,-902),(-820,-905),(-804,-898),(-818,-871),(-863,-873)])
    slab(s,north+'/North court','deck',P,.26,.56)
    for a,b in [((-846,-897),(-822,-895)),((-854,-886),(-830,-884)),((-850,-877),(-829,-876))]:
        strip=sp.LineString([a,b]).buffer(2.1,cap_style='square')
        slab(s,north+'/North court','lawn',strip,.56,.91)
        rim(s,north+'/North court','hedge',strip,.91,1.27,.39)
    # Crossed, gently skewed covered path visible in the overhead image.
    passage(s,south+'/Cross street walk',(-798,-916.6),(-807,-1008),6.15,6.05,3.8)
    p=ps['B2763'].difference(towers).difference(low)
    lower=sp.box(-874,-1022,-795,-997)
    void=sp.Polygon(ps['B2763'].interiors[0])
    for piece in parts(p):
        if piece.area<1:continue
        facade(s,south+'/Retail',inset(piece,.37),.29,6.04,'dark',2.06)
        slab(s,south+'/Retail','limestone',piece,6.04,6.68)
        plain=piece.difference(lower)
        if plain.area>5:
            facade(s,south+'/Retail',inset(plain,.45),6.68,11.36,'grey',2.45)
            slab(s,south+'/Retail','limestone',plain,11.36,11.96)
            rim(s,south+'/Roof edge','silver',plain,11.96,12.74,.29)
            slab(s,south+'/Roof edge','lawn',inset(plain,1.3),11.96,12.03)
    # KPF: two glazed levels connected to an asymmetric roof garden ramp.
    g=south+'/North glass hall'
    y0=-1021.5;y1=-998.35
    def profile(x):
        return 9.96+min(1,max(0,(x+860)/22))*6.27
    X=[-869.3,-860,-838,-798]
    for a,b in zip(X,X[1:]):
        h0,h1=profile(a),profile(b)
        for y in (y0,y1):
            quad(s,g,'mirror',(a,y,6.68),(b,y,6.68),(b,y,h1),(a,y,h0))
            quad(s,g,'frost',(a,y,h0-.64),(b,y,h1-.64),(b,y,h1+.15),(a,y,h0+.15))
            for x in np.linspace(a,b,max(2,round((b-a)/1.84))):
                s.box(g,'silver',x,y,6.68,.105,.33,profile(x)-6.67)
        quad(s,g,'lawn',(a,y0,h0),(b,y0,h1),(b,y1,h1),(a,y1,h0))
        for y in np.arange(y0+.68,y1,.48+4):
            quad(s,g,'paving',(a,y,h0+.026),(b,y,h1+.026),(b,y+.31,h1+.026),(a,y+.31,h0+.026))
    for x in [X[0],X[-1]]:
        quad(s,g,'grey',(x,y0,6.68),(x,y1,6.68),(x,y1,profile(x)),(x,y0,profile(x)))
    for x in np.linspace(-868,-800,9):s.rod(g,'silver',(x,-997.62,.31),(x,-997.62,6.1),.33,8)
    garden(s,south,void,.27)
    # Eastern frontage consists of three separate articulated masses. It does
    # not form a continuous low, flat deck.
    for k in PODS[2:]:
        p=ps[k];g=PATHS[k]
        levels={'B0468':[.27,6.55,11.78,16.16,20.46],
                'B0469':[.27,6.56,11.8,16.31,20.27,24.25,28.45],
                'B0470':[.27,6.55,11.83,16.73,21.02,25.74,30.06]}[k]
        for j,(lo,hi) in enumerate(zip(levels,levels[1:])):
            off=[.84,.35,.94,1.6,2.16,1.18][j]
            q=inset(p,off)
            if k=='B0470' and j==5:q=inset(p,.06)
            if k=='B0469' and j>=4:
                _,_,xy,box=frame(p)
                q=q.difference(sp.union_all([box(t,-.38,.055,.53) for t in (-.32,-.06,.18,.36)]))
            facade(s,g+'/Glazing',inset(q,.19),lo,hi-.41,'grey' if j>=3 else 'dark',1.54)
            slab(s,g+'/Edges','limestone',q,hi-.41,hi)
            if j==2 or j>=4:
                for a,b in edges(q):
                    if math.dist(a,b)>5:handrail(s,g+'/Rails',a,b,hi-.17)
        if k=='B0469':
            _,_,xy,box=frame(p)
            for t in (-.38,-.125,.12,.355):
                q=box(t,.065,.185,.52).intersection(inset(p,.8))
                facade(s,g+'/Garden rooms',q,28.45,31.43,'grey',2.2,True)
                slab(s,g+'/Garden rooms','pale',q,31.43,31.73)
                slab(s,g+'/Garden rooms','bronze',box(t+.064,.11,.045,.46),28.45,32.07)
        elif k=='B0468':
            for a,b in edges(inset(p,.52)):
                line(s,g+'/Canopy','silver',a,b,20.69,.09)
            for t in range(7):
                a=(-787.5+t*3,-1135);b=(-787.5+t*3,-1120)
                line(s,g+'/Canopy','silver',a,b,20.57,.08)
    # The set-back east blocks meet the roof of the retail spine at the corners.
    for y in [-1024.2,-1102.4]:
        s.box(south+'/Connections','limestone',-786,y,6.08,17.2,13.5,.61)
        for side in (-1,1):handrail(s,south+'/Connections',(-786+side*8.55,y-6.73),(-786+side*8.55,y+6.73),6.69)


def apply(doc,blob):
    WORK.mkdir(exist_ok=True,parents=True);REPORT.mkdir(exist_ok=True,parents=True)
    s=Scene()
    for m,c in PALETTE.items():s.mat(m,c,.18,.32 if m in ('mirror','grey','dark','blue') else .64)
    e=doc['extras'];ps={k:shape(e['footprints'][k]) for k in KEYS}
    rs={r[0]:r for r in e['cityIndex']}
    for i,k in enumerate(ONE_KEYS,1):
        if i==7:t7(s,ps[k]);continue
        h=rs[k][5]
        lo=h-[5.72,6.18,5.46,5.22,7.05,6.95,0,6.18][i-1]
        q=terraces(s,PATHS[k],ps[k],.26,lo,[21,32,18,18,51,35,71,29][i-1],i)
        roof(s,PATHS[k],q,i,lo,h)
    podiums(s,ps)
    path=WORK/'bay.glb'
    print('Bay',s.save(path),flush=True)
    tile=read_glb(path)
    reverse={v:k for k,v in PATHS.items()}
    heights={k:0 for k in PATHS}
    count=dict.fromkeys(PATHS,0)
    for g,v,ix in meshes(*tile):
        k=reverse[g.rsplit('/',1)[0]]
        assert np.isfinite(v).all()
        heights[k]=max(heights[k],round(float(v[:,1].max()),3))
        count[k]+=len(ix)
    for k in ONE_KEYS:
        assert abs(rs[k][5]-heights[k])<.02,(k,heights[k])
    skip={G}|{e['revisionProjects'][k] for k in PODS[2:]}
    out,b=combine((doc,blob),tile,{},replace_paths=skip)
    e=out['extras'];outrows=[]
    for r in e['cityIndex']:
        k=r[0]
        if k not in KEYS:continue
        note,src=NOTES[k]
        original=r[5]
        if k in PODS:
            r[5]=heights[k]
            e['metrics'][k][3]='旧底图 5 米，按 KPF 和俯拍估绘，采用模型最高点，非实测。'
        r[11:13]=['实景分区建模','KPF 项目实景、CVU 摄影和屋顶航片，细节估绘']
        e['metrics'][k][4:]=[note,'开间、进深、层间标高和屋面尺寸均为按照片比例估绘，背面或不可见部分待核。']
        e['revisionProjects'][k]=PATHS[k]
        e['revisionSources'][k]=links(e['revisionSources'].get(k,''),KPF,CVU,ORTHO,*[PICS[id] for id in src.split()])
        e['evidenceGrades'][k]='竣工照片与航片 · 分部估绘'
        outrows.append([k,PATHS[k].split('/')[-1],original,r[5],count[k],note,e['metrics'][k][-1],e['revisionSources'][k]])
    write_csv(REPORT/'深圳湾一号逐项照片.csv','编号 位置 旧标高m 新标高m 三角面 实景辨识及复原部位 局限 参考链接',outrows)
    print('tops',heights,flush=True)
    return out,b
def update_tables(doc,folder):
    sync_tables(doc,folder,KEYS)
if __name__=='__main__':
    WORK.mkdir(exist_ok=True,parents=True)
    for t in TABLES:shutil.copyfile(BASE/t,WORK/t)
    doc,b=apply(*read_glb(BASE/MODEL));update_tables(doc,WORK);verify(doc,b,WORK)

"""iCarbonX, Scenic City and the east-side street blocks.
Preserve independent stages. Roof details, setbacks and planting are schematic.
"""
from math import pi, sin, cos, dist
import numpy as np
import shapely as sp
from shapely.geometry import box, Point, Polygon, LineString
from scipy.interpolate import PchipInterpolator
from shenwan_courts import flat, slab, rim, oval, rect, clean, union, curve, tree, panel, parts
from super_campus import belt, grove
from hq_terraces import mullions
from hq_signature_projects import BASE,BRIDGES,JD

CODES=('B2749','B2544')
JD_IDS=('B0825','B0826','B0823')
CEC=('B2541','B3029','B2855','B2856','B2857','B2858')
GARDENS='Landscape/Super headquarters gardens'
COURT=BASE+'iCarbonX reflecting court'


def face(s,g,m,*v):
    s.mesh(g,'Bay2 '+m,v,[(0,1,2,3)])


def bar(s,g,m,a,b,r):
    s.rod(g,'Bay2 '+m,a,b,r,5)


def carbon(s,plans):
    g=BASE+'B2544/Porcelain veil'
    cx,cy=plans['B2544'].centroid.coords[0]
    def circle(i,r,z,tilt=0):
        t=2*pi*i/72
        return (cx+r*cos(t),cy+r*sin(t),z+tilt*sin(t+.53))
    # Recess the glass where the four bridges enter the bright cylindrical veil.
    profile=[(.18,16.45,0),(11.4,16.45,0),(12,18.7,0),(25,19.06,-4.4),
             (25.5,17,-4.4),(32,17,-4.4),(32.5,19.14,-4.4),
             (124.6,19.14,4.84),(125,16.66,4.84),(132.9,16.66,4.84),
             (133.4,19.12,4.84),(147.4,18.92,2.48),(148,16.39,2.48),
             (153.6,16.39,0),(154,17.7,0),(155.56,17.7,0)]
    for j,((z,r,v),(Z,R,V)) in enumerate(zip(profile,profile[1:])):
        for i in range(72):
            a,b,c,d=circle(i,r,z,v),circle(i+1,r,z,v),circle(i+1,R,Z,V),circle(i,R,Z,V)
            m=('shadowGlass' if j in (0,4,8,12) else 'tea' if j in (3,7,11)
               else ('porcelain' if i%4 else 'satin'))
            face(s,g,m,a,b,c,d)
            if Z-z>3:
                bar(s,g,'tin' if j in (2,6,10) else 'silverReed',a,d,.063)
                if j in (2,6,10):
                    for u in (.18,.81):
                        bar(s,g,'tin',circle(i+u,r,z,v),circle(i+u,R,Z,V),.03)
            if j in (3,7,11):
                bar(s,g,'moss',circle(i,r-.56,z+.46,v),circle(i+1,r-.56,z+.46,v),.37)
                if i%3==0:
                    x,y,h=circle(i,r-.94,z+.55,v)
                    tree(s,g,x,y,h,1.34+.12*(i%4),i)
    cap=oval(cx,cy,17.65,17.65)
    flat(s,g,'satin',cap,155.51)
    flat(s,g,'tea',cap.buffer(-1.07),155.535)
    flat(s,g,'tin',cap.buffer(-4.1).difference(cap.buffer(-5.9)),155.55)
    flat(s,g,'shadowGlass',oval(cx,cy,7.4,7.4),155.556)
    for j in range(-3,4):
        flat(s,g,'tin',rect(cx,cy+1.8*j,15,.21).intersection(cap.buffer(-10.24)),155.56)
    # Plumb east edge, scooped west edge, vertically graded glazing and a recessed crown.
    g=BASE+'B2749/Research curtain'
    p=sp.orient_polygons(plans['B2749'])
    L,_,R,_=p.bounds
    inset=PchipInterpolator([.1,11,37,79,122,158,207.74],[0,0,5.91,10.4,11.8,11.4,10.5])
    def move(pt,t):
        x,y=pt
        return x+t*((R-x)/(R-L))**1.5,y-t*.20
    levels=np.r_[.16,9.75,np.linspace(13.5,199.42,46),203.1,207.5]
    edges=list(zip(p.exterior.coords,p.exterior.coords[1:]))
    for j,(z,Z) in enumerate(zip(levels,levels[1:])):
        u,v=map(float,inset([z,Z]))
        for a,b in edges:
            n=max(1,round(dist(a,b)/1.95))
            l,r=move(a,u),move(b,u)
            A,B=move(a,v),move(b,v)
            face(s,g,'shadowGlass' if j in (0,46,47) else ('cloudGlass' if a[0]<2501 else 'waterGlass'),
                 (*l,z),(*r,z),(*B,Z),(*A,Z))
            panel(s,g,'Bay2 tin',l,r,z,z+.16,.08)
            if j%3==0:panel(s,g,'Bay2 clearSky',l,r,z+.23,z+.59,.11)
            for i in range(n):
                f=i/n
                def pt(P,Q,h):
                    return P[0]*(1-f)+Q[0]*f,P[1]*(1-f)+Q[1]*f,h
                bar(s,g,'satin' if i%4==0 else 'tin',pt(l,r,z),pt(A,B,Z),.102 if i%4==0 else .059)
    roof=Polygon([move(a,10.5) for a,b in edges])
    slab(s,g,'satin',roof,207.47,207.59)
    rim(s,g,roof,207.57,'porcelain',.47,.17)
    flat(s,g,'tea',roof.buffer(-1.54),207.61)
    q=rect(2519,909,20,32).buffer(1).intersection(roof.buffer(-3))
    flat(s,g,'shadowGlass',q,207.65)
    for j in range(-14,16,2):
        flat(s,g,'tin',rect(2519,909+j,24,.31).intersection(q),207.68)
    # Twist the ramps in plan. Both ends enter the tower sections, including
    # the upper offices whose western face recedes by almost twelve metres.
    spans=[]
    for i,(a,b,z0,z1,bend) in enumerate([
        ((2469,937),(2502,913),22.1,29,-3.8),((2474,950),(2505,936),32,41,5.75),
        ((2470,937),(2510,917),124,118,-5.3),((2474,949),(2512,937),137,145,5.1)]):
        outline=Polygon([move(x,float(inset(z1))) for x,_ in edges])
        assert outline.covers(Point(*b)) and dist(a,(cx,cy))<16.3
        spans.append(round(dist(a,b),2))
        g=BRIDGES+'/'+str(i+1)
        nx,ny=(a[1]-b[1])/dist(a,b),(b[0]-a[0])/dist(a,b)
        def pt(j,off,h):
            t=j/23
            k=off+bend*sin(pi*t)
            return (a[0]+(b[0]-a[0])*t+k*nx,a[1]+(b[1]-a[1])*t+k*ny,z0+(z1-z0)*t+h)
        for j in range(23):
            for h,m in [(0,'satin'),(4.32,'tea')]:
                face(s,g,m,pt(j,-3.6,h),pt(j+1,-3.6,h),pt(j+1,3.6,h),pt(j,3.6,h))
            for t in (-1,1):
                w=3.6*t
                for z,h,m in [(0,.69,'porcelain'),(.69,3.78,'tinted'),(3.78,4.36,'satin'),(4.36,5.2,'moss')]:
                    face(s,g,m,pt(j,w,z),pt(j+1,w,z),pt(j+1,w,h),pt(j,w,h))
                bar(s,g,'brass',pt(j,w,.54),pt(j,w,3.87),.071)
                bar(s,g,'satin',pt(j,w,5.29),pt(j+1,w,5.29),.069)
            if 4<=j<=19 and j%2:
                tree(s,g,*pt(j,2.09*(-1 if j%4==1 else 1),4.37),1.23+.19*(j%3),i+j)
    # The low white return and pool are shown in the architect's close view.
    p=curve([(2446,941),(2456,928),(2475,925),(2490,930),(2498,937)],1.2)
    q=p.buffer(3.71,quad_segs=4).difference(union(*(plans[k] for k in CODES)))
    slab(s,COURT,'shadowGlass',q,1.8,7.84)
    mullions(s,COURT,q,1.91,7.8,2.12,'satin')
    slab(s,COURT,'porcelain',q.buffer(.36),7.84,9.22)
    flat(s,COURT,'tea',q.buffer(-.73),9.28)
    return dict(bridge_spans_m=spans,ends_inside_towers=8)


def roofs(s,groups,plans,rows):
    # Retain the original split tower massing. Repeat the angled white folds
    # and planted pockets at the garden slot in the south facade.
    for k in JD_IDS[:2]:
        g=groups[k]+'/Garden ribbons'
        x,y,X,Y=plans[k].bounds
        cx=(x+X)/2
        w=X-x
        h=rows[k][5]
        for j,f in enumerate([.155,.187,.22,.255,.29,.333,.37,.411,.564,.60,.637,.747,.781,.826,.872,.915]):
            z=h*f
            u=cx+(1 if not j%3 else -1)*w*.034
            a,b=(u-5.7,y+1.69,z+.38),(u+5.7,y+1.69,z+.38)
            bar(s,g,'satin',a,b,.28)
            if j%2==0:
                c=(u+11.3,y+1.69,z+4.3)
                bar(s,g,'satin',b,c,.36)
                bar(s,g,'satin',c,(u+16,y+1.69,z+4.3),.31)
            for dx in [-2.68,.57,2.69]:
                tree(s,g,u+dx,y+4.39,z+.57,1.02 if dx<2 else 1.5,j)
        for side in (-1,1):
            xx=cx+side*w*.25
            z=h if side<0 else h*(.966 if k=='B0826' else .945)
            for i in range(5):
                x0=xx-6.7+3.11*i
                # The source roof slopes 4.5 m to the east.
                def pt(dx,dy):
                    width=w*(.48 if (6+side)%3==0 else .425)
                    return x0+dx,y+dy,z-4.5*((x0+dx-xx)/width+.5)+.14
                face(s,g,'tinted',pt(0,6),pt(2.65,6),pt(2.65,28),pt(0,28))
                for dy in range(7,29,3):bar(s,g,'tin',pt(0,dy),pt(2.65,dy),.085)
    p=plans['B0823'].buffer(-1.05,join_style='mitre')
    g=groups['B0823']+'/Theatre roof courts'
    for dx,h in [(-1,50),(1,58)]:
        q=p.intersection(box(2690,790,2746.3,868) if dx<0 else box(2752.3,790,2800,868))
        q=q.buffer(-2,join_style='mitre').buffer(1.7,quad_segs=4)
        mullions(s,g,q,18.6,h-.45,3.13,'brass',.5,.33)
        flat(s,g,'chalk',q.buffer(-1.48).difference(q.buffer(-3.52)),h+.09)
        for part in parts(q.buffer(-5.12)):
            x,y=part.representative_point().coords[0]
            q0=oval(x,y,9.4,14.5,13).intersection(part)
            flat(s,g,'waterGlass',q0,h+.13)
            for i in range(-9,10,2):
                flat(s,g,'tin',rect(x+i,y,.34,34).intersection(q0),h+.17)
    for k in CEC:
        p=plans[k]
        h=rows[k][5]
        g=groups[k]+'/Roof screen'
        # Set the maintenance bands back from both the ring court and street.
        slim=p.buffer(-1.38)
        flat(s,g,'tin',slim,h+.085)
        flat(s,g,'tinted',slim.buffer(-1.4),h+.128)
        inner=slim.buffer(-3.45)
        flat(s,g,'roofSea',inner,h+.15)
        for part in parts(inner):
            u,v,U,V=part.bounds
            for i in range(int(u)+1,int(U),3):
                flat(s,g,'satin',box(i,v,i+.42,V).intersection(part),h+.22)
        mullions(s,g,p,2.44,h-.53,3.1,'tin',.26,.249)
    g=groups['H0302']+'/Setback terraces'
    for x,y,w,d,lo,hi in [(2508,585.8,57,37,15.7,83.5),(2509,586.8,51,34,89.1,141.7)]:
        p=rect(x,y,w,d).buffer(-4).buffer(4)
        for z in np.arange(lo+3.8,hi,4.12):
            rim(s,g,p.buffer(.32),z,'tin',.63,.24)
        mullions(s,g,p,lo,hi,3.52,'satin',.36,.34)
    for x,y,w,d,z in [(2509,586.7,40,24,146.06),(2467,583,17,36,15.62)]:
        flat(s,g,'tea',rect(x,y,w,d),z)
        for i in [-1,1]:
            q=rect(x+i*w*.22,y,w*.37,d*.72)
            flat(s,g,'roofSea',q,z+.06)
            for j in range(1,int(d*.7),2):
                flat(s,g,'tin',rect(x+i*w*.22,y-d*.35+j,w*.38,.3),z+.12)
    for k,x,y,z,w,d in [('I0104',2604,595,129.53,25,24),('H0301',2631,689,249.36,24,26)]:
        g=groups[k]+'/Recessed service screens'
        q=rect(x,y,w,d).buffer(-3.7).buffer(3.7)
        flat(s,g,'tinted',q,z)
        for j in range(-9,11,3):
            flat(s,g,'tin',rect(x+j,y,.46,d).intersection(q),z+.099)
        for j in [-1,1]:
            flat(s,g,'satin',rect(x,y+j*8,w-2,.42).intersection(q),z+.11)

def gardens(s,plans,rows,roads,d):
    from yuehai_streets import surface
    region=(2394,454,3278,991)
    roads=union(roads,surface(d,'road',region),surface(d,'path',region),surface(d,'viaduct',region))
    lots=[box(2398,781,2829,980),box(2399,462,2829,735),box(2857,782,3244,979),box(2860,462,3238,735)]
    extras=union(box(2882,480,3033,556),box(2870,569,3014,733),
                 belt([(2446,941),(2456,928),(2475,925),(2490,930),(2498,937)],9.5))
    mask=sp.union_all([p for k,p in plans.items() if p.intersects(box(*region))]+[extras])
    # Paths along setbacks, lobby links, north-south lanes and the small courts.
    lines=[
        [[(2391,839),(2445,822),(2526,821),(2634,819),(2707,826),(2838,818)],
         [(2393,926),(2420,925),(2463,916),(2510,871),(2550,870),(2550,980)],
         [(2494,776),(2498,834),(2501,884)],[(2659,774),(2659,985)],
         [(2670,934),(2738,943),(2814,943),(2829,952)],[(2755,855),(2754,938)],
         [(2390,795),(2664,797),(2815,795)]],
        [[(2389,635),(2483,633),(2614,642),(2734,642),(2838,639)],
         [(2560,740),(2560,633),(2560,559),(2517,523),(2500,458)],
         [(2683,741),(2683,456)],[(2430,731),(2432,568),(2426,457)],
         [(2433,538),(2519,543),(2601,557),(2682,543),(2707,551)],
         [(2597,459),(2595,506),(2620,534),(2627,582)],
         [(2690,462),(2758,469),(2820,467)]],
        [[(2971,775),(2970,985)],[(2860,861),(2975,858),(3241,858)],
         [(3094,778),(3095,977)],[(3002,943),(3238,943)],
         [(2988,903),(3236,903)],[(2983,827),(3244,827)],[(2860,795),(3239,795)],
         [(3229,803),(3229,979)]],
        [[(3035,453),(3034,746)],[(3035,658),(3245,659)],[(3033,578),(3238,581)],
         [(3114,462),(3114,564),(3128,622),(3115,721)],
         [(2855,470),(3130,472),(3204,490)],[(3216,722),(3216,628),(3214,541)]]]
    counts=[]
    for i,(lot,walks) in enumerate(zip(lots,lines)):
        g=GARDENS+'/'+('Scenic City','Ring court','Eastern courts','East school')[i]
        ground=lot.difference(union(mask.buffer(.83),roads.buffer(.84)))
        paths=sp.union_all([belt(z,6.7 if j<2 else 4.35) for j,z in enumerate(walks)]).intersection(ground)
        # Plant around perimeters and retained low buildings, leaving usable plazas.
        aprons=union(*[oval(*q) for q in [
            (2455,907,35,20,22),(2512,875,29,13,-2),(2749,865,50,22,4),
            (2631,631,28,18,0),(2507,619,27,12,0),(2762,554,20,20,0),
            (2903,868,32,16,20),(3141,634,30,29,0)]])
        beds=union(lot.boundary.buffer(15),mask.buffer(14).difference(mask.buffer(4.5)),
                   paths.buffer(8.7),*[oval(*q) for q in [
                     (2422,857,16,34,0),(2535,797,67,11,0),(2485,799,31,17,7),(2685,854,17,47,6),
                     (2495,507,31,27,30),(2614,510,26,14,9),(2761,553,13,12,0),
                     (2951,928,13,45,1),(3005,602,14,28,0),(3081,483,21,16,0)]])
        beds=clean(beds.intersection(ground).difference(union(aprons,paths.buffer(.7))).buffer(-1.7).buffer(1.65))
        flat(s,g,'sand',ground,2.014)
        flat(s,g,'basalt',aprons.intersection(ground),2.035)
        flat(s,g,'chalk',paths,2.068)
        flat(s,g,'grassland',beds,2.117)
        flat(s,g,'tea',beds.buffer(-1.28).difference(beds.buffer(-2.62)),2.168)
        plant=grove(s,g,beds,998+i,6.6,2.13,.88)
        counts.append(plant)
        assert beds.intersection(roads).area<.01 and beds.intersection(mask).area<.01
        if i==0:
            pool=oval(2451,910,19.6,9.6,15).difference(mask.buffer(2))
            slab(s,COURT,'satin',pool,1.89,2.32)
            flat(s,COURT,'cove',pool.buffer(-.59),2.37)
            for x,y in [(2442,920),(2469,915),(2483,917),(2474,910)]:
                tree(s,COURT,x,y,2.17,2.84,x)
        if i==1:
            for j in range(4):
                p=oval(2761,553,9.8+j*3.12,9.8+j*3.12)
                flat(s,g,'satin',p.difference(p.buffer(-.72)).intersection(ground),2.14)
            flat(s,g,'tea',oval(2761,553,8.8,8.8).intersection(ground),2.17)
            for j in range(5):
                tree(s,g,2761+5*cos(j*1.257),553+5*sin(j*1.257),2.18,2.53,j)
    # The aerial still shows light-roofed site buildings. Keep their recorded
    # outlines available independently from the proposed towers.
    low=[]
    for k,r in rows.items():
        if not k.startswith('G') or not box(2400,458,2826,978).contains(Point(*r[3:5])):continue
        p=plans[k]
        z=r[5]
        g='Buildings/Eastern low rise roofs'
        low.append(k)
        flat(s,g,'siteCyan' if len(low)%3 else 'satin',p.buffer(-.36),z+.21)
        for q in parts(p.buffer(-.7)):
            x,y,X,Y=q.bounds
            for a in range(round(x),round(X),3):
                flat(s,g,'tin',box(a,y,a+.21,Y).intersection(q),z+.26)
    return dict(estimated_trees=counts,low_roofs=low,street_overlap_m2=0)

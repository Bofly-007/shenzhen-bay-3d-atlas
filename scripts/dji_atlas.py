"""DJI Shenzhen Bay HQ, registered to the published September 2026 plan."""
import math

GROUP='Projects/Eastern headquarters/DJI Global Headquarters'
CENTER=(2146.2,579.7)
HEIGHT=249.88
FRAME_TOP=299.50
PODIUM_HEIGHT=38.38
SOURCE='https://sz.ihouse.ifeng.com/news/2026_09_22-57505358_0.shtml'
# An axis drawn horizontally in the plan follows the local east-west road.
# White Stone Fourth Road rises 3.4 m across 373.4 m toward the east.
ANGLE=math.atan2(3.4,373.4)

# Digitized at the 104.80 m north dimension and the west road's 19.00 m
# carriageway dimension, from the common centre of the two principal roofs.
PIXELS_PER_METRE=4.84
def plan(px,py):
    return (px-570.)/PIXELS_PER_METRE,(466.-py)/PIXELS_PER_METRE

def xyz(u,v,z):
    return (CENTER[0]+u*math.cos(ANGLE)-v*math.sin(ANGLE),CENTER[1]+u*math.sin(ANGLE)+v*math.cos(ANGLE),z)

def build(s):
    colours={'deck':'#c3c6bf','glass':'#7c94a0','fin':'#e0e0d7','crease':'#3d5968','vision':'#425f73',
             'sill':'#98acb5','spine':'#52616a','cap':'#d3d9d4','upper':'#aebdc2','plaza':'#d2cfbf',
             'lawn':'#9aa88a','pearl':'#cbd5d8','blade joint':'#bdc9cd'}
    palette={k:s.mat('DJI / '+k,c,.35 if k not in ('deck','plaza') else .08,.43 if k in ('glass','vision') else .64)
             for k,c in colours.items()}
    def band(g,mat,q):s.mesh(GROUP+'/'+g,palette[mat],q,[(0,1,2,3)])
    def plate(g,mat,verts,bottom,top):
        s.prism(GROUP+'/'+g,palette[mat],[xyz(x,y,0)[:2] for x,y in verts],bottom,top)
    plot=[plan(x,y) for x,y in [(252,244),(1041,244),(979,702),(212,702),(212,290)]]
    plate('Court','plaza',plot,.23,.81)
    def rect(x0,y0,x1,y1):
        return [plan(x0,y0),plan(x1,y0),plan(x1,y1),plan(x0,y1)]
    def body(g,mat,p,rise):
        plate(g,mat,p,.82,rise)
    # North and south circular halls terminate the central public passage.
    # Both galleries have eight occupied storeys and a setback at the hall.
    for side in (-1,1):
        outline=[(330,290),(524,290),(524,295),(536,295),(536,352),(555,352),
                 (555,383),(537,383),(537,406),(555,406),(555,452),(537,452),
                 (537,479),(555,479),(555,527),(537,527),(537,634),(521,634),
                 (521,674),(349,674),(349,664),(330,664)]
        p=[plan(x if side==-1 else 1140-x,y) for x,y in outline]
        # Recess the glazing between projecting slab edges. Do not wrap
        # coplanar strips around a single prism, especially on the roof.
        for k in range(8):
            z0=.81+(PODIUM_HEIGHT-.81)*k/8
            z1=.81+(PODIUM_HEIGHT-.81)*(k+1)/8
            plate('Eight-storey galleries','glass',p,z0,z1-.36)
            plate('Podium terrace rims','cap',p,z1-.36,z1)
        # All verticals follow the actual jogs of the gallery perimeter.
        for (x,y),(u,v) in zip(p,p[1:]+p[:1]):
            length=math.hypot(u-x,v-y)
            if length<3.6:continue
            bays=round(length/2.58)
            for j in range(bays):
                t=(j+.5)/bays
                a=x+(u-x)*t
                b=y+(v-y)*t
                w,h=(.074,.138) if x!=u else (.138,.074)
                plate('Podium mullions','sill',[(a-w,b-h),(a+w,b-h),(a+w,b+h),(a-w,b+h)],.81,PODIUM_HEIGHT)
    for py in (310.,621.):
        px,py_local=plan(570.,py);circ=[(px+6.25*math.cos(i*math.tau/52),py_local+6.25*math.sin(i*math.tau/52)) for i in range(52)]
        body('Public rotundas','glass',circ,15.2)
        plate('Rotunda rims','cap',circ,15.2,15.55)
        for i in range(26):
            a=i*math.tau/26
            u=px+6.25*math.cos(a)
            v=py_local+6.25*math.sin(a)
            s.rod(GROUP+'/Rotunda mullions',palette['sill'],xyz(u,v,.81),xyz(u,v,15.21),.092,6)
            if i%2:continue
            s.rod(GROUP+'/Rotunda skylights',palette['fin'],xyz(px,py_local,16.7),
                  xyz(u,v,15.55),.09,5)
        for z in (5.505,10.202):
            ring=[(px+6.37*math.cos(i*math.tau/52),py_local+6.37*math.sin(i*math.tau/52)) for i in range(52)]
            plate('Rotunda rims','cap',ring,z-.23,z)
    for y in (386,463,538):
        plate('Central atrium bridges','deck',rect(534,y-5,606,y+5),13.3,14.5)
        for edge_y in (y-5,y+5):
            for x in (536,547,558,570,582,593,604):
                s.rod(GROUP+'/Bridge rail',palette['sill'],xyz(*plan(x,edge_y),14.5),
                      xyz(*plan(x,edge_y),15.58),.045,5)
            s.rod(GROUP+'/Bridge rail',palette['cap'],xyz(*plan(536,edge_y),15.58),
                  xyz(*plan(604,edge_y),15.58),.055,6)
    for x0,x1,y0,y1,basis in ((941,984,290,389,'East pocket court'),(944,981,425,488,'East pocket court'),
                                 (911,964,539,599,'East linear garden'),(230,262,329,379,'West forecourt')):
        plate(basis,'lawn',rect(x0,y0,x1,y1),.81,1.02)
    for x0,y0,x1,y1 in [(232,440,263,586),(875,293,890,486),(890,295,930,486)]:
        body('Service entry pavilions','deck',rect(x0,y0,x1,y1),4.4)
    # Triangle on the glazed south face narrows between two reflective, independently sloping blades.
    def section(z,side):
        t=max(0.,(z-PODIUM_HEIGHT)/(HEIGHT-PODIUM_HEIGHT));side=float(side)
        inner=3.9+23.2*(1-t)
        outer=9.2+40.2*(1-t)
        v=-8.2-23.6*(1-t)
        rear=9.0+23.9*(1-t)
        return [(side*inner,v),(side*outer,v+4.5),(side*(outer-2.2),rear),(side*(inner-1.5),rear+2)]
    def vertex(z,side,i):
        x,y=section(z,side)[i];return xyz(x,y,z)
    # Use identical sections at every floor. Interpolate in plan *before*
    # rotating. The tapered blade surfaces twist slightly over their height.
    levels=[PODIUM_HEIGHT+i*(HEIGHT-PODIUM_HEIGHT)/47 for i in range(48)]
    def edge(z,side,i,t,offset=0):
        a,b=section(z,side)[i],section(z,side)[(i+1)%4]
        dx,dy=b[0]-a[0],b[1]-a[1]
        k=offset*side/math.hypot(dx,dy)
        return xyz(a[0]+t*dx+k*dy,a[1]+t*dy-k*dx,z)

    for side in (-1,1):
        name=('West' if side<0 else 'East')+' blade'
        for z0,z1 in zip(levels,levels[1:]):
            for i,material in enumerate(('fin','pearl','upper','glass')):
                band(name,material,[edge(z,side,i,t) for z,t in ((z0,0),(z0,1),(z1,1),(z1,0))])
        # End plates are flush with the inclined surfaces, without upright
        # side walls poking out through the tapered envelope.
        for z in (HEIGHT,PODIUM_HEIGHT):
            band(name,'cap',[vertex(z,side,i) for i in range(4)])
        for i,n in enumerate([12,24,12]):
            for j in range(1,n):
                for z0,z1 in zip(levels[::4],levels[4::4]+[HEIGHT]):
                    band(name+' / Close silver fins','blade joint',
                         [edge(z,side,i,t/n,.075) for z,t in
                          ((z0,j-.06),(z0,j+.06),(z1,j+.06),(z1,j-.06))])
        for i in (0,1,2,3):
            s.rod(GROUP+'/'+name+' / Perimeter folds',palette['cap'],
                  vertex(PODIUM_HEIGHT,side,i),vertex(HEIGHT,side,i),.125,6)
    for back in (-1,1):
        def glass(z,t,offset=0):
            x,y=section(z,1)[0 if back<0 else 3]
            return xyz(t*x,y+back*(offset-.36),z)
        for z0,z1 in zip(levels,levels[1:]):
            band('Central glass ravine','vision',
                 [glass(z,t) for z,t in ((z0,-1),(z0,1),(z1,1),(z1,-1))])
            band('Recessed floor lights','sill',
                 [glass(z,t,.065) for z,t in ((z1-.31,-1),(z1-.31,1),(z1,1),(z1,-1))])
        for j in range(-6,7):
            # Tight, low contrast mullions embedded in the dark central glass.
            band('Ravine mullions','crease',[glass(z,t/7,.045) for z,t in
                 ((PODIUM_HEIGHT,j-.023),(PODIUM_HEIGHT,j+.023),(HEIGHT,j+.023),(HEIGHT,j-.023))])
        for side in (-1,1):
            i=0 if back<0 else 3
            band('Ravine reveals','spine',[vertex(PODIUM_HEIGHT,side,i),glass(PODIUM_HEIGHT,side),
                                           glass(HEIGHT,side),vertex(HEIGHT,side,i)])
    for z in (PODIUM_HEIGHT,HEIGHT):
        band('Ravine closure','spine',[vertex(z,side,i) for side,i in ((-1,0),(1,0),(1,3),(-1,3))])

    # Pair each observation gallery with its counterpart at the same floor.
    # Their rear edges engage the diagonal face over the full width.
    for index,d in [(7,4.8),(31,3.4)]:
        z=levels[index]
        for side in (-1,1):
            def deck(t):
                (u,v),(x,y)=section(t,side)[:2]
                return [(u,v+.18),(x,y+.18),(x+side*d,y+.18),
                        (x+side*d,y-3.6),(u,v-4.8)]
            for mat,lo,hi in [('fin',z-.42,z),('spine',z,z+1.48),('cap',z+1.48,z+1.75)]:
                p,q=deck(lo),deck(hi)
                for j in range(1,5):
                    k=(j+1)%5
                    band('Observation ledges',mat,[xyz(*p[j],lo),xyz(*p[k],lo),
                                                    xyz(*q[k],hi),xyz(*q[j],hi)])
                if mat!='spine':
                    a,h=(p,lo) if mat=='fin' else (q,hi)
                    s.mesh(GROUP+'/Observation ledges',palette[mat],[xyz(x,y,h) for x,y in a],
                           [(0,1,4),(1,3,4),(1,2,3)])
    # The project drawing distinguishes the 55th storey and the top frame.
    # Both screen ridges use the same two elevations and meet the same mast.
    for side in (-1,1):
        a,b,c,d=[vertex(HEIGHT,side,i) for i in range(4)]
        x=side*3.15
        forehead=xyz(x,-1.7,272.45)
        back_edge=xyz(x,2.5,275.)
        s.mesh(GROUP+'/Sloping crown screens',palette['fin'],[a,b,forehead,back_edge,c,d],
               [(0,1,2),(1,4,3,2),(4,5,3),(5,0,2,3)])
        for start,end in ((a,forehead),(b,forehead),(c,back_edge),(d,back_edge),(forehead,back_edge)):
            s.rod(GROUP+'/Crown folds',palette['pearl'],start,end,.115,6)
        for end in (forehead,back_edge):
            s.rod(GROUP+'/Crown structure',palette['spine'],end,xyz(0,0,281.5),.24,8)
    for z0,z1,rad,tip in [(HEIGHT,277.,1.03,.82),(277.,283.,.82,.65),(283.,FRAME_TOP,.65,.085)]:
        for i in range(10):
            a,b=i*math.tau/10,(i+1)*math.tau/10
            band('Summit mast','spine',[xyz(rad*math.cos(a),rad*math.sin(a),z0),xyz(rad*math.cos(b),rad*math.sin(b),z0),xyz(tip*math.cos(b),tip*math.sin(b),z1),xyz(tip*math.cos(a),tip*math.sin(a),z1)])
    plate('Inset roof plant','spine',[(-6,0),(6,0),(6,7),(-6,7)],HEIGHT,HEIGHT+2.6)
    return {'centre':CENTER,'building_height_m':HEIGHT,'roof_frame_mark_m':FRAME_TOP,
            'podium_height_m':PODIUM_HEIGHT,'source':SOURCE}

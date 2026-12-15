"""Two interlocking glazed wings of Shenzhen Bay Financial Center B."""
import math

from shapely.geometry import Polygon
from shapely.ops import unary_union

from ab_towers import B_NAME, EAST, chamfer
from landmarks import Parts


SOURCE = 'https://www.skyscrapercenter.com/building/x/47882'
SCHEME = 'https://news.qq.com/rain/a/20251117A06N2Z00'
HEIGHT = 394.4
SHORT = 381.2
PODIUM = 42.
LEG = 9.


def blend(z):
    t = min(1., max(0., (z-188.)/103.))
    return t*t*(3.-2.*t)


def section(z, side):
    """Separate continuous south/north returns and their recessed common joint.

    The joint moves ~39 m between the lower and upper floors. Both wings
    change depth, so a turn around the building also reveals the offset.
    """
    f=blend(z)
    west,east=-40.4,40.4
    seam=-34.4+38.3*f
    if side=='west':
        return chamfer(west,seam,-23.4+1.8*f,27.5-.6*f,.82)
    return chamfer(seam+1.04,east,-27.5+.25*f,22.8-1.9*f,.92)


def build(scene):
    x,y=scene.xy(113.970322,22.525438)
    group=EAST+B_NAME
    for mat,color,metal,rough in [
        ('west pane','#94b9d4',.22,.34),('west reflection','#9bbfd5',.21,.34),
        ('east pane','#9fc2da',.22,.34),('east reflection','#a2c7df',.22,.35),
        ('edge','#7795ac',.32,.38),('floor','#879fad',.25,.42),
        ('reveal','#648baa',.15,.48),('roof','#93A6AC',.10,.65),
        ('deck','#B7C2C0',.06,.73),('glass lobby','#7995A0',.20,.40),
        ('frame','#D2D7D3',.24,.48)]:
        scene.mat('Bay B '+mat,color,metal,rough)

    def prism(name,material,outline,lo,hi):
        scene.prism(group+'/'+name,'Bay B '+material,[(x+u,y+v) for u,v in outline],lo,hi)

    def skirt_point(z,side,edge,t,offset=0):
        ring=section(z,side)
        a,b=ring[edge],ring[(edge+1)%8]
        du,dv=b[0]-a[0],b[1]-a[1]
        length=math.hypot(du,dv)
        return (x+a[0]+du*t+dv/length*offset,
                y+a[1]+dv*t-du/length*offset,z)

    def closed_roof(side,top):
        ring=section(top,side)
        centroid=Polygon(ring).centroid
        cx,cy=centroid.x,centroid.y
        def shrink(f):
            return [(cx+(u-cx)*f,cy+(v-cy)*f) for u,v in ring]
        name=side.capitalize()+' wing/'
        prism(name+'Recessed occupied roof','roof',shrink(.972),top-3.7,top-2.8)
        prism(name+'Mechanical enclosure','deck',shrink(.52),top-2.8,top-1.55)
        # A solid closed screen and narrow projecting coping above each glazed wing.
        faces,cap,blades=Parts(),Parts(),Parts()
        inner=shrink(.965)
        for edge,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
            def pt(pair,z):return x+pair[0],y+pair[1],z
            c,d=inner[edge],inner[(edge+1)%8]
            faces.face([pt(a,top-5.2),pt(b,top-5.2),pt(b,top-.5),pt(a,top-.5)])
            cap.face([pt(a,top-.5),pt(b,top-.5),pt(b,top),pt(a,top)])
            cap.face([pt(a,top),pt(b,top),pt(d,top),pt(c,top)])
            cap.face([pt(c,top),pt(d,top),pt(d,top-3.55),pt(c,top-3.55)])
            n=max(1,round(math.dist(a,b)/1.55))
            for k in range(n):
                s,t=k/n,min(1,(k+.16)/n)
                blades.face([skirt_point(top-4.8,side,edge,s,.15),skirt_point(top-4.8,side,edge,t,.15),
                             skirt_point(top-.53,side,edge,t,.15),skirt_point(top-.53,side,edge,s,.15)])
        for mesh,title,mat in [(faces,'Crown screen','west pane'),(cap,'Crown cap','east reflection'),(blades,'Crown blades','edge')]:
            mesh.send(scene,group+'/'+name+title,'Bay B '+mat)

    for side,top in [('west',HEIGHT),('east',SHORT)]:
        prefix=group+'/'+side.capitalize()+' wing/'
        shell,reflection,mullions,bands=Parts(),Parts(),Parts(),Parts()
        common=2 if side=='west' else 6
        wall_steps=[LEG,188.,*range(190,291,3),291.,top-5.2]
        for edge in range(8):
            base,upper=section(0,side),section(300,side)
            count=max(1,round(max(math.dist(r[edge],r[(edge+1)%8]) for r in (base,upper))/2.45))
            for i in range(count):
                start,end=i/count,(i+1)/count
                mesh=reflection if edge%2 or (i%14 in (3,4) and edge!=common) else shell
                for z0,z1 in zip(wall_steps,wall_steps[1:]):
                    def p(z,t,out=0):return skirt_point(z,side,edge,t,out)
                    mesh.face([p(z0,start),p(z0,end),p(z1,end),p(z1,start)])
                    end_fin=min(end,start+.069/count)
                    mullions.face([p(z0,start,.11),p(z0,end_fin,.17),p(z1,end_fin,.17),p(z1,start,.11)])
            for i in range(1,math.ceil((top-LEG-5.2)/4.85)):
                z=LEG+i*4.85
                bands.face([skirt_point(z,side,edge,0,.14),skirt_point(z,side,edge,1,.14),
                            skirt_point(z+.205,side,edge,1,.14),skirt_point(z+.205,side,edge,0,.14)])
        for mesh,title,mat in [(shell,'Continuous glazing',side+' pane'),
                               (reflection,'Glazing reflections',side+' reflection'),
                               (mullions,'Curving mullions','edge'),(bands,'Floor spandrels','floor')]:
            mesh.send(scene,prefix+title,'Bay B '+mat)
        base=section(0,side)
        prism(side.capitalize()+' wing/Entrance lobby','glass lobby',[(u*.979,v*.96) for u,v in base],.15,LEG)
        prism(side.capitalize()+' wing/Entrance soffit','frame',base,LEG-.38,LEG)
        closed_roof(side,top)
    # Close the interior between both wings. At the street face the setback
    # reveals the flank of the taller wing in both daylight and shade.
    reveal=Parts()
    levels=[.15,188.,*range(190,291,3),291.,SHORT-7.15]
    for z0,z1 in zip(levels,levels[1:]):
        for face_y in (-19.5,15.):
            def p(z,dx):return (x-34.4+38.3*blend(z)+dx,y+face_y,z)
            reveal.face([p(z0,-.12),p(z0,1.09),p(z1,1.09),p(z1,-.12)])
    # Stop the return at the underside of the lower sloping roof.
    reveal.send(scene,group+'/Recessed S joint','Bay B reveal')
    for dx in range(-30,40,5):
        scene.box(group+'/Entrance mullions','Bay B frame',x+dx,y-26.47,.42,.13,.16,8.14)

    podium=chamfer(38,76,-21,23,1.5)
    for i,(lo,hi,x1) in enumerate([(0,14.,76),(14.,28.,75.8),(28.,PODIUM,75.5)]):
        plate=chamfer(38,x1,-21+i*.09,23-i*.09,1.5)
        prism('Twelve-storey podium','glass lobby',plate,lo+.12,hi-.21)
        prism('Podium terraces','deck',plate,hi-.21,hi)
        for f in range(1,round((hi-lo)/3.5)):
            z=lo+3.5*f
            for a,b in zip(plate,plate[1:]+plate[:1]):
                if math.dist(a,b)>8:
                    scene.rod(group+'/Podium floors','Bay B edge',(x+a[0],y+a[1],z),(x+b[0],y+b[1],z),.17,4)
    # South elevation: sloped parapets converge into the notch. Both sides
    # keep the same outside line at all elevations, including the S transition.
    for name,batches in scene.groups.items():
        if not name.startswith(group+'/'):continue
        west=name.startswith(group+'/West wing/')
        east=name.startswith(group+'/East wing/')
        if not (west or east):continue
        top=HEIGHT if west else SHORT
        for batch in batches.values():
            for j in range(0,len(batch.p),3):
                u,z=batch.p[j]-x,batch.p[j+1]
                if z<340:continue
                v=(u+40.4)/44.3 if west else (40.4-u)/35.5
                batch.p[j+1]=z-(6.3 if west else 4.3)*max(0,min(1,v))*(z-340)/(top-340)
    # Dark recessed edge following the bending reveal.
    edge=Parts()
    for a,b in zip(levels,levels[1:]):
        def pt(z,k):
            return (x-34.4+38.3*blend(z)+k,y-23.4+1.8*blend(z)-.18,z)
        edge.face([pt(a,-1.9),pt(a,.5),pt(b,.5),pt(b,-1.9)])
    edge.send(scene,group+'/Curved recessed edge','Bay B reveal')
    seam=[(-34.54,-19.5),(-33.22,-19.5),(-33.22,15),(-34.54,15)]
    plan=unary_union([Polygon(r) for r in (section(0,'west'),section(0,'east'),podium,seam)])
    from shapely.affinity import translate
    footprint=translate(plan,xoff=x,yoff=y)
    return dict(id='P0005',name='深湾金融中心 B 塔',type='写字楼',
        x=x,y=y,h=HEIGHT,min_h=0.,bbox=list(footprint.bounds),
        loops=[list(footprint.exterior.coords)[:-1]],group=group,
        status='在建 · 按公开方案展示',mode='在建 · 按公开方案展示',
        source=SOURCE+' | '+SCHEME,evidence='用户提供的正面与斜侧面效果图、项目报道及CVU项目档案',
        height_basis='CVU建筑高度394.4米；国内项目报道为393.9米',
        roof_basis='正立面左高右低，双翼冠部内收，低翼与女儿墙斜度按图估绘',
        exterior='南向观察时两侧外缘竖直，S 形凹缝在中段横移约 38 米。东侧裙房按图估约 42 米。')

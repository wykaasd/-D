"""AE86 nose, fascia, bumpers, liftback lip and silencer, in the car's local metres.

Executed by ae86.py. A positive length along Y points towards the nose. Text and
optics are incorporated into the parent mesh, so the bumper swap is atomic.
"""


def build_ends():
    add_paints(EndGarnet='631b24', EndRed='d92c28', EndAmber='b55c1c',
               EndReverse='e8e8da', EndRib='393d45', EndSeal='111419',
               EndBrass='bc8731', EndAlloy='81858a', EndCitrine='ffe899')

    def lettering(sign, text, x, d, z, width, height, ink, font='ARIALNB.TTF', spacing=1):
        # Bake the glyphs into their backing part. Keeping them planar avoids
        # thousands of tiny triangles along the sides of the plate lettering.
        curve = bpy.data.curves.new('Stamped letters', 'FONT')
        curve.body = text
        curve.align_x = 'CENTER'
        curve.align_y = 'CENTER'
        curve.space_character = spacing
        curve.resolution_u = 3
        curve.font = bpy.data.fonts.load('C:/Windows/Fonts/' + font, check_existing=True)
        obj = bpy.data.objects.new('Temporary stamps', curve)
        scene.collection.objects.link(obj)
        try:
            eval_obj = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = eval_obj.to_mesh()
            pts = [(v.co.x, v.co.y) for v in mesh.vertices]
            lo, bot = map(min, zip(*pts))
            hi, top = map(max, zip(*pts))
            pts = [(x-sign*width*((u-lo)/(hi-lo)-.5), sign*d,
                    z+height*((v-bot)/(top-bot)-.5)) for u,v in pts]
            for poly in mesh.polygons:
                panel([pts[i] for i in poly.vertices], ink)
            eval_obj.to_mesh_clear()
        finally:
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.curves.remove(curve)

    def trim(sign, x, d, z, w, h, depth, key, r=.006, edge=.0016, bevel=None):
        # The d coordinate is the *outer* face, for accurate recesses and reveals.
        def outline(at, shrink):
            a, b = .5*w-shrink, .5*h-shrink
            cut = max(.0004, min(a*.87, b*.87, r-shrink*.65))
            return [(x+sx*(a-cut)+cut*cos(t), sign*at, z+sz*(b-cut)+cut*sin(t))
                    for k,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))
                    for t in ((k+j*.5)*pi*.5 for j in range(3))]
        edge = min(edge, .36*depth, .18*w, .18*h)
        rear = outline(d-depth,0)
        shoulder = outline(d-edge,0)
        face = outline(d,edge)
        strip(rear, shoulder, key, True)
        strip(shoulder, face, bevel or key, True)
        panel(face,key)
        panel(rear[::-1],key)

    def surround(sign, start, profile):
        # Each section wraps continuously from the left flank, around the
        # rounded corner and centre crown to the right. Width is a half width.
        previous = None
        for z,wide,d,key in profile:
            radius = min(.104,(d-start)*.79)
            wing = [(wide-.008,start), (wide,start+(d-radius-start)*.39),
                    (wide-.003,d-radius)]
            for k in range(1,7):
                t = pi*k/12
                wing.append((wide-.003-radius+radius*cos(t),d-radius+radius*sin(t)))
            wing += [(wide*.64,d+.006),(wide*.36,d+.010)]
            path = [(x,sign*y,z) for x,y in wing+[(0,d+.011)]+[(-x,y) for x,y in wing[::-1]]]
            if previous is None:
                panel(path[::-1],key)
            else:
                strip(previous,path,key)
                panel([previous[0],previous[-1],path[-1],path[0]],'Inset')
            previous = path
        panel(previous,profile[-1][-1])

    def number_plate(sign,d,z):
        trim(sign,0,d-.009,z,.366,.203,.022,'Inset',.014,.005)
        trim(sign,0,d-.004,z,.343,.176,.012,'EndAlloy',.01,.003)
        trim(sign,0,d,z,.332,.166,.009,'Plate',.008,.0015,'Shade')
        for s in (-1,1):
            # Raised edge, mounting bolt and hexagonal steel washer.
            block((s*.160,sign*(d+.0006),z),(.0019,.002,.148),'Shade',.0005)
            block((0,sign*(d+.0006),z+s*.077),(.316,.002,.002),'Shade',.0005)
            p = s*.105
            line([(p,sign*d,z+.054),(p,sign*(d+.003),z+.054)],.0078,'EndAlloy',10)
            line([(p,sign*(d+.003),z+.054),(p,sign*(d+.005),z+.054)],.0055,'Chrome',6)
        lettering(sign,'群馬 55',0,d+.0017,z+.047,.129,.033,'Print','msgothic.ttc',1.07)
        lettering(sign,'さ',sign*.126,d+.0017,z-.023,.025,.031,'Print','msgothic.ttc')
        lettering(sign,'86-03',-sign*.015,d+.0017,z-.025,.220,.077,'Print',spacing=1.09)

    # The upper nose clears the retracted lamp housings, which end at Y=1.975.
    part('Nose')
    for z1,z2,w1,w2,top,bottom,key in [
            (.462,.518,.776,.773,2.024,2.031,'Pearl'),
            (.518,.648,.773,.77,2.024,2.024,'Trim'),
            (.648,.656,.77,.768,2.028,2.024,'Rubber')]:
        solid(*[[(u,y,z) for u,y in ((-w,1.998),(w,1.998),(w,d),(-w,d))]
                for z,w,d in ((z1,w1,bottom),(z2,w2,top))],key)
    # Pressed hood edge and the black shut line along its lower return.
    # Use the same transverse sample positions as the last bonnet section,
    # including the pressed ridges bordering the pop-up lids.
    half = [.117,.241,.33,.376,.4,.416,.447,.516,.648,.747]
    cross = [-v for v in half[::-1]] + [0] + half
    courses = []
    for ratio in (0,.26,.62,1):
        section = []
        for x in cross:
            u = x/.747
            crown = .713+.027*(1-(x/.78)**2)+.005*max(0,1-abs(abs(x)-.405)/.058)
            section.append((u*(.768-.021*ratio),
                            2.029-.014*ratio**3+.008*(1-u*u)*(1-ratio),
                            .655+(crown-.655)*ratio))
        courses.append(section)
    for a,b in zip(courses,courses[1:]):
        strip(a,b,'Pearl')
    strip(courses[-1],[(x,2.004,z-.004) for x,y,z in courses[-1]],'Seam')
    for i in (0,-1):
        panel([c[i] for c in courses]+[(courses[-1][i][0],1.999,.713),
                                         (courses[0][i][0],1.999,.655)],'Pearl')
    trim(1,0,2.033,.585,.772,.125,.026,'Inset',.009)
    for n in range(5):
        block((0,2.038,.541+n*.021),(.717,.014,.006),'EndRib',.001)
    trim(1,0,2.049,.584,.343,.076,.012,'Rubber',.006,.002,'EndAlloy')
    lettering(1,'TRUENO',0,2.0505,.584,.303,.038,'Chrome','GOTHICB.TTF',1.18)
    for s in (-1,1):
        x = s*.568
        trim(1,x,2.036,.584,.396,.127,.035,'Rubber',.011,.003)
        trim(1,x,2.04,.584,.367,.103,.011,'EndAlloy',.01)
        trim(1,s*.519,2.048,.584,.245,.081,.012,'Shade',.007,.002,'Chrome')
        trim(1,s*.692,2.048,.584,.097,.081,.012,'Turn',.007,.002,'EndAmber')
        for j in range(30):
            block((s*(.402+j*.01147),2.049,.584),(.0021,.002,.067),
                  'EndAmber' if j>=21 else 'EndAlloy',.0005)
        block((x,2.0505,.611),(.33,.0018,.005),'Plate',.0005)
        for offs in (-.181,.181):
            line([(x+offs,2.038,.584),(x+offs,2.043,.584)],.004,'EndSeal')
        # Amber wrap on the front wing, not a second grille reflector.
        block((s*.775,1.976,.581),(.013,.106,.084),'Rubber',.003)
        block((s*.783,1.973,.582),(.007,.09,.064),'Turn',.002)
    finish()

    part('BumperFront')
    surround(1,1.649,[
        (.158,.784,2.057,'Inset'),(.165,.811,2.082,'Rubber'),(.179,.82,2.088,'Trim'),
        (.189,.819,2.083,'EndRib'),(.198,.81,2.063,'Rubber'),(.269,.812,2.066,'Trim'),
        (.371,.816,2.066,'Trim'),(.38,.817,2.071,'EndRib'),(.385,.813,2.071,'Rubber'),
        (.398,.827,2.087,'Rubber'),(.425,.826,2.086,'EndRib'),(.444,.811,2.066,'Trim'),
        (.449,.805,2.055,'Inset'),(.472,.802,2.046,'Trim'),(.484,.791,2.034,'Pearl')])
    trim(1,0,2.082,.298,1.345,.159,.025,'EndSeal',.022,.005,'EndRib')
    trim(1,0,2.085,.296,.831,.145,.012,'Inset',.012)
    for j in range(4):
        block((0,2.088,.242+j*.035),(.814,.017,.008),'EndRib',.003)
    for x in (-.372,-.301,-.236,.236,.301,.372):
        block((x,2.087,.297),(.008,.012,.132),'Rubber',.002)
    for s in (-1,1):
        x=s*.528
        trim(1,x,2.092,.300,.224,.146,.018,'Rubber',.016,.005,'EndRib')
        trim(1,x,2.096,.301,.203,.126,.011,'EndBrass',.012,.003,'EndAlloy')
        trim(1,x,2.102,.301,.182,.103,.009,'Fog',.009,.003)
        for j in range(-8,9):
            block((x+j*.0099,2.1026,.301),(.0015,.0014,.082),
                  'EndCitrine' if j%3 else 'EndBrass',.0003)
        block((x,2.1039,.329),(.159,.0014,.006),'EndCitrine',.0005)
        trim(1,s*.701,2.089,.353,.068,.192,.044,'Rubber',.013,.006,'Trim')
        block((s*.701,2.09,.348),(.045,.002,.101),'EndSeal')
    number_plate(1,2.119,.315)
    finish()

    part('Liftback')
    surround(-1,1.969,[
        (.438,.768,2.029,'Inset'),(.477,.773,2.033,'Pearl'),
        (.502,.778,2.035,'Pearl'),(.519,.778,2.036,'Trim'),
        (.570,.778,2.037,'Pearl'),(.601,.779,2.04,'Pearl'),
        (.608,.779,2.043,'Rubber'),(.823,.776,2.043,'EndSeal'),
        (.847,.774,2.026,'Pearl'),(.862,.747,1.988,'Pearl')])
    # Return to the lower edge of the bowed rear screen with the lip removed.
    cross=[-1,-.958,-.944]+[i*.116 for i in range(-8,9)]+[.944,.958,1]
    strip([(.747*t,-1.987,.862) for t in cross],
          [(.75*t,-1.965,.865+.017*(1-t*t)) for t in cross],'Pearl')
    trim(-1,0,2.057,.714,.517,.207,.014,'Trim',.005,.002,'Rubber')
    trim(-1,0,2.061,.717,.466,.154,.009,'EndSeal',.006)
    lettering(-1,'TOYOTA',0,2.063,.749,.231,.035,'Chrome','GOTHICB.TTF',1.14)
    line([(0,-2.061,.676),(0,-2.066,.676)],.011,'Chrome',12)
    block((0,-2.067,.676),(.012,.002,.003),'Inset',.0005)
    lettering(-1,'SPRINTER TRUENO',-.511,2.053,.558,.357,.029,'Trim',spacing=1.10)
    lettering(-1,'GT  APEX',.537,2.053,.559,.187,.033,'Trim','GOTHICB.TTF',1.06)
    for s in (-1,1):
        # Individual ribbed cells and period black separators below a bright top edge.
        trim(-1,s*.498,2.061,.718,.524,.219,.045,'Rubber',.014,.004,'Trim')
        trim(-1,s*.499,2.068,.72,.498,.193,.016,'EndGarnet',.012,.004)
        for top in (False,True):
            z=.757 if top else .673
            h=.088 if top else .063
            for i in range(4):
                x=s*(.3235+.117*i)
                if top:
                    tint,reed = ('Turn','EndAmber') if i==3 else ('Brake','EndRed')
                else:
                    tint,reed = ('EndReverse','Chrome') if i==0 else ('Stop','Brake')
                trim(-1,x,2.073,z,.113,h,.008,tint,.004,.002)
                for k in range(-4,5):
                    block((x+k*.0115,-2.074,z),(.002,.0017,h-.009),reed,.0004)
                block((x,-2.075,z+h*.28),(.108,.0019,.004),
                      'EndCitrine' if tint=='Turn' else 'Plate' if i==0 and not top else 'EndRed',.0005)
        for z in (.636,.671,.707,.754,.799):
            block((s*.499,-2.076,z),(.485,.004,.0043),'EndSeal',.0006)
        block((s*.499,-2.074,.81),(.473,.003,.005),'EndRed',.001)
        for z in (.647,.739,.788):
            line([(s*.745,-2.064,z),(s*.745,-2.073,z)],.0036,'Chrome')
        # The side marker follows the taper of the quarter panel.
        for z,h,key,dx in ((.719,.182,'Rubber',0),(.714,.158,'EndGarnet',.003),
                            (.761,.052,'Turn',.005),(.681,.075,'Brake',.005)):
            path=[(.808,-1.837),(.799,-1.913),(.791,-1.996),(.782,-2.032),
                  (.762,-2.055),(.747,-2.061)]
            a=[(s*(x+dx),y-dx,z-h/2) for x,y in path]
            b=[(x,y,z+h/2) for x,y,_ in a]
            strip(a,b,key)
            for p in (a,b):
                strip(p,[(x-s*.024,y+.007,hp) for x,y,hp in p],key)
            panel([a[0],b[0],(b[0][0]-s*.024,b[0][1],b[0][2]),
                   (a[0][0]-s*.024,a[0][1],a[0][2])],key)
    finish()

    part('BumperRear')
    surround(-1,1.635,[
        (.168,.766,2.009,'Inset'),(.188,.799,2.052,'Rubber'),(.203,.808,2.064,'Trim'),
        (.318,.813,2.074,'Trim'),(.34,.816,2.083,'EndRib'),(.349,.81,2.064,'Rubber'),
        (.361,.825,2.083,'Rubber'),(.407,.827,2.083,'Trim'),(.423,.823,2.081,'EndRib'),
        (.443,.812,2.064,'Trim'),(.448,.802,2.054,'Rubber'),(.461,.792,2.045,'Trim'),
        (.477,.785,2.037,'Pearl')])
    for s in (-1,1):
        trim(-1,s*.682,2.095,.349,.084,.192,.054,'Rubber',.015,.007,'Trim')
        trim(-1,s*.682,2.097,.351,.063,.155,.009,'EndSeal',.011)
        trim(-1,s*.489,2.083,.26,.156,.034,.017,'EndSeal',.007)
        trim(-1,s*.489,2.086,.261,.133,.022,.009,'Brake',.005)
    trim(-1,0,2.097,.332,.429,.221,.019,'Rubber',.02,.006)
    number_plate(-1,2.113,.33)
    for x in (-.106,.106):
        trim(-1,x,2.109,.435,.08,.023,.014,'EndRib',.006)
        block((x,-2.106,.422),(.056,.01,.005),'Plate')
    finish()

    part('Spoiler',(0,-2.001,.853))
    # Low-profile moulded lip, rolled ends, dark rubber mounting gasket.
    sections=[]
    for u in (-1,-.985,-.927,-.755,-.5,0,.5,.755,.927,.985,1):
        t=abs(u)
        y0=-1.966
        length=.158-.014*t*t-.014*t**12
        h=.857+.008*(1-t*t)-.009*t**12
        a=.78*u
        sections.append([(a,y0-y*length,h+z+.018*(1-t*t)*max(0,1-5*y)) for y,z in
            ((0,0),(.07,.009),(.54,.02),(.91,.045),(1,.042),(1,.026),(.92,.018),
             (.54,.001),(.36,-.015),(.22,-.017),(.18,-.012))])
    for a,b in zip(sections,sections[1:]):
        for i in range(len(a)):
            k=(i+1)%len(a)
            panel([a[i],a[k],b[k],b[i]],'Rubber' if i>=8 else 'Shade' if i in (5,6) else 'Pearl')
    panel(sections[0],'Pearl')
    panel(sections[-1][::-1],'Pearl')
    finish()

    part('Exhaust',(-.531,-1.648,.135))
    def section(d,r):
        return [(-.531+r*cos(a),-d+.19*r*sin(a),.136+r*sin(a))
                for a in (j*pi/16 for j in range(32))]
    for a,b,key in [((1.622,.079),(1.881,.079),'EndAlloy'),((1.881,.079),(1.91,.039),'Gunmetal'),
                    ((1.91,.039),(2.014,.039),'Lip'),((2.014,.039),(2.039,.048),'EndAlloy'),
                    ((2.039,.048),(2.132,.048),'Chrome'),((2.132,.048),(2.135,.045),'EndAlloy'),
                    ((2.135,.045),(2.129,.04),'Chrome'),((2.129,.04),(2.041,.04),'EndSeal')]:
        strip(section(*a),section(*b),key,True)
    panel(section(2.041,.04),'Inset')
    panel(section(1.622,.079),'Lip')
    finish()


build_ends()

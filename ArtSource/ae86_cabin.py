"""Sanroku coupe interior. Metres, right-hand drive, forward +Y, up +Z.

Executed by ae86.py. Steering and instrument pivots are in model coordinates.
"""

def build_cabin():
    add_paints(CabCarpet='282933', CabVinyl='3e404b', CabEdge='656570',
               CabFabric='746e6e', CabTwill='68636a', CabThread='aba29a', CabWeave='514e56',
               CabStripe='bb5540', CabNeedle='ff5b37', CabAmber='ffb464',
               CabDialInk='f4ead5', CabMirror='82929a')
    tau = 2*pi
    ink, shell, seam = 'Inset', 'CabVinyl', 'CabEdge'
    cloth, weave, stitch = 'CabFabric', 'CabWeave', 'CabThread'
    charcoal, accent, glyph, red = 'CabCarpet', 'CabStripe', 'CabDialInk', 'CabNeedle'

    def ellipse(center, right, up, count=24):
        return [Vector(center)+cos(tau*i/count)*Vector(right)+sin(tau*i/count)*Vector(up)
                for i in range(count)]

    def oval_band(center, radius, outer, paint, count=48):
        strip(ellipse(center,(radius,0,0),(0,0,radius),count),
              ellipse(center,(outer,0,0),(0,0,outer),count),paint,True)

    def patch(x, y, z, w, h, paint):
        panel([(x+dx*w/2,y,z+dz*h/2) for dx,dz in ((-1,-1),(1,-1),(1,1),(-1,1))],paint)

    def section(x0, x1, outline, paint):
        solid(*[[(x,y,z) for y,z in outline] for x in (x0,x1)],paint)

    def lathe(rows, paint, sides=20):
        # Rows describe elliptical sections of soft parts rather than rigid extrusions.
        rings = [ellipse((x,y,z),(w,0,0),(0,d,0),sides) for x,y,z,w,d in rows]
        for a,b in zip(rings,rings[1:]):
            strip(a,b,paint,True)
        panel(rings[0][::-1],paint)
        panel(rings[-1],paint)

    def lettering(text, center, height, paint, to_world=None):
        # Convert the glyphs into the current batch so moving lettering remains
        # attached to its parent. No font or texture dependency at runtime.
        data=bpy.data.curves.new('CabLetter','FONT')
        data.align_x='CENTER'
        data.align_y='CENTER'
        data.body=text
        data.size=height
        data.resolution_u=2
        obj=bpy.data.objects.new('CabLetter',data)
        scene.collection.objects.link(obj)
        mesh=obj.to_mesh()
        points=[Vector(center)+Vector((v.co.x,0,v.co.y)) for v in mesh.vertices]
        if to_world:
            points=[to_world(p) for p in points]
        for poly in mesh.polygons:
            panel([points[i] for i in poly.vertices],paint)
        obj.to_mesh_clear()
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.curves.remove(data)

    part('CabinFloor')
    block((0,-.415,.173),(1.398,2.39,.034),charcoal)
    # Firewall, wheel housings, transmission tunnel and rear luggage cover.
    section(-.7,.7,[(.56,.19),(.78,.19),(.78,.79),(.66,.6)],charcoal)
    section(-.099,.099,[(-.94,.183),(.686,.183),(.666,.39),(.26,.326),(-.77,.283)],shell)
    for side in (-1,1):
        x=side*.345
        block((x,.265,.196),(.427,.54,.012),'Rubber',.004)
        for i in range(12):
            block((x-.167+i*.03,.33,.204),(.008,.268,.004),charcoal)
        block((side*.647,-1.21,.421),(.182,.74,.422),charcoal,.055)
        block((side*.65,.518,.323),(.121,.33,.303),charcoal,.038)
    block((0,-1.593,.76),(1.346,.71,.053),charcoal,.017)
    for side in (-1,1):
        x=.432*side
        line([(x,-1.53,.786),(x,-1.53,.795)],.092,ink,28)
        for i in range(-6,7):
            block((x,-1.53+i*.012,.795),(.163-.0017*i*i,.006,.004),shell,.001)
    # Rear fold-down bench with a center seam, belt latches and raised side wings.
    for side in (-1,1):
        x=.297*side
        block((x,-.97,.344),(.586,.43,.125),weave,.042)
        block((x,-1.207,.604),(.586,.128,.462),weave,.037,(.234,0,0))
        for i in range(6):
            u=x+(i-2.5)*.068
            block((u,-.971,.402),(.066,.379,.022),cloth,.009)
            block((u,-1.142,.604),(.066,.022,.391),cloth,.008,(.234,0,0))
        for dx in (-.239,.239):
            lathe([(x+dx,-1.09,.395,.054,.061),(x+dx,-1.139,.655,.067,.068),
                   (x+dx,-1.177,.811,.06,.043),(x+dx,-1.191,.837,.042,.032)],shell,12)
        block((x,-1.135,.68),(.409,.021,.016),accent,.005,(.234,0,0))
        block((side*.069,-.97,.428),(.047,.089,.073),ink,.009)
        block((side*.069,-.974,.466),(.036,.048,.008),accent)
    finish()

    def seat(x,side):
        part('SeatRight' if side>0 else 'SeatLeft')
        for dx in (-.155,.155):
            block((x+dx,-.194,.226),(.039,.525,.061),'Trim',.007)
            block((x+dx,-.194,.266),(.048,.461,.029),seam,.006)
        # Contoured cushion and raised hip bolsters.
        lathe([(x,-.207,.252,.19,.239),(x,-.207,.286,.237,.27),
               (x,-.182,.317,.238,.264),(x,-.174,.339,.218,.239)],shell)
        cushion=[(-.423,.346),(-.351,.364),(-.216,.36),(-.103,.375),
                 (.001,.404),(.057,.396),(.076,.381),(.081,.344)]
        section(x-.164,x+.164,[(y,z-.002) for y,z in cushion]+[(.04,.29),(-.398,.29)],weave)
        # The cloth has alternating warp bands and double piping. The same
        # motif wraps over the cushion and up the backrest.
        back=[(-.42,.376),(-.406,.448),(-.417,.536),(-.457,.643),
              (-.492,.779),(-.52,.859),(-.538,.896),(-.577,.918)]
        def upholstered(profile):
            for j in range(10):
                dx=(j-5)*.03
                a=[(x+dx,y,z) for y,z in profile]
                b=[(x+dx+.029,y+.001,z+.001) for y,z in profile]
                strip(a,b,cloth if j%2==0 else 'CabTwill')
                strip(b,[(x+dx+.03,y,z) for y,z in profile],weave)
            for sign in (-1,1):
                for offset,width,mat in [(.15,.012,weave),(.162,.002,stitch)]:
                    strip([(x+sign*offset,y,z) for y,z in profile],
                          [(x+sign*(offset+width),y,z) for y,z in profile],mat)
        upholstered(cushion)
        upholstered(back)
        # Back shell and rear pocket.
        section(x-.172,x+.172,[(-.502,.314),(-.616,.849),(-.604,.906),(-.57,.913),
                               (-.49,.72),(-.441,.536),(-.43,.371)],shell)
        block((x,-.569,.574),(.315,.017,.213),charcoal,.012,(.21,0,0))
        block((x,-.597,.678),(.302,.015,.014),seam,.004,(.21,0,0))
        for off in (-1,1):
            lathe([(x+off*.178,-.185,.292,.049,.22),
                   (x+off*.191,-.176,.34,.066,.252),
                   (x+off*.196,-.178,.399,.056,.237),
                   (x+off*.196,-.214,.429,.043,.191),
                   (x+off*.19,-.231,.443,.025,.131)],shell,14)
            lathe([(x+off*.18,-.448,.359,.048,.053),
                   (x+off*.193,-.418,.481,.065,.121),
                   (x+off*.186,-.475,.668,.054,.112),
                   (x+off*.177,-.508,.764,.054,.115),
                   (x+off*.166,-.546,.861,.043,.079),
                   (x+off*.144,-.568,.913,.03,.041)],shell,14)
            line([(x+off*.175,y+.013,z) for y,z in back[1:-1]],.002,seam,5)
            # Recline dial and inner belt buckle.
            line([(x+off*.233,-.395,.329),(x+off*.259,-.395,.329)],.05,ink,16)
            line([(x+off*.258,-.395,.329),(x+off*.261,-.395,.329)],.036,seam,16)
            line([(x+off*.064,-.558,.875),(x+off*.064,-.593,1.027)],.008,'Chrome',8)
        block((x-side*.26,-.314,.396),(.037,.067,.109),ink,.009,(-.22,0,0))
        block((x-side*.26,-.302,.453),(.03,.05,.013),red,.004,(-.22,0,0))
        # Upper insert with two fine stripes and a padded trapezoidal headrest.
        for h,mat in ((.758,accent),(.776,stitch),(.788,accent)):
            block((x,-.487-(h-.758)*.28+.005,h),(.302,.004,.008),mat,.002,(.28,0,0))
        block((x,-.567,.895),(.321,.059,.066),shell,.021,(.16,0,0))
        lathe([(x,-.584,.964,.106,.045),(x,-.587,.978,.139,.063),
               (x,-.6,1.069,.141,.075),(x,-.609,1.102,.125,.068),
               (x,-.61,1.117,.099,.05)],shell,18)
        for y in (-.531,-.669):
            block((x,y,1.043),(.178,.025,.088),weave,.019,(.128,0,0))
        # Door-pillar shoulder belt and lower anchor, clear of the moving doors.
        block((side*.655,-.635,.977),(.04,.058,.094),charcoal,.01)
        strip([(side*.644,-.637,.999),(side*.649,-.657,.647),(side*.647,-.578,.203)],
              [(side*.644,-.592,.987),(side*.649,-.612,.642),(side*.647,-.533,.203)],'Rubber')
        block((side*.645,-.552,.206),(.044,.071,.033),'Trim',.005)
        finish()
    for side in (-1,1):
        seat(side*.345,side)

    add_paints(CabDash='343844', CabPadded='474b56', CabRecess='151820',
               CabNickel='979b9f', CabBrushed='666d79', CabDialFace='11151b',
               CabDialSun='1b2029', CabHot='cc4832', CabIce='76acbd')
    dash, pad, shadow = 'CabDash','CabPadded','CabRecess'
    satin, nickel = 'CabBrushed','CabNickel'

    # Moulded panels have a narrow turned edge and a return to the backing
    # surface. Coordinates refer to the visible front, facing the seats.
    def frame(x,y,z,w,h,r):
        points=[]
        for i,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for j in range(4):
                a=(i+j/3)*pi/2
                points.append((x+sx*(w/2-r)+r*cos(a),y,z+sz*(h/2-r)+r*sin(a)))
        return points

    def fascia(x,y,z,w,h,paint,edge,depth=.01,r=.006,b=.0018):
        front=frame(x,y,z,w-2*b,h-2*b,r-b)
        shoulder=frame(x,y+b,z,w,h,r)
        panel(front,paint)
        strip(front,shoulder,edge,True)
        strip(shoulder,frame(x,y+depth,z,w,h,r),paint,True)

    part('Dashboard')
    section(-.695,.695,[(.464,.447),(.793,.447),(.804,.795),(.714,.81),
                         (.476,.788),(.415,.77),(.404,.744),(.414,.69),(.435,.511)],dash)
    section(-.699,.699,[(.407,.747),(.804,.786),(.803,.814),(.762,.828),(.485,.811),
                         (.438,.805),(.405,.794),(.393,.782),(.391,.765),(.394,.757)],charcoal)
    # The defogger vents follow the rake of the dash top. Split the slot into
    # two bays with a recessed grille so the windscreen base has real depth.
    for side in (-1,1):
        x=side*.386
        block((x,.674,.8235),(.481,.081,.005),pad,.002,(.061,0,0))
        block((x,.674,.826),(.466,.067,.004),shadow,.001,(.061,0,0))
        for j in (-1,0,1):
            block((x,.674+.016*j,.829+.001*j),(.457,.005,.004),dash,.001)
        for offset in (-.153,0,.153):
            block((x+offset,.674,.83),(.005,.064,.004),dash,.001,(.061,0,0))

    # The passenger pad wraps under the narrow brushed strip, with a dark
    # shut line around the glove box and a separate recessed pull.
    section(-.693,-.115,[(.413,.669),(.47,.668),(.461,.785),(.402,.779),
                          (.393,.765),(.391,.748),(.392,.692),(.395,.677)],pad)
    section(-.686,-.121,[(.394,.657),(.437,.661),(.437,.675),(.392,.674)],shadow)
    section(-.685,-.123,[(.391,.666),(.4,.666),(.395,.673),(.39,.671)],satin)
    fascia(-.401,.389,.559,.491,.193,shadow,'Rubber',.079,.015,.003)
    fascia(-.401,.38,.559,.482,.184,shell,pad,.012,.013,.004)
    fascia(-.401,.376,.608,.128,.043,ink,dash,r=.008)
    fascia(-.41,.37,.616,.09,.017,charcoal,satin,r=.004,b=.0014)
    patch(-.41,.369,.62,.079,.002,nickel)
    line([(-.35,.377,.609),(-.35,.371,.609)],.010,satin,16)
    patch(-.35,.37,.609,.002,.012,shadow)
    fascia(-.25,.386,.718,.167,.034,dash,satin,r=.004,b=.0012)
    for i,c in enumerate(('CabAmber',accent,'CabHot')):
        x=-.323+i*.007
        panel([(x,.385,.71),(x+.005,.385,.71),(x+.011,.385,.726),(x+.006,.385,.726)],c)
    lettering('GT  APEX',(-.24,.385,.718),.024,stitch)

    # Louver boxes. The vertical guides sit behind the sloped blades. A
    # shallow finger tab clips over the central blade of each register.
    def vent(x,w):
        z=.721
        block((x,.4,z),(w,.05,.09),charcoal,.009)
        outer=frame(x,.365,z,w,.093,.009)
        lip=frame(x,.36,z,w-.006,.087,.007)
        strip(outer,frame(x,.384,z,w,.093,.009),charcoal,True)
        strip(lip,outer,pad,True)
        rim=frame(x,.36,z,w-.012,.079,.006)
        strip(lip,rim,charcoal,True)
        duct=frame(x,.373,z,w-.018,.07,.004)
        strip(rim,duct,'Rubber',True)
        panel(duct,ink)
        for u in (-.23,.23):
            block((x+w*u,.365,z),(.003,.014,.068),dash,.001)
        for j in range(-2,3):
            h=z+.013*j
            section(x-w*.5+.009,x+w*.5-.009,[(.355,h),(.357,h-.002),
                    (.371,h-.004),(.371,h-.001),(.358,h+.002),(.355,h+.001)],pad)
            patch(x,.3546,h+.0005,w-.019,.0013,satin)
        fascia(x,.347,z,.026,.01,charcoal,satin,.018,.003,.001)
        patch(x,.3465,z,.018,.002,nickel)

    for x,w in ((-.612,.132),(-.063,.11),(.053,.11),(.622,.116)):
        vent(x,w)

    # Tilted console with a narrow raised surround for the slider controls,
    # cassette radio and pull-out tray.
    section(-.13,.13,[(.311,.306),(.585,.316),(.574,.755),(.388,.764),
                       (.356,.68),(.353,.602),(.349,.472),(.33,.411)],dash)
    fascia(0,.341,.534,.24,.273,charcoal,pad,.055,.012,.003)
    fascia(0,.337,.535,.226,.26,shadow,'Rubber',.009,.008)
    fascia(0,.333,.609,.207,.097,dash,pad)
    for j,x in enumerate((-.052,-.018,.009)):
        z=.582+j*.024
        patch(-.018,.332,z,.149,.007,ink)
        patch(-.018,.3315,z-.004,.146,.0015,seam)
        if j==2:
            patch(-.057,.332,z+.01,.071,.004,'CabIce')
            patch(.019,.332,z+.01,.071,.004,accent)
            for i in range(9):
                patch(-.089+i*.0176,.3315,z+.01,.001,.004,dash)
        else:
            lettering('OFF     1     2     3     HI' if j==0 else 'VENT       HEAT       DEF',
                      (-.018,.332,z+.01),.011,stitch)
        fascia(x,.319,z,.022,.012,charcoal,satin,.016,.003,.0013)
        patch(x,.3185,z+.001,.015,.002,nickel)
    fascia(.077,.324,.591,.036,.037,accent,'CabHot',.012,.005)
    outer=[(.077+sin(i*tau/3)*.013,.323,.59+cos(i*tau/3)*.013) for i in range(3)]
    inner=[(.077+sin(i*tau/3)*.008,.323,.59+cos(i*tau/3)*.008) for i in range(3)]
    strip(outer,inner,glyph,True)
    fascia(.077,.325,.636,.035,.022,charcoal,satin,.012,.004,.001)
    lettering('A/C',(.077,.324,.636),.012,stitch)

    fascia(0,.332,.513,.207,.083,'Rubber',satin,r=.005,b=.001)
    fascia(-.036,.329,.534,.119,.019,ink,dash,r=.003,b=.001)
    patch(-.036,.328,.538,.108,.003,pad)
    fascia(.063,.329,.534,.065,.022,ink,dash,r=.003,b=.001)
    lettering('14:30',(.063,.328,.534),.018,'CabAmber')
    for i in range(6):
        x=-.0525+i*.021
        fascia(x,.323,.487,.019,.014,dash,satin,r=.002,b=.0008)
        lettering(str(i+1),(x,.322,.487),.009,stitch)
    for x in (-.083,.083):
        line([(x,.332,.499),(x,.328,.499)],.017,satin,24)
        line([(x,.328,.499),(x,.315,.499)],.015,charcoal,24)
        line([(x,.315,.499),(x,.313,.499)],.013,pad,24)
        patch(x,.312,.508,.002,.006,nickel)
    patch(0,.331,.51,.122,.018,ink)
    for j in range(21):
        patch(-.055+.0055*j,.33,.508,.001,.009 if j%5==0 else .004,'CabAmber')
    patch(.01,.329,.51,.002,.015,red)
    fascia(0,.327,.436,.202,.049,dash,pad,.019)
    fascia(0,.317,.447,.13,.011,charcoal,satin,.014,.003,.001)

    # Broad, padded instrument hood. The end sections fall away onto the
    # dashboard and the rolled lip casts a shadow on the dial surround.
    brow=[(.326,.809),(.327,.825),(.334,.835),(.356,.843),(.415,.847),
          (.487,.845),(.584,.83),(.651,.812),(.613,.789),(.411,.787)]
    previous=None
    for dx,drop,recede in ((-.232,.042,.04),(-.221,.017,.016),(-.202,.004,.004),
                           (-.177,0,0),(.177,0,0),(.202,.004,.004),(.221,.017,.016),
                           (.232,.042,.04)):
        row=[(.345+dx,y+recede,z-drop) for y,z in brow]
        if previous is None:
            panel(row,charcoal)
        else:
            for i,color in enumerate((dash,pad,dash,charcoal,charcoal,charcoal,charcoal,
                                      charcoal,charcoal,shadow)):
                j=(i+1)%len(row)
                panel([previous[i],previous[j],row[j],row[i]],color)
        previous=row
    panel(previous[::-1],charcoal)
    fascia(.345,.365,.704,.448,.195,charcoal,dash,.074,.027,.005)
    fascia(.345,.36,.707,.434,.178,shadow,pad,.012,.023,.002)
    # A small return around the clear gauge cover leaves the entire range of
    # both needles visible from the driver's eye.
    lip=frame(.345,.345,.707,.436,.182,.023)
    strip(lip,frame(.345,.366,.707,.443,.19,.026),dash,True)
    inner=frame(.345,.345,.707,.43,.176,.021)
    strip(lip,inner,satin,True)
    strip(inner,frame(.345,.36,.707,.425,.17,.02),'Rubber',True)
    finish()

    part('Instruments')
    def face_point(x,z,a,r,y=.351):
        return (x+sin(a)*r,y,z+cos(a)*r)

    for x,z,r,divisions in ((.273,.709,.064,9),(.417,.709,.064,9),
                            (.173,.705,.027,0),(.517,.705,.027,0)):
        tach=x==.273
        # Rolled black binnacles with a turned metal inner edge.
        sides=64 if divisions else 36
        rings=[ellipse((x,y,z),(radius,0,0),(0,0,radius),sides)
               for y,radius in ((.361,r+.004),(.351,r+.003),(.349,r+.0015),
                                (.349,r),(.354,r-.0015))]
        for a,b,c in zip(rings,rings[1:],(charcoal,pad,satin,'Rubber')):
            strip(a,b,c,True)
        panel(rings[-1],'CabDialFace')
        # Subtle cool reflection across the top of the dial glass.
        panel([face_point(x,z,radians(-72+108*i/24),r-.0016,.3536) for i in range(25)],
              'CabDialSun')
        n=divisions*4 if divisions else 8
        sweep=radians(240 if divisions else 126)
        if tach:
            angles=[radians(80+40*j/10) for j in range(11)]
            strip(*[[face_point(x,z,a,d,.353) for a in angles] for d in (.053,.062)],'CabHot')
        for i in range(n+1):
            a=(i/n-.5)*sweep
            major=i%4==0
            width=(.018 if major else .009) if divisions else .03
            lo=r*(.813 if major else (.854 if i%2==0 else .891))
            color=glyph if major or i%2==0 else 'CabThread'
            if not divisions and i==(8 if x<.345 else 0):
                color=red
            panel([face_point(x,z,a+da,d) for da,d in ((-width,lo),(width,lo),
                   (width,r*.953),(-width,r*.953))],color)
            if divisions and major:
                number=str(i//4*(1 if tach else 20))
                pivot=face_point(x,z,a,.042)
                # Condense the three-digit speed marks to keep the indices
                # clear of each other and of the radial graduation lines.
                scale=1 if tach else .77
                lettering(number,pivot,.016 if tach else .014,
                          red if tach and i>=32 else glyph,
                          lambda p: (pivot[0]+(p.x-pivot[0])*scale,p.y,p.z))
        if divisions:
            lettering('x1000 r/min' if tach else 'km/h',(x,.351,z-.025),.0098,glyph)
            if not tach:
                patch(x,.351,z-.041,.051,.014,satin)
                for j,digit in enumerate('08631'):
                    u=x+(j-2)*.0097
                    patch(u,.3505,z-.041,.009,.012,'Rubber')
                    lettering(digit,(u,.35,z-.041),.011,glyph)
        else:
            lettering('E      F' if x>.345 else 'C      H',(x,.352,z-.005),.011,glyph)
            lettering('FUEL' if x>.345 else 'TEMP',(x,.352,z-.016),.008,stitch)
            a=.26 if x<.345 else -.36
            line([(x,.35,z),face_point(x,z,a,.024,.35)],.0013,red,5)
        line([(x,.352,z),(x,.343,z)],.006,'Rubber',18)
        oval_band((x,.3428,z),.004,.005,satin,18)
    finish()
    for name,x in (('CabSpeedNeedle',.417),('CabTachNeedle',.273)):
        part(name,(x,.347,.709))
        a=radians(-120)
        def needle(r,t,y=.347):
            return (x+sin(a)*r+cos(a)*t,y,.709+cos(a)*r-sin(a)*t)
        profile=[(-.013,-.0022),(.054,-.0009),(.054,.0009),(-.013,.0022)]
        solid(*[[needle(d,u,y) for d,u in profile] for y in (.346,.348)],red)
        panel([needle(d,u,.3458) for d,u in ((.006,-.0007),(.052,0),(.006,.0005))],'CabAmber')
        finish()

    part('Controls')
    # Gear gaiter, boot pleats, shift knob and handbrake.
    block((0,.026,.317),(.19,.575,.073),charcoal,.022)
    block((0,.116,.359),(.166,.174,.018),seam,.008)
    block((0,.116,.368),(.15,.16,.015),ink,.006)
    lathe([(0,.116,.37,.073,.076),(.002,.115,.388,.064,.069),
           (.002,.113,.397,.05,.053),(.002,.11,.404,.057,.056),
           (.005,.102,.422,.04,.038),(.005,.098,.429,.046,.039),
           (.006,.095,.446,.017,.018)],'Rubber',12)
    line([(.006,.095,.443),(.01,.069,.527)],.009,'Chrome',10)
    lathe([(.009,.074,.502,.013,.014),(.01,.07,.518,.021,.021),
           (.01,.067,.549,.029,.029),(.01,.067,.568,.024,.023),
           (.01,.067,.573,.016,.016)],'Trim',16)
    for x in (-.001,.01,.021):
        line([(x,.059,.574),(x,.075,.574)],.00075,stitch,4)
    line([(-.001,.067,.574),(.021,.067,.574)],.00075,stitch,4)
    line([(.044,-.303,.327),(.044,-.135,.41)],.015,ink,10)
    line([(.044,-.19,.383),(.044,-.044,.456)],.019,charcoal,12)
    line([(.044,-.044,.456),(.044,-.032,.462)],.01,'Chrome',10)
    # Three suspended pedals, distinct accelerator shape.
    for x,w,h in ((.238,.065,.068),(.366,.073,.067),(.501,.045,.112)):
        line([(x,.548,.527),(x,.475,.328)],.009,shell,6)
        block((x,.468,.325),(w,.024,h),ink,.007,(-.21,0,0))
        for j in range(5):
            dz=(j-2)*h*.157
            block((x,.453+.21*dz,.325+dz),(w*.8,.005,.004),seam,.001)
    # Column and indicator stalks share the steering shaft direction.
    add_paints(CabRim='292c32', CabGrip='35363c', CabAnodized='515560',
               CabBevel='8e959a', CabLace='92513f')
    hide, grip, alloy, cut = 'CabRim','CabGrip','CabAnodized','CabBevel'
    hub=Vector((.345,.152,.714))
    wheel_matrix=Euler((radians(-20),0,0)).to_matrix()
    def wheel(p):
        return hub+wheel_matrix@Vector(p)

    def turn_part(rows,point,count,cap):
        # Each row names the material between the preceding and current ring.
        rings=[[point(length,radius,tau*j/count) for j in range(count)]
               for length,radius,_ in rows]
        for a,b,(_,_,color) in zip(rings,rings[1:],rows[1:]):
            strip(a,b,color,True)
        panel(rings[0],cap)
        panel(rings[-1][::-1],cap)

    def boss(rows,cap='Rubber',count=40):
        turn_part(rows,lambda y,r,a: wheel((r*cos(a),y,r*sin(a))),count,cap)

    # Fixed column shroud, concertina gaiter and the metal bearing collar.
    boss([(.013,.032,None),(.033,.032,'Trim'),(.033,.039,alloy),
          (.037,.041,cut),(.042,.041,alloy),(.044,.036,'Trim'),
          (.076,.036,ink),(.084,.054,'Trim'),(.088,.057,seam),
          (.096,.058,grip),(.099,.057,ink),(.102,.058,ink),
          (.165,.057,charcoal),(.186,.053,'Trim'),(.315,.052,'Trim')],count=28)
    for i in range(3):
        start=.045+i*.011
        boss([(start,.035,None),(start+.003,.042,'Trim'),(start+.006,.042,grip),
              (start+.010,.035,'Rubber')],count=24)
    for sign in (-1,1):
        line([wheel((sign*.039,.111,.003)),wheel((sign*.115,.082,.008)),
              wheel((sign*.149,.079,.022))],.0065,'Rubber',10)
        def stalk(x,r,a):
            return wheel((sign*x,.079+r*cos(a),.022+r*sin(a)))
        turn_part([(.137,.010,None),(.148,.015,'Trim'),(.155,.015,grip),
                   (.156,.013,ink),(.158,.014,ink),(.177,.014,grip),
                   (.179,.016,seam),(.182,.016,'Trim'),(.183,.015,ink),
                   (.184,.016,ink),(.207,.016,grip),(.211,.013,alloy)],stalk,16,hide)
        # Printed lamp beams on the right and a wiper arc on the left.
        def mark(points):
            line([wheel((sign*(.195+x*.001),.062,.024+z*.001))
                  for x,z in points],.0007,stitch,4)
        if sign>0:
            mark([(0,-5),(5,-4),(7,-2),(7,2),(5,4),(0,5),(0,-5)])
            for h in (-3,0,3):
                mark([(-7,h-2),(-2,h)])
        else:
            mark([(-8,2),(-4,4),(0,5),(4,4),(8,2)])
            mark([(-4,-1),(0,-4),(5,2)])
        for k in range(4):
            a=pi-(k-1)*.34
            line([stalk(x,.0143,a) for x in (.167,.174 if k==1 else .171)],.00056,stitch,4)
    # Roof mirror and visor leaves.
    line([(0,.146,1.254),(0,.1,1.196)],.012,charcoal,8)
    block((0,.141,1.261),(.066,.053,.03),shell,.009)
    line([(0,.13,1.25),(0,.121,1.232)],.017,dash,16)
    mirror_rotation=Euler((-.077,0,.1)).to_matrix()
    def rear_point(x,y,z):
        return Vector((.002,.081,1.186))+mirror_rotation@Vector((x,y,z))
    # One inset pane, a narrow rubber seal and the folded edge of the case.
    previous=None
    for depth,w,h,r,paint in [(.037,.202,.057,.010,None),(.032,.231,.071,.014,dash),
            (.012,.244,.075,.014,charcoal),(.001,.244,.075,.014,dash),
            (-.003,.24,.071,.012,pad),(-.004,.235,.066,.01,dash),
            (-.003,.231,.062,.009,shadow),(-.001,.229,.06,.008,'Rubber')]:
        row=[rear_point(*p) for p in frame(0,depth,0,w,h,r)]
        if previous is None: panel(row[::-1],dash)
        else: strip(previous,row,paint,True)
        previous=row
    panel(previous,'CabMirror')
    # Small anti-glare lever under the rear-view mirror.
    block(rear_point(.008,.012,-.038),(.041,.017,.007),charcoal,.003,(-.077,0,.1))
    block(rear_point(.008,.002,-.041),(.031,.015,.007),dash,.003,(.28,0,.1))
    for dx in (-.008,-.004,0,.004,.008):
        block(rear_point(.008+dx,-.005,-.043),(.0016,.003,.004),pad,.0005,(.28,0,.1))
    for sign in (-1,1):
        block((.343*sign,-.008,1.255),(.356,.169,.023),shell,.009)
        block((.343*sign,.068,1.25),(.315,.01,.016),seam,.004)
        for dx in (-.124,.124):
            block((.343*sign+dx,.043,1.278),(.022,.026,.036),charcoal,.003)
    finish()

    part('SteeringWheel',hub)
    # Cross-section of the leather, including a recessed seam on the driver side.
    # Keep the grip centres and 15/17 mm sections aligned with the hand rig.
    def rim(a,deg,offset=0):
        blend=min(1,max(0,(abs(sin(a))-.87)/.09))
        section=.015+.002*blend*blend*(3-2*blend)
        section+=offset-.0008*max(0,1-abs(deg+132)/6)
        radius=.163+section*cos(radians(deg))
        return wheel((radius*sin(a),section*sin(radians(deg)),radius*cos(a)))
    profile=[-180,-160,-142,-136,-132,-128,-122,-108,-90,-72,-54,-36,
             -18,0,18,36,54,72,90,108,126,144,162]
    # One flush centre band and two panel joints on each hand rest.
    angles=[radians(i) for i in range(-180,181,3) if abs(i)>3]
    for sign in (-1,1):
        angles.extend([sign*.038,sign*.051])
        for joint in (54,126):
            angles.extend([sign*radians(joint+delta) for delta in (-.6,.6)])
    angles.sort()
    rings=[[rim(a,t) for t in profile] for a in angles]
    for a,b,left,right in zip(angles,angles[1:],rings,rings[1:]):
        mid=abs((a+b)*.5)
        if mid<.051:
            color=accent if mid<.038 else stitch
        elif b-a<.012:
            color='Rubber'
        else:
            color=grip if radians(54)<mid<radians(126) else hide
        for j,t in enumerate(profile):
            panel([left[j-1],left[j],right[j],right[j-1]],
                  ink if -132<=t<=-128 else color)
    # Saddle stitches follow the surface, skipping the alignment stripe.
    for i in range(1,108):
        a=tau*i/108
        def thread(side):
            return [rim(a+side*.0045+(t+132)*.0014,t,.00054)
                    for t in (-142,-136,-132,-128,-122)]
        strip(thread(-1),thread(1),'CabLace')

    # Pressed three-spoke plate. Build each bore with a chamfer and full
    # depth walls so the dash shows through as the wheel turns.
    for a in (radians(94),radians(266),pi):
        def spoke(s,y,w):
            return wheel((s*sin(a)+w*cos(a),y,s*cos(a)-w*sin(a)))
        widths=[(.039,.026),(.055,.021),(.067,.0175),(.087,.015),
                (.108,.014),(.126,.015),(.139,.017),(.154,.023)]
        def plate(s,w,depth=0):
            return spoke(s,-.011+(s-.039)*.078+depth,w)
        holes=[(.074,.0095),(.103,.0075),(.128,.0058)]
        # A single ordered list for both outside edges and the intervening webs.
        spans=[]
        for x,r in holes:
            spans.append([(x-r*cos(i*pi/10),r*sin(i*pi/10)) for i in range(11)])
        stations=sorted([x for arc in spans for x,_ in arc]+
                        [x for x,_ in widths if not any(abs(x-c)<=r for c,r in holes)])
        for side in (-1,1):
            def edge(s,depth=0,extra=0):
                return plate(s,side*(interp(widths,s)+extra),depth)
            for depth in (0,.006):
                outer=[edge(s,depth) for s in stations]
                inner=[plate(s,side*w,depth) for s,w in sorted(
                    [p for arc in spans for p in arc]+
                    [(x,0) for x,_ in widths if not any(abs(x-c)<=r for c,r in holes)])]
                strip(inner,outer,alloy if depth==0 else 'Trim')
            top=[edge(x) for x in stations]
            bevel=[edge(x,.0015,.0015) for x in stations]
            back=[edge(x,.006,.0015) for x in stations]
            strip(top,bevel,cut)
            strip(bevel,back,'Trim')
            strip(back,[edge(x,.006) for x in stations],'Trim')
            for arc,(c,r) in zip(spans,holes):
                lip=[plate(x,side*w) for x,w in arc]
                scale=1-.0013/r
                def bore(y):
                    return [plate(c+(x-c)*scale,side*w*scale,y) for x,w in arc]
                strip(lip,bore(.0013),cut)
                strip(bore(.0013),bore(.006),ink)
                strip(bore(.006),[plate(x,side*w,.006) for x,w in arc],'Trim')
        # Shaped leather fillet where each spoke meets the rim.
        def wrap(x,r,t):
            return spoke(x,-.001+.55*r*cos(t),r*sin(t))
        turn_part([(.136,.017,None),(.138,.018,seam),(.140,.019,hide),
                   (.145,.023,grip),(.154,.027,grip)],wrap,20,hide)

    # Machined flange, padded horn and a narrow bright retaining ring.
    boss([(.029,.032,None),(.021,.037,'Trim'),(.012,.038,alloy),
          (.007,.051,'Trim'),(.004,.053,alloy),(-.012,.053,hide),
          (-.014,.051,cut),(-.014,.0355,alloy),(-.016,.034,ink),
          (-.019,.034,cut),(-.020,.0325,'Chrome'),(-.020,.031,alloy),
          (-.018,.030,ink)],count=56)
    boss([(-.017,.029,None),(-.022,.029,'Rubber'),(-.025,.028,hide),
          (-.027,.026,grip),(-.028,.023,hide)],cap=hide,count=44)
    for j in range(6):
        angle=tau*j/6
        def screw(y,r,t):
            return wheel((.043*cos(angle)+r*cos(t),y,.043*sin(angle)+r*sin(t)))
        turn_part([(-.0138,.005,None),(-.0146,.005,ink),(-.0146,.004,ink),
                   (-.0158,.004,alloy),(-.0167,.0034,'Chrome'),
                   (-.0167,.0021,cut),(-.0162,.0019,alloy)],screw,12,alloy)
        turn_part([(-.0161,.0019,None),(-.0165,.0019,ink)],screw,6,ink)

    # Compact italic GT enamel badge. Dimensions below are in millimetres.
    def enamel(points,paint):
        panel([wheel(((x+z*.22)*.001,-.02845,z*.001)) for x,z in points],paint)
    enamel([(-15,8),(-1,8),(-1,4),(-13,4),(-13,-3),(-6,-3),(-6,-.5),
            (-10,-.5),(-10,2),(-1,2),(-1,-6.5),(-15,-6.5),
            (-18,-3.5),(-18,5)],glyph)
    enamel([(1,8),(17,8),(17,4),(11,4),(11,-6.5),(6,-6.5),(6,4),(1,4)],glyph)
    enamel([(-17,-8.5),(12,-8.5),(7,-10.5),(-17,-10.5)],accent)
    finish()

build_cabin()

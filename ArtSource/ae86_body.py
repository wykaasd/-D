"""AE86 steel, glazing, opening doors and retractable lamps. Metres, +Y forward."""
add_paints(Satin='434449',Edge='777571',Steel='848b8c',Sill='353336',Fabric='564949',
           Stitch='9b8170',Vinyl='332e31',Belt='121518',Opal='dfedee',Silver='dadde0',
           Beading='545961',Carbon='202328',Headliner='9a9590',Reflector='cad3d3',SideMirror='98acbb')

def build_shell():
    def width(y):
        return interp([(-2.015,.777),(-1.96,.79),(-1.75,.802),(-1.40,.809),
                       (-1.17,.81),(-.92,.808),(-.618,.803),(0,.802),(.72,.803),
                       (1.12,.809),(1.36,.808),(1.63,.803),(1.84,.794),(2.015,.776)],y)

    def belt(y):
        return interp([(-2.015,.844),(-1.965,.864),(-1.79,.875),(-1.28,.867),
                       (-.62,.854),(.72,.833),(.86,.826),(1.21,.802),
                       (1.56,.768),(1.85,.736),(2.015,.713)],y)

    # Stamped sheet cross-section. Use the same section on both sides of door cuts.
    sections = [(.168,-.056,'Trim'),(.179,-.031,'Trim'),(.226,-.015,'Trim'),
                (.318,-.005,'Trim'),(.417,.002,'Trim'),(.428,.002,'Trim'),
                (.433,.006,'Rubber'),(.44,.009,'Rubber'),(.445,.009,'Rubber'),
                (.45,.007,'Beading'),(.47,.006,'Rubber'),(.476,.003,'Rubber'),
                (.502,.003,'Pearl'),(.508,.003,'Trim'),(.519,.004,'Trim'),
                (.575,.004,'Pearl'),(.642,.003,'Pearl'),(.678,.001,'Pearl'),
                (.696,-.002,'Pearl'),(.702,-.005,'Pearl')]

    def profile(s,y,low=.168):
        h=belt(y)
        # The nose drops below the side crease. Compress the top four rows
        # uniformly so adjacent stations retain matching topology.
        rows=[(z if z<=.575 else .575+(z-.575)*min(1,(h-.616)/.127),dx,c)
              for z,dx,c in sections]
        rows += [(h-.036,-.012,'Pearl'),(h-.014,-.016,'Pearl'),
                 (h-.005,-.021,'Pearl'),(h,-.029,'Pearl')]
        return [(s*(width(y)+dx),y,max(low,z)) for z,dx,_ in rows], [r[-1] for r in rows]

    def wheel_well(y):
        t=abs(abs(y)-1.2)
        if t<=.347:
            return .309+sqrt(max(0,.347**2-t*t))
        return max(.168,.309-3.08*(t-.347))

    def side_skin(s,samples,door=False):
        # Keep arch sections watertight where pressed contours intersect the lip.
        def at(y,z):
            points,_=profile(s,y)
            return (interp([(p[2],p[0]) for p in points],z),y,z)
        for a,b in zip(samples,samples[1:]):
            ca,shades = profile(s,a)
            cb,_=profile(s,b)
            loA=.212 if door else wheel_well(a)
            loB=.212 if door else wheel_well(b)
            for i in range(1,len(ca)):
                if ca[i][2]<=loA and cb[i][2]<=loB: continue
                poly=[ca[i-1],cb[i-1],cb[i],ca[i]]
                clipped=[]
                for j,p in enumerate(poly):
                    q=poly[j-1]
                    hp=p[2]-(loA if p[1]==a else loB)
                    hq=q[2]-(loA if q[1]==a else loB)
                    if (hp>=0)!=(hq>=0):
                        clipped.append(Vector(q).lerp(Vector(p),hq/(hq-hp)))
                    if hp>=0: clipped.append(p)
                if len(clipped)>2: panel(clipped,shades[i])
            if door or max(loA,loB)<=.168: continue
            def arch_section(y,z):
                dy=y-(1.2 if y>0 else -1.2)
                radial=dy/.347
                v=max(0,(z-.309)/.347)
                x=abs(at(y,z)[0])
                return [(s*(x+d),y+radial*r,z+v*r) for r,d in
                        [(0,-.251),(0,.006),(.004,.011),(.012,.012),(.021,.009),(.031,-.001)]]
            left,right=arch_section(a,loA),arch_section(b,loB)
            for k in range(5):
                color='Rubber' if k<2 else ('Trim' if max(loA,loB)<.47 else 'Pearl')
                strip(left[k:k+2],right[k:k+2],color)

    def box_rail(s,y,z,depth,height,x,thick,color,r=.003):
        block((s*x,y,z),(depth,thick,height),color,r,(0,0,pi/2))

    # Greenhouse corners, as seen in elevation. The roof is slightly crowned.
    def glass_x(z):
        return interp([(.8,.789),(.84,.779),(.91,.761),(1.14,.683),
                       (1.24,.638),(1.282,.617),(1.31,.600),(1.326,.573)],z)

    def side_point(s,y,z,d=0):
        return (s*(glass_x(z)+d),y,z)

    def side_ribbon(s,outline,inner,d1,d2,color):
        strip([side_point(s,y,z,d1) for y,z in outline],
              [side_point(s,y,z,d2) for y,z in inner],color,True)

    def pane(s,outer,inner):
        side_ribbon(s,outer,inner,.001,.001,'Trim')
        side_ribbon(s,inner,inner,.001,-.009,'Rubber')
        panel([side_point(s,y,z,-.009) for y,z in inner],'Tint')
        line([side_point(s,y,z,.002) for y,z in outer+[outer[0]]],.004,'Beading')

    part('Shell')
    for s in (-1,1):
        for axle in (-1.2,1.2):
            stations=[axle+.347*cos(pi*i/44) for i in range(45)]
            stations+=[axle+dx for dx in (-.395,-.372,.372,.395)]
            stations+=([-2.015,-1.965,-1.93,-1.79,-1.69,-.754,-.624] if axle<0 else
                       [.721,.765,.855,1.605,1.71,1.84,1.94,2.015])
            side_skin(s,sorted(set(stations)))
            # Inner arch and splash guard. No flat deck through the seats.
            for i in range(28):
                a,b=[pi*k/28 for k in (i,i+1)]
                panel([(s*.54,axle+r*cos(t),.303+r*sin(t)) for t,r in
                       ((a,0),(a,.36),(b,.36))],'Inset')
            box_rail(s,axle-.394,.228,.022,.195,.709,.17,'Rubber')
        # Sill, door reveals, B pillar and rear side trim.
        box_rail(s,.046,.188,1.348,.067,.731,.115,'Trim')
        box_rail(s,.048,.211,1.33,.036,.708,.081,'Satin')
        box_rail(s,.048,.231,1.245,.016,.704,.043,'Lip')
        for y,sg in [(-.625,-1),(.722,1)]:
            box_rail(s,y+sg*.037,.352,.074,.337,.731,.104,'Trim')
            box_rail(s,y+sg*.037,.683,.074,.328,.731,.104,'Pearl')
            box_rail(s,y+sg*.008,.515,.018,.642,.752,.073,'Rubber')
            for z in (.343,.684):
                box_rail(s,y,z,.018,.061,.716,.039,'Steel')
        box_rail(s,-1.18,.732,1.109,.197,.692,.128,'Vinyl')
        box_rail(s,-1.033,.817,.684,.065,.705,.101,'Fabric')
        box_rail(s,1.686,.582,.111,.053,width(1.686)+.006,.012,'Trim')
        box_rail(s,1.686,.582,.097,.039,width(1.686)+.014,.008,'Turn')
        # Thin painted surround and recessed fixed quarter glass.
        outer=[(-1.965,.864),(-.929,1.292),(-.843,1.31),(-.621,1.306),(-.621,.854)]
        trim=[(-1.768,.88),(-.865,1.253),(-.805,1.27),(-.637,1.267),(-.637,.871)]
        clear=[(-1.652,.895),(-.845,1.235),(-.796,1.245),(-.691,1.245),(-.691,.89)]
        side_ribbon(s,outer,trim,-.008,.001,'Pearl')
        pane(s,trim,clear)
        side_ribbon(s,[(-.688,.868),(-.688,1.27),(-.622,1.278),(-.622,.86)],
                       [(-.688,.868),(-.688,1.27),(-.622,1.278),(-.622,.86)],-.01,-.054,'Belt')
        for y in (-.622,-.662):
            line([side_point(s,y,.835,-.039),side_point(s,y,1.284,-.039)],.017,'Carbon')
        for j in range(4):
            y=-.905-.047*j
            line([side_point(s,y,1.26-.019*j,.003),side_point(s,y-.045,1.221-.019*j,.003)],.005,'Trim')
        # Hatchback rear quarter and front screen surround.
        for y0,y1 in [(-1.965,-.624),(.721,.85)]:
            steps=[y0+(y1-y0)*i/10 for i in range(11)]
            strip([(s*(width(y)-.029),y,belt(y)) for y in steps],
                  [side_point(s,y,belt(y)+.012,-.007) for y in steps],'Pearl')
        for y0,y1 in [(-1.965,-.622),(.72,.848)]:
            line([(s*(width(y)-.025),y,belt(y)+.009) for y in (y0,(y0+y1)/2,y1)],.009,'Trim',8)
        panel([side_point(s,y,z,-.006) for y,z in
               [(.079,1.308),(.146,1.306),(.852,.831),(.717,.832)]],'Pearl')
        line([side_point(s,y,z,-.02) for y,z in [(.09,1.282),(.715,.854)]],.024,'Carbon')
        # Front and rear lower volumes with open footwells.
        box_rail(s,-1.863,.696,.281,.267,.704,.147,'Pearl')
        box_rail(s,.8,.68,.166,.265,.713,.098,'Pearl')
        # The fixed lower A-pillar trim wraps the painted door jamb and
        # overlaps the dashboard ends when seen from the driver's seat.
        box_rail(s,.746,.822,.089,.058,.707,.106,'Carbon',.01)
        box_rail(s,.727,.846,.065,.014,.712,.09,'Trim',.005)
        if s<0:
            # Recessed filler door follows the rear arch.
            outline=[(-1.66,.552),(-1.656,.559),(-1.64,.562),(-1.508,.562),
                     (-1.5,.552),(-1.5,.45),(-1.512,.444),(-1.65,.444),(-1.66,.454)]
            line([(s*(width(y)+.008),y,z+.109) for y,z in outline+[outline[0]]],.0021,'Seam')
    block((0,0,.157),(1.163,3.84,.08),'Inset')
    block((0,1.361,.407),(1.093,1.183,.488),'Inset')
    block((0,.816,.472),(1.366,.083,.558),'Trim')
    block((0,-1.821,.478),(1.363,.363,.576),'Trim')
    block((0,-1.782,.802),(1.385,.41,.081),'Vinyl')
    block((0,-1.987,.828),(1.509,.072,.041),'Pearl')
    finish()

    for s,name in [(-1,'DoorL'),(1,'DoorR')]:
        part(name,(s*.791,.713,.56))
        side_skin(s,[-.617,-.57,-.41,-.17,0,.2,.44,.61,.715],True)
        # Fold the door skin into the shell and finish the inside in two-tone cloth.
        for y in (-.617,.715):
            path,_=profile(s,y)
            path=[p for p in path if p[2]>=.21]
            inner=[(s*.707,y,p[2]) for p in path]
            strip(path,inner,'Carbon')
            line([(p[0]+s*.001,y,p[2]) for p in path],.0035,'Seam')
        strip([(s*.704,y,belt(y)) for y in (-.617,.715)],
              [(s*.781,y,belt(y)) for y in (-.617,.715)],'Belt')
        strip([(s*.708,y,.212) for y in (-.617,.715)],[(s*.795,y,.212) for y in (-.617,.715)],'Trim')
        box_rail(s,.05,.522,1.328,.607,.736,.067,'Vinyl',.021)
        box_rail(s,.05,.603,1.275,.292,.696,.028,'Fabric',.022)
        box_rail(s,.05,.797,1.323,.081,.707,.045,'Carbon',.018)
        # Padded window ledge, inner scraper and welt along the cloth insert.
        box_rail(s,.045,.807,1.302,.051,.687,.039,'Vinyl',.018)
        box_rail(s,.045,.83,1.288,.009,.688,.033,'Satin',.004)
        box_rail(s,.045,.839,1.301,.012,.738,.027,'Belt',.005)
        box_rail(s,.045,.759,1.291,.019,.683,.016,'Inset',.005)
        box_rail(s,.045,.752,1.287,.006,.676,.009,'Beading',.002)
        for z in (.48,.487,.715,.722):
            box_rail(s,.04,z,1.227,.002,.681,.004,'Stitch')
        box_rail(s,-.042,.513,.71,.073,.651,.099,'Vinyl',.023)
        box_rail(s,-.041,.554,.669,.015,.654,.087,'Satin')
        # Leave enough room under the pull for the driver's curled fingers.
        # The 28 mm bar and its two feet move with the actual door hinge.
        for y in (.158,.326):
            box_rail(s,y,.56,.041,.051,.644,.092,'Carbon',.008)
            box_rail(s,y,.581,.031,.069,.614,.034,'Vinyl',.008)
            box_rail(s,y,.584,.017,.007,.596,.003,'Satin',.002)
        line([(s*.614,.149,.603),(s*.614,.335,.603)],.014,'Trim',14)
        line([(s*.603,.177,.61),(s*.603,.307,.61)],.0017,'Satin',6)
        # Satin release lever in a scalloped recess with a lock slide.
        box_rail(s,.307,.661,.192,.078,.676,.023,'Satin',.013)
        box_rail(s,.307,.661,.186,.071,.674,.024,'Rubber',.011)
        box_rail(s,.294,.66,.141,.053,.666,.013,'Inset',.009)
        box_rail(s,.34,.665,.026,.035,.655,.026,'Trim',.008)
        box_rail(s,.296,.668,.113,.019,.653,.017,'Steel',.008)
        box_rail(s,.296,.675,.106,.004,.644,.003,'Chrome',.002)
        box_rail(s,.382,.665,.022,.041,.661,.017,'Vinyl',.004)
        box_rail(s,.382,.675,.014,.005,.652,.002,'Brake',.002)
        box_rail(s,-.091,.332,.721,.092,.666,.063,'Carbon')
        box_rail(s,-.091,.376,.702,.016,.657,.045,'Inset')
        for rad,x,c in [(.088,.675,'Rubber'),(.074,.668,'Satin'),(.065,.665,'Trim')]:
            line([(s*x,.493,.371),(s*(x-.006),.493,.371)],rad,c,24)
        for j in range(-5,6):
            half=sqrt(.061**2-(.011*j)**2)
            line([(s*.657,.493-half,.371+.011*j),(s*.657,.493+half,.371+.011*j)],.002,'Lip',4)
        box_rail(s,-.437,.74,.183,.048,.808,.013,'Inset',.011)
        # A hook behind the bar needs actual clearance from the sheet metal.
        for y in (-.506,-.368):
            box_rail(s,y,.747,.022,.024,.834,.047,'Trim',.006)
        box_rail(s,-.437,.748,.159,.021,.852,.019,'Trim',.006)
        box_rail(s,-.437,.754,.14,.005,.862,.002,'Lip',.002)
        line([(s*.808,-.551,.713),(s*.816,-.551,.713)],.011,'Chrome',10)
        line([(s*.815,-.551,.714),(s*.82,-.551,.714)],.006,'Trim')
        outline=[(-.616,.85),(-.616,1.286),(.063,1.287),(.117,1.267),(.715,.871),(.715,.833)]
        clear=[(-.573,.878),(-.573,1.244),(.054,1.244),(.095,1.227),(.648,.87),(.648,.858)]
        pane(s,outline,clear)
        line([side_point(s,y,z,-.009) for y,z in outline+[outline[0]]],.012,'Belt',8)
        line([(s*(width(y)-.019),y,belt(y)+.007) for y in (-.616,0,.716)],.009,'Trim',8)
        panel([side_point(s,y,z,.006) for y,z in [(.49,.851),(.695,.85),(.51,.977)]],'Trim')
        line([(s*.769,.562,.888),(s*.859,.55,.921)],.027,'Trim',10)
        # Taper the mirror housing toward the front.
        def mirror(y,ox,scale):
            corners=[Vector((x,z)) for x,z in [(-.095,-.022),(-.08,-.049),(.048,-.053),
                        (.086,-.035),(.094,.028),(.069,.056),(-.067,.065),(-.092,.043)]]
            contour=[]
            for j,b in enumerate(corners):
                a=b.lerp(corners[j-1],.34)
                c=b.lerp(corners[(j+1)%8],.34)
                for t in (0,.33,.67,1):
                    x,z=a.lerp(b,t).lerp(b.lerp(c,t),t)
                    contour.append((s*(ox+scale*x),y,.928+scale*z))
            return contour
        strip(mirror(.495,.884,.99),mirror(.507,.884,1.035),'Trim',True)
        strip(mirror(.507,.884,1.035),mirror(.549,.883,1.02),'Carbon',True)
        strip(mirror(.549,.883,1.02),mirror(.588,.88,.925),'Trim',True)
        strip(mirror(.588,.88,.925),mirror(.623,.875,.685),'Carbon',True)
        panel(mirror(.623,.875,.685),'Trim')
        strip(mirror(.495,.884,.99),mirror(.492,.884,.945),'Beading',True)
        strip(mirror(.492,.884,.945),mirror(.493,.884,.895),'Trim',True)
        strip(mirror(.493,.884,.895),mirror(.499,.884,.86),'Rubber',True)
        panel(mirror(.499,.884,.86),'SideMirror')
        finish()

    part('RoofAndScreens')
    # Match the glazing rings exactly at both ends of the roof to avoid
    # hairline daylight through the upper seals at grazing camera angles.
    u=[-1,-.958,-.944]+[i*.116 for i in range(-8,9)]+[.944,.958,1]
    def roof(x,t):
        return (x*.603,-.885+1.027*t,1.309+.017*(1-x*x)+.012*sin(t*pi))
    for j in range(10):
        strip(*[[roof(x,t) for x in u] for t in (j/10,(j+1)/10)],'Pearl')
    for s in (-1,1):
        strip([roof(s,t/10) for t in range(11)],
              [side_point(s,-.885+1.027*t/10,1.282,-.004) for t in range(11)],'Pearl')
        line([side_point(s,-.887+1.03*t/10,1.294,.003) for t in range(11)],.007,'Shade')
        line([side_point(s,-.885+1.025*t/10,1.283,.001) for t in range(11)],.007,'Beading')
    block((0,-.363,1.293),(1.19,1.012,.021),'Headliner')
    for front in (True,False):
        # Laminated glass bows outward across the centre. Frames stay opaque.
        y0,y1,z0 = (.852,.142,.83) if front else (-1.965,-.885,.865)
        def screen(x,t,d=0):
            width=(.748 if front else .75)*(1-t)+.603*t
            arc=(1-x*x)
            return (x*width,y0+(y1-y0)*t+(1 if front else -1)*(.02*arc*sin(pi*t)+.52*d),
                    z0*(1-t)+1.309*t+arc*(.017+.016*sin(pi*t))+d)
        v=[0,.047,.067,.135,.25,.4,.5,.6,.75,.895,.935,.956,1]
        for i,(a,b) in enumerate(zip(u,u[1:])):
            for j,(c,d) in enumerate(zip(v,v[1:])):
                edge=min(i,j,len(u)-2-i,len(v)-2-j)
                mat='Pearl' if edge==0 else 'Rubber' if edge==1 else 'Glass' if front else 'Hatch'
                panel([screen(x,t) for x,t in [(a,c),(b,c),(b,d),(a,d)]],mat)
        for s in (-1,1):
            strip([screen(s,t) for t in v],
                  [side_point(s,y0+(y1-y0)*t,z0*(1-t)+1.309*t,-.005) for t in v],'Pearl')
            line([screen(s*.957,t,.001) for t in v],.008,'Carbon')
        for t in (.047,.956):
            line([screen(x,t,.003) for x in u],.006,'Trim')
        if front:
            # The dark cowl seal closes the gap between the dash and the glass.
            strip([(x*.737,.788,.812) for x in u],[screen(x,.048,-.003) for x in u],'Carbon')
            strip([(x*.737,.788,.812) for x in u],[(x*.737,.788,.775) for x in u],'Vinyl')
        for x0 in ((-.26,.58) if front else (.457,)):
            bend=-.225 if front else -.316
            line([screen(x0,.058,.017),screen(x0+.32*bend,.097,.021),
                  screen(x0+bend,.149,.023),screen(x0+1.4*bend,.151,.024)],.005,'Trim',8)
            line([screen(x0+bend*j/8,.128+.009*sin(pi*j/21),.011) for j in range(22)],.0036,'Carbon')
            line([screen(x0+bend*j/8,.134+.009*sin(pi*j/21),.015) for j in range(22)],.0026,'Beading')
            for start in (.08,1.409):
                line([screen(x0+bend*(start+.205*j),.128+.025*sin(pi*j/6),.02)
                      for j in range(7)],.0026,'Trim')
            line([screen(x0+bend*.695,.155,.021),screen(x0+bend*1.36,.171,.025),
                  screen(x0+bend*2.023,.155,.021)],.003,'Carbon')
            line([screen(x0+bend*1.36,.145,.021),screen(x0+bend*1.36,.17,.024)],.008,'Trim',10)
            line([screen(x0,.058,.009),screen(x0,.058,.027)],.017,'Rubber',12)
    finish()

    part('Bonnet')
    def hood(s,x,y):
        return (s*x,y,belt(y)+.027*(1-(x/.78)**2)+.005*max(0,1-abs(x-.405)/.058))
    for s in (-1,1):
        depths=[.845,.876,.94,1.017,1.12,1.21,1.32,1.45,1.536,1.556,1.63,1.72,1.84,1.93,1.975,2.015]
        for a,b in zip(depths,depths[1:]):
            for k in range(3):
                if k==1 and a>=1.556 and b<=1.975: continue
                def section(y):
                    xs=([0,.117,.241,.33,.376,.4,.416],[.416,.447,.516,.648,.748],
                        [.748,width(y)-.029])[k]
                    return [hood(s,x,y) for x in xs]
                strip(section(a),section(b),'Pearl')
        for x in (.416,.748):
            line([hood(s,x,y) for y in depths if 1.556<=y<=1.975],.004,'Seam')
        for y in (1.556,1.975):
            line([hood(s,x,y) for x in (.416,.447,.516,.648,.748)],.005,'Trim')
        line([hood(s,width(y)-.044,y) for y in depths],.0029,'Seam')
        line([hood(s,x,.88) for x in (.008,.117,.241,.376,.416,.56,.73)],.003,'Trim')
        for j in range(20):
            x=.09+j*.029
            line([hood(s,x,.863),hood(s,x,.899)],.0039,'Rubber',5)
        line([hood(s,.379,.947),hood(s,.379,.956)],.008,'Trim')
        # Light wells under the hood, sealed to the front grille.
        block((s*.583,1.76,.523),(.356,.437,.031),'Inset')
        for x in (.414,.751):
            strip([hood(s,x,y) for y in (1.556,1.975)],[(s*x,y,.518) for y in (1.556,1.975)],'Trim')
        block((s*.584,1.983,.62),(.332,.014,.183),'Trim')
    finish()

    for s,name in ((-1,'PopUpL'),(1,'PopUpR')):
        part(name,hood(s,.582,1.561))
        for a,b in [(1.561,1.68),(1.68,1.84),(1.84,1.967)]:
            strip(*[[hood(s,x,y) for x in (.423,.454,.558,.673,.741)] for y in (a,b)],'Pearl')
        for x in (.423,.741):
            strip([hood(s,x,y) for y in (1.561,1.967)],[(s*x,1.561,.748),(s*x,1.967,.704)],'Shade')
            panel([(s*x,y,z) for y,z in [(1.565,.75),(1.925,.708),(1.916,.549),(1.781,.553),(1.566,.704)]],'Trim')
        strip([hood(s,x,1.967) for x in (.423,.454,.558,.673,.741)],
              [(s*x,1.967,.701) for x in (.423,.454,.558,.673,.741)],'Pearl')
        # In the open pose the glass is upright, not parallel with the raised lid.
        for dy,z,w,d,h,mat in [(1.885,.627,.312,.1,.164,'Rubber'),(1.91,.627,.279,.057,.146,'Chrome'),
                               (1.923,.627,.268,.046,.138,'Trim'),(1.935,.627,.252,.031,.125,'Lens')]:
            block((s*.582,dy,z),(w,d,h),mat,.013,(-radians(28),0,0))
        for i in range(-9,10):
            block((s*.582+i*.0124,1.95,.619),(.002,.004,.107),'Reflector',.0007,(-radians(28),0,0))
        for i in (-1,1):
            block((s*.582,1.95+i*.012,.619+i*.023),(.227,.004,.002),'Opal',.0006,(-radians(28),0,0))
        finish()

build_shell()

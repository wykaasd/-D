"""Eight-spoke road wheels. Run from ae86.py, in the car's metre coordinates."""


def build_road_wheels():
    add_paints(RimCast='454852', RimCut='989c9e', RimRotor='73767c',
               RimCaliper='973a2a', RimTread='252629', RimMark='4c4d4b')
    for key in ('RimCast', 'RimCut', 'RimRotor'):
        shader = paints[key].node_tree.nodes.get('Principled BSDF')
        if shader:
            shader.inputs['Metallic'].default_value = .48
            shader.inputs['Roughness'].default_value = .34 if key == 'RimCut' else .5

    # A single editable mesh for each rolling assembly. Positive offset is
    # outboard on both sides. Calipers share the wheel pivots but stay upright.
    def wheel(side, axle):
        centre = (side*.697, axle, .303)
        corner = ('Front' if axle > 0 else 'Rear') + ('L' if side < 0 else 'R')
        part('Rim'+corner, centre)

        def polar(offset, radius, angle, tangent=0):
            return (centre[0]+side*offset, axle+radius*cos(angle)-tangent*sin(angle),
                    .303+radius*sin(angle)+tangent*cos(angle))

        def lathe(profile, samples=64):
            previous = None
            for offset, radius, paint in profile:
                current = [polar(offset, radius, i*2*pi/samples) for i in range(samples)]
                if previous:
                    strip(previous, current, paint, True)
                previous = current

        # Build the slots into the carcass. Four phase samples per pitch create
        # the two bevels, the bottom of each sipe and a crown between cuts.
        # Each longitudinal channel has a recessed floor and sloping shoulders.
        profile = [
            (-.092,.191),(-.097,.222),(-.098,.263),(-.093,.283),
            (-.086,.293),(-.077,.299),(-.056,.302),(-.053,.296),
            (-.048,.296),(-.046,.302),(-.022,.303),(-.020,.297),
            (-.016,.297),(-.014,.303),(.014,.303),(.016,.297),(.020,.297),
            (.022,.303),(.046,.302),(.048,.296),(.053,.296),(.056,.302),
            (.077,.299),(.086,.293),(.093,.283),(.098,.264),(.099,.248),
            (.098,.224),(.095,.206),(.095,.193),(-.092,.191)]
        pitch = 2*pi/32
        tracks = []
        for x, r in profile:
            row = []
            channel = .015 < abs(x) < .021 or .047 < abs(x) < .055
            cut = .0043 if .021 < abs(x) <= .086 and not channel else 0
            for i in range(32):
                # Blend the directional chevron into a regular sidewall grid.
                fade = min(1, max(0, (.095-abs(x))/.01))
                sweep = (abs(x)*1.55-.038)*fade
                for j,(phase,depth) in enumerate(((0,0),(.059,cut),(.127,0),(.59,0))):
                    a = (i+phase*fade+.25*j*(1-fade))*pitch+sweep
                    row.append(polar(x,r-depth,a))
            tracks.append(row)
        for k, (first, second) in enumerate(zip(tracks,tracks[1:])):
            for n in range(len(first)):
                m = (n+1)%len(first)
                if k in (7,11,15,19):
                    paint = 'Inset'
                elif k in (4,5,9,17,21,22) and n%4 < 2:
                    paint = 'Rubber' if n%4 else 'Inset'
                else:
                    paint = 'RimTread' if 3 <= k <= 23 else 'Rubber'
                panel((first[n],first[m],second[m],second[n]),paint)

        # Turned bead lines and fine shoulder lettering. The lettering is baked
        # into the wheel, with no font objects or additional scene transforms.
        for x,r in ((.0986,.224),(.0989,.263)):
            lathe([(x-.0012,r-.0013,None),(x+.001,r,'RimTread'),
                   (x-.0012,r+.0013,'RimTread')],80)

        def emboss(text, upper, size):
            curve = bpy.data.curves.new('Sidewall type', 'FONT')
            curve.body, curve.size = text, size
            curve.align_x, curve.align_y = 'CENTER','CENTER'
            curve.space_character = 1.15
            curve.resolution_u = 1
            curve.extrude = .0011
            letters = bpy.data.objects.new('Sidewall type',curve)
            scene.collection.objects.link(letters)
            bpy.context.view_layer.update()
            evaluated = letters.evaluated_get(bpy.context.evaluated_depsgraph_get())
            data = evaluated.to_mesh()
            sign = 1 if upper else -1
            points = [polar(.0994+p.co.z, .244+sign*p.co.y,
                            sign*(pi/2-side*p.co.x/.244)) for p in data.vertices]
            for face in data.polygons:
                panel([points[i] for i in face.vertices], 'RimMark' if face.normal.z>.5 else 'RimTread')
            evaluated.to_mesh_clear()
            bpy.data.objects.remove(letters,do_unlink=True)
            bpy.data.curves.remove(curve)

        emboss('S A N R O K U',True,.023)
        emboss('195/55 R15',False,.018)
        for i in range(12):
            a = i*pi/6
            if abs(cos(a)) > .52:
                for da in (-.047,0,.047):
                    panel([polar(.1001,r,a+da+shift) for r,shift in
                           ((.237,-.018),(.237,-.009),(.251,.023),(.251,.014))],'RimTread')

        # Rolled rim lip, the stepped deep dish and inner barrel.
        lathe([(-.094,.196,None),(.091,.196,'Rubber'),(.097,.198,'RimCast'),
               (.100,.196,'RimCut'),(.101,.191,'Chrome'),(.098,.187,'RimCut'),
               (.082,.181,'RimRotor'),(.071,.178,'RimCut'),(.068,.176,'Chrome'),
               (.068,.169,'RimCast'),(.063,.165,'RimCast'),(-.090,.165,'Trim'),
               (-.094,.173,'RimCast'),(-.094,.196,'Rubber')])
        # Rotor and hat, with concentric swept bands visible through the spokes.
        rotor = .127 if axle > 0 else .116
        lathe([(-.001,.032,None),(-.001,rotor-.003,'RimCast'),(.001,rotor,'RimCast'),
               (.014,rotor,'RimRotor'),(.016,rotor-.002,'RimCut'),(.016,rotor-.009,'RimRotor'),
               (.016,rotor-.011,'RimCut'),(.016,.084,'RimRotor'),(.016,.082,'RimCut'),
               (.016,.074,'RimRotor'),(.018,.072,'RimCast'),(.036,.070,'Trim'),
               (.036,.032,'RimCast'),(-.001,.032,'RimCast')],48)
        # Scalloped, slightly convex spokes, with a polished outer edge that
        # goes narrow near the middle and flares out at the root and rim.
        for index in range(8):
            angle = index*pi/4
            last = None
            for r,w,x,thickness in ((.043,.022,.075,.023),(.062,.025,.084,.029),
                                    (.080,.021,.088,.032),(.119,.017,.086,.031),
                                    (.151,.018,.075,.025),(.17,.022,.067,.025)):
                ring = [polar(x-thickness*depth,r,angle,w*width) for depth,width in
                        ((1,-.76),(.81,-1),(.23,-1),(.08,-.82),(0,-.41),(0,.41),
                         (.08,.82),(.23,1),(.81,1),(1,.76))]
                if last:
                    for j in range(len(ring)):
                        nxt=(j+1)%len(ring)
                        tone = 'RimCut' if j==2 else 'Trim' if j in (0,1,7,8,9) else 'RimCast'
                        panel((last[j],last[nxt],ring[nxt],ring[j]),tone)
                else:
                    panel(ring,'RimCast')
                last = ring
            panel(last,'RimCast')
        lathe([(.032,.001,None),(.032,.061,'Trim'),(.057,.068,'RimCast'),
               (.075,.061,'RimCast'),(.08,.055,'RimRotor'),(.08,.031,'RimCast'),
               (.083,.028,'RimCut'),(.087,.027,'Trim'),(.088,.022,'Chrome'),
               (.089,.020,'RimCast'),(.089,.001,'Trim'),(.032,.001,'Trim')],32)
        # Raised cap with a burnt vermilion twin-slash emblem.
        for y in (-.005,.005):
            panel([polar(.090,r,0,t) for r,t in
                   ((y-.007,-.009),(y-.001,-.009),(y+.007,.009),(y+.001,.009))],'RimCaliper')
        for j in range(4):
            a = pi/8+j*pi/2
            for x1,x2,r,paint,n in ((.077,.082,.012,'Inset',12),
                                    (.081,.084,.0098,'RimRotor',10),
                                    (.084,.094,.0081,'Chrome',6),(.094,.095,.004,'RimCast',8)):
                line([polar(x,.046,a) for x in (x1,x2)],r,paint,n)
        valve_angle=pi*1.375
        line([polar(.076,.182,valve_angle),polar(.097,.171,valve_angle)],.004,'Rubber',8)
        line([polar(.097,.171,valve_angle),polar(.101,.169,valve_angle)],.0045,'RimCut',8)
        finish()

        # Radial brake housing wraps around the rotor and does not roll.
        part('Caliper'+corner,centre)
        angle = pi*.94 if axle > 0 else pi*.06
        def housing(x1,x2,low,high,span,paint):
            sections = []
            for i in range(7):
                a = angle + span*(i-3)/3
                bevel = .005 if i in (0,6) else 0
                row = [polar(x,r,a) for x,r in
                       ((x1+bevel,low+bevel),(x2-bevel,low+bevel),
                        (x2-bevel,high-bevel),(x1+bevel,high-bevel))]
                if sections:
                    strip(sections[-1],row,paint,True)
                sections.append(row)
            panel(sections[0],paint)
            panel(sections[-1],paint)
        housing(-.017,.031,rotor+.001,rotor+.018,.415,'RimCast')
        housing(.018,.04,rotor-.031,rotor+.012,.427,'RimCaliper')
        housing(.039,.047,rotor-.022,rotor+.005,.262,'RimCaliper')
        for da in (-.327,.327):
            line([polar(x,rotor-.009,angle+da) for x in (.038,.043)],.005,'RimCut',6)
        finish()

    for side in (-1,1):
        for axle in (-1.2,1.2):
            wheel(side,axle)


build_road_wheels()

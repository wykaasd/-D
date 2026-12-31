"""Straight-cut jeans and stitched court shoes. Executed by driver.py in model space."""

from math import pi, radians, sin, cos, exp, copysign, floor
from mathutils import Vector


def lerp(a, b, t):
    return (1-t)*a+t*b


def clamp(t):
    return min(1., max(0., t))


def line_samples(a, b, n):
    return [lerp(a, b, i/n) for i in range(n+1)]


def panel(name, rows, shade, reverse=False):
    width = len(rows[0])
    faces = []
    for j in range(len(rows)-1):
        for i in range(width-1):
            p = j*width+i
            face = (p, p+1, p+width+1, p+width)
            faces.append(face[::-1] if reverse else face)
    return mesh(name, [p for row in rows for p in row], faces, shade)


def softbox(v, exponent=.92):
    return copysign(abs(v)**exponent, v)


def jeans():
    # Leg cross-sections, in millimeters. The last two values give the direction
    # and slope of compression wrinkles rather than perfect horizontal rings.
    # z     x     y   rx  ry    dz/dx dz/dy
    levels = [
        ( 96,136, -4, 63, 70,    0,-13),
        ( 99,136, -4, 65, 72,    0,-13),
        (110,136, -4, 65, 73,   -2,-13),
        (121,137, -3, 66, 71,   -7,-12),
        (136,134,  0, 62, 68,  -12,-12),
        (145,133,  0, 66, 73,  -13,-12),
        (158,131, -2, 74, 78,  -14,-11),
        (176,133, -1, 69, 74,   -8, -7),
        (195,137,  3, 61, 70,    4, -1),
        (205,137,  4, 69, 72,    9,  0),
        (221,137,  4, 74, 75,   15,  2),
        (245,135,  2, 67, 72,   22,  3),
        (270,133,  2, 65, 68,   24,  1),
        (304,131,  4, 68, 71,   20, -7),
        (351,127,  4, 70, 75,   -6,-10),
        (387,124, -4, 67, 72,  -29, -9),
        (410,123,-10, 65, 69,  -36,-10),
        (427,121,-13, 69, 74,  -33, -8),
        (445,117,-14, 71, 78,  -23, -6),
        (462,115,-16, 66, 74,  -12, -3),
        (476,115,-17, 67, 72,   -2, -1),
        (494,115,-14, 71, 78,   11,  2),
        (515,113,-11, 71, 81,   24,  6),
        (535,112, -9, 68, 78,   26,  7),
        (562,110, -5, 70, 79,   16,  4),
        (598,108, -4, 74, 83,   -6, -5),
        (645,102, -2, 78, 90,  -20, -4),
        (685, 98,  0, 80, 95,  -16,  2),
        (724, 93,  1, 83, 99,    3,  5),
        (747, 91,  3, 84,102,   10,  1),
        (766, 90,  5, 85,103,   10, -1),
        (779, 89,  6, 86,104,    6,  0),
        (794, 87,  7, 87,106,    0,  0),
    ]
    # One mesh, shared gusset and front/back rise. The inner eight spans of
    # each trouser leg run into the opposite leg at the bottom of the seat.
    verts, faces, materials, shared = [], [], [], {}
    def add(p):
        v = tuple(round(c*.001, 7) for c in p)
        if v not in shared:
            shared[v] = len(verts)
            verts.append(v)
        return shared[v]
    for s in (1,-1):
        label = 'D_L_' if s > 0 else 'D_R_'
        def seat(k, z, w, d, pinch):
            if 24 < k < 32:
                return (0, 7+(1-(k-24)/4)*d*1.02*(1-pinch),
                        z-6*sin(pi*(k-24)/8))
            a = pi*k/24
            x = 0 if k in (0,24) else w*softbox(sin(a), .965)
            y = 7 - d*softbox(cos(a), .90)*(1-pinch*exp(-(x/37)**2))*(1.02-.035*sin(2*a))
            # A softly split seat and a small taper into the side seam.
            y += d*.055*exp(-((x-66)/54)**2)*max(0,-cos(a))**3
            return (x, y, z)
        sections = []
        for j,(z,x,y,w,d,dx,dy) in enumerate(levels):
            ring = []
            stack = clamp((292-z)/130)
            stagger = -s*11*clamp((757-z)/470)
            for k in range(32):
                a = (k-4)*pi/16
                sx, cy = sin(a), -cos(a)
                scale = 1 if s > 0 else -.82
                # Directional creasing where the denim collapses at ankle and knee.
                phase = s*.6 + z*.014
                wave = (2.3*sin(3*a+phase) + 1.9*sin(4*a-phase*1.1)
                        +1.85*cos(2*a-z*.016))
                wave += stack * (2.75*sin(5*a+phase+.032*z)+3.6*sin(3*a-.051*z))
                wave += 5*sin(4*a+.032*z+s)*exp(-((z-465)/71)**2)
                wave += 5.6*cos(3*a+.031*z)*exp(-((z-726)/55)**2)
                # Bias folds towards one side to break the symmetry of each leg.
                wave += 3*cos(4*a+.021*z)*exp(-((z-290)/95)**2)
                wave += 2.8*cos(5*a-.026*z)*exp(-((z-590)/120)**2)
                wave *= 1-.8*clamp((138-z)/32)
                taper = clamp((791-z)/84)
                wave *= taper
                vx = x+(w+wave)*softbox(sx,.974)
                vy = y+stagger+(d+wave)*softbox(cy,.968)
                vz = z+scale*dx*sx+dy*cy+(stack*3.5+1.1)*sin(3*a+s+.018*z)*taper
                # Adjust the angle of the break on the trailing boot.
                if s < 0:
                    vx += 4*stack*cos(.041*z)
                    vy += 3*stack*sin(.043*z)
                r = clamp((z-734)/60)**2
                if r > 0:
                    tx,ty,tz = seat(k,794,173,111,.26)
                    vx,vy,vz = lerp(vx,tx,r), lerp(vy,ty,r), lerp(vz,z+tz-794,r)
                ring.append(add((s*vx,vy,vz)))
            sections.append(ring)
        for z,w,d,pinch in [(803,173,113,.17),(815,174,116,.085),(832,173,117,.04),
                            (852,171,116,.03),(870,170,116,.02),(900,168,113,.01),
                            (930,165,111,0),(975,157,104,0),(997,154,102,0)]:
            ring = []
            for k in range(25):
                x,y,h = seat(k,z,w,d,pinch)
                a = k*pi/24
                # Shallow, oblique tension wrinkles coming off the fly and pockets.
                y += 3.8*sin(2.2*a+z*.153+s*.5)*sin(2*a)*exp(-((z-830)/46)**2)
                h += 10*sin(a)*cos(a)*exp(-((z-840)/45)**2)
                ring.append(add((s*x,y,h)))
            sections.append(ring)
        for j,(first,second) in enumerate(zip(sections,sections[1:])):
            for i in range(32 if len(second)==32 else 24):
                t = (i+1)%32
                f = (first[i],first[t],second[t],second[i])
                faces.append(f if s > 0 else f[::-1])
                materials.append('DenimShade' if j == 0 else 'Denim')
        # Small turned-under leg opening, visible when the camera is low.
        hem = []
        for idx in sections[0]:
            x,y,z = verts[idx]
            hem.append(add((x*930+s*136*.07,y*920-.08*s*11,z*1000+4)))
        for i in range(32):
            t = (i+1)%32
            f = (hem[i], hem[t], sections[0][t], sections[0][i])
            faces.append(f if s > 0 else f[::-1])
            materials.append('DenimShade')
        def surface(k, j, lift=.0008):
            u,v = floor(k),min(len(sections)-2,floor(j))
            def row(n):
                r = sections[n]
                return lerp(Vector(verts[r[u%len(r)]]), Vector(verts[r[(u+1)%len(r)]]), k-u)
            a = lerp((k-4)*pi/16,k*pi/24,clamp((j-28)/4))
            return lerp(row(v), row(v+1), j-v)+Vector((s*sin(a),-cos(a),0))*lift
        # Tapered, hand-placed fold accents. The points live in the same
        # circumferential and longitudinal coordinates as the cloth so the
        # marks follow the knee, folded ankle and seat through different views.
        def crease(points, across=True):
            strokes = []
            refined=[]
            for p,next_p in zip(points,points[1:]):
                refined.append(p)
                if abs(p[0]-next_p[0])>.72 or abs(p[1]-next_p[1])>.95:
                    refined.append(tuple(.5*(a+b) for a,b in zip(p,next_p)))
            for u,j,w in refined+[points[-1]]:
                w=max(.004,w)
                line=[]
                for q in (-1,0,1):
                    p = surface(u if across else u+q*w,j+q*w if across else j,
                                .00194 if q==0 else .00154)
                    line.append(p)
                strokes.append(line)
            axis=0 if across else 1
            reverse=(points[-1][axis]-points[0][axis])*s*(1 if across else -1)>0
            panel(label+'Fold',strokes,'DenimShade',reverse)
        # Diagonal pulling away from the inner thigh.
        if s>0:
            crease([(1.6,34.1,0),(2.9,34.18,.13),(4.2,34.4,.33),
                    (5.45,34.76,.23),(7.3,35.6,0)])
            crease([(.72,32.9,0),(1.71,32.3,.12),(2.62,31.49,.26),(3.5,30.76,.34),
                    (4.62,30.06,.18),(5.36,29.49,0)])
            crease([(23.95,31.36,0),(23.2,31.26,.1),(22.6,30.94,.24),
                    (21.4,30.71,.1),(20.3,30.82,0)])
        else:
            crease([(.61,33.47,0),(1.7,33.54,.13),(3.16,33.9,.15),(4.52,34.68,.16),
                    (5.15,35.3,.08),(5.84,35.9,0)])
            crease([(8.47,33.5,0),(7.51,32.48,.12),(6.43,31.32,.22),(5.56,30.32,.24),
                    (4.53,29.34,.13),(3.56,28.17,0)])
            crease([(23.66,31.47,0),(22.8,31.29,.14),(21.94,30.96,.21),(21.2,30.74,.26),
                    (20.55,30.55,.13),(19.1,30.69,0)])
        crease([(23.6,31.3,0),(22.9,30.37,.073),(21.95,29.14,.25),
                (21.19-.4*s,28.16,.29),(20.2-.65*s,27.11,.15),(19.4-.8*s,26.44,0)],False)
        # Breaks above and below the knees, unequal on the weight-bearing leg.
        if s>0:
            crease([(8.7,25.31,0),(8.44,24.3,.065),(7.88,23.13,.115),
                    (7.16,22.37,.22),(6.23,21.5,.15),(5.6,20.9,0)],False)
            crease([(1.45,19.44,0),(2.28,19.28,.11),(3.04,19.22,.175),(4.3,19.17,.13),
                    (5.5,19.38,0)])
            crease([(8.5,15.45,0),(7.76,15.24,.1),(7.03,15.1,.19),(6.45,14.76,.23),
                    (5.9,14.39,.14),(5.4,14.09,0)])
        else:
            crease([(1.65,23.9,0),(2.6,22.81,.11),(3.1,22.04,.18),
                    (3.86,21.25,.24),(4.82,20.7,.17),(5.6,20.36,0)],False)
            crease([(7.76,18.76,0),(7,17.9,.17),(6.12,16.8,.21),
                    (5.14,15.5,.14),(4.02,14,.035),(3.36,13.43,0)],False)
        crease([(17.5,23.6,0),(18.2,22.82,.086),(18.89,22.03,.14),
                (19.8,21.01,.18),(20.9,20.14,.2),(21.88,19.64,0)],False)
        crease([(15,18.2,0),(16.35,18.81,.12),(17.78,19.11,.24),
                (19.18,19,.15),(20.4,18.65,0)])
        # A few folds where excess fabric rests against the shoe.
        crease([(1.3,7.43,0),(2.4,7.78,.21),(3.4,8.04,.36),(4.5,8.17,.36),
                (5.68,8.06,.26),(6.55,7.91,.13),(7.65,7.54,0)])
        crease([(8.08,12.8,0),(7.52,12.36,.09),(6.69,11.84,.16),(5.82,11.06,.23),
                (5.25,10.32,.2),(4.62,9.45,0)],False)
        crease([(16.5,7.5,0),(17.58,7.94,.24),(18.52,8.04,.31),(19.53,8.07,.19),
                (20.9,7.87,0)])
        crease([(18.4,4.4,0),(19.4,4.52,.26),(20.63,4.42,.27),(21.94,4.18,.1),
                (22.8,3.81,0)])
        # Selvedge tape, thread, inseam and copper rivets.
        panel(label+'Outseam', [[surface(u,j) for u in (11.75,12.24)]
                               for j in range(len(sections))], '#435775',s<0)
        tube(label+'Topstitch', [surface(12,j,.0014) for j in range(len(sections))],.00069,'DenimShade',4)
        tube(label+'LegFold', [surface(28,j) for j in range(32)],.00065,'DenimShade',4)
        tube(label+'Hem', [surface(k,2) for k in range(32)],.00059,'DenimShade',4,True)
        # Back patch pocket. Follows the arc of the seat, with nested stitching.
        def patch(u,v,offset):
            k = lerp(16.65,22.24,u)-.31*v
            j = lerp(31.51+1.02*abs(2*u-1),37.24+.29*u,v)
            return surface(k,j,offset)
        panel(label+'Pocket', [[patch(u,v,.0021) for u in line_samples(0,1,10)]
                               for v in line_samples(0,1,8)],'#536b89',s<0)
        def pocket_line(delta):
            run = [(delta,v) for v in line_samples(1-delta,delta,8)]
            run += [(u,delta) for u in line_samples(delta,1-delta,10)[1:]]
            run += [(1-delta,v) for v in line_samples(delta,1-delta,8)[1:]]
            return [patch(u,v,.0032) for u,v in run]
        tube(label+'BoundEdge',pocket_line(.006),.00106,'DenimShade',4)
        tube(label+'InsetSeam',pocket_line(.06),.00055,'#8790a0',4)
        tube(label+'PocketLip',[patch(u,.87,.003) for u in line_samples(0,1,11)],.00095,'DenimShade',4)
        tube(label+'Basin',[surface(6+5.6*u,37.9-3.36*u**.58,.0017)
                           for u in line_samples(0,1,12)],.00152,'DenimShade',5)
        for k,j in ((11.34,34.71),(6.42,37.08)):
            ball(label+'Rivet',surface(k,j,.0019),(.0028,)*3,'Stitch',8,5)
        if s>0:
            tube('D_Fly',[surface(k,j,.0013) for k,j in
                 [(0,32.3),(.52,32.9),(.94,33.5),(1.18,34.4),(1.22,35.3),
                  (1.21,36.2),(1.2,37),(1.2,38),(1.2,39)]],.001,'DenimShade',5)
            for k in (0,24):
                tube('D_Rise',[surface(k,j) for j in range(32,41)],.00115,'DenimShade',5)
    mesh('D_Selvedge', verts, faces, materials)


def court_shoe(s):
    label = 'D_L_' if s>0 else 'D_R_'
    # Each station measures the last along the length of the foot, in mm.
    # y, half-width, centre shift, outsole, welt, top of leather
    stations = [
        (-194, .4,-5,13,31,33),(-193,14,-5,12,31,37),(-190,26,-5,10,30,43),
        (-186, 35,-5, 8,29,48),(-180,43,-4, 6,28,53),(-173,49,-4, 4,27,57),
        (-164, 54,-3, 2,26,60),(-151,57,-2, 1,25,62),(-140,58,-1, 0,25,64),
        (-128, 58, 0, 0,25,66),(-116,58, 1, 0,25,69),(-104,58, 2, 0,25,74),
        ( -92, 57, 3, 0,25,79),( -80,56, 3, 1,25,84),( -68,55, 3, 2,25,91),
        ( -56, 54, 3, 3,25,98),( -44,53, 2, 4,25,105),(-32,52, 1, 5,25,113),
        ( -20, 51, 1, 5,25,119),( -7,51, 0, 4,25,121),(  6,51, 0, 2,25,123),
        (  20, 51, 0, 0,25,121),( 33,51, 0, 0,25,119),( 46,50, 0, 0,25,115),
        (  57, 48, 0, 0,25,102),( 66,45, 0, 0,25, 90),( 73,39, 0, 0,25, 83),
        (  78, 32, 0, 0,25, 78),( 82,23, 0, 1,25, 74),( 84,14, 0, 1,25, 71),
        (  85, .4, 0, 2,25, 68)
    ]
    toe = radians(10 if s>0 else 12)
    u,v = cos(toe),sin(toe)
    def world(x,y,z):
        return Vector((s*(136+u*x-v*y), -4-11*s+v*x+u*y,z))*.001
    def station(y):
        for a,b in zip(stations,stations[1:]):
            if y<=b[0]:
                t = clamp((y-a[0])/(b[0]-a[0]))
                return tuple(lerp(x1,x2,t) for x1,x2 in zip(a,b))
        return stations[-1]
    # Rounded rubber cupsole and inlaid leather upper. Circumferential
    # coordinates go from the crown at 0 to the welt at +/-1.
    def at(y,q,rise=0):
        y,w,c,base,h,top = station(y)
        a=q*pi/2
        crown=.95-.18*clamp((-y-68)/90)
        x=c+(.94*w)*softbox(sin(a),.89)+sin(a)*rise
        z=h+(top-h)*softbox(cos(a),crown)+cos(a)*rise
        return world(x,y-clamp((z-34)/48)*clamp((y-40)/28)*7,z)
    section = []
    step = 9
    for y,w,c,base,h,top in stations:
        shell = [at(y,q) for q in line_samples(-1,1,2*step)]
        sole = [(w*.972,h+.6),(w,h-1),(w,h-3.4),(w,h-4.35),
                (w,h-5.45),(w,base+5),(w*.986,base+3.45),(w*.967,base+1.3),
                (w*.87,base)]
        shell += [world(c+x,y,z) for x,z in sole]+[world(c-x,y,z) for x,z in reversed(sole)]
        section.append(shell)
    edges = len(section[0])
    faces,paint=[],[]
    for i in range(len(section)-1):
        for j in range(edges):
            a,b = i*edges+j,i*edges+(j+1)%edges
            f=(a,b,b+edges,a+edges)
            faces.append(f if s>0 else f[::-1])
            offset = min(j-2*step, edges-j-1)
            if offset < 0:
                key = '#e7dbca' if i<8 else 'Cream'
            else:
                key = ['#a49c89','#f3ead7','Cream','#9f8973','#f2e7ce',
                       '#e4d6bc','#bdad97','#6a5b51','#534839','#534839'][offset]
            paint.append(key)
    # Continue each band of the rubber sole across the small toe and heel caps.
    for end in (0,1):
        start=end*(len(section)-1)*edges
        for j in range(edges//2):
            f=tuple(dict.fromkeys(start+(step+i)%edges for i in (j,j+1,-j-1,-j)))
            faces.append(f if (end==1)==(s>0) else f[::-1])
            paint.append(paint[step+j] if not end or j>=step else 'Pine')
    mesh(label+'Court', [p for row in section for p in row],faces,paint)
    # Toe bumper, perforated vamp and tongue.
    def toe_seam(q):
        return -156-11*cos(pi*q*.91)
    cap = [[at(toe_seam(q)-t,q,1.18) for q in line_samples(-1,1,24)]
           for t in (0,2,5)]
    panel(label+'Cap',cap,'#e3cfb5',s>0)
    tube(label+'CapBond',cap[0],.00094,'#826b56',4)
    for y,width in [(-154,3),(-148,4)]:
        for idx in range(width):
            q=(idx-(width-1)/2)*.116
            ball(label+'Punch',at(y,q,.12),(.00114,.00114,.00046),'#958069',6,4)
    def tongue(y):
        return .245+.09*clamp((y+144)/86)
    throat = [[at(y,q*tongue(y),2.35) for q in line_samples(-1,1,6)]
              for y in line_samples(-141,-49,12)]
    panel(label+'Tongue',throat,'#c7b99e',s<0)
    # The collar of the jeans falls slightly over the tied lace loops.
    for side in (1,-1):
        reverse = side*s < 0
        def lace_seat(y):
            return side*(tongue(y)+.031)
        edge = [[at(y,side*(tongue(y)+t),3.7) for t in (-.052,.01,.092,.17)]
                for y in line_samples(-142,-40,13)]
        panel(label+'Leather',edge,'Cream',reverse)
        tube(label+'Facing',[row[0] for row in edge],.00111,'#8d7b65',4)
        tube(label+'FacingStitch',[row[-1] for row in edge],.00074,'#ad9a83',4)
        # Two jade side inserts, tipped toward the ankle.
        for off in (-108,-83):
            patch = []
            for t in line_samples(0,1,9):
                y=off+35*t+1.8*sin(pi*t)
                patch.append([at(y+dy,side*(.45+.55*t),2.12) for dy in (0,7,14)])
            panel(label+'RacingStripe',patch,'Pine',not reverse)
            tube(label+'StripeBinding',[row[-1] for row in patch],.00065,'#143633',4)
        # Cream quarter overlay and green foxing wrapped around the heel.
        quarter = []
        for t in line_samples(0,1,7):
            start = 18-31*t+12*t*t
            quarter.append([at(y,side*(.38+.62*t),1.12)
                            for y in line_samples(start,82,11)])
        panel(label+'Quarter',quarter,'#d9cab2',not reverse)
        tube(label+'QuarterSeam',[row[0] for row in quarter],.00084,'#8a7663',4)
        tube(label+'HeelStitch',[at(67,side*q,1.9) for q in line_samples(.74,1,4)],.00086,'#96836c',4)
        for i in range(6):
            y=-133+13.8*i
            center=lace_seat(y)
            ring = [at(y+4.1*cos(t),center+.058*sin(t),4.5)
                    for t in line_samples(0,2*pi,8)[:-1]]
            tube(label+'Grommet',ring,.00096,'#947f68',4,True)
            if i<5:
                # Laces are flat woven tapes following the convex tongue.
                lace=[]
                for t in line_samples(0,1,10):
                    yy=y+13.8*t
                    q=lace_seat(yy)*(1-2*t)
                    high=5.1+.18*side+(1.6+1.15*side)*sin(pi*t)
                    lace.append([at(yy+dy,q,high+shape)
                                 for dy,shape in [(-3,0),(0,.93),(3,0)]])
                panel(label+'CrossLace',lace,'#fff4db',reverse)
                tube(label+'LaceShade',[row[0] for row in lace],.00056,'#92826f',4)
        # Folded ends of the knot.
        bow=[(0,-68,101),(13,-70,107),(25,-79,105),(34,-88,98),(35,-91,94),
             (31,-92,91),(23,-88,92),(12,-80,97),(0,-69,100),
             (-14,-74,96),(-26,-87,89),(-28,-101,78),(-26,-109,72)]
        tube(label+'Bow',[world(x*side,y,z) for x,y,z in bow],.00224,'Cream',6)
        tube(label+'BowTip',[world(x*side,y,z) for x,y,z in bow[-2:]],.00229,'#b8a18a',5)
    ball(label+'Knot',world(0,-70,102),(.008,.006,.005),'#f7edd6',10,6)
    heel = [[at(y,q*(.38+.5*clamp((y-37)/48)),2.45) for q in line_samples(-1,1,16)]
            for y in [37,46,57,66,73,78,82,84,85]]
    panel(label+'HeelTab',heel,'Pine',s<0)
    # Single leather pull strip extending toward the midsole.
    strip = [[world(x,86-clamp((z-34)/48)*7-x*x*.009,z)
              for x in (-7.5,0,7.5)] for z in (26,34,46,58,65,69)]
    panel(label+'HeelBand',strip,'Pine',s>0)
    for side in (0,-1):
        tube(label+'HeelBinding',[row[side] for row in heel],.001,'#153433',4)


jeans()
for leg in (-1,1):
    court_shoe(leg)

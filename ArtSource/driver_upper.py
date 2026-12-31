"""Short-sleeved jersey, arms, hands and field watch. Evaluated by driver.py."""
from math import cos, sin, pi, exp, ceil
from mathutils import Vector


def loft(label, rows, paint, caps=False, reverse=False, smooth=True):
    # Rows ordered bottom to top, starting at the front and proceeding to +X.
    count = len(rows[0])
    faces, colors = [], []
    for j in range(len(rows)-1):
        for i in range(count):
            a = count*j+i
            b = count*j+(i+1)%count
            faces.append((a,b,b+count,a+count))
            colors.append(paint(j,i) if callable(paint) else paint)
    if caps:
        faces.extend((tuple(reversed(range(count))), tuple(range((len(rows)-1)*count,len(rows)*count))))
        colors.extend((colors[0], colors[-1]))
    if reverse:
        faces = [f[::-1] for f in faces]
    return mesh('U_'+label, [p for row in rows for p in row], faces, colors, smooth)


def curve(label, pts, radius, shade='Ink', closed=False):
    return tube('U_'+label, list(pts), radius, shade, 5, closed)


def blend(p, q, t):
    return Vector(p).lerp(Vector(q), t)


def section(profile, height):
    for l, r in zip(profile, profile[1:]):
        if height <= r[0]:
            t = max(0, (height-l[0])/(r[0]-l[0]))
            return tuple(a+(b-a)*t for a,b in zip(l[1:], r[1:]))
    return profile[-1][1:]


def ripple(v):
    # A triangular pull in the jersey with a broad ridge and a sharper trough.
    return exp(-v*v*.85) - .80*exp(-2.2*(v-1.20)**2)


def loop(n):
    return [i*2*pi/n for i in range(n)]


def collar(a):
    return Vector((.078*sin(a),.001-.076*cos(a),neckline(a)))


# The cloth is patterned over a flattened elliptical tube. Use its coordinates
# for pockets, seams and painted shadow cuts so they follow the drape.
body = [
    (.862,.186,.132,.009),(.885,.187,.134,.008),(.920,.190,.137,.006),
    (.945,.188,.135,.006),(.976,.181,.135,.004),(1.030,.174,.128,.004),
    (1.106,.171,.126,.004),(1.203,.179,.132,.003),(1.281,.186,.135,.001),
    (1.338,.194,.126,.003),(1.374,.205,.117,.004),(1.397,.209,.104,.005),
    (1.415,.211,.089,.006),(1.443,.188,.077,.007),(1.462,.126,.074,.007)]


def jersey(a,z,offset=0):
    w,d,y = section(body,z)
    s,c = sin(a),cos(a)
    x = w*s*(1+.085*c*c)
    base = z - 1.015
    # Weight on one hip gathers the lower edge unevenly.
    hem = (.009*sin(a-.4)+.003*sin(3*a+.4)-.002*cos(2*a))
    dz = hem * max(0, 1-(z-.86)*5)**1.35
    dr = .0026*sin(6*a+3*base)+.0016*sin(11*a-.4+6*base)
    dr += .0010*cos(15*a-5*base)
    if c >= 0:
        # Long diagonal pleats on the front, a soft cowl under the neck.
        dr += .013*ripple((z-.958-1.60*x*x-.20*x)/.032) * (.35+.65*abs(s))
        dr += .009*ripple((z-.909-2.38*x*x+.12*x)/.024) * (1-.65*s**2)
        dr += .010*ripple((x+.088-.44*(z-1.112))/.020)*exp(-((z-1.112)/.116)**2)
        dr += .008*ripple((.119-x+.23*(z-1.14))/.021)*exp(-((z-1.14)/.136)**2)
        dr += .006*ripple((z-1.369-3*x*x)/.016)*exp(-48*x*x)
    else:
        dr += .011*ripple((z-.972+2.10*x*x+.13*x)/.030)
        dr += .007*ripple((z-.911-1.47*x*x-.14*x)/.018)
        dr += .009*ripple((x+.122-.203*(z-1.11))/.024)*exp(-((z-1.15)/.160)**2)
        dr += .008*ripple((x-.116+.45*(z-1.07))/.021)*exp(-((z-1.11)/.147)**2)
        dr += .004*ripple((x+.023+.28*(z-1.24))/.020)*exp(-((z-1.28)/.10)**2)
        dr += .005*ripple((z-1.302-.58*x)/.019)*exp(-((x-.112)/.049)**2)
    dr *= min(1,max(.0,(1.435-z)/.075)) * min(1,.34+(z-.862)*19)
    dr += offset
    return Vector((x+s*dr, y-c*(d*(1+.096*s*s)+dr), z+dz))


angles = loop(64)
levels = [.862,.866,.878,.884]+[.891+i*.010 for i in range(15)] + [
    1.043,1.057,1.075,1.095,1.116,1.138,1.16,1.181,1.205,1.231,1.254,1.277,
    1.296,1.315,1.334,1.35,1.362,1.373,1.382]
rows = [[jersey(a,z,.0017 if z<.884 else 0) for a in angles] for z in levels]


def shoulders(a,t):
    p = jersey(a,1.382)
    q = collar(a)
    edge = Vector((.012*sin(a),-.012*cos(a),-.005))
    r = blend(p,q+edge,t)
    r.z += (.005+.008*abs(sin(a))**2)*sin(pi*t)
    r.x += .011*sin(a)*sin(pi*t)
    r.y -= .006*cos(a)*sin(pi*t)
    return r


for t in (.14,.28,.42,.56,.70,.82,.94,1):
    rows.append([shoulders(a,t) for a in angles])
loft('Tee',rows,lambda j,i: '#2b313d' if j==0 else 'Tee')
loft('HemFold',[[Vector((p.x*.975,p.y*.975,p.z+.006)) for p in rows[0]], rows[0]],'TeeShade')
curve('Hem', [jersey(a,.882,.0024) for a in angles], .00064, 'TeeShade', True)
curve('HemEdge', rows[0], .0009, 'Ink', True)

band = []
for radius,z in [(.012,-.005),(.013,-.002),(.011,.001),(.003,.005),(0,.004),(-.002,.001),(-.002,-.018)]:
    band.append([collar(a)+Vector((radius*sin(a),-radius*cos(a),z)) for a in angles])
loft('Ribbing',band,lambda j,i: ['TeeShade','Tee','Tee','TeeLite','TeeShade','Ink'][j])
curve('CollarJoin',band[1],.00078,'TeeShade',True)
curve('InsideNeck',band[-2],.0009,'Ink',True)


def accent(label, fn, segments, shade='TeeShade', flip=False):
    # A tapered, hand-drawn wedge, following a curved surface in local UVs.
    def line(tip):
        u,v,x,y = tip
        return [fn(u+(x-u)*i/3,v+(y-v)*i/3) for i in range(4)]
    cuts = [line(segments[0])]
    for start, end in zip(segments,segments[1:]):
        steps = max(1,ceil(max(abs(b-a)/scale for a,b,scale in zip(start,end,(.05,.008,.05,.008)))))
        for j in range(1,steps+1):
            cuts.append(line([a+(b-a)*j/steps for a,b in zip(start,end)]))
    surface('U_'+label,cuts,shade,close=False,reverse=flip)


def front(a,z):
    return jersey(a,z,.0022)


def back(a,z):
    return jersey(a+pi,z,.0022)


for side in [-1,1]:
    curve('ShoulderJoin',[shoulders(side*pi/2,t)+Vector((0,0,.0007)) for t in (.45,.56,.7,.82,.94,1)], .0007,'TeeShade')

# Cut shadows with a few ink-weight tips, never an even black stripe.
accent('WaistPull',front,[
    (-.63,.929,-.627,.929),(-.30,.910,-.305,.914),(.018,.902,.015,.912),
    (.27,.907,.27,.917),(.52,.929,.52,.934),(.81,.974,.808,.975)],flip=True)
accent('Drape',front,[
    (-.59,1.0,-.57,1.003),(-.462,1.051,-.38,1.055),(-.31,1.12,-.245,1.122),
    (-.097,1.197,-.086,1.199),(-.028,1.23,-.024,1.23)])
accent('RightTuck', front, [
    (.29,.975,.30,.976),(.57,1.035,.62,1.04),(.72,1.075,.79,1.09),
    (.935,1.179,.94,1.18)])
accent('UpperDrape',back,[
    (.06,1.194,.061,1.194),(.10,1.247,.127,1.25),(.226,1.331,.232,1.334)])
accent('LowerPull',front,[
    (.22,.877,.225,.878),(.47,.896,.47,.904),(.72,.939,.72,.94)],flip=True)
accent('LowerTuck',front,[
    (-1.11,.956,-1.1,.957),(-.89,.929,-.86,.936),(-.46,.899,-.455,.9)],flip=True)
accent('Underarm',front,[
    (-.99,1.159,-.976,1.16),(-.87,1.231,-.794,1.239),(-.728,1.296,-.72,1.297)])
accent('ShoulderBlade',back,[
    (-.76,1.381,-.75,1.38),(-.53,1.352,-.54,1.345),(-.31,1.326,-.32,1.325)])
accent('BackPull',back,[
    (.45,1.285,.455,1.284),(.522,1.16,.56,1.165),(.63,1.056,.71,1.064),
    (.76,1.013,.83,1.020),(.97,.971,.98,.973)],flip=True)
accent('BackPull',back,[
    (-.137,1.246,-.14,1.245),(-.38,1.141,-.425,1.145),(-.55,1.075,-.63,1.079),
    (-.78,1.017,-.89,1.022),(-1.12,.973,-1.13,.975)])
accent('Gather',back,[
    (-.95,.916,-.946,.917),(-.52,.938,-.513,.944),(-.11,.955,-.112,.964),
    (.36,.95,.36,.954),(.68,.939,.684,.939)],flip=True)
accent('Knot',back,[
    (.31,.902,.31,.903),(.71,.914,.71,.922),(.99,.94,.997,.941)],flip=True)
accent('Knot',back,[
    (-.80,.957,-.799,.957),(-.61,.972,-.604,.977),(-.44,.991,-.438,.992)],flip=True)


def pocket(s,t,offset=.005):
    return jersey(.177+.507*s,1.183+.022*abs(s-.50)*2+t*(.108-.044*abs(s-.50)),offset+.002*t*t)


patch = [[pocket(j/10,i/6) for j in range(11)] for i in range(7)]
mesh('U_Pocket',[p for l in patch for p in l],[(k,k+1,k+12,k+11) for k in range(66) if k%11<10],'#3b424e')
edge = [pocket(0,i/6) for i in range(6,-1,-1)]+patch[0][1:]+[pocket(1,i/6) for i in range(1,7)]
curve('PocketSeam', edge,.00105,'TeeShade')
curve('PocketOpening',patch[-1],.00145,'Ink')
curve('FoldedEdge',[pocket(j/10,.838,.0057) for j in range(11)],.00074,'TeeShade')


# Each sleeve flares and hangs a little lower on the inside of the arm.
sleeve_profile = [
    (1.177,.221,.003,.067,.083),(1.206,.218,.003,.066,.082),
    (1.245,.214,.003,.066,.083),(1.300,.209,.005,.069,.087),
    (1.352,.196,.006,.072,.093),(1.369,.190,.006,.072,.092),
    (1.391,.179,.006,.072,.088),(1.402,.173,.006,.068,.083),
    (1.412,.166,.006,.061,.077),(1.421,.161,.006,.048,.070),
    (1.426,.158,.006,.039,.060),(1.437,.144,.006,.031,.044),
    (1.445,.125,.006,.028,.028)]


def sleeve(s,a,z,o=0):
    x,y,w,d = section(sleeve_profile,z)
    # Keep the hem clear of the inner elbow when reaching over the wheel.
    trim=max(0,min(1,(1.328-z)/.151))
    w-=.007*trim
    d-=.011*trim
    x-=.004*trim
    q = min(1, (1.445-z)*13)
    k = .003*sin(5*a+z*5)+.0025*sin(3*a+1)+.0019*sin(8*a-z*8)
    k += .006*ripple((sin(a)-.2-1.6*(z-1.30))/.25)*exp(-((z-1.30)/.105)**2)
    r = q*k+o
    dz = (.013*sin(a)-.005*cos(3*a))*max(0,1-(z-1.177)*6)
    return Vector((s*(x+(w+r)*sin(a)), y-(d+r)*cos(a), z+dz+.037*trim))


def make_sleeve(s):
    az = loop(32)
    heights = [1.177,1.180,1.196,1.198,1.216,1.237,1.256,1.278,1.302,1.325,
               1.351,1.369,1.391,1.402,1.412,1.421,1.426,1.433,1.437,1.445]
    r = [[sleeve(s,a,z,.001 if z<=1.196 else 0) for a in az] for z in heights]
    loft('ShortSleeve',r,lambda j,i:'TeeShade' if j==0 else 'Tee',reverse=s<0)
    # The sleeve has an inner wall and its own shaded opening, rather than a cap.
    dark = [[sleeve(s,a,z,w) for a in az] for z,w in [(1.229,-.022),(1.192,-.006),(1.177,-.003)]]
    loft('CuffFacing',dark+[r[0]],'TeeShade',reverse=s<0)
    curve('SleeveStitch',r[2],.00068,'TeeShade',True)
    curve('Cuff',r[0],.00089,'Ink',True)
    # Short tapered pinches above each cuff, visible from behind.
    accent('CuffPleat',lambda a,z: sleeve(s,a,z,.00185),[
        (2.78,1.211,2.787,1.212),(2.51,1.232,2.52,1.240),
        (2.33,1.262,2.334,1.264)],flip=s>0)
    for angle in (0,pi):
        points = [sleeve(s,angle+u,z,.0014) for u,z in
                  [(-.14,1.235),(-.06,1.282),(.02,1.335),(.12,1.355),(.24,1.377),(.36,1.393),
                   (.54,1.408),(.73,1.417),(.98,1.425),(1.25,1.431),(1.57,1.437)]]
        curve('SleevePull', points,[.0001,.0024,.0034,.0029,.0023,.0016,.0011,.00088,.00065,.00044,.00025],'TeeShade')


# One continuous bare arm from the palm to inside the sleeve. Palm facing in,
# tilted on its long axis so the thumbnail and back of the hand both read.
arm = [
    (.801,.277,-.068,.013,.028),(.805,.278,-.068,.016,.036),
    (.810,.279,-.068,.019,.041),(.816,.280,-.068,.021,.043),
    (.824,.281,-.069,.021,.044),(.833,.281,-.068,.020,.043),
    (.845,.282,-.067,.021,.041),(.856,.282,-.065,.022,.039),
    (.866,.282,-.064,.023,.038),(.876,.282,-.062,.023,.036),
    (.885,.283,-.059,.023,.034),(.892,.283,-.057,.023,.033),
    (.899,.283,-.055,.024,.033),(.906,.283,-.054,.024,.033),
    (.912,.283,-.052,.025,.034),(.926,.283,-.048,.025,.033),
    (.936,.283,-.045,.025,.033),(.946,.283,-.043,.026,.034),
    (.965,.282,-.038,.029,.035),(.983,.280,-.033,.032,.037),
    (1.003,.278,-.028,.035,.040),(1.023,.275,-.022,.038,.042),
    (1.041,.272,-.015,.039,.043),(1.056,.269,-.010,.040,.044),
    (1.071,.266,-.005,.040,.044),(1.092,.262,.001,.040,.042),
    (1.108,.259,.004,.039,.041),(1.124,.255,.006,.039,.040),
    (1.134,.253,.005,.039,.040),(1.148,.249,.002,.040,.042),
    (1.166,.245,.000,.043,.046),(1.193,.240,-.002,.046,.051),
    (1.23,.231,-.001,.048,.049),(1.266,.220,.002,.043,.047)]


def limb(s,z,h,v):
    x,y,w,d = section(arm,z)
    x -= .018+.009*max(0,min(1,(1.16-z)*3.8))
    a = -.43 * min(1,max(0,(1.118-z)/.182))
    return Vector((s*(x+h*cos(a)-v*sin(a)),y+h*sin(a)+v*cos(a),z))


def arm_surface(s,a,z,ofs=0):
    _,_,w,d = section(arm,z)
    # Wrist bones, thenar eminence and hollow at the centre of the palm.
    # All elevations are radial so that ink and the watch sit on the same skin.
    def swell(center, width, height, spread):
        return exp(-((z-height)/spread)**2 - 2*(1-cos(a-center))/width**2)
    r = (.0033*swell(.14,.40,.893,.012) + .0030*swell(2.86,.34,.887,.011)
         + .0064*swell(-.85,.62,.852,.023) + .0036*swell(-2.47,.46,.847,.028)
         - .0047*swell(-1.64,.46,.833,.024) - .0020*swell(.16,.34,.845,.012))
    # Small ridges converge at the wrist and spread over the four MCP heads.
    for i in range(4):
        ridge = 1.37+i*.12 + (.55-i*.34)*max(-1,min(0,(z-.871)/.051))
        r += .0042*swell(.82+i*.46,.166,.817,.010) + .0011*swell(ridge,.103,.842,.021)
    # Two asymmetric muscle groups spiral towards opposite sides of the wrist.
    r += (.0037*swell(.36+4*(z-1),.53,1.040,.060) +
          .0027*swell(2.54-6*(z-1),.52,1.019,.065) -
          .0016*swell(1.24+4*(z-1),.40,1.015,.061) +
          .0024*swell(-1.12,.62,1.063,.050))
    return limb(s,z,(w+r+ofs)*sin(a),-(d+r+ofs)*cos(a))


def skin_limb(s):
    # Let the contour and lighting follow each raised knuckle. Extra samples
    # on the back leave the thumb opening and its 32-vertex border unchanged.
    angles = sorted(loop(36)+[(i+.5)*pi/18 for i in range(3,15)])
    pts = [[arm_surface(s,a,z) for a in angles] for z,*rest in arm]
    cuff = next(j for j,row in enumerate(arm) if row[0]>=1.193)
    for i,a in enumerate(angles):
        pts[cuff][i].z += .011*sin(a)-.003*cos(3*a)
    palm_and_thumb(s,pts,cuff)
    def accent(seq, paint):
        rows = [[arm_surface(s,a+w*t,z,.00045) for t in (-1,0,1)] for a,z,w in seq]
        surface('U_Tendon',rows,paint,close=False,reverse=s<0)
    # Flat, tapering cels follow the long extensor and the thumb side of the wrist.
    accent([(.94,.936,.008),(1.02,.965,.055),(1.15,.983,.092),(1.23,1.003,.107),
            (1.33,1.023,.075),(1.42,1.041,.038),(1.48,1.056,.007)], '#d49870')
    accent([(.18,.965,.007),(.26,.983,.034),(.35,1.003,.072),(.43,1.023,.078),
            (.53,1.041,.056),(.66,1.056,.007)], '#f2c295')
    def mark(name, seq, rad):
        curve(name,[arm_surface(s,a,z,.00052) for a,z in seq],rad,'SkinShade')
    mark('Crook',[(-1.18,.879),(-.94,.881),(-.69,.883),(-.44,.884),(-.24,.884)],
         [.0001,.00057,.00068,.0004,.0001])
    mark('Crook',[(-.99,.887),(-.75,.888),(-.55,.888)],[.0001,.00043,.0001])
    mark('Tendon',[(2.08,1.075),(2.19,1.033),(2.23,1.012),(2.21,.990)], [.0001,.0015,.0011,.0001])
    mark('Elbow',[(3.32,1.144),(3.24,1.128),(3.05,1.117),(2.75,1.107)], [.00012,.0016,.0013,.0001])
    mark('Crook', [(-.38,1.127),(-.07,1.13),(.33,1.128),(.62,1.123)], [.0001,.0012,.00085,.0001])


def mark_digit(ob, digit, indices=None, bend=None):
    # Carry the identity of nails, highlights and folds along with their skin.
    if indices is None:
        indices = list(range(len(ob.data.vertices)))
    def assign(key,weight):
        group = ob.vertex_groups.get(key) or ob.vertex_groups.new(name=key)
        group.add(indices,weight,'REPLACE')
    assign('GripDigit',digit/5)
    if bend is not None:
        assign('ThumbBend',bend)


def palm_and_thumb(s,pts,cuff):
    # Replace a patch of the palm with the thumb saddle. Its boundary runs
    # from the index web to the wrist and is shared by both surfaces.
    n = len(pts[0])
    lo,hi = (next(i for i,row in enumerate(arm) if row[0]==z) for z in (.816,.876))
    left,right = -9,1
    def inside(i,j):
        return lo<j<hi and left<i<right
    verts,faces,paints = [],[],[]
    ids = {}
    def face(corners,paint='Skin'):
        faces.append(corners if s>0 else corners[::-1])
        paints.append(paint)
    for j,row in enumerate(pts):
        for i,p in enumerate(row):
            if inside(i if i<n//2 else i-n,j): continue
            ids[i,j] = len(verts)
            verts.append(p)
    def v(i,j):
        return ids[i%n,j]
    for j in range(len(pts)-1):
        for i in range(n):
            if lo<=j<hi and (i>=n+left or i<right): continue
            face([v(i,j),v(i+1,j),v(i+1,j+1),v(i,j+1)],'SkinShade' if j>=cuff else 'Skin')
    face([v(i,0) for i in reversed(range(n))])
    face([v(i,len(pts)-1) for i in range(n)],'SkinShade')
    border = ([v(i,lo) for i in range(left,right)] + [v(right,j) for j in range(lo,hi)] +
              [v(i,hi) for i in range(right,left,-1)] + [v(left,j) for j in range(hi,lo,-1)])
    shift = (right-left)//2
    border = border[shift:]+border[:shift]
    count = len(border)
    angles = [a-pi/2 for a in loop(count)]

    # MCP, IP and tip. Build cross sections normal to the bone instead of
    # stretching a cylinder along the height axis. Distances are in metres.
    base = limb(s,.853,-.010,-.033)
    joint = limb(s,.828,-.023,-.049)
    tip = limb(s,.809,-.029,-.051)
    proximal,distal = (joint-base).normalized(),(tip-joint).normalized()
    lateral = Vector((s*cos(1.08),-sin(1.08),0))
    # Distance from the IP joint (mm), lateral and dorsal radii (mm).
    profile = [(-23,14.8,15.3),(-18,13.1,13.5),(-12,11.4,11.9),(-7,10.5,10.8),
               (-3.5,10.8,10.5),(-1.5,11.1,10.6),(0,11,10.3),(1.8,10.6,10),
               (3.6,9.8,9.3),(5.7,9.7,9.0),(9,9.9,9.2),(12,9.7,9.2),
               (14.5,9.1,8.6),(16.5,8.1,7.4),(18.2,6.4,5.8),(19.5,4.4,4),
               (20.3,2.5,2.1),(1000*(tip-joint).length,.65,.54)]
    def thumb(d,angle,ofs=0):
        w,h = section(profile,d)
        centre = joint + (proximal if d<0 else distal)*(.001*d)
        axis = proximal.lerp(distal,max(0,min(1,(d+6)/12))).normalized()
        across = (lateral-axis*lateral.dot(axis)).normalized()
        up = axis.cross(across)*s
        # The pulp is rounder than the slightly flattened nail bed.
        top = sin(angle)
        h += 1.15*max(0,-top)*exp(-((d-11)/6)**2) - 1.05*max(0,top)**3*exp(-((d-12)/6)**4)
        return centre+.001*(across*cos(angle)*(w+ofs)+up*top*(h+ofs))

    prev = border
    weights = []
    def ring(points,bend):
        nonlocal prev
        curr = list(range(len(verts),len(verts)+count))
        verts.extend(points)
        weights.append((curr,bend))
        for i in range(count):
            face([prev[i-1],prev[i],curr[i],curr[i-1]])
        prev = curr
    saddle = [thumb(-23,t) for t in angles]
    for f in (.28,.58):
        # Fan out the web toward the index and round the heel of the thumb.
        ring([verts[k].lerp(p,f)+proximal*(.005*sin(pi*f)*sin(t))
              for k,p,t in zip(border,saddle,angles)],.32*f)
    def flex(d):
        return section([(-23,.33),(-18,.44),(-12,.5),(-6,.5),(0,.75),(5.7,1)],d)[0]
    for d,*_ in profile:
        ring([thumb(d,t) for t in angles],flex(d))
    face(prev)
    skin = mesh('U_Arm',verts,faces,paints)
    for indices,bend in weights:
        mark_digit(skin,5,indices,bend)

    # Short rounded nail, narrow free edge and a soft crease over the IP.
    def dorsal(d,offset,ofs):
        return thumb(d,pi/2+offset,ofs)
    nail = [[dorsal(d,w*f,.23) for f in (-1,-.75,-.5,-.25,0,.25,.5,.75,1)]
            for d,w in ((6.3,.22),(6.9,.45),(8,.59),(10,.63),(12,.65),
                        (14.5,.67),(16.5,.64),(17.3,.53),(17.7,.3))]
    mark_digit(surface('U_Thumbnail',nail,'#edb198',close=False,reverse=s<0),5,bend=1)
    cuticle = [nail[i][j] for i,j in ((5,0),(3,0),(2,0),(1,0),(0,0),(0,4),(0,8),(1,8),(2,8),(3,8),(5,8))]
    mark_digit(curve('Thumbnail',cuticle,[.00004,.00017,.00022,.00024,.00026,.00027,.00026,.00024,.00022,.00017,.00004],
                     '#d49870'),5,bend=1)
    mark_digit(curve('Thumbnail',nail[-3],[.00004,.00022,.00031,.00038,.00042,.00038,.00031,.00022,.00004],
                     'SkinLight'),5,bend=1)
    gleam = [dorsal(d,w,.37) for d,w in ((8,.32),(9.2,.38),(11.4,.40),(13,.37))]
    mark_digit(curve('Thumbnail',gleam,[.00009,.00040,.00049,.00006],'SkinLight'),5,bend=1)
    for d,width in ((-1.5,.51),(1.8,.32)):
        stroke = [dorsal(d+1.04*f*f,width*f,.13) for f in (-1,-.7,-.35,0,.35,.7,1)]
        mark_digit(curve('Thumbnail',stroke,[.00005,.00017,.00025,.00030,.00021,.00013,.00004],
                         '#d49870'),5,bend=flex(d))


def hand(s):
    # Four staggered knuckles, with a progressive curl toward the little finger.
    for i,(v,z,r,length) in enumerate([(-.030,.815,.0111,.070),(-.009,.813,.0111,.077),
                                        (.012,.812,.0104,.070),(.031,.816,.0095,.057)]):
        # Width and depth are independent. The joint flares laterally while
        # the pads are full on the inside and flatten under the nail bed.
        joints = [(0,1.08,1.13),(.12,1.01,1.06),(.24,.934,.992),
                  (.35,.936,.95),(.404,.979,.989),(.45,.987,1.01),
                  (.494,.941,.95),(.57,.856,.906),(.655,.821,.881),
                  (.712,.851,.896),(.75,.864,.871),(.796,.822,.824),
                  (.872,.806,.798),(.921,.754,.742),(.96,.592,.594),
                  (.987,.376,.381),(1,.146,.156)]
        base = limb(s,z,.002,v)
        u = limb(s,z,1,v)-base
        u.normalize()
        side = Vector((sin(.43)*s,cos(.43),0))
        def point(t):
            curl = (.017+i*.003)*max(0,t)**2.45
            return base+u*(.004*sin(pi*t)-curl)+side*((i-1.6)*.0014*t)+Vector((0,0,-length*t))
        def pad(t,a,ofs=0):
            w,d = section(joints,t)
            n = (point(t+.01)-point(t-.01)).cross(side).normalized()*s
            pressure = max(0,-sin(a))*(.102*exp(-((t-.857)/.091)**2)
                                      +.062*exp(-((t-.573)/.096)**2))
            flat = .101*max(0,sin(a))**3*exp(-((t-.881)/.109)**4)
            return point(t)+n*sin(a)*(r*(d+pressure-flat)+ofs)-side*cos(a)*(r*w+ofs)
        rings = [[pad(t,a) for a in loop(16)] for t,_,_ in joints]
        mark_digit(loft('Finger',rings,'Skin',caps=True,reverse=s>0),i+1)
        for t,width in ((.408,.49),(.467,.34),(.72,.39)):
            crease = curve('Knuckle',[pad(t+.018*f*f,pi/2+width*f,.00022) for f in (-1,-.5,0,.5,1)],
                           [.00005,.00023,.00032,.00021,.00005],'#d49870')
            mark_digit(crease,i+1)
        nail = [[pad(t,pi/2+w*f,.00043) for f in (-1,-.5,0,.5,1)]
                for t,w in ((.797,.23),(.812,.53),(.851,.68),(.909,.68),(.94,.57),(.95,.27))]
        mark_digit(surface('U_Knuckle',nail,'#edb198',close=False,reverse=s>0),i+1)
        mark_digit(curve('Knuckle',nail[-2],[.00005,.00023,.00032,.00023,.00005],'SkinLight'),i+1)
        tendon = [arm_surface(s,a,z,.00012) for a,z in [(1.37+i*.12,.866),(1.18+i*.24,.856),
                         (1.06+i*.31,.845),(.96+i*.38,.833),(.82+i*.46,.824)]]
        curve('Metacarpal',tendon,[.00005,.00024,.00035,.00038,.00006],'#d49870')


def watch():
    z0 = .922
    az = loop(36)
    def strap(z,t=.0038):
        return [arm_surface(1,a,z,t) for a in az]
    loft('WatchStrap',[strap(z0+dz,w) for dz,w in
         [(-.014,-.0005),(-.014,.0028),(-.013,.0042),(-.011,.0042),(-.010,.0035),
          (.010,.0035),(.011,.0042),(.013,.0042),(.014,.0028),(.014,-.0005)]],
         lambda j,i: 'Ink' if j in (0,3,5,8) else 'TeeShade')
    for angle in (-.61,-.34,-.07,.20,.46,.70,.88,2.26,2.44,2.70,2.97,3.24):
        ribs = [[arm_surface(1,angle+a,z0+d,w) for a,w in
                 [(-.091,.0031),(-.059,.0050),(.056,.0050),(.091,.0031)]]
                for d in (-.010,.0,.010)]
        surface('U_BandLink',ribs,['Ink','Tee','TeeShade']*2,close=False,smooth=False)
    # -Z points towards the fingers. The top of the LCD faces away from the driver.
    def dial(x,y,h):
        return limb(1,z0,.025+h,-x) - Vector((0,0,y))
    def case(label, layers, color):
        rings = []
        for w,d,h,bevel in layers:
            ring = []
            for k,(cx,cy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for i in range(4):
                    a = (k+i/3)*pi/2
                    ring.append(dial(cx*(w-bevel)+bevel*cos(a),cy*(d-bevel)+bevel*sin(a),h))
            rings.append(ring)
        loft(label,rings,color,caps=True,smooth=False)
    case('ShockGuard',[(.018,.019,-.002,.006),(.021,.021,.004,.006),
                       (.021,.021,.009,.006),(.019,.019,.011,.006)],
         lambda j,i: ('Ink','TeeShade','Tee')[j])
    case('Bezel',[(.0178,.017,.0109,.005),(.017,.016,.0122,.004)],'TeeLite')
    case('Bezel',[(.0168,.0159,.01215,.004),(.0157,.0149,.0128,.003)],'Ink')
    case('Display',[(.013,.0105,.01276,.002),(.0126,.010,.0131,.0018)],'#91a9a1')
    for x in (-.008,.008):
        curve('Bezel',[dial(x+dx,.0125,.0129) for dx in (-.0038,.0038)],.00037,'TeeLite')
    curve('Bezel',[dial(x,-.0125,.0129) for x in (-.006,.006)],.0005,'#c65d45')
    curve('Display',[dial(x,.009,.01316) for x in (-.010,.010)],.00036,'Cream')
    for x in (-.021,.021):
        for y in (-.009,.009):
            ball('U_Pusher',dial(x,y,.006),(.003,.003,.0035),'Ink',12,8)
            ball('U_Pusher',dial(x*1.06,y,.006),(.0024,.0024,.0028),
                 '#c65d45' if x<0 and y>0 else 'TeeLite',12,8)
    # Seven-segment LCD, 14:30 to match the console clock.
    for center,digit in zip([-.0097,-.0047,.0025,.0082],['bc','bcfg','abgcd','abcdef']):
        for segment in digit:
            p,q = {'a':((-1,2),(1,2)),'b':((1,2),(1,0)),'c':((1,0),(1,-2)),
                   'd':((-1,-2),(1,-2)),'e':((-1,0),(-1,-2)),'f':((-1,2),(-1,0)),'g':((-1,0),(1,0))}[segment]
            curve('LCD',[dial(center+(.95*x+.05*xx)*.00178,(.95*y+.05*yy)*.00276,.01327)
                         for (x,y),(xx,yy) in ((p,q),(q,p))],.00047)
    for y in (-.0018,.0018):
        ball('U_Colon',dial(-.0011,y,.01327),(.00062,)*3,'Ink',8,5)


for side in (-1,1):
    make_sleeve(side)
    skin_limb(side)
    hand(side)
watch()

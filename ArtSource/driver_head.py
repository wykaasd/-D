"""Facial planes and drawn details. Head coordinates are in mm from the chin."""
import random
rng = random.Random(32)
chin = 1.522
def world(p):
    return (p[0]*.001,p[1]*.001-.006,chin+p[2]*.001)

def bead(name, p, scale, color, n=16):
    return ball("H_"+name,world(p),[v*.001 for v in scale],color,n,max(5,n//2))

def stroke(name,points,radii,color='Ink',n=5):
    return tube('H_'+name,[world(p) for p in points],
                radii*.001 if isinstance(radii,(float,int)) else [r*.001 for r in radii],color,n)

def lerp(a,b,t):
    return a+(b-a)*t

def sample(table, at):
    # Shape-preserving interpolation, independent of spacing between sections.
    if at <= table[0][0]: return table[0][1:]
    if at >= table[-1][0]: return table[-1][1:]
    i = next(k for k in range(len(table)-1) if at<=table[k+1][0])
    a,b,c,d = table[max(0,i-1)], table[i],table[i+1],table[min(len(table)-1,i+2)]
    w = c[0]-b[0]
    t = (at-b[0])/w
    result = []
    for j in range(1,len(b)):
        l,v,r = (b[j]-a[j])/max(.0001,b[0]-a[0]), (c[j]-b[j])/w, (d[j]-c[j])/max(.0001,d[0]-c[0])
        m = 2*l*v/(l+v) if l*v>0 else 0
        n = 2*v*r/(v+r) if v*r>0 else 0
        result.append(lerp(b[j],c[j],t*t*(3-2*t)) + w*t*(1-t)*((1-t)*m-t*n))
    return result

# Height, width, front, rear, y at ear, front cross-section exponent.
skull = [(0,5,-84,-74,-79,2),(2,14,-89,-58,-74,2),
         (7,24,-92,-41,-62,2.1),(15,34,-93,-21,-51,2.2),
         (24,43,-92,1,-36,2.25),(33,52,-95,13,-24,2.28),
         (40,58,-95.7,22,-16,2.4),(50,63,-94,39,-11,2.45),
         (66,69,-94,64,-8,2.46),(82,74,-96,80,-6,2.46),
         (95,76,-95,88,-5,2.48),(108,75,-96,91,-4,2.5),
         (120,75,-99,93,-3,2.53),(142,77,-99,92,-3,2.4),
         (166,77,-95,87,-2,2.22),(189,69,-85,76,-1,2),
         (206,53,-67,60,-2,2),(218,34,-45,39,-2,2),(224,6,-12,10,0,2)]
nose = [(48,0,10),(51,1,8),(55,7,9),(59,15,10),(64,22,9.6),
        (68,21,9.2),(79,16,8.1),(93,10,7.3),(104,6,8),(119,1,12),(129,0,10)]
def front(x,z,sec=None):
    r,f,b,m,k = sec or sample(skull,z)
    x=abs(x)
    y = m+(f-m)*sqrt(max(0,1-(x/r)**k))
    tip,wide = sample(nose,z)
    y -= tip*exp(-(x/wide)**2)
    y -= 5.3*exp(-((x-10)/5.1)**2-((z-58)/4.6)**2)
    y += 4.1*exp(-((x-32)/20)**2-((z-104)/9)**2)
    y -= 1.9*exp(-((x-41)/16)**2-((z-86)/9)**2)
    y -= 1.5*exp(-((x-32)/22)**2-((z-119)/7.4)**2)
    y -= 1.1*exp(-(x/15)**2-((z-35)/2.5)**2)
    return y

# Extra columns over the bridge keep the profile continuous when seen side-on.
angles = sorted(set([i*pi/32 for i in range(-31,33)] +
                    [s*i*pi/128 for s in [-1,1] for i in range(1,13) if i%4]))
rows=[]
heights = [0,2,4,7,11,15,20,24,28,31,33,35,37,39,41,45,48,50,52,54,55,56,58,60,62,64,66,68,70,73,
           76,79,82,85,88,91,94,97,100,103,106,109,112,115,119,123,128,134,142,152,166,181,189,200,206,215,220,224]
for z in heights:
    sec = sample(skull,z)
    r,f,b,m,k = sec
    row = []
    for a in angles:
        x = r*sin(a)
        y = front(x,z,sec) if cos(a)>0 else m-(b-m)*cos(a)
        row.append(world((x,y,z)))
    rows.append(row)
surface("H_Portrait",rows,'Skin',caps=True)

# Neck ring follows the sloping rib-knit collar. The back edge meets the nape.
rows=[]
for j in range(8):
    row=[]
    for i in range(48):
        a=2*pi*i/48
        c=cos(a)
        z0=neckline(a)
        shadow = 1.543-.058*max(c,0)**1.48+.012*sin(a)*max(0,c)
        rx,ry,y,z=[(.083,.082,.001,z0-.023),(.078,.076,.001,z0-.006),
                   (.073,.072,.002,z0+.005),(.063,.062,.004,1.491-.038*max(c,0)**1.4),
                   (.052,.056,.000,shadow),(.052,.055,-.003,1.562),
                   (.054,.059,-.006,1.582),(.055,.055,-.006,1.610)][j]
        ridge = .0038*exp(-((abs(sin(a))-.40-.25*(j-3))/.16)**2) if j in (3,4,5) and c>0 else 0
        row.append(((rx+ridge)*sin(a),y-(ry+ridge)*c,z))
    rows.append(row)
surface("H_Neck",rows,["SkinShade" if j>=4 and cos((i+.5)*2*pi/48)>-.05 else "Skin"
                        for j in range(7) for i in range(48)]+['Skin']*2,caps=True)
for s in (-1,1):
    # Follow the sloped neck rings, keeping the fine marks on the skin.
    clavicle=[]
    for i,frac in [(1,.42),(2,.44),(3,.48),(4,.50),(5,.42),(6,.27)]:
        p = Vector(rows[2][s*i]).lerp(Vector(rows[3][s*i]),frac)
        p.y -= .00055
        clavicle.append(p)
    tube('H_Clavicle',clavicle,[.00005,.00085,.001,.00092,.00058,.00006],'SkinShade',5)
    bead("Ear",(s*75,-2,85),(13,15,30),'Skin',20)
    bead("Concha",(s*82,-9,86),(7,9,20),'SkinShade')
    def helix(q):
        return [(s*x,y,z) for x,y,z in q]
    stroke("Helix",helix([(71,-12,98),(76,-15,105),(82,-15,109),(89,-12,109),(92,-7,102),(92,-6,94),
                          (89,-7,80),(84,-10,69),(78,-11,63),(74,-12,63)]),
           [2,3,4,4.5,4.5,4,4,4.1,5,2.3],'Skin',8)
    stroke("Ear fold",helix([(78,-18,91),(81,-18,97),(86,-16,98),(87,-15,94),(83,-17,87),(80,-18,78)]),
           [.2,1.45,1.35,1.2,1,.25],'#6c4438')
    stroke("Tragus",helix([(76,-16,82),(81,-18,83),(84,-17,81),(81,-18,77),(77,-17,72)]),
           [.4,2,2,2,.3],'Skin',7)

# Patches conform to skin at every vertex, including the eyelid, iris and highlights.
def line2(name,pts,color,depth=.7,side=1):
    return stroke(name,[(x*side,front(x,z)-depth,z) for x,z,r in pts],[r for x,z,r in pts],color)

def patch(name,section,color,base,side=1,steps=18,count=3):
    rings=[]
    for i in range(steps+1):
        x,b,t=section(i/steps)
        rings.append([world((side*x,base(x,lerp(b,t,j/count)),lerp(b,t,j/count)))
                      for j in range(count+1)])
    return surface("H_"+name,rings,color,close=False,reverse=side>0)
def lid(x):
    down,up=sample([(13,99.2,99.4),(16,98.2,102.3),(22,97,105.4),(29,96.5,107.5),
                    (36,96.9,108.7),(42,98.2,108.5),(47,100,107.5),(51,104.1,104.2)],x)
    return down,up
def eyeplane(x,z):
    return front(x,z)-1.1-2.8*exp(-((x-33)/18)**2-((z-102)/11)**2)
for s in (-1,1):
    patch("Eye white",lambda t:(13+t*38,*lid(13+t*38)),"Sclera",eyeplane,s,26,5)
    for rad,depth,color in [(8.1,.34,'EyeLine'),(7.08,.53,'Iris'),(3.94,.85,'IrisDark')]:
        def iris(t):
            a=(t-.5)*pi
            x=32.7+rad*sin(a)
            b,u=lid(x)
            return x,max(b,103.3-rad*cos(a)-.055),min(u,103.3+rad*cos(a)+.055)
        patch("Iris",iris,color,lambda x,z:eyeplane(x,z)-depth,s,18,4)
    patch('Lash shadow',lambda t: (14+t*36,max(lid(14+t*36)[0],lid(14+t*36)[1]-2.4),lid(14+t*36)[1]),
          '#46332e',lambda x,z:eyeplane(x,z)-1,s,20)
    for x,z,rx,rz in [(32.7-s*3.5,105.3,1.62,1.42),(32.7+s*4.55,99.75,.66,.52)]:
        bead("Catchlight",(s*x,eyeplane(x,z)-1.25,z),(rx,.45,rz),'EyeLight',10)
    for upper in [True,False]:
        pts=[]; radius=[]
        for i in range(19):
            t=i/18
            x=13+38*t
            z=lid(x)[int(upper)]
            pts.append((s*x,eyeplane(x,z)-1.05,z))
            radius.append(.11+(sin(t*pi)**.5*.93+t*1.14) if upper else .06+.39*t+.29*sin(t*pi))
        stroke("Lid",pts,radius,'EyeLine')
    line2("Outer corner",[(44,108,.65),(49,107,1.6),(52,107.6,.71),(54,108,.04)],'EyeLine',2.1,s)
    line2("Crease",[(17,105,.07),(24,109.6,.6),(32,112.2,.67),(41,112.2,.42),(48,111,.07)],'#754434',1.1,s)
    line2("Cheek",[(32,93,.08),(42,94,.43),(49,97,.07)],'#a6684c',.7,s)
    # Full tapered brows, swept towards the temple.
    def brow(t):
        x=9+t*49
        b,u=sample([(9,110,110.3),(13,110.6,115.8),(23,113,120.3),
                    (38,117,124.3),(46,118,123.8),(52,117,121.5),(58,116,116.2)],x)
        return x,b,u
    patch('Brow',brow,'EyeLine',lambda x,z: front(x,z)-1.1,s)
    line2("Brow tip",[(17,112,.05),(13,114,.93),(10,115,.04)],'EyeLine',1.4,s)
    line2("Brow tip",[(22,117,1.3),(15,117,.55),(12,118,.06)],'EyeLine',1.4,s)
    line2("Nostril",[(4,54.8,.08),(7.3,55.9,.96),(10,56,.81),(12,55,.07)],'#6c4238',1,s)
line2("Nose light",[(.3,68,.1),(-1.4,67,1.25),(-3.2,65,.16)],'SkinLight',1.1)
line2("Nose tip",[(.4,53,.18),(1.6,54,.59),(3.7,55,.1)],'Lip',1)
line2("Mouth",[(-22,35.4,.15),(-18,35.7,.95),(-11,35.4,1.0),(-3,35,.91),(0,34.9,.64),
               (6,35.15,.77),(13,35.65,.92),(19,36.15,.88),(22,36.6,.12)],'EyeLine',.75)
line2("Lower lip",[(-10,29,.08),(-3,28.15,1.25),(3,28.15,1.25),(9,29,.08)],'#9e604c',.9)
line2("Glint",[(-6,31,.06),(-3,31,.54),(1,31,.08)],'SkinLight',.5)
hair = src / 'driver_hair.py'
exec(compile(hair.read_text(encoding='utf-8'),str(hair),'exec'),globals())

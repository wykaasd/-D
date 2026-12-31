"""Swept bangs, temple locks, crown and nape, in the local portrait coordinates."""
def hairpoint(a,z):
    rad = sqrt(max(.001,1-((z-144)/94)**2)) if z>144 else 1-.000019*(144-z)**2
    return Vector((rad*85*sin(a),-3-rad*104*cos(a),z))
def edge(a):
    return sample([(0,159),(.54,155),(.91,133),(1.23,104),(1.52,111),
                   (1.79,97),(2.15,57),(2.6,39),(pi,36)],abs(atan2(sin(a),cos(a))))[0]
shell=[]
for j in range(19):
    row=[]
    for i in range(64):
        a=2*pi*i/64
        z=lerp(edge(a)-4,237.95,sin(j*pi/36))
        row.append(world(hairpoint(a,z)))
    shell.append(row)
surface("H_Crown",shell,"HairDeep",caps=True)

def spline(ctrl,t):
    f=t*(len(ctrl)-1)
    k=min(len(ctrl)-2,int(f))
    t=f-k
    a,b,c,d=[Vector(ctrl[min(len(ctrl)-1,max(0,k+j))]) for j in (-1,0,1,2)]
    return b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*(b-c)+d-a)))

def lock(name,ctrl,tilt=None,paint='Hair',thick=.54,n=10,mark=False):
    loops = []
    gleam = []
    start=rng.uniform(.30,.41)
    span=rng.uniform(.21,.40)
    for j in range(n+1):
        t=j/n
        knot=spline(ctrl,t)
        center=knot.xyz
        tangent=(spline(ctrl,t+.001).xyz-spline(ctrl,t-.001).xyz).normalized()
        outward = Vector(tilt) if tilt else Vector((center.x,(center.y+3)*.81,(center.z-146)*.88))
        across=tangent.cross(outward).normalized()
        if j and across.dot(prev)<0: across=-across
        prev=across
        normal=across.cross(tangent)
        w=max(.14,knot.w)
        chain=[]
        for k in range(7):
            a=2*pi*k/7
            chain.append(world(center+w*(normal*thick*cos(a)+across*sin(a))))
        loops.append(chain)
        if mark and start-.1<t<start+span+.1:
            h=.11*sin((t-start)*6)
            gleam.append((center+normal*(thick*w+.25)+across*h*w,max(.04,1.36*sin((t-start)*pi/span))))
    surface("H_"+name,loops,paint,caps=True)
    if len(gleam)>2:
        stroke("Hair streak",[p for p,_ in gleam],[r if k and k<len(gleam)-1 else .03 for k,(_,r) in enumerate(gleam)],'HairGlow',4)

# Outer locks are laid over shorter, darker ones at the temples and neck.
for s in (-1,1):
    for i in range(16):
        a=s*(1.18+i*.125)
        lo=edge(a)+rng.uniform(-15,4)-6*sin(a*5.6)-3.4*sin(13*a)
        da=s*rng.uniform(.09,.25)
        ctrl=[]
        for j,(h,r) in enumerate(((76,4),(46,10),(19,10),(4,6),(-8,.2))):
            z=lo+h
            pos=hairpoint(a-da*(1-j*.25),z)
            offset=(1,5,7,5,6)[j]+rng.uniform(-2,2)+sin(a*11)*1.8
            pos+=Vector((sin(a),-cos(a),0))*offset
            ctrl.append((*pos,r))
        lock("Undercut",ctrl,(sin(a),-cos(a),.05),rng.choice(['HairDeep','Hair','Hair']),.52,8)
    for i in range(14):
        a=s*(1.1+i*.157)
        lo=126+22*cos(a)+rng.uniform(-38,8)+8*sin(a*5)
        ctrl=[]
        for j,(z,r) in enumerate(((221,5),(201,16),(lerp(193,lo,.45),18),(lo+12,12),(lo,.14))):
            b=a+s*(j-3)*.105+sin(a*9)*.042*j
            pos=hairpoint(b,z)
            pos+=Vector((sin(b),-cos(b),.15))*(2,6,8,9,11+5*sin(10*a))[j]
            ctrl.append((*pos,r))
        lock("Layer",ctrl,None,rng.choice(['HairWarm','Hair','Hair']),.46,10,i%4==1)
    for i in range(2):
        x=1-2*i
        lock("Sideburn",[(s*74,-39,148,6),(s*(77+i*3),-33-i*9,127,11),
                         (s*(75+i*3),-29-i*9,98,7),(s*(73+i*3),-27-i*8,78+12*i,.18)],
             (s,-.23,0),"HairDeep" if not i else "Hair",.49,9)
    for i in range(7):
        a=1.20+i*.17
        ctrl=[(-13,-39,229,3),(s*(37+i),-47+i*10,226,14),
              (s*(70+i),-50+i*12,201-i,16),(s*(87-i*1.25),-35+i*13,170-i*2,12),
              (s*(88-i*2),-13+i*14,137-i*2,.2)]
        lock("Sweep",ctrl,(s,-.42+i*.12,.81),"Hair" if i%3 else "HairWarm",.52,13,i%3==1)
for i in range(11):
    a=2*pi*(i+.4)/11
    ctrl=[(-17,-35,222,3),(-12+28*sin(a),-18-35*cos(a),236,14),
          (48*sin(a),-4-64*cos(a),224,19),(73*sin(a),-92*cos(a),188,14),(81*sin(a),-101*cos(a),150,.14)]
    lock("Part",ctrl,(sin(a),-cos(a),1.2),'Hair',.51,11)

# Asymmetric part and individually sculpted fringe. Width is the fourth coordinate.
bangs=[
 [(-14,-79,193,3),(-38,-96,182,14),(-61,-78,154,16),(-71,-61,128,9),(-69,-57,106,.15)],
 [(-22,-73,196,4),(-49,-87,181,15),(-69,-73,161,14),(-85,-48,148,8),(-94,-31,131,.16)],
 [(-20,-89,188,3),(-48,-99,172,15),(-60,-87,146,11),(-58,-80,123,.14)],
 [(-15,-95,198,3),(-32,-109,181,13),(-47,-106,156,13),(-47,-98,136,6),(-44,-97,113,.14)],
 [(-18,-85,190,4),(-17,-109,167,8),(-27,-111,144,4),(-25,-105,111,.15)],
 [(-21,-76,201,4),(-1,-103,178,16),(4,-111,151,7),(-5,-107,128,.16)],
 [(-13,-81,202,4),(21,-106,174,18),(34,-105,145,10),(34,-102,114,.18)],
 [(0,-82,203,5),(34,-100,184,16),(59,-88,162,18),(69,-66,134,11),(70,-61,106,.1)],
 [(14,-73,202,4),(43,-97,182,17),(75,-72,155,12),(83,-48,121,.15)],
 [(-11,-89,203,4),(17,-111,185,15),(28,-113,157,8),(26,-107,137,.2)],
 [(-19,-91,196,2),(-5,-114,176,9),(12,-116,149,5),(9,-110,108,.14)],
 [(-24,-93,193,4),(-34,-118,173,10),(-40,-117,147,5),(-37,-108,131,.15)],
 [(-16,-88,207,2),(11,-108,202,15),(46,-106,177,15),(58,-96,146,10),(57,-84,122,.15)],
 [(-12,-89,202,2),(-38,-104,204,15),(-67,-89,182,13),(-78,-74,151,7),(-85,-62,123,.1)],
 [(-13,-68,217,4),(24,-96,202,18),(59,-93,181,14),(84,-64,164,7),(97,-50,146,.15)],
 [(-12,-69,219,4),(-39,-97,211,14),(-70,-79,191,11),(-91,-56,173,.15)],
 [(-18,-78,203,2),(-28,-102,210,9),(-57,-105,200,8),(-75,-91,178,.15)],
 [(-12,-69,205,3),(-12,-90,225,7),(-27,-89,237,4),(-52,-83,244,.13)],
 [(-17,-65,216,2),(1,-87,228,9),(29,-82,227,7),(52,-61,212,.12)],
 [(-12,-82,201,2),(5,-98,219,9),(33,-103,211,10),(58,-89,185,.15)],
 [(-15,-85,203,2),(-32,-112,181,7),(-33,-122,145,2.5),(-26,-115,121,.09)],
 [(22,-85,197,3),(52,-107,180,8),(78,-84,160,5),(90,-68,129,.09)]]
for i,ctrl in enumerate(bangs):
    lock('Fringe',ctrl,(0,-1,.23),'HairDeep' if i<3 else ('HairWarm' if i in [8,9,12,15,18,20] else 'Hair'),
         .49,14,i in (4,5,7,9,11,12,13,14,15,16,19,21))
for i,ctrl in enumerate([
 [(-40,-43,214,1),(-34,-55,237,4),(-16,-47,247,2),(4,-38,244,.15)],
 [(-12,-54,217,2),(-28,-76,237,3),(-53,-68,238,2),(-65,-56,227,.12)],
 [(14,-36,224,2),(41,-46,232,4),(61,-33,221,.11)],
 [(-40,-81,196,2),(-69,-81,198,3),(-89,-71,191,1),(-97,-60,179,.13)],
 [(62,-59,156,1),(82,-62,173,3),(96,-54,175,1),(102,-53,170,.1)]]):
    lock("Flyaway",ctrl,(0,-1,.27),'Hair',.63,10)

# Broken, fine ends over the larger shapes give the silhouette a lighter edge.
for s in [-1,1]:
    for k in range(9):
        a=(1.31+k*.209)*s
        z0=edge(a)+rng.uniform(12,55)
        pts=[]
        for j, (rise,rad) in enumerate([(87,2.4),(49,9.8),(17,6.3),(-6,.15)]):
            b=a+.079*s*(j-2)
            p=hairpoint(b,min(218,z0+rise))
            p+=Vector((sin(b),-cos(b),0))*(4,12,15,17)[j]
            pts.append((*p,rad))
        lock("Whorl",pts,(sin(a),-cos(a),.22),'Hair' if k%2 else 'HairDeep',.37,9,k%3==1)
    for k in range(4):
        ctrl=[(s*27,-85+12*k,203,1.2),(s*62,-88+10*k,200-8*k,5),
              (s*(85+k*2),-73+12*k,172-8*k,3),(s*(94-k),-66+12*k,138-9*k,.09)]
        lock("Tuft",ctrl,(s,-.8,.12),"Hair",.53,10,True)
for ctrl in [
    [(-12,-95,191,1),(-39,-112,180,4),(-53,-103,151,2),(-51,-99,111,.1)],
    [(11,-94,193,2),(37,-116,170,5),(43,-111,143,2.5),(35,-104,117,.1)],
    [(-7,-98,190,2),(21,-116,166,3),(26,-115,138,1.5),(22,-107,128,.1)],
    [(-22,-101,192,2),(-57,-112,179,4),(-75,-94,163,2),(-88,-69,144,.1)],
    [(-19,-85,193,2),(-16,-103,210,5),(-25,-95,232,3),(-22,-86,245,.1)]]:
    lock("Pencil",ctrl,(0,-1,.2),"HairDeep",.7,10)

# Lift the part and let a few tufts cross the contour. The finer tips break up
# the silhouette at walking distance, especially on the far side of the head.
for i,ctrl in enumerate([
    [(-24,-57,209,2),(-18,-69,232,8),(-1,-60,248,5),(21,-47,250,2),(39,-32,247,.12)],
    [(-20,-65,208,1),(-36,-81,229,5),(-63,-64,224,3),(-85,-39,207,.12)],
    [(-12,-79,202,2),(12,-90,222,10),(45,-77,222,7),(76,-46,206,5),(93,-22,179,.1)],
    [(-23,-61,207,3),(-42,-79,215,8),(-65,-68,212,6),(-86,-52,200,4),(-103,-24,174,.1)],
    [(-21,-90,193,1),(-22,-115,177,6),(-19,-118,149,2),(-16,-115,129,.1)],
    [(4,-94,193,1),(31,-115,169,5),(47,-110,142,2),(49,-96,113,.10)],
    [(-24,-97,193,1),(-44,-112,183,5),(-60,-104,146,1.8),(-56,-98,119,.12)],
    [(-42,-101,192,1),(-63,-105,181,4),(-90,-81,162,2),(-102,-52,144,.1)],
    [(32,-91,192,1),(73,-89,177,4),(96,-64,146,2),(99,-47,121,.1)],
    [(-8,-33,230,1),(-13,-39,245,4),(-30,-30,253,2),(-56,-7,246,.12)],
    [(7,14,228,2),(32,12,244,5),(64,20,236,2),(84,29,212,.10)]]):
    lock("Fringe" if 3<i<9 else "Flyaway",ctrl,(0,-1,.53),
         "HairWarm" if i in (2,3,5,7,9) else "Hair",.55,12,i in (2,3,7))
for k in range(15):
    a=1.48+k*.242
    low=edge(a)+rng.uniform(6,22)
    ctrl=[]
    for j,(rise,radius) in enumerate(((111,1.6),(73,7.2),(48,6.7),(23,3.8),(0,.13))):
        b=a+.13*sin(a*4)*(j-2)+.042*sin(j*pi/4)
        p=hairpoint(b,min(211,low+rise))
        p+=Vector((sin(b),-cos(b),0))*((7,12,14,15,17)[j]+sin(a*7)*1.7)
        ctrl.append((*p,radius))
    lock('Whorl',ctrl,(sin(a),-cos(a),.1),'HairDeep' if k%4==1 else 'Hair',.44,11,k%3==0)

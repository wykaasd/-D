"""Small-scale details around the forecourt. Executed by build.py before export."""
def storefront():
    group('Market_Trim',(-3.2,5,0),.93)
    # A shallow metal fascia with individual enamel panels and fluorescent battens.
    for z in (2.973,4.026):
        box(0,-.773,z,11.79,.084,.052,'Frame')
        box(0,-.818,z+.013,11.79,.012,.015,'Metal')
    for x in (-5.856,5.856):
        box(x,-.285,3.5,.11,.91,1.085,'Steel')
        box(x,-.281,3.5,.124,.79,.953,'Putty')
    for x in (-3.9,-1.3,1.3,3.9):
        box(x,-.43,2.895,1.63,.167,.066,'Frame')
        for y in (-.47,-.39):
            tube([(x-.752,y,2.853),(x+.752,y,2.853)],.019,'Ivory')
    # A stitched fabric sign over the sliding doors.
    for x in (-.07,2.67):
        tube([(x,-.626,2.94),(x,-.626,2.736)],.009,'Steel')
    box(1.3,-.62,2.59,2.86,.035,.347,'Ochre')
    for z in (2.437,2.742):
        box(1.3,-.643,z,2.83,.009,.012,'Pale')
    for x in (-.08,2.68):
        box(x,-.641,2.59,.044,.021,.332,'Red')
    lettering('冷たい珈琲、はじめました',1.3,-.649,2.594,.163,'Ivory','msyhbd.ttc')
    for x in (.1,2.5):
        for z,r in ((2.59,.063),(2.662,.036)):
            box(x,-.646,z,r*1.6,.009,.021,'Ivory')
    # Aluminium door tracks and rubber seals, stickers, hours and community flyers.
    for x in (.03,1.27,1.33,2.57):
        box(x,-.132,1.264,.045,.068,2.22,'Frame')
        box(x-.011,-.168,1.264,.011,.009,2.22,'Metal')
    for x in (1.18,1.42):
        box(x,-.216,1.28,.046,.046,.53,'Metal')
        box(x,-.242,1.267,.02,.01,.376,'Frame')
    for z in (.259,2.282):
        box(1.3,-.172,z,2.61,.09,.043,'Metal')
    for x,w,z,h,col,title in [
            (-1.88,.38,1.69,.52,'Notice','山麓祭'),(-1.43,.37,1.56,.48,'Ochre','弁 当'),
            (-.57,.53,1.81,.37,'Red','年中無休'),(.56,.42,1.58,.26,'Green','24 HOURS'),
            (2.04,.44,1.51,.45,'Denim','宅急便'),(3.07,.47,1.85,.64,'Red','夏 祭'),
            (3.61,.37,1.64,.51,'Bottle','新 茶'),(4.53,.65,1.9,.385,'Ochre','焼きたて')]:
        box(x,-.104,z,w,.012,h,'Ivory')
        box(x,-.115,z+h*.268,w*.94,.012,h*.397,col)
        lettering(title,x,-.124,z+h*.268,min(h*.276,w*.19),'Ivory','msyhbd.ttc')
        if title == '24 HOURS':
            lettering('いらっしゃいませ',x,-.125,z-.05,.04,'Frame')
        else:
            text={'山麓祭':'花火大会','弁 当':'手づくり','年中無休':'営業中','宅急便':'受付中',
                  '夏 祭':'八月十五日','新 茶':'一番摘み','焼きたて':'毎朝入荷'}[title]
            lettering(text,x,-.121,z-h*.098,min(h*.162,w*.141),'Frame','msyhbd.ttc')
            for n in range(2):
                box(x-.01,-.116,z-h*(.264+.062*n),w*(.75-.115*n),.008,h*.014,'Steel')
            box(x,-.122,z-h*.408,w*.89,.008,h*.038,col)
        for dx in (-.38,.38):
            box(x+w*dx,-.125,z+h*.476,.059,.006,.029,'Pale')
    # Full-depth door returns and bottle recycling bins.
    for x in (-2.12,4.08,4.52):
        box(x,-.66,.179,.423,.48,.056,'Frame')
        box(x,-.906,.626,.253,.018,.14,'Snow')
        box(x,-.917,.629,.231,.008,.11,'Denim' if x<4.5 else 'Green')
        lettering('カン' if x<4.5 else 'ビン',x,-.925,.63,.062,'Ivory')
        for dx in (-.169,.169):
            box(x+dx,-.894,.546,.012,.009,.6,'Steel')
    for x in (-4.03,-2.96):
        for dx in (-.499,.499):
            box(x+dx,-1.052,1.069,.017,.016,1.827,'Frame')
        box(x,-1.056,1.99,1.045,.032,.021,'Metal')
        box(x,-1.068,.348,.639,.04,.038,'Rubber')
        box(x,-1.053,.5,.613,.022,.024,'Metal')
        for n in range(8):
            box(x+.398,-1.054,.292+n*.015,.159,.009,.006,'Rubber')
    # Paint drips and stains are shaded in world space. Model service pipes on the
    # side wall separately so their shadows move with the afternoon sun.
    box(-5.86,3.56,.293,.124,7.14,.586,'Stone')
    box(-5.856,3.56,3.37,.129,7.14,.044,'Steel')
    for y in (.32,2.93,6.91):
        tube([(-5.916,y,.05),(-5.916,y,3.43),(-5.916,y+.24,3.71),(-5.916,y+.24,4.04)],.05,'Metal',10)
        for z in (.54,1.75,3.06):
            box(-5.9,y,z,.166,.163,.038,'Steel')
    for i,y in enumerate((.83,1.386,1.873)):
        z=1.76+.08*(i%2)
        box(-5.907,y,z,.2,.403,.61,'Frame')
        box(-6.017,y,z,.06,.369,.562,'Metal')
        box(-6.051,y,z+.074,.025,.24,.137,'Rubber')
        box(-6.066,y,z+.085,.019,.178,.065,'Glass')
        for k in range(4):
            box(-6.054,y,z-.117-.026*k,.018,.226,.012,'Steel')
        tube([(-5.874,y,1.5),(-5.874,y,.99-.074*i),(-5.874,y-.1,.88-.074*i),
              (-5.874,.57+.051*i,.88-.074*i),(-5.874,.57+.051*i,.13)],.016,'Frame')
    box(-5.866,2.56,2.83,.182,.631,.41,'Steel')
    for k in range(8):
        box(-5.987,2.56,2.673+k*.044,.086,.58,.019,'Metal',(0,.43,0))
    for x in (-4.84,-2.4,0,2.4,4.84):
        for y in (-6.62,-6.42):
            box(x,y,.014,.105,.043,.012,'Dust')

def workshop():
    # Rear of the pump yard, visible when walking back from the market.
    group('08_Service',(-10.4,-9.5,0),pi/2)
    box(0,2.62,2.09,9.2,5.24,4.18,'Putty')
    box(0,2.34,4.13,9.65,6.35,.23,'Frame')
    box(0,2.34,4.26,9.72,6.37,.065,'Steel')
    box(0,-.24,3.723,9.55,.62,.62,'Vermilion')
    for z in (3.459,3.979):
        box(0,-.562,z,9.47,.033,.034,'Snow')
    lettering('山 麓 石 油',-2.13,-.57,3.719,.35,'Ivory','msyhbd.ttc')
    lettering('S A N R O K U    /    S E R V I C E',1.99,-.57,3.70,.167,'Ivory')
    for x in (-2.41,1.03):
        box(x,-.08,1.576,3.22,.173,3.15,'Frame')
        box(x,-.186,1.536,3.068,.064,3.025,'Metal')
        for row in range(30):
            box(x,-.222,.08+.1*row,3.071,.014,.012,'Steel')
        for side in (-1,1):
            box(x+side*1.59,-.185,1.58,.097,.19,3.16,'Stone')
        box(x,-.231,.097,3.064,.03,.122,'Frame')
        box(x,-.257,.572,.32,.056,.044,'Frame')
        box(x,-.266,3.127,3.28,.41,.19,'Steel')
        for xoff in (-1.1,1.1):
            box(x+xoff,-.424,3.025,.66,.139,.067,'Ivory')
    box(3.54,-.047,1.21,1.118,.124,2.42,'Frame')
    box(3.54,-.121,1.185,1.01,.043,2.307,'Bottle')
    box(3.54,-.15,1.572,.88,.024,1.108,'Glass')
    box(3.54,-.171,1.54,.9,.031,.055,'Frame')
    box(3.183,-.207,.937,.146,.118,.033,'Metal')
    box(3.54,-.135,2.68,1.074,.08,.309,'Denim')
    lettering('事務所',3.54,-.185,2.69,.171,'Snow')
    for s in (-1,1):
        tube([(s*4.39,-.118,.02),(s*4.39,-.118,3.43)],.067,'Steel')
        for z in (.338,1.7,2.995):
            tube([(s*4.39,-.118,z),(s*4.39,-.118,z+.047)],.088,'Frame')
    group('09_Retaining')
    for k in range(9):
        x = -12.3+k*1.84
        box(x,-16.41,.595,1.82,.22,1.19,'Stone')
        box(x,-16.41,1.218,1.83,.28,.072,'Steel')
        box(x-.907,-16.41,.652,.114,.277,1.304,'Cement')
        for z in (.24,.48,.72,.96):
            box(x,-16.294,z,1.77,.018,.013,'Steel')
        for d in (-.61,-.31,0,.31,.61):
            box(x+d,-16.285,1.056,.19,.026,.09,'Frame')
    for x in (-8.6,-2.6,1.03):
        box(x,-16.233,.716,1.074,.103,.532,'Frame')
        box(x,-16.171,.716,1.019,.036,.479,'Pale')
        sign=lettering('駐 車 禁 止',x,-16.142,.715,.181,'Red','msyhbd.ttc')
        sign.rotation_euler.z=pi

def roadside():
    group('Road_Fittings')
    # A cast-iron service cover and a narrow channel across the pump apron.
    for x,y,r in ((3.12,-4.86,.298),(-.72,-9.87,.214),(2.76,4.41,.245)):
        for radius,z,m in ((r+.034,.004,'Dust'),(r+.014,.006,'Rubber'),(r,.008,'Steel')):
            tube([(x,y,.001),(x,y,z)],radius,m,40)
        for k in range(-6,7):
            span=((r*.9)**2-(k*r/8)**2)**.5
            box(x,y+k*r/8,.009,2*span,.013,.004,'Frame')
            box(x+k*r/8,y,.011,.012,2*span,.003,'Frame')
        for i in (-1,1):
            box(x+i*r*.73,y,.016,.04,.083,.009,'Coal')
    group('Island_Drain',(-3.03,-5.25,0),.54)
    box(0,-1.09,.005,5.63,.209,.01,'Frame')
    for y in (-1.192,-.988):
        box(0,y,.009,5.64,.023,.012,'Metal')
    for n in range(129):
        box(-2.752+n*.043,-1.09,.011,.016,.18,.011,'Steel')
    for n in range(-2,3):
        box(n*1.106,-1.09,.012,.04,.206,.014,'Stone')
    # Tapered, branching hairline repairs. Kept out of the physics mesh.
    group('Forecourt_Repairs')
    rng=random.Random(428)
    def seam(x,y,a,length,width,branch=True):
        for k in range(length):
            a+=rng.uniform(-.8,.8)
            step=rng.uniform(.045,.226)
            X,Y=x+cos(a)*step,y+sin(a)*step
            w=width*(1-.85*k/length)
            cx,cy=-w*sin(a),w*cos(a)
            face([(x-cx,y-cy,.003),(X-cx,Y-cy,.003),(X+cx,Y+cy,.003),(x+cx,y+cy,.003)],'Tar')
            if branch and rng.random()<.12:
                seam(X,Y,a+rng.choice((-1,1))*1.06,6,width*.48,False)
            x,y=X,Y
    for i in range(28):
        seam(rng.uniform(-7,3.8),rng.uniform(-14,5),rng.uniform(-pi,pi),rng.randrange(6,19),rng.uniform(.004,.013))
    # Guardrail hardware and small amber roadside reflectors.
    group('Road_Edges')
    for x,start,end,side in ((3.66,9,29,1),(12.78,-10,8,-1)):
        for y in range(start,end,2):
            for h in (.488,.662):
                tube([(x+side*.064,y,h),(x+side*.092,y,h)],.018,'Steel',6)
            if (y-start)%6==0:
                box(x,y,.826,.051,.08,.288,'Metal')
                tube([(x,y-.028,.965),(x,y-.069,.965)],.088,'Steel',12)
                tube([(x,y-.07,.965),(x,y-.088,.965)],.071,'Amber',12)
    for x,z in ((4.11,8),(12.95,-5)):
        for dx in (-.079,.079):
            tube([(x+dx,z-.125,1.9),(x+dx,z-.125,6.97)],.014,'Frame',5)
        for h in (1.86,1.962,3.59,5.23):
            tube([(x,z,h),(x,z,h+.039)],.128,'Frame',10)
        box(x,z-.135,2.607,.18,.059,.782,'Denim')
        lettering('山\n麓\n町',x,z-.168,2.65,.127,'Ivory')
        for dx in (-.086,.086):
            tube([(x+.313+dx,z,7.51),(x+.313+dx,z,7.81),(x-.175+dx,z,8.179),
                  (x-.309+dx,z,8.018),(x-.309+dx,z,7.508)],.018,'Rubber',5)
        for h in (6.88,7.48):
            tube([(x+.31,z,h),(x+.31,z,h+.032)],.219,'Frame',12)

def valley():
    # Turn the painted ridgeline into a continuous valley. Keep the road's vanishing
    # point in a saddle and let the side slopes wrap behind the walking camera.
    group('06_Range')
    for i in range(96):
        a,b=[(j/24-.47)*pi*.5 for j in (i,i+1)]
        u,v=[abs((j/24+1)%2-1) for j in (i,i+1)]
        def at(theta,h):
            return (2+134*sin(theta),134*cos(theta),h)
        face([at(a,-38),at(b,-38),at(b,79),at(a,79)],'Ridge',[(u,0),(v,0),(v,1),(u,1)])
    # Low clumps fill the gaps between retaining walls. Crossed sheets leave a
    # readable silhouette when the player looks back from the road.
    group('Copse_Gardens')
    rng=random.Random(937)
    def tree(x,y,size,low):
        offset,elevation=slope(y)
        for t in (0,1.38):
            dx,dy=cos(t)*size*.5,sin(t)*size*.5
            base=elevation-size*(.53 if low else .018)
            face([(x+offset+u*dx,y+u*dy,base+v*size) for u,v in ((-1,0),(1,0),(1,1),(-1,1))],
                 'Zelkova',[(0,0),(1,0),(1,1),(0,1)])
    for y in range(-18,50):
        if not any(abs(y-d)<3.7 for d in (5,16,27,40)):
            tree(14.63+rng.uniform(-.4,.7),y,rng.uniform(2.4,4.7),True)
        if y>11:
            tree(2.03+rng.uniform(-.7,.13),y,rng.uniform(1.32,3.42),True)
    for x,y,w in ((18,-6,9.1),(-17,-9,8.6),(-10,-19,7),(11,-19,9),(15,-15,7.4),
                  (-13,-2,6.1),(-10,1,7.8),(18,21,6.5),(19,35,8.6),(22,12,6.8)):
        tree(x,y,w,False)
    for j in range(23):
        tree(-14+j*.82,-19.65-rng.random()*.43,rng.uniform(4.1,6.1),True)
    for j in range(8):
        tree(-14+j*2.47,-20-rng.random()*3,rng.uniform(5.8,9.5),False)
    for j in range(13):
        tree(-11-rng.random()*2,-5+j*.76,rng.uniform(2.5,4.3),True)
    for i in range(56):
        t=i*pi/28
        if not (-4 < 35*sin(t) < 18):
            tree(35*sin(t),29*cos(t)-4,rng.uniform(6.8,12.8),False)

storefront()
workshop()
roadside()
valley()

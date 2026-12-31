"""The Sanroku filling island, in metres. Executed by build.py in its mesh context."""


def paint_fuel_atlas(path):
    """Paint the sheet metal, meter glass and concrete in one repeatable 2K atlas.

    Rectangles use top-left pixel coordinates. The type is drawn into the atlas,
    so close-up Japanese markings need no font files or extra meshes in Unity.
    """
    import blf
    import imbuf

    rng = np.random.default_rng(1989)
    size = 2048
    canvas = np.full((size, size, 3), 160, dtype=np.float32)
    labels = []

    def rgb(code):
        return np.array(list(bytes.fromhex(code)))

    def rect(x, y, w, h, color):
        canvas[y:y+h, x:x+w] = rgb(color)

    def label(x, y, height, value, color, font='msgothic.ttc'):
        labels.append((x, y, height, value, color, font))

    def noise(h, w, sy, sx):
        # Interpolate on a coarse lattice to avoid expensive full-size filters.
        lattice = rng.normal(size=(h//sy+2, w//sx+2))
        x, y = np.arange(w)/sx, np.arange(h)/sy
        i, j = x.astype(int), y.astype(int)
        rows = lattice[:, i]*(1-(x-i)) + lattice[:, i+1]*(x-i)
        return rows[j]*(1-(y-j)[:, None]) + rows[j+1]*(y-j)[:, None]

    def age(x, y, w, h, intensity, streaks=True):
        part = canvas[y:y+h, x:x+w]
        v, u = np.ogrid[0:h, 0:w]
        shadow = 21*np.exp(-np.minimum(u, w-1-u)/14) + 28*np.exp(-v/45)
        stain = (4*noise(h, w, 60, 42) + 2*noise(h, w, 6, 6)
                 + rng.normal(0, 2, (h, w)))
        if streaks:
            stain += 4*noise(h, w, 84, 3)*np.exp(-v/300)
            shadow += (30+13*noise(h, w, 55, 18))*np.exp(-(h-1-v)/70)
        part += (intensity*(stain-shadow))[:, :, None]
        # Broken edges and the occasional short drag in the enamel.
        for _ in range(int(w*h*.00038)):
            i, j = rng.integers(5, w-14), rng.integers(5, h-6)
            if rng.random() < .6:
                j = h-6-int((rng.random()**3)*h*.18)
            a, b = rng.integers(1, 4), rng.integers(1, 12)
            part[j:j+a, i:i+b] -= intensity*rng.uniform(10, 55)
            part[j+a, i:i+b] += intensity*13

    ivory, soot, rust = 'f3e7ce', '373538', 'be4734'
    # Batch counters preserve the game's ¥135/L price for both pumps.
    for i, (litres, yen) in enumerate([('32.00', '4320'), ('28.60', '3861')]):
        x = 1024*i
        rect(x, 0, 1024, 480, '423e3d')
        rect(x+30, 36, 963, 368, '777066')
        rect(x+34, 40, 955, 360, '29292a')
        for y, jp, value, unit in [(137, '金 額', yen, '円'), (299, '給油量', litres, 'L')]:
            rect(x+220, y-65, 420, 130, '181c1d')
            label(x+135, y, 41, jp, ivory)
            label(x+431, y, 125, value.rjust(5), 'ffdb9b', 'consolab.ttf')
            label(x+688, y, 43, unit, ivory)
        rect(x+748, 68, 215, 301, '534f46')
        rect(x+757, 81, 197, 129, '222622')
        label(x+855, 148, 86, '135', 'ffe5aa', 'consolab.ttf')
        label(x+855, 252, 32, '単 価', ivory)
        label(x+855, 317, 33, '円 / L', ivory)
        label(x+519, 435, 24, 'S A N R O K U      •      S E R V I C E   S T A T I O N', 'e6ccb5')
        # A slant of reflected sky inside the recessed lens.
        v, u = np.ogrid[:480, :1024]
        canvas[:480, x:x+1024] += (10*(u+v*.51 < 450) + 5*(u+v*.51 < 503))[:, :, None]
        age(x, 0, 1024, 480, .36, False)

    # Front service door. The stamped vents and the locks sit above this paint.
    rect(0, 480, 896, 1024, 'e8dec8')
    rect(0, 1093, 896, 411, 'ce503b')
    rect(0, 1060, 896, 18, 'dfad59')
    rect(316, 570, 264, 139, 'ae4837')
    label(448, 618, 44, 'レギュラー', 'fff1d1')
    label(448, 674, 25, 'R E G U L A R', ivory, 'arialbd.ttf')
    rect(331, 800, 234, 96, 'fdf0cc')
    rect(345, 816, 207, 62, 'dab76e')
    label(449, 849, 31, '火気厳禁', soot)
    label(447, 1285, 44, '山 麓 石 油', 'f5dfbe')
    label(447, 1342, 24, 'SANROKU   OIL', 'f4d6ac', 'arialbd.ttf')
    age(0, 480, 896, 1024, 1.0)
    rect(896, 480, 256, 1024, 'd6cebb')
    age(896, 480, 256, 1024, 1.25)

    # Scuffed apron. Contact darkening follows the island footprint and anchors.
    rect(1152, 480, 896, 672, 'b8ad9d')
    paving = canvas[480:1152, 1152:2048]
    v, u = np.ogrid[-336:336, -448:448]
    r = np.hypot(np.maximum(abs(u)-204, 0), np.maximum(abs(v)-48, 0))
    paving -= (55*np.exp(-np.maximum(r-27, 0)/18))[:, :, None]
    for _ in range(125):
        dx, dy = rng.uniform(-245, 245), rng.choice([-1, 1])*rng.uniform(76, 184)
        radius = rng.exponential(7)+1
        dist = ((u-dx)/radius)**2+((v-dy)/(radius*.58))**2
        paving -= (rng.uniform(6, 24)*np.exp(-dist))[:, :, None]
    for x in (154, 741):
        paving[:, x:x+2] -= 48
        paving[:, x+2:x+4] += 7
    for y in (105, 566):
        paving[y:y+2] -= 48
        paving[y+2:y+3] += 13
    age(1152, 480, 896, 672, 1.3, False)
    rect(1152, 1152, 896, 288, 'c3b8a4')
    v, u = np.ogrid[-144:144, -448:448]
    for x, w in [(-217, 100), (0, 57), (217, 100)]:
        dist = np.hypot(np.maximum(abs(u-x)-w, 0), np.maximum(abs(v)-66, 0))
        canvas[1152:1440, 1152:] -= (78*np.exp(-dist/18))[:, :, None]
    age(1152, 1152, 896, 288, 1.05, False)
    rect(1152, 1440, 896, 64, 'b4a895')
    age(1152, 1440, 896, 64, 1.25)

    # Enamel fascia and the weathered sheet-metal soffit.
    rect(0, 1504, 2048, 120, ivory)
    rect(0, 1542, 2048, 10, 'eda949')
    rect(0, 1558, 2048, 35, rust)
    rect(782, 1512, 484, 104, ivory)
    label(1024, 1567, 59, '山 麓 石 油', '9f392a', 'msyhbd.ttc')
    age(0, 1504, 2048, 120, .58)
    rect(0, 1624, 512, 216, 'e8dcbf')
    rect(0, 1624, 512, 117, rust)
    label(256, 1689, 70, '火気厳禁', ivory)
    label(256, 1787, 41, 'エンジン停止', soot)
    for i in range(2):
        rect(i*256, 1840, 256, 208, rust)
        label(i*256+128, 1944, 166, str(i+1), ivory, 'ARIALNB.TTF')
    rect(512, 1624, 256, 424, 'e6dbc6')
    rect(512, 1878, 256, 170, 'c74e36')
    rect(512, 1865, 256, 7, 'dea55d')
    age(512, 1624, 256, 424, 1.1)
    rect(768, 1624, 1280, 424, 'dcd4c2')
    for i in range(1, 24):
        x = 768+round(i*1280/24)
        rect(x, 1624, 2, 424, '80786c')
        rect(x+2, 1624, 1, 424, 'f8eed4')
    age(768, 1624, 1280, 424, .57, False)

    bitmap = bpy.data.images.new('Station enamel', width=size, height=size, alpha=True)
    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(canvas[::-1], 0, 255)/255
    bitmap.pixels.foreach_set(rgba.ravel())
    bitmap.filepath_raw = str(path)
    bitmap.file_format = 'PNG'
    bitmap.save()
    bpy.data.images.remove(bitmap)
    sheet = imbuf.load(str(path))
    for font in sorted(set(row[-1] for row in labels)):
        handle = blf.load('C:/Windows/Fonts/'+font)
        with blf.bind_imbuf(handle, sheet):
            for x, y, height, value, color, face_name in labels:
                if font != face_name:
                    continue
                blf.size(handle, height)
                w, h = blf.dimensions(handle, value)
                blf.position(handle, x-w/2, size-y-h*.46, 0)
                blf.color(handle, *(rgb(color)/255), 1.)
                blf.draw_buffer(handle, value)
    imbuf.write(sheet, filepath=str(path))
    sheet.free()


def station():
    atlas = 'FuelAtlas'
    paint_fuel_atlas(art/(atlas+'.png'))
    textures[atlas] = 0.
    for key, value in dict(FuelAtlas='ffffff', Enamel='e9dfcb', Vermilion='cb4e39',
                           Gasket='333032', Oxide='8d5943', Chrome='dad4c3',
                           StripLight='fff8da', Safety='dca34a').items():
        palette[key] = value
        materials[key] = material(key)
    group('02_Fuel', (-3.03, -5.25, 0), .54)

    def quad(points, area):
        x, y, w, h = area
        # An inset prevents neighboring atlas regions from bleeding at distance.
        face(points, atlas, [(u/2048, 1-v/2048) for u, v in [
            (x+5, y+h-5), (x+w-5, y+h-5), (x+w-5, y+5), (x+5, y+5)]])

    def panel(x, y, z, width, height, area, axis=(1, 0)):
        quad([(x+i*axis[0]*width/2, y+i*axis[1]*width/2, z+j*height/2)
              for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]], area)

    def shell(x, y, base, width, depth, height, radius, color, bevel=0, top=None, steps=3):
        """Folded metal or cast concrete with a small rounded plan and a bevel."""
        contour = []
        for k, (sx, sy) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
            for step in range(steps+1):
                a = pi/2*(k+step/steps)
                contour.append((sx*(width/2-radius)+radius*cos(a),
                                sy*(depth/2-radius)+radius*sin(a)))

        def ring(z, inset):
            return [(x+u*(1-2*inset/width), y+v*(1-2*inset/depth), base+z)
                    for u, v in contour]

        prev = ring(0, 0)
        face(prev[::-1], color)
        rings = [(height-bevel, 0), (height, bevel)] if bevel else [(height, 0)]
        for z, inset in rings:
            current = ring(z, inset)
            for i in range(len(current)):
                face([prev[i-1], prev[i], current[i], current[i-1]], color)
            prev = current
        if top:
            a, b, w, h = top
            face(prev, atlas, [((a+w/2+(w-10)*(u-x)/width)/2048,
                                1-(b+h/2-(h-10)*(v-y)/depth)/2048) for u, v, _ in prev])
        else:
            face(prev, color)

    def pipe(points, radius, color, n=8):
        """Continuous transported rings, including on the tight hose bends."""
        row = [Vector(p) for p in points]
        normal = (row[1]-row[0]).orthogonal().normalized()
        for i, center in enumerate(row):
            tangent = (row[min(i+1, len(row)-1)]-row[max(i-1, 0)]).normalized()
            bitangent = tangent.cross(normal).normalized()
            normal = bitangent.cross(tangent)
            rim = [center+radius*(normal*cos(j*2*pi/n)+bitangent*sin(j*2*pi/n))
                   for j in range(n)]
            if i:
                for j in range(n):
                    face([last[j-1], last[j], rim[j], rim[j-1]], color)
            else:
                face(rim[::-1], color)
            last = rim
        face(rim, color)

    def bezier(points, parts):
        a, b, c, d = map(Vector, points)
        return [a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+d*t**3
                for t in (i/parts for i in range(parts+1))]

    # Concrete pad, rounded island with a reveal, and a drain across each bay.
    quad([(-4, -3, .004), (4, -3, .004), (4, 3, .004), (-4, 3, .004)],
         (1152, 480, 896, 672))
    shell(0, 0, .004, 4.214, 1.375, .027, .19, 'Steel', steps=5)
    shell(0, 0, .024, 4.2, 1.36, .176, .184, 'Cement', .022,
          top=(1152, 1152, 896, 288), steps=5)
    for side in (-1, 1):
        panel(0, .681*side, .102, 3.84, .15, (1152, 1440, 896, 64), (-side, 0))
        y = side*2.03
        box(0, y, .006, 1.57, .152, .009, 'Gasket')
        for j in range(40):
            box((j-19.5)*.039, y, .012, .015, .144, .005, 'Steel')
        for dy in (-.078, .078):
            box(0, y+dy, .013, 1.58, .009, .005, 'Metal')

    # Canopy: the original footprint is retained, including the projecting eave.
    box(-1, 0, 4.655, 7.994, 5.995, .405, 'Enamel')
    box(-1, 0, 4.858, 8.048, 6.045, .039, 'Steel')
    box(-1, 0, 4.45, 8.026, 6.028, .023, 'Metal')
    for side in (-1, 1):
        panel(-1, side*3.002, 4.65, 8, .383, (0, 1504, 2048, 120), (-side, 0))
        panel(-1+side*4.002, 0, 4.65, 6, .383, (0, 1504, 2048, 120), (0, side))
        for x in (-4.98, -3, 1, 2.98):
            box(x, side*3.006, 4.65, .019, .013, .38, 'Steel')
        for y in (-2.98, -1.5, 1.5, 2.98):
            box(-1+side*4.006, y, 4.65, .013, .017, .38, 'Steel')
        y0, y1 = (0, -2.96) if side == -1 else (2.96, 0)
        quad([(-4.954, y0, 4.436), (2.954, y0, 4.436), (2.954, y1, 4.436),
              (-4.954, y1, 4.436)], (768, 1624, 1280, 424))
        box(-1, side*2.98, 4.432, 8, .049, .023, 'Steel')
        box(-1+side*3.972, 0, 4.432, .062, 6, .023, 'Steel')
        for x in (-2.3, 1.06):
            y = side*1.36
            box(x, y, 4.423, 1.47, .31, .042, 'Steel')
            box(x, y, 4.396, 1.41, .273, .023, 'Chrome')
            for end in (-1, 1):
                box(x+end*.65, y, 4.359, .068, .25, .076, 'Metal')
                pipe([(x-.63, y+end*.071, 4.361), (x+.63, y+end*.071, 4.361)],
                     .024, 'StripLight')
    box(-1, 0, 4.426, 7.961, .045, .022, 'Metal')

    # Rainwater downpipe, boxed post, base anchors and the emergency shutoff.
    shell(0, 0, .2, .584, .634, .082, .04, 'Steel', .008)
    shell(0, 0, .282, .474, .527, .124, .026, 'Metal', .011)
    shell(0, 0, .406, .41, .47, 4.033, .013, 'Metal')
    shell(0, 0, 4.312, .51, .568, .097, .014, 'Steel')
    shell(0, 0, 4.404, .734, .791, .045, .025, 'Metal')
    for sign in (-1, 1):
        panel(0, sign*.237, 1.404, .391, 1.996, (896, 480, 256, 1024), (-sign, 0))
        panel(sign*.207, 0, 1.404, .451, 1.996, (896, 480, 256, 1024), (0, sign))
        for x in (-.19, .19):
            box(x, sign*.24, 2.36, .018, .013, 3.9, 'Steel')
            pipe([(x*1.33, .27*sign, .281), (x*1.33, .27*sign, .303)], .02, 'Chrome', 6)
        box(0, .245*sign, 1.914, .328, .021, .149, 'Steel')
        panel(0, .257*sign, 1.914, .317, .136, (0, 1624, 512, 216), (-sign, 0))
    box(0, -.277, 1.393, .155, .08, .21, 'Gasket')
    box(0, -.32, 1.393, .14, .022, .196, 'Safety')
    pipe([(0, -.326, 1.407), (0, -.367, 1.407)], .045, 'Red', 12)
    pipe([(.158, .285, .223), (.158, .285, 4.42)], .039, 'Steel')
    for z in (.45, 1.95, 3.69, 4.3):
        pipe([(.158, .285, z), (.158, .285, z+.042)], .046, 'Metal')

    # Faded yellow crash bars, clamped feet and a few chips on the bends.
    for sign in (-1, 1):
        x = sign*2.21
        hoop = [(x, -.52, .018), (x, -.52, .657)]
        hoop += [(x, -.389-.131*cos(k*pi/16), .657+.131*sin(k*pi/16)) for k in range(1, 9)]
        hoop += [(x, .389+.131*sin(k*pi/16), .657+.131*cos(k*pi/16)) for k in range(9)]
        hoop += [(x, .52, .018)]
        pipe(hoop, .049, 'Safety', 12)
        for y in (-.52, .52):
            pipe([(x, y, .005), (x, y, .023)], .096, 'Steel', 12)
            pipe([(x, y, .022), (x, y, .063)], .058, 'Oxide', 12)
            pipe([(x, y, .061), (x, y, .087)], .052, 'Metal', 12)
            for i, z in enumerate([.103, .132, .31, .585, .619]):
                a = sin(i*1.3+y*40+x)*1.32
                l = .015 if i%2 else .034
                face([(x+.0504*sin(a+da), y-.0504*cos(a+da), z+dz)
                      for da, dz in [(0, 0), (.37, .006), (.36, l*.53), (.067, l)]],
                     'Oxide' if i%2 else 'Steel')

    # The two pump axes match StreetServices.pumps after rotating 0.54 radians.
    for index, x in enumerate((-1.02, 1.02)):
        shell(x, 0, .2, .944, .611, .054, .042, 'Gasket', .007)
        shell(x, 0, .254, .916, .584, .044, .034, 'Steel', .008)
        shell(x, 0, .298, .889, .55, .403, .029, 'Vermilion')
        shell(x, 0, .701, .889, .55, .59, .029, 'Enamel')
        shell(x, 0, 1.291, .905, .57, .037, .037, 'Gasket')
        shell(x, 0, 1.328, .934, .603, .433, .046, 'Gasket', .026)
        shell(x, 0, 1.757, .89, .57, .019, .043, 'Steel', .009)
        for sign in (-1, 1):
            panel(x, sign*.279, .794, .832, .992, (0, 480, 896, 1024), (-sign, 0))
            panel(x+sign*.447, 0, .794, .496, .992, (512, 1624, 256, 424), (0, sign))
            box(x, sign*.306, 1.534, .83, .021, .379, 'Metal')
            panel(x, sign*.32, 1.534, .81, .361, (index*1024, 0, 1024, 480), (-sign, 0))
            box(x, sign*.333, 1.735, .853, .085, .018, 'Steel')
            for i in range(7):
                box(x+sign*.449, 0, .471+.022*i, .012, .272, .01, 'Gasket')
            for offset in (-.396, .396):
                for z in (.327, 1.251):
                    pipe([(x+offset, sign*.275, z), (x+offset, sign*.285, z)], .009, 'Steel', 6)
            panel(x+sign*.47, 0, 1.545, .245, .195, (index*256, 1840, 256, 208), (0, sign))
            nozzle(x, sign, index, pipe, bezier)


def nozzle(x, sign, index, pipe, bezier):
    """Two handpieces per cabinet. Each hose leaves a side swivel and returns below its grip."""
    def pt(u, y, z):
        return x+sign*u, y, z

    def hose(points, r, col, n=8):
        pipe([pt(*p) for p in points], r, col, n)

    # Cast pocket, short exposed spout and rubber splash collar.
    box(*pt(.303, -.303, 1.057), .158, .051, .349, 'Steel')
    box(*pt(.303, -.337, 1.057), .131, .037, .324, 'Gasket')
    hose([(.296, -.34, 1.176), (.296, -.392, 1.159), (.302, -.416, 1.123)], .022, 'Chrome')
    hose([(.298, -.37, 1.168), (.302, -.392, 1.158)], .047, 'Coal', 10)
    hose([(.302, -.394, 1.15), (.314, -.427, 1.078), (.353, -.432, 1.033)], .045, 'Red', 10)
    hose([(.353, -.432, 1.047), (.409, -.447, .905)], .03, 'Vermilion')
    hose([(.321, -.427, 1.066), (.295, -.43, 1.05), (.314, -.441, .957),
          (.385, -.445, .925), (.402, -.446, .931)], .0095, 'Gasket', 6)
    hose([(.34, -.432, 1.047), (.334, -.437, 1.005), (.368, -.44, .964)], .007, 'Chrome', 6)
    hose([(.407, -.447, .918), (.423, -.449, .87)], .0265, 'Steel', 6)
    hose([(.422, -.449, .884), (.43, -.449, .834)], .024, 'Gasket')
    hose([(.441, -.054, 1.206), (.513, -.054, 1.206)], .033, 'Steel', 6)
    hose([(.491, -.054, 1.206), (.541, -.054, 1.194)], .027, 'Gasket')
    # Keep the bottom above the island, with different slack for each coil.
    low = .286+.047*index+.021*sign
    loop = bezier([(.43, -.449, .84), (.456, -.45, .65),
                   (.387, -.49, low), (.49, -.407, low)], 11)
    loop += bezier([loop[-1], (.64, -.287, low), (.682, -.075, .593), (.655, -.063, .907)], 11)[1:]
    loop += bezier([loop[-1], (.64, -.056, 1.08),
                    (.638, -.054, 1.164), (.533, -.054, 1.195)], 7)[1:]
    hose(loop, .019, 'Coal', 9)


station()

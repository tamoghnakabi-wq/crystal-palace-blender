"""Build the initial film set or a stand-alone study of its architecture."""

import bpy as b

b.ops.wm.read_factory_settings(use_empty=True)
exec(compile(open("primitives.py", encoding="utf-8").read(), "primitives.py", "exec"))
group("00  •  Late afternoon")
angle = 2.37
unitSun = V((cos(angle), sin(angle), 0.52)).normalized()
if not ARCHITECTURE_ONLY:
    hdri = D.images.load(os.path.abspath("sky.hdr"))
    hdri.pack()
s.world = D.worlds.new("Burnished sky")
s.world.use_nodes = True
t = s.world.node_tree
t.nodes.clear()
bg = N(t, "Background")
plug(t, bg, 0, env(t, N(t, "TexCoord").outputs["Generated"], 0.45))
plug(t, N(t, "OutputWorld"), 0, bg.outputs[0])
s.world.cycles.sampling_method = "NONE"
sun = obj("June sunlight", D.lights.new("sun", "SUN"))
sun.rotation_euler = unitSun.to_track_quat("Z", "Y").to_euler()
sun.data.energy = 9.1
sun.data.color = (1, 0.709, 0.427)
sun.data.angle = 0.006
iron = surface("Prussian blue", "344852", 0, 0.28)
green = surface("Verdigris", "406360", 0, 0.29)
white = surface("Ivory enamel", "d5d2bc", 0, 0.12)
light = surface("Silver fillets", "adbec2", 0, 0.17, 0)
gold = surface("Brushed brass", "b48039", 0, 0.69)
coal = surface("Wrought iron", "1c2425", 0, 0.28)
stone = surface("Portland stone", "c4b59c", 1.8)
trim = surface("Fine carved limestone", "e0d1b8", 4)
red = surface("Pompeian red", "903622", 2)
dark = surface("Panelled mahogany", "56301d", 3, 0.22)
floor = surface("Parquet", "a16e4f", 9, 0.11)
marble = surface("Carrara marble", "efe5d1", 3, 0.07)
bronze = surface("Patinated bronze", "4b4934", 5, 0.36)
gravel = surface("Fine gravel", "b99b79", 25)
grass = surface("Lawn", "66813b", 0.45)
leaf = [
    surface("Foliage %s" % i, c, 0, 0.04, 0)
    for i, c in enumerate(("203821", "445a27", "6c8135", "244b34", "8b9736", "34451c", "19372c"))
]
flower = [
    surface("Petals " + c, c, 0, 0, 0) for c in ("ba3227", "db9941", "fbebc1", "983249", "eed67e")
]
lamp = surface("Opaline gas mantle", "fff6df", 0, 0, 0, (6, 3.5, 1.2, 1))
spray = surface("Sunlit spray", "b2c1c6", 0, 0.5, 0, (0.07, 0.084, 0.093, 1))
bark = surface("Bark", "63412f", 6)
glass = pane()
water = lake()
print("materials", flush=True)


def grid(m, x, y, z, w, d, h, axis=0):
    if axis:
        box(m, y, x, z, d, w, h)
    else:
        box(m, x, y, z, w, d, h)


def point(x, y, z, axis):
    return (y, x, z) if axis else (x, y, z)


def line(m, a, c, r, axis):
    beam(m, point(*a, axis), point(*c, axis), r)


def lattice(x, y, z, width, h, axis, mat, steps=10):
    for dz in (-0.5, 0.5):
        grid(mat, x, y, z + dz * h, width, 0.15, 0.12, axis)
    for k in range(steps):
        u = x - width / 2 + width * k / steps
        v = u + width / steps
        line(mat, (u, y, z - 0.5 * h), (v, y, z + 0.5 * h), 0.043, axis)
        line(mat, (v, y, z - 0.5 * h), (u, y, z + 0.5 * h), 0.043, axis)


def post(x, y, h, r=0.225):
    lathe(
        iron,
        x,
        y,
        0,
        [
            (0, r * 1.8),
            (0.35, r * 1.8),
            (0.48, r * 1.32),
            (0.61, r * 1.32),
            (0.75, r),
            (h - 0.54, r * 0.84),
            (h - 0.31, r * 1.4),
            (h, r * 1.6),
        ],
        12,
    )
    for z in (0.7, 5.9, 7.65, 13.6, 15.4, 21.5, h - 0.36):
        if z < h:
            lathe(gold, x, y, z, [(0, r * 1.22), (0.06, r * 1.29), (0.11, r * 1.26)], 12)


def vault(name, axis, R, z0, ystart, count, step, center=0):
    # curved roof with radial lattice ribs
    div = 44 if R >= 18 else 32
    end = ystart + count * step

    def pt(i, y, d=0):
        a = i * pi / div
        return point(center + (R + d) * cos(a), y, z0 + (R + d) * sin(a), axis)

    for i in range(div + 1):
        beam(
            white if i % 4 == 0 else light,
            pt(i, ystart),
            pt(i, end),
            0.087 if i % 4 == 0 else 0.045,
        )
        if i < div:
            quad(glass, pt(i, ystart), pt(i + 1, ystart), pt(i + 1, end), pt(i, end))
    for k in range(count + 1):
        y = ystart + k * step
        for i in range(div):
            beam(iron, pt(i, y), pt(i + 1, y), 0.175, 6)
            beam(white, pt(i, y, -1.02), pt(i + 1, y, -1.02), 0.093)
            beam(iron, pt(i, y), pt(i + 0.5, y, -1.02), 0.056)
            beam(iron, pt(i + 0.5, y, -1.02), pt(i + 1, y), 0.056)
            for j in range(1, 5):
                if k < count:
                    beam(light, pt(i, y + j * step / 5), pt(i + 1, y + j * step / 5), 0.028)
        for sign in (-1, 1):
            x = center + sign * R
            post(*point(x, y, z0, axis))
            if k < count:
                lattice(y + step / 2, x, z0 - 0.8, step, 1.32, 1 - axis, white)
                for z in [7.25, 14.65, z0 - 2.05]:
                    grid(iron, x, y + step * 0.5, z, 0.37, step, 0.29, axis)
                    grid(gold, x, y + step * 0.5, z + 0.14, 0.4, step, 0.065, axis)
                for dy in [0, step]:
                    line(iron, (x, y + dy, z0 - 4), (x, y + step * 0.5, z0 - 1.42), 0.105, axis)
        if k % 5 == 4:
            flush(name)
    for y in [ystart, end]:
        for i in range(div):
            a = pt(i, y)
            c = pt(i + 1, y)
            quad(glass, a, c, (c[0], c[1], z0), (a[0], a[1], z0))
        for i in range(-int(R) + 1, int(R)):
            h = sqrt(R * R - i * i)
            grid(
                white if i % 4 == 0 else light,
                center + i,
                y,
                z0 + h / 2,
                0.18 if i % 4 == 0 else 0.065,
                0.24,
                h,
                axis,
            )
        for i in range(0, int(R), 2):
            w = sqrt(R * R - i * i)
            grid(white, center, y, z0 + i, w * 2, 0.23, 0.1, axis)
        for j in (0, 0.35, 1.05):
            for i in range(div):
                beam(white, pt(i, y, j), pt(i + 1, y, j), 0.18)
        for j in range(1, 5):
            for i in range(div):
                beam(white, pt(i, y, -R + j * R / 5), pt(i + 1, y, -R + j * R / 5), 0.082)
        for i in range(1, div, 2):
            beam(white, pt(i, y, -R), pt(i, y), 0.065)
        if not axis or abs(y) > 25:
            facade(axis, center, y, 2 * R, z0, round(2 * R / 7.5), True)
    flush(name)


def facade(axis, c, y, w, h, num, ornate=False):
    step = w / num
    start = c - w / 2
    grid(glass, c, y, h / 2, w, 0.015, h, axis) if False else quad(
        glass,
        *[
            point(x, y, z, axis)
            for x, z in [(start, 0), (start + w, 0), (start + w, h), (start, h)]
        ],
    )
    for i in range(num * 6 + 1):
        x = start + i * step / 6
        grid(
            white if i % 6 == 0 else light,
            x,
            y,
            h / 2,
            0.31 if i % 6 == 0 else 0.061,
            0.41 if i % 6 == 0 else 0.11,
            h,
            axis,
        )
    for i in range(1, round(h / 1.85) + 1):
        grid(light, c, y, i * 1.85, w, 0.14, 0.083, axis)
    for i in range(0, round(h / 7.4) + 1):
        z = 7.4 * i
        grid(white, c, y, z, w, 0.69, 0.41, axis)
        grid(iron, c, y, z + 0.29, w, 0.65, 0.09, axis)
        if i > 0:
            for j in range(num):
                x = start + (j + 0.5) * step
                lattice(x, y, z - 0.86, step, 1.01, axis, white, 6)
                if ornate:
                    for sig in [-1, 1]:
                        line(white, (x + sig * step / 2, y, z - 3.5), (x, y, z - 1.4), 0.11, axis)
    grid(stone, c, y, 0.54, w, 0.62, 1.08, axis)


group("01  •  Barrel vaults and cast iron")
vault("Grand transept", 0, 21, 29.6, -67.5, 16, 7.5)
vault("Long nave", 1, 15, 22.2, -237, 29, 216 / 29)
vault("Long nave", 1, 15, 22.2, 21, 29, 216 / 29)
for sign in [-1, 1]:
    vault("End transept", 0, 13.5, 22.2, -52.5, 13, 7.5, sign * 213)
group("02  •  Ridge and furrow galleries")
for sign in (-1, 1):
    for side in (-1, 1):
        for x0, x1 in [(21, 199.5), (226.5, 237)]:
            x = (x0 + x1) * sign / 2
            w = x1 - x0
            for k in range(2):
                y0 = 15 + 15 * k
                y1 = y0 + 15
                z = 22.2 - 7.4 * k
                if k == 0:
                    pass
                facade(0, x, side * y1, w, z - 7.4, round(w / 7.5))
                for j in range(10):
                    a = side * (y0 + j * 1.5)
                    c = side * (y0 + (j + 1) * 1.5)
                    h = z - 7.4
                    quad(
                        glass,
                        (x - w / 2, a, h),
                        (x + w / 2, a, h),
                        (x + w / 2, c, h),
                        (x - w / 2, c, h),
                    )
                    box(light, x, a, h, w, 0.09, 0.15)
                for j in range(int(w) + 1):
                    box(light, x - w / 2 + j, side * (y0 + 7.5), z - 7.4, 0.06, 15, 0.08)
                for j in range(round(w / 7.5)):
                    xx = sign * (x0 + j * 7.5)
                    box(iron, xx, side * (y0 + 7.5), z - 7.4, 0.32, 15, 0.46)
                    post(xx, side * y1, z - 7.4)
            flush("Side gallery")
for xx in (-21, 21):
    for y in (-41.25, 33.75):
        facade(1, y, xx, 52.5 if y < 0 else 37.5, 29.6, 7 if y < 0 else 5)
flush("Clerestory")
print("structural", flush=True)


def run_pass(filename):
    with open(filename, encoding="utf-8") as stream:
        exec(compile(stream.read(), filename, "exec"), globals())


run_pass("interiors.py")
if not ARCHITECTURE_ONLY:
    for script in (
        "decor.py",
        "gardens.py",
        "updates.py",
        "people.py",
        "living.py",
        "finaldetail.py",
        "cascade.py",
    ):
        run_pass(script)

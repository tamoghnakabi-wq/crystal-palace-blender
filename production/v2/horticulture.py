"""Period planting re-created from measured fronds and licensed plant scans."""

from forms import *
import json


def gltfdata(name):
    # Static Poly Haven scans, indexed triangles in Blender's Z-up coordinates.
    path = here / "resources" / name
    data = json.load(open(path / (name + "_1k.gltf")))
    blobs = [(path / x["uri"]).read_bytes() for x in data["buffers"]]

    def read(i):
        ac = data["accessors"][i]
        bounds = data["bufferViews"][ac["bufferView"]]
        n = ac["count"]
        k = {"VEC3": 3, "VEC2": 2, "SCALAR": 1}[ac["type"]]
        dt = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[ac["componentType"]]
        offset = bounds.get("byteOffset", 0) + ac.get("byteOffset", 0)
        raw = blobs[bounds["buffer"]]
        if bounds.get("byteStride"):
            item = np.dtype(dt).itemsize
            return np.ndarray(
                [n, k], dtype=dt, buffer=raw, offset=offset, strides=[bounds["byteStride"], item]
            )
        return np.frombuffer(raw, dtype=dt, count=k * n, offset=offset).reshape(n, k)

    for nd in data["nodes"]:
        if "mesh" not in nd:
            continue
        trans = vec(nd.get("translation", (0, 0, 0))) @ C.T
        q = nd.get("rotation", [0, 0, 0, 1])
        rot = vec(Quaternion((q[3], *q[:3])).to_matrix())
        for part in data["meshes"][nd["mesh"]]["primitives"]:
            attr = part["attributes"]
            v = read(attr["POSITION"])
            v = (v * vec(nd.get("scale", (1.0, 1.0, 1.0)))) @ rot.T @ C.T
            f = read(part["indices"]).reshape(-1, 3).astype("i")
            uv = read(attr["TEXCOORD_0"]).copy()
            uv[:, 1] = 1.0 - uv[:, 1]
            yield v, f, uv, trans, data["materials"][part["material"]]["name"]


def zrot(a):
    return np.array([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1.0]])


def orient(x, y, z=0):
    return vec(Matrix.Rotation(z, 3, "Z") @ Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X"))


class Bouquet:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.uv = []
        self.mats = {}
        self.ids = []
        self.n = 0

    def add(self, ma, v, f, uv, offset=0.0, rotate=None, scale=1.0):
        v = v * scale
        if rotate is not None:
            v = v @ rotate.T
        v = v + offset
        self.vertices.append(v)
        self.faces.append(f + self.n)
        self.n += len(v)
        self.uv.append(uv[f])
        self.ids.append(np.full(len(f), self.mats.setdefault(ma, len(self.mats)), "i"))

    def plant(self, plant, at, w, angle=0.0, height=None, tilt=0.0, bank=0.0):
        ma, v, f, uv = plant
        sz = w if height is None else (w, w, height / max(np.max(v[:, 2]), 0.035))
        self.add(ma, v, f, uv, at, orient(bank, tilt, angle), sz)

    def mesh(self, title):
        vs = np.concatenate(self.vertices)
        fs = np.concatenate(self.faces)
        uv = np.concatenate(self.uv)
        ms = list(self.mats.keys())
        me = arraymesh(title, vs, fs, ms[0], uv)
        for m in ms[1:]:
            me.materials.append(m)
        if len(ms) > 1:
            me.polygons.foreach_set("material_index", np.concatenate(self.ids))
        return me


@lru_cache(None)
def leaves(name):
    m, t, bs = basic("Botany | " + name)
    p = "resources/" + name
    c = diffusemap(t, p + "_Diffuse.jpg")
    normal = diffusemap(t, p + "_nor_gl.jpg", nc=True)
    n = node(t, "NormalMap")
    plug(t, n, "Strength", 0.616)
    plug(t, n, "Color", normal)
    alpha = diffusemap(t, p + "_alpha.png", nc=True)
    random0 = node(t, "ObjectInfo").outputs["Random"]
    hue = node(t, "HueSaturation")
    plug(t, hue, "Color", c)
    plug(t, hue, "Hue", val(t, random0, 0.049, 0.482))
    plug(t, hue, "Saturation", 0.858)
    color = hue.outputs[0]
    if name == "flower_gazania":
        # Selectively dye the warm outer petals, leaving the pollen heads and foliage alone.
        red, green, blue = [part(t, c, k) for k in range(3)]
        tone = shade(t, "b74230", "ffcd7c", ramps(t, random0, 0.16, 0.56))
        tone = shade(t, tone, "fff4d8", ramps(t, random0, 0.61, 0.86))
        mask = ramps(t, calc(t, "SUBTRACT", red, green), 0.056, 0.24)
        color = shade(t, color, mult(t, tone, val(t, red, 1.16, 0.11)), mask)
    if name == "fern_02":
        color = mult(t, color, (0.736, 0.882, 0.914, 1))
    if name in ("shrub_03", "shrub_01"):
        color = mult(t, color, (0.568, 0.757, 0.813, 1))
    gl = node(t, "NewGeometry")
    # A little transmission at grazing angles keeps the canopy from going to black.
    color = mult(t, color, val(t, random0, 0.457, 0.747))
    factor = calc(t, "GREATER_THAN", alpha, 0.465 if name != "fern_02" else 0.337)
    plug(t, bs, "Alpha", factor)
    plug(t, bs, "Base Color", color)
    plug(t, bs, "Normal", n.outputs[0])
    plug(t, bs, "Specular IOR Level", 0.261)
    plug(t, bs, "Roughness", 0.566)
    plug(t, bs, "Emission Color", color)
    plug(t, bs, "Emission Strength", val(t, gl.outputs["Backfacing"], 0.186, 0.098))
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "DITHERED"
    layout(t)
    return m


@lru_cache(None)
def cuttings(name):
    res = []
    for v, f, uv, trans, ma in gltfdata(name):
        lo = v.min(0)
        hi = v.max(0)
        size = hi - lo
        mid = (lo + hi) * 0.5
        if name != "shrub_01":
            base = v[v[:, 2] < np.quantile(v[:, 2], 0.079) + 0.0004]
            mid[:2] = np.median(base, axis=0)[:2] * 0.83
            mid[:2] = np.clip(mid[:2], -0.15 * size[:2], 0.15 * size[:2])
        mid[2] = lo[2] * 0.63
        v = (v - mid) / max(size[:2])
        res.append([leaves(name), v, f, uv])
    return res


def arrange(seed, detail):
    r = random.Random(8932 + seed * 28)
    u = r.uniform
    c = Bouquet()
    fern = cuttings("fern_02")
    shrub = cuttings("shrub_03")
    asters = cuttings("flower_gazania")
    pinks = cuttings("periwinkle_plant")
    # Feathery trailing foliage, wiry upright stems and small drifts of colour.
    for j in range(5 if detail else 3):
        a = u(-0.35, 0.35) + tau * j / (5 if detail else 3)
        d = u(0.163, 0.346)
        w = u(0.738, 1.046)
        c.plant(
            r.choice(fern),
            [d * cos(a), d * sin(a), 1.159],
            w,
            a + u(-0.61, 0.61),
            u(0.341, 0.507),
            u(0.09, 0.61),
        )
    for j in range(3 if detail else 2):
        a = j * 2.4 + seed
        d = u(0.083, 0.246)
        c.plant(
            r.choice(shrub),
            [d * cos(a), d * sin(a), 1.132],
            u(0.234, 0.398),
            a,
            u(0.394, 0.608),
            u(0, 0.41),
        )
    for j in range(5 if detail else 2):
        a = 2.4 * j + seed * 0.435
        d = u(0.11, 0.433)
        c.plant(
            r.choice(pinks[:4] if detail else pinks[:2]),
            [d * cos(a), d * sin(a), 1.137],
            u(0.195, 0.486),
            a,
            u(0.379, 0.611),
            u(0.0, 0.51),
        )
    if detail and seed % 2 != 1:
        c.plant(
            cuttings("flower_heliophila")[-1], [0, 0, 1.152], 0.95, -1.15 + seed, u(0.476, 0.735)
        )
    for j in range(34 if detail else 18):
        t = j / (34.0 if detail else 18.0)
        a = 2.4 * j + u(-0.39, 0.39)
        d = 0.491 * sqrt(t)
        scale = u(0.251, 0.458) * (1.17 if not detail else 1.0)
        base = u(1.155, 1.197)
        v = r.choice(asters if detail else asters[:4])
        # Some rosettes bend out over the lip.
        c.plant(
            v,
            [d * cos(a), d * sin(a), base],
            scale,
            a,
            u(0.318, 0.562) - 0.138 * t + 0.091 * (1 - t),
            u(-0.13, 0.34) + 0.47 * t,
        )
    return c.mesh("Conservatory • basket %02d" % seed)


def mineral(name, c0, c1, rough=0.63, scale=6):
    m, t, bs = basic(name)
    p = node(t, "NewGeometry").outputs["Position"]
    d = noise(t, p, scale, 4.1)
    grain = noise(t, p, scale * 14, 2.2)
    c = shade(t, c0, c1, ramps(t, d, 0.223, 0.791))
    c = mult(t, c, val(t, grain, 0.55, 0.732))
    c = mult(t, c, val(t, ao(t, 0.251), 0.524, 0.476))
    plug(t, bs, "Base Color", c)
    plug(t, bs, "Roughness", val(t, d, 0.26, rough - 0.128))
    plug(t, bs, "Emission Color", c)
    plug(t, bs, "Emission Strength", 0.048)
    plug(t, bs, "Normal", bump(t, grain, 0.366, 0.0077, bump(t, d, 0.31, 0.0192)))
    layout(t)
    return m


def urns(indoors, terraces):
    r = random.Random(82403)
    u = r.uniform
    rich = [arrange(i, True) for i in range(5)]
    simple = [arrange(i, False) for i in range(5, 10)]
    earth = mineral("Compost", "211a15", "534335", 0.864, 15.6)
    stone = mineral("Fluted limestone", "91806c", "ddcfad", 0.58, 3.16)
    g = Geo()
    g.lathe(
        earth,
        0,
        0,
        1.15,
        [(-0.041, 0.491), (0.012, 0.49), (0.033, 0.394), (0.056, 0.26), (0.07, 0.001)],
        32,
    )
    g.lathe(
        stone,
        0,
        0,
        0,
        [
            (0.018, 0.353),
            (0.036, 0.377),
            (0.096, 0.377),
            (0.105, 0.36),
            (0.127, 0.36),
            (0.147, 0.35),
            (0.176, 0.231),
            (0.205, 0.229),
            (0.217, 0.191),
            (0.354, 0.183),
            (0.432, 0.151),
            (0.469, 0.182),
            (0.543, 0.202),
            (0.589, 0.291),
            (0.622, 0.39),
        ],
        48,
    )
    g.lathe(
        stone,
        0,
        0,
        0,
        [
            (0.608, 0.366),
            (0.655, 0.42),
            (0.712, 0.471),
            (0.829, 0.54),
            (0.922, 0.566),
            (1.024, 0.575),
            (1.078, 0.573),
        ],
        96,
        24,
        0.027,
    )
    g.lathe(
        stone,
        0,
        0,
        0,
        [
            (1.044, 0.559),
            (1.058, 0.582),
            (1.081, 0.593),
            (1.087, 0.611),
            (1.093, 0.613),
            (1.104, 0.591),
            (1.12, 0.617),
            (1.132, 0.627),
            (1.164, 0.629),
            (1.196, 0.614),
            (1.201, 0.533),
            (1.182, 0.489),
            (1.153, 0.488),
        ],
        64,
    )
    for a in unitring(32):
        g.ball(stone, 0.588 * cos(a), 0.588 * sin(a), 1.104, 0.0184, 6)
    urn = g.mesh("Wedgwood • acanthus and astragal")

    def grow(x, y, z, scale, hero=False, garden=False):
        if y == -16.3 or y == 16.3:
            z = 7.446
        location = (x, y, z)
        col = terraces if garden else indoors
        place(col, urn, location, 0, scale)
        place(
            col,
            r.choice(rich if hero else simple),
            location,
            u(0, tau),
            (scale * u(0.933, 1.041), scale * u(0.959, 1.047), scale),
        )

    for side in (-1, 1):
        for k in range(14):
            for d in (-2.24, 2.24):
                x = 29 + 10 * k + d
                grow(x, side * 16.3, 7.51, 0.84, side == -1 and 43.0 < x < 95.0)
        for i in range(7):
            grow(20.83 * side, -63.75 + 7.5 * i, 7.47, 0.98, i > 2)
        for i in range(5):
            grow(20.83 * side, 18.75 + i * 7.5, 7.47, 0.98, i < 2)
        for sign in (-1, 1):
            for i in range(1, 23, 2):
                grow(sign * (24.75 + i * 7.5), side * 14.95, 7.46, 0.75, sign > 0 and 3 <= i <= 13)
            for i in range(12):
                for d in (-2.25, 2.25):
                    grow(sign * (29.0 + 15.0 * i) + d, side * 10.1, 0.0, 1.0, sign > 0 and i <= 4)
        for i in range(13):
            for y, z in [(-91.31, 1.2), (-125.31, -2.94)]:
                grow(side * (16.0 + i * 18), y, z, 1.16, False, True)
        for x in (26.0, 35.0, 44.0, 53.0, 62.0):
            for dx in (-3.0, 3.0):
                grow(x * side + dx, -58.0, 0.0, 1.82, False, True)
    return earth, stone


def prep():
    indoors = collection("15  •  The palm house")
    terraces = collection("16  •  On the terraces")
    obsolete = [
        o for o in list(D.objects) if o.name.startswith(("Garden pansies", "tree_small_02_LOD0"))
    ]
    if obsolete:
        D.batch_remove(obsolete)
    unique = set()
    for o in list(D.objects):
        if (
            o.name.startswith(
                (
                    "Parterre",
                    "Balcony fittings",
                    "Transept loggia",
                    "Upper garden",
                    "Balusters",
                    "Italian garden",
                    "Topiary",
                    "Loggia",
                )
            )
            and o.data not in unique
        ):
            cleanfaces(o.data, ["Foliage", "Petals"])
            unique.add(o.data)
    return indoors, terraces


def flowers(s, ext):
    start = time.time()
    inside, terraces = prep()
    earth, stone = urns(inside, terraces)
    terraces.hide_render = not ext
    print("Gardening", round(time.time() - start, 2), flush=True)
    return inside, terraces, earth, stone

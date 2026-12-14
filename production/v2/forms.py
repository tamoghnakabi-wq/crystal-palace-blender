"""Reusable geometry for the conservatory, its fittings and landscape."""

from lumiere import *
import bmesh
from functools import lru_cache
from collections import defaultdict

vec = lambda a: np.asarray(a, dtype=float)


def place(col, me, loc=(0, 0, 0), spin=0.0, scale=1.0, name=None, animated=False):
    obj = object3(name or me.name, col, me)
    obj.location = loc
    obj.rotation_euler.z = spin
    obj.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    if not animated:
        obj.cycles.use_deform_motion = False
    return obj


def cleanfaces(me, remove):
    if not remove:
        return
    idx = np.flatnonzero([m.name.startswith(tuple(remove)) for m in me.materials])
    if not len(idx):
        return
    mesh = bmesh.new()
    mesh.from_mesh(me)
    bad = set(idx.tolist())
    doomed = [f for f in mesh.faces if f.material_index in bad]
    bmesh.ops.delete(mesh, geom=doomed, context="FACES")
    mesh.to_mesh(me)
    mesh.free()
    me.update()


@lru_cache(None)
def unitring(n):
    return np.arange(n, dtype=float) * tau / n


@lru_cache(None)
def strips(n, h, wrap=True):
    v = np.arange(n)
    a = v[None, :] + n * np.arange(h - 1)[:, None]
    c = a - v + (v + 1) % n
    f = np.stack([a, c, c + n, a + n], -1)
    return f.reshape(-1, 4) if wrap else f[:, :-1].reshape(-1, 4)


def unit(a):
    return a / np.maximum(1.0e-12, np.linalg.norm(a, axis=-1, keepdims=True))


def sweep(path, r, n, elliptic=1):
    path = vec(path)
    axis = unit(np.gradient(path, axis=0))
    normal = unit(np.cross(axis[0], [0, 0, 1] if abs(axis[0, 2]) < 0.9 else [1, 0, 0]))
    ring = unitring(n)
    radii = np.broadcast_to(r, (len(path),))
    vs = []
    for p, d, w in zip(path, axis, radii):
        v = unit(np.cross(d, normal))
        u = np.cross(v, d)
        normal = u
        vs.append(p + w * (np.cos(ring)[:, None] * u + elliptic * np.sin(ring)[:, None] * v))
    return np.asarray(vs)


class Geo:
    def __init__(self):
        self.v = []
        self.f = []
        self.smooth = []
        self.mat = []
        self.ms = {}
        self.c = 0

    def add(self, material, vs, faces, smooth=True):
        if isinstance(material, str):
            material = D.materials[material]
        vs = np.asarray(vs, "f").reshape(-1, 3)
        fs = np.asarray(faces, "i").reshape(-1, 4)
        if len(fs) == 0:
            return
        self.v.append(vs)
        self.f.append(fs + self.c)
        self.smooth.append(np.full(len(fs), smooth, bool))
        self.mat.append(np.full(len(fs), self.ms.setdefault(material, len(self.ms)), dtype="i"))
        self.c += len(vs)

    def rows(self, ma, v, smooth=True, wrap=True, reverse=False):
        v = np.asarray(v)
        s, n = v.shape[:2]
        idx = strips(n, s, wrap)
        self.add(ma, v, idx[:, ::-1] if reverse else idx, smooth)

    def box(self, ma, x, y, z, w, d, h):
        v = np.array(
            [
                [-1, -1, -1],
                [1, -1, -1],
                [1, 1, -1],
                [-1, 1, -1],
                [-1, -1, 1],
                [1, -1, 1],
                [1, 1, 1],
                [-1, 1, 1],
            ]
        ) * [0.5 * w, 0.5 * d, 0.5 * h] + [x, y, z]
        self.add(
            ma,
            v,
            [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]],
            False,
        )

    def lathe(self, ma, x, y, z, rings, n=32, flutes=0, amount=0.036):
        a = unitring(n)
        c, s = np.cos(a), np.sin(a)
        r = np.array(rings)[:, 1:2]
        if flutes:
            r = r * (1.0 + amount * np.cos(flutes * a))
        zs = np.array(rings)[:, 0:1] + z
        v = np.stack([x + c * r, y + s * r, np.broadcast_to(zs, (len(r), n))], -1)
        self.rows(ma, v)

    def ball(self, ma, x, y, z, r, n=9, d=None, h=None):
        a = unitring(n)
        t = np.linspace(-pi / 2 + 0.001, pi / 2 - 0.001, max(5, n // 2))[:, None]
        v = np.stack(
            [
                x + np.cos(a) * r * np.cos(t),
                y + np.sin(a) * (d or r) * np.cos(t),
                z + (h or r) * np.sin(t) * np.ones(n),
            ],
            -1,
        )
        self.rows(ma, v)

    def beam(self, ma, p, q, r, n=6, r1=None):
        p = vec(p)
        q = vec(q)
        a = unit(q - p)
        u = unit(np.cross(a, [0, 0, 1] if abs(a[2]) < 0.932 else [0, 1, 0]))
        v = np.cross(a, u)
        a = unitring(n)
        ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v
        self.rows(ma, [p + r * ring, q + (r1 or r) * ring])

    def curve(self, ma, path, r, n=5, shape=1.0):
        self.rows(ma, sweep(path, r, n, shape))

    def mesh(self, name):
        me = D.meshes.new(name)
        v = np.concatenate(self.v).astype("f")
        f = np.concatenate(self.f)
        me.vertices.add(len(v))
        me.vertices.foreach_set("co", v.ravel())
        me.loops.add(f.size)
        me.loops.foreach_set("vertex_index", np.ascontiguousarray(f, "i").ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype="i"))
        for ma in self.ms:
            me.materials.append(ma)
        me.polygons.foreach_set("material_index", np.concatenate(self.mat))
        me.polygons.foreach_set("use_smooth", np.concatenate(self.smooth))
        me.update()
        return me

    def flush(self, col, name, *args):
        me = self.mesh(name)
        self.__init__()
        return place(col, me, *args)


def arraymesh(name, vs, faces, ma, uv=None, smooth=True):
    me = D.meshes.new(name)
    v = np.asarray(vs, dtype="f")
    f = np.asarray(faces, dtype="i")
    n = f.shape[-1]
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.ascontiguousarray(v).ravel())
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", np.ascontiguousarray(f).ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, n, dtype="i"))
    me.polygons.foreach_set("use_smooth", np.full(len(f), smooth, bool))
    me.materials.append(ma)
    me.update()
    if uv is not None:
        layer = me.uv_layers.new(name="Atlas")
        layer.data.foreach_set("uv", np.ascontiguousarray(uv, dtype="f").ravel())
    return me

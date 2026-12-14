# bringing out interior structure
group("07  •  Upper screens")
for sign in [-1, 1]:
    for side in [-1, 1]:
        a, c = sign * 21, sign * 199.5
        y = side * 15
        w = abs(c - a)
        quad(glass, (a, y, 14.8), (c, y, 14.8), (c, y, 22.2), (a, y, 22.2))
        for i in range(145):
            box(
                white if i % 6 == 0 else light,
                a + (c - a) * i / 144,
                y,
                18.5,
                0.12 if i % 6 == 0 else 0.062,
                0.12,
                7.4,
            )
        for i in range(5):
            box(light, (a + c) * 0.5, y, 14.8 + i * 1.85, w, 0.13, 0.12)
        box(white, (a + c) * 0.5, y, 14.86, w, 0.56, 0.32)
        box(white, (a + c) * 0.5, y, 22.25, w, 0.58, 0.32)
        for i in range(24):
            x = sign * (24.75 + i * 7.5)
            yy = side * 30
            box(green, x, yy, 8.82, 7.51, 0.58, 2.58)
            box(white, x, yy, 10.21, 7.51, 0.7, 0.25)
            for dx in [-2.5, 0, 2.5]:
                box(dark, x + dx, yy - side * 0.32, 8.82, 2.12, 0.13, 2.11)
            yout = side * 45
            box(white, x, yout, 7.48, 7.5, 0.86, 0.28)
            for dx in [-2.5, 0, 2.5]:
                box(green, x + dx, yout, 1.81, 2.43, 0.8, 3.42)
                box(iron, x + dx, yout + side * 0.445, 1.81, 2.1, 0.14, 2.91)
                box(white, x + dx - 1.22, yout, 3.61, 0.19, 1.02, 7.27)
        flush("Spandrels")
for x in [-21, 21]:
    for i in range(4):
        box(white, x, -56.25, 7.4 * i, 1.02, 22.5, 0.47)
        for j in range(3):
            lattice(-48.75 - j * 7.5, x, 7.4 * i + 0.78, 7.5, 1.26, 1, white)
for i in range(4):
    for j in range(6):
        x = -17.5 + 7 * j
        for d in [-1, 1]:
            beam(
                white,
                (x + d * 3.45, -68.05, 7.4 * i + 3.16),
                (x, -68.05, 7.4 * (i + 1) - 0.58),
                0.15,
                6,
            )
        box(white, x, -67.98, 7.4 * (i + 1), 7, 0.95, 0.44)
        if i > 0:
            box(white, x, -67.94, 7.4 * i + 3.58, 0.16, 0.38, 7.4)
for x in [-21, 21]:
    for i in range(5):
        box(white, x, -68, 7.4 * i, 4.21, 4.11, 0.6)
for xx in [-1, 1]:
    box(stone, xx * 122, -49, -0.17, 201, 7.9, 0.44)
    for x in range(22, 242, 6):
        x *= xx
        for y, z in [(-91.8, -4.14), (-125.8, -7.94)]:
            box(trim, x, y, z + 1.88, 0.82, 0.8, 3.87)
            box(stone, x, y, z + 0.22, 1.23, 1.05, 0.46)
            box(trim, x, y, z + 3.6, 1.23, 1.05, 0.33)
            box(stone, x + 3 * xx, y, z + 0.4, 6, 0.46, 0.27)
            arch(x + 3 * xx, y + 0.34, z + 1.43, 2.61, 0)
flush("Facade ornament")
# layered woodland to the horizon
for k in range(0):
    y = 440 + 90 * k
    for i in range(28):
        x = -720 + 55 * i
        ball(leaf[1 if k % 2 == 0 else 0], x, y, -15, 78, U(36, 75), 10)
flush("Far hills")


def tree(k):
    b.ops.import_scene.gltf(filepath=os.path.abspath(k + "/" + k + "_1k.gltf"))
    ob = next(o for o in b.context.selected_objects if o.type == "MESH")
    ob.data.transform(ob.matrix_world)
    ob.matrix_world = M.Identity(4)
    for m in ob.data.materials:
        t = m.node_tree
        n = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
        tex = n.inputs["Base Color"].links[0].from_socket
        dif = N(t, "BsdfDiffuse")
        plug(t, dif, 0, tex)
        em = N(t, "Emission")
        plug(t, em, 0, tex)
        plug(t, em, 1, 0.185)
        m.cycles.emission_sampling = "NONE"
        combine(t, dif, em, next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"))
    return ob


tree1 = tree("tree_small_02")
for i in range(78):
    x = pick([-1, 1]) * U(28, 270)
    copy(tree1, x, U(56, 89), -8, U(-pi, pi), U(2.6, 5.6))
for sign in [-1, 1]:
    for x in range(38, 252, 19):
        copy(tree1, x * sign, U(-146, -138), -8, U(-pi, pi), U(1.9, 3.65))
    for x in range(53, 233, 34):
        copy(tree1, x * sign, -71, 0, U(-pi, pi), U(1, 1.76))
b.data.objects.remove(tree1, do_unlink=True)

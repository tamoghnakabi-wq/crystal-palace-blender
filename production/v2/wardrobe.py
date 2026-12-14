import os, sys, json, itertools

sys.path.insert(0, os.getcwd())
from cast import *

b.ops.wm.read_factory_settings(use_empty=True)
b.context.preferences.filepaths.save_version = 0
col = b.context.scene.collection
actors = json.load(open("blocking.json"))
needed = {}
for p in actors:
    needed.setdefault(p["costume"], set()).add(p["detail"])
print(len(needed), "looks", sum(map(len, needed.values())), "distances", flush=True)
rates = (0.046, 0.125, 0.318, 1.0)
total = 0
clock = time.time()
for idx, (costume, sizes) in enumerate(sorted(needed.items())):
    path = "wardrobe/" + costume + ".npz"
    ob = mesh(path, costume, col)
    for j in sorted(sizes):
        if j == 3:
            target = ob
        else:
            target = ob.copy()
            target.data = ob.data.copy()
            col.objects.link(target)
            b.context.view_layer.objects.active = target
            d = target.modifiers.new("Distance • retain silhouette", "DECIMATE")
            d.ratio = rates[j]
            b.ops.object.modifier_apply(modifier=d.name)
        target.name = target.data.name = costume + " • " + str(j)
        target["detail_level"] = j
        total += len(target.data.polygons)
    if 3 not in sizes:
        D.objects.remove(ob, do_unlink=True)
    if idx % 4 == 0:
        print("Made", idx + 1, total, round(time.time() - clock, 2), flush=True)
b.data.orphans_purge(do_recursive=True)
b.ops.file.pack_all()
print(
    "Fitted",
    len(D.objects),
    len(D.materials),
    "Total faces",
    total,
    "time",
    round(time.time() - clock, 2),
    flush=True,
)
b.ops.wm.save_as_mainfile(filepath=str(here / "Atelier.blend"), compress=True)

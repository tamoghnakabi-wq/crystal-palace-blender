import sys, os

sys.path.insert(0, os.getcwd())
from theatre import *

b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
s.frame_start = 1
s.frame_end = 1440
s.render.fps = 24
deploy(s)
for f in (1, 192, 193, 490, 625, 734, 955, 1068, 1418):
    visibility(s, f)
s.frame_set(1)
b.context.preferences.filepaths.save_version = 0
b.data.orphans_purge(do_recursive=True)
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=str(here / "Company.blend"), compress=True)

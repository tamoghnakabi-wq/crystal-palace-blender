from PIL import Image, ImageStat
import sys

im = Image.open(sys.argv[1])
assert im.size == (3840, 2160)
im.draft("L", (480, 270))
im = im.convert("L")
stat = ImageStat.Stat(im)
print(stat.mean[0], stat.stddev[0], *im.resize((9, 6), Image.Resampling.BOX).get_flattened_data())

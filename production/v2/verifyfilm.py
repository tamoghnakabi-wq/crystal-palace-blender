import numpy as np, subprocess, os, sys, json
from PIL import Image

name = sys.argv[1]
f = "../../outputs/Crystal-Palace-MotionBricks-" + name + ".mp4"
s = json.loads(
    subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=width,height,duration,r_frame_rate,nb_frames,codec_name,sample_rate,channels,color_space:format=duration,size",
            "-of",
            "json",
            f,
        ]
    )
)
print(s, flush=True)
v, a = s["streams"]
assert (v["width"], v["height"]) == ((3840, 2160) if name == "4K" else (1920, 1080))
assert int(v["nb_frames"]) == 1440 and float(v["duration"]) == 60 and v["r_frame_rate"] == "24/1"
assert float(a["duration"]) >= 59.98 and int(a["sample_rate"]) == 48000 and a["channels"] == 2
p = subprocess.run(
    [
        "ffmpeg",
        "-xerror",
        "-v",
        "error",
        "-threads",
        "5",
        "-i",
        f,
        "-map",
        "0:v:0",
        "-vf",
        "scale=192:108:flags=area,format=gray",
        "-f",
        "rawvideo",
        "pipe:1",
        "-map",
        "0:a:0",
        "-f",
        "null",
        "-",
    ],
    stdout=subprocess.PIPE,
    check=True,
)
frames = np.frombuffer(p.stdout, "u1").reshape(-1, 108, 192).astype("f")
assert len(frames) == 1440
br = frames.mean((1, 2))
dif = np.abs(frames[1:] - frames[:-1]).mean((1, 2))
print(
    "Transitions",
    np.argsort(dif)[-7:] + 2,
    "Large brightness changes outside fades",
    np.where(abs(np.diff(br[18:1400])) > 4)[0] + 20,
    "Hold frames",
    np.where(dif < 0.125)[0] + 2,
)
print("Final fade", br[-10:])
np.savetxt(
    "delivery-" + name + ".tsv",
    np.column_stack((np.arange(1, 1441), br, np.r_[0, dif])),
    fmt="%.4f",
)
if name == "4K":
    shots = [90, 285, 466, 611, 772, 899, 1109, 1378]
    out = Image.new("RGB", (2248, 2556), (19, 20, 21))
    for i, k in enumerate(shots):
        rgb = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                str((k - 1) / 24),
                "-i",
                f,
                "-frames:v",
                "1",
                "-vf",
                "scale=1112:626:flags=lanczos",
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        im = Image.frombytes("RGB", (1112, 626), rgb)
        out.paste(im, (8 + 1120 * (i % 2), 10 + 637 * (i // 2)))
    out.save("../../outputs/Crystal-Palace-MotionBricks-Shots.jpg", quality=96, subsampling=0)
    out.resize((1040, 1183)).save("delivery.jpg", quality=95)

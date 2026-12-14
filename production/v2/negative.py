"""Build the director's scene or expose a range from a single reel. Always native 4K."""

import sys, os, shutil, subprocess, json, time, re
from pathlib import Path

sys.path.insert(0, os.getcwd())
from theatre import *
from optimisation import *
from foyer import *
from presence import *
from forms import *
from lens import *

args0 = sys.argv[sys.argv.index("--") + 1 :]
master = args0[0] == "master"
if master:
    shots = set(cuts)
else:
    shot = int(args0[0])
    shots = {shot}
    settings = json.loads(Path("reels.json").read_text())[str(shot)]
    samples, profile, mb = settings[:3]
    first, last = cuts[shot]
    exposures = list(range(first, last + 1))
    if len(args0) > 1:
        exposures = [
            u
            for item in args0[1:]
            for u in (list(range(*map(int, item.split(":")))) if ":" in item else [int(item)])
        ]
    assert all(first <= u <= last for u in exposures)
home = Path.cwd()
outdir = home.parent.parent / "outputs"
outdir.mkdir(exist_ok=True, parents=True)
plates = home / "frames"
plates.mkdir(exist_ok=True)


def status(*args):
    line = " ".join(map(str, [time.strftime("%Y-%m-%d %H:%M:%S"), *args]))
    print(line, flush=True)
    with (home / "master.log").open("a") as o:
        o.write(line + "\n")


def dest(f):
    return plates / ("shot%04d.jpg" % f)


def usable(f):
    return dest(f).exists() and dest(f).stat().st_size > 220000


def power():
    try:
        txt = subprocess.check_output(["/usr/bin/pmset", "-g", "batt"], timeout=5, text=True)
        k = re.search(r"([0-9]+)%", txt)
        return int(k[1]) if k and "discharging" in txt else 101
    except Exception:
        return 101


def frame_stats(p):
    # One independent JPEG decode and a spatial exposure check. Abort before renaming corrupt output.
    result = subprocess.run(
        [str(home / ".venv/bin/python"), str(home / "framecheck.py"), str(p)],
        timeout=30,
        stdout=subprocess.PIPE,
        check=True,
    )
    return np.fromstring(result.stdout.decode(), sep=" ")


def stage_begin():
    s = open_scene()
    paint(s, 9)
    trajectory(s, 2)
    smooth_camera(s)
    loadcompany(s, None if master else shots)
    faces(s)
    thin(s, not bool(shots & {1, 8}))
    return s


if not master and all(usable(f) for f in exposures):
    status("Already exposed", shot, len(exposures))
else:
    s = stage_begin()
    exec(compile(Path("study_stage.py").read_text(), "study_stage.py", "exec"))
    focus(s)
    buffer_cuts(s)
    perspective(s)
    s.render.resolution_x = 3840
    s.render.resolution_y = 2160
    s.render.fps = 24
    s.render.fps_base = 1.0
    s.frame_start = 1
    s.frame_end = 1440
    s.cycles.use_animated_seed = False
    s.render.film_transparent = False
    s.render.image_settings.quality = 98
    s.render.image_settings.color_mode = "RGB"
    s.render.use_sequencer = False
    if master:
        exec(compile(Path("packfilm.py").read_text(), "packfilm.py", "exec"))
    else:
        select(s, shot)
        streamline(s, shot)
        economical(s, shot, profile)
        budget(s, shot)
        s.cycles.samples = samples
        if len(settings) > 3:
            s.cycles.denoising_quality = settings[3]
        if len(settings) > 4:
            s.cycles.use_auto_tile = bool(settings[4])
            if settings[4]:
                s.cycles.tile_size = settings[4]
        s.render.use_motion_blur = bool(mb)
        if Path("custom%s.py" % shot).is_file():
            exec(Path("custom%s.py" % shot).read_text())
        status(
            "Reel",
            shot,
            "settings",
            settings,
            "remaining",
            sum(not usable(f) for f in exposures),
            "frames",
        )
        previous = None
        lastf = -100
        for f in exposures:
            if usable(f):
                continue
            batt = power()
            if (
                (home / "hold.txt").exists()
                or batt < 12
                or shutil.disk_usage(home).free < 3_500_000_000
            ):
                status(
                    "Checkpoint",
                    f,
                    "battery",
                    batt,
                    "hold",
                    (home / "hold.txt").exists(),
                    "free",
                    shutil.disk_usage(home).free,
                )
                (home / "checkpoint.txt").write_text(str(f))
                break
            started = time.monotonic()
            s.frame_set(f)
            target = dest(f)
            writing = target.with_name(".exposing_%04d.jpg" % f)
            if previous is None or f != lastf + 1:
                previous = frame_stats(dest(f - 1)) if f > first and usable(f - 1) else None
            s.render.filepath = str(writing)
            success = False
            persist = s.render.use_persistent_data
            for take in range(2):
                b.ops.render.render(write_still=True)
                values = frame_stats(writing)
                change = abs(values[0] - previous[0]) if previous is not None else 0.0
                local = (
                    np.abs(values[2:] - previous[2:])
                    if previous is not None
                    else np.zeros_like(values[2:])
                )
                invalid = (
                    not 14.0 < values[0] < 231.0 or values[1] < 8 or writing.stat().st_size < 220000
                )
                flag = (
                    invalid
                    or change > 6.0
                    or np.median(local) > 7
                    or ((local > 22).sum() >= 7 and change > 3.0)
                )
                if flag:
                    status(
                        "Review",
                        f,
                        take,
                        values[0],
                        round(float(change), 3),
                        round(float(np.median(local)), 3),
                    )
                    if take == 0:
                        s.render.use_persistent_data = False
                        continue
                assert not invalid, (f, values[:2])
                success = True
                break
            assert success
            s.render.use_persistent_data = persist
            os.replace(writing, target)
            previous = values
            lastf = f
            status(
                "FRAME",
                "%04d" % f,
                round(time.monotonic() - started, 2),
                "sec",
                round(float(values[0]), 2),
                round(float(values[1]), 2),
                "luma",
                round(float(change), 2),
                "d",
                batt,
                "power",
            )
        else:
            status("Done", shot, exposures[0], exposures[-1])

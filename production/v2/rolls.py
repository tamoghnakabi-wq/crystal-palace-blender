"""Sequential Blender render subprocesses. Can resume based on the numbered frame files."""

import sys, os, subprocess, time, datetime, shutil, json, re
from pathlib import Path
from ensemble import cuts

base = Path(__file__).resolve().parent
os.chdir(base)


def battery():
    try:
        text = subprocess.check_output(["/usr/bin/pmset", "-g", "batt"], text=True, timeout=5)
        return int(re.search(r"(\d+)%", text)[1]) if "discharging" in text else 101
    except Exception:
        return 101


def say(*args):
    print(datetime.datetime.now().isoformat(timespec="seconds"), *args, flush=True)


def ready(shot):
    a, z = cuts[shot]
    return all((base / "frames" / ("shot%04d.jpg" % f)).is_file() for f in range(a, z + 1))


program = [
    os.getenv(
        "BLENDER",
        "/Applications/Blender.app/Contents/MacOS/Blender"
        if sys.platform == "darwin"
        else "blender",
    ),
    "-t",
    "7",
    "-b",
    "--factory-startup",
    "--disable-autoexec",
    "--python-exit-code",
    "1",
    "-P",
    "negative.py",
    "--",
]
order = [int(x) for x in sys.argv[1:]] or [3, 6, 4, 5, 2, 7, 8, 1]
for shot in order:
    failures = 0
    while not ready(shot):
        if Path("hold.txt").exists():
            say("Held by operator between plates", shot)
            sys.exit(0)
        if shutil.disk_usage(base).free < 3_500_000_000:
            say("Storage checkpoint", shot)
            sys.exit(2)
        if battery() < 12:
            say("Low battery. Frames saved at checkpoint. Waiting for power.", shot)
            while battery() < 15:
                if Path("hold.txt").exists():
                    sys.exit(0)
                time.sleep(60)
        checkpoint = Path("checkpoint.txt")
        if checkpoint.exists():
            checkpoint.replace("last_checkpoint.txt")
        say(
            "Camera",
            shot,
            "battery",
            battery(),
            "settings",
            json.load(open("reels.json"))[str(shot)],
        )
        with open("roll_%02d.log" % shot, "a") as o:
            rc = subprocess.call(program + [str(shot)], stdout=o, stderr=subprocess.STDOUT)
        if ready(shot):
            break
        if checkpoint.exists():
            continue
        failures += 1
        say("Unexpected exit", rc, "in shot", shot, failures)
        if failures >= 3:
            sys.exit(1)
    say("Finished reel", shot)
say("Queue complete", order)

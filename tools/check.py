"""Check the released production data with the standard library only."""

import csv
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
FILM = ROOT / "production" / "v2"
sys.path.insert(0, str(FILM))
from ensemble import allactors, cuts


def main():
    for folder in (ROOT / "production", ROOT / "tools"):
        for p in folder.rglob("*.py"):
            if any(part.startswith(".") for part in p.relative_to(folder).parts):
                continue
            compile(p.read_bytes(), str(p), "exec")
    rows = json.loads((FILM / "blocking.json").read_text())
    roles = {p["ident"]: p for p in rows}
    assert len(rows) == len(roles) == 677
    assert set(roles) == {p["ident"] for p in allactors()}
    frames = [f for a, b in cuts.values() for f in range(a, b + 1)]
    assert frames == list(range(1, 1441))
    settings = json.loads((FILM / "reels.json").read_text())
    assert set(map(int, settings)) == set(cuts)
    for p in rows:
        assert cuts[p["shot"]] == (p["a"], p["b"])
        assert p["path"] == f"performances/s{p['shot']:02d}_{p['ident']}.npz"
        assert p["detail"] in range(4)
    n = 0
    with (FILM / "field" / "contacts.tsv").open() as f:
        next(f)
        for ident, frame, seconds, pan, amp in csv.reader(f, delimiter="\t"):
            p = roles[int(ident)]
            assert p["a"] <= float(frame) <= p["b"] and 0 <= float(seconds) <= 60
            assert -1 <= float(pan) <= 1 and float(amp) >= 0
            n += 1
    assert n == 593
    counts = Counter(p["shot"] for p in rows)
    print("Shot   Frames    Seconds   Visitors   Samples")
    for shot, (a, b) in cuts.items():
        print(
            f"{shot:>3}  {a:>4}–{b:<4} {((b - a + 1) / 24):>7.1f} {counts[shot]:>9} {settings[str(shot)][0]:>9}"
        )
    print(f"Verified {len(frames)} frames, {len(roles)} performances and {n} footfalls.")


if __name__ == "__main__":
    main()

"""Blocking, motion preparation and reproducible wardrobe allocation."""

from pathlib import Path
import math as m, random, json, os, sys, time
from math import sin, cos, pi, tau, sqrt, atan2
from collections import Counter
from dataclasses import dataclass, asdict

cuts = {
    1: (1, 192),
    2: (193, 384),
    3: (385, 552),
    4: (553, 708),
    5: (709, 876),
    6: (877, 1032),
    7: (1033, 1200),
    8: (1201, 1440),
}
lenscentres = {
    1: (83, -205, 16),
    2: (125.77, 0.0, 8.9),
    3: (5.0, -47.0, 1.9),
    4: (71.0, -2.0, 3.02),
    5: (1.75, -9.3, 1.23),
    6: (83.0, -18.0, 9.0),
    7: (-16.0, -26.0, 11.0),
    8: (85.0, -144.0, 44.0),
}


class Director:
    def __init__(self, shot):
        self.n = shot
        self.cast = []
        self.r = random.Random(5527 + shot * 233)
        self.u = self.r.uniform
        self.pick = self.r.choice
        self.a, self.b = cuts[shot]
        self.duration = (self.b - self.a + 1) / 24
        self.half = self.duration / 2
        self.x, self.y, self.z = lenscentres[shot]
        self.men = list(range(22))
        self.women = list(range(20))
        self.r.shuffle(self.men)
        self.r.shuffle(self.women)
        self.take = 0

    def person(
        self,
        x,
        y,
        angle,
        kind="watch",
        speed=0,
        female=None,
        appearance=None,
        z=None,
        scale=None,
        side=None,
        id=None,
        hero=False,
        detail=None,
        offset=None,
        look=None,
        period=None,
    ):
        if female is None:
            female = self.r.random() > 0.51
        if kind in ("read", "rest", "listen"):
            female = False
        if kind == "handbag":
            female = True
        pool = self.women if female else self.men
        if appearance is None:
            appearance = pool.pop(0)
            pool.append(appearance)
        if z is None:
            z = -0.025 if self.n in (1, 8) else 7.474 if self.n == 6 else 0.0
        if id is None:
            id = self.n * 10000 + len(self.cast)
        if scale is None:
            scale = self.u(0.897, 0.983) if female else self.u(0.938, 1.045)
        if kind in ("rest", "listen", "read"):
            scale = self.u(0.978, 1.014)
            z += 0.003
        if kind in ("walk", "stroll") and female:
            if kind == "walk":
                kind = self.pick(["poise", "poise", "stroll", "handbag", "stroll"])
        elif kind == "walk":
            kind = "stroll"
        if not female and kind == "poise":
            kind = "folded"
        if speed and kind not in ("stroll", "poise", "handbag", "tea", "friend", "folded"):
            raise ValueError(kind)
        if z > 6:
            speed = min(speed, 1.22)
        if not speed and (kind in ("stroll", "poise")):
            raise ValueError(kind)
        if kind == "handbag":
            appearance = (
                self.pick([0, 2, 4, 6, 8, 10, 12, 14, 16, 18]) if appearance % 2 else appearance
            )
        dist = max(
            1.0, sqrt((x - self.x) ** 2 + (y - self.y) ** 2 + (z - self.z) ** 2) - speed * self.half
        )
        if detail is None:
            detail = (
                3
                if hero or (dist < 18 and self.n != 7) or (self.n == 7 and dist < 10)
                else 2
                if dist < 42.5
                else 1
                if dist < 77
                else 0
            )
        if self.n in (1, 8):
            detail = min(1, detail)
        # Background performances vary in pose spacing. Near passes keep every original frame.
        step = (
            1
            if detail == 3
            else 2
            if detail == 2 or (speed and detail == 1)
            else 3
            if detail == 1 or speed
            else 5
        )
        tag = (
            "bag"
            if kind == "handbag"
            else kind
            if kind in ("read", "study")
            else "seat"
            if kind in ("rest", "listen")
            else "promenade"
        )
        if tag == "read":
            appearance = self.pick([1, 3, 5, 7, 10, 16])
        if tag == "seat":
            appearance = self.pick([0, 4, 9, 11, 15, 17])
        if tag == "study":
            appearance = self.pick([3, 7, 10, 13, 16])
        if tag == "bag":
            appearance = self.pick([0, 4, 8, 10, 16, 18]) if not hero else appearance
        costume = ("F" if female else "M") + ("%02d" % appearance) + "_" + tag
        path = f"performances/s{self.n:02d}_{id}.npz"
        self.cast.append(
            dict(
                shot=self.n,
                a=self.a,
                b=self.b,
                ident=id,
                x=x,
                y=y,
                z=z,
                angle=angle,
                kind=kind,
                speed=speed,
                female=bool(female),
                appearance=appearance,
                scale=scale,
                side=side,
                hero=hero,
                detail=detail,
                step=step,
                prop=tag,
                costume=costume,
                path=path,
                offset=offset,
                look=look,
                period=period,
            )
        )
        return self.cast[-1]

    def pair(
        self,
        x,
        y,
        angle,
        speed=1.0,
        width=1.03,
        z=None,
        sex=None,
        lead=None,
        roles=None,
        appearance=None,
        scales=None,
        hero=False,
    ):
        if sex is None:
            sex = self.pick([(0, 1), (1, 0), (0, 1), (1, 0), (1, 1), (0, 0)])
        if lead is None:
            lead = self.u(-0.34, 0.28)
        if all(sex):
            width = max(width, 1.171)
        base = len(self.cast)
        for i in (0, 1):
            side = 2 * i - 1
            px, py = (
                x + side * 0.5 * (width * cos(angle) + lead * sin(angle)),
                y + side * 0.5 * (width * sin(angle) - lead * cos(angle)),
            )
            kind = roles[i] if roles else "walk"
            self.person(
                px,
                py,
                angle,
                kind,
                speed,
                female=sex[i],
                appearance=appearance[i] if appearance else None,
                z=z,
                scale=scales[i] if scales else None,
                side=-side,
                hero=hero,
            )
        for p in self.cast[base:]:
            p["family"] = self.cast[base]["ident"]

    def group(self, x, y, angle, n=2, z=None, sex=None, roles=None, rad=None, hero=False):
        if not sex:
            sex = self.pick([(0, 1, 0, 1), (1, 0, 0, 0), (1, 0, 1, 1), (0, 0, 1, 0), (1, 1, 0, 1)])
        radius = rad or self.u(0.633, 0.755) * ([1, 1, 1, 1.143, 1.32][n])
        if not roles:
            roles = [
                self.pick(["debate", "explain", "story", "greet", "friend", "tea"]),
                self.pick(["watch", "ponder", "marvel", "friend", "watch"]),
                self.pick(["watch", "friend", "tea"]),
                self.pick(["debate", "friend"]),
            ]
        base = len(self.cast)
        for i in range(n):
            a = angle + tau * i / n + self.u(-0.15, 0.147)
            u = radius * self.u(0.927, 1.067)
            x0 = x + u * cos(a)
            y0 = y + u * sin(a)
            side = self.pick([-1, 1])
            self.person(
                x0,
                y0,
                a - pi * 0.5 + self.u(-0.344, 0.327) - side * 0.155,
                roles[i],
                0,
                sex[i],
                z=z,
                side=side,
                hero=hero,
            )
        for p in self.cast[base:]:
            p["family"] = self.cast[base]["ident"]

    def sit(self, x, y, angle, who=None):
        if who is None:
            who = self.pick(
                [("read",), ("listen", "rest"), ("read", "rest"), ("rest",), ("rest", "listen")]
            )
        for i, gesture in enumerate(who):
            delta = (i - 0.5) * 1.226 if len(who) > 1 else self.u(-0.53, 0.64)
            px = x + delta * cos(angle) + 0.048 * sin(angle)
            py = y + delta * sin(angle) - 0.048 * cos(angle)
            self.person(px, py, angle + self.u(-0.124, 0.168), gesture, 0, False, side=1 - 2 * i)

    def balcony(self, x0, x1, side, wide=False):
        n = int((x1 - x0) / 10.9)
        for i in range(n):
            j = x0 + (i + self.u(0.145, 0.823)) * (x1 - x0) / n
            y0 = side * self.u(15.72, 16.1)
            z = 7.477
            a = (0 if side == 1 else pi) + self.u(-0.54, 0.62)
            self.person(
                j, y0, a, self.pick(["watch", "folded", "marvel", "ponder", "indicate"]), z=z
            )
            if self.r.random() > 0.49:
                self.person(j + 1.2, y0 + side * 0.14, a - 0.461, "friend", z=z)
        if wide:
            self.person(0.84 * x1 + 0.16 * x0, 18.6 * side, pi / 2, "walk", 1.112, z=7.477)
            self.pair(0.53 * x1 + 0.47 * x0, 18.76 * side, -pi / 2, 0.947, z=7.477)

    def side_prom(self, side, y0=-43, y1=0):
        for y in [-32.7, -21.9, -11.1]:
            if y0 < y < y1:
                self.sit(side * 10.15, y, -side * pi / 2)
        for i, y in enumerate([-37.73, -27.7, -16.68, -6.922, 4.17, 15, 27.7, 38.38]):
            if y0 < y < y1:
                if i % 5 == 3:
                    self.person(10.16 * side, y, -pi / 2 * side, "study")
                else:
                    self.group(
                        self.u(9.78, 10.43) * side, y, self.u(-1.820, 2.11), self.pick([2, 2, 3])
                    )
        if y0 < 0:
            for y in [-39.3, -32.62, -23.12, -18.1]:
                if y < y0 or y > y1:
                    continue
                self.person(
                    21.56 * side,
                    y,
                    -side * 1.57 + self.u(-0.48, 0.48),
                    self.pick(["watch", "marvel", "indicate", "study"]),
                    z=7.48,
                )
                if y == -32.62 or y == -18.1:
                    self.person(
                        21.64 * side, y + 1.04, -1.57 * side + self.u(-0.43, 0.43), "friend", z=7.48
                    )

    def north(self, count=1):
        for side in [-1, 1]:
            for j in range(count):
                self.group(
                    side * self.u(2.1, 5.1), 17.86 + 6.9 * j, self.u(-0.68, 0.83), self.pick([2, 3])
                )
            self.person(side * 10.08, 23.1, -pi / 2 * side, "indicate")
        self.pair(2.22, 11.72, pi / 2, 1.08, 1.18)
        self.person(-4.38, 12.76, -pi / 2, "walk", 1.16, False)
        self.person(-0.42, 21.1, 0, "walk", 0.937)

    def circle(self, zone="south"):
        angles = {
            "south": [-2.741, -2.232, -2.084, -1.612, -1.283, -1.147, -0.523, -0.283],
            "west": [0.254, 0.447, 0.869, 1.339, 1.489, 1.961, 2.561, 2.707],
            "east": [1.167, 1.455, 2.052, 2.293, 2.693, 3.022, 3.169, 3.975, 4.105],
            "all": [i * 0.477 - 0.361 for i in [0, 1, 2, 3, 4, 6, 7, 8, 10, 11, 12]],
        }
        for a in angles[zone]:
            r = self.u(8.176, 8.688)
            self.person(
                r * cos(a),
                r * sin(a),
                a - pi / 2 + self.u(-0.21, 0.2),
                self.pick(["watch", "marvel", "indicate", "folded", "friend", "ponder", "watch"]),
            )

    def outside(self):
        # Two levels of the terrace and the broad walk before the colonnade.
        for sign in [-1, 1]:
            x = 1.35 * sign
            self.pair(x, -82.32, pi, 0.931, z=-0.022, sex=(0, 1))
            self.group(9.42 * sign, -74.66, 1.1 * sign, 3, z=-0.022)
            self.person(4.55 * sign, -75.956, 0.144 * sign, "walk", 1.065, z=-0.022)
            self.group(17.4 * sign, -88.474, 0.7, 2)
            for i, x0 in enumerate([31.02, 56.4, 79.76, 109.0, 135.2, 168.14]):
                if sign < 0 and x0 > (123 if self.n == 8 else 67):
                    break
                x = sign * x0
                if i % 2:
                    self.group(x, -84.1, 0.72, 2)
                else:
                    self.pair(x, -87.41, 1.57 * sign, self.u(0.978, 1.168), 1.011)
                self.person(x + 7.25, -83.2, -1.57 * sign, "walk", 1.21)
                if i % 2 == 1:
                    self.pair(x - 10.0, -102.869, -1.57 * sign, 1.076, 1.08, z=-4.141)
                else:
                    self.group(x, -120.41, 1.16, 3, z=-4.14)
            self.person(5.62 * sign, -106.0, -pi if sign > 0 else 0.0, "walk", 1.102, z=-4.14)
            self.pair(1.09 * sign, -111.8, 0.0 if sign > 0 else pi, 1.05, 1.23, z=-4.14)
            self.group(9.22 * sign, -120.3, 1.16, 2, z=-4.14)

    def nave(self):
        for sign in [-1, 1]:
            self.balcony(23, 118, sign, True)
            for x in [32, 71, 110]:
                self.sit(x, 8.14 * sign, 0 if sign == 1 else pi)
            for x in [25.15, 39.13, 52.13, 63.58, 79.0, 88.23, 101.82, 115.68]:
                self.group(x, sign * self.u(6.35, 7.57), self.u(-1, 1), self.pick([2, 3, 2]))
            self.pair(92.0 - sign * 4.55, sign * 3.846, pi / 2 * sign, self.u(0.89, 1.103))
            self.pair(68.7 + sign * 1.22, sign * 3.744, pi / 2 * sign, self.u(0.93, 1.112))
            self.pair(47.2 + sign * 2.0, sign * 4.112, pi / 2 * sign, self.u(0.91, 1.06))
            self.person(31.2, sign * 2.23, pi / 2 * sign, "walk", 1.23)
            self.person(55.8, sign * 3.09, pi / 2 * sign, "walk", 1.018)
        self.pair(100.09, -1.48, 1.478, 1.016, 1.135, sex=(1, 0), hero=True, appearance=(3, 4))
        self.pair(81.41, 1.06, -1.733, 1.047, 1.19)
        self.group(105.76, 2.81, 0.63, 3)
        self.person(109.57, -4.836, -1.636, "walk", 1.156, False)
        self.person(74.41, -1.76, 1.411, "walk", 1.08)
        self.group(41.046, -0.2, 0.19, 3)
        self.group(54.168, -0.693, 0.24, 2)
        self.group(64.267, 0.345, 0.828, 2)
        self.pair(23.15, -4.06, 1.68, 0.962, 1.19)
        self.group(17.63, 0.43, 1.64, 3)
        self.circle("east")

    def palm_court(self):
        # The camera weaves out of a side aisle, picking up a pair walking towards us.
        self.pair(
            2.52,
            -30.55,
            0.069,
            1.003,
            1.046,
            sex=(0, 1),
            lead=0.162,
            roles=("stroll", "handbag"),
            appearance=(2, 10),
            scales=(1.022, 0.962),
            hero=True,
        )
        self.pair(
            -3.81,
            -31.41,
            3.057,
            1.04,
            1.152,
            sex=(1, 0),
            lead=-0.227,
            roles=("poise", "stroll"),
            appearance=(1, 8),
            scales=(0.938, 0.984),
            hero=True,
        )
        self.person(-0.64, -22.94, 3.24, "walk", 1.137, False, appearance=4)
        self.person(1.12, -16.82, -0.156, "stroll", 1.161, False, appearance=5)
        self.pair(6.92, -20.9, 3.091, 0.985, 1.146, sex=(0, 1))
        self.pair(-4.74, -16.1, 0.194, 0.883, 1.1, sex=(1, 1))
        self.group(-6.446, -25.113, 0.36, 3, roles=["story", "watch", "friend"])
        self.group(7.46, -32.49, 0.061, 2, roles=["study", "watch"], sex=(1, 0))
        self.group(3.79, -20.85, -1.11, 2, roles=["indicate", "marvel"], sex=(0, 1))
        self.group(-1.559, -13.818, 0.63, 2)
        self.group(5.091, -12.91, 0.316, 2)
        self.group(-7.82, -12.01, -2.0, 2)
        for side in [-1, 1]:
            self.side_prom(side, -33.63, 28.0)
            self.balcony(25, 50, side)
        self.circle("south")
        self.north()
        self.pair(-7.59, 3.21, 0.137, 0.88, 1.112)

    def apollo(self):
        for side in [-1, 1]:
            self.balcony(21, 75, side)
            for x in [32, 71]:
                self.sit(x, 8.14 * side, 0 if side == 1 else pi)
            for x in [24.0, 43.82, 52.0, 61.0]:
                self.group(x, side * self.u(6.4, 7.386), self.u(-0.55, 1.48), self.pick([2, 3]))
            self.pair(35.46 + side * 1.76, side * 4.03, pi / 2 * side, 0.996, 1.065)
        self.pair(
            50.226,
            -3.28,
            -1.53,
            1.016,
            1.11,
            sex=(1, 0),
            appearance=(12, 10),
            roles=("poise", "stroll"),
        )
        self.pair(
            54.886,
            4.12,
            1.632,
            1.168,
            1.071,
            sex=(0, 1),
            appearance=(7, 2),
            roles=("stroll", "stroll"),
        )
        self.group(
            56.602,
            -4.873,
            0.576,
            2,
            roles=("point" if False else "indicate", "watch"),
            sex=(0, 1),
            hero=True,
        )
        self.person(52.98, 0.67, -1.48, "walk", 0.91, False, appearance=14)
        self.person(59.73, 4.95, 3.602, "study", 0, True, hero=True)
        self.group(36.97, -0.676, 0.22, 3)
        self.person(24.57, 1.579, 1.43, "walk", 1.08)
        self.group(16.0, -2.62, 0.36, 3)
        self.circle("east")
        self.pair(-20.0, 2.93, 1.72, 1.15)

    def cascade(self):
        self.circle("west")
        self.north(3)
        for side in [-1, 1]:
            for y in [8.65, 17.42, 32.411, 40.671]:
                self.group(side * self.u(9.43, 10.373), y, self.u(-2.37, 1.47), self.pick([2, 3]))
            self.pair(16.812 * side, 5.23, pi if side > 0 else 0.0, 1.136, 1.11)
            self.pair(27.0 * side, 1.23, -side * 1.57, 1.09, 1.223)
            self.balcony(20.0, 51.0, side)
        self.pair(-11.36, 7.23, 1.37, 1.033)

    def bridge(self):
        # Approach the corner of the first gallery, then rise to see the ring of lights.
        self.pair(
            77.46,
            -18.283,
            pi / 2,
            1.106,
            0.992,
            sex=(1, 0),
            lead=-0.172,
            appearance=(1, 0),
            roles=("poise", "stroll"),
            scales=(0.945, 1.027),
            hero=True,
        )
        self.group(74.689, -16.41, 0.12, 2, roles=["indicate", "marvel"], sex=(0, 1), hero=True)
        self.person(80.21, -16.117, 2.72, "watch", 0, False, appearance=6, hero=True)
        self.person(79.323, -16.04, 3.489, "folded", 0, True, appearance=7, hero=True)
        self.person(68.027, -19.152, -1.61, "walk", 1.003, False, appearance=10)
        self.pair(63.035, -17.241, 1.57, 0.998, 1.037, sex=(0, 1))
        self.person(68.876, -15.873, 3.571, "study", 0, True)
        self.group(64.869, -16.285, 0.47, 2)
        self.pair(48.24, -18.61, -1.476, 0.934)
        self.pair(63.843, -23.118, 1.66, 0.982)
        self.group(69.37, -23.856, 0.371, 3)
        self.group(74.48, -22.818, 0.62, 2)
        self.balcony(23, 89, 1, True)

    def crane(self):
        for sign in [-1, 1]:
            self.side_prom(sign, -30.3, 37.8)
            self.balcony(23.0, 110.0, sign, True)
            for x in [32, 71]:
                self.sit(x, 8.14 * sign, 0 if sign == 1 else pi)
            self.group(26.12, self.u(5.871, 7.392) * sign, 0.27, 2)
            self.group(38.481, self.u(5.911, 6.51) * sign, 0.264, 3)
            self.pair(49.42, sign * 2.686, sign * 1.61, 1.026, 1.117)
            self.pair(20.82, sign * 3.232, sign * 1.513, 1.088, 1.129)
            self.person(12.89 * sign, -3.3, 0, "walk", 0.918)
        self.group(29.0, 0.68, 0.31, 2)
        self.circle("all")
        self.north(3)
        self.pair(-4.31, -20.676, 3.236, 0.928, 1.063)
        self.pair(5.462, -17.389, -0.053, 1.038, 1.112)
        self.person(-1.047, -16.624, 3.076, "walk", 1.137)
        self.group(-1.472, -25.616, 0.176, 3)
        self.group(4.269, -26.4, 0.66, 2)
        self.group(-6.423, -12.726, 0.48, 2)
        self.group(3.089, -12.675, 0.39, 2)
        self.person(15.223, -8.731, 2.46, "stroll", 1.089, False)
        self.pair(6.321, 28.476, 0.048, 0.974)

    def block(self):
        [
            None,
            self.outside,
            self.nave,
            self.palm_court,
            self.apollo,
            self.cascade,
            self.bridge,
            self.crane,
            self.outside,
        ][self.n]()
        return self.cast


def allactors():
    return [p for i in range(1, 9) for p in Director(i).block()]


if __name__ == "__main__":
    cast = allactors()
    print("Cast", len(cast), Counter(p["shot"] for p in cast), Counter(p["detail"] for p in cast))
    print("Wardrobe", len(set(p["costume"] for p in cast)), Counter(p["kind"] for p in cast))
    print("Approx key count", sum((p["b"] - p["a"] + 1) // p["step"] * 273 for p in cast))

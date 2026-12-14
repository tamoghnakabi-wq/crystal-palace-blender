import numpy as np
from collections import defaultdict

vs = []
u = []
faces = defaultdict(list)
uv = []
for line in open(__file__.rsplit("/", 1)[0] + "/base.obj"):
    tok = line.split()
    if not tok:
        continue
    if tok[0] == "v":
        vs.append([float(n) for n in tok[1:]])
    if tok[0] == "vt":
        u.append([float(n) for n in tok[1:]])
    if tok[0] == "g":
        g = tok[1]
    if tok[0] == "f":
        faces[g].append([int(v.split("/")[0]) - 1 for v in tok[1:]])
        if g == "body":
            uv.append([int(v.split("/")[1]) - 1 for v in tok[1:]])
vs = np.array(vs)
u = np.array(u)
uv = np.array(uv)
B = np.array(faces["body"])
body = vs[np.unique(B)]
if __name__ == "__main__":
    print(body.min(0), body.max(0), len(body))
    for n, f in faces.items():
        if (
            "joint" in n
            and "-r-" not in n
            and not any(j in n for j in ["toe", "finger", "-l-hand-", "-l-foot"])
        ):
            print(n, vs[f].mean((0, 1)).round(2))
    for y in np.arange(5.7, 8.8, 0.12):
        a = body[np.abs(body[:, 1] - y) < 0.06]
        if len(a):
            print(round(y, 2), a.min(0).round(2), a.max(0).round(2))
